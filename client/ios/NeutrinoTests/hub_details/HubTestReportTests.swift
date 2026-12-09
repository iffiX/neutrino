import XCTest

@testable import Neutrino

final class HubTestReportTests: XCTestCase {
    private let utc = TimeZone(identifier: "UTC") ?? .current

    private func report() -> HubTestReport {
        let lan = HubTestPath.of(
            path: "lan",
            answer: [
                "result": .string("closed"), "handshake_ms": .int(3), "rtt_p50_ms": .double(1.1),
                "rtt_p95_ms": .double(2.6), "rtt_p99_ms": .double(4.8), "timeout_pct": .int(0),
                "down_mbps": .int(812), "up_mbps": .int(640), "code": .string("none_kept"),
            ])
        let relay = HubTestPath.of(
            path: "ssh_relay",
            answer: [
                "result": .string("closed"), "handshake_ms": .int(180), "rtt_p95_ms": .int(198), "rtt_p99_ms": .null,
            ])
        let test = HubTest(
            trafficMb: 10, startedAt: 1_765_270_000, finishedAt: 1_765_270_160, isReachOnly: false,
            paths: [
                lan, relay, HubTestPath(path: "sakurafrp", result: HubDetails.resultRefused),
                HubTestPath(path: "easytier", result: HubDetails.resultNoAnswer),
            ])
        return HubTestReport(
            test: test,
            paths: [
                HubPath(path: "lan", address: "192.168.1.10:8443", ipVersion: 4),
                HubPath(path: "ssh_relay", address: "relay.example.net:18443"),
                HubPath(path: "sakurafrp", address: "sakura-node.example.net:23456", node: "Node 1"),
                HubPath(path: "easytier", address: "10.144.0.1:8443", link: "p2p"),
            ],
            clientVersion: "0.7.0", clientArch: "arm64", hubSoftware: "neutrino_hub/0.7.0", hubOs: "linux")
    }

    func testTheReportNamesNoAddressPortOrName() {
        let text = String(decoding: report().data(in: utc), as: UTF8.self)
        for secret in ["192.168", "8443", "relay.example", "sakura-node", "10.144", "hub-1", "iPhone", "Home"] {
            XCTAssertFalse(text.contains(secret), secret)
        }
        XCTAssertEqual(report().fileName(in: utc), "neutrino-path-test-2025-12-09.json")
    }

    func testTheReportHoldsTheKindsTheVersionsAndTheNumbers() throws {
        let document = try XCTUnwrap(report().document(in: utc).objectValue)
        XCTAssertEqual(document.text("format"), "neutrino-path-test/1")
        XCTAssertEqual(document.text("date"), "2025-12-09")
        XCTAssertEqual(
            document.object("client"), ["version": .string("0.7.0"), "os": .string("ios"), "arch": .string("arm64")])
        XCTAssertEqual(document.object("hub"), ["version": .string("0.7.0"), "os": .string("linux")])
        XCTAssertEqual(document.object("test").number("idle_round_trips"), 200)
        let paths = (document["paths"]?.arrayValue ?? []).compactMap(\.objectValue)
        XCTAssertEqual(paths.count, 4)
        XCTAssertEqual(paths[0].number("ip_version"), 4)
        XCTAssertEqual(paths[0]["rtt_p50_ms"], .double(1.1))
        XCTAssertNil(paths[0]["code"])
        XCTAssertNil(paths[0]["jitter_ms"])
        XCTAssertEqual(paths[1]["rtt_p99_ms"], .null)
        XCTAssertEqual(paths[2].text("provider"), "SakuraFrp")
        XCTAssertEqual(paths[2].text("node"), "Node 1")
        XCTAssertEqual(Set(paths[2].keys), ["path", "result", "provider", "node", "handshake_ms"])
        XCTAssertEqual(paths[3].text("link"), "p2p")
    }
}
