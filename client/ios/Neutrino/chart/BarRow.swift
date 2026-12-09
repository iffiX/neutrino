import Foundation

/// One bar of today's usage: its words, its bytes, and the bytes as the bar's end writes them.
struct BarRow {
    /// The feature's, the app's or the path's words.
    let label: String

    /// The bytes.
    let value: Int64

    /// The bytes as written at the bar's end.
    let text: String
}
