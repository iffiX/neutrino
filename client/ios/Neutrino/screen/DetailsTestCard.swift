import SwiftUI

/// The Performance test card of a hub's Details: what the test measures, the traffic picker and Start test, a bar
/// per path of a test that runs, then the last test's results. A hub that is not connected gets a reach-only test,
/// with no traffic picker.
struct DetailsTestCard: View {
    @ObservedObject var core: ClientCore

    /// The hub.
    let hub: HubView

    /// The page's language, for the last test's date.
    let language: String

    /// The traffic picked per path in MB, nil before a pick.
    @Binding var trafficMb: Int?

    /// The key of the tooltip shown on the page, nil for none.
    @Binding var openTip: String?

    /// What pressing Export JSON does.
    let onExport: () -> Void

    /// What pressing Export HTML does.
    let onExportHtml: () -> Void

    @Environment(\.words) private var words
    @Environment(\.palette) private var palette

    var body: some View {
        DetailsCard(words.word("ui.test.title")) {
            if let test = hub.test {
                Text(lastTest(test)).font(.system(size: 12)).foregroundColor(palette.textFaint)
            }
        } content: {
            Text(words.word(hub.isConnected ? "ui.test.steps" : "ui.test.reach_only"))
                .font(.system(size: 12))
                .foregroundColor(palette.textMuted)
                .fixedSize(horizontal: false, vertical: true)
            HStack(spacing: 12) {
                Spacer(minLength: 0)
                if hub.isConnected { trafficMenu }
                NeutrinoButton(
                    label: words.word(hub.jobs.isTesting ? "ui.job.testing" : "ui.test.start"), tier: .primary,
                    isBusy: hub.jobs.isTesting,
                    isEnabled: !hub.jobs.isLeaving
                ) { core.startTest(hub.id, trafficMb: hub.isConnected ? traffic : 0) }
            }
            if let run = hub.testRun { progress(run) }
            if let test = hub.test {
                if test.isReachOnly {
                    DetailsTable(
                        grid: .results(
                            test.paths.map { (path: $0.path, result: $0.result, handshakeMs: $0.handshakeMs) },
                            paths: hub.paths, words: words))
                } else {
                    DetailsTestResults(
                        hub: hub, test: test, openTip: $openTip, onExport: onExport, onExportHtml: onExportHtml)
                }
            }
        }
    }

    private var traffic: Int {
        let last = hub.test.map(\.trafficMb).flatMap { HubDetails.testTrafficMb.contains($0) ? $0 : nil }
        return trafficMb ?? last ?? HubDetails.testTrafficDefaultMb
    }

    private var trafficMenu: some View {
        Menu {
            Picker(trafficWord(traffic), selection: Binding(get: { traffic }, set: { trafficMb = $0 })) {
                ForEach(HubDetails.testTrafficMb, id: \.self) { mb in Text(trafficWord(mb)).tag(mb) }
            }
        } label: {
            HStack(spacing: 4) {
                Text(trafficWord(traffic)).font(.system(size: 13)).lineLimit(1)
                Image(systemName: "chevron.up.chevron.down").font(.system(size: 10, weight: .semibold))
            }
            .foregroundColor(hub.jobs.isTesting ? palette.textFaint : palette.accent)
        }
        .tint(palette.accent)
        .disabled(hub.jobs.isTesting)
    }

    private func trafficWord(_ mb: Int) -> String {
        words.word("ui.test.traffic", ["mb": "\(mb)"])
    }

    private func lastTest(_ test: HubTest) -> String {
        words.word(
            "ui.test.last",
            [
                "date": DetailsText.dateTime(test.finishedAt, language: language),
                "count": "\(test.paths.count)",
                "duration": DetailsText.duration(test.finishedAt - test.startedAt, words: words),
            ])
    }

    private func progress(_ run: HubTestRun) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            ForEach(run.paths, id: \.path) { path in
                HStack(spacing: 10) {
                    Text(DetailsText.pathWord(path.path, words: words))
                        .foregroundColor(palette.text)
                        .frame(width: HubDetails.chartLabelWidth, alignment: .leading)
                    GeometryReader { geometry in
                        ZStack(alignment: .leading) {
                            Capsule().fill(palette.elevated)
                            Capsule().fill(palette.accent)
                                .frame(width: Double(geometry.size.width) * min(max(path.progress, 0), 1))
                        }
                    }
                    .frame(height: 6)
                    Text(HubDetails.testStages.contains(path.stage) ? words.word("ui.test.stage.\(path.stage)") : "")
                        .foregroundColor(palette.textMuted)
                        .frame(width: HubDetails.stageWidth, alignment: .leading)
                }
                .font(.system(size: 12))
                .lineLimit(1)
            }
        }
    }
}
