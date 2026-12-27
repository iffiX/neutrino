"""Fixed values of the OpenIDEA module."""

# The runner a recipe names, the module's name on the wire and the title its
# services carry.
OPENIDEA_RUNNER = "openidea"
OPENIDEA_NAME = "openidea"
OPENIDEA_TITLE = "OpenIDEA"

# Under the module's directory: the web server by system, the front end it
# serves, and the Linux desktop program.
OPENIDEA_SERVER_PARTS = {
    "linux": ("server", "openidea-server"),
    "darwin": ("server", "openidea-server"),
    "windows": ("server", "openidea-server.exe"),
}
OPENIDEA_WEB_DIR_NAME = "dist"
# The component whose files each account's server runs.
OPENIDEA_WEB_COMPONENT = "web"
# What the web server prints its version with, ``openidea-server 0.1.63
# (protocol 5)``, the word its answer opens with, and how long it may take.
OPENIDEA_VERSION_ARGUMENT = "--version"
OPENIDEA_VERSION_PREFIX = "openidea-server"
OPENIDEA_VERSION_TIMEOUT_S = 30
# The macOS desktop program's bundle under the module's directory.
OPENIDEA_DARWIN_BUNDLE_PARTS = ("desktop", "OpenIDEA.app")
OPENIDEA_APPIMAGE_NAME = "OpenIDEA.AppImage"
# The Windows desktop program the msi installs, under ``%ProgramFiles%``.
OPENIDEA_MSI_PROGRAM_PARTS = ("OpenIDEA", "openidea.exe")

# The page listens on loopback alone, on a port the agent picks, and the
# forwarder's port is taken from this one up.
OPENIDEA_UPSTREAM_HOST = "127.0.0.1"
OPENIDEA_BASE_PORT = 3401
# ``openidea-server --web`` and the variables it reads its address, its
# front end and its token from.
OPENIDEA_FLAG_WEB = "--web"
OPENIDEA_ENV_HOST = "OPENIDEA_HOST"
OPENIDEA_ENV_PORT = "OPENIDEA_PORT"
OPENIDEA_ENV_WEB_DIR = "OPENIDEA_WEB_DIR"
OPENIDEA_ENV_TOKEN = "OPENIDEA_WEB_TOKEN"
# The page's token, derived from the instance's secret with this label.
OPENIDEA_TOKEN_LABEL = b"neutrino openidea token"
# The service's umask: every file the program writes is the account's alone.
OPENIDEA_UMASK = "077"

# The page's own login cookie, the route that trades the token for it, and
# how much of a failure's words a log line keeps.
OPENIDEA_COOKIE = "openidea_token"
OPENIDEA_AUTH_PATH = "/api/auth"
OPENIDEA_DETAIL_CHARS = 500

# What a service's PATH holds after the launcher folders.
OPENIDEA_ACCOUNT_PATH_PARTS = ((".local", "bin"), ("bin",))
OPENIDEA_SYSTEM_PATH = {
    "linux": ("/usr/local/bin", "/usr/bin", "/bin"),
    "darwin": ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"),
}
OPENIDEA_WINDOWS_SERVICE_PATH = ("%PATH%",)

# The fields one instance's record holds.
OPENIDEA_RECORD_FIELDS = (
    "account",
    "port",
    "upstream_port",
    "secret",
    "local_name",
    "cookie_name",
)
