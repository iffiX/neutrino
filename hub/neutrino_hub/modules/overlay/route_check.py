"""Whether the overlays' networks and routes collide with each other or with
the box's own networks, and which offered routes the hub takes.

Pure: networks and routes in, collisions out. Reading the kernel's routes and
taking a route away is :mod:`neutrino_hub.modules.overlay.ops`.
"""

import ipaddress
from dataclasses import dataclass, field

from neutrino_hub.modules.overlay.constants import (
    OVERLAY_DEFAULT_ROUTE,
    OVERLAY_ROUTES_ACCEPTED,
    OVERLAY_ROUTES_HELD,
)
from neutrino_hub.modules.tailscale.constants import (
    TAILSCALE_IPV4_RANGE,
    TAILSCALE_IPV6_RANGE,
)


def overlay_address(held: str) -> str:
    """An overlay device's address with the prefix of the network its peers
    come from.

    Tailscale gives its device one address with a full-length prefix, and a
    peer of the tailnet comes from anywhere in Tailscale's range.

    Args:
        held: The address with its prefix length, as the device holds it.

    Returns:
        The address with the prefix of Tailscale's range for a /32 or a /128
        inside that range; ``held`` as given otherwise.
    """
    try:
        interface = ipaddress.ip_interface(str(held))
    except ValueError:
        return held
    if interface.network.prefixlen != interface.max_prefixlen:
        return held
    for text in (TAILSCALE_IPV4_RANGE, TAILSCALE_IPV6_RANGE):
        tailnet = ipaddress.ip_network(text)
        if interface.version == tailnet.version and interface.ip in tailnet:
            return f"{interface.ip}/{tailnet.prefixlen}"
    return held


@dataclass(frozen=True)
class OverlaySubnetOverlap:
    """An overlay's own network overlapping another network.

    Attributes:
        provider: The overlay whose network it is.
        subnet: Its network.
        conflict: The network it overlaps: a network of this box, or
            another overlay's.
    """

    provider: str
    subnet: str
    conflict: str


@dataclass(frozen=True)
class OverlayRouteConflict:
    """A default route an overlay installed, which the hub never takes.

    Attributes:
        provider: The overlay whose device the route names.
        route: The route's destination.
        is_withdrawn: Whether the hub took it away.
    """

    provider: str
    route: str
    is_withdrawn: bool = False


def find_subnet_overlap(
    overlay_subnets: dict, local_networks: list
) -> "OverlaySubnetOverlap | None":
    """The first overlap between an overlay's network and any other.

    Args:
        overlay_subnets: Provider to the networks its addresses come from.
        local_networks: This box's own networks: the served ones and every
            other network it holds an address on.

    Returns:
        The first overlap, the overlays compared in the order given; None
        when every pair is apart.
    """
    providers = list(overlay_subnets)
    for index, provider in enumerate(providers):
        others = list(local_networks)
        for other in providers[index + 1 :]:
            others += list(overlay_subnets[other])
        for subnet in overlay_subnets[provider]:
            conflict = _first_overlap(subnet, others)
            if conflict:
                return OverlaySubnetOverlap(
                    provider=provider, subnet=subnet, conflict=conflict
                )
    return None


def find_default_routes(routes: dict) -> list[OverlayRouteConflict]:
    """The default routes the overlays installed.

    Args:
        routes: Provider to the destinations of the routes naming its
            devices, in CIDR form.

    Returns:
        One conflict per default route, in the order given.
    """
    return [
        OverlayRouteConflict(provider=provider, route=OVERLAY_DEFAULT_ROUTE)
        for provider, destinations in routes.items()
        for destination in destinations
        if _network_of(destination) == OVERLAY_DEFAULT_ROUTE
    ]


@dataclass(frozen=True)
class OverlayOverlap:
    """One network a virtual network's range or offered route overlaps.

    Attributes:
        subject: The range or the route.
        network: The network it overlaps.
        name: The interface holding that network, or the virtual network's
            title.
    """

    subject: str
    network: str
    name: str


