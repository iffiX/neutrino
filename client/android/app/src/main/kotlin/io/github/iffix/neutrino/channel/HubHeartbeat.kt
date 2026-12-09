package io.github.iffix.neutrino.channel

/**
 * One heartbeat of the live session: an entry of the state document's `rtt_history`.
 *
 * @property at When the `ping` went, in seconds since the epoch.
 * @property rttMs The round trip to its `pong`, in milliseconds; null while no pong came.
 */
data class HubHeartbeat(val at: Double, val rttMs: Double? = null)
