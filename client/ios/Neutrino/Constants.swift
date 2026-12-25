import Foundation

/// What the app names about itself: its role, its languages, its themes, its layout and its source.
enum Client {
    /// The role this app joins a hub as.
    static let role = "client"

    /// The role a hub's welcome names.
    static let hubRole = "hub"

    /// What `software` reads in the join body and the hello, before the version.
    static let softwarePrefix = "neutrino_client/"

    /// What `os` reads in the platform this app reports.
    static let platformOs = "ios"

    /// The languages every page offers, as the desktop client names them.
    static let languages = ["en", "zh-CN", "zh-TW", "ja", "ko", "tr", "ru", "de"]

    /// The parts of a Chinese language tag that ask for Traditional characters.
    static let traditionalChineseParts: Set<String> = ["tw", "hk", "mo", "hant"]

    /// The language used when the phone's own is none of `languages`.
    static let defaultLanguage = "en"

    /// The palettes the app draws itself in; `system` follows the phone.
    static let themes = ["system", "dark", "light"]

    /// The palette a fresh install draws in.
    static let defaultTheme = "system"

    /// From this width, in points, a window taller than it is wide shows the sidebar instead of the bottom bar.
    static let sidebarMinWidth: Double = 720

    /// The sidebar's width, in points.
    static let sidebarWidth: Double = 200

    /// The height of the page header, and of the sidebar's name box beside it, in points.
    static let headerHeight: Double = 48

    /// The height of the bottom bar, above the screen's safe area at its foot, in points.
    static let barHeight: Double = 56

    /// The app's licence, for the About card.
    static let licence = "AGPL-3.0"

    /// The app's source, on GitHub.
    static let sourceUrl = "https://github.com/iffiX/neutrino"

    /// Where the app's source shows a file: `{blob}/<tag>/<path>` is the file at that tag.
    static let blobUrl = "https://github.com/iffiX/neutrino/blob"

    /// The terminal view the app carries, for the About card.
    static let swiftTermName = "SwiftTerm"

    /// The SwiftTerm release `project.yml` pins.
    static let swiftTermVersion = "1.19.0"

    /// SwiftTerm's licence.
    static let swiftTermLicence = "MIT"

    /// SwiftTerm's source at the pinned release.
    static let swiftTermSourceUrl = "https://github.com/migueldeicaza/SwiftTerm/tree/v1.19.0"

    /// The SMB client the app carries, for the About card.
    static let amsmb2Name = "AMSMB2"

    /// The AMSMB2 release `project.yml` pins.
    static let amsmb2Version = "4.0.3"

    /// AMSMB2's licence, which the libsmb2 it builds makes its own.
    static let amsmb2Licence = "LGPL-2.1"

    /// AMSMB2's source at the pinned release.
    static let amsmb2SourceUrl = "https://github.com/amosavian/AMSMB2/tree/4.0.3"

    /// The SMB library AMSMB2 builds from its source, for the About card.
    static let libsmb2Name = "libsmb2"

    /// The libsmb2 version AMSMB2 4.0.3 builds.
    static let libsmb2Version = "6.1.0"

    /// libsmb2's licence.
    static let libsmb2Licence = "LGPL-2.1"

    /// The libsmb2 commit AMSMB2 4.0.3 builds.
    static let libsmb2Commit = "aff9fa6ba9f41cfd3c15d184554601ec3f6d8d03"  // scan: allow

    /// libsmb2's source at that commit.
    static let libsmb2SourceUrl = "https://github.com/sahlberg/libsmb2/tree/\(libsmb2Commit)"

    /// The remote desktop core the app carries, for the About card.
    static let rustDeskName = "RustDesk"

    /// The RustDesk release `packaging/build/build_core_rustdesk.py` pins.
    static let rustDeskVersion = "1.5.5"

    /// RustDesk's licence.
    static let rustDeskLicence = "AGPL-3.0"

    /// RustDesk's source at the pinned release.
    static let rustDeskSourceUrl = "https://github.com/rustdesk/rustdesk/tree/1.5.5"

    /// The patch the core is built with, at the app's release tag `v{version}` under `blobUrl` as `{blob}`.
    static let rustDeskPatchUrl = "{blob}/v{version}/packaging/build/build_core_rustdesk.patch"

