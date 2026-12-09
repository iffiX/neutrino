"""What MiniMax Code adds to the shared runner of the command line programs.

The module's copy of each account is the npm package ``@minimax-ai/code``,
installed by CloudCLI's install into the account's own prefix with the
module's Node.js; its better-sqlite3 fetches its binary from the host the
recipe's npm settings rank fastest. The launcher runs the package's
``cli.js`` with the module's Node.js and sets nothing.

Not pure: its install runs npm as each account.
"""

from neutrino_agent.modules.cloudcli.npm_package import NpmPackageInstall
from neutrino_agent.modules.minimax_code.config import MinimaxCodeConfig
from neutrino_agent.modules.minimax_code.constants import (
    MINIMAX_CODE_ACCOUNT_PARTS,
    MINIMAX_CODE_ENTRY_PARTS,
    MINIMAX_CODE_INSTALL_TASK_PREFIX,
    MINIMAX_CODE_INSTALL_UNIT_PREFIX,
    MINIMAX_CODE_NAME,
    MINIMAX_CODE_PACKAGE_PARTS,
    MINIMAX_CODE_PROGRAM,
    MINIMAX_CODE_RUNNER,
    MINIMAX_CODE_TITLE,
)
from neutrino_agent.modules.shared.programs import ProgramHooks


class MinimaxCodeInstall(NpmPackageInstall):
    """MiniMax Code's npm install into each account's own prefix."""

    name = MINIMAX_CODE_NAME
    title = MINIMAX_CODE_TITLE
    runner = MINIMAX_CODE_RUNNER
    account_parts = MINIMAX_CODE_ACCOUNT_PARTS
    install_unit_prefix = MINIMAX_CODE_INSTALL_UNIT_PREFIX
    install_task_prefix = MINIMAX_CODE_INSTALL_TASK_PREFIX
    package_parts = MINIMAX_CODE_PACKAGE_PARTS
    entry_parts = MINIMAX_CODE_ENTRY_PARTS


class MinimaxCodeHooks(ProgramHooks):
    """MiniMax Code's part of the shared runner."""

    name = MINIMAX_CODE_NAME
    title = MINIMAX_CODE_TITLE
    runner = MINIMAX_CODE_RUNNER
    program = MINIMAX_CODE_PROGRAM
    config_class = MinimaxCodeConfig
    installer_class = MinimaxCodeInstall
