"""What Copilot CLI adds to the shared runner of the command line programs.

The module's copy is GitHub's npm package for the machine's platform,
unpacked into ``package`` in the module's directory, the program
``copilot`` there. The program carries Copilot's package and unpacks it on
its first start into ``pkg`` under ``COPILOT_PKG_CACHE_HOME``, which the
launcher and the verify both name the module's copy, so the verify, run as
root, makes the one unpack every account reads. The launcher sets
``COPILOT_AUTO_UPDATE=false``, so the copy downloads no other version, and
the verify runs with the home folder in the module's directory.

Pure: names the program, what the launcher sets and the home folder's
variable.
"""

from neutrino_agent.modules.copilot_cli.config import CopilotCliConfig
from neutrino_agent.modules.copilot_cli.constants import (
    COPILOT_CLI_HOME_VARIABLE,
    COPILOT_CLI_HOME_VARIABLES,
    COPILOT_CLI_LAUNCHER_VARIABLES,
    COPILOT_CLI_NAME,
    COPILOT_CLI_PATH_VARIABLES,
    COPILOT_CLI_PROGRAM,
    COPILOT_CLI_RUNNER,
    COPILOT_CLI_TITLE,
)
from neutrino_agent.modules.shared.programs import ProgramHooks


class CopilotCliHooks(ProgramHooks):
    """Copilot CLI's part of the shared runner."""

    name = COPILOT_CLI_NAME
    title = COPILOT_CLI_TITLE
    runner = COPILOT_CLI_RUNNER
    program = COPILOT_CLI_PROGRAM
    launcher_variables = COPILOT_CLI_LAUNCHER_VARIABLES
    path_variables = COPILOT_CLI_PATH_VARIABLES
    config_class = CopilotCliConfig

    @property
    def home_variable(self) -> str:
        """The variable naming the home folder on this machine's system.

        Returns:
            ``USERPROFILE`` on Windows, ``HOME`` elsewhere.
        """
        return COPILOT_CLI_HOME_VARIABLES.get(
            self._platform.os_name, COPILOT_CLI_HOME_VARIABLE
        )

    def program_parts(self) -> tuple:
        """The program in the module's copy.

        Returns:
            ``copilot``, ``copilot.exe`` on Windows.
        """
        suffix = ".exe" if self._platform.os_name == "windows" else ""
        return (COPILOT_CLI_PROGRAM + suffix,)
