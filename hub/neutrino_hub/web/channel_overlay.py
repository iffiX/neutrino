"""What a client needs to join the hub's overlays as an ordinary peer.

NetBird's material is the kept setup key, its management plane and the hub's
name on the overlay. EasyTier's follows its mode: in manual mode the network's
name, its secret and the address the hub's engine listens on; in console mode
the console's address and whether it runs in secure mode. Both EasyTier
shapes name the hub's own address on the overlay. The state frame and the
enrolment link carry the same list, one object per running overlay with
material, the preferred first; empty when there is nothing to join.

Tailscale's object names the tailnet and the hub's place on it, and carries
no key in a state: a client link carries a key made for it, and a client
asks for one with ``overlay_key`` when it joins.
"""

import asyncio
import ipaddress

from neutrino_hub.exceptions import (
    AgentOfflineError,
    TailscaleApiError,
    VaultLockedError,
)
from neutrino_hub.modules.channel.constants import (
    CHANNEL_CODE_OVERLAY_UNKNOWN,
    CHANNEL_FRAME_REPLY,
)
from neutrino_hub.modules.clients.constants import (
    CLIENT_CODE_PERMISSION_DENIED,
    CLIENT_PERMISSION_OVERLAY,
)
from neutrino_hub.modules.clients.permissions import client_permission, is_permitted
from neutrino_hub.modules.clients.registry import ClientRegistry
from neutrino_hub.modules.easytier.constants import (
    EASYTIER_MODE_CONSOLE,
    EASYTIER_MODE_MANUAL,
    EASYTIER_PEER_PORT,
)
from neutrino_hub.modules.easytier.ops import EasyTierStatusReader
from neutrino_hub.modules.easytier.ops import read_stored as read_easytier
from neutrino_hub.modules.overlay.config import enabled_providers
from neutrino_hub.modules.overlay.constants import OVERLAY_EASYTIER
from neutrino_hub.modules.overlay.ops import overlay_parts
from neutrino_hub.modules.router.constants import ROUTER_ROLE_WAN
from neutrino_hub.modules.tailscale.config import read_tailscale
from neutrino_hub.modules.tailscale.constants import (
    TAILSCALE,
    TAILSCALE_CODE_NOT_CONFIGURED,
)
from neutrino_hub.modules.tailscale.ops import mint_key
from neutrino_hub.modules.router.link_status import device_addresses
from neutrino_hub.system.interface_traffic import default_route_interface


def overlay_materials(runtime) -> list:
    """The join material of every overlay this box runs.

    Args:
        runtime: The shared runtime, for the network configuration.

    Returns:
        One object per running overlay that has material, in the engine
        table's order: ``{provider, setup_key, management_url, fqdn,
        hub_address, hub_network}`` for NetBird; ``{provider, mode,
        network_name, network_secret, peer, hub_address, hub_network}`` for
        EasyTier in manual mode and ``{provider, mode, config_server,
        is_secure_mode, hub_address, hub_network}`` in console mode;
        ``{provider, tailnet, fqdn, hub_address, hub_network}`` for
        Tailscale. An
        overlay is left out when NetBird has no kept key, EasyTier has no
        network, no address to dial or no console address, or the vault is
        locked, and Tailscale when no OAuth client is stored or the hub
        holds no address on the tailnet.
    """
    materials = []
    parts = overlay_parts()
    for provider in enabled_providers(runtime.network()):
        if provider in parts:
            material = parts[provider]().material()
        elif provider == OVERLAY_EASYTIER:
            material = _easytier_material(runtime)
        else:
            material = None
        if material is not None:
            materials.append(material)
    return materials


def easytier_join_host(runtime) -> str:
    """What another machine dials to reach this box's EasyTier engine.

    Args:
        runtime: The shared runtime.

    Returns:
        An address of this box: the uplink's first, then the default
        route's device, then the others by name. Empty when this box holds
        no address outside its overlays.
    """
    addresses = device_addresses()
    network = runtime.network()
    overlays = set(network.overlay_device_names)
    uplinks = [
        interface.name
        for interface in network.interfaces
        if interface.role == ROUTER_ROLE_WAN
    ]
    for name in uplinks + [default_route_interface()] + sorted(addresses):
        if name in overlays or name not in addresses:
            continue
        return addresses[name].split("/")[0]
    return ""


