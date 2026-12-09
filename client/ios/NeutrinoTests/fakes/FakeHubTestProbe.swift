import Foundation

@testable import Neutrino

/// A probe a test sets the answers of: every call answers at once, a handshake by its path's answer, a round trip
/// list of tenths of a millisecond, and a bench of 5 MB in 2 s with 1% sent again and one timeout in three.
final class FakeHubTestProbe: HubTestProbe {
    /// The handshake's answer by path; a path not named completes in 5 ms.
    var handshakes: [String: Result<Double, ClientError>] = [:]

    /// The bench's answer by `<path> <direction>`; one not named moves the sample.
    var benches: [String: Result<HubBenchResult, ClientError>] = [:]

    /// Every bench asked, as `<path> <direction> <bytes>`.
    private(set) var benched: [String] = []

    /// Every path whose test connection was closed.
    private(set) var closed: [String] = []

    func handshake(
        bindingId: String, candidate: ChannelCandidate, completion: @escaping (Result<Double, ClientError>) -> Void
    ) {
        completion(handshakes[candidate.path] ?? .success(5))
    }

    func roundTrips(
        bindingId: String, path: String, count: Int, timeoutMs: Double,
        completion: @escaping (Result<[Double?], ClientError>) -> Void
    ) {
        completion(.success((1...count).map { Double($0) / 10 }))
    }

    func bench(
        bindingId: String, path: String, direction: String, bytes: Int64, seconds: Double,
        completion: @escaping (Result<HubBenchResult, ClientError>) -> Void
    ) {
        benched.append("\(path) \(direction) \(bytes)")
        let sample = HubBenchResult(
            bytes: 5_000_000, seconds: 2, sent: 1000, retransmitted: 10, roundTrips: [10, 20, nil])
        completion(benches["\(path) \(direction)"] ?? .success(sample))
    }

    func close(bindingId: String, path: String) {
        closed.append(path)
    }
}
