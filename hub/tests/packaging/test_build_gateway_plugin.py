"""The build of the AI gateway's plugins, with nothing compiled or fetched.

What is asserted: the commands it builds are the plugin table's, a Linux
library that needs a newer glibc than its target names is refused, the Zig that
arrives is the pinned one or the build stops, each target gets the compiler of a
machine that can link it, the macOS amd64 library is built by the patched Go
alone, and one that reads the gateway's thread slot is refused.
"""

import os
import re
import subprocess
from pathlib import Path

import pytest

import build_gateway_plugin
from neutrino_hub.modules.cliproxyapi.constants import CLIPROXYAPI_PLUGIN_SUFFIXES
from neutrino_hub.modules.cliproxyapi.plugins import CLIPROXYAPI_PLUGINS
from shared.constants import (
    PACKAGING_GO_TARGETS,
    PACKAGING_ZIG_TARGETS,
    PACKAGING_ZIG_WHEELS,
)


def test_the_plugins_built_are_the_table_s():
    assert build_gateway_plugin.plugin_commands() == [
        plugin.command for plugin in CLIPROXYAPI_PLUGINS
    ]


def test_every_target_has_a_compiler_and_a_suffix():
    for target in PACKAGING_GO_TARGETS:
        os_name = target.split("-")[0]
        assert os_name in CLIPROXYAPI_PLUGIN_SUFFIXES
        assert os_name == "darwin" or target in PACKAGING_ZIG_TARGETS


def test_the_linux_targets_name_the_gateway_s_own_glibc():
    floors = {
        target: triple.split(".", 1)[1]
        for target, triple in PACKAGING_ZIG_TARGETS.items()
        if target.startswith("linux-")
    }

    assert floors == {"linux-amd64": "2.17", "linux-arm64": "2.17"}


@pytest.mark.parametrize(
    ("names", "needed"),
    [
        (b"\0GLIBC_2.2.5\0GLIBC_2.17\0", (2, 17)),
        (b"\0GLIBC_2.9\0GLIBC_2.34\0", (2, 34)),
        (b"\0GLIBC_PRIVATE\0", (0, 0)),
    ],
)
def test_the_newest_glibc_a_library_names_is_read(tmp_path, names, needed):
    library = tmp_path / "plugin.so"
    library.write_bytes(b"\x7fELF" + names)

    assert build_gateway_plugin.glibc_needed(library) == needed


def test_a_library_over_its_target_s_glibc_is_refused(tmp_path):
    library = tmp_path / "plugin.so"
    library.write_bytes(b"\0GLIBC_2.17\0")
    build_gateway_plugin.require_glibc(library, "linux-amd64")
    library.write_bytes(b"\0GLIBC_2.28\0")

    with pytest.raises(SystemExit, match="needs glibc 2.28, not 2.17 at most"):
        build_gateway_plugin.require_glibc(library, "linux-amd64")


def test_a_zig_that_is_not_the_pinned_one_stops_the_build(monkeypatch, tmp_path):
    monkeypatch.setattr(build_gateway_plugin, "ZIG_CACHE", tmp_path)
    monkeypatch.setattr(build_gateway_plugin.sys, "platform", "linux")
    monkeypatch.setattr(build_gateway_plugin.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(
        build_gateway_plugin.download, "read_url", lambda url, **options: b"other"
    )

    with pytest.raises(SystemExit, match="not the pinned"):
        build_gateway_plugin.zig()
    assert list(tmp_path.iterdir()) == []


def test_every_zig_wheel_is_pinned_by_its_sha256():
    for url, digest in PACKAGING_ZIG_WHEELS.values():
        assert url.startswith("https://files.pythonhosted.org/")
        assert re.fullmatch(r"[0-9a-f]{64}", digest)


def test_a_mac_library_is_built_on_a_mac_for_its_own_machine(monkeypatch):
    monkeypatch.setattr(build_gateway_plugin.sys, "platform", "linux")
    with pytest.raises(SystemExit, match="built on a Mac"):
        build_gateway_plugin.c_compiler("darwin-arm64")
    monkeypatch.setattr(build_gateway_plugin.sys, "platform", "darwin")

    assert " -arch x86_64 " in build_gateway_plugin.c_compiler("darwin-amd64")
    assert " -arch arm64 " in build_gateway_plugin.c_compiler("darwin-arm64")


def _fake_go(tmp_path, monkeypatch, *, library=b"library"):
    """A Go whose copy, patch and builds are recorded and write ``library``."""
    root = tmp_path / "goroot"
    (root / "bin").mkdir(parents=True)
    (root / "bin" / "go").write_bytes(b"go")
    ran = []

    def run(arguments, **options):
        ran.append((arguments, options))
        if arguments[1] == "env":
            return subprocess.CompletedProcess(arguments, 0, stdout=f"{root}\n")
        if arguments[1] == "build":
            Path(arguments[arguments.index("-o") + 1]).write_bytes(library)
        return subprocess.CompletedProcess(arguments, 0)

    monkeypatch.setattr(build_gateway_plugin.subprocess, "run", run)
    monkeypatch.setattr(build_gateway_plugin.sys, "platform", "darwin")
    monkeypatch.setattr(build_gateway_plugin, "GO_PATCH_CACHE", tmp_path / "cache")
    monkeypatch.setattr(
        build_gateway_plugin.go_build, "require_go", lambda: str(root / "bin" / "go")
    )
    return ran


def test_the_intel_mac_library_is_built_by_the_patched_go_made_once(
    monkeypatch, tmp_path
):
    ran = _fake_go(tmp_path, monkeypatch)
    for _ in range(2):
        build_gateway_plugin.build("neutrino_incremental", "darwin-amd64", tmp_path)

    patched = str(next((tmp_path / "cache").glob("*/go/bin/go")))
    steps = [arguments[1] for arguments, _options in ran]
    assert steps == ["env", "-p1", "install", "build", "build"]
    _step, install, *builds = [ran[index] for index in (1, 2, 3, 4)]
    assert install[0][2:] == ["cmd/compile", "cmd/asm"]
    for arguments, options in builds:
        assert arguments[0] == patched
        assert options["env"]["GOCACHE"].startswith(str(tmp_path / "cache"))
        assert options["env"]["GOCACHE"] != install[1]["env"]["GOCACHE"]


def test_every_other_library_is_built_by_the_pinned_go(monkeypatch, tmp_path):
    ran = _fake_go(tmp_path, monkeypatch)
    build_gateway_plugin.build("neutrino_incremental", "darwin-arm64", tmp_path)

    ((arguments, options),) = ran
    assert arguments[0] == str(tmp_path / "goroot" / "bin" / "go")
    assert options["env"].get("GOCACHE") == os.environ.get("GOCACHE")


def test_an_intel_mac_library_that_reads_the_gateway_s_slot_is_refused(
    monkeypatch, tmp_path
):
    # movq %gs:0x30, %r14
    _fake_go(tmp_path, monkeypatch, library=b"\0\x65\x4c\x8b\x34\x25\x30\x00\x00\x00\0")

    with pytest.raises(SystemExit, match="reads the gateway's thread slot 1 times"):
        build_gateway_plugin.build("neutrino_incremental", "darwin-amd64", tmp_path)
    assert not list(tmp_path.glob("go/darwin-amd64/plugins/*"))


def test_a_command_with_no_folder_is_refused(tmp_path):
    with pytest.raises(SystemExit, match="cmd/neutrino_absent holds no command"):
        build_gateway_plugin.build("neutrino_absent", "linux-amd64", tmp_path)
