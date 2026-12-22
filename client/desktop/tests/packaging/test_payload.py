"""What every client package carries, staged into a temporary tree.

The parts that reach the network are not exercised here; what is, is the
shape they produce — where the client package lands, what is stamped into
it, what the page and icon are copied to, what is taken out of a carried
interpreter, which machines the packages are published for, and which
licences the package owes.
"""

import hashlib
import io
import os
import pathlib
import subprocess
import sys
import urllib.error
import zipfile

import pytest

from neutrino_client.constants import CLIENT_TRAY_FACES
from shared import icons, nuitka_build
import netbird_payload
import payload

from tests.conftest import own_sleep

# A readelf whose answer for a file is the version its own name spells, so a
# tree can be staged with the versions the walk is meant to read.
# One ldd line per library the compiled bindings link, as ldd prints them.
LDD_ON_THE_BINDINGS = (
    "\tlibglib-2.0.so.0 => /carried/libglib-2.0.so.0 (0x00007f00)\n"
    "\tlibgirepository-1.0.so.1 => /carried/libgirepository-1.0.so.1 (0x00007f01)\n"
)

FAKE_READELF = """#!{python}
import sys
from pathlib import Path

version = Path(sys.argv[-1]).stem.replace("_", ".")
print(f"  0x0020:   Name: GLIBC_{{version}}  Flags: none  Version: 3")
"""


def test_the_machines_the_packages_are_published_for():
    """One machine, spelled several ways, and nothing else."""
    assert payload.machine_name("amd64") == "x86_64"
    assert payload.machine_name("x64") == "x86_64"
    assert payload.machine_name("arm64") == "aarch64"
    assert payload.machine_name("aarch64") == "aarch64"


@pytest.mark.parametrize("machine", ["armhf", "armv7l", "i386", "riscv64"])
def test_a_machine_with_no_interpreter_is_refused_by_name(machine):
    with pytest.raises(SystemExit) as refused:
        payload.machine_name(machine)

    assert machine in str(refused.value)


def test_the_version_is_the_one_the_pyproject_declares():
    declared = [
        line
        for line in (payload.CLIENT_ROOT / "pyproject.toml")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.startswith("version = ")
    ]

    assert payload.version() == declared[0].split('"')[1]


def test_the_client_tree_is_staged_with_its_version_stamped_in(tmp_path):
    """No format installs a .dist-info, so the version is stamped in."""
    staged = payload.stage_client_tree(tmp_path / "site-packages", "9.9.9")

    assert (staged / "cli" / "entry.py").is_file()
    assert (staged / "core" / "transport.py").is_file()
    assert 'CLIENT_VERSION = "9.9.9"' in (staged / "_version.py").read_text()


@pytest.mark.parametrize("edition", ["intl", "cn"])
def test_a_tag_s_build_stamps_every_release_site_and_no_edition(
    tmp_path, monkeypatch, edition
):
    from shared.constants import (
        PACKAGING_RELEASE_SITES,
        PACKAGING_RELEASE_SITES_ENV,
    )

    monkeypatch.setenv("NEUTRINO_EDITION", edition)
    monkeypatch.setenv(PACKAGING_RELEASE_SITES_ENV, "1")
    namespace = {}

    staged = payload.stage_client_tree(tmp_path / "site-packages", "9.9.9")

    exec((staged / "_version.py").read_text(), namespace)  # noqa: S102
    assert "EDITION" not in namespace
    assert namespace["CLIENT_RELEASE_SITES"] == (
        PACKAGING_RELEASE_SITES["intl"] + PACKAGING_RELEASE_SITES["cn"]
    )


def test_any_other_build_stamps_no_release_site(tmp_path, monkeypatch):
    from shared.constants import PACKAGING_RELEASE_SITES_ENV

    monkeypatch.setenv(PACKAGING_RELEASE_SITES_ENV, "")
    namespace = {}

    staged = payload.stage_client_tree(tmp_path / "site-packages", "9.9.9")

    exec((staged / "_version.py").read_text(), namespace)  # noqa: S102
    assert namespace["CLIENT_RELEASE_SITES"] == ()


