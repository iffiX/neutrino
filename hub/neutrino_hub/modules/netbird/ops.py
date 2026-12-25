"""Reading and driving the box's NetBird enrollment.

There is nothing to render here: NetBird keeps its own state under
``/etc/netbird``, and the subnet routes live on the management plane, not on
this box. What the gateway owns is joining and leaving, and telling the truth
about what the daemon is doing.

On macOS and Windows every ``netbird`` command names the hub's own daemon
with ``--daemon-addr``, and NetBird 0.78.1 is expected to keep
``config.json``, ``active_profile.json``, the profile ``<name>.json`` and
``state.json`` in ``<state>/netbird/``, to be verified on the VM.
"""

import ipaddress
import json
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from neutrino_hub import edition
from neutrino_hub.modules.netbird.constants import (
    NETBIRD_ACTIVE_PROFILE_NAME,
    NETBIRD_ACTIVE_PROFILE_PATH,
    NETBIRD_BINARY_PATH,
    NETBIRD_BLOCK_INBOUND_KEY,
    NETBIRD_BLOCK_INBOUND_OFF_FLAG,
    NETBIRD_DAEMON_ADDRESS_FLAG,
    NETBIRD_DISABLE_DNS_FLAG,
    NETBIRD_DISABLE_DNS_KEY,
    NETBIRD_HUB_CONFIG_NAME,
    NETBIRD_HUB_STATE_DIR,
    NETBIRD_UP_TIMEOUT_S,
    NETBIRD_IFACE_BLACKLIST_FLAG,
    NETBIRD_IFACE_BLACKLIST_KEY,
    NETBIRD_LEGACY_CONFIG_PATH,
    NETBIRD_DEREGISTER_TIMEOUT_S,
    NETBIRD_OWN_DEVICE_PREFIXES,
    NETBIRD_RESTART_SETTLE_S,
    NETBIRD_ROUTE_RANGE_KEYS,
    NETBIRD_ROUTE_SELECTED,
    NETBIRD_ROUTES_TIMEOUT_S,
    NETBIRD_STATE_DIR,
    NETBIRD_STATE_FILE_NAME,
    NETBIRD_STATUSES_WITHOUT_LOGIN,
    NETBIRD_SUPERVISED_NAME,
    NETBIRD_UNIT,
)
from neutrino_hub.modules.easytier.constants import EASYTIER_DEVICE_NAME
from neutrino_hub.platforms.detect import (
    hub_os,
    hub_platform,
    is_linux,
    process_controller,
)
from neutrino_hub.utils.subprocess_run import run

# Long enough for the first handshake with the management plane; `netbird up`
# returns once the engine is started or the key is rejected.
JOIN_TIMEOUT_S = 90


def netbird_command(*words: str) -> list:
    """One ``netbird`` command, naming the hub's own daemon where it has one.

    Args:
        *words: What follows the program.

    Returns:
        The argument vector; outside Linux it ends with ``--daemon-addr``
        and the address the platform gives.

    Raises:
        RuntimeError: The system is none of the three.
    """
    command = [str(NETBIRD_BINARY_PATH), *words]
    address = hub_platform().netbird_daemon_address()
    if address:
        command += [NETBIRD_DAEMON_ADDRESS_FLAG, address]
    return command


def own_device_prefixes() -> list:
    """The devices the box makes itself, which NetBird must never listen on.

    Returns:
        Name prefixes: the container bridges and their pairs, other
        virtualisation bridges, EasyTier's device, and the proxy's TUN on
        this system where the proxy is present and has one.

    Raises:
        RuntimeError: The system is none of the three.
    """
    tuns = [names.get(hub_os(), "") for names in edition.hooks("hidden_devices")]
    return [*NETBIRD_OWN_DEVICE_PREFIXES, EASYTIER_DEVICE_NAME, *filter(None, tuns)]


def iface_blacklist_flag() -> str:
    """The ``netbird up`` flag naming the devices of :func:`own_device_prefixes`.

    Returns:
        ``--extra-iface-blacklist=`` and the prefixes, comma-separated.

    Raises:
        RuntimeError: The system is none of the three.
    """
    return f"{NETBIRD_IFACE_BLACKLIST_FLAG}={','.join(own_device_prefixes())}"


