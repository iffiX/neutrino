"""Running the overlays the configuration enables, and no other.

Converging is two acts that the caller keeps apart: the enabled engines are
started, each given a moment to hold an address, and the engines turned off
are stood down only when the caller says so, after it has handed every peer
the material that no longer names them. On macOS and Windows each engine
is a child of the hub's one service, driven through the process controller
by its key, and its device is found by the address it holds.
"""

import dataclasses
import ipaddress
import json
import socket
import subprocess
import time
from dataclasses import dataclass
from typing import Callable

from neutrino_hub.modules.easytier.ops import (
    EasyTierStatusReader,
    apply_stored,
    apply_stored_if_changed,
    is_routes_withheld,
    set_routes_withheld,
    write_taken_routes,
)
from neutrino_hub.modules.easytier.ops import console_device_names, devices_holding
from neutrino_hub.modules.easytier.ops import read_stored as read_easytier
from neutrino_hub.modules.easytier.provisioner import EasyTierProvisioner
from neutrino_hub.modules.netbird.overlay_part import NetbirdOverlayPart
from neutrino_hub.modules.tailscale.overlay_part import TailscaleOverlayPart
from neutrino_hub.modules.overlay.config import enabled_providers
from neutrino_hub.modules.overlay.constants import (
    OVERLAY_ADDRESS_POLL_S,
    OVERLAY_ADDRESS_WAIT_S,
    OVERLAY_EASYTIER,
    OVERLAY_ENGINES,
    OVERLAY_NETBIRD,
    OVERLAY_ROUTES_ACCEPTED,
    OVERLAY_ROUTES_OFF,
    OVERLAY_ROUTES_UNREAD,
    OVERLAY_TAILSCALE,
)
from neutrino_hub.modules.overlay.route_check import (
    OverlayRouteConflict,
    OverlayRoutesChoice,
    choose_routes,
    find_default_routes,
    overlaps_of,
    subnet_routes,
)
from neutrino_hub.modules.overlay.routes_config import OverlayRoutesConfig
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.modules.router.link_status import device_addresses
from neutrino_hub.platforms.detect import is_linux, process_controller
from neutrino_hub.system.provisioning import say
from neutrino_hub.utils.constants import is_dev_root_set
from neutrino_hub.utils.subprocess_run import run

# What installs each engine. An engine the table names but nothing here
# provisions is one this hub cannot run yet, and asking for it is refused
# rather than half-done.
OVERLAY_PROVISIONERS = {
    OVERLAY_NETBIRD: NetbirdOverlayPart.provisioner,
    OVERLAY_EASYTIER: EasyTierProvisioner,
    OVERLAY_TAILSCALE: TailscaleOverlayPart.provisioner,
}


def overlay_parts() -> dict:
    """The engines that keep a part of their own beside the overlay module.

    Returns:
        Provider to its part's class: NetBird's and Tailscale's, each of
        which reads its daemon and drives its own settings.
    """
    return {
        OVERLAY_NETBIRD: NetbirdOverlayPart,
        OVERLAY_TAILSCALE: TailscaleOverlayPart,
    }


def overlay_devices(network: RouterNetworkConfig) -> dict:
    """The devices each running overlay rides on, where they are found at run
    time.

    EasyTier in console mode is the one such overlay: its engine names its own
    interface, so the interface is the one holding the address the engine
    reports.

    Args:
        network: The parsed router configuration.

    Returns:
        Provider to device names, possibly none, for each overlay found this
        way; an overlay left out rides on its engine's own device.
    """
    devices = {}
    for overlay in network.enabled_overlays:
        if not is_linux():
            devices[overlay.provider] = engine_devices(overlay.provider)
            continue
        if overlay.provider != OVERLAY_EASYTIER:
            continue
        if _is_easytier_console_mode():
            devices[overlay.provider] = console_device_names()
    return devices


