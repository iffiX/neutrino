package io.github.iffix.neutrino.path_test

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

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
@Serializable
data class PathTest(
    @SerialName("traffic_mb") val trafficMb: Int,
    @SerialName("round_trip_timeout_ms") val roundTripTimeoutMs: Long,
    @SerialName("started_at") val startedAt: Double,
    @SerialName("finished_at") val finishedAt: Double,
    @SerialName("is_reach_only") val isReachOnly: Boolean,
    val paths: List<PathTestPath>,
)
