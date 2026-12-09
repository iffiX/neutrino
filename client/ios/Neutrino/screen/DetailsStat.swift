import SwiftUI

/// One figure of the Connection card: its label, its value, and the unit after it.
struct DetailsStat: View {
    /// What the figure is.
    let label: String

    /// The value.
    let value: String

    /// The unit after the value, empty for none.
    var unit = ""

    @Environment(\.palette) private var palette

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(label).font(.system(size: 12)).foregroundColor(palette.textMuted)
            HStack(alignment: .firstTextBaseline, spacing: 3) {
                Text(value)
                    .font(.system(size: 17, weight: .semibold))
                    .foregroundColor(palette.text)
                    .fixedSize(horizontal: false, vertical: true)
                if !unit.isEmpty {
                    Text(unit).font(.system(size: 12)).foregroundColor(palette.textMuted)
                }
            }
        }
        .padding(12)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(RoundedRectangle(cornerRadius: 10).fill(palette.bg))
        .overlay(RoundedRectangle(cornerRadius: 10).stroke(palette.border, lineWidth: 1))
    }
}
