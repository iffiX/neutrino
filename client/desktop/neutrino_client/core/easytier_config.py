"""One EasyTier network's configuration file, as the client's daemon reads it.

Pure: strings in, a string out, no file and no process. The shape is the
hub's own file less what only a hub does: this side listens on nothing,
exports no network and names no device. The ``routes`` list names the
subnet routes this side takes, and takes the place of every route the peers
offer. ``instance_name`` is the network's
name, which is what ``easytier-cli -n`` selects. The RPC portal is the
daemon's command-line flag, one per process, so no line here names it.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import ipaddress
import re
import urllib.parse

from neutrino_client.constants import CLIENT_OVERLAY_ROUTE_PREFIX_MIN

# What a network name, and so a file name, may be.
NETWORK_NAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
# What a hostname this side names itself by may be.
HOSTNAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
# The schemes a peer the client connects to may use.
PEER_SCHEMES = ("tcp", "udp", "ws", "wss", "quic")
# The schemes an EasyTier console's address may use, and what its path, the
# account's token, may be.
CONSOLE_SCHEMES = ("tcp", "udp", "ws", "wss")
CONSOLE_PATH_PATTERN = re.compile(r"^/[A-Za-z0-9._~-]{1,256}$")


def is_network_name(name: str) -> bool:
    """Whether a network name is one a file may be named after.

    Args:
        name: The network's name.

    Returns:
        True for 1 to 64 letters, digits, dots, dashes and underscores, and
        never ``.`` or ``..``.
    """
    return bool(NETWORK_NAME_PATTERN.fullmatch(name or "")) and name not in (".", "..")


def is_hostname(name: str) -> bool:
    """Whether a hostname may be written into a network's file.

    Args:
        name: The hostname.

    Returns:
        True for 1 to 64 letters, digits, dots, dashes and underscores.
    """
    return bool(HOSTNAME_PATTERN.fullmatch(name or ""))


def is_peer_uri(uri: str) -> bool:
    """Whether a peer is one the client connects to.

    Args:
        uri: The peer, as ``tcp://203.0.113.7:11010``.

    Returns:
        True for a known scheme, a host, and a port in 1..65535, with no
        path, query, login or whitespace.
    """
    text = uri or ""
    if any(character.isspace() or character in "\"'\\" for character in text):
        return False
    try:
        parts = urllib.parse.urlsplit(text)
        port = parts.port
    except ValueError:
        return False
    return (
        parts.scheme in PEER_SCHEMES
        and bool(parts.hostname)
        and port is not None
        and 0 < port < 65536
        and parts.path in ("", "/")
        and not parts.query
        and not parts.fragment
        and parts.username is None
    )


def is_console_address(address: str) -> bool:
    """Whether an EasyTier console's address is one the core may be pointed at.

    Args:
        address: The address, as
            ``tcp://et-web.console.easytier.net:22020/<token>``.

    Returns:
        True for a known scheme, a host, a port in 1..65535 and a one-part
        path, with no query, login or whitespace.
    """
    text = address or ""
    if any(character.isspace() or character in "\"'\\" for character in text):
        return False
    try:
        parts = urllib.parse.urlsplit(text)
        port = parts.port
    except ValueError:
        return False
    return (
        parts.scheme in CONSOLE_SCHEMES
        and bool(parts.hostname)
        and port is not None
        and 0 < port < 65536
        and bool(CONSOLE_PATH_PATTERN.fullmatch(parts.path))
        and not parts.query
        and not parts.fragment
        and parts.username is None
    )


def easytier_route(text) -> str:
    """One subnet route as a network's file names it.

    Args:
        text: The route, as ``a.b.c.d/n``.

    Returns:
        The IPv4 network as ``a.b.c.d/n``; empty for text that is not one
        and for a network whose prefix is shorter than
        ``CLIENT_OVERLAY_ROUTE_PREFIX_MIN``, ``0.0.0.0/0`` among them.
    """
    try:
        network = ipaddress.IPv4Network(str(text).strip(), strict=False)
    except ValueError:
        return ""
    if network.prefixlen < CLIENT_OVERLAY_ROUTE_PREFIX_MIN:
        return ""
    return str(network)


def safe_hostname(name: str) -> str:
    """A hostname cut down to what a network's file may carry.

    Args:
        name: The machine's hostname.

    Returns:
        The characters :func:`is_hostname` allows, at most 64 of them;
        ``neutrino-client`` when none is left.
    """
    kept = re.sub(r"[^A-Za-z0-9._-]", "-", name or "")[:64].strip("-")
    return kept or "neutrino-client"


def render_easytier_config(
    *,
    network_name: str,
    network_secret: str,
    peer: str,
    hostname: str,
    routes: "list | tuple" = (),
) -> str:
    """Render one network's ``<network_name>.toml``.

    Args:
        network_name: The hub's network, also the instance's name.
        network_secret: The network's secret.
        peer: The hub's peer URI.
        hostname: What this machine is called on the network.
        routes: The subnet routes this side takes, each ``a.b.c.d/n``.

    Returns:
        The file's text.

    Raises:
        ValueError: When the name, the peer or the hostname is not one
            :func:`is_network_name`, :func:`is_peer_uri` and
            :func:`is_hostname` accept, the secret is empty, or a route is
            not one :func:`easytier_route` accepts.
    """
    if not is_network_name(network_name):
        raise ValueError("the network name is not one a file may carry")
    if not is_peer_uri(peer):
        raise ValueError("the peer is not one the client connects to")
    if not is_hostname(hostname):
        raise ValueError("the hostname is not one a file may carry")
    if not network_secret:
        raise ValueError("the network has no secret")
    taken = [easytier_route(route) for route in routes]
    if not all(taken):
        raise ValueError("a route is not an IPv4 subnet route")
    lines = [
        f'instance_name = "{network_name}"',
        f'hostname = "{hostname}"',
        "dhcp = true",
        "listeners = []",
        "routes = [" + ", ".join(f'"{route}"' for route in taken) + "]",
        "",
        "[network_identity]",
        f'network_name = "{network_name}"',
        f'network_secret = "{_escaped(network_secret)}"',
        "",
        "[[peer]]",
        f'uri = "{peer.rstrip("/")}"',
        "",
        "[flags]",
        f'relay_network_whitelist = "{network_name}"',
    ]
    return "\n".join(lines) + "\n"


def _escaped(value: str) -> str:
    """One TOML basic string's contents, backslashes, quotes and line ends escaped."""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return escaped.replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
