"""Fixed values of the client.

Anything a person changes lives in the client's own configuration directory;
this file holds only what is wired into the protocol and the desktop.
"""

# The languages every localized surface offers; anything else reads as the
# default.
CLIENT_LANGUAGES = ("en", "zh-CN", "zh-TW", "ja", "ko", "tr", "ru", "de")
CLIENT_DEFAULT_LANGUAGE = "en"

# The palettes the window draws itself in; ``system`` follows the desktop's
# own scheme, and anything else reads as the default.
CLIENT_THEMES = ("system", "dark", "light")
CLIENT_DEFAULT_THEME = "dark"
# The terminal's font size in pixels: the default and the range Ctrl+plus and
# Ctrl+minus move it in.
CLIENT_TERMINAL_FONT_SIZE = 13
CLIENT_TERMINAL_FONT_SIZE_MIN = 8
CLIENT_TERMINAL_FONT_SIZE_MAX = 32

# The protocol number this build speaks. The name has no package prefix:
# one number has one name in every package.
PROTOCOL = 5
CLIENT_ROLE = "client"
# What ``software`` reads in the join body and the hello, before the version.
CLIENT_SOFTWARE_PREFIX = "neutrino_client/"
# The refusal of a client older than the hub's floor: the row says to
# update the client.
CLIENT_REFUSAL_CODE_PROTOCOL_TOO_OLD = "protocol_too_old"
# The refusals the hub answers a protocol number it does not speak with.
CLIENT_PROTOCOL_REFUSAL_CODES = (
    CLIENT_REFUSAL_CODE_PROTOCOL_TOO_OLD,
    "protocol_too_new",
)
# The one refusal that unbinds: the hub holds no such binding.
CLIENT_REFUSAL_CODE_BINDING_UNKNOWN = "binding_unknown"
# The one refusal of a join that keeps the ticket: the hub paused new
# enrolments, and the join runs again after the seconds it names.
CLIENT_REFUSAL_CODE_ADMISSION_PAUSED = "admission_paused"
# The hub's refusal while its Python is away.
CLIENT_REFUSAL_CODE_CONTROL_UNAVAILABLE = "control_unavailable"
# The refusal that ends the session of a client the hub switched off.
CLIENT_REFUSAL_CODE_DISABLED = "client_disabled"

# What the hub answers as in its welcome.
CLIENT_HUB_ROLE = "hub"

# The client's transport: the Go program the resident runs as its child, in
# the person's own account, which holds a session to every hub and every
# forward. The resident starts it with the mode, the listener and the state
# directory named below and writes the local channel's secret, 64 hex
# characters, as the first line of its standard input, which stays open: the
# transport ends when it closes. ``NEUTRINO_TRANSPORT_BIN`` names another
# program.
CLIENT_TRANSPORT_PROGRAM = "neutrino_transport"
CLIENT_TRANSPORT_MODE = "client"
CLIENT_TRANSPORT_LISTEN_FLAG = "--listen"
CLIENT_TRANSPORT_STATE_DIR_FLAG = "--state-dir"
CLIENT_TRANSPORT_BIN_ENV = "NEUTRINO_TRANSPORT_BIN"
CLIENT_TRANSPORT_SOCKET_NAME = "transport.sock"
CLIENT_TRANSPORT_PIPE_NAME_PREFIX = "neutrino_client_transport_"
CLIENT_TRANSPORT_LOG_NAME = "transport.log"
CLIENT_TRANSPORT_SECRET_BYTES = 32
# How long the transport may take to listen once started, how long an
# answer to a command may take, and the wait before a transport that ended
# is started again, doubling from the least to the most.
CLIENT_TRANSPORT_START_TIMEOUT_S = 10
CLIENT_TRANSPORT_COMMAND_TIMEOUT_S = 5
CLIENT_TRANSPORT_RESTART_MIN_S = 1
CLIENT_TRANSPORT_RESTART_MAX_S = 30
# How long the transport is given to end once its standard input closes.
CLIENT_TRANSPORT_STOP_TIMEOUT_S = 5
# A join dials as a round does and waits for the hub's answer, within the
# hub's admission time.
CLIENT_JOIN_TIMEOUT_S = 30
# The address scheme every link and state names, and the scheme of the
# hub's Cloudflare Tunnel hostname, whose path is ``cloudflare``; an
# address of any other scheme is skipped.
CLIENT_ADDRESS_SCHEME = "tcp"
CLIENT_CLOUDFLARE_SCHEME = "cf"
CLIENT_CLOUDFLARE_PATH = "cloudflare"

