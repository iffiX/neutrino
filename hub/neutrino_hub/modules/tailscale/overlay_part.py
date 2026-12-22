"""Tailscale's part of the overlay machinery.

The overlay module, the router's pass, the proxy's TUN and the channel reach
the hub's tailscaled and its stored OAuth client through this one class.
"""

from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.modules.router.link_status import device_addresses
from neutrino_hub.modules.tailscale.config import read_tailscale
from neutrino_hub.modules.tailscale.constants import TAILSCALE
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
            ``{provider, tailnet, fqdn, hub_address}``; None while no OAuth
            client is stored or the hub holds no address on the tailnet.
        """
        if not read_tailscale().is_configured:
            return None
        status = TailscaleStatusReader().survey()
        if not status.is_running:
            return None
        return {
            "provider": TAILSCALE,
            "tailnet": status.tailnet,
            "fqdn": status.fqdn,
            "hub_address": status.address,
        }

    def deselect(self, route: str) -> bool:
        """Tailscale's routes are taken on no device of the hub's.

        Args:
            route: The route's destination network.

        Returns:
            False: the hub accepts no routes from the tailnet.
        """
        return False

    def converge_session(self) -> str:
        """Bring the daemon onto the tailnet with the hub's prefs.

        Returns:
            What was changed, empty when the daemon already agreed.

        Raises:
            subprocess.CalledProcessError: When the daemon refuses.
        """
        return TailscaleSession().converge(read_tailscale(), offered_routes())
