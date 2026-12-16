import Combine
import Foundation

/// The app core: it holds the one state document every page draws from, pushes each change of it whole, and
/// runs every action a page starts. Every call runs on the main queue.
final class ClientCore: ObservableObject {
    /// What this phone says about itself.
    let machine: ClientMachine

    /// Every hub joined, in the order joined.
    @Published private(set) var hubs: [HubView] = []

    /// The join a person started from the Join page.
    @Published private(set) var joining = HubJoin()

    /// What each app's row, and each hub's panel, shows of its forwards, by `<binding>/<app>`.
    @Published private(set) var forwardRows: [String: ForwardRow] = [:]

    /// Every terminal tab, in the order made.
    @Published private(set) var terminalTabs: [TerminalTab] = []

    /// The terminal tab shown, empty for none.
    @Published private(set) var activeTab = ""

    /// The machine a new terminal opens on.
    @Published private(set) var pickedMachine: TerminalMachine?

    /// The account a new terminal runs as on the picked machine, empty for its first enabled one.
    @Published private(set) var pickedAccount = ""

    /// The tabs whose Clear is still dropping what arrives.
    @Published private(set) var clearingTabs: Set<String> = []

    /// The language and the palette.
    @Published private(set) var settings: ClientSettings

    /// The sentences of the chosen language.
    @Published private(set) var words: WordCatalog

    /// The page the in-app browser shows, nil while it is closed.
    @Published var browser: BrowserTarget?

    /// The share page, nil while it is closed.
    @Published private(set) var share: ShareView?

    /// What each file entry's row shows of Open, by `<binding>/<entry>`.
    @Published private(set) var shareRows: [String: ShareRow] = [:]

    /// The shares with a login held, by `<binding>/<entry>`.
    @Published private(set) var shareLogins: Set<String> = []

    /// The shared desktops whose Connect runs, by `<binding>/<entry>`.
    @Published private(set) var desktopsConnecting: Set<String> = []

    /// The code each shared desktop's last Connect ended in, by `<binding>/<entry>`.
    @Published private(set) var desktopErrors: [String: ClientError] = [:]

    /// The desktop the open viewer shows, nil while no viewer is open.
    @Published private(set) var viewing: RemoteDesktopTarget?

    /// What the remote desktop viewer draws and sends input with.
    let remoteDesktop: RemoteDesktopCore

    /// The terminal tabs, which the Terminals page's views read the output of.
    let tabs: TerminalTabs

    /// The file entries' shares: Open, the logins, and the share the share page shows.
    let shares: ShareSessions

    private let store: BindingStore
    private let transport: ClientTransport
    private let connections: HubConnections
    private let usage: HubUsageStore
    private let tester: HubTester
    private let forwards: AppForwards
    private let desktops: RemoteDesktopSessions
    private let desktopChoices: RemoteDesktopChoiceStore
    private let settingsStore: ClientSettingsStore
    private let bundle: Bundle

