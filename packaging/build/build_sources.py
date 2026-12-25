"""Write a release's source archive, of either edition.

    python3 packaging/build/build_sources.py --output-dir dist/
    python3 packaging/build/build_sources.py --edition cn --output-dir dist/
    python3 packaging/build/build_sources.py --edition cn --tree build/cn

Runs on: any machine with git and Python 3.11 or newer.

``neutrino-<version>-source.tar.xz`` is this tree at the current commit, with
the source of everything the packages carry beside it under
``upstream_sources/``, so a release attaches a single file.
``neutrino-<version>-cn-source.tar.xz`` is the mainland tree: the same
commit without the paths ``PACKAGING_CN_LEFT_OUT_PATHS`` lists, ``EDITION``
naming ``cn`` and both install scripts stamped ``cn`` with the cn release
sites, with the source of what the ``cn`` packages carry. Beside the archive
go the edition's two install scripts as the release publishes them, stamped
with the edition and that edition's release sites alone: ``install.sh`` and
``install.ps1``, or ``install-cn.sh`` and ``install-cn.ps1``. ``--tree``
writes the mainland tree unpacked, without ``upstream_sources/``, for a build or
a test run from it.

Not pure: runs git, downloads, writes the archive and the scripts.
"""

import argparse
import hashlib
import io
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packaging"))
from shared import download  # noqa: E402
from shared import install_script_stamp  # noqa: E402
from shared.constants import (  # noqa: E402
    PACKAGING_CC_SWITCH_SOURCE_SHA256,
    PACKAGING_CC_SWITCH_SOURCE_URL,
    PACKAGING_CC_SWITCH_UPSTREAM_VERSION,
    PACKAGING_EDITIONS,
    PACKAGING_RELEASE_SITES,
)
from shared.edition_tree import make_cn_tree  # noqa: E402

# The upstream source the mainland packages do not carry, left out of its
# archive's upstream_sources/.
CN_LEFT_OUT_SOURCES = ("xray-core-",)

# The source of everything the packages carry, pinned to the archive at the
# tag the binaries were built from: RustDesk (AGPL-3.0) in the agent and the
# client, EasyTier (LGPL-3.0), NetBird (BSD-3), Tailscale (BSD-3) in the
# hub and the client, xray (MPL-2.0), CLIProxyAPI (MIT), frp (Apache-2.0)
# and cloudflared (Apache-2.0) in the hub, the desktop cc-switch (MIT) that
# cc-switch-headless is built from in the client, at the version of its pin in
# shared.constants. Each goes into the release's source archive unmodified.
SOURCE_ARCHIVES = (
    (
        "rustdesk-1.5.5-source.tar.gz",
        "https://github.com/rustdesk/rustdesk/archive/refs/tags/1.5.5.tar.gz",
        "a691af58eedc9b8110335767d7232e6028e15ff2de13294f5ae435e3a11161a1",  # scan: allow
    ),
    (
        "easytier-2.6.4-source.tar.gz",
        "https://github.com/EasyTier/EasyTier/archive/refs/tags/v2.6.4.tar.gz",
        "352c0866da709415a837405a6ce4f51b8dfae27e5d5c1da1fb4d8f7338e46795",  # scan: allow
    ),
    (
        "tailscale-1.104.5-source.tar.gz",
        "https://github.com/tailscale/tailscale/archive/refs/tags/v1.104.5.tar.gz",
        "0704fa4ce8624463ce421f45f0d20ae8d710b9ee7354eaa1f4a772e9a3cd4ded",  # scan: allow
    ),
    (
        "netbird-0.78.1-source.tar.gz",
        "https://github.com/netbirdio/netbird/archive/refs/tags/v0.78.1.tar.gz",
        "2adde8bbd77ea595b5f50174be10574466f1c07fc9fbf827024245aec2f4dabc",  # scan: allow
    ),
    (
        "xray-core-26.3.27-source.tar.gz",
        "https://github.com/XTLS/Xray-core/archive/refs/tags/v26.3.27.tar.gz",
        "992a4997e6bb846d11469435d687f99ef812fcde1e0a009bb8e95189ea20331d",  # scan: allow
    ),
    (
        "cliproxyapi-8.1.37-source.tar.gz",
        "https://github.com/router-for-me/CLIProxyAPI/archive/refs/tags/v8.1.37.tar.gz",
        "2bb0a985b932c2065e44d1701aa66e8fadcfcae1292f891896c5ca6b8a8aa257",  # scan: allow
    ),
    (
        "frp-0.71.1-source.tar.gz",
        "https://github.com/fatedier/frp/archive/refs/tags/v0.71.1.tar.gz",
        "079f5fdebfbf8b8fa42c8b03245d169a7b5298697d754d7345ea25f09e496722",  # scan: allow
    ),
    (
        "cloudflared-2026.12.2-source.tar.gz",
        "https://github.com/cloudflare/cloudflared/archive/refs/tags/2026.12.2.tar.gz",
        "e3d378cd68010c3f911b9ca33b3b3ea434de21ad5b0863ed5ceecaa311247a4a",  # scan: allow
    ),
    (
        f"cc-switch-{PACKAGING_CC_SWITCH_UPSTREAM_VERSION}-source.tar.gz",
        PACKAGING_CC_SWITCH_SOURCE_URL.format(
            version=PACKAGING_CC_SWITCH_UPSTREAM_VERSION
        ),
        PACKAGING_CC_SWITCH_SOURCE_SHA256,
    ),
)


