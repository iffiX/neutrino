"""Fixed values of the Antigravity CLI module."""

# The module's name on the wire, the runner a recipe names, its title, the
# name a shell runs the program by, and the program's file in the archive.
AGY_NAME = "agy"
AGY_RUNNER = "agy"
AGY_TITLE = "Antigravity CLI"
AGY_PROGRAM = "agy"
AGY_FILE = "antigravity"

# What the launcher sets: the copy's automatic update off.
AGY_LAUNCHER_VARIABLES = (("AGY_CLI_DISABLE_AUTO_UPDATE", "true"),)
# What the program prints its version for: the archive holds no
# ``package.json``.
AGY_VERSION_ARGUMENT = "--version"
