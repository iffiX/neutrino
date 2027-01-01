"""What the hub keeps of an agent's hello and its reports.

An agent's socket opens with one ``hello`` and then carries a ``report``
every few seconds. Both land in the runtime's memory alone, which is what
the panel reads: a machine's presence is true only while this hub runs.

A report is read by its sections: ``machine``, ``network``, ``modules``,
``desktop`` and ``error``. It writes four things. The seat password: a
machine reporting the remote desktop host present is given one, sealed
under the vault's data key, the first time it says so. The MAC its socket
runs on, noted on the device's row when it is new. ``modules.json``: a
module the hub wanted ``absent`` that the machine now reports absent is
settled there, so the hub's state stops naming software it took off while
the module's row goes on saying what the person asked for. At the
first report on a socket that carries a module's row, the hub's record of
that module when it holds no ``want`` for it: what the machine hosts
becomes the hub's configuration and its want, and the hub's copy is the
one truth from then on. And the default account setup asked for the hub's
own machine, written as available and default at that machine's first
report that lists it.
"""

import logging

from neutrino_hub.exceptions import (
    AgentOfflineError,
    StreamRefusedError,
    VaultLockedError,
)
from neutrino_hub.modules.channel.constants import (
    CHANNEL_MODULE_CONFIGURED_WANTS,
    CHANNEL_MODULE_PRESENT_STATES,
    CHANNEL_MODULE_STATE_ABSENT,
    CHANNEL_MODULE_STATE_INSTALLED,
    CHANNEL_MODULE_STATE_RUNNING,
    CHANNEL_MODULE_STATE_STOPPED,
)
from neutrino_hub.modules.devices.accounts import is_account_name
from neutrino_hub.modules.devices.constants import (
    DEVICE_GITEA_MODULE,
    DEVICE_HUB_ADDRESS,
    DEVICE_OLLAMA_MODULE,
)
from neutrino_hub.modules.devices.engine_providers import (
    ensure_engine_key,
    reported_engine,
)
from neutrino_hub.modules.devices.module_import import (
    MODULE_IMPORTS,
    import_module_config,
)
from neutrino_hub.modules.devices.module_table import engine_module_names
from neutrino_hub.modules.devices.registry import DeviceRegistry
from neutrino_hub.modules.devices.setup_default import (
    apply_setup_default,
    is_setup_default_kept,
)
from neutrino_hub.modules.services.constants import SERVICES_RDP_PORT
from neutrino_hub.modules.services.host_scope import (
    lan_in_place_of_overlay,
    scope_of,
)
from neutrino_hub.system.machine import machine_id

LOGGER = logging.getLogger(__name__)


def record_hello(
    runtime, device, *, name: str, peer_host: str, reached_host: str
) -> None:
    """Take what a machine says it is when its socket opens.

    Args:
        runtime: The shared runtime.
        device: The device the token resolved to.
        name: What the hello called the machine.
        peer_host: Where the socket comes from; the device's address until
            a report names one, and what settles the scope it arrived from.
        reached_host: The address the machine connected to.
    """
    key = device.id
    if name:
        runtime.device_hostname[key] = name
    if peer_host:
        runtime.device_address[key] = _recorded_address(runtime, device, peer_host)
    runtime.device_scope[key] = scope_of(
        peer_host or runtime.device_address.get(key, ""),
        reached_host,
        runtime.host_scopes(),
    )


def record_report(
    runtime,
    device,
    report: dict,
    *,
    peer_host: str = "",
    new_rows: "set | frozenset" = frozenset(),
) -> None:
    """Take one report: what is true of the machine right now.

    Args:
        runtime: The shared runtime.
        device: The device the socket belongs to.
        report: The report message.
        peer_host: Where the socket comes from, the address recorded when
            the report's link names none.
        new_rows: The modules whose row no earlier report on the socket
            carried, the hub's record of each it holds no want for made to
            match the machine.
    """
    key = device.id
    _record_machine(runtime, key, report.get("machine"))
    _record_network(runtime, device, report.get("network"), peer_host=peer_host)
    modules = report.get("modules")
    modules = dict(modules) if isinstance(modules, dict) else {}
    runtime.device_modules[key] = modules
    is_settled = _settle_absent(runtime, key, modules)
    is_adopted = _adopt_modules(
        runtime,
        key,
        {name: status for name, status in modules.items() if name in new_rows},
    )
    is_shared = _adopt_desktop_share(runtime, key, report.get("desktop"))
    is_seated = _ensure_seat_password(runtime, key)
    is_keyed = _ensure_engine_keys(runtime, key)
    is_defaulted = _apply_setup_default(runtime, device)
    if is_settled or is_adopted or is_shared or is_seated or is_keyed or is_defaulted:
        _push_state(runtime, key)
    if is_adopted or is_defaulted:
        runtime.published_services.schedule_refresh()
    record_desktop_share(
        runtime,
        device,
        report.get("desktop") or {},
        runtime.device_address.get(key, ""),
    )
    _follow_engines(runtime, key, modules)
    error = report.get("error")
    if isinstance(error, dict) and error.get("code"):
        runtime.device_last_error[key] = {
            "code": str(error.get("code")),
            "params": dict(error.get("params") or {}),
        }
    else:
        runtime.device_last_error.pop(key, None)


