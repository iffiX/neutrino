import Foundation

/// One path a hub has, as Configure switches it and the Details page shows it: `hubs[].paths[]`.
struct HubPath: Equatable {
    /// The path's word, as `reached_through` names it.
    var path: String

    /// The first candidate address of the path, `host:port`.
    var address: String

    /// A SakuraFrp, OpenFrp or ChmlFrp node's name, empty for any other path.
    var node = ""

    /// `p2p` or `relayed` for NetBird and EasyTier while the engine reports the hub's peer, empty otherwise.
    var link = ""

    /// 4 or 6 for `lan` and `direct` whose address is a literal, 0 otherwise.
    var ipVersion = 0

    /// Whether the path's switch in Configure is on.
    var isEnabled = true

    /// What the path did in the last round, empty before the first.
    var result = ""

    /// How long the path's handshake took in the last round, in milliseconds; nil unless it completed.
    var handshakeMs: Double?
}
