import Foundation

/// One dial of a round, as the transport's `round_paths` names it.
struct TransportRoundCandidate: Equatable {
    /// The address dialled.
    let address: String

    /// The path it reaches the hub by.
    let path: String

    /// `won`, `closed`, `refused` or `no_answer`.
    let result: String

    /// The handshake's time in milliseconds; nil unless the handshake completed.
    let handshakeMs: Double?
}
