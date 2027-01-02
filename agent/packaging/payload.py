"""Staging the payload every agent Linux package carries.

The deb, the rpm and the Arch package ship the same thing — an interpreter
with the agent installed beside it — and differ only in how their format wants
that described. What they have in common lives here so it cannot drift.

The interpreter is carried rather than depended on, the hub package's own
precedent: a machine's own interpreter is not a place this project may
install into. Everything Python the agent runs therefore lives under
:data:`INSTALL_PREFIX`, and the package names no Python at all.

The agent's own code stays pure standard library.

Not pure: downloads interpreters, writes package trees.
"""

import hashlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from constants import PACKAGING_GLIBC_FLOOR

# The repository's packaging directory, for what every package's build shares.
SHARED_PACKAGING_DIR = Path(__file__).resolve().parents[2] / "packaging"
if str(SHARED_PACKAGING_DIR) not in sys.path:
    sys.path.insert(0, str(SHARED_PACKAGING_DIR))
from shared import download  # noqa: E402
from shared import edition_build  # noqa: E402
from shared.go_build import GO_PROGRAMS_DIR, target_parts  # noqa: E402

AGENT_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = AGENT_ROOT.parent
PACKAGE_NAME = "neutrino-agent"
# How the build time is written into the agent's ``_version.py``.
BUILT_AT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

# A glibc version as readelf's version sections name it.
GLIBC_VERSION = re.compile(r"GLIBC_(\d+)\.(\d+)")

# Where the package's own environment lives, and the path its interpreter is
# addressed by. It is staged at this path so nothing inside it has to be
# rewritten afterwards. The agent's own directory beside the hub's: a machine
# may run both, and removing either deletes only its own.
INSTALL_PREFIX = Path("/opt/neutrino/agent")
PYTHON_DIR = INSTALL_PREFIX / "python"
# The agent's binding to its hub, and the shell test that is true when a
# binding holds a token: a machine that already joined is told nothing about
# joining.
AGENT_BINDING_PATH = "/etc/neutrino/agent/agent.json"
AGENT_BOUND_TEST = (
    'grep -Eq \'"token"[[:space:]]*:[[:space:]]*"[^"]\' "{path}" 2>/dev/null'
)

# The interpreter the Linux packages carry, pinned by hash. The same build the
# hub's packages carry, so one machine running both carries two copies of one
# thing rather than two different interpreters.
#
# The interpreter itself needs no more than GLIBC 2.17.
PYTHON_VERSION = "3.13.15"
PYTHON_BUILD = "20260825"
#
# The stripped flavor of the same build: the symbols it drops are read by
# nothing the package installs.
PYTHON_URL = (
    "https://github.com/astral-sh/python-build-standalone/releases/download/"
    "{build}/cpython-{version}+{build}-{machine}"
    "-unknown-linux-gnu-install_only_stripped.tar.gz"
)
PYTHON_SHA256 = {
    "x86_64": "8af9a8214c71b2dd698005e39fab87aad02a994330508857da4e6d1ba7e6ddb6",  # scan: allow
    "aarch64": "e5d0df1a6070a8614d808496e5ea28c727480e40ffcce1a94697a067f1690aa8",  # scan: allow
}

