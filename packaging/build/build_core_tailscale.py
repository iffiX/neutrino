"""Tailscale's engine program for the phone app, built from its pinned source.

    python3 packaging/build/build_core_tailscale.py

Runs on: Linux or macOS. With the program already in the cores cache it
needs nothing else; building it needs Go on the path and ``ANDROID_HOME``
and ``ANDROID_NDK_HOME`` set.

The app runs Tailscale as a program of its own beside it, not as a library
inside it: ``third_party/tailscale/android/``, a Go program over the pinned
release's engine, takes the TUN device the app hands it over a unix socket.
Android lets an app execute a file only from its native library directory,
so the program is named ``libtailscale.so`` and lands in
``client/android/app/src/main/jniLibs/<abi>/``, one per machine the app
ships (arm64-v8a for phones, x86_64 for the emulator). It is built with cgo
against the NDK: Go links an android/amd64 program only that way, and both
machines are built alike. The source archive is checked against its SHA-256
and the commit its header names, and the program's module takes the
unpacked tree by a ``replace``. The result is cached under
``~/.cache/neutrino/cores/tailscale-<commit>-<abi>-<recipe>/``, the recipe
being the digest of this file and the program's sources. ``--cache-key``
prints those names and builds nothing.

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
TAILSCALE_MOBILE_VERSION = "1.104.5"
TAILSCALE_MOBILE_COMMIT = "73a48057aaf5f60e4f770b398e9b7af576b01dbe"  # scan: allow
TAILSCALE_MOBILE_ARCHIVE_URL = (
    "https://github.com/tailscale/tailscale/archive/refs/tags/v1.104.5.tar.gz"
)
TAILSCALE_MOBILE_ARCHIVE_SHA256 = (
    "0704fa4ce8624463ce421f45f0d20ae8d710b9ee7354eaa1f4a772e9a3cd4ded"  # scan: allow
)

# --- the build ---
TAILSCALE_MOBILE_PROGRAM_DIR = REPO_ROOT / "third_party" / "tailscale" / "android"
TAILSCALE_MOBILE_MODULE = "tailscale.com"
# Each ABI the app ships, with its GOARCH and the NDK's compiler prefix.
TAILSCALE_MOBILE_ABIS = {
    "arm64-v8a": ("arm64", "aarch64-linux-android"),
    "x86_64": ("amd64", "x86_64-linux-android"),
}
TAILSCALE_MOBILE_ANDROID_API = "26"
TAILSCALE_MOBILE_PROGRAM = "libtailscale.so"
# The program loads on phones with 16 KB pages.
TAILSCALE_MOBILE_LDFLAGS = (
    "-s -w -extldflags=-Wl,-z,max-page-size=16384"
    f" -X tailscale.com/version.longStamp={TAILSCALE_MOBILE_VERSION}"
    f" -X tailscale.com/version.shortStamp={TAILSCALE_MOBILE_VERSION}"
)
TAILSCALE_MOBILE_RECIPE = cores_cache.recipe(
    Path(__file__).resolve(),
    *sorted(
        path
        for path in TAILSCALE_MOBILE_PROGRAM_DIR.iterdir()
        if path.suffix == ".go" or path.name in ("go.mod", "go.sum")
    ),
)
TAILSCALE_MOBILE_OUTPUT = (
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
    archive = work_dir / "tailscale.tar.gz"
    if not archive.exists():
        print(f"downloading {TAILSCALE_MOBILE_ARCHIVE_URL}")
        archive.write_bytes(
            download.read_url(
                TAILSCALE_MOBILE_ARCHIVE_URL, timeout=600, what=archive.name
            )
        )
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != TAILSCALE_MOBILE_ARCHIVE_SHA256:
        archive.unlink()
        raise SystemExit(f"tailscale archive sha256 {digest} is not the pinned one")
    with tarfile.open(archive) as tar:
        commit = tar.pax_headers.get("comment", "")
        if commit != TAILSCALE_MOBILE_COMMIT:
            raise SystemExit(f"tailscale archive names commit {commit!r}")
        root = work_dir / tar.getmembers()[0].name.split("/")[0]
        if not root.exists():
            tar.extractall(work_dir, filter="data")
    return root


def build(source: Path, work_dir: Path, output: Path) -> None:
    """Build the program for every ABI.

    Args:
        source: The unpacked Tailscale tree.
        work_dir: Where the program's module is copied to build.
        output: The ``jniLibs``-shaped directory to fill, one directory per ABI.

    Raises:
        SystemExit: When a build fails.
    """
    program = go_build.require_go()
    module = work_dir / "program"
    shutil.copytree(TAILSCALE_MOBILE_PROGRAM_DIR, module)
    environment = dict(os.environ, GOTOOLCHAIN="local", GOFLAGS="-mod=mod")
    edit = [
        program,
        "mod",
        "edit",
        f"-replace={TAILSCALE_MOBILE_MODULE}={source}",
    ]
    subprocess.run(edit, cwd=module, env=environment, check=True)
    for abi, (goarch, prefix) in TAILSCALE_MOBILE_ABIS.items():
        destination = output / abi / TAILSCALE_MOBILE_PROGRAM
        destination.parent.mkdir(parents=True, exist_ok=True)
        compiler = _ndk_bin() / f"{prefix}{TAILSCALE_MOBILE_ANDROID_API}-clang"
        command = [
            program,
            "build",
            "-trimpath",
            "-ldflags",
            TAILSCALE_MOBILE_LDFLAGS,
            "-o",
            str(destination),
            ".",
        ]
        print(f"{abi}: {' '.join(command)}")
        result = subprocess.run(
            command,
            cwd=module,
            env=dict(
                environment,
                GOOS="android",
                GOARCH=goarch,
                CGO_ENABLED="1",
                CC=str(compiler),
            ),
            check=False,
        )
        if result.returncode != 0:
            raise SystemExit(f"go build for {abi} exited {result.returncode}")


def main() -> int:
    """Build the program, or take it from the cache, and copy it into the app.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--output",
        default=str(TAILSCALE_MOBILE_OUTPUT),
        help="the jniLibs directory to fill",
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
            "tailscale", TAILSCALE_MOBILE_COMMIT, abi, TAILSCALE_MOBILE_RECIPE
        )
        for abi in TAILSCALE_MOBILE_ABIS
    }
    if arguments.cache_key:
        print(" ".join(path.name for path in caches.values()))
        return 0
    if arguments.rebuild or not all(map(cores_cache.is_cached, caches.values())):
        _check_tools()
        started = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="build_core_tailscale_") as scratch:
            work_dir = Path(scratch)
            source = fetch_source(work_dir)
            built = work_dir / "built"
            build(source, work_dir, built)
            for abi, cached in caches.items():
                cores_cache.store(built / abi, cached)
        print(
            f"tailscale {TAILSCALE_MOBILE_VERSION} ({TAILSCALE_MOBILE_COMMIT[:12]}) "
            f"built in {time.monotonic() - started:.0f}s"
        )
    else:
        print(f"tailscale {TAILSCALE_MOBILE_VERSION} from the cache")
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


def _check_tools() -> None:
    """Refuse to build without the tools the build runs.

    Raises:
        SystemExit: When a tool or an Android variable is missing.
    """
    go_build.require_go()
    for variable in ("ANDROID_HOME", "ANDROID_NDK_HOME"):
        if not os.environ.get(variable):
            raise SystemExit(f"{variable} is needed to build Tailscale and is not set")


if __name__ == "__main__":
    sys.exit(main())