# The stream kinds a client opens: a ``shell`` carries terminal bytes both
# ways, an ``exec`` runs one command, and a ``connect`` carries one TCP
# connection, or a UDP entry's datagrams, to a published entry or to the
# hub's panel.
CLIENT_STREAM_KIND_SHELL = "shell"
CLIENT_STREAM_KIND_EXEC = "exec"
CLIENT_STREAM_KIND_CONNECT = "connect"

# How often an unbound resident looks at its configuration again.
CLIENT_IDLE_POLL_INTERVAL_S = 2
# How long telling a hub of a leave may take in all, after the binding is gone.
CLIENT_LEAVE_TELL_TIMEOUT_S = 5
# The transport's redial backoff, which a round's countdown mirrors when the
# transport names no time of its own, and the wait after a refusal the
# binding survives.
CLIENT_BACKOFF_MIN_S = 5
CLIENT_BACKOFF_MAX_S = 60
# The least time between two log lines for a binding's
# ``control_unavailable`` refusals.
CLIENT_REFUSAL_LOG_INTERVAL_S = 60
# How long a refresh waits for a hub's answer before it ends by itself.
CLIENT_REFRESH_TIMEOUT_S = 10
# How long a notice the page shows above the hubs stays.
CLIENT_NOTICE_S = 60
# How often the wall clock watch of core/monotonic_wait.py compares the wall
# clock with the monotonic clock, and how far back the wall clock goes before
# it wakes the waiters.
CLIENT_WALL_CLOCK_WATCH_S = 1.0
CLIENT_WALL_CLOCK_BACK_MIN_S = 0.5
# The shortest wait before a join the hub paused is tried again.
CLIENT_JOIN_RETRY_MIN_S = 1
# The name every network a hub serves resolves to that hub's address on it.
# It is one of the addresses a round dials, resolved by the transport.
CLIENT_HUB_NAME = "hub.neutrino.internal"

