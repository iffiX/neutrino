"""Fixed values of the easytier module."""

from neutrino_hub.modules.overlay.constants import OVERLAY_EASYTIER_UNIT
from neutrino_hub.utils.constants import UTILS_STATE_ROOT, carried_program

# What the hub's package carries. The packaging pins the same version in
# hub/packaging/venv_tree.py by reading this file. Upstream publishes no
# checksum file for these archives, so the hashes are ours, taken from the
# files this version was built against.
EASYTIER_VERSION = "2.6.4"
EASYTIER_DOWNLOAD_URL = (
    "https://github.com/EasyTier/EasyTier/releases/download/"
    "v{version}/easytier-linux-{asset_arch}-v{version}.zip"
)
EASYTIER_ASSET_ARCHITECTURES = {"amd64": "x86_64", "arm64": "aarch64"}
EASYTIER_SHA256 = {
    "amd64": "61b659eaedba658fa66fe47d17e1426cdd77e5d02fa15fed447bb4357c09dfd6",  # scan: allow
    "arm64": "f533ec25a7ea714e09f645615012200278058525795cc3bb690ff011aec1a70f",  # scan: allow
}
EASYTIER_SUPPORTED_ARCHITECTURES = ("amd64", "arm64")
# The largest release archive a development fetch takes.
EASYTIER_FETCH_LIMIT_BYTES = 256 * 1024 * 1024
# The asset each system and machine takes from the same release, and its
# hash, for every system a hub package is built for. The Linux rows are the
# files the two tables above name; the Windows archive carries wintun.dll
# beside the two programs.
EASYTIER_RELEASE_URL = (
    "https://github.com/EasyTier/EasyTier/releases/download/v{version}/{asset}"
)
EASYTIER_ASSETS = {
    ("linux", "amd64"): (
        "easytier-linux-x86_64-v2.6.4.zip",
        EASYTIER_SHA256["amd64"],
    ),
    ("linux", "arm64"): (
        "easytier-linux-aarch64-v2.6.4.zip",
        EASYTIER_SHA256["arm64"],
    ),
    ("darwin", "amd64"): (
        "easytier-macos-x86_64-v2.6.4.zip",
        "89fc28a6e6995259d76ce3f11775220e8a21c760e94df91a6a9db30a69b6982e",  # scan: allow
    ),
    ("darwin", "arm64"): (
        "easytier-macos-aarch64-v2.6.4.zip",
        "4be1882d1aa36d31c1d6ba0596f2cf8a097e371f8da124212324b2e0f8df7e4b",  # scan: allow
    ),
    ("windows", "amd64"): (
        "easytier-windows-x86_64-v2.6.4.zip",
        "27af91e270e554709b048bd32327fefd2dfce5062ae1e8701af7550c6f525f84",  # scan: allow
    ),
}
# Only these two of the four the archive carries: the web console and its
# embedded twin serve other machines, and this box only runs a node.
EASYTIER_CORE_NAME = "easytier-core"
EASYTIER_CLI_NAME = "easytier-cli"
EASYTIER_CORE_PATH = carried_program(EASYTIER_CORE_NAME)
EASYTIER_CLI_PATH = carried_program(EASYTIER_CLI_NAME)

EASYTIER_UNIT = OVERLAY_EASYTIER_UNIT
EASYTIER_GENERATED_NAME = "easytier.toml"
# The engine's start line, a drop-in over the hub's unit. systemd shows a
# unit's start line to every local user, so its mode is the ordinary one;
# misc/config.md.
EASYTIER_DROPIN_DIR_NAME = f"{EASYTIER_UNIT}.d"
EASYTIER_DROPIN_NAME = "arguments.conf"
# The start arguments file of the 0.4.0 development builds; apply deletes it.
EASYTIER_STALE_ARGUMENTS_NAME = "easytier.env"
# The root-only file that hands the engine the console address in console
# mode, and the variable the engine reads it from; a command line is open
# to every local account.
EASYTIER_ENVIRONMENT_NAME = "easytier_console.env"
EASYTIER_CONFIG_SERVER_ENV = "ET_CONFIG_SERVER"
# The name the process controller knows the engine by; on macOS and
# Windows it holds the start line in place of the drop-in.
EASYTIER_SUPERVISED_NAME = "easytier"

