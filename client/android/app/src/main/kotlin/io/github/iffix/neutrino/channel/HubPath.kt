package io.github.iffix.neutrino.channel

/**
 * One path a hub has, with what it did in the last round: an entry of the state document's `paths[]`.
 *
 * @property path The path's word, as `reached_through` names it.
 * @property address The first candidate address of the path, `host:port`.
 * @property node A SakuraFrp or OpenFrp node's name, empty for any other path.
 * @property link `p2p` or `relayed` for NetBird and EasyTier while the engine reports the hub's peer, empty otherwise.
 * @property ipVersion 4 or 6 for `lan` and `direct`, 0 otherwise.
 * @property isEnabled Whether the path's switch in Configure is on.
 * @property result The path in the last round: `won`, `closed`, `no_answer`, `refused`, `overlay_off`,
 *   `switched_off`, or empty before the first round.
 * @property handshakeMs The path's handshake in that round, in milliseconds; null unless it completed.
 */
data class HubPath(
    val path: String,
    val address: String,
    val node: String = "",
    val link: String = "",
    val ipVersion: Int = 0,
    val isEnabled: Boolean = true,
    val result: String = "",
    val handshakeMs: Double? = null,
)