def test_the_versions_of_what_the_package_carries_are_stamped_beside_it(tmp_path):
    import bundled
    from shared import constants, rustdesk_assets

    staged = payload.stage_client_tree(tmp_path / "site-packages", "9.9.9")

    stamped = {}
    exec((staged / "_version.py").read_text(), stamped)
    assert stamped["CLIENT_CARRIED_VERSIONS"] == {
        **netbird_payload.CARRIED_VERSIONS,
        "tailscale": "1.104.5",
        "easytier": bundled.EASYTIER_VERSION,
        "rustdesk": rustdesk_assets.RUSTDESK_VERSION,
        "cc-switch": constants.PACKAGING_CC_SWITCH_UPSTREAM_VERSION,
        "neutrino_transport": "9.9.9",
    }
    assert "tun2socks" not in stamped["CLIENT_CARRIED_VERSIONS"]


def test_the_windows_tree_also_stamps_the_tun2socks_it_carries(tmp_path):
    import bundled

    staged = payload.stage_client_tree(
        tmp_path / "site-packages", "9.9.9", is_windows=True
    )

    stamped = {}
    exec((staged / "_version.py").read_text(), stamped)
    assert stamped["CLIENT_CARRIED_VERSIONS"]["tun2socks"] == (
        bundled.hub_assets.pinned_version("tun2socks")
    )


def test_the_staged_tree_carries_the_page_and_the_window_icon(tmp_path):
    staged = payload.stage_client_tree(tmp_path / "site-packages", "9.9.9")

    gui = staged / "data" / "gui"
    assert (gui / "index.html").is_file()
    assert (gui / "app.js").is_file()
    assert (gui / "style.css").is_file()
    assert (gui / "neutrino_client.png").is_file()


def test_the_staged_tree_carries_each_tray_face(tmp_path):
    staged = payload.stage_client_tree(tmp_path / "site-packages", "9.9.9")

    gui = staged / "data" / "gui"
    for face in CLIENT_TRAY_FACES:
        assert (gui / f"tray_{face}.png").read_bytes() == icons.png(64, face=face)
        members = (gui / f"tray_{face}.ico").read_bytes()
        assert icons.png(16, face=face) in members


def test_the_staged_tree_carries_both_word_catalogs(tmp_path):
    """Package data, or the window opens with nothing to say."""
    staged = payload.stage_client_tree(tmp_path / "site-packages", "9.9.9")

    locales = staged / "data" / "gui" / "locales"
    assert sorted(path.name for path in locales.glob("*.json")) == [
        "en.json",
        "zh-CN.json",
    ]
    assert '"ui.tray.open"' in (locales / "en.json").read_text(encoding="utf-8")


def test_the_staged_tree_carries_the_vendored_terminal(tmp_path):
    """The page inlines xterm.js from here, or the Terminals page cannot draw,
    and reads the terminal's font from here byte for byte."""
    staged = payload.stage_client_tree(tmp_path / "site-packages", "9.9.9")

    vendor = staged / "data" / "gui" / "vendor"
    assert sorted(path.name for path in vendor.iterdir()) == [
        "MesloLGSNF-Bold.ttf",
        "MesloLGSNF-Regular.ttf",
        "addon-fit.js",
        "xterm.css",
        "xterm.js",
    ]


def test_the_staged_tree_carries_an_icon_windows_can_load(tmp_path):
    """A .png is not an icon to Win32; without the .ico the tray goes grey."""
    staged = payload.stage_client_tree(tmp_path, "9.9.9")

    icon = staged / "data" / "gui" / "neutrino_client.ico"
    assert icon.is_file()
    assert icon.read_bytes()[:4] == b"\x00\x00\x01\x00"


def test_the_staged_tree_carries_the_desktop_entries_and_the_policy(tmp_path):
    staged = payload.stage_client_tree(tmp_path / "site-packages", "9.9.9")

    desktop = staged / "data" / "desktop"
    assert (desktop / "neutrino_client.desktop").is_file()
    assert not (desktop / "neutrino_client_autostart.desktop").exists()
    assert (staged / "data" / "polkit" / "com.neutrino.client.mount.policy").is_file()


