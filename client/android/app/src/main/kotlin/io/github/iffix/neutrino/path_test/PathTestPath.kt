package io.github.iffix.neutrino.path_test

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/**
 * One path of a finished performance test: an entry of the state document's `test.paths[]`.
 *
 * A path whose handshake failed, and every path of a reach-only test, holds its result and its
 * handshake alone, and [isMeasured] is false. A measured path's round-trip figures are null past
 * the test's `RoundTripTimeout`; its speeds and losses are null where the test did not measure them.
 *
 * @property path The path's word.
 * @property result `closed` for a path whose handshake completed, else a code of the round's results.
 * @property handshakeMs The handshake, in milliseconds; null unless it completed.
 * @property isMeasured Whether the steps after the handshake ran.
 * @property rttP50Ms The idle round trips' p50, in milliseconds.
 * @property rttP95Ms Their p95.
 * @property rttP99Ms Their p99.
 * @property jitterMs The mean difference between successive round trips that both came back; null when no pair did.
 * @property timeoutPct The share of the idle round trips that timed out, in percent.
 * @property downMbps The download, in Mbit/s; null when not measured.
 * @property upMbps The upload, in Mbit/s; null when not measured.
 * @property downLossPct The hub's retransmitted over sent during the download, in percent; null when not measured.
 * @property upLossPct This phone's retransmitted over sent during the upload, in percent; null when not measured.
 * @property loadedRttP95Ms The p95 of the round trips `idle`, under `download` and under `upload`: a key absent
 *   where the step did not run, its value null past the timeout.
 */
@Serializable
data class PathTestPath(
    val path: String,
    val result: String,
    @SerialName("handshake_ms") val handshakeMs: Double? = null,
    @SerialName("is_measured") val isMeasured: Boolean = false,
    @SerialName("rtt_p50_ms") val rttP50Ms: Double? = null,
    @SerialName("rtt_p95_ms") val rttP95Ms: Double? = null,
    @SerialName("rtt_p99_ms") val rttP99Ms: Double? = null,
    @SerialName("jitter_ms") val jitterMs: Double? = null,
    @SerialName("timeout_pct") val timeoutPct: Double? = null,
    @SerialName("down_mbps") val downMbps: Double? = null,
    @SerialName("up_mbps") val upMbps: Double? = null,
    @SerialName("down_loss_pct") val downLossPct: Double? = null,
    @SerialName("up_loss_pct") val upLossPct: Double? = null,
    @SerialName("loaded_rtt_p95_ms") val loadedRttP95Ms: Map<String, Double?> = emptyMap(),
) {
    /** Whether every idle round trip timed out: the summary says so, and no chart draws the path. */
    val isAllTimedOut: Boolean
        get() = isMeasured && (timeoutPct ?: 0.0) >= 100.0
}