# How often a report goes up while nothing changes.
CLIENT_REPORT_INTERVAL_S = 30
# How long asking the system for this machine's networks may take.
CLIENT_LOCAL_NETWORKS_TIMEOUT_S = 10
# How often a hub session asks the system for this machine's networks again
# when its route to the hub did not change.
CLIENT_LOCAL_NETWORKS_REFRESH_S = 60
# How often the client sends a ping frame on the live session; the pong that
# echoes its nonce sets the round trip.
CLIENT_PING_INTERVAL_S = 20
# The paths a candidate address reaches the hub by, best first: a round a
# network change starts takes a live channel only on a better path.
CLIENT_PATH_RANKS = {
    "lan": 1,
    "direct": 2,
    "netbird": 3,
    "easytier": 3,
    "tailscale": 3,
    "frps": 4,
    "sakurafrp": 4,
    "openfrp": 4,
    "chmlfrp": 4,
    "cloudflare": 5,
    "ssh_relay": 6,
}
# The paths through a server outside the box, each the path of the address
# the hub's state names as ``<path>_url``.
CLIENT_SERVER_PATHS = ("ssh_relay", "frps", "sakurafrp", "openfrp", "chmlfrp")
# The paths of a hub's virtual networks.
CLIENT_OVERLAY_PATHS = ("netbird", "easytier", "tailscale")
# Each virtual network's engine by the name a sentence gives it.
CLIENT_OVERLAY_TITLES = {
    "netbird": "NetBird",
    "easytier": "EasyTier",
    "tailscale": "Tailscale",
}
# A path's result in a round, best first, as the transport's round_paths
# names each candidate's.
CLIENT_ROUND_RESULTS = ("won", "closed", "refused", "no_answer")
# How long the heartbeats of the Details page's round trip line reach back.
CLIENT_RTT_HISTORY_S = 600
# How often the client reads its transport's byte counts, and the least time
# between two writes of today's counts onto the binding.
CLIENT_USAGE_INTERVAL_S = 10
CLIENT_USAGE_SAVE_INTERVAL_S = 60
# The features today's usage counts, in the order the page shows them.
CLIENT_USAGE_FEATURES = ("apps", "desktops", "files", "ai", "terminals", "panel")
# The performance test: the traffic per path a person picks from, the one
# picked first, the round trip timeout, the idle round trips and the seconds
# each direction loads for, as the transport runs them.
CLIENT_TEST_TRAFFIC_MB = (1, 10, 100)
CLIENT_TEST_TRAFFIC_DEFAULT_MB = 10
CLIENT_TEST_ROUND_TRIP_TIMEOUT_MS = 3000
CLIENT_TEST_IDLE_ROUND_TRIPS = 200
CLIENT_TEST_LOAD_SECONDS = 10
# The longest one path's test may take before the core gives up on its answer.
CLIENT_TEST_PATH_TIMEOUT_S = 90
# The report's format and its file name's start.
CLIENT_TEST_REPORT_FORMAT = "neutrino-path-test/1"
CLIENT_TEST_REPORT_PREFIX = "neutrino-path-test-"
# The HTML report's template among the page's files.
CLIENT_TEST_REPORT_TEMPLATE = "report.html"
# The protocol number of a hub that reads a probe and serves a bench.
CLIENT_PROBE_PROTOCOL_MIN = 5
# How long a ``service``, ``persist`` or ``stop_session`` frame waits for
# the hub's reply.
CLIENT_STREAM_TIMEOUT_S = 15
# The most one record carries.
CLIENT_RECORD_BYTES_MAX = 64 * 1024
# A terminal's Clear drops the output until the stream has been quiet this
# long, and for this long at most.
CLIENT_TERMINAL_CLEAR_QUIET_S = 0.5
CLIENT_TERMINAL_CLEAR_MAX_S = 20

# The files under the platform's configuration directory.
CLIENT_CONFIG_FILE_NAME = "client.json"
CLIENT_STATE_FILE_NAME = "state.json"
CLIENT_MOUNT_CREDENTIALS_DIR_NAME = "mount_credentials"
# Where a tool's own configuration is kept while the hub has replaced it.
CLIENT_ORIGINAL_DIR_NAME = "original"

# The local control channel: a per-person socket the CLI and the window
# reach the resident over.
CLIENT_CONTROL_SOCKET_NAME = "client.sock"
# The lock file beside the control socket, which the resident holds for its
# whole life: the one owner of the socket's path.
CLIENT_CONTROL_LOCK_NAME = "client.lock"
CLIENT_CONTROL_PIPE_PREFIX = "\\\\.\\pipe\\"
CLIENT_CONTROL_PIPE_NAME_PREFIX = "neutrino_client_"
CLIENT_CONTROL_REQUEST_TIMEOUT_S = 5
# How many times a socket path that refuses a connection is tried before it
# is judged dead, the wait between two tries, and how long one try waits.
CLIENT_SOCKET_LIVENESS_TRIES = 3
CLIENT_SOCKET_LIVENESS_RETRY_S = 0.5
CLIENT_SOCKET_LIVENESS_TIMEOUT_S = 1
# The one route an elevated caller of any account may take: an installer
# asking the client to quit.
CLIENT_CONTROL_ELEVATED_ROUTE = "/api/quit"
# How often the resident asks the client daemon again to hold the machine,
# so the hold outlives a restart of the daemon; and how long one ask may
# take.
CLIENT_HOLD_RENEW_S = 10
CLIENT_HOLD_TIMEOUT_S = 2

