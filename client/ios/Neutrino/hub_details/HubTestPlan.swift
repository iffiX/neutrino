import Foundation

/// What one press of Start test runs on a hub: the paths in rank order with their candidates, and how the
/// transport measures each.
struct HubTestPlan: Equatable {
    /// The paths, in rank order.
    let paths: [String]

    /// Every candidate of the hub, each with its path.
    let candidates: [ChannelCandidate]

    /// The probe's `hello`, `is_probe: true` in it; nil for a reach-only test and for the live path's test.
    let hello: [String: JSONValue]?

    /// Whether the one path is the live session's: the test of a hub of protocol 4.
    let isLive: Bool

    /// Whether the hub is not connected, so each path's handshake alone is tested.
    let isReachOnly: Bool
}