    /// Start the app core.
    ///
    /// - Parameters:
    ///   - secrets: Where the bindings are kept.
    ///   - transport: The transport's local channel, not yet started.
    ///   - clock: The time and the timers.
    ///   - defaults: Where the settings and the local port table are kept.
    ///   - device: The device's name, the system's version, the architecture and the app's version.
    ///   - hasNetwork: Whether the phone has a network at all.
    ///   - resolveHubName: Calls back with the address `hub.neutrino.internal` resolves to here, or nil.
    ///   - localNetworks: The networks this phone holds an address in.
    ///   - shareClient: Makes the SMB client of one share's connection.
    ///   - remoteDesktop: What the remote desktop viewer draws and sends input with.
    ///   - usageFile: Where today's usage is kept; nil keeps it in memory alone.
    ///   - bundle: Where the word catalogs are.
    init(
        secrets: SecretStore, transport: ClientTransport, clock: ClientClock, defaults: UserDefaults,
        device: ClientDevice, hasNetwork: @escaping () -> Bool,
        resolveHubName: @escaping (@escaping (String?) -> Void) -> Void,
        localNetworks: @escaping () -> [ChannelLocalNetwork], shareClient: @escaping () -> ShareClient,
        remoteDesktop: RemoteDesktopCore, usageFile: URL? = nil,
        bundle: Bundle = .main
    ) {
        let store = BindingStore(secrets: secrets)
        let machine = ClientMachine(
            machineId: store.machineId, hostname: device.name, arch: device.arch, osVersion: device.osVersion,
            version: device.appVersion)
        let settingsStore = ClientSettingsStore(defaults: defaults)
        let settings = settingsStore.settings
        self.store = store
        self.machine = machine
        self.settingsStore = settingsStore
        self.settings = settings
        self.bundle = bundle
        self.remoteDesktop = remoteDesktop
        words = WordCatalog.load(language: settings.language, bundle: bundle)
        var leaving: ((String) -> Void)?
        let connections = HubConnections(
            store: store, transport: transport, machine: machine, clock: clock, resolveHubName: resolveHubName,
            localNetworks: localNetworks, hasNetwork: hasNetwork, onLeaving: { leaving?($0) })
        self.connections = connections
        self.transport = transport
        let usage = HubUsageStore(file: usageFile, clock: clock)
        self.usage = usage
        tester = HubTester(transport: transport, clock: clock)
        let openConnect: (String, [String: JSONValue]) -> Result<TransportStream, ClientError> = { bindingId, args in
            var open = args
            open["kind"] = .string(Channel.kindConnect)
            return connections.session(bindingId)?.openStream(open, carriage: .raw)
                ?? .failure(.refusal(Channel.codeHubUnreachable, ["detail": "this hub is not connected"]))
        }
        let material:
            (String, [String: JSONValue], @escaping (Result<[String: JSONValue], ClientError>) -> Void) -> Void = {
                bindingId, args, completion in
                guard let session = connections.session(bindingId) else {
                    completion(.failure(.refusal(Channel.codeHubUnreachable, ["detail": "this hub is not connected"])))
                    return
                }
                session.openService(args: args, completion: completion)
            }
        forwards = AppForwards(
            table: LocalPortTable(defaults: defaults), forwarder: TransportLocalForwarder(transport: transport),
            clock: clock, material: material)
        let desktopChoices = RemoteDesktopChoiceStore(defaults: defaults)
        self.desktopChoices = desktopChoices
        desktops = RemoteDesktopSessions(
            material: { bindingId, entryId, completion in
                guard let session = connections.session(bindingId) else {
                    completion(.failure(.refusal(Channel.codeHubUnreachable, ["detail": "this hub is not connected"])))
                    return
                }
                session.openService(args: ["id": .string(entryId)], completion: completion)
            },
            openConnect: openConnect, choiceOf: { desktopChoices.choice(of: $0) })
        tabs = TerminalTabs(hubOf: { connections.session($0) }, clock: clock)
        shares = ShareSessions(
            secrets: secrets, makeClient: shareClient, openConnect: openConnect, material: material)
        leaving = { [weak self] bindingId in self?.leaving(bindingId) }
        connections.onChange = { [weak self] in self?.hubsChanged() }
        forwards.onChange = { [weak self] in self?.forwardsChanged() }
        desktops.onChange = { [weak self] in self?.desktopsChanged() }
        tabs.onChange = { [weak self] in self?.tabsChanged() }
        shares.onChange = { [weak self] in self?.sharesChanged() }
        usage.onChange = { [weak self] in self?.hubsChanged() }
        tester.onChange = { [weak self] in self?.hubsChanged() }
        tester.onFinish = { bindingId, test in connections.keepTest(bindingId, test) }
        connections.onUsage = { bindingId, feature, app, path, bytes in
            usage.add(bytes, bindingId: bindingId, feature: feature, app: app, path: path)
        }
        connections.onTestStep = { [weak self] bindingId, stage, progress in
            self?.tester.step(bindingId, stage: stage, progress: progress)
        }
        shareLogins = shares.heldLogins
        transport.onForwardEnd = { [weak self] ended in self?.forwards.ended(ended) }
        transport.start()
        connections.start()
    }

