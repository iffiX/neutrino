"""What a client is handed when it opens a ``service`` or a ``connect`` stream.

A ``service {is_panel: true}`` stream is answered with a panel sign-in
token for a client that holds the ``panel`` permission.

A ``service`` frame's reply is the material: ``{password}`` for a desktop,
``{api_key, model}`` for the AI gateway, ``{token}`` for a VS Code
instance, and for a CloudCLI, code-server or Codeg instance and for a
container module's page, Hermes WebUI's and Ayakaleaf's, a ``{token}``
minted for that one answer, ``{account, private_key,
host_key}`` for an ``ssh`` entry and ``{user, password}`` for a machine's
share. The published list carries no secret; this is where the one secret a
service takes from the hub is opened, for one reply.

A ``connect`` stream is judged by the same checks, with the stream limit
among them, and is answered with where its bytes go: a managed machine's
agent at a port, or an address the hub's transport dials itself. An agent's
``connect``, opened by its AI gateway forward, names the ``ai`` entry and
goes to the gateway while that machine's AI tools setting is on.
"""

import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from neutrino_hub.exceptions import AgentOfflineError, VaultLockedError
from neutrino_hub.modules.channel.constants import (
    CHANNEL_CODE_BINDING_UNKNOWN,
    CHANNEL_CODE_CONNECT_LIMIT,
    CHANNEL_CONNECT_LOOPBACK,
    CHANNEL_CONNECT_STREAMS_MAX,
)
from neutrino_hub.modules.clients.ai_keys import client_credential
from neutrino_hub.modules.clients.constants import (
    CLIENT_CODE_DISABLED,
    CLIENT_CODE_PERMISSION_DENIED,
    CLIENT_CODE_RDP_NOT_SHARED,
    CLIENT_CODE_SERVICE_UNKNOWN,
    CLIENT_HOST_KEY_PATTERN,
    CLIENT_PERMISSION_PANEL,
    CLIENT_RDP_SERVICE_PREFIX,
)
from neutrino_hub.modules.clients.permissions import (
    client_permission,
    entry_device_id,
    entry_host,
    entry_row_id,
    is_permitted,
)
from neutrino_hub.modules.clients.registry import ClientRegistry
from neutrino_hub.modules.cliproxyapi.ops import load_config
from neutrino_hub.modules.devices.constants import (
    DEVICE_SAMBA_MODULE,
    DEVICE_SAMBA_PASSWORD_KEY,
    DEVICE_SSH_SERVER_KEY_KEY,
    DEVICE_SSH_SERVER_MODULE,
)
from neutrino_hub.modules.devices.module_table import (
    DEVICE_MODULE_ROWS,
    account_program_rows,
)
from neutrino_hub.modules.devices.registry import DeviceRegistry
from neutrino_hub.system.machine import machine_id
from neutrino_hub.modules.services.collector import catalog_entries
from neutrino_hub.modules.services.constants import (
    SERVICES_CODE_ENTRY_UNKNOWN,
    SERVICES_PORT_PROTOCOLS,
    SERVICES_PROTOCOL_TCP,
    SERVICES_AI_ID,
    SERVICES_SAMBA_DEFAULT_PORT,
    SERVICES_SOURCE_DECLARED,
    SERVICES_SOURCE_MODULE,
    SERVICES_TYPE_AI,
    SERVICES_TYPE_FILE,
    SERVICES_TYPE_PORT,
    SERVICES_TYPE_RDP,
    SERVICES_TYPE_SSH,
    SERVICES_TYPE_WEB,
)
from neutrino_hub.modules.services.host_scope import (
    HostScope,
    link_scope,
)

# The port a web entry's url stands for when it names none, by its scheme.
SCHEME_PORTS = {"http": 80, "https": 443}


