"""A desktop program's shortcut on each system, and whether a machine has a desktop.

What is pinned: the Linux desktop file named after the module with its
``Exec`` quoted as the Desktop Entry specification says and its icon copied
beside the system's, an AppImage's icon read out of its image where the
recipe names none, both removed by name; the macOS link in the
Applications folder made and removed only where it points into the module,
a person's entry of that name left as it is; the Windows Start menu
shortcut written and removed through the PowerShell host only where its
target is in the module, a person's shortcut of that name left as it is;
and a desktop read from the session files on Linux, the shell program on
Windows, and always on macOS.
"""

import ntpath
import os
from pathlib import Path

import pytest

from neutrino_agent.modules.shared import desktop_entry
from tests.modules.shared.test_appimage_icon import elf_head


class FakePlatform:
    def __init__(self, os_name):
        self.os_name = os_name
        self.powershell_host = FakeHost()


class FakeHost:
    """The PowerShell host, with a shortcut file per path and its target."""

    def __init__(self):
        self.targets: dict = {}
        self.calls: list = []

    def call(self, op, args):
        self.calls.append((op, dict(args)))
        if op == "shortcut_read":
            return {"target": self.targets.get(args["path"], "")}
        if op == "shortcut_write":
            self.targets[args["path"]] = args["target"]
            with open(args["path"], "w", encoding="utf-8") as stream:
                stream.write("lnk")
            return {}
        raise AssertionError(op)


DESKTOP = {
    "name": "VS Code",
    "program": "desktop/bin/code",
    "icon": "desktop/code.png",
    "environment": {},
}


@pytest.fixture
def linux(tmp_path, monkeypatch):
    entries = tmp_path / "applications"
    icons = tmp_path / "pixmaps"
    monkeypatch.setattr(desktop_entry, "AGENT_DESKTOP_LINUX_ENTRY_DIR", str(entries))
    monkeypatch.setattr(desktop_entry, "AGENT_DESKTOP_LINUX_ICON_DIR", str(icons))
    module_dir = tmp_path / "state" / "vscode"
    (module_dir / "desktop").mkdir(parents=True)
    (module_dir / "desktop" / "code.png").write_bytes(b"\x89PNG")
    return entries, icons, str(module_dir)


def test_a_linux_shortcut_is_a_desktop_file_and_an_icon_named_after_the_module(
    linux,
):
    entries, icons, module_dir = linux

    made = desktop_entry.make_shortcut(
        FakePlatform("linux"), "vscode", module_dir, DESKTOP
    )

    assert made == str(entries / "neutrino-vscode.desktop")
    text = (entries / "neutrino-vscode.desktop").read_text()
    assert text.splitlines() == [
        "[Desktop Entry]",
        "Type=Application",
        "Name=VS Code",
        f"Exec={module_dir}/desktop/bin/code %F",
        f"Icon={icons}/neutrino-vscode.png",
        "Terminal=false",
        "Categories=Development;",
    ]
    assert (icons / "neutrino-vscode.png").read_bytes() == b"\x89PNG"
    assert oct(os.stat(entries / "neutrino-vscode.desktop").st_mode & 0o777) == "0o644"


def test_a_linux_shortcut_s_variables_and_spaces_are_quoted(linux):
    entries, _, module_dir = linux
    desktop = dict(
        DESKTOP,
        program="desktop/My App/run$1",
        icon="",
        environment={"APPIMAGE_EXTRACT_AND_RUN": "1"},
    )

    desktop_entry.make_shortcut(FakePlatform("linux"), "zcode", module_dir, desktop)

    line = [
        line
        for line in (entries / "neutrino-zcode.desktop").read_text().splitlines()
        if line.startswith("Exec=")
    ][0]
    assert line == (
        "Exec=env APPIMAGE_EXTRACT_AND_RUN=1 "
        f'"{module_dir}/desktop/My App/run\\\\$1" %F'
    )
    assert "Icon=" not in (entries / "neutrino-zcode.desktop").read_text()


