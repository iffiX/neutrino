"""The ways in the person added to the Access page, as
``config/overlay/access.json`` stores them.

The list names ways in and their order and nothing else: whether one runs
stays in its own file. A hub with no file derives the list once from what is
on or has settings stored, the order of :data:`OVERLAY_ACCESS_KINDS`, and the
first write stores it. Nothing here touches the system.
"""

from dataclasses import dataclass, field

from neutrino_hub.modules.ddns.config import read_ddns
from neutrino_hub.modules.ddns.constants import DDNS
from neutrino_hub.modules.easytier.ops import read_stored as read_easytier
from neutrino_hub.modules.frp.config import read_frp, read_frps
from neutrino_hub.modules.frp.constants import FRP_SERVER, FRP_VENDORS
from neutrino_hub.modules.netbird.config import read_stored as read_netbird
from neutrino_hub.modules.overlay.constants import (
    OVERLAY_ACCESS_CONFIG_NAME,
    OVERLAY_ACCESS_KINDS,
    OVERLAY_DIRECT,
    OVERLAY_EASYTIER,
    OVERLAY_NETBIRD,
    OVERLAY_RELAY,
    OVERLAY_TAILSCALE,
)
from neutrino_hub.modules.overlay.direct_config import read_direct
from neutrino_hub.modules.overlay.relay_config import read_relay
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.modules.tailscale.config import read_tailscale
from neutrino_hub.utils.json_file import read_config, write_config


@dataclass
class OverlayAccessConfig:
    """The ways in on the Access page.

    Attributes:
        added: The keys of the ways in the person added, in the order added.
    """

    added: list = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "OverlayAccessConfig":
        """Read the stored file's object.

        Args:
            data: The parsed file; a key this hub does not run, and a key
                named twice, are dropped.

        Returns:
            The list.

        Raises:
            ValueError: If ``added`` is not a list.
        """
        added = data.get("added", [])
        if not isinstance(added, list):
            raise ValueError("added is not a list")
        kept: list = []
        for key in added:
            if key in OVERLAY_ACCESS_KINDS and key not in kept:
                kept.append(key)
        return cls(added=kept)

    def to_dict(self) -> dict:
        """The object the file stores.

        Returns:
            ``{"added": [...]}``.
        """
        return {"added": list(self.added)}


def read_access() -> "OverlayAccessConfig | None":
    """The stored list.

    Returns:
        The list; None on a hub with no file, or a file that does not read.
    """
    try:
        return OverlayAccessConfig.from_dict(read_config(OVERLAY_ACCESS_CONFIG_NAME))
    except (FileNotFoundError, ValueError):
        return None


def write_access(config: OverlayAccessConfig) -> None:
    """Store the list.

    Args:
        config: The list to keep.

    Raises:
        OSError: If the file cannot be written.
    """
    write_config(OVERLAY_ACCESS_CONFIG_NAME, config.to_dict())


def added_access(
    network: RouterNetworkConfig, enabled: "set[str]"
) -> OverlayAccessConfig:
    """The list as the page draws it.

    Args:
        network: The router configuration, for the engines' rows.
        enabled: The keys of the ways in that are on.

    Returns:
        The stored list, or on a hub with none the derived one, with every
        way in that is on and not named added at the end.
    """
    stored = read_access()
    config = stored if stored is not None else derived_access(network)
    for key in OVERLAY_ACCESS_KINDS:
        if key in enabled and key not in config.added:
            config.added.append(key)
    return config


def derived_access(network: RouterNetworkConfig) -> OverlayAccessConfig:
    """The list of a hub that has none: every way in that is on or has
    settings stored.

    Args:
        network: The router configuration, for the engines' rows.

    Returns:
        The list, in the order of :data:`OVERLAY_ACCESS_KINDS`.
    """
    enabled = {overlay.provider for overlay in network.enabled_overlays}
    found = {
        OVERLAY_NETBIRD: OVERLAY_NETBIRD in enabled or _has_netbird_settings(),
        OVERLAY_EASYTIER: OVERLAY_EASYTIER in enabled or _has_easytier_settings(),
        OVERLAY_TAILSCALE: OVERLAY_TAILSCALE in enabled
        or bool(read_tailscale().client_id),
        OVERLAY_RELAY: _has_relay_settings(),
        OVERLAY_DIRECT: _has_direct_settings(),
        DDNS: _has_ddns_settings(),
    }
    for vendor in FRP_VENDORS:
        frp = read_frp(vendor)
        found[vendor] = frp.is_enabled or bool(frp.credential_sealed or frp.tunnel_id)
    server = read_frps()
    found[FRP_SERVER] = server.is_enabled or bool(server.host or server.has_token)
    return OverlayAccessConfig(
        added=[key for key in OVERLAY_ACCESS_KINDS if found.get(key, False)]
    )


def _has_netbird_settings() -> bool:
    """Whether a NetBird setup key is kept."""
    try:
        return read_netbird().has_setup_key
    except ValueError:
        return False


def _has_easytier_settings() -> bool:
    """Whether an EasyTier network, secret or console address is stored."""
    try:
        easytier = read_easytier()
    except ValueError:
        return False
    return bool(
        easytier.network_name or easytier.secret_sealed or easytier.has_config_server
    )


def _has_relay_settings() -> bool:
    """Whether the relay is on or has a server stored."""
    try:
        relay = read_relay()
    except ValueError:
        return False
    return relay.is_enabled or bool(relay.host)


def _has_direct_settings() -> bool:
    """Whether Direct is on or has an external address stored."""
    try:
        direct = read_direct()
    except ValueError:
        return False
    return direct.is_enabled or bool(direct.public_host)


def _has_ddns_settings() -> bool:
    """Whether DDNS is on or has a credential, a domain or a hostname stored."""
    ddns = read_ddns()
    return ddns.is_enabled or ddns.has_secret or bool(ddns.zone or ddns.hostname)