# The RustDesk host the Linux packages carry, pinned by hash. It is unpacked
# out of the upstream package at build time and installed under
# :data:`VENDOR_PREFIX`, so a device has the host from the install and
# fetches nothing at runtime.
RUSTDESK_VERSION = "1.5.5"
RUSTDESK_URL = (
    "https://github.com/rustdesk/rustdesk/releases/download/"
    "{version}/rustdesk-{version}{suffix}"
)
# The Flutter builds. The same release publishes `-sciter` assets of the old
# frontend, which are carried nowhere.
RUSTDESK_ASSETS = {
    ("deb", "x86_64"): (
        "-x86_64.deb",
        "351ad84e10042e061170287ef5332c9fd8d2c8a41596441ea1fefbc452f4f26f",  # scan: allow
    ),
    ("deb", "aarch64"): (
        "-aarch64.deb",
        "3d9e5f106b7844a306f6b7041075c47510693b62b3aff3b37d69edb99e5d2520",  # scan: allow
    ),
    ("rpm", "x86_64"): (
        "-0.x86_64.rpm",
        "0173b9749837c4a8cd6cf76de70788702d190189fbbb14b88cdcaf9ab3a5ca0e",  # scan: allow
    ),
    ("rpm", "aarch64"): (
        "-0.aarch64.rpm",
        "f2795deb6851b77a5df725252b938e71d3fed99d381772a8ddc0c56151acebb1",  # scan: allow
    ),
    ("pkg", "x86_64"): (
        "-0-x86_64.pkg.tar.zst",
        "f77ae8e958b41cc395b74c5f64536761e961cb19c421642fae3fd443045a3501",  # scan: allow
    ),
}
# Where what the agent packages vendor is installed. Under /usr because
# RustDesk 1.5.5 answers `--password` only when its own `is_installed()`
# holds, and that reads the prefix of `current_exe`: anywhere else the call
# is refused with "Installation and administrative privileges required!".
# `current_exe` resolves symlinks, so a link from /usr into another prefix
# does not answer it; the binary itself has to be here.
VENDOR_PREFIX = Path("/usr/lib/neutrino/agent")
RUSTDESK_VENDOR_DIR = VENDOR_PREFIX / "rustdesk"
# Where the upstream package keeps the whole host: the binary, the libraries
# it loads and the data it reads. What surrounds it there — the unit, the
# desktop file, the polkit and pam rules — is upstream's own session setup
# and is not carried.
RUSTDESK_UPSTREAM_DIR = "usr/share/rustdesk"
RUSTDESK_BINARY_NAME = "rustdesk"
# The library RustDesk reads the screen from the kernel with, under the name
# its service loads, and where the copy carries it: the agent links upstream's
# path to it while the share is on.
RUSTDESK_UPSTREAM_DRM_LIBRARY = "usr/lib/rustdesk/libdrmtap.so.0"
RUSTDESK_DRM_LIBRARY = "lib/libdrmtap.so.0"
# RustDesk finds its own files through ``current_exe``, but some of its paths
# still assume the name on PATH.
# The unit the agent's packages before the Remote desktop module installed
# for the host, enabled and started, under RustDesk's own name; an upgrade
# from one of them stops it, and leaves alone one another package owns.
RUSTDESK_UNIT_NAME = "rustdesk.service"

# The Go programs every agent package carries, the transport and the SSH
# server, under ``bin`` in the agent's program directory, taken from where the
# Go builds leave them, ``dist/go/<target>/``.
GO_PROGRAM_NAMES = ("neutrino_transport", "neutrino_ssh_server")
GO_PROGRAMS_ROOT = REPO_ROOT / GO_PROGRAMS_DIR
GO_BIN_DIR_NAME = "bin"
# What the Go targets call a machine.
GO_ARCHITECTURES = {"x86_64": "amd64", "aarch64": "arm64"}

# The licences of what the agent packages carry, by the file name they have
# in the repository's own ``licenses/``: RustDesk's, and the notice of the Go
# modules compiled into the two Go programs.
CARRIED_LICENSES = ("rustdesk.txt", "go_notices.txt")
# The Linux packages also carry RustDesk's display library.
LINUX_CARRIED_LICENSES = CARRIED_LICENSES + ("libdrmtap.txt",)

# What each packaging format calls the machine, mapped to what the interpreter
# release calls it. 32-bit ARM is not on the list: no interpreter is published
# for it here, and it is not a machine this project ships to.
MACHINE_NAMES = {
    "amd64": "x86_64",
    "x86_64": "x86_64",
    "x64": "x86_64",
    "arm64": "aarch64",
    "aarch64": "aarch64",
}
DEBIAN_ARCHITECTURES = {"x86_64": "amd64", "aarch64": "arm64"}
RPM_ARCHITECTURES = {"x86_64": "x86_64", "aarch64": "aarch64"}
# Arch Linux is x86-64 only.
ARCH_ARCHITECTURES = {"x86_64": "x86_64"}

