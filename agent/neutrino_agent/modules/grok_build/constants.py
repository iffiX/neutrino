"""Fixed values of the Grok Build module."""

# The module's name on the wire, the runner a recipe names, its title, and
# the name a shell runs the program by.
GROK_BUILD_NAME = "grok_build"
GROK_BUILD_RUNNER = "grok_build"
GROK_BUILD_TITLE = "Grok Build"
GROK_BUILD_PROGRAM = "grok"

# Each account's own directory, under its home, by system: npm installs the
# package into its prefix ``npm`` there, as CloudCLI's install does.
GROK_BUILD_ACCOUNT_PARTS = {
    "linux": (".local", "share", "neutrino", "agent", "grok_build"),
    "darwin": ("Library", "Application Support", "Neutrino", "agent", "grok_build"),
    "windows": ("AppData", "Local", "Neutrino", "agent", "grok_build"),
}
# Where the npm package lands under the prefix.
GROK_BUILD_PACKAGE_PARTS = ("node_modules", "@xai-official", "grok")
# The folder the package's install script unpacks the program into, under
# the account's directory: the script's ``GROK_HOME``.
GROK_BUILD_HOME_DIR_NAME = "grok_home"
GROK_BUILD_HOME_VARIABLE = "GROK_HOME"
# The program the launcher starts, under the account's directory.
GROK_BUILD_ENTRY_PARTS = {
    "linux": (GROK_BUILD_HOME_DIR_NAME, "bin", "grok"),
    "darwin": (GROK_BUILD_HOME_DIR_NAME, "bin", "grok"),
    "windows": (GROK_BUILD_HOME_DIR_NAME, "bin", "grok.exe"),
}

# Linux: an account's npm install runs as a transient service of its own;
# Windows: as a task of its own.
GROK_BUILD_INSTALL_UNIT_PREFIX = "neutrino_grok_build_install_"
GROK_BUILD_INSTALL_TASK_PREFIX = "neutrino_grok_build_install_"

# What the launcher sets: the program's own updater off.
GROK_BUILD_LAUNCHER_VARIABLES = (("GROK_DISABLE_AUTOUPDATER", "1"),)
