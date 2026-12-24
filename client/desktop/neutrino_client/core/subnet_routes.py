"""Which subnet routes of a virtual network this machine takes.

Pure: text in, text out. A route is taken while the switch is on, unless it
is a default route or overlaps a network this machine holds an address in.
"""

import ipaddress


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


def is_network_list(networks, limit: int) -> bool:
    """Whether a value is a list of networks a request may name.

    Args:
        networks: The value.
        limit: The most networks the list may name.

    Returns:
        True for a list of at most ``limit`` networks, none of them a
        default route.
    """
    return (
        isinstance(networks, list)
        and len(networks) <= limit
        and all(is_route(text) and not is_default_route(text) for text in networks)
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


def is_route_taken(route: str, networks: list) -> bool:
    """Whether a route is taken while the switch is on.

    Args:
        route: The route.
        networks: This machine's networks.

    Returns:
        False for a default route, for text that is not a network and for
        a route overlapping one of ``networks``; True otherwise.
    """
    return (
        _network(route) is not None
        and not is_default_route(route)
        and not overlapped_networks(route, networks)
    )
