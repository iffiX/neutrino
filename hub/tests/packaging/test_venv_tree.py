"""What the staging every hub package shares leaves under the prefix.

Fetching an interpreter and installing the hub into it needs a build
container; what is exercised here is what the staging does to a tree that is
already there — the bytecode it compiles, the path that bytecode names, the
prune the maintainer scripts run afterwards, and which vendored software lands
under the prefix, with the pinned downloads answered locally.
"""

import hashlib
import os
import subprocess
import sys

import pytest

import venv_tree
from shared.constants import PACKAGING_EDITION_ENV, PACKAGING_RELEASE_SITES_ENV

# A readelf whose answer for a file is the version its own name spells, so a
# tree can be staged with the versions the walk is meant to read.
FAKE_READELF = """#!{python}
import sys
from pathlib import Path

version = Path(sys.argv[-1]).stem.replace("_", ".")
print(f"  0x0020:   Name: GLIBC_{{version}}  Flags: none  Version: 3")
"""


def _carried_interpreter(root):
    """A staged interpreter whose python3 is the one running the tests.

    Args:
        root: The staging directory.

    Returns:
        The staged interpreter tree.
    """
    staged_python = root / "opt" / "neutrino" / "python"
    (staged_python / "bin").mkdir(parents=True)
    (staged_python / "bin" / "python3").symlink_to(sys.executable)
    return staged_python


