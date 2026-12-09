import Foundation

/// The figure behind a grade of What it suits, as the page writes it beside the grade.
enum HubTestMeasure: Equatable {
    /// The idle p95, in milliseconds; nil past the timeout.
    case idleP95(Double?)
    /// The download, in Mbit/s.
    case down(Double?)
    /// The p95 under download, in milliseconds; nil past the timeout.
    case loaded(Double?)
}
