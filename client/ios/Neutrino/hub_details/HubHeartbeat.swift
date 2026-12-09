import Foundation

/// One heartbeat of the live session: `hubs[].rtt_history[]`.
struct HubHeartbeat: Equatable {
    /// When the `ping` went, in wall seconds.
    let at: Double

    /// The round trip to its `pong`, in milliseconds; nil while no `pong` came, and for good once the next `ping`
    /// went.
    var rttMs: Double?
}
