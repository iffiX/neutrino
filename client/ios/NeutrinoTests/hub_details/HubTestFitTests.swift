import XCTest

@testable import Neutrino

final class HubTestFitTests: XCTestCase {
    private func path(p95: Double?, down: Double, loaded: Double?) -> HubTestPath {
        let figure: (Double?) -> JSONValue = { $0.map { .double($0) } ?? .null }
        return HubTestPath.of(
            path: "lan",
            answer: [
                "result": .string("closed"), "handshake_ms": .int(3), "rtt_p95_ms": figure(p95),
                "down_mbps": .double(down), "loaded_rtt_p95_ms": .object(["download": figure(loaded)]),
            ])
    }

    func testEachUseIsGradedByItsBounds() {
        let lan = path(p95: 2.6, down: 812, loaded: 9.5)
        XCTAssertEqual(HubTestFit.terminal(lan).grade, .good)
        XCTAssertEqual(HubTestFit.files(lan), HubTestFit(grade: .good, measure: .down(812)))
        let relay = path(p95: 198, down: 11, loaded: 690)
        XCTAssertEqual(HubTestFit.terminal(relay).grade, .usable)
        XCTAssertEqual(HubTestFit.files(relay).grade, .usable)
    }

    func testAUseOfTwoMeasuresTakesTheWorseTheSecondOnATie() {
        XCTAssertEqual(
            HubTestFit.web(path(p95: 2.6, down: 812, loaded: 9.5)), HubTestFit(grade: .good, measure: .down(812)))
        XCTAssertEqual(
            HubTestFit.web(path(p95: 198, down: 11, loaded: 690)), HubTestFit(grade: .usable, measure: .idleP95(198)))
        XCTAssertEqual(
            HubTestFit.desktop(path(p95: 198, down: 11, loaded: 690)), HubTestFit(grade: .poor, measure: .loaded(690)))
    }

    func testAFigurePastTheTimeoutIsPoor() {
        let lost = path(p95: nil, down: 50, loaded: nil)
        XCTAssertEqual(lost.rttP95Ms, .infinity)
        XCTAssertEqual(HubTestFit.terminal(lost).grade, .poor)
        XCTAssertEqual(HubTestFit.desktop(lost).grade, .poor)
        XCTAssertEqual(HubTestGrade.of(nil, bounds: [1, 2], isHigherBetter: true), .poor)
    }
}