def engine_devices(provider: str) -> list:
    """The devices one engine rides on right now.

    Args:
        provider: A key of :data:`OVERLAY_ENGINES`.

    Returns:
        The device names; for EasyTier in console mode, and for every engine
        outside Linux, the ones holding the addresses the engine reports,
        possibly none.
    """
    if not is_linux():
        if provider == OVERLAY_EASYTIER:
            return console_device_names()
        part = overlay_parts().get(provider)
        address = part().address() if part is not None else ""
        return devices_holding(device_addresses(), [address]) if address else []
    if provider == OVERLAY_EASYTIER and _is_easytier_console_mode():
        return console_device_names()
    return [OVERLAY_ENGINES[provider].device_name]


def recorded_engine_devices(provider: str, recorded: dict) -> list:
    """The devices one engine rides on as the last converge found them.

    No engine is asked: the devices found at run time are the ones the
    converge recorded, which the address sampler keeps current, and every
    other overlay rides on its engine's own device.

    Args:
        provider: A key of :data:`OVERLAY_ENGINES`.
        recorded: What :func:`rendered_overlay_devices` reads.

    Returns:
        The device names, possibly none: an engine found at run time that the
        last converge did not record, one off among them, rides on none.
    """
    if provider in recorded:
        return list(recorded[provider])
    if not is_linux():
        return []
    if provider == OVERLAY_EASYTIER and _is_easytier_console_mode():
        return []
    return [OVERLAY_ENGINES[provider].device_name]


def overlay_subnets(providers: list) -> dict:
    """The networks each overlay's addresses come from.

    Args:
        providers: Keys of :data:`OVERLAY_ENGINES`.

    Returns:
        Provider to networks: NetBird's is the network of the address its
        running daemon reports, none while it holds none, and Tailscale's
        the address its running daemon reports as a /32; EasyTier's is its
        stored address's network in manual mode, and in console mode the
        networks of the addresses the running engine reports. An overlay
        none of these names maps to an empty list.
    """
    subnets = {}
    for provider in providers:
        if provider == OVERLAY_NETBIRD:
            subnets[provider] = _netbird_subnets()
        elif provider == OVERLAY_EASYTIER:
            subnets[provider] = _easytier_subnets()
        elif provider == OVERLAY_TAILSCALE:
            subnets[provider] = _tailscale_subnets()
        else:
            subnets[provider] = []
    return subnets


def is_unit_active(unit: str) -> bool:
    """Whether systemd runs one unit now.

    Args:
        unit: The unit's name.

    Returns:
        True when it is active.
    """
    return run(["systemctl", "is-active", "--quiet", unit], is_checked=False).is_success


def is_engine_active(provider: str) -> bool:
    """Whether one engine runs now.

    Args:
        provider: A key of :data:`OVERLAY_ENGINES`, which is also the name the
            process controller knows the engine by.

    Returns:
        True when its unit is active, or outside Linux its child runs.

    Raises:
        KeyError: If the process controller does not run the engine.
    """
    if not is_linux():
        return process_controller().is_active(provider)
    return is_unit_active(OVERLAY_ENGINES[provider].unit)


def stand_down(provider: str) -> bool:
    """Stop one engine and keep it stopped.

    Args:
        provider: The engine.

    Returns:
        True when it ran or was set to start.
    """
    if is_dev_root_set():
        return False
    if not is_linux():
        return _stand_down_supervised(provider)
    unit = OVERLAY_ENGINES[provider].unit
    if not _is_standing(unit):
        return False
    return run(["systemctl", "disable", "--now", unit], is_checked=False).is_success


def _stand_down_supervised(provider: str) -> bool:
    """Stop one engine the hub's service runs, and keep it stopped."""
    controller = process_controller()
    if not controller.is_active(provider) and not controller.is_enabled(provider):
        return False
    controller.disable(provider)
    return True


def _is_standing(unit: str) -> bool:
    """Whether a unit is running or would start at boot."""
    if is_unit_active(unit):
        return True
    return run(
        ["systemctl", "is-enabled", "--quiet", unit], is_checked=False
    ).is_success


