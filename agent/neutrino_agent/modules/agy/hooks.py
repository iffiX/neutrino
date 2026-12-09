"""What Antigravity CLI adds to the shared runner of the command line programs.

The module's copy is Google's release archive for the machine's platform,
the one program ``antigravity`` unpacked into ``package`` in the module's
directory, which the launcher ``agy`` starts. The launcher sets
``AGY_CLI_DISABLE_AUTO_UPDATE=true``, so the copy downloads no other
version, and the copy's version is what the program prints for
``--version``.

Pure: names the program, the file it is started from and what the launcher
sets.
"""

from neutrino_agent.modules.agy.config import AgyConfig
from neutrino_agent.modules.agy.constants import (
    AGY_FILE,
    AGY_LAUNCHER_VARIABLES,
    AGY_NAME,
    AGY_PROGRAM,
    AGY_RUNNER,
    AGY_TITLE,
    AGY_VERSION_ARGUMENT,
)
from neutrino_agent.modules.shared.programs import ProgramHooks


class AgyHooks(ProgramHooks):
    """Antigravity CLI's part of the shared runner."""

    name = AGY_NAME
    title = AGY_TITLE
    runner = AGY_RUNNER
    program = AGY_PROGRAM
    launcher_variables = AGY_LAUNCHER_VARIABLES
    version_argument = AGY_VERSION_ARGUMENT
    config_class = AgyConfig

    def program_parts(self) -> tuple:
        """The program in the module's copy.

        Returns:
            ``antigravity``, ``antigravity.exe`` on Windows.
        """
        suffix = ".exe" if self._platform.os_name == "windows" else ""
        return (AGY_FILE + suffix,)