def _easytier_material(runtime) -> "dict | None":
    """What a client joins the hub's EasyTier network with in its mode, or None."""
    config = read_easytier()
    if not config.is_configured:
        return None
    if config.is_console_mode:
        try:
            config_server = config.config_server()
        except ValueError:
            return None
        instances = EasyTierStatusReader().instances()
        return {
            "provider": OVERLAY_EASYTIER,
            "mode": EASYTIER_MODE_CONSOLE,
            "config_server": config_server,
            "is_secure_mode": config.is_secure_mode,
            "hub_address": _host(instances[0].address) if instances else "",
            "hub_network": _network(instances[0].address) if instances else "",
        }
    host = easytier_join_host(runtime)
    if not host:
        return None
    try:
        secret = config.secret()
    except ValueError:
        return None
    return {
        "provider": OVERLAY_EASYTIER,
        "mode": EASYTIER_MODE_MANUAL,
        "network_name": config.network_name,
        "network_secret": secret,
        "peer": f"tcp://{host}:{EASYTIER_PEER_PORT}",
        "hub_address": _host(config.address),
        "hub_network": _network(config.address),
    }


def _host(address: str) -> str:
    """An address without its prefix length."""
    return address.split("/")[0]


def _network(address: str) -> str:
    """The network of an address with its prefix length; empty for none."""
    try:
        return str(ipaddress.ip_interface(address).network) if "/" in address else ""
    except ValueError:
        return ""


def with_link_keys(overlays: list, *, name: str, transport=None) -> list:
    """The overlay objects of a client link, Tailscale's with a key made for it.

    Args:
        overlays: What :func:`overlay_materials` gave.
        name: The client's name, for the key's description.
        transport: As :class:`neutrino_hub.modules.tailscale.api.TailscaleApi`
            takes it.

    Returns:
        The objects in their order; Tailscale's carries ``auth_key`` when
        Tailscale made one, and is as it was when it refused or did not
        answer.
    """
    linked = []
    for material in overlays:
        if material.get("provider") == TAILSCALE:
            try:
                key = mint_key(read_tailscale(), name=name, transport=transport)
            except (TailscaleApiError, VaultLockedError, ValueError):
                key = ""
            if key:
                material = {**material, "auth_key": key}
        linked.append(material)
    return linked


async def answer_overlay_key(runtime, session, frame: dict) -> None:
    """Reply to a client's ``overlay_key`` with a key made for it.

    Args:
        runtime: The shared runtime.
        session: The client's session.
        frame: ``{type, request, provider}``.
    """
    request = str(frame.get("request", "") or "")
    provider = str(frame.get("provider", "") or "")
    code, params = await asyncio.to_thread(_overlay_key, runtime, session.key, provider)
    try:
        await session.send_json(
            {
                "type": CHANNEL_FRAME_REPLY,
                "request": request,
                "code": code,
                "params": params,
            }
        )
    except AgentOfflineError:
        return


def _overlay_key(runtime, client_id: str, provider: str) -> tuple:
    """The key one client asked for, or the refusal.

    Returns:
        ``("", {auth_key})``, or a code and its params:
        ``permission_denied {kind: overlay}``, ``overlay_unknown {provider}``
        for an overlay that makes no keys or that the hub does not run, the
        Tailscale API's refusal with ``{detail}``, ``tailscale_not_configured``
        or ``vault_locked``.
    """
    registry = ClientRegistry()
    client = registry.get(client_id)
    if client is None or client.is_disabled:
        return CLIENT_CODE_PERMISSION_DENIED, {"kind": CLIENT_PERMISSION_OVERLAY}
    if not is_permitted(client_permission(registry, client), CLIENT_PERMISSION_OVERLAY):
        return CLIENT_CODE_PERMISSION_DENIED, {"kind": CLIENT_PERMISSION_OVERLAY}
    if provider != TAILSCALE or TAILSCALE not in enabled_providers(runtime.network()):
        return CHANNEL_CODE_OVERLAY_UNKNOWN, {"provider": provider}
    try:
        key = mint_key(read_tailscale(), name=client.name)
    except TailscaleApiError as error:
        return error.code, {"detail": error.detail}
    except VaultLockedError as error:
        return error.code, {}
    except ValueError:
        return TAILSCALE_CODE_NOT_CONFIGURED, {}
    return "", {"auth_key": key}
