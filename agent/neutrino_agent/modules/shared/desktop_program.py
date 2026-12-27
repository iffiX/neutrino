"""A program with a window that a person opens, with no service: its runner.

Its software lands as its artifacts' kinds say: an AppImage kept at
:attr:`DesktopProgramModuleRunner.appimage_name` in the module's directory
and opened to every account, a disk image's app bundle or an NSIS
installer's files under the artifact's directory. The engine makes the
shortcut the recipe's ``desktops`` name. The installed version is read from
a macOS bundle's ``Info.plist``, and is the recipe's on Linux and Windows,
whose sealed copy no updater can change. An uninstall removes the module's
directory.

Not pure: reads and removes files.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import os
import plistlib

from neutrino_agent.constants import AGENT_ARTIFACT_PROGRAM_KINDS
from neutrino_agent.modules.shared.base import ModuleRunner
from neutrino_agent.modules.shared.package import desktops_of, joiner, params_of
from neutrino_agent.modules.shared.unpacked_tree import remove_tree

# Where a macOS bundle names its version.
BUNDLE_INFO_PARTS = ("Contents", "Info.plist")
BUNDLE_VERSION_KEY = "CFBundleShortVersionString"


class DesktopProgramModuleRunner(ModuleRunner):
    """Installs and removes one desktop program, which runs only when a person opens it.

    Attributes:
        appimage_name: The AppImage's file name in the module's directory.
    """

    is_service = False
    appimage_name = ""

    def binary_path(self, recipe: dict, artifact: dict) -> str:
        """Where the module's AppImage is kept.

        Args:
            recipe: The module's recipe.
            artifact: The artifact.

        Returns:
            :attr:`appimage_name` in the module's directory.
        """
        return joiner(self._platform.os_name)(self.module_dir, self.appimage_name)

    def install_artifact(self, recipe: dict, artifact: dict, path: str) -> None:
        """Put one artifact on the machine as its kind says, an AppImage opened to every account.

        Args:
            recipe: The module's recipe.
            artifact: The artifact as the recipe names it.
            path: The received file, whose digest was checked.

        Raises:
            ModuleApplyError: ``install_failed {detail}`` for an artifact
                the module cannot put anywhere.
            InstallError: When an installer refuses the package.
            OSError: When the module's directory cannot be written.
        """
        super().install_artifact(recipe, artifact, path)
        if artifact.get("kind") in AGENT_ARTIFACT_PROGRAM_KINDS:
            self._platform.open_to_accounts(self.module_dir)

    def is_active(self) -> bool:
        """A desktop program reads running once configured, as a command line program does.

        Returns:
            True: nothing of it runs until a person opens it.
        """
        return True

    def details(self, recipe: dict) -> dict:
        """The installed version, and that the module's own copy is there.

        Args:
            recipe: The module's recipe, empty for a module the state does
                not name.

        Returns:
            ``{version, has_module_copy}``, which the page reads as a
            command line program's; empty while the program is not there.
        """
        version = self.installed_version(recipe)
        return {"version": version, "has_module_copy": True} if version else {}

    def installed_version(self, recipe: dict) -> str:
        """The version of the program on this machine.

        Args:
            recipe: The module's recipe.

        Returns:
            A macOS bundle's ``CFBundleShortVersionString``; the recipe's
            version elsewhere; empty for a bundle that cannot be read.
        """
        if self._platform.os_name != "darwin":
            return str(params_of(recipe).get("version", "") or "")
        for desktop in desktops_of(recipe).values():
            program = str(desktop.get("program", "") or "")
            if not program:
                continue
            return bundle_version(
                os.path.join(self.module_dir, *program.split("/"), *BUNDLE_INFO_PARTS)
            )
        return ""

    def uninstall(self, recipe: dict) -> None:
        """Remove the module's directory, the program in it; the person's own files stay.

        Args:
            recipe: The module's recipe.
        """
        remove_tree(self.module_dir)


def bundle_version(path: str) -> str:
    """The version a macOS bundle's ``Info.plist`` names.

    Args:
        path: The ``Info.plist``.

    Returns:
        Its ``CFBundleShortVersionString``; empty when it cannot be read.
    """
    try:
        with open(path, "rb") as stream:
            held = plistlib.load(stream)
    except (OSError, ValueError, plistlib.InvalidFileException):
        return ""
    return str(held.get(BUNDLE_VERSION_KEY, "") or "") if isinstance(held, dict) else ""