def record_offline(runtime, device, *, is_control_lost: bool = False) -> None:
    """Take a socket ending: whatever the machine hosted stops with it.

    The machine's kept Ollama models are checked no more until a report
    follows them again.

    Args:
        runtime: The shared runtime.
        device: The device whose socket ended.
        is_control_lost: Whether the session ended with the panel's control
            connection to the transport. The gateway keeps the machine's
            engines then.
    """
    record_desktop_share(runtime, device, {}, runtime.device_address.get(device.id, ""))
    runtime.ollama_kept.drop(device.id)
    if not is_control_lost:
        runtime.engine_providers.drop(device.id)


def link_address(network: dict, peer_host: str) -> str:
    """Where a machine is: the address its socket leaves by, else the peer's.

    Args:
        network: The message's ``network`` section.
        peer_host: Where the socket comes from, the fallback.

    Returns:
        ``network.link.address`` when the message names one, else
        ``peer_host``.
    """
    link = network.get("link") if isinstance(network, dict) else None
    address = str(link.get("address", "") or "") if isinstance(link, dict) else ""
    return address or peer_host


def record_desktop_share(runtime, device, share: dict, host: str) -> None:
    """Take one machine's word on whether its desktop is shared.

    Only a machine's own agent declares this, and only for itself: the
    device the token resolved to is the one the share is recorded against.
    The address is where its channel comes from, never one the message
    names.

    Args:
        runtime: The shared runtime.
        device: The device the token resolved to.
        share: The message's ``desktop`` section.
        host: Where this machine's channel comes from.
    """
    key = device.id
    was_sharing = any(held.device_id == key for held in runtime.device_shares.live())
    is_shared = bool(share.get("is_shared")) if isinstance(share, dict) else False
    share_id = str(share.get("share_id", "") or "") if is_shared else ""
    if is_shared and share_id and host:
        runtime.device_shares.declare(
            device_id=key,
            share_id=share_id,
            hostname=runtime.device_hostname.get(key, "") or device.name,
            host=host,
            port=int(share.get("port") or SERVICES_RDP_PORT),
            attention=str(share.get("attention", "") or ""),
            account=str(share.get("account", "") or ""),
            connected_count=int(share.get("connected_count") or 0),
            platform_os=str(runtime.device_platform.get(key, {}).get("os", "") or ""),
        )
    else:
        runtime.device_shares.withdraw(key)
    if was_sharing != (is_shared and bool(share_id) and bool(host)):
        runtime.published_services.schedule_refresh()


# The origin a report's ``desktop`` section names for a share an old
# ``nagent rdp start`` record keeps running: the only share the hub adopts.
DESKTOP_ORIGIN_COMMAND = "command"


def _adopt_desktop_share(runtime, key: str, desktop) -> bool:
    """Record the Remote desktop switch on for a share the old command made.

    A machine whose agent shared its desktop through ``nagent rdp start``
    reports the share with ``origin`` ``command`` until its first state names
    the module. When the hub holds no switch for it yet, the switch is
    written on, so an upgrade closes no share. A share with any other origin
    is the switch's own and is never adopted.

    Args:
        runtime: The shared runtime.
        key: The device.
        desktop: The report's ``desktop`` section.

    Returns:
        True when the switch was written, so the state is pushed again.
    """
    is_shared = isinstance(desktop, dict) and desktop.get("is_shared") is True
    if not is_shared or desktop.get("origin") != DESKTOP_ORIGIN_COMMAND:
        return False
    if runtime.desired_states.has_remote_desktop(key):
        return False
    try:
        runtime.desired_states.set_remote_desktop(key, True)
    except OSError:
        return False
    return True


