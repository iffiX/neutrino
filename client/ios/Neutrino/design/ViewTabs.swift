import SwiftUI

/// A row of tabs over one view chosen of several, as the panel's AI tools tabs: the words over a faint rule, the
/// chosen one in the text colour over a 2-point accent line, the others muted.
struct ViewTabs: View {
    /// Each tab's key and its words, in order.
    let tabs: [(key: String, label: String)]

    /// The chosen tab's key.
    @Binding var chosen: String

    @Environment(\.palette) private var palette

    var body: some View {
        HStack(spacing: 0) {
            ForEach(tabs, id: \.key) { tab in
                let isOn = tab.key == chosen
                Button {
                    chosen = tab.key
                } label: {
                    Text(tab.label)
                        .font(.system(size: 13, weight: .medium))
                        .foregroundColor(isOn ? palette.text : palette.textMuted)
                        .padding(.horizontal, 14)
                        .padding(.vertical, 8)
                        .overlay(alignment: .bottom) {
                            Rectangle().fill(isOn ? palette.accent : Color.clear).frame(height: 2)
                        }
                }
                .buttonStyle(.plain)
                .accessibilityAddTraits(isOn ? .isSelected : [])
            }
            Spacer(minLength: 0)
        }
        .overlay(alignment: .bottom) { Rectangle().fill(palette.border).frame(height: 1) }
    }
}