def test_an_appimage_s_shortcut_takes_the_icon_its_image_carries(linux):
    entries, icons, module_dir = linux
    image = Path(__file__).parent / "appimage_images" / "nested_link_gzip.squashfs"
    program = Path(module_dir) / "OpenIDEA.AppImage"
    program.write_bytes(elf_head() + image.read_bytes())
    (icons).mkdir()
    (icons / "neutrino-openidea.svg").write_text("<svg/>")
    desktop = {
        "name": "OpenIDEA",
        "program": "OpenIDEA.AppImage",
        "environment": {"APPIMAGE_EXTRACT_AND_RUN": "1"},
    }

    desktop_entry.make_shortcut(FakePlatform("linux"), "openidea", module_dir, desktop)

    text = (entries / "neutrino-openidea.desktop").read_text()
    assert f"Icon={icons}/neutrino-openidea.png" in text.splitlines()
    assert (icons / "neutrino-openidea.png").read_bytes().startswith(b"\x89PNG")
    assert os.listdir(icons) == ["neutrino-openidea.png"]


def test_an_appimage_whose_image_gives_no_icon_gets_a_shortcut_with_none(linux):
    entries, icons, module_dir = linux
    image = Path(__file__).parent / "appimage_images" / "outside_link_gzip.squashfs"
    (Path(module_dir) / "ZCode.AppImage").write_bytes(elf_head() + image.read_bytes())
    desktop = {"name": "ZCode", "program": "ZCode.AppImage"}

    desktop_entry.make_shortcut(FakePlatform("linux"), "zcode", module_dir, desktop)

    assert "Icon=" not in (entries / "neutrino-zcode.desktop").read_text()


def test_a_linux_shortcut_and_its_icon_are_removed_by_the_module_s_name(linux):
    entries, icons, module_dir = linux
    platform = FakePlatform("linux")
    desktop_entry.make_shortcut(platform, "vscode", module_dir, DESKTOP)
    (entries / "other.desktop").write_text("[Desktop Entry]\n")

    desktop_entry.remove_shortcut(platform, "vscode", module_dir, DESKTOP)
    desktop_entry.remove_shortcut(platform, "vscode", module_dir, DESKTOP)

    assert sorted(os.listdir(entries)) == ["other.desktop"]
    assert os.listdir(icons) == []


@pytest.fixture
def darwin(tmp_path, monkeypatch):
    applications = tmp_path / "Applications"
    applications.mkdir()
    monkeypatch.setattr(
        desktop_entry, "AGENT_DESKTOP_DARWIN_APPLICATIONS_DIR", str(applications)
    )
    module_dir = tmp_path / "state" / "vscode"
    (module_dir / "desktop" / "Visual Studio Code.app").mkdir(parents=True)
    return applications, str(module_dir)


MAC_DESKTOP = dict(DESKTOP, program="desktop/Visual Studio Code.app", icon="")


def test_a_macos_shortcut_links_the_bundle_into_applications_and_goes_again(darwin):
    applications, module_dir = darwin
    platform = FakePlatform("darwin")

    made = desktop_entry.make_shortcut(platform, "vscode", module_dir, MAC_DESKTOP)
    again = desktop_entry.make_shortcut(platform, "vscode", module_dir, MAC_DESKTOP)

    link = applications / "VS Code.app"
    assert made == again == str(link)
    assert os.readlink(link) == os.path.join(
        module_dir, "desktop", "Visual Studio Code.app"
    )
    desktop_entry.remove_shortcut(platform, "vscode", module_dir, MAC_DESKTOP)
    assert not os.path.lexists(link)


def test_a_persons_application_of_the_same_name_stays(darwin):
    applications, module_dir = darwin
    (applications / "VS Code.app").mkdir()
    platform = FakePlatform("darwin")

    made = desktop_entry.make_shortcut(platform, "vscode", module_dir, MAC_DESKTOP)
    desktop_entry.remove_shortcut(platform, "vscode", module_dir, MAC_DESKTOP)

    assert made == ""
    assert (applications / "VS Code.app").is_dir()


@pytest.fixture
def windows(tmp_path, monkeypatch):
    monkeypatch.setenv("ProgramData", str(tmp_path))
    menu = os.path.join(str(tmp_path), "Microsoft", "Windows", "Start Menu", "Programs")
    os.makedirs(menu)
    monkeypatch.setattr(desktop_entry.ntpath, "join", os.path.join)
    monkeypatch.setattr(desktop_entry.ntpath, "dirname", os.path.dirname)
    return menu, os.path.join(str(tmp_path), "Neutrino", "agent", "state", "vscode")


