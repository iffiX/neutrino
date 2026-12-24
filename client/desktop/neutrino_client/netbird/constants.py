"""NetBird's constants in the client."""

from neutrino_client.constants import CLIENT_STATE_DIR_DARWIN, CLIENT_STATE_DIR_LINUX

# The provider name a hub's NetBird overlay object carries.
NETBIRD_PROVIDER = "netbird"
# The management server a NetBird setup key names when the hub names none.
NETBIRD_DEFAULT_MANAGEMENT_URL = "https://api.netbird.io:443"
# What ``netbird status`` answers when no daemon is listening.
NETBIRD_DAEMON_DOWN_MARKS = (
    "failed to connect to daemon",
    "connection refused",
    "no such file or directory",
)
# The prefix every NetBird address sits in.
NETBIRD_NETWORK = "100.64.0.0/10"

# Where the packages install NetBird's binary, as the client's own bundled
# paths name each system's.
NETBIRD_BUNDLED_PATHS = {
    "linux": {"netbird": "netbird/netbird"},
    "windows": {"netbird": "bin\\netbird.exe"},
    "darwin": {"netbird": "Resources/netbird/netbird"},
}

# NetBird's daemon as the packages register it, and its state, on each
# system: under /var/lib on Linux, and the client's state directory of the
# one Neutrino tree elsewhere.
CLIENT_NETBIRD_CONFIG_PATH_LINUX = CLIENT_STATE_DIR_LINUX + "/netbird/config.json"
CLIENT_NETBIRD_SERVICE_LINUX = "neutrino_client_netbird.service"
CLIENT_NETBIRD_CONFIG_NAME_WINDOWS = "netbird\\config.json"
CLIENT_NETBIRD_SERVICE_WINDOWS = "NeutrinoClientNetbird"
CLIENT_NETBIRD_CONFIG_PATH_DARWIN = CLIENT_STATE_DIR_DARWIN + "/netbird/config.json"
CLIENT_NETBIRD_LAUNCHD_LABEL = "com.neutrino.client.netbird"

# Where the client's NetBird daemon answers on each system, apart from
# NetBird's default, which the hub's daemon and a person's own install use.
# NetBird opens its socket to every account, so on Linux and macOS the
# socket sits in a directory only root enters. On Windows NetBird makes the
# pipe under the administrators' prefix and reads each caller's account
# from it.
CLIENT_NETBIRD_SOCKET_PATH_LINUX = "/run/neutrino/client/netbird/netbird.sock"
CLIENT_NETBIRD_SOCKET_PATH_DARWIN = "/var/run/neutrino/client/netbird/netbird.sock"
CLIENT_NETBIRD_DAEMON_ADDRESS_WINDOWS = "npipe://neutrino_client_netbird"
# The mode of the socket's directory on Linux and macOS.
CLIENT_NETBIRD_SOCKET_DIR_MODE = 0o700
# The WireGuard interface and port the client's NetBird takes, apart from the
# hub's wt0 (utun100 on macOS) and 51820. macOS names every tunnel utunN.
CLIENT_NETBIRD_INTERFACE_NAMES = {
    "linux": "nbclient0",
    "windows": "nbclient0",
    "darwin": "utun109",
}
CLIENT_NETBIRD_WIREGUARD_PORT = 51821
# The file the client daemon keeps while NetBird is in use; its NetBird
# service runs while the file is there and is stopped otherwise.
CLIENT_NETBIRD_IN_USE_FILE_NAME = "netbird_in_use"
# The file a join hands its setup key over in, read by ``netbird up`` and
# deleted after it.
CLIENT_NETBIRD_KEY_FILE_NAME = "netbird_setup_key"
# How long a join waits for a NetBird daemon just started to answer.
CLIENT_NETBIRD_START_WAIT_S = 20.0
CLIENT_NETBIRD_START_POLL_S = 0.5
# How long one service command may take.
CLIENT_NETBIRD_SERVICE_TIMEOUT_S = 30.0