# What the interpreter carries to install with, which the package drops: the
# agent is copied into the tree, and an installed package is replaced whole.
INTERPRETER_INSTALLER = ("pip", "ensurepip", "setuptools", "pkg_resources")

# What the interpreter carries for building extensions, for reading its manual
# and for drawing in a terminal, as patterns under its root.
INTERPRETER_UNUSED = (
    "include",
    "share",
    "bin/pydoc*",
    "bin/python*-config",
    "lib/pkgconfig",
    "lib/thread*",
    "lib/python*/config-*",
    "lib/python*/pydoc_data",
)

# What the bytecode pass leaves alone: the standard library's own test suites
# hold files that are deliberately unparseable, and nothing on a device
# imports them.
BYTECODE_EXCLUDED = r"/(test|tests|idle_test)/"

# What every maintainer script runs over the prefix, given the paths its
# package manager tracks. Configuration, state and logs live under roots it
# never names.
PRUNE_UNTRACKED = """# Everything under the package's own prefix that the package did not install,
# and the directories that leaves empty. The tracked paths are read on
# standard input, and an empty list removes nothing.
prune_untracked() {
    prefix="$1"
    [ -d "$prefix" ] || return 0
    tracked="$(mktemp)" || return 0
    LC_ALL=C sort >"$tracked"
    if [ ! -s "$tracked" ]; then
        rm -f "$tracked"
        return 0
    fi
    found="$(mktemp)" || { rm -f "$tracked"; return 0; }
    find "$prefix" ! -type d -print | LC_ALL=C sort >"$found"
    LC_ALL=C comm -23 "$found" "$tracked" | while IFS= read -r path; do
        case "$path" in "$prefix"/*) rm -f "$path" ;; esac
    done
    find "$prefix" -type d -print | LC_ALL=C sort >"$found"
    LC_ALL=C comm -23 "$found" "$tracked" | LC_ALL=C sort -r |
        while IFS= read -r path; do
            case "$path" in "$prefix"/*) rmdir "$path" 2>/dev/null || true ;; esac
        done
    rm -f "$tracked" "$found"
}
"""


def version() -> str:
    """The version declared in the agent's pyproject.

    Returns:
        The version string.

    Raises:
        SystemExit: When the pyproject declares none.
    """
    for line in (
        (AGENT_ROOT / "pyproject.toml").read_text(encoding="utf-8").splitlines()
    ):
        if line.startswith("version = "):
            return line.split('"')[1]
    raise SystemExit("no version in agent/pyproject.toml")


def machine_name(architecture: str) -> str:
    """What the interpreter releases call a machine.

    Args:
        architecture: The architecture, named however a packaging format
            names it.

    Returns:
        The interpreter release's own name for it.

    Raises:
        SystemExit: When it is not a machine the agent is published for.
    """
    name = MACHINE_NAMES.get(architecture)
    if name is None:
        raise SystemExit(
            f"the agent is published for {', '.join(sorted(set(MACHINE_NAMES)))}, "
            f"not {architecture}"
        )
    return name


