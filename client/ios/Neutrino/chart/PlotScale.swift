import Foundation

/// A log scale over a chart's values: from the power of ten under the least to the one over the most, with a tick
/// at each power.
struct PlotScale: Equatable {
    /// The power of ten at the scale's left edge.
    let low: Int

    /// The power of ten at its right edge, above `low`.
    let high: Int

    /// Take the values a chart draws.
    ///
    /// - Parameter values: The values; those not above 0 are left out.
    init(values: [Double]) {
        let positive = values.filter { $0 > 0 && $0.isFinite }
        let least = positive.min() ?? 1
        let most = positive.max() ?? 10
        let low = Int(log10(least).rounded(.down))
        let high = Int(log10(most).rounded(.up))
        self.low = low
        self.high = max(high, low + 1)
    }

    /// The tick of each power of ten, left to right.
    var ticks: [Double] { (low...high).map { pow(10, Double($0)) } }

    /// Where a value stands on the scale.
    ///
    /// - Parameter value: The value.
    /// - Returns: Its place, 0 at the left edge to 1 at the right; a value outside the scale at the nearer edge.
    func at(_ value: Double) -> Double {
        let place = (log10(max(value, pow(10, Double(low)))) - Double(low)) / Double(high - low)
        return min(max(place, 0), 1)
    }

    /// A tick's words: a thousand and more as `k`.
    ///
    /// - Parameter tick: The tick's value.
    /// - Returns: `1`, `10`, `100`, `1k`, `10k`.
    static func text(_ tick: Double) -> String {
        if tick >= 1000 { return "\(Int((tick / 1000).rounded()))k" }
        if tick >= 1 { return "\(Int(tick.rounded()))" }
        return String(tick)
    }
}