@dataclass(frozen=True)
class ConnectTarget:
    """Where the bytes of one ``connect`` stream go.

    Attributes:
        device_id: The managed machine whose agent is opened ``connect
            {port}``; empty when the hub dials ``host`` itself.
        host: The address the hub dials; empty for a machine's agent.
        port: The port, on the machine or at ``host``.
        kind: The permission kind the stream falls under: the entry's type,
            or ``panel``.
        provider: The machine the permission's device lists judge it by,
            empty for none.
        protocol: ``tcp``, or ``udp`` for a UDP ``port`` entry.
        row_id: The entry's row id in a permission, empty for ``ai`` and
            the panel.
    """

    device_id: str
    host: str
    port: int
    kind: str = field(default="", compare=False)
    provider: str = field(default="", compare=False)
    protocol: str = SERVICES_PROTOCOL_TCP
    row_id: str = field(default="", compare=False)


@dataclass(frozen=True)
class AppOpen:
    """What the panel's Open of one ``web`` entry needs.

    Attributes:
        entry_id: The entry's id.
        scheme: ``http`` or ``https``, the entry's url's.
        device_id: The managed machine that hosts it; empty for a declared
            app.
        host: The declared app's host, which the hub dials; empty for a
            machine's entry.
        port: The entry's port.
        token: The token the forwarder signs the browser in with; empty for
            an entry that takes none.
        has_forwarder: Whether a forwarder of the agent's serves the page,
            the entry's ``is_token_required``.
    """

    entry_id: str
    scheme: str
    device_id: str
    host: str
    port: int
    token: str = ""
    has_forwarder: bool = False


def service_material(runtime, client_id: str, entry_id: str) -> tuple:
    """The material one published entry takes, judged for one client now.

    Args:
        runtime: The shared runtime.
        client_id: The client asking.
        entry_id: The published entry's id.

    Returns:
        ``(code, params)``: the close of the stream. An empty code makes the
        params the material; a type that takes no material closes empty.
    """
    registry = ClientRegistry()
    client = registry.get(client_id)
    code, params = _client_refusal(client)
    if code:
        return code, params
    code, params, entry, raw = _judge_entry(runtime, registry, client, entry_id)
    if code:
        return code, params
    if entry["type"] == SERVICES_TYPE_RDP:
        share = _live_share(runtime, entry)
        return "", {"password": runtime.desired_states.seat_password(share.device_id)}
    if entry["type"] == SERVICES_TYPE_AI:
        credential = client_credential(
            registry, client, served_models=runtime.served_models
        )
        if credential is None:
            return VaultLockedError.code, {}
        return "", credential
    if entry["type"] == SERVICES_TYPE_SSH:
        return _ssh_material(runtime, raw, entry)
    if entry["type"] == SERVICES_TYPE_FILE:
        return _share_material(runtime, raw, entry)
    return web_material(runtime, entry, str(raw.get("device_id") or ""))


def web_material(runtime, entry: dict, device_id: str) -> tuple:
    """The token one ``web`` entry opens with, minted now.

    Args:
        runtime: The shared runtime, which opens the instances' secrets.
        entry: The entry, with its ``description_code`` and
            ``description_params``.
        device_id: The machine that hosts it.

    Returns:
        ``(code, params)``: an empty code with ``{token}`` for a VS Code,
        code-server, CloudCLI, Codeg, DeepSeek Harness or SiYuan instance and
        for a forwarded module's page, an empty code and no params for any
        other entry, or ``vault_locked`` when the secret does not open.
    """
    code = str(entry.get("description_code") or "")
    page = _page_row(code)
    if page is not None:
        token = runtime.desired_states.module_token(device_id, page.name)
        if not token:
            return VaultLockedError.code, {}
        return "", {"token": token}
    row = _instance_row(code)
    if row is not None:
        params = entry.get("description_params") or {}
        account = str(params.get("account", "") or "")
        token = runtime.desired_states.instance_token(device_id, row.name, account)
        if not token:
            return VaultLockedError.code, {}
        return "", {"token": token}
    return "", {}


