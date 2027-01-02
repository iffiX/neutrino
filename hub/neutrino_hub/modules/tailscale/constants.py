"""Fixed values of the tailscale module."""

from neutrino_hub.platforms.constants import PLATFORM_OS_WINDOWS
from neutrino_hub.platforms.detect import hub_os
from neutrino_hub.utils.constants import (
    UTILS_RUNTIME_ROOT,
    UTILS_STATE_ROOT,
    carried_program,
)

# The way in's key, which is also the engine's key in the overlay table and
# the provider a client's overlay object names.
TAILSCALE = "tailscale"
TAILSCALE_TITLE = "Tailscale"

# What the hub's package carries: tailscaled with its CLI in the same program,
# built from the pinned source for every system
# (packaging/build/build_tailscale.py). The newest release whose go.mod the
# pinned Go builds.
TAILSCALE_VERSION = "1.104.5"
TAILSCALE_SOURCE_URL = (
    "https://github.com/tailscale/tailscale/archive/refs/tags/v{version}.tar.gz"
)
TAILSCALE_SOURCE_SHA256 = (
    "0704fa4ce8624463ce421f45f0d20ae8d710b9ee7354eaa1f4a772e9a3cd4ded"  # scan: allow
)
# A checkout on Linux, which no package staged, takes the vendor's static
# build of the same release.
TAILSCALE_DOWNLOAD_URL = (
    "https://pkgs.tailscale.com/stable/tailscale_{version}_{asset_arch}.tgz"
)
TAILSCALE_ASSET_ARCHITECTURES = {"amd64": "amd64", "arm64": "arm64"}
TAILSCALE_SHA256 = {
    "amd64": "720cbbccbfc03d8b55df72afc19e5a72e31b0f65934700aa6fa38074d4ad7bf7",  # scan: allow
    "arm64": "e900b0e6e25023a1e504b2c237ce2a32ea0535e006f8c1a1097a490886493b6c",  # scan: allow
}
TAILSCALE_SUPPORTED_ARCHITECTURES = ("amd64", "arm64")
TAILSCALE_FETCH_LIMIT_BYTES = 128 * 1024 * 1024
TAILSCALE_DAEMON_NAME = "tailscaled"
TAILSCALE_CLI_NAME = "tailscale"
TAILSCALE_DAEMON_PATH = carried_program(TAILSCALE_DAEMON_NAME)
# The carried tailscaled runs as the CLI under the name ``tailscale``, a link
# beside it on Linux and macOS, and wherever the variable is set.
TAILSCALE_CLI_PATH = (
    TAILSCALE_DAEMON_PATH
    if hub_os() == PLATFORM_OS_WINDOWS
    else carried_program(TAILSCALE_CLI_NAME)
)
TAILSCALE_CLI_ENVIRONMENT = {"TS_BE_CLI": "1"}

# The unit the hub writes and drives, and the vendor's, which uses the same
# device and port and is stood down before the hub's starts.
TAILSCALE_UNIT = "neutrino_hub_tailscale.service"
TAILSCALE_VENDOR_UNIT = "tailscaled.service"
# The name the process controller knows the daemon by.
TAILSCALE_SUPERVISED_NAME = TAILSCALE

# The daemon's own state and socket, under the hub's roots, apart from the
# vendor's /var/lib/tailscale and /var/run/tailscale.
TAILSCALE_STATE_DIR = UTILS_STATE_ROOT / "tailscale"
TAILSCALE_STATE_FILE_NAME = "tailscaled.state"
# The variable naming the folder of the daemon's log files and log id,
# else /var/lib/tailscale or ProgramData\Tailscale, the vendor's own.
TAILSCALE_LOGS_DIR_VARIABLE = "TS_LOGS_DIR"
# The daemon's flag that turns off its log uploads to Tailscale.
TAILSCALE_NO_LOG_UPLOAD_FLAG = "--no-logs-no-support"
TAILSCALE_SOCKET_NAME = "tailscaled.sock"
# The file a join hands its key over in, read by ``tailscale up`` and
# deleted after it, so the key never stands in a command line.
TAILSCALE_KEY_FILE_NAME = "join_key"
# The tailnet, name and address the hub last ran with, which a state names
# while the daemon restarts.
TAILSCALE_MATERIAL_FILE_NAME = "material.json"
# The states of a daemon that holds no node: the client's tailnet is gone.
TAILSCALE_BACKENDS_LOGGED_OUT = ("NeedsLogin", "NeedsMachineAuth")
TAILSCALE_SOCKET_PATH = UTILS_RUNTIME_ROOT / TAILSCALE_SOCKET_NAME
# Windows names its socket as a named pipe. tailscaled refuses a pipe outside
# the administrators' prefix.
TAILSCALE_WINDOWS_PIPE = (
    r"\\.\pipe\ProtectedPrefix\Administrators\Neutrino\tailscaled_hub"
)
# tailscaled's mode on Windows that opens its pipe to its own account alone,
# SYSTEM.
TAILSCALE_WINDOWS_MODE_FLAG = "--windows-mode=dev"
# The device and the peer port, on every system that lets the daemon name
# them; macOS takes the next free utunN.
TAILSCALE_DEVICE_NAME = "tailscale0"
TAILSCALE_DARWIN_DEVICE = "utun"
TAILSCALE_PEER_PORT = 41641

