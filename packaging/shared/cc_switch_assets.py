"""cc-switch-headless as the release builds it, and as the packages take it.

The release's ``cc_switch_headless`` jobs write one archive per target into
``dist/cc_switch_headless/``, named for the version they built. The client's
packages unpack the binary of their own target from there, executable by
every account and writable by none but its owner, and the hub's build stamps
the version and each archive's digest for the hub to serve its agents.
The recipe is the digest of what builds the binary: every file of
``third_party/cc_switch_headless/`` and ``build_cc_switch_headless.py``.

Not pure: reads the tree, writes files.
"""

import hashlib
import re
import shutil
import tempfile
from pathlib import Path

from shared.constants import (
    PACKAGING_CC_SWITCH_ASSETS,
    PACKAGING_CC_SWITCH_BINARY_NAME,
    PACKAGING_CC_SWITCH_DIR,
    PACKAGING_CC_SWITCH_LICENSE,
    PACKAGING_CC_SWITCH_UPSTREAM_VERSION,
    PACKAGING_CC_SWITCH_WINDOWS_BINARY_NAME,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
# Where the release's builds write the archives, and the packages read them.
CC_SWITCH_RELEASE_DIR = REPO_ROOT / PACKAGING_CC_SWITCH_DIR
# What the staged binary's mode is: the owner's to write, every account's to
# run.
CC_SWITCH_MODE = 0o755
# The licence each archive carries beside the binary, and its name there.
CC_SWITCH_LICENSE_PATH = REPO_ROOT / "licenses" / PACKAGING_CC_SWITCH_LICENSE
CC_SWITCH_ARCHIVE_LICENSE = "LICENSE.txt"
# What the recipe covers: Neutrino's part of the binary and its build.
CC_SWITCH_RECIPE_DIR = REPO_ROOT / "third_party" / "cc_switch_headless"
CC_SWITCH_RECIPE_SCRIPT = (
    REPO_ROOT / "packaging" / "build" / "build_cc_switch_headless.py"
)
# How many hex digits of the recipe's digest the version carries.
CC_SWITCH_RECIPE_DIGITS = 8
# The name of one archive: the pinned upstream version and a recipe, then
# the end of a target's name.
CC_SWITCH_ARCHIVE_PATTERN = re.compile(
    rf"cc-switch-headless-v(?P<version>{re.escape(PACKAGING_CC_SWITCH_UPSTREAM_VERSION)}"
    rf"-[0-9a-f]{{{CC_SWITCH_RECIPE_DIGITS}}})-(?P<asset>"
    + "|".join(
        re.escape(asset) for asset in sorted(set(PACKAGING_CC_SWITCH_ASSETS.values()))
    )
    + ")"
)
# The digest's prefix in the hub's manifests.
CC_SWITCH_DIGEST_PREFIX = "sha256:"


def recipe() -> str:
    """The recipe of the tree: the short digest of what builds the binary.

    Every file of ``third_party/cc_switch_headless/`` and the build script, in the order
    of their paths, each path and its bytes with line endings as LF.

    Returns:
        :data:`CC_SWITCH_RECIPE_DIGITS` hex digits of the SHA-256.

    Raises:
        FileNotFoundError: When the tree holds no ``third_party/cc_switch_headless/`` or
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


def is_release_file(name: str) -> bool:
    """Whether a release file is a cc-switch-headless archive.

    Args:
        name: The file name.

    Returns:
        True for an archive of a target at the pinned upstream version.
    """
    return CC_SWITCH_ARCHIVE_PATTERN.fullmatch(name) is not None


def built_archives(directory: "Path | None" = None) -> tuple:
    """The archives the release's builds wrote, and the version they are.

    Args:
        directory: Where they are; None is :data:`CC_SWITCH_RELEASE_DIR`.

    Returns:
        ``(version, {asset: path})``, the asset being the end of a target's
        name; ``("", {})`` when the directory holds none.

    Raises:
        SystemExit: When the directory holds archives of two versions.
    """
    root = CC_SWITCH_RELEASE_DIR if directory is None else directory
    versions = set()
    archives = {}
    for path in sorted(root.iterdir()) if root.is_dir() else []:
        matched = CC_SWITCH_ARCHIVE_PATTERN.fullmatch(path.name)
        if matched is None or not path.is_file():
            continue
        versions.add(matched["version"])
        archives[matched["asset"]] = path
    if len(versions) > 1:
        raise SystemExit(
            f"{root} holds cc-switch-headless {' and '.join(sorted(versions))}; "
            "keep one build"
        )
    return (versions.pop() if versions else ""), archives


def archive_for(os_name: str, machine: str, directory: "Path | None" = None) -> Path:
    """The archive of one system and machine the release built.

    Args:
        os_name: ``linux``, ``windows`` or ``darwin``.
        machine: ``x86_64`` or ``aarch64``.
        directory: Where the archives are; None is
            :data:`CC_SWITCH_RELEASE_DIR`.

    Returns:
        The archive.

    Raises:
        SystemExit: When no target serves that system and machine, or the
            directory holds no archive of it, or archives of two versions.
    """
    asset = PACKAGING_CC_SWITCH_ASSETS.get((os_name, machine))
    if asset is None:
        served = ", ".join(f"{s} {m}" for s, m in sorted(PACKAGING_CC_SWITCH_ASSETS))
        raise SystemExit(
            f"no cc-switch-headless is built for {os_name} {machine}; one is "
            f"for: {served}"
        )
    root = CC_SWITCH_RELEASE_DIR if directory is None else directory
    _version, archives = built_archives(root)
    if asset not in archives:
        target = asset.split(".", 1)[0]
        raise SystemExit(
            f"there is no cc-switch-headless {asset} under {root}; build it with "
            f"packaging/build/build_cc_switch_headless.py --target {target} first"
        )
    return archives[asset]


def stage(
    target: Path, os_name: str, machine: str, directory: "Path | None" = None
) -> Path:
    """Unpack the built cc-switch-headless binary to one path.

    Args:
        target: Where the binary belongs, its name included.
        os_name: ``linux``, ``windows`` or ``darwin``.
        machine: ``x86_64`` or ``aarch64``.
        directory: Where the archives are; None is
            :data:`CC_SWITCH_RELEASE_DIR`.

    Returns:
        The staged binary.

    Raises:
        SystemExit: When there is no archive for the system and machine, or
            it carries no binary.
    """
    archive = archive_for(os_name, machine, directory)
    name = binary_name(os_name)
    with tempfile.TemporaryDirectory() as workdir:
        opened = Path(workdir)
        shutil.unpack_archive(str(archive), str(opened))
        binary = opened / name
        if not binary.is_file():
            raise SystemExit(f"{archive.name} carries no {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(binary, target)
    target.chmod(CC_SWITCH_MODE)
    return target


def hub_stamp(directory: "Path | None" = None) -> dict:
    """What the hub's build stamps for the archives the release built.

    Args:
        directory: Where the archives are; None is
            :data:`CC_SWITCH_RELEASE_DIR`.

    Returns:
        ``{version, digests}``, ``digests`` mapping each archive's name to
        ``sha256:<hex>``; empty when the directory holds none.

    Raises:
        SystemExit: When the directory holds archives of two versions.
    """
    version, archives = built_archives(directory)
    if not archives:
        return {}
    return {
        "version": version,
        "digests": {
            path.name: CC_SWITCH_DIGEST_PREFIX
            + hashlib.sha256(path.read_bytes()).hexdigest()
            for path in archives.values()
        },
    }


def require_every_target(names: list) -> None:
    """Check that a release's files hold every target's archive, of one version.

    Args:
        names: The release's file names.

    Raises:
        SystemExit: Naming the first target missing, or the versions when
            the files hold two.
    """
    versions = set()
    assets = set()
    for name in names:
        matched = CC_SWITCH_ARCHIVE_PATTERN.fullmatch(name)
        if matched is not None:
            versions.add(matched["version"])
            assets.add(matched["asset"])
    if len(versions) > 1:
        raise SystemExit(
            f"the release holds cc-switch-headless {' and '.join(sorted(versions))}"
        )
    for asset in sorted(set(PACKAGING_CC_SWITCH_ASSETS.values())):
        if asset not in assets:
            raise SystemExit(f"the release holds no cc-switch-headless {asset}")
