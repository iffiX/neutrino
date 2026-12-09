import Foundation

/// How well a path suits a use, best first, each worded as `ui.test.grade.<name>`.
enum HubTestGrade: String, CaseIterable {
    /// Within the first bound.
    case good
    /// Within the second bound.
    case usable
    /// Beyond both bounds, or past the timeout.
    case poor

    /// The grade of one figure.
    ///
    /// - Parameters:
    ///   - value: The figure; nil past the timeout.
    ///   - bounds: The bound of good, then of usable.
    ///   - isHigherBetter: Whether a larger figure is better, as a speed is.
    /// - Returns: The grade; poor for a figure past the timeout.
    static func of(_ value: Double?, bounds: [Double], isHigherBetter: Bool) -> HubTestGrade {
        guard let value, bounds.count == 2 else { return .poor }
        let isWithin: (Double) -> Bool = { bound in isHigherBetter ? value >= bound : value <= bound }
        if isWithin(bounds[0]) { return .good }
        if isWithin(bounds[1]) { return .usable }
        return .poor
    }

    /// The place of the grade, 0 the best.
    var rank: Int { Self.allCases.firstIndex(of: self) ?? 0 }
}
