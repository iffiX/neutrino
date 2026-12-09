package io.github.iffix.neutrino.usage

/**
 * One hub's counted bytes as the state document holds them.
 *
 * @property today Today's usage.
 * @property sessionUpBytes What the live session carried to the hub.
 * @property sessionDownBytes What it carried from the hub.
 */
data class HubUsageLine(val today: HubUsage = HubUsage(), val sessionUpBytes: Long = 0, val sessionDownBytes: Long = 0)
