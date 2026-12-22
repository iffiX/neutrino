"""Which network a caller arrived from, and where a device is on it.

A scope is one network the hub answers on: a served LAN, named by its
network CIDR, the overlay, or ``link`` for everything else. A caller's
scope is settled from its socket's peer address, and a device's address
in that scope is the first of its reported interface addresses inside it,
else the address its own socket comes from. Scopes are IPv4; the way a
caller reached the hub is judged for IPv6 too. An IPv4-mapped IPv6 peer is
read as its IPv4 address throughout.

Pure: the configuration and the addresses the box holds come in as
arguments.
"""

import ipaddress
from dataclasses import dataclass

from neutrino_hub import edition
from neutrino_hub.modules.overlay.route_check import overlay_address
from neutrino_hub.modules.transport.constants import TRANSPORT_LOOPBACK_PORTS
from neutrino_hub.modules.services.constants import (
    SERVICES_REACHED_DIRECT,
    SERVICES_REACHED_LAN,
    SERVICES_REACHED_SSH_RELAY,
    SERVICES_SCOPE_LINK,
    SERVICES_SCOPE_OVERLAY,
)
from neutrino_hub.utils.peer_address import unmapped


@dataclass(frozen=True)
class HostScope:
    """One network a caller can arrive from.

    Attributes:
        id: A served LAN's network CIDR, ``overlay``, or ``link``.
        cidr: The IPv4 network the scope covers; empty for ``link``.
        hub_address: The hub's own address in the scope; for ``link``, the
            address the caller reached.
    """

    id: str
    cidr: str
    hub_address: str


def served_scopes(network, addresses: dict) -> list[HostScope]:
    """Every scope the hub serves: each served LAN, then each overlay it holds an address on.

    Args:
        network: The router configuration, a
            :class:`neutrino_hub.modules.router.interfaces.RouterNetworkConfig`.
        addresses: Device name to the address with its prefix the box holds,
            as :func:`neutrino_hub.modules.router.link_status.device_addresses`
            reads them.

    Returns:
        The served LANs in configuration order, then the overlays.
    """
    scopes = []
    for interface in network.lan_interfaces:
        lan = interface.lan
        cidr = _network_of(lan.cidr)
        if lan.address and cidr:
            scopes.append(HostScope(id=cidr, cidr=cidr, hub_address=lan.address))
    for name in network.overlay_device_names:
        held = str(addresses.get(name, "") or "")
        cidr = _network_of(overlay_address(held))
        if cidr:
            scopes.append(
                HostScope(
                    id=SERVICES_SCOPE_OVERLAY,
                    cidr=cidr,
                    hub_address=held.split("/")[0],
                )
            )
    return scopes


def scope_of(
    peer_address: str, reached_address: str, served: list[HostScope]
) -> HostScope:
    """The scope a caller arrived from.

    Args:
        peer_address: Where the caller's socket comes from.
        reached_address: The hub address the caller connected to; the hub's
            address in the ``link`` scope.
        served: The scopes from :func:`served_scopes`.

    Returns:
        The first served scope whose network holds the peer, else ``link``.
    """
    address = _ipv4_of(peer_address)
    if address is not None:
        for scope in served:
            if address in ipaddress.ip_network(scope.cidr):
                return scope
    return link_scope(reached_address)


def reached_through(
    peer_address: str,
    overlay_networks: dict,
    interface_networks: "list | None" = None,
    *,
    listener_port: int = 0,
) -> str:
    """The way a caller's socket reached the hub.

    Args:
        peer_address: Where the caller's socket comes from.
        overlay_networks: Overlay engine key to the addresses, each with its
            prefix length, that the engine's devices hold on this box.
        interface_networks: The addresses, each with its prefix length, that
            the box's other interfaces hold; None judges no peer as coming
            from outside.
        listener_port: The hub's port the socket arrived on; 0 when unknown.

    Returns:
        ``frps``, ``sakurafrp``, ``openfrp``, ``chmlfrp`` or ``cloudflare`` for a
        socket on that way in's loopback listener; ``ssh_relay`` for another
        peer on loopback; the key of the
        first engine one of whose networks holds the peer; ``lan`` for a
        peer inside a network of ``interface_networks`` or on an IPv6
        link-local address; ``direct`` for any other when
        ``interface_networks`` is given; else ``lan``. An IPv4-mapped IPv6
        peer is judged by its IPv4 address.
    """
    for way, port in TRANSPORT_LOOPBACK_PORTS.items():
        if listener_port == port:
            return way
    try:
        address = ipaddress.ip_address(unmapped(peer_address).split("%", 1)[0])
    except ValueError:
        return SERVICES_REACHED_LAN
    if address.is_loopback:
        return SERVICES_REACHED_SSH_RELAY
    for provider, held in overlay_networks.items():
        for text in held:
            try:
                network = ipaddress.ip_interface(str(text)).network
            except ValueError:
                continue
            if address.version == network.version and address in network:
                return provider
    if interface_networks is None or _is_in_any(address, interface_networks):
        return SERVICES_REACHED_LAN
    if address.version == 6 and address.is_link_local:
        return SERVICES_REACHED_LAN
    return SERVICES_REACHED_DIRECT