    /// The Go modules compiled into the transport library the app embeds, as `transport/go.mod` pins them, for
    /// the About card: each one's name, version, licence and source at that version.
    static let transportModules: [(name: String, version: String, licence: String, source: String)] = [
        ("flynn/noise", "1.1.0", "BSD-3-Clause", "https://github.com/flynn/noise/tree/v1.1.0"),
        ("libp2p/go-buffer-pool", "0.0.2", "MIT", "https://github.com/libp2p/go-buffer-pool/tree/v0.0.2"),
        ("libp2p/go-yamux", "4.0.2", "MPL-2.0", "https://github.com/libp2p/go-yamux/tree/v4.0.2"),
        ("golang.org/x/crypto", "0.58.0", "BSD-3-Clause", "https://go.googlesource.com/crypto/+/v0.58.0"),
        ("golang.org/x/sys", "0.49.0", "BSD-3-Clause", "https://go.googlesource.com/sys/+/v0.49.0"),
    ]

    /// How long an armed destructive button waits for its second press.
    static let armSeconds = 5.0

    /// How long a copy button shows that it copied.
    static let copiedShownSeconds = 1.5

    /// The subsystem every log line of the app is written under.
    static let logSubsystem = "io.github.iffix.neutrino"

    /// The settings key of the language.
    static let settingsKeyLanguage = "language"

    /// The settings key of the theme.
    static let settingsKeyTheme = "theme"

    /// The settings key of the local port table.
    static let settingsKeyLocalPorts = "local_ports"

    /// The settings key of each shared desktop's codec and quality.
    static let settingsKeyDesktopChoices = "rdp_choices"

    /// Where the desktop client's word catalogs are in the app's bundle.
    static let desktopLocalesDirectory = "locales"

    /// Where the app's own word catalogs are in the app's bundle.
    static let appLocalesDirectory = "app_locales"

    /// The Keychain service every secret of the app is filed under.
    static let keychainService = "io.github.iffix.neutrino"

    /// The Keychain item the bindings are kept in.
    static let bindingsAccount = "bindings"
}

/// The channel: the link, the paths and the timings of `design/transport.md`, and the frames' numbers
/// of `design/protocol.md`.
enum Channel {
    // swift-format-ignore: AlwaysUseLowerCamelCase
    /// The protocol number this build speaks, under the one name it has in every package.
    static let PROTOCOL = 5

    /// The protocol number of a hub that reads a probe's `hello` and serves `bench`; a hub that welcomes with a
    /// lower one gets the live path's test.
    static let probeProtocolMin = 5

    /// What a pasted or scanned link starts with.
    static let linkPrefix = "neutrino://enroll/"

    /// The scheme of a hub's address this build dials, beside `cloudflareScheme`; any other is skipped.
    static let addressScheme = "tcp"

    /// The scheme of the hub's Cloudflare Tunnel hostname, `cf://<hostname>` with no port.
    static let cloudflareScheme = "cf"

    /// The hub's agent port, for an address that names none.
    static let agentPortDefault = 8443

    /// The hex characters of a static key: the hub's public key, and a binding's own private key.
    static let keyHexLength = 64

    /// The bytes of a binding's static private key.
    static let privateKeyBytes = 32

    /// The largest payload a link inflates to.
    static let linkInflatedBytesMax = 1024 * 1024

    /// The name every network a hub serves resolves to that hub's address on it.
    static let hubName = "hub.neutrino.internal"

    /// How long telling a hub of a leave may take, after this phone has forgotten the binding.
    static let leaveTellTimeoutSeconds = 5.0

    /// How long a phone with no network waits before it looks again.
    static let connectTimeoutSeconds = 10.0

    /// How often a report goes up while nothing changes.
    static let reportIntervalSeconds = 30.0

    /// How often the live session sends this phone's `ping` frame, whose `pong` measures the round trip.
    static let pingIntervalSeconds = 20.0

    /// `CLIENT_USAGE_INTERVAL_S`: how often the transport's byte counts are read while the hub is dialled.
    static let usageIntervalSeconds = 10.0

    /// The first wait after a broken wire, doubled on each failure.
    static let backoffMinSeconds = 5.0

    /// The longest wait between two rounds, and the wait after a refusal the binding survives.
    static let backoffMaxSeconds = 60.0

    /// The least time between two log lines for a binding's `control_unavailable` refusals.
    static let refusalLogIntervalSeconds = 60.0

    /// How long a refresh waits for a hub's state frame or a code before it ends.
    static let refreshTimeoutSeconds = 10.0

    /// How long a `service`, `persist` or `stop_session` frame waits for the hub's `reply`.
    static let streamTimeoutSeconds = 15.0

