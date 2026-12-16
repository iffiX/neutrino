import XCTest

@testable import Neutrino

final class HubTestHtmlTests: XCTestCase {
    private let utc = TimeZone(identifier: "UTC") ?? .current

    private let template = """
        <script id="report" type="application/json"><!--report--></script>
        <script id="page" type="application/json"><!--page--></script>
        <script id="words" type="application/json"><!--words--></script>
        """

    private func report(node: String = "Node 1") -> HubTestHtml {
        var hub = HubView(binding: Samples.binding)
        hub.connection = .connected
        hub.reachedThrough = "lan"
        hub.rttMs = 3
        hub.connectedAt = 1_765_270_000
        hub.sessionUpBytes = 1200
        hub.sessionDownBytes = 56_000
        hub.lastRoundAt = 1_765_269_990
        hub.rttHistory = [HubHeartbeat(at: 1_765_270_100, rttMs: 3.5), HubHeartbeat(at: 1_765_270_120, rttMs: nil)]
        hub.usageToday = HubUsage(
            day: "2025-12-09", features: ["apps": 4000],
            apps: [HubAppUsage(name: "Gitea", machine: "nas", bytes: 4000)], paths: ["lan": 4000])
        hub.paths = [
            HubPath(path: "lan", address: "192.168.1.10:8443", ipVersion: 4, result: "won", handshakeMs: 3),
            HubPath(path: "sakurafrp", address: "sakura-node.example.net:23456", node: node, result: "refused"),
        ]
        let test = HubTest(
            trafficMb: 10, startedAt: 1_765_270_000, finishedAt: 1_765_270_160, isReachOnly: false,
            paths: [
                HubTestPath.of(
                    path: "lan",
                    answer: ["result": .string("closed"), "handshake_ms": .int(3), "rtt_p95_ms": .double(2.6)]),
                HubTestPath(path: "sakurafrp", result: HubDetails.resultRefused),
            ])
        hub.test = test
        return HubTestHtml(
            hub: hub,
            report: HubTestReport(
                test: test, paths: hub.paths, clientVersion: "0.7.2", clientArch: "arm64",
                hubSoftware: "neutrino_hub/0.7.2", hubOs: "linux"),
            words: WordCatalog(words: ["ui.test.export_html": "Export HTML", "ui.through.lan": "LAN"]), language: "en")
    }

    private func block(_ html: String, _ id: String) throws -> [String: JSONValue] {
        let opening = "<script id=\"\(id)\" type=\"application/json\">"
        let start = try XCTUnwrap(html.range(of: opening))
        let end = try XCTUnwrap(html.range(of: "</script>", range: start.upperBound..<html.endIndex))
        return try XCTUnwrap(JSONValue.parseObject(String(html[start.upperBound..<end.lowerBound])))
    }

    func testTheFileIsNamedLikeTheJsonReportEndingInHtml() {
        XCTAssertEqual(report().fileName(in: utc), "neutrino-path-test-2025-12-09.html")
        XCTAssertEqual(report().report.fileName(in: utc), "neutrino-path-test-2025-12-09.json")
    }

    func testTheThreeBlocksArePutInAndTheReportIsTheJsonExport() throws {
        let html = report().html(template: template, now: 1_765_270_200, in: utc)
        XCTAssertFalse(html.contains("<!--report-->"))
        XCTAssertFalse(html.contains("<!--page-->"))
        XCTAssertFalse(html.contains("<!--words-->"))
        let exported = try XCTUnwrap(JSONValue.parse(report().report.data(in: utc)).objectValue)
        XCTAssertEqual(try block(html, "report"), exported)
        XCTAssertEqual(try block(html, "words").text("ui.test.export_html"), "Export HTML")
        XCTAssertNil(try block(html, "page")["hub"])
    }

    func testEveryAngleBracketIsEscaped() throws {
        let html = report(node: "</script><b>x</b>").html(template: template, now: 1_765_270_200, in: utc)
        XCTAssertEqual(html.components(separatedBy: "</script>").count, 4)
        XCTAssertFalse(html.contains("<b>"))
        XCTAssertTrue(html.contains("\\u003c/script>\\u003cb>x\\u003c/b>"))
        let tested = try block(html, "report")["paths"]?.arrayValue?.last?.objectValue
        XCTAssertEqual(tested?.text("node"), "</script><b>x</b>")
        let filled = HubTestHtml.fill(template, report: "{\"a\":\"<!--page-->\"}", page: "{}", words: "{}")
        XCTAssertEqual(try block(filled, "report").text("a"), "<!--page-->")
        XCTAssertEqual(try block(filled, "page"), [:])
    }

