"""Which overlays carry the way back into this box.

Any of them, all at once or none. Whether an engine runs is stored where the
firewall already reads it — the overlay rows in ``config/router/network.json``
— so turning an engine on here and opening or closing it on the Network page
stay one fact rather than two that can disagree. Which ways in the page
lists, and in which order, is ``config/overlay/access.json``.
"""

import asyncio
import ipaddress
import subprocess

from fastapi import APIRouter, Depends, HTTPException, status

from neutrino_hub.modules.cloudflare.config import (
    CloudflareConfig,
    read_cloudflare,
    write_cloudflare,
)
from neutrino_hub.modules.cloudflare.constants import (
    CLOUDFLARE,
    CLOUDFLARE_CODE_CLOUDFLARED_MISSING,
    CLOUDFLARE_STATE_CONNECTED,
    CLOUDFLARE_TITLE,
)
from neutrino_hub.modules.cloudflare.ops import is_cloudflared_present
from neutrino_hub.modules.ddns.config import DdnsConfig, read_ddns, write_ddns
from neutrino_hub.modules.ddns.constants import DDNS, DDNS_STATE_UPDATED, DDNS_TITLE
from neutrino_hub.modules.easytier.ops import read_stored as read_easytier
from neutrino_hub.modules.frp.config import read_way, write_way
from neutrino_hub.modules.frp.constants import (
    FRP_CODE_FRPC_MISSING,
    FRP_STATE_CONNECTED,
    FRP_TITLES,
    FRP_WAYS,
)
from neutrino_hub.modules.frp.ops import is_frpc_present
from neutrino_hub.modules.overlay.access_config import added_access, write_access
from neutrino_hub.modules.overlay.config import enabled_providers, set_enabled
from neutrino_hub.modules.overlay.constants import (
    OVERLAY_ACCESS_KINDS,
    OVERLAY_DIRECT,
    OVERLAY_DIRECT_TITLE,
    OVERLAY_EASYTIER,
    OVERLAY_ENGINES,
    OVERLAY_RANGE_BLOCKED,
    OVERLAY_RANGE_RUNNING,
    OVERLAY_ROUTES_OFF,
    OVERLAY_RELAY,
    OVERLAY_RELAY_STATE_CONNECTED,
    OVERLAY_RELAY_TITLE,
)
from neutrino_hub.modules.overlay.direct_config import (
    OverlayDirectConfig,
    read_direct,
    write_direct,
)
from neutrino_hub.modules.overlay.ops import engine_devices, overlay_subnets
from neutrino_hub.modules.overlay.relay_config import (
    OverlayRelayConfig,
    read_relay,
    write_relay,
)
from neutrino_hub.modules.overlay.relay_ops import ssh_path
from neutrino_hub.modules.overlay.routes_config import read_routes, write_routes
from neutrino_hub.modules.overlay.route_check import (
    find_subnet_overlap,
    overlay_address,
)
from neutrino_hub.modules.registry import MODULE_SPECS
from neutrino_hub.modules.services.constants import (
    SERVICES_REACHED_DIRECT,
    SERVICES_REACHED_SSH_RELAY,
)
from neutrino_hub.modules.router.link_status import device_addresses
from neutrino_hub.system.machine import ANY_ARCHITECTURE, machine_architecture
from neutrino_hub.utils.subprocess_run import command_failure_text
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.models import (
    OverlayChoiceRequest,
    OverlayChoiceView,
    OverlayKindAddRequest,
    OverlayKindView,
    OverlayRangeOverlapView,
    OverlayRangeView,
    OverlayRouteConflictView,
    OverlayRouteOverlapView,
    OverlayRoutesSetRequest,
    OverlayRoutesView,
)
from neutrino_hub.web.panel_runtime import PanelRuntime

router = APIRouter(
    prefix="/api/hub/overlay", tags=["overlay"], dependencies=[Depends(require_session)]
)


@router.get("", response_model=OverlayChoiceView)
def read_choice(runtime: PanelRuntime = Depends(get_runtime)) -> OverlayChoiceView:
    """Read which overlays this box runs.

    Args:
        runtime: The shared runtime.

    Returns:
        One row per way in this hub runs, and the ways in the person added,
        in the order added.
    """
    return _view(runtime)