class OverlaySwitcher:
    """Starts the enabled overlays and stands the others down."""

    def __init__(
        self,
        *,
        address_wait_s: float = OVERLAY_ADDRESS_WAIT_S,
        address_poll_s: float = OVERLAY_ADDRESS_POLL_S,
    ):
        """
        Args:
            address_wait_s: How long an engine just started is given to hold
                an address.
            address_poll_s: How often its devices are read meanwhile.
        """
        self._address_wait_s = address_wait_s
        self._address_poll_s = address_poll_s
        # What the panel words: one ``{code, params}`` per engine change.
        self.changes: list[dict] = []

    def start(
        self,
        network: RouterNetworkConfig,
        *,
        report: Callable[[str], None] | None = None,
    ) -> list[str]:
        """Run every enabled overlay on what is stored for it.

        An engine that was not running is waited for until one of its devices
        holds an address, or for :data:`OVERLAY_ADDRESS_WAIT_S`. EasyTier is
        restarted only when what it would be started with changed.

        Args:
            network: The parsed router configuration.
            report: Sink for progress lines, if anyone is watching.

        Returns:
            One note per engine that changed, for the apply summary.

        Raises:
            ValueError: For an EasyTier network whose stored secret or console
                address does not open.
            VaultLockedError: If there is no data key to open the stored
                EasyTier network.
            NotImplementedError: For an engine this hub does not run yet.
            subprocess.CalledProcessError: If installing or starting it fails.
        """
        notes = []
        started = []
        for provider in enabled_providers(network):
            engine = OVERLAY_ENGINES[provider]
            if not engine.is_integrated or provider not in OVERLAY_PROVISIONERS:
                raise NotImplementedError(f"this hub does not run {engine.title} yet")
            if blocked_range(network, provider):
                if stand_down(provider):
                    say(report, f"stopped {provider}: its range overlaps this box")
                notes.append(f"{engine.title} not started: its range overlaps this box")
                self._change("overlay_range_blocked", engine.title)
                continue
            was_active = is_engine_active(provider)
            result = OVERLAY_PROVISIONERS[provider]().provision(report=report)
            if result.is_changed:
                notes.append(result.message)
                self._change("overlay_updated", engine.title)
            if provider == OVERLAY_EASYTIER:
                note = apply_stored_if_changed(hostname=socket.gethostname())
                if note:
                    say(report, note)
                    notes.append(f"{engine.title}: {note}")
                    self._change("overlay_updated", engine.title)
            # A development root drives no units, so nothing there is waited
            # for; design/general/development.md. Outside Linux an engine the
            # hub's service is not running yet starts with the service.
            if was_active or is_dev_root_set():
                continue
            if is_linux() or is_engine_active(provider):
                started.append(provider)
        for provider in started:
            title = OVERLAY_ENGINES[provider].title
            if self._await_address(provider):
                notes.append(f"{title} started")
                self._change("overlay_started", title)
            else:
                notes.append(f"{title} started without an address yet")
                self._change("overlay_started_no_address", title)
        return notes

    def stop(
        self,
        network: RouterNetworkConfig,
        *,
        report: Callable[[str], None] | None = None,
    ) -> list[str]:
        """Stand down every overlay the configuration does not enable.

        Args:
            network: The parsed router configuration.
            report: Sink for progress lines, if anyone is watching.

        Returns:
            One note per engine stopped.
        """
        # A development root drives no units at all;
        # design/general/development.md.
        if is_dev_root_set():
            return []
        enabled = set(enabled_providers(network))
        notes = []
        for key, engine in OVERLAY_ENGINES.items():
            if key in enabled:
                continue
            if not is_linux():
                if _stand_down_supervised(key):
                    say(report, f"stopped {key}")
                    notes.append(f"{engine.title} stopped")
                    self._change("overlay_stopped", engine.title)
                continue
            if not _is_standing(engine.unit):
                continue
            result = run(
                ["systemctl", "disable", "--now", engine.unit], is_checked=False
            )
            if result.is_success:
                say(report, f"stopped {engine.unit}")
                notes.append(f"{engine.title} stopped")
                self._change("overlay_stopped", engine.title)
        return notes

    def _change(self, code: str, title: str) -> None:
        """Keep one change for the panel, once."""
        change = {"code": code, "params": {"title": title}}
        if change not in self.changes:
            self.changes.append(change)

    def _await_address(self, provider: str) -> bool:
        """Wait until one of an engine's devices holds an address.

        Args:
            provider: The engine.

        Returns:
            True when one does within the wait.
        """
        deadline = time.monotonic() + self._address_wait_s
        while True:
            held = device_addresses()
            if any(held.get(name) for name in engine_devices(provider)):
                return True
            if time.monotonic() >= deadline:
                return False
            time.sleep(self._address_poll_s)