def stage_agent_tree(parent: Path, package_version: str) -> Path:
    """Copy the agent package into a tree and stamp its version into it.

    No packaging format installs a ``.dist-info`` for the agent, so
    ``importlib.metadata`` cannot answer for a packaged one; the hub compares
    the stamped value against its own. The edition the build was asked for
    is stamped beside it, and the UTC time of this staging, which tells two
    builds of one version apart.

    Args:
        parent: The directory the ``neutrino_agent`` package belongs in.
        package_version: The version being packaged.

    Returns:
        The copied package directory.

    Raises:
        SystemExit: When ``NEUTRINO_EDITION`` names no edition.
    """
    package_dir = parent / "neutrino_agent"
    parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        AGENT_ROOT / "neutrino_agent",
        package_dir,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    built_at = datetime.now(timezone.utc).strftime(BUILT_AT_FORMAT)
    (package_dir / "_version.py").write_text(
        '"""Written by the packaging build. Do not edit."""\n\n'
        f'AGENT_VERSION = "{package_version}"\n'
        f'AGENT_BUILT_AT = "{built_at}"\n'
        f'EDITION = "{edition_build.build_edition()}"\n',
        encoding="utf-8",
    )

    # Whatever umask the build ran under does not belong in a package.
    for path in package_dir.rglob("*"):
        path.chmod(0o755 if path.is_dir() else 0o644)
    return package_dir


def stage_linux_interpreter(staged_python: Path, architecture: str) -> None:
    """Unpack the pinned interpreter into a Linux package tree.

    Args:
        staged_python: Where the interpreter belongs in the tree.
        architecture: The architecture, named however the format names it.

    Raises:
        SystemExit: When there is no build for the machine, or what arrived is
            not what was pinned.
    """
    name = machine_name(architecture)
    if name not in PYTHON_SHA256:
        raise SystemExit(
            f"no interpreter build pinned for {architecture}; there is one for: "
            f"{', '.join(sorted(PYTHON_SHA256))}"
        )
    url = PYTHON_URL.format(build=PYTHON_BUILD, version=PYTHON_VERSION, machine=name)
    payload = fetch(url, PYTHON_SHA256[name], "the interpreter")

    staged_python.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as workdir:
        archive = Path(workdir) / "python.tar.gz"
        archive.write_bytes(payload)
        with tarfile.open(archive) as bundle:
            # `filter` arrived in 3.12 and the build container may be older;
            # this archive is pinned by hash, so its members are known.
            if hasattr(tarfile, "data_filter"):
                bundle.extractall(workdir, filter="data")
            else:
                bundle.extractall(workdir)
        (Path(workdir) / "python").rename(staged_python)
    trim_interpreter(staged_python)


def stage_rustdesk(tree: Path, architecture: str, kind: str) -> None:
    """Unpack the pinned RustDesk host into a Linux package tree.

    The upstream package is fetched and opened here, and only its host
    directory is carried: the binary, its libraries and its data, under
    :data:`VENDOR_PREFIX`, with the display library beside the libraries.
    Nothing on PATH names it and no unit runs it: the agent registers it when
    the hub's Remote desktop switch is on.

    Args:
        tree: The staging directory standing in for the filesystem root.
        architecture: The architecture, named however the format names it.
        kind: ``deb``, ``rpm`` or ``pkg``, which says how the asset is opened.

    Raises:
        SystemExit: When there is no asset pinned for the machine, when what
            arrived is not what was pinned, or when it carries no host or no
            display library.
    """
    machine = machine_name(architecture)
    asset = RUSTDESK_ASSETS.get((kind, machine))
    if asset is None:
        raise SystemExit(
            f"no RustDesk {kind} pinned for {architecture}; there is one for: "
            f"{', '.join(sorted(name for k, name in RUSTDESK_ASSETS if k == kind))}"
        )
    suffix, digest = asset
    url = RUSTDESK_URL.format(version=RUSTDESK_VERSION, suffix=suffix)
    downloaded = fetch(url, digest, "the RustDesk host")

    staged = tree / str(RUSTDESK_VENDOR_DIR).lstrip("/")
    with tempfile.TemporaryDirectory() as workdir:
        root = Path(workdir)
        package = root / f"rustdesk{suffix}"
        package.write_bytes(downloaded)
        opened = root / "opened"
        opened.mkdir()
        _unpack_package(package, opened, kind)
        carried = opened / RUSTDESK_UPSTREAM_DIR
        if not (carried / RUSTDESK_BINARY_NAME).is_file():
            raise SystemExit(
                f"{url} carries no {RUSTDESK_UPSTREAM_DIR}/{RUSTDESK_BINARY_NAME}"
            )
        library = opened / RUSTDESK_UPSTREAM_DRM_LIBRARY
        if not library.is_file():
            raise SystemExit(f"{url} carries no {RUSTDESK_UPSTREAM_DRM_LIBRARY}")
        staged.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(carried, staged)
        shutil.copyfile(library, staged / RUSTDESK_DRM_LIBRARY)


