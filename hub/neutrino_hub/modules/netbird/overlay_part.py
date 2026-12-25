"""NetBird's part of the overlay machinery.

The overlay module, the router's pass, the proxy's TUN and the channel reach
NetBird's daemon and its stored settings through this one class.
"""

import ipaddress

from neutrino_hub.modules.netbird.config import read_stored
from neutrino_hub.modules.netbird.constants import NETBIRD_CONNECTION_RELAYED
from neutrino_hub.modules.netbird.ops import (
    NetbirdRouteSelector,
    NetbirdSessionApplier,
    NetbirdStatusReader,
)
from neutrino_hub.modules.netbird.provisioner import NetbirdProvisioner
from neutrino_hub.modules.overlay.constants import OVERLAY_NETBIRD


class NetbirdOverlayPart:
    """What the rest of the hub asks of the hub's own NetBird.

    Attributes:
        provisioner: What installs the engine.
    """

    provisioner = NetbirdProvisioner

    def address(self) -> str:
        """The hub's address on the overlay, as the daemon reports it.

        Returns:
            The address, possibly with its prefix length; empty while none.
        """
        return str(NetbirdStatusReader().survey().netbird_ip or "")

    def name(self) -> str:
        """The hub's name on the overlay, as the daemon reports it.

        Returns:
            The ``fqdn``; empty while none.
        """
        return str(NetbirdStatusReader().survey().fqdn or "")

    def server_urls(self) -> list:
        """The management plane, signal server, relays and STUN servers.

        Returns:
            The URLs the daemon reports.
        """
        return list(NetbirdStatusReader().survey().server_urls)

    def peer_endpoints(self) -> list:
        """Every peer endpoint and relay the daemon reports.

        Returns:
            The endpoints, as written.
        """
        return list(NetbirdStatusReader().survey().peer_endpoints)

    def relayed_peer_addresses(self) -> list:
        """The connected peers the daemon reaches through a relay and gives
        no latency for.

        Returns:
            Their overlay addresses, without a prefix length.
        """
        return [
            peer.netbird_ip.split("/")[0]
            for peer in NetbirdStatusReader().survey().peers
            if peer.is_connected
            and peer.connection_type.lower() == NETBIRD_CONNECTION_RELAYED
            and peer.latency_ms is None
            and peer.netbird_ip
        ]

    def material(self) -> "dict | None":
        """What a client joins the overlay with.

        Returns:
            ``{provider, setup_key, management_url, fqdn, hub_address,
            hub_network}``; None when no setup key is kept or the vault
            cannot unseal it.
        """
        config = read_stored()
        if not config.has_setup_key:
            return None
        try:
            setup_key = config.setup_key()
        except ValueError:
            return None
        survey = NetbirdStatusReader().survey()
        return {
            "provider": OVERLAY_NETBIRD,
            "setup_key": setup_key,
            "management_url": config.management_url,
            "fqdn": str(survey.fqdn or ""),
            "hub_address": str(survey.netbird_ip or "").split("/")[0],
            "hub_network": _network_of(str(survey.netbird_ip or "")),
        }

    def offered_routes(self) -> "list | None":
        """The routes the plane hands this box, used or not.

        Returns:
            Each route's destination in CIDR form; None when the daemon does
            not answer.
        """
        routes = NetbirdRouteSelector().routes()
        if routes is None:
            return None
        return [route.network for route in routes if route.network]

    def take_routes(self, accepted: list, *, is_taking: bool) -> bool:
        """Use the accepted routes, or none.

        Args:
            accepted: The destinations the routes switch takes.
            is_taking: False uses no route at all.

        Returns:
            True when the daemon's selection matches.
        """
        selector = NetbirdRouteSelector()
        routes = selector.routes()
        if routes is None:
            return False
        wanted = [
            route.route_id
            for route in routes
            if is_taking and (not route.network or route.network in accepted)
        ]
        return selector.select(routes, wanted)

    def converge_session(self) -> str:
        """Make the daemon's stored session settings the hub's.

        Returns:
            What was changed, empty when the daemon already agreed.

        Raises:
            subprocess.CalledProcessError: When the daemon refuses.
        """
        return NetbirdSessionApplier().converge()


def _network_of(address: str) -> str:
    """The network of an address with its prefix length; empty for none."""
    if "/" not in address:
        return ""
    try:
        return str(ipaddress.ip_interface(address).network)
    except ValueError:
        return ""
