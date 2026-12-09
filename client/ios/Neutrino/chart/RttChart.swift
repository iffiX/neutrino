import SwiftUI

/// The round trip of the last heartbeats under its title: one line on a linear scale from 0, a lost heartbeat a gap,
/// the last one a dot. A tap finds the nearest heartbeat and shows when it went and its round trip.
struct RttChart: View {
    /// The heartbeats, oldest first.
    let history: [HubHeartbeat]

    /// The wall time now, for how long ago each heartbeat went.
    let now: Double

    /// The chart's key among the page's tooltips.
    let key: String

    /// The key of the tooltip shown on the page, nil for none.
    @Binding var openTip: String?

    @Environment(\.words) private var words
    @Environment(\.palette) private var palette
    @State private var picked = 0

    var body: some View {
        let top = Self.niceCeiling(max(1, history.compactMap(\.rttMs).max() ?? 1))
        VStack(alignment: .leading, spacing: 8) {
            VStack(alignment: .leading, spacing: 2) {
                Text(words.word("ui.details.rtt_chart"))
                    .font(.system(size: 13, weight: .semibold))
                    .foregroundColor(palette.text)
                Text(words.word("ui.details.rtt_chart_note")).font(.system(size: 12)).foregroundColor(palette.textFaint)
            }
            HStack(spacing: 8) {
                VStack(alignment: .trailing, spacing: 0) {
                    axisLabel(top)
                    Spacer(minLength: 0)
                    axisLabel(top / 2)
                    Spacer(minLength: 0)
                    axisLabel(0)
                }
                .frame(width: 44, height: 108)
                plot(top: top).frame(height: 100)
            }
            if openTip == key, history.indices.contains(picked) {
                let beat = history[picked]
                ChartTip(
                    title: DetailsText.ago(now - beat.at, words: words),
                    lines: [
                        ChartTipLine(
                            color: palette.series1,
                            value: beat.rttMs.map { DetailsText.unit($0, "ms") } ?? words.word("ui.details.lost"),
                            label: "")
                    ]
                )
                .padding(.leading, 52)
            }
        }
    }

    private func axisLabel(_ value: Double) -> some View {
        Text("\(DetailsText.number(value)) ms").font(.system(size: 10)).foregroundColor(palette.textFaint)
    }

    private func plot(top: Double) -> some View {
        GeometryReader { geometry in
            let width = Double(geometry.size.width)
            let height = Double(geometry.size.height)
            let last = max(history.count - 1, 1)
            let x: (Int) -> Double = { index in Double(index) / Double(last) * width }
            let y: (Double) -> Double = { value in (1 - value / top) * height }
            ZStack(alignment: .topLeading) {
                ForEach([0.0, 0.5, 1.0], id: \.self) { share in
                    Rectangle().fill(palette.border).frame(height: 1).position(x: width / 2, y: share * height)
                }
                Path { path in
                    var isOpen = false
                    for (index, beat) in history.enumerated() {
                        guard let rtt = beat.rttMs else {
                            isOpen = false
                            continue
                        }
                        let point = CGPoint(x: x(index), y: y(rtt))
                        if isOpen { path.addLine(to: point) } else { path.move(to: point) }
                        isOpen = true
                    }
                }
                .stroke(palette.series1, style: StrokeStyle(lineWidth: 1.5, lineJoin: .round))
                if let rtt = history.last?.rttMs {
                    Circle().fill(palette.series1).frame(width: 9, height: 9)
                        .background(Circle().fill(palette.surface).frame(width: 13, height: 13))
                        .position(x: x(history.count - 1), y: y(rtt))
                }
                if openTip == key, history.indices.contains(picked) {
                    Rectangle().fill(palette.textFaint).frame(width: 1).position(x: x(picked), y: height / 2)
                }
            }
            .contentShape(Rectangle())
            .onTapGesture(coordinateSpace: .local) { location in
                let share = width > 0 ? Double(location.x) / width : 0
                picked = min(max(Int((share * Double(last)).rounded()), 0), history.count - 1)
                openTip = key
            }
        }
    }

    /// The least of 1, 2 and 5 times a power of ten that holds a value.
    ///
    /// - Parameter value: The value, above 0.
    /// - Returns: The ceiling.
    static func niceCeiling(_ value: Double) -> Double {
        let power = pow(10, log10(value).rounded(.down))
        for step in [1.0, 2.0, 5.0, 10.0] where step * power >= value {
            return step * power
        }
        return 10 * power
    }
}
