package io.github.iffix.neutrino.pathtest

import io.github.iffix.neutrino.channel.HubView
import io.github.iffix.neutrino.words.WordCatalog
import java.time.ZoneId
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.add
import kotlinx.serialization.json.addJsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonArray
import kotlinx.serialization.json.putJsonObject

/**
 * The HTML report of a finished test: the template `client/desktop/frontend/report.html` with three JSON
 * blocks put in, `report` the document Export JSON writes, `page` what the Details page shows beside it,
 * and `words` the catalog the page is worded in. Every `<` of a block is written as `<`, so no block
 * can end its script.
 */
object PathTestHtml {
    private const val REPORT_SLOT = "<!--report-->"
    private const val PAGE_SLOT = "<!--page-->"
    private const val WORDS_SLOT = "<!--words-->"

    /**
     * The HTML report's file name: the JSON report's, ending in `.html`.
     *
     * @param test The test.
     * @param zone The phone's time zone.
     * @return `neutrino-path-test-<date>.html`.
     */
    fun fileName(test: PathTest, zone: ZoneId): String =
        PathTestReport.fileName(test, zone).removeSuffix(".json") + ".html"

    /**
     * The template with the three blocks put in.
     *
     * @param template The template's text.
     * @param report The text Export JSON writes.
     * @param page The page block, from [page].
     * @param words The words block, from [words].
     * @return The HTML report.
     */
    fun fill(template: String, report: String, page: String, words: String): String = template
        .replace(REPORT_SLOT, escape(report))
        .replace(PAGE_SLOT, escape(page))
        .replace(WORDS_SLOT, escape(words))

    /**
     * A JSON text with every `<` written as `<`.
     *
     * @param json The JSON text.
     * @return The same JSON value, with no `<` in its text.
     */
    fun escape(json: String): String = json.replace("<", "\\u003c")

    /**
     * The page block: what the Details page shows of a hub beside the test's report.
     *
     * @param hub The hub.
     * @param state The hub's state line, as the Connection card shows it.
     * @param tone The tone of the hub's dot: `ok`, `wait`, `bad`, `off` or `pulse`.
     * @param language The language the page is worded in.
     * @param madeAt When the report was made, in seconds since the epoch.
     * @return The block's JSON text.
     */
    fun page(hub: HubView, state: String, tone: String, language: String, madeAt: Double): String {
        val usage = hub.usageToday
        return buildJsonObject {
            put("language", language)
            put("hub", hub.binding.title)
            put("made_at", madeAt)
            put("state", state)
            put("tone", tone)
            put("is_connected", hub.isConnected)
            put("reached_through", if (hub.isConnected) hub.reachedThrough else hub.lastReachedThrough)
            put("rtt_ms", hub.rttMs)
            put("connected_at", hub.connectedAt)
            put("session_up_bytes", hub.sessionUpBytes)
            put("session_down_bytes", hub.sessionDownBytes)
            put("last_connected_at", hub.lastConnectedAt)
            putJsonArray("rtt") { hub.rttHistory.forEach { add(it.rttMs) } }
            if (hub.isConnected) {
                putJsonObject("usage") {
                    putJsonObject("features") { usage.features.forEach { (name, bytes) -> put(name, bytes) } }
                    putJsonArray("apps") {
                        for (app in usage.apps) {
                            addJsonObject {
                                put("name", app.name)
                                put("machine", app.machine)
                                put("bytes", app.bytes)
                            }
                        }
                    }
                    putJsonObject("paths") { usage.paths.forEach { (path, bytes) -> put(path, bytes) } }
                }
            } else {
                put("usage", JsonNull)
            }
            putJsonArray("paths") {
                for (path in hub.paths) {
                    addJsonObject {
                        put("path", path.path)
                        put("node", path.node)
                        put("link", path.link)
                        put("ip_version", path.ipVersion)
                        put("address", path.address)
                        put("result", path.result)
                        put("handshake_ms", path.handshakeMs)
                    }
                }
            }
            put("last_round_at", hub.lastRoundAt)
            put("test_started_at", hub.test?.startedAt)
            put("test_finished_at", hub.test?.finishedAt)
        }.toString()
    }

    /**
     * The words block: every sentence of the catalog, its `{name}` markers kept.
     *
     * @param catalog The catalog the page is worded in.
     * @return The block's JSON text.
     */
    fun words(catalog: WordCatalog): String =
        buildJsonObject { for (key in catalog.keys) put(key, catalog.word(key)) }.toString()
}