def go_target(system: str, architecture: str) -> str:
    """The Go target one package's programs are built for.

    Args:
        system: ``linux``, ``windows`` or ``darwin``.
        architecture: The architecture, named however a packaging format
            names it.

    Returns:
        The target, ``linux-amd64`` and the like.

    Raises:
        SystemExit: When the machine is not one the agent is published for,
            or the release builds no Go programs for the target.
    """
    target = f"{system}-{GO_ARCHITECTURES[machine_name(architecture)]}"
    target_parts(target)
    return target


def go_programs(target: str) -> list:
    """The Go programs one target's package carries, each checked to be there.

    Args:
        target: The Go target, ``linux-amd64`` and the like.

    Returns:
        The paths of ``neutrino_transport`` and ``neutrino_ssh_server``,
        ``.exe`` on Windows, under :data:`GO_PROGRAMS_ROOT`.

    Raises:
        SystemExit: Naming every program that is not there.
    """
    _, _, extension = target_parts(target)
    directory = GO_PROGRAMS_ROOT / target
    paths = [directory / f"{name}{extension}" for name in GO_PROGRAM_NAMES]
    missing = [str(path) for path in paths if not path.is_file()]
    if missing:
        raise SystemExit(
            f"the agent's package carries the Go programs of {target}, and "
            f"these are missing: {', '.join(missing)}; build them with "
            f"packaging/build/build_transport.py and build_ssh_server.py"
        )
    return paths


def stage_go_programs(destination: Path, programs: list) -> None:
    """Copy the Go programs into the program directory's ``bin``, executable.

    Args:
        destination: The ``bin`` directory in the package tree.
        programs: What :func:`go_programs` returned.
    """
    destination.mkdir(parents=True, exist_ok=True)
    destination.chmod(0o755)
    for source in programs:
        target = destination / source.name
        shutil.copyfile(source, target)
        target.chmod(0o755)


def stage_licenses(tree: Path) -> None:
    """Copy the licences of what the package carries into the tree.

    Args:
        tree: The staging directory standing in for the filesystem root.

    Raises:
        SystemExit: When a licence the package owes is not in the checkout.
    """
    destination = tree / "usr/share/doc" / PACKAGE_NAME / "licenses"
    destination.mkdir(parents=True, exist_ok=True)
    for name in LINUX_CARRIED_LICENSES:
        source = REPO_ROOT / "licenses" / name
        if not source.is_file():
            raise SystemExit(
                f"the package carries {name} and there is none at {source}"
            )
        shutil.copyfile(source, destination / name)
        (destination / name).chmod(0o644)