    func testThePageHoldsWhatTheDetailsPageShows() throws {
        let page = try XCTUnwrap(report().page(now: 1_765_270_200).objectValue)
        XCTAssertEqual(page.text("language"), "en")
        XCTAssertEqual(page["made_at"]?.doubleValue, 1_765_270_200)
        XCTAssertEqual(page.text("tone"), "ok")
        XCTAssertEqual(page["is_connected"], .bool(true))
        XCTAssertEqual(page.text("reached_through"), "lan")
        XCTAssertEqual(page.number("rtt_ms"), 3)
        XCTAssertEqual(page.number("session_down_bytes"), 56_000)
        XCTAssertEqual(page["last_connected_at"], .null)
        XCTAssertEqual(page["rtt"], .array([.double(3.5), .null]))
        XCTAssertEqual(page.object("usage").object("features").number("apps"), 4000)
        let app = JSONValue.object(["name": .string("Gitea"), "bytes": .int(4000)])
        XCTAssertEqual(page.object("usage")["apps"], .array([app]))
        let paths = (page["paths"]?.arrayValue ?? []).compactMap(\.objectValue)
        XCTAssertEqual(paths.map { $0.text("path") }, ["lan", "sakurafrp"])
        XCTAssertTrue(paths.allSatisfy { $0["address"] == nil })
        XCTAssertEqual(paths.first?.number("ip_version"), 4)
        XCTAssertEqual(paths.last?.text("node"), "Node 1")
        XCTAssertEqual(paths.last?["handshake_ms"], .null)
        XCTAssertEqual(page["test_finished_at"]?.doubleValue, 1_765_270_160)
    }

    func testAHubOutOfReachHasNoUsage() throws {
        var html = report()
        var hub = html.hub
        hub.connection = .waiting
        hub.waitReason = .hubSilent
        html = HubTestHtml(hub: hub, report: html.report, words: html.words, language: "zh-CN")
        let page = try XCTUnwrap(html.page(now: 1_765_270_200).objectValue)
        XCTAssertEqual(page["usage"], .null)
        XCTAssertEqual(page["is_connected"], .bool(false))
        XCTAssertEqual(page.text("language"), "zh-CN")
    }

    func testTheReportNamesNoPlaceOrPerson() throws {
        let base = report()
        var hub = base.hub
        hub.binding.hubName = "Zebrahub"
        hub.binding.name = "Quokkaphone"
        hub.binding.gatewayUrl = "tcp://zebra.example:18443"
        hub.binding.gatewayUrls = ["tcp://zebra.example:18443", "tcp://10.9.8.7:18443"]
        hub.connectedAddress = "10.9.8.7:18443"
        hub.paths = [
            HubPath(path: "lan", address: "10.9.8.7:18443", ipVersion: 4, result: "won", handshakeMs: 3),
            HubPath(path: "direct", address: "zebra.example:18443", result: "refused"),
        ]
        hub.usageToday.apps = [
            HubAppUsage(name: "Gitea", machine: "Quokkabox", bytes: 4000),
            HubAppUsage(name: "Gitea", machine: "Wombatbox", bytes: 100),
        ]
        let words = WordCatalog(words: ["code.join_refused": "Refused by {hub}"])
        for state in [HubConnection.connected, .waiting] {
            hub.connection = state
            hub.waitReason = state == .waiting ? .joinRefused : nil
            hub.waitRefusal = .refusal("join_refused", ["hub": "Zebrahub"])
            let html = HubTestHtml(hub: hub, report: base.report, words: words, language: "en")
                .html(template: template, now: 1_765_270_200, in: utc)
            for name in ["Zebrahub", "Quokkaphone", "zebra.example", "10.9.8.7", "18443", "Quokkabox", "Wombatbox"] {
                XCTAssertFalse(html.contains(name), "\(state) \(name)")
            }
        }
    }

    func testTheAppCarriesTheTemplate() throws {
        let url = try XCTUnwrap(
            Bundle(for: ClientCore.self).url(forResource: HubDetails.reportTemplateName, withExtension: "html"))
        let text = try String(contentsOf: url, encoding: .utf8)
        for token in ["<!--report-->", "<!--page-->", "<!--words-->"] {
            XCTAssertEqual(text.components(separatedBy: token).count, 2, token)
        }
    }
}
