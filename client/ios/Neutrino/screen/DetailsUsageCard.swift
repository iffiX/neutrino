import SwiftUI

/// The Today's usage card of a connected hub's Details: the bytes by feature, by app or by path under three tabs,
/// the largest first.
struct DetailsUsageCard: View {
    /// The hub.
    let hub: HubView

    /// The view shown: `feature`, `app` or `path`.
    @Binding var view: String

    /// The key of the tooltip shown on the page, nil for none.
    @Binding var openTip: String?

    @Environment(\.words) private var words
    @Environment(\.palette) private var palette

    var body: some View {
        DetailsCard(words.word("ui.details.usage")) {
            Text(words.word("ui.details.usage_note")).font(.system(size: 12)).foregroundColor(palette.textFaint)
        } content: {
            ViewTabs(
                tabs: HubDetails.usageViews.map { (key: $0, label: words.word("ui.details.by_\($0)")) },
                chosen: $view)
            BarChart(
                rows: DetailsText.usageRows(hub.usageToday, view: view, words: words),
                isLongList: view == HubDetails.usageViewApp, key: "usage/\(view)", openTip: $openTip)
        }
    }
}