def test_the_staged_tree_takes_the_builds_own_umask_off(tmp_path):
    staged = payload.stage_client_tree(tmp_path / "site-packages", "9.9.9")

    assert (staged / "cli" / "entry.py").stat().st_mode & 0o777 == 0o644
    assert (staged / "cli").stat().st_mode & 0o777 == 0o755


def test_no_bytecode_of_the_build_machines_own_is_carried(tmp_path):
    staged = payload.stage_client_tree(tmp_path / "site-packages", "9.9.9")

    assert list(staged.rglob("__pycache__")) == []
    assert list(staged.rglob("*.pyc")) == []


def test_the_compile_is_two_standalone_programs_against_the_pinned_interpreter(
    tmp_path, monkeypatch
):
    """The client with the window's bindings inside it, and the helper on
    its own; both from the staged tree, both against the build's Python."""
    commands = []
    python = tmp_path / "build" / "python" / "bin" / "python3"

    def stage_interpreter(staged_python, architecture):
        (staged_python / "bin").mkdir(parents=True)
        (staged_python / "bin" / "python3").write_text("")

    def run(command, *, cwd=None):
        commands.append(("pip", command))

    carried = tmp_path / "carried"
    carried.mkdir()
    (carried / "libgirepository-1.0.so.1").write_text("the library")

    def fake_run(command, capture_output=False, text=False, env=None):
        if command[0] == "ldd":
            listed = LDD_ON_THE_BINDINGS.replace("/carried", str(carried))
            return subprocess.CompletedProcess(command, 0, listed, "")
        commands.append(("nuitka", command, env))
        build = pathlib.Path(command[-2].split("=", 1)[1])
        name = command[-3].split("=", 1)[1]
        dist = build / (pathlib.Path(command[-1]).stem + ".dist")
        dist.mkdir(parents=True, exist_ok=True)
        (dist / name).write_text("")
        (dist / "gi").mkdir(exist_ok=True)
        (dist / "gi" / "_gi.so").write_text("")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(payload, "stage_linux_interpreter", stage_interpreter)
    monkeypatch.setattr(payload, "stage_linux_gui_bindings", lambda staged: None)
    monkeypatch.setattr(payload, "run", run)
    monkeypatch.setattr(nuitka_build.subprocess, "run", fake_run)

    compiled = payload.compile_linux(tmp_path / "build", "amd64", "9.9.9")

    assert commands[0] == (
        "pip",
        [
            str(python),
            "-m",
            "pip",
            "install",
            "--quiet",
            "--only-binary=:all:",
            "--no-binary=nuitka",
            "nuitka==4.2.1",
        ],
    )
    assert len(commands) == 3
    client, helper = commands[1], commands[2]
    assert client[1][:4] == [str(python), "-m", "nuitka", "--standalone"]
    assert "--include-package=neutrino_client" in client[1]
    assert "--include-module=gi" in client[1]
    assert client[1][-1].endswith("neutrino_client/cli/entry.py")
    assert client[2]["PYTHONPATH"] == str(tmp_path / "build" / "tree")
    assert "--include-package=neutrino_client" not in helper[1]
    assert helper[1][-1].endswith("neutrino_client/cli/mount_helper.py")
    assert set(compiled) == {"client", "helper", "package"}
    assert (compiled["client"] / "nclient").is_file()
    assert (compiled["client"] / "libgirepository-1.0.so.1").is_file()
    assert (compiled["helper"] / "mount_helper").is_file()
    assert (compiled["package"] / "data" / "gui" / "index.html").is_file()


def test_a_compile_that_writes_no_binary_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(
        nuitka_build.subprocess,
        "run",
        lambda command, capture_output, text, env: subprocess.CompletedProcess(
            command, 0, "", ""
        ),
    )
    entry = tmp_path / "tree" / "neutrino_client" / "cli" / "entry.py"
    entry.parent.mkdir(parents=True)
    entry.write_text("")

    with pytest.raises(SystemExit) as refused:
        nuitka_build.compile_standalone(
            tmp_path / "python3",
            entry,
            tmp_path / "out",
            "nclient",
            source_root=tmp_path / "tree",
            is_output_captured=True,
        )

    assert "nclient" in str(refused.value)


