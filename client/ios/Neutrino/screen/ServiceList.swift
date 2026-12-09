import SwiftUI

/// A service page's body: every connected hub's entries of one type in one card, and one sentence when there is
/// nothing to show. A hub that is not connected has no row; the Hubs page alone shows it.
struct ServiceList<Row: View>: View {
    private let hubs: [HubView]
    private let type: String
    private let emptyKey: String
    private let row: (HubView, ChannelServiceEntry, Bool) -> Row

    @Environment(\.words) private var words

    /// List one type of entry.
    ///
    /// - Parameters:
    ///   - hubs: Every hub joined.
    ///   - type: The service type.
    ///   - emptyKey: The catalog key of the sentence for no entry.
    ///   - row: One entry's row, given its hub, the entry, and whether a divider follows it.
    init(
        hubs: [HubView], type: String, emptyKey: String,
        @ViewBuilder row: @escaping (HubView, ChannelServiceEntry, Bool) -> Row
    ) {
        self.hubs = hubs
        self.type = type
        self.emptyKey = emptyKey
        self.row = row
    }

    var body: some View {
        let entries = hubs.flatMap { hub in hub.services(of: type).map { ServiceListItem(hub: hub, entry: $0) } }
        ScrollView {
            VStack(spacing: 16) {
                SurfaceCard {
                    if hubs.isEmpty {
                        FeatureRow {
                            RowText(text: words.word("ui.services_wait_join"))
                        } actions: {
                            EmptyView()
                        }
                    } else if entries.isEmpty {
                        FeatureRow {
                            RowText(text: words.word(emptyKey))
                        } actions: {
                            EmptyView()
                        }
                    } else {
                        ForEach(Array(entries.enumerated()), id: \.element.id) { index, item in
                            row(item.hub, item.entry, index < entries.count - 1)
                        }
                    }
                }
            }
            .padding(16)
        }
    }
}
