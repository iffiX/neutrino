"""Tailscale's constants in the client."""

from neutrino_client.constants import CLIENT_STATE_DIR_DARWIN, CLIENT_STATE_DIR_LINUX

# The provider name a hub's Tailscale overlay object carries.
TAILSCALE_PROVIDER = "tailscale"
# The ranges Tailscale gives addresses in; a machine on a tailnet holds one
# address with a full-length prefix inside one of them.
TAILSCALE_NETWORK = "100.64.0.0/10"
TAILSCALE_IPV6_NETWORK = "fd7a:115c:a1e0::/48"
# The daemon's words for a node it does not hold, and for one on the tailnet.
TAILSCALE_BACKENDS_WITHOUT_LOGIN = ("NeedsLogin", "NoState", "NeedsMachineAuth")
TAILSCALE_BACKEND_RUNNING = "Running"
# The daemon's word from its start until it has read its state.
TAILSCALE_BACKEND_NO_STATE = "NoState"
# What the CLI writes when no daemon answers.
TAILSCALE_DAEMON_DOWN_MARKS = (
    "failed to connect to local tailscaled",
    "is tailscaled running",
    "connection refused",
    "no such file or directory",
)
# What the CLI writes for a key Tailscale refuses: spent, expired or unknown.
TAILSCALE_KEY_REFUSED_MARKS = ("invalid key", "key expired", "authkey", "auth key")

# Where the packages install tailscaled and its CLI, as the client's own
# bundled paths name each system's. Both are one program. It runs as the CLI
# under the name ``tailscale``, a link beside it on Linux and macOS, and
# wherever the variable is set.
TAILSCALE_CLI_ENVIRONMENT = {"TS_BE_CLI": "1"}
TAILSCALE_BUNDLED_PATHS = {
    "linux": {"tailscale": "tailscale/tailscale", "tailscaled": "tailscale/tailscaled"},
    "windows": {
        "tailscale": "bin\\tailscaled.exe",
        "tailscaled": "bin\\tailscaled.exe",
    },
    "darwin": {
        "tailscale": "Resources/tailscale/tailscale",
        "tailscaled": "Resources/tailscale/tailscaled",
    },
}

# The client's tailscaled on each system: its service, its state, its socket
# and its device and port, apart from Tailscale's defaults, which a hub on
# the same machine and a person's own install use. On Windows the client
# daemon runs it as its own child. tailscaled refuses a pipe outside the
# administrators' prefix.
CLIENT_TAILSCALE_SERVICE_LINUX = "neutrino_client_tailscale.service"
CLIENT_TAILSCALE_LAUNCHD_LABEL = "com.neutrino.client.tailscale"
CLIENT_TAILSCALE_STATE_DIR_LINUX = CLIENT_STATE_DIR_LINUX + "/tailscale"
CLIENT_TAILSCALE_STATE_DIR_DARWIN = CLIENT_STATE_DIR_DARWIN + "/tailscale"
CLIENT_TAILSCALE_STATE_NAME_WINDOWS = "tailscale"
CLIENT_TAILSCALE_SOCKET_PATH_LINUX = "/run/neutrino/client/tailscaled.sock"
CLIENT_TAILSCALE_SOCKET_PATH_DARWIN = "/var/run/neutrino/client/tailscaled.sock"
CLIENT_TAILSCALE_PIPE_WINDOWS = (
    r"\\.\pipe\ProtectedPrefix\Administrators\Neutrino\tailscaled_client"
)
CLIENT_TAILSCALE_INTERFACE_NAMES = {
    "linux": "tsclient0",
    "windows": "NeutrinoTailscale",
    "darwin": "utun",
}
CLIENT_TAILSCALE_PORT = 41642
# tailscaled's mode on Windows that opens its pipe to its own account alone,
# SYSTEM.
TAILSCALE_WINDOWS_MODE_FLAG = "--windows-mode=dev"
# tailscaled's flag that uploads no log to Tailscale's log server.
TAILSCALE_NO_LOGS_FLAG = "--no-logs-no-support"
# The variable naming the folder of the daemon's log files and log id, else
# the vendor's own.
TAILSCALE_LOGS_DIR_VARIABLE = "TS_LOGS_DIR"
# The file of the daemon's output in the client's log directory, on macOS
# and Windows.
CLIENT_TAILSCALE_LOG_NAME = "tailscaled.log"
# The file the client daemon keeps while Tailscale is in use; its
# Tailscale service runs while the file is there and is stopped otherwise.
CLIENT_TAILSCALE_IN_USE_FILE_NAME = "tailscale_in_use"
# The file a join hands its key over in, read by ``tailscale up`` and
# deleted after it.
CLIENT_TAILSCALE_KEY_FILE_NAME = "tailscale_join_key"
# How long a join waits for a daemon just started to answer, and how long
# ``tailscale up`` may take.
CLIENT_TAILSCALE_START_WAIT_S = 20.0
CLIENT_TAILSCALE_START_POLL_S = 0.5
CLIENT_TAILSCALE_UP_TIMEOUT_S = 75.0
CLIENT_TAILSCALE_COMMAND_TIMEOUT_S = 15.0