    /// Join the hub a pasted, opened or scanned link names.
    ///
    /// - Parameter link: The link's text.
    func join(_ link: String) {
        connections.startJoin(link)
    }

    /// The Join page has drawn the join's end.
    func clearJoin() {
        connections.clearJoin()
    }

    /// Leave one hub.
    ///
    /// - Parameter bindingId: The binding's id.
    func leave(_ bindingId: String) {
        connections.leave(bindingId)
    }

    /// Take a hub's binding back from a socket that replaced this one.
    ///
    /// - Parameter bindingId: The binding's id.
    func reconnect(_ bindingId: String) {
        connections.reconnect(bindingId)
    }

    /// Save a hub's Configure: the paths switched off, then a round with the ones left on.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - disabledPaths: The paths switched off; at least one of the hub's paths stays on.
    func configureHub(_ bindingId: String, disabledPaths: [String]) {
        guard let hub = hubs.first(where: { $0.binding.id == bindingId }) else { return }
        let isOneLeft = hub.paths.isEmpty || hub.paths.contains { !disabledPaths.contains($0.path) }
        guard isOneLeft else {
            ClientLog.info("Configure of \(bindingId) left no path on; the save is dropped")
            return
        }
        do {
            try connections.configure(bindingId, disabledPaths: disabledPaths)
        } catch {
            ClientLog.info("Configure of \(bindingId) was not kept: \(error)")
        }
    }

    /// Press Start test on a hub's Details: every path switched on, in turn, through the transport's `path_test`;
    /// the handshake alone while the hub is not connected, and the live path alone on a hub of protocol 4.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - trafficMb: The traffic per path, in MB.
    func startTest(_ bindingId: String, trafficMb: Int) {
        guard let hub = hubs.first(where: { $0.binding.id == bindingId }), !hub.jobs.isLeaving,
            let session = connections.session(bindingId)
        else { return }
        tester.start(bindingId: bindingId, plan: session.testPlan(), trafficMb: trafficMb)
    }

    /// Write a hub's last test's report into the temporary directory, for the export picker.
    ///
    /// - Parameter bindingId: The hub.
    /// - Returns: The report's file, or nil when the hub has no finished test or the file cannot be written.
    func exportTest(_ bindingId: String) -> URL? {
        guard let hub = hubs.first(where: { $0.binding.id == bindingId }), let test = hub.test else { return nil }
        let report = HubTestReport(
            test: test, paths: hub.paths, clientVersion: machine.version, clientArch: machine.arch,
            hubSoftware: hub.software, hubOs: hub.hubOs)
        let file = FileManager.default.temporaryDirectory.appendingPathComponent(report.fileName())
        do {
            try report.data().write(to: file, options: .atomic)
        } catch {
            ClientLog.info("the test's report was not written: \(error)")
            return nil
        }
        return file
    }

    /// Write a hub's last test as the HTML report into the temporary directory, for the export picker.
    ///
    /// - Parameter bindingId: The hub.
    /// - Returns: The report's file, or nil when the hub has no finished test, the bundle carries no template or the
    ///   file cannot be written.
    func exportTestHtml(_ bindingId: String) -> URL? {
        guard let hub = hubs.first(where: { $0.binding.id == bindingId }), let test = hub.test,
            let url = bundle.url(forResource: HubDetails.reportTemplateName, withExtension: "html"),
            let template = try? String(contentsOf: url, encoding: .utf8)
        else { return nil }
        let report = HubTestHtml(
            hub: hub,
            report: HubTestReport(
                test: test, paths: hub.paths, clientVersion: machine.version, clientArch: machine.arch,
                hubSoftware: hub.software, hubOs: hub.hubOs),
            words: words, language: settings.language)
        let file = FileManager.default.temporaryDirectory.appendingPathComponent(report.fileName())
        do {
            try Data(report.html(template: template, now: Date().timeIntervalSince1970).utf8).write(
                to: file, options: .atomic)
        } catch {
            ClientLog.info("the test's HTML report was not written: \(error)")
            return nil
        }
        return file
    }

