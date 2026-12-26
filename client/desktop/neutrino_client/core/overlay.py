"""This machine's place on each hub's virtual network.

A virtual network is not a service a hub publishes: it is a way to reach the
hub, so it lives beside the sessions rather than among the handlers. Each
hub's state names how to join each of its networks, preferred first: for
EasyTier either a manual network's name, secret and peer or an EasyTier
console's address, and for NetBird its setup key and management plane. Per
hub the network is ``off`` or ``on``, on the one engine the person chose; a
connect in progress is the job ``connecting``, and a failure is kept as the
error while it is off. The daemons the packages register as
services hold the network itself; this side starts and stops them and asks
where they stand, and leaves nothing behind on exit because nothing here is
what keeps a network up. Every engine is asked of the client daemon over its
local socket, a secret, a key and the console's address in the request's
body.

Errors are ``{"code", "params"}``, never an English sentence; every surface
does its own wording.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import functools
import ipaddress
import threading
import time
import urllib.parse

from neutrino_client.constants import (
    CLIENT_DAEMON_EASYTIER_TIMEOUT_S,
    CLIENT_OVERLAY_CONNECT_POLL_S,
    CLIENT_OVERLAY_LOGIN_TIMEOUT_S,
    CLIENT_OVERLAY_POLL_INTERVAL_S,
    CLIENT_OVERLAY_TITLES,
)
from neutrino_client.control.daemon_socket import ask_as_holder
from neutrino_client.core.client_daemon import (
    VERB_JOIN,
    VERB_JOIN_CONSOLE,
    VERB_LEAVE,
    VERB_LEAVE_CONSOLE,
    console_digest,
)
from neutrino_client.core.easytier_config import easytier_route, safe_hostname
from neutrino_client.core.easytier_status import (
    EASYTIER_TABLE_NODE,
    EASYTIER_TABLE_PEER,
    EASYTIER_TABLE_ROUTE,
    VERB_EASYTIER_STATUS,
)
from neutrino_client.core.monotonic_wait import MonotonicEvent
from neutrino_client.core.subnet_routes import choose_routes, overlapped_networks
from neutrino_client.exceptions import OverlayControlError, PlatformUnsupportedError
from neutrino_client.netbird.constants import NETBIRD_PROVIDER
from neutrino_client.netbird.driver import OverlayNetbirdDriver
from neutrino_client.tailscale.constants import TAILSCALE_PROVIDER
from neutrino_client.tailscale.driver import OverlayTailscaleDriver

# The two states of a hub's virtual network.
OVERLAY_STATE_OFF = "off"
OVERLAY_STATE_ON = "on"
OVERLAY_STATES = (OVERLAY_STATE_OFF, OVERLAY_STATE_ON)
# The step running on a hub's network, which its button shows.
OVERLAY_JOB_CONNECTING = "connecting"
OVERLAY_JOB_DISCONNECTING = "disconnecting"
# The one stage of a connect, which the line's reason names: the engine
# logging in until it has an address.
OVERLAY_STAGE_LOGIN = "login"
# A table the client daemon gave no answer to read.
_UNREAD = object()
# The EasyTier verbs the daemon answers after it restarted the core.
EASYTIER_CORE_VERBS = (VERB_JOIN, VERB_JOIN_CONSOLE, VERB_LEAVE, VERB_LEAVE_CONSOLE)
EASYTIER_PEER_LOCAL_COST = "Local"
# The two ways an EasyTier network is joined; an object that names neither
# is a manual one.
EASYTIER_MODE_MANUAL = "manual"
EASYTIER_MODE_CONSOLE = "console"


def is_console_material(material: dict) -> bool:
    """Whether an overlay object names an EasyTier console.

    Args:
        material: The hub's overlay object.

    Returns:
        True for ``{"provider": "easytier", "mode": "console"}``.
    """
    return (
        material.get("provider") == "easytier"
        and material.get("mode") == EASYTIER_MODE_CONSOLE
    )


def overlay_engines() -> dict:
    """The driver classes beside EasyTier's: NetBird's and Tailscale's.

    Returns:
        ``{provider: class}``, each class with ``key``, ``network``,
        ``hub_network`` and ``hub_name``.
    """
    return {
        NETBIRD_PROVIDER: OverlayNetbirdDriver,
        TAILSCALE_PROVIDER: OverlayTailscaleDriver,
    }


def overlay_key(material: dict) -> str:
    """The membership one hub's overlay object belongs to.

    Args:
        material: The hub's overlay object.

    Returns:
        ``easytier:<network name>``, ``easytier_console:<address>``, or the
        key the provider's driver gives.
    """
    engine = overlay_engines().get(material["provider"])
    if engine is not None:
        return engine.key(material)
    if is_console_material(material):
        return "easytier_console:" + material.get("config_server", "")
    return "easytier:" + material.get("network_name", "")


def overlay_network(material: dict) -> str:
    """The network one overlay object names, in the words a row shows.

    Args:
        material: The hub's overlay object.

    Returns:
        The network's name for a manual EasyTier network, the console's host
        for an EasyTier console, or the network the provider's driver names.
    """
    engine = overlay_engines().get(material["provider"])
    if engine is not None:
        return engine.network(material)
    if is_console_material(material):
        try:
            return (
                urllib.parse.urlsplit(material.get("config_server", "")).hostname or ""
            )
        except ValueError:
            return ""
    return material.get("network_name", "")


def overlay_hub_host(material: dict, urls: list, network: str = "") -> str:
    """The hub's own address on the network one object names.

    Args:
        material: The hub's overlay object.
        urls: The addresses the binding holds, in the hub's order.
        network: The prefix of the network this machine is on, as
            ``a.b.c.d/n``; empty takes the one the provider's driver names,
            and none for EasyTier.

    Returns:
        The object's ``hub_address``; else the host of the first of
        ``urls`` that is an IP address inside the network; else the hub's
        name the provider's driver gives; empty when there is none of them.
    """
    host = _address(material.get("hub_address", ""))
    if host:
        return host
    engine = overlay_engines().get(material["provider"])
    if engine is not None:
        network = engine.hub_network(network)
    for url in urls:
        try:
            host = urllib.parse.urlsplit(str(url)).hostname or ""
        except ValueError:
            continue
        if _is_inside(host, network):
            return host
    return engine.hub_name(material) if engine is not None else ""


def is_material_held_here(material: dict, urls: list, networks: list) -> bool:
    """Whether this machine is on the network one overlay object names.

    Args:
        material: The hub's overlay object.
        urls: The addresses the binding holds, in the hub's order.
        networks: This machine's networks.

    Returns:
        What the provider's driver says where it judges it itself, else
        whether the hub's address on that network sits in one of them.
    """
    engine = overlay_engines().get(material["provider"])
    if engine is not None and hasattr(engine, "is_held_here"):
        return engine.is_held_here(material, networks)
    return is_held_here(overlay_hub_host(material, urls), networks)


def is_held_here(host: str, networks: list) -> bool:
    """Whether an address sits in one of this machine's networks.

    Args:
        host: The hub's address on a virtual network.
        networks: This machine's networks, each ``a.b.c.d/n`` or an IPv6
            prefix, as its own addresses and their prefixes give them.

    Returns:
        True when ``host`` is an IP address inside one of them.
    """
    return any(_is_inside(host, network) for network in networks)


def _nobody(*_args) -> None:
    """Nobody listening."""


def _accepted() -> bool:
    """Routes accepted."""
    return True


def _routes_words(choice: dict) -> str:
    """A route choice in one log line."""
    if choice["overlaps"]:
        return "held, " + ", ".join(
            f"{item['route']} overlaps {item['network']}" for item in choice["overlaps"]
        )
    return "accepted " + (", ".join(choice["accepted"]) or "none offered")


def _no_interfaces() -> list:
    """No network of this machine is known."""
    return []


def _address(value) -> str:
    """An address without its prefix length."""
    return str(value or "").split("/", 1)[0]


def _network_of(value) -> str:
    """The network an address with its prefix length sits in; empty for none."""
    text = str(value or "")
    if "/" not in text:
        return ""
    try:
        return str(ipaddress.ip_interface(text).network)
    except ValueError:
        return ""


def _is_inside(host: str, network: str) -> bool:
    """Whether a host is an IP address inside a network."""
    if not network:
        return False
    try:
        return ipaddress.ip_address(host) in ipaddress.ip_network(network)
    except ValueError:
        return False


class OverlayEasytierDriver:
    """The client daemon, asked over its socket.

    A manual network's file names the subnet routes it takes, all or none,
    and the daemon restarts the core when it changes. A console's networks
    take what the console sets.
    """

    provider = "easytier"

    def __init__(self, *, platform, ask=None):
        """
        Args:
            platform: The machine's platform, which names the daemon's
                socket.
            ask: ``ask(address, request)`` returns the daemon's answer;
                None asks over the real socket.
        """
        self._platform = platform
        self._ask = ask if ask is not None else ask_as_holder
        # The routes each manual network's file was last given, by name.
        self._applied_routes: dict = {}

    def status(self, material: dict) -> dict:
        """Where this machine stands on the network the object names.

        Args:
            material: The hub's overlay object.

        Returns:
            ``{"is_on", "is_waiting", "is_other_network", "address",
            "network", "is_hub_seen", "peers"}``, ``peers`` being the other
            nodes of the instance's peer table, by address, sorted; a core
            that is not running runs no network, which reads as off, and a
            console's core that runs no instance is waiting. None when the
            core runs but its CLI gives no peer table to read.

        Raises:
            OverlayControlError: ``bundle_missing``, or
                ``overlay_daemon_down`` when the daemon does not answer.
        """
        status = self._request({"verb": "status"})
        _raise_refusal(status)
        if is_console_material(material):
            return self._console_status(material, status)
        if material["network_name"] not in (
            status.get("networks") or []
        ) or not status.get("is_running"):
            return _easytier_off()
        peers = self._peers(material["network_name"])
        if peers is None:
            return _easytier_off()
        if peers is _UNREAD:
            return None
        return _easytier_on(peers, material.get("hub_address", ""))

    def join(
        self, material: dict, hostname: str, *, is_routes_accepted: bool = True
    ) -> None:
        """Have the daemon join the network the object names.

        A manual network's file names the routes :meth:`apply_routes` would
        take when the core already runs it and this machine's networks are
        read, else the routes last given, else none.

        Args:
            material: The hub's overlay object.
            hostname: What this machine is called on a manual network.
            is_routes_accepted: Whether a manual network takes the subnet
                routes the peers offer.

        Raises:
            OverlayControlError: The daemon's refusal, ``overlay_other_network``
                while it holds another console, or ``overlay_daemon_down``.
            PlatformUnsupportedError: Where the client carries no EasyTier.
        """
        if is_console_material(material):
            self._send(
                material,
                {
                    "verb": "join_console",
                    "config_server": material["config_server"],
                    "is_secure_mode": bool(material.get("is_secure_mode")),
                },
            )
            return
        name = material["network_name"]
        routes = []
        if is_routes_accepted:
            networks = self._platform.local_networks()
            choice = self._route_choice(name, networks, material) if networks else None
            if choice is None:
                routes = self._applied_routes.get(name, [])
            else:
                routes = choice["accepted"]
        self._join_manual(material, hostname, routes)

    def apply_routes(
        self, material: dict, *, hostname: str, is_accepted: bool, networks: list
    ) -> "dict | None":
        """Have a manual network's file name the subnet routes it takes, all or none.

        While the switch is on these are the IPv4 routes the other peers
        offer, unless one overlaps one of ``networks``; then none. While it
        is off, none. The daemon restarts the core when the file changes. A
        console's network, a manual one whose file already names these
        routes, and one whose core lists no other peer are left as they are.

        Args:
            material: The hub's overlay object.
            hostname: What this machine is called on a manual network.
            is_accepted: The routes switch.
            networks: This machine's networks.

        Returns:
            ``{"state", "accepted", "overlaps"}`` while the switch is on,
            each overlap ``{"route", "network"}``; None while it is off, for
            a console, and while the core lists no other peer.

        Raises:
            OverlayControlError: The daemon's refusal, ``bundle_missing`` or
                ``overlay_daemon_down``.
            PlatformUnsupportedError: Where the client carries no EasyTier.
        """
        if is_console_material(material):
            return None
        name = material["network_name"]
        choice = None
        if is_accepted:
            choice = self._route_choice(name, networks, material)
        if is_accepted and choice is None:
            return None
        routes = choice["accepted"] if choice is not None else []
        if self._applied_routes.get(name) != routes:
            self._join_manual(material, hostname, routes)
        return choice

    def leave(self, material: dict) -> None:
        """Have the daemon leave the network the object names.

        A console is left only while it is the one the daemon holds.

        Args:
            material: The hub's overlay object.

        Raises:
            OverlayControlError: The daemon's refusal, or
                ``overlay_daemon_down``.
            PlatformUnsupportedError: Where the client carries no EasyTier.
        """
        if is_console_material(material):
            console = self._request({"verb": "status"}).get("console")
            digest = console.get("digest") if isinstance(console, dict) else None
            if digest != console_digest(material["config_server"]):
                return
            request = {"verb": "leave_console"}
        else:
            request = {"verb": "leave", "network_name": material["network_name"]}
            self._applied_routes.pop(material["network_name"], None)
        _raise_refusal(self._request(request))

    def _join_manual(self, material: dict, hostname: str, routes: list) -> None:
        """Have the daemon write a manual network's file with these routes."""
        self._send(
            material,
            {
                "verb": "join",
                "network_name": material["network_name"],
                "network_secret": material["network_secret"],
                "peer": material["peer"],
                "hostname": safe_hostname(hostname),
                "routes": routes,
            },
        )
        self._applied_routes[material["network_name"]] = routes

    def _send(self, material: dict, request: dict) -> None:
        """One join request; a refusal raised as its code."""
        answer = self._request(request)
        if answer.get("code") == "overlay_other_network":
            raise OverlayControlError(
                "overlay_other_network", {"network": overlay_network(material)}
            )
        _raise_refusal(answer)

    def _route_choice(
        self, instance: str, networks: list, material: dict
    ) -> "dict | None":
        """The routes a manual network takes; None when its core lists no other peer.

        A route inside the network of this node's own address, or inside the
        hub's network the object names, is no subnet route.
        """
        rows = self._table(EASYTIER_TABLE_ROUTE, instance)
        if not isinstance(rows, list):
            return None
        others = [row for row in rows if row.get("path_len", 0) != 0]
        if not others:
            return None
        own = [
            _network_of(row.get("ipv4")) for row in rows if row.get("path_len", 0) == 0
        ]
        own.append(str(material.get("hub_network", "") or ""))
        offered = set()
        for row in others:
            cidrs = row.get("proxy_cidrs") or []
            if isinstance(cidrs, str):
                cidrs = cidrs.split(",")
            if isinstance(cidrs, list):
                offered.update(easytier_route(cidr) for cidr in cidrs)
        offered.discard("")
        return choose_routes(sorted(offered), networks, [text for text in own if text])

    def _console_status(self, material: dict, status: dict) -> dict:
        """Where this machine stands on the console the object names."""
        console = status.get("console")
        digest = console.get("digest") if isinstance(console, dict) else None
        if digest is None:
            return _easytier_off()
        if digest != console_digest(material["config_server"]):
            off = _easytier_off()
            off["is_other_network"] = True
            return off
        if not status.get("is_running"):
            return _easytier_off()
        manual = set(status.get("networks") or [])
        names = [name for name in self._instances() if name not in manual]
        if not names:
            waiting = _easytier_off()
            waiting["is_waiting"] = True
            return waiting
        peers = self._peers(names[0])
        if peers is None:
            return _easytier_off()
        if peers is _UNREAD:
            return None
        return _easytier_on(peers, material.get("hub_address", ""))

    def _instances(self) -> list:
        """The names of the instances the core runs; empty when it lists none."""
        rows = self._table(EASYTIER_TABLE_NODE, "")
        if not isinstance(rows, list):
            return []
        return [
            str(row.get("instance_name") or "")
            for row in rows
            if row.get("instance_name")
        ]

    def _peers(self, instance: str):
        """One instance's peers; None when the core runs no such instance, and
        ``_UNREAD`` when the CLI timed out, failed or printed no peer table."""
        return self._table(EASYTIER_TABLE_PEER, instance)

    def _table(self, table: str, instance: str):
        """One table of the daemon's core, read by the client daemon.

        Returns:
            The rows, each an object; None when the core runs no such
            instance, and ``_UNREAD`` when the client daemon or the CLI gave
            no table to read.

        Raises:
            OverlayControlError: The client daemon's refusal,
                ``bundle_missing`` or ``client_not_holder``.
        """
        request = {"verb": VERB_EASYTIER_STATUS, "table": table}
        if instance:
            request["instance"] = instance
        try:
            answer = self._request(request)
        except OverlayControlError:
            return _UNREAD
        _raise_refusal(answer)
        found = answer.get("easytier")
        if not isinstance(found, dict):
            return _UNREAD
        if found.get("is_instance_missing"):
            return None
        rows = found.get("rows")
        if not found.get("is_read") or not isinstance(rows, list):
            return _UNREAD
        return [row for row in rows if isinstance(row, dict)]

    def _request(self, request: dict) -> dict:
        """One request to the daemon; a join or a leave waits out the core's restart.

        Raises:
            OverlayControlError: ``overlay_daemon_down`` when it does not
                answer.
            PlatformUnsupportedError: Where the client carries no EasyTier.
        """
        address = self._platform.client_daemon_address()
        try:
            if request.get("verb") in EASYTIER_CORE_VERBS:
                return self._ask(
                    address, request, timeout_s=CLIENT_DAEMON_EASYTIER_TIMEOUT_S
                )
            return self._ask(address, request)
        except (OSError, ValueError) as error:
            raise OverlayControlError(
                "overlay_daemon_down", {"detail": str(error)[:200]}
            )


