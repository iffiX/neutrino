import Foundation

/// The transport's calls a performance test makes, each path on a test connection of its own that does not
/// replace the live session. A handshake that fails with `no_answer` or `refused` is that path's result; any other
/// code ends the test.
protocol HubTestProbe: AnyObject {
    /// Dial one path and complete the handshake under the binding's key.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - candidate: The path's first candidate.
    ///   - completion: Called with the handshake's time in milliseconds, or the refusal.
    func handshake(
        bindingId: String, candidate: ChannelCandidate, completion: @escaping (Result<Double, ClientError>) -> Void)

    /// Send round trips one after another on the path's test connection.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - path: The path.
    ///   - count: How many.
    ///   - timeoutMs: The longest one is waited for.
    ///   - completion: Called with each round trip in milliseconds, nil for a timeout, or the refusal.
    func roundTrips(
        bindingId: String, path: String, count: Int, timeoutMs: Double,
        completion: @escaping (Result<[Double?], ClientError>) -> Void)

    /// Move bytes on a `bench` stream of the path's test connection, round trips going on beside it.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - path: The path.
    ///   - direction: `down` or `up`.
    ///   - bytes: The most bytes to move.
    ///   - seconds: The longest it runs.
    ///   - completion: Called with what moved, or the refusal, `bench_busy` among them.
    func bench(
        bindingId: String, path: String, direction: String, bytes: Int64, seconds: Double,
        completion: @escaping (Result<HubBenchResult, ClientError>) -> Void)

    /// Close the path's test connection.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - path: The path.
    func close(bindingId: String, path: String)
}
