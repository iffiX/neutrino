import SwiftUI

/// The legend of a chart with two series or more: each series' mark and words.
struct ChartLegend: View {
    /// The series, in their order.
    let series: [PlotSeries]

    @Environment(\.palette) private var palette

    var body: some View {
        FlowRow(spacing: 12, lineSpacing: 4) {
            ForEach(Array(series.enumerated()), id: \.offset) { _, each in
                HStack(spacing: 5) {
                    switch each.shape {
                    case .dot: Circle().fill(each.color).frame(width: 8, height: 8)
                    case .tick: Capsule().fill(each.color).frame(width: 3, height: 12)
                    }
                    Text(each.label).font(.system(size: 12)).foregroundColor(palette.textMuted)
                }
            }
        }
    }
}