WIN_DESKTOP = dict(DESKTOP, program="desktop/Code.exe", icon="")


def test_a_windows_shortcut_goes_in_the_start_menu_every_account_sees(windows):
    menu, module_dir = windows
    platform = FakePlatform("windows")

    made = desktop_entry.make_shortcut(platform, "vscode", module_dir, WIN_DESKTOP)

    path = os.path.join(menu, "VS Code.lnk")
    assert made == path
    assert platform.powershell_host.calls == [
        (
            "shortcut_write",
            {
                "path": path,
                "target": os.path.join(module_dir, "desktop", "Code.exe"),
                "directory": os.path.join(module_dir, "desktop"),
            },
        )
    ]
    desktop_entry.remove_shortcut(platform, "vscode", module_dir, WIN_DESKTOP)
    assert not os.path.exists(path)


def test_a_persons_start_menu_shortcut_of_the_same_name_stays(windows):
    menu, module_dir = windows
    platform = FakePlatform("windows")
    path = os.path.join(menu, "VS Code.lnk")
    with open(path, "w", encoding="utf-8") as stream:
        stream.write("lnk")
    platform.powershell_host.targets[path] = (
        "C:\\Program Files\\Microsoft VS Code\\Code.exe"
    )

    made = desktop_entry.make_shortcut(platform, "vscode", module_dir, WIN_DESKTOP)
    desktop_entry.remove_shortcut(platform, "vscode", module_dir, WIN_DESKTOP)

    assert made == ""
    assert os.path.exists(path)
    assert [op for op, _ in platform.powershell_host.calls] == [
        "shortcut_read",
        "shortcut_read",
    ]


def test_the_windows_path_check_reads_no_case():
    assert desktop_entry._is_under(
        "C:\\PROGRAMDATA\\Neutrino\\agent\\state\\vscode\\desktop\\Code.exe",
        "C:\\ProgramData\\Neutrino\\agent\\state\\vscode",
        is_windows=True,
    )
    assert not desktop_entry._is_under(
        "C:\\ProgramData\\Neutrino\\agent\\state\\vscode2\\Code.exe",
        "C:\\ProgramData\\Neutrino\\agent\\state\\vscode",
        is_windows=True,
    )


def test_a_shortcut_with_no_program_is_refused(linux):
    _, _, module_dir = linux

    with pytest.raises(ValueError):
        desktop_entry.make_shortcut(
            FakePlatform("linux"), "vscode", module_dir, dict(DESKTOP, program="")
        )


def test_a_linux_machine_has_a_desktop_while_a_session_is_installed(
    tmp_path, monkeypatch
):
    sessions = tmp_path / "xsessions"
    monkeypatch.setattr(
        desktop_entry,
        "AGENT_DESKTOP_LINUX_SESSION_DIRS",
        (str(sessions), str(tmp_path / "wayland-sessions")),
    )

    assert not desktop_entry.has_desktop("linux")
    sessions.mkdir()
    (sessions / "gnome.desktop").write_text("[Desktop Entry]\n")
    assert desktop_entry.has_desktop("linux")


def test_a_windows_machine_has_a_desktop_while_its_shell_is_there(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("SystemRoot", str(tmp_path))
    monkeypatch.setattr(desktop_entry.ntpath, "join", os.path.join)

    assert not desktop_entry.has_desktop("windows")
    (tmp_path / "explorer.exe").write_bytes(b"MZ")
    assert desktop_entry.has_desktop("windows")


def test_macos_always_has_a_desktop_and_another_system_none():
    assert desktop_entry.has_desktop("darwin")
    assert not desktop_entry.has_desktop("freebsd")


def test_the_windows_start_menu_is_under_program_data(monkeypatch):
    monkeypatch.setenv("ProgramData", "D:\\Data")

    assert desktop_entry.windows_entry_path("VSCodium") == ntpath.join(
        "D:\\Data", "Microsoft", "Windows", "Start Menu", "Programs", "VSCodium.lnk"
    )
