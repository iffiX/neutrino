import Foundation

/// One app opened through a hub today, with the bytes it carried: `usage_today.apps[]`.
struct HubAppUsage: Codable, Equatable {
    /// The app's title.
    var name: String

    /// Its machine's name.
    var machine: String

    /// The bytes carried both ways.
    var bytes: Int64
}
