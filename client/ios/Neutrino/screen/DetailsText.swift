import Foundation

/// How a hub's Details page writes its numbers, bytes, times and paths, as the desktop page writes them.
enum DetailsText {
    /// A number: one decimal under 10, whole from 10.
    ///
    /// - Parameter value: The number, nil for none.
    /// - Returns: The number written, or `—` for none.
    static func number(_ value: Double?) -> String {
        guard let value, value.isFinite else { return HubDetails.emptyValue }
        if abs(value) >= 10 { return String(Int(value.rounded())) }
        let text = String(format: "%.1f", value)
        return text.hasSuffix(".0") ? String(text.dropLast(2)) : text
    }

    /// A number with its unit.
    ///
    /// - Parameters:
    ///   - value: The number, nil for none.
    ///   - unit: The unit, such as `ms`.
    /// - Returns: `<number> <unit>`, or `—` for none.
    static func unit(_ value: Double?, _ unit: String) -> String {
        guard let value, value.isFinite else { return HubDetails.emptyValue }
        return number(value) + " " + unit
    }

    /// A round-trip figure of a test.
    ///
    /// - Parameters:
    ///   - value: The figure in milliseconds; infinity past the timeout, nil when the test did not measure it.
    ///   - limit: The test's timeout, in milliseconds.
    /// - Returns: The number, `> <timeout>` past it, or `—`.
    static func rtt(_ value: Double?, limit: Double) -> String {
        value == .infinity ? "> \(Int(limit))" : number(value)
    }

    /// A round-trip figure of a test with its unit, as a tooltip and What it suits write it.
    ///
    /// - Parameters:
    ///   - value: The figure in milliseconds; infinity past the timeout, nil when the test did not measure it.
    ///   - limit: The test's timeout, in milliseconds.
    /// - Returns: `<number> ms`, `> <timeout> ms` past it, or `—`.
    static func rttUnit(_ value: Double?, limit: Double) -> String {
        value == nil ? HubDetails.emptyValue : rtt(value, limit: limit) + " ms"
    }

    /// Bytes in decimal units.
    ///
    /// - Parameter bytes: The bytes.
    /// - Returns: The number and its unit, `B` to `TB`.
    static func byteParts(_ bytes: Int64) -> (number: String, unit: String) {
        var value = Double(max(bytes, 0))
        var unit = 0
        while value >= 1000 && unit < HubDetails.byteUnits.count - 1 {
            value /= 1000
            unit += 1
        }
        return (unit == 0 ? String(Int(value.rounded())) : number(value), HubDetails.byteUnits[unit])
    }

    /// Bytes in decimal units, as one text.
    ///
    /// - Parameter bytes: The bytes.
    /// - Returns: `<number> <unit>`.
    static func bytes(_ bytes: Int64) -> String {
        let parts = byteParts(bytes)
        return parts.number + " " + parts.unit
    }

    /// A length of time: hours and minutes, minutes and seconds, or seconds.
    ///
    /// - Parameters:
    ///   - seconds: The length.
    ///   - words: The catalog.
    /// - Returns: The words.
    static func duration(_ seconds: Double, words: WordCatalog) -> String {
        let total = max(Int(seconds.rounded()), 0)
        let hours = total / 3600
        let minutes = total % 3600 / 60
        let rest = total % 60
        if hours > 0 { return words.word("ui.time.h_min", ["h": "\(hours)", "min": "\(minutes)"]) }
        if minutes > 0 && rest > 0 { return words.word("ui.time.min_s", ["min": "\(minutes)", "s": "\(rest)"]) }
        if minutes > 0 { return words.word("ui.time.min", ["min": "\(minutes)"]) }
        return words.word("ui.time.s", ["s": "\(rest)"])
    }

    /// How long ago a moment was, in its largest whole unit.
    ///
    /// - Parameters:
    ///   - seconds: How long ago.
    ///   - words: The catalog.
    /// - Returns: The words.
    static func ago(_ seconds: Double, words: WordCatalog) -> String {
        if seconds < 60 { return words.word("ui.time.just_now") }
        if seconds < 3600 { return words.word("ui.time.minutes_ago", ["n": "\(Int(seconds / 60))"]) }
        if seconds < 86400 { return words.word("ui.time.hours_ago", ["n": "\(Int(seconds / 3600))"]) }
        return words.word("ui.time.days_ago", ["n": "\(Int(seconds / 86400))"])
    }

    /// A moment as the time of day.
    ///
    /// - Parameters:
    ///   - at: The moment, in wall seconds.
    ///   - language: The page's language.
    /// - Returns: Hours and minutes in the language's form.
    static func clock(_ at: Double, language: String) -> String {
        format(at, template: "HHmm", language: language)
    }

