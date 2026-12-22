import XCTest

@testable import Neutrino

final class HubSessionTests: XCTestCase {
    private var fake = FakeTransport()
    private var clock = FakeClientClock()
    private var transport: ClientTransport?
    private var store = BindingStore(secrets: FakeSecretStore())
    private var joined: [(String, String)] = []
    private var hasNetwork = true

    private let lan = "tcp://192.168.1.1:8443"
    private let wan = "tcp://203.0.113.7:8443"
    private let relay = "tcp://192.168.1.1:9443"
    private let cloudflare = "cf://hub.example.com"

    override func setUp() {
        fake = FakeTransport()
        clock = FakeClientClock()
        store = BindingStore(secrets: FakeSecretStore())
        joined = []
        hasNetwork = true
        let transport = ClientTransport(library: fake, directory: "/data", dialerOf: { _ in self.fake }, clock: clock)
        transport.start()
        self.transport = transport
    }

    private func session(_ binding: HubBinding = Samples.binding) throws -> HubSession {
        try store.put(binding)
        let session = HubSession(
            bindingId: binding.id, store: store, transport: try XCTUnwrap(transport), machine: Samples.machine,
            clock: clock, resolveHubName: { $0(nil) },
            localNetworks: { [ChannelLocalNetwork(address: [192, 168, 1, 7], prefix: 24)] },
            hasNetwork: { self.hasNetwork }, onJoined: { self.joined.append(($0, $1)) })
        session.start()
        return session
    }

    private func connected(_ session: HubSession) {
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        fake.event("session_open", "b1", ["address": .string(lan), "path": .string("lan"), "handshake_ms": .int(4)])
        XCTAssertTrue(RunLoopWait.until { !self.fake.written("hello").isEmpty })
        fake.frame("b1", Samples.welcome)
        XCTAssertTrue(RunLoopWait.until { session.view.isConnected })
    }

    func testABoundBindingDialsEveryCandidateWithItsPathKeyAndPsk() throws {
        var binding = Samples.binding
        binding.overlays = [ChannelOverlay(provider: "netbird", hubAddress: "100.88.0.1")]
        let session = try self.session(binding)
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        XCTAssertEqual(session.view.connection, .connecting)
        let dial = try XCTUnwrap(fake.sent("dial").first)
        XCTAssertEqual(dial.text("binding"), "b1")
        XCTAssertEqual(dial.text("hub_key"), Samples.hubKey)
        XCTAssertEqual(dial.text("private_key"), Samples.privateKey)
        XCTAssertEqual(dial.text("psk"), binding.psk)
        XCTAssertEqual(dial.text("role"), "client")
        let candidates = (dial["candidates"]?.arrayValue ?? []).compactMap(\.objectValue).map {
            "\($0.text("address")) \($0.text("path"))"
        }
        XCTAssertEqual(candidates, ["tcp://100.88.0.1:8443 netbird", "\(lan) lan", "\(wan) direct"])
    }

    func testASessionIsGreetedWithAHelloOfNoTokenAndTheWelcomeConnectsReportsAndPings() throws {
        var welcomed: [String] = []
        try store.put(Samples.binding)
        let session = HubSession(
            bindingId: "b1", store: store, transport: try XCTUnwrap(transport), machine: Samples.machine,
            clock: clock, resolveHubName: { $0(nil) }, localNetworks: { [] }, hasNetwork: { true },
            onJoined: { _, _ in }, onWelcomed: { _, hubId in welcomed.append(hubId) })
        session.start()
        connected(session)
        let hello = try XCTUnwrap(fake.written("hello").first)
        XCTAssertNil(hello["token"])
        XCTAssertEqual(GoldenSchema.problems(.object(hello.filter { $0.key != "type" }), "ChannelHello"), [])
        XCTAssertEqual(welcomed, ["hub-1"])
        XCTAssertEqual(session.view.software, "neutrino_hub/0.6.0")
        XCTAssertEqual(session.view.connectedAddress, lan)
        XCTAssertEqual(store.get("b1")?.gatewayUrl, lan)
        XCTAssertTrue(RunLoopWait.until { !self.fake.written("report").isEmpty && !self.fake.written("ping").isEmpty })
    }

    func testThePongOfTheLastPingSetsTheRoundTrip() throws {
        let session = try self.session()
        connected(session)
        XCTAssertTrue(RunLoopWait.until { !self.fake.written("ping").isEmpty })
        let nonce = try XCTUnwrap(fake.written("ping").last?.text("nonce"))
        clock.advance(by: 0.007)
        fake.frame("b1", ["type": .string("pong"), "nonce": .string("another")])
        fake.frame("b1", ["type": .string("pong"), "nonce": .string(nonce)])
        XCTAssertTrue(RunLoopWait.until { session.view.rttMs == 7 })
    }