    /// Write today's usage now, as the app leaves the screen.
    func flushUsage() {
        usage.flush()
    }

    /// Refresh every hub: every error line goes, and every hub is asked again.
    func refresh() {
        tester.clearErrors()
        forwards.clearErrors()
        shares.refresh()
        desktops.clearErrors()
        connections.refresh()
    }

    /// Whether any hub refreshes now, which disables the refresh button.
    var isRefreshing: Bool { hubs.contains { $0.jobs.isRefreshing } }

    /// Press Use on an app: its forwards.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - app: The app.
    func useApp(bindingId: String, app: ChannelApp) {
        guard let hub = hubs.first(where: { $0.binding.id == bindingId }) else { return }
        forwards.use(hub: hub, app: app)
    }

    /// Press Open on an app in use: the token where its page needs one, then the in-app browser.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - app: The app.
    func openApp(bindingId: String, app: ChannelApp) {
        guard let hub = hubs.first(where: { $0.binding.id == bindingId }) else { return }
        forwards.open(hub: hub, app: app) { [weak self] url in
            self?.browser = BrowserTarget(bindingId: bindingId, url: url, title: app.title)
        }
    }

    /// Press Stop on an app in use: every forward of the app ends.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - appId: The app.
    func stopApp(bindingId: String, appId: String) {
        forwards.stop(bindingId: bindingId, appId: appId)
    }

    /// The local port an app's entry listens on: the person's number, else the hub's.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - entry: The entry.
    /// - Returns: The number.
    func localPort(bindingId: String, entry: ChannelServiceEntry) -> Int {
        forwards.port(bindingId: bindingId, entry: entry)
    }

    /// The numbers the person set for an app's entries, as its Configure dialog opens on them.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - entries: The app's entries.
    /// - Returns: Each entry's number by entry id, nil where it takes the hub's.
    func appNumbers(bindingId: String, entries: [ChannelServiceEntry]) -> [String: Int?] {
        forwards.numbers(bindingId: bindingId, entries: entries)
    }

    /// Save an app's Configure dialog.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - appId: The app.
    ///   - numbers: Each entry's number by entry id, nil to go back to the hub's.
    /// - Throws: `ClientError.refused` with the code the dialog words as `ui.reason.<code>`.
    func configureApp(bindingId: String, appId: String, numbers: [String: Int?]) throws {
        try forwards.configure(hubs: hubs, bindingId: bindingId, appId: appId, numbers: numbers)
    }

    /// Press Panel on a hub's row: a sign-in token, the panel's forward, then the in-app browser.
    ///
    /// - Parameter bindingId: The hub.
    func openPanel(_ bindingId: String) {
        let title = hubs.first { $0.binding.id == bindingId }?.binding.title ?? ""
        forwards.openPanel(bindingId: bindingId) { [weak self] url in
            self?.browser = BrowserTarget(bindingId: bindingId, url: url, title: title)
        }
    }

    /// Press Connect on a shared desktop: its seat password, its forward, then the viewer on the forward.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - entry: The entry.
    func connectDesktop(bindingId: String, entry: ChannelServiceEntry) {
        let hubName = hubs.first { $0.binding.id == bindingId }?.binding.title ?? ""
        desktops.connect(
            bindingId: bindingId, entryId: entry.id,
            name: hubName + ":" + (entry.deviceName.isEmpty ? entry.title : entry.deviceName),
            platformOs: entry.payload.text("platform_os"))
    }

    /// Close the viewer: its session and its forward end.
    func closeDesktop() {
        remoteDesktop.disconnect()
        desktops.close()
    }

    /// One shared desktop's codec and quality, as its Configure sheet opens on them.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - entryId: The entry.
    /// - Returns: The kept choice.
    func desktopChoice(bindingId: String, entryId: String) -> RemoteDesktopChoice {
        desktopChoices.choice(of: RemoteDesktopSessions.key(bindingId, entryId))
    }

