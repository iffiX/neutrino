"""Build tailscaled and tailscale from Tailscale's pinned source for one target,
or for every target.

    python3 packaging/build/build_tailscale.py --target windows-amd64 --output-dir dist/
    python3 packaging/build/build_tailscale.py --all --output-dir dist/

Runs on: anywhere with the pinned Go on the path. The source archive of the
release ``neutrino_hub.modules.tailscale.constants`` pins is checked against
its SHA-256, unpacked once under ``~/.cache/neutrino/tailscale/``, and
cross-compiled static, ``CGO_ENABLED=0``, with the release's version stamped
the way Tailscale's own builds stamp it. Both programs land in
``dist/go/<target>/`` (``.exe`` on Windows), beside the transport, where every
hub and client package build of that target takes them from. On Windows the
build adds ``third_party/tailscale/windows/`` to ``cmd/tailscaled`` through an
overlay, leaving the unpacked tree as it is.

Not pure: downloads, unpacks and compiles.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packaging"))
sys.path.insert(0, str(REPO_ROOT / "hub"))
from shared import download, edition_build, go_build  # noqa: E402
from shared.constants import PACKAGING_GO_TARGETS  # noqa: E402
from neutrino_hub.modules.tailscale.constants import (  # noqa: E402
    TAILSCALE_CLI_NAME,
    TAILSCALE_DAEMON_NAME,
    TAILSCALE_SOURCE_SHA256,
    TAILSCALE_SOURCE_URL,
    TAILSCALE_VERSION,
)

TAILSCALE_SOURCE_CACHE = Path.home() / ".cache" / "neutrino" / "tailscale"
TAILSCALE_FETCH_TIMEOUT_S = 300
# The packages each program's main is in, by the name it is built as.
TAILSCALE_PACKAGES = {
    TAILSCALE_DAEMON_NAME: "./cmd/tailscaled",
    TAILSCALE_CLI_NAME: "./cmd/tailscale",
}
# The files the Windows build adds to tailscaled's package.
TAILSCALE_WINDOWS_FILES_DIR = REPO_ROOT / "third_party" / "tailscale" / "windows"
TAILSCALE_WINDOWS_OS = "windows"


def source_dir() -> Path:
    """The unpacked source of the pinned release, fetched once.

    Returns:
        The directory holding its ``go.mod``.

    Raises:
        SystemExit: When the archive is not the pinned one.
    """
    directory = TAILSCALE_SOURCE_CACHE / f"tailscale-{TAILSCALE_VERSION}"
    if (directory / "go.mod").is_file():
        return directory
    url = TAILSCALE_SOURCE_URL.format(version=TAILSCALE_VERSION)
    print(f"  fetching tailscale {TAILSCALE_VERSION} source")
    payload = download.read_url(
        url, timeout=TAILSCALE_FETCH_TIMEOUT_S, what=url.rsplit("/", 1)[-1]
    )
    arrived = hashlib.sha256(payload).hexdigest()
    if arrived != TAILSCALE_SOURCE_SHA256:
        raise SystemExit(
            f"{url} hashes to {arrived}, not the pinned {TAILSCALE_SOURCE_SHA256}"
        )
    TAILSCALE_SOURCE_CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TAILSCALE_SOURCE_CACHE) as workdir:
        archive = Path(workdir) / "source.tar.gz"
        archive.write_bytes(payload)
        with tarfile.open(archive) as bundle:
            bundle.extractall(workdir, filter="data")
        (unpacked,) = [path for path in Path(workdir).iterdir() if path.is_dir()]
        shutil.move(str(unpacked), str(directory))
    return directory


def overlay_of(source: Path, goos: str, name: str) -> dict:
    """The files added to one program's package for one system.

    Args:
        source: The unpacked source.
        goos: The target system, as Go names it.
        name: ``tailscaled`` or ``tailscale``.

    Returns:
        Each added file's path in the package to its path in this
        repository; empty when nothing is added.
    """
    if goos != TAILSCALE_WINDOWS_OS or name != TAILSCALE_DAEMON_NAME:
        return {}
    package = source / TAILSCALE_PACKAGES[name]
    return {
        str(package / f"neutrino_{path.name}"): str(path)
        for path in sorted(TAILSCALE_WINDOWS_FILES_DIR.glob("*.go"))
    }


def build(target: str, output_dir: Path) -> list:
    """Cross-compile both programs for one target.

    Args:
        target: One of :data:`PACKAGING_GO_TARGETS`.
        output_dir: The build's output directory; the programs land in
            ``<output_dir>/go/<target>/``.

    Returns:
        The programs written.

    Raises:
        SystemExit: When the toolchain is missing or a build fails.
    """
    program = go_build.require_go()
    goos, goarch, extension = go_build.target_parts(target)
    source = source_dir()
    stamp = (
        f"-s -w -X tailscale.com/version.longStamp={TAILSCALE_VERSION}"
        f" -X tailscale.com/version.shortStamp={TAILSCALE_VERSION}"
    )
    environment = dict(
        os.environ,
        CGO_ENABLED="0",
        GOOS=goos,
        GOARCH=goarch,
        GOTOOLCHAIN="local",
    )
    written = []
    for name, package in TAILSCALE_PACKAGES.items():
        destination = output_dir / "go" / target / f"{name}{extension}"
        destination.parent.mkdir(parents=True, exist_ok=True)
        command = [program, "build", "-trimpath", "-ldflags", stamp]
        added = overlay_of(source, goos, name)
        with tempfile.TemporaryDirectory() as workdir:
            if added:
                overlay = Path(workdir) / "overlay.json"
                overlay.write_text(json.dumps({"Replace": added}))
                command += ["-overlay", str(overlay)]
            command += ["-o", str(destination.resolve()), package]
            print(" ".join(command))
            result = subprocess.run(command, cwd=source, env=environment, check=False)
        if result.returncode != 0:
            raise SystemExit(
                f"go build of {name} for {target} exited {result.returncode}"
            )
        written.append(destination)
    return written


def main() -> int:
    """Build both programs for the targets asked.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    edition_build.add_edition_argument(parser)
    parser.add_argument("--target", choices=PACKAGING_GO_TARGETS, help="one target")
    parser.add_argument("--all", action="store_true", help="every target")
    parser.add_argument(
        "--output-dir", default="dist", help="the build's output directory"
    )
    arguments = parser.parse_args()
    edition_build.require_edition_tree(arguments.edition)
    targets = list(PACKAGING_GO_TARGETS) if arguments.all else [arguments.target]
    if targets == [None]:
        parser.error("--target or --all is required")
    for target in targets:
        for built in build(target, Path(arguments.output_dir)):
            print(f"{target}: {built} ({built.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
