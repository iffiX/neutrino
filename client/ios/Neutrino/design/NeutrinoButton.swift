import SwiftUI

/// A button in one of the panel's tiers, its icon before its label: while its job runs it shows a spinner and the
/// job's word, and it is disabled. A disabled button keeps its tier's look at 40 % opacity.
struct NeutrinoButton: View {
    /// The label, or the job's word while it runs.
    let label: String

    /// The SF Symbol before the label, nil for none.
    var systemImage: String?

    /// The tier.
    var tier = ButtonTier.plain

    /// Whether the button's job runs.
    var isBusy = false

    /// Whether the button can act.
    var isEnabled = true

    /// Whether the button is armed: the second press acts.
    var isArmed = false

    /// Whether the button commits its dialog or its card, which gives it the accent's glow while it can act.
    var isCommit = false

    /// What a press does.
    let action: () -> Void

    @Environment(\.palette) private var palette

    var body: some View {
        Button(action: action) {
            HStack(spacing: 6) {
                if isBusy {
                    ProgressView().controlSize(.mini).tint(palette.signalWarn)
                }
                if let systemImage {
                    Image(systemName: systemImage).font(.system(size: 13, weight: .medium))
                }
                Text(label).font(.system(size: 13, weight: .medium)).lineLimit(1)
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 6)
            .foregroundColor(foreground)
            .background {
                if isCommit && isLive {
                    RoundedRectangle(cornerRadius: 6).stroke(palette.accent, lineWidth: 1)
                        .shadow(color: palette.accent.opacity(0.7), radius: 6)
                }
            }
            .background(RoundedRectangle(cornerRadius: 6).fill(fill))
            .overlay(RoundedRectangle(cornerRadius: 6).stroke(stroke, lineWidth: 1))
            .opacity(isLive ? 1 : 0.4)
        }
        .buttonStyle(.plain)
        .disabled(!isLive)
    }

    private var isLive: Bool { isEnabled && !isBusy }

    private var foreground: Color {
        if isArmed { return palette.bg }
        switch tier {
        case .primary: return palette.accent
        case .danger: return palette.error
        case .plain: return palette.text
        case .ghost: return palette.textMuted
        }
    }

    private var fill: Color {
        if isArmed { return palette.error }
        switch tier {
        case .primary: return palette.accentWash
        case .plain: return palette.elevated
        case .danger, .ghost: return .clear
        }
    }

    private var stroke: Color {
        if isArmed { return palette.error }
        switch tier {
        case .primary: return palette.accent
        case .danger: return palette.error
        case .plain: return palette.borderStrong
        case .ghost: return .clear
        }
    }
}
