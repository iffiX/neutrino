import SwiftUI

/// A dialog's title as a card's, and what the dialog acts on beside it in mono, on the title's baseline; the two
/// wrap onto two lines where one is too narrow.
struct DialogTitle: View {
    /// The title.
    let title: String

    /// What the dialog acts on: a hub's name, a share's name.
    let subject: String

    @Environment(\.palette) private var palette

    var body: some View {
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
    }

    private var heading: some View {
        Text(title).font(.system(size: 15, weight: .semibold)).foregroundColor(palette.text).lineLimit(1)
    }

    private var beside: some View {
        Text(subject).font(.system(size: 12, design: .monospaced)).foregroundColor(palette.textFaint).lineLimit(1)
    }
}
