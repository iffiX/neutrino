import SwiftUI

/// A chart of one row per path: the path's word, then its marks on one log scale, a grid line at each tick and the
/// ticks under the rows. A figure past the timeout stands at the right edge as a hollow dot with an arrow, and the
/// scale then reaches the timeout. A tap on a row shows its tooltip under it; a second tap hides it.
struct PlotChart: View {
    /// The chart's title.
    let title: String

    /// The faint line under the chart: the unit and the scale.
    let note: String

    /// The series, for the legend.
    let series: [PlotSeries]

    /// One row per path.
    let rows: [PlotRow]

    /// The test's timeout in milliseconds, the scale's reach for a figure past it.
    let limit: Double

    /// The chart's key among the page's tooltips.
    let key: String

    /// The key of the tooltip shown on the page, nil for none.
    @Binding var openTip: String?

    @Environment(\.palette) private var palette

    var body: some View {
        let scale = PlotScale(values: values)
        VStack(alignment: .leading, spacing: 8) {
            Text(title).font(.system(size: 13, weight: .semibold)).foregroundColor(palette.text)
            if series.count >= 2 { ChartLegend(series: series) }
            VStack(alignment: .leading, spacing: 0) {
                ForEach(Array(rows.enumerated()), id: \.offset) { _, row in
                    let tipKey = "\(key)/\(row.label)"
                    HStack(spacing: 10) {
                        Text(row.label)
                            .font(.system(size: 12))
                            .foregroundColor(palette.textMuted)
                            .lineLimit(1)
                            .frame(width: HubDetails.chartLabelWidth, alignment: .trailing)
                        track(row, scale).frame(height: 30)
                    }
                    .contentShape(Rectangle())
                    .onTapGesture { openTip = openTip == tipKey ? nil : tipKey }
                    if openTip == tipKey {
                        ChartTip(title: row.label, lines: row.tip).padding(.leading, HubDetails.chartLabelWidth + 10)
                    }
                }
                axis(scale)
            }
            if !note.isEmpty {
                Text(note).font(.system(size: 12)).foregroundColor(palette.textFaint)
            }
        }
    }

    private var values: [Double] {
        let all = rows.flatMap { $0.marks.flatMap(\.values) }
        let isBeyond = all.contains { $0.isInfinite }
        return all.filter(\.isFinite) + (isBeyond ? [limit] : [])
    }

    private func track(_ row: PlotRow, _ scale: PlotScale) -> some View {
        GeometryReader { geometry in
            let width = Double(geometry.size.width)
            let middle = Double(geometry.size.height) / 2
            let place: (Double) -> Double = { value in value.isInfinite ? width : scale.at(value) * width }
            ZStack(alignment: .topLeading) {
                ForEach(Array(scale.ticks.enumerated()), id: \.offset) { _, tick in
                    Rectangle().fill(palette.border).frame(width: 1).position(x: scale.at(tick) * width, y: middle)
                }
                ForEach(Array(row.marks.enumerated()), id: \.offset) { _, mark in
                    switch mark {
                    case .span(let from, let to, let isWash):
                        let left = min(place(from), place(to))
                        let right = max(place(from), place(to))
                        Rectangle()
                            .fill(isWash ? palette.series1.opacity(0.35) : palette.textFaint)
                            .frame(width: max(right - left, 0), height: isWash ? 6 : 2)
                            .position(x: (left + right) / 2, y: middle)
                    case .dot(let at, let color):
                        if at.isInfinite {
                            beyond(color).position(x: width - 8, y: middle)
                        } else {
                            dot(color).position(x: scale.at(at) * width, y: middle)
                        }
                    case .tick(let at, let color):
                        Capsule().fill(color).frame(width: 3, height: 14)
                            .position(x: at.isInfinite ? width - 1 : scale.at(at) * width, y: middle)
                    }
                }
            }
        }
    }

    private func dot(_ color: Color) -> some View {
        Circle().fill(color).frame(width: 9, height: 9)
            .background(Circle().fill(palette.surface).frame(width: 13, height: 13))
    }

    private func beyond(_ color: Color) -> some View {
        HStack(spacing: 1) {
            Circle().stroke(color, lineWidth: 2).frame(width: 9, height: 9)
            Image(systemName: "arrowtriangle.right.fill").font(.system(size: 6)).foregroundColor(color)
        }
        .background(Capsule().fill(palette.surface).frame(width: 20, height: 13))
    }

    private func axis(_ scale: PlotScale) -> some View {
        HStack(spacing: 10) {
            Color.clear.frame(width: HubDetails.chartLabelWidth, height: 16)
            GeometryReader { geometry in
                ForEach(Array(scale.ticks.enumerated()), id: \.offset) { _, tick in
                    Text(PlotScale.text(tick))
                        .font(.system(size: 11))
                        .foregroundColor(palette.textFaint)
                        .fixedSize()
                        .position(x: scale.at(tick) * Double(geometry.size.width), y: 8)
                }
            }
            .frame(height: 16)
        }
    }
}
