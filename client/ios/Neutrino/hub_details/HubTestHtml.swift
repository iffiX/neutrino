import Foundation

/// The report Export HTML saves: the desktop client's `report.html` with its three blocks filled in, the report
/// Export JSON writes, what the Details page shows beside it, and the words the page shows it in.
struct HubTestHtml {
    /// The hub.
    let hub: HubView

    /// The report Export JSON writes.
    let report: HubTestReport

    /// The words the Details page shows.
    let words: WordCatalog

    /// The page's language, one of `Client.languages`.
    let language: String

    /// The file's name: the report's, ending in `.html`.
    ///
    /// - Parameter timeZone: The zone the day is read in.
    /// - Returns: `neutrino-path-test-<date>.html`.
    func fileName(in timeZone: TimeZone = .current) -> String {
        HubDetails.reportFilePrefix + report.date(in: timeZone) + ".html"
    }

    /// The template with its three blocks filled in.
    ///
    /// - Parameters:
    ///   - template: The text of `report.html`.
    ///   - now: When the report is made, in wall seconds.
    ///   - timeZone: The zone the report's day is read in.
    /// - Returns: The page.
    func html(template: String, now: Double, in timeZone: TimeZone = .current) -> String {
        Self.fill(
            template, report: String(decoding: report.data(in: timeZone), as: UTF8.self),
            page: page(now: now).text, words: JSONValue.object(words.words.mapValues { .string($0) }).text)
    }

    /// What the Details page shows beside the report, as the template's `page` block holds it: no hub name, address,
    /// port, machine name or refusal wording, as the report names none.
    ///
    /// - Parameter now: When the report is made, in wall seconds.
    /// - Returns: The block.
    func page(now: Double) -> JSONValue {
        var shown = hub
        if shown.waitReason == .joinRefused { shown.waitRefusal = nil }
        let tags = HubRowText.tags(shown, words: words)
        let state = tags.isEmpty ? HubRowText.stateLine(shown, words: words, now: now) : tags.joined(separator: " · ")
        let usage = hub.usageToday
        let figure = { (value: Double?) in value.map(JSONValue.double) ?? .null }
        return .object([
            "language": .string(language),
            "made_at": .double(now),
            "state": .string(state),
            "tone": .string("\(HubRowText.tone(hub))"),
            "is_connected": .bool(hub.isConnected),
            "reached_through": .string(hub.reachedThrough),
            "rtt_ms": hub.rttMs.map(JSONValue.int) ?? .null,
            "connected_at": figure(hub.connectedAt),
            "session_up_bytes": .int(Int(hub.sessionUpBytes)),
            "session_down_bytes": .int(Int(hub.sessionDownBytes)),
            "last_connected_at": figure(hub.lastConnectedAt),
            "rtt": .array(hub.rttHistory.map { figure($0.rttMs) }),
            "usage": hub.isConnected
                ? .object([
                    "features": .object(usage.features.mapValues { .int(Int($0)) }),
                    "apps": .array(
                        usage.apps.map {
                            .object(["name": .string($0.name), "bytes": .int(Int($0.bytes))])
                        }),
                    "paths": .object(usage.paths.mapValues { .int(Int($0)) }),
                ]) : .null,
            "paths": .array(
                hub.paths.map {
                    .object([
                        "path": .string($0.path), "node": .string($0.node), "link": .string($0.link),
                        "ip_version": .int($0.ipVersion), "result": .string($0.result),
                        "handshake_ms": figure($0.handshakeMs),
                    ])
                }),
            "last_round_at": figure(hub.lastRoundAt),
            "test_started_at": .double(report.test.startedAt),
            "test_finished_at": .double(report.test.finishedAt),
        ])
    }

    /// The template with each block's JSON in its place, every `<` of the JSON written as `\u003c` so no block
    /// ends its script.
    ///
    /// - Parameters:
    ///   - template: The text of `report.html`.
    ///   - report: The report's JSON.
    ///   - page: The `page` block's JSON.
    ///   - words: The `words` block's JSON.
    /// - Returns: The page.
    static func fill(_ template: String, report: String, page: String, words: String) -> String {
        [("<!--report-->", report), ("<!--page-->", page), ("<!--words-->", words)].reduce(template) { html, block in
            html.replacingOccurrences(of: block.0, with: block.1.replacingOccurrences(of: "<", with: "\\u003c"))
        }
    }
}
