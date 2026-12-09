import SwiftUI

/// A table of a hub's Details page in a box of its own, which scrolls sideways where the card is too narrow: the
/// headers with their units under them, a rule under the headers and between rows, numbers at the right.
struct DetailsTable: View {
    /// The table.
    let grid: DetailsGrid

    @Environment(\.words) private var words
    @Environment(\.palette) private var palette

    var body: some View {
        ScrollView(.horizontal) {
            Grid(alignment: .leading, horizontalSpacing: 14, verticalSpacing: 0) {
                GridRow {
                    ForEach(Array(grid.columns.enumerated()), id: \.offset) { _, column in
                        header(column).gridColumnAlignment(column.isNumber ? .trailing : .leading)
                    }
                }
                ForEach(Array(grid.rows.enumerated()), id: \.offset) { _, row in
                    Rectangle().fill(palette.border).frame(height: 1).gridCellUnsizedAxes(.horizontal)
                    GridRow {
                        ForEach(Array(row.enumerated()), id: \.offset) { index, cell in
                            content(cell.kind)
                                .padding(.vertical, 8)
                                .gridCellColumns(cell.span)
                                .gridCellAnchor(isNumber(row, index) ? .trailing : .leading)
                        }
                    }
                }
            }
            .font(.system(size: 13).monospacedDigit())
            .lineLimit(1)
            .fixedSize()
        }
    }

    private func isNumber(_ row: [DetailsCell], _ index: Int) -> Bool {
        let column = row.prefix(index).reduce(0) { $0 + $1.span }
        return row[index].span == 1 && grid.columns.indices.contains(column) && grid.columns[column].isNumber
    }

    private func header(_ column: DetailsColumn) -> some View {
        VStack(alignment: column.isNumber ? .trailing : .leading, spacing: 1) {
            Text(column.title).font(.system(size: 12, weight: .medium)).foregroundColor(palette.textMuted)
            if !column.unit.isEmpty {
                Text(column.unit).font(.system(size: 11)).foregroundColor(palette.textFaint)
            }
        }
        .padding(.vertical, 6)
    }

    @ViewBuilder
    private func content(_ kind: DetailsCell.Kind) -> some View {
        switch kind {
        case .text(let text):
            Text(text).foregroundColor(palette.text)
        case .path(let title, let address):
            VStack(alignment: .leading, spacing: 2) {
                Text(title).foregroundColor(palette.text)
                if !address.isEmpty {
                    Text(address).font(.system(size: 11, design: .monospaced)).foregroundColor(palette.textMuted)
                }
            }
        case .result(let result):
            if HubDetails.pathResults.contains(result) {
                HStack(spacing: 6) {
                    StatusDot(tone: DetailsText.resultTone(result))
                    Text(words.word("ui.path_result.\(result)")).foregroundColor(palette.text)
                    if result == HubDetails.resultWon { Badge(text: words.word("ui.path_result.won_tag")) }
                }
            } else {
                Text(HubDetails.emptyValue).foregroundColor(palette.text)
            }
        case .fit(let grade, let measure):
            HStack(spacing: 6) {
                StatusDot(tone: DetailsText.gradeTone(grade))
                Text(words.word("ui.test.grade.\(grade.rawValue)")).foregroundColor(palette.text)
                Text(measure).font(.system(size: 11, design: .monospaced)).foregroundColor(palette.textFaint)
            }
        }
    }
}
