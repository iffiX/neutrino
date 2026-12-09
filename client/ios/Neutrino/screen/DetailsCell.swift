import Foundation

/// One cell of a table of a hub's Details page, and the columns it reaches across.
struct DetailsCell: Equatable {
    /// What a cell shows.
    enum Kind: Equatable {
        /// A text.
        case text(String)
        /// A path's words with its address under them.
        case path(title: String, address: String)
        /// What a path did: the dot and the word of the result, and the round winner's tag.
        case result(String)
        /// A grade of What it suits: its dot and its word, then the number behind it.
        case fit(grade: HubTestGrade, measure: String)
    }

    /// What the cell shows.
    let kind: Kind

    /// The columns the cell reaches across.
    var span = 1
}