def main() -> int:
    """Write the archive.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output-dir", default="dist", help="where to write it")
    parser.add_argument(
        "--edition",
        choices=PACKAGING_EDITIONS,
        default="intl",
        help="which edition's source archive (default: intl)",
    )
    parser.add_argument(
        "--tree",
        default="",
        help="write the cn tree unpacked into this new directory, and no archive",
    )
    arguments = parser.parse_args()
    if shutil.which("git") is None:
        raise SystemExit("git is needed and is not on the path")
    if arguments.tree:
        if arguments.edition != "cn":
            raise SystemExit("--tree writes the mainland tree; pass --edition cn")
        write_cn_tree((REPO_ROOT / arguments.tree).resolve())
        return 0
    output_dir = (REPO_ROOT / arguments.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    write_source_archive(output_dir, edition=arguments.edition)
    return 0


def write_source_archive(output_dir: Path, *, edition: str = "intl") -> None:
    """Write one edition's source archive and its two install scripts.

    ``neutrino-<version>/`` holds this tree as git carries it at the current
    commit, the mainland tree for ``cn``, and ``neutrino-<version>/upstream_sources/``
    the pinned upstream archives of what that edition's packages carry, as
    they were fetched.

    Args:
        output_dir: The directory holding the packages.
        edition: ``intl`` or ``cn``.

    Raises:
        SystemExit: When an upstream archive is not the one pinned, the tree
            is not a git checkout, an install script holds no line to stamp,
            or the mainland tree cannot be made.
    """
    package_version = version()
    root = f"neutrino-{package_version}"
    suffix = "-cn-source.tar.xz" if edition == "cn" else "-source.tar.xz"
    target = output_dir / f"{root}{suffix}"
    with tempfile.TemporaryDirectory() as workdir:
        tree = Path(workdir) / root
        unpack_head(tree)
        for script in install_script_stamp.write_release_scripts(
            tree, output_dir, edition=edition, sites=PACKAGING_RELEASE_SITES[edition]
        ):
            print(f"wrote {script}")
        if edition == "cn":
            make_cn_tree(tree)

        upstream = tree / "upstream_sources"
        upstream.mkdir()
        for name, url, digest in SOURCE_ARCHIVES:
            if edition == "cn" and name.startswith(CN_LEFT_OUT_SOURCES):
                continue
            print(f"  fetching {name}")
            data = download.read_url(url, timeout=600, what=name)
            found = hashlib.sha256(data).hexdigest()
            if found != digest:
                raise SystemExit(f"{name}: expected sha256 {digest}, got {found}")
            (upstream / name).write_bytes(data)

        with tarfile.open(target, "w:xz", preset=9) as archive:
            archive.add(tree, arcname=root)
    print(f"wrote {target} ({target.stat().st_size // 1024 // 1024} MiB)")


def write_cn_tree(target: Path) -> None:
    """Write the mainland tree, unpacked and without upstream_sources/.

    Args:
        target: A directory that does not exist yet.

    Raises:
        SystemExit: When the directory exists, the tree is not a git
            checkout, or the mainland tree cannot be made.
    """
    if target.exists():
        raise SystemExit(f"{target} exists; the mainland tree goes into a new one")
    unpack_head(target)
    make_cn_tree(target)
    print(f"wrote the mainland tree at {target}")


def unpack_head(tree: Path) -> None:
    """Unpack this tree as git carries it at the current commit.

    Args:
        tree: The directory to unpack into, made here.

    Raises:
        SystemExit: When the tree is not a git checkout.
    """
    tree.mkdir(parents=True)
    archived = subprocess.run(
        ["git", "archive", "--format=tar", "HEAD"],
        cwd=REPO_ROOT,
        capture_output=True,
    )
    if archived.returncode != 0:
        raise SystemExit(archived.stderr.decode(errors="replace").strip())
    with tarfile.open(fileobj=io.BytesIO(archived.stdout)) as bundle:
        bundle.extractall(tree, filter="data")


def version() -> str:
    """The version the packages declare, read off the hub's pyproject.

    Raises:
        SystemExit: When the pyproject declares none.
    """
    text = (REPO_ROOT / "hub" / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if match is None:
        raise SystemExit("hub/pyproject.toml declares no version")
    return match.group(1)


if __name__ == "__main__":
    sys.exit(main())
