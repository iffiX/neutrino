package io.github.iffix.neutrino.transport

/**
 * One candidate of a round, as the transport's `round_paths` names it.
 *
 * @property address The address dialled.
 * @property path Its path's word.
 * @property result `won`, `closed`, `refused` or `no_answer`.
 * @property handshakeMs Its handshake in milliseconds, null unless it completed.
 */
data class TransportRoundCandidate(val address: String, val path: String, val result: String, val handshakeMs: Double?)
