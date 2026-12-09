import SwiftUI

/// Bars of one series from one baseline, the largest first, each row's bytes at its bar's end. A long list has wider
/// words and `HubDetails.usageAppRowsShown` rows in view, the rest scrolling inside it. A tap on a row shows its
/// tooltip under it.
struct BarChart: View {
    /// The bars.
    let rows: [BarRow]

    /// Whether the rows are apps, with wider words and a scroll.
    let isLongList: Bool

    /// The chart's key among the page's tooltips.
    let key: String

    /// The key of the tooltip shown on the page, nil for none.
    @Binding var openTip: String?

    @Environment(\.palette) private var palette

    var body: some View {
        let sorted = rows.sorted { $0.value > $1.value }
        let most = max(sorted.first?.value ?? 1, 1)
        let list = VStack(alignment: .leading, spacing: 0) {
            ForEach(Array(sorted.enumerated()), id: \.offset) { _, row in
                bar(row, most: most)
            }
        }
        if isLongList && sorted.count > HubDetails.usageAppRowsShown {
            ScrollView { list }
                .frame(height: HubDetails.chartRowHeight * Double(HubDetails.usageAppRowsShown))
        } else {
            list
        }
    }

    @ViewBuilder
    private func bar(_ row: BarRow, most: Int64) -> some View {
        let tipKey = "\(key)/\(row.label)"
        let labelWidth = isLongList ? HubDetails.chartLongLabelWidth : HubDetails.chartLabelWidth
        HStack(spacing: 10) {
            Text(row.label)
                .font(.system(size: 12))
                .foregroundColor(palette.textMuted)
                .lineLimit(1)
                .truncationMode(.middle)
                .frame(width: labelWidth, alignment: .trailing)
            GeometryReader { geometry in
                let room = max(Double(geometry.size.width) - HubDetails.barValueRoom, 0)
                HStack(spacing: 6) {
                    if row.value > 0 {
                        RoundedRectangle(cornerRadius: 2)
                            .fill(palette.series1)
                            .frame(width: max(2, room * Double(row.value) / Double(most)), height: 12)
                    }
                    Text(row.text)
                        .font(.system(size: 11, design: .monospaced))
                        .foregroundColor(palette.textMuted)
                        .fixedSize()
                }
                .frame(maxHeight: .infinity)
            }
        }
        .frame(height: HubDetails.chartRowHeight)
        .contentShape(Rectangle())
        .onTapGesture { openTip = openTip == tipKey ? nil : tipKey }
        if openTip == tipKey {
            ChartTip(title: row.label, lines: [ChartTipLine(color: palette.series1, value: row.text, label: "")])
                .padding(.leading, labelWidth + 10)
                .padding(.bottom, 4)
        }
    }
}
