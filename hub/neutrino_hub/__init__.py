"""Neutrino Hub: the gateway, its modules, and the control panel."""

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path


def _checkout_version() -> str:
    """The version from the checkout's pyproject, for an uninstalled tree.

    An installed package answers from its metadata. Running from a checkout
    there is none, and the version still has to match the one the packages
    will carry — the hub compares it against every agent's.

    Returns:
        The declared version with a ``+dev`` suffix, or ``0.0.0+dev``.
    """
    pyproject = Path(__file__).resolve().parent.parent / "pyproject.toml"
    if not pyproject.exists():
        return "0.0.0+dev"
    for line in pyproject.read_text(encoding="utf-8").splitlines():
        if line.startswith("version = "):
            return f"{line.split(chr(34))[1]}+dev"
    return "0.0.0+dev"


try:  # Written into the tree when a package is built.
    from neutrino_hub._version import HUB_PACKAGE_ASSET, HUB_VERSION
except ImportError:
    # Only a package has a release file name; a checkout updates with git.
    HUB_PACKAGE_ASSET = ""
    try:
        HUB_VERSION = version("neutrino-hub")
    except PackageNotFoundError:
        HUB_VERSION = _checkout_version()

try:  # The versions of the carried programs the build pins, by name.
    from neutrino_hub._version import HUB_CARRIED_VERSIONS
except ImportError:
    HUB_CARRIED_VERSIONS: dict = {}

try:  # The tools the release built for the agents: name to ``{version, digests}``.
    from neutrino_hub._version import HUB_BUILT_TOOLS
except ImportError:
    HUB_BUILT_TOOLS: dict = {}

try:  # The release sites the build stamped, each ``{files, latest}``.
    from neutrino_hub._version import HUB_RELEASE_SITES
except ImportError:
    # A checkout has no stamp and names no release site.
    HUB_RELEASE_SITES: tuple = ()
