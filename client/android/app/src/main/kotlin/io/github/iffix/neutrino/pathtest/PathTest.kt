package io.github.iffix.neutrino.pathtest

/**
 * A finished performance test of one hub: the state document's `test`.
 *
 * @property trafficMb The traffic chosen per path, in MB; 0 for a reach-only test.
 * @property roundTripTimeoutMs How long a round trip waited for its pong.
 * @property startedAt When it started, in seconds since the epoch.
 * @property finishedAt When it finished.
 * @property isReachOnly Whether the hub was out of reach and each path's handshake alone ran.
 * @property paths One per path tested, in rank order.
 */
data class PathTest(
    val trafficMb: Int,
    val roundTripTimeoutMs: Long,
    val startedAt: Double,
    val finishedAt: Double,
    val isReachOnly: Boolean,
    val paths: List<PathTestPath>,
)