def _prune(prefix, listing):
    """Run the maintainer scripts' own prune over a tree.

    Args:
        prefix: The prefix to prune.
        listing: A file holding the paths the package manager tracks.
    """
    script = (
        "set -e\n"
        + venv_tree.PRUNE_UNTRACKED
        + f'prune_untracked "{prefix}" <"{listing}"\n'
    )
    result = subprocess.run(["sh", "-c", script], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr


def test_the_staged_tree_carries_bytecode_for_every_module(tmp_path):
    """A .pyc written after the install is in no package's file list, and a
    directory a later version drops cannot be removed over one."""
    staged_python = _carried_interpreter(tmp_path)
    package = staged_python / "lib" / "python3.13" / "site-packages" / "neutrino_hub"
    (package / "modules").mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (package / "entry.py").write_text("VALUE = 1\n")
    (package / "modules" / "xray.py").write_text("VALUE = 2\n")

    venv_tree.compile_bytecode(staged_python, venv_tree.PYTHON_DIR)

    for source in sorted(package.rglob("*.py")):
        assert list((source.parent / "__pycache__").glob(f"{source.stem}.*.pyc"))


def test_the_bytecode_records_the_path_the_package_installs_it_at(tmp_path):
    """The build machine's staging path is nowhere a traceback can name it."""
    staged_python = _carried_interpreter(tmp_path)
    site_packages = staged_python / "lib" / "python3.13" / "site-packages"
    site_packages.mkdir(parents=True)
    (site_packages / "entry.py").write_text("VALUE = 1\n")

    venv_tree.compile_bytecode(staged_python, venv_tree.PYTHON_DIR)

    compiled = next((site_packages / "__pycache__").glob("entry.*.pyc")).read_bytes()
    assert b"/opt/neutrino/hub/python/lib/python3.13/site-packages/entry.py" in compiled
    assert str(tmp_path).encode() not in compiled


def test_the_prune_takes_out_what_the_package_did_not_install(tmp_path):
    """The prefix is the package's own territory: bytecode an older version
    wrote, and the directory it kept alive, go together."""
    prefix = tmp_path / "opt" / "neutrino"
    kept = prefix / "python" / "lib" / "kept"
    kept.mkdir(parents=True)
    (kept / "module.py").write_text("")
    (kept / "module.pyc").write_bytes(b"")
    dropped = prefix / "python" / "lib" / "dropped"
    dropped.mkdir()
    (dropped / "gone.pyc").write_bytes(b"")
    listing = tmp_path / "listing"
    listing.write_text(f"{kept}\n{kept}/module.py\n")

    _prune(prefix, listing)

    assert (kept / "module.py").is_file()
    assert not (kept / "module.pyc").exists()
    assert not dropped.exists()
    assert kept.is_dir()


def test_the_prune_never_leaves_the_prefix_through_a_symlink(tmp_path):
    """What a link points at is another root's, and no package's to delete."""
    prefix = tmp_path / "opt" / "neutrino"
    prefix.mkdir(parents=True)
    elsewhere = tmp_path / "var" / "lib" / "neutrino"
    elsewhere.mkdir(parents=True)
    (elsewhere / "vault.json").write_text("decided")
    (prefix / "state").symlink_to(elsewhere)
    listing = tmp_path / "listing"
    listing.write_text(f"{prefix}\n")

    _prune(prefix, listing)

    assert (elsewhere / "vault.json").read_text() == "decided"
    assert not (prefix / "state").exists()


def test_the_prune_is_a_no_op_on_a_fresh_install(tmp_path):
    """Everything under the prefix is the package's own, so nothing goes."""
    prefix = tmp_path / "opt" / "neutrino"
    (prefix / "bin").mkdir(parents=True)
    (prefix / "bin" / "xray").write_text("")
    listing = tmp_path / "listing"
    listing.write_text(f"{prefix}\n{prefix}/bin\n{prefix}/bin/xray\n")

    _prune(prefix, listing)

    assert (prefix / "bin" / "xray").is_file()


def test_the_prune_removes_nothing_when_the_file_list_is_empty(tmp_path):
    """A package manager that answers nothing is not a package that installed
    nothing."""
    prefix = tmp_path / "opt" / "neutrino"
    prefix.mkdir(parents=True)
    (prefix / "carried").write_text("")
    listing = tmp_path / "listing"
    listing.write_text("")

    _prune(prefix, listing)

    assert (prefix / "carried").is_file()


# --- What the package carries beside the hub ---------------------------------


def test_the_linux_package_carries_the_programs_under_its_prefix(tmp_path, monkeypatch):
    """Every program the hub drives lands under /opt/neutrino/hub/bin and the
    databases under the state root, taken for Linux and the package's own
    machine."""
    staged = []

    def stage_programs(binaries, os_name, machine):
        staged.append((binaries, os_name, machine))
        return []

    def stage_geodata(geodata):
        staged.append((geodata,))
        return []

    monkeypatch.setattr(venv_tree.hub_assets, "stage_programs", stage_programs)
    monkeypatch.setattr(venv_tree.hub_assets, "stage_geodata", stage_geodata)

    venv_tree.stage_vendored(tmp_path, "x86_64")
    venv_tree.stage_vendored(tmp_path, "arm64")

    assert staged == [
        (tmp_path / "opt/neutrino/hub/bin", "linux", "amd64"),
        (tmp_path / "var/lib/neutrino/hub/geodata",),
        (tmp_path / "opt/neutrino/hub/bin", "linux", "arm64"),
        (tmp_path / "var/lib/neutrino/hub/geodata",),
    ]


def test_a_machine_nothing_is_built_for_stops_the_build(tmp_path):
    """A package with no programs in it is not a package with remote access
    turned off."""
    with pytest.raises(SystemExit):
        venv_tree.stage_vendored(tmp_path, "arm-6")


def test_the_carried_interpreter_loses_the_installer_and_the_shared_build(tmp_path):
    """The interpreter is linked statically and nothing installs into the
    tree after the build, so both are weight no package reads."""
    staged_python = tmp_path / "opt" / "neutrino" / "python"
    library = staged_python / "lib"
    site_packages = library / "python3.13" / "site-packages"
    site_packages.mkdir(parents=True)
    (library / "libpython3.13.so.1.0").write_bytes(b"")
    (library / "libpython3.so").write_bytes(b"")
    (library / "python3.13" / "ensurepip").mkdir()
    (site_packages / "pip").mkdir()
    (site_packages / "pip-26.2.1.dist-info").mkdir()
    (site_packages / "neutrino_hub").mkdir()
    (library / "python3.13" / "asyncio").mkdir()
    (library / "python3.13" / "lib-dynload").mkdir()
    dbm = (
        library / "python3.13" / "lib-dynload" / "_dbm.cpython-313-x86_64-linux-gnu.so"
    )
    dbm.write_bytes(b"")
    gdbm = (
        library / "python3.13" / "lib-dynload" / "_gdbm.cpython-313-x86_64-linux-gnu.so"
    )
    gdbm.write_bytes(b"")
    (staged_python / "bin").mkdir(parents=True)
    (staged_python / "bin" / "pip3").write_text("")
    (staged_python / "bin" / "python3").write_text("")

    venv_tree.trim_interpreter(staged_python)

    assert not (library / "libpython3.13.so.1.0").exists()
    assert not (library / "libpython3.so").exists()
    assert not (library / "python3.13" / "ensurepip").exists()
    assert not (site_packages / "pip").exists()
    assert not (site_packages / "pip-26.2.1.dist-info").exists()
    assert not (staged_python / "bin" / "pip3").exists()
    assert not dbm.exists()
    assert gdbm.exists()
    assert (site_packages / "neutrino_hub").is_dir()
    assert (library / "python3.13" / "asyncio").is_dir()
    assert (staged_python / "bin" / "python3").is_file()


def test_the_carried_interpreter_loses_what_builds_and_documents(tmp_path):
    """Nothing is compiled against the interpreter, and nobody reads its
    manual or starts a terminal program in it."""
    library = tmp_path / "lib" / "python3.13"
    unused = [
        tmp_path / "include" / "python3.13" / "Python.h",
        tmp_path / "share" / "terminfo" / "x" / "xterm",
        tmp_path / "lib" / "pkgconfig" / "python3.pc",
        tmp_path / "lib" / "thread3.0.6" / "pkgIndex.tcl",
        library / "config-3.13-x86_64-linux-gnu" / "Makefile",
        library / "pydoc_data" / "topics.py",
        tmp_path / "bin" / "pydoc3.13",
        tmp_path / "bin" / "python3.13-config",
    ]
    kept = [
        tmp_path / "bin" / "python3.13",
        library / "configparser.py",
        library / "pydoc.py",
        library / "threading.py",
    ]
    for path in unused + kept:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")
    (tmp_path / "bin" / "pydoc3").symlink_to("pydoc3.13")

    venv_tree.trim_interpreter(tmp_path)

    assert not [path for path in unused if path.exists()]
    assert not (tmp_path / "bin" / "pydoc3").is_symlink()
    assert all(path.is_file() for path in kept)


def test_the_dependencies_extensions_are_stripped_and_the_interpreter_is_not(
    tmp_path, monkeypatch
):
    """``strip`` breaks the interpreter's own program."""
    site_packages = tmp_path / "lib" / "python3.13" / "site-packages"
    extension = site_packages / "uvloop" / "loop.so"
    extension.parent.mkdir(parents=True)
    extension.write_bytes(b"")
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "python3.13").write_bytes(b"")
    commands = []
    monkeypatch.setattr(venv_tree, "run", commands.append)

    venv_tree.strip_extensions(tmp_path)

    assert commands == [["strip", "--strip-unneeded", str(extension)]]