def session_flags() -> list:
    """The session flags every ``netbird up`` states.

    Returns:
        DNS management off, the daemon's own inbound block off, and the
        devices it must not listen on.

    Raises:
        RuntimeError: The system is none of the three.
    """
    return [
        NETBIRD_DISABLE_DNS_FLAG,
        NETBIRD_BLOCK_INBOUND_OFF_FLAG,
        iface_blacklist_flag(),
    ]


def state_layout() -> tuple:
    """Where the daemon keeps its state on this system.

    Returns:
        The state directory, the file naming the active profile, and the
        single-file profile read when no active profile is named.

    Raises:
        RuntimeError: The system is none of the three.
    """
    if is_linux():
        return (
            NETBIRD_STATE_DIR,
            NETBIRD_ACTIVE_PROFILE_PATH,
            NETBIRD_LEGACY_CONFIG_PATH,
        )
    return (
        NETBIRD_HUB_STATE_DIR,
        NETBIRD_HUB_STATE_DIR / NETBIRD_ACTIVE_PROFILE_NAME,
        NETBIRD_HUB_STATE_DIR / NETBIRD_HUB_CONFIG_NAME,
    )


@dataclass
class NetbirdPeer:
    """One other machine on the overlay, as this box sees it.

    Attributes:
        fqdn: The peer's overlay name.
        netbird_ip: Its overlay address.
        is_connected: Whether a tunnel to it is up right now.
        connection_type: ``P2P`` when direct, ``Relayed`` when through a
            relay — worth showing, because relayed is what a hostile network
            path looks like.
        latency_ms: Round trip to the peer, when known.
        rx_bytes: Received from the peer over the tunnel, when known.
        tx_bytes: Sent to it, when known.
        last_handshake_s: Seconds since the tunnel last shook hands, which is
            how long ago the peer was certainly there.
    """

    fqdn: str
    netbird_ip: str
    is_connected: bool
    connection_type: str
    latency_ms: int | None
    rx_bytes: int | None = None
    tx_bytes: int | None = None
    last_handshake_s: int | None = None


@dataclass
class NetbirdState:
    """What the daemon reports, reshaped for the page.

    Attributes:
        is_installed: Whether the binary exists at all.
        version: The daemon's version.
        daemon_status: NetBird's own word — ``NeedsLogin``, ``Connected``…
        is_enrolled: Whether the box has joined a network. False is what the
            page's join box keys off.
        is_management_connected: Whether the management plane is reachable —
            false with an enrollment is the "open the local-proxy switch"
            situation, and the page says so.
        management_url: Which management plane it enrolled with.
        netbird_ip: This box's overlay address.
        fqdn: This box's overlay name.
        peers: The other machines, connected ones first.
        server_urls: The management plane, the signal server and every
            relay the daemon talks to.
        peer_endpoints: Where the daemon reaches each peer now, as it writes
            them: the peer's side of the ICE pair as ``host:port`` and the
            relay a relayed peer goes through as a URL.
    """

    is_installed: bool
    version: str = ""
    daemon_status: str = ""
    is_enrolled: bool = False
    is_management_connected: bool = False
    management_url: str = ""
    netbird_ip: str = ""
    fqdn: str = ""
    peers: list[NetbirdPeer] = field(default_factory=list)
    server_urls: list = field(default_factory=list)
    peer_endpoints: list = field(default_factory=list)


