"""What both agent packages carry, staged into a temporary tree.

The parts that reach the network are not exercised here; what is, is the
shape they produce — where the agent package lands, what is stamped into it,
what is taken out of a carried interpreter, and which machines the packages
are published for.
"""

import hashlib
import io
import os
import re
import subprocess
import sys
import urllib.error

import pytest

import payload
from tests.conftest import own_sleep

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
    staged_python = root / "opt" / "neutrino_agent" / "python"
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
        + payload.PRUNE_UNTRACKED
        + f'prune_untracked "{prefix}" <"{listing}"\n'
    )
    result = subprocess.run(["sh", "-c", script], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr


def test_the_machines_the_packages_are_published_for():
    """One machine, spelled several ways, and nothing else: the interpreter
    is published for these two and 32-bit ARM is not one."""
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
        for line in (payload.AGENT_ROOT / "pyproject.toml")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.startswith("version = ")
    ]

    assert payload.version() == declared[0].split('"')[1]


def test_the_agent_tree_is_staged_with_its_version_stamped_in(tmp_path):
    """No format installs a .dist-info, so the version is stamped in."""
    staged = payload.stage_agent_tree(tmp_path / "site-packages", "9.9.9")

    assert staged.name == "neutrino_agent"
    assert 'AGENT_VERSION = "9.9.9"' in (staged / "_version.py").read_text()
    assert (staged / "cli" / "entry.py").is_file()
    assert (staged / "data" / "systemd" / "neutrino_agent.service").is_file()
    assert not list(staged.rglob("__pycache__"))


def test_the_time_of_the_build_is_stamped_beside_the_version(tmp_path):
    """Two builds of one version tell apart by it, so an agent of another
    build applies every module once again."""
    namespace = {}

    staged = payload.stage_agent_tree(tmp_path / "site-packages", "9.9.9")

    exec((staged / "_version.py").read_text(), namespace)  # noqa: S102
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", namespace["AGENT_BUILT_AT"])


@pytest.mark.parametrize("edition", ["intl", "cn"])
def test_the_edition_the_build_was_asked_for_is_stamped_beside_it(
    tmp_path, monkeypatch, edition
):
    monkeypatch.setenv("NEUTRINO_EDITION", edition)
    namespace = {}

    staged = payload.stage_agent_tree(tmp_path / "site-packages", "9.9.9")

    exec((staged / "_version.py").read_text(), namespace)  # noqa: S102
    assert namespace["EDITION"] == edition


def test_the_staged_tree_carries_no_build_machine_modes(tmp_path):
    """Whatever umask the build ran under does not belong in a package."""
    staged = payload.stage_agent_tree(tmp_path / "site-packages", "9.9.9")

    for path in staged.rglob("*"):
        expected = 0o755 if path.is_dir() else 0o644
        assert path.stat().st_mode & 0o777 == expected, path


def test_site_packages_is_found_in_a_carried_interpreter(tmp_path):
    site_packages = tmp_path / "lib" / "python3.13" / "site-packages"
    site_packages.mkdir(parents=True)

    assert payload.site_packages_of(tmp_path) == site_packages


def test_a_tree_with_no_interpreter_in_it_is_refused(tmp_path):
    with pytest.raises(SystemExit):
        payload.site_packages_of(tmp_path)


def test_the_carried_interpreter_loses_what_draws_no_window(tmp_path):
    """Tcl/Tk carries the rpath of the machine it was built on, which
    rpmbuild rejects outright."""
    library = tmp_path / "lib"
    (library / "python3.13" / "tkinter").mkdir(parents=True)
    (library / "python3.13" / "idlelib").mkdir(parents=True)
    (library / "python3.13" / "lib-dynload").mkdir(parents=True)
    (library / "tcl8.6").mkdir()
    (library / "libtcl8.6.so").write_bytes(b"")
    (library / "python3.13" / "lib-dynload" / "_tkinter.so").write_bytes(b"")
    (library / "python3.13" / "lib-dynload" / "_dbm.cpython-313.so").write_bytes(b"")
    (library / "python3.13" / "asyncio").mkdir()
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "idle3").write_text("")
    (tmp_path / "bin" / "python3").write_text("")

    payload.trim_interpreter(tmp_path)

    assert not (library / "python3.13" / "tkinter").exists()
    assert not (library / "python3.13" / "idlelib").exists()
    assert not (library / "tcl8.6").exists()
    assert not (library / "libtcl8.6.so").exists()
    assert not (library / "python3.13" / "lib-dynload" / "_tkinter.so").exists()
    assert not (library / "python3.13" / "lib-dynload" / "_dbm.cpython-313.so").exists()
    assert not (tmp_path / "bin" / "idle3").exists()
    assert (library / "python3.13" / "asyncio").is_dir()
    assert (tmp_path / "bin" / "python3").is_file()


