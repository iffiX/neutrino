import Foundation

/// What one direction of a performance test moved: the bytes, the time, the sender's TCP counters, and the round
/// trips that went on beside it.
struct HubBenchResult: Equatable {
    /// The bytes moved.
    let bytes: Int64

    /// The time spent, in seconds.
    let seconds: Double

    /// The segments, or bytes, the sender sent: the hub for the download, this phone for the upload.
    let sent: Int64

    /// Those the sender sent again.
    let retransmitted: Int64

    /// The round trips beside the stream, in milliseconds; nil for a timeout.
    let roundTrips: [Double?]
}