def _easytier_off() -> dict:
    return {
        "is_on": False,
        "is_waiting": False,
        "is_other_network": False,
        "address": "",
        "network": "",
        "is_hub_seen": False,
        "peers": [],
    }


def _easytier_on(peers: list, hub_address: str) -> dict:
    """An instance that runs, read from its peers.

    The hub is seen when a peer holds the hub's address; a hub that names
    none is seen when any other peer is. Each other peer is named by its
    address, or by its hostname while it has none.
    """
    local = [row for row in peers if row.get("cost") == EASYTIER_PEER_LOCAL_COST]
    others = [row for row in peers if row.get("cost") != EASYTIER_PEER_LOCAL_COST]
    if hub_address:
        is_hub_seen = any(
            _address(row.get("ipv4")) == _address(hub_address) for row in others
        )
    else:
        is_hub_seen = bool(others)
    return {
        "is_on": True,
        "is_waiting": False,
        "is_other_network": False,
        "address": _address(local[0].get("ipv4")) if local else "",
        "network": _network_of(local[0].get("ipv4")) if local else "",
        "is_hub_seen": is_hub_seen,
        "peers": sorted(
            {
                _address(row.get("ipv4")) or str(row.get("hostname", "") or "")
                for row in others
            }
        ),
    }


def _raise_refusal(answer: dict) -> None:
    """Raise the daemon's refusal, when its answer is one.

    Raises:
        OverlayControlError: The refusal's code and params.
    """
    code = answer.get("code")
    if isinstance(code, str) and code:
        params = answer.get("params")
        raise OverlayControlError(code, params if isinstance(params, dict) else {})


