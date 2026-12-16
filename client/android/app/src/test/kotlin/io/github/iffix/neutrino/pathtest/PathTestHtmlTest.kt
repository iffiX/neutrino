package io.github.iffix.neutrino.pathtest

import io.github.iffix.neutrino.RepositoryFiles
import io.github.iffix.neutrino.binding.HubBinding
import io.github.iffix.neutrino.channel.HubConnection
import io.github.iffix.neutrino.channel.HubHeartbeat
import io.github.iffix.neutrino.channel.HubPath
import io.github.iffix.neutrino.channel.HubView
import io.github.iffix.neutrino.usage.HubAppUsage
import io.github.iffix.neutrino.usage.HubUsage
import io.github.iffix.neutrino.words.WordCatalog
import java.time.ZoneOffset
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class PathTestHtmlTest {
    private val test = PathTest(
        trafficMb = 10,
        roundTripTimeoutMs = 3000,
        startedAt = 1_765_237_000.0,
        finishedAt = 1_765_237_140.0,
        isReachOnly = false,
        paths = listOf(PathTestPath("lan", "closed", handshakeMs = 3.0, isMeasured = true, downMbps = 400.0)),
    )
    private val hub = HubView(
        binding = HubBinding(
            id = "b1",
            hubName = "Neon</script>",
            gatewayUrl = "https://hub.example:8443",
            token = "t",
        ),
        connection = HubConnection.CONNECTED,
        reachedThrough = "lan",
        rttMs = 4,
        connectedAt = 1_765_236_000.0,
        sessionUpBytes = 1200,
        sessionDownBytes = 3400,
        paths = listOf(HubPath("lan", "192.168.100.1:8443", ipVersion = 4, result = "won", handshakeMs = 3.0)),
        lastRoundAt = 1_765_236_900.0,
        rttHistory = listOf(HubHeartbeat(1_765_236_980.0, 4.0), HubHeartbeat(1_765_237_000.0, null)),
        usageToday = HubUsage(
            features = mapOf("apps" to 500L),
            apps = listOf(HubAppUsage("Gitea", "nas", 500)),
            paths = mapOf("lan" to 500L),
        ),
        test = test,
    )
    private val template = RepositoryFiles.text("client/desktop/frontend/report.html")
    private val words = WordCatalog(
        mapOf(
            "ui.test.export_html" to "Export HTML",
            "ui.details.last_round" to "Last <b>{time}",
        ),
    )

    private fun report(): String = PathTestReport.build(
        test,
        hub.paths,
        mapOf("version" to "0.7.2", "os" to "android", "arch" to "arm64"),
        hubVersion = "0.7.2",
        hubOs = "linux",
        zone = ZoneOffset.UTC,
    )

    private fun page(): String = PathTestHtml.page(hub, "Connected · LAN", "ok", "en", 1_765_237_200.0)

    private fun block(html: String, id: String): String {
        val opening = "<script id=\"$id\" type=\"application/json\">"
        return html.substringAfter(opening).substringBefore("</script>")
    }

    @Test
    fun theFileIsTheJsonReportsNameEndingInHtml() {
        assertEquals("neutrino-path-test-2025-12-08.html", PathTestHtml.fileName(test, ZoneOffset.UTC))
    }

    @Test
    fun theThreeBlocksArePutInAndReadBackAsTheyWere() {
        val html = PathTestHtml.fill(template, report(), page(), PathTestHtml.words(words))
        assertFalse("<!--report-->" in html || "<!--page-->" in html || "<!--words-->" in html)
        assertEquals(Json.parseToJsonElement(report()), Json.parseToJsonElement(block(html, "report")))
        assertEquals(Json.parseToJsonElement(page()), Json.parseToJsonElement(block(html, "page")))
        val table = Json.parseToJsonElement(block(html, "words")).jsonObject
        assertEquals("Last <b>{time}", table["ui.details.last_round"]?.jsonPrimitive?.content)
    }

    @Test
    fun noLessThanSignOfTheDataReachesTheFile() {
        val html = PathTestHtml.fill(template, report(), page(), PathTestHtml.words(words))
        for (id in listOf("report", "page", "words")) assertFalse(id, '<' in block(html, id))
        assertFalse("Neon</script>" in html)
        assertTrue("Neon\\u003c/script>" in html)
        assertEquals(template.split("</script>").size, html.split("</script>").size)
    }

    @Test
    fun thePageNamesTheHubItsConnectionUsageAndPaths() {
        val page = Json.parseToJsonElement(page()).jsonObject
        assertEquals("Neon</script>", page["hub"]?.jsonPrimitive?.content)
        assertEquals("ok", page["tone"]?.jsonPrimitive?.content)
        assertEquals("true", page["is_connected"]?.jsonPrimitive?.content)
        assertEquals("lan", page["reached_through"]?.jsonPrimitive?.content)
        assertEquals("4", page["rtt_ms"]?.jsonPrimitive?.content)
        assertEquals(JsonNull, page["last_connected_at"])
        assertEquals(JsonNull, page["rtt"]?.jsonArray?.get(1))
        val usage = page["usage"]?.jsonObject
        assertEquals("500", usage?.get("features")?.jsonObject?.get("apps")?.jsonPrimitive?.content)
        assertEquals("nas", usage?.get("apps")?.jsonArray?.get(0)?.jsonObject?.get("machine")?.jsonPrimitive?.content)
        val path = page["paths"]?.jsonArray?.get(0)?.jsonObject
        assertEquals("192.168.100.1:8443", path?.get("address")?.jsonPrimitive?.content)
        assertEquals("won", path?.get("result")?.jsonPrimitive?.content)
        assertEquals(1_765_237_140.0, page["test_finished_at"]?.jsonPrimitive?.content?.toDouble())
    }

    @Test
    fun aHubNotConnectedHasNoUsage() {
        val away = hub.copy(connection = HubConnection.WAITING)
        val page = Json.parseToJsonElement(PathTestHtml.page(away, "Waiting", "wait", "en", 0.0)).jsonObject
        assertEquals(JsonNull, page["usage"])
        assertEquals("false", page["is_connected"]?.jsonPrimitive?.content)
    }
}
