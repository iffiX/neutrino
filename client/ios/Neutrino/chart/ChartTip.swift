import SwiftUI

/// What a tap on a chart's row shows, as a hover shows it on the desktop: a title, then one line per series, its
/// value strong.
struct ChartTip: View {
    /// The title: the row's path, app or moment.
    let title: String

    /// One line per series.
    let lines: [ChartTipLine]

    @Environment(\.palette) private var palette

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            if !title.isEmpty {
                Text(title).font(.system(size: 12, weight: .semibold)).foregroundColor(palette.text)
            }
            ForEach(Array(lines.enumerated()), id: \.offset) { _, line in
                HStack(spacing: 6) {
                    Circle().fill(line.color).frame(width: 8, height: 8)
                    Text(line.value).font(.system(size: 12, weight: .semibold)).foregroundColor(palette.text)
                    if !line.label.isEmpty {
                        Text(line.label).font(.system(size: 12)).foregroundColor(palette.textMuted)
                    }
                }
            }
        }
        .padding(.horizontal, 10)
        .padding(.vertical, 8)
        .background(RoundedRectangle(cornerRadius: 8).fill(palette.elevated))
        .overlay(RoundedRectangle(cornerRadius: 8).stroke(palette.borderStrong, lineWidth: 1))
        .fixedSize(horizontal: false, vertical: true)
    }
}