def require_glibc_floor(tree: Path) -> None:
    """Refuse a package tree that needs a newer glibc than the floor.

    Args:
        tree: The staging directory standing in for the filesystem root.

    Raises:
        SystemExit: When a file in the tree names a glibc version above
            :data:`PACKAGING_GLIBC_FLOOR`.
    """
    floor = tuple(int(part) for part in PACKAGING_GLIBC_FLOOR.split("."))
    above = []
    for path in sorted(tree.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        needed = _glibc_needed(path)
        if needed > floor:
            version = ".".join(str(part) for part in needed)
            above.append(f"  {path.relative_to(tree)} needs GLIBC_{version}")
    if above:
        listed = "\n".join(above)
        raise SystemExit(
            f"the package installs on glibc {PACKAGING_GLIBC_FLOOR} and up, "
            f"and these need newer:\n{listed}"
        )


def _glibc_needed(path: Path) -> tuple:
    """The highest glibc version one file names.

    Args:
        path: The file to read.

    Returns:
        The version as ``(major, minor)``, empty when the file is not an ELF
        or names no glibc version at all.

    Raises:
        SystemExit: When readelf cannot read an ELF file.
    """
    with path.open("rb") as handle:
        if handle.read(4) != b"\x7fELF":
            return ()
    result = subprocess.run(
        ["readelf", "--wide", "-V", str(path)], capture_output=True, text=True
    )
    if result.returncode != 0:
        raise SystemExit(f"readelf could not read {path}: {result.stderr.strip()}")
    found = [
        (int(major), int(minor))
        for major, minor in GLIBC_VERSION.findall(result.stdout)
    ]
    return max(found, default=())


def trim_interpreter(staged_python: Path) -> None:
    """Take out of a staged interpreter what no package needs.

    Tkinter draws no window here, and its libraries carry the rpath of the
    machine the interpreter was built on, which rpmbuild rejects outright.
    ``_dbm`` links Berkeley DB 6, which is under the AGPL; nothing in the
    agent opens a dbm file, and ``dbm.open`` uses the modules left.

    Args:
        staged_python: The interpreter tree as staged.
    """
    library = staged_python / "lib"
    for pattern in ("libtcl*.so*", "libtk*.so*", "tcl*", "tk*", "Tix*", "itcl*"):
        for path in library.glob(pattern):
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
    for pattern in ("tkinter", "turtledemo", "idlelib"):
        for path in library.rglob(pattern):
            shutil.rmtree(path, ignore_errors=True)
    for path in library.rglob("_tkinter*.so"):
        path.unlink(missing_ok=True)
    for path in library.rglob("_dbm*.so"):
        path.unlink(missing_ok=True)

    # The interpreter is linked statically, which `readelf -d bin/python3`
    # states by naming no libpython. The shared build beside it is 30 MB that
    # only an embedder loads, and nothing in the package embeds one.
    for path in library.glob("libpython*.so*"):
        path.unlink(missing_ok=True)

    for parent in (*library.glob("python*"), *library.glob("python*/site-packages")):
        for path in parent.iterdir():
            # A dist-info directory carries the version in its name.
            if path.name.split("-")[0] not in INTERPRETER_INSTALLER:
                continue
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)

    for name in ("idle3", f"idle{PYTHON_VERSION[:4]}", "2to3"):
        (staged_python / "bin" / name).unlink(missing_ok=True)
    for path in (staged_python / "bin").glob("pip*"):
        path.unlink(missing_ok=True)
    for pattern in INTERPRETER_UNUSED:
        for path in staged_python.glob(pattern):
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()


