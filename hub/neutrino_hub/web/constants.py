"""Fixed values of the web layer."""

from neutrino_hub.utils.constants import (
    UTILS_CONFIG_DIR,
    UTILS_DATA_DIR,
    UTILS_RUNTIME_ROOT,
    UTILS_STATE_ROOT,
)

WEB_FRONTEND_DIST_DIR = UTILS_DATA_DIR / "frontend"
# The session cookie's prefix, and how many characters of the hub's id follow
# it. The name is composed in one place, ``web/dependencies.session_cookie``.
WEB_SESSION_COOKIE_PREFIX = "neutrino_session_"
WEB_SESSION_COOKIE_HUB_CHARS = 12
# The prefix of every cookie Neutrino sets: the panel's session and each
# forwarder's login.
WEB_NEUTRINO_COOKIE_PREFIX = "neutrino_"
# How much of a failure's words a ``package`` stream's close keeps.
WEB_PACKAGE_FAILURE_DETAIL_CHARS = 200
# A client's sign-in to the panel: the query parameter the token rides in,
# its random bytes, how long it may wait to be spent, and how many one
# client may hold unspent.
WEB_PANEL_TOKEN_PARAM = "tkn"
WEB_PANEL_TOKEN_BYTES = 32
WEB_PANEL_TOKEN_TTL_S = 60
WEB_PANEL_TOKENS_MAX = 8
# The address the panel listens on, and its app forwards with it.
WEB_DEFAULT_LISTEN_HOST = "0.0.0.0"
# The app forwards the Services page's Open starts: the range each takes the
# first free port of, outside the clients' local ports and below every
# system's dynamic ports; how long one with no open connection stays; how
# often the forwards are checked; and the largest request head one reads.
WEB_APP_FORWARD_PORT_MIN = 19000
WEB_APP_FORWARD_PORT_MAX = 19099
WEB_APP_FORWARD_IDLE_S = 1800
WEB_APP_FORWARD_SWEEP_S = 60
WEB_APP_FORWARD_HEAD_BYTES_MAX = 65536
# The code of an Open that finds no free port in the range.
WEB_CODE_FORWARD_PORT_UNAVAILABLE = "forward_port_unavailable"

# --- the shape of every path ---
# A route is `/api/<group>/<page>/...` or `/ws/<group>/...`, grouped the way
# the sidebar is. Every segment is a singular `under_score` noun, and a
# write's last segment is one verb from the closed table below
# (skills/core-code-author/design/protocol.md).
WEB_PATH_PREFIX_HUB = "/api/hub/"
WEB_PATH_PREFIX_AGENT = "/api/agent/"
WEB_PATH_PREFIX_WS_HUB = "/ws/hub/"
WEB_PATH_PREFIX_WS_AGENT = "/ws/agent/"
WEB_PATH_VERBS = frozenset(
    {
        "set",
        "add",
        "remove",
        "create",
        "destroy",
        "join",
        "leave",
        "start",
        "stop",
        "enable",
        "disable",
        "share",
        "unshare",
        "install",
        "uninstall",
        "login",
        "logout",
        "backup",
        "restore",
        "download",
        "upload",
        "import",
        "update",
        "reset",
        "apply",
        "scan",
        "test",
        "probe",
        "wake",
        "reboot",
        "shutdown",
        "reinstall",
        "restart",
        "kill",
        "reveal",
        "rotate",
        "rename",
        "open",
    }
)
# The one code for input that does not validate, whichever route it reached:
# the 400 class of protocol.md, in the shape every refusal has.
WEB_CODE_BODY_INVALID = "body_invalid"
# The session secret is state, not configuration: it is generated on the box and
# a restore deliberately does not carry one in, so every session dies with it.
WEB_SESSION_SECRET_PATH = UTILS_STATE_ROOT / "session.secret"
WEB_SESSION_SECRET_BYTES = 32

# The languages the panel is drawn in. Anything else reads as the first.
WEB_LANGUAGES = ("en", "zh-CN", "zh-TW", "ja", "ko", "tr", "ru", "de")
WEB_DEFAULT_LANGUAGE = "en"

# The palettes the panel is drawn in. `system` follows the browser's scheme.
WEB_THEMES = ("system", "dark", "light")
WEB_DEFAULT_THEME = "dark"

