import XCTest

@testable import Neutrino

final class DetailsTextTests: XCTestCase {
    private let words = WordCatalog.load(language: "en", bundle: Bundle(for: ClientCore.self))

    func testNumbersBytesAndRoundTripsAreWrittenAsTheDesktopWritesThem() {
        XCTAssertEqual(DetailsText.number(nil), "—")
        XCTAssertEqual(DetailsText.number(2.6), "2.6")
        XCTAssertEqual(DetailsText.number(3), "3")
        XCTAssertEqual(DetailsText.number(9.96), "10")
        XCTAssertEqual(DetailsText.number(812.4), "812")
        XCTAssertEqual(DetailsText.unit(44, "ms"), "44 ms")
        XCTAssertEqual(DetailsText.unit(nil, "ms"), "—")
        XCTAssertEqual(DetailsText.rtt(.infinity, limit: 3000), "> 3000")
        XCTAssertEqual(DetailsText.rtt(nil, limit: 3000), "—")
        XCTAssertEqual(DetailsText.rttUnit(nil, limit: 3000), "—")
        XCTAssertEqual(DetailsText.rttUnit(.infinity, limit: 3000), "> 3000 ms")
        XCTAssertEqual(DetailsText.rttUnit(63, limit: 3000), "63 ms")
        XCTAssertEqual(DetailsText.bytes(999), "999 B")
        XCTAssertEqual(DetailsText.bytes(1000), "1 KB")
        XCTAssertEqual(DetailsText.bytes(4_120_000_000), "4.1 GB")
        XCTAssertEqual(DetailsText.bytes(182_400_000), "182 MB")
    }

    func testTimesAreWrittenInTheirLargestUnits() {
        XCTAssertEqual(DetailsText.duration(11_520, words: words), "3 h 12 min")
        XCTAssertEqual(DetailsText.duration(65, words: words), "1 min 5 s")
        XCTAssertEqual(DetailsText.duration(120, words: words), "2 min")
        XCTAssertEqual(DetailsText.duration(7, words: words), "7 s")
        XCTAssertEqual(DetailsText.ago(30, words: words), "just now")
        XCTAssertEqual(DetailsText.ago(7200, words: words), "2 h ago")
    }

    func testAPathIsNamedWithItsNodeItsLinkOrItsIpVersion() {
        let paths = [
            HubPath(path: "direct", address: "203.0.113.7:8443", ipVersion: 4),
            HubPath(path: "netbird", address: "100.92.14.3:8443", link: "p2p"),
            HubPath(path: "sakurafrp", address: "frp-sh.example.net:38443", node: "Shanghai 3"),
            HubPath(path: "lan", address: "192.168.1.1:8443"),
        ]
        XCTAssertEqual(DetailsText.pathTitle("direct", paths: paths, words: words), "Direct · IPv4")
        XCTAssertEqual(DetailsText.pathTitle("netbird", paths: paths, words: words), "NetBird · peer to peer")
        XCTAssertEqual(DetailsText.pathTitle("sakurafrp", paths: paths, words: words), "SakuraFrp · Shanghai 3")
        XCTAssertEqual(DetailsText.pathTitle("lan", paths: paths, words: words), "LAN")
        XCTAssertEqual(DetailsText.pathWord("elsewhere", words: words), "elsewhere")
    }

    func testTodaysUsageHasEveryFeatureEachAppAndOnlyThePathsThatCarriedAny() {
        let usage = HubUsage(
            day: "2026-12-09", features: ["apps": 1_237_000_000, "files": 2_000],
            apps: [
                HubAppUsage(name: "Gitea", machine: "nmxrel", bytes: 820_000_000),
                HubAppUsage(name: "Wiki", machine: "", bytes: 1_000),
            ],
            paths: ["direct": 5_000, "lan": 9_000, "netbird": 0])
        let features = DetailsText.usageRows(usage, view: "feature", words: words)
        XCTAssertEqual(features.map(\.label), HubDetails.usageFeatures.map { words.word("ui.feature.\($0)") })
        XCTAssertEqual(features.first?.text, "1.2 GB")
        XCTAssertEqual(features.last?.value, 0)
        let apps = DetailsText.usageRows(usage, view: HubDetails.usageViewApp, words: words)
        XCTAssertEqual(apps.map(\.label), ["Gitea · nmxrel", "Wiki"])
        let paths = DetailsText.usageRows(usage, view: HubDetails.usageViewPath, words: words)
        XCTAssertEqual(paths.map(\.label), ["LAN", "Direct"])
        XCTAssertEqual(paths.map(\.text), ["9 KB", "5 KB"])
    }

    func testResultsAndGradesTakeTheStatusDots() {
        XCTAssertEqual(DetailsText.resultTone(HubDetails.resultWon), .ok)
        XCTAssertEqual(DetailsText.resultTone(HubDetails.resultClosed), .ok)
        XCTAssertEqual(DetailsText.resultTone(HubDetails.resultNoAnswer), .bad)
        XCTAssertEqual(DetailsText.resultTone(HubDetails.resultRefused), .bad)
        XCTAssertEqual(DetailsText.resultTone(HubDetails.resultOverlayOff), .wait)
        XCTAssertEqual(DetailsText.resultTone(HubDetails.resultSwitchedOff), .off)
        XCTAssertEqual(DetailsText.gradeTone(.usable), .wait)
        XCTAssertEqual(DetailsText.measure(.loaded(.infinity), limit: 3000, words: words), "loaded > 3000 ms")
        XCTAssertEqual(DetailsText.measure(.idleP95(44), limit: 3000, words: words), "p95 44 ms")
        XCTAssertEqual(DetailsText.measure(.down(94), limit: 3000, words: words), "94 Mbit/s")
    }
}