def _is_in_any(address, held: list) -> bool:
    """Whether an address lies in a network one of the held addresses names.

    Args:
        address: The address.
        held: Addresses with their prefix length; text that is not one is
            skipped.

    Returns:
        True when one of them holds it, of the same family.
    """
    for text in held:
        try:
            network = ipaddress.ip_interface(str(text)).network
        except ValueError:
            continue
        if address.version == network.version and address in network:
            return True
    return False


def link_scope(reached_address: str) -> HostScope:
    """The scope of a caller on no served network.

    Args:
        reached_address: The hub address the caller connected to.

    Returns:
        The ``link`` scope with that address as the hub's own.
    """
    return HostScope(id=SERVICES_SCOPE_LINK, cidr="", hub_address=reached_address)


def device_host_for(scope: HostScope, interfaces: list, link_address: str) -> str:
    """Where a device is for a caller in one scope.

    Args:
        scope: The caller's scope.
        interfaces: The device's reported ``network.interfaces``, each
            ``{"name", "mac", "addresses"}``.
        link_address: The device's ``network.link.address``, or the peer
            address standing in for it.

    Returns:
        The link address when it is inside the scope, else the first
        reported IPv4 address inside it, else the link address.
    """
    if not scope.cidr:
        return link_address
    network = ipaddress.ip_network(scope.cidr)
    link = _ipv4_of(link_address)
    if link is not None and link in network:
        return link_address
    for interface in interfaces:
        if not isinstance(interface, dict):
            continue
        for text in interface.get("addresses") or []:
            address = _ipv4_of(str(text))
            if address is not None and address in network:
                return str(address)
    return link_address


def lan_in_place_of_overlay(
    link_address: str, interfaces: list, served: list[HostScope]
) -> tuple:
    """A device's LAN address, when the address its socket left by is an overlay's.

    Args:
        link_address: The device's ``network.link.address``, or the peer
            address standing in for it.
        interfaces: The device's reported ``network.interfaces``, each
            ``{"name", "mac", "addresses"}``.
        served: The scopes from :func:`served_scopes`.

    Returns:
        ``(address, mac)`` of the first reported IPv4 address outside every
        overlay, loopback, link-local and the proxy's TUN network, and the
        MAC of the interface holding it; ``("", "")`` when the link address
        is on no overlay or the device reports no such address.
    """
    overlays = [
        ipaddress.ip_network(scope.cidr)
        for scope in served
        if scope.id == SERVICES_SCOPE_OVERLAY and scope.cidr
    ]
    link = _ipv4_of(link_address)
    if link is None or not any(link in network for network in overlays):
        return "", ""
    hidden = [
        ipaddress.ip_network(network, strict=False)
        for network in edition.hooks("hidden_networks")
    ]
    for interface in interfaces:
        if not isinstance(interface, dict):
            continue
        for text in interface.get("addresses") or []:
            address = _ipv4_of(str(text))
            if address is None or address.is_loopback or address.is_link_local:
                continue
            if any(address in network for network in hidden + overlays):
                continue
            return str(address), str(interface.get("mac", "") or "")
    return "", ""


def _ipv4_of(text: str) -> "ipaddress.IPv4Address | None":
    """The IPv4 address a bare or prefixed address names, an IPv4-mapped IPv6
    one included; None for anything else."""
    try:
        address = ipaddress.ip_interface(unmapped(text)).ip
    except ValueError:
        return None
    return address if address.version == 4 else None


def _network_of(cidr: str) -> str:
    """The IPv4 network an address with a prefix belongs to, empty when it names none."""
    try:
        network = ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        return ""
    return str(network) if network.version == 4 else ""