def _is_easytier_console_mode() -> bool:
    """Whether the stored EasyTier network comes from the console."""
    try:
        return read_easytier().is_console_mode
    except ValueError:
        return False


@dataclass(frozen=True)
class OverlayRangeRow:
    """One running virtual network's range, compared with the hub's own
    networks and every other virtual network's range.

    Attributes:
        provider: The engine.
        ranges: Its ranges; for Tailscale, the address the device holds.
        is_blocked: Whether it does not run because a range overlaps one
            of the hub's own networks.
        overlaps: Each network of the hub's or of another virtual network
            a range overlaps, as :class:`OverlayOverlap`.
    """

    provider: str
    ranges: list
    is_blocked: bool
    overlaps: list


@dataclass
class OverlayCheck:
    """What one pass over the running virtual networks found.

    Attributes:
        ranges: One row per running virtual network, in the engine table's
            order.
        routes: Provider to what its routes switch gave, as
            :class:`OverlayRoutesChoice`.
        default_routes: The default routes found on an overlay's device.
    """

    ranges: list = dataclasses.field(default_factory=list)
    routes: dict = dataclasses.field(default_factory=dict)
    default_routes: list = dataclasses.field(default_factory=list)


class OverlayRoutesKeeper:
    """Compares the running virtual networks' ranges, takes each one's
    offered routes as its routes switch says, and deletes a default route
    an overlay installed. The caller holds the router lock, so no converge
    starts or stops an engine meanwhile."""

    def check(
        self, network: RouterNetworkConfig, switches: OverlayRoutesConfig
    ) -> OverlayCheck:
        """One pass: the ranges, the routes, the default routes.

        A manual EasyTier whose range overlaps one of the hub's own networks
        is stopped. Each switched-on engine's offered routes are read without
        taking them; all are taken when none overlaps one of the hub's own
        networks or another virtual network's range, and none while one
        does. A switched-off engine takes none. The default route is never
        taken.

        Args:
            network: The parsed router configuration.
            switches: Each engine's routes switch.

        Returns:
            What the pass found.
        """
        providers = enabled_providers(network)
        devices = {provider: engine_devices(provider) for provider in providers}
        ranges = overlay_subnets(providers)
        local = network.with_overlay_devices(devices).local_networks(device_addresses())
        found = OverlayCheck()
        for provider in providers:
            own = ranges.get(provider, [])
            others = [
                (cidr, OVERLAY_ENGINES[other].title)
                for other in providers
                if other != provider
                for cidr in ranges.get(other, [])
            ]
            on_hub = overlaps_of(own, local)
            is_blocked = bool(on_hub) and is_range_blocking(provider)
            found.ranges.append(
                OverlayRangeRow(
                    provider=provider,
                    ranges=list(own),
                    is_blocked=is_blocked,
                    overlaps=on_hub + overlaps_of(own, others),
                )
            )
            if is_blocked:
                stand_down(provider)
                found.routes[provider] = OverlayRoutesChoice(state=OVERLAY_ROUTES_OFF)
                continue
            found.routes[provider] = self._keep(
                provider,
                is_accepted=switches.is_accepted(provider),
                own=own,
                held=list(local) + others,
                devices=devices.get(provider, []),
            )
        if is_linux():
            routes = _kernel_routes(devices)
            found.default_routes = [
                self._withdraw(conflict, routes)
                for conflict in find_default_routes(
                    {
                        provider: [entry[0] for entry in entries]
                        for provider, entries in routes.items()
                    }
                )
            ]
        return found

    def _keep(
        self, provider: str, *, is_accepted: bool, own: list, held: list, devices: list
    ) -> OverlayRoutesChoice:
        """Read one engine's offered routes and take all or none of them.

        Args:
            provider: The engine.
            is_accepted: Its routes switch.
            own: Its own ranges.
            held: ``(network, name)`` pairs its routes may not overlap.
            devices: Its devices.

        Returns:
            What its switch gave, with every subnet route offered; ``off``
            while the switch is off; ``unread`` when the offered routes could
            not be read, what the engine takes left as it was.
        """
        offered = self._offered(provider)
        if not is_accepted:
            self._take(provider, [], is_taking=False, own=own, devices=devices)
            return OverlayRoutesChoice(
                state=OVERLAY_ROUTES_OFF, offered=subnet_routes(offered or [], own)
            )
        if offered is None:
            return OverlayRoutesChoice(state=OVERLAY_ROUTES_UNREAD)
        choice = choose_routes(offered, own, held)
        self._take(
            provider,
            choice.accepted,
            is_taking=choice.state == OVERLAY_ROUTES_ACCEPTED,
            own=own,
            devices=devices,
        )
        return choice

    def _offered(self, provider: str) -> "list | None":
        """The routes one engine's network offers; None when not read."""
        try:
            if provider == OVERLAY_EASYTIER:
                return EasyTierStatusReader().offered_routes()
            part = overlay_parts().get(provider)
            return part().offered_routes() if part is not None else None
        except (OSError, subprocess.SubprocessError, RuntimeError):
            return None

    def _take(
        self,
        provider: str,
        accepted: list,
        *,
        is_taking: bool,
        own: list,
        devices: list,
    ) -> None:
        """Have one engine take the accepted routes, or none.

        NetBird selects them, Tailscale accepts them as one, EasyTier in
        manual mode names them in its file and restarts on a change. EasyTier
        in console mode takes what the console sets: on Linux its routes
        outside its own ranges are deleted while it takes none, and the
        engine restarts to bring them back.
        """
        try:
            if provider != OVERLAY_EASYTIER:
                part = overlay_parts().get(provider)
                if part is not None:
                    part().take_routes(accepted, is_taking=is_taking)
                return
            if not is_engine_active(OVERLAY_EASYTIER):
                return
            if not _is_easytier_console_mode():
                if write_taken_routes(accepted if is_taking else []):
                    apply_stored(hostname=socket.gethostname())
                return
            if is_taking:
                if is_routes_withheld():
                    set_routes_withheld(False)
                    apply_stored(hostname=socket.gethostname())
                return
            if is_linux() and _delete_routes(devices, own):
                set_routes_withheld(True)
        except (OSError, subprocess.SubprocessError, RuntimeError, ValueError):
            return

    def _withdraw(
        self, conflict: OverlayRouteConflict, routes: dict
    ) -> OverlayRouteConflict:
        """Delete one default route from the kernel.

        Args:
            conflict: The route.
            routes: Provider to ``(destination, device, table)`` as the
                kernel holds them.

        Returns:
            The conflict, ``is_withdrawn`` set when it was deleted.
        """
        is_withdrawn = False
        for destination, device, table in routes.get(conflict.provider, []):
            if _network_of(destination) != conflict.route:
                continue
            result = run(
                ["ip", "route", "del", conflict.route, "dev", device]
                + (["table", table] if table else []),
                is_checked=False,
            )
            is_withdrawn = result.is_success or is_withdrawn
        return dataclasses.replace(conflict, is_withdrawn=is_withdrawn)


