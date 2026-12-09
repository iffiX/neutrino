import SwiftUI

/// One series of a chart, as its legend names it: its words, its colour, and the mark it draws.
struct PlotSeries {
    /// The shape of a series' mark.
    enum Shape {
        /// A dot.
        case dot
        /// A short upright line.
        case tick
    }

    /// The series' words.
    let label: String

    /// Its colour.
    let color: Color

    /// The mark its values draw.
    let shape: Shape
}
