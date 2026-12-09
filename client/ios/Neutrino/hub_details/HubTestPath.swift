import Foundation

/// One path of a finished performance test: `hubs[].test.paths[]`, its figures as the transport's `path_test`
/// answered them. A figure the test did not measure is absent; a round-trip figure past the timeout is null, which
/// reads as infinity here, longer than any bound. The binding keeps it as one object, `{path, result, ...figures}`.
struct HubTestPath: Codable, Equatable {
    /// The path's word.
    var path: String

    /// `closed` for a path whose handshake completed, else a code of `paths[].result`.
    var result: String

    /// The figures of `HubDetails.figureFields` the answer carried, `handshake_ms` always.
    var figures: [String: JSONValue] = [:]

    /// A path with no figure but its handshake.
    ///
    /// - Parameters:
    ///   - path: The path.
    ///   - result: Its result.
    ///   - handshakeMs: The handshake's time in milliseconds, nil when it did not complete.
    init(path: String, result: String, handshakeMs: Double? = nil) {
        self.path = path
        self.result = result
        figures = ["handshake_ms": handshakeMs.map { .double($0) } ?? .null]
    }

    /// A path from the transport's `path_test` answer.
    ///
    /// - Parameters:
    ///   - path: The path.
    ///   - answer: The answer: the figures, or the result, the handshake and the code of a path that ended early.
    /// - Returns: The path, `no_answer` when the answer names no result.
    static func of(path: String, answer: [String: JSONValue]) -> HubTestPath {
        let result = answer.text("result")
        var tested = HubTestPath(path: path, result: result.isEmpty ? HubDetails.resultNoAnswer : result)
        for field in HubDetails.figureFields {
            if let value = answer[field] { tested.figures[field] = value }
        }
        return tested
    }

    /// Read a path the binding kept.
    ///
    /// - Parameter decoder: The binding's decoder.
    /// - Throws: `DecodingError` when the value is no JSON.
    init(from decoder: Decoder) throws {
        let object = try JSONValue(from: decoder).objectValue ?? [:]
        self = Self.of(path: object.text("path"), answer: object)
    }

    /// Write the path into its binding.
    ///
    /// - Parameter encoder: The binding's encoder.
    /// - Throws: `EncodingError` when the encoder refuses a value.
    func encode(to encoder: Encoder) throws {
        var object = figures
        object["path"] = .string(path)
        object["result"] = .string(result)
        try JSONValue.object(object).encode(to: encoder)
    }

    /// The handshake's time, in milliseconds; nil when it did not complete.
    var handshakeMs: Double? { figures["handshake_ms"]?.doubleValue }

    /// The idle round trips' p50, in milliseconds.
    var rttP50Ms: Double? { Self.roundTrip(figures["rtt_p50_ms"]) }

    /// The idle round trips' p95, in milliseconds.
    var rttP95Ms: Double? { Self.roundTrip(figures["rtt_p95_ms"]) }

    /// The idle round trips' p99, in milliseconds.
    var rttP99Ms: Double? { Self.roundTrip(figures["rtt_p99_ms"]) }

    /// The mean difference between successive idle round trips that both came back.
    var jitterMs: Double? { figures["jitter_ms"]?.doubleValue }

    /// The share of the idle round trips that timed out, in percent.
    var timeoutPct: Double? { figures["timeout_pct"]?.doubleValue }

    /// The download, in Mbit/s.
    var downMbps: Double? { figures["down_mbps"]?.doubleValue }

    /// The upload, in Mbit/s.
    var upMbps: Double? { figures["up_mbps"]?.doubleValue }

    /// The download's loss, the hub's retransmitted over sent, in percent.
    var downLossPct: Double? { figures["down_loss_pct"]?.doubleValue }

    /// The upload's loss, this phone's retransmitted over sent, in percent.
    var upLossPct: Double? { figures["up_loss_pct"]?.doubleValue }

    /// The p95 of the round trips on the quiet connection, in milliseconds.
    var loadedIdleMs: Double? { Self.roundTrip(loaded["idle"]) }

    /// The p95 of the round trips under the download, in milliseconds.
    var loadedDownloadMs: Double? { Self.roundTrip(loaded["download"]) }

    /// The p95 of the round trips under the upload, in milliseconds.
    var loadedUploadMs: Double? { Self.roundTrip(loaded["upload"]) }

    /// Whether every idle round trip timed out.
    var isAllTimedOut: Bool { (timeoutPct ?? 0) >= 100 }

    /// Whether the charts and What it suits draw the path: its handshake completed and not every round trip timed
    /// out.
    var isCharted: Bool { result == HubDetails.resultClosed && !isAllTimedOut }

    private var loaded: [String: JSONValue] { figures.object("loaded_rtt_p95_ms") }

    private static func roundTrip(_ value: JSONValue?) -> Double? {
        guard let value else { return nil }
        return value == .null ? .infinity : value.doubleValue
    }
}