    /// A shell on a managed machine.
    static let kindShell = "shell"

    /// One command run on a managed machine.
    static let kindExec = "exec"

    /// One TCP connection to a published entry or to the hub's panel, carried by the hub.
    static let kindConnect = "connect"

    /// The refusal of a binding the hub does not hold.
    static let codeBindingUnknown = "binding_unknown"

    /// The refusal of a client older than the hub's floor.
    static let codeProtocolTooOld = "protocol_too_old"

    /// The refusal of a client newer than the hub.
    static let codeProtocolTooNew = "protocol_too_new"

    /// The refusal of a join while the hub has paused new enrolments; the ticket stays good.
    static let codeAdmissionPaused = "admission_paused"

    /// An address that answered under neither psk: the hub's key is not the binding's.
    static let codeHubUntrusted = "hub_untrusted"

    /// The refusal of a session whose binding another client took.
    static let codeReplaced = "replaced"

    /// The hub's refusal while its Python is away.
    static let codeControlUnavailable = "control_unavailable"

    /// The refusal that ends the session of a client the hub switched off.
    static let codeClientDisabled = "client_disabled"

    /// A binding of 0.5's shape, which this build cannot move.
    static let codeHubKeyMissing = "hub_key_missing"

    /// The codes of a round, or a join, that no address answered: the next one runs at the backoff.
    static let roundSilentCodes = ["hub_unreachable", Transport.codeMissing, Transport.codeFailed]

    /// The hub's refusals a join waits their `retry_after_s` after, else `backoffMaxSeconds`, and tries again.
    static let roundRetriedCodes = ["control_unavailable", "channel_full"]

    /// Anything on the way to the hub that did not answer.
    static let codeHubUnreachable = "hub_unreachable"

    /// A fault of this app's own, with its detail.
    static let codeClientInternal = "client_internal"

    /// The ways a client's session reaches its hub, each worded as `ui.through.<way>`.
    static let reachedThrough = [
        "lan", "netbird", "easytier", "ssh_relay", "frps", "direct", "sakurafrp", "openfrp", "chmlfrp", "cloudflare",
    ]

    /// NetBird's provider name in an overlay object.
    static let providerNetbird = "netbird"

    /// EasyTier's provider name in an overlay object.
    static let providerEasytier = "easytier"

    /// The port of an `https` address that names none.
    static let httpsDefaultPort = 443

    /// The port of an `http` address that names none.
    static let httpDefaultPort = 80

    /// Every code the hub may send this app, each worded in the catalogs.
    static let hubCodes = [
        "account_not_enabled",
        "account_unknown",
        "admission_paused",
        "agent_offline",
        "binding_unknown",
        "client_disabled",
        "connect_failed",
        "connect_limit",
        "control_unavailable",
        "hello_invalid",
        "hub_key_missing",
        "hub_unreachable",
        "hub_untrusted",
        "kind_unknown",
        "permission_denied",
        "port_not_published",
        "protocol_too_new",
        "protocol_too_old",
        "rdp_not_shared",
        "role_mismatch",
        "service_unknown",
        "session_not_owned",
        "session_unknown",
        "shell_program_unusable",
        "terminal_account_missing",
        "ticket_spent",
        "vault_locked",
        "verb_unknown",
    ]
}

/// The transport the app embeds, and its local channel.
enum Transport {
    /// The bytes of the local channel's secret, made afresh at each start and written as hex.
    static let secretBytes = 32

    /// How long a command to the transport waits for its answer.
    static let commandTimeoutSeconds = 5.0

    /// How long a `join` may take: a round's dial and handshake, then the hub's answer.
    static let joinTimeoutSeconds = 30.0

    /// How long the app waits before it opens the transport's local channel again after it dropped.
    static let reconnectSeconds = 1.0

    /// The record that accepts a stream.
    static let recordAccept: UInt8 = 2

    /// A record of a stream's bytes.
    static let recordData: UInt8 = 3

    /// A terminal's new size, `{cols, rows}`.
    static let recordResize: UInt8 = 6

    /// The record that ends a stream, `{code, params}`.
    static let recordClose: UInt8 = 8

    /// The header before each record's payload: its type and its length.
    static let recordHeaderBytes = 5

    /// The most one record's payload carries.
    static let recordBytesMax = 64 * 1024

    /// A build with no transport library.
    static let codeMissing = "transport_missing"

    /// A transport that did not start.
    static let codeFailed = "transport_failed"
}

