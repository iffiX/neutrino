import Foundation

/// A hub's last finished performance test: `hubs[].test`.
struct HubTest: Equatable {
    /// The traffic chosen per path, in MB.
    var trafficMb: Int

    /// `RoundTripTimeout`, in milliseconds.
    var roundTripTimeoutMs = HubDetails.roundTripTimeoutMs

    /// When the test started, in wall seconds.
    var startedAt: Double

    /// When it finished, in wall seconds.
    var finishedAt: Double

    /// Whether it checked only whether each path connects, the hub being out of reach.
    var isReachOnly: Bool

    /// One entry per path tested, in rank order.
    var paths: [HubTestPath]
}