def _ensure_seat_password(runtime, key: str) -> bool:
    """Give a device its seat password once its Remote desktop switch is on.

    The password is the hub's to make, so a machine whose switch is on is
    handed one it never typed, and the state carrying it goes down the
    moment it exists. A locked vault seals nothing and the next report tries
    again.

    Args:
        runtime: The shared runtime.
        key: The device.

    Returns:
        True when a password was made, so the state is pushed again.
    """
    if not runtime.desired_states.remote_desktop(key)["is_enabled"]:
        return False
    return runtime.desired_states.ensure_seat_password(key)


def _settle_absent(runtime, key: str, modules: dict) -> bool:
    """Settle every module the hub wanted absent that the machine reports absent.

    Args:
        runtime: The shared runtime.
        key: The device.
        modules: The module states the report carries.

    Returns:
        True when ``modules.json`` changed, so the state is pushed again
        and the agent's copy stops naming the module.
    """
    is_changed = False
    for name, status in modules.items():
        if not isinstance(status, dict):
            continue
        if str(status.get("state", "")) != CHANNEL_MODULE_STATE_ABSENT:
            continue
        if runtime.desired_states.want_of(key, name) != CHANNEL_MODULE_STATE_ABSENT:
            continue
        if runtime.desired_states.settle_want(key, name):
            is_changed = True
    return is_changed


def _adopt_modules(runtime, key: str, modules: dict) -> bool:
    """Make the hub's record of each module it holds no want for match the machine.

    A module with an import and no ``want`` is taken over from what the
    machine reports, its configuration imported when the hub holds none:
    one the hub's mark says is configured (``stopped`` or ``running``) is
    wanted as it reports, and one installed by hand ``running`` or
    ``stopped`` by whether its unit is active. The want carries the
    takeover mark: the machine installs nothing for the module until a
    press. An import that finds nothing leaves the module as it is, and
    Gitea is taken over only while the hub still holds the secrets its
    instance signs with.

    Args:
        runtime: The shared runtime.
        key: The device.
        modules: The module states the report carries.

    Returns:
        True when a want or a configuration was written, so the state is
        pushed again and the published list recomposed.
    """
    store = runtime.desired_states
    is_changed = False
    for name, status in modules.items():
        if name not in MODULE_IMPORTS or not isinstance(status, dict):
            continue
        state = str(status.get("state", ""))
        if state not in CHANNEL_MODULE_PRESENT_STATES:
            continue
        if store.want_of(key, name):
            continue
        if name == DEVICE_GITEA_MODULE and not store.has_gitea_secrets(key):
            continue
        if not store.read(key, name) and not _import(store, key, name, status):
            continue
        want = state
        if state == CHANNEL_MODULE_STATE_INSTALLED:
            want = (
                CHANNEL_MODULE_STATE_RUNNING
                if status.get("is_active")
                else CHANNEL_MODULE_STATE_STOPPED
            )
        store.set_want(key, name, want, is_taken_over=True)
        LOGGER.info("device %s: %s reported %s, adopted as %s", key, name, state, want)
        is_changed = True
    return is_changed


def _ensure_engine_keys(runtime, key: str) -> bool:
    """Make the key of each engine the machine keeps whose file holds none; True when one was made."""
    store = runtime.desired_states
    made = [
        ensure_engine_key(store, key, module)
        for module in engine_module_names()
        if store.want_of(key, module) in CHANNEL_MODULE_CONFIGURED_WANTS
    ]
    return any(made)


def _follow_engines(runtime, key: str, modules: dict) -> None:
    """Keep the hub's forward to each engine the machine serves, and hand its row on.

    An engine the machine reports absent leaves the gateway with its models.
    The kept Ollama models follow Ollama's forward, empty while there is none.
    """
    table = runtime.engine_providers
    for module in engine_module_names():
        status = modules.get(module)
        status = status if isinstance(status, dict) else {}
        engine = reported_engine(status.get("details"))
        port = engine["port"] if engine is not None else 0
        held = table.port(module, key)
        address = ""
        try:
            if held and held != port:
                runtime.hub_forwards.stop(key, held)
            if port:
                address = runtime.hub_forwards.address(key, port)
        except (AgentOfflineError, StreamRefusedError) as error:
            LOGGER.warning("device %s: no forward to its %s: %s", key, module, error)
        if status.get("state") == CHANNEL_MODULE_STATE_ABSENT:
            table.forget(key, module)
        else:
            table.follow(module, key, engine, address)
        if module == DEVICE_OLLAMA_MODULE:
            runtime.ollama_kept.follow(key, address)