@dataclass(frozen=True)
class OverlayRoutesChoice:
    """What one read of a virtual network's offered routes gives.

    Attributes:
        state: ``accepted`` when every offered route is taken, ``held`` when
            none is while one overlaps, ``off`` while the switch is off,
            ``unread`` when the offered routes could not be read.
        accepted: The routes taken.
        overlaps: Each offered route that overlaps, while held.
        offered: Every subnet route offered, whatever the switch.
    """

    state: str
    accepted: list = field(default_factory=list)
    overlaps: list = field(default_factory=list)
    offered: list = field(default_factory=list)


def overlaps_of(subjects: list, held: list) -> list[OverlayOverlap]:
    """Each held network each subject overlaps.

    Args:
        subjects: Ranges or routes, host bits allowed.
        held: ``(network, name)`` pairs.

    Returns:
        One overlap per pair that shares an address, subjects in the order
        given; text that is not a network overlaps nothing.
    """
    found = []
    for subject in subjects:
        for network, name in held:
            if _first_overlap(subject, [network]):
                found.append(
                    OverlayOverlap(
                        subject=_network_of(subject),
                        network=_network_of(network),
                        name=name,
                    )
                )
    return found


def subnet_routes(offered: list, own: list) -> list:
    """The offered routes that are subnet routes.

    Args:
        offered: The routes a virtual network offers, in CIDR form.
        own: The virtual network's own ranges.

    Returns:
        The routes in their normal form, each once, in the order given:
        neither a default route, nor text that is not a network, nor a
        route inside one of ``own``.
    """
    kept: list = []
    for text in offered:
        try:
            route = ipaddress.ip_network(str(text).strip(), strict=False)
        except ValueError:
            continue
        if route.prefixlen == 0 or str(route) in kept:
            continue
        if any(_is_inside(route, range_text) for range_text in own):
            continue
        kept.append(str(route))
    return kept


def choose_routes(offered: list, own: list, held: list) -> OverlayRoutesChoice:
    """All the offered subnet routes, or none while one overlaps.

    Args:
        offered: The routes a virtual network offers, in CIDR form.
        own: The virtual network's own ranges.
        held: ``(network, name)`` pairs: the hub's own networks and every
            other virtual network's range.

    Returns:
        ``accepted`` with every subnet route when none overlaps ``held``;
        ``held`` with each overlap otherwise.
    """
    routes = subnet_routes(offered, own)
    overlaps = overlaps_of(routes, held)
    if overlaps:
        return OverlayRoutesChoice(
            state=OVERLAY_ROUTES_HELD, overlaps=overlaps, offered=routes
        )
    return OverlayRoutesChoice(
        state=OVERLAY_ROUTES_ACCEPTED, accepted=routes, offered=routes
    )


def _is_inside(route, range_text: str) -> bool:
    """Whether a route lies inside a range."""
    try:
        other = ipaddress.ip_network(range_text, strict=False)
    except ValueError:
        return False
    return route.version == other.version and route.subnet_of(other)


def _first_overlap(cidr: str, networks: list) -> str:
    """The first of the networks that overlaps one CIDR.

    Args:
        cidr: A network, host bits allowed.
        networks: Networks to compare with, host bits allowed.

    Returns:
        The overlapping network in its normal form, empty when none does or
        the CIDR is not one.
    """
    try:
        subject = ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        return ""
    for network in networks:
        try:
            other = ipaddress.ip_network(network, strict=False)
        except ValueError:
            continue
        if subject.version == other.version and subject.overlaps(other):
            return str(other)
    return ""


def _network_of(cidr: str) -> str:
    """A CIDR in its normal form, or the text as given when it is not one."""
    try:
        return str(ipaddress.ip_network(cidr, strict=False))
    except ValueError:
        return cidr
