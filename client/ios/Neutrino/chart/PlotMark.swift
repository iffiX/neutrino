import SwiftUI

/// One mark of a chart's row on its scale; a value of nil is a figure past the timeout, drawn at the plot's right
/// edge.
enum PlotMark {
    /// A line between two values, thin, or a wash of the first series' colour.
    case span(from: Double?, to: Double?, isWash: Bool)
    /// A dot at a value.
    case dot(at: Double?, color: Color)
    /// A short upright line at a value.
    case tick(at: Double?, color: Color)

    /// The values the mark stands at, nil for a figure past the timeout.
    var values: [Double?] {
        switch self {
        case .span(let from, let to, _): return [from, to]
        case .dot(let at, _), .tick(let at, _): return [at]
        }
    }
}