def is_range_blocking(provider: str) -> bool:
    """Whether a range overlapping the hub's own networks keeps an engine
    from starting.

    Args:
        provider: The engine.

    Returns:
        True for EasyTier in manual mode, whose range is known before it
        runs; the others' ranges are read from the running engine.
    """
    return provider == OVERLAY_EASYTIER and not _is_easytier_console_mode()


def blocked_range(network: RouterNetworkConfig, provider: str) -> list:
    """The overlaps that keep one engine from starting.

    Args:
        network: The parsed router configuration.
        provider: The engine.

    Returns:
        Each overlap of its range with one of the hub's own networks, as
        :class:`OverlayOverlap`; empty when nothing keeps it from starting.
    """
    if not is_range_blocking(provider):
        return []
    local = network.with_overlay_devices(overlay_devices(network)).local_networks(
        device_addresses()
    )
    return overlaps_of(_easytier_subnets(), local)


def _delete_routes(devices: list, own: list) -> bool:
    """Delete the routes on these devices outside their own ranges.

    Args:
        devices: An engine's devices.
        own: Its own ranges.

    Returns:
        True when a route was deleted.
    """
    found = _kernel_routes({OVERLAY_EASYTIER: devices}).get(OVERLAY_EASYTIER, [])
    is_deleted = False
    for destination, device, table in found:
        if not subnet_routes([destination], own):
            continue
        result = run(
            ["ip", "route", "del", _network_of(destination), "dev", device]
            + (["table", table] if table else []),
            is_checked=False,
        )
        is_deleted = result.is_success or is_deleted
    return is_deleted


