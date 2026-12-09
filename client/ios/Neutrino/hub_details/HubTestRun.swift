import Foundation

/// The performance test that runs on a hub: `hubs[].test_run`.
struct HubTestRun: Equatable {
    /// The traffic chosen per path, in MB.
    var trafficMb: Int

    /// When it started, in wall seconds.
    var startedAt: Double

    /// Whether it checks only whether each path connects.
    var isReachOnly: Bool

    /// Each path to test, in rank order, with the step it is in.
    var paths: [HubTestRunPath]
}
