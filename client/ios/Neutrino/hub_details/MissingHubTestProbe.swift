import Foundation

/// The probe of a build whose transport serves no test connection: every call refuses with `transport_missing`.
final class MissingHubTestProbe: HubTestProbe {
    func handshake(
        bindingId: String, candidate: ChannelCandidate, completion: @escaping (Result<Double, ClientError>) -> Void
    ) {
        completion(.failure(.refusal(Transport.codeMissing)))
    }

    func roundTrips(
        bindingId: String, path: String, count: Int, timeoutMs: Double,
        completion: @escaping (Result<[Double?], ClientError>) -> Void
    ) {
        completion(.failure(.refusal(Transport.codeMissing)))
    }

    func bench(
        bindingId: String, path: String, direction: String, bytes: Int64, seconds: Double,
        completion: @escaping (Result<HubBenchResult, ClientError>) -> Void
    ) {
        completion(.failure(.refusal(Transport.codeMissing)))
    }

    func close(bindingId: String, path: String) {}
}
