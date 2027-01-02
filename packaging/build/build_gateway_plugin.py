"""Build the AI gateway's plugins for one target.

    python3 packaging/build/build_gateway_plugin.py --target linux-amd64 --output-dir dist/
    python3 packaging/build/build_gateway_plugin.py --target linux-amd64 \
        --command neutrino_schema_guard --output-dir build/plugins/

Runs on: with the pinned Go on the path, Linux on x86-64 or arm64 for the
Linux and Windows targets, and a Mac with the Xcode command line tools for the
macOS targets, since a library that links Apple's frameworks needs Apple's SDK.
Each plugin is a shared library the released gateway loads, so it is built with
cgo. Linux and Windows take the C compiler of the pinned Zig release, whose
wheel is checked against its SHA-256 and unpacked once under
``~/.cache/neutrino/zig/``, and macOS the Mac's own ``clang``. The plugins are
the rows of ``CLIPROXYAPI_PLUGINS``, or the one command folder ``--command``
names. Each library has the packages' version stamped and lands in
``dist/go/<target>/plugins/``, where every hub package build of that target
takes it from. A Linux library that needs a newer glibc than its target names
is refused.

The macOS amd64 libraries are built by a copy of the pinned Go with
``build_gateway_plugin.patch`` applied, made once under
``~/.cache/neutrino/go_plugins/``. Its runtime takes a thread slot of its own,
and a library that reads the gateway's is refused.

Not pure: downloads, unpacks and compiles.
"""

import argparse
import hashlib
import io
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packaging"))
sys.path.insert(0, str(REPO_ROOT / "hub"))
from shared import download, edition_build, go_build  # noqa: E402
from shared.constants import (  # noqa: E402
    PACKAGING_GO_TARGETS,
    PACKAGING_GO_VERSION,
    PACKAGING_ZIG_TARGETS,
    PACKAGING_ZIG_VERSION,
    PACKAGING_ZIG_WHEELS,
)
from neutrino_hub.modules.cliproxyapi.constants import (  # noqa: E402
    CLIPROXYAPI_PLUGIN_DIR_NAME,
    CLIPROXYAPI_PLUGIN_SUFFIXES,
)
from neutrino_hub.modules.cliproxyapi.plugins import CLIPROXYAPI_PLUGINS  # noqa: E402

PLUGIN_MODULE = REPO_ROOT / "third_party" / "cliproxyapi"
PLUGIN_VERSION_NAME = (
    "github.com/iffiX/neutrino/third_party/cliproxyapi/registration.Version"
)
ZIG_CACHE = Path.home() / ".cache" / "neutrino" / "zig"
ZIG_FETCH_TIMEOUT_S = 600
# Clang's remark on the build machine's own GCC, which a build with Zig's own
# headers takes nothing from. cgo turns each remark into an error.
ZIG_FLAGS = "-Wno-gcc-install-dir-libstdcxx"
# What Zig's linker is told beside Go's own -s and -w: no debug sections from
# the C library parts it compiles.
ZIG_LINKER_FLAGS = "-extldflags=-s"
# What Apple's clang calls each machine, and the oldest macOS the libraries run
# on, the one the Go toolchain names.
CLANG_MACHINES = {"amd64": "x86_64", "arm64": "arm64"}
CLANG_FLAGS = "-mmacosx-version-min=13.0"
# The target whose Go is patched, and the patch.
PATCHED_GO_TARGET = "darwin-amd64"
GO_PATCH = Path(__file__).resolve().with_suffix(".patch")
GO_PATCH_CACHE = Path.home() / ".cache" / "neutrino" / "go_plugins"
# The programs of the Go toolchain the patch changes.
GO_PATCHED_COMMANDS = ("cmd/compile", "cmd/asm")
# A move between a register and the thread slot every other Go program of
# macOS amd64 uses, %gs:0x30.
GO_SHARED_SLOT = re.compile(rb"\x65[\x48\x4c][\x89\x8b][\x04-\x3c]\x25\x30\x00\x00\x00")
# A glibc version as an ELF file's version section spells it.
GLIBC_SYMBOL_VERSION = re.compile(rb"GLIBC_(\d+)\.(\d+)(?:\.\d+)?\0")


