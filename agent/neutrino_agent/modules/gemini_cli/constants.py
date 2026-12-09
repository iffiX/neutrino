"""Fixed values of the Gemini CLI module."""

# The module's name on the wire, the runner a recipe names, its title, and
# the name a shell runs the program by.
GEMINI_CLI_NAME = "gemini_cli"
GEMINI_CLI_RUNNER = "gemini_cli"
GEMINI_CLI_TITLE = "Gemini CLI"
GEMINI_CLI_PROGRAM = "gemini"
# The variable naming the home folder Gemini CLI writes its own files in, by
# system, which its verify points into the module's directory.
GEMINI_CLI_HOME_VARIABLES = {"windows": "USERPROFILE"}
GEMINI_CLI_HOME_VARIABLE = "HOME"

# The bundle in the npm package, which the module's Node.js runs, and where
# the interpreter sits in the ``node`` artifact, by system.
GEMINI_CLI_BUNDLE_PARTS = ("bundle", "gemini.js")
GEMINI_CLI_NODE_DIR_NAME = "node"
GEMINI_CLI_NODE_PARTS = {
    "linux": ("bin", "node"),
    "darwin": ("bin", "node"),
    "windows": ("node.exe",),
}

# The account's own settings file, and where its updater is turned off:
# the update check and the automatic update.
GEMINI_CLI_SETTINGS_PARTS = (".gemini", "settings.json")
GEMINI_CLI_SETTINGS_SECTION = "general"
GEMINI_CLI_SETTINGS_UPDATER_KEYS = ("enableAutoUpdate", "enableAutoUpdateNotification")