# The name the packages install the launcher and the icon under.
CLIENT_DESKTOP_NAME = "neutrino_client"
# What the window and the tray say, as catalog keys: the words themselves
# are in the catalogs, in every language the client offers.
CLIENT_GUI_WINDOW_TITLE_KEY = "ui.window.title"
CLIENT_TRAY_OPEN_LABEL_KEY = "ui.tray.open"
CLIENT_TRAY_QUIT_LABEL_KEY = "ui.tray.quit"
# The tray's faces, files of images/icons/neutrino_client.
CLIENT_TRAY_FACE_CONNECTED = "wink"
CLIENT_TRAY_FACE_CONNECTING = "waiting"
CLIENT_TRAY_FACE_UNREACHABLE = "error"
CLIENT_TRAY_FACE_IDLE = "sleep"
CLIENT_TRAY_FACES = (
    CLIENT_TRAY_FACE_CONNECTED,
    CLIENT_TRAY_FACE_CONNECTING,
    CLIENT_TRAY_FACE_UNREACHABLE,
    CLIENT_TRAY_FACE_IDLE,
)
CLIENT_GUI_WINDOW_WIDTH = 1080
CLIENT_GUI_WINDOW_HEIGHT = 640
CLIENT_GUI_WINDOW_MIN_WIDTH = 720
CLIENT_GUI_WINDOW_MIN_HEIGHT = 480
# The catalog key of the save dialog's title, and its key for an HTML file.
CLIENT_GUI_SAVE_TITLE_KEY = "ui.test.export"
CLIENT_GUI_SAVE_HTML_TITLE_KEY = "ui.test.export_html"
# What the window's frame and title bar take beyond its page, kept free of
# the screen's work area when the window opens smaller than its default.
CLIENT_GUI_WINDOW_FRAME_ROOM = 48
# The WebKit2 ABIs the Linux window opens on, newest first: each API version
# with the library carrying it. 4.1 is the libsoup3 ABI and 4.0 the libsoup2
# one; a distribution carries one, the other, or both.
CLIENT_WEBKITGTK_ABIS = (
    ("4.1", "libwebkit2gtk-4.1.so.0"),
    ("4.0", "libwebkit2gtk-4.0.so.37"),
)

# Where the packages install the client and the binaries it carries.
CLIENT_INSTALL_PREFIX_LINUX = "/opt/neutrino/client"

# Where the agent's package puts its program; while it stands, this
# machine's AI tools are set from the hub's panel and the AI page is held.
CLIENT_AGENT_PROGRAM_DIR_LINUX = "/opt/neutrino/agent"
CLIENT_AGENT_PROGRAM_DIR_DARWIN = "/Library/Application Support/Neutrino/agent/app"
CLIENT_AGENT_PROGRAM_SUBDIR_WINDOWS = ("Neutrino", "agent")
CLIENT_BUNDLED_PATHS_LINUX = {
    "neutrino_transport": "bin/neutrino_transport",
    "cc-switch-headless": "bin/cc-switch-headless",
    "rustdesk": "rustdesk/rustdesk",
    "easytier-core": "easytier/easytier-core",
    "easytier-cli": "easytier/easytier-cli",
}
CLIENT_BUNDLED_PATHS_WINDOWS = {
    "neutrino_transport": "bin\\neutrino_transport.exe",
    "cc-switch-headless": "bin\\cc-switch-headless.exe",
    "rustdesk": "bin\\rustdesk.exe",
    "easytier-core": "bin\\easytier-core.exe",
    "easytier-cli": "bin\\easytier-cli.exe",
    "tun2socks": "bin\\tun2socks.exe",
}
# Under the app bundle's Contents directory, beside the MacOS directory the
# compiled package runs from.
CLIENT_BUNDLED_PATHS_DARWIN = {
    "neutrino_transport": "Resources/bin/neutrino_transport",
    "cc-switch-headless": "Resources/bin/cc-switch-headless",
    "rustdesk": "Resources/rustdesk/RustDesk.app/Contents/MacOS/RustDesk",
    "easytier-core": "Resources/easytier/easytier-core",
    "easytier-cli": "Resources/easytier/easytier-cli",
}