/// The loopback forwards of the apps, the hub's panel, a share and a remote desktop.
enum Forward {
    /// The address every forward listens on.
    static let bindHost = "127.0.0.1"

    /// The address a forward a browser opens also listens on, an app's web entry's and the panel's.
    static let bindHostIpv6 = "[::1]"

    /// The host the hub's panel opens on, apart from every app's.
    static let panelHost = "localhost"

    /// The numbers a person may fix a local port to.
    static let fixedPorts = 1024...65535

    /// The numbers a forward of no app picks from, its pick kept: the panel's.
    static let pickPorts = 20000...23999

    /// A UDP `port` entry's protocol; every other entry is TCP.
    static let protocolUdp = "udp"

    /// How long after the hub closed a UDP forward's stream it is started again while its app is in use.
    static let udpRestartSeconds = 1.0

    /// The most one read of a forwarded connection copies at once.
    static let bufferBytes = 65536

    /// The entry part of the panel forward's key, `<binding>/#panel`; no published entry's id holds `#`.
    static let panelEntry = "#panel"

    /// The query parameter a web page that needs a token takes it in.
    static let tokenParameter = "tkn"
}

/// The Terminals page and its tabs.
enum TerminalPage {
    /// The output a tab keeps to draw again in a new view: the agent keeps as much.
    static let keptBytes = 256 * 1024

    /// How long a tab's stream must be quiet before Clear stops dropping what arrives.
    static let clearQuietSeconds = 0.5

    /// The longest a tab drops what arrives after Clear.
    static let clearMaxSeconds = 20.0

    /// The escape byte a terminal's key sequences start with.
    static let escape: UInt8 = 0x1b

    /// The byte Ctrl+C sends.
    static let controlC: UInt8 = 0x03

    /// The point size of the terminal's font.
    static let fontSize: Double = 13

    /// The least height of the terminal's card, in points.
    static let cardMinHeight: Double = 200

    /// The sixteen ANSI colours, the same in both themes: black, red, green, yellow, blue, magenta, cyan and
    /// white, then the bright eight in the same order. The Tango palette, xterm.js's own.
    static let ansiColors: [UInt32] = [
        0x2E3436, 0xCC0000, 0x4E9A06, 0xC4A000, 0x3465A4, 0x75507B, 0x06989A, 0xD3D7CF,
        0x555753, 0xEF2929, 0x8AE234, 0xFCE94F, 0x729FCF, 0xAD7FA8, 0x34E2E2, 0xEEEEEC,
    ]

    /// The opacity of the accent the selection is drawn in.
    static let selectionOpacity = 0.25
}

/// The share page and its SMB client.
enum SharePage {
    /// The Keychain item the kept share logins are in.
    static let loginsAccount = "share_logins"

    /// How many names an upload or a new folder tries: the name itself, then ` (1)` to ` (31)`.
    static let nameAttempts = 32

    /// How long one SMB request may take.
    static let requestTimeoutSeconds = 60.0

    /// The directory under the app's temporary directory that files are read into and picked files copied to.
    static let temporaryDirectory = "share"

    /// The characters no name in a share holds.
    static let nameForbidden = "/\\:*?\"<>|"

    /// How often a pull on the list looks whether the folder's reading ended.
    static let refreshPollNanoseconds: UInt64 = 100_000_000

    /// The code of a transfer the background's close cut.
    static let codeInterrupted = "share_interrupted"

    /// The code of a login the share rejected.
    static let codeLoginRejected = "share_login_rejected"

    /// The code a machine's share refusing the login the hub gave reads as.
    static let codeHubLoginRejected = "share_hub_login_rejected"

    /// How often a running transfer's row is drawn again with the bytes the forward has carried.
    static let progressIntervalSeconds = 0.25

    /// The bytes an upload's forward carries up beyond which a part of the file is in the share: more than the
    /// requests that open the file.
    static let partWrittenBytes: Int64 = 65536

    /// The code of an item Upload from Photos picked that the picker did not hand over.
    static let codePhotoUnavailable = "share_photo_unavailable"
}

/// The app's time in the background.
enum Background {
    /// The seconds before iOS ends the background task at which every connection is closed.
    static let closeMarginSeconds = 5.0

    /// A background time longer than this is iOS saying the app is still in front.
    static let taskSecondsMax = 600.0

    /// The background time taken when iOS names none, about what iOS 16 gives.
    static let taskSecondsAssumed = 30.0
}