    func testAStateFrameIsTakenAndReportedBackWithItsHash() throws {
        let session = try self.session()
        connected(session)
        fake.frame(
            "b1",
            Samples.state(
                hash: "h9",
                [
                    "urls": .array([.string(lan)]),
                    "services": .array([
                        .object([
                            "id": .string("gitea_d1_web"), "type": .string("web"), "title": .string("Gitea"),
                            "payload": .object(["url": .string("http://10.0.0.5:3000/")]), "source": .string("module"),
                            "app_id": .string("gitea_d1"), "name": .string("web"), "local_port": .int(27311),
                        ])
                    ]),
                    "apps": .array([
                        .object([
                            "id": .string("gitea_d1"), "title": .string("Gitea"), "source": .string("module"),
                            "local_name": .string("gitea.lab.localhost"),
                        ])
                    ]),
                    "terminals": .array([
                        .object([
                            "device_id": .string("d1"), "name": .string("lab"), "accounts": .array([.string("iffi")]),
                        ])
                    ]),
                ]))
        XCTAssertTrue(RunLoopWait.until { !session.view.apps.isEmpty })
        XCTAssertEqual(session.view.services.first?.localPort, 27311)
        XCTAssertEqual(session.view.services.first?.appId, "gitea_d1")
        XCTAssertEqual(session.view.terminals.first?.accounts, ["iffi"])
        XCTAssertEqual(store.get("b1")?.gatewayUrls, [lan])
        XCTAssertTrue(RunLoopWait.until { self.fake.written("report").contains { $0.text("state_hash") == "h9" } })
    }

    func testAStatesServerAddressesAreKeptOnTheBinding() throws {
        let session = try self.session()
        connected(session)
        fake.frame(
            "b1",
            Samples.state(
                hash: "h9", ["urls": .array([.string(lan), .string(relay)]), "ssh_relay_url": .string(relay)]))
        XCTAssertTrue(RunLoopWait.until { self.store.get("b1")?.sshRelayUrl == self.relay })
        XCTAssertEqual(store.get("b1")?.serverPaths, [relay: .sshRelay])
    }

    func testAStateNamingANewServerAddressStartsARoundAndOneWithNothingNewDoesNot() throws {
        var binding = Samples.binding
        binding.gatewayUrls = [lan, relay]
        let session = try self.session(binding)
        connected(session)
        let state = Samples.state(
            hash: "h9", ["urls": .array([.string(lan), .string(relay)]), "ssh_relay_url": .string(relay)])
        fake.frame("b1", state)
        XCTAssertTrue(RunLoopWait.until { self.fake.sent("round").count == 1 })
        let candidates = (fake.sent("dial").last?["candidates"]?.arrayValue ?? []).compactMap(\.objectValue).map {
            "\($0.text("address")) \($0.text("path"))"
        }
        XCTAssertTrue(candidates.contains("\(relay) ssh_relay"))
        fake.frame("b1", state)
        RunLoopWait.turn()
        XCTAssertEqual(fake.sent("round").count, 1)
    }

    func testARelayAddressTheBindingKeepsIsRankedBeforeAnyState() throws {
        var binding = Samples.binding
        binding.gatewayUrls = [lan, relay]
        binding.sshRelayUrl = relay
        let session = try self.session(binding)
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        let dial = try XCTUnwrap(fake.sent("dial").first)
        let candidates = (dial["candidates"]?.arrayValue ?? []).compactMap(\.objectValue).map {
            "\($0.text("address")) \($0.text("path"))"
        }
        XCTAssertTrue(candidates.contains("\(relay) ssh_relay"))
        XCTAssertEqual(session.view.connection, .connecting)
    }

    func testACloudflareHostnameIsItsOwnPathRankedBeforeTheRelayAndTakesNoPort() throws {
        var binding = Samples.binding
        binding.gatewayUrl = cloudflare
        binding.gatewayUrls = [cloudflare, lan, relay, "cf://other.example.com:443"]
        binding.sshRelayUrl = relay
        binding.overlays = [ChannelOverlay(provider: "netbird", hubAddress: "100.88.0.1")]
        let session = try self.session(binding)
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        let dial = try XCTUnwrap(fake.sent("dial").first)
        let candidates = (dial["candidates"]?.arrayValue ?? []).compactMap(\.objectValue).map {
            "\($0.text("address")) \($0.text("path"))"
        }
        XCTAssertEqual(
            candidates,
            ["tcp://100.88.0.1:8443 netbird", "\(cloudflare) cloudflare", "\(lan) lan", "\(relay) ssh_relay"])
        XCTAssertTrue(
            RunLoopWait.until { session.view.paths.map(\.path) == ["lan", "netbird", "cloudflare", "ssh_relay"] })
    }

    func testASessionThroughCloudflareKeepsTheTcpAddressAsTheHubs() throws {
        var binding = Samples.binding
        binding.hubId = ""
        binding.gatewayUrls = [lan, cloudflare]
        let session = try self.session(binding)
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        let opened: [String: JSONValue] = [
            "address": .string(cloudflare), "path": .string("cloudflare"), "handshake_ms": .int(9),
        ]
        fake.event("session_open", "b1", opened)
        XCTAssertTrue(RunLoopWait.until { !self.fake.written("hello").isEmpty })
        fake.frame("b1", Samples.welcome)
        XCTAssertTrue(RunLoopWait.until { session.view.isConnected })
        XCTAssertTrue(RunLoopWait.until { self.store.get("b1")?.hubId == "hub-1" })
        XCTAssertEqual(store.get("b1")?.gatewayUrl, lan)
        XCTAssertEqual(session.view.connectedAddress, cloudflare)
    }