def test_the_carried_interpreter_loses_what_builds_and_documents(tmp_path):
    """Nothing is compiled against the interpreter, and nobody reads its
    manual or starts a terminal program in it."""
    library = tmp_path / "lib" / "python3.13"
    unused = [
        tmp_path / "include" / "python3.13" / "Python.h",
        tmp_path / "share" / "terminfo" / "x" / "xterm",
        tmp_path / "lib" / "pkgconfig" / "python3.pc",
        library / "config-3.13-x86_64-linux-gnu" / "Makefile",
        library / "pydoc_data" / "topics.py",
        tmp_path / "bin" / "python3.13-config",
    ]
    kept = [
        tmp_path / "bin" / "python3.13",
        library / "configparser.py",
        library / "pydoc.py",
    ]
    for path in unused + kept:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")

    payload.trim_interpreter(tmp_path)

    assert not [path for path in unused if path.exists()]
    assert all(path.is_file() for path in kept)


def test_the_carried_interpreter_loses_the_installer_and_the_shared_build(tmp_path):
    """The interpreter is linked statically and the agent is copied into the
    tree rather than installed, so both are weight no device reads."""
    library = tmp_path / "lib"
    site_packages = library / "python3.13" / "site-packages"
    site_packages.mkdir(parents=True)
    (library / "libpython3.13.so.1.0").write_bytes(b"")
    (library / "libpython3.so").write_bytes(b"")
    (library / "python3.13" / "ensurepip").mkdir()
    (site_packages / "pip").mkdir()
    (site_packages / "pip-26.2.1.dist-info").mkdir()
    (library / "python3.13" / "asyncio").mkdir()
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "pip3").write_text("")
    (tmp_path / "bin" / "python3").write_text("")

    payload.trim_interpreter(tmp_path)

    assert not (library / "libpython3.13.so.1.0").exists()
    assert not (library / "libpython3.so").exists()
    assert not (library / "python3.13" / "ensurepip").exists()
    assert not (site_packages / "pip").exists()
    assert not (site_packages / "pip-26.2.1.dist-info").exists()
    assert not (tmp_path / "bin" / "pip3").exists()
    assert site_packages.is_dir()
    assert (library / "python3.13" / "asyncio").is_dir()
    assert (tmp_path / "bin" / "python3").is_file()


def test_the_staging_path_is_taken_out_of_everything_it_was_written_into(tmp_path):
    """pip writes the staging path into what it generates; left alone every
    one of those names a directory that exists only on the build machine."""
    staged_python = tmp_path / "opt" / "neutrino_agent" / "python"
    (staged_python / "bin").mkdir(parents=True)
    script = staged_python / "bin" / "something"
    script.write_text(f"#!{tmp_path}/opt/neutrino/agent/python/bin/python3\n")
    binary = staged_python / "bin" / "python3"
    binary.write_bytes(b"\x7fELF\x00\x01")

    payload.strip_build_paths(staged_python, tmp_path)

    assert script.read_text() == "#!/opt/neutrino/agent/python/bin/python3\n"
    assert binary.read_bytes() == b"\x7fELF\x00\x01"


def test_the_prefix_is_the_agent_s_own(tmp_path):
    """The agent's own directory beside the hub's: a machine may run both,
    and removing the hub deletes /opt/neutrino/hub whole."""
    assert str(payload.INSTALL_PREFIX) == "/opt/neutrino/agent"
    assert str(payload.PYTHON_DIR).startswith(str(payload.INSTALL_PREFIX))


def test_the_staged_tree_carries_bytecode_for_every_module(tmp_path):
    """A .pyc written after the install is in no package's file list, and a
    directory a later version drops cannot be removed over one."""
    staged_python = _carried_interpreter(tmp_path)
    package = staged_python / "lib" / "python3.13" / "site-packages" / "neutrino_agent"
    (package / "services").mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (package / "entry.py").write_text("VALUE = 1\n")
    (package / "services" / "file.py").write_text("VALUE = 2\n")

    payload.compile_bytecode(staged_python, payload.PYTHON_DIR)

    for source in sorted(package.rglob("*.py")):
        assert list((source.parent / "__pycache__").glob(f"{source.stem}.*.pyc"))