def _elf_tree(root, versions):
    """A package tree of ELF files, each named for the glibc it needs.

    Args:
        root: The staging directory.
        versions: The glibc versions to stage, as strings.

    Returns:
        The staging directory.
    """
    prefix = root / "opt/neutrino/hub"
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
        venv_tree.require_glibc_floor(tree)

    assert "opt/neutrino/hub/2_38.so" in str(refused.value)
    assert "GLIBC_2.38" in str(refused.value)
    assert "2_34.so" not in str(refused.value)


def test_a_tree_at_the_floor_is_a_package_the_build_lets_through(tmp_path, monkeypatch):
    """Nothing above the floor is nothing to refuse, and no file that is not
    an ELF is read for a version at all."""
    _readelf_on_the_path(tmp_path, monkeypatch)
    tree = _elf_tree(tmp_path / "tree", ("2.2.5", "2.17", "2.34"))

    venv_tree.require_glibc_floor(tree)


@pytest.mark.parametrize(
    ("edition", "deb", "rpm", "pkg"),
    [
        (
            "intl",
            "neutrino-hub_0.3.1_amd64.deb",
            "neutrino-hub-0.3.1-1.aarch64.rpm",
            "neutrino-hub-0.3.1-1-x86_64.pkg.tar.zst",
        ),
        (
            "cn",
            "neutrino-hub_0.3.1_amd64-cn.deb",
            "neutrino-hub-0.3.1-1.aarch64-cn.rpm",
            "neutrino-hub-0.3.1-1-x86_64-cn.pkg.tar.zst",
        ),
    ],
)
def test_each_format_names_its_file_the_way_the_release_holds_it(
    monkeypatch, edition, deb, rpm, pkg
):
    """The file a build writes is the name the hub asks a release for, so
    the three formats spell it from one table, ``-cn`` before the extension
    in the mainland edition."""
    monkeypatch.setenv(PACKAGING_EDITION_ENV, edition)

    assert venv_tree.asset_name("deb", "0.3.1", "amd64") == deb
    assert venv_tree.asset_name("rpm", "0.3.1", "aarch64") == rpm
    assert venv_tree.asset_name("pkg", "0.3.1", "x86_64") == pkg


