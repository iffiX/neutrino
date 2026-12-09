"""Fixed values of the CodeBuddy Code module."""

# The runner a recipe names, the module's name on the wire, the title its
# services carry, and the name a shell runs the program by.
CODEBUDDY_CODE_RUNNER = "codebuddy_code"
CODEBUDDY_CODE_NAME = "codebuddy_code"
CODEBUDDY_CODE_TITLE = "CodeBuddy Code"
CODEBUDDY_CODE_PROGRAM = "codebuddy"

# Each account's own directory, under its home, by system: npm installs the
# package into its prefix ``npm`` there, as CloudCLI's install does.
CODEBUDDY_CODE_ACCOUNT_PARTS = {
    "linux": (".local", "share", "neutrino", "agent", "codebuddy_code"),
    "darwin": (
        "Library",
        "Application Support",
        "Neutrino",
        "agent",
        "codebuddy_code",
    ),
    "windows": ("AppData", "Local", "Neutrino", "agent", "codebuddy_code"),
}
# Where the npm package lands under the prefix, and the script the module's
# Node.js runs, under the account's directory.
CODEBUDDY_CODE_PACKAGE_PARTS = ("node_modules", "@tencent-ai", "codebuddy-code")
CODEBUDDY_CODE_SCRIPT_PARTS = ("npm", *CODEBUDDY_CODE_PACKAGE_PARTS, "bin", "codebuddy")
CODEBUDDY_CODE_ENTRY_PARTS = {
    "linux": CODEBUDDY_CODE_SCRIPT_PARTS,
    "darwin": CODEBUDDY_CODE_SCRIPT_PARTS,
    "windows": CODEBUDDY_CODE_SCRIPT_PARTS,
}

# Linux: an account's npm install runs as a transient service of its own;
# Windows: as a task of its own.
CODEBUDDY_CODE_INSTALL_UNIT_PREFIX = "neutrino_codebuddy_code_install_"
CODEBUDDY_CODE_INSTALL_TASK_PREFIX = "neutrino_codebuddy_code_install_"

# What the launcher and the service set: the program's own updater off.
CODEBUDDY_CODE_LAUNCHER_VARIABLES = (("DISABLE_AUTOUPDATER", "1"),)
# The record of each account's way in to the launcher, a dot file beside the
# instances' records, which the record store reads as every other ``.json``.
CODEBUDDY_CODE_PATH_RECORD_NAME = ".path_record.json"

# The page listens on loopback alone, on a port the agent picks, and the
# forwarder's port is taken from this one up.
CODEBUDDY_CODE_UPSTREAM_HOST = "127.0.0.1"
CODEBUDDY_CODE_BASE_PORT = 3301
# ``codebuddy --serve`` and its flags.
CODEBUDDY_CODE_FLAG_SERVE = "--serve"
CODEBUDDY_CODE_FLAG_HOST = "--host"
CODEBUDDY_CODE_FLAG_PORT = "--port"
# What the Linux template unit reads one instance's script and port from.
CODEBUDDY_CODE_ENV_BIN = "NEUTRINO_CODEBUDDY_BIN"
CODEBUDDY_CODE_ENV_PORT = "NEUTRINO_CODEBUDDY_PORT"
# The page's own login: its mode, its password, derived from the instance's
# secret with this label, its host check, and the origins it answers.
CODEBUDDY_CODE_ENV_AUTH = "CODEBUDDY_GATEWAY_AUTH"
CODEBUDDY_CODE_AUTH_PASSWORD = "password"
CODEBUDDY_CODE_ENV_PASSWORD = "CODEBUDDY_GATEWAY_PASSWORD"
CODEBUDDY_CODE_PASSWORD_LABEL = b"neutrino codebuddy_code password"
CODEBUDDY_CODE_ENV_HOST_CHECK = "CODEBUDDY_DISABLE_HOST_VALIDATION"
CODEBUDDY_CODE_ENV_ORIGINS = "CODEBUDDY_CODE_CORS_ORIGINS"
CODEBUDDY_CODE_ALL_ORIGINS = "*"
# The service's umask: every file the program writes is the account's alone.
CODEBUDDY_CODE_UMASK = "077"

# The page's own login cookie, the route that answers whether a request is
# signed in and sets that cookie, and how much of a failure's words a code keeps.
CODEBUDDY_CODE_COOKIE = "gateway_session"
CODEBUDDY_CODE_STATUS_PATH = "/api/v1/auth/status"
CODEBUDDY_CODE_DETAIL_CHARS = 500

# The fields one instance's record holds, the version npm installed into its
# prefix among them, and the ones its forwarder serves.
CODEBUDDY_CODE_RECORD_FIELDS = (
    "account",
    "port",
    "upstream_port",
    "secret",
    "local_name",
    "cookie_name",
    "version",
)
CODEBUDDY_CODE_FORWARDER_FIELDS = CODEBUDDY_CODE_RECORD_FIELDS[:-1]
