"""The build of the AI gateway's program, with nothing compiled.

What is asserted: the release the module names is the one the hub names, the
module's replacements are the repository's own folders, the notice of the
linked modules names their versions, the program is stamped with the release's
version and lands where the hub's package build reads it, and a Linux program
that needs a newer glibc than its target names is refused.
"""

import re
import subprocess

import pytest

import build_gateway
from neutrino_hub.modules.cliproxyapi.constants import CLIPROXYAPI_VERSION
from shared import hub_assets
from shared.constants import PACKAGING_GO_TARGETS

NOTICE = build_gateway.REPO_ROOT / "licenses" / "cliproxyapi_notices.txt"
GO_MOD = (build_gateway.GATEWAY_MODULE / "go.mod").read_text(encoding="utf-8")


@pytest.fixture
def toolchain(monkeypatch):
    """A Go that writes ``content`` as its output and keeps each call."""
    calls = []
    written = {"content": b"\x7fELF\0GLIBC_2.17\0"}

    def run(command, *, cwd, env, check):
        calls.append((command, cwd, env))
        with open(command[command.index("-o") + 1], "wb") as program:
            program.write(written["content"])
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(build_gateway.go_build, "require_go", lambda: "go")
    monkeypatch.setattr(build_gateway.plugins, "c_compiler", lambda target: "cc")
    monkeypatch.setattr(build_gateway.subprocess, "run", run)
    return calls, written


def test_the_module_names_the_release_the_hub_names():
    required = re.search(r"router-for-me/CLIProxyAPI/v8 (v\S+)", GO_MOD)

    assert required.group(1) == f"v{CLIPROXYAPI_VERSION}"


def test_every_module_put_in_place_of_another_is_a_folder_of_the_tree():
    folders = re.findall(r"=> \./(\S+)", GO_MOD)

    assert sorted(folders) == ["dns", "redis", "tokenizer", "zeroconf"]
    for folder in folders:
        assert (build_gateway.GATEWAY_MODULE / folder / "go.mod").is_file()


def test_the_notice_names_the_modules_at_the_versions_of_the_build():
    notice = NOTICE.read_text(encoding="utf-8")
    listed = re.findall(r"^  (\S+) (v\S+)  \S", notice, re.MULTILINE)
    linked = dict(re.findall(r"^\s+(\S+) (v\S+)(?: // indirect)?$", GO_MOD, re.M))

    assert len(listed) > 40
    for module, version in listed:
        assert linked[module] == version, module
        assert f"--- {module} {version} (" in notice


@pytest.mark.parametrize("target", PACKAGING_GO_TARGETS)
def test_the_program_lands_where_the_packages_read_it(tmp_path, toolchain, target):
    calls, _written = toolchain

    built = build_gateway.build(target, tmp_path)

    suffix = ".exe" if target.startswith("windows") else ""
    assert built == tmp_path / "go" / target / f"cli-proxy-api{suffix}"
    assert built.stem in hub_assets.HUB_ASSET_GO_PROGRAMS
    ((command, _cwd, environment),) = calls
    flags = command[command.index("-ldflags") + 1]
    assert flags.startswith("-s -w ")
    assert f"buildinfo.Version={CLIPROXYAPI_VERSION}" in flags
    assert ("-extldflags=-s" in flags) == (not target.startswith("darwin"))
    assert environment["CGO_ENABLED"] == "1"
    assert f"{environment['GOOS']}-{environment['GOARCH']}" == target


def test_a_program_for_a_newer_glibc_is_refused(tmp_path, toolchain):
    _calls, written = toolchain
    written["content"] = b"\x7fELF\0GLIBC_2.34\0"

    with pytest.raises(SystemExit, match="glibc 2.34"):
        build_gateway.build("linux-amd64", tmp_path)