class NetbirdStatusReader:
    """Reads what the daemon is doing right now."""

    def survey(self) -> NetbirdState:
        """Read the daemon's status.

        Returns:
            The reshaped state; ``is_installed`` False when the binary or the
            daemon is not there to ask.
        """
        result = run(netbird_command("status", "--json"), is_checked=False)
        if not result.is_success:
            return NetbirdState(is_installed=False)
        try:
            status = json.loads(result.stdout)
        except json.JSONDecodeError:
            return NetbirdState(is_installed=False)

        management = status.get("management") or {}
        peers = []
        peer_endpoints = []
        for entry in (status.get("peers") or {}).get("details") or []:
            peer_endpoints += _peer_endpoints(entry)
            latency = entry.get("latency")
            peers.append(
                NetbirdPeer(
                    fqdn=entry.get("fqdn", ""),
                    netbird_ip=entry.get("netbirdIp", ""),
                    is_connected=entry.get("status", "") == "Connected",
                    connection_type=entry.get("connectionType", ""),
                    # The daemon reports nanoseconds; the page wants a number
                    # a person can compare with a ping.
                    latency_ms=(
                        int(latency / 1_000_000)
                        if isinstance(latency, (int, float)) and latency > 0
                        else None
                    ),
                    rx_bytes=_counter(entry.get("transferReceived")),
                    tx_bytes=_counter(entry.get("transferSent")),
                    last_handshake_s=_age_s(entry.get("lastWireguardHandshake")),
                )
            )
        peers.sort(key=lambda peer: (not peer.is_connected, peer.fqdn))
        relays = (status.get("relays") or {}).get("details") or []
        server_urls = [
            str(url)
            for url in [
                management.get("url"),
                (status.get("signal") or {}).get("url"),
                *[relay.get("uri") for relay in relays if isinstance(relay, dict)],
            ]
            if url
        ]

        return NetbirdState(
            is_installed=True,
            version=status.get("daemonVersion", ""),
            daemon_status=status.get("daemonStatus", ""),
            is_enrolled=status.get("daemonStatus", "")
            not in NETBIRD_STATUSES_WITHOUT_LOGIN,
            is_management_connected=bool(management.get("connected")),
            management_url=management.get("url", ""),
            netbird_ip=status.get("netbirdIp", ""),
            fqdn=status.get("fqdn", ""),
            peers=peers,
            server_urls=server_urls,
            peer_endpoints=list(dict.fromkeys(peer_endpoints)),
        )


def _peer_endpoints(entry: dict) -> list:
    """Where the daemon reaches one peer now.

    Args:
        entry: One of ``peers.details`` in ``netbird status --json``.

    Returns:
        The remote ICE endpoint, from ``iceCandidateEndpoint.remote`` or
        ``remoteIceCandidateEndpoint``, and ``relayAddress``; each left out
        when empty or ``-``.
    """
    pair = entry.get("iceCandidateEndpoint")
    remote = pair.get("remote") if isinstance(pair, dict) else None
    found = [
        remote or entry.get("remoteIceCandidateEndpoint"),
        entry.get("relayAddress"),
    ]
    return [str(text) for text in found if text and str(text).strip() != "-"]


def _counter(value) -> "int | None":
    """One traffic counter the daemon reported.

    Args:
        value: What the peer entry carried.

    Returns:
        The count, None when the daemon reported none.
    """
    return int(value) if isinstance(value, (int, float)) else None


def _age_s(value) -> "int | None":
    """How long ago a timestamp the daemon reported was.

    Args:
        value: An RFC 3339 timestamp, as the daemon writes them.

    Returns:
        Whole seconds since then, None when there is no timestamp or it never
        happened.

    """
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.year <= 1971:
        return None
    seconds = (datetime.now(timezone.utc) - moment).total_seconds()
    return int(seconds) if seconds >= 0 else 0


