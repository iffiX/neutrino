"""The Grok Build desktop app as a module: a desktop program.

An AppImage on Linux and the app bundle of its disk image on macOS, each
in the module's directory. On Windows its Inno Setup installer installs it
for the whole machine with its own Start menu entry, and its own
uninstaller removes it. The module runs the installer only where no Grok
Build is installed for the whole machine, and writes its mark first; an
install with no mark is the person's, a conflict: the row names it, and the
person's press runs its uninstaller with no window.

Not pure: runs the installer and its uninstaller, and writes the mark.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import os
import time

from neutrino_agent.constants import AGENT_ARTIFACT_KIND_INNO
from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.grok_build_desktop.constants import (
    GROK_BUILD_DESKTOP_APP_IDS,
    GROK_BUILD_DESKTOP_APPIMAGE,
    GROK_BUILD_DESKTOP_INNO_ARGUMENTS,
    GROK_BUILD_DESKTOP_NAME,
    GROK_BUILD_DESKTOP_REMOVE_RETRY_S,
    GROK_BUILD_DESKTOP_REMOVE_TRIES,
    GROK_BUILD_DESKTOP_RUNNER,
    GROK_BUILD_DESKTOP_TITLE,
)
from neutrino_agent.modules.shared import installers
from neutrino_agent.modules.shared.conflict import CONFLICT_SOURCE_APP, conflict
from neutrino_agent.modules.shared.desktop_program import DesktopProgramModuleRunner
from neutrino_agent.modules.shared.package import joiner
from neutrino_agent.modules.shared.package_mark import ModulePackageMark
from neutrino_agent.modules.shared.subprocess_run import command_detail
from neutrino_agent.modules.shared.unpacked_tree import remove_tree
from neutrino_agent.platforms.detect import platform_tuple

# The log the uninstaller writes, in the module's directory.
UNINSTALL_LOG_NAME = "uninstall.log"


class GrokBuildDesktopModuleRunner(DesktopProgramModuleRunner):
    """Installs and removes the Grok Build desktop app."""

    runner = GROK_BUILD_DESKTOP_RUNNER
    name = GROK_BUILD_DESKTOP_NAME
    appimage_name = GROK_BUILD_DESKTOP_APPIMAGE

    def installer_arguments(self, recipe: dict, artifact: dict) -> tuple:
        """The installer's own arguments: the app does not start once installed.

        Args:
            recipe: The module's recipe.
            artifact: The ``inno`` artifact.

        Returns:
            ``/MERGETASKS=!runcode``.
        """
        return GROK_BUILD_DESKTOP_INNO_ARGUMENTS

    def install_artifact(self, recipe: dict, artifact: dict, path: str) -> None:
        """Put one artifact on the machine; on Windows run the installer unless the app is the person's.

        Args:
            recipe: The module's recipe.
            artifact: The artifact as the recipe names it.
            path: The received file, whose digest was checked.

        Raises:
            ModuleApplyError: ``install_failed {detail}`` for an artifact
                the module cannot put anywhere.
            InstallError: When the installer fails.
            OSError: When the module's directory cannot be written.
        """
        if artifact.get("kind") != AGENT_ARTIFACT_KIND_INNO:
            super().install_artifact(recipe, artifact, path)
            return
        if not self.is_marked() and self._uninstaller():
            self._log(
                f"{self.name}: found the computer's own Grok Build, installed nothing"
            )
            return
        self._package_mark().keep()
        try:
            super().install_artifact(recipe, artifact, path)
        finally:
            if not self._uninstaller():
                self._package_mark().forget()

    def uninstall_package(self, recipe: dict, artifact: dict) -> None:
        """Uninstall the app the module installed, before another version's install.

        Args:
            recipe: The module's recipe.
            artifact: The artifact of the version being replaced.

        Raises:
            InstallError: When the uninstaller fails.
        """
        if artifact.get("kind") != AGENT_ARTIFACT_KIND_INNO:
            return
        if not self.is_marked():
            self._log(f"{self.name}: the computer's own Grok Build stays")
            return
        self._run_uninstaller()

    def uninstall(self, recipe: dict) -> None:
        """Uninstall the app the module installed and remove the module's directory.

        A Grok Build with no mark is the person's and stays installed.

        Args:
            recipe: The module's recipe.

        Raises:
            InstallError: When the uninstaller fails.
        """
        if self.is_marked():
            self._run_uninstaller()
        self._remove_module_dir()

    def is_software_kept(self) -> bool:
        """Whether an uninstall leaves a Grok Build on the computer: a person's, with no mark.

        Returns:
            True on Windows while such an install stands.
        """
        return not self.is_marked() and bool(self._uninstaller())

    def conflict(self) -> dict:
        """The person's own Grok Build installed for the whole machine.

        Returns:
            ``{name, version, source}`` on Windows while such an install
            stands with no mark, the version its install recorded; empty
            otherwise.
        """
        if self.is_marked() or not self._uninstaller():
            return {}
        return conflict(
            GROK_BUILD_DESKTOP_TITLE,
            installers.inno_version(self._app_id()),
            CONFLICT_SOURCE_APP,
        )

    def remove_conflict(self) -> None:
        """Run the person's Grok Build's own uninstaller with no window.

        Raises:
            ModuleApplyError: ``conflict_remove_failed {detail}``.
        """
        if not self.conflict():
            return
        try:
            os.makedirs(self.module_dir, exist_ok=True)
            installers.uninstall_inno(
                self._app_id(),
                log_path=joiner(self._platform.os_name)(
                    self.module_dir, UNINSTALL_LOG_NAME
                ),
            )
        except Exception as error:  # noqa: BLE001 - reported as the step's code
            raise ModuleApplyError(
                "conflict_remove_failed", {"detail": command_detail(error)[:500]}
            )
        self._log(f"{self.name}: removed the computer's own Grok Build")

    def installed_version(self, recipe: dict) -> str:
        """The version of the app on this machine.

        Args:
            recipe: The module's recipe.

        Returns:
            On Windows the version its install recorded; elsewhere as
            :class:`DesktopProgramModuleRunner` reads it.
        """
        if self._platform.os_name != "windows":
            return super().installed_version(recipe)
        app_id = self._app_id()
        return installers.inno_version(app_id) if app_id else ""

    def is_marked(self) -> bool:
        """Whether the module ran the installer of the app installed now.

        Returns:
            True while the mark stands.
        """
        return self._package_mark().is_kept()

    def _uninstaller(self) -> str:
        """The installed app's uninstaller; empty off Windows or with no install."""
        if self._platform.os_name != "windows":
            return ""
        app_id = self._app_id()
        return installers.inno_uninstaller(app_id) if app_id else ""

    def _run_uninstaller(self) -> None:
        """Run the app's uninstaller and drop the mark."""
        installers.uninstall_inno(
            self._app_id(),
            log_path=joiner(self._platform.os_name)(
                self.module_dir, UNINSTALL_LOG_NAME
            ),
        )
        self._package_mark().forget()

    def _remove_module_dir(self) -> None:
        """Remove the module's directory, its uninstall log included.

        Inno Setup's uninstaller runs from a copy of itself, which may still
        hold the log open once the uninstaller returns; the removal is tried
        again until the directory is gone.
        """
        for turn in range(GROK_BUILD_DESKTOP_REMOVE_TRIES):
            remove_tree(self.module_dir)
            if not os.path.exists(self.module_dir):
                return
            if turn + 1 < GROK_BUILD_DESKTOP_REMOVE_TRIES:
                time.sleep(GROK_BUILD_DESKTOP_REMOVE_RETRY_S)
        self._log(f"{self.name}: {self.module_dir} stays, a file in it held")

    def _app_id(self) -> str:
        """The app's id on this machine's architecture; empty for another."""
        return GROK_BUILD_DESKTOP_APP_IDS.get(str(platform_tuple().get("arch", "")), "")

    def _package_mark(self) -> ModulePackageMark:
        """The mark that the module ran the installer of the app installed now."""
        return ModulePackageMark(
            module_dir=self.module_dir, join=joiner(self._platform.os_name)
        )
