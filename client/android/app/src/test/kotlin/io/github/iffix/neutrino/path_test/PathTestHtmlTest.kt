package io.github.iffix.neutrino.path_test

import io.github.iffix.neutrino.RepositoryFiles
import io.github.iffix.neutrino.binding.HubBinding
import io.github.iffix.neutrino.channel.ChannelResult
import io.github.iffix.neutrino.channel.HubConnection
import io.github.iffix.neutrino.channel.HubHeartbeat
import io.github.iffix.neutrino.channel.HubPath
import io.github.iffix.neutrino.channel.HubView
import io.github.iffix.neutrino.channel.HubWaitReason
import io.github.iffix.neutrino.screen.detailsReportStateLine
import io.github.iffix.neutrino.usage.HubAppUsage
import io.github.iffix.neutrino.usage.HubUsage
import io.github.iffix.neutrino.words.WordCatalog
import java.time.ZoneOffset
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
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
        paths = listOf(
            PathTestPath("lan", "closed", handshakeMs = 3.0, isMeasured = true, downMbps = 400.0),
            PathTestPath("sakurafrp", "no_answer"),
        ),
    )
    private val hub = HubView(
        binding = HubBinding(
            id = "b1",
            hubName = "Zebrahub",
            gatewayUrl = "https://zebra.example:18443",
            token = "t",
        ),
        connection = HubConnection.CONNECTED,
        reachedThrough = "lan",
        rttMs = 4,
        connectedAt = 1_765_236_000.0,
        sessionUpBytes = 1200,
        sessionDownBytes = 3400,
        paths = listOf(
            HubPath("lan", "10.9.8.7:18443", ipVersion = 4, result = "won", handshakeMs = 3.0),
            HubPath("sakurafrp", "frp.zebra.example:18443", node = "Tokyo 3", result = "no_answer"),
        ),
        lastRoundAt = 1_765_236_900.0,
        rttHistory = listOf(HubHeartbeat(1_765_236_980.0, 4.0), HubHeartbeat(1_765_237_000.0, null)),
        usageToday = HubUsage(
            features = mapOf("apps" to 500L),
            apps = listOf(HubAppUsage("Gitea</script>", "Quokkabox", 500)),
            paths = mapOf("lan" to 500L),
        ),
        test = test,
    )
    private val template = RepositoryFiles.text("client/desktop/frontend/report.html")
    private val words = WordCatalog(
        mapOf(
            "ui.test.export_html" to "Export HTML",
            "ui.details.last_round" to "Last <b>{time}",
            "ui.state.connected_through" to "Connected · {way}",
            "ui.state.join_refused" to "Join refused",
            "code.join_refused_by" to "{hub} refused {device}",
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

    private fun page(of: HubView = hub): String =
        PathTestHtml.page(of, detailsReportStateLine(of, words), "ok", "en", 1_765_237_200.0)

    private fun filled(of: HubView = hub): String =
        PathTestHtml.fill(template, report(), page(of), PathTestHtml.words(words))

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
        val html = filled()
        assertFalse("<!--report-->" in html || "<!--page-->" in html || "<!--words-->" in html)
        assertEquals(Json.parseToJsonElement(report()), Json.parseToJsonElement(block(html, "report")))
        assertEquals(Json.parseToJsonElement(page()), Json.parseToJsonElement(block(html, "page")))
        val table = Json.parseToJsonElement(block(html, "words")).jsonObject
        assertEquals("Last <b>{time}", table["ui.details.last_round"]?.jsonPrimitive?.content)
    }

    @Test
    fun noLessThanSignOfTheDataReachesTheFile() {
        val html = filled()
        for (id in listOf("report", "page", "words")) assertFalse(id, '<' in block(html, id))
        assertFalse("Gitea</script>" in html)
        assertTrue("Gitea\\u003c/script>" in html)
        assertEquals(template.split("</script>").size, html.split("</script>").size)
    }

    @Test
    fun theFileNamesNoHubAddressPortOrMachine() {
        val refused = hub.copy(
            connection = HubConnection.WAITING,
            waitReason = HubWaitReason.JOIN_REFUSED,
            waitRefusal = ChannelResult.Refused(
                "join_refused_by",
                buildJsonObject {
                    put("hub", "Zebrahub")
                    put("device", "Quokkabox")
                },
            ),
        )
        for (of in listOf(hub, refused)) {
            val html = filled(of)
            for (secret in listOf("Zebrahub", "zebra.example", "10.9.8.7", "18443", "Quokkabox")) {
                assertFalse(secret, secret in html)
            }
        }
    }

    @Test
    fun thePageCarriesTheConnectionUsageAndPaths() {
        val page = Json.parseToJsonElement(page()).jsonObject
        assertEquals(false, "hub" in page)
        assertEquals("ok", page["tone"]?.jsonPrimitive?.content)
        assertEquals("true", page["is_connected"]?.jsonPrimitive?.content)
        assertEquals("lan", page["reached_through"]?.jsonPrimitive?.content)
        assertEquals("4", page["rtt_ms"]?.jsonPrimitive?.content)
        assertEquals(JsonNull, page["last_connected_at"])
        assertEquals(JsonNull, page["rtt"]?.jsonArray?.get(1))
        val usage = page["usage"]?.jsonObject
        assertEquals("500", usage?.get("features")?.jsonObject?.get("apps")?.jsonPrimitive?.content)
        val app = usage?.get("apps")?.jsonArray?.get(0)?.jsonObject
        assertEquals(setOf("name", "bytes"), app?.keys)
        val path = page["paths"]?.jsonArray?.get(0)?.jsonObject
        assertEquals(false, path?.containsKey("address"))
        assertEquals("won", path?.get("result")?.jsonPrimitive?.content)
        assertEquals("Tokyo 3", page["paths"]?.jsonArray?.get(1)?.jsonObject?.get("node")?.jsonPrimitive?.content)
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
