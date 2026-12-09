import SwiftUI

/// One row of a chart: a path's word, its marks on the chart's scale, and what a tap on it shows.
struct PlotRow {
    /// The path's word.
    let label: String

    /// The marks, drawn in their order.
    let marks: [PlotMark]

    /// One tooltip line per series of the row.
    let tip: [ChartTipLine]
}
