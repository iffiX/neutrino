"""The Grok Build desktop app's runner: its installer on Windows and a person's own copy.

What these pin: the installer runs with ``/MERGETASKS=!runcode`` where no
Grok Build is installed for the whole machine, the mark written before it
and kept once the install stands; a Grok Build already installed is the
person's, no installer runs over it, its uninstall keeps it and the module
reads it as kept software; an uninstall runs the uninstaller of a marked
install alone; the version on Windows is the one the install recorded; the
app's id is the one of the machine's architecture; a person's install for
the whole machine is the row's conflict, with the version its install
recorded, and its removal runs its own uninstaller.
"""

import ntpath
import os

import pytest

from neutrino_agent.exceptions import InstallError
from neutrino_agent.modules.grok_build_desktop import runner as runner_module
from neutrino_agent.modules.grok_build_desktop.constants import (
    GROK_BUILD_DESKTOP_APP_IDS,
    GROK_BUILD_DESKTOP_APPIMAGE,
)
from neutrino_agent.modules.grok_build_desktop.runner import (
    GrokBuildDesktopModuleRunner,
)
from neutrino_agent.modules.shared import installers
from neutrino_agent.platforms.base import AgentPlatform

APP_ID = GROK_BUILD_DESKTOP_APP_IDS["amd64"]
UNINSTALLER = "C:\\Program Files\\cursor\\unins000.exe"
# The uninstall key a Windows machine holds once the amd64 installer ran.
REAL_KEY = (
    "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\"
    "{D7D7D7D7-7D7D-7D7D-7D7D-7D7D7D7D7D7D}}_is1"
)
INNO = {
    "name": "app",
    "kind": "inno",
    "directory": "installer",
    "digest": "none:" + "c" * 64,
}


class StatePlatform(AgentPlatform):
    def __init__(self, root, os_name="windows"):
        self.root = str(root)
        self.os_name = os_name
        self.opened: list = []

    def agent_var_dir(self):
        return self.root

    def open_to_accounts(self, directory):
        self.opened.append(directory)


class FakeInno:
    """The registry and the installer: an install for the whole machine or none."""

    def __init__(self, *, is_installed=False):
        self.is_installed = is_installed
        self.installed: list = []
        self.uninstalled: list = []

    def uninstaller(self, app_id, **kwargs):
        return UNINSTALLER if self.is_installed and app_id == APP_ID else ""

    def install(self, path, **kwargs):
        self.installed.append((path, kwargs["arguments"]))
        self.is_installed = True

    def uninstall(self, app_id, **kwargs):
        self.uninstalled.append(app_id)
        self.is_installed = False
        return True

    def version(self, app_id, **kwargs):
        return "3.36.9" if self.is_installed else ""


@pytest.fixture
def inno(monkeypatch):
    held = FakeInno()
    monkeypatch.setattr(installers, "inno_uninstaller", held.uninstaller)
    monkeypatch.setattr(installers, "install_inno", held.install)
    monkeypatch.setattr(installers, "uninstall_inno", held.uninstall)
    monkeypatch.setattr(installers, "inno_version", held.version)
    monkeypatch.setattr(runner_module, "platform_tuple", lambda: {"arch": "amd64"})
    return held


def received(tmp_path) -> str:
    path = tmp_path / "received.exe"
    path.write_bytes(b"MZP")
    return str(path)


def test_the_installer_runs_with_no_start_where_none_is_installed(tmp_path, inno):
    runner = GrokBuildDesktopModuleRunner(platform=StatePlatform(tmp_path))

    runner.install_artifact({}, dict(INNO), received(tmp_path))

    kept = ntpath.join(str(tmp_path), "grok_build_desktop", "installer", "app.exe")
    assert inno.installed == [(kept, ("/MERGETASKS=!runcode",))]
    assert runner.is_marked() is True
    assert runner.is_software_kept() is False
    assert runner.details({}) == {"version": "3.36.9", "has_module_copy": True}
    assert runner.conflict() == {}


