"""What Grok Build adds to the shared runner of the command line programs.

The module's copy of each account is the npm package ``@xai-official/grok``,
installed by CloudCLI's install into the account's own prefix with the
module's Node.js. The package's install script unpacks the program from the
platform's package into ``GROK_HOME``, which the install points into the
account's directory of the module, so ``~/.grok`` stays the account's own.
The launcher starts that program with ``GROK_DISABLE_AUTOUPDATER=1``.

Not pure: its install runs npm as each account.
"""

from neutrino_agent.modules.cloudcli.npm_package import NpmPackageInstall
from neutrino_agent.modules.grok_build.config import GrokBuildConfig
from neutrino_agent.modules.grok_build.constants import (
    GROK_BUILD_ACCOUNT_PARTS,
    GROK_BUILD_ENTRY_PARTS,
    GROK_BUILD_HOME_DIR_NAME,
    GROK_BUILD_HOME_VARIABLE,
    GROK_BUILD_INSTALL_TASK_PREFIX,
    GROK_BUILD_INSTALL_UNIT_PREFIX,
    GROK_BUILD_LAUNCHER_VARIABLES,
    GROK_BUILD_NAME,
    GROK_BUILD_PACKAGE_PARTS,
    GROK_BUILD_PROGRAM,
    GROK_BUILD_RUNNER,
    GROK_BUILD_TITLE,
)
from neutrino_agent.modules.shared.programs import ProgramHooks


class GrokBuildInstall(NpmPackageInstall):
    """Grok Build's npm install into each account's own prefix."""

    name = GROK_BUILD_NAME
    title = GROK_BUILD_TITLE
    runner = GROK_BUILD_RUNNER
    account_parts = GROK_BUILD_ACCOUNT_PARTS
    install_unit_prefix = GROK_BUILD_INSTALL_UNIT_PREFIX
    install_task_prefix = GROK_BUILD_INSTALL_TASK_PREFIX
    package_parts = GROK_BUILD_PACKAGE_PARTS
    entry_parts = GROK_BUILD_ENTRY_PARTS
    is_entry_run_by_node = False

    def install_variables(self, directory: str) -> dict:
        """``GROK_HOME`` in the account's directory of the module, where the install script unpacks the program.

        Args:
            directory: The account's directory of the module.

        Returns:
            ``{GROK_HOME: <directory>/grok_home}``.
        """
        return {
            GROK_BUILD_HOME_VARIABLE: self._join(directory, GROK_BUILD_HOME_DIR_NAME)
        }


class GrokBuildHooks(ProgramHooks):
    """Grok Build's part of the shared runner."""

    name = GROK_BUILD_NAME
    title = GROK_BUILD_TITLE
    runner = GROK_BUILD_RUNNER
    program = GROK_BUILD_PROGRAM
    launcher_variables = GROK_BUILD_LAUNCHER_VARIABLES
    config_class = GrokBuildConfig
    installer_class = GrokBuildInstall
