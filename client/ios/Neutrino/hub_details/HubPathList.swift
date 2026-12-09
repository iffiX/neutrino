import Foundation

/// A hub's paths built from a round's candidates, and what each round's end makes of their results.
enum HubPathList {
    /// One entry per path among the candidates, in the rank order of a round, each with its first candidate's
    /// address and its switch; a path switched off reads `switched_off`, and every other keeps the result it had.
    ///
    /// - Parameters:
    ///   - candidates: Every candidate of the hub, switched off or not.
    ///   - disabled: The paths switched off in Configure.
    ///   - previous: The paths as they stood, whose results carry over.
    /// - Returns: The paths.
    static func of(candidates: [ChannelCandidate], disabled: [String], previous: [HubPath]) -> [HubPath] {
        HubDetails.pathOrder.compactMap { path in
            guard let first = candidates.first(where: { $0.path == path }) else { return nil }
            let isEnabled = !disabled.contains(path)
            var entry = HubPath(
                path: path, address: hostPort(first.address), ipVersion: ipVersion(path: path, url: first.address),
                isEnabled: isEnabled)
            if !isEnabled {
                entry.result = HubDetails.resultSwitchedOff
            } else if let held = previous.first(where: { $0.path == path }),
                held.result != HubDetails.resultSwitchedOff
            {
                entry.result = held.result
                entry.handshakeMs = held.handshakeMs
                entry.node = held.node
                entry.link = held.link
            }
            return entry
        }
    }

    /// The paths with Configure's switches as saved: a path switched off reads `switched_off`, and a path switched
    /// on again has no result until a round.
    ///
    /// - Parameters:
    ///   - paths: The paths.
    ///   - disabled: The paths switched off in Configure.
    /// - Returns: The paths.
    static func switched(_ paths: [HubPath], disabled: [String]) -> [HubPath] {
        paths.map { entry in
            var next = entry
            next.isEnabled = !disabled.contains(entry.path)
            if !next.isEnabled {
                next.result = HubDetails.resultSwitchedOff
                next.handshakeMs = nil
            } else if entry.result == HubDetails.resultSwitchedOff {
                next.result = ""
            }
            return next
        }
    }

    /// The candidates a round dials: every one whose path is switched on, or every one when the switches leave
    /// none.
    ///
    /// - Parameters:
    ///   - candidates: Every candidate of the hub.
    ///   - disabled: The paths switched off in Configure.
    /// - Returns: The candidates to dial.
    static func dialled(_ candidates: [ChannelCandidate], disabled: [String]) -> [ChannelCandidate] {
        let enabled = candidates.filter { !disabled.contains($0.path) }
        return enabled.isEmpty ? candidates : enabled
    }

    /// The paths after a round whose winner opened a session: the winner `won` with its handshake, every other
    /// path switched on with no result until the transport reports it.
    ///
    /// - Parameters:
    ///   - paths: The paths.
    ///   - winner: The winner's path.
    ///   - handshakeMs: The winner's handshake, in milliseconds.
    /// - Returns: The paths.
    static func won(_ paths: [HubPath], winner: String, handshakeMs: Double) -> [HubPath] {
        paths.map { entry in
            guard entry.isEnabled else { return entry }
            var next = entry
            next.result = entry.path == winner ? HubDetails.resultWon : ""
            next.handshakeMs = entry.path == winner ? handshakeMs : nil
            return next
        }
    }

    /// The paths after a round that ended with no session: every path switched on with no result until the
    /// transport reports it.
    ///
    /// - Parameter paths: The paths.
    /// - Returns: The paths.
    static func lost(_ paths: [HubPath]) -> [HubPath] {
        paths.map { entry in
            guard entry.isEnabled else { return entry }
            var next = entry
            next.result = ""
            next.handshakeMs = nil
            return next
        }
    }

    /// An address as the page shows it: its host and its port, with no scheme.
    ///
    /// - Parameter url: The address, `tcp://host:port`.
    /// - Returns: `host:port`, an IPv6 host in brackets; the address as it is when it does not read.
    static func hostPort(_ url: String) -> String {
        guard let range = url.range(of: "://") else { return url }
        let rest = url[range.upperBound...]
        return String(rest.split(separator: "/", maxSplits: 1, omittingEmptySubsequences: false).first ?? rest)
    }

    /// The IP version of a path's address.
    ///
    /// - Parameters:
    ///   - path: The path's word.
    ///   - url: Its first candidate address.
    /// - Returns: 6 for an IPv6 literal, 4 for an IPv4 literal, on `lan` and `direct`; 0 for a name and any
    ///   other path.
    static func ipVersion(path: String, url: String) -> Int {
        guard HubDetails.addressPaths.contains(path) else { return 0 }
        let host = ChannelAddress.host(of: url)
        if host.contains(":") { return 6 }
        let parts = host.split(separator: ".", omittingEmptySubsequences: false)
        let isLiteral = parts.count == 4 && parts.allSatisfy { part in UInt8(part) != nil }
        return isLiteral ? 4 : 0
    }
}