# What the panel listens on until somebody says otherwise. One value: setup
# offers it, the unit serves on it, and an enrollment link points a device at
# it, and three copies of it is how a device ends up sent to the wrong port.
WEB_DEFAULT_LISTEN_PORT = 8080
# The panel's HTTP port and nothing else, readable by every local account.
WEB_PANEL_PORT_PATH = UTILS_RUNTIME_ROOT / "panel_port"
# The port the panel serves HTTPS on, beside the HTTP port, whether or not
# HTTPS is on.
WEB_DEFAULT_HTTPS_LISTEN_PORT = 443
# The port an https:// address means when it names none.
WEB_HTTPS_SCHEME_PORT = 443
WEB_HTTP_SCHEME_PORT = 80

# The agent port's default number.
WEB_DEFAULT_AGENT_LISTEN_PORT = 8443
# The TLS pair of 0.5's agent channel, which a hub upgraded from 0.5 still
# stores. The panel deletes both at its start.
WEB_LEGACY_TLS_DIR = UTILS_CONFIG_DIR / "web" / "agent_tls"
WEB_LEGACY_TLS_SERVED_KEY_PATH = UTILS_STATE_ROOT / "agent_tls_key.pem"
# The panel's own certificate authority, which a browser installs once, and
# the certificate the panel serves under it. The authority's certificate is
# public and travels in a backup; its key beside it is sealed under the
# vault's data key. The served pair is state, issued again whenever the names
# the panel answers on change or it nears expiry.
WEB_PANEL_TLS_DIR = UTILS_CONFIG_DIR / "web" / "panel_tls"
WEB_PANEL_TLS_AUTHORITY_PATH = WEB_PANEL_TLS_DIR / "authority.pem"
WEB_PANEL_TLS_AUTHORITY_KEY_PATH = WEB_PANEL_TLS_DIR / "authority_key.sealed"
WEB_PANEL_TLS_AUTHORITY_KEY_AAD = b"panel_tls:authority"
WEB_PANEL_TLS_SERVED_CERT_PATH = UTILS_STATE_ROOT / "panel_tls_certificate.pem"
WEB_PANEL_TLS_SERVED_KEY_PATH = UTILS_STATE_ROOT / "panel_tls_key.pem"
WEB_PANEL_TLS_AUTHORITY_VALIDITY_DAYS = 3650
# Apple's ceiling for a server certificate is 398 days.
WEB_PANEL_TLS_LEAF_VALIDITY_DAYS = 397
WEB_PANEL_TLS_RENEW_BEFORE_DAYS = 30
# How far back a new certificate starts, for a browser whose clock is behind.
WEB_PANEL_TLS_BACKDATE_S = 300
# What the authority may sign for. Chrome enforces these on a locally
# installed root, so a leaf for any public name or address fails there.
WEB_PANEL_TLS_PERMITTED_NETWORKS = (
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
    "100.64.0.0/10",
    "127.0.0.0/8",
)
WEB_PANEL_TLS_PERMITTED_DOMAINS = ("localhost", "neutrino.internal", "netbird.cloud")
WEB_PANEL_TLS_LOOPBACK_NAMES = ("127.0.0.1", "localhost")
# The address the hub's own agent reaches the agent port at, whatever is
# exposed.
WEB_AGENT_LOOPBACK_HOST = "127.0.0.1"
WEB_PANEL_TLS_AUTHORITY_ORGANIZATION = "Neutrino"
# The most characters an X.509 common name holds (RFC 5280, ub-common-name).
WEB_PANEL_TLS_COMMON_NAME_MAX_CHARS = 64
WEB_PANEL_TLS_FILE_NAME = "neutrino-{hub}-ca.crt"
WEB_PANEL_TLS_MEDIA_TYPE = "application/x-x509-ca-cert"
# Whether the HTTP port sends every browser to the HTTPS port and the session
# cookie is Secure, kept in ``web/settings.json``; off until somebody turns it
# on. The HTTPS port's own number sits beside it.
WEB_SETTING_HTTPS = "is_https_enabled"
WEB_SETTING_HTTPS_PORT = "https_listen_port"
# The one panel path the HTTP port serves while HTTPS is on: the authority a
# browser installs before it trusts the HTTPS port.
WEB_PANEL_TLS_AUTHORITY_ROUTE = "/api/hub/setting/https/authority"
WEB_PANEL_TLS_PROBE_ROUTE = "/api/hub/setting/https/probe"
# The hub's own identity, ``{id, name}``: the id clients group it by and the
# name they show. Generated when missing; deleted by ``nhub reset all``.
WEB_IDENTITY_FILE = "web/identity.json"
# What a listener may be moved to. Port 0 asks the kernel to choose, which is
# not an answer anybody can then type into a browser.
WEB_PORT_MIN = 1
WEB_PORT_MAX = 65535
# How long the answer gets to reach the browser before the process serving it
# is restarted onto the new port.
WEB_RESTART_DELAY_S = 0.5

