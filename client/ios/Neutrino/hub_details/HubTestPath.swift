import Foundation

/// One path of a finished performance test: `hubs[].test.paths[]`. A round-trip figure past the timeout is nil; a
/// path whose handshake failed, and every path of a reach-only test, holds its result and its handshake alone.
struct HubTestPath: Equatable {
    /// The path's word.
    var path: String

    /// `closed` for a path whose handshake completed, else a code of `paths[].result`.
    var result: String

    /// The handshake's time, in milliseconds; nil when it did not complete.
    var handshakeMs: Double?

    /// Whether the idle, download and upload steps ran, so every figure below is the test's.
    var isMeasured = false

    /// The idle round trips' p50, in milliseconds; nil past the timeout.
    var rttP50Ms: Double?

    /// The idle round trips' p95, in milliseconds; nil past the timeout.
    var rttP95Ms: Double?

    /// The idle round trips' p99, in milliseconds; nil past the timeout.
    var rttP99Ms: Double?

    /// The mean difference between successive idle round trips that both came back; nil when no pair did.
    var jitterMs: Double?

    /// The share of the idle round trips that timed out, in percent.
    var timeoutPct: Double?

    /// The download, in Mbit/s.
    var downMbps: Double?

    /// The upload, in Mbit/s.
    var upMbps: Double?

    /// The download's loss, the hub's retransmitted over sent, in percent.
    var downLossPct: Double?

    /// The upload's loss, this phone's retransmitted over sent, in percent.
    var upLossPct: Double?

    /// The p95 of the round trips on the quiet connection, in milliseconds; nil past the timeout.
    var loadedIdleMs: Double?

    /// The p95 of the round trips under the download, in milliseconds; nil past the timeout.
    var loadedDownloadMs: Double?

    /// The p95 of the round trips under the upload, in milliseconds; nil past the timeout.
    var loadedUploadMs: Double?

    /// Whether every idle round trip timed out.
    var isAllTimedOut: Bool { isMeasured && (timeoutPct ?? 0) >= 100 }

    /// Whether the charts and What it suits draw the path: its steps ran and not every round trip timed out.
    var isCharted: Bool { isMeasured && result == HubDetails.resultClosed && !isAllTimedOut }
}
