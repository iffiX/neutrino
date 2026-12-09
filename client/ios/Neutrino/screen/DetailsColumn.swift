import Foundation

/// One column of a table of a hub's Details page: its header, the unit under the header, and whether it holds
/// numbers, which stand at its right.
struct DetailsColumn: Equatable {
    /// The header.
    let title: String

    /// The unit under the header, empty for none.
    var unit = ""

    /// Whether the column holds numbers.
    var isNumber = false
}