class NetbirdSessionApplier:
    """Keeps the daemon's stored session settings the hub's.

    Its DNS management off, since a daemon still managing DNS holds the box's
    resolver behind a forwarder whose upstream it read once, and a served
    network changing address leaves the box resolving nothing. Its own
    inbound block off, since the hub's port chain closes a NetBird chip.
    And its interface blacklist holding every device the box made, which the
    daemon only ever adds to.
    """

    def is_inbound_open(self) -> bool:
        """Whether the daemon's own inbound block is off.

        Returns:
            True when the stored profile says it is off or says nothing;
            False when it says the block is on.
        """
        for path in self._state_paths():
            try:
                stored = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            if NETBIRD_BLOCK_INBOUND_KEY in stored:
                return not bool(stored[NETBIRD_BLOCK_INBOUND_KEY])
        return True

    def is_dns_off(self) -> bool:
        """Whether the daemon was told to leave the box's resolver alone.

        Returns:
            True when the stored profile says so; False when it says
            otherwise or nothing on this box says either way.
        """
        for path in self._state_paths():
            try:
                stored = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            if NETBIRD_DISABLE_DNS_KEY in stored:
                return bool(stored[NETBIRD_DISABLE_DNS_KEY])
        return False

    def is_blacklist_stored(self) -> bool:
        """Whether the daemon was told every device it must not listen on.

        Returns:
            True when the stored profile's interface list holds every name of
            :func:`own_device_prefixes`; False when one is missing or nothing
            on this box says.

        Raises:
            RuntimeError: The system is none of the three.
        """
        for path in self._state_paths():
            try:
                stored = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            if NETBIRD_IFACE_BLACKLIST_KEY in stored:
                names = set(stored[NETBIRD_IFACE_BLACKLIST_KEY] or [])
                return set(own_device_prefixes()) <= names
        return False

    def converge(self) -> str:
        """Make the daemon's stored settings agree, and only then.

        ``netbird up`` is a no-op while the client is already connected,
        measured on a running client, so the session is taken down first the
        way an enrollment does.

        Returns:
            A note for the apply summary, empty when nothing had to change.
            Setting them re-establishes the session, so settings that already
            agree are left alone: a network apply must not cost the overlay a
            reconnection every time somebody saves an unrelated interface.

        Raises:
            subprocess.CalledProcessError: If the daemon refuses to come back up.
        """
        is_dns_off = self.is_dns_off()
        is_inbound_open = self.is_inbound_open()
        if is_dns_off and is_inbound_open and self.is_blacklist_stored():
            return ""
        status = NetbirdStatusReader().survey()
        if not status.is_installed or not status.is_enrolled:
            return ""
        run(netbird_command("down"), is_checked=False, timeout_s=30)
        run(
            netbird_command("up", *session_flags()),
            timeout_s=NETBIRD_UP_TIMEOUT_S,
        )
        if not is_dns_off:
            return "overlay DNS management turned off"
        if not is_inbound_open:
            return "overlay's own inbound block turned off"
        return "overlay listens on no device the box made"

    def _state_paths(self) -> list:
        return profile_paths() + [state_layout()[2]]


def profile_paths() -> list:
    """The file the daemon's active profile lives in, when one is named.

    Returns:
        The profile's path under the state directory, as a one-item list, or
        an empty list when no active profile is named.

    Raises:
        RuntimeError: The system is none of the three.
    """
    state_dir, active_path, _ = state_layout()
    try:
        active = json.loads(active_path.read_text())
        name = str(active.get("name", "") or "")
    except (OSError, ValueError):
        return []
    if name and Path(name).name == name:
        return [state_dir / f"{name}.json"]
    return []


