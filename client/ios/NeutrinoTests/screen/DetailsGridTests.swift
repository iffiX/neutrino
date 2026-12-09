import XCTest

@testable import Neutrino

final class DetailsGridTests: XCTestCase {
    private let words = WordCatalog.load(language: "en", bundle: Bundle(for: ClientCore.self))

    private let paths = [
        HubPath(path: "lan", address: "192.168.1.1:8443", ipVersion: 4),
        HubPath(path: "ssh_relay", address: "relay.example.net:7022"),
    ]

    private func measured(_ path: String, p99: Double?, down: Double, loadedDown: Double?) -> HubTestPath {
        var tested = HubTestPath(path: path, result: HubDetails.resultClosed, handshakeMs: 180)
        tested.isMeasured = true
        tested.rttP50Ms = 142
        tested.rttP95Ms = 198
        tested.rttP99Ms = p99
        tested.timeoutPct = 3
        tested.downMbps = down
        tested.upMbps = 6.2
        tested.loadedIdleMs = 198
        tested.loadedDownloadMs = loadedDown
        tested.loadedUploadMs = 510
        return tested
    }

    func testThePathsTableHasTheAddressUnderThePathTheResultAndTheHandshake() {
        let grid = DetailsGrid.results(
            [
                (path: "lan", result: HubDetails.resultWon, handshakeMs: 3),
                (path: "ssh_relay", result: "", handshakeMs: nil),
            ],
            paths: paths, words: words)
        XCTAssertEqual(grid.columns.map(\.isNumber), [false, false, true])
        XCTAssertEqual(grid.rows[0][0].kind, .path(title: "LAN", address: "192.168.1.1:8443"))
        XCTAssertEqual(grid.rows[0][1].kind, .result(HubDetails.resultWon))
        XCTAssertEqual(grid.rows[0][2].kind, .text("3 ms"))
        XCTAssertEqual(grid.rows[1][2].kind, .text("—"))
    }

    func testTheSummaryHoldsThirteenColumnsAndAFailedOrSilentPathReadsAcross() {
        var silent = HubTestPath(path: "lan", result: HubDetails.resultClosed, handshakeMs: 3)
        silent.isMeasured = true
        silent.timeoutPct = 100
        let test = HubTest(
            trafficMb: 10, startedAt: 0, finishedAt: 100, isReachOnly: false,
            paths: [
                measured("ssh_relay", p99: nil, down: 11, loadedDown: 690),
                HubTestPath(path: "netbird", result: HubDetails.resultRefused), silent,
            ])
        let grid = DetailsGrid.summary(test, paths: paths, words: words)
        XCTAssertEqual(grid.columns.count, 13)
        XCTAssertEqual(grid.columns[1].unit, "ms")
        XCTAssertEqual(grid.columns[9].title, "Down loss")
        let full = grid.rows[0]
        XCTAssertEqual(full.count, 13)
        XCTAssertEqual(full[4].kind, .text("> 3000"))
        XCTAssertEqual(full[6].kind, .text("3"))
        XCTAssertEqual(full[7].kind, .text("11"))
        XCTAssertEqual(grid.rows[1].map(\.span), [1, 12])
        XCTAssertEqual(grid.rows[1][1].kind, .result(HubDetails.resultRefused))
        XCTAssertEqual(grid.rows[2].map(\.span), [1, 1, 11])
        XCTAssertEqual(grid.rows[2][2].kind, .text("All timed out"))
        XCTAssertTrue(test.paths.filter(\.isCharted).map(\.path) == ["ssh_relay"])
    }

    func testWhatItSuitsGradesEachUseWithTheNumberBehindIt() {
        let grid = DetailsGrid.fit(
            [measured("ssh_relay", p99: nil, down: 11, loadedDown: 690)], limit: 3000, words: words)
        XCTAssertEqual(grid.columns.map(\.title), ["Path", "Terminal", "Web apps", "Remote desktop", "Files"])
        XCTAssertEqual(
            grid.rows[0].map(\.kind),
            [
                .text("SSH relay"), .fit(grade: .usable, measure: "p95 198 ms"),
                .fit(grade: .usable, measure: "p95 198 ms"), .fit(grade: .poor, measure: "loaded 690 ms"),
                .fit(grade: .usable, measure: "11 Mbit/s"),
            ])
    }
}
