import SwiftUI

/// A card of a hub's Details page: its title, what stands beside the title, then its content.
struct DetailsCard<Aside: View, Content: View>: View {
    private let title: String
    private let aside: Aside
    private let content: Content

    @Environment(\.palette) private var palette

    /// Lay out a card.
    ///
    /// - Parameters:
    ///   - title: The card's title.
    ///   - aside: What stands beside the title: a state line, a note.
    ///   - content: The card's content.
    init(_ title: String, @ViewBuilder aside: () -> Aside, @ViewBuilder content: () -> Content) {
        self.title = title
        self.aside = aside()
        self.content = content()
    }

    var body: some View {
        SurfaceCard {
            VStack(alignment: .leading, spacing: 14) {
                FlowRow(spacing: 10, lineSpacing: 4) {
                    Text(title).font(.system(size: 15, weight: .semibold)).foregroundColor(palette.text)
                    aside
                }
                content
            }
            .padding(16)
        }
    }
}
