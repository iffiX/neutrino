"""ZCode, Z.ai's desktop coding agent, as a module: a desktop program.

An AppImage on Linux, the app bundle of its disk image on macOS and the
files of its NSIS installer on Windows, each in the module's directory, as
:class:`DesktopProgramModuleRunner` places them.
"""

from neutrino_agent.modules.shared.desktop_program import DesktopProgramModuleRunner
from neutrino_agent.modules.zcode.constants import (
    ZCODE_APPIMAGE,
    ZCODE_NAME,
    ZCODE_RUNNER,
)


class ZcodeModuleRunner(DesktopProgramModuleRunner):
    """Installs and removes ZCode."""

    runner = ZCODE_RUNNER
    name = ZCODE_NAME
    appimage_name = ZCODE_APPIMAGE
