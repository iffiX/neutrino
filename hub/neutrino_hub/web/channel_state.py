"""The two state documents the hub pushes, and when it pushes them.

An agent's state is what its device is to host, composed from
``config/devices/<id>/``; a client's state is the published service list
resolved for the scope its socket arrived from, the apps those entries
belong to, whether it is switched off, the join material of every running
overlay and the machines it may open a shell or run a command on, each as
far as its permission allows, whether it may open the hub's panel and the
way its socket reached the hub; every entry names the machine that provides
it. Both name every address the hub answers the channel on. Each
carries the hash the peer's reports name back; a client's is computed on the
resolved list, so the same list hashes differently for two scopes. An agent
is pushed its state on a connection's first report whose hash differs, a
client on any report whose hash differs; after that a push happens when the
hub's own copy changes, through the functions here.
"""

import hashlib
import json
import socket
import threading

from neutrino_hub.exceptions import AgentOfflineError, StreamRefusedError
from neutrino_hub.modules.channel.constants import (
    CHANNEL_ROLE_AGENT,
    CHANNEL_ROLE_CLIENT,
)
from neutrino_hub.modules.clients.constants import (
    CLIENT_PERMISSION_OVERLAY,
    CLIENT_PERMISSION_PANEL,
    CLIENT_PERMISSION_TERMINAL,
)
from neutrino_hub.modules.clients.permissions import (
    client_permission,
    entry_device_id,
    entry_host,
    entry_machine_id,
    entry_row_id,
    is_permitted,
    terminal_row_id,
)
from neutrino_hub.modules.clients.registry import ClientRegistry
from neutrino_hub.modules.clients.services import device_owners
from neutrino_hub.modules.devices.constants import DEVICE_TERMINAL_MODULE
from neutrino_hub.modules.devices.registry import DeviceRegistry
from neutrino_hub.modules.services.collector import catalog_entries
from neutrino_hub.modules.frp.constants import (
    FRP_CHMLFRP,
    FRP_OPENFRP,
    FRP_SAKURAFRP,
    FRP_SERVER,
)
from neutrino_hub.modules.services.constants import (
    SERVICES_APP_ENTRY_TYPES,
    SERVICES_REACHED_SSH_RELAY,
    SERVICES_SOURCE_DECLARED,
)
from neutrino_hub.system.machine import machine_id
from neutrino_hub.modules.services.host_scope import (
    HostScope,
    link_scope,
    reached_through,
    scope_of,
)
from neutrino_hub.utils.peer_address import unmapped
from neutrino_hub.web import channel_overlay
from neutrino_hub.web.channel_addresses import channel_urls, frp_url, relay_url
from neutrino_hub.web.identity import hub_name
from neutrino_hub.web.shell_bridge import client_owner, device_name, sessions_for


def agent_state(runtime, device_id: str) -> dict:
    """The ``state`` frame's body for one device.

    Args:
        runtime: The shared runtime.
        device_id: The device.

    Returns:
        ``{hash, modules, desktop}``.
    """
    state_hash, document = runtime.desired_state_for(device_id)
    return {"hash": state_hash, **document}


