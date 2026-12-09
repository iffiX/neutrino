import Foundation

/// Today's usage of every hub, counted from the streams this app carries, kept in one file by binding id and
/// started again at local midnight. A count is written within `HubDetails.usageWriteSeconds` and at `flush()`, and
/// the pages see it within `HubDetails.usageShowSeconds`. Every call runs on the main queue.
final class HubUsageStore {
    private let file: URL?
    private let clock: ClientClock
    private let timeZone: TimeZone
    private var counts: [String: HubUsage]
    private var writeTimer: ClientTimer?
    private var showTimer: ClientTimer?

    /// Called once the counts changed, at most once every `HubDetails.usageShowSeconds`.
    var onChange: (() -> Void)?

    /// Read the kept counts.
    ///
    /// - Parameters:
    ///   - file: The file the counts are kept in; nil keeps them in memory alone.
    ///   - clock: The time and the timers.
    ///   - timeZone: The zone the local day is read in.
    init(file: URL?, clock: ClientClock, timeZone: TimeZone = .current) {
        self.file = file
        self.clock = clock
        self.timeZone = timeZone
        counts = Self.read(file)
    }

    /// One hub's counts of today.
    ///
    /// - Parameter bindingId: The hub.
    /// - Returns: The counts, empty when nothing was counted today.
    func usage(of bindingId: String) -> HubUsage {
        (counts[bindingId] ?? HubUsage()).on(today)
    }

    /// Count the bytes one stream carried.
    ///
    /// - Parameters:
    ///   - bytes: The bytes, both directions together.
    ///   - bindingId: The hub.
    ///   - feature: The feature that opened the stream.
    ///   - app: The app's title and its machine's name, nil for a stream of no app.
    ///   - path: The path the channel was on.
    func add(
        _ bytes: Int64, bindingId: String, feature: String, app: (name: String, machine: String)?, path: String
    ) {
        guard bytes > 0 else { return }
        let held = counts[bindingId] ?? HubUsage()
        counts[bindingId] = held.adding(bytes, feature: feature, app: app, path: path, day: today)
        if writeTimer == nil {
            writeTimer = clock.schedule(after: HubDetails.usageWriteSeconds) { [weak self] in
                self?.writeTimer = nil
                self?.write()
            }
        }
        if showTimer == nil {
            showTimer = clock.schedule(after: HubDetails.usageShowSeconds) { [weak self] in
                self?.showTimer = nil
                self?.onChange?()
            }
        }
    }

    /// Drop one hub's counts, as its binding goes.
    ///
    /// - Parameter bindingId: The hub.
    func forget(_ bindingId: String) {
        guard counts.removeValue(forKey: bindingId) != nil else { return }
        write()
        onChange?()
    }

    /// Write the counts now.
    func flush() {
        writeTimer?.cancel()
        writeTimer = nil
        write()
    }

    private var today: String { HubUsage.day(of: clock.now, in: timeZone) }

    private func write() {
        guard let file else { return }
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        guard let data = try? encoder.encode(counts) else { return }
        do {
            try FileManager.default.createDirectory(
                at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
            try data.write(to: file, options: .atomic)
        } catch {
            ClientLog.info("today's usage could not be written: \(error)")
        }
    }

    private static func read(_ file: URL?) -> [String: HubUsage] {
        guard let file, let data = try? Data(contentsOf: file) else { return [:] }
        return (try? JSONDecoder().decode([String: HubUsage].self, from: data)) ?? [:]
    }
}
