import Foundation

/// A table of a hub's Details page: its columns, then its rows of cells.
struct DetailsGrid: Equatable {
    /// The columns.
    let columns: [DetailsColumn]

    /// The rows, each a cell per column but where a cell reaches across several.
    let rows: [[DetailsCell]]

    /// The table of paths and what each did: the path with its address under it, the result, and the handshake.
    ///
    /// - Parameters:
    ///   - results: Per path, what it did and its handshake in milliseconds.
    ///   - paths: The hub's paths, for each path's node, link, IP version and address.
    ///   - words: The catalog.
    /// - Returns: The table.
    static func results(
        _ results: [(path: String, result: String, handshakeMs: Double?)], paths: [HubPath], words: WordCatalog
    ) -> DetailsGrid {
        DetailsGrid(
            columns: [
                DetailsColumn(title: words.word("ui.details.col_path")),
                DetailsColumn(title: words.word("ui.details.col_result")),
                DetailsColumn(title: words.word("ui.details.col_handshake"), isNumber: true),
            ],
            rows: results.map { row in
                let title = DetailsText.pathTitle(row.path, paths: paths, words: words)
                let address = paths.first { $0.path == row.path }?.address ?? ""
                return [
                    DetailsCell(kind: .path(title: title, address: address)),
                    DetailsCell(kind: .result(row.result)),
                    DetailsCell(kind: .text(DetailsText.unit(row.handshakeMs, "ms"))),
                ]
            })
    }

    /// The summary of a full test: every number its charts draw, a row per path. A path whose handshake failed
    /// shows its result across the numbers, and one whose every round trip timed out says so across the numbers
    /// after the handshake.
    ///
    /// - Parameters:
    ///   - test: The finished test.
    ///   - paths: The hub's paths, for each path's node, link or IP version.
    ///   - words: The catalog.
    /// - Returns: The table, of 13 columns.
    static func summary(_ test: HubTest, paths: [HubPath], words: WordCatalog) -> DetailsGrid {
        let limit = test.roundTripTimeoutMs
        let column: (String, String) -> DetailsColumn = { title, unit in
            DetailsColumn(title: title, unit: unit, isNumber: true)
        }
        let columns = [
            DetailsColumn(title: words.word("ui.details.col_path")),
            column(words.word("ui.details.col_handshake"), "ms"),
            column("p50", "ms"), column("p95", "ms"), column("p99", "ms"),
            column(words.word("ui.test.col_jitter"), "ms"), column(words.word("ui.test.col_timeouts"), "%"),
            column(words.word("ui.test.col_down"), "Mbit/s"), column(words.word("ui.test.col_up"), "Mbit/s"),
            column(words.word("ui.test.col_down_loss"), "%"), column(words.word("ui.test.col_up_loss"), "%"),
            column(words.word("ui.test.col_loaded_down"), "ms"), column(words.word("ui.test.col_loaded_up"), "ms"),
        ]
        let rows: [[DetailsCell]] = test.paths.map { path in
            let title = DetailsCell(kind: .text(DetailsText.pathTitle(path.path, paths: paths, words: words)))
            let text: (String) -> DetailsCell = { DetailsCell(kind: .text($0)) }
            let number: (Double?) -> DetailsCell = { text(DetailsText.number($0)) }
            let rtt: (Double?) -> DetailsCell = { value in
                text(path.isMeasured ? DetailsText.rtt(value, limit: limit) : HubDetails.emptyValue)
            }
            if path.result != HubDetails.resultClosed {
                return [title, DetailsCell(kind: .result(path.result), span: columns.count - 1)]
            }
            if path.isAllTimedOut {
                return [
                    title, number(path.handshakeMs),
                    DetailsCell(kind: .text(words.word("ui.test.all_timed_out")), span: columns.count - 2),
                ]
            }
            return [
                title, number(path.handshakeMs), rtt(path.rttP50Ms), rtt(path.rttP95Ms), rtt(path.rttP99Ms),
                number(path.jitterMs), number(path.timeoutPct), number(path.downMbps), number(path.upMbps),
                number(path.downLossPct), number(path.upLossPct), rtt(path.loadedDownloadMs),
                rtt(path.loadedUploadMs),
            ]
        }
        return DetailsGrid(columns: columns, rows: rows)
    }

    /// What it suits: per path, a grade for each use with the number behind it.
    ///
    /// - Parameters:
    ///   - paths: The tested paths the charts draw.
    ///   - limit: The test's timeout, in milliseconds.
    ///   - words: The catalog.
    /// - Returns: The table.
    static func fit(_ paths: [HubTestPath], limit: Double, words: WordCatalog) -> DetailsGrid {
        let cell: (HubTestFit) -> DetailsCell = { fit in
            DetailsCell(
                kind: .fit(grade: fit.grade, measure: DetailsText.measure(fit.measure, limit: limit, words: words)))
        }
        return DetailsGrid(
            columns: [
                "ui.details.col_path", "ui.test.fit_terminal", "ui.test.fit_web", "ui.test.fit_desktop",
                "ui.test.fit_files",
            ]
            .map { DetailsColumn(title: words.word($0)) },
            rows: paths.map { path in
                [
                    DetailsCell(kind: .text(DetailsText.pathWord(path.path, words: words))),
                    cell(.terminal(path)), cell(.web(path)), cell(.desktop(path)), cell(.files(path)),
                ]
            })
    }
}