def test_the_stamp_carries_the_version_and_the_file_name_with_the_version_open(
    monkeypatch,
):
    """What the build writes into the tree is what the running hub reads:
    its version, and the name of its own kind of package for any version."""
    monkeypatch.setenv(PACKAGING_EDITION_ENV, "intl")
    stamp = venv_tree.version_stamp(
        "0.3.1", venv_tree.asset_name("deb", "{version}", "amd64")
    )
    namespace = {}
    exec(stamp, namespace)  # noqa: S102 - the stamp is the module under test
    assert namespace["HUB_VERSION"] == "0.3.1"
    assert namespace["HUB_PACKAGE_ASSET"] == "neutrino-hub_{version}_amd64.deb"
    assert namespace["HUB_PACKAGE_ASSET"].format(version="0.4.0") == (
        venv_tree.asset_name("deb", "0.4.0", "amd64")
    )
    assert namespace["HUB_CARRIED_VERSIONS"] == (
        venv_tree.hub_assets.stamped_versions()
    )


@pytest.mark.parametrize(
    ("edition", "host"),
    [("intl", "https://github.com/"), ("cn", "https://cnb.cool/")],
)
def test_a_release_build_stamps_its_own_edition_s_site_alone(
    monkeypatch, edition, host
):
    from shared.constants import PACKAGING_RELEASE_SITES

    monkeypatch.setenv(PACKAGING_EDITION_ENV, edition)
    monkeypatch.setenv(PACKAGING_RELEASE_SITES_ENV, "1")
    namespace = {}

    exec(venv_tree.version_stamp("0.3.1", "x"), namespace)  # noqa: S102

    (site,) = namespace["HUB_RELEASE_SITES"]
    assert namespace["HUB_RELEASE_SITES"] == PACKAGING_RELEASE_SITES[edition]
    assert site["files"].startswith(host) and site["latest"].startswith(host)
    assert "{tag}" in site["files"] and site["latest"].endswith("/latest.json")