def app_open(runtime, entry_id: str) -> tuple:
    """What the panel's Open of one ``web`` entry needs, judged now.

    Args:
        runtime: The shared runtime.
        entry_id: The entry's id.

    Returns:
        ``(code, params, opened)``: ``entry_unknown {entry_id}`` for an id
        that names no ``web`` entry the hub publishes now,
        ``agent_offline`` while its machine has no session, or
        ``vault_locked``, each with None; else an empty code, empty params
        and the :class:`AppOpen`.
    """
    entry = _unresolved_entry(runtime, entry_id)
    if entry.get("type") != SERVICES_TYPE_WEB:
        return SERVICES_CODE_ENTRY_UNKNOWN, {"entry_id": entry_id}, None
    device_id = str(entry.get("device_id") or "")
    if device_id:
        host = ""
        if not runtime.agent_sessions.is_online(device_id):
            return AgentOfflineError.code, {"device": device_id}, None
    elif entry.get("source") == SERVICES_SOURCE_DECLARED:
        host = entry_host(entry)
    else:
        return SERVICES_CODE_ENTRY_UNKNOWN, {"entry_id": entry_id}, None
    code, material = web_material(runtime, entry, device_id)
    if code:
        return code, material, None
    payload = entry.get("payload") or {}
    url = urlsplit(str(payload.get("url", "") or ""))
    return (
        "",
        {},
        AppOpen(
            entry_id=entry_id,
            scheme="https" if url.scheme == "https" else "http",
            device_id=device_id,
            host=host,
            port=entry_port(entry),
            token=str(material.get("token", "") or ""),
            has_forwarder=payload.get("is_token_required") is True,
        ),
    )


def panel_material(runtime, client_id: str) -> tuple:
    """A panel sign-in token for one client, judged now.

    Args:
        runtime: The shared runtime, which holds the panel's tokens.
        client_id: The client asking.

    Returns:
        ``(code, params)``: the close of a ``service {is_panel: true}``
        stream; an empty code with ``{token}``, or ``binding_unknown``,
        ``client_disabled`` or ``permission_denied {kind: panel}``.
    """
    registry = ClientRegistry()
    client = registry.get(client_id)
    code, params = _client_refusal(client)
    if code:
        return code, params
    if not is_permitted(client_permission(registry, client), CLIENT_PERMISSION_PANEL):
        return CLIENT_CODE_PERMISSION_DENIED, {"kind": CLIENT_PERMISSION_PANEL}
    return "", {"token": runtime.panel_tokens.mint(client.id)}


