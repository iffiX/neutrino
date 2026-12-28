"""NetBird's engine program for the phone app, built from its pinned source.

    python3 packaging/build/build_core_netbird.py

Runs on: Linux or macOS. With the program already in the cores cache it
needs nothing else; building it needs Go on the path and ``ANDROID_HOME``
and ``ANDROID_NDK_HOME`` set.

NetBird publishes no client for phones that runs outside its own app, so
the app carries one compiled here: ``third_party/netbird/android/``, a Go
program over ``client/android`` of the pinned release, which takes the TUN
device the app hands it over a unix socket
(``client/android/engine/``). The program is built inside the unpacked
NetBird tree, as a package of NetBird's module, so NetBird's own
``replace`` directives hold; NetBird's ``go.mod`` gets a ``require`` and a
``replace`` of the shared engine module. Android lets an app execute a file
only from its native library directory, so the program is named
``libnetbird.so`` and lands in ``client/android/app/src/main/jniLibs/<abi>/``,
one per machine the app ships (arm64-v8a for phones, x86_64 for the
emulator), built with cgo against the NDK and loadable on phones with 16 KB
pages. The source archive is checked against its SHA-256 and the commit its
header names before anything is built, and the program's own tests run on
the host first. Each machine's program is cached under
``~/.cache/neutrino/cores/netbird-<commit>-<abi>-<recipe>/``, the recipe
being the digest of this file, the program's sources and the engine
module's. ``--cache-key`` prints those names and builds nothing.

Not pure: downloads, unpacks and compiles.
"""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packaging"))
from shared import cores_cache  # noqa: E402
from shared import download  # noqa: E402
from shared import go_build  # noqa: E402

# --- the pinned source ---
# The same archive build_sources.py puts in the release's upstream_sources/.
NETBIRD_MOBILE_TAG = "v0.78.1"
NETBIRD_MOBILE_COMMIT = "23a1487c26c5f00353c046bc818069189650dbfb"  # scan: allow
NETBIRD_MOBILE_ARCHIVE_URL = (
    "https://github.com/netbirdio/netbird/archive/refs/tags/v0.78.1.tar.gz"
)
NETBIRD_MOBILE_ARCHIVE_SHA256 = (
    "2adde8bbd77ea595b5f50174be10574466f1c07fc9fbf827024245aec2f4dabc"  # scan: allow
)

# --- the build ---
NETBIRD_MOBILE_PROGRAM_DIR = REPO_ROOT / "third_party" / "netbird" / "android"
ENGINE_MODULE_PATH = "github.com/iffiX/neutrino/client/android/engine"
ENGINE_MODULE_DIR = REPO_ROOT / "client" / "android" / "engine"
# Where the program's package sits inside the NetBird tree.
NETBIRD_MOBILE_PACKAGE_DIR = "neutrinoengine"
# Each ABI the app ships, with its GOARCH and the NDK's compiler prefix.
NETBIRD_MOBILE_ABIS = {
    "arm64-v8a": ("arm64", "aarch64-linux-android"),
    "x86_64": ("amd64", "x86_64-linux-android"),
}
NETBIRD_MOBILE_ANDROID_API = "26"
NETBIRD_MOBILE_PROGRAM = "libnetbird.so"
# Where WireGuard's control sockets live inside the app's own directory.
NETBIRD_MOBILE_SOCKET_DIR = "/data/data/io.github.iffix.neutrino/cache/wireguard"
# NetBird's exec workaround reaches into the standard library by linkname,
# which `-checklinkname=0` allows; the program loads on phones with 16 KB
# pages.
NETBIRD_MOBILE_LDFLAGS = (
    "-s -w -checklinkname=0 -extldflags=-Wl,-z,max-page-size=16384 "
    f"-X golang.zx2c4.com/wireguard/ipc.socketDirectory={NETBIRD_MOBILE_SOCKET_DIR} "
    f"-X github.com/netbirdio/netbird/version.version={NETBIRD_MOBILE_TAG[1:]}"
)
NETBIRD_MOBILE_RECIPE = cores_cache.recipe(
    Path(__file__).resolve(),
    *sorted(NETBIRD_MOBILE_PROGRAM_DIR.glob("*.go")),
    *sorted(ENGINE_MODULE_DIR.glob("*.go")),
    ENGINE_MODULE_DIR / "go.mod",
)
NETBIRD_MOBILE_OUTPUT = (
    REPO_ROOT / "client" / "android" / "app" / "src" / "main" / "jniLibs"
)


def fetch_source(work_dir: Path) -> Path:
    """Download the pinned archive, check it, and unpack it.

    Args:
        work_dir: Where the archive and the tree go.

    Returns:
        The root of the unpacked tree.

    Raises:
        SystemExit: When the archive is not the one pinned.
        OSError: When the download fails, after its retries on a 5xx or a
            timeout.
    """
    archive = work_dir / "netbird.tar.gz"
    if not archive.exists():
        print(f"downloading {NETBIRD_MOBILE_ARCHIVE_URL}")
        archive.write_bytes(
            download.read_url(NETBIRD_MOBILE_ARCHIVE_URL, timeout=600, what=archive.name)
        )
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != NETBIRD_MOBILE_ARCHIVE_SHA256:
        archive.unlink()
        raise SystemExit(f"netbird archive sha256 {digest} is not the pinned one")
    with tarfile.open(archive) as tar:
        commit = tar.pax_headers.get("comment", "")
        if commit != NETBIRD_MOBILE_COMMIT:
            raise SystemExit(f"netbird archive names commit {commit!r}")
        root = work_dir / tar.getmembers()[0].name.split("/")[0]
        if not root.exists():
            # The archive's sha256 is pinned.
            tar.extractall(work_dir, filter="fully_trusted")  # nosec B202
    return root


