"""Fixed values of the Kimi Code module."""

# The runner a recipe names, the module's name on the wire, the title its
# services carry, and the name a shell runs the program by.
KIMI_CODE_RUNNER = "kimi_code"
KIMI_CODE_NAME = "kimi_code"
KIMI_CODE_TITLE = "Kimi Code"
KIMI_CODE_PROGRAM = "kimi"
# The variable naming the home folder Kimi Code writes its own files in, by
# system, which its verify points into the module's directory.
KIMI_CODE_HOME_VARIABLES = {"windows": "USERPROFILE"}
KIMI_CODE_HOME_VARIABLE = "HOME"

# What the launcher and every instance set: the copy's automatic update off.
KIMI_CODE_UPDATE_VARIABLE = "KIMI_CODE_NO_AUTO_UPDATE"
KIMI_CODE_LAUNCHER_VARIABLES = ((KIMI_CODE_UPDATE_VARIABLE, "1"),)
# What the program prints its version for, and how long it may take: the
# archive holds no ``package.json``.
KIMI_CODE_VERSION_ARGUMENT = "--version"
KIMI_CODE_VERSION_TIMEOUT_S = 30
# The record of each account's way in to the launcher, a dot file beside the
# instances' records, which the record store reads as every other ``.json``.
KIMI_CODE_PATH_RECORD_NAME = ".path_record.json"
# How much of a failed command's words an ``apply_failed`` keeps.
KIMI_CODE_DETAIL_CHARS = 500

# Kimi Code's own folder in the account's home, the token its web server
# checks every call against there, and its log.
KIMI_CODE_HOME_DIR_NAME = ".kimi-code"
KIMI_CODE_TOKEN_FILE_NAME = "server.token"
KIMI_CODE_LOG_PARTS = ("logs", "kimi-code.log")

# ``kimi web`` listens on loopback alone, on a port the agent picks, and the
# forwarder's port is taken from this one up.
KIMI_CODE_UPSTREAM_HOST = "127.0.0.1"
KIMI_CODE_BASE_PORT = 3200
# The web server's command and its flags.
KIMI_CODE_WEB_COMMAND = "web"
KIMI_CODE_FLAG_PORT = "--port"
KIMI_CODE_FLAG_NO_OPEN = "--no-open"
KIMI_CODE_FLAG_ALLOWED_HOST = "--allowed-host"
# What the Linux template unit reads one instance's port and its allowed
# host from; the second is split into its words, none while empty.
KIMI_CODE_ENV_PORT = "NEUTRINO_KIMI_CODE_PORT"
KIMI_CODE_ENV_ALLOWED = "NEUTRINO_KIMI_CODE_ALLOWED"
# The service's umask: every file Kimi Code writes is the account's alone.
KIMI_CODE_UMASK = "077"
# What a service's PATH holds on Linux and macOS: the account's usual
# command directories under its home, then the system's own; on Windows the
# account's own PATH.
KIMI_CODE_ACCOUNT_PATH_PARTS = ((".local", "bin"), ("bin",))
KIMI_CODE_SYSTEM_PATH = {
    "linux": ("/usr/local/bin", "/usr/bin", "/bin"),
    "darwin": ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"),
}
KIMI_CODE_WINDOWS_SERVICE_PATH = ("%PATH%",)

# The text the instance token is derived from the instance's secret by. The
# token is the one the agent writes into ``server.token``, which Kimi Code's
# page keeps once the address's fragment names it, and which its WebSocket
# carries as a subprotocol.
KIMI_CODE_TOKEN_LABEL = b"neutrino kimi_code token"
KIMI_CODE_TOKEN_FRAGMENT = "token"
KIMI_CODE_SUBPROTOCOL_PREFIX = "kimi-code.bearer."
# The forwarder's login cookie, named per entry by the hub; this name and
# the port stand in when the state names none. Its value is the shared
# forwarder's, the key derived from the instance's secret.
KIMI_CODE_COOKIE_PREFIX = "neutrino_kimi_code_"
KIMI_CODE_COOKIE_LABEL = b"neutrino kimi_code cookie"
KIMI_CODE_LOGIN_LIFETIME_S = 7 * 24 * 3600

# The fields one instance's record holds.
KIMI_CODE_RECORD_FIELDS = (
    "account",
    "port",
    "upstream_port",
    "secret",
    "local_name",
    "cookie_name",
)
