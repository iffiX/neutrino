"""NetBird's Android library, built from its pinned source for the phone app.

    python3 packaging/build/build_core_netbird.py

Runs on: Linux or macOS. With the library already in the cores cache it
needs nothing else; building it needs Go, ``gomobile`` and ``gobind`` on the
path (``gomobile init`` done), and ``ANDROID_HOME`` and ``ANDROID_NDK_HOME``
set.

NetBird publishes no library for phones, so the app carries one compiled
here: ``gomobile bind`` over ``client/android`` of the pinned release and
over the transport's ``mobile`` package of this tree, one ``.aar`` holding
both, since an app loads one gomobile library; NetBird's ``go.mod`` gets a
``require`` and a ``replace`` of the transport module for the bind, and
keeps ``pion/stun`` at the version NetBird names. It is
built for the two machines the app ships (arm64-v8a for phones, x86_64 for
the emulator). The source
archive is checked against its SHA-256 and the commit its header names
before anything is built. The result is cached under
``~/.cache/neutrino/cores/netbird-<commit>-arm64-v8a+x86_64-<recipe>/``, the
recipe being the digest of this file and of the transport's Go sources, and
copied to ``client/android/app/libs/netbird.aar``. ``--cache-key`` prints
that cache name and builds nothing.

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
from shared.constants import PACKAGING_GO_VERSION  # noqa: E402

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
# The Go packages bound, NetBird's and the transport's, the Java package
# their classes land in, and the machines built for, as gomobile names them.
NETBIRD_MOBILE_PACKAGE = "./client/android"
TRANSPORT_MODULE_PATH = "github.com/iffiX/neutrino/transport"
TRANSPORT_MOBILE_PACKAGE = f"{TRANSPORT_MODULE_PATH}/mobile"
TRANSPORT_MODULE_DIR = REPO_ROOT / "transport"
# Modules held at the version NetBird's go.mod names. The transport's newer
# pion/stun takes pion/transport/v4's Net, and NetBird's stdnet implements v3's.
NETBIRD_MOBILE_HELD_MODULES = ("github.com/pion/stun/v3@v3.1.0",)
NETBIRD_MOBILE_JAVA_PACKAGE = "io.netbird.gomobile"
NETBIRD_MOBILE_TARGETS = "android/arm64,android/amd64"
NETBIRD_MOBILE_ANDROID_API = "26"
# Where WireGuard's control sockets live inside the app's own directory.
NETBIRD_MOBILE_SOCKET_DIR = "/data/data/io.github.iffix.neutrino/cache/wireguard"
# The libraries load on phones with 16 KB pages.
NETBIRD_MOBILE_LDFLAGS = (
    "-checklinkname=0 -extldflags=-Wl,-z,max-page-size=16384 "
    f"-X golang.zx2c4.com/wireguard/ipc.socketDirectory={NETBIRD_MOBILE_SOCKET_DIR} "
    f"-X github.com/netbirdio/netbird/version.version={NETBIRD_MOBILE_TAG[1:]}"
)
# The toolchain the workspace of both modules builds with: the transport's,
# which is newer than the one NetBird's go.mod names; NetBird's exec
# workaround reaches into the standard library by linkname, which the
# `-checklinkname=0` flag above allows.
NETBIRD_MOBILE_GO_TOOLCHAIN = f"go{PACKAGING_GO_VERSION}"
NETBIRD_MOBILE_LIBRARY = "netbird.aar"
# The one library holds both machines, so it is cached under both.
NETBIRD_MOBILE_ABIS = "arm64-v8a+x86_64"
# The recipe covers this file and the transport's sources, so a change to
# either builds the library again.
NETBIRD_MOBILE_RECIPE = cores_cache.recipe(
    Path(__file__).resolve(),
    *sorted(
        path
        for path in TRANSPORT_MODULE_DIR.rglob("*")
        if path.is_file()
        and (path.suffix == ".go" or path.name in ("go.mod", "go.sum"))
    ),
)
NETBIRD_MOBILE_OUTPUT = REPO_ROOT / "client" / "android" / "app" / "libs"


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
            tar.extractall(work_dir, filter="fully_trusted")
    return root


def bind(source: Path, output: Path) -> None:
    """Run ``gomobile bind`` over NetBird's Android package and the transport's
    mobile package into one ``.aar``.

    Args:
        source: The unpacked NetBird tree.
        output: The ``.aar`` to write.

    Raises:
        SystemExit: When the bind fails.
    """
    output.parent.mkdir(parents=True, exist_ok=True)
    tools = go_build.install_gomobile()
    program = go_build.require_go()
    environment = dict(
        os.environ,
        GOTOOLCHAIN=NETBIRD_MOBILE_GO_TOOLCHAIN,
        GOFLAGS="-mod=mod",
        PATH=f"{tools}{os.pathsep}{os.environ.get('PATH', '')}",
    )
    edit = [
        program,
        "mod",
        "edit",
        f"-require={TRANSPORT_MODULE_PATH}@v0.0.0",
        f"-replace={TRANSPORT_MODULE_PATH}={TRANSPORT_MODULE_DIR}",
        *(
            f"-replace={held.split('@')[0]}={held}"
            for held in NETBIRD_MOBILE_HELD_MODULES
        ),
    ]
    print(" ".join(edit))
    subprocess.run(edit, cwd=source, env=environment, check=True)
    command = [
        str(tools / "gomobile"),
        "bind",
        "-target",
        NETBIRD_MOBILE_TARGETS,
        "-androidapi",
        NETBIRD_MOBILE_ANDROID_API,
        "-javapkg",
        NETBIRD_MOBILE_JAVA_PACKAGE,
        "-trimpath",
        "-ldflags",
        NETBIRD_MOBILE_LDFLAGS,
        "-o",
        str(output),
        NETBIRD_MOBILE_PACKAGE,
        TRANSPORT_MOBILE_PACKAGE,
    ]
    print(" ".join(command))
    result = subprocess.run(command, cwd=source, env=environment, check=False)
    if result.returncode != 0:
        raise SystemExit(f"gomobile bind exited {result.returncode}")


def main() -> int:
    """Build the library, or take it from the cache, and copy it into the app.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--output",
        default=str(NETBIRD_MOBILE_OUTPUT),
        help="the directory the .aar is copied to",
    )
    parser.add_argument(
        "--work-dir", default="", help="where the source is unpacked; a temporary one"
    )
    parser.add_argument(
        "--rebuild", action="store_true", help="build even when the cache has it"
    )
    parser.add_argument(
        "--cache-key", action="store_true", help="print the cache name and stop"
    )
    arguments = parser.parse_args()
    if arguments.cache_key:
        print(
            cores_cache.cache_key(
                "netbird",
                NETBIRD_MOBILE_COMMIT,
                NETBIRD_MOBILE_ABIS,
                NETBIRD_MOBILE_RECIPE,
            )
        )
        return 0
    cached = cores_cache.cache_dir(
        "netbird", NETBIRD_MOBILE_COMMIT, NETBIRD_MOBILE_ABIS, NETBIRD_MOBILE_RECIPE
    )
    if arguments.rebuild or not cores_cache.is_cached(cached):
        _check_tools()
        started = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="build_core_netbird_") as scratch:
            work_dir = Path(arguments.work_dir or scratch)
            work_dir.mkdir(parents=True, exist_ok=True)
            source = fetch_source(work_dir)
            built = Path(scratch) / "built"
            bind(source, built / NETBIRD_MOBILE_LIBRARY)
            cores_cache.store(built, cached)
        print(
            f"netbird {NETBIRD_MOBILE_TAG} ({NETBIRD_MOBILE_COMMIT[:12]}) "
            f"built in {time.monotonic() - started:.0f}s: {cached}"
        )
    else:
        print(f"netbird {NETBIRD_MOBILE_TAG} from the cache: {cached}")
    cores_cache.install(cached, Path(arguments.output).resolve())
    return 0


def _check_tools() -> None:
    """Refuse to build without the tools the bind runs.

    Raises:
        SystemExit: When a tool or an Android variable is missing.
    """
    go_build.require_go()
    for variable in ("ANDROID_HOME", "ANDROID_NDK_HOME"):
        if not os.environ.get(variable):
            raise SystemExit(f"{variable} is needed to build NetBird and is not set")


if __name__ == "__main__":
    sys.exit(main())