def build(source: Path, output: Path) -> None:
    """Put the program into the NetBird tree, test it, and build it for every ABI.

    Args:
        source: The unpacked NetBird tree.
        output: The ``jniLibs``-shaped directory to fill, one directory per ABI.

    Raises:
        SystemExit: When a step fails.
    """
    program = go_build.require_go()
    package = source / NETBIRD_MOBILE_PACKAGE_DIR
    if package.exists():
        shutil.rmtree(package)
    package.mkdir()
    for path in NETBIRD_MOBILE_PROGRAM_DIR.glob("*.go"):
        shutil.copy2(path, package / path.name)
    environment = dict(os.environ, GOTOOLCHAIN="local", GOFLAGS="-mod=mod")
    _run(
        [
            program,
            "mod",
            "edit",
            f"-require={ENGINE_MODULE_PATH}@v0.0.0",
            f"-replace={ENGINE_MODULE_PATH}={ENGINE_MODULE_DIR}",
        ],
        source,
        environment,
    )
    _run([program, "test", f"./{NETBIRD_MOBILE_PACKAGE_DIR}"], source, environment)
    for abi, (goarch, prefix) in NETBIRD_MOBILE_ABIS.items():
        destination = output / abi / NETBIRD_MOBILE_PROGRAM
        destination.parent.mkdir(parents=True, exist_ok=True)
        compiler = _ndk_bin() / f"{prefix}{NETBIRD_MOBILE_ANDROID_API}-clang"
        target = dict(
            environment,
            GOOS="android",
            GOARCH=goarch,
            CGO_ENABLED="1",
            CC=str(compiler),
        )
        _run([program, "vet", f"./{NETBIRD_MOBILE_PACKAGE_DIR}"], source, target)
        _run(
            [
                program,
                "build",
                "-trimpath",
                "-ldflags",
                NETBIRD_MOBILE_LDFLAGS,
                "-o",
                str(destination),
                f"./{NETBIRD_MOBILE_PACKAGE_DIR}",
            ],
            source,
            target,
        )


def main() -> int:
    """Build the program, or take it from the cache, and copy it into the app.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--output",
        default=str(NETBIRD_MOBILE_OUTPUT),
        help="the jniLibs directory to fill",
    )
    parser.add_argument(
        "--work-dir", default="", help="where the source is unpacked; a temporary one"
    )
    parser.add_argument(
        "--rebuild", action="store_true", help="build even when the cache has it"
    )
    parser.add_argument(
        "--cache-key", action="store_true", help="print the cache names and stop"
    )
    arguments = parser.parse_args()
    caches = {
        abi: cores_cache.cache_dir(
            "netbird", NETBIRD_MOBILE_COMMIT, abi, NETBIRD_MOBILE_RECIPE
        )
        for abi in NETBIRD_MOBILE_ABIS
    }
    if arguments.cache_key:
        print(" ".join(path.name for path in caches.values()))
        return 0
    if arguments.rebuild or not all(map(cores_cache.is_cached, caches.values())):
        _check_tools()
        started = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="build_core_netbird_") as scratch:
            work_dir = Path(arguments.work_dir or scratch)
            work_dir.mkdir(parents=True, exist_ok=True)
            source = fetch_source(work_dir)
            built = Path(scratch) / "built"
            build(source, built)
            for abi, cached in caches.items():
                cores_cache.store(built / abi, cached)
        print(
            f"netbird {NETBIRD_MOBILE_TAG} ({NETBIRD_MOBILE_COMMIT[:12]}) "
            f"built in {time.monotonic() - started:.0f}s"
        )
    else:
        print(f"netbird {NETBIRD_MOBILE_TAG} from the cache")
    for abi, cached in caches.items():
        cores_cache.install(cached, Path(arguments.output).resolve() / abi)
    return 0


def _ndk_bin() -> Path:
    """The NDK's compiler directory.

    Returns:
        Its path.

    Raises:
        SystemExit: When the NDK holds none.
    """
    prebuilt = Path(os.environ["ANDROID_NDK_HOME"]) / "toolchains" / "llvm" / "prebuilt"
    for directory in sorted(prebuilt.glob("*/bin")):
        return directory
    raise SystemExit(f"no compiler under {prebuilt}")


def _run(command: list, cwd: Path, environment: dict) -> None:
    """Run one build step in the NetBird tree, failing the build on an error.

    Raises:
        SystemExit: When the step fails.
    """
    print(" ".join(command))
    result = subprocess.run(command, cwd=cwd, env=environment, check=False)
    if result.returncode != 0:
        raise SystemExit(f"{command[1]} exited {result.returncode}")


def _check_tools() -> None:
    """Refuse to build without the tools the build runs.

    Raises:
        SystemExit: When a tool or an Android variable is missing.
    """
    go_build.require_go()
    for variable in ("ANDROID_HOME", "ANDROID_NDK_HOME"):
        if not os.environ.get(variable):
            raise SystemExit(f"{variable} is needed to build NetBird and is not set")


if __name__ == "__main__":
    sys.exit(main())
