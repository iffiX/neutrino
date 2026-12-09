import SwiftUI

/// A full test's results: the summary table; the Speed, Round-trip spread and Round trip under load charts and What
/// it suits, of the paths whose handshake completed and whose round trips did not all time out; then Export JSON.
struct DetailsTestResults: View {
    /// The hub.
    let hub: HubView

    /// The finished test.
    let test: HubTest

    /// The key of the tooltip shown on the page, nil for none.
    @Binding var openTip: String?

    /// What pressing Export JSON does.
    let onExport: () -> Void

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
            HStack {
                Spacer(minLength: 0)
                NeutrinoButton(label: words.word("ui.test.export"), action: onExport)
            }
        }
    }

    private func speedRow(_ path: HubTestPath) -> PlotRow {
        PlotRow(
            label: DetailsText.pathWord(path.path, words: words),
            marks: [
                .span(from: path.downMbps, to: path.upMbps, isWash: false),
                .dot(at: path.upMbps, color: palette.series2),
                .dot(at: path.downMbps, color: palette.series1),
            ],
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
                .span(from: path.rttP50Ms, to: path.rttP99Ms, isWash: true),
                .tick(at: path.rttP95Ms, color: palette.series1),
                .dot(at: path.rttP50Ms, color: palette.series1),
                .dot(at: path.rttP99Ms, color: palette.textMuted),
            ],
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
        let values = [path.loadedIdleMs, path.loadedDownloadMs, path.loadedUploadMs]
        let measured = values.compactMap { $0 }
        let isBeyond = values.contains { $0 == nil }
        return PlotRow(
            label: DetailsText.pathWord(path.path, words: words),
            marks: [
                .span(from: measured.min(), to: isBeyond ? nil : measured.max(), isWash: false),
                .dot(at: path.loadedIdleMs, color: palette.series1),
                .dot(at: path.loadedDownloadMs, color: palette.series2),
                .dot(at: path.loadedUploadMs, color: palette.series3),
            ],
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
}
