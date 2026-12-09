"""cc-switch-headless as a package carries it, pinned by hash and unpacked.

The client's packages take the build for a system and a machine at the pin
in ``shared.constants``. The binary lands at the path the package names,
executable by every account and writable by none but its owner. The
release of each edition's site holds every pinned file under the name of the
pinned pre-release, with its licence beside them, for the hubs to fetch.
The recipe is the digest of what builds the binary: every file of
``cc_switch_headless/`` and ``build_cc_switch_headless.py``.

Not pure: downloads, reads the tree, writes files.
"""

import hashlib
import shutil
import tempfile
from pathlib import Path

from shared import download
from shared.constants import (
    PACKAGING_CC_SWITCH_ASSETS,
    PACKAGING_CC_SWITCH_BINARY_NAME,
    PACKAGING_CC_SWITCH_LICENSE,
    PACKAGING_CC_SWITCH_RECIPE,
    PACKAGING_CC_SWITCH_UNPUBLISHED,
    PACKAGING_CC_SWITCH_URL,
    PACKAGING_CC_SWITCH_VERSION,
    PACKAGING_CC_SWITCH_WINDOWS_BINARY_NAME,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
CC_SWITCH_FETCH_TIMEOUT_S = 600
# What the staged binary's mode is: the owner's to write, every account's to
# run.
CC_SWITCH_MODE = 0o755
# The name the licence goes up under beside the release files.
CC_SWITCH_LICENSE_NAME = "cc-switch-headless-v{version}-LICENSE.txt"
# The repository's licence texts.
CC_SWITCH_LICENSES_DIR = REPO_ROOT / "licenses"
# What the recipe covers: Neutrino's part of the binary and its build.
CC_SWITCH_RECIPE_DIR = REPO_ROOT / "cc_switch_headless"
CC_SWITCH_RECIPE_SCRIPT = (
    REPO_ROOT / "packaging" / "build" / "build_cc_switch_headless.py"
)
# How many hex digits of the recipe's digest the version carries.
CC_SWITCH_RECIPE_DIGITS = 8


def recipe() -> str:
    """The recipe of the tree: the short digest of what builds the binary.

    Every file of ``cc_switch_headless/`` and the build script, in the order
    of their paths, each path and its bytes with line endings as LF.

    Returns:
        :data:`CC_SWITCH_RECIPE_DIGITS` hex digits of the SHA-256.

    Raises:
        FileNotFoundError: When the tree holds no ``cc_switch_headless/`` or
            no build script.
    """
    if not CC_SWITCH_RECIPE_DIR.is_dir():
        raise FileNotFoundError(f"{CC_SWITCH_RECIPE_DIR} is not in the tree")
    paths = sorted(path for path in CC_SWITCH_RECIPE_DIR.rglob("*") if path.is_file())
    paths.append(CC_SWITCH_RECIPE_SCRIPT)
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.relative_to(REPO_ROOT).as_posix().encode() + b"\0")
        digest.update(path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return digest.hexdigest()[:CC_SWITCH_RECIPE_DIGITS]


def binary_name(os_name: str) -> str:
    """The binary's file name on one system.

    Args:
        os_name: ``linux``, ``windows`` or ``darwin``.

    Returns:
        ``cc-switch-headless.exe`` on Windows, ``cc-switch-headless``
        elsewhere.
    """
    if os_name == "windows":
        return PACKAGING_CC_SWITCH_WINDOWS_BINARY_NAME
    return PACKAGING_CC_SWITCH_BINARY_NAME


def asset_url(os_name: str, machine: str) -> tuple:
    """Where the pinned build for one system and machine is, and its hash.

    Args:
        os_name: ``linux``, ``windows`` or ``darwin``.
        machine: ``x86_64`` or ``aarch64``.

    Returns:
        ``(url, sha256)``.

    Raises:
        SystemExit: When nothing is pinned for that system and machine.
    """
    pinned = PACKAGING_CC_SWITCH_ASSETS.get((os_name, machine))
    if pinned is None:
        published = ", ".join(f"{s} {m}" for s, m in sorted(PACKAGING_CC_SWITCH_ASSETS))
        raise SystemExit(
            f"no cc-switch-headless pinned for {os_name} {machine}; there is one "
            f"for: {published}"
        )
    asset, digest = pinned
    return (
        PACKAGING_CC_SWITCH_URL.format(
            version=PACKAGING_CC_SWITCH_VERSION, asset=asset
        ),
        digest,
    )


def release_files() -> dict:
    """Every pinned release file, by the name the pre-release gives it.

    Returns:
        ``{name: (url, sha256)}``, the name being the url's last part.
    """
    files = {}
    for os_name, machine in sorted(PACKAGING_CC_SWITCH_ASSETS):
        url, digest = asset_url(os_name, machine)
        files[url.rsplit("/", 1)[-1]] = (url, digest)
    return files


def license_name() -> str:
    """The name the licence goes up under beside the release files."""
    return CC_SWITCH_LICENSE_NAME.format(version=PACKAGING_CC_SWITCH_VERSION)


def require_pin_of_tree() -> None:
    """Check that the pinned build is published and built from this tree.

    Raises:
        SystemExit: When a pinned hash is the zeros of an unpublished build,
            or the pinned recipe is not the tree's.
    """
    if any(
        digest == PACKAGING_CC_SWITCH_UNPUBLISHED
        for _asset, digest in PACKAGING_CC_SWITCH_ASSETS.values()
    ):
        raise SystemExit(
            f"cc-switch-headless {PACKAGING_CC_SWITCH_VERSION} is not published; "
            "run cc_switch_headless.yml with publish, then write its pins into "
            "packaging/shared/constants.py"
        )
    tree = recipe()
    if tree != PACKAGING_CC_SWITCH_RECIPE:
        raise SystemExit(
            f"the pinned cc-switch-headless is recipe {PACKAGING_CC_SWITCH_RECIPE} "
            f"and this tree is {tree}; run cc_switch_headless.yml with publish, "
            "then write its pins into packaging/shared/constants.py"
        )


def write_release_files(output_dir: Path) -> list:
    """Put every pinned release file, and the licence, into a directory.

    Args:
        output_dir: The directory, which holds a release's other files.

    Returns:
        The files written.

    Raises:
        SystemExit: When the pin is not published or not of this tree, what
            arrived is not what was pinned, or the repository holds no
            licence for it.
    """
    require_pin_of_tree()
    licence = CC_SWITCH_LICENSES_DIR / PACKAGING_CC_SWITCH_LICENSE
    if not licence.is_file():
        raise SystemExit(f"there is no licence for cc-switch-headless at {licence}")
    written = []
    for name, (url, digest) in release_files().items():
        target = output_dir / name
        target.write_bytes(_fetch(url, digest))
        written.append(target)
    target = output_dir / license_name()
    shutil.copyfile(licence, target)
    written.append(target)
    return written


def stage(target: Path, os_name: str, machine: str) -> Path:
    """Unpack the pinned cc-switch-headless binary to one path.

    Args:
        target: Where the binary belongs, its name included.
        os_name: ``linux``, ``windows`` or ``darwin``.
        machine: ``x86_64`` or ``aarch64``.

    Returns:
        The staged binary.

    Raises:
        SystemExit: When there is no pin, the pin is not published, what
            arrived is not what was pinned, or the archive carries no binary.
    """
    url, digest = asset_url(os_name, machine)
    if digest == PACKAGING_CC_SWITCH_UNPUBLISHED:
        raise SystemExit(
            f"cc-switch-headless {PACKAGING_CC_SWITCH_VERSION} for {os_name} "
            f"{machine} is not published; run cc_switch_headless.yml with publish"
        )
    downloaded = _fetch(url, digest)
    name = binary_name(os_name)
    with tempfile.TemporaryDirectory() as workdir:
        root = Path(workdir)
        archive = root / url.rsplit("/", 1)[-1]
        archive.write_bytes(downloaded)
        opened = root / "opened"
        opened.mkdir()
        shutil.unpack_archive(str(archive), str(opened))
        binary = opened / name
        if not binary.is_file():
            raise SystemExit(f"{url} carries no {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(binary, target)
    target.chmod(CC_SWITCH_MODE)
    return target


def _fetch(url: str, digest: str) -> bytes:
    """Download one pinned file and check it against its hash.

    Args:
        url: Where it lives.
        digest: The pinned SHA-256.

    Returns:
        The file's bytes.

    Raises:
        SystemExit: When what arrived is not what was pinned.
        OSError: When the download fails, after its retries on a 5xx or a timeout.
    """
    name = url.rsplit("/", 1)[-1]
    print(f"  fetching {name}")
    downloaded = download.read_url(url, timeout=CC_SWITCH_FETCH_TIMEOUT_S, what=name)
    arrived = hashlib.sha256(downloaded).hexdigest()
    if arrived != digest:
        raise SystemExit(
            f"cc-switch-headless at {url} hashes to {arrived}, not the pinned "
            f"{digest}"
        )
    return downloaded
