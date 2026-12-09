import SwiftUI

/// A dialog's title as the grey label of a panel over its rule: the title in small uppercase, and what the dialog
/// acts on beside it in mono in the same grey; the two wrap onto two lines where one is too narrow.
struct DialogTitle: View {
    /// The title.
    let title: String

    /// What the dialog acts on: a hub's name, an app's machine, a desktop's name.
    let subject: String

    @Environment(\.palette) private var palette

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            ViewThatFits(in: .horizontal) {
                HStack(alignment: .firstTextBaseline, spacing: 10) {
                    heading
                    beside
                    Spacer(minLength: 0)
                }
                VStack(alignment: .leading, spacing: 4) {
                    heading
                    beside
                }
            }
            Rectangle().fill(palette.border).frame(height: 1)
        }
    }

    private var heading: some View {
        Text(title)
            .font(.system(size: 11))
            .kerning(0.9)
            .foregroundColor(palette.textMuted)
            .textCase(.uppercase)
            .lineLimit(1)
    }

    private var beside: some View {
        Text(subject)
            .font(.system(size: 11, design: .monospaced))
            .foregroundColor(palette.textMuted)
            .lineLimit(1)
            .truncationMode(.middle)
    }
}
