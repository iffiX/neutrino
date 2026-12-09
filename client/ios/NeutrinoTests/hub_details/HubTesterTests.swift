import XCTest

@testable import Neutrino

final class HubTesterTests: XCTestCase {
    private var fake = FakeTransport()
    private var clock = FakeClientClock()
    private var transport: ClientTransport?
    private var answers: [String: [String: JSONValue]] = [:]

    private let candidates = [
        ChannelCandidate(address: "tcp://192.168.1.1:8443", path: "lan"),
        ChannelCandidate(address: "tcp://100.88.0.1:8443", path: "netbird"),
        ChannelCandidate(address: "tcp://203.0.113.7:8443", path: "direct"),
    ]

    private let lanAnswer: [String: JSONValue] = [
        "result": .string("closed"), "handshake_ms": .int(3), "rtt_p50_ms": .double(1.1), "rtt_p95_ms": .double(2.6),
        "rtt_p99_ms": .null, "jitter_ms": .double(0.4), "timeout_pct": .double(1.5), "down_mbps": .int(812),
        "up_mbps": .int(640), "down_loss_pct": .int(0), "up_loss_pct": .null,
        "loaded_rtt_p95_ms": .object(["idle": .double(2.6), "download": .double(9.5), "upload": .null]),
    ]

    override func setUp() {
        fake = FakeTransport()
        clock = FakeClientClock()
        answers = [:]
        fake.answer = { [unowned self] line in
            guard line.text("command") == "path_test" else { return [:] }
            let path = (line["candidates"]?.arrayValue?.first?.objectValue).map { $0.text("path") } ?? ""
            return self.answers[path]
        }
        let transport = ClientTransport(library: fake, directory: "/data", dialerOf: { _ in self.fake }, clock: clock)
        transport.start()
        self.transport = transport
    }

    private func plan(
        _ paths: [String], hello: [String: JSONValue]? = ["type": .string("hello"), "is_probe": .bool(true)],
        isLive: Bool = false, isReachOnly: Bool = false
    ) -> HubTestPlan {
        HubTestPlan(paths: paths, candidates: candidates, hello: hello, isLive: isLive, isReachOnly: isReachOnly)
    }

    func testEachPathRunsInTurnWithItsCandidatesTheProbesHelloAndHalfTheTrafficEachWay() throws {
        answers["lan"] = lanAnswer
        answers["netbird"] = [
            "result": .string("no_answer"), "handshake_ms": .null, "code": .string("hub_unreachable"),
            "params": .object([:]),
        ]
        let tester = HubTester(transport: try XCTUnwrap(transport), clock: clock)
        var finished: [String: HubTest] = [:]
        tester.onFinish = { finished[$0] = $1 }
        tester.start(bindingId: "b1", plan: plan(["lan", "netbird"]), trafficMb: 10)
        XCTAssertEqual(tester.runs["b1"]?.paths.map(\.stage), ["handshake", "waiting"])
        XCTAssertTrue(RunLoopWait.until { tester.tests["b1"] != nil })
        XCTAssertEqual(finished["b1"], tester.tests["b1"])
        let sent = fake.sent("path_test")
        XCTAssertEqual(sent.count, 2)
        XCTAssertEqual(sent[0].text("binding"), "b1")
        XCTAssertEqual(
            sent[0]["candidates"],
            .array([.object(["address": .string("tcp://192.168.1.1:8443"), "path": .string("lan")])])
        )
        XCTAssertEqual(sent[0].number("down_bytes"), 5_000_000)
        XCTAssertEqual(sent[0].number("up_bytes"), 5_000_000)
        XCTAssertEqual(sent[0].object("hello")["is_probe"], .bool(true))
        XCTAssertNil(sent[0]["is_live"])
        let test = try XCTUnwrap(tester.tests["b1"])
        XCTAssertNil(tester.runs["b1"])
        XCTAssertEqual(test.paths.map(\.result), ["closed", "no_answer"])
        let lan = test.paths[0]
        XCTAssertEqual(lan.handshakeMs, 3)
        XCTAssertEqual(lan.rttP50Ms, 1.1)
        XCTAssertEqual(lan.rttP99Ms, .infinity)
        XCTAssertNil(lan.upLossPct)
        XCTAssertEqual(lan.downMbps, 812)
        XCTAssertEqual(lan.loadedUploadMs, .infinity)
        XCTAssertTrue(lan.isCharted)
        XCTAssertNil(test.paths[1].handshakeMs)
        XCTAssertNil(test.paths[1].figures["code"])
    }