/// The remote desktop viewer and the RustDesk core it drives.
enum RemoteDesktop {
    /// RustDesk's peer option naming the codec a session asks for.
    static let optionCodec = "codec-preference"

    /// The core's session option naming the picture quality, kept in the peer's `image_quality`.
    static let optionQuality = "image-quality"

    /// RustDesk's mouse event type in the low three bits of a mask: the pointer moved.
    static let mouseMove = 0

    /// RustDesk's mouse event type: a button pressed.
    static let mouseDown = 1

    /// RustDesk's mouse event type: a button released.
    static let mouseUp = 2

    /// RustDesk's mouse event type: the wheel turned; the event's y carries the steps.
    static let mouseWheel = 3

    /// The left button, above the type bits of a mask.
    static let mouseLeft = 1 << 3

    /// The right button, above the type bits of a mask.
    static let mouseRight = 2 << 3

    /// The finger travel, in points, of one wheel step in a two-finger scroll.
    static let scrollStepPoints = 9.0

    /// The change in finger spread, or the move of the fingers' centre, in points, that decides what a two-finger
    /// gesture is.
    static let pinchSlopPoints = 9.0

    /// The largest zoom a pinch reaches, over the picture fitted to the viewer.
    static let zoomMax = 6.0

    /// The RustDesk core's state: logged in, frames follow.
    static let stateConnected = 1

    /// The RustDesk core's state: the machine refused the password.
    static let stateLoginFailed = 2

    /// The RustDesk core's state: the connection ended.
    static let stateClosed = 3

    /// The pause between two typed characters, so a Linux desktop types one before the next arrives.
    static let typePaceSeconds = 0.04

    /// The last character of ASCII; text with any character above it goes to a Linux host as a paste.
    static let asciiLast: UInt32 = 0x7F

    /// The `platform_os` a desktop entry carries when the sharing machine runs Linux.
    static let platformOsLinux = "linux"

    /// The `platform_os` a desktop entry carries when the sharing machine is a Mac.
    static let platformOsDarwin = "darwin"

    /// The directory under the app's Application Support where the core keeps its configuration.
    static let coreDirectory = "rustdesk"
}

/// A hub's Details page: its paths, its heartbeats, today's usage and the performance test.
enum HubDetails {
    /// The paths in the order a round ranks them, best first, as `paths[]` lists them.
    static let pathOrder = [
        "lan", "direct", "netbird", "easytier", "frps", "sakurafrp", "openfrp", "chmlfrp", "cloudflare", "ssh_relay",
    ]

    /// The paths of a virtual network, which carry `link`.
    static let overlayPaths: Set<String> = ["netbird", "easytier"]

    /// The paths of an IP address, which carry `ip_version`.
    static let addressPaths: Set<String> = ["lan", "direct"]

    /// The paths through a frp vendor's node, with the provider's name the report writes.
    static let frpProviders = ["sakurafrp": "SakuraFrp", "openfrp": "OpenFrp", "chmlfrp": "ChmlFrp"]

    /// What a path did in a round or a test, as `paths[].result` names it.
    static let pathResults = ["won", "closed", "no_answer", "refused", "switched_off"]

    /// The results a dial of a round ends in, best first: a path's result is the best of its candidates'.
    static let roundResults = ["won", "closed", "refused", "no_answer"]

    /// A path whose handshake completed first in a round.
    static let resultWon = "won"

    /// A path whose handshake completed and whose connection closed before any `hello`.
    static let resultClosed = "closed"

    /// A path no candidate of which answered within the connect time.
    static let resultNoAnswer = "no_answer"

    /// A path every candidate of which refused the connection.
    static let resultRefused = "refused"

    /// A path switched off in Configure.
    static let resultSwitchedOff = "switched_off"

    /// How far back the round trip line of the Connection card reaches.
    static let rttHistorySeconds = 600.0

    /// The views of today's usage, in the order its tabs stand; the first is shown as the page opens.
    static let usageViews = ["feature", "app", "path"]

    /// The view of today's usage by app, with a row per app.
    static let usageViewApp = "app"

    /// The view of today's usage by path.
    static let usageViewPath = "path"

    /// The features today's usage counts, in the order the page draws them.
    static let usageFeatures = ["apps", "desktops", "files", "ai", "terminals", "panel"]

    /// The feature of an app's web and port entries.
    static let featureApps = "apps"

    /// The feature of a remote desktop's viewer.
    static let featureDesktops = "desktops"

    /// The feature of a share.
    static let featureFiles = "files"

