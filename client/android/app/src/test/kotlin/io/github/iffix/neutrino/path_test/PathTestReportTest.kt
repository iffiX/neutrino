package io.github.iffix.neutrino.path_test

import io.github.iffix.neutrino.channel.HubPath
import java.time.ZoneOffset
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class PathTestReportTest {
    private val test = PathTest(
        trafficMb = 10,
        roundTripTimeoutMs = 3000,
        startedAt = 1_765_237_000.0,
        finishedAt = 1_765_237_140.0,
        isReachOnly = false,
        paths = listOf(
            PathTestPath(
                "lan",
                "closed",
                handshakeMs = 3.0,
                isMeasured = true,
                rttP50Ms = 2.0,
                rttP99Ms = null,
                downMbps = 400.0,
                loadedRttP95Ms = mapOf("idle" to 2.5, "download" to null),
            ),
            PathTestPath("sakurafrp", "no_answer"),
            PathTestPath("netbird", "closed", handshakeMs = 40.0, isMeasured = true),
        ),
    )
    private val paths = listOf(
        HubPath("lan", "192.168.100.1:8443", ipVersion = 4),
        HubPath("sakurafrp", "frp-tokyo.example.net:31234", node = "Tokyo 3"),
        HubPath("netbird", "100.72.4.1:8443", link = "relayed"),
    )

    private fun report(): String = PathTestReport.build(
        test,
        paths,
        mapOf("version" to "0.7.0", "os" to "android", "arch" to "arm64"),
        hubVersion = "0.7.0",
        hubOs = "linux",
        zone = ZoneOffset.UTC,
    )

    @Test
    fun theReportNamesTheDayAndNoAddress() {
        val text = report()
        for (address in paths.map { it.address }) assertFalse(address, address.substringBefore(':') in text)
        val document = Json.parseToJsonElement(text).jsonObject
        assertEquals("neutrino-path-test/1", document["format"]?.jsonPrimitive?.content)
        assertEquals("2025-12-08", document["date"]?.jsonPrimitive?.content)
        assertEquals("linux", document["hub"]?.jsonObject?.get("os")?.jsonPrimitive?.content)
        assertEquals("200", document["test"]?.jsonObject?.get("idle_round_trips")?.jsonPrimitive?.content)
        assertEquals("neutrino-path-test-2025-12-08.json", PathTestReport.fileName(test, ZoneOffset.UTC))
    }

    @Test
    fun eachPathCarriesItsKindsDetailAPastTimeoutAsNullAndNothingUnmeasured() {
        val tested = Json.parseToJsonElement(report()).jsonObject["paths"]?.jsonArray?.map { it.jsonObject }.orEmpty()
        val lan = tested[0]
        assertEquals("4", lan["ip_version"]?.jsonPrimitive?.content)
        assertEquals(JsonNull, lan["rtt_p99_ms"])
        assertEquals(false, "up_mbps" in lan)
        assertEquals(JsonNull, lan["loaded_rtt_p95_ms"]?.jsonObject?.get("download"))
        assertEquals("SakuraFrp", tested[1]["provider"]?.jsonPrimitive?.content)
        assertEquals("Tokyo 3", tested[1]["node"]?.jsonPrimitive?.content)
        assertEquals(false, "rtt_p50_ms" in tested[1])
        assertEquals("relayed", tested[2]["link"]?.jsonPrimitive?.content)
    }
}
