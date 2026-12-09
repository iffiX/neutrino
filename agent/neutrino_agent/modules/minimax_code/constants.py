"""Fixed values of the MiniMax Code module."""

# The module's name on the wire, the runner a recipe names, its title, and
# the name a shell runs the program by.
MINIMAX_CODE_NAME = "minimax_code"
MINIMAX_CODE_RUNNER = "minimax_code"
MINIMAX_CODE_TITLE = "MiniMax Code"
MINIMAX_CODE_PROGRAM = "mcode"

# Each account's own directory, under its home, by system: npm installs the
# package into its prefix ``npm`` there, as CloudCLI's install does.
MINIMAX_CODE_ACCOUNT_PARTS = {
    "linux": (".local", "share", "neutrino", "agent", "minimax_code"),
    "darwin": (
        "Library",
        "Application Support",
        "Neutrino",
        "agent",
        "minimax_code",
    ),
    "windows": ("AppData", "Local", "Neutrino", "agent", "minimax_code"),
}
# Where the npm package lands under the prefix, and the script the module's
# Node.js runs, under the account's directory.
MINIMAX_CODE_PACKAGE_PARTS = ("node_modules", "@minimax-ai", "code")
MINIMAX_CODE_SCRIPT_PARTS = ("npm", *MINIMAX_CODE_PACKAGE_PARTS, "cli.js")
MINIMAX_CODE_ENTRY_PARTS = {
    "linux": MINIMAX_CODE_SCRIPT_PARTS,
    "darwin": MINIMAX_CODE_SCRIPT_PARTS,
    "windows": MINIMAX_CODE_SCRIPT_PARTS,
}

# Linux: an account's npm install runs as a transient service of its own;
# Windows: as a task of its own.
MINIMAX_CODE_INSTALL_UNIT_PREFIX = "neutrino_minimax_code_install_"
MINIMAX_CODE_INSTALL_TASK_PREFIX = "neutrino_minimax_code_install_"
