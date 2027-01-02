"""Build tailscaled, its CLI inside it, from Tailscale's pinned source for one
target, or for every target.

    python3 packaging/build/build_tailscale.py --target windows-amd64 --output-dir dist/
    python3 packaging/build/build_tailscale.py --all --output-dir dist/

Runs on: anywhere with the pinned Go on the path. The source archive of the
release ``neutrino_hub.modules.tailscale.constants`` pins is checked against
its SHA-256, unpacked once under ``~/.cache/neutrino/tailscale/``, and
cross-compiled static, ``CGO_ENABLED=0``, with the release's version stamped
the way Tailscale's own builds stamp it. Tailscale's build tags put the CLI
into the daemon's program and leave out the features the hub and the client
turn on nowhere. The program lands in ``dist/go/<target>/`` (``.exe`` on
Windows), beside the transport, where every hub and client package build of
that target takes it from. On Windows the build adds ``third_party/tailscale/windows/`` to ``cmd/tailscaled`` through an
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
    TAILSCALE_DAEMON_NAME,
    TAILSCALE_SOURCE_SHA256,
    TAILSCALE_SOURCE_URL,
    TAILSCALE_VERSION,
)

TAILSCALE_SOURCE_CACHE = Path.home() / ".cache" / "neutrino" / "tailscale"
TAILSCALE_FETCH_TIMEOUT_S = 300
# The package the program's main is in.
TAILSCALE_PACKAGE = "./cmd/tailscaled"
# The tag that puts the CLI into the daemon's program.
TAILSCALE_CLI_TAG = "ts_include_cli"
# The features left out, by Tailscale's own names of them: each needs a flag
# or a command that neither the hub nor the client gives.
TAILSCALE_LEFT_OUT = (
    "acme",
    "androidbin",
    "androiddns",
    "appconnectors",
    "aws",
    "bird",
    "capture",
    "clientupdate",
    "completion",
    "completion_scripts",
    "debugeventbus",
    "debugportmapper",
    "doctor",
    "drive",
    "favorites",
    "flashappliance",
    "hujsonconf",
    "identityfederation",
    "kube",
    "netlog",
    "qrcodes",
    "relayserver",
    "remoteconfig",
    "serve",
    "serviceclientprefs",
    "ssh",
    "synology",
    "syslog",
    "systray",
    "taildrop",
    "tap",
    "webbrowser",
    "webclient",
)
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


def build_tags() -> str:
    """The build tags of the program.

    Returns:
        The tags, comma-separated.
    """
    return ",".join(
        [TAILSCALE_CLI_TAG, *(f"ts_omit_{name}" for name in TAILSCALE_LEFT_OUT)]
    )


def require_left_out_features(source: Path) -> None:
    """Refuse a feature to leave out that the source does not name.

    Args:
        source: The unpacked source.

    Raises:
        SystemExit: When Tailscale has no feature of one of the names.
    """
    features = source / "feature" / "buildfeatures"
    missing = [
        name
        for name in TAILSCALE_LEFT_OUT
        if not (features / f"feature_{name}_disabled.go").is_file()
    ]
    if missing:
        raise SystemExit(
            f"tailscale {TAILSCALE_VERSION} has no feature {', '.join(missing)}"
        )


def overlay_of(source: Path, goos: str) -> dict:
    """The files added to the program's package for one system.

    Args:
        source: The unpacked source.
        goos: The target system, as Go names it.

    Returns:
        Each added file's path in the package to its path in this
        repository; empty when nothing is added.
    """
    if goos != TAILSCALE_WINDOWS_OS:
        return {}
    package = source / TAILSCALE_PACKAGE
    return {
        str(package / f"neutrino_{path.name}"): str(path)
        for path in sorted(TAILSCALE_WINDOWS_FILES_DIR.glob("*.go"))
    }


def build(target: str, output_dir: Path) -> Path:
    """Cross-compile the program for one target.

    Args:
        target: One of :data:`PACKAGING_GO_TARGETS`.
        output_dir: The build's output directory; the program lands in
            ``<output_dir>/go/<target>/``.

    Returns:
        The program written.

    Raises:
        SystemExit: When the toolchain is missing, the source has no feature
            of a name to leave out, or the build fails.
    """
    program = go_build.require_go()
    goos, goarch, extension = go_build.target_parts(target)
    source = source_dir()
    require_left_out_features(source)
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
    destination = output_dir / "go" / target / f"{TAILSCALE_DAEMON_NAME}{extension}"
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [program, "build", "-trimpath", "-tags", build_tags()]
    command += ["-ldflags", stamp]
    added = overlay_of(source, goos)
    with tempfile.TemporaryDirectory() as workdir:
        if added:
            overlay = Path(workdir) / "overlay.json"
            overlay.write_text(json.dumps({"Replace": added}))
            command += ["-overlay", str(overlay)]
        command += ["-o", str(destination.resolve()), TAILSCALE_PACKAGE]
        print(" ".join(command))
        result = subprocess.run(command, cwd=source, env=environment, check=False)
    if result.returncode != 0:
        raise SystemExit(
            f"go build of {TAILSCALE_DAEMON_NAME} for {target} exited "
            f"{result.returncode}"
        )
    return destination


def main() -> int:
    """Build the program for the targets asked.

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
        built = build(target, Path(arguments.output_dir))
        print(f"{target}: {built} ({built.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
