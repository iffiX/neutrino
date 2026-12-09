import SwiftUI

/// A card: one concern of a page, on the surface colour with the plain border, lit amber while it holds an unsaved
/// change. A tap on the card where nothing is in front reaches the page behind it.
struct SurfaceCard<Content: View>: View {
    private let isDirty: Bool
    private let content: Content

    @Environment(\.palette) private var palette

    /// Put content in a card.
    ///
    /// - Parameters:
    ///   - isDirty: Whether the card holds an unsaved change.
    ///   - content: The card's rows.
    init(isDirty: Bool = false, @ViewBuilder content: () -> Content) {
        self.isDirty = isDirty
        self.content = content()
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) { content }
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(RoundedRectangle(cornerRadius: 12).fill(palette.surface).allowsHitTesting(false))
            .overlay(
                RoundedRectangle(cornerRadius: 12).stroke(isDirty ? palette.warn : palette.border, lineWidth: 1)
                    .allowsHitTesting(false))
    }
}
