import XCTest

@testable import Neutrino

final class HubTesterTests: XCTestCase {
    private var probe = FakeHubTestProbe()
    private var clock = FakeClientClock()

    override func setUp() {
        probe = FakeHubTestProbe()
        clock = FakeClientClock()
    }

    private func hub(isConnected: Bool, _ paths: [HubPath]) -> HubView {
        var hub = HubView(binding: Samples.binding)
        hub.connection = isConnected ? .connected : .waiting
        hub.paths = paths
        return hub
    }

    func testEveryPathSwitchedOnIsTestedInTurnAndAFailedHandshakeIsItsResult() throws {
        probe.handshakes["netbird"] = .failure(.refusal(HubDetails.resultNoAnswer))
        let tester = HubTester(probe: probe, clock: clock)
        tester.start(
            hub: hub(
                isConnected: true,
                [
                    HubPath(path: "lan", address: "192.168.1.1:8443"),
                    HubPath(path: "netbird", address: "100.88.0.1:8443"),
                    HubPath(path: "ssh_relay", address: "relay.example.net:18443", isEnabled: false),
                ]), trafficMb: 10)
        let test = try XCTUnwrap(tester.tests["b1"])
        XCTAssertNil(tester.runs["b1"])
        XCTAssertEqual(test.paths.map(\.path), ["lan", "netbird"])
        XCTAssertEqual(test.paths[1], HubTestPath(path: "netbird", result: HubDetails.resultNoAnswer))
        let lan = test.paths[0]
        XCTAssertEqual(lan.rttP50Ms, 10)
        XCTAssertEqual(lan.timeoutPct, 0)
        XCTAssertEqual(lan.downMbps, 20)
        XCTAssertEqual(lan.downLossPct, 1)
        XCTAssertNil(lan.loadedDownloadMs)
        XCTAssertEqual(probe.benched, ["lan down 5000000", "lan up 5000000"])
        XCTAssertEqual(probe.closed, ["lan"])
    }

    func testBenchBusyEndsTheTestOnTheHubsErrorLineAndKeepsTheLastTest() {
        let tester = HubTester(probe: probe, clock: clock)
        tester.start(hub: hub(isConnected: true, [HubPath(path: "lan", address: "192.168.1.1:8443")]), trafficMb: 10)
        let first = tester.tests["b1"]
        probe.benches["lan up"] = .failure(.refusal("bench_busy", ["retry_after_s": "10"]))
        tester.start(hub: hub(isConnected: true, [HubPath(path: "lan", address: "192.168.1.1:8443")]), trafficMb: 1)
        XCTAssertEqual(tester.errors["b1"]?.code, "bench_busy")
        XCTAssertNil(tester.runs["b1"])
        XCTAssertEqual(tester.tests["b1"], first)
        tester.clearErrors()
        XCTAssertNil(tester.errors["b1"])
    }

    func testAHubNotConnectedGetsTheHandshakeAlone() {
        let tester = HubTester(probe: probe, clock: clock)
        tester.start(hub: hub(isConnected: false, [HubPath(path: "lan", address: "192.168.1.1:8443")]), trafficMb: 10)
        XCTAssertEqual(tester.tests["b1"]?.isReachOnly, true)
        XCTAssertEqual(
            tester.tests["b1"]?.paths, [HubTestPath(path: "lan", result: HubDetails.resultClosed, handshakeMs: 5)])
        XCTAssertEqual(probe.benched, [])
    }

    func testATransportWithNoProbeEndsTheTestWithItsCode() {
        let tester = HubTester(probe: MissingHubTestProbe(), clock: clock)
        tester.start(hub: hub(isConnected: true, [HubPath(path: "lan", address: "192.168.1.1:8443")]), trafficMb: 10)
        XCTAssertEqual(tester.errors["b1"]?.code, Transport.codeMissing)
        XCTAssertNil(tester.tests["b1"])
    }
}