    /// A moment as its date and time of day.
    ///
    /// - Parameters:
    ///   - at: The moment, in wall seconds.
    ///   - language: The page's language.
    /// - Returns: The month, the day, hours and minutes in the language's form.
    static func dateTime(_ at: Double, language: String) -> String {
        format(at, template: "MMMdHHmm", language: language)
    }

    /// A path's words.
    ///
    /// - Parameters:
    ///   - path: The path, as `reached_through` names it.
    ///   - words: The catalog.
    /// - Returns: `ui.through.<path>`, or the path itself when it is none of the ways in.
    static func pathWord(_ path: String, words: WordCatalog) -> String {
        Channel.reachedThrough.contains(path) ? words.word("ui.through.\(path)") : path
    }

    /// A path's words with its node, its link or its IP version after them.
    ///
    /// - Parameters:
    ///   - path: The path.
    ///   - paths: The hub's paths.
    ///   - words: The catalog.
    /// - Returns: `<path> · <detail>`, or the path's words alone.
    static func pathTitle(_ path: String, paths: [HubPath], words: WordCatalog) -> String {
        let word = pathWord(path, words: words)
        guard let entry = paths.first(where: { $0.path == path }) else { return word }
        let detail: String
        if !entry.node.isEmpty {
            detail = entry.node
        } else if entry.link == "p2p" || entry.link == "relayed" {
            detail = words.word("ui.link.\(entry.link)")
        } else if entry.path == "direct" && (entry.ipVersion == 4 || entry.ipVersion == 6) {
            detail = words.word("ui.ip.\(entry.ipVersion)")
        } else {
            detail = ""
        }
        return detail.isEmpty ? word : word + " · " + detail
    }

    /// The dot of what a path did in a round or a test.
    ///
    /// - Parameter result: The result, as `paths[].result` names it.
    /// - Returns: Green for a completed handshake, red for none, amber for a virtual network that is off, grey
    ///   otherwise.
    static func resultTone(_ result: String) -> DotTone {
        switch result {
        case HubDetails.resultWon, HubDetails.resultClosed: return .ok
        case HubDetails.resultNoAnswer, HubDetails.resultRefused: return .bad
        case HubDetails.resultOverlayOff: return .wait
        default: return .off
        }
    }

    /// The dot of a grade of What it suits.
    ///
    /// - Parameter grade: The grade.
    /// - Returns: Green for good, amber for usable, red for poor.
    static func gradeTone(_ grade: HubTestGrade) -> DotTone {
        switch grade {
        case .good: return .ok
        case .usable: return .wait
        case .poor: return .bad
        }
    }

    /// The number behind a grade of What it suits.
    ///
    /// - Parameters:
    ///   - measure: The measure and its figure.
    ///   - limit: The test's timeout, in milliseconds.
    ///   - words: The catalog.
    /// - Returns: `p95 <ms>`, `<Mbit/s>`, or `ui.test.fit_loaded`.
    static func measure(_ measure: HubTestMeasure, limit: Double, words: WordCatalog) -> String {
        switch measure {
        case .idleP95(let value): return "p95 " + rttUnit(value, limit: limit)
        case .down(let value): return unit(value, "Mbit/s")
        case .loaded(let value): return words.word("ui.test.fit_loaded", ["ms": rtt(value, limit: limit)])
        }
    }

    /// The bars of one view of today's usage: every feature, each app as `<app> · <machine>`, or each path that
    /// carried any.
    ///
    /// - Parameters:
    ///   - usage: Today's usage.
    ///   - view: `feature`, `app` or `path`.
    ///   - words: The catalog.
    /// - Returns: The bars, in the order the counts give them.
    static func usageRows(_ usage: HubUsage, view: String, words: WordCatalog) -> [BarRow] {
        let row: (String, Int64) -> BarRow = { label, value in BarRow(label: label, value: value, text: bytes(value)) }
        switch view {
        case HubDetails.usageViewApp:
            return usage.apps.map { row($0.machine.isEmpty ? $0.name : $0.name + " · " + $0.machine, $0.bytes) }
        case HubDetails.usageViewPath:
            return HubDetails.pathOrder.compactMap { path in
                guard let value = usage.paths[path], value > 0 else { return nil }
                return row(pathWord(path, words: words), value)
            }
        default:
            return HubDetails.usageFeatures.map { row(words.word("ui.feature.\($0)"), usage.features[$0] ?? 0) }
        }
    }

    private static func format(_ at: Double, template: String, language: String) -> String {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: language.replacingOccurrences(of: "-", with: "_"))
        formatter.setLocalizedDateFormatFromTemplate(template)
        return formatter.string(from: Date(timeIntervalSince1970: at))
    }
}