    func testAServiceFrameIsAnsweredByTheReplyOfItsRequest() throws {
        let session = try self.session()
        connected(session)
        var answer: Result<[String: JSONValue], ClientError>?
        session.openService(args: ["id": .string("rdp_d1")]) { answer = $0 }
        XCTAssertTrue(RunLoopWait.until { !self.fake.written("service").isEmpty })
        let service = try XCTUnwrap(fake.written("service").first)
        XCTAssertEqual(GoldenSchema.problems(.object(service.filter { $0.key != "type" }), "ChannelService"), [])
        fake.frame(
            "b1",
            [
                "type": .string("reply"), "request": .string(service.text("request")), "code": .string(""),
                "params": .object(["password": .string("seat")]),
            ])
        XCTAssertTrue(RunLoopWait.until { answer != nil })
        guard case .success(let material) = answer else { return XCTFail("the reply was refused") }
        XCTAssertEqual(material.text("password"), "seat")
    }

    func testAReplyThatNeverComesIsUnreachableAtItsTimeout() throws {
        let session = try self.session()
        connected(session)
        var answer: Result<[String: JSONValue], ClientError>?
        session.stopSession("s1") { answer = $0 }
        XCTAssertTrue(RunLoopWait.until { !self.fake.written("stop_session").isEmpty })
        clock.advance(by: Channel.streamTimeoutSeconds)
        guard case .failure(let refusal) = answer else { return XCTFail("the stop was answered") }
        XCTAssertEqual(refusal.code, Channel.codeHubUnreachable)
    }

    func testARoundThatEndsWithNoSessionWaitsTheSecondsTheTransportNames() throws {
        let session = try self.session()
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        fake.event("round_end", "b1", ["code": .string("hub_unreachable"), "next_round_s": .int(10)])
        XCTAssertTrue(RunLoopWait.until { session.view.waitReason == .hubSilent })
        XCTAssertEqual(session.view.nextRoundAt, clock.now + 10)
        clock.advance(by: 10)
        XCTAssertEqual(session.view.connection, .connecting)
    }

    func testARunOfControlUnavailableRefusalsWritesFourLines() throws {
        var lines: [String] = []
        try store.put(Samples.binding)
        let session = HubSession(
            bindingId: "b1", store: store, transport: try XCTUnwrap(transport), machine: Samples.machine,
            clock: clock, resolveHubName: { $0(nil) }, localNetworks: { [] }, hasNetwork: { true },
            onJoined: { _, _ in }, writeLog: { lines.append($0) })
        session.start()
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        for turn in 0..<30 {
            if turn > 0 { clock.advance(by: 5) }
            let due = clock.now + 5
            fake.event("round_end", "b1", ["code": .string("control_unavailable"), "next_round_s": .int(5)])
            XCTAssertTrue(RunLoopWait.until { session.view.nextRoundAt == due })
        }
        connected(session)
        let title = Samples.binding.title
        XCTAssertEqual(
            lines.filter { $0.contains("control_unavailable") },
            [
                "hub \(title): waiting on hub_silent for 5s: control_unavailable",
                "hub \(title): waiting on hub_silent for 5s: control_unavailable, 12 times since the last line",
                "hub \(title): waiting on hub_silent for 5s: control_unavailable, 12 times since the last line",
                "hub \(title): the hub welcomed this client; refused control_unavailable 5 times since the last line",
            ])
    }

    func testAKeyThatOpensUnderNoPskIsAMismatch() throws {
        let session = try self.session()
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        fake.event("round_end", "b1", ["code": .string("hub_untrusted"), "next_round_s": .int(60)])
        XCTAssertTrue(RunLoopWait.until { session.view.waitReason == .untrusted })
    }

    func testARoundWithNoNetworkWaitsForTheNetwork() throws {
        hasNetwork = false
        let session = try self.session()
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        fake.event("round_end", "b1", ["code": .string("hub_unreachable"), "next_round_s": .int(5)])
        XCTAssertTrue(RunLoopWait.until { session.view.waitReason == .noNetwork })
        XCTAssertEqual(session.view.nextRoundAt, 0)
    }

    func testASessionAnotherClientTookWaitsForReconnectWhichDialsAgain() throws {
        let session = try self.session()
        connected(session)
        fake.event("session_end", "b1", ["code": .string("replaced")])
        XCTAssertTrue(RunLoopWait.until { session.view.waitReason == .replaced })
        XCTAssertFalse(session.refresh())
        session.reconnect()
        XCTAssertTrue(RunLoopWait.until { self.fake.sent("dial").count == 2 })
    }

    func testAHubThatDoesNotKnowTheBindingLeavesLeaveAsTheOnlyAction() throws {
        let session = try self.session()
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        fake.event("round_end", "b1", ["code": .string("binding_unknown"), "next_round_s": .int(0)])
        XCTAssertTrue(RunLoopWait.until { session.view.waitReason == .unknownDevice })
        XCTAssertTrue(session.view.isLeaveOnly)
    }