def main() -> int:
    """Build the plugins for the targets asked.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    edition_build.add_edition_argument(parser)
    parser.add_argument(
        "--target", choices=PACKAGING_GO_TARGETS, required=True, help="the target"
    )
    parser.add_argument(
        "--command",
        default="",
        help="one command folder of third_party/cliproxyapi/cmd/; "
        "the table's plugins without it",
    )
    parser.add_argument(
        "--output-dir", default="dist", help="the build's output directory"
    )
    arguments = parser.parse_args()
    edition_build.require_edition_tree(arguments.edition)
    commands = [arguments.command] if arguments.command else plugin_commands()
    for command in commands:
        built = build(command, arguments.target, Path(arguments.output_dir))
        print(f"{arguments.target}: {built} ({built.stat().st_size} bytes)")
    return 0


def plugin_commands() -> list:
    """The command folder of every plugin the packages carry.

    Returns:
        Folder names under ``third_party/cliproxyapi/cmd/``.
    """
    return [plugin.command for plugin in CLIPROXYAPI_PLUGINS]


def build(command: str, target: str, output_dir: Path) -> Path:
    """Build one plugin's library for one target.

    Args:
        command: The folder under ``third_party/cliproxyapi/cmd/``.
        target: One of :data:`PACKAGING_GO_TARGETS`.
        output_dir: The build's output directory; the library lands in
            ``<output_dir>/go/<target>/plugins/``.

    Returns:
        The library written.

    Raises:
        SystemExit: When there is no such folder, the toolchain is missing,
            the build fails, or the library needs a newer glibc or reads the
            gateway's thread slot.
    """
    if not (PLUGIN_MODULE / "cmd" / command / "main.go").is_file():
        raise SystemExit(f"third_party/cliproxyapi/cmd/{command} holds no command")
    program = go_build.require_go()
    goos, goarch, _extension = go_build.target_parts(target)
    library = command.replace("_", "-") + CLIPROXYAPI_PLUGIN_SUFFIXES[goos]
    destination = output_dir / "go" / target / CLIPROXYAPI_PLUGIN_DIR_NAME / library
    destination.parent.mkdir(parents=True, exist_ok=True)
    environment = dict(
        os.environ,
        CGO_ENABLED="1",
        CC=c_compiler(target),
        # cgo's own flags without the debug information they ask for.
        CGO_CFLAGS="-O2",
        GOOS=goos,
        GOARCH=goarch,
        GOTOOLCHAIN="local",
        GOFLAGS="-mod=readonly",
    )
    if target == PATCHED_GO_TARGET:
        program = str(patched_go(program))
        environment["GOCACHE"] = str(Path(program).parents[2] / "build_cache")
        environment.pop("GOROOT", None)
    linker_flags = f"-s -w -X {PLUGIN_VERSION_NAME}={go_build.package_version()}"
    if goos != "darwin":
        linker_flags += f" {ZIG_LINKER_FLAGS}"
    with tempfile.TemporaryDirectory() as workdir:
        # The build writes a C header beside the library.
        built = Path(workdir) / library
        arguments = [
            program,
            "build",
            "-trimpath",
            "-buildmode=c-shared",
            "-ldflags",
            linker_flags,
            "-o",
            str(built),
            f"./cmd/{command}",
        ]
        print(" ".join(arguments))
        result = subprocess.run(
            arguments, cwd=PLUGIN_MODULE, env=environment, check=False
        )
        if result.returncode != 0:
            raise SystemExit(
                f"go build of {command} for {target} exited {result.returncode}"
            )
        if goos == "linux":
            require_glibc(built, target)
        if target == PATCHED_GO_TARGET:
            require_own_slot(built)
        shutil.copyfile(built, destination)
    destination.chmod(0o755)
    return destination


def c_compiler(target: str) -> str:
    """The C compiler one target's libraries are built and linked with.

    Args:
        target: One of :data:`PACKAGING_GO_TARGETS`.

    Returns:
        The command line cgo takes as ``CC``.

    Raises:
        SystemExit: On a machine that builds no library for the target, or
            when the Zig that arrived is not the pinned one.
    """
    goos, goarch, _extension = go_build.target_parts(target)
    if goos != "darwin":
        return f"{zig()} cc -target {PACKAGING_ZIG_TARGETS[target]} {ZIG_FLAGS}"
    if sys.platform != "darwin":
        raise SystemExit(f"the {target} plugins are built on a Mac")
    return f"clang -arch {CLANG_MACHINES[goarch]} {CLANG_FLAGS}"


def patched_go(program: str) -> Path:
    """The pinned Go with the patch of the plugins applied, made once.

    Args:
        program: The pinned ``go``.

    Returns:
        The ``go`` of the patched copy.

    Raises:
        SystemExit: When the patch does not apply or its programs do not build.
    """
    digest = hashlib.sha256(GO_PATCH.read_bytes()).hexdigest()[:12]
    directory = GO_PATCH_CACHE / f"{PACKAGING_GO_VERSION}-{digest}"
    patched = directory / "go" / "bin" / "go"
    if patched.is_file():
        return patched
    source = subprocess.run(
        [program, "env", "GOROOT"], capture_output=True, text=True, check=True
    ).stdout.strip()
    GO_PATCH_CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=GO_PATCH_CACHE) as workdir:
        made = Path(workdir) / "made"
        shutil.copytree(source, made / "go", symlinks=True)
        environment = dict(
            os.environ, GOTOOLCHAIN="local", GOCACHE=str(Path(workdir) / "tools")
        )
        environment.pop("GOROOT", None)
        for arguments in (
            ["patch", "-p1", "--input", str(GO_PATCH)],
            [str(made / "go" / "bin" / "go"), "install", *GO_PATCHED_COMMANDS],
        ):
            print(" ".join(arguments))
            result = subprocess.run(
                arguments, cwd=made / "go", env=environment, check=False
            )
            if result.returncode != 0:
                raise SystemExit(f"{arguments[0]} exited {result.returncode}")
        shutil.move(str(made), str(directory))
    return patched


def require_own_slot(library: Path) -> None:
    """Refuse a macOS amd64 library that reads the gateway's thread slot.

    Args:
        library: The built library.

    Raises:
        SystemExit: When it does.
    """
    count = len(GO_SHARED_SLOT.findall(library.read_bytes()))
    if count:
        raise SystemExit(
            f"{library.name} reads the gateway's thread slot {count} times"
        )


def require_glibc(library: Path, target: str) -> None:
    """Refuse a Linux library that needs a newer glibc than its target names.

    Args:
        library: The built library.
        target: One of the Linux targets.

    Raises:
        SystemExit: When it does.
    """
    floor = tuple(int(part) for part in PACKAGING_ZIG_TARGETS[target].split(".")[1:])
    needed = glibc_needed(library)
    if needed > floor:
        raise SystemExit(
            f"{library.name} needs glibc {needed[0]}.{needed[1]}, "
            f"not {floor[0]}.{floor[1]} at most"
        )


def glibc_needed(library: Path) -> tuple:
    """The newest glibc version a library's symbols name.

    Args:
        library: An ELF file.

    Returns:
        ``(major, minor)``, ``(0, 0)`` when it names none.
    """
    found = GLIBC_SYMBOL_VERSION.findall(library.read_bytes())
    return max(((int(major), int(minor)) for major, minor in found), default=(0, 0))


def zig() -> Path:
    """The pinned Zig, fetched and unpacked once.

    Returns:
        The ``zig`` program.

    Raises:
        SystemExit: On a machine with no pinned wheel, or when what arrived is
            not what was pinned.
    """
    machine = platform.machine().lower()
    if not sys.platform.startswith("linux") or machine not in PACKAGING_ZIG_WHEELS:
        raise SystemExit(
            "the Linux and Windows plugins are built on Linux on x86-64 or "
            f"arm64, not {sys.platform} {machine}"
        )
    directory = ZIG_CACHE / f"{PACKAGING_ZIG_VERSION}-{machine}"
    program = directory / "ziglang" / "zig"
    if program.is_file():
        return program
    url, digest = PACKAGING_ZIG_WHEELS[machine]
    print(f"  fetching zig {PACKAGING_ZIG_VERSION}")
    payload = download.read_url(url, timeout=ZIG_FETCH_TIMEOUT_S, what="zig")
    arrived = hashlib.sha256(payload).hexdigest()
    if arrived != digest:
        raise SystemExit(f"{url} hashes to {arrived}, not the pinned {digest}")
    ZIG_CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ZIG_CACHE) as workdir:
        unpacked = Path(workdir) / "unpacked"
        with zipfile.ZipFile(io.BytesIO(payload)) as wheel:
            wheel.extractall(unpacked)
        # zipfile restores no execute bit.
        (unpacked / "ziglang" / "zig").chmod(0o755)
        shutil.move(str(unpacked), str(directory))
    return program


if __name__ == "__main__":
    sys.exit(main())
