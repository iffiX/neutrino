import Foundation

/// One use's grade of a tested path, with the figure behind it, by the bounds of client.md: a use with two
/// measures takes the worse grade, the second's on a tie.
struct HubTestFit: Equatable {
    /// The grade.
    let grade: HubTestGrade

    /// The figure behind it.
    let measure: HubTestMeasure

    /// Terminal: the idle p95.
    ///
    /// - Parameter path: The tested path.
    /// - Returns: The grade.
    static func terminal(_ path: HubTestPath) -> HubTestFit {
        HubTestFit(
            grade: .of(path.rttP95Ms, bounds: HubDetails.fitTerminalP95Ms, isHigherBetter: false),
            measure: .idleP95(path.rttP95Ms))
    }

    /// Web apps: the idle p95 and the download.
    ///
    /// - Parameter path: The tested path.
    /// - Returns: The worse grade.
    static func web(_ path: HubTestPath) -> HubTestFit {
        worse(
            HubTestFit(
                grade: .of(path.rttP95Ms, bounds: HubDetails.fitWebP95Ms, isHigherBetter: false),
                measure: .idleP95(path.rttP95Ms)),
            HubTestFit(
                grade: .of(path.downMbps, bounds: HubDetails.fitWebDownMbps, isHigherBetter: true),
                measure: .down(path.downMbps)))
    }

    /// Remote desktop: the download and the p95 under download.
    ///
    /// - Parameter path: The tested path.
    /// - Returns: The worse grade.
    static func desktop(_ path: HubTestPath) -> HubTestFit {
        worse(
            HubTestFit(
                grade: .of(path.downMbps, bounds: HubDetails.fitDesktopDownMbps, isHigherBetter: true),
                measure: .down(path.downMbps)),
            HubTestFit(
                grade: .of(path.loadedDownloadMs, bounds: HubDetails.fitDesktopLoadedMs, isHigherBetter: false),
                measure: .loaded(path.loadedDownloadMs)))
    }

    /// Files: the download.
    ///
    /// - Parameter path: The tested path.
    /// - Returns: The grade.
    static func files(_ path: HubTestPath) -> HubTestFit {
        HubTestFit(
            grade: .of(path.downMbps, bounds: HubDetails.fitFilesDownMbps, isHigherBetter: true),
            measure: .down(path.downMbps))
    }

    /// The worse of two grades, the second on a tie.
    ///
    /// - Parameters:
    ///   - first: The first measure's grade.
    ///   - second: The second measure's grade.
    /// - Returns: The worse one.
    static func worse(_ first: HubTestFit, _ second: HubTestFit) -> HubTestFit {
        first.grade.rank > second.grade.rank ? first : second
    }
}
