"""Rendering the engine's start arguments and its network file from what the
panel stored.

Pure: strings in, strings out, no file and no process. The network file's
shape is the engine's own: running it with flags prints the equivalent file,
which is where this came from. The start arguments name that file in manual
mode. In console mode the console pushes the network and no file is
rendered; the console address, token included, reaches the engine as
``ET_CONFIG_SERVER`` from a root-only environment file and never on its
command line. The arguments reach the engine as a unit drop-in.
"""

from urllib.parse import urlsplit

from neutrino_hub.modules.easytier.config import EasyTierConfig
from neutrino_hub.modules.easytier.constants import (
    EASYTIER_CONFIG_SERVER_ENV,
    EASYTIER_DEVICE_NAME,
    EASYTIER_PEER_PORT,
    EASYTIER_RPC_PORTAL,
)


def render_config(
    config: EasyTierConfig,
    *,
    secret: str,
    hostname: str,
    device_name: str = EASYTIER_DEVICE_NAME,
    routes: "list | tuple" = (),
    own_hosts: frozenset = frozenset(),
) -> str:
    """Render ``easytier.toml``.

    Args:
        config: What the panel stored.
        secret: The network secret, already opened.
        hostname: What this box is called when the configuration names none.
        device_name: The tunnel device the engine is told to make; empty
            leaves the name to the engine.
        routes: The routes the peers offer that this box takes. The list
            takes the place of every route the peers offer, so an empty one
            takes none.
        own_hosts: The box's own addresses. A ``tcp`` or ``udp`` peer at
            one of them on the peer port is this box's own listener and is
            left out.

    Returns:
        The file's text.

    Raises:
        ValueError: If there is no network to render.
    """
    if not config.network_name or not secret:
        raise ValueError("there is no network to render")
    lines = [
        f'hostname = "{_escaped(config.hostname or hostname)}"',
    ]
    if config.address:
        lines.append(f'ipv4 = "{_escaped(config.address)}"')
    lines.append("listeners = [")
    for scheme in ("tcp", "udp"):
        lines.append(f'    "{scheme}://0.0.0.0:{EASYTIER_PEER_PORT}",')
    lines.append("]")
    lines.append("routes = [" + ", ".join(f'"{_escaped(r)}"' for r in routes) + "]")
    lines.append("")
    lines.append("[network_identity]")
    lines.append(f'network_name = "{_escaped(config.network_name)}"')
    lines.append(f'network_secret = "{_escaped(secret)}"')
    for uri in config.peers:
        if _is_own_listener(uri, own_hosts):
            continue
        lines.append("")
        lines.append("[[peer]]")
        lines.append(f'uri = "{_escaped(uri)}"')
    for cidr in config.exported_networks:
        lines.append("")
        lines.append("[[proxy_network]]")
        lines.append(f'cidr = "{_escaped(cidr)}"')
    lines.append("")
    lines.append("[flags]")
    if device_name:
        lines.append(f'dev_name = "{_escaped(device_name)}"')
    # The engine relays for every network it hears from unless it is told
    # otherwise, which would make this gateway carry strangers' traffic.
    lines.append(f'relay_network_whitelist = "{_escaped(config.network_name)}"')
    return "\n".join(lines) + "\n"


def render_arguments(config: EasyTierConfig, *, config_path: str) -> list:
    """The engine's start arguments for the stored mode.

    Args:
        config: What the panel stored.
        config_path: Where the network file is, read only in manual mode.

    Returns:
        The arguments after the engine's own path. The management portal is
        always named here, since the engine ignores one in a file. The
        console address is never among them.
    """
    portal = ["--rpc-portal", EASYTIER_RPC_PORTAL]
    if not config.is_console_mode:
        return ["-c", config_path, *portal]
    arguments = []
    if config.is_secure_mode:
        arguments.append("--secure-mode=true")
    return [*arguments, *portal]


def render_environment(*, config_server: str) -> str:
    """The environment file that hands the engine the console address.

    Args:
        config_server: The console address, already opened.

    Returns:
        The file's text, one ``ET_CONFIG_SERVER=<address>`` line.

    Raises:
        ValueError: If there is no console address.
    """
    if not config_server:
        raise ValueError("there is no console address to render")
    return f"{EASYTIER_CONFIG_SERVER_ENV}={config_server}\n"


def render_dropin(
    arguments: list, *, core_path: str, environment_path: str = ""
) -> str:
    """The unit drop-in that starts the engine with these arguments.

    Args:
        arguments: What :func:`render_arguments` returned.
        core_path: The engine's own path.
        environment_path: The environment file :func:`render_environment`
            renders, written root-only; empty for none.

    Returns:
        The drop-in's text: the environment file when there is one, an
        empty ``ExecStart=`` clearing the unit's own, then the full start
        line, every word quoted for systemd.
    """
    words = " ".join(_systemd_quoted(word) for word in [core_path, *arguments])
    environment = f"EnvironmentFile={environment_path}\n" if environment_path else ""
    return f"[Service]\n{environment}ExecStart=\nExecStart={words}\n"


def _is_own_listener(uri: str, own_hosts: frozenset) -> bool:
    """Whether a peer names this box's own peer port.

    Args:
        uri: The peer as stored.
        own_hosts: The box's own addresses.

    Returns:
        True for a ``tcp`` or ``udp`` peer at one of ``own_hosts`` on the
        peer port, the port the engine's own listeners take.
    """
    try:
        parts = urlsplit(uri)
        port = parts.port or EASYTIER_PEER_PORT
    except ValueError:
        return False
    return (
        parts.scheme in ("tcp", "udp")
        and parts.hostname in own_hosts
        and port == EASYTIER_PEER_PORT
    )


def _systemd_quoted(word: str) -> str:
    """One command line word as systemd reads it back unchanged.

    Args:
        word: The word.

    Returns:
        The word in double quotes, with backslashes and quotes escaped and
        the specifier and variable signs doubled.
    """
    escaped = (
        word.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("%", "%%")
        .replace("$", "$$")
    )
    return f'"{escaped}"'


def _escaped(value: str) -> str:
    """One TOML basic string's contents.

    Args:
        value: The text to put between quotes.

    Returns:
        The text with backslashes and quotes escaped.
    """
    return value.replace("\\", "\\\\").replace('"', '\\"')