@router.post("/kind/add", response_model=OverlayChoiceView)
def add_kind(
    request: OverlayKindAddRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> OverlayChoiceView:
    """Add a way in to the end of the Access page's list, switched off.

    Args:
        request: The way in's key.
        runtime: The shared runtime.

    Returns:
        The state afterwards; a way in already on the list stays where it is.

    Raises:
        HTTPException: 404 ``overlay_kind_unknown {key}`` for a way in this
            hub does not run.
    """
    if request.key not in OVERLAY_ACCESS_KINDS:
        raise _not_found("overlay_kind_unknown", key=request.key)
    access = added_access(runtime.network(), _enabled_kinds(runtime))
    if request.key not in access.added:
        access.added.append(request.key)
    write_access(access)
    return _view(runtime)


@router.post("/kind/remove", response_model=OverlayChoiceView)
def remove_kind(
    request: OverlayKindAddRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> OverlayChoiceView:
    """Take a way in off the Access page's list; its settings stay stored.

    Args:
        request: The way in's key.
        runtime: The shared runtime.

    Returns:
        The state afterwards.

    Raises:
        HTTPException: 404 ``overlay_kind_unknown {key}`` for a way in this
            hub does not run; 409 ``overlay_kind_enabled {title}`` for one
            that is on.
    """
    if request.key not in OVERLAY_ACCESS_KINDS:
        raise _not_found("overlay_kind_unknown", key=request.key)
    kinds = {kind.key: kind for kind in _kind_rows(runtime)}
    if kinds[request.key].is_enabled:
        raise _conflict("overlay_kind_enabled", title=kinds[request.key].title)
    enabled = {key for key, kind in kinds.items() if kind.is_enabled}
    access = added_access(runtime.network(), enabled)
    if request.key in access.added:
        access.added.remove(request.key)
    write_access(access)
    return _view(runtime)


@router.post("/set", response_model=OverlayChoiceView)
async def update_choice(
    request: OverlayChoiceRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> OverlayChoiceView:
    """Turn overlay engines on or off, and converge on the new set.

    A way in turned on that the Access page's list does not name joins the
    list at its end.

    Args:
        request: For each engine named, whether it runs from now on; an
            engine left out keeps what it has.
        runtime: The shared runtime.

    Returns:
        The state afterwards.

    Raises:
        HTTPException: 400 for an engine this hub does not run yet, that has
            no build for this machine, or whose network overlaps one this box
            is already on, ``relay_ssh_missing`` for the relay on a machine
            with no OpenSSH client, and ``frpc_missing {title}`` for a frp
            way in where the carried frpc is absent, and ``cloudflared_missing``
            for Cloudflare Tunnel where the carried cloudflared is absent;
            502 when the converge step that follows fails.
    """
    network = runtime.network()
    is_changed = False
    was_enabled = set(enabled_providers(network))
    for key, switch in _switches(request).items():
        engine = OVERLAY_ENGINES[key]
        if switch.is_enabled:
            if not engine.is_integrated:
                raise _bad_request("overlay_not_integrated", title=engine.title)
            if not _is_supported(key):
                raise _bad_request("overlay_not_supported", title=engine.title)
        is_changed = set_enabled(network, key, is_enabled=switch.is_enabled) or (
            is_changed
        )
    if set(enabled_providers(network)) - was_enabled:
        _refuse_overlap(network)
    relay = _relay_switched(request)
    direct = _direct_switched(request)
    ddns = _ddns_switched(request)
    frp = _frp_switched(request)
    cloudflare = _cloudflare_switched(request)
    switched_on = [key for key, switch in _all_switches(request) if switch.is_enabled]
    if switched_on:
        access = added_access(network, _enabled_kinds(runtime))
        missing = [key for key in switched_on if key not in access.added]
        if missing:
            access.added += missing
            write_access(access)
    # Written before the engines are touched: what the box is a member of is
    # the stored fact, and a daemon started against a configuration that was
    # never written is a machine on an overlay nothing records.
    if is_changed:
        runtime.write_network(network)
    if relay is not None:
        write_relay(relay)
    if direct is not None:
        write_direct(direct)
    if ddns is not None:
        write_ddns(ddns)
    for config in frp:
        write_way(config)
    if cloudflare is not None:
        write_cloudflare(cloudflare)
    try:
        await runtime.converge_network()
    except (
        subprocess.SubprocessError,
        OSError,
        RuntimeError,
        TimeoutError,
        ValueError,
    ) as error:
        raise _bad_gateway(
            "overlay_switch_failed", detail=command_failure_text(error)
        ) from error
    finally:
        if ddns is not None:
            runtime.ddns_updater.wake()
    return _view(runtime)


def subnet_overlap_refusal(network, overlay_subnets_given: dict) -> None:
    """Refuse a set of overlays whose networks overlap.

    Args:
        network: The router configuration as it would be stored, for the
            networks this box is on.
        overlay_subnets_given: Provider to the networks its addresses come
            from.

    Raises:
        HTTPException: 400 with ``overlay_subnet_overlap {title, subnet,
            conflict}`` for the first overlap.
    """
    local = [cidr for cidr, _ in network.local_networks(device_addresses())]
    overlap = find_subnet_overlap(overlay_subnets_given, local)
    if overlap is not None:
        raise _bad_request(
            "overlay_subnet_overlap",
            title=OVERLAY_ENGINES[overlap.provider].title,
            subnet=overlap.subnet,
            conflict=overlap.conflict,
        )


def _refuse_overlap(network) -> None:
    """Refuse the enabled set when its networks overlap.

    Args:
        network: The router configuration as it would be stored.

    Raises:
        HTTPException: 400 with ``overlay_subnet_overlap`` for the first
            overlap.
    """
    subnet_overlap_refusal(network, overlay_subnets(enabled_providers(network)))


def _relay_switched(request: OverlayChoiceRequest) -> "OverlayRelayConfig | None":
    """The stored relay with the request's switch, when the switch moves it.

    Args:
        request: The switches.

    Returns:
        The relay to store, None when the request leaves it as it is.

    Raises:
        HTTPException: 400 ``relay_ssh_missing`` when it is turned on and
            this machine has no OpenSSH client.
    """
    if request.relay is None:
        return None
    relay = _stored_relay()
    if request.relay.is_enabled == relay.is_enabled:
        return None
    if request.relay.is_enabled and not ssh_path():
        raise _bad_request("relay_ssh_missing")
    relay.is_enabled = request.relay.is_enabled
    return relay


def _direct_switched(request: OverlayChoiceRequest) -> "OverlayDirectConfig | None":
    """The stored Direct settings with the request's switch, when it moves them.

    Args:
        request: The switches.

    Returns:
        The settings to store, None when the request leaves Direct as it is.
    """
    if request.direct is None:
        return None
    direct = stored_direct()
    if request.direct.is_enabled == direct.is_enabled:
        return None
    direct.is_enabled = request.direct.is_enabled
    return direct


def _ddns_switched(request: OverlayChoiceRequest) -> "DdnsConfig | None":
    """The stored DDNS settings with the request's switch, when it moves them.

    Args:
        request: The switches.

    Returns:
        The settings to store, None when the request leaves DDNS as it is.
    """
    if request.ddns is None:
        return None
    config = read_ddns()
    if request.ddns.is_enabled == config.is_enabled:
        return None
    config.is_enabled = request.ddns.is_enabled
    return config


def _frp_switched(request: OverlayChoiceRequest) -> list:
    """Each frp way in's stored settings with the request's switch, where it
    moves them.

    Args:
        request: The switches.

    Returns:
        The settings of each way in to store.

    Raises:
        HTTPException: 400 ``frpc_missing {title}`` when one is turned on and
            the carried frpc is absent.
    """
    switched = []
    for vendor in FRP_WAYS:
        switch = getattr(request, vendor)
        if switch is None:
            continue
        config = read_way(vendor)
        if switch.is_enabled == config.is_enabled:
            continue
        if switch.is_enabled and not is_frpc_present():
            raise _bad_request(FRP_CODE_FRPC_MISSING, title=FRP_TITLES[vendor])
        config.is_enabled = switch.is_enabled
        switched.append(config)
    return switched


def _cloudflare_switched(request: OverlayChoiceRequest) -> "CloudflareConfig | None":
    """The stored Cloudflare Tunnel settings with the request's switch, when
    it moves them.

    Args:
        request: The switches.

    Returns:
        The settings to store, None when the request leaves them as they are.

    Raises:
        HTTPException: 400 ``cloudflared_missing`` when it is turned on and
            the carried cloudflared is absent.
    """
    if request.cloudflare is None:
        return None
    config = read_cloudflare()
    if request.cloudflare.is_enabled == config.is_enabled:
        return None
    if request.cloudflare.is_enabled and not is_cloudflared_present():
        raise _bad_request(CLOUDFLARE_CODE_CLOUDFLARED_MISSING)
    config.is_enabled = request.cloudflare.is_enabled
    return config


def stored_direct() -> OverlayDirectConfig:
    """The stored Direct settings; a file that does not read is Direct off."""
    try:
        return read_direct()
    except ValueError:
        return OverlayDirectConfig()


def _stored_relay() -> OverlayRelayConfig:
    """The stored relay; a file that does not read is a relay never set."""
    try:
        return read_relay()
    except ValueError:
        return OverlayRelayConfig()


def _all_switches(request: OverlayChoiceRequest) -> list:
    """Every way in the request names, with its switch.

    Args:
        request: The switches.

    Returns:
        ``(key, switch)`` pairs in the order of :data:`OVERLAY_ACCESS_KINDS`.
    """
    named = [(key, getattr(request, key, None)) for key in OVERLAY_ACCESS_KINDS]
    return [(key, switch) for key, switch in named if switch is not None]


def _switches(request: OverlayChoiceRequest) -> dict:
    """The engines the request names, by key, in the engine table's order."""
    named = {key: getattr(request, key, None) for key in OVERLAY_ENGINES}
    return {key: switch for key, switch in named.items() if switch is not None}


def _view(runtime: PanelRuntime) -> OverlayChoiceView:
    """The switches' payload.

    Args:
        runtime: The shared runtime.

    Returns:
        A row per way in this hub runs, the list the person added, the
        default routes deleted, and the range of every virtual network
        switched on, as the last pass found them.
    """
    kinds = _kind_rows(runtime)
    enabled = {kind.key for kind in kinds if kind.is_enabled}
    check = runtime.overlay_check
    return OverlayChoiceView(
        kinds=kinds,
        added=added_access(runtime.network(), enabled).added,
        route_conflicts=[
            OverlayRouteConflictView(
                code="overlay_default_route_refused",
                params={
                    "title": OVERLAY_ENGINES[conflict.provider].title,
                    "route": conflict.route,
                },
                is_withdrawn=conflict.is_withdrawn,
            )
            for conflict in check.default_routes
        ],
        ranges=[_range_view(row) for row in check.ranges if row.provider in enabled],
    )


def _range_view(row) -> OverlayRangeView:
    """One row of the range table.

    Args:
        row: An :class:`neutrino_hub.modules.overlay.ops.OverlayRangeRow`.

    Returns:
        The row as the Access page draws it.
    """
    mode = ""
    if row.provider == OVERLAY_EASYTIER:
        try:
            mode = read_easytier().mode
        except ValueError:
            mode = ""
    return OverlayRangeView(
        key=row.provider,
        title=OVERLAY_ENGINES[row.provider].title,
        mode=mode,
        ranges=list(row.ranges),
        state=OVERLAY_RANGE_BLOCKED if row.is_blocked else OVERLAY_RANGE_RUNNING,
        overlaps=[
            OverlayRangeOverlapView(
                range=overlap.subject, network=overlap.network, name=overlap.name
            )
            for overlap in row.overlaps
        ],
    )


def routes_view(runtime: PanelRuntime, provider: str) -> OverlayRoutesView:
    """One virtual network's routes switch, and what the last pass gave.

    Args:
        runtime: The shared runtime.
        provider: A key of :data:`OVERLAY_ENGINES`.

    Returns:
        The switch, and the routes taken or each route that holds them back;
        ``off`` while the switch is off; ``unread`` when the last pass could
        not read the offered routes.
    """
    is_accepted = read_routes().is_accepted(provider)
    choice = runtime.overlay_check.routes.get(provider)
    if not is_accepted or choice is None or choice.state == OVERLAY_ROUTES_OFF:
        return OverlayRoutesView(is_routes_accepted=is_accepted)
    return OverlayRoutesView(
        is_routes_accepted=True,
        state=choice.state,
        accepted=list(choice.accepted),
        overlaps=[
            OverlayRouteOverlapView(
                route=overlap.subject, network=overlap.network, name=overlap.name
            )
            for overlap in choice.overlaps
        ],
    )


async def set_routes(
    runtime: PanelRuntime, provider: str, request: OverlayRoutesSetRequest
) -> None:
    """Store one virtual network's routes switch, and act on it at once.

    Args:
        runtime: The shared runtime.
        provider: A key of :data:`OVERLAY_ENGINES`.
        request: The switch.
    """
    config = read_routes()
    config.set_accepted(provider, request.is_routes_accepted)
    write_routes(config)
    await asyncio.to_thread(runtime.check_overlay_routes)


def _enabled_kinds(runtime: PanelRuntime) -> set:
    """The keys of the ways in that are on.

    Args:
        runtime: The shared runtime.

    Returns:
        The keys.
    """
    return {kind.key for kind in _kind_rows(runtime) if kind.is_enabled}


def _kind_rows(runtime: PanelRuntime) -> list:
    """One row per way in this hub runs.

    Args:
        runtime: The shared runtime.

    Returns:
        The :class:`OverlayKindView` rows: the engines' in the engine table's
        order, then the relay's, Direct's, DDNS's, each frp way in's and
        Cloudflare Tunnel's.
    """
    network = runtime.network()
    enabled = {overlay.provider for overlay in network.enabled_overlays}
    addresses = device_addresses()
    peers = [session.address for session in runtime.client_sessions.sessions()]
    kinds = []
    for key, engine in OVERLAY_ENGINES.items():
        is_installed, is_active = _unit_status(runtime, key)
        kinds.append(
            OverlayKindView(
                key=key,
                title=engine.title,
                is_enabled=key in enabled,
                is_integrated=engine.is_integrated,
                is_supported=_is_supported(key),
                is_installed=is_installed,
                is_active=is_active,
                client_count=(
                    _client_count(key, addresses, peers) if key in enabled else 0
                ),
            )
        )
    return kinds + [
        _relay_kind(runtime),
        _direct_kind(runtime),
        _ddns_kind(runtime),
        *(_frp_kind(runtime, vendor) for vendor in FRP_WAYS),
        _cloudflare_kind(runtime),
    ]


def _direct_kind(runtime: PanelRuntime) -> OverlayKindView:
    """Direct's row, after the relay's.

    Args:
        runtime: The shared runtime, for how each client reached the hub.

    Returns:
        The row: always installed, active while it is on, and counting the
        online clients that reached the hub from outside its networks.
    """
    direct = stored_direct()
    return OverlayKindView(
        key=OVERLAY_DIRECT,
        title=OVERLAY_DIRECT_TITLE,
        is_enabled=direct.is_enabled,
        is_integrated=True,
        is_supported=True,
        is_installed=True,
        is_active=direct.is_enabled,
        client_count=(
            _reached_count(runtime, SERVICES_REACHED_DIRECT) if direct.is_enabled else 0
        ),
    )


def _ddns_kind(runtime: PanelRuntime) -> OverlayKindView:
    """DDNS's row, after Direct's.

    Args:
        runtime: The shared runtime, for where the records stand and how
            each client reached the hub.

    Returns:
        The row: always installed, active while its state is ``updated``,
        and counting the online clients whose ``reached_through`` is
        ``direct``.
    """
    config = read_ddns()
    return OverlayKindView(
        key=DDNS,
        title=DDNS_TITLE,
        is_enabled=config.is_enabled,
        is_integrated=True,
        is_supported=True,
        is_installed=True,
        is_active=runtime.ddns_updater.view()["state"] == DDNS_STATE_UPDATED,
        client_count=(
            _reached_count(runtime, SERVICES_REACHED_DIRECT) if config.is_enabled else 0
        ),
    )


def _relay_kind(runtime: PanelRuntime) -> OverlayKindView:
    """The relay's row, after the engines'.

    Args:
        runtime: The shared runtime, for where the relay stands.

    Returns:
        The row: installed when the system has an OpenSSH client, active
        while it is ``connected``, and counting the online clients whose
        ``reached_through`` is ``ssh_relay``.
    """
    relay = _stored_relay()
    return OverlayKindView(
        key=OVERLAY_RELAY,
        title=OVERLAY_RELAY_TITLE,
        is_enabled=relay.is_enabled,
        is_integrated=True,
        is_supported=True,
        is_installed=bool(ssh_path()),
        is_active=runtime.relay_monitor.view()["state"]
        == OVERLAY_RELAY_STATE_CONNECTED,
        client_count=(
            _reached_count(runtime, SERVICES_REACHED_SSH_RELAY)
            if relay.is_enabled
            else 0
        ),
    )


def _frp_kind(runtime: PanelRuntime, vendor: str) -> OverlayKindView:
    """A frp way in's row, after Direct's.

    Args:
        runtime: The shared runtime, for where the way in stands.
        vendor: A key of ``FRP_WAYS``.

    Returns:
        The row: installed when the carried frpc is present, active while
        it is ``connected``, and counting the online clients whose
        ``reached_through`` is the vendor's key.
    """
    config = read_way(vendor)
    return OverlayKindView(
        key=vendor,
        title=FRP_TITLES[vendor],
        is_enabled=config.is_enabled,
        is_integrated=True,
        is_supported=True,
        is_installed=is_frpc_present(),
        is_active=runtime.frp_monitors[vendor].view()["state"] == FRP_STATE_CONNECTED,
        client_count=_reached_count(runtime, vendor) if config.is_enabled else 0,
    )


def _cloudflare_kind(runtime: PanelRuntime) -> OverlayKindView:
    """Cloudflare Tunnel's row, after the frp vendors'.

    Args:
        runtime: The shared runtime, for where cloudflared stands.

    Returns:
        The row: installed when the carried cloudflared is present, active
        while it is ``connected``, and counting the online clients whose
        ``reached_through`` is ``cloudflare``.
    """
    config = read_cloudflare()
    return OverlayKindView(
        key=CLOUDFLARE,
        title=CLOUDFLARE_TITLE,
        is_enabled=config.is_enabled,
        is_integrated=True,
        is_supported=True,
        is_installed=is_cloudflared_present(),
        is_active=runtime.cloudflare_status.view(config)["state"]
        == CLOUDFLARE_STATE_CONNECTED,
        client_count=_reached_count(runtime, CLOUDFLARE) if config.is_enabled else 0,
    )


def _reached_count(runtime: PanelRuntime, way: str) -> int:
    """How many online clients reached the hub one way.

    Args:
        runtime: The shared runtime, for how each client reached the hub.
        way: A ``reached_through`` value.

    Returns:
        The online clients whose ``reached_through`` is that way.
    """
    online = set(runtime.client_sessions.keys())
    return sum(
        1
        for key, reached in runtime.client_reached.items()
        if reached == way and key in online
    )


def _client_count(provider: str, addresses: dict, peers: list) -> int:
    """How many online clients reach this hub through one engine.

    Args:
        provider: The engine.
        addresses: Device name to address with its prefix.
        peers: Where each online client's socket comes from.

    Returns:
        The clients whose address lies in a network one of the engine's
        devices holds an address in, Tailscale's whole range for its one
        address.
    """
    networks = []
    for name in engine_devices(provider):
        try:
            held = overlay_address(addresses[name])
            networks.append(ipaddress.ip_interface(held).network)
        except (KeyError, ValueError):
            continue
    counted = 0
    for peer in peers:
        try:
            address = ipaddress.ip_address(peer)
        except ValueError:
            continue
        if any(address in network for network in networks):
            counted += 1
    return counted


def _unit_status(runtime: PanelRuntime, name: str) -> tuple:
    """Whether one engine's unit is there and running.

    Args:
        runtime: The shared runtime.
        name: The engine key, which is also its service name.

    Returns:
        ``(is_installed, is_active)``; both False for an engine systemd has
        never heard of, which is what an unintegrated one always is.
    """
    try:
        state = runtime.services.status(name)
    except (KeyError, OSError):
        return (False, False)
    return (state.is_installed, state.is_active)


def _is_supported(name: str) -> bool:
    """Whether this machine has a build of one engine.

    Args:
        name: The engine key, which is also its module name.

    Returns:
        True when the module declares this architecture, False when it
        declares another or when nothing installs it.
    """
    spec = MODULE_SPECS.get(name)
    if spec is None:
        return False
    return (
        ANY_ARCHITECTURE in spec.architectures
        or machine_architecture() in spec.architectures
    )


def _bad_request(code: str, **params) -> HTTPException:
    """One 400 carrying the name of what happened.

    Args:
        code: What was refused.
        params: The values the panel's sentence names.

    Returns:
        The exception to raise.
    """
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail={"code": code, "params": params},
    )


def _not_found(code: str, **params) -> HTTPException:
    """One 404 carrying the name of what happened.

    Args:
        code: What was not found.
        params: The values the panel's sentence names.

    Returns:
        The exception to raise.
    """
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"code": code, "params": params},
    )


def _conflict(code: str, **params) -> HTTPException:
    """One 409 carrying the name of what happened.

    Args:
        code: The state the action cannot run in.
        params: The values the panel's sentence names.

    Returns:
        The exception to raise.
    """
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={"code": code, "params": params},
    )


def _bad_gateway(code: str, **params) -> HTTPException:
    """One 502 carrying the name of what happened.

    Args:
        code: What went wrong below the panel.
        params: The values the panel's sentence names.

    Returns:
        The exception to raise.
    """
    return HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail={"code": code, "params": params},
    )