def test_the_stamp_names_the_cc_switch_headless_archives_the_release_built(
    monkeypatch, tmp_path
):
    monkeypatch.setenv(PACKAGING_EDITION_ENV, "intl")
    monkeypatch.setattr(
        venv_tree.cc_switch_assets, "CC_SWITCH_RELEASE_DIR", tmp_path / "none"
    )
    namespace = {}
    exec(venv_tree.version_stamp("0.3.1", "x"), namespace)  # noqa: S102
    assert namespace["HUB_BUILT_TOOLS"] == {}

    name = "cc-switch-headless-v4.0.66-1a2b3c4d-linux-amd64.tar.gz"
    (tmp_path / name).write_bytes(b"archive")
    monkeypatch.setattr(venv_tree.cc_switch_assets, "CC_SWITCH_RELEASE_DIR", tmp_path)
    namespace = {}
    exec(venv_tree.version_stamp("0.3.1", "x"), namespace)  # noqa: S102

    digest = "sha256:" + hashlib.sha256(b"archive").hexdigest()
    assert namespace["HUB_BUILT_TOOLS"] == {
        venv_tree.HUB_CC_SWITCH_TOOL: {
            "version": "4.0.66-1a2b3c4d",
            "digests": {name: digest},
        }
    }
    assert venv_tree.HUB_CC_SWITCH_TOOL == "cc_switch"


def test_any_other_build_stamps_no_release_site(monkeypatch):
    monkeypatch.setenv(PACKAGING_EDITION_ENV, "intl")
    monkeypatch.setenv(PACKAGING_RELEASE_SITES_ENV, "")
    namespace = {}

    exec(venv_tree.version_stamp("0.3.1", "x"), namespace)  # noqa: S102

    assert namespace["HUB_RELEASE_SITES"] == ()


def test_the_builds_read_the_naming_tables_the_packaging_owns():
    """One table names the machine for every family and one the file of
    every format; the container builds and the edition's names read them
    rather than keeping a copy that could drift."""
    from shared import constants, container_build, edition_build

    assert (
        container_build.PACKAGING_ARCHITECTURE_NAMES
        is constants.PACKAGING_ARCHITECTURE_NAMES
    )
    assert edition_build.PACKAGING_ASSET_PATTERNS is constants.PACKAGING_ASSET_PATTERNS
    assert set(constants.PACKAGING_ARCHITECTURE_NAMES) == {"amd64", "arm64"}
    assert set(constants.PACKAGING_ASSET_PATTERNS) == {
        "deb",
        "rpm",
        "pkg",
        "msi",
        "macos_pkg",
        "apk",
        "ipa",
    }
    assert constants.PACKAGING_ASSET_PATTERNS["pkg"].endswith(".pkg.tar.zst")


# --- the licences a hub package carries ---


def _expected_licenses(os_name, *, is_agent_carried):
    """What a hub package of this tree's edition carries, written out by hand."""
    from neutrino_hub import edition

    names = {
        "cliproxyapi.txt",
        "cliproxyapi_notices.txt",
        "easytier.txt",
        "frp.txt",
        "cloudflared.txt",
        "netbird.txt",
        "xterm.txt",
        "qrcode_generator.txt",
        "meslolgs_nf.txt",
        "inter.txt",
        "jetbrains_mono.txt",
        "hub_notices.txt",
        "go_notices.txt",
        "tailscale.txt",
    }
    if is_agent_carried:
        names.add("rustdesk.txt")
    if os_name == "windows":
        names |= {"wintun.txt", "packet_stub.txt"}
    if edition.has_feature("proxy"):
        names |= {"xray_core.txt", "v2fly_geoip.txt", "v2fly_domain_list_community.txt"}
        if os_name != "linux":
            names.add("tun2socks.txt")
    return names


@pytest.mark.parametrize(
    "os_name, is_agent_carried, extras",
    [
        ("linux", True, ()),
        ("linux", False, ()),
        ("darwin", True, ()),
        ("windows", True, ("packet_stub.txt",)),
    ],
)
def test_a_hub_package_carries_the_licences_of_what_it_carries_and_no_others(
    os_name, is_agent_carried, extras
):
    """The mainland tree leaves the proxy's and NetBird's licences out, and
    every package leaves out what only the client carries."""
    names = venv_tree.carried_licenses(
        os_name, is_agent_carried=is_agent_carried, extras=extras
    )

    assert set(names) == _expected_licenses(os_name, is_agent_carried=is_agent_carried)
    assert "gobject_introspection.txt" not in names
    assert "noto_sans_symbols.txt" not in names