# A share's mount on Linux, made by the client daemon: the one server it
# mounts from, the name of the credentials file of a mount in the daemon's
# run directory, how long ``mount.cifs`` may take, and how long the resident
# waits for the daemon's answer.
CLIENT_MOUNT_SHARE_HOST = "127.0.0.1"
CLIENT_MOUNT_CREDENTIALS_NAME = "share_mount.credentials"
CLIENT_MOUNT_TIMEOUT_S = 90
CLIENT_MOUNT_REQUEST_TIMEOUT_S = 120
# The share refusals a person has to act on; a record with one of these
# waits for its login or its share to be changed rather than being mounted
# again on the timer. An unreachable host is not among them: the network
# comes back on its own.
CLIENT_MOUNT_SETTLED_CODES = (
    "mount_not_authorized",
    "mount_request_invalid",
    "mount_timed_out",
    "share_login_rejected",
    "share_hub_login_rejected",
    "share_access_denied",
    "share_not_found",
    "share_session_conflict",
    "files_adapter_unavailable",
)
# pkexec's own exit statuses for a person who declined or was not allowed.
CLIENT_PKEXEC_REFUSAL_EXIT_CODES = (126, 127)

# How often a record this run attached and lost is mounted again.
CLIENT_MOUNT_RECHECK_INTERVAL_S = 60

# How long the four release steps of a quit are given together. A step past
# its share of what is left is given up and the next one runs.
CLIENT_SHUTDOWN_DEADLINE_S = 10

# How long reading this person's clipboard for a paste may take.
CLIENT_CLIPBOARD_TIMEOUT_S = 5

# The resident's own log, beside its state; one file, kept to a size, the
# previous one beside it. A window process has no terminal to speak to.
CLIENT_LOG_FILE_NAME = "client.log"
CLIENT_LOG_KEEP_BYTES = 1024 * 1024
# The 0600 file a start opened with a join link leaves the client it starts,
# under the configuration directory, read and deleted at that client's start.
CLIENT_JOIN_LINK_FILE_NAME = "join_link"

# The daemons the packages carry and register as system services: the
# client daemon, which runs EasyTier's core and which the client asks over
# its socket, NetBird's and Tailscale's. None asks the person for an
# administrator. What the machine
# accumulated for them: under /var/lib on Linux, and the client's state
# directory of the one Neutrino tree elsewhere, under /Library/Application
# Support on macOS and %PROGRAMDATA% on Windows.
CLIENT_STATE_DIR_LINUX = "/var/lib/neutrino/client"
CLIENT_STATE_SUBDIR_WINDOWS = ("Neutrino", "client", "state")
CLIENT_STATE_DIR_DARWIN = "/Library/Application Support/Neutrino/client/state"
CLIENT_DAEMON_SERVICE_WINDOWS = "NeutrinoClientDaemon"
CLIENT_DAEMON_LAUNCHD_LABEL = "com.neutrino.client.daemon"
CLIENT_LAUNCHD_DAEMONS_DIR = "/Library/LaunchDaemons"
# The one RPC portal the EasyTier core listens on, for every network it
# runs: a command-line flag of the core, never a line of a network's file.
# 15888 is the hub's own.
CLIENT_EASYTIER_RPC_PORTAL = "127.0.0.1:15889"
# The file suffix of one EasyTier network's configuration.
CLIENT_EASYTIER_CONFIG_SUFFIX = ".toml"
# How long one run of an overlay CLI may take: joining waits for the
# management server, as long as the login stage may; a status is local.
CLIENT_OVERLAY_JOIN_TIMEOUT_S = 90
CLIENT_OVERLAY_STATUS_TIMEOUT_S = 10
# How often each network that is on is asked whether it still stands.
CLIENT_OVERLAY_POLL_INTERVAL_S = 15
# The shortest prefix a subnet route of a virtual network may have. A
# broader route is never taken, the default route among them.
CLIENT_OVERLAY_ROUTE_PREFIX_MIN = 8
# Where a network's subnet routes stand while the switch is on: every route
# taken, or none while one overlaps a network of this machine.
CLIENT_OVERLAY_ROUTES_ACCEPTED = "accepted"
CLIENT_OVERLAY_ROUTES_HELD = "held"
# One connect, the ``login`` stage: the engine up and an address on the
# network within its limit, looked at this often.
CLIENT_OVERLAY_LOGIN_TIMEOUT_S = 90
CLIENT_OVERLAY_CONNECT_POLL_S = 1

