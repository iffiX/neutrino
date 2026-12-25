"""Which subnet routes of a virtual network this machine takes.

Pure: text in, text out. While the switch is on a network's subnet routes
are taken all or none: none while one of them overlaps a network this
machine holds an address in, else every one. A route whose prefix is
shorter than ``CLIENT_OVERLAY_ROUTE_PREFIX_MIN``, as a default route's is,
and a route inside the network's own range are no subnet route.
"""

import ipaddress

from neutrino_client.constants import (
    CLIENT_OVERLAY_ROUTE_PREFIX_MIN,
    CLIENT_OVERLAY_ROUTES_ACCEPTED,
    CLIENT_OVERLAY_ROUTES_HELD,
)


def _network(text):
    """A network from its text; None for text that is not one."""
    try:
        return ipaddress.ip_network(str(text).strip(), strict=False)
    except ValueError:
        return None


def is_route(text) -> bool:
    """Whether text is a network, as ``a.b.c.d/n`` or an IPv6 prefix.

    Args:
        text: The text.

    Returns:
        True for a network.
    """
    return isinstance(text, str) and _network(text) is not None


def is_default_route(route: str) -> bool:
    """Whether a route is ``0.0.0.0/0`` or ``::/0``.

    Args:
        route: The route, as ``a.b.c.d/n`` or an IPv6 prefix.

    Returns:
        True for a default route.
    """
    network = _network(route)
    return network is not None and network.prefixlen == 0


def is_broad_route(route: str) -> bool:
    """Whether a route's prefix is shorter than a subnet route's may be.

    Args:
        route: The route, as ``a.b.c.d/n`` or an IPv6 prefix.

    Returns:
        True for a network whose prefix is shorter than
        ``CLIENT_OVERLAY_ROUTE_PREFIX_MIN``, a default route among them.
    """
    network = _network(route)
    return network is not None and network.prefixlen < CLIENT_OVERLAY_ROUTE_PREFIX_MIN


def route_text(text) -> str:
    """A route as one spelling.

    Args:
        text: The route, as ``a.b.c.d/n`` or an IPv6 prefix.

    Returns:
        The network with its host bits cleared; empty for text that is not
        a network.
    """
    network = _network(text)
    return str(network) if network is not None else ""


def is_network_list(networks) -> bool:
    """Whether a value is a list of networks a request may name.

    Args:
        networks: The value.

    Returns:
        True for a list of networks, none of them a default route.
    """
    return isinstance(networks, list) and all(
        is_route(text) and not is_default_route(text) for text in networks
    )


def overlapped_networks(route: str, networks: list) -> list:
    """This machine's networks a route overlaps.

    Args:
        route: The route.
        networks: This machine's networks.

    Returns:
        The networks of the same family the route contains or sits in, in
        their order.
    """
    found = _network(route)
    if found is None:
        return []
    overlapped = []
    for text in networks:
        network = _network(text)
        if (
            network is not None
            and network.version == found.version
            and network.overlaps(found)
        ):
            overlapped.append(str(network))
    return overlapped


def choose_routes(
    offered: list, networks: list, own_networks: list, *, is_broad_taken=False
) -> dict:
    """The subnet routes a network takes while the switch is on, all or none.

    Args:
        offered: The routes the network offers.
        networks: This machine's networks.
        own_networks: The network's own ranges. A route inside one is no
            subnet route.
        is_broad_taken: Whether a route broader than a /8 is taken with the
            rest, and then overlaps as any route does; else it is left out.

    Returns:
        ``{"state", "accepted", "overlaps"}``: ``held`` with no route
        accepted while a subnet route overlaps one of ``networks``, each
        overlap ``{"route", "network"}``; else ``accepted`` with every
        subnet route, sorted. Text that is not a network and a default
        route are left out.
    """
    own = [_network(text) for text in own_networks]
    own = [network for network in own if network is not None]
    subnet = []
    broad = []
    for text in offered:
        route = _network(text)
        if route is None or route.prefixlen == 0 or str(route) in subnet + broad:
            continue
        if any(route.version == mine.version and route.subnet_of(mine) for mine in own):
            continue
        if is_broad_route(str(route)):
            broad.append(str(route))
        else:
            subnet.append(str(route))
    taken = subnet + (broad if is_broad_taken else [])
    overlaps = [
        {"route": route, "network": network}
        for route in taken
        for network in overlapped_networks(route, networks)
    ]
    if overlaps:
        return {
            "state": CLIENT_OVERLAY_ROUTES_HELD,
            "accepted": [],
            "overlaps": overlaps,
        }
    return {
        "state": CLIENT_OVERLAY_ROUTES_ACCEPTED,
        "accepted": sorted(taken, key=_route_order),
        "overlaps": [],
    }


def _route_order(text: str) -> tuple:
    """A route's place in a sorted list: IPv4 first, then by network."""
    network = _network(text)
    return (network.version, network.network_address, network.prefixlen)
