import Foundation

/// The report of a finished performance test, `neutrino-path-test-<date>.json`: each path's kind and numbers, the
/// versions and systems, and the day; no address, port, hub id, device or account name.
struct HubTestReport {
    /// The test.
    let test: HubTest

    /// The hub's paths, for each one's node, link and IP version.
    let paths: [HubPath]

    /// This app's version.
    let clientVersion: String

    /// This phone's architecture, as the hub names architectures.
    let clientArch: String

    /// What the hub's welcome named, `neutrino_hub/<version>`.
    let hubSoftware: String

    /// The hub's system, as its welcome names it; empty when it named none.
    let hubOs: String

    /// The test's day, `YYYY-MM-DD`, in the local zone.
    ///
    /// - Parameter timeZone: The zone the day is read in.
    /// - Returns: The day.
    func date(in timeZone: TimeZone = .current) -> String {
        HubUsage.day(of: test.finishedAt, in: timeZone)
    }

    /// The report's file name.
    ///
    /// - Parameter timeZone: The zone the day is read in.
    /// - Returns: `neutrino-path-test-<date>.json`.
    func fileName(in timeZone: TimeZone = .current) -> String {
        HubDetails.reportFilePrefix + date(in: timeZone) + ".json"
    }

    /// The report as one JSON value.
    ///
    /// - Parameter timeZone: The zone the day is read in.
    /// - Returns: The document.
    func document(in timeZone: TimeZone = .current) -> JSONValue {
        let hubVersion = hubSoftware.split(separator: "/").last.map(String.init) ?? ""
        return .object([
            "format": .string(HubDetails.reportFormat),
            "date": .string(date(in: timeZone)),
            "client": .object([
                "version": .string(clientVersion), "os": .string(Client.platformOs), "arch": .string(clientArch),
            ]),
            "hub": .object(["version": .string(hubVersion), "os": .string(hubOs)]),
            "test": .object([
                "traffic_mb": .int(test.trafficMb),
                "round_trip_timeout_ms": .int(Int(test.roundTripTimeoutMs)),
                "idle_round_trips": .int(HubDetails.idleRoundTrips),
                "load_seconds": .int(Int(HubDetails.loadSeconds)),
                "is_reach_only": .bool(test.isReachOnly),
            ]),
            "paths": .array(test.paths.map(entry)),
        ])
    }

    /// The report as the file holds it.
    ///
    /// - Parameter timeZone: The zone the day is read in.
    /// - Returns: The UTF-8 bytes, indented, keys sorted.
    func data(in timeZone: TimeZone = .current) -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
        return (try? encoder.encode(document(in: timeZone))) ?? Data()
    }

    private func entry(_ tested: HubTestPath) -> JSONValue {
        let kind = paths.first { $0.path == tested.path }
        var fields: [String: JSONValue] = ["path": .string(tested.path), "result": .string(tested.result)]
        if let provider = HubDetails.frpProviders[tested.path] {
            fields["provider"] = .string(provider)
            fields["node"] = .string(kind?.node ?? "")
        }
        if HubDetails.overlayPaths.contains(tested.path), let link = kind?.link, !link.isEmpty {
            fields["link"] = .string(link)
        }
        if HubDetails.addressPaths.contains(tested.path), let version = kind?.ipVersion, version != 0 {
            fields["ip_version"] = .int(version)
        }
        fields["handshake_ms"] = number(tested.handshakeMs)
        guard tested.isMeasured else { return .object(fields) }
        fields["rtt_p50_ms"] = number(tested.rttP50Ms)
        fields["rtt_p95_ms"] = number(tested.rttP95Ms)
        fields["rtt_p99_ms"] = number(tested.rttP99Ms)
        fields["jitter_ms"] = number(tested.jitterMs)
        fields["timeout_pct"] = number(tested.timeoutPct)
        fields["down_mbps"] = number(tested.downMbps)
        fields["up_mbps"] = number(tested.upMbps)
        fields["down_loss_pct"] = number(tested.downLossPct)
        fields["up_loss_pct"] = number(tested.upLossPct)
        fields["loaded_rtt_p95_ms"] = .object([
            "idle": number(tested.loadedIdleMs),
            "download": number(tested.loadedDownloadMs),
            "upload": number(tested.loadedUploadMs),
        ])
        return .object(fields)
    }

    private func number(_ value: Double?) -> JSONValue {
        value.map { .double($0) } ?? .null
    }
}
