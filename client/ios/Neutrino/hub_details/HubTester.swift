import Foundation

/// The performance test of every hub, one at a time per hub: each path of the plan in turn through the
/// transport's `path_test`, which measures every figure and answers with the path's row. The transport's
/// `path_test_step` events move the running path's bar. A `bench_busy` ends the test with the code on the hub's
/// error line, the paths after it untested and the last finished test kept; any other code is the path's own row.
/// Every call runs on the main queue.
final class HubTester {
    private let transport: ClientTransport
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

    /// Called with each finished test and its hub, for the binding to keep.
    var onFinish: ((String, HubTest) -> Void)?

    /// Prepare the tests.
    ///
    /// - Parameters:
    ///   - transport: The transport that measures.
    ///   - clock: The time.
    init(transport: ClientTransport, clock: ClientClock) {
        self.transport = transport
        self.clock = clock
    }

    /// Press Start test. A press while the hub's test runs is dropped.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - plan: The paths and how each is measured.
    ///   - trafficMb: The traffic per path, in MB, half of it each way.
    func start(bindingId: String, plan: HubTestPlan, trafficMb: Int) {
        if runs[bindingId] != nil {
            ClientLog.info("a test of \(bindingId) runs; the second press is dropped")
            return
        }
        lastToken += 1
        tokens[bindingId] = lastToken
        errors[bindingId] = nil
        done[bindingId] = []
        runs[bindingId] = HubTestRun(
            trafficMb: plan.isReachOnly ? 0 : trafficMb, startedAt: clock.now, isReachOnly: plan.isReachOnly,
            paths: plan.paths.map { HubTestRunPath(path: $0) })
        onChange?()
        next(bindingId, token: lastToken, plan: plan)
    }

    /// Take the transport's `path_test_step` of the hub's running path.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - stage: `handshake`, `idle`, `download` or `upload`.
    ///   - progress: From 0 to 1 through the path's steps.
    func step(_ bindingId: String, stage: String, progress: Double) {
        guard runs[bindingId] != nil else { return }
        let index = done[bindingId]?.count ?? 0
        mark(bindingId, index, stage: HubDetails.testSteps.contains(stage) ? stage : nil, progress: progress)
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

    private func next(_ bindingId: String, token: Int, plan: HubTestPlan) {
        guard tokens[bindingId] == token, let run = runs[bindingId] else { return }
        let index = done[bindingId]?.count ?? 0
        guard index < plan.paths.count else {
            finish(bindingId, run: run)
            return
        }
        let path = plan.paths[index]
        mark(bindingId, index, stage: HubDetails.testSteps[0], progress: 0)
        let bytes = run.trafficMb * HubDetails.bytesPerMb / 2
        var fields: [String: JSONValue] = [
            "binding": .string(bindingId), "down_bytes": .int(bytes), "up_bytes": .int(bytes),
        ]
        if plan.isLive {
            fields["is_live"] = .bool(true)
        } else {
            fields["candidates"] = .array(
                plan.candidates.filter { $0.path == path }.map {
                    .object(["address": .string($0.address), "path": .string($0.path)])
                })
            if let hello = plan.hello { fields["hello"] = .object(hello) }
        }
        transport.command("path_test", fields, timeout: HubDetails.testPathTimeoutSeconds, isWhole: true) {
            [weak self] answer in
            guard let self, self.tokens[bindingId] == token else { return }
            let line: [String: JSONValue]
            switch answer {
            case .success(let whole):
                line = whole
            case .failure(let refusal):
                line = [
                    "result": .string(HubDetails.resultNoAnswer), "code": .string(refusal.code),
                    "params": .object(refusal.params),
                ]
            }
            if line.text("code") == HubDetails.codeBenchBusy {
                self.end(bindingId, .refused(code: HubDetails.codeBenchBusy, params: line.object("params")))
                return
            }
            let tested = HubTestPath.of(path: path, answer: line)
            let code = line.text("code")
            ClientLog.info("the test of \(bindingId): \(path) \(tested.result)\(code.isEmpty ? "" : " (\(code))")")
            self.done[bindingId, default: []].append(tested)
            self.mark(bindingId, index, stage: HubDetails.stageDone, progress: 1)
            self.next(bindingId, token: token, plan: plan)
        }
    }

    private func mark(_ bindingId: String, _ index: Int, stage: String?, progress: Double) {
        guard var run = runs[bindingId], run.paths.indices.contains(index) else { return }
        if let stage { run.paths[index].stage = stage }
        run.paths[index].progress = min(max(progress, 0), 1)
        runs[bindingId] = run
        onChange?()
    }

    private func finish(_ bindingId: String, run: HubTestRun) {
        let test = HubTest(
            trafficMb: run.trafficMb, startedAt: run.startedAt, finishedAt: clock.now, isReachOnly: run.isReachOnly,
            paths: done[bindingId] ?? [])
        tests[bindingId] = test
        onFinish?(bindingId, test)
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