    func testASessionThatDropsReadsConnecting() throws {
        let session = try self.session()
        connected(session)
        fake.event("session_end", "b1")
        XCTAssertTrue(RunLoopWait.until { session.view.connection == .connecting })
        XCTAssertNil(session.view.rttMs)
        XCTAssertEqual(session.view.connectedAddress, "")
    }

    func testASessionRefusedMidSessionCountsDownTheTransportsWait() throws {
        let session = try self.session()
        connected(session)
        let params: JSONValue = .object(["retry_after_s": .int(5)])
        fake.frame("b1", ["type": .string("refused"), "code": .string("control_unavailable"), "params": params])
        fake.event("session_end", "b1", ["code": .string("control_unavailable"), "params": params])
        XCTAssertTrue(RunLoopWait.until { session.view.waitReason == .hubSilent })
        XCTAssertEqual(session.view.nextRoundAt, clock.now + 5)
    }

    func testASessionRefusedWithNoSecondsCountsDownAMinute() throws {
        let session = try self.session()
        connected(session)
        fake.event("session_end", "b1", ["code": .string("channel_full"), "params": .object([:])])
        XCTAssertTrue(RunLoopWait.until { session.view.waitReason == .hubSilent })
        XCTAssertEqual(session.view.nextRoundAt, clock.now + 60)
    }

    private let disabledParams: JSONValue = .object(["retry_after_s": .int(1)])

    private func refuseDisabledFrame() {
        fake.frame("b1", ["type": .string("refused"), "code": .string("client_disabled"), "params": disabledParams])
    }

    private func refuseDisabled() {
        refuseDisabledFrame()
        fake.event("session_end", "b1", ["code": .string("client_disabled"), "params": disabledParams])
    }

    private func disabledState(_ isDisabled: Bool) -> [String: JSONValue] {
        ["type": .string("state"), "hash": .string("h1"), "is_disabled": .bool(isDisabled)]
    }

    func testASessionRefusedClientDisabledReadsDisabledWithNoCountdown() throws {
        let session = try self.session()
        connected(session)
        refuseDisabled()
        XCTAssertTrue(RunLoopWait.until { session.view.isDisabled })
        XCTAssertEqual(session.view.connection, .waiting)
        XCTAssertEqual(session.view.nextRoundAt, 0)
        XCTAssertNil(session.view.waitRefusal)
    }

    func testTheRefusedFrameReadsDisabledAndEndsTheSessionBeforeItsEndArrives() throws {
        let session = try self.session()
        connected(session)
        refuseDisabledFrame()
        XCTAssertTrue(RunLoopWait.until { session.view.isDisabled })
        XCTAssertEqual(session.view.connection, .waiting)
        XCTAssertEqual(session.view.nextRoundAt, 0)
        XCTAssertNil(session.view.waitRefusal)
        XCTAssertEqual(session.view.connectedAddress, "")
        fake.event("session_end", "b1", ["code": .string("client_disabled"), "params": disabledParams])
        RunLoopWait.turn()
        XCTAssertTrue(session.view.isDisabled)
        XCTAssertEqual(session.view.connection, .waiting)
    }

    func testAClientRefusedDisabledStaysDisabledUntilTheFrameSaysEnabled() throws {
        let session = try self.session()
        connected(session)
        refuseDisabled()
        XCTAssertTrue(RunLoopWait.until { session.view.isDisabled })
        fake.event("session_open", "b1", ["address": .string(lan), "path": .string("lan"), "handshake_ms": .int(4)])
        fake.frame("b1", Samples.welcome)
        XCTAssertTrue(RunLoopWait.until { session.view.connectedAddress == self.lan })
        XCTAssertTrue(session.view.isDisabled)
        fake.frame("b1", disabledState(true))
        XCTAssertTrue(RunLoopWait.until { session.view.connection == .waiting })
        XCTAssertTrue(session.view.isDisabled)
        fake.frame("b1", disabledState(false))
        XCTAssertTrue(RunLoopWait.until { session.view.isConnected && !session.view.isDisabled })
    }

    func testAnEnableBeforeTheNextSessionReadsConnectedAtItsState() throws {
        let session = try self.session()
        connected(session)
        fake.frame("b1", disabledState(false))
        XCTAssertTrue(RunLoopWait.until { self.fake.written("report").contains { $0.text("state_hash") == "h1" } })
        refuseDisabled()
        XCTAssertTrue(RunLoopWait.until { session.view.isDisabled })
        let reports = fake.written("report").count
        fake.event("session_open", "b1", ["address": .string(lan), "path": .string("lan"), "handshake_ms": .int(4)])
        fake.frame("b1", Samples.welcome)
        XCTAssertTrue(RunLoopWait.until { self.fake.written("report").count > reports })
        let report = try XCTUnwrap(fake.written("report").last)
        // The hub sends the state only to a report whose hash differs.
        if report.text("state_hash") != "h1" { fake.frame("b1", disabledState(false)) }
        XCTAssertTrue(RunLoopWait.until { session.view.isConnected && !session.view.isDisabled })
    }

