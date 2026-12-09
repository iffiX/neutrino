import XCTest

@testable import Neutrino

final class HubUsageStoreTests: XCTestCase {
    private let utc = TimeZone(identifier: "UTC") ?? .current
    private var file = URL(fileURLWithPath: NSTemporaryDirectory())

    override func setUp() {
        file = URL(fileURLWithPath: NSTemporaryDirectory()).appendingPathComponent("usage-\(UUID().uuidString).json")
    }

    override func tearDown() {
        try? FileManager.default.removeItem(at: file)
    }

    func testCountsAddByFeatureAppAndPathAndStartAgainOnAnotherDay() {
        var usage = HubUsage().adding(100, feature: "apps", app: ("Gitea", "nmxrel"), path: "lan", day: "2026-12-09")
        usage = usage.adding(50, feature: "apps", app: ("Gitea", "nmxrel"), path: "lan", day: "2026-12-09")
        usage = usage.adding(7, feature: "terminals", app: nil, path: "direct", day: "2026-12-09")
        XCTAssertEqual(usage.features, ["apps": 150, "terminals": 7])
        XCTAssertEqual(usage.apps, [HubAppUsage(name: "Gitea", machine: "nmxrel", bytes: 150)])
        XCTAssertEqual(usage.paths, ["lan": 150, "direct": 7])
        let next = usage.adding(1, feature: "files", app: nil, path: "", day: "2026-12-10")
        XCTAssertEqual(next, HubUsage(day: "2026-12-10", features: ["files": 1]))
        XCTAssertEqual(HubUsage.day(of: 0, in: utc), "1970-01-01")
    }

    func testTheStoreShowsWithinTwoSecondsWritesWithinAMinuteAndReadsBack() {
        let clock = FakeClientClock()
        let store = HubUsageStore(file: file, clock: clock, timeZone: utc)
        var shown = 0
        store.onChange = { shown += 1 }
        store.add(10, bindingId: "b1", feature: "terminals", app: nil, path: "lan")
        store.add(5, bindingId: "b1", feature: "terminals", app: nil, path: "lan")
        XCTAssertEqual(store.usage(of: "b1").features["terminals"], 15)
        XCTAssertFalse(FileManager.default.fileExists(atPath: file.path))
        clock.advance(by: HubDetails.usageShowSeconds)
        XCTAssertEqual(shown, 1)
        clock.advance(by: HubDetails.usageWriteSeconds)
        XCTAssertTrue(FileManager.default.fileExists(atPath: file.path))
        let again = HubUsageStore(file: file, clock: clock, timeZone: utc)
        XCTAssertEqual(again.usage(of: "b1").features["terminals"], 15)
        clock.advance(by: 86_400)
        XCTAssertEqual(again.usage(of: "b1").features, [:])
    }

    func testFlushWritesNowAndForgetDropsTheHub() {
        let clock = FakeClientClock()
        let store = HubUsageStore(file: file, clock: clock, timeZone: utc)
        store.add(10, bindingId: "b1", feature: "files", app: nil, path: "lan")
        store.flush()
        XCTAssertEqual(HubUsageStore(file: file, clock: clock, timeZone: utc).usage(of: "b1").features["files"], 10)
        store.forget("b1")
        XCTAssertEqual(HubUsageStore(file: file, clock: clock, timeZone: utc).usage(of: "b1").features, [:])
    }
}