# The client daemon: a long-running process of this package, root on Linux
# and macOS and SYSTEM on Windows, the client's one privileged part. It
# answers one JSON request per connection on a local socket every account on
# the machine may open, reads the asking account and process from the
# socket, and changes the machine for the holding client alone.
CLIENT_DAEMON_VERB = "client-daemon"
CLIENT_DAEMON_SOCKET_PATH_LINUX = "/run/neutrino/client/daemon.sock"
CLIENT_DAEMON_SOCKET_PATH_DARWIN = "/var/run/neutrino/client/daemon.sock"
CLIENT_DAEMON_PIPE_WINDOWS = "\\\\.\\pipe\\neutrino_client_daemon"
# Everyone may open the Unix socket.
CLIENT_DAEMON_SOCKET_MODE = 0o666
# Full access for LocalSystem and the administrators; for interactive users,
# read and write but not FILE_CREATE_PIPE_INSTANCE, so none can stand up a
# pipe of the same name to take another account's request.
CLIENT_DAEMON_PIPE_SDDL = "D:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;0x12019b;;;IU)"
# Its state, one directory only root reads: the manual networks' files the
# core loads, and the console it is pointed at. On Windows it is under
# %PROGRAMDATA%\Neutrino\client\state.
CLIENT_EASYTIER_STATE_DIR_LINUX = CLIENT_STATE_DIR_LINUX + "/easytier"
CLIENT_EASYTIER_STATE_DIR_DARWIN = CLIENT_STATE_DIR_DARWIN + "/easytier"
CLIENT_EASYTIER_STATE_NAME_WINDOWS = "easytier"
CLIENT_EASYTIER_NETWORKS_DIR_NAME = "networks"
CLIENT_EASYTIER_CONSOLE_FILE_NAME = "console.json"
# The core's output and, as a Windows service, the daemon's own, under the
# client's log root; one file each, kept to a size, the
# previous one beside it. On Windows the root is under %PROGRAMDATA%.
CLIENT_LOG_DIR_LINUX = "/var/log/neutrino/client"
CLIENT_LOG_DIR_DARWIN = "/Library/Logs/Neutrino/client"
CLIENT_LOG_SUBDIR_WINDOWS = ("Neutrino", "client", "log")
CLIENT_EASYTIER_CORE_LOG_NAME = "core.log"
CLIENT_DAEMON_LOG_NAME = "daemon.log"
CLIENT_DAEMON_LOG_KEEP_BYTES = 1024 * 1024
# The most one request may carry, and how long the client waits for its
# answer.
CLIENT_DAEMON_REQUEST_LIMIT_BYTES = 64 * 1024
CLIENT_DAEMON_REQUEST_TIMEOUT_S = 10
# A core that ends by itself is started again after a wait that doubles from
# the least to the most; one that ran this long first waits the least again.
CLIENT_EASYTIER_RESTART_MIN_S = 1
CLIENT_EASYTIER_RESTART_MAX_S = 60
CLIENT_EASYTIER_STABLE_S = 60
# How long a stopped core is given to end before it is killed.
CLIENT_EASYTIER_STOP_TIMEOUT_S = 10