    func testARoundThatFailsAfterTheRefusalReadsTheSilentHub() throws {
        let session = try self.session()
        connected(session)
        refuseDisabled()
        XCTAssertTrue(RunLoopWait.until { session.view.isDisabled })
        fake.event("round_end", "b1", ["code": .string("hub_unreachable"), "next_round_s": .int(5)])
        XCTAssertTrue(RunLoopWait.until { session.view.waitReason == .hubSilent })
    }

    func testAMoveGreetsTheNewSessionAndStaysConnected() throws {
        let session = try self.session()
        connected(session)
        fake.event("session_open", "b1", ["address": .string(wan), "path": .string("direct"), "handshake_ms": .int(2)])
        XCTAssertTrue(RunLoopWait.until { self.fake.written("hello").count == 2 })
        XCTAssertTrue(session.view.isConnected)
        fake.frame("b1", Samples.welcome)
        XCTAssertTrue(RunLoopWait.until { session.view.connectedAddress == self.wan })
    }

    func testARefreshReportsWithIsRefreshWhileConnectedAndStartsARoundOtherwise() throws {
        let session = try self.session()
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        XCTAssertTrue(session.refresh())
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("round").isEmpty })
        fake.event("session_open", "b1", ["address": .string(lan), "path": .string("lan"), "handshake_ms": .int(4)])
        XCTAssertTrue(RunLoopWait.until { !self.fake.written("hello").isEmpty })
        fake.frame("b1", Samples.welcome)
        fake.frame("b1", Samples.state())
        XCTAssertTrue(RunLoopWait.until { !session.view.jobs.isRefreshing })
        XCTAssertTrue(session.refresh())
        XCTAssertTrue(RunLoopWait.until { self.fake.written("report").contains { $0.flag("is_refresh") } })
    }

    func testAPendingBindingSpendsItsTicketWithTheTransportsJoinThenDials() throws {
        var pending = Samples.binding
        pending.token = ""
        pending.ticket = "ticket-1"
        fake.answer = { line in
            line.text("command") == "join" ? ["binding_id": .string("c9"), "token": .string("t9")] : [:]
        }
        let session = try self.session(pending)
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        XCTAssertEqual(session.view.binding.boundId, "c9")
        let join = try XCTUnwrap(fake.sent("join").first)
        let body = join.filter { GoldenSchema.properties("ChannelJoin").contains($0.key) }
        XCTAssertEqual(GoldenSchema.problems(.object(body), "ChannelJoin"), [])
        XCTAssertEqual(join.text("ticket"), "ticket-1")
        XCTAssertEqual(join["addresses"], .array([.string(lan), .string(wan)]))
        XCTAssertEqual(store.get("b1")?.token, "t9")
        XCTAssertEqual(store.get("b1")?.boundId, "c9")
        XCTAssertEqual(store.get("b1")?.ticket, "")
        XCTAssertEqual(joined.map { "\($0.0) \($0.1)" }, ["b1 c9"])
    }

    func testARefusedTicketHoldsTheRowOnJoinRefusedWithNoRound() throws {
        var pending = Samples.binding
        pending.token = ""
        pending.ticket = "ticket-1"
        fake.answer = { line in
            line.text("command") == "join" ? ["code": .string("ticket_spent"), "params": .object([:])] : [:]
        }
        let session = try self.session(pending)
        XCTAssertTrue(RunLoopWait.until { session.view.waitReason == .joinRefused })
        XCTAssertEqual(session.view.waitRefusal?.code, "ticket_spent")
        RunLoopWait.turn()
        XCTAssertTrue(fake.sent("dial").isEmpty)
    }

    func testAPausedAdmissionKeepsTheTicketAndJoinsAgainAfterItsSeconds() throws {
        var pending = Samples.binding
        pending.token = ""
        pending.ticket = "ticket-1"
        fake.answer = { line in
            line.text("command") == "join"
                ? ["code": .string("admission_paused"), "params": .object(["retry_after_s": .int(30)])] : [:]
        }
        let session = try self.session(pending)
        XCTAssertTrue(RunLoopWait.until { session.view.waitReason == .admissionPaused })
        XCTAssertEqual(session.view.nextRoundAt, clock.now + 30)
        XCTAssertEqual(store.get("b1")?.ticket, "ticket-1")
        clock.advance(by: 30)
        XCTAssertTrue(RunLoopWait.until { self.fake.sent("join").count == 2 })
    }

    func testAJoinRefusedControlUnavailableKeepsTheTicketAndJoinsAgainAfterItsSeconds() throws {
        var pending = Samples.binding
        pending.token = ""
        pending.ticket = "ticket-1"
        fake.answer = { line in
            line.text("command") == "join"
                ? ["code": .string("control_unavailable"), "params": .object(["retry_after_s": .int(5)])] : [:]
        }
        let session = try self.session(pending)
        XCTAssertTrue(RunLoopWait.until { session.view.waitReason == .hubSilent })
        XCTAssertEqual(session.view.nextRoundAt, clock.now + 5)
        XCTAssertEqual(store.get("b1")?.ticket, "ticket-1")
        clock.advance(by: 4)
        RunLoopWait.turn()
        XCTAssertEqual(fake.sent("join").count, 1)
        clock.advance(by: 1)
        XCTAssertTrue(RunLoopWait.until { self.fake.sent("join").count == 2 })
    }

    func testAJoinRefusedControlUnavailableWithNoSecondsWaitsAMinute() throws {
        var pending = Samples.binding
        pending.token = ""
        pending.ticket = "ticket-1"
        fake.answer = { line in
            line.text("command") == "join" ? ["code": .string("control_unavailable"), "params": .object([:])] : [:]
        }
        let session = try self.session(pending)
        XCTAssertTrue(RunLoopWait.until { session.view.waitReason == .hubSilent })
        XCTAssertEqual(session.view.nextRoundAt, clock.now + Channel.backoffMaxSeconds)
    }

    func testABindingOf05DialsNothingAndWaitsForLeave() throws {
        var old = Samples.binding
        old.hubKey = ""
        let session = try self.session(old)
        XCTAssertEqual(session.view.waitReason, .joinRefused)
        XCTAssertEqual(session.view.waitRefusal?.code, Channel.codeHubKeyMissing)
        RunLoopWait.turn()
        XCTAssertTrue(fake.sent("dial").isEmpty)
    }

    func testASuspendUndialsAndTheForegroundDialsAgainAtOnce() throws {
        let session = try self.session()
        connected(session)
        session.suspend()
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("undial").isEmpty })
        XCTAssertFalse(session.view.isConnected)
        session.foreground()
        XCTAssertTrue(RunLoopWait.until { self.fake.sent("dial").count == 2 })
    }

    func testEachPingAddsAHeartbeatItsPongFillsAndTenMinutesAreKept() throws {
        let session = try self.session()
        connected(session)
        XCTAssertTrue(RunLoopWait.until { !self.fake.written("ping").isEmpty })
        XCTAssertEqual(session.view.rttHistory, [HubHeartbeat(at: clock.now)])
        let nonce = try XCTUnwrap(fake.written("ping").last?.text("nonce"))
        clock.advance(by: 0.007)
        fake.frame("b1", ["type": .string("pong"), "nonce": .string(nonce)])
        XCTAssertTrue(RunLoopWait.until { session.view.rttHistory.first?.rttMs != nil })
        XCTAssertEqual(session.view.rttHistory.first?.rttMs ?? 0, 7, accuracy: 0.001)
        clock.advance(by: Channel.pingIntervalSeconds)
        XCTAssertEqual(session.view.rttHistory.count, 2)
        XCTAssertNil(session.view.rttHistory.last?.rttMs)
        clock.advance(by: HubDetails.rttHistorySeconds)
        XCTAssertEqual(session.view.rttHistory.count, Int(HubDetails.rttHistorySeconds / Channel.pingIntervalSeconds))
    }

    func testASessionThatEndsKeepsWhenAndHowItWasConnected() throws {
        let session = try self.session()
        connected(session)
        fake.frame("b1", Samples.state(["reached_through": .string("lan")]))
        XCTAssertTrue(RunLoopWait.until { session.view.reachedThrough == "lan" })
        clock.advance(by: 30)
        fake.event("session_end", "b1")
        XCTAssertTrue(RunLoopWait.until { session.view.connection == .connecting })
        XCTAssertEqual(session.view.lastConnectedAt, clock.now)
        XCTAssertNil(session.view.connectedAt)
        XCTAssertEqual(session.view.rttHistory, [])
        XCTAssertEqual(store.get("b1")?.lastConnectedAt, clock.now)
        XCTAssertEqual(store.get("b1")?.lastReachedThrough, "lan")
        session.stop()
        let again = HubSession(
            bindingId: "b1", store: store, transport: try XCTUnwrap(transport), machine: Samples.machine,
            clock: clock, resolveHubName: { $0(nil) }, localNetworks: { [] }, hasNetwork: { true },
            onJoined: { _, _ in })
        XCTAssertEqual(again.view.lastConnectedAt, clock.now)
        XCTAssertEqual(again.view.reachedThrough, "lan")
    }

    func testAPathSwitchedOffIsNotDialledAndReadsSwitchedOff() throws {
        let session = try self.session()
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        try store.update("b1") { $0.disabledPaths = ["direct"] }
        session.pathsChanged(previous: [])
        XCTAssertTrue(RunLoopWait.until { self.fake.sent("dial").count == 2 })
        let dial = try XCTUnwrap(fake.sent("dial").last)
        let candidates = (dial["candidates"]?.arrayValue ?? []).compactMap(\.objectValue).map { $0.text("path") }
        XCTAssertEqual(candidates, ["lan"])
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("round").isEmpty })
        XCTAssertEqual(session.view.paths.map(\.result), ["", HubDetails.resultSwitchedOff])
        XCTAssertEqual(session.view.paths.map(\.isEnabled), [true, false])
    }

    func testASaveThatSwitchesOffAPathNotInUseGivesTheCandidatesAndStartsNoRound() throws {
        let session = try self.session()
        connected(session)
        try store.update("b1") { $0.disabledPaths = ["direct"] }
        session.pathsChanged(previous: [])
        XCTAssertTrue(RunLoopWait.until { self.fake.sent("dial").count == 2 })
        let candidates = (fake.sent("dial").last?["candidates"]?.arrayValue ?? []).compactMap(\.objectValue).map {
            $0.text("path")
        }
        XCTAssertEqual(candidates, ["lan"])
        XCTAssertFalse(RunLoopWait.until(seconds: 0.5) { !self.fake.sent("round").isEmpty })
        XCTAssertTrue(session.view.isConnected)
    }

    func testASaveThatSwitchesAPathOnStartsARound() throws {
        var binding = Samples.binding
        binding.disabledPaths = ["direct"]
        let session = try self.session(binding)
        connected(session)
        try store.update("b1") { $0.disabledPaths = [] }
        session.pathsChanged(previous: ["direct"])
        XCTAssertTrue(RunLoopWait.until { self.fake.sent("dial").count == 2 })
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("round").isEmpty })
    }

    func testAChannelOnAPathSwitchedOffStaysUntilTheRoundsWinnerTakesIt() throws {
        let session = try self.session()
        connected(session)
        try store.update("b1") { $0.disabledPaths = ["lan"] }
        session.pathsChanged(previous: [])
        XCTAssertTrue(RunLoopWait.until { self.fake.sent("dial").count == 2 })
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("round").isEmpty })
        let candidates = (fake.sent("dial").last?["candidates"]?.arrayValue ?? []).compactMap(\.objectValue).map {
            $0.text("path")
        }
        XCTAssertEqual(candidates, ["direct"])
        XCTAssertTrue(fake.sent("undial").isEmpty)
        XCTAssertTrue(session.view.isConnected)
    }

    func testSwitchingNetbirdOffTakesTheHubsNetbirdNameOutOfTheRound() throws {
        let name = "tcp://neon.netbird.selfhosted:8443"
        var binding = Samples.binding
        binding.gatewayUrls = [lan, wan, name]
        binding.overlays = [ChannelOverlay(provider: "netbird", hubAddress: "", fqdn: "neon.netbird.selfhosted.")]
        let session = try self.session(binding)
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        let first = (fake.sent("dial").first?["candidates"]?.arrayValue ?? []).compactMap(\.objectValue).map {
            "\($0.text("address")) \($0.text("path"))"
        }
        XCTAssertEqual(first, ["\(lan) lan", "\(wan) direct", "\(name) netbird"])
        fake.event(
            "session_open", "b1", ["address": .string(name), "path": .string("netbird"), "handshake_ms": .int(9)])
        XCTAssertTrue(RunLoopWait.until { !self.fake.written("hello").isEmpty })
        fake.frame("b1", Samples.welcome)
        XCTAssertTrue(RunLoopWait.until { session.view.isConnected })
        try store.update("b1") { $0.disabledPaths = ["netbird"] }
        session.pathsChanged(previous: [])
        XCTAssertTrue(RunLoopWait.until { self.fake.sent("dial").count == 2 })
        let again = (fake.sent("dial").last?["candidates"]?.arrayValue ?? []).compactMap(\.objectValue).map {
            $0.text("address")
        }
        XCTAssertEqual(again, [lan, wan])
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("round").isEmpty })
    }

    func testARoundsPathsGiveEachPathItsResultAndTheWelcomeStampsTheSession() throws {
        let session = try self.session()
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        XCTAssertEqual(fake.sent("dial").first?.number("protocol"), 5)
        fake.event(
            "session_open", "b1",
            ["address": .string(lan), "path": .string("lan"), "handshake_ms": .int(4), "protocol": .int(5)])
        XCTAssertTrue(RunLoopWait.until { !self.fake.written("hello").isEmpty })
        let hello = try XCTUnwrap(fake.written("hello").first)
        XCTAssertEqual(hello.number("protocol"), 5)
        XCTAssertNil(hello["is_probe"])
        var welcome = Samples.welcome
        welcome["hub_os"] = .string("linux")
        fake.frame("b1", welcome)
        XCTAssertTrue(RunLoopWait.until { session.view.isConnected })
        XCTAssertEqual(session.view.paths.map(\.result), ["", ""])
        clock.advance(by: 2)
        fake.event(
            "round_paths", "b1",
            [
                "candidates": .array([
                    .object([
                        "address": .string(lan), "path": .string("lan"), "result": .string("won"),
                        "handshake_ms": .int(4),
                    ]),
                    .object([
                        "address": .string(wan), "path": .string("direct"), "result": .string("closed"),
                        "handshake_ms": .int(38),
                    ]),
                ])
            ])
        XCTAssertTrue(RunLoopWait.until { session.view.lastRoundAt != nil })
        XCTAssertEqual(session.view.paths.map(\.path), ["lan", "direct"])
        XCTAssertEqual(session.view.paths.map(\.result), [HubDetails.resultWon, HubDetails.resultClosed])
        XCTAssertEqual(session.view.paths.map(\.handshakeMs), [4, 38])
        XCTAssertEqual(session.view.paths.map(\.address), ["192.168.1.1:8443", "203.0.113.7:8443"])
        XCTAssertEqual(session.view.lastRoundAt, clock.now)
        XCTAssertEqual(session.view.connectedAt, clock.now - 2)
        XCTAssertEqual(session.view.hubOs, "linux")
        XCTAssertNil(session.view.lastConnectedAt)
    }

    func testATestPlanProbesAHubOf5TakesTheLivePathOfAHubOf4AndReachesOneOutOfReach() throws {
        let session = try self.session()
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        XCTAssertEqual(
            session.testPlan(),
            HubTestPlan(
                paths: ["lan", "direct"],
                candidates: [
                    ChannelCandidate(address: lan, path: "lan"), ChannelCandidate(address: wan, path: "direct"),
                ],
                hello: nil, isLive: false, isReachOnly: true))
        fake.event(
            "session_open", "b1",
            ["address": .string(lan), "path": .string("lan"), "handshake_ms": .int(4), "protocol": .int(4)])
        XCTAssertTrue(RunLoopWait.until { !self.fake.written("hello").isEmpty })
        XCTAssertEqual(fake.written("hello").first?.number("protocol"), 4)
        fake.frame("b1", Samples.welcome)
        XCTAssertTrue(RunLoopWait.until { session.view.isConnected })
        let live = session.testPlan()
        XCTAssertEqual(live.paths, ["lan"])
        XCTAssertTrue(live.isLive)
        XCTAssertNil(live.hello)
        var welcome = Samples.welcome
        welcome["protocol"] = .int(5)
        fake.frame("b1", welcome)
        XCTAssertTrue(RunLoopWait.until { !session.testPlan().isLive })
        let probe = session.testPlan()
        XCTAssertEqual(probe.paths, ["lan", "direct"])
        XCTAssertFalse(probe.isReachOnly)
        XCTAssertEqual(probe.hello?["is_probe"], .bool(true))
        XCTAssertEqual(probe.hello?.number("protocol"), 5)
    }

    func testTheTransportsCountsAreReadEveryTenSecondsUnderTheFeatureOfEachStreamsEntry() throws {
        let session = try self.session()
        var counted: [String] = []
        session.onUsage = { feature, app, path, bytes in
            counted.append("\(feature) \(app.map { "\($0.name)@\($0.machine)" } ?? "-") \(path) \(bytes)")
        }
        fake.answer = { line in
            guard line.text("command") == "usage" else { return [:] }
            let stream: (String, String, Bool, Int) -> JSONValue = { kind, id, isPanel, up in
                .object([
                    "path": .string("lan"), "kind": .string(kind), "id": .string(id), "is_panel": .bool(isPanel),
                    "up": .int(up), "down": .int(1),
                ])
            }
            return [
                "session_up_bytes": .int(1200), "session_down_bytes": .int(34_000),
                "streams": .array([
                    stream("connect", "", true, 10), stream("shell", "", false, 20),
                    stream("connect", "web1", false, 30),
                    stream("connect", "share1", false, 40), stream("connect", "gone", false, 50),
                    .object(["path": .string("lan"), "kind": .string("connect"), "id": .string("web1"), "up": .int(0)]),
                ]),
            ]
        }
        connected(session)
        fake.frame(
            "b1",
            Samples.state([
                "services": .array([
                    .object([
                        "id": .string("web1"), "type": .string("web"), "title": .string("Gitea"),
                        "app_id": .string("gitea"), "device_name": .string("nmxrel"),
                    ]),
                    .object(["id": .string("share1"), "type": .string("file"), "title": .string("music")]),
                ]),
                "apps": .array([
                    .object(["id": .string("gitea"), "title": .string("Gitea"), "device_name": .string("nmxrel")])
                ]),
            ]))
        XCTAssertTrue(RunLoopWait.until { session.view.apps.count == 1 })
        XCTAssertTrue(fake.sent("usage").isEmpty)
        clock.advance(by: Channel.usageIntervalSeconds)
        XCTAssertTrue(RunLoopWait.until { counted.count == 5 })
        XCTAssertEqual(fake.sent("usage").first?.text("binding"), "b1")
        XCTAssertEqual(
            counted,
            [
                "panel - lan 11", "terminals - lan 21", "apps Gitea@nmxrel lan 31", "files - lan 41", "apps - lan 51",
            ])
        XCTAssertEqual(session.view.sessionUpBytes, 1200)
        XCTAssertEqual(session.view.sessionDownBytes, 34_000)
        clock.advance(by: Channel.usageIntervalSeconds)
        XCTAssertTrue(RunLoopWait.until { self.fake.sent("usage").count == 2 })
    }

    func testAFinishedTestIsKeptWithTheBinding() throws {
        let session = try self.session()
        let test = HubTest(
            trafficMb: 10, startedAt: 100, finishedAt: 160, isReachOnly: true,
            paths: [HubTestPath(path: "lan", result: HubDetails.resultClosed, handshakeMs: 4)])
        session.keepTest(test)
        XCTAssertEqual(store.get("b1")?.test, test)
        XCTAssertEqual(session.view.binding.test, test)
    }

    func testAPathTestStepGoesToTheTest() throws {
        let session = try self.session()
        var steps: [String] = []
        session.onTestStep = { stage, progress in steps.append("\(stage) \(progress)") }
        XCTAssertTrue(RunLoopWait.until { !self.fake.sent("dial").isEmpty })
        fake.event("path_test_step", "b1", ["stage": .string("idle"), "progress": .double(0.25)])
        XCTAssertTrue(RunLoopWait.until { steps == ["idle 0.25"] })
    }
}