def test_a_person_s_install_is_neither_installed_over_nor_removed(tmp_path, inno):
    inno.is_installed = True
    runner = GrokBuildDesktopModuleRunner(platform=StatePlatform(tmp_path))

    runner.install_artifact({}, dict(INNO), received(tmp_path))
    runner.uninstall_package({}, dict(INNO))
    runner.uninstall({})

    assert inno.installed == []
    assert inno.uninstalled == []
    assert runner.is_marked() is False
    assert runner.is_software_kept() is True
    assert runner.details({}) == {"version": "3.36.9", "has_module_copy": True}
    assert runner.conflict() == {
        "name": "Grok Build",
        "version": "3.36.9",
        "source": "app",
    }

    runner.remove_conflict()

    assert len(inno.uninstalled) == 1


def test_an_uninstall_runs_the_uninstaller_of_the_module_s_install(tmp_path, inno):
    runner = GrokBuildDesktopModuleRunner(platform=StatePlatform(tmp_path))
    runner.install_artifact({}, dict(INNO), received(tmp_path))

    runner.uninstall({})

    assert inno.uninstalled == [APP_ID]
    assert not os.path.exists(ntpath.join(str(tmp_path), "grok_build_desktop"))
    assert runner.is_software_kept() is False


def test_a_failed_install_leaves_no_mark(tmp_path, inno, monkeypatch):
    def failing(path, **kwargs):
        raise InstallError("Setup failed", exit_code=5)

    monkeypatch.setattr(installers, "install_inno", failing)
    runner = GrokBuildDesktopModuleRunner(platform=StatePlatform(tmp_path))

    with pytest.raises(InstallError):
        runner.install_artifact({}, dict(INNO), received(tmp_path))

    assert runner.is_marked() is False


def test_off_windows_the_app_is_an_appimage_and_no_install_is_the_person_s(
    tmp_path, inno
):
    runner = GrokBuildDesktopModuleRunner(
        platform=StatePlatform(tmp_path, os_name="linux")
    )

    assert runner.binary_path({}, {}) == os.path.join(
        str(tmp_path), "grok_build_desktop", GROK_BUILD_DESKTOP_APPIMAGE
    )
    assert runner.is_software_kept() is False
    assert runner.details({"params": {"version": "3.36.4"}}) == {
        "version": "3.36.4",
        "has_module_copy": True,
    }
    assert runner.installer_arguments({}, dict(INNO)) == ("/MERGETASKS=!runcode",)


def test_with_nothing_installed_the_details_name_no_mark(tmp_path, inno):
    runner = GrokBuildDesktopModuleRunner(platform=StatePlatform(tmp_path))

    assert runner.details({}) == {}


def test_the_app_id_names_the_uninstall_key_the_installer_writes():
    """Inno Setup makes ``{{`` one brace and keeps ``}}``."""
    read = {(REAL_KEY, "UninstallString"): f'"{UNINSTALLER}"'}

    found = installers.inno_uninstaller(
        APP_ID, read_value=lambda key, name: read.get((key, name), "")
    )

    assert installers.INNO_UNINSTALL_KEY.format(app_id=APP_ID) == REAL_KEY
    assert found == UNINSTALLER


def test_an_uninstall_removes_the_log_the_uninstaller_still_held(
    tmp_path, inno, monkeypatch
):
    """Inno Setup's uninstaller runs from a copy of itself that may still
    hold ``uninstall.log`` when the first removal runs."""
    runner = GrokBuildDesktopModuleRunner(platform=StatePlatform(tmp_path))
    runner.install_artifact({}, dict(INNO), received(tmp_path))
    module_dir = ntpath.join(str(tmp_path), "grok_build_desktop")
    log = ntpath.join(module_dir, "uninstall.log")
    real_remove = runner_module.remove_tree
    turns: list = []

    def held_once(path):
        turns.append(path)
        if len(turns) == 1:
            with open(log, "w", encoding="utf-8") as stream:
                stream.write("still written")
            return
        real_remove(path)

    monkeypatch.setattr(runner_module, "remove_tree", held_once)
    monkeypatch.setattr(runner_module.time, "sleep", lambda seconds: None)

    runner.uninstall({})

    assert len(turns) == 2
    assert not os.path.exists(module_dir)
