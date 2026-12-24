"""Where the binaries the client carries are installed.

The packages put cc-switch, the RustDesk viewer, the EasyTier CLIs, NetBird
and Tailscale beside the client: under
``/opt/neutrino/client`` on Linux,
next to the package on Windows, under the app bundle's
``Contents/Resources`` on macOS. A checkout carries none of them, and
asking for one there is a typed refusal.
"""

import os
import pathlib
import sys

from neutrino_client.constants import (
    CLIENT_BUNDLED_PATHS_DARWIN,
    CLIENT_BUNDLED_PATHS_LINUX,
    CLIENT_BUNDLED_PATHS_WINDOWS,
    CLIENT_INSTALL_PREFIX_LINUX,
)
from neutrino_client.netbird.constants import NETBIRD_BUNDLED_PATHS
from neutrino_client.tailscale.constants import TAILSCALE_BUNDLED_PATHS

_PACKAGE_DIR = pathlib.Path(__file__).resolve().parent


def bundle_missing(binary: str) -> dict:
    """The typed refusal for a carried binary that is not on the machine.

    Args:
        binary: The binary's name.

    Returns:
        ``{"code": "bundle_missing", "params": {"binary"}}``.
    """
    return {"code": "bundle_missing", "params": {"binary": binary}}


def bundled_path(binary: str) -> str:
    """One carried binary's absolute path.

    Args:
        binary: ``cc-switch-headless``, ``rustdesk``, ``easytier-core``,
            ``easytier-cli``, ``netbird``, ``tailscale`` or ``tailscaled``.

    Returns:
        The path when the binary is on the machine, empty otherwise.
    """
    if os.name == "nt":
        system, paths = "windows", CLIENT_BUNDLED_PATHS_WINDOWS
        root = _PACKAGE_DIR.parent
    elif sys.platform == "darwin":
        system, paths = "darwin", CLIENT_BUNDLED_PATHS_DARWIN
        root = _PACKAGE_DIR.parent.parent
    else:
        system, paths = "linux", CLIENT_BUNDLED_PATHS_LINUX
        root = pathlib.Path(CLIENT_INSTALL_PREFIX_LINUX)
    relative = (
        paths.get(binary, "")
        or NETBIRD_BUNDLED_PATHS[system].get(binary, "")
        or TAILSCALE_BUNDLED_PATHS[system].get(binary, "")
    )
    if not relative:
        return ""
    candidate = root / relative
    if candidate.is_file() and os.access(str(candidate), os.X_OK):
        return str(candidate)
    return ""


def package_parent_dir() -> str:
    """The directory the package sits in.

    Returns:
        The absolute path: the folder of the client's programs on Windows,
        and the app bundle's ``Contents/MacOS`` on macOS.
    """
    return str(_PACKAGE_DIR.parent)


def cc_switch_path() -> str:
    """The carried cc-switch-headless, empty when the bundle is absent."""
    return bundled_path("cc-switch-headless")


def rustdesk_path() -> str:
    """The carried RustDesk viewer, empty when the bundle is absent."""
    return bundled_path("rustdesk")
