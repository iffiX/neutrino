package io.github.iffix.neutrino.pathtest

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
data class PathTestPath(
    val path: String,
    val result: String,
    val handshakeMs: Double? = null,
    val isMeasured: Boolean = false,
    val rttP50Ms: Double? = null,
    val rttP95Ms: Double? = null,
    val rttP99Ms: Double? = null,
    val jitterMs: Double? = null,
    val timeoutPct: Double? = null,
    val downMbps: Double? = null,
    val upMbps: Double? = null,
    val downLossPct: Double? = null,
    val upLossPct: Double? = null,
    val loadedRttP95Ms: Map<String, Double?> = emptyMap(),
) {
    /** Whether every idle round trip timed out: the summary says so, and no chart draws the path. */
    val isAllTimedOut: Boolean
        get() = isMeasured && (timeoutPct ?: 0.0) >= 100.0
}
