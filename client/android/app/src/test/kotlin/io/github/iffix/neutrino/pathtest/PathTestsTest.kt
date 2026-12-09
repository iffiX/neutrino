package io.github.iffix.neutrino.pathtest

import io.github.iffix.neutrino.channel.ChannelCandidate
import io.github.iffix.neutrino.channel.ChannelResult
import io.github.iffix.neutrino.channel.HubPath
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class PathTestsTest {
    private class Asked(val path: String, val hello: JsonObject?, val downBytes: Long, val isLive: Boolean)

    private val asked = mutableListOf<Asked>()
    private val answers = mutableMapOf<String, ChannelResult<JsonObject>>()
    private val probe = object : PathTestProbe {
        override val steps = MutableSharedFlow<PathTestStep>()

        override suspend fun test(
            bindingId: String,
            candidates: List<ChannelCandidate>,
            hello: JsonObject?,
            downBytes: Long,
            upBytes: Long,
            isLive: Boolean,
        ): ChannelResult<JsonObject> {
            val path = candidates.first().path
            asked += Asked(path, hello, downBytes, isLive)
            return answers[path] ?: ChannelResult.Ok(JsonObject(emptyMap()))
        }
    }

    private val measured = buildJsonObject {
        put("result", "closed")
        put("handshake_ms", 12.5)
        put("rtt_p50_ms", 8.0)
        put("rtt_p95_ms", JsonNull)
        put("timeout_pct", 6.0)
        put("down_mbps", 90.0)
        putJsonObject("loaded_rtt_p95_ms") {
            put("idle", 9.0)
            put("download", JsonNull)
        }
    }
    private val hello = buildJsonObject { put("is_probe", true) }

    private fun plan(vararg paths: HubPath, hello: JsonObject? = this.hello, isLive: Boolean = false) = PathTestPlan(
        paths.toList(),
        paths.associate { it.path to listOf(ChannelCandidate("tcp://${it.path}:8443", it.path)) },
        hello,
        isLive,
    )

    private val kept = mutableListOf<Pair<String, PathTest>>()

    private fun TestScope.tests() =
        PathTests(probe, backgroundScope, { 1_000_000 }, writeLog = {}, keep = { id, test -> kept += id to test })

    @Test
    fun thePathsRunInRankOrderWithHalfTheTrafficEachWay() = runTest {
        answers["lan"] = ChannelResult.Ok(measured)
        val tests = tests()
        tests.start(
            "b1",
            plan(HubPath("lan", "a"), HubPath("netbird", "b", result = "overlay_off"), HubPath("direct", "c")),
            10,
        )
        runCurrent()
        assertEquals(listOf("lan", "direct"), asked.map { it.path })
        assertEquals(5_000_000L, asked.first().downBytes)
        assertEquals(hello, asked.first().hello)
        val test = tests.lines.value.getValue("b1").test ?: error("no test")
        assertNull(tests.lines.value.getValue("b1").run)
        assertEquals(listOf("lan", "netbird", "direct"), test.paths.map { it.path })
        val lan = test.paths.first()
        assertTrue(lan.isMeasured)
        assertEquals(12.5, lan.handshakeMs)
        assertNull(lan.rttP95Ms)
        assertEquals(mapOf("idle" to 9.0, "download" to null), lan.loadedRttP95Ms)
        assertEquals("overlay_off", test.paths[1].result)
        assertEquals(10, test.trafficMb)
        assertFalse(test.isReachOnly)
        assertEquals(listOf("b1" to test), kept)
    }

    @Test
    fun aHubOutOfReachGetsEachPathsHandshakeAlone() = runTest {
        answers["lan"] = ChannelResult.Ok(buildJsonObject { put("result", "no_answer") })
        val tests = tests()
        tests.start("b1", plan(HubPath("lan", "a"), HubPath("direct", "c"), hello = null), 100)
        runCurrent()
        assertEquals(listOf(null, null), asked.map { it.hello })
        val test = tests.lines.value.getValue("b1").test ?: error("no test")
        assertTrue(test.isReachOnly)
        assertEquals(0, test.trafficMb)
        assertEquals(listOf("no_answer", "closed"), test.paths.map { it.result })
        assertFalse(test.paths.any { it.isMeasured })
    }

    @Test
    fun aHubOfProtocolFourGetsItsLivePathsTestWithTheLastRoundsHandshake() = runTest {
        answers["lan"] = ChannelResult.Ok(buildJsonObject { put("rtt_p50_ms", 4.0) })
        val tests = tests()
        tests.start("b1", plan(HubPath("lan", "a", handshakeMs = 7.0), hello = null, isLive = true), 10)
        runCurrent()
        assertTrue(asked.single().isLive)
        val lan = tests.lines.value.getValue("b1").test?.paths?.single() ?: error("no test")
        assertEquals(7.0, lan.handshakeMs)
        assertEquals(4.0, lan.rttP50Ms)
    }

    @Test
    fun benchBusyEndsTheTestOnTheErrorLineAndTheLastTestStays() = runTest {
        val tests = tests()
        tests.start("b1", plan(HubPath("lan", "a")), 1)
        runCurrent()
        val last = tests.lines.value.getValue("b1").test
        answers["lan"] = ChannelResult.Ok(buildJsonObject { put("code", "bench_busy") })
        tests.start("b1", plan(HubPath("lan", "a"), HubPath("direct", "c")), 1)
        runCurrent()
        assertEquals(listOf("lan", "lan"), asked.map { it.path })
        val line = tests.lines.value.getValue("b1")
        assertEquals("bench_busy", line.error?.code)
        assertEquals(last, line.test)
        assertEquals(1, kept.size)
        assertNull(line.run)
        tests.clearErrors()
        assertNull(tests.lines.value.getValue("b1").error)
        tests.forget("b1")
        assertNull(tests.lines.value["b1"])
    }
}