def connect_target(
    runtime, client_id: str, args: dict, *, open_count: int, panel_port: int
) -> tuple:
    """Where one ``connect`` stream goes, judged for one client now.

    The checks are the ``service`` stream's, in its order, with the stream
    limit after the client's own two.

    Args:
        runtime: The shared runtime.
        client_id: The client asking.
        args: The open's arguments: ``{id}`` for a published entry, or
            ``{is_panel: true}`` for the hub's own panel.
        open_count: How many ``connect`` streams the client's socket holds
            open besides this one.
        panel_port: The port the panel answers plain HTTP on.

    Returns:
        ``(code, params, target)``: a refusal and None, or an empty code,
        empty params and the :class:`ConnectTarget`.
    """
    registry = ClientRegistry()
    client = registry.get(client_id)
    code, params = _client_refusal(client)
    if code:
        return code, params, None
    if open_count >= CHANNEL_CONNECT_STREAMS_MAX:
        return CHANNEL_CODE_CONNECT_LIMIT, {"limit": CHANNEL_CONNECT_STREAMS_MAX}, None
    if args.get("is_panel") is True:
        if not is_permitted(
            client_permission(registry, client), CLIENT_PERMISSION_PANEL
        ):
            return (
                CLIENT_CODE_PERMISSION_DENIED,
                {"kind": CLIENT_PERMISSION_PANEL},
                None,
            )
        return (
            "",
            {},
            ConnectTarget(
                "",
                CHANNEL_CONNECT_LOOPBACK,
                int(panel_port),
                kind=CLIENT_PERMISSION_PANEL,
            ),
        )
    entry_id = str(args.get("id", "") or "")
    code, params, entry, raw = _judge_entry(runtime, registry, client, entry_id)
    if code:
        return code, params, None
    kind = entry["type"]
    hub_device_id, device_ids_by_address = device_owners(runtime)
    provider = entry_device_id(
        raw,
        hub_device_id=hub_device_id,
        device_ids_by_address=device_ids_by_address,
    )
    if kind == SERVICES_TYPE_AI:
        port = load_config().listen_port
        target = ConnectTarget("", CHANNEL_CONNECT_LOOPBACK, port)
    elif raw.get("device_id"):
        target = ConnectTarget(str(raw["device_id"]), "", entry_port(raw))
    elif raw.get("source") == SERVICES_SOURCE_DECLARED:
        declared = _unresolved_entry(runtime, entry_id) or raw
        target = ConnectTarget("", entry_host(declared), entry_port(declared))
    else:
        return CLIENT_CODE_SERVICE_UNKNOWN, {"service_id": entry_id}, None
    return (
        "",
        {},
        ConnectTarget(
            target.device_id,
            target.host,
            target.port,
            kind=kind,
            provider=provider,
            protocol=entry_protocol(raw),
            row_id=entry_row_id(raw),
        ),
    )


def agent_connect_target(runtime, device_id: str, args: dict) -> tuple:
    """Where one ``connect`` stream an agent opened goes, judged now.

    Args:
        runtime: The shared runtime, which holds the devices' AI tools
            settings.
        device_id: The device whose agent opened the stream.
        args: The open's arguments, ``{id}``.

    Returns:
        ``(code, params, target)``: ``service_unknown {service_id}`` for an
        id other than the ``ai`` entry's, ``permission_denied {kind: ai}``
        while no account of the device has a tool's row on, no SiYuan or
        DeepSeek Harness instance there holds a key and no container module
        installed there uses the gateway, each with None;
        else an
        empty code, empty params and the gateway on loopback.
    """
    entry_id = str(args.get("id", "") or "")
    if entry_id != SERVICES_AI_ID:
        return CLIENT_CODE_SERVICE_UNKNOWN, {"service_id": entry_id}, None
    states = runtime.desired_states
    if not (
        states.is_ai_tools_enabled(device_id)
        or states.has_instance_keys(device_id)
        or states.has_gateway_module(device_id)
    ):
        return CLIENT_CODE_PERMISSION_DENIED, {"kind": SERVICES_TYPE_AI}, None
    return (
        "",
        {},
        ConnectTarget(
            "",
            CHANNEL_CONNECT_LOOPBACK,
            load_config().listen_port,
            kind=SERVICES_TYPE_AI,
            provider=device_id,
        ),
    )


def entry_protocol(entry: dict) -> str:
    """The protocol one published entry is reached over.

    Args:
        entry: The entry.

    Returns:
        A ``port`` entry's ``protocol``, ``tcp`` when it names none or names
        neither; ``tcp`` for every other type.
    """
    if entry.get("type") != SERVICES_TYPE_PORT:
        return SERVICES_PROTOCOL_TCP
    protocol = (entry.get("payload") or {}).get("protocol")
    return protocol if protocol in SERVICES_PORT_PROTOCOLS else SERVICES_PROTOCOL_TCP


