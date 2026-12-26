"""Fixed values of the VS Code module."""

# The runner a recipe names, the module's name on the wire, and the title its
# services carry.
VSCODE_RUNNER = "vscode"
VSCODE_NAME = "vscode"
VSCODE_TITLE = "VS Code server"

# The CLI's own name inside the archive Microsoft publishes, by system, and
# the directories the web service's CLI and the desktop program land in.
VSCODE_CLI_NAMES = {"windows": "code.exe", "linux": "code", "darwin": "code"}
VSCODE_CLI_DIR_NAME = "cli"
VSCODE_DESKTOP_DIR_NAME = "desktop"
# The component whose CLI runs each account's server.
VSCODE_WEB_COMPONENT = "web"
# The desktop program's ``package.json`` under its directory, by system,
# which names its version; on Windows it sits under a folder named after the
# build's commit, ``*`` here.
VSCODE_DESKTOP_PACKAGE_PARTS = {
    "linux": ("resources", "app", "package.json"),
    "windows": ("*", "resources", "app", "package.json"),
    "darwin": (
        "Visual Studio Code.app",
        "Contents",
        "Resources",
        "app",
        "package.json",
    ),
}
# The token files' directory in the module's, which on Linux holds each
# account's environment file too.
VSCODE_TOKEN_DIR_NAME = "tokens"

# What the CLI prints its version with, the word its answer opens with, and
# how long it may take.
VSCODE_VERSION_ARGUMENT = "--version"
VSCODE_VERSION_PREFIX = "code"
VSCODE_VERSION_TIMEOUT_S = 30

# What every instance runs after the CLI's path.
VSCODE_SERVE_ARGUMENTS = ("serve-web", "--accept-server-license-terms")
# The address an instance listens on and a reported url names when the
# hub names none: loopback, where the agent's end of a ``connect`` stream
# reaches it.
VSCODE_LOOPBACK_ADDRESS = "127.0.0.1"
# The port the agent takes each instance's port from, the first free one up.
VSCODE_BASE_PORT = 8000

# The file watcher of a served workspace takes one inotify watch per directory
# and one instance per window; a distribution's defaults (8192 or 65536
# watches, 128 instances) run out on a home directory. These are the floors
# the module raises a Linux machine to, and the drop-in that holds them.
VSCODE_LINUX_SYSCTL_PATH = "/etc/sysctl.d/90-neutrino-vscode.conf"
VSCODE_LINUX_SYSCTL_FLOORS = {
    "fs.inotify.max_user_watches": 524288,
    "fs.inotify.max_user_instances": 512,
}
VSCODE_LINUX_SYSCTL_PROC_DIR = "/proc/sys"
