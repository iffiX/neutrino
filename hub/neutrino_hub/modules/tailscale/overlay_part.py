"""Tailscale's part of the overlay machinery.

The overlay module, the router's pass, the proxy's TUN and the channel reach
the hub's tailscaled and its stored OAuth client through this one class.
"""

import json

from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.modules.router.link_status import device_addresses
from neutrino_hub.modules.tailscale.config import read_tailscale
from neutrino_hub.modules.tailscale.constants import (
    TAILSCALE,
    TAILSCALE_BACKENDS_LOGGED_OUT,
    TAILSCALE_MATERIAL_FILE_NAME,
    TAILSCALE_STATE_DIR,
)
from neutrino_hub.modules.tailscale.ops import (
    TAILSCALE_CONTROL_URLS,
    TailscaleSession,
    TailscaleStatusReader,
)
from neutrino_hub.modules.tailscale.provisioner import TailscaleProvisioner
from neutrino_hub.utils.json_file import read_config


def offered_routes() -> list:
    """The networks the hub offers the tailnet as subnet routes.

    Returns:
        Every IPv4 network this box is on outside its overlays, served ones
        first, as the routes panel lists them; empty when the router
        configuration does not read.
    """
    try:
        network = RouterNetworkConfig.from_dict(read_config("router/network.json"))
    except (FileNotFoundError, ValueError):
        return []
    return [
        cidr
        for cidr, _ in network.local_networks(device_addresses())
        if ":" not in cidr
    ]


class TailscaleOverlayPart:
    """What the rest of the hub asks of the hub's own Tailscale.

    Attributes:
        provisioner: What installs the engine.
    """

    provisioner = TailscaleProvisioner

    def address(self) -> str:
        """The hub's address on the tailnet, as the daemon reports it.

        Returns:
            The IPv4 address; empty while none.
        """
        return TailscaleStatusReader().survey().address

    def name(self) -> str:
        """The hub's MagicDNS name.

        Returns:
            The name; empty while none.
        """
        return TailscaleStatusReader().survey().fqdn

    def server_urls(self) -> list:
        """Tailscale's control servers.

        Returns:
            The URLs.
        """
        return list(TAILSCALE_CONTROL_URLS)

    def peer_endpoints(self) -> list:
        """Where the daemon reaches each peer directly now.

        Returns:
            ``host:port`` each.
        """
        return list(TailscaleStatusReader().survey().peer_endpoints)

    def relayed_peer_addresses(self) -> list:
        """The connected peers the daemon reaches through a DERP relay.

        Returns:
            Their tailnet addresses.
        """
        return [
            peer.address
            for peer in TailscaleStatusReader().survey().peers
            if peer.is_connected and peer.is_relayed and peer.address
        ]

    def material(self) -> "dict | None":
        """What a client joins the tailnet with, but for the key.

        The key is minted for each link and each client's ask; a state names
        none.

        Returns:
            ``{provider, tailnet, fqdn, hub_address, hub_network}``, as the daemon reports
            them while it runs and as it last ran while it starts or does
            not answer; None while no OAuth client is stored, the daemon
            holds no node, or it never ran.
        """
        if not read_tailscale().is_configured:
            return None
        status = TailscaleStatusReader().survey()
        path = TAILSCALE_STATE_DIR / TAILSCALE_MATERIAL_FILE_NAME
        if status.is_running:
            material = {
                "provider": TAILSCALE,
                "tailnet": status.tailnet,
                "fqdn": status.fqdn,
                "hub_address": status.address,
                "hub_network": f"{status.address}/32",
            }
            _remember(path, material)
            return material
        if status.backend_state in TAILSCALE_BACKENDS_LOGGED_OUT:
            return None
        return _remembered(path)

    def offered_routes(self) -> "list | None":
        """The subnet routes the tailnet's other machines offer.

        Returns:
            Each route in CIDR form; None while the daemon is not on the
            tailnet.
        """
        status = TailscaleStatusReader().survey()
        if not status.is_running:
            return None
        return list(status.offered_routes)

    def take_routes(self, accepted: list, *, is_taking: bool) -> bool:
        """Have the daemon take the tailnet's routes, which it takes as one.

        Args:
            accepted: The routes the routes switch takes.
            is_taking: False takes none.

        Returns:
            True when the daemon's pref matches.
        """
        return TailscaleSession().set_routes(is_taking and bool(accepted))

    def converge_session(self) -> str:
        """Bring the daemon onto the tailnet with the hub's prefs.

        Returns:
            What was changed, empty when the daemon already agreed.

        Raises:
            subprocess.CalledProcessError: When the daemon refuses.
        """
        return TailscaleSession().converge(read_tailscale(), offered_routes())


def _remember(path, material: dict) -> None:
    """Keep the material the running daemon gave, when it changed."""
    text = json.dumps(material, sort_keys=True)
    try:
        if path.read_text(encoding="utf-8") == text:
            return
    except OSError:
        pass
    try:
        path.write_text(text, encoding="utf-8")
    except OSError:
        return


def _remembered(path) -> "dict | None":
    """The material the daemon last ran with; None when none was kept."""
    try:
        material = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(material, dict) or material.get("provider") != TAILSCALE:
        return None
    return material