def test_the_bytecode_records_the_path_the_package_installs_it_at(tmp_path):
    """The build machine's staging path is nowhere a traceback can name it."""
    staged_python = _carried_interpreter(tmp_path)
    site_packages = staged_python / "lib" / "python3.13" / "site-packages"
    site_packages.mkdir(parents=True)
    (site_packages / "entry.py").write_text("VALUE = 1\n")

    payload.compile_bytecode(staged_python, payload.PYTHON_DIR)

    compiled = next((site_packages / "__pycache__").glob("entry.*.pyc")).read_bytes()
    assert (
        b"/opt/neutrino/agent/python/lib/python3.13/site-packages/entry.py" in compiled
    )
    assert str(tmp_path).encode() not in compiled


def test_the_prune_takes_out_what_the_package_did_not_install(tmp_path):
    """The prefix is the package's own territory: bytecode an older version
    wrote, and the directory it kept alive, go together."""
    prefix = tmp_path / "opt" / "neutrino_agent"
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
    prefix = tmp_path / "opt" / "neutrino_agent"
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
    prefix = tmp_path / "opt" / "neutrino_agent"
    (prefix / "python" / "bin").mkdir(parents=True)
    (prefix / "python" / "bin" / "python3").write_text("")
    listing = tmp_path / "listing"
    listing.write_text(
        f"{prefix}\n{prefix}/python\n{prefix}/python/bin\n"
        f"{prefix}/python/bin/python3\n"
    )

    _prune(prefix, listing)

    assert (prefix / "python" / "bin" / "python3").is_file()


def test_the_prune_removes_nothing_when_the_file_list_is_empty(tmp_path):
    """A package manager that answers nothing is not a package that installed
    nothing."""
    prefix = tmp_path / "opt" / "neutrino_agent"
    prefix.mkdir(parents=True)
    (prefix / "carried").write_text("")
    listing = tmp_path / "listing"
    listing.write_text("")

    _prune(prefix, listing)

    assert (prefix / "carried").is_file()


def _elf_tree(root, versions):
    """A package tree of ELF files, each named for the glibc it needs.

    Args:
        root: The staging directory.
        versions: The glibc versions to stage, as strings.

    Returns:
        The staging directory.
    """
    prefix = root / "opt/neutrino/agent"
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

    assert "opt/neutrino/agent/2_38.so" in str(refused.value)
    assert "GLIBC_2.38" in str(refused.value)
    assert "2_34.so" not in str(refused.value)


def test_a_tree_at_the_floor_is_a_package_the_build_lets_through(tmp_path, monkeypatch):
    """Nothing above the floor is nothing to refuse, and no file that is not
    an ELF is read for a version at all."""
    _readelf_on_the_path(tmp_path, monkeypatch)
    tree = _elf_tree(tmp_path / "tree", ("2.2.5", "2.17", "2.34"))

    payload.require_glibc_floor(tree)


@pytest.mark.parametrize(
    "system, architecture, target",
    [
        ("linux", "amd64", "linux-amd64"),
        ("linux", "aarch64", "linux-arm64"),
        ("windows", "x64", "windows-amd64"),
        ("darwin", "arm64", "darwin-arm64"),
        ("darwin", "x86_64", "darwin-amd64"),
    ],
)
def test_a_package_takes_the_go_programs_of_its_own_target(
    system, architecture, target
):
    assert payload.go_target(system, architecture) == target


def test_a_target_the_release_builds_no_go_programs_for_is_refused():
    with pytest.raises(SystemExit, match="windows-arm64"):
        payload.go_target("windows", "arm64")


def test_the_go_programs_are_the_transport_and_the_ssh_server(go_programs):
    found = payload.go_programs("windows-amd64")

    assert [path.name for path in found] == [
        "neutrino_transport.exe",
        "neutrino_ssh_server.exe",
    ]
    assert all(path.parent == go_programs / "windows-amd64" for path in found)


def test_a_missing_go_program_stops_the_build_by_name(go_programs):
    (go_programs / "linux-arm64" / "neutrino_ssh_server").unlink()

    with pytest.raises(SystemExit) as stopped:
        payload.go_programs("linux-arm64")

    message = str(stopped.value)
    assert str(go_programs / "linux-arm64" / "neutrino_ssh_server") in message
    assert "neutrino_transport" not in message.split("missing:")[1]


def test_the_go_programs_are_staged_executable(tmp_path):
    destination = tmp_path / "bin"

    payload.stage_go_programs(destination, payload.go_programs("linux-amd64"))

    for name in payload.GO_PROGRAM_NAMES:
        staged = destination / name
        assert staged.read_bytes() == f"{name} for linux-amd64".encode()
        assert staged.stat().st_mode & 0o777 == 0o755
    assert destination.stat().st_mode & 0o777 == 0o755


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