    /// The feature of a terminal.
    static let featureTerminals = "terminals"

    /// The feature of the hub's panel.
    static let featurePanel = "panel"

    /// The feature of the AI gateway.
    static let featureAi = "ai"

    /// The feature each entry type's streams count under; an entry of no type here counts under apps.
    static let featureOfType = [
        "web": featureApps, "port": featureApps, "rdp": featureDesktops, "file": featureFiles, "ai": featureAi,
        "ssh": featureTerminals,
    ]

    /// The file today's usage is kept in, under the app's Application Support.
    static let usageFileName = "usage.json"

    /// The longest a count of today's usage waits before it is written.
    static let usageWriteSeconds = 60.0

    /// The longest a count of today's usage waits before the pages see it.
    static let usageShowSeconds = 2.0

    /// The rows of today's usage by app in view, the rest scrolled inside the card.
    static let usageAppRowsShown = 8

    /// The traffic a test may spend per path, in MB.
    static let testTrafficMb = [1, 10, 100]

    /// The traffic a test spends per path before a person picks another.
    static let testTrafficDefaultMb = 10

    /// `RoundTripTimeout`: the longest a test waits for one round trip, in milliseconds.
    static let roundTripTimeoutMs = 3000.0

    /// The round trips of a path's quiet connection.
    static let idleRoundTrips = 200

    /// The longest a download or an upload of a test runs.
    static let loadSeconds = 10.0

    /// The bytes of the MB a test's traffic is counted in.
    static let bytesPerMb = 1_000_000

    /// The steps a path of a running test is in, as `test_run.paths[].stage` names them.
    static let testStages = ["waiting", "handshake", "idle", "download", "upload", "done"]

    /// The steps the transport's `path_test_step` names, in their order.
    static let testSteps = ["handshake", "idle", "download", "upload"]

    /// The step a path of a running test waits in before its turn.
    static let stageWaiting = "waiting"

    /// The step a path of a running test ends at.
    static let stageDone = "done"

    /// `CLIENT_TEST_PATH_TIMEOUT_S`: the longest one path's `path_test` may take before its answer is given up.
    static let testPathTimeoutSeconds = 90.0

    /// The code that ends a test: the hub serves another test's `bench`.
    static let codeBenchBusy = "bench_busy"

    /// The figures a path's `path_test` answer may carry, as `test.paths[]` holds them.
    static let figureFields = [
        "handshake_ms", "rtt_p50_ms", "rtt_p95_ms", "rtt_p99_ms", "jitter_ms", "timeout_pct", "down_mbps", "up_mbps",
        "down_loss_pct", "up_loss_pct", "loaded_rtt_p95_ms",
    ]

    /// The report's `format`.
    static let reportFormat = "neutrino-path-test/1"

    /// The start of the report's file name; the date and `.json` or `.html` follow.
    static let reportFilePrefix = "neutrino-path-test-"

    /// The HTML report's template in the app's bundle, `report.html`, taken from the desktop client's page.
    static let reportTemplateName = "report"

    /// Terminal: the idle p95 within which the use is good, then usable.
    static let fitTerminalP95Ms = [100.0, 250.0]

    /// Web apps: the idle p95 within which the use is good, then usable.
    static let fitWebP95Ms = [80.0, 200.0]

    /// Web apps: the download at least which the use is good, then usable.
    static let fitWebDownMbps = [10.0, 3.0]

    /// Remote desktop: the download at least which the use is good, then usable.
    static let fitDesktopDownMbps = [20.0, 8.0]

    /// Remote desktop: the p95 under download within which the use is good, then usable.
    static let fitDesktopLoadedMs = [120.0, 300.0]

    /// Files: the download at least which the use is good, then usable.
    static let fitFilesDownMbps = [50.0, 10.0]

    /// The width of a chart row's words, in points.
    static let chartLabelWidth = 84.0

    /// The width of a row's words in today's usage by app, in points.
    static let chartLongLabelWidth = 150.0

    /// The room a bar of today's usage leaves at its track's end for its bytes, in points.
    static let barValueRoom = 76.0

    /// The width of the step a path of a running test is in, in points.
    static let stageWidth = 72.0

    /// The height of one row of a chart, in points.
    static let chartRowHeight = 30.0

    /// The units a count of bytes is written in, each a thousand of the one before.
    static let byteUnits = ["B", "KB", "MB", "GB", "TB"]

    /// What a figure that is not there reads as.
    static let emptyValue = "—"
}