def compile_bytecode(staged_python: Path, install_python: Path) -> None:
    """Compile the carried interpreter's tree so the package ships its bytecode.

    A ``.pyc`` the interpreter writes after the install is in no package's
    file list, and a directory a later version drops cannot be removed over
    one. Compiled here, every one of them is a file the package manager
    installs and replaces.

    Args:
        staged_python: The interpreter tree as staged.
        install_python: Where that tree is installed, which is the path
            recorded in the bytecode.

    Raises:
        SystemExit: When the interpreter cannot compile its own tree.
    """
    result = subprocess.run(
        [
            str(staged_python / "bin" / "python3"),
            "-m",
            "compileall",
            "-q",
            "-f",
            # The package manager sets its own mtimes, and a timestamp
            # validated .pyc would be rejected and written again at runtime.
            "--invalidation-mode",
            "unchecked-hash",
            "-x",
            BYTECODE_EXCLUDED,
            "-d",
            str(install_python / "lib"),
            str(staged_python / "lib"),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(
            f"compiling {staged_python} failed:\n"
            f"{(result.stderr or result.stdout).strip()}"
        )


def strip_build_paths(staged_python: Path, tree: Path) -> None:
    """Point everything inside the staged interpreter at its installed path.

    pip writes the staging path into the console scripts and the pkg-config
    files it generates. Left alone, every one of them would name a directory
    that exists only on the build machine.

    Args:
        staged_python: The interpreter tree as staged.
        tree: The staging root, which is the prefix to remove.
    """
    staged_prefix = str(tree)
    for path in staged_python.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if staged_prefix not in text:
            continue
        path.write_text(text.replace(staged_prefix, ""), encoding="utf-8")


def site_packages_of(staged_python: Path) -> Path:
    """The staged interpreter's site-packages directory.

    Args:
        staged_python: The interpreter tree as staged.

    Returns:
        The directory third-party packages live in.

    Raises:
        SystemExit: When the tree has none, which means it was not unpacked.
    """
    found = sorted((staged_python / "lib").glob("python*/site-packages"))
    if not found:
        raise SystemExit(f"no site-packages under {staged_python}")
    return found[0]


def fetch(url: str, digest: str, what: str) -> bytes:
    """Download one pinned file and check it against its hash.

    Args:
        url: Where it lives.
        digest: The pinned SHA-256.
        what: The component, for the messages.

    Returns:
        The file's bytes.

    Raises:
        SystemExit: When what arrived is not what was pinned.
        OSError: When the download fails, after its retries on a 5xx or a timeout.
    """
    name = url.rsplit("/", 1)[-1]
    print(f"  fetching {name}")
    payload = download.read_url(url, timeout=600, what=name)
    arrived = hashlib.sha256(payload).hexdigest()
    if arrived != digest:
        raise SystemExit(
            f"{what} at {url} hashes to {arrived}, not the pinned {digest}"
        )
    return payload


def run(command: list) -> None:
    """Run a build step, failing loudly.

    Args:
        command: The argument vector.

    Raises:
        SystemExit: If the command fails.
    """
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(
            f"{' '.join(command[:3])} failed:\n"
            f"{(result.stderr or result.stdout).strip()}"
        )


def write(path: Path, text: str, *, is_executable: bool = False) -> None:
    """Write one file into a tree, creating its parents.

    Args:
        path: Where to write.
        text: What to write.
        is_executable: Whether to mark it 0755.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755 if is_executable else 0o644)


def _unpack_package(package: Path, into: Path, kind: str) -> None:
    """Open one downloaded package with the tooling its format needs.

    Args:
        package: The file on disk.
        into: The directory its payload belongs in.
        kind: ``deb``, ``rpm`` or ``pkg``.

    Raises:
        SystemExit: When the tooling is absent or refuses.
    """
    if kind == "deb":
        _run_tool(["dpkg-deb", "-x", str(package), str(into)], into)
        return
    if kind == "pkg":
        _run_tool(
            [
                "bsdtar",
                "-xf",
                str(package),
                "-C",
                str(into),
                RUSTDESK_UPSTREAM_DIR,
                str(Path(RUSTDESK_UPSTREAM_DRM_LIBRARY).parent),
            ],
            into,
        )
        return
    payload_stream = package.parent / f"{package.name}.cpio"
    with open(payload_stream, "wb") as target:
        _run_tool(["rpm2cpio", str(package)], into, stdout=target)
    with open(payload_stream, "rb") as source:
        _run_tool(["cpio", "-idm", "--quiet"], into, stdin=source)


def _run_tool(command: list, cwd: Path, **streams) -> None:
    """Run one extraction tool, or say which one is not there.

    Args:
        command: The command and its arguments.
        cwd: The directory to run it in.
        **streams: Standard input and output to hand it.

    Raises:
        SystemExit: When the tool is absent or refuses.
    """
    try:
        result = subprocess.run(
            command, cwd=str(cwd), stderr=subprocess.PIPE, **streams
        )
    except OSError as error:
        raise SystemExit(f"{command[0]} is needed to open the package: {error}")
    if result.returncode != 0:
        printed = (result.stderr or b"").decode("utf-8", "replace").strip()
        raise SystemExit(f"{command[0]} exited {result.returncode}: {printed}")
