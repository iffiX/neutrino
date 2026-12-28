package io.github.iffix.neutrino.path_test

import io.github.iffix.neutrino.PATH_TEST_IDLE_ROUND_TRIPS
import io.github.iffix.neutrino.PATH_TEST_LOAD_S
import io.github.iffix.neutrino.PATH_TEST_REPORT_FORMAT
import io.github.iffix.neutrino.PATH_TEST_REPORT_PREFIX
import io.github.iffix.neutrino.channel.HubPath
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonObjectBuilder
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonObject

/**
 * The exported report of a finished test: one JSON document that names nothing a person could be
 * found by, no address, port, hub id, device or account name. Per path its kind and its numbers,
 * SakuraFrp's, OpenFrp's and ChmlFrp's provider and node, NetBird's and EasyTier's link, `lan`'s and
 * `direct`'s IP version; the client's and the hub's version and system; the test's day alone.
 */
object PathTestReport {
    private val providers = mapOf("sakurafrp" to "SakuraFrp", "openfrp" to "OpenFrp", "chmlfrp" to "ChmlFrp")
    private val overlayPaths = setOf("netbird", "easytier", "tailscale")
    private val ipPaths = setOf("lan", "direct")
    private val day = DateTimeFormatter.ofPattern("yyyy-MM-dd")
    private val json = Json { prettyPrint = true }

    /**
     * The test's day, as the report and its file name write it.
     *
     * @param test The test.
     * @param zone The phone's time zone.
     * @return `YYYY-MM-DD`.
     */
    fun dateOf(test: PathTest, zone: ZoneId): String =
        day.format(Instant.ofEpochMilli((test.finishedAt * 1000).toLong()).atZone(zone))

    /**
     * The report's file name.
     *
     * @param test The test.
     * @param zone The phone's time zone.
     * @return `neutrino-path-test-<date>.json`.
     */
    fun fileName(test: PathTest, zone: ZoneId): String = "$PATH_TEST_REPORT_PREFIX${dateOf(test, zone)}.json"

    /**
     * The report.
     *
     * @param test The test.
     * @param paths The hub's paths, for each tested path's node, link and IP version.
     * @param client This app's `version`, `os` and `arch`.
     * @param hubVersion The hub's version, empty when not known.
     * @param hubOs The hub's system, empty when not known.
     * @param zone The phone's time zone.
     * @return The JSON document.
     */
    fun build(
        test: PathTest,
        paths: List<HubPath>,
        client: Map<String, String>,
        hubVersion: String,
        hubOs: String,
        zone: ZoneId,
    ): String {
        val report = buildJsonObject {
            put("format", PATH_TEST_REPORT_FORMAT)
            put("date", dateOf(test, zone))
            putJsonObject("client") { client.forEach { (name, value) -> put(name, value) } }
            putJsonObject("hub") {
                put("version", hubVersion)
                put("os", hubOs)
            }
            putJsonObject("test") {
                put("traffic_mb", test.trafficMb)
                put("round_trip_timeout_ms", test.roundTripTimeoutMs)
                put("idle_round_trips", PATH_TEST_IDLE_ROUND_TRIPS)
                put("load_seconds", PATH_TEST_LOAD_S)
                put("is_reach_only", test.isReachOnly)
            }
            put("paths", buildJsonArray { test.paths.forEach { add(pathOf(it, paths)) } })
        }
        return json.encodeToString(JsonObject.serializer(), report)
    }

    private fun pathOf(tested: PathTestPath, paths: List<HubPath>): JsonObject = buildJsonObject {
        val known = paths.firstOrNull { it.path == tested.path }
        put("path", tested.path)
        providers[tested.path]?.let {
            put("provider", it)
            put("node", known?.node.orEmpty())
        }
        if (tested.path in overlayPaths && known?.link.orEmpty().isNotEmpty()) put("link", known?.link.orEmpty())
        if (tested.path in ipPaths && known != null && known.ipVersion != 0) put("ip_version", known.ipVersion)
        put("result", tested.result)
        put("handshake_ms", tested.handshakeMs)
        if (!tested.isMeasured) return@buildJsonObject
        figure("rtt_p50_ms", tested.rttP50Ms)
        figure("rtt_p95_ms", tested.rttP95Ms)
        figure("rtt_p99_ms", tested.rttP99Ms)
        figure("jitter_ms", tested.jitterMs)
        tested.timeoutPct?.let { put("timeout_pct", it) }
        tested.downMbps?.let { put("down_mbps", it) }
        tested.upMbps?.let { put("up_mbps", it) }
        tested.downLossPct?.let { put("down_loss_pct", it) }
        tested.upLossPct?.let { put("up_loss_pct", it) }
        putJsonObject("loaded_rtt_p95_ms") {
            for ((step, value) in tested.loadedRttP95Ms) figure(step, value)
        }
    }

    private fun JsonObjectBuilder.figure(name: String, value: Double?) {
        put(name, value?.let(::JsonPrimitive) ?: JsonNull)
    }
}
