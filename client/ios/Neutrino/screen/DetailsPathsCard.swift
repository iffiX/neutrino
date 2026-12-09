import SwiftUI

/// The Paths card of a hub's Details: every path the hub has, with what it did in the last round, whose time the
/// title names.
struct DetailsPathsCard: View {
    /// The hub.
    let hub: HubView

    /// The page's language, for the round's time of day.
    let language: String

    @Environment(\.words) private var words
    @Environment(\.palette) private var palette

    var body: some View {
        DetailsCard(words.word("ui.details.paths")) {
            if let at = hub.lastRoundAt {
                Text(words.word("ui.details.last_round", ["time": DetailsText.clock(at, language: language)]))
                    .font(.system(size: 12))
                    .foregroundColor(palette.textFaint)
            }
        } content: {
            DetailsTable(
                grid: .results(
                    hub.paths.map { (path: $0.path, result: $0.result, handshakeMs: $0.handshakeMs) },
                    paths: hub.paths, words: words))
        }
    }
}
