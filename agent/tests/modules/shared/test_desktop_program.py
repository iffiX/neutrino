"""A desktop program's runner: where its AppImage goes, its version, its uninstall.

What these pin: an AppImage kept as the publisher's bytes at the runner's
name in the module's directory, made executable and opened to every
account; the version a macOS bundle's ``Info.plist`` names, and the
recipe's on Linux and Windows, beside ``has_module_copy`` so the page shows
the version block as a command line program's; no Start or Stop, and a
program there reads running as a command line program does; an uninstall
that removes the module's directory and nothing beside it.
"""

import os
import plistlib
import stat

from neutrino_agent.modules.shared.desktop_program import (
    DesktopProgramModuleRunner,
    bundle_version,
)
from neutrino_agent.platforms.base import AgentPlatform


class StatePlatform(AgentPlatform):
    """A platform whose state root is a temporary directory."""

    def __init__(self, root, os_name="linux"):
        self.root = str(root)
        self.os_name = os_name
        self.opened: list = []

    def agent_var_dir(self):
        return self.root

    def open_to_accounts(self, directory):
        self.opened.append(directory)


class DemoDesktopRunner(DesktopProgramModuleRunner):
    runner = "demo_desktop"
    name = "demo_desktop"
    appimage_name = "Demo.AppImage"


def recipe(version="1.2.0", program="app/Demo.app") -> dict:
    return {
        "runner": "demo_desktop",
        "method": "hub",
        "params": {"version": version, "artifacts": []},
        "desktops": {"desktop": {"name": "Demo", "program": program}},
    }


def received(tmp_path, data: bytes) -> str:
    path = tmp_path / "received"
    path.write_bytes(data)
    return str(path)


def test_an_appimage_is_kept_executable_and_opened_to_every_account(tmp_path):
    platform = StatePlatform(tmp_path / "state")
    runner = DemoDesktopRunner(platform=platform)

    runner.install_artifact(
        recipe(),
        {"name": "app", "kind": "appimage", "digest": "sha512-x"},
        received(tmp_path, b"\x7fELF\x02\x01\x01\x00AI\x02"),
    )

    program = tmp_path / "state" / "demo_desktop" / "Demo.AppImage"
    assert program.read_bytes().startswith(b"\x7fELF")
    assert stat.S_IMODE(program.stat().st_mode) == 0o755
    assert platform.opened == [str(tmp_path / "state" / "demo_desktop")]
    assert runner.is_service is False


def test_the_version_is_the_recipe_s_where_the_copy_is_sealed(tmp_path):
    runner = DemoDesktopRunner(platform=StatePlatform(tmp_path))

    assert runner.details(recipe("4.2.1")) == {
        "version": "4.2.1",
        "has_module_copy": True,
    }
    assert runner.details({}) == {}


def test_a_macos_bundle_names_its_own_version(tmp_path):
    runner = DemoDesktopRunner(platform=StatePlatform(tmp_path, os_name="darwin"))
    contents = tmp_path / "demo_desktop" / "app" / "Demo.app" / "Contents"
    contents.mkdir(parents=True)
    with open(contents / "Info.plist", "wb") as stream:
        plistlib.dump({"CFBundleShortVersionString": "3.36.5"}, stream)

    assert runner.details(recipe("3.36.4")) == {
        "version": "3.36.5",
        "has_module_copy": True,
    }
    assert runner.details(recipe(program="app/Gone.app")) == {}
    assert bundle_version(str(tmp_path / "nothing.plist")) == ""


def test_an_uninstall_removes_the_module_s_directory_alone(tmp_path):
    runner = DemoDesktopRunner(platform=StatePlatform(tmp_path))
    module = tmp_path / "demo_desktop"
    module.mkdir()
    (module / "Demo.AppImage").write_bytes(b"x")
    os.chmod(module / "Demo.AppImage", 0o555)
    (tmp_path / "other").mkdir()

    runner.uninstall(recipe())

    assert sorted(os.listdir(tmp_path)) == ["other"]


def test_a_desktop_program_reads_running_as_a_command_line_program_does(tmp_path):
    """No red dot: nothing of it runs until a person opens it."""
    runner = DemoDesktopRunner(platform=StatePlatform(tmp_path))

    assert runner.is_active() is True
    assert runner.details(recipe("4.2.1"))["has_module_copy"] is True
