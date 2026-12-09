"""Fixed values of the Qoder CLI module, Qoder's international edition."""

# The module's name on the wire, the runner a recipe names, its title, and
# the name a shell runs the program by.
QODER_CLI_NAME = "qoder_cli"
QODER_CLI_RUNNER = "qoder_cli"
QODER_CLI_TITLE = "Qoder CLI"
QODER_CLI_PROGRAM = "qodercli"

# Each account's own directory, under its home, by system: npm installs the
# package into its prefix ``npm`` there, as CloudCLI's install does.
QODER_CLI_ACCOUNT_PARTS = {
    "linux": (".local", "share", "neutrino", "agent", "qoder_cli"),
    "darwin": ("Library", "Application Support", "Neutrino", "agent", "qoder_cli"),
    "windows": ("AppData", "Local", "Neutrino", "agent", "qoder_cli"),
}
# Where the npm package lands under the prefix, and the script the module's
# Node.js runs, under the account's directory.
QODER_CLI_PACKAGE_PARTS = ("node_modules", "@qoder-ai", "qodercli")
QODER_CLI_SCRIPT_PARTS = ("npm", *QODER_CLI_PACKAGE_PARTS, "bundle", "qodercli.js")
QODER_CLI_ENTRY_PARTS = {
    "linux": QODER_CLI_SCRIPT_PARTS,
    "darwin": QODER_CLI_SCRIPT_PARTS,
    "windows": QODER_CLI_SCRIPT_PARTS,
}

# Linux: an account's npm install runs as a transient service of its own;
# Windows: as a task of its own.
QODER_CLI_INSTALL_UNIT_PREFIX = "neutrino_qoder_cli_install_"
QODER_CLI_INSTALL_TASK_PREFIX = "neutrino_qoder_cli_install_"

# The account's own Qoder CLI settings under its home, and the key in its
# section the module writes there: Qoder CLI's own updater, off.
QODER_CLI_SETTINGS_PARTS = (".qoder", "settings.json")
QODER_CLI_SETTINGS_SECTION = "general"
QODER_CLI_SETTINGS_UPDATER_KEY = "enableAutoUpdate"
