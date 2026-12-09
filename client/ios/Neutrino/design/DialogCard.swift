import SwiftUI

/// A dialog in its sheet: a card with the dialog's title, its body, and its buttons at the bottom right, Cancel
/// before the button that acts. The card is as tall as its body, and the body alone scrolls, inside the card, where
/// the sheet is too short for it, so the title and the buttons stay in view. The frame is lit amber while the dialog
/// differs from what it opened on. A tap where nothing is in front reaches what lies behind the sheet's background.
struct DialogCard<Content: View, Buttons: View>: View {
    private let title: String
    private let subject: String
    private let isDirty: Bool
    private let content: Content
    private let buttons: Buttons

    @Environment(\.palette) private var palette
    @State private var bodyHeight: CGFloat = 0

    /// Lay out a dialog.
    ///
    /// - Parameters:
    ///   - title: The dialog's title.
    ///   - subject: What the dialog acts on, beside the title.
    ///   - isDirty: Whether anything in the dialog differs from what it opened on.
    ///   - content: The body.
    ///   - buttons: The buttons, Cancel first.
    init(
        title: String, subject: String, isDirty: Bool = false, @ViewBuilder content: () -> Content,
        @ViewBuilder buttons: () -> Buttons
    ) {
        self.title = title
        self.subject = subject
        self.isDirty = isDirty
        self.content = content()
        self.buttons = buttons()
    }

    var body: some View {
        VStack(spacing: 0) {
            SurfaceCard(isDirty: isDirty) {
                VStack(alignment: .leading, spacing: 14) {
                    DialogTitle(title: title, subject: subject)
                    ScrollView {
                        VStack(alignment: .leading, spacing: 14) { content }
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .background(
                                GeometryReader { geometry in
                                    Color.clear
                                        .onAppear { bodyHeight = geometry.size.height }
                                        .onChange(of: geometry.size.height) { bodyHeight = $0 }
                                })
                    }
                    .frame(maxHeight: bodyHeight > 0 ? bodyHeight : nil)
                    HStack(spacing: 8) {
                        Spacer(minLength: 0)
                        buttons
                    }
                }
                .padding(16)
            }
            Spacer(minLength: 0)
        }
        .padding(16)
        .background(palette.bg.ignoresSafeArea().allowsHitTesting(false))
    }
}
