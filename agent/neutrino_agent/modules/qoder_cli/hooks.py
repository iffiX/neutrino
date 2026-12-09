"""What Qoder CLI, Qoder's international edition, adds to the shared runner of the command line programs.

The module's copy of each account is the npm package ``@qoder-ai/qodercli``,
installed by CloudCLI's install into the account's own prefix with the
module's Node.js. The launcher runs the package's ``bundle/qodercli.js``
with the module's Node.js and sets nothing.

Not pure: its install runs npm as each account.
"""

from neutrino_agent.modules.cloudcli.npm_package import NpmPackageInstall
from neutrino_agent.modules.qoder_cli.config import QoderCliConfig
from neutrino_agent.modules.qoder_cli.constants import (
    QODER_CLI_ACCOUNT_PARTS,
    QODER_CLI_ENTRY_PARTS,
    QODER_CLI_INSTALL_TASK_PREFIX,
    QODER_CLI_INSTALL_UNIT_PREFIX,
    QODER_CLI_NAME,
    QODER_CLI_PACKAGE_PARTS,
    QODER_CLI_PROGRAM,
    QODER_CLI_RUNNER,
    QODER_CLI_TITLE,
)
from neutrino_agent.modules.shared.programs import ProgramHooks


class QoderCliInstall(NpmPackageInstall):
    """Qoder CLI's npm install into each account's own prefix."""

    name = QODER_CLI_NAME
    title = QODER_CLI_TITLE
    runner = QODER_CLI_RUNNER
    account_parts = QODER_CLI_ACCOUNT_PARTS
    install_unit_prefix = QODER_CLI_INSTALL_UNIT_PREFIX
    install_task_prefix = QODER_CLI_INSTALL_TASK_PREFIX
    package_parts = QODER_CLI_PACKAGE_PARTS
    entry_parts = QODER_CLI_ENTRY_PARTS


class QoderCliHooks(ProgramHooks):
    """Qoder CLI's part of the shared runner."""

    name = QODER_CLI_NAME
    title = QODER_CLI_TITLE
    runner = QODER_CLI_RUNNER
    program = QODER_CLI_PROGRAM
    config_class = QoderCliConfig
    installer_class = QoderCliInstall