def client_state(runtime, client_id: str) -> dict:
    """The ``state`` frame's body for one client.

    Args:
        runtime: The shared runtime.
        client_id: The client; one that is switched off, or gone, is
            handed an empty list, and one that is on is handed the entries
            its permission allows by kind and by the device providing them,
            the overlays' join material when it is allowed ``overlay``, and
            the managed machines its ``terminal`` permission allows, each
            with the sessions :func:`sessions_for` gives it there, and
            whether it may open the hub's panel.

    Returns:
        ``{hash, is_disabled, services, apps, urls, ssh_relay_url,
        frps_url, sakurafrp_url, openfrp_url, chmlfrp_url, overlays, terminals, is_panel_allowed,
        reached_through}``, each of the three server addresses being the
        member of ``urls`` its way in adds, empty while it adds none, and
        ``apps`` the apps the allowed ``web``, ``port`` and ``ssh`` entries
        belong to.
    """
    registry = ClientRegistry()
    client = registry.get(client_id)
    is_disabled = client is None or client.is_disabled
    services = []
    apps = []
    overlays = []
    terminals = []
    is_panel_allowed = False
    if not is_disabled:
        permission = client_permission(registry, client)
        scope = runtime.client_scope.get(client_id) or link_scope("")
        own_machine_id = client.os_machine_id
        hub_device_id, device_ids_by_address = (
            device_owners(runtime) if permission.devices or own_machine_id else ("", {})
        )
        allowed = [
            entry
            for entry in runtime.published_services.entries_for(scope)
            if is_permitted(
                permission,
                entry["type"],
                entry_device_id(
                    entry,
                    hub_device_id=hub_device_id,
                    device_ids_by_address=device_ids_by_address,
                ),
                entry_row_id(entry),
            )
        ]
        services = _named_entries(runtime, allowed)
        _mark_own_machine(
            allowed,
            services,
            own_machine_id=own_machine_id,
            device_ids_by_address=device_ids_by_address,
        )
        apps = _apps_of(runtime, services)
        if is_permitted(permission, CLIENT_PERMISSION_OVERLAY):
            overlays = channel_overlay.overlay_materials(runtime)
        terminals = [
            terminal
            for terminal in _terminals(runtime, client_owner(client_id))
            if is_permitted(
                permission,
                CLIENT_PERMISSION_TERMINAL,
                terminal["device_id"],
                terminal_row_id(terminal["device_id"]),
            )
        ]
        is_panel_allowed = is_permitted(permission, CLIENT_PERMISSION_PANEL)
    urls = channel_urls(runtime)
    session = runtime.client_sessions.get(client_id)
    servers = {
        "ssh_relay_url": relay_url(),
        "frps_url": frp_url(FRP_SERVER),
        "sakurafrp_url": frp_url(FRP_SAKURAFRP),
        "openfrp_url": frp_url(FRP_OPENFRP),
        "chmlfrp_url": frp_url(FRP_CHMLFRP),
    }
    body = {
        "is_disabled": is_disabled,
        "services": services,
        "apps": apps,
        "urls": urls,
        **{key: url if url in urls else "" for key, url in servers.items()},
        "overlays": overlays,
        "terminals": terminals,
        "is_panel_allowed": is_panel_allowed,
        "reached_through": session.reached_through if session is not None else "",
    }
    serialized = json.dumps(body, sort_keys=True).encode("utf-8")
    return {"hash": hashlib.sha256(serialized).hexdigest()[:16], **body}


def note_client_scope(runtime, session, *, listener_port: int = 0) -> HostScope:
    """Settle the scope a client's session arrived from, and the way it
    reached the hub, and keep both while the session is its client's
    attached one.

    Args:
        runtime: The shared runtime.
        session: The client's admitted session.
        listener_port: The hub's port the socket arrived on; 0 when unknown.

    Returns:
        The scope.
    """
    peer_host = session.address
    scope = _client_scope(runtime, peer_host, getattr(session, "local_address", ""))
    is_ipv6 = ":" in unmapped(peer_host)
    reached = reached_through(
        peer_host,
        runtime.overlay_networks(is_ipv6=is_ipv6),
        runtime.interface_networks(is_ipv6=is_ipv6),
        listener_port=listener_port,
    )
    if runtime.client_sessions.get(session.key) is session:
        runtime.client_scope[session.key] = scope
        session.reached_through = reached
    return scope


# Each binding's push lock, by role and key. One state is composed and sent
# at a time, so the state composed last is the one sent last. A push under one
# of these locks stops for good, so nothing a compose reaches pushes on its thread.
_PUSH_LOCKS: dict = {}
_PUSH_LOCKS_GUARD = threading.Lock()