    func testTheTransportsStepMovesTheRunningPathsBar() throws {
        let tester = HubTester(transport: try XCTUnwrap(transport), clock: clock)
        tester.start(bindingId: "b1", plan: plan(["lan", "netbird"]), trafficMb: 10)
        tester.step("b1", stage: "download", progress: 0.52)
        tester.step("b1", stage: "nothing", progress: 3)
        let run = try XCTUnwrap(tester.runs["b1"])
        XCTAssertEqual(run.paths[0].stage, "download")
        XCTAssertEqual(run.paths[0].progress, 1)
        XCTAssertEqual(run.paths[1].stage, "waiting")
    }

    func testBenchBusyEndsTheTestOnTheHubsErrorLineAndKeepsTheLastTest() throws {
        answers["lan"] = lanAnswer
        let tester = HubTester(transport: try XCTUnwrap(transport), clock: clock)
        tester.start(bindingId: "b1", plan: plan(["lan"]), trafficMb: 10)
        XCTAssertTrue(RunLoopWait.until { tester.tests["b1"] != nil })
        let first = tester.tests["b1"]
        answers["lan"] = [
            "result": .string("closed"), "handshake_ms": .int(3), "code": .string("bench_busy"),
            "params": .object(["retry_after_s": .int(10)]),
        ]
        tester.start(bindingId: "b1", plan: plan(["lan", "netbird"]), trafficMb: 1)
        XCTAssertTrue(RunLoopWait.until { tester.runs["b1"] == nil })
        XCTAssertEqual(tester.errors["b1"]?.code, "bench_busy")
        XCTAssertEqual(tester.tests["b1"], first)
        XCTAssertEqual(fake.sent("path_test").count, 2)
        tester.clearErrors()
        XCTAssertNil(tester.errors["b1"])
    }

    func testReachOnlyHasNoHelloAndAHubOf4TestsLive() throws {
        answers["lan"] = ["result": .string("closed"), "handshake_ms": .int(5)]
        let tester = HubTester(transport: try XCTUnwrap(transport), clock: clock)
        tester.start(bindingId: "b1", plan: plan(["lan"], hello: nil, isReachOnly: true), trafficMb: 10)
        XCTAssertTrue(RunLoopWait.until { tester.tests["b1"] != nil })
        XCTAssertEqual(tester.tests["b1"]?.isReachOnly, true)
        XCTAssertEqual(tester.tests["b1"]?.trafficMb, 0)
        XCTAssertEqual(tester.tests["b1"]?.paths.map(\.result), [HubDetails.resultClosed])
        XCTAssertEqual(tester.tests["b1"]?.paths.first?.handshakeMs, 5)
        XCTAssertEqual(tester.tests["b1"]?.paths.first?.figures.count, 1)
        let reach = try XCTUnwrap(fake.sent("path_test").first)
        XCTAssertNil(reach["hello"])
        XCTAssertEqual(reach.number("down_bytes"), 0)

        tester.start(bindingId: "b1", plan: plan(["lan"], hello: nil, isLive: true), trafficMb: 10)
        XCTAssertTrue(RunLoopWait.until { self.fake.sent("path_test").count == 2 })
        let live = fake.sent("path_test")[1]
        XCTAssertEqual(live["is_live"], .bool(true))
        XCTAssertNil(live["candidates"])
        XCTAssertNil(live["hello"])
    }

    func testAPathTheTransportCouldNotRunIsNoAnswerAndTheTestGoesOn() throws {
        fake.isMissing = true
        let missing = ClientTransport(library: fake, directory: "/data", dialerOf: { _ in self.fake }, clock: clock)
        missing.start()
        let tester = HubTester(transport: missing, clock: clock)
        tester.start(bindingId: "b1", plan: plan(["lan", "netbird"]), trafficMb: 10)
        XCTAssertEqual(tester.tests["b1"]?.paths.map(\.result), ["no_answer", "no_answer"])
        XCTAssertNil(tester.errors["b1"])
    }
}