def entry_port(entry: dict) -> int:
    """The port one published entry answers on.

    Args:
        entry: The entry.

    Returns:
        A ``web`` entry's url port, 80 or 443 by its scheme when the url
        names none; a ``port`` or ``rdp`` entry's ``port``; 445 for a
        ``file`` entry; 0 for any other.
    """
    payload = entry.get("payload") or {}
    if entry.get("type") == SERVICES_TYPE_WEB:
        parts = urlsplit(str(payload.get("url", "") or ""))
        try:
            port = parts.port
        except ValueError:
            return 0
        return port or SCHEME_PORTS.get(parts.scheme, 0)
    if entry.get("type") in (SERVICES_TYPE_PORT, SERVICES_TYPE_SSH, SERVICES_TYPE_RDP):
        try:
            return int(payload.get("port") or 0)
        except (TypeError, ValueError):
            return 0
    if entry.get("type") == SERVICES_TYPE_FILE:
        return SERVICES_SAMBA_DEFAULT_PORT
    return 0


def device_owners(runtime) -> tuple:
    """What :func:`entry_device_id` needs to tell which device provides an entry.

    Args:
        runtime: The shared runtime, for the addresses devices are reached at.

    Returns:
        ``(hub_device_id, device_ids_by_address)``: the stored device this
        machine is, empty when none is; and every stored device's id by the
        address it is reached at, the hub's own device at every address of
        the box.
    """
    own_machine = machine_id()
    stored = DeviceRegistry().all_stored()
    hub_device_id = next(
        (
            device.id
            for device in stored
            if own_machine and device.machine_id == own_machine
        ),
        "",
    )
    stored_ids = {device.id for device in stored}
    device_ids_by_address = {
        address: device_id
        for device_id, address in runtime.device_address.items()
        if address and device_id in stored_ids
    }
    if hub_device_id:
        for address in runtime.published_services.hub_addresses():
            device_ids_by_address.setdefault(address, hub_device_id)
    return hub_device_id, device_ids_by_address


def _client_refusal(client) -> tuple:
    """Whether a client may ask for anything now, as ``(code, params)``."""
    if client is None:
        return CHANNEL_CODE_BINDING_UNKNOWN, {}
    if client.is_disabled:
        return CLIENT_CODE_DISABLED, {}
    return "", {}


def _judge_entry(runtime, registry, client, entry_id: str) -> tuple:
    """Whether one client may use one published entry now.

    Returns:
        ``(code, params, entry, raw)``: a refusal with no entry; or an empty
        code, the entry as the client's list carries it, and the composed
        entry with the fields that say who hosts it.
    """
    scope = runtime.client_scope.get(client.id) or link_scope("")
    entry = _entry(runtime, scope, entry_id)
    if entry is None:
        return CLIENT_CODE_SERVICE_UNKNOWN, {"service_id": entry_id}, None, None
    raw = _raw_entry(runtime, scope, entry_id)
    permission = client_permission(registry, client)
    provider = ""
    if permission.devices.get(entry["type"]):
        hub_device_id, device_ids_by_address = device_owners(runtime)
        provider = entry_device_id(
            raw,
            hub_device_id=hub_device_id,
            device_ids_by_address=device_ids_by_address,
        )
    if not is_permitted(permission, entry["type"], provider, entry_row_id(raw)):
        return CLIENT_CODE_PERMISSION_DENIED, {"kind": entry["type"]}, None, None
    if entry["type"] == SERVICES_TYPE_RDP and _live_share(runtime, entry) is None:
        return CLIENT_CODE_RDP_NOT_SHARED, {"service_id": entry["id"]}, None, None
    return "", {}, entry, raw


def _entry(runtime, scope: HostScope, entry_id: str) -> "dict | None":
    """The published entry one id names, resolved for the client's scope."""
    for entry in catalog_entries(runtime.published_services.entries_for(scope)):
        if entry["id"] == entry_id:
            return entry
    return None


def _raw_entry(runtime, scope: HostScope, entry_id: str) -> dict:
    """The composed entry one id names, with the fields that say who hosts it."""
    for entry in runtime.published_services.entries_for(scope):
        if entry["id"] == entry_id:
            return entry
    return {}


