"""What pi adds to the shared runner of the command line programs.

The module's copy is pi's release archive for the machine's platform,
unpacked into ``package`` in the module's directory, the program ``pi``
there beside its ``package.json``. The launcher sets
``PI_SKIP_VERSION_CHECK=1``, so the copy asks no server for a newer
version.

Pure: names the program and what the launcher sets.
"""

from neutrino_agent.modules.pi.config import PiConfig
from neutrino_agent.modules.pi.constants import (
    PI_LAUNCHER_VARIABLES,
    PI_NAME,
    PI_PROGRAM,
    PI_RUNNER,
    PI_TITLE,
)
from neutrino_agent.modules.shared.programs import ProgramHooks


class PiHooks(ProgramHooks):
    """pi's part of the shared runner."""

    name = PI_NAME
    title = PI_TITLE
    runner = PI_RUNNER
    program = PI_PROGRAM
    launcher_variables = PI_LAUNCHER_VARIABLES
    config_class = PiConfig

    def program_parts(self) -> tuple:
        """The program in the module's copy.

        Returns:
            ``pi``, ``pi.exe`` on Windows.
        """
        suffix = ".exe" if self._platform.os_name == "windows" else ""
        return (PI_PROGRAM + suffix,)
