import SwiftUI

/// A hub's Details page, also for a hub out of reach: Connection, Today's usage while connected, Paths and the
/// Performance test, one card under another. A tap on a chart shows its tooltip, and a tap anywhere else hides it.
/// Export JSON and Export HTML hand the report to the system's export picker.
struct HubDetailsScreen: View {
    @ObservedObject var core: ClientCore

    /// The hub.
    let hub: HubView

    @State private var openTip: String?
    @State private var usageView = HubDetails.usageViews[0]
    @State private var trafficMb: Int?
    @State private var exported: URL?

    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                DetailsConnectionCard(hub: hub, openTip: $openTip)
                if hub.isConnected {
                    DetailsUsageCard(hub: hub, view: $usageView, openTip: $openTip)
                }
                DetailsPathsCard(hub: hub, language: core.settings.language)
                DetailsTestCard(
                    core: core, hub: hub, language: core.settings.language, trafficMb: $trafficMb,
                    openTip: $openTip, onExport: { exported = core.exportTest(hub.id) },
                    onExportHtml: { exported = core.exportTestHtml(hub.id) })
            }
            .padding(16)
            .contentShape(Rectangle())
            .onTapGesture { openTip = nil }
        }
        .sheet(
            isPresented: Binding(
                get: { exported != nil },
                set: { isShown in
                    if !isShown { done() }
                })
        ) {
            if let url = exported {
                ExportPickerRepresentable(url: url) { done() }
            }
        }
    }

    private func done() {
        guard let url = exported else { return }
        exported = nil
        try? FileManager.default.removeItem(at: url)
    }
}
