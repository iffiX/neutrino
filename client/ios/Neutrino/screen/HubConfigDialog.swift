import SwiftUI

/// A hub's Configure dialog: its title with the hub's name beside it, then one switch per path the hub has with its
/// address, the last one on held on with its reason, then Cancel and Save. Its frame is lit amber while it differs
/// from what the app holds, and nothing acts before Save. It has no virtual network part.
struct HubConfigDialog: View {
    @ObservedObject var core: ClientCore

    /// The hub.
    let target: HubConfigTarget

    @Environment(\.words) private var words
    @Environment(\.palette) private var palette
    @Environment(\.dismiss) private var dismiss
    @State private var disabled: Set<String> = []
    @State private var isLoaded = false

    var body: some View {
        let hub = core.hubs.first { $0.binding.id == target.id }
        let paths = hub?.paths ?? []
        let isChanged = disabled != Set(hub?.binding.disabledPaths ?? [])
        let onCount = paths.filter { !disabled.contains($0.path) }.count
        ScrollView {
            SurfaceCard(isDirty: isChanged) {
                VStack(alignment: .leading, spacing: 14) {
                    DialogTitle(title: words.word("ui.configure"), subject: hub?.binding.title ?? "")
                    Text(words.word("ui.config.paths").uppercased())
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundColor(palette.textMuted)
                    ForEach(paths, id: \.path) { path in
                        let isOn = !disabled.contains(path.path)
                        line(path, isOn: isOn, isLast: isOn && onCount == 1)
                    }
                    HStack(spacing: 8) {
                        Spacer()
                        NeutrinoButton(label: words.word("ui.cancel"), tier: .ghost) { dismiss() }
                        NeutrinoButton(label: words.word("ui.save"), tier: .primary, isEnabled: isChanged) {
                            core.configureHub(
                                target.id, disabledPaths: HubDetails.pathOrder.filter { disabled.contains($0) })
                            dismiss()
                        }
                    }
                }
                .padding(16)
            }
            .padding(16)
        }
        .background(palette.bg.ignoresSafeArea())
        .presentationDetents([.medium, .large])
        .onAppear(perform: load)
    }

    private func line(_ path: HubPath, isOn: Bool, isLast: Bool) -> some View {
        let word = words.word("ui.through.\(path.path)")
        return VStack(alignment: .leading, spacing: 4) {
            HStack(spacing: 10) {
                Toggle(
                    word,
                    isOn: Binding(
                        get: { isOn },
                        set: { isWanted in
                            if isWanted { disabled.remove(path.path) } else { disabled.insert(path.path) }
                        })
                )
                .labelsHidden()
                .toggleStyle(.switch)
                .tint(palette.accent)
                .disabled(isLast)
                Text(word).font(.system(size: 14)).foregroundColor(palette.text).lineLimit(1)
                Text(path.address)
                    .font(.system(size: 12, design: .monospaced))
                    .foregroundColor(palette.textMuted)
                    .lineLimit(1)
                    .truncationMode(.middle)
                Spacer(minLength: 0)
            }
            if isLast {
                RowText(text: words.word("ui.reason.last_path"), style: .reason)
            }
        }
    }

    private func load() {
        guard !isLoaded else { return }
        isLoaded = true
        disabled = Set(core.hubs.first { $0.binding.id == target.id }?.binding.disabledPaths ?? [])
    }
}