# How the engine learns its network: from the files this hub renders, or from
# EasyTier's own console, which pushes the whole network configuration.
EASYTIER_MODE_MANUAL = "manual"
EASYTIER_MODE_CONSOLE = "console"
EASYTIER_MODES = (EASYTIER_MODE_MANUAL, EASYTIER_MODE_CONSOLE)
EASYTIER_CONFIG_SERVER_SCHEMES = ("tcp", "udp", "ws", "wss")
# The console the engine reaches when it is handed a token alone, and the
# host that console's peer-resolve addresses name, which the engine fetches
# its peers from.
EASYTIER_DEFAULT_CONFIG_SERVER = "udp://config-server.easytier.cn:22020"
EASYTIER_CONSOLE_API_HOST = "api.console.easytier.net"

# The tunnel device the firewall rules name, and the port this box's own peers
# knock on. Both are stated rather than left to the engine: a device it named
# itself would be a device the ruleset matches by luck.
EASYTIER_DEVICE_NAME = "easytier"
# The systems where the engine names its own tunnel device, utunN on macOS;
# the device is found by its address there.
EASYTIER_SYSTEM_NAMED_DEVICE_OS = ("darwin",)
EASYTIER_PEER_PORT = 11010
# Loopback only, and the engine's own default port. Reading the node's state
# goes through it; nothing else may.
EASYTIER_RPC_PORTAL = "127.0.0.1:15888"

# What a fresh network is given: the first host of a random /24 in 10.0.0.0/8,
# never 10.0.0.x or 10.0.1.x, the first networks other software picks, and
# none a network in use overlaps.
EASYTIER_DEFAULT_PREFIX_LEN = 24
EASYTIER_PICK_FIRST_OCTET = 10
EASYTIER_PICK_AVOIDED = ((0, 0), (0, 1))
EASYTIER_PICK_ATTEMPTS = 64
EASYTIER_NAME_PREFIX = "neutrino-"
EASYTIER_NAME_BYTES = 4
EASYTIER_SECRET_BYTES = 24
EASYTIER_NAME_MAX_LEN = 64

# The network secret is the pre-shared key of the whole network: whoever holds
# it joins and decrypts. It is sealed under the vault's data key where it is
# stored, so config/easytier/easytier.json carries no key material.
EASYTIER_SECRET_AAD = b"easytier:network_secret"
# The console address carries an account token that admits machines to it.
EASYTIER_CONFIG_SERVER_AAD = b"easytier:config_server"

# What the engine may be told to connect to first. The three URL forms are the
# engine's discovery addresses, which answer with peer addresses rather than
# being one.
EASYTIER_PEER_SCHEMES = ("tcp", "udp", "ws", "wss", "quic", "ring")
EASYTIER_DISCOVERY_SCHEMES = ("http", "https", "txt", "srv")

EASYTIER_STATUS_TIMEOUT_S = 10

# The routes the peers offer that the manual network's file names, as the
# hub's routes switch last chose them; run-time state, never in config/.
EASYTIER_ROUTES_PATH = UTILS_STATE_ROOT / "easytier_routes.json"
# Present while the hub has deleted a console network's routes from the
# kernel; a restart of the engine brings them back.
EASYTIER_ROUTES_WITHHELD_PATH = UTILS_STATE_ROOT / "easytier_routes_withheld"

# The instance fields a console in secure mode may keep from this box, by the
# name the page shows them under.
EASYTIER_INSTANCE_FIELDS = ("network_name", "address", "hostname")

# Where the supervised engine keeps what it files under HOME (its machine id
# for the console); the LaunchDaemon and the Windows service hand it no HOME.
EASYTIER_HUB_HOME_DIR = UTILS_STATE_ROOT / "easytier"