@pytest.mark.parametrize("kind", ["deb", "pkg"])
def test_the_linux_package_stages_exactly_its_licences_from_the_tree(tmp_path, kind):
    """Every carried licence is a file of the tree's own licenses/; the Arch
    package carries no agent package and so no RustDesk."""
    is_agent_carried = bool(venv_tree.AGENT_FAMILY_OF_HUB_KIND[kind])

    venv_tree.stage_licenses(tmp_path, is_agent_carried=is_agent_carried)

    staged = tmp_path / "usr/share/doc" / venv_tree.PACKAGE_NAME / "licenses"
    assert {path.name for path in staged.iterdir()} == _expected_licenses(
        "linux", is_agent_carried=is_agent_carried
    )


def test_the_agent_package_licences_are_the_agents_own():
    import ast

    source = (venv_tree.AGENT_ROOT / "packaging" / "payload.py").read_text()
    (assigned,) = [
        node.value
        for node in ast.parse(source).body
        if isinstance(node, ast.Assign)
        and any(
            getattr(target, "id", "") == "CARRIED_LICENSES" for target in node.targets
        )
    ]

    assert ast.literal_eval(assigned) == venv_tree.AGENT_PACKAGE_LICENSES


def test_the_notice_names_every_library_the_page_and_the_hub_depend_on():
    """A dependency added to the panel or the hub without its notice fails
    here; xterm.js and qrcode-generator have files of their own, and
    react-router-dom's code is react-router's."""
    import json
    import re

    notice = (venv_tree.HUB_ROOT.parent / "licenses" / "hub_notices.txt").read_text()
    page = json.loads((venv_tree.HUB_ROOT / "frontend" / "package.json").read_text())
    own = {"@xterm/xterm", "@xterm/addon-fit", "qrcode-generator"}
    for name in sorted(set(page["dependencies"]) - own):
        name = "react-router" if name == "react-router-dom" else name
        assert f"\n  {name} " in notice, name
    project = (venv_tree.HUB_ROOT / "pyproject.toml").read_text()
    listed = project.split("dependencies = [", 1)[1].split("]", 1)[0]
    for name in re.findall(r'^\s*"([A-Za-z0-9_.-]+)', listed, re.MULTILINE):
        assert re.search(rf"\n  {re.escape(name)}  ", notice, re.I), name


def test_the_package_data_holds_every_tracked_data_file():
    """A file under ``neutrino_hub/data/`` that no ``package-data`` pattern
    names is left out of every hub package."""
    import fnmatch
    import re

    project = (venv_tree.HUB_ROOT / "pyproject.toml").read_text()
    listed = project.split("[tool.setuptools.package-data]", 1)[1].split("]", 1)[0]
    patterns = re.findall(r'"([^"]+)"', listed)
    package = venv_tree.HUB_ROOT / "neutrino_hub"
    listing = subprocess.run(
        ["git", "ls-files", "data"],
        cwd=package,
        capture_output=True,
        text=True,
        check=False,
    )
    if listing.returncode != 0:
        pytest.skip("the tree is not a git checkout, as the mainland tree is")
    for path in listing.stdout.split():
        assert any(fnmatch.fnmatch(path, pattern) for pattern in patterns), path


def test_the_notice_names_no_berkeley_db():
    """``_dbm``, which links it, is taken out of the staged interpreter."""
    notice = (venv_tree.HUB_ROOT.parent / "licenses" / "hub_notices.txt").read_text()

    assert "Berkeley DB" not in notice
    assert "_dbm" not in notice