# The task a Windows client registers, as its own account, when an
# installer asks it to quit for an upgrade; the installer's last step starts
# it, and the client deletes it when it starts. The account follows the
# prefix. The task starts the windowed program with these arguments.
CLIENT_RELAUNCH_TASK_PREFIX_WINDOWS = "NeutrinoClientRelaunch_"
CLIENT_WINDOWED_PROGRAM_WINDOWS = "nclientw.exe"
# The client's own programs beside the package: the console program on
# Windows, and the app bundle's program on macOS.
CLIENT_PROGRAM_WINDOWS = "nclient.exe"
CLIENT_PROGRAM_DARWIN = "nclient"
CLIENT_RELAUNCH_ARGUMENTS = "gui --hidden"
CLIENT_RELAUNCH_TIMEOUT_S = 30

# The files adapter on Windows: a wintun adapter whose SMB connections reach
# the hub. The client daemon runs tun2socks on it for the holding client.
# The adapter, its own address and network, and the addresses the machines
# that provide a share take on it, from the second up. The range is set
# aside for benchmarking, whose first block the hub's own TUN takes.
CLIENT_FILES_ADAPTER_NAME = "neutrino_files"
CLIENT_FILES_NETWORK = "198.19.255.0/24"  # scan: allow
CLIENT_FILES_ADAPTER_ADDRESS = "198.19.255.1"  # scan: allow
CLIENT_FILES_ADAPTER_MTU = 1500
# Windows prefers the lowest metric; this one never wins a tie.
CLIENT_FILES_ADAPTER_METRIC = 9999
# How long the adapter may take to appear once tun2socks starts.
CLIENT_FILES_ADAPTER_WAIT_S = 15
# The adapter carries no connection for some seconds after it has its
# address; until then a connection is accepted and its bytes are lost. The
# daemon answers up only once a probe to this address and port, which the
# endpoint refuses, is answered, each probe given its timeout, all of them
# the readiness limit.
CLIENT_FILES_PROBE_ADDRESS = "198.19.255.254"  # scan: allow
CLIENT_FILES_PROBE_PORT = 9
CLIENT_FILES_PROBE_TIMEOUT_S = 2
CLIENT_FILES_PROBE_PAUSE_S = 0.5
CLIENT_FILES_ADAPTER_READY_S = 45
# How long giving the adapter its address may take in all.
CLIENT_FILES_ADAPTER_SCRIPT_TIMEOUT_S = 60
# How long the client waits for the daemon's answer to a request whose own
# steps take longer than CLIENT_DAEMON_REQUEST_TIMEOUT_S: files_up gives the
# adapter its address and probes it; an EasyTier join or leave stops the
# core, terminated and then killed, before it starts it again.
CLIENT_DAEMON_FILES_UP_TIMEOUT_S = (
    CLIENT_FILES_ADAPTER_SCRIPT_TIMEOUT_S
    + CLIENT_FILES_ADAPTER_READY_S
    + CLIENT_DAEMON_REQUEST_TIMEOUT_S
)
CLIENT_DAEMON_EASYTIER_TIMEOUT_S = (
    2 * CLIENT_EASYTIER_STOP_TIMEOUT_S + CLIENT_DAEMON_REQUEST_TIMEOUT_S
)
# The one port the SMB client dials, and the one the endpoint accepts.
CLIENT_FILES_SHARE_PORT = 445
# What tun2socks prints: warnings and worse.
CLIENT_FILES_TUN2SOCKS_LOG_LEVEL = "warn"
# tun2socks's output, under the client's log root.
CLIENT_FILES_TUN2SOCKS_LOG_NAME = "tun2socks.log"
# How often the daemon looks whether the holder has ended, and whether a
# restarted tun2socks needs the adapter's address again.
CLIENT_FILES_ADAPTER_TICK_S = 1
# How long a SOCKS client may take to say where it goes.
CLIENT_FILES_SOCKS_HANDSHAKE_TIMEOUT_S = 10
# The most one relay read takes from either side.
CLIENT_FILES_RELAY_CHUNK_BYTES = 64 * 1024