# Password hashing. scrypt comes from the standard library, so the appliance
# needs no native crypto dependency to store an admin password safely.
WEB_SCRYPT_SALT_BYTES = 16
WEB_SCRYPT_COST = 2**15
WEB_SCRYPT_BLOCK_SIZE = 8
WEB_SCRYPT_PARALLELISM = 1
WEB_SCRYPT_KEY_BYTES = 32
# OpenSSL refuses a derivation that needs more than its default 32 MiB, and the
# cost above needs exactly that much, so the limit is raised explicitly.
WEB_SCRYPT_MAX_MEMORY_BYTES = 64 * 1024 * 1024

# Login throttling: a personal appliance needs no more than a slow trickle of
# attempts, and this keeps a LAN-side brute force pointless.
WEB_LOGIN_ATTEMPT_LIMIT = 5
# After the free failures are spent, each further failed attempt locks login
# for the next step of this ladder, topping out at a day.
WEB_LOGIN_LOCKOUT_STEPS_S = (30, 60, 300, 3600, 86400)
# The lockout lives in a root-owned file on tmpfs, so it survives a panel
# restart but not a reboot — and `nhub unlock` deletes the file.
WEB_LOGIN_LOCKOUT_STATE_PATH = UTILS_RUNTIME_ROOT / "login_lockout.json"

WEB_STATS_PUSH_INTERVAL_S = 1.0
# How long the hub keeps its own record of a terminal session the
# machine's report no longer lists.
WEB_SHELL_LEDGER_GRACE_S = 120.0
# How often an open panel socket checks that its session still holds.
WEB_SOCKET_SESSION_CHECK_INTERVAL_S = 1.0
# How long a socket whose session ended has to finish before it is cut.
WEB_SOCKET_SESSION_END_GRACE_S = 5.0
# Who answered a query, as far as dnsmasq can tell. One word per answer it
# can write beside a query: xray's DNS inbound, which splits the lookup
# between the two resolvers itself and reports nothing back about which one
# it chose; the direct resolver, asked straight; dnsmasq's cache; or dnsmasq
# answering from its own configuration. A query whose answer line has not
# been read yet carries none of them.
WEB_DNS_OUTBOUND_XRAY = "xray"
WEB_DNS_OUTBOUND_DIRECT = "direct"
WEB_DNS_OUTBOUND_CACHED = "cached"
WEB_DNS_OUTBOUND_CONFIG = "config"

# How much of a unit's journal one request may ask for. Unbounded, a single
# call reads an entire journal into memory and into one JSON body.
WEB_JOURNAL_LINE_LIMIT = 5000

# --- the wizard in a browser ---
# The token the terminal prints and the browser carries. It is the whole of
# the access control: this serves before there is a password to ask for.
WEB_SETUP_TOKEN_BYTES = 24
# Where a run has got to.
WEB_SETUP_STATE_ASKING = "asking"
WEB_SETUP_STATE_REJECTED = "rejected"
WEB_SETUP_STATE_RUNNING = "running"
WEB_SETUP_STATE_DONE = "done"
WEB_SETUP_STATE_FAILED = "failed"
# Where one step has got to, in the words the terminal reports it in. Three
# and no more: a step is running, it succeeded, or it did not. "Already so" is
# a note beside a step that succeeded, not a state of its own — a fourth
# colour in the column makes the run read as though something in it went
# wrong.
WEB_SETUP_STEP_RUNNING = "running"
WEB_SETUP_STEP_DONE = "done"
WEB_SETUP_STEP_FAILED = "failed"
# How long the browser has to appear before the terminal asks again whether
# to keep waiting.
WEB_SETUP_WAIT_S = 0.5
# How long the browser gets to read the last state before the port is given
# back to the panel. Several of its polls, not one: missing this state means
# missing the address the panel will answer at.
WEB_SETUP_GRACE_S = 4.0
# How long the server gets to stop before setup goes on without it.
WEB_SETUP_STOP_TIMEOUT_S = 10.0
# How long it gets to take the port before that is called a failure.
WEB_SETUP_START_TIMEOUT_S = 10.0
WEB_SETUP_START_POLL_S = 0.05
# The token the hub's service serves the wizard behind until the box is set
# up, readable by root alone.
WEB_SETUP_TOKEN_PATH = UTILS_STATE_ROOT / "setup_token"
WEB_SETUP_TOKEN_MODE = 0o600
# Held by whichever process runs the first run's steps.
WEB_SETUP_LOCK_PATH = UTILS_RUNTIME_ROOT / "setup.lock"
# The refusal of answers while another process runs the steps.
WEB_CODE_SETUP_IN_PROGRESS = "setup_in_progress"
# Left by the service's first run for the panel, which installs this
# machine's agent and joins it once it serves.
WEB_SETUP_LOCAL_AGENT_PATH = UTILS_STATE_ROOT / "setup_local_agent"
# Left by a restore for the panel it restarts, which joins this machine's
# agent again to the restored row of this machine. The file holds
# ``{"device_id"}``, the row to join, empty for whichever row the machine
# id finds or a new one.
WEB_RESTORE_LOCAL_AGENT_PATH = UTILS_STATE_ROOT / "restore_local_agent"