def _import(store, key: str, name: str, status: dict) -> bool:
    """Write what one module's report amounts to; False when it amounts to nothing."""
    details = status.get("details")
    config = import_module_config(name, details if isinstance(details, dict) else {})
    if not config:
        return False
    store.write(key, name, config)
    return True


def _apply_setup_default(runtime, device) -> bool:
    """The default account setup asked, written once the hub's own machine reports it.

    Returns:
        True when the account was written; False on every other machine,
        while setup left no file, and while the report does not list it.
    """
    if not is_setup_default_kept():
        return False
    own_machine = machine_id()
    if not own_machine or device.machine_id != own_machine:
        return False
    try:
        return apply_setup_default(
            runtime.desired_states,
            device.id,
            runtime.device_accounts.get(device.id, []),
        )
    except (OSError, VaultLockedError) as error:
        LOGGER.warning(
            "device %s: the setup's default account waits: %s", device.id, error
        )
        return False


def _push_state(runtime, key: str) -> None:
    """Hand the device its state now; one that does not take it waits."""
    try:
        runtime.push_desired_state(key)
    except (AgentOfflineError, StreamRefusedError):
        return


def _record_machine(runtime, key: str, machine) -> None:
    """The hostname, platform, accounts and metrics of the ``machine`` section."""
    machine = machine if isinstance(machine, dict) else {}
    hostname = str(machine.get("hostname", "") or "")
    if hostname:
        runtime.device_hostname[key] = hostname
    platform = machine.get("platform")
    if isinstance(platform, dict) and platform:
        runtime.device_platform[key] = dict(platform)
        DeviceRegistry().note_platform(key, platform)
    platform_os = str(runtime.device_platform.get(key, {}).get("os", "") or "")
    accounts = machine.get("accounts")
    if isinstance(accounts, list):
        runtime.device_accounts[key] = [
            str(account)
            for account in accounts
            if is_account_name(str(account), platform_os=platform_os)
        ]
    details = machine.get("account_details")
    if isinstance(details, list):
        runtime.device_account_details[key] = {
            str(entry.get("account", "")): {
                "home": str(entry.get("home", "") or ""),
                "shell": str(entry.get("shell", "") or ""),
            }
            for entry in details
            if isinstance(entry, dict)
            and is_account_name(str(entry.get("account", "")), platform_os=platform_os)
        }
    metrics = machine.get("metrics")
    runtime.device_metrics[key] = dict(metrics) if isinstance(metrics, dict) else {}


def _record_network(runtime, device, network, *, peer_host: str) -> None:
    """The address, interfaces and link MAC of ``network``, a LAN address before an overlay's."""
    key = device.id
    network = network if isinstance(network, dict) else {}
    address = link_address(network, peer_host or runtime.device_address.get(key, ""))
    link = network.get("link")
    mac = str(link.get("mac", "") or "") if isinstance(link, dict) else ""
    interfaces = network.get("interfaces")
    if isinstance(interfaces, list):
        runtime.device_interfaces[key] = [
            dict(interface) for interface in interfaces if isinstance(interface, dict)
        ]
        lan_address, lan_mac = lan_in_place_of_overlay(
            address, runtime.device_interfaces[key], runtime.host_scopes()
        )
        if lan_address:
            address, mac = lan_address, lan_mac
    if address:
        runtime.device_address[key] = _recorded_address(runtime, device, address)
    if mac:
        DeviceRegistry().note_machine(key, link_mac=mac)


def _recorded_address(runtime, device, address: str) -> str:
    """The address recorded for a device, ``DEVICE_HUB_ADDRESS`` for the hub's own machine.

    The box's machine id is read only for an address other than the one
    recorded.
    """
    if address == runtime.device_address.get(device.id):
        return address
    own_machine = machine_id()
    if own_machine and device.machine_id == own_machine:
        return DEVICE_HUB_ADDRESS
    return address