# The client's update: how often the release sites are read for a newer
# client, how long one read of a document may take, how long a package's
# download may receive nothing before its site counts as stalled, the most
# a document may weigh, the size of one read, and what every request says it
# is. A release's tag is its version after the prefix; the two files a
# release holds beside its packages are named here.
CLIENT_UPDATE_CHECK_INTERVAL_S = 86400
# The wait before the first try again of a check at start or on the
# interval that failed, doubled at each next try, and how many tries follow
# before the next interval.
CLIENT_UPDATE_RETRY_FIRST_S = 10
CLIENT_UPDATE_RETRY_COUNT = 5
CLIENT_UPDATE_DOCUMENT_TIMEOUT_S = 15
CLIENT_UPDATE_STALL_S = 20
CLIENT_UPDATE_DOCUMENT_LIMIT_BYTES = 1024 * 1024
CLIENT_UPDATE_CHUNK_BYTES = 64 * 1024
# How often a running download tells its numbers, and the span its speed is
# taken over, after which a download that receives nothing reads 0.
CLIENT_UPDATE_TELL_S = 0.5
CLIENT_UPDATE_SPEED_WINDOW_S = 5
CLIENT_UPDATE_HEADERS = {"User-Agent": "neutrino-client"}
CLIENT_UPDATE_TAG_PREFIX = "v"
CLIENT_UPDATE_LATEST_NAME = "latest.json"
CLIENT_UPDATE_CHECKSUMS_NAME = "SHA256SUMS"
# The certificate authorities a macOS interpreter whose own store is empty
# verifies the release sites against.
CLIENT_UPDATE_SYSTEM_CA_FILE = "/etc/ssl/cert.pem"
# The directory a downloaded package lies in, under the system's temporary
# directory, until the next start removes it; and the file beside the
# package the Linux runner writes the package tool's exit status into.
CLIENT_UPDATE_DIR_PREFIX = "neutrino_client_update_"
CLIENT_UPDATE_RESULT_NAME = "result.json"
# The hidden command an update runs on Linux, which hands the package to
# the package tool under pkexec and starts the client again after it.
CLIENT_UPDATE_RUNNER_VERB = "update-runner"
# The client's own program on Linux, which the runner starts again.
CLIENT_PROGRAM_LINUX = CLIENT_INSTALL_PREFIX_LINUX + "/nclient"
# What each Linux family's package tool runs under pkexec, as install.sh
# runs it under sudo, ``{file}`` the package; and how long apt waits for
# another program's lock.
CLIENT_UPDATE_LOCK_WAIT_S = 300
CLIENT_UPDATE_LINUX_COMMANDS = {
    "deb": (
        "env",
        "LC_ALL=C",
        "apt-get",
        "install",
        "-y",
        "-o",
        f"DPkg::Lock::Timeout={CLIENT_UPDATE_LOCK_WAIT_S}",
        "{file}",
    ),
    "rpm": ("dnf", "install", "-y", "{file}"),
    "arch": ("env", "LC_ALL=C", "pacman", "-U", "--noconfirm", "{file}"),
}
# What msiexec is given on Windows, as install.ps1 gives it, ``{file}`` the
# package; the verb that asks User Account Control; what ShellExecuteEx
# answers for a consent refused; and what msiexec answers for a finished
# install, with and without a reboot owed.
CLIENT_UPDATE_MSIEXEC = "msiexec.exe"
CLIENT_UPDATE_MSIEXEC_ARGUMENTS = '/i "{file}" /qn /norestart'
CLIENT_UPDATE_RUNAS_VERB = "runas"
CLIENT_UPDATE_WINDOWS_CANCELLED = 1223
CLIENT_UPDATE_MSIEXEC_DONE_CODES = (0, 3010)
# What macOS hands a .pkg to Installer with, waiting for Installer to end.
CLIENT_UPDATE_OPEN_DARWIN = ("open", "-W", "{file}")
