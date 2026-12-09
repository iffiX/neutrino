import SwiftUI

/// The Connection card of a hub's Details: the hub's dot and state line beside the title; for a connected hub the
/// path, the round trip, how long the session has lasted and its bytes, over the round trip of the last 10 minutes;
/// for a hub out of reach when it was last connected and how. The hub's error line is its row's.
struct DetailsConnectionCard: View {
    /// The hub.
    let hub: HubView

    /// The key of the tooltip shown on the page, nil for none.
    @Binding var openTip: String?

    @Environment(\.words) private var words
    @Environment(\.palette) private var palette

    var body: some View {
        TimelineView(.periodic(from: .now, by: 1)) { context in
            let now = context.date.timeIntervalSince1970
            DetailsCard(words.word("ui.details.connection")) {
                HStack(spacing: 8) {
                    StatusDot(tone: HubRowText.tone(hub))
                    Text(stateLine(now)).font(.system(size: 12)).foregroundColor(palette.textMuted)
                }
            } content: {
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 140), spacing: 10)], spacing: 10) {
                    ForEach(Array(stats(now).enumerated()), id: \.offset) { _, stat in stat }
                }
                if let error = hub.jobError {
                    RowText(text: words.refusal(error), style: .error)
                }
                if hub.isConnected && hub.rttHistory.count > 1 {
                    RttChart(history: hub.rttHistory, now: now, key: "rtt", openTip: $openTip)
                }
            }
        }
    }

    private func stateLine(_ now: Double) -> String {
        let tags = HubRowText.tags(hub, words: words)
        return tags.isEmpty ? HubRowText.stateLine(hub, words: words, now: now) : tags.joined(separator: " · ")
    }

    private func stats(_ now: Double) -> [DetailsStat] {
        let path = { (way: String) in
            way.isEmpty ? HubDetails.emptyValue : DetailsText.pathTitle(way, paths: hub.paths, words: words)
        }
        guard hub.isConnected else {
            return [
                DetailsStat(
                    label: words.word("ui.details.last_connected"),
                    value: hub.lastConnectedAt.map { DetailsText.ago(now - $0, words: words) }
                        ?? words.word("ui.details.never")),
                DetailsStat(label: words.word("ui.details.last_path"), value: path(hub.reachedThrough)),
            ]
        }
        let up = DetailsText.byteParts(hub.sessionUpBytes)
        let down = DetailsText.byteParts(hub.sessionDownBytes)
        return [
            DetailsStat(label: words.word("ui.details.path"), value: path(hub.reachedThrough)),
            DetailsStat(
                label: words.word("ui.details.rtt"), value: DetailsText.number(hub.rttMs.map(Double.init)),
                unit: hub.rttMs == nil ? "" : "ms"),
            DetailsStat(
                label: words.word("ui.details.connected_for"),
                value: hub.connectedAt.map { DetailsText.duration(now - $0, words: words) } ?? HubDetails.emptyValue),
            DetailsStat(label: words.word("ui.details.session_up"), value: up.number, unit: up.unit),
            DetailsStat(label: words.word("ui.details.session_down"), value: down.number, unit: down.unit),
        ]
    }
}