class OverlayMemberships:
    """Each joined hub's virtual network: ``off`` or ``on``.

    A hub names its networks in its order of preference, and the person
    chooses one engine among them while the network is off; the chosen one
    is the first until they do. Connect is one attempt, the job
    ``connecting`` in its one stage ``login``: the engine up and an address
    on the network within its limit, and the network is then ``on``,
    whatever the hub's channel does. Nothing here retries, moves to another
    network, or changes the choice. At start, the one network the client's
    own engine already runs is ``on`` with no connect, and so is one that
    gets its address here later, at the poll that sees it, unless the person
    turned that hub's line off since the start. While a hub's network
    is on, the poll asks its
    engine whether it still stands, a change of the engine's peers between
    two polls names the hub's route again as a network change, and a
    network the hub stops naming is left with ``overlay_withdrawn``.

    Each poll also reads this machine's networks: a hub's network that holds
    the hub's address on an engine is running here, unless the client's own
    engine runs it or was last left on with it. Such an engine is not
    connected to by this side.

    The engine of a network that is on takes the subnet routes the switch
    allows, at the connect, at each poll and at once when the switch moves:
    none while it is off or this machine's networks are not read, and while
    it is on every route unless one overlaps one of this machine's networks,
    then none. A connect to a network whose range overlaps one of this
    machine's networks stays off with ``overlay_range_overlap``.
    """

    def __init__(
        self,
        *,
        platform,
        bindings_of,
        hostname: str,
        log=print,
        on_change=None,
        on_route=None,
        keep_choice=None,
        drivers=None,
        start_thread=None,
        clock=None,
        local_interfaces=None,
        ask_key=None,
        is_routes_accepted=None,
        login_timeout_s: float = CLIENT_OVERLAY_LOGIN_TIMEOUT_S,
        poll_s: float = CLIENT_OVERLAY_CONNECT_POLL_S,
    ):
        """
        Args:
            platform: The machine's platform.
            bindings_of: Returns one ``{hub_id, overlays, urls, pick,
                is_on}`` per hub joined, in order: the hub's overlay
                objects, the addresses the binding holds, the provider
                chosen or empty, and whether the network was last on.
            hostname: What this machine is called on an EasyTier network.
            log: Callable used for progress messages.
            on_change: Called with no arguments after every change a page
                draws; None for nobody listening.
            on_route: ``on_route(hub_id, host, provider)`` names the hub's
                address on the network that just turned on, or whose peers
                changed, and its engine, or two empty strings once the
                network is off; None for nobody listening.
            keep_choice: ``keep_choice(hub_id, is_on, pick)`` writes where
                the network stands and the engine chosen onto the binding,
                raising OSError when it cannot; None keeps nothing.
            drivers: ``{provider: driver}``; None builds EasyTier's driver
                and NetBird's over the platform.
            start_thread: ``start_thread(target)`` runs a step; None uses a
                daemon thread. Tests pass one that runs inline.
            clock: Returns the monotonic time; None uses ``time.monotonic``.
            local_interfaces: Returns this machine's networks, each
                ``{"network", "name"}``, the network as ``a.b.c.d/n`` or an
                IPv6 prefix and the name its interface; None knows none.
            ask_key: ``ask_key(hub_id, provider)`` returns a key the hub
                made for this client to join its network, raising
                OverlayControlError when the hub refuses or does not answer;
                None asks nobody.
            is_routes_accepted: Returns whether the networks' subnet routes
                are accepted; None accepts them.
            login_timeout_s: How long the ``login`` stage may take; a
                console that registered this machine and assigned no
                network yet waits with no limit.
            poll_s: How often a connect looks again.
        """
        self._platform = platform
        self._bindings_of = bindings_of
        self._hostname = hostname
        self._log = log
        self._on_change = on_change if on_change is not None else _nobody
        self._on_route = on_route if on_route is not None else _nobody
        self._keep_choice = keep_choice if keep_choice is not None else _nobody
        self._start_thread = (
            start_thread if start_thread is not None else _start_daemon_thread
        )
        self._clock = clock if clock is not None else time.monotonic
        self._local_interfaces = (
            local_interfaces if local_interfaces is not None else _no_interfaces
        )
        self._login_timeout_s = login_timeout_s
        self._poll_s = poll_s
        self._drivers = (
            drivers
            if drivers is not None
            else {
                **{
                    provider: engine(platform=platform)
                    for provider, engine in overlay_engines().items()
                },
                "easytier": OverlayEasytierDriver(platform=platform),
            }
        )
        self._ask_key = ask_key
        self._is_routes_accepted = (
            is_routes_accepted if is_routes_accepted is not None else _accepted
        )
        self._lock = threading.Lock()
        # Each joined hub's objects as last read, by hub id, preferred first.
        self._materials: dict = {}
        # Each joined hub's addresses as its binding holds them, by hub id.
        self._urls: dict = {}
        # Each joined hub's choice: {pick, is_on}.
        self._choices: dict = {}
        # One record per hub: {state, stage, is_waiting, address, peers,
        # error, job, material, count, cancel}. ``material`` is the network
        # in use while a connect runs or it is on, ``peers`` the engine's
        # other peers at the last look, and ``count`` tells a step that was
        # overtaken apart.
        self._records: dict = {}
        # The providers whose hub's address this machine's own networks hold
        # at the last look, by hub id, the client's own engine's or not.
        self._held_here: dict = {}
        # Of those, the providers whose network the client's own engine runs
        # though no hub's line claims the engine, by hub id.
        self._own_here: dict = {}
        # This machine's networks at the last look, each {network, name}, and
        # their networks alone.
        self._interfaces: list = []
        self._networks: list = []
        # The last failure to apply the routes switch, by hub id.
        self._routes_errors: dict = {}
        # The routes each network that is on took while the switch is on, as
        # its driver chose them, by hub id.
        self._routes_choices: dict = {}
        # The hubs whose line the person turned off since the start.
        self._turned_off: set = set()
        self._news = MonotonicEvent()
        self._stop = threading.Event()
        self._thread: "threading.Thread | None" = None
        # Locked across a write onto a binding, so ``stop_keeping`` waits for it.
        self._keep_lock = threading.Lock()
        self._is_keeping = True

    # --- what the page draws ---

    def hub_row(self, hub_id: str) -> dict:
        """The virtual network part of one hub's row.

        Args:
            hub_id: The hub, by its id.

        Returns:
            ``{network, networks, state, stage, is_waiting, address,
            error}``: the provider chosen or in use, ``[{provider,
            network, is_running_here}]`` for every network the hub names,
            the last whether an engine the client did not start already
            holds that network here, ``off`` or ``on``,
            ``login`` while a connect runs and else empty, whether a console
            registered this machine and assigned it no network yet, this
            machine's address while on, and ``{code, params}`` of the last
            failure while off, else None.
        """
        with self._lock:
            record = dict(self._records.get(hub_id) or _off_record())
            materials = list(self._materials.get(hub_id) or [])
            chosen = self._chosen(hub_id)
            running_here = {
                item["provider"]
                for item in materials
                if self._is_running_here(hub_id, item["provider"])
            }
        material = record["material"] or chosen
        return {
            "network": material["provider"] if material else "",
            "networks": [
                {
                    "provider": item["provider"],
                    "network": overlay_network(item),
                    "is_running_here": item["provider"] in running_here,
                }
                for item in materials
            ],
            "state": record["state"],
            "stage": record["stage"],
            "is_waiting": record["is_waiting"],
            "address": record["address"],
            "error": dict(record["error"]) if record["error"] else None,
        }

    def job(self, hub_id: str) -> str:
        """The step running on one hub's network: empty, connecting or disconnecting."""
        with self._lock:
            return (self._records.get(hub_id) or {}).get("job", "")

    def routes_view(self) -> "dict | None":
        """The subnet routes the network that is on takes, as the Network card draws them.

        Returns:
            None while the switch is off, no network is on, or its routes
            are not read; else ``{"is_routes_accepted", "state",
            "accepted", "overlaps"}``, ``state`` being ``accepted`` with
            every route taken or ``held`` with none, and each overlap
            ``{"route", "network", "name"}``, ``name`` being the interface
            holding the network.
        """
        if not self._is_routes_accepted():
            return None
        with self._lock:
            choices = [
                self._routes_choices[hub_id]
                for hub_id, record in self._records.items()
                if record["state"] == OVERLAY_STATE_ON
                and hub_id in self._routes_choices
            ]
            names = {}
            for item in self._interfaces:
                names.setdefault(item["network"], item.get("name", ""))
        if not choices:
            return None
        choice = choices[0]
        return {
            "is_routes_accepted": True,
            "state": choice["state"],
            "accepted": list(choice["accepted"]),
            "overlaps": [
                {
                    "route": item["route"],
                    "network": item["network"],
                    "name": names.get(item["network"], ""),
                }
                for item in choice["overlaps"]
            ],
        }

    # --- what a press does ---

    def connect(self, hub_id: str) -> None:
        """Start one connect to the chosen network of a hub that is off.

        A press while the network is not off, or on a hub that names no
        network, is dropped and logged. While another hub's network is not
        off, the line stays off with ``overlay_other_network``; while the
        network's range overlaps one of this machine's networks, with
        ``overlay_range_overlap``; and while the chosen engine already runs
        here, with ``overlay_running_here``. This machine's networks are
        read again first.

        Args:
            hub_id: The hub, by its id.
        """
        self.refresh_bindings()
        self.look_here()
        with self._lock:
            record = self._records.setdefault(hub_id, _off_record())
            material = self._chosen(hub_id)
            overlap = self._range_overlap(hub_id, material) if material else None
            is_other_busy = any(
                other_id != hub_id
                and (other["state"] != OVERLAY_STATE_OFF or other["job"])
                for other_id, other in self._records.items()
            )
            if record["state"] != OVERLAY_STATE_OFF or record["job"] or not material:
                material = None
            elif is_other_busy:
                record["error"] = {
                    "code": "overlay_other_network",
                    "params": {"network": overlay_network(material)},
                }
            elif overlap is not None:
                is_other_busy = True
                record["error"] = {"code": "overlay_range_overlap", "params": overlap}
            elif self._is_running_here(hub_id, material["provider"]):
                is_other_busy = True
                provider = material["provider"]
                record["error"] = {
                    "code": "overlay_running_here",
                    "params": {"engine": CLIENT_OVERLAY_TITLES.get(provider, provider)},
                }
            else:
                self._turned_off.discard(hub_id)
                record.update(
                    stage=OVERLAY_STAGE_LOGIN,
                    is_waiting=False,
                    job=OVERLAY_JOB_CONNECTING,
                    error=None,
                    address="",
                    material=material,
                    count=record["count"] + 1,
                    cancel=MonotonicEvent(),
                )
                count, cancel = record["count"], record["cancel"]
        if material is None:
            self._log(f"overlay: a connect of {hub_id} was dropped")
            return
        if is_other_busy:
            self._log(f"overlay: {hub_id}: {record['error']['code']}")
            self._keep(hub_id, False)
            self._on_change()
            return
        self._log(f"overlay: connecting to {overlay_network(material)}")
        self._on_change()
        self._start_thread(
            functools.partial(self._attempt, hub_id, material, count, cancel)
        )

    def cancel(self, hub_id: str) -> None:
        """Stop a connect in progress; the network goes off once its engine stops.

        Args:
            hub_id: The hub, by its id.
        """
        with self._lock:
            record = self._records.get(hub_id)
            if record is None or record["job"] != OVERLAY_JOB_CONNECTING:
                record = None
            else:
                record["cancel"].set()
                record["count"] += 1
                record["job"] = OVERLAY_JOB_DISCONNECTING
                count, material = record["count"], record["material"]
                self._turned_off.add(hub_id)
        if record is None:
            self._log(f"overlay: a cancel of {hub_id} was dropped")
            return
        self._log(f"overlay: cancelling the connect to {overlay_network(material)}")
        self._on_change()
        self._start_thread(functools.partial(self._run_stop, hub_id, material, count))

    def disconnect(self, hub_id: str) -> None:
        """Stop the engine of a network that is on; it goes off once stopped.

        Args:
            hub_id: The hub, by its id.
        """
        with self._lock:
            record = self._records.get(hub_id)
            if record is None or record["state"] != OVERLAY_STATE_ON or record["job"]:
                record = None
            else:
                record["count"] += 1
                record["job"] = OVERLAY_JOB_DISCONNECTING
                count, material = record["count"], record["material"]
                self._turned_off.add(hub_id)
        if record is None:
            self._log(f"overlay: a disconnect of {hub_id} was dropped")
            return
        self._log(f"overlay: disconnecting from {overlay_network(material)}")
        self._on_change()
        self._start_thread(functools.partial(self._run_stop, hub_id, material, count))

    def pick(self, hub_id: str, provider: str) -> None:
        """Choose the engine of a hub whose network is off.

        A pick while the network is not off, or of a network the hub does
        not name, is dropped and logged.

        Args:
            hub_id: The hub, by its id.
            provider: The provider of the network chosen.
        """
        self.refresh_bindings()
        with self._lock:
            record = self._records.get(hub_id) or _off_record()
            providers = [item["provider"] for item in self._materials.get(hub_id) or []]
            is_taken = (
                record["state"] == OVERLAY_STATE_OFF
                and not record["job"]
                and provider in providers
            )
            if is_taken:
                self._choices.setdefault(hub_id, {"is_on": False})["pick"] = provider
        if not is_taken:
            self._log(f"overlay: a pick of {provider} for {hub_id} was dropped")
            return
        self._keep(hub_id, False, provider)
        self._on_change()

    def clear_error(self, hub_id: str) -> None:
        """Forget the last failure of one hub's network, as a refresh does.

        Args:
            hub_id: The hub, by its id.
        """
        with self._lock:
            record = self._records.get(hub_id)
            if record is None or not record["error"]:
                return
            record["error"] = None
        self._on_change()

    # --- the loop ---

    def start(self) -> None:
        """Connect each network that was last on once, then watch on a thread."""
        thread = threading.Thread(
            target=self._poll_forever, name="client_overlay", daemon=True
        )
        thread.start()
        self._thread = thread

    def stop(self) -> None:
        """End the poll and a connect still logging in. Every network stays as it is. Idempotent."""
        self._stop.set()
        self._news.set()

    def stop_keeping(self) -> None:
        """End the writes onto the bindings. A write running finishes first. Idempotent."""
        with self._keep_lock:
            self._is_keeping = False

    def resume(self) -> None:
        """Take over a network the client's own engine runs, then connect once the hub whose Use at start is on."""
        self.refresh_bindings()
        self._take_over_running()
        with self._lock:
            hub_ids = [
                hub_id
                for hub_id, choice in self._choices.items()
                if choice.get("is_auto_connect")
                and self._materials.get(hub_id)
                and (self._records.get(hub_id) or _off_record())["state"]
                == OVERLAY_STATE_OFF
            ]
        for hub_id in hub_ids[:1]:
            self._log(f"overlay: {hub_id} connects at start; connecting once")
            self.connect(hub_id)

    def apply_routes(self) -> None:
        """Have every network that is on take the routes switch, on the poll's thread."""
        self._news.set()

    def refresh(self) -> None:
        """Read the bindings again; a network the hub stopped naming is left."""
        self.refresh_bindings()
        self._withdraw()

    def refresh_bindings(self) -> None:
        """Take each hub's overlay objects and choice as the sessions hold them now."""
        materials = {}
        urls = {}
        choices = {}
        for row in self._bindings_of():
            hub_id = row.get("hub_id")
            if not hub_id:
                continue
            materials[hub_id] = [
                dict(item)
                for item in row.get("overlays") or []
                if isinstance(item, dict)
            ]
            urls[hub_id] = [str(url) for url in row.get("urls") or []]
            choices[hub_id] = {
                "pick": str(row.get("pick", "") or ""),
                "is_on": row.get("is_on") is True,
                "is_auto_connect": row.get("is_auto_connect") is True,
            }
        with self._lock:
            is_changed = materials != self._materials
            self._materials = materials
            self._urls = urls
            self._choices = choices
        if is_changed:
            self._on_change()

    def watch(self) -> None:
        """Ask the engine of every network that is on whether it still stands.

        A network whose engine names other peers than at the last look has
        its route named again, which the hub's session takes as a network
        change, and every network that stands takes the routes switch. A
        status the engine gives no answer to leaves the network as it
        stands until the next look. This machine's networks are read again
        first, and a network the client's own engine runs with an address
        among them is taken over as at start.
        """
        self.refresh()
        self.look_here()
        self._take_over_running(is_later=True)
        with self._lock:
            held = [
                (hub_id, record["material"], record["count"])
                for hub_id, record in self._records.items()
                if record["state"] == OVERLAY_STATE_ON and not record["job"]
            ]
        for hub_id, material, count in held:
            try:
                status = self._drivers[material["provider"]].status(material)
            except OverlayControlError as error:
                self._lost(hub_id, material, count, _refusal(error))
                continue
            if status is None:
                self._log(f"overlay: {overlay_network(material)}: status not read")
                continue
            if not status["is_on"]:
                self._lost(hub_id, material, count, _engine_stopped())
                continue
            self._apply_routes(hub_id, material)
            peers = list(status.get("peers") or [])
            with self._lock:
                record = self._records.get(hub_id)
                is_current = record is not None and record["count"] == count
                is_moved = is_current and record["address"] != status["address"]
                is_peered = is_current and record["peers"] != peers
                if is_moved:
                    record["address"] = status["address"]
                if is_peered:
                    record["peers"] = peers
                urls = list(self._urls.get(hub_id) or [])
            if is_moved:
                self._on_change()
            if is_peered:
                self._log(f"overlay: the peers on {overlay_network(material)} changed")
                host = overlay_hub_host(material, urls, status.get("network", ""))
                self._on_route(hub_id, host, material["provider"])

    def look_here(self) -> None:
        """Read which hubs' networks this machine's own addresses already sit in.

        A read that finds no network failed, and the last networks read stand.
        """
        interfaces = [
            dict(item)
            for item in self._local_interfaces()
            if isinstance(item, dict) and item.get("network")
        ]
        with self._lock:
            if interfaces:
                self._interfaces = interfaces
                self._networks = [item["network"] for item in interfaces]
            networks = list(self._networks)
            hubs = [
                (hub_id, list(materials), list(self._urls.get(hub_id) or []))
                for hub_id, materials in self._materials.items()
            ]
        held = {
            hub_id: {
                material["provider"]
                for material in materials
                if is_material_held_here(material, urls, networks)
            }
            for hub_id, materials, urls in hubs
        }
        with self._lock:
            unclaimed = [
                (hub_id, material)
                for hub_id, materials, _urls in hubs
                for material in materials
                if material["provider"] in held[hub_id]
                and not self._is_claimed(material["provider"])
            ]
        own = {hub_id: set() for hub_id in held}
        for hub_id, material in unclaimed:
            if self._is_own_engine_on(material):
                own[hub_id].add(material["provider"])
        with self._lock:
            is_changed = held != self._held_here
            is_own_changed = own != self._own_here
            self._held_here = held
            self._own_here = own
        if is_changed:
            named = [
                f"{hub_id} {sorted(each)}" for hub_id, each in held.items() if each
            ]
            self._log("overlay: networks held here: " + (", ".join(named) or "none"))
        if is_changed or is_own_changed:
            self._on_change()

    def release_hub(self, hub_id: str) -> int:
        """Let go of one hub's network: stopped unless another hub is on it.

        Args:
            hub_id: The hub being let go of.

        Returns:
            How many engines were stopped.
        """
        with self._lock:
            record = self._records.pop(hub_id, None)
            self._routes_choices.pop(hub_id, None)
            self._materials.pop(hub_id, None)
            self._urls.pop(hub_id, None)
            self._choices.pop(hub_id, None)
        if record is None or record["material"] is None:
            return 0
        if record["cancel"] is not None:
            record["cancel"].set()
        if self._is_shared(hub_id, record["material"]):
            return 0
        self._log(f"overlay: leaving {overlay_network(record['material'])}")
        self._stop_engine(record["material"])
        return 1

    def release(self) -> int:
        """Let go of nothing: the daemons hold the networks.

        Returns:
            How many networks stay on.
        """
        with self._lock:
            return sum(
                1
                for record in self._records.values()
                if record["state"] == OVERLAY_STATE_ON
            )

    def _poll_forever(self) -> None:
        try:
            self.refresh_bindings()
            self.look_here()
            self.resume()
        except Exception as error:  # noqa: BLE001 - the poll must survive
            self._log(f"overlay: could not connect at start: {error}")
        while not self._stop.is_set():
            self._news.wait(timeout=CLIENT_OVERLAY_POLL_INTERVAL_S)
            self._news.clear()
            if self._stop.is_set():
                return
            try:
                self.watch()
            except Exception as error:  # noqa: BLE001 - the poll must survive
                self._log(f"overlay: could not look at the networks: {error}")

    # --- the steps ---

    def _attempt(self, hub_id: str, material: dict, count: int, cancel) -> None:
        """One connect: stage ``login`` to an address, and the network is on."""
        driver = self._drivers[material["provider"]]
        status = self._login(hub_id, material, count, cancel, driver)
        if status is None:
            return
        address = status["address"]
        with self._lock:
            record = self._records.get(hub_id)
            is_current = record is not None and record["count"] == count
            if is_current:
                record.update(
                    state=OVERLAY_STATE_ON,
                    stage="",
                    is_waiting=False,
                    address=address,
                    peers=list(status.get("peers") or []),
                    job="",
                    cancel=None,
                )
            urls = list(self._urls.get(hub_id) or [])
        if not is_current:
            return
        self._log(f"overlay: on {overlay_network(material)} as {address}")
        self._tell_on(hub_id, material, status, urls)

    def _take_over_running(self, *, is_later: bool = False) -> None:
        """Turn on the line of the one network the client's own engine already runs.

        The hubs last left on come first, each with its chosen network
        first. The first network whose engine reads on with an address is
        taken, with no join. Nothing is taken while any line is not off or
        a step runs, a connect begun during the look among them.

        Args:
            is_later: A look after the start: only a network whose hub's
                address this machine's networks hold is asked, and none of
                a hub whose line the person turned off since the start.
        """
        with self._lock:
            is_busy = any(
                record["state"] != OVERLAY_STATE_OFF or record["job"]
                for record in self._records.values()
            )
            left_on = [
                hub_id
                for hub_id in self._materials
                if (self._choices.get(hub_id) or {}).get("is_on")
            ]
            others = [hub_id for hub_id in self._materials if hub_id not in left_on]
            candidates = []
            for hub_id in left_on + others:
                chosen = self._chosen(hub_id)
                rest = [
                    material
                    for material in self._materials.get(hub_id) or []
                    if material is not chosen
                ]
                candidates += [
                    (hub_id, material)
                    for material in ([chosen] if chosen else []) + rest
                    if not is_later
                    or (
                        hub_id not in self._turned_off
                        and material["provider"] in self._held_here.get(hub_id, set())
                    )
                ]
        if is_busy or not candidates:
            return
        for hub_id, material in candidates:
            status = self._own_engine_status(material)
            if not status or not status["is_on"] or not status["address"]:
                continue
            with self._lock:
                is_busy = any(
                    record["state"] != OVERLAY_STATE_OFF or record["job"]
                    for record in self._records.values()
                )
                if is_busy or hub_id not in self._materials:
                    return
                record = self._records.setdefault(hub_id, _off_record())
                record.update(
                    state=OVERLAY_STATE_ON,
                    stage="",
                    is_waiting=False,
                    address=status["address"],
                    peers=list(status.get("peers") or []),
                    error=None,
                    job="",
                    material=material,
                    count=record["count"] + 1,
                    cancel=None,
                )
                urls = list(self._urls.get(hub_id) or [])
            self._log(
                f"overlay: on {overlay_network(material)} as {status['address']},"
                + (" running here" if is_later else " running at start")
            )
            self._tell_on(hub_id, material, status, urls)
            return

    def _tell_on(self, hub_id: str, material: dict, status: dict, urls: list) -> None:
        """Give a network that turned on the routes switch, its place on the binding and its route to the hub."""
        self._apply_routes(hub_id, material)
        self._keep(hub_id, True, material["provider"])
        self._on_change()
        host = overlay_hub_host(material, urls, status.get("network", ""))
        self._on_route(hub_id, host, material["provider"])

    def _login(
        self, hub_id: str, material: dict, count: int, cancel, driver
    ) -> "dict | None":
        """Stage ``login``: the engine's status once it has an address; None if not."""
        network = overlay_network(material)
        started = self._clock()
        deadline = started + self._login_timeout_s
        self._log(f"overlay: {network}: stage login started")
        joined = self._join_in_time(hub_id, material, count, cancel, driver, deadline)
        if isinstance(joined, (OverlayControlError, PlatformUnsupportedError)):
            self._log_end("login", network, started, joined.code)
            self._settle_off(hub_id, count, _refusal(joined))
            return None
        if isinstance(joined, BaseException):
            raise joined
        if joined:
            self._log_end("login", network, started, joined)
            return None
        while not cancel.is_set() and not self._stop.is_set():
            try:
                status = driver.status(material)
            except OverlayControlError:
                status = None
            if status is not None and status["is_on"] and status["address"]:
                self._log_end("login", network, started, status["address"])
                return status
            if status is not None and status.get("is_waiting") and deadline:
                deadline = 0
                self._log(f"overlay: {network}: registered, waiting for the console")
                self._note_waiting(hub_id, count)
            if deadline and self._clock() >= deadline:
                self._log_end("login", network, started, "overlay_no_address")
                self._fail(hub_id, material, count, "overlay_no_address")
                return None
            cancel.wait(self._poll_s)
        self._log_end("login", network, started, "cancelled")
        return None

    def _join_in_time(
        self, hub_id: str, material: dict, count: int, cancel, driver, deadline: float
    ):
        """Run the engine's join on a thread of its own, within the login deadline.

        A join still running at the deadline or a cancel is given up: past
        the deadline the line goes off with ``overlay_no_address`` here. The
        engine is stopped once the join ends and the line is settled,
        whichever comes last, unless the client is stopping, a later connect
        holds the hub's network or another hub's network runs on it.

        Returns:
            None once the join ended; the exception it raised; or
            ``overlay_no_address`` past the deadline, ``cancelled`` after a
            cancel or a stop, while it still runs.
        """
        finished = threading.Event()
        gate = threading.Lock()
        outcome: dict = {"error": None, "is_done": False, "is_settled": False}

        def join() -> None:
            try:
                if getattr(driver, "is_key_asked", False):
                    driver.join(
                        material,
                        self._hostname,
                        is_routes_accepted=self._is_routes_accepted(),
                        ask_key=functools.partial(
                            self._ask_overlay_key, hub_id, material["provider"]
                        ),
                    )
                else:
                    driver.join(
                        material,
                        self._hostname,
                        is_routes_accepted=self._is_routes_accepted(),
                    )
            except Exception as error:  # noqa: BLE001 - handed to the stage
                outcome["error"] = error
            with gate:
                outcome["is_done"] = True
                is_late = outcome["is_settled"] and not self._stop.is_set()
            finished.set()
            if is_late:
                self._leave_late(hub_id, material)

        threading.Thread(target=join, name="client_overlay_join", daemon=True).start()
        while not finished.wait(self._poll_s):
            if cancel.is_set() or self._stop.is_set():
                reason = "cancelled"
            elif deadline and self._clock() >= deadline:
                reason = "overlay_no_address"
            else:
                continue
            with gate:
                if outcome["is_done"]:
                    break
            if reason == "overlay_no_address":
                self._settle_off(hub_id, count, {"code": reason, "params": {}})
            with gate:
                outcome["is_settled"] = True
                is_late = outcome["is_done"] and not self._stop.is_set()
            if is_late:
                self._leave_late(hub_id, material)
            return reason
        return outcome["error"]

    def _leave_late(self, hub_id: str, material: dict) -> None:
        """Stop the engine of a join that ended after its connect was given up."""
        with self._lock:
            record = self._records.get(hub_id)
            is_taken = record is not None and (
                record["job"] == OVERLAY_JOB_CONNECTING
                or record["state"] != OVERLAY_STATE_OFF
            )
        if is_taken or self._is_shared(hub_id, material):
            return
        self._log(f"overlay: {overlay_network(material)}: join ended late; leaving")
        self._stop_engine(material)

    def _apply_routes(self, hub_id: str, material: dict) -> None:
        """Have the engine of a network that is on take the routes switch.

        The switch reads as off while this machine's networks are not read.
        A failure is logged once, until the switch applies again.
        """
        with self._lock:
            networks = list(self._networks)
        if not networks:
            self.look_here()
            with self._lock:
                networks = list(self._networks)
        is_accepted = self._is_routes_accepted()
        choice = None
        try:
            choice = self._drivers[material["provider"]].apply_routes(
                material,
                hostname=self._hostname,
                is_accepted=is_accepted and bool(networks),
                networks=networks,
            )
            error = ""
        except (OverlayControlError, PlatformUnsupportedError) as failure:
            error = str(getattr(failure, "code", "") or failure)
        with self._lock:
            is_new = self._routes_errors.get(hub_id, "") != error
            self._routes_errors[hub_id] = error
            last = self._routes_choices.get(hub_id)
            if not is_accepted or not networks:
                self._routes_choices.pop(hub_id, None)
            elif isinstance(choice, dict):
                self._routes_choices[hub_id] = choice
            is_moved = self._routes_choices.get(hub_id) != last
        if is_new and error:
            self._log(f"overlay: {overlay_network(material)}: routes: {error}")
        if is_moved and isinstance(choice, dict):
            self._log(
                f"overlay: {overlay_network(material)}: routes: {_routes_words(choice)}"
            )
        if is_moved:
            self._on_change()

    def _ask_overlay_key(self, hub_id: str, provider: str) -> str:
        """A key the hub makes for this client to join its network.

        Raises:
            OverlayControlError: The hub's refusal, or ``overlay_key_failed``
                when nobody asks.
        """
        if self._ask_key is None:
            raise OverlayControlError("overlay_key_failed", {"provider": provider})
        self._log(f"overlay: asking {hub_id} for a key")
        return self._ask_key(hub_id, provider)

    def _note_waiting(self, hub_id: str, count: int) -> None:
        """Mark a connect as waiting for its console to assign a network."""
        with self._lock:
            record = self._records.get(hub_id)
            is_current = record is not None and record["count"] == count
            if is_current:
                record["is_waiting"] = True
        if is_current:
            self._on_change()

    def _log_end(self, stage: str, network: str, started: float, outcome: str) -> None:
        """One line for a stage's end, with its duration."""
        elapsed = self._clock() - started
        self._log(
            f"overlay: {network}: stage {stage} ended after {elapsed:.1f}s: {outcome}"
        )

    def _fail(self, hub_id: str, material: dict, count: int, code: str) -> None:
        """A connect that ran out of time: its engine stopped, the network off."""
        self._log(f"overlay: {overlay_network(material)}: {code}")
        if not self._is_shared(hub_id, material):
            self._stop_engine(material)
        self._settle_off(hub_id, count, {"code": code, "params": {}})

    def _lost(self, hub_id: str, material: dict, count: int, error: dict) -> None:
        """A network that was on and is not: off with why."""
        self._log(f"overlay: {overlay_network(material)} is gone: {error['code']}")
        self._settle_off(hub_id, count, error)

    def _withdraw(self) -> None:
        """Leave every network that is on and that its hub no longer names."""
        with self._lock:
            gone = [
                (hub_id, record["material"], record["count"])
                for hub_id, record in self._records.items()
                if record["state"] == OVERLAY_STATE_ON
                and not record["job"]
                and hub_id in self._materials
                and overlay_key(record["material"])
                not in [overlay_key(item) for item in self._materials[hub_id]]
            ]
        for hub_id, material, count in gone:
            self._log(f"overlay: the hub no longer names {overlay_network(material)}")
            if not self._is_shared(hub_id, material):
                self._stop_engine(material)
            self._settle_off(
                hub_id,
                count,
                {
                    "code": "overlay_withdrawn",
                    "params": {"network": overlay_network(material)},
                },
            )

    def _run_stop(self, hub_id: str, material: dict, count: int) -> None:
        """Stop the engine of a cancelled or disconnected network, then go off."""
        failure = None
        if not self._is_shared(hub_id, material):
            failure = self._stop_engine(material)
        self._settle_off(hub_id, count, failure)

    def _settle_off(self, hub_id: str, count: int, error: "dict | None") -> None:
        """Put one hub's network off, unless a later step overtook this one."""
        with self._lock:
            record = self._records.get(hub_id)
            if record is None or record["count"] != count:
                return
            self._routes_choices.pop(hub_id, None)
            record.update(
                state=OVERLAY_STATE_OFF,
                stage="",
                is_waiting=False,
                address="",
                peers=[],
                error=dict(error) if error else None,
                job="",
                material=None,
                cancel=None,
            )
        self._on_route(hub_id, "", "")
        self._keep(hub_id, False)
        self._on_change()

    def _stop_engine(self, material: dict) -> "dict | None":
        """Stop one network's engine; its refusal, None when it stopped."""
        try:
            self._drivers[material["provider"]].leave(material)
        except (OverlayControlError, PlatformUnsupportedError) as error:
            self._log(f"overlay: could not leave {overlay_network(material)}: {error}")
            return _refusal(error)
        return None

    def _is_shared(self, hub_id: str, material: "dict | None") -> bool:
        """Whether another hub's network in use runs on the same engine network."""
        if material is None:
            return False
        key = overlay_key(material)
        with self._lock:
            return any(
                other_id != hub_id
                and record["material"] is not None
                and overlay_key(record["material"]) == key
                for other_id, record in self._records.items()
            )

    def _is_running_here(self, hub_id: str, provider: str) -> bool:
        """Whether an engine the client did not start holds a hub's network here; the lock is held."""
        return (
            provider in self._held_here.get(hub_id, set())
            and provider not in self._own_here.get(hub_id, set())
            and not self._is_claimed(provider)
        )

    def _range_overlap(self, hub_id: str, material: dict) -> "dict | None":
        """The first of this machine's networks a network's range overlaps; the lock is held.

        A network the client's own engine holds here, or one a hub's line
        runs or was last left on with, is no overlap: that is this network
        itself.

        Returns:
            ``{"range", "network", "name"}``; None with no overlap, and for
            a network that names no ``hub_network``.
        """
        hub_network = str(material.get("hub_network", "") or "")
        provider = material["provider"]
        if (
            not hub_network
            or provider in self._own_here.get(hub_id, set())
            or self._is_claimed(provider)
        ):
            return None
        for item in self._interfaces:
            for network in overlapped_networks(hub_network, [item["network"]]):
                return {
                    "range": hub_network,
                    "network": network,
                    "name": item.get("name", ""),
                }
        return None

    def _is_claimed(self, provider: str) -> bool:
        """Whether a hub's line runs the engine or was last left on with it; the lock is held."""
        for record in self._records.values():
            material = record["material"]
            if material is not None and material["provider"] == provider:
                return True
        for other_id, choice in self._choices.items():
            chosen = self._chosen(other_id)
            if choice.get("is_on") and chosen and chosen["provider"] == provider:
                return True
        return False

    def _is_own_engine_on(self, material: dict) -> bool:
        """Whether the client's own engine runs the network an object names."""
        status = self._own_engine_status(material)
        return bool(status and status["is_on"])

    def _own_engine_status(self, material: dict) -> "dict | None":
        """The client's own engine's status for a network; None when it gives none."""
        driver = self._drivers.get(material["provider"])
        if driver is None:
            return None
        try:
            return driver.status(material)
        except (OverlayControlError, PlatformUnsupportedError):
            return None

    def _chosen(self, hub_id: str) -> "dict | None":
        """The network the person chose for a hub, its first until they do; the lock is held."""
        materials = self._materials.get(hub_id) or []
        if not materials:
            return None
        pick = (self._choices.get(hub_id) or {}).get("pick", "")
        by_provider = {item["provider"]: item for item in materials}
        return by_provider.get(pick, materials[0])

    def _keep(self, hub_id: str, is_on: bool, pick: "str | None" = None) -> None:
        """Write where one hub's network stands onto its binding, until ``stop_keeping``.

        Args:
            hub_id: The hub, by its id.
            is_on: Whether its network is on.
            pick: The engine chosen; None keeps the one chosen now.
        """
        with self._keep_lock:
            with self._lock:
                choice = self._choices.setdefault(hub_id, {"pick": pick or ""})
                choice["is_on"] = is_on
                if pick is not None:
                    choice["pick"] = pick
                pick = choice["pick"]
            if not self._is_keeping:
                return
            try:
                self._keep_choice(hub_id, is_on, pick)
            except OSError as error:
                self._log(f"overlay: could not record the network's state: {error}")


def _off_record() -> dict:
    """One hub's network record before anything was pressed."""
    return {
        "state": OVERLAY_STATE_OFF,
        "stage": "",
        "is_waiting": False,
        "address": "",
        "peers": [],
        "error": None,
        "job": "",
        "material": None,
        "count": 0,
        "cancel": None,
    }


def _refusal(error) -> dict:
    """An engine's refusal as ``{code, params}``."""
    return {"code": error.code, "params": dict(getattr(error, "params", {}) or {})}


def _engine_stopped() -> dict:
    """The failure of an engine that stopped by itself."""
    return {"code": "overlay_engine_stopped", "params": {}}


def _start_daemon_thread(target) -> None:
    threading.Thread(target=target, daemon=True).start()