def push_state(runtime, role: str, key: str) -> None:
    """Hand one binding its state now, from outside the loop.

    Args:
        runtime: The shared runtime.
        role: ``agent`` or ``client``.
        key: The binding.

    Raises:
        AgentOfflineError: When the binding has no channel.
        StreamRefusedError: When the socket did not take it in time.
    """
    with _push_lock(role, key):
        _registry(runtime, role).push_state_from_thread(
            key, _compose(runtime, role, key)
        )


def offer_agent_state(runtime, session, held_hash: str) -> None:
    """Hand one agent its state when the agent has another, from outside the loop.

    Args:
        runtime: The shared runtime.
        session: The agent's live session.
        held_hash: The hash of the state the agent has.

    Raises:
        AgentOfflineError: When the agent has no channel.
        StreamRefusedError: When the socket did not take it in time.
    """
    with _push_lock(CHANNEL_ROLE_AGENT, session.key):
        document = agent_state(runtime, session.key)
        if document["hash"] != held_hash:
            runtime.agent_sessions.push_state_from_thread(session.key, document)
        session.offered_hash = document["hash"]


def push_states(runtime, role: str) -> None:
    """Hand every live binding of one role its state, where it changed.

    Args:
        runtime: The shared runtime.
        role: ``agent`` or ``client``.
    """
    registry = _registry(runtime, role)
    served = runtime.host_scopes() if role != CHANNEL_ROLE_AGENT else []
    for session in registry.sessions():
        if role != CHANNEL_ROLE_AGENT:
            held = runtime.client_scope.get(session.key)
            runtime.client_scope[session.key] = _client_scope(
                runtime, session.address, held.hub_address if held else "", served
            )
        with _push_lock(role, session.key):
            document = _compose(runtime, role, session.key)
            if document["hash"] == session.offered_hash:
                continue
            registry.send_json_from_thread(session.key, {"type": "state", **document})
            session.offered_hash = document["hash"]


def push_every_state(runtime) -> list:
    """Hand every live binding of both roles its state now, one at a time.

    Each push waits until the socket took the frame, agents first.

    Args:
        runtime: The shared runtime.

    Returns:
        The bindings whose socket ended or did not take the state in time.
    """
    unpushed = []
    for role in (CHANNEL_ROLE_AGENT, CHANNEL_ROLE_CLIENT):
        for key in _registry(runtime, role).keys():
            try:
                push_state(runtime, role, key)
            except (AgentOfflineError, StreamRefusedError):
                unpushed.append(key)
    return unpushed


def _client_scope(runtime, peer_host: str, reached_host: str, served=None):
    """The scope a client's socket arrived from.

    A client that came through the relay or a frp node arrives from
    loopback and dialled that server's address, which is no address of this
    hub; its scope names the hub by the hub's own name, so the hub's own
    entries show that name.

    Args:
        runtime: The shared runtime.
        peer_host: Where its socket comes from.
        reached_host: The address it connected to.
        served: The scopes the box serves; None reads them.

    Returns:
        ``link`` with the hub's name for a peer on loopback; else
        :func:`scope_of`'s answer.
    """
    if reached_through(peer_host, {}) == SERVICES_REACHED_SSH_RELAY:
        return link_scope(_hub_name())
    return scope_of(
        peer_host, reached_host, runtime.host_scopes() if served is None else served
    )


def _hub_name() -> str:
    """The hub's own name; empty when its identity does not read."""
    try:
        return hub_name()
    except (FileNotFoundError, ValueError):
        return ""


def _terminals(runtime, viewer: str) -> list:
    """Every managed machine, online or not, by its name, its presence, the
    Terminal module's enabled accounts and the shell sessions the viewer sees
    on it, oldest first."""
    held: dict = {}
    for session in sessions_for(runtime, viewer):
        held.setdefault(session["device_id"], []).append(session)
    return [
        {
            "device_id": device.id,
            "name": device_name(runtime, device),
            "is_online": runtime.agent_sessions.is_online(device.id),
            "accounts": runtime.desired_states.enabled_accounts(
                device.id, DEVICE_TERMINAL_MODULE
            ),
            "sessions": held.get(device.id, []),
        }
        for device in DeviceRegistry().all_stored()
        if device.is_managed
    ]


