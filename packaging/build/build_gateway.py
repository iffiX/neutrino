"""Build the AI gateway's program the hub's packages carry, cli-proxy-api.

    python3 packaging/build/build_gateway.py --target linux-amd64 --output-dir dist/

Runs on: Linux, x86-64 or arm64, for the Linux and Windows targets, and a Mac
for the macOS ones, with the pinned Go. cgo is on, as the gateway loads its
plugins through C, and each target has the C compiler of the plugins'
libraries (``build_gateway_plugin.py``).

The program lands in ``<output-dir>/go/<target>/``, where the hub's package
builds read it. ``third_party/cliproxyapi/gateway/`` names the CLIProxyAPI
release it is built from and the modules put in place of others
(design/third_party/cliproxyapi.md, "The gateway's program").

Not pure: downloads the C compiler, runs the Go toolchain and writes the
program.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

import build_gateway_plugin as plugins

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packaging"))
sys.path.insert(0, str(REPO_ROOT / "hub"))
from shared import edition_build, go_build  # noqa: E402
from shared.constants import PACKAGING_GO_TARGETS  # noqa: E402
from neutrino_hub.modules.cliproxyapi.constants import (  # noqa: E402
    CLIPROXYAPI_BINARY_PATH,
    CLIPROXYAPI_VERSION,
)

GATEWAY_MODULE = REPO_ROOT / "third_party" / "cliproxyapi" / "gateway"
GATEWAY_NAME = CLIPROXYAPI_BINARY_PATH.stem
GATEWAY_VERSION_NAME = (
    "github.com/router-for-me/CLIProxyAPI/v8/internal/buildinfo.Version"
)
# gin's own switch for leaving MessagePack out.
GATEWAY_TAGS = ("nomsgpack",)
# What Zig's linker is told beside Go's own -s and -w: no debug sections from
# the C library parts it compiles.
GATEWAY_ZIG_LINKER_FLAGS = "-extldflags=-s"


def main() -> int:
    """Build the program of one target.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    edition_build.add_edition_argument(parser)
    parser.add_argument(
        "--target", choices=PACKAGING_GO_TARGETS, required=True, help="the target"
    )
    parser.add_argument(
        "--output-dir", default="dist", help="the build's output directory"
    )
    arguments = parser.parse_args()
    edition_build.require_edition_tree(arguments.edition)
    built = build(arguments.target, Path(arguments.output_dir))
    print(f"{arguments.target}: {built} ({built.stat().st_size} bytes)")
    return 0


def build(target: str, output_dir: Path) -> Path:
    """Build the gateway for one target.

    Args:
        target: One of :data:`PACKAGING_GO_TARGETS`.
        output_dir: The build's output directory; the program lands in
            ``<output_dir>/go/<target>/``.

    Returns:
        The program written.

    Raises:
        SystemExit: When the toolchain is missing, the machine cannot build
            for the target, the build fails, or the program needs a newer
            glibc than its target names.
    """
    program = go_build.require_go()
    goos, goarch, extension = go_build.target_parts(target)
    destination = output_dir / "go" / target / f"{GATEWAY_NAME}{extension}"
    destination.parent.mkdir(parents=True, exist_ok=True)
    environment = dict(
        os.environ,
        CGO_ENABLED="1",
        CC=plugins.c_compiler(target),
        # cgo's own flags without the debug information they ask for.
        CGO_CFLAGS="-O2",
        GOOS=goos,
        GOARCH=goarch,
        GOTOOLCHAIN="local",
        GOFLAGS="-mod=readonly",
    )
    linker_flags = f"-s -w -X {GATEWAY_VERSION_NAME}={CLIPROXYAPI_VERSION}"
    if goos != "darwin":
        linker_flags += f" {GATEWAY_ZIG_LINKER_FLAGS}"
    command = [
        program,
        "build",
        "-trimpath",
        "-tags",
        ",".join(GATEWAY_TAGS),
        "-ldflags",
        linker_flags,
        "-o",
        str(destination.resolve()),
        ".",
    ]
    print(" ".join(command))
    result = subprocess.run(command, cwd=GATEWAY_MODULE, env=environment, check=False)
    if result.returncode != 0:
        raise SystemExit(
            f"go build of the gateway for {target} exited {result.returncode}"
        )
    if goos == "linux":
        plugins.require_glibc(destination, target)
    return destination


if __name__ == "__main__":
    sys.exit(main())