def _unresolved_entry(runtime, entry_id: str) -> dict:
    """The entry one id names as it was composed, before a scope rewrote it."""
    entries, _ = runtime.published_services.entries()
    for entry in entries:
        if entry["id"] == entry_id:
            return entry
    return {}


def _ssh_material(runtime, raw: dict, entry: dict) -> tuple:
    """The key and the host key an ``ssh`` entry's client takes.

    Returns:
        ``("", {account, private_key, host_key})``, or ``vault_locked`` when
        the account's key does not open.
    """
    device_id = str(raw.get("device_id") or "")
    account = str(entry["payload"].get("account", "") or "")
    private_key = runtime.desired_states.account_secret(
        device_id, DEVICE_SSH_SERVER_MODULE, account, DEVICE_SSH_SERVER_KEY_KEY
    )
    if not private_key:
        return VaultLockedError.code, {}
    return "", {
        "account": account,
        "private_key": private_key,
        "host_key": host_key_of(runtime, device_id, account),
    }


def _share_material(runtime, raw: dict, entry: dict) -> tuple:
    """The SMB login a machine's share is mounted with.

    A folder share's entry logs in as the account its payload names, and a
    Home share's as the account the share is named after. A declared app's
    ``file`` entry has no login the hub knows: its reply is empty, and the
    person types the login on the client.

    Returns:
        ``("", {user, password})`` for a machine's share, ``("", {})`` for a
        declared one, or ``vault_locked`` when the password does not open.
    """
    device_id = str(raw.get("device_id") or "")
    if raw.get("source") != SERVICES_SOURCE_MODULE or not device_id:
        return "", {}
    payload = entry["payload"]
    account = str(payload.get("account", "") or payload.get("share", "") or "")
    users = payload.get("users") or []
    password = runtime.desired_states.account_secret(
        device_id, DEVICE_SAMBA_MODULE, account, DEVICE_SAMBA_PASSWORD_KEY
    )
    if not password:
        return VaultLockedError.code, {}
    return "", {"user": str(users[0]) if users else account, "password": password}


def host_key_of(runtime, device_id: str, account: str) -> str:
    """The public host key one account's instance of a machine's SSH server last reported.

    Args:
        runtime: The shared runtime, for the agents' reports.
        device_id: The machine.
        account: The account whose instance it is.

    Returns:
        The key in OpenSSH form, ``<type> <base64>``; empty while the
        machine has not reported it or reported anything else.
    """
    report = runtime.agent_sessions.reports().get(device_id) or {}
    modules = report.get("modules") if isinstance(report, dict) else None
    status = (
        (modules or {}).get(DEVICE_SSH_SERVER_MODULE)
        if isinstance(modules, dict)
        else None
    )
    details = status.get("details") if isinstance(status, dict) else None
    if not isinstance(details, dict):
        return ""
    for instance in details.get("instances") or []:
        if isinstance(instance, dict) and instance.get("account") == account:
            key = str(instance.get("host_key", "") or "")
            return key if re.match(CLIENT_HOST_KEY_PATTERN, key) else ""
    return ""


def _instance_row(description_code: str):
    """The row of the program run as an account whose entries carry a code."""
    for row in account_program_rows():
        if row.description_code == description_code:
            return row
    return None


def _page_row(description_code: str):
    """The row of the module whose one page per device carries a code and opens with a token."""
    for row in DEVICE_MODULE_ROWS:
        if row.is_account_layer or row.description_code != description_code:
            continue
        if row.has_forwarder and row.token_field:
            return row
    return None


def _live_share(runtime, entry: dict):
    """The desktop share an ``rdp`` entry names, None once it stopped."""
    device_id = entry["id"][len(CLIENT_RDP_SERVICE_PREFIX) :]
    for share in runtime.device_shares.live():
        if share.device_id == device_id:
            return share
    return None