# What the proxy is actually taking, read from the applied ruleset rather than
# from `config/`. One word per answer the status strip can give: the master
# switch is off; on but nothing is sent to it; or the diverted scopes joined
# with `+`, out of the served networks and the hub's own traffic.
WEB_PROXY_SCOPE_OFF = "off"
WEB_PROXY_SCOPE_UNUSED = "unused"
WEB_PROXY_SCOPE_LAN = "lan"
WEB_PROXY_SCOPE_HUB = "hub"
WEB_PROXY_SCOPE_JOINER = "+"

# --- the panel's event channel ---
# What the hub tells an open panel has moved. An event is an invalidation
# hint: a type, the one thing it is about, and nothing else. The page that
# draws that thing asks for it again.
WEB_EVENT_DEVICES = "devices"
WEB_EVENT_CLIENTS = "clients"
WEB_EVENT_DEVICE_REPORT = "device_report"
WEB_EVENT_SERVICES = "services"
WEB_EVENT_CONFIG = "config"
WEB_EVENT_TASK = "task"
WEB_EVENT_LINKS = "links"
WEB_EVENT_NODES = "nodes"
WEB_EVENT_AI_USAGE = "ai_usage"
# The one type that carries a reading rather than a hint: a machine's metrics
# ride the event itself, so the tiles and the monitor redraw without asking
# for the device list again.
WEB_EVENT_METRICS = "metrics"
# The frame the socket opens with, so the browser knows it is live.
WEB_EVENT_HELLO = "hello"
# How many events one browser may fall behind by. Past this the oldest is
# dropped: a hint that arrives late says nothing a later one does not.
WEB_EVENT_QUEUE_LIMIT = 256
# Identical hints inside this window are delivered once. An event carrying a
# reading is never coalesced.
WEB_EVENT_COALESCE_WINDOW_S = 0.1
# How often the panel's live interface readings are sampled.
WEB_LINK_SAMPLE_INTERVAL_S = 5.0
# How often the channel's address set is sampled, so a peer holds the set
# after an uplink's lease or an overlay moved it.
WEB_ADDRESS_SAMPLE_INTERVAL_S = 30.0

# The labels the device tasks run under, so a page reopened part-way through
# finds them again: the SSH install of the agent, the agent's install of
# itself, and a module's task. The agent sends a module task's lines up a
# ``log`` stream.
WEB_TASK_LABEL_AGENT_INSTALL = "install_client {device_id}"
WEB_TASK_LABEL_AGENT_REINSTALL = "reinstall {device_id}"
WEB_TASK_LABEL_MODULE = "module:{device_id}:{module}"
# How long the hub waits before it makes a version's made files again after
# a make failed.
WEB_MODULE_MAKE_RETRY_S = 600.0

# How long a reinstall task waits for the machine's record of the install
# before it says nothing was reported.
WEB_REINSTALL_RETURN_TIMEOUT_S = 180.0
WEB_REINSTALL_POLL_S = 0.5
# How long the returned agent has to send its first report, which is where
# the install's own output and exit status ride up.
WEB_REINSTALL_REPORT_TIMEOUT_S = 10.0
# What a reinstall task ends with when no result of the install came in time.
# The status `timeout` exits with, and distinct from the installer's own.
WEB_REINSTALL_NOT_REPORTED_STATUS = 124

# The kind of package the hub was installed from, read off the end of the
# release file name the build stamped (HUB_PACKAGE_ASSET).
WEB_PACKAGE_FAMILY_OF_SUFFIX = (
    (".deb", "deb"),
    (".rpm", "rpm"),
    (".pkg.tar.zst", "arch"),
    (".msi", "msi"),
    (".pkg", "pkg"),
)
