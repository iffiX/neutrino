"""Fixed values of the VSCodium module."""

# The runner a recipe names, the module's name on the wire, and the title its
# services carry.
VS_CODIUM_RUNNER = "vs_codium"
VS_CODIUM_NAME = "vs_codium"
VS_CODIUM_TITLE = "VSCodium"

# The directories the web server and the desktop program land in, and the
# component whose server each account runs.
VS_CODIUM_WEB_DIR_NAME = "web"
VS_CODIUM_DESKTOP_DIR_NAME = "desktop"
VS_CODIUM_WEB_COMPONENT = "web"
# Inside the web server: the Node.js it carries, by system, the script it
# runs, and the file that names its version.
VS_CODIUM_NODE_NAMES = {"windows": "node.exe", "linux": "node", "darwin": "node"}
VS_CODIUM_SERVER_PARTS = ("out", "server-main.js")
VS_CODIUM_PACKAGE_JSON = "package.json"
# The desktop program's ``package.json`` under its directory, by system; the
# Windows program is the msi's, under Program Files.
VS_CODIUM_DESKTOP_PACKAGE_PARTS = {
    "linux": ("resources", "app", "package.json"),
    "darwin": ("VSCodium.app", "Contents", "Resources", "app", "package.json"),
}
# The Windows desktop program the msi installs, under ``%ProgramFiles%``.
VS_CODIUM_MSI_PROGRAM_PARTS = ("VSCodium", "bin", "codium.cmd")

# The token files' directory in the module's and each file's suffix, and
# each account's run directory, which holds its socket on Linux and macOS.
VS_CODIUM_TOKEN_DIR_NAME = "tokens"
VS_CODIUM_TOKEN_SUFFIX = ".token"
VS_CODIUM_RUN_DIR_NAME = "run"
VS_CODIUM_SOCKET_NAME = "vs_codium.sock"
# The longest socket path the system takes, in bytes, without the ending
# zero: ``sun_path`` holds 108 bytes on Linux and 104 on macOS.
VS_CODIUM_SOCKET_PATH_MAX = {"linux": 107, "darwin": 103}
# The address the server listens on where it takes a port, Windows.
VS_CODIUM_LOOPBACK_ADDRESS = "127.0.0.1"
# The cookie the server reads its connection token from, and the label the
# token is derived with.
VS_CODIUM_TOKEN_COOKIE = "vscode-tkn"
VS_CODIUM_TOKEN_LABEL = b"neutrino vs_codium connection token"

# The port the agent takes each instance's forwarder port from, the first
# free one up.
VS_CODIUM_BASE_PORT = 8111

# The forwarder's login cookie, named per entry by the hub; this name and the
# port stand in when the state names none. Its value is the shared
# forwarder's, the key derived from the instance's secret.
VS_CODIUM_COOKIE_PREFIX = "neutrino_vs_codium_"
VS_CODIUM_COOKIE_LABEL = b"neutrino vs_codium cookie"
VS_CODIUM_LOGIN_LIFETIME_S = 7 * 24 * 3600

# macOS: the environment a LaunchDaemon's instance starts with, and the
# shell its terminal opens when the account names none.
VS_CODIUM_DARWIN_PATH = "/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
VS_CODIUM_DARWIN_SHELL = "/bin/zsh"

# The fields one instance's record holds; ``upstream_port`` is the server's
# own loopback port on Windows.
VS_CODIUM_UPSTREAM_PORT_FIELD = "upstream_port"
VS_CODIUM_RECORD_FIELDS = (
    "account",
    "port",
    "upstream_port",
    "secret",
    "local_name",
    "cookie_name",
)