    /// Save a shared desktop's Configure sheet; the next Connect asks for the choice.
    ///
    /// - Parameters:
    ///   - bindingId: The hub.
    ///   - entryId: The entry.
    ///   - choice: The codec and the quality.
    func configureDesktop(bindingId: String, entryId: String, choice: RemoteDesktopChoice) {
        desktopChoices.keep(RemoteDesktopSessions.key(bindingId, entryId), choice)
    }

    /// Keep new settings and draw every page in them.
    ///
    /// - Parameter settings: The language and the palette.
    func save(_ settings: ClientSettings) {
        settingsStore.save(settings)
        if settings.language != self.settings.language {
            words = WordCatalog.load(language: settings.language, bundle: bundle)
        }
        self.settings = settings
    }

    /// The phone's network changed: every hub runs a round now.
    func networkChanged() {
        connections.networkChanged()
    }

    /// The time iOS gives the app in the background is ending: the viewer closes with its forward, every channel
    /// closes and every forward's listener stops.
    func suspend() {
        usage.flush()
        closeDesktop()
        forwards.suspend()
        shares.suspend()
        connections.suspend()
    }

    /// The app came back to the foreground: every hub reconnects at once and every forward listens again on its
    /// number.
    func foreground() {
        connections.foreground()
        forwards.foreground()
        shares.foreground()
    }

    /// Pick the machine a new terminal opens on.
    ///
    /// - Parameter machine: The machine.
    func pickMachine(_ machine: TerminalMachine) {
        tabs.pick(machine)
    }

    /// Pick the account a new terminal runs as on the picked machine.
    ///
    /// - Parameter account: One of the machine's enabled accounts.
    func pickAccount(_ account: String) {
        tabs.pickAccount(account)
    }

    /// Press New terminal on the picked machine.
    func newTerminal() {
        guard let picked = pickedMachine,
            let machine = hubs.first(where: { $0.binding.id == picked.bindingId })?.terminals.first(where: {
                $0.deviceId == picked.deviceId
            })
        else { return }
        let account = machine.accounts.contains(pickedAccount) ? pickedAccount : machine.accounts.first ?? ""
        tabs.create(bindingId: picked.bindingId, deviceId: picked.deviceId, name: machine.name, account: account)
    }

    private func leaving(_ bindingId: String) {
        if browser?.bindingId == bindingId { browser = nil }
        if viewing?.key.hasPrefix("\(bindingId)/") == true { remoteDesktop.disconnect() }
        desktops.forget(bindingId: bindingId)
        desktopChoices.forget(bindingId: bindingId)
        forwards.forget(bindingId: bindingId)
        shares.forget(bindingId: bindingId)
        tabs.forget(bindingId: bindingId)
        tester.forget(bindingId)
        usage.forget(bindingId)
    }

    private func hubsChanged() {
        let views = connections.views
        forwards.take(views)
        shares.take(views)
        desktops.take(views)
        tabs.take(views)
        joining = connections.join
        hubs = merged(views)
    }

    private func forwardsChanged() {
        forwardRows = forwards.rows
        hubs = merged(connections.views)
    }

    private func sharesChanged() {
        share = shares.session?.view
        shareRows = shares.rows
        shareLogins = shares.heldLogins
    }

    private func desktopsChanged() {
        desktopsConnecting = desktops.connecting
        desktopErrors = desktops.errors
        viewing = desktops.viewing
    }

    private func tabsChanged() {
        terminalTabs = tabs.tabs
        activeTab = tabs.active
        pickedMachine = tabs.picked
        pickedAccount = tabs.pickedAccount
        clearingTabs = tabs.clearing
    }

    private func merged(_ views: [HubView]) -> [HubView] {
        views.map { view in
            let id = view.binding.id
            var next = view
            next.usageToday = usage.usage(of: id)
            next.test = tester.tests[id] ?? next.binding.test
            next.testRun = tester.runs[id]
            next.jobs.isTesting = tester.runs[id] != nil
            if next.jobError == nil { next.jobError = tester.errors[id] }
            guard let row = forwards.rows[AppForwards.panelKey(id)] else { return next }
            next.jobs.isOpeningPanel = row.job == .opening
            if next.jobError == nil { next.jobError = row.error }
            return next
        }
    }
}