class NetbirdEnroller:
    """Joins the box to a NetBird network."""

    def join(self, *, setup_key: str, management_url: str = "") -> None:
        """Enroll with a setup key.

        The key is used and forgotten: it enrolls once, NetBird keeps the
        machine identity under ``/var/lib/netbird``, and nothing of the key
        belongs in ``config/`` or anywhere else.

        A setup key registers a peer, and the daemon registers a new one
        only from a profile that holds no identity: a profile whose login
        the plane refuses, or whose SSO session ran out, is deregistered
        first, which deletes it locally whatever the plane answers. A peer
        the plane still takes keeps its identity and the routes the console
        holds for it, and the key re-registers that same peer.

        Args:
            setup_key: The key from the management console.
            management_url: A self-hosted management plane; empty uses
                NetBird's own.

        Raises:
            subprocess.CalledProcessError: If the daemon or the management
                plane refuses.
        """
        state = NetbirdStatusReader().survey()
        # Down first so a re-enrollment with a new key or plane succeeds;
        # harmless when not enrolled.
        run(netbird_command("down"), is_checked=False, timeout_s=30)
        is_reset = False
        if state.is_installed and state.daemon_status in NETBIRD_STATUSES_WITHOUT_LOGIN:
            self._reset_identity()
            is_reset = True
        words = ["up", "--setup-key", setup_key, *session_flags()]
        if management_url:
            words += ["--management-url", management_url]
        command = netbird_command(*words)
        try:
            run(command, timeout_s=JOIN_TIMEOUT_S)
        except subprocess.CalledProcessError:
            # An identity the daemon held as idle and the plane then refused:
            # the refusal has just told what a survey could not, so the
            # profile is reset now and the key used once more.
            after = NetbirdStatusReader().survey()
            if is_reset or after.daemon_status not in NETBIRD_STATUSES_WITHOUT_LOGIN:
                raise
            self._reset_identity()
            run(command, timeout_s=JOIN_TIMEOUT_S)

    def leave(self) -> None:
        """Take the box off its NetBird network.

        The plane is asked to delete the peer, and the profile goes with it;
        the daemon keeps running with no network until the next join.

        Raises:
            subprocess.CalledProcessError: If the daemon does not come back.
        """
        run(netbird_command("down"), is_checked=False, timeout_s=30)
        self._reset_identity()

    def _reset_identity(self) -> None:
        """Take the daemon back to a profile with no peer in it.

        The plane is asked to delete the peer while it answers; the profile
        is deleted from disk either way, and the daemon restarted, which is
        the one way it writes a fresh profile with a new key.

        Raises:
            subprocess.CalledProcessError: If the daemon does not come back.
        """
        run(
            netbird_command("deregister"),
            is_checked=False,
            timeout_s=NETBIRD_DEREGISTER_TIMEOUT_S,
        )
        state_dir, active_path, _ = state_layout()
        for path in profile_paths() + [
            active_path,
            state_dir / NETBIRD_STATE_FILE_NAME,
        ]:
            path.unlink(missing_ok=True)
        if is_linux():
            run(["systemctl", "restart", NETBIRD_UNIT])
        else:
            process_controller().restart(NETBIRD_SUPERVISED_NAME)
        deadline = time.monotonic() + NETBIRD_RESTART_SETTLE_S
        while time.monotonic() < deadline:
            if NetbirdStatusReader().survey().is_installed:
                return
            time.sleep(0.5)


@dataclass(frozen=True)
class NetbirdRoute:
    """One network route the plane hands this box.

    Attributes:
        route_id: Its identifier, which ``select`` names.
        network: Its destination in CIDR form; empty for a route named by
            domains.
        is_selected: Whether this box uses it now.
    """

    route_id: str
    network: str
    is_selected: bool


class NetbirdRouteSelector:
    """Reads the network routes the plane hands this box, and chooses which
    of them this box uses."""

    def routes(self) -> "list | None":
        """Every route the plane hands this box, used or not.

        Returns:
            The routes in the listed order; None when the daemon does not
            answer.
        """
        result = run(
            netbird_command("networks", "list"),
            is_checked=False,
            timeout_s=NETBIRD_ROUTES_TIMEOUT_S,
        )
        if not result.is_success:
            return None
        return parse_routes(result.stdout)

    def select(self, routes: list, wanted: list) -> bool:
        """Use exactly the wanted routes, and no other.

        Args:
            routes: What :meth:`routes` read.
            wanted: The identifiers to use; empty uses none.

        Returns:
            True when the selection matches; nothing runs while it already
            did.
        """
        if all((route.route_id in wanted) == route.is_selected for route in routes):
            return True
        words = ["select", *wanted] if wanted else ["deselect", "all"]
        return run(
            netbird_command("networks", *words),
            is_checked=False,
            timeout_s=NETBIRD_ROUTES_TIMEOUT_S,
        ).is_success


def parse_routes(listing: str) -> list:
    """The routes ``netbird networks list`` printed.

    Args:
        listing: One block per route: its ``ID:`` line first, its
            destination on a ``Network:`` or ``Range:`` line, or a
            ``Domains:`` line, and its ``Status:`` line.

    Returns:
        One :class:`NetbirdRoute` per block, in the listed order.
    """
    found = []
    for line in listing.splitlines():
        text = line.strip().lstrip("-").strip()
        key, _, value = text.partition(":")
        value = value.strip()
        if key == "ID":
            found.append({"route_id": value, "network": "", "is_selected": False})
        elif not found:
            continue
        elif key in NETBIRD_ROUTE_RANGE_KEYS:
            try:
                found[-1]["network"] = str(ipaddress.ip_network(value, strict=False))
            except ValueError:
                continue
        elif key == "Status":
            found[-1]["is_selected"] = value == NETBIRD_ROUTE_SELECTED
    return [NetbirdRoute(**entry) for entry in found]