def _apps_of(runtime, services: list) -> list:
    """The apps the named entries belong to, in the order their first entry
    is listed, each with the machine name its entries carry."""
    named = {entry["app_id"]: entry for entry in services if entry.get("app_id")}
    if not named:
        return []
    apps = []
    for app in runtime.published_services.apps():
        entry = named.get(app["id"])
        if entry is None:
            continue
        apps.append(
            {
                "id": app["id"],
                "title": app["title"],
                "source": app["source"],
                "device_id": entry["device_id"],
                "device_name": entry["device_name"],
                "local_name": app["local_name"],
            }
        )
    return apps


def _named_entries(runtime, entries: list) -> list:
    """The catalog entries, each with ``device_id`` and ``device_name``: the
    machine providing it.

    An entry a device hosts names that device by its id and its name; one of
    the hub's own modules names the hub's machine; a declared record at a
    device's address names that device, and any other names nobody. Only an
    entry a managed machine provides carries an id; every other carries an
    empty one.
    """
    names = {}
    for device in DeviceRegistry().all_stored():
        names[device.id] = device_name(runtime, device)
    by_address = {
        address: names[device_id]
        for device_id, address in runtime.device_address.items()
        if address and device_id in names
    }
    hub_machine = socket.gethostname()
    named = []
    for entry, catalog in zip(entries, catalog_entries(entries)):
        device_id = entry.get("device_id") or ""
        if entry.get("source") == SERVICES_SOURCE_DECLARED:
            device_id = ""
        if device_id:
            provider = names.get(device_id, "")
        elif entry.get("source") == SERVICES_SOURCE_DECLARED:
            provider = by_address.get(entry_host(entry), "")
        else:
            provider = hub_machine
        if catalog["type"] not in SERVICES_APP_ENTRY_TYPES and catalog.get("app_id"):
            # A declared app's file entry belongs to its app and carries no
            # local port.
            catalog.pop("local_port", None)
        elif catalog["type"] not in SERVICES_APP_ENTRY_TYPES:
            catalog.pop("app_id", None)
            catalog.pop("name", None)
            catalog.pop("local_port", None)
        named.append({**catalog, "device_id": device_id, "device_name": provider})
    return named


def _mark_own_machine(
    entries: list, named: list, *, own_machine_id: str, device_ids_by_address: dict
) -> None:
    """Set ``is_own_machine`` on each named entry: whether the client's machine
    provides it; false on every one while the client names no machine."""
    if not own_machine_id:
        for composed in named:
            composed["is_own_machine"] = False
        return
    hub_machine_id = machine_id()
    machine_ids_by_device = {
        device.id: device.machine_id for device in DeviceRegistry().all_stored()
    }
    for entry, composed in zip(entries, named):
        composed["is_own_machine"] = (
            entry_machine_id(
                entry,
                hub_machine_id=hub_machine_id,
                device_ids_by_address=device_ids_by_address,
                machine_ids_by_device=machine_ids_by_device,
            )
            == own_machine_id
        )


def _push_lock(role: str, key: str) -> threading.Lock:
    """One binding's push lock, made at its first push."""
    with _PUSH_LOCKS_GUARD:
        return _PUSH_LOCKS.setdefault((role, key), threading.Lock())


def _compose(runtime, role: str, key: str) -> dict:
    if role == CHANNEL_ROLE_AGENT:
        return agent_state(runtime, key)
    return client_state(runtime, key)


def _registry(runtime, role: str):
    if role == CHANNEL_ROLE_AGENT:
        return runtime.agent_sessions
    return runtime.client_sessions