def test_the_compiled_programs_land_where_the_package_installs_them(tmp_path):
    """The client under the prefix with its data beside where a compiled
    module's __file__ points, a link on the path, and the helper's whole
    directory at the path polkit pins."""
    client = tmp_path / "client.dist"
    (client / "gi").mkdir(parents=True)
    (client / "nclient").write_text("")
    helper = tmp_path / "helper.dist"
    helper.mkdir()
    (helper / "mount_helper").write_text("")
    (helper / "libpython3.13.so.1.0").write_text("")
    package = payload.stage_client_tree(tmp_path / "tree", "9.9.9")
    tree = tmp_path / "pkg"

    payload.lay_out_compiled(
        tree,
        {"client": client, "helper": helper, "package": package},
        pathlib.Path("/opt/neutrino/client/libexec/mount_helper"),
    )

    prefix = tree / "opt" / "neutrino" / "client"
    assert (prefix / "nclient").is_file()
    assert (prefix / "gi").is_dir()
    assert (prefix / "neutrino_client" / "data" / "gui" / "index.html").is_file()
    assert (tree / "opt/neutrino/client/libexec/mount_helper").is_file()
    assert (prefix / "libexec" / "libpython3.13.so.1.0").is_file()
    launcher = tree / "usr/bin/nclient"
    assert launcher.is_symlink()
    assert pathlib.Path(launcher.readlink()) == pathlib.Path(
        "/opt/neutrino/client/nclient"
    )


def test_the_introspection_library_travels_beside_the_bindings(tmp_path, monkeypatch):
    """RHEL 9 carries a girepository older than the bindings compile
    against, so the container's own copy goes into the package."""
    carried = tmp_path / "carried"
    carried.mkdir()
    (carried / "libgirepository-1.0.so.1").write_text("the library")
    dist = tmp_path / "entry.dist"
    (dist / "gi").mkdir(parents=True)
    (dist / "gi" / "_gi.so").write_text("")
    listed = LDD_ON_THE_BINDINGS.replace("/carried", str(carried))
    monkeypatch.setattr(
        payload.subprocess,
        "run",
        lambda command, capture_output, text: subprocess.CompletedProcess(
            command, 0, listed, ""
        ),
    )

    payload.stage_linux_introspection_library(dist)

    landed = dist / "libgirepository-1.0.so.1"
    assert landed.read_text() == "the library"
    assert landed.stat().st_mode & 0o777 == 0o755


def test_bindings_linking_no_introspection_library_stop_the_build(
    tmp_path, monkeypatch
):
    dist = tmp_path / "entry.dist"
    (dist / "gi").mkdir(parents=True)
    (dist / "gi" / "_gi.so").write_text("")
    monkeypatch.setattr(
        payload.subprocess,
        "run",
        lambda command, capture_output, text: subprocess.CompletedProcess(
            command, 0, "\tlibglib-2.0.so.0 => /lib/libglib-2.0.so.0 (0x1)\n", ""
        ),
    )

    with pytest.raises(SystemExit) as refused:
        payload.stage_linux_introspection_library(dist)

    assert "libgirepository-1.0.so.1" in str(refused.value)


def test_the_licences_the_package_owes_are_staged(tmp_path):
    payload.stage_licenses(tmp_path)

    carried = tmp_path / "usr/share/doc/neutrino-client/licenses"
    assert sorted(path.name for path in carried.iterdir()) == sorted(
        list(netbird_payload.CARRIED_LICENSES)
        + [
            "cc_switch.txt",
            "easytier.txt",
            "go_notices.txt",
            "gobject_introspection.txt",
            "meslolgs_nf.txt",
            "rustdesk.txt",
            "tailscale.txt",
            "xterm.txt",
        ]
    )
    assert "MIT License" in (carried / "cc_switch.txt").read_text()
    assert "AFFERO" in (carried / "rustdesk.txt").read_text()
    assert "LESSER" in (carried / "gobject_introspection.txt").read_text()


def test_a_licence_the_checkout_does_not_have_is_refused_by_name(tmp_path, monkeypatch):
    monkeypatch.setattr(payload, "LINUX_CARRIED_LICENSES", ("nothing.txt",))

    with pytest.raises(SystemExit) as refused:
        payload.stage_licenses(tmp_path)

    assert "nothing.txt" in str(refused.value)