# The ranges Tailscale gives addresses in. The hub's device holds one /32
# (one /128) inside them, and a peer of the tailnet comes from anywhere in
# them.
TAILSCALE_IPV4_RANGE = "100.64.0.0/10"
TAILSCALE_IPV6_RANGE = "fd7a:115c:a1e0::/48"

# Tailscale's API: the OAuth token, and the auth keys of the tailnet the
# OAuth client belongs to.
TAILSCALE_API = "https://api.tailscale.com"
TAILSCALE_TOKEN_PATH = "/api/v2/oauth/token"
TAILSCALE_KEYS_PATH = "/api/v2/tailnet/-/keys"
TAILSCALE_CONSOLE_URL = "https://login.tailscale.com/admin"
TAILSCALE_HTTP_TIMEOUT_S = 20
TAILSCALE_ANSWER_LIMIT_BYTES = 256 * 1024
TAILSCALE_USER_AGENT = "neutrino-hub"
# How long a minted key works: the hub's own is spent at once; a client's
# rides in a link that works for 30 minutes and in a reply to a press of Use.
TAILSCALE_KEY_EXPIRY_S = 24 * 60 * 60
TAILSCALE_KEY_DESCRIPTION = "neutrino {name}"
TAILSCALE_KEY_DESCRIPTION_MAX = 50
# A tag as Tailscale's policy file names one.
TAILSCALE_TAG_PREFIX = "tag:"
TAILSCALE_TAG_MAX = 64
TAILSCALE_CLIENT_ID_MAX = 128

# Where the panel keeps the OAuth client. The secret makes keys that admit
# machines to the tailnet, so it is sealed under the vault's data key.
TAILSCALE_CONFIG_NAME = "overlay/tailscale.json"
TAILSCALE_SECRET_AAD = b"tailscale:client_secret"

# The daemon's words for where it stands, from ``tailscale status --json``.
TAILSCALE_BACKEND_RUNNING = "Running"
TAILSCALE_BACKEND_STARTING = "Starting"
TAILSCALE_BACKENDS_WITHOUT_LOGIN = ("NeedsLogin", "NoState", "NeedsMachineAuth")

# The prefs every ``tailscale up`` states: the box's resolver stays the
# hub's, its firewall stays the hub's, and the routes it offers are the ones
# the hub serves.
TAILSCALE_UP_TIMEOUT_S = 60
TAILSCALE_COMMAND_TIMEOUT_S = 15
TAILSCALE_LOGOUT_TIMEOUT_S = 30
TAILSCALE_NETFILTER_OFF = "off"
TAILSCALE_RESTART_SETTLE_S = 10

# The states the Access page draws; network.md "Tailscale".
TAILSCALE_STATE_DISABLED = "disabled"
TAILSCALE_STATE_NOT_CONFIGURED = "not_configured"
TAILSCALE_STATE_VAULT_LOCKED = "vault_locked"
TAILSCALE_STATE_CONNECTING = "connecting"
TAILSCALE_STATE_CONNECTED = "connected"
TAILSCALE_STATE_OAUTH_REFUSED = "oauth_refused"
TAILSCALE_STATE_TAG_REFUSED = "tag_refused"
TAILSCALE_STATE_UNREACHABLE = "unreachable"

# The refusal codes.
TAILSCALE_CODE_OAUTH_REFUSED = "tailscale_oauth_refused"
TAILSCALE_CODE_TAG_REFUSED = "tailscale_tag_refused"
TAILSCALE_CODE_UNREACHABLE = "tailscale_unreachable"
TAILSCALE_CODE_INVALID = "tailscale_invalid"
TAILSCALE_CODE_JOIN_FAILED = "tailscale_join_failed"
TAILSCALE_CODE_NOT_CONFIGURED = "tailscale_not_configured"
# The state each refusal leaves the hub in.
TAILSCALE_STATE_OF_CODE = {
    TAILSCALE_CODE_OAUTH_REFUSED: TAILSCALE_STATE_OAUTH_REFUSED,
    TAILSCALE_CODE_TAG_REFUSED: TAILSCALE_STATE_TAG_REFUSED,
    TAILSCALE_CODE_UNREACHABLE: TAILSCALE_STATE_UNREACHABLE,
}
# What Tailscale's keys API writes when the OAuth client may not give the
# tag, in a 400 or a 403.
TAILSCALE_TAG_REFUSAL_MARKS = ("tag", "tags")
