package io.github.iffix.neutrino.pathtest

import android.util.Log
import io.github.iffix.neutrino.CLIENT_LOG_TAG
import io.github.iffix.neutrino.PATH_TEST_MB_BYTES
import io.github.iffix.neutrino.PATH_TEST_ROUND_TRIP_TIMEOUT_MS
import io.github.iffix.neutrino.channel.ChannelResult
import io.github.iffix.neutrino.channel.HubPath
import java.util.concurrent.ConcurrentHashMap
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.doubleOrNull

/**
 * Each hub's performance test, run in the core one path after another in rank order, each path
 * through the transport, which measures every figure. A connected hub's test measures each path
 * switched on; a hub of protocol 4 gets its live path's; a hub out of reach gets each path's
 * handshake alone. A path whose virtual network is not on is `overlay_off` and is not dialled. One
 * test runs per hub, and it ends with the hub's leaving. `bench_busy`, or the transport not running
 * a path, ends the test with the code on the hub's error line; the paths after it are not run, and
 * the last finished test stays.
 *
 * @param probe The transport's path tests.
 * @param scope Where the tests run.
 * @param clock The time in milliseconds.
 * @param writeLog Writes one log line.
 * @param keep Keeps a hub's finished test with its binding.
 */
class PathTests(
    private val probe: PathTestProbe,
    private val scope: CoroutineScope,
    private val clock: () -> Long = System::currentTimeMillis,
    private val writeLog: (String) -> Unit = { Log.i(CLIENT_LOG_TAG, it) },
    private val keep: (String, PathTest) -> Unit = { _, _ -> },
) {
    private val current = MutableStateFlow<Map<String, PathTestLine>>(emptyMap())
    private val running = ConcurrentHashMap<String, Job>()
    private val testing = ConcurrentHashMap<String, Int>()

    /** Every hub's test by binding id; a hub not in the map has none. */
    val lines: StateFlow<Map<String, PathTestLine>> = current.asStateFlow()

    /** Follow the transport's steps of each running path from now on. */
    fun follow() {
        scope.launch { probe.steps.collect(::step) }
    }

    /**
     * Press Start test. A press while the hub's test runs is dropped.
     *
     * @param bindingId The hub.
     * @param plan The paths, their candidates and the probe's hello.
     * @param trafficMb The traffic per path, in MB; half of it caps each direction.
     */
    fun start(bindingId: String, plan: PathTestPlan, trafficMb: Int) {
        if (running.containsKey(bindingId)) {
            writeLog("a test of $bindingId runs; the press is dropped")
            return
        }
        val isReachOnly = plan.hello == null && !plan.isLive
        val run = PathTestRun(
            trafficMb = if (isReachOnly) 0 else trafficMb,
            startedAt = clock() / 1000.0,
            isReachOnly = isReachOnly,
            paths = plan.paths.map { PathTestRunPath(it.path) },
        )
        put(bindingId) { it.copy(run = run, error = null) }
        running[bindingId] = scope.launch {
            try {
                runTest(bindingId, plan, run)
            } finally {
                running.remove(bindingId)
                testing.remove(bindingId)
            }
        }
    }

    /**
     * A hub is being left: its test stops and its results go.
     *
     * @param bindingId The hub.
     */
    fun forget(bindingId: String) {
        running.remove(bindingId)?.cancel()
        current.update { it - bindingId }
    }

    /** A refresh: every hub's test error goes. */
    fun clearErrors() {
        current.update { lines -> lines.mapValues { (_, line) -> line.copy(error = null) } }
    }

    private suspend fun runTest(bindingId: String, plan: PathTestPlan, run: PathTestRun) {
        val done = mutableListOf<PathTestPath>()
        val bytes = run.trafficMb * PATH_TEST_MB_BYTES / 2
        for ((index, path) in plan.paths.withIndex()) {
            testing[bindingId] = index
            if (path.result == RESULT_OVERLAY_OFF) {
                done += PathTestPath(path.path, RESULT_OVERLAY_OFF)
            } else {
                move(bindingId, index, PathTestStage.HANDSHAKE, 0.0)
                val candidates = plan.candidates[path.path].orEmpty()
                val answer = probe.test(bindingId, candidates, plan.hello, bytes, bytes, plan.isLive)
                val figures = when (answer) {
                    is ChannelResult.Ok -> answer.value

                    is ChannelResult.Refused -> {
                        end(bindingId, answer)
                        return
                    }
                }
                val code = text(figures, "code")
                if (code == CODE_BENCH_BUSY) {
                    end(
                        bindingId,
                        ChannelResult.Refused(
                            code,
                            figures["params"] as? JsonObject ?: JsonObject(emptyMap()),
                        ),
                    )
                    return
                }
                if (code.isNotEmpty()) writeLog("the test of ${path.path} of $bindingId ended on $code")
                done += pathOf(path, figures, isMeasured = !run.isReachOnly && code.isEmpty())
            }
            move(bindingId, index, PathTestStage.DONE, 1.0)
        }
        val test = PathTest(
            trafficMb = run.trafficMb,
            roundTripTimeoutMs = PATH_TEST_ROUND_TRIP_TIMEOUT_MS,
            startedAt = run.startedAt,
            finishedAt = clock() / 1000.0,
            isReachOnly = run.isReachOnly,
            paths = done,
        )
        writeLog("the test of $bindingId ended: ${done.joinToString { "${it.path} ${it.result}" }}")
        put(bindingId) { PathTestLine(test = test) }
        keep(bindingId, test)
    }

    private fun step(step: PathTestStep) {
        val index = testing[step.bindingId] ?: return
        move(step.bindingId, index, step.stage, step.progress)
    }

    private fun move(bindingId: String, index: Int, stage: PathTestStage, progress: Double) {
        put(bindingId) { line ->
            val run = line.run ?: return@put line
            val paths = run.paths.mapIndexed { at, each ->
                if (at == index) each.copy(stage = stage, progress = progress.coerceIn(0.0, 1.0)) else each
            }
            line.copy(run = run.copy(paths = paths))
        }
    }

    private fun end(bindingId: String, refusal: ChannelResult.Refused) {
        writeLog("the test of $bindingId ended on ${refusal.code}")
        put(bindingId) { it.copy(run = null, error = refusal) }
    }

    private fun put(bindingId: String, change: (PathTestLine) -> PathTestLine) {
        current.update { it + (bindingId to change(it[bindingId] ?: PathTestLine())) }
    }

    private companion object {
        const val RESULT_CLOSED = "closed"
        const val RESULT_OVERLAY_OFF = "overlay_off"
        const val CODE_BENCH_BUSY = "bench_busy"

        /**
         * One path's figures as the transport answered them; the live path of a hub of protocol 4 takes its
         * handshake from the last round when the answer names none.
         */
        fun pathOf(path: HubPath, figures: JsonObject, isMeasured: Boolean): PathTestPath {
            val result = text(figures, "result").ifEmpty { RESULT_CLOSED }
            val loaded = (figures["loaded_rtt_p95_ms"] as? JsonObject).orEmpty()
            val measured = isMeasured && result == RESULT_CLOSED
            return PathTestPath(
                path = path.path,
                result = result,
                handshakeMs = number(figures, "handshake_ms") ?: path.handshakeMs,
                isMeasured = measured,
                rttP50Ms = number(figures, "rtt_p50_ms").takeIf { measured },
                rttP95Ms = number(figures, "rtt_p95_ms").takeIf { measured },
                rttP99Ms = number(figures, "rtt_p99_ms").takeIf { measured },
                jitterMs = number(figures, "jitter_ms").takeIf { measured },
                timeoutPct = number(figures, "timeout_pct").takeIf { measured },
                downMbps = number(figures, "down_mbps").takeIf { measured },
                upMbps = number(figures, "up_mbps").takeIf { measured },
                downLossPct = number(figures, "down_loss_pct").takeIf { measured },
                upLossPct = number(figures, "up_loss_pct").takeIf { measured },
                loadedRttP95Ms = if (measured) loaded.mapValues { (_, value) -> numberOf(value) } else emptyMap(),
            )
        }

        fun text(figures: JsonObject, name: String): String = (figures[name] as? JsonPrimitive)?.content.orEmpty()

        fun number(figures: JsonObject, name: String): Double? = figures[name]?.let(::numberOf)

        fun numberOf(value: JsonElement): Double? =
            if (value is JsonNull) null else (value as? JsonPrimitive)?.doubleOrNull
    }
}
