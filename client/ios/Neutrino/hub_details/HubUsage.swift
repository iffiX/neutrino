import Foundation

/// The bytes carried through one hub on one local day, both directions together: `hubs[].usage_today`.
struct HubUsage: Codable, Equatable {
    /// The local day the counts are of, `YYYY-MM-DD`; empty before the first count.
    var day = ""

    /// The bytes by the feature that opened each stream.
    var features: [String: Int64] = [:]

    /// The bytes by app, one entry per app opened through the hub that day.
    var apps: [HubAppUsage] = []

    /// The bytes by the path the channel was on.
    var paths: [String: Int64] = [:]

    private enum CodingKeys: String, CodingKey {
        case day
        case features
        case apps
        case paths
    }

    /// The counts as they stand on one day: these counts on their own day, else none.
    ///
    /// - Parameter day: The local day, `YYYY-MM-DD`.
    /// - Returns: The counts.
    func on(_ day: String) -> HubUsage {
        self.day == day ? self : HubUsage(day: day)
    }

    /// The counts with some bytes more, counted on one day; counts of an earlier day start again.
    ///
    /// - Parameters:
    ///   - bytes: The bytes.
    ///   - feature: The feature that opened the stream.
    ///   - app: The app's title and its machine's name, nil for a stream of no app.
    ///   - path: The path the channel was on, empty when not known.
    ///   - day: The local day, `YYYY-MM-DD`.
    /// - Returns: The counts.
    func adding(_ bytes: Int64, feature: String, app: (name: String, machine: String)?, path: String, day: String)
        -> HubUsage
    {
        var next = on(day)
        guard bytes > 0 else { return next }
        next.features[feature, default: 0] += bytes
        if !path.isEmpty { next.paths[path, default: 0] += bytes }
        if let app {
            if let index = next.apps.firstIndex(where: { $0.name == app.name && $0.machine == app.machine }) {
                next.apps[index].bytes += bytes
            } else {
                next.apps.append(HubAppUsage(name: app.name, machine: app.machine, bytes: bytes))
            }
        }
        return next
    }

    /// The local day of a moment.
    ///
    /// - Parameters:
    ///   - seconds: The moment, in seconds since 1970.
    ///   - timeZone: The zone the day is read in.
    /// - Returns: `YYYY-MM-DD`.
    static func day(of seconds: Double, in timeZone: TimeZone = .current) -> String {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = timeZone
        let parts = calendar.dateComponents([.year, .month, .day], from: Date(timeIntervalSince1970: seconds))
        return String(format: "%04d-%02d-%02d", parts.year ?? 0, parts.month ?? 0, parts.day ?? 0)
    }
}

extension HubUsage {
    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        day = try container.decodeIfPresent(String.self, forKey: .day) ?? ""
        features = try container.decodeIfPresent([String: Int64].self, forKey: .features) ?? [:]
        apps = try container.decodeIfPresent([HubAppUsage].self, forKey: .apps) ?? []
        paths = try container.decodeIfPresent([String: Int64].self, forKey: .paths) ?? [:]
    }
}
