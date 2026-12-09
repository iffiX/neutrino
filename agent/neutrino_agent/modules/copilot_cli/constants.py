"""Fixed values of the Copilot CLI module."""

# The module's name on the wire, the runner a recipe names, its title, and
# the name a shell runs the program by.
COPILOT_CLI_NAME = "copilot_cli"
COPILOT_CLI_RUNNER = "copilot_cli"
COPILOT_CLI_TITLE = "Copilot CLI"
COPILOT_CLI_PROGRAM = "copilot"
# The variable naming the home folder Copilot writes its own files in, by
# system, which its verify points into the module's directory.
COPILOT_CLI_HOME_VARIABLES = {"windows": "USERPROFILE"}
COPILOT_CLI_HOME_VARIABLE = "HOME"

# What the launcher sets: the copy's automatic update off.
COPILOT_CLI_LAUNCHER_VARIABLES = (("COPILOT_AUTO_UPDATE", "false"),)
# The folder Copilot unpacks the package its program carries into, and reads
# it from at every start: the module's copy, so every account reads the one
# unpack the verify made there.
COPILOT_CLI_PATH_VARIABLES = (("COPILOT_PKG_CACHE_HOME", ("package",)),)