def test_a_wheels_console_scripts_are_not_carried(tmp_path, monkeypatch):
    """pip writes launcher stubs beside the packages; none ship."""
    wheel = io.BytesIO()
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("demo/__init__.py", "")
        archive.writestr(
            "demo-1.0.dist-info/METADATA",
            "Metadata-Version: 2.1\nName: demo\nVersion: 1.0\n",
        )
        archive.writestr(
            "demo-1.0.dist-info/WHEEL",
            "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\n"
            "Tag: py3-none-any\n",
        )
        archive.writestr(
            "demo-1.0.dist-info/entry_points.txt",
            "[console_scripts]\ndemo = demo:main\n",
        )
        archive.writestr("demo-1.0.dist-info/RECORD", "")
    monkeypatch.setattr(payload, "fetch", lambda url, digest, what: wheel.getvalue())
    target = tmp_path / "lib"

    payload.stage_wheels(
        pathlib.Path(sys.executable),
        target,
        (("demo", "1.0", "https://example.invalid/demo-1.0-py3-none-any.whl", "0"),),
    )

    assert (target / "demo" / "__init__.py").is_file()
    assert not (target / "bin").exists()
    assert not (target / "Scripts").exists()


def _elf_tree(root, versions):
    """A package tree of ELF files, each named for the glibc it needs.

    Args:
        root: The staging directory.
        versions: The glibc versions to stage, as strings.

    Returns:
        The staging directory.
    """
    prefix = root / "opt/neutrino/client"
    prefix.mkdir(parents=True)
    for version in versions:
        name = version.replace(".", "_")
        (prefix / f"{name}.so").write_bytes(b"\x7fELF\x02\x01\x01")
    (prefix / "9_9.txt").write_text("not an ELF\n")
    return root


def _readelf_on_the_path(root, monkeypatch):
    """Put the readelf that answers from a file's name first on the path.

    Args:
        root: The directory to write it into.
        monkeypatch: The fixture that sets the path.
    """
    tools = root / "tools"
    tools.mkdir()
    tool = tools / "readelf"
    tool.write_text(FAKE_READELF.format(python=sys.executable))
    tool.chmod(0o755)
    monkeypatch.setenv("PATH", str(tools), prepend=os.pathsep)


def test_a_binary_needing_a_newer_glibc_than_the_floor_stops_the_build(
    tmp_path, monkeypatch
):
    """The refusal names the file and the version it needs, and nothing else."""
    _readelf_on_the_path(tmp_path, monkeypatch)
    tree = _elf_tree(tmp_path / "tree", ("2.17", "2.34", "2.38"))

    with pytest.raises(SystemExit) as refused:
        payload.require_glibc_floor(tree)

    assert "opt/neutrino/client/2_38.so" in str(refused.value)
    assert "GLIBC_2.38" in str(refused.value)
    assert "2_34.so" not in str(refused.value)


def test_a_tree_at_the_floor_is_a_package_the_build_lets_through(tmp_path, monkeypatch):
    """Nothing above the floor is nothing to refuse, and no file that is not
    an ELF is read for a version at all."""
    _readelf_on_the_path(tmp_path, monkeypatch)
    tree = _elf_tree(tmp_path / "tree", ("2.2.5", "2.17", "2.34"))

    payload.require_glibc_floor(tree)


def test_fetch_downloads_after_a_504_and_fails_at_once_on_a_404(monkeypatch):
    body = b"the pinned bytes"
    digest = hashlib.sha256(body).hexdigest()
    answers = [504, 200, 404]
    slept = []

    def urlopen(url, timeout):
        status = answers.pop(0)
        if status != 200:
            raise urllib.error.HTTPError(url, status, "Gateway Time-out", {}, None)
        return io.BytesIO(body)

    monkeypatch.setattr(payload.download.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(payload.download.time, "sleep", own_sleep(slept.append))

    assert payload.fetch("https://example.invalid/a.tar.gz", digest, "a") == body
    assert len(slept) == 1
    with pytest.raises(urllib.error.HTTPError):
        payload.fetch("https://example.invalid/a.tar.gz", digest, "a")
    assert answers == [] and len(slept) == 1
