import Foundation

/// The performance test of every hub, one at a time per hub: each path switched on, in rank order, through its
/// handshake, 200 idle round trips, the download and the upload, or the handshake alone for a hub that is not
/// connected. A failed handshake is that path's result; any other refusal ends the test with the code on the
/// hub's error line. Every call runs on the main queue.
final class HubTester {
    private let probe: HubTestProbe
    private let clock: ClientClock
    private var tokens: [String: Int] = [:]
    private var lastToken = 0
    private var done: [String: [HubTestPath]] = [:]

    /// The test that runs on each hub, by binding id.
    private(set) var runs: [String: HubTestRun] = [:]

    /// The last finished test of each hub, by binding id.
    private(set) var tests: [String: HubTest] = [:]

    /// The code the last test of each hub ended in, kept until the next Start test or a refresh.
    private(set) var errors: [String: ClientError] = [:]

    /// Called after every change.
    var onChange: (() -> Void)?

    /// Prepare the tests.
    ///
    /// - Parameters:
    ///   - probe: The transport's calls.
    ///   - clock: The time.
    init(probe: HubTestProbe, clock: ClientClock) {
        self.probe = probe
        self.clock = clock
    }

    /// Press Start test: every path switched on is tested in turn. A press while the hub's test runs is dropped.
    ///
    /// - Parameters:
    ///   - hub: The hub, with its paths.
    ///   - trafficMb: The traffic per path, in MB, half of it each way.
    func start(hub: HubView, trafficMb: Int) {
        let bindingId = hub.binding.id
        if runs[bindingId] != nil {
            ClientLog.info("a test of \(bindingId) runs; the second press is dropped")
            return
        }
        let paths = hub.paths.filter(\.isEnabled)
        lastToken += 1
        tokens[bindingId] = lastToken
        errors[bindingId] = nil
        done[bindingId] = []
        runs[bindingId] = HubTestRun(
            trafficMb: hub.isConnected ? trafficMb : 0, startedAt: clock.now, isReachOnly: !hub.isConnected,
            paths: paths.map { HubTestRunPath(path: $0.path) })
        onChange?()
        next(bindingId, token: lastToken, paths: paths)
    }

    /// Drop a hub's tests, as its binding goes: a running test ends and nothing is kept.
    ///
    /// - Parameter bindingId: The hub.
    func forget(_ bindingId: String) {
        tokens[bindingId] = nil
        runs[bindingId] = nil
        tests[bindingId] = nil
        errors[bindingId] = nil
        done[bindingId] = nil
        onChange?()
    }

    /// A refresh: every hub's error line goes.
    func clearErrors() {
        guard !errors.isEmpty else { return }
        errors = [:]
        onChange?()
    }

    private func next(_ bindingId: String, token: Int, paths: [HubPath]) {
        guard tokens[bindingId] == token, let run = runs[bindingId] else { return }
        let finished = done[bindingId]?.count ?? 0
        guard finished < paths.count else {
            finish(bindingId, run: run)
            return
        }
        let path = paths[finished]
        stage(bindingId, path.path, "handshake")
        let candidate = ChannelCandidate(address: Channel.addressScheme + "://" + path.address, path: path.path)
        probe.handshake(bindingId: bindingId, candidate: candidate) { [weak self] answer in
            guard let self, self.tokens[bindingId] == token else { return }
            switch answer {
            case .failure(let refusal)
            where [HubDetails.resultNoAnswer, HubDetails.resultRefused].contains(refusal.code):
                self.record(bindingId, HubTestPath(path: path.path, result: refusal.code), token: token, paths: paths)
            case .failure(let refusal):
                self.end(bindingId, refusal)
            case .success(let handshakeMs):
                if run.isReachOnly {
                    self.probe.close(bindingId: bindingId, path: path.path)
                    let tested = HubTestPath(
                        path: path.path, result: HubDetails.resultClosed, handshakeMs: handshakeMs)
                    self.record(bindingId, tested, token: token, paths: paths)
                } else {
                    self.idle(bindingId, path: path.path, handshakeMs: handshakeMs, token: token, paths: paths)
                }
            }
        }
    }

