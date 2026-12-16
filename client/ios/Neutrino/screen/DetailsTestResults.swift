import SwiftUI

/// A full test's results: the summary table; the Speed, Round-trip spread and Round trip under load charts and What
/// it suits, of the paths whose handshake completed and whose round trips did not all time out; then Export JSON and
/// Export HTML.
struct DetailsTestResults: View {
    /// The hub.
    let hub: HubView

    /// The finished test.
    let test: HubTest

    /// The key of the tooltip shown on the page, nil for none.
    @Binding var openTip: String?

    /// What pressing Export JSON does.
    let onExport: () -> Void

    /// What pressing Export HTML does.
    let onExportHtml: () -> Void

    @Environment(\.words) private var words
    @Environment(\.palette) private var palette

    var body: some View {
        let limit = test.roundTripTimeoutMs
        let charted = test.paths.filter(\.isCharted)
        VStack(alignment: .leading, spacing: 18) {
            DetailsTable(grid: .summary(test, paths: hub.paths, words: words))
            if !charted.isEmpty {
                PlotChart(
                    title: words.word("ui.test.speed"), note: words.word("ui.test.speed_note"),
                    series: [
                        PlotSeries(label: words.word("ui.test.col_down"), color: palette.series1, shape: .dot),
                        PlotSeries(label: words.word("ui.test.col_up"), color: palette.series2, shape: .dot),
                    ],
                    rows: charted.map { speedRow($0) }, limit: limit, key: "speed", openTip: $openTip)
                PlotChart(
                    title: words.word("ui.test.spread"), note: words.word("ui.test.spread_note"),
                    series: [
                        PlotSeries(label: "p50", color: palette.series1, shape: .dot),
                        PlotSeries(label: "p95", color: palette.series1, shape: .tick),
                        PlotSeries(label: "p99", color: palette.textMuted, shape: .dot),
                    ],
                    rows: charted.map { spreadRow($0, limit: limit) }, limit: limit, key: "spread", openTip: $openTip)
                PlotChart(
                    title: words.word("ui.test.loaded"), note: words.word("ui.test.loaded_note"),
                    series: [
                        PlotSeries(label: words.word("ui.test.idle"), color: palette.series1, shape: .dot),
                        PlotSeries(label: words.word("ui.test.downloading"), color: palette.series2, shape: .dot),
                        PlotSeries(label: words.word("ui.test.uploading"), color: palette.series3, shape: .dot),
                    ],
                    rows: charted.map { loadedRow($0, limit: limit) }, limit: limit, key: "loaded", openTip: $openTip)
                VStack(alignment: .leading, spacing: 8) {
                    Text(words.word("ui.test.fit")).font(.system(size: 13, weight: .semibold))
                        .foregroundColor(palette.text)
                    DetailsTable(grid: .fit(charted, limit: limit, words: words))
                }
            }
            HStack(spacing: 12) {
                Spacer(minLength: 0)
                NeutrinoButton(label: words.word("ui.test.export"), action: onExport)
                NeutrinoButton(label: words.word("ui.test.export_html"), action: onExportHtml)
            }
        }
    }

    private func speedRow(_ path: HubTestPath) -> PlotRow {
        PlotRow(
            label: DetailsText.pathWord(path.path, words: words),
            marks: [
                Self.span(path.downMbps, path.upMbps, isWash: false),
                path.upMbps.map { PlotMark.dot(at: $0, color: palette.series2) },
                path.downMbps.map { PlotMark.dot(at: $0, color: palette.series1) },
            ]
            .compactMap { $0 },
            tip: [
                ChartTipLine(
                    color: palette.series1, value: DetailsText.unit(path.downMbps, "Mbit/s"),
                    label: words.word("ui.test.col_down")),
                ChartTipLine(
                    color: palette.series2, value: DetailsText.unit(path.upMbps, "Mbit/s"),
                    label: words.word("ui.test.col_up")),
            ])
    }

    private func spreadRow(_ path: HubTestPath, limit: Double) -> PlotRow {
        PlotRow(
            label: DetailsText.pathWord(path.path, words: words),
            marks: [
                Self.span(path.rttP50Ms, path.rttP99Ms, isWash: true),
                path.rttP95Ms.map { PlotMark.tick(at: $0, color: palette.series1) },
                path.rttP50Ms.map { PlotMark.dot(at: $0, color: palette.series1) },
                path.rttP99Ms.map { PlotMark.dot(at: $0, color: palette.textMuted) },
            ]
            .compactMap { $0 },
            tip: [
                ChartTipLine(
                    color: palette.series1, value: DetailsText.rttUnit(path.rttP50Ms, limit: limit), label: "p50"),
                ChartTipLine(
                    color: palette.series1, value: DetailsText.rttUnit(path.rttP95Ms, limit: limit), label: "p95"),
                ChartTipLine(
                    color: palette.textMuted, value: DetailsText.rttUnit(path.rttP99Ms, limit: limit), label: "p99"),
            ])
    }

    private func loadedRow(_ path: HubTestPath, limit: Double) -> PlotRow {
        let measured = [path.loadedIdleMs, path.loadedDownloadMs, path.loadedUploadMs].compactMap { $0 }
        return PlotRow(
            label: DetailsText.pathWord(path.path, words: words),
            marks: [
                Self.span(measured.min(), measured.max(), isWash: false),
                path.loadedIdleMs.map { PlotMark.dot(at: $0, color: palette.series1) },
                path.loadedDownloadMs.map { PlotMark.dot(at: $0, color: palette.series2) },
                path.loadedUploadMs.map { PlotMark.dot(at: $0, color: palette.series3) },
            ]
            .compactMap { $0 },
            tip: [
                ChartTipLine(
                    color: palette.series1, value: DetailsText.rttUnit(path.loadedIdleMs, limit: limit),
                    label: words.word("ui.test.idle")),
                ChartTipLine(
                    color: palette.series2, value: DetailsText.rttUnit(path.loadedDownloadMs, limit: limit),
                    label: words.word("ui.test.downloading")),
                ChartTipLine(
                    color: palette.series3, value: DetailsText.rttUnit(path.loadedUploadMs, limit: limit),
                    label: words.word("ui.test.uploading")),
            ])
    }

    /// The line between two figures, none while either was not measured.
    private static func span(_ from: Double?, _ to: Double?, isWash: Bool) -> PlotMark? {
        guard let from, let to else { return nil }
        return .span(from: from, to: to, isWash: isWash)
    }
}
