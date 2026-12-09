import XCTest

@testable import Neutrino

final class HubTestStatsTests: XCTestCase {
    private let hundred: [Double?] = (1...100).map { Double($0) }

    func testPercentilesAreNearestRank() {
        XCTAssertEqual(HubTestStats.percentile(hundred, 50), 50)
        XCTAssertEqual(HubTestStats.percentile(hundred, 95), 95)
        XCTAssertEqual(HubTestStats.percentile(hundred, 99), 99)
        XCTAssertNil(HubTestStats.percentile([], 50))
    }

    func testATimeoutRanksLastAndAPercentileOnOneIsPastTheTimeout() {
        var trips = hundred
        trips[10] = nil
        trips[20] = nil
        XCTAssertNil(HubTestStats.percentile(trips, 99))
        XCTAssertEqual(HubTestStats.percentile(trips, 95), 97)
        XCTAssertNil(HubTestStats.percentile([nil, nil, 5], 50))
        XCTAssertEqual(HubTestStats.timeoutPct(trips), 2)
    }

    func testJitterTakesOnlyThePairsThatBothCameBack() {
        XCTAssertEqual(HubTestStats.jitter([10, 20, nil, 30, 25]), 7.5)
        XCTAssertNil(HubTestStats.jitter([nil, 5, nil]))
    }

    func testSpeedAndLoss() {
        XCTAssertEqual(HubTestStats.mbps(bytes: 5_000_000, seconds: 4), 10)
        XCTAssertEqual(HubTestStats.mbps(bytes: 0, seconds: 0), 0)
        XCTAssertEqual(HubTestStats.lossPct(sent: 1000, retransmitted: 18), 1.8, accuracy: 1e-9)
        XCTAssertEqual(HubTestStats.lossPct(sent: 0, retransmitted: 5), 0)
    }
}