    private func idle(_ bindingId: String, path: String, handshakeMs: Double, token: Int, paths: [HubPath]) {
        stage(bindingId, path, "idle")
        probe.roundTrips(
            bindingId: bindingId, path: path, count: HubDetails.idleRoundTrips, timeoutMs: HubDetails.roundTripTimeoutMs
        ) { [weak self] answer in
            guard let self, self.tokens[bindingId] == token else { return }
            switch answer {
            case .failure(let refusal):
                self.probe.close(bindingId: bindingId, path: path)
                self.end(bindingId, refusal)
            case .success(let trips):
                var tested = HubTestPath(
                    path: path, result: HubDetails.resultClosed, handshakeMs: handshakeMs, isMeasured: true)
                tested.rttP50Ms = HubTestStats.percentile(trips, 50)
                tested.rttP95Ms = HubTestStats.percentile(trips, 95)
                tested.rttP99Ms = HubTestStats.percentile(trips, 99)
                tested.jitterMs = HubTestStats.jitter(trips)
                tested.timeoutPct = HubTestStats.timeoutPct(trips)
                tested.loadedIdleMs = tested.rttP95Ms
                self.load(bindingId, tested, direction: "down", token: token, paths: paths)
            }
        }
    }

    private func load(_ bindingId: String, _ tested: HubTestPath, direction: String, token: Int, paths: [HubPath]) {
        let isDown = direction == "down"
        stage(bindingId, tested.path, isDown ? "download" : "upload")
        let bytes = Int64((runs[bindingId]?.trafficMb ?? 0) * HubDetails.bytesPerMb / 2)
        probe.bench(
            bindingId: bindingId, path: tested.path, direction: direction, bytes: bytes,
            seconds: HubDetails.loadSeconds
        ) { [weak self] answer in
            guard let self, self.tokens[bindingId] == token else { return }
            switch answer {
            case .failure(let refusal):
                self.probe.close(bindingId: bindingId, path: tested.path)
                self.end(bindingId, refusal)
            case .success(let moved):
                var next = tested
                let speed = HubTestStats.mbps(bytes: moved.bytes, seconds: moved.seconds)
                let loss = HubTestStats.lossPct(sent: moved.sent, retransmitted: moved.retransmitted)
                let loaded = HubTestStats.percentile(moved.roundTrips, 95)
                if isDown {
                    next.downMbps = speed
                    next.downLossPct = loss
                    next.loadedDownloadMs = loaded
                    self.load(bindingId, next, direction: "up", token: token, paths: paths)
                } else {
                    next.upMbps = speed
                    next.upLossPct = loss
                    next.loadedUploadMs = loaded
                    self.probe.close(bindingId: bindingId, path: tested.path)
                    self.record(bindingId, next, token: token, paths: paths)
                }
            }
        }
    }

    private func record(_ bindingId: String, _ tested: HubTestPath, token: Int, paths: [HubPath]) {
        done[bindingId, default: []].append(tested)
        stage(bindingId, tested.path, "done")
        next(bindingId, token: token, paths: paths)
    }

    private func stage(_ bindingId: String, _ path: String, _ stage: String) {
        guard var run = runs[bindingId], let index = run.paths.firstIndex(where: { $0.path == path }) else { return }
        run.paths[index].stage = stage
        run.paths[index].progress = stage == "done" ? 1 : HubDetails.stepStarts[stage] ?? 0
        runs[bindingId] = run
        onChange?()
    }

    private func finish(_ bindingId: String, run: HubTestRun) {
        tests[bindingId] = HubTest(
            trafficMb: run.trafficMb, startedAt: run.startedAt, finishedAt: clock.now, isReachOnly: run.isReachOnly,
            paths: done[bindingId] ?? [])
        close(bindingId)
    }

    private func end(_ bindingId: String, _ refusal: ClientError) {
        ClientLog.info("the test of \(bindingId) ended: \(refusal.code)")
        errors[bindingId] = refusal
        close(bindingId)
    }

    private func close(_ bindingId: String) {
        tokens[bindingId] = nil
        runs[bindingId] = nil
        done[bindingId] = nil
        onChange?()
    }
}
