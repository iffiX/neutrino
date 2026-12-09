import SwiftUI

/// One line of a chart's tooltip: the series' colour, the value, and the series' words.
struct ChartTipLine: Equatable {
    /// The series' colour.
    let color: Color

    /// The value, with its unit.
    let value: String

    /// The series' words, empty for a chart of one series.
    let label: String
}
