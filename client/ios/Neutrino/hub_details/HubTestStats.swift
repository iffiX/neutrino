import Foundation

/// The figures of a performance test, from its round trips, its bytes and its TCP counters. A round trip is its
/// time in milliseconds, or nil for one that did not come back within `RoundTripTimeout`.
enum HubTestStats {
    /// A nearest-rank percentile over every round trip, a timeout ranked longer than any that came back.
    ///
    /// - Parameters:
    ///   - trips: The round trips.
    ///   - percent: The percentile, such as 95.
    /// - Returns: The round trip at that rank; nil when it falls on a timeout or there is none.
    static func percentile(_ trips: [Double?], _ percent: Double) -> Double? {
        guard !trips.isEmpty else { return nil }
        let answered = trips.compactMap { $0 }.sorted()
        let rank = max(1, Int((percent / 100 * Double(trips.count)).rounded(.up)))
        return rank <= answered.count ? answered[rank - 1] : nil
    }

    /// The jitter: the mean difference between successive round trips that both came back.
    ///
    /// - Parameter trips: The round trips, in the order they went.
    /// - Returns: The mean, in milliseconds; nil when no pair came back.
    static func jitter(_ trips: [Double?]) -> Double? {
        var total = 0.0
        var pairs = 0
        for index in trips.indices.dropFirst() {
            guard let earlier = trips[index - 1], let later = trips[index] else { continue }
            total += abs(later - earlier)
            pairs += 1
        }
        return pairs > 0 ? total / Double(pairs) : nil
    }

    /// The share of the round trips that timed out.
    ///
    /// - Parameter trips: The round trips.
    /// - Returns: The share in percent; 0 when there is none.
    static func timeoutPct(_ trips: [Double?]) -> Double {
        guard !trips.isEmpty else { return 0 }
        return Double(trips.filter { $0 == nil }.count) / Double(trips.count) * 100
    }

    /// A speed from the bytes moved and the time spent.
    ///
    /// - Parameters:
    ///   - bytes: The bytes moved.
    ///   - seconds: The time spent.
    /// - Returns: Mbit/s, 0 at the least.
    static func mbps(bytes: Int64, seconds: Double) -> Double {
        guard seconds > 0, bytes > 0 else { return 0 }
        return Double(bytes) * 8 / seconds / 1_000_000
    }

    /// A direction's loss from its sender's TCP counters.
    ///
    /// - Parameters:
    ///   - sent: The segments, or bytes, the sender sent.
    ///   - retransmitted: Those it sent again.
    /// - Returns: The retransmitted over the sent, in percent; 0 when nothing was sent.
    static func lossPct(sent: Int64, retransmitted: Int64) -> Double {
        guard sent > 0 else { return 0 }
        return Double(max(retransmitted, 0)) / Double(sent) * 100
    }
}
