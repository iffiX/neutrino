import Foundation

/// A hub's last finished performance test: `hubs[].test`, kept with the binding in the same shape.
struct HubTest: Codable, Equatable {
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

    private enum CodingKeys: String, CodingKey {
        case trafficMb = "traffic_mb"
        case roundTripTimeoutMs = "round_trip_timeout_ms"
        case startedAt = "started_at"
        case finishedAt = "finished_at"
        case isReachOnly = "is_reach_only"
        case paths
    }
}