def _kernel_routes(devices: dict) -> dict:
    """The IPv4 routes naming each overlay's devices, in every table.

    Args:
        devices: Provider to its device names.

    Returns:
        Provider to ``(destination, device, table)`` triples, the default
        route written ``0.0.0.0/0``; empty when the kernel cannot be read.
    """
    result = run(
        ["ip", "-4", "-json", "route", "show", "table", "all"], is_checked=False
    )
    if not result.is_success:
        return {}
    try:
        entries = json.loads(result.stdout or "[]")
    except ValueError:
        return {}
    owners = {name: provider for provider, names in devices.items() for name in names}
    routes: dict = {provider: [] for provider in devices}
    for entry in entries:
        device = str(entry.get("dev", ""))
        if device not in owners or entry.get("type", "unicast") != "unicast":
            continue
        destination = str(entry.get("dst", ""))
        if destination == "default":
            destination = "0.0.0.0/0"
        table = str(entry.get("table", "") or "")
        routes[owners[device]].append(
            (destination, device, "" if table == "main" else table)
        )
    return routes


def _netbird_subnets() -> list:
    """The network NetBird's account gives this box, from the address the
    running daemon reports."""
    if not is_engine_active(OVERLAY_NETBIRD):
        return []
    address = overlay_parts()[OVERLAY_NETBIRD]().address()
    return [_network_of(address)] if address else []


def _tailscale_subnets() -> list:
    """The one address Tailscale gives this box, as a /32, from the running
    daemon."""
    if not is_engine_active(OVERLAY_TAILSCALE):
        return []
    address = overlay_parts()[OVERLAY_TAILSCALE]().address()
    return [f"{address}/32"] if address else []


def _easytier_subnets() -> list:
    """The networks EasyTier's addresses come from in its stored mode."""
    try:
        config = read_easytier()
    except ValueError:
        return []
    if config.is_console_mode:
        addresses = EasyTierStatusReader().addresses()
    else:
        addresses = [config.address] if config.address else []
    return [_network_of(address) for address in addresses]


def _network_of(cidr: str) -> str:
    """A CIDR in its normal form, or the text as given when it is not one."""
    try:
        return str(ipaddress.ip_network(cidr, strict=False))
    except ValueError:
        return cidr
