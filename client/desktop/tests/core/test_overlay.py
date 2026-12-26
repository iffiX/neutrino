"""This machine's place on each hub's virtual network.

The drivers run on a scripted platform. Pinned here: EasyTier is asked of the
client daemon, here the real daemon behind a fake socket and held by the
client, with the secret and the console's address in the request's body and
never on a CLI's argument vector; the core's tables are read through the
daemon too, which runs the CLI, and the driver runs none; a manual network's
status asks the one portal by the network's name, and a console's is the
instance the daemon's own networks do not name.

The memberships run on recording drivers, beside a second engine shaped as
NetBird's in every tree. Pinned here: the three states
``off``, ``connecting`` and ``on`` and nothing else; a connect is one attempt
in two stages, ``login`` until the engine has an address, within its
limit, and ``hub`` until the hub's channel is up through the hub's own
address there, with no limit, each stage stamped with the second it began;
it ends ``on``, or ``off`` with the engine's code or ``overlay_no_address``,
its engine stopped, with no retry, or ``off`` with the engine's code when
the engine stops during the ``hub`` stage; a console that assigns no network keeps the connect waiting
with no limit; the ``hub`` stage probes one address, the hub's own first,
and never another; each stage's start and end is a log line; Cancel stops a
connect in either stage and Disconnect a network that is on; a press that
does not fit the state is dropped; the picker changes the engine only while
off and nothing changes it by itself; a network the hub stops naming goes
off with ``overlay_withdrawn``; an engine that stops by itself goes off with
its code, and a status it gives no answer to leaves the network on; the one
hub whose Use at start is on gets one connect at start; a network the
client's own engine still runs at start is ``on`` with no join, the hub
last left on first, and is turned off as any other, and one that gets its
address later is ``on`` at the next poll unless the person turned its line
off since the start; a
hub's network that one of this machine's own networks holds the hub's address
in is running here, unless the client's own engine runs it or was left on with
it, and a connect of it is refused ``overlay_running_here``, a /32 beside it
never counting; a hub's release stops
the engine only when no other hub is on it; a stop ends a connect still logging
in with the network as it stands; a write onto a binding finishes before
``stop_keeping`` returns, and none starts after it; a join names the routes
switch, and a network that is on takes it with this machine's networks at
the connect and at each poll, a failure logged once; a manual EasyTier
network's file names the IPv4 routes the other peers offer but one broader
than a /8 and one overlapping this machine's networks while the switch is on,
none while it is off, and is left as it is while the core lists no other
peer.
"""

import functools
import json
import subprocess
import threading
import time
import urllib.parse

import pytest

from neutrino_client.constants import (
    CLIENT_DAEMON_EASYTIER_TIMEOUT_S,
    CLIENT_EASYTIER_RPC_PORTAL,
    CLIENT_EASYTIER_STOP_TIMEOUT_S,
)
from neutrino_client.control.daemon_socket import ask_as_holder
from neutrino_client.core import overlay as overlay_module
from neutrino_client.core.client_daemon import ClientDaemon
from neutrino_client.core.easytier_status import EasytierStatusReader
from neutrino_client.core.overlay import (
    OVERLAY_STATES,
    OverlayEasytierDriver,
    OverlayMemberships,
    overlay_hub_host,
    overlay_key,
    overlay_network,
)
from neutrino_client.exceptions import OverlayControlError
from tests.conftest import FakeProcessWatches, discard

# How long a test leaves a write held before it looks at a stop still waiting.
WRITE_HELD_S = 0.2
# The client that holds the machine, as the daemon's socket reads it.
HOLDER = {"account": "lab", "pid": 4100, "uid": 1000}
KEY = "SETUP-KEY-1"  # scan: allow
NETBIRD = {
    "provider": "netbird",
    "setup_key": KEY,
    "management_url": "https://nb.example",
    "fqdn": "hub.nb.example",
}
EASYTIER = {
    "provider": "easytier",
    "mode": "manual",
    "network_name": "home",
    "network_secret": "s3cret",  # scan: allow
    "peer": "tcp://203.0.113.7:11010",
    "hub_address": "10.144.144.1",
}
CONSOLE_ADDRESS = "tcp://et-web.console.easytier.net:22020/etk_token1"  # scan: allow
CONSOLE = {
    "provider": "easytier",
    "mode": "console",
    "config_server": CONSOLE_ADDRESS,
    "is_secure_mode": True,
    "hub_address": "10.126.126.1",
}


class ScriptedPlatform:
    """Runs no CLI: every call is recorded and answered from a table.

    Attributes:
        runs: ``(binary, args)`` for every CLI run, in order.
        answers: ``{(binary, first arg or last arg): CompletedProcess}``.
    """

    os_name = "linux"

    def __init__(self, tmp_path):
        self._config_dir = str(tmp_path / "config")
        self.runs = []
        self.answers = {}
        self.networks = []

    def config_dir(self) -> str:
        return self._config_dir

    def client_daemon_address(self) -> str:
        return "/run/fake_daemon.sock"

    def local_networks(self) -> list:
        return list(self.networks)

    def answer(self, binary, verb, stdout="", returncode=0, stderr=""):
        self.answers[(binary, verb)] = subprocess.CompletedProcess(
            [binary], returncode, stdout=stdout, stderr=stderr
        )

    def run_cli(self, command, timeout_s):
        """Stands in for the daemon's run of ``easytier-cli``, as root."""
        binary, args = "easytier-cli", list(command[1:])
        self.runs.append((binary, args))
        answer = self.answers.get((binary, args[-1]))
        if answer is None:
            return subprocess.CompletedProcess([binary], 0, stdout="", stderr="")
        return answer


class RunningSupervisor:
    """A core that runs whenever the daemon has something to run."""

    def __init__(self):
        self.applies = 0
        self.is_running = False

    def apply(self):
        self.applies += 1
        self.is_running = True


class FakeSocket:
    """The daemon's socket: each request crosses as JSON to a real daemon.

    Attributes:
        requests: Every request as it crossed, decoded.
        error: Raised instead of answering, for a daemon that is down.
        refusal: Answered to every request but a status.
    """

    def __init__(self, tmp_path, platform):
        self.supervisor = RunningSupervisor()
        self.daemon = ClientDaemon(
            state_dir=str(tmp_path / "easytier_state"),
            core_path="/opt/easytier-core",
            supervisor=self.supervisor,
            log=discard,
            watch_process=FakeProcessWatches(),
            easytier_status=EasytierStatusReader(
                cli_path="/opt/easytier-cli",
                run=lambda command, timeout_s: platform.run_cli(command, timeout_s),
            ),
        )
        self.daemon.handle({"verb": "hold"}, peer=HOLDER)
        self.requests = []
        self.addresses = []
        self.timeouts = {}
        self.error = None
        self.refusal = None

    def __call__(self, address, request, *, timeout_s=None):
        self.addresses.append(address)
        self.timeouts[request["verb"]] = timeout_s
        if self.error is not None:
            raise self.error
        crossed = json.loads(json.dumps(request))
        self.requests.append(crossed)
        if self.refusal is not None and crossed["verb"] != "status":
            return dict(self.refusal)
        return json.loads(json.dumps(self.daemon.handle(crossed, peer=HOLDER)))


def drivers(tmp_path):
    """The EasyTier driver over one scripted platform."""
    platform = ScriptedPlatform(tmp_path)
    platform.socket = FakeSocket(tmp_path, platform)
    return (
        OverlayEasytierDriver(platform=platform, ask=platform.socket),
        platform,
    )


class RestartingSocket:
    """The daemon's socket over a daemon that can start again.

    A restart is a new daemon over the same state directory: it holds the
    networks the first one joined and knows no holder.

    Attributes:
        verbs: The verb of every request, in order.
    """

    def __init__(self, tmp_path, platform):
        self._tmp_path = tmp_path
        self._platform = platform
        self.verbs = []
        self.restart()

    def restart(self) -> None:
        platform = self._platform
        self.daemon = ClientDaemon(
            state_dir=str(self._tmp_path / "easytier_state"),
            core_path="/opt/easytier-core",
            supervisor=RunningSupervisor(),
            log=discard,
            watch_process=FakeProcessWatches(),
            easytier_status=EasytierStatusReader(
                cli_path="/opt/easytier-cli",
                run=lambda command, timeout_s: platform.run_cli(command, timeout_s),
            ),
        )
        self.daemon.restore()

    def __call__(self, address, request, *, timeout_s=0, pipe_api=None):
        crossed = json.loads(json.dumps(request))
        self.verbs.append(crossed["verb"])
        return json.loads(json.dumps(self.daemon.handle(crossed, peer=HOLDER)))


def test_a_network_stays_on_over_a_daemon_that_started_again(tmp_path):
    platform = ScriptedPlatform(tmp_path)
    platform.answer("easytier-cli", "peer", stdout=easytier_peers())
    socket = RestartingSocket(tmp_path, platform)
    socket.daemon.handle({"verb": "hold"}, peer=HOLDER)
    easytier = OverlayEasytierDriver(
        platform=platform,
        ask=functools.partial(ask_as_holder, ask=socket),
    )
    hubs = Hubs({"h1": [EASYTIER]})
    subject = OverlayMemberships(
        platform=None,
        bindings_of=hubs,
        hostname="box",
        log=discard,
        on_route=hubs.route,
        keep_choice=hubs.keep,
        drivers={"easytier": easytier},
        start_thread=run_inline,
        login_timeout_s=0.05,
        poll_s=0.01,
        local_interfaces=lambda: [],
    )
    subject.connect("h1")
    assert subject.hub_row("h1")["state"] == "on"

    socket.restart()
    del socket.verbs[:]
    subject.watch()

    row = subject.hub_row("h1")
    assert (row["state"], row["error"], row["address"]) == (
        "on",
        None,
        "10.144.144.5",
    )
    assert socket.verbs.count("hold") == 1
    assert socket.daemon.handle({"verb": "holder"}, peer=HOLDER)["is_holder"] is True


def test_a_network_the_daemon_kept_reads_on_when_the_client_starts_again(tmp_path):
    platform = ScriptedPlatform(tmp_path)
    platform.answer("easytier-cli", "peer", stdout=easytier_peers())
    socket = RestartingSocket(tmp_path, platform)
    socket.daemon.handle({"verb": "hold"}, peer=HOLDER)
    socket.daemon.handle(
        {
            "verb": "join",
            "network_name": "home",
            "network_secret": "s3cret",  # scan: allow
            "peer": "tcp://203.0.113.7:11010",
            "hostname": "box",
        },
        peer=HOLDER,
    )
    socket.restart()
    del socket.verbs[:]
    hubs = Hubs({"h1": [EASYTIER]})
    hubs.choices = {"h1": (True, "easytier")}
    subject = OverlayMemberships(
        platform=None,
        bindings_of=hubs,
        hostname="box",
        log=discard,
        on_route=hubs.route,
        keep_choice=hubs.keep,
        drivers={
            "easytier": OverlayEasytierDriver(
                platform=platform,
                ask=functools.partial(ask_as_holder, ask=socket),
            )
        },
        start_thread=run_inline,
        login_timeout_s=0.05,
        poll_s=0.01,
        local_interfaces=lambda: interfaces_of(["192.168.1.0/24"]),
    )

    subject.resume()

    row = subject.hub_row("h1")
    assert (row["state"], row["address"], row["error"]) == (
        "on",
        "10.144.144.5",
        None,
    )
    assert "join" not in socket.verbs
    assert hubs.kept[-1] == ("h1", True, "easytier")

    subject.disconnect("h1")

    assert subject.hub_row("h1")["state"] == "off"
    assert socket.verbs[-1] == "leave"
    assert socket.daemon.networks() == []


def test_the_hubs_address_is_its_own_then_a_url_inside_the_network():
    urls = ["https://192.168.10.1:8443", "https://100.88.92.30:8443"]
    assert (
        overlay_hub_host(dict(EASYTIER, hub_address="10.144.144.1/24"), urls)
        == "10.144.144.1"
    )
    easytier_urls = ["https://hub.lan:8443", "https://10.144.144.9:8443"]
    bare = dict(EASYTIER, hub_address="")
    assert overlay_hub_host(bare, easytier_urls, "10.144.144.0/24") == "10.144.144.9"
    assert overlay_hub_host(bare, easytier_urls, "10.200.0.0/24") == ""
    assert overlay_hub_host(bare, easytier_urls) == ""


# --- EasyTier ---


def easytier_peers():
    return json.dumps(
        [
            {"cost": "Local", "ipv4": "10.144.144.5/24", "hostname": "box"},
            {"cost": "p2p", "ipv4": "10.144.144.1", "hostname": "hub"},
        ]
    )


def joined(platform, *names):
    """The daemon holds these manual networks."""
    for name in names:
        platform.socket.daemon.handle(
            {
                "verb": "join",
                "network_name": name,
                "network_secret": "x",  # scan: allow
                "peer": "tcp://203.0.113.7:11010",
                "hostname": "box",
            },
            peer=HOLDER,
        )


def test_an_easytier_join_hands_the_daemon_the_secret_in_the_body(tmp_path):
    easytier, platform = drivers(tmp_path)

    easytier.join(EASYTIER, "Alice's box")

    joins = [r for r in platform.socket.requests if r["verb"] == "join"]
    assert joins == [
        {
            "verb": "join",
            "network_name": "home",
            "network_secret": "s3cret",  # scan: allow
            "peer": "tcp://203.0.113.7:11010",
            "hostname": "Alice-s-box",
            "routes": [],
        }
    ]
    assert platform.socket.addresses[0] == "/run/fake_daemon.sock"
    assert platform.socket.daemon.networks() == ["home"]
    assert all("s3cret" not in " ".join(args) for _b, args in platform.runs)


def test_the_easytier_status_asks_the_one_portal_by_network_name(tmp_path):
    easytier, platform = drivers(tmp_path)
    joined(platform, "home")
    platform.answer("easytier-cli", "peer", stdout=easytier_peers())

    status = easytier.status(EASYTIER)

    assert platform.runs == [
        (
            "easytier-cli",
            ["-p", CLIENT_EASYTIER_RPC_PORTAL, "-o", "json", "-n", "home", "peer"],
        )
    ]
    assert (status["is_on"], status["address"], status["is_hub_seen"]) == (
        True,
        "10.144.144.5",
        True,
    )


def test_a_network_the_daemon_does_not_hold_is_off_without_asking_the_core(
    tmp_path,
):
    easytier, platform = drivers(tmp_path)

    assert easytier.status(EASYTIER)["is_on"] is False
    assert platform.runs == []


def test_the_hub_is_seen_only_at_its_own_address(tmp_path):
    easytier, platform = drivers(tmp_path)
    joined(platform, "home")
    platform.answer("easytier-cli", "peer", stdout=easytier_peers())

    assert (
        easytier.status(dict(EASYTIER, hub_address="10.144.144.9"))["is_hub_seen"]
        is False
    )
    assert easytier.status(EASYTIER)["is_hub_seen"] is True


def test_the_easytier_status_names_its_other_peers_by_address(tmp_path):
    easytier, platform = drivers(tmp_path)
    joined(platform, "home")
    platform.answer(
        "easytier-cli",
        "peer",
        stdout=json.dumps(
            [
                {"cost": "Local", "ipv4": "10.144.144.5/24", "hostname": "box"},
                {"cost": "p2p", "ipv4": "10.144.144.9", "hostname": "lab"},
                {"cost": "relay(2)", "ipv4": "", "hostname": "phone"},
                {"cost": "p2p", "ipv4": "10.144.144.1/24", "hostname": "hub"},
            ]
        ),
    )

    assert easytier.status(EASYTIER)["peers"] == [
        "10.144.144.1",
        "10.144.144.9",
        "phone",
    ]


def test_an_instance_the_core_does_not_run_is_off(tmp_path):
    easytier, platform = drivers(tmp_path)
    joined(platform, "home")
    platform.answer(
        "easytier-cli",
        "peer",
        stderr="Error: Rust error: No instance matches the selector",
    )

    assert easytier.status(EASYTIER)["is_on"] is False

    platform.answer(
        "easytier-cli",
        "peer",
        returncode=1,
        stderr="Error: Rust error: No instance matches the selector",
    )

    assert easytier.status(EASYTIER)["is_on"] is False


def test_a_core_that_is_not_running_is_off_without_asking_it(tmp_path):
    easytier, platform = drivers(tmp_path)
    joined(platform, "home")
    platform.socket.supervisor.is_running = False

    assert easytier.status(EASYTIER)["is_on"] is False
    assert platform.runs == []


def test_a_peer_table_the_cli_does_not_give_is_unread_and_never_off(tmp_path):
    """A loaded machine's CLI that times out or fails says nothing of the
    network: a status that read it as off took the line off while the core
    kept the network."""
    easytier, platform = drivers(tmp_path)
    joined(platform, "home")
    platform.answer(
        "easytier-cli",
        "peer",
        returncode=1,
        stderr="Error: failed to get peer manager client",
    )
    assert easytier.status(EASYTIER) is None

    platform.answer("easytier-cli", "peer", stdout="not a table")
    assert easytier.status(EASYTIER) is None

    platform.run_cli = lambda command, timeout_s: None
    assert easytier.status(EASYTIER) is None


def test_a_daemon_that_does_not_answer_is_daemon_down_for_easytier(tmp_path):
    easytier, platform = drivers(tmp_path)
    platform.socket.error = ConnectionRefusedError(111, "Connection refused")

    with pytest.raises(OverlayControlError) as refused:
        easytier.status(EASYTIER)
    assert refused.value.code == "overlay_daemon_down"


def test_a_daemons_refusal_is_the_joins_code(tmp_path):
    easytier, platform = drivers(tmp_path)
    platform.socket.refusal = {"code": "overlay_peer_invalid", "params": {}}

    with pytest.raises(OverlayControlError) as refused:
        easytier.join(EASYTIER, "box")
    assert refused.value.code == "overlay_peer_invalid"


def test_an_easytier_leave_asks_the_daemon_to_drop_the_network(tmp_path):
    easytier, platform = drivers(tmp_path)
    joined(platform, "home")

    easytier.leave(EASYTIER)

    assert {"verb": "leave", "network_name": "home"} in platform.socket.requests
    assert platform.socket.daemon.networks() == []


# --- EasyTier consoles ---


def console_nodes():
    """Two instances: the manual ``home`` and the console's own."""
    return json.dumps(
        [
            {"instance_name": "home", "result": {"ipv4_addr": "10.144.144.5/24"}},
            {"instance_name": "office", "result": {"ipv4_addr": "10.126.126.4/24"}},
        ]
    )


def console_peers():
    return json.dumps(
        [
            {"cost": "Local", "ipv4": "10.126.126.4/24", "hostname": "box"},
            {"cost": "p2p", "ipv4": "10.126.126.1", "hostname": "hub"},
        ]
    )


def test_a_console_is_keyed_by_its_address_and_named_by_its_host():
    assert overlay_key(CONSOLE) == "easytier_console:" + CONSOLE_ADDRESS
    assert overlay_network(CONSOLE) == "et-web.console.easytier.net"
    assert overlay_key(EASYTIER) == "easytier:home"


def test_a_console_join_hands_the_daemon_the_address_in_the_body(tmp_path):
    easytier, platform = drivers(tmp_path)

    easytier.join(CONSOLE, "box")

    joins = [r for r in platform.socket.requests if r["verb"] == "join_console"]
    assert joins == [
        {
            "verb": "join_console",
            "config_server": CONSOLE_ADDRESS,
            "is_secure_mode": True,
        }
    ]
    assert all("etk_token1" not in " ".join(args) for _b, args in platform.runs)


def test_a_join_and_a_leave_wait_out_the_daemons_core_restart(tmp_path):
    easytier, platform = drivers(tmp_path)
    platform.answer("easytier-cli", "peer", stdout=easytier_peers())

    easytier.join(EASYTIER, "box")
    easytier.status(EASYTIER)
    easytier.leave(EASYTIER)
    easytier.join(CONSOLE, "box")
    easytier.leave(CONSOLE)

    timeouts = platform.socket.timeouts
    restart = 2 * CLIENT_EASYTIER_STOP_TIMEOUT_S
    for verb in ("join", "leave", "join_console", "leave_console"):
        assert timeouts[verb] == CLIENT_DAEMON_EASYTIER_TIMEOUT_S > restart
    assert timeouts["status"] is None


def test_a_console_is_on_at_the_instance_no_manual_network_names(tmp_path):
    easytier, platform = drivers(tmp_path)
    joined(platform, "home")
    easytier.join(CONSOLE, "box")
    platform.answer("easytier-cli", "node", stdout=console_nodes())
    platform.answer("easytier-cli", "peer", stdout=console_peers())

    status = easytier.status(CONSOLE)

    assert (status["is_on"], status["address"], status["is_hub_seen"]) == (
        True,
        "10.126.126.4",
        True,
    )
    assert (
        "easytier-cli",
        ["-p", CLIENT_EASYTIER_RPC_PORTAL, "-o", "json", "-n", "office", "peer"],
    ) in platform.runs


def test_a_console_whose_core_runs_no_instance_yet_has_no_address(tmp_path):
    easytier, platform = drivers(tmp_path)
    easytier.join(CONSOLE, "box")
    platform.answer(
        "easytier-cli", "node", returncode=1, stderr="no running instances found"
    )

    status = easytier.status(CONSOLE)

    assert (status["is_on"], status["is_waiting"], status["address"]) == (
        False,
        True,
        "",
    )


def test_another_console_held_by_the_daemon_is_another_network(tmp_path):
    other = "tcp://console.example:22020/etk_other"
    easytier, platform = drivers(tmp_path)
    platform.socket.daemon.handle(
        {"verb": "join_console", "config_server": other}, peer=HOLDER
    )

    assert easytier.status(CONSOLE)["is_other_network"] is True
    easytier.leave(CONSOLE)
    assert platform.socket.daemon.console() is not None


# --- the memberships ---


class SecondEngine:
    """A second engine beside EasyTier, shaped as NetBird's, in every tree."""

    provider = "netbird"

    @staticmethod
    def key(material):
        return "netbird:" + SecondEngine.network(material)

    @staticmethod
    def network(material):
        return urllib.parse.urlsplit(material.get("management_url", "")).hostname or ""

    @staticmethod
    def hub_network(network):
        return network or "100.64.0.0/10"

    @staticmethod
    def hub_name(material):
        return str(material.get("fqdn", "") or "")


@pytest.fixture(autouse=True)
def second_engine(monkeypatch):
    """The memberships see a second engine whether or not the tree has one."""
    monkeypatch.setattr(
        overlay_module, "overlay_engines", lambda: {"netbird": SecondEngine}
    )


class FakeDriver:
    """An engine that does as it is told and remembers what.

    Attributes:
        steps: ``(verb, provider)`` for every join and leave, in order,
            shared between the drivers of one test.
        is_on: Whether the engine runs the network.
        address: The address it reports while on; empty for none yet.
        join_refusal: The code a join fails with, empty for none.
        status_refusal: The code a status fails with, empty for none.
        is_unread: Whether a status gives no answer to read.
        on_join: Called inside a join, for a test to act mid-step.
        routes: Every ``(is_accepted, networks)`` a join or a routes call
            named, in order.
    """

    def __init__(self, provider, steps):
        self.provider = provider
        self.steps = steps
        self.is_on = False
        self.address = "10.0.0.5"
        self.join_refusal = ""
        self.status_refusal = ""
        self.is_unread = False
        self.on_join = None
        self.on_status = None
        self.is_waiting = False
        self.peers = []
        self.routes = []
        self.routes_refusal = ""
        self.choice = None

    def status(self, material):
        if self.on_status is not None:
            self.on_status()
        if self.status_refusal:
            raise OverlayControlError(self.status_refusal)
        if self.is_unread:
            return None
        return {
            "is_on": self.is_on,
            "is_waiting": self.is_waiting,
            "is_other_network": False,
            "address": self.address if self.is_on else "",
            "network": "",
            "is_hub_seen": self.is_on,
            "peers": list(self.peers) if self.is_on else [],
        }

    def join(self, material, hostname, *, is_routes_accepted=True):
        self.steps.append(("join", self.provider))
        self.routes.append((is_routes_accepted, None))
        if self.on_join is not None:
            self.on_join()
        if self.join_refusal:
            raise OverlayControlError(self.join_refusal)
        self.is_on = True

    def apply_routes(self, material, *, hostname, is_accepted, networks):
        self.routes.append((is_accepted, list(networks)))
        if self.routes_refusal:
            raise OverlayControlError(self.routes_refusal)
        return dict(self.choice) if is_accepted and self.choice else None

    def leave(self, material):
        self.steps.append(("leave", self.provider))
        self.is_on = False


class Clock:
    """A monotonic clock a test moves by hand, moved by every wait."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class Hubs:
    """What the resident hands the memberships, and what it is told.

    Attributes:
        rows: ``{hub_id: [objects]}`` in join order.
        choices: ``{hub_id: (is_on, pick)}``.
        auto_connect: The hub ids whose Connect at start is on.
        kept: Every ``(hub_id, is_on, pick)`` written onto a binding.
        routes: Every ``(hub_id, host, provider)`` a network turning on or
            off named.
        urls: ``{hub_id: [urls]}`` the bindings hold.
        on_keep: Called inside a write onto a binding, for a test to act mid-step.
    """

    def __init__(self, rows):
        self.rows = dict(rows)
        self.choices = {}
        self.auto_connect = set()
        self.kept = []
        self.routes = []
        self.urls = {}
        self.on_keep = None

    def __call__(self):
        answer = []
        for hub_id, overlays in self.rows.items():
            is_on, pick = self.choices.get(hub_id, (False, ""))
            answer.append(
                {
                    "hub_id": hub_id,
                    "overlays": list(overlays),
                    "urls": list(self.urls.get(hub_id, [])),
                    "is_on": is_on,
                    "pick": pick,
                    "is_auto_connect": hub_id in self.auto_connect,
                }
            )
        return answer

    def keep(self, hub_id, is_on, pick):
        if self.on_keep is not None:
            self.on_keep()
        self.kept.append((hub_id, is_on, pick))
        self.choices[hub_id] = (is_on, pick)

    def route(self, hub_id, host, provider):
        self.routes.append((hub_id, host, provider))


def run_inline(target) -> None:
    target()


def interfaces_of(networks) -> list:
    """This machine's networks as the platform reads them, each on ``lan0``."""
    return [{"network": network, "name": "lan0"} for network in networks]


def subject_for(
    rows,
    *,
    start_thread=run_inline,
    timeout_s=0.05,
    log=discard,
    clock=None,
    login_s=None,
    poll_s=0.01,
    networks=None,
    routes_accepted=None,
):
    steps = []
    engines = {
        "netbird": FakeDriver("netbird", steps),
        "easytier": FakeDriver("easytier", steps),
    }
    hubs = Hubs(rows)
    subject = OverlayMemberships(
        platform=None,
        bindings_of=hubs,
        hostname="box",
        log=log,
        on_route=hubs.route,
        keep_choice=hubs.keep,
        drivers=engines,
        start_thread=start_thread,
        clock=clock,
        login_timeout_s=timeout_s if login_s is None else login_s,
        poll_s=poll_s,
        local_interfaces=(
            (lambda: interfaces_of(networks)) if networks is not None else None
        ),
        is_routes_accepted=(
            (lambda: routes_accepted[0]) if routes_accepted is not None else None
        ),
    )
    return subject, engines, hubs, steps


def test_the_states_are_off_and_on_and_nothing_else():
    assert OVERLAY_STATES == ("off", "on")


def test_a_hub_starts_off_on_its_first_network_with_both_listed():
    subject, _engines, _hubs, steps = subject_for({"h1": [NETBIRD, EASYTIER]})
    subject.refresh_bindings()

    row = subject.hub_row("h1")

    assert row == {
        "network": "netbird",
        "networks": [
            {"provider": "netbird", "network": "nb.example", "is_running_here": False},
            {"provider": "easytier", "network": "home", "is_running_here": False},
        ],
        "state": "off",
        "stage": "",
        "is_waiting": False,
        "address": "",
        "error": None,
    }
    assert subject.job("h1") == ""
    assert steps == []


def test_a_connect_ends_on_with_the_address_and_names_the_hubs_address_once():
    subject, _engines, hubs, steps = subject_for({"h1": [NETBIRD, EASYTIER]})

    subject.connect("h1")

    row = subject.hub_row("h1")
    assert (row["state"], row["address"], row["error"]) == ("on", "10.0.0.5", None)
    assert subject.job("h1") == ""
    assert steps == [("join", "netbird")]
    assert hubs.routes == [("h1", "hub.nb.example", "netbird")]
    assert hubs.kept == [("h1", True, "netbird")]


def test_a_connect_shows_connecting_and_its_job_until_it_ends():
    held = []
    subject, _engines, _hubs, _steps = subject_for(
        {"h1": [NETBIRD]}, start_thread=held.append
    )

    subject.connect("h1")

    row = subject.hub_row("h1")
    assert (row["state"], row["stage"], subject.job("h1")) == (
        "off",
        "login",
        "connecting",
    )
    held[0]()
    assert subject.hub_row("h1")["state"] == "on"


def test_an_engine_that_will_not_start_is_off_with_its_code_and_no_retry():
    subject, engines, hubs, steps = subject_for({"h1": [NETBIRD, EASYTIER]})
    engines["netbird"].join_refusal = "overlay_join_failed"

    subject.connect("h1")
    subject.watch()

    row = subject.hub_row("h1")
    assert (row["state"], row["error"]) == (
        "off",
        {"code": "overlay_join_failed", "params": {}},
    )
    assert row["network"] == "netbird"
    assert steps == [("join", "netbird")]
    assert hubs.kept[-1] == ("h1", False, "")


def test_no_address_in_time_is_off_with_its_code_and_the_engine_stopped():
    subject, engines, hubs, steps = subject_for({"h1": [EASYTIER]})
    engines["easytier"].address = ""

    subject.connect("h1")

    assert subject.hub_row("h1")["error"] == {
        "code": "overlay_no_address",
        "params": {},
    }
    assert subject.hub_row("h1")["state"] == "off"
    assert steps == [("join", "easytier"), ("leave", "easytier")]
    assert hubs.routes == [("h1", "", "")]


def test_a_cancel_stops_the_connect_and_goes_off_without_an_error():
    started = threading.Event()
    release = threading.Event()
    subject, engines, hubs, steps = subject_for(
        {"h1": [NETBIRD]}, start_thread=_thread, timeout_s=5
    )

    def hold():
        started.set()
        release.wait(5)

    engines["netbird"].on_join = hold
    subject.connect("h1")
    assert started.wait(5)

    subject.cancel("h1")
    _wait_for(lambda: subject.job("h1") == "")
    release.set()
    time.sleep(0.1)

    row = subject.hub_row("h1")
    assert (row["state"], row["error"]) == ("off", None)
    assert subject.job("h1") == ""
    assert ("leave", "netbird") in steps
    assert hubs.kept[-1] == ("h1", False, "")


def test_a_disconnect_stops_the_engine_and_goes_off():
    subject, _engines, hubs, steps = subject_for({"h1": [NETBIRD]})
    subject.connect("h1")

    subject.disconnect("h1")

    assert subject.hub_row("h1")["state"] == "off"
    assert steps == [("join", "netbird"), ("leave", "netbird")]
    assert hubs.routes[-1] == ("h1", "", "")
    assert hubs.kept[-1] == ("h1", False, "netbird")


def test_a_disconnect_shows_its_job_while_the_engine_stops():
    held = []
    subject, _engines, _hubs, _steps = subject_for({"h1": [NETBIRD]})
    subject.connect("h1")
    subject._start_thread = held.append

    subject.disconnect("h1")

    assert (subject.hub_row("h1")["state"], subject.job("h1")) == (
        "on",
        "disconnecting",
    )
    held[0]()
    assert (subject.hub_row("h1")["state"], subject.job("h1")) == ("off", "")


def test_presses_that_do_not_fit_the_state_are_dropped():
    held = []
    subject, _engines, _hubs, steps = subject_for(
        {"h1": [NETBIRD], "h2": []}, start_thread=held.append
    )

    subject.cancel("h1")
    subject.disconnect("h1")
    subject.connect("h2")
    subject.connect("h1")
    subject.connect("h1")
    subject.disconnect("h1")

    assert len(held) == 1
    held[0]()
    subject.connect("h1")
    subject.cancel("h1")
    assert len(held) == 1
    assert steps == [("join", "netbird")]


def test_the_pick_moves_the_engine_only_while_off_and_is_kept():
    subject, _engines, hubs, steps = subject_for({"h1": [NETBIRD, EASYTIER]})

    subject.pick("h1", "easytier")
    assert subject.hub_row("h1")["network"] == "easytier"
    assert hubs.kept == [("h1", False, "easytier")]

    subject.connect("h1")
    subject.pick("h1", "netbird")
    assert subject.hub_row("h1")["network"] == "easytier"
    assert steps == [("join", "easytier")]
    subject.pick("h1", "wireguard")
    assert hubs.kept[-1] == ("h1", True, "easytier")


def test_a_failed_connect_never_moves_to_another_network():
    subject, engines, _hubs, steps = subject_for({"h1": [NETBIRD, EASYTIER]})
    engines["netbird"].join_refusal = "overlay_join_failed"

    subject.connect("h1")
    for _ in range(3):
        subject.watch()

    assert steps == [("join", "netbird")]
    assert subject.hub_row("h1")["network"] == "netbird"


def test_a_network_the_hub_withdraws_while_on_goes_off_with_its_code():
    subject, _engines, hubs, steps = subject_for({"h1": [NETBIRD, EASYTIER]})
    subject.connect("h1")

    hubs.rows["h1"] = [EASYTIER]
    subject.refresh()

    row = subject.hub_row("h1")
    assert (row["state"], row["error"]) == (
        "off",
        {"code": "overlay_withdrawn", "params": {"network": "nb.example"}},
    )
    assert row["network"] == "easytier"
    assert steps == [("join", "netbird"), ("leave", "netbird")]


def test_an_engine_that_stops_by_itself_goes_off_with_a_code():
    subject, engines, _hubs, _steps = subject_for({"h1": [NETBIRD]})
    subject.connect("h1")

    engines["netbird"].is_on = False
    subject.watch()
    assert subject.hub_row("h1")["error"]["code"] == "overlay_engine_stopped"

    subject.connect("h1")
    engines["netbird"].status_refusal = "overlay_daemon_down"
    subject.watch()
    assert subject.hub_row("h1")["state"] == "off"
    assert subject.hub_row("h1")["error"]["code"] == "overlay_daemon_down"


def test_a_status_the_engine_gives_no_answer_to_leaves_the_network_on():
    subject, engines, hubs, steps = subject_for({"h1": [EASYTIER]})
    subject.connect("h1")

    engines["easytier"].is_unread = True
    subject.watch()

    row = subject.hub_row("h1")
    assert (row["state"], row["error"], row["address"]) == ("on", None, "10.0.0.5")
    assert steps == [("join", "easytier")]
    assert hubs.kept[-1] == ("h1", True, "easytier")

    engines["easytier"].is_unread = False
    engines["easytier"].is_on = False
    subject.watch()

    assert subject.hub_row("h1")["error"]["code"] == "overlay_engine_stopped"


def test_a_peer_appearing_or_going_names_the_hubs_route_again():
    """A change of the engine's peers between two polls is a network change:
    the route is named again, which the hub's session takes as one."""
    subject, engines, hubs, _steps = subject_for({"h1": [NETBIRD]})
    subject.connect("h1")
    assert hubs.routes == [("h1", "hub.nb.example", "netbird")]

    subject.watch()
    assert len(hubs.routes) == 1

    engines["netbird"].peers = ["100.88.0.2"]
    subject.watch()
    subject.watch()
    assert hubs.routes[1:] == [("h1", "hub.nb.example", "netbird")]

    engines["netbird"].peers = []
    subject.watch()
    assert hubs.routes[2:] == [("h1", "hub.nb.example", "netbird")]


def test_the_peers_at_the_connect_are_the_first_look():
    subject, engines, hubs, _steps = subject_for({"h1": [NETBIRD]})
    engines["netbird"].peers = ["100.88.0.2"]
    subject.connect("h1")

    subject.watch()

    assert hubs.routes == [("h1", "hub.nb.example", "netbird")]


def test_a_moved_address_is_drawn_while_on():
    subject, engines, _hubs, _steps = subject_for({"h1": [NETBIRD]})
    subject.connect("h1")

    engines["netbird"].address = "10.0.0.9"
    subject.watch()

    assert subject.hub_row("h1")["address"] == "10.0.0.9"


def test_a_refresh_clears_the_error_and_nothing_else():
    subject, engines, _hubs, _steps = subject_for({"h1": [NETBIRD]})
    engines["netbird"].join_refusal = "overlay_join_failed"
    subject.connect("h1")

    subject.clear_error("h1")

    assert subject.hub_row("h1")["error"] is None
    assert subject.hub_row("h1")["state"] == "off"


def test_the_hub_with_connect_at_start_gets_one_connect_and_no_retry():
    subject, engines, hubs, steps = subject_for({"h1": [EASYTIER], "h2": [NETBIRD]})
    hubs.choices = {"h1": (False, "easytier"), "h2": (True, "netbird")}
    hubs.auto_connect = {"h1"}
    engines["easytier"].join_refusal = "overlay_join_failed"

    subject.resume()
    subject.watch()
    subject.watch()

    assert steps == [("join", "easytier")]
    assert subject.hub_row("h1")["state"] == "off"
    assert hubs.choices["h1"] == (False, "easytier")
    assert subject.hub_row("h2")["state"] == "off"


def test_a_hub_last_on_whose_engine_no_longer_runs_stays_off_at_start():
    subject, _engines, hubs, steps = subject_for({"h1": [EASYTIER]})
    hubs.choices = {"h1": (True, "easytier")}

    subject.resume()

    assert steps == []
    assert subject.hub_row("h1")["state"] == "off"


def test_a_network_the_engine_still_runs_reads_on_at_start_with_no_join():
    subject, engines, hubs, steps = subject_for(
        {"h1": [EASYTIER]}, networks=["192.168.1.0/24"], routes_accepted=[True]
    )
    hubs.choices = {"h1": (True, "easytier")}
    engines["easytier"].is_on = True
    engines["easytier"].peers = ["10.0.0.1"]

    subject.resume()

    row = subject.hub_row("h1")
    assert (row["state"], row["address"], row["error"]) == ("on", "10.0.0.5", None)
    assert (row["network"], row["stage"]) == ("easytier", "")
    assert subject.job("h1") == ""
    assert steps == []
    assert hubs.kept[-1] == ("h1", True, "easytier")
    assert hubs.routes[-1] == ("h1", "10.144.144.1", "easytier")
    assert engines["easytier"].routes == [(True, ["192.168.1.0/24"])]

    subject.disconnect("h1")

    assert subject.hub_row("h1")["state"] == "off"
    assert steps == [("leave", "easytier")]
    assert hubs.kept[-1] == ("h1", False, "easytier")


def test_a_running_network_is_taken_whatever_the_binding_last_said():
    subject, engines, hubs, steps = subject_for({"h1": [NETBIRD, EASYTIER]})
    hubs.choices = {"h1": (False, "netbird")}
    engines["easytier"].is_on = True

    subject.resume()

    row = subject.hub_row("h1")
    assert (row["state"], row["network"]) == ("on", "easytier")
    assert steps == []
    assert hubs.kept[-1] == ("h1", True, "easytier")


def test_the_hub_last_left_on_takes_the_running_network_and_no_other_does():
    subject, engines, hubs, steps = subject_for(
        {"h1": [NETBIRD], "h2": [dict(NETBIRD, setup_key="K2")]}
    )
    hubs.choices = {"h2": (True, "netbird")}
    engines["netbird"].is_on = True

    subject.resume()

    assert subject.hub_row("h2")["state"] == "on"
    assert subject.hub_row("h1")["state"] == "off"
    assert steps == []


@pytest.mark.parametrize("fault", ["no_address", "unread", "daemon_down"])
def test_an_engine_that_gives_no_address_at_start_leaves_the_line_off(fault):
    subject, engines, hubs, steps = subject_for({"h1": [EASYTIER]})
    hubs.choices = {"h1": (True, "easytier")}
    engines["easytier"].is_on = True
    if fault == "no_address":
        engines["easytier"].address = ""
    elif fault == "unread":
        engines["easytier"].is_unread = True
    else:
        engines["easytier"].status_refusal = "overlay_daemon_down"

    subject.resume()

    assert subject.hub_row("h1")["state"] == "off"
    assert subject.hub_row("h1")["error"] is None
    assert steps == [] and hubs.kept == []


def test_a_running_network_that_gets_its_address_later_reads_on_at_the_next_poll():
    networks = ["192.168.1.0/24"]
    subject, engines, hubs, steps = subject_for({"h1": [EASYTIER]}, networks=networks)
    hubs.choices = {"h1": (True, "easytier")}
    engines["easytier"].is_on = True
    engines["easytier"].address = ""

    subject.look_here()
    subject.resume()

    assert subject.hub_row("h1")["state"] == "off"

    engines["easytier"].address = "10.144.144.2"
    networks.append("10.144.144.0/24")
    subject.watch()

    row = subject.hub_row("h1")
    assert (row["state"], row["address"], row["error"]) == ("on", "10.144.144.2", None)
    assert subject.job("h1") == ""
    assert steps == []
    assert hubs.kept[-1] == ("h1", True, "easytier")
    assert hubs.routes[-1] == ("h1", "10.144.144.1", "easytier")


def test_a_network_the_person_turned_off_after_the_start_is_not_taken_back():
    networks = ["192.168.1.0/24", "10.144.144.0/24"]
    subject, engines, hubs, steps = subject_for({"h1": [EASYTIER]}, networks=networks)
    hubs.choices = {"h1": (True, "easytier")}
    engines["easytier"].is_on = True

    subject.resume()
    subject.disconnect("h1")
    engines["easytier"].is_on = True
    subject.watch()

    assert subject.hub_row("h1")["state"] == "off"
    assert steps == [("leave", "easytier")]
    assert hubs.kept[-1] == ("h1", False, "easytier")


def test_a_connect_begun_while_the_start_looks_keeps_the_line_its_own():
    held = []
    subject, engines, hubs, steps = subject_for(
        {"h1": [EASYTIER]}, start_thread=held.append
    )
    engines["easytier"].is_on = True

    def press_connect():
        engines["easytier"].on_status = None
        subject.connect("h1")

    engines["easytier"].on_status = press_connect

    subject.resume()

    assert subject.job("h1") == "connecting"
    assert subject.hub_row("h1")["state"] == "off"
    assert engines["easytier"].routes == [] and hubs.kept == []

    held[0]()

    assert subject.hub_row("h1")["state"] == "on"
    assert steps == [("join", "easytier")]


def test_connect_at_start_of_another_hub_is_refused_over_a_running_network():
    subject, engines, hubs, steps = subject_for({"h1": [EASYTIER], "h2": [NETBIRD]})
    hubs.choices = {"h1": (True, "easytier")}
    hubs.auto_connect = {"h2"}
    engines["easytier"].is_on = True

    subject.resume()

    assert subject.hub_row("h1")["state"] == "on"
    assert subject.hub_row("h2")["state"] == "off"
    assert subject.hub_row("h2")["error"]["code"] == "overlay_other_network"
    assert steps == []


def test_a_release_stops_the_engine_of_the_hub_left():
    subject, _engines, _hubs, steps = subject_for({"h1": [EASYTIER], "h2": [EASYTIER]})
    subject.connect("h1")
    subject.connect("h2")

    assert steps == [("join", "easytier")]
    assert subject.release_hub("h2") == 0
    assert subject.release_hub("h1") == 1
    assert steps[-1] == ("leave", "easytier")


def test_a_second_hubs_connect_is_refused_while_the_first_is_on():
    subject, _engines, hubs, steps = subject_for({"h1": [NETBIRD], "h2": [EASYTIER]})
    subject.connect("h1")

    subject.connect("h2")

    row = subject.hub_row("h2")
    assert (row["state"], row["error"]) == (
        "off",
        {"code": "overlay_other_network", "params": {"network": "home"}},
    )
    assert subject.job("h2") == ""
    assert steps == [("join", "netbird")]
    assert hubs.kept[-1] == ("h2", False, "")


def test_a_second_hubs_connect_is_refused_while_the_first_is_connecting():
    held = []
    subject, _engines, _hubs, steps = subject_for(
        {"h1": [NETBIRD], "h2": [EASYTIER]}, start_thread=held.append
    )
    subject.connect("h1")

    subject.connect("h2")

    assert subject.hub_row("h2")["error"]["code"] == "overlay_other_network"
    assert (subject.job("h1"), subject.job("h2")) == ("connecting", "")
    assert len(held) == 1
    held[0]()
    assert steps == [("join", "netbird")]


def test_a_second_hubs_connect_runs_once_the_first_is_off():
    subject, _engines, _hubs, steps = subject_for({"h1": [NETBIRD], "h2": [EASYTIER]})
    subject.connect("h1")
    subject.connect("h2")
    subject.disconnect("h1")

    subject.connect("h2")

    row = subject.hub_row("h2")
    assert (row["state"], row["error"]) == ("on", None)
    assert steps == [("join", "netbird"), ("leave", "netbird"), ("join", "easytier")]


def test_a_shutdown_keeps_every_network_and_counts_them():
    subject, _engines, _hubs, steps = subject_for({"h1": [NETBIRD]})
    subject.connect("h1")

    assert subject.release() == 1
    assert ("leave", "netbird") not in steps


def test_a_stop_ends_a_connect_still_logging_in_and_leaves_its_engine():
    threads = []

    def start_thread(target) -> None:
        threads.append(threading.Thread(target=target, daemon=True))
        threads[-1].start()

    subject, engines, hubs, steps = subject_for(
        {"h1": [NETBIRD]}, start_thread=start_thread, login_s=60
    )
    engines["netbird"].address = ""
    subject.connect("h1")

    subject.stop()
    threads[0].join(timeout=5)

    assert not threads[0].is_alive()
    assert steps == [("join", "netbird")]
    assert hubs.kept == []


def test_a_disconnect_ending_after_a_stop_writes_the_network_off():
    subject, _engines, hubs, _steps = subject_for({"h1": [NETBIRD]})
    subject.connect("h1")

    subject.stop()
    subject.disconnect("h1")

    assert hubs.kept[-1] == ("h1", False, "netbird")


def test_a_step_ending_after_stop_keeping_writes_no_binding():
    subject, _engines, hubs, _steps = subject_for({"h1": [NETBIRD]})

    subject.stop_keeping()
    subject.stop_keeping()
    subject.connect("h1")

    assert subject.hub_row("h1")["state"] == "on"
    assert hubs.kept == []


def test_stop_keeping_waits_for_a_write_running():
    subject, _engines, hubs, _steps = subject_for({"h1": [NETBIRD]})
    is_writing = threading.Event()
    may_end = threading.Event()

    def on_keep() -> None:
        is_writing.set()
        may_end.wait(timeout=5)

    hubs.on_keep = on_keep
    connecting = threading.Thread(target=subject.connect, args=("h1",), daemon=True)
    connecting.start()
    assert is_writing.wait(timeout=5)

    stopping = threading.Thread(target=subject.stop_keeping, daemon=True)
    stopping.start()
    stopping.join(timeout=WRITE_HELD_S)
    assert stopping.is_alive()
    assert hubs.kept == []

    may_end.set()
    stopping.join(timeout=5)
    connecting.join(timeout=5)
    assert not stopping.is_alive()
    assert hubs.kept == [("h1", True, "netbird")]


def test_no_secret_reaches_a_row():
    subject, _engines, _hubs, _steps = subject_for(
        {"h1": [EASYTIER], "h2": [NETBIRD], "h3": [CONSOLE]}
    )
    subject.refresh_bindings()

    rows = json.dumps([subject.hub_row(hub) for hub in ("h1", "h2", "h3")])

    assert "s3cret" not in rows and KEY not in rows  # scan: allow
    assert "etk_token1" not in rows


def test_a_connect_logs_in_and_is_on_once_the_engine_has_an_address():
    lines = []
    subject, engines, hubs, _steps = subject_for(
        {"h1": [EASYTIER]}, start_thread=_thread, timeout_s=5, log=lines.append
    )
    engines["easytier"].address = ""

    subject.connect("h1")
    row = subject.hub_row("h1")
    assert (row["state"], row["stage"], row["address"]) == ("off", "login", "")
    assert subject.job("h1") == "connecting"

    engines["easytier"].address = "10.144.144.5"
    _wait_for(lambda: subject.hub_row("h1")["state"] == "on")
    row = subject.hub_row("h1")
    assert (row["stage"], row["address"], subject.job("h1")) == (
        "",
        "10.144.144.5",
        "",
    )
    assert hubs.routes == [("h1", "10.144.144.1", "easytier")]
    ends = [line for line in lines if "ended after" in line]
    assert len(ends) == 1
    assert "stage login ended after" in ends[0] and "10.144.144.5" in ends[0]
    assert not any("stage hub" in line for line in lines)


def test_the_login_stage_has_its_own_limit():
    clock = Clock()
    subject, engines, _hubs, steps = subject_for(
        {"h1": [NETBIRD]}, clock=clock, login_s=90, poll_s=0
    )
    engines["netbird"].address = ""
    engines["netbird"].on_status = functools.partial(_advance, clock, 1)

    subject.connect("h1")

    assert subject.hub_row("h1")["error"]["code"] == "overlay_no_address"
    assert clock.now == 1090
    assert steps == [("join", "netbird"), ("leave", "netbird")]


def test_a_pick_made_while_a_disconnect_settles_is_kept():
    subject, _engines, hubs, steps = subject_for({"h1": [NETBIRD, EASYTIER]})
    subject.connect("h1")
    assert subject.hub_row("h1")["state"] == "on"
    told = hubs.route

    def route(hub_id, host, provider):
        told(hub_id, host, provider)
        if not host:
            subject.pick("h1", "easytier")

    hubs.route = route
    subject._on_route = route

    subject.disconnect("h1")

    assert subject.hub_row("h1")["network"] == "easytier"
    assert hubs.kept[-1] == ("h1", False, "easytier")
    subject.connect("h1")
    assert steps[-1] == ("join", "easytier")


def test_a_join_that_never_ends_leaves_the_login_stage_at_the_deadline():
    subject, engines, _hubs, steps = subject_for(
        {"h1": [EASYTIER]}, start_thread=_thread, timeout_s=0.2
    )
    released = threading.Event()
    engines["easytier"].on_join = released.wait
    started = time.monotonic()

    subject.connect("h1")
    _wait_for(lambda: subject.job("h1") == "")
    row = subject.hub_row("h1")
    assert time.monotonic() - started < 2
    assert (row["state"], row["stage"], row["error"]["code"]) == (
        "off",
        "",
        "overlay_no_address",
    )
    assert steps == [("join", "easytier")]

    released.set()
    _wait_for(lambda: ("leave", "easytier") in steps)
    assert steps == [("join", "easytier"), ("leave", "easytier")]


def test_a_join_ending_while_the_line_settles_off_still_stops_its_engine():
    subject, engines, _hubs, steps = subject_for(
        {"h1": [EASYTIER]}, start_thread=_thread, timeout_s=0.2
    )
    released = threading.Event()
    engines["easytier"].on_join = released.wait
    settle = subject._settle_off

    def settle_after_the_join(*args):
        released.set()
        _wait_for(lambda: engines["easytier"].is_on)
        time.sleep(0.05)
        settle(*args)

    subject._settle_off = settle_after_the_join

    subject.connect("h1")
    _wait_for(lambda: ("leave", "easytier") in steps)

    assert steps == [("join", "easytier"), ("leave", "easytier")]
    assert subject.hub_row("h1")["error"]["code"] == "overlay_no_address"


def test_a_stop_ends_a_join_that_never_ends_and_leaves_the_network_as_it_is():
    subject, engines, _hubs, steps = subject_for(
        {"h1": [EASYTIER]}, start_thread=_thread, timeout_s=60
    )
    released = threading.Event()
    joining = threading.Event()
    engines["easytier"].on_join = lambda: (joining.set(), released.wait())
    finished = threading.Event()
    subject._start_thread = lambda target: _thread(lambda: (target(), finished.set()))

    subject.connect("h1")
    joining.wait(timeout=5)
    subject.stop()
    assert finished.wait(timeout=2)
    released.set()
    time.sleep(0.1)
    assert steps == [("join", "easytier")]


def test_a_console_that_assigns_no_network_keeps_the_connect_waiting():
    lines = []
    subject, engines, hubs, _steps = subject_for(
        {"h1": [CONSOLE]}, start_thread=_thread, timeout_s=0.1, log=lines.append
    )
    engines["easytier"].address = ""
    engines["easytier"].is_waiting = True

    subject.connect("h1")
    _wait_for(lambda: subject.hub_row("h1")["is_waiting"])
    time.sleep(0.3)
    row = subject.hub_row("h1")
    assert (row["state"], row["stage"], row["error"]) == ("off", "login", None)
    assert subject.job("h1") == "connecting"

    engines["easytier"].is_waiting = False
    engines["easytier"].address = "10.126.126.4"
    _wait_for(lambda: subject.hub_row("h1")["state"] == "on")
    assert subject.hub_row("h1")["is_waiting"] is False
    assert hubs.routes == [("h1", "10.126.126.1", "easytier")]


def test_the_hubs_address_on_the_network_is_named_and_never_probed():
    subject, _engines, hubs, _steps = subject_for({"h1": [NETBIRD]})
    hubs.urls["h1"] = ["https://192.168.10.1:8443", "https://100.88.92.30:8443"]

    subject.connect("h1")

    assert subject.hub_row("h1")["state"] == "on"
    assert hubs.routes == [("h1", "100.88.92.30", "netbird")]


def test_a_cancel_of_the_login_goes_off_without_an_error():
    lines = []
    subject, engines, hubs, steps = subject_for(
        {"h1": [EASYTIER]}, start_thread=_thread, timeout_s=5, log=lines.append
    )
    engines["easytier"].address = ""

    subject.connect("h1")
    _wait_for(lambda: subject.hub_row("h1")["stage"] == "login")
    subject.cancel("h1")
    _wait_for(lambda: subject.job("h1") == "")
    _wait_for(lambda: any("cancelled" in line for line in lines))

    row = subject.hub_row("h1")
    assert (row["state"], row["error"], row["stage"]) == ("off", None, "")
    assert ("leave", "easytier") in steps
    assert hubs.routes[-1] == ("h1", "", "")
    assert any("stage login ended after" in line for line in lines)


def _advance(clock, seconds) -> None:
    clock.now += seconds


def _thread(target) -> None:
    threading.Thread(target=target, daemon=True).start()


def _wait_for(predicate, timeout_s=5) -> None:
    deadline = time.monotonic() + timeout_s
    while not predicate():
        assert time.monotonic() < deadline, "the state never came"
        time.sleep(0.01)


def test_the_line_never_reads_a_hub_word_through_a_whole_connect():
    held = []
    subject, _engines, _hubs, _steps = subject_for(
        {"h1": [EASYTIER]}, start_thread=held.append
    )
    seen = []

    subject.connect("h1")
    seen.append(subject.hub_row("h1"))
    held[0]()
    seen.append(subject.hub_row("h1"))

    assert [(row["state"], row["stage"]) for row in seen] == [
        ("off", "login"),
        ("on", ""),
    ]
    assert "stage_since" not in seen[0]


# --- an engine already running here ---

NETBIRD_HERE = dict(NETBIRD, hub_address="100.88.92.30")


def running_here(subject, hub_id):
    return {
        item["provider"]: item["is_running_here"]
        for item in subject.hub_row(hub_id)["networks"]
    }


def test_a_network_this_machine_is_already_on_runs_here_and_is_not_connected():
    networks = ["192.168.1.0/24", "100.88.0.0/16"]
    subject, engines, _hubs, steps = subject_for(
        {"h1": [NETBIRD_HERE, EASYTIER]}, networks=networks
    )
    subject.refresh_bindings()
    subject.look_here()

    assert running_here(subject, "h1") == {"netbird": True, "easytier": False}

    subject.connect("h1")

    assert steps == []
    assert subject.hub_row("h1")["error"] == {
        "code": "overlay_running_here",
        "params": {"engine": "NetBird"},
    }


def test_an_address_of_its_own_alone_beside_the_hubs_is_not_its_network():
    subject, _engines, _hubs, _steps = subject_for(
        {"h1": [NETBIRD_HERE]}, networks=["100.88.92.31/32", "fd7a:115c::5/128"]
    )
    subject.refresh_bindings()
    subject.look_here()

    assert running_here(subject, "h1") == {"netbird": False}


def test_the_hub_on_the_same_machine_holds_its_own_address():
    subject, _engines, _hubs, _steps = subject_for(
        {"h1": [EASYTIER]}, networks=["10.144.144.1/32"]
    )
    subject.refresh_bindings()
    subject.look_here()

    assert running_here(subject, "h1") == {"easytier": True}


def test_the_clients_own_engine_is_never_running_here():
    networks = ["100.88.0.0/16"]
    subject, engines, _hubs, _steps = subject_for(
        {"h1": [NETBIRD_HERE]}, networks=networks
    )
    engines["netbird"].is_on = True
    subject.connect("h1")
    subject.look_here()

    assert subject.hub_row("h1")["state"] == "on"
    assert running_here(subject, "h1") == {"netbird": False}


def test_a_network_the_client_left_on_at_its_last_quit_is_not_running_here():
    subject, _engines, hubs, _steps = subject_for(
        {"h1": [NETBIRD_HERE], "h2": [dict(NETBIRD_HERE, setup_key="K2")]},
        networks=["100.88.0.0/16"],
    )
    hubs.choices["h2"] = (True, "netbird")
    subject.refresh_bindings()
    subject.look_here()

    assert running_here(subject, "h1") == {"netbird": False}
    assert running_here(subject, "h2") == {"netbird": False}


def test_a_network_the_clients_own_engine_runs_with_its_line_off_is_not_running_here():
    """A line that went off while the client's daemon kept the network: the
    next start takes it over, never refuses it ``overlay_running_here``."""
    subject, engines, hubs, steps = subject_for(
        {"h1": [EASYTIER]}, networks=["10.144.144.0/24"]
    )
    engines["easytier"].is_on = True
    hubs.auto_connect.add("h1")
    subject.refresh_bindings()
    subject.look_here()

    assert running_here(subject, "h1") == {"easytier": False}

    subject.resume()

    assert subject.hub_row("h1")["state"] == "on"
    assert steps == []


# --- a driver that asks the hub for a key ---


class KeyAskingDriver(FakeDriver):
    """Tailscale's shape: a join takes a way to ask the hub for a key."""

    is_key_asked = True

    def __init__(self, provider, steps):
        super().__init__(provider, steps)
        self.keys = []

    def join(self, material, hostname, *, is_routes_accepted=True, ask_key=None):
        self.keys.append(ask_key())
        super().join(material, hostname, is_routes_accepted=is_routes_accepted)


def test_a_join_that_needs_a_key_asks_the_hub_it_is_for():
    steps = []
    driver = KeyAskingDriver("tailscale", steps)
    asked = []
    subject = OverlayMemberships(
        platform=None,
        bindings_of=Hubs({"hub-a": [{"provider": "tailscale", "tailnet": "t.ts.net"}]}),
        hostname="box",
        log=discard,
        drivers={"tailscale": driver},
        start_thread=run_inline,
        poll_s=0.01,
        ask_key=lambda hub_id, provider: asked.append((hub_id, provider)) or "key-1",
    )
    subject.refresh_bindings()

    subject.connect("hub-a")

    assert asked == [("hub-a", "tailscale")]
    assert driver.keys == ["key-1"]
    assert subject.hub_row("hub-a")["state"] == "on"


def test_with_nobody_to_ask_a_join_that_needs_a_key_is_off_with_its_code():
    driver = KeyAskingDriver("tailscale", [])
    subject = OverlayMemberships(
        platform=None,
        bindings_of=Hubs({"hub-a": [{"provider": "tailscale", "tailnet": "t.ts.net"}]}),
        hostname="box",
        log=discard,
        drivers={"tailscale": driver},
        start_thread=run_inline,
        poll_s=0.01,
    )
    subject.refresh_bindings()

    subject.connect("hub-a")

    row = subject.hub_row("hub-a")
    assert row["state"] == "off"
    assert row["error"]["code"] == "overlay_key_failed"


# --- the routes switch ---


def offered_routes(*cidrs):
    """``easytier-cli route``: this node, and a hub offering ``cidrs``."""
    return json.dumps(
        [
            {"ipv4": "10.144.144.5/24", "proxy_cidrs": "", "path_len": 0},
            {"ipv4": "10.144.144.1/24", "proxy_cidrs": ",".join(cidrs), "path_len": 1},
        ]
    )


def routes_line(tmp_path):
    path = tmp_path / "easytier_state" / "networks" / "home.toml"
    return [line for line in path.read_text().splitlines() if line.startswith("routes")]


LAN = ["192.168.50.0/24"]


def test_a_manual_network_takes_no_offered_route_broader_than_a_slash_eight(
    tmp_path,
):
    easytier, platform = drivers(tmp_path)
    easytier.join(EASYTIER, "box")
    platform.answer(
        "easytier-cli",
        "route",
        stdout=offered_routes(
            "0.0.0.0/1",
            "128.0.0.0/1",  # scan: allow
            "10.0.0.0/7",
            "10.0.0.0/8",
            "172.16.0.0/12",
            "192.168.7.0/24",
        ),
    )

    easytier.apply_routes(EASYTIER, hostname="box", is_accepted=True, networks=LAN)

    assert routes_line(tmp_path) == [
        'routes = ["10.0.0.0/8", "172.16.0.0/12", "192.168.7.0/24"]'
    ]
    joins = [r for r in platform.socket.requests if r["verb"] == "join"]
    assert joins[-1]["routes"] == ["10.0.0.0/8", "172.16.0.0/12", "192.168.7.0/24"]


def test_a_manual_network_takes_every_offered_route_while_none_overlaps(tmp_path):
    easytier, platform = drivers(tmp_path)
    easytier.join(EASYTIER, "box")
    platform.answer(
        "easytier-cli",
        "route",
        stdout=offered_routes(
            "192.168.1.0/24", "10.80.0.0/24", "0.0.0.0/0", "fd00::/64", "10.0.0.0/8"
        ),
    )
    applies = platform.socket.supervisor.applies

    choice = easytier.apply_routes(
        EASYTIER, hostname="box", is_accepted=True, networks=LAN
    )

    assert choice == {
        "state": "accepted",
        "accepted": ["10.0.0.0/8", "10.80.0.0/24", "192.168.1.0/24"],
        "overlaps": [],
    }
    assert routes_line(tmp_path) == [
        'routes = ["10.0.0.0/8", "10.80.0.0/24", "192.168.1.0/24"]'
    ]
    assert platform.socket.supervisor.applies == applies + 1
    assert platform.runs[-1] == (
        "easytier-cli",
        ["-p", CLIENT_EASYTIER_RPC_PORTAL, "-o", "json", "-n", "home", "route"],
    )


def test_one_overlapping_route_empties_the_list_until_it_is_gone(tmp_path):
    easytier, platform = drivers(tmp_path)
    platform.networks = LAN
    platform.answer(
        "easytier-cli", "route", stdout=offered_routes("192.168.1.0/24", "10.80.0.0/24")
    )
    easytier.join(EASYTIER, "box")
    assert routes_line(tmp_path) == ['routes = ["10.80.0.0/24", "192.168.1.0/24"]']

    held = easytier.apply_routes(
        EASYTIER, hostname="box", is_accepted=True, networks=["192.168.1.0/24"]
    )

    assert held == {
        "state": "held",
        "accepted": [],
        "overlaps": [{"route": "192.168.1.0/24", "network": "192.168.1.0/24"}],
    }
    assert routes_line(tmp_path) == ["routes = []"]

    easytier.apply_routes(EASYTIER, hostname="box", is_accepted=True, networks=LAN)

    assert routes_line(tmp_path) == ['routes = ["10.80.0.0/24", "192.168.1.0/24"]']


def test_a_route_inside_the_networks_own_range_is_left_out(tmp_path):
    easytier, platform = drivers(tmp_path)
    easytier.join(EASYTIER, "box")
    platform.answer(
        "easytier-cli",
        "route",
        stdout=offered_routes("10.144.144.0/24", "10.80.0.0/24"),
    )

    choice = easytier.apply_routes(
        EASYTIER,
        hostname="box",
        is_accepted=True,
        networks=["10.144.144.0/24", *LAN],
    )

    assert choice["state"] == "accepted"
    assert routes_line(tmp_path) == ['routes = ["10.80.0.0/24"]']


def test_a_manual_network_refusing_routes_names_an_empty_routes_list(tmp_path):
    easytier, platform = drivers(tmp_path)
    platform.networks = LAN
    platform.answer("easytier-cli", "route", stdout=offered_routes("10.80.0.0/24"))
    easytier.join(EASYTIER, "box")
    assert routes_line(tmp_path) == ['routes = ["10.80.0.0/24"]']
    runs = len(platform.runs)

    choice = easytier.apply_routes(
        EASYTIER, hostname="box", is_accepted=False, networks=LAN
    )

    assert choice is None
    assert routes_line(tmp_path) == ["routes = []"]
    assert len(platform.runs) == runs


def test_a_core_listing_no_other_peer_leaves_the_file_as_it_is(tmp_path):
    easytier, platform = drivers(tmp_path)
    platform.networks = LAN
    platform.answer("easytier-cli", "route", stdout=offered_routes("10.80.0.0/24"))
    easytier.join(EASYTIER, "box")
    applies = platform.socket.supervisor.applies
    asked = len(platform.socket.requests)

    for stdout in ("[]", json.dumps([{"proxy_cidrs": "", "path_len": 0}]), "x"):
        platform.answer("easytier-cli", "route", stdout=stdout)
        assert (
            easytier.apply_routes(
                EASYTIER, hostname="box", is_accepted=True, networks=LAN
            )
            is None
        )
    platform.answer("easytier-cli", "route", returncode=1)
    easytier.apply_routes(EASYTIER, hostname="box", is_accepted=True, networks=LAN)

    assert routes_line(tmp_path) == ['routes = ["10.80.0.0/24"]']
    assert [request["verb"] for request in platform.socket.requests[asked:]] == [
        "easytier_status"
    ] * 4
    assert platform.socket.supervisor.applies == applies


def test_a_join_while_the_core_runs_nothing_names_the_routes_last_given(tmp_path):
    easytier, platform = drivers(tmp_path)
    platform.networks = LAN
    platform.answer("easytier-cli", "route", stdout=offered_routes("10.80.0.0/24"))
    easytier.join(EASYTIER, "box")
    platform.answer("easytier-cli", "route", returncode=1)

    easytier.join(EASYTIER, "box")

    assert routes_line(tmp_path) == ['routes = ["10.80.0.0/24"]']


def test_a_join_reads_this_machines_networks_from_the_platform(tmp_path):
    easytier, platform = drivers(tmp_path)
    platform.networks = ["10.80.0.0/24"]
    platform.answer(
        "easytier-cli", "route", stdout=offered_routes("10.80.0.0/24", "10.90.0.0/24")
    )

    easytier.join(EASYTIER, "box")

    assert routes_line(tmp_path) == ["routes = []"]


def test_a_join_before_the_networks_are_read_names_the_routes_last_given(tmp_path):
    easytier, platform = drivers(tmp_path)
    platform.answer("easytier-cli", "route", stdout=offered_routes("10.90.0.0/24"))

    easytier.join(EASYTIER, "box")

    assert routes_line(tmp_path) == ["routes = []"]


def test_a_manual_network_already_on_its_routes_asks_the_daemon_nothing(tmp_path):
    easytier, platform = drivers(tmp_path)
    easytier.join(EASYTIER, "box", is_routes_accepted=False)
    asked = len(platform.socket.requests)

    easytier.apply_routes(EASYTIER, hostname="box", is_accepted=False, networks=[])

    assert len(platform.socket.requests) == asked


def test_a_client_started_again_gives_the_daemon_the_routes_once(tmp_path):
    easytier, platform = drivers(tmp_path)
    platform.networks = LAN
    platform.answer("easytier-cli", "route", stdout=offered_routes("10.80.0.0/24"))
    easytier.join(EASYTIER, "box")
    applies = platform.socket.supervisor.applies
    again = OverlayEasytierDriver(platform=platform, ask=platform.socket)

    again.apply_routes(EASYTIER, hostname="box", is_accepted=True, networks=LAN)
    again.apply_routes(EASYTIER, hostname="box", is_accepted=True, networks=LAN)

    assert [r["verb"] for r in platform.socket.requests].count("join") == 2
    assert platform.socket.supervisor.applies == applies


def test_a_console_takes_no_routes_switch(tmp_path):
    easytier, platform = drivers(tmp_path)

    choice = easytier.apply_routes(
        CONSOLE, hostname="box", is_accepted=True, networks=LAN
    )

    assert choice is None
    assert platform.socket.requests == []


def test_a_connect_names_the_switch_and_applies_it_with_the_networks():
    switch = [False]
    subject, engines, _hubs, _steps = subject_for(
        {"h1": [NETBIRD]}, networks=["192.168.1.0/24"], routes_accepted=switch
    )
    subject.look_here()

    subject.connect("h1")

    assert engines["netbird"].routes == [(False, None), (False, ["192.168.1.0/24"])]


def test_the_switch_reaches_a_network_that_is_on_at_the_next_look():
    switch = [True]
    subject, engines, _hubs, _steps = subject_for(
        {"h1": [NETBIRD]}, networks=["192.168.1.0/24"], routes_accepted=switch
    )
    subject.connect("h1")
    switch[0] = False

    subject.apply_routes()
    subject.watch()

    assert engines["netbird"].routes[-1] == (False, ["192.168.1.0/24"])


def test_a_network_that_is_off_takes_no_routes_switch():
    subject, engines, _hubs, _steps = subject_for({"h1": [NETBIRD]})

    subject.watch()

    assert engines["netbird"].routes == []


def test_a_routes_failure_is_logged_once_and_leaves_the_network_on():
    lines = []
    subject, engines, _hubs, _steps = subject_for({"h1": [NETBIRD]}, log=lines.append)
    engines["netbird"].routes_refusal = "overlay_routes_failed"

    subject.connect("h1")
    subject.watch()
    subject.watch()

    assert subject.hub_row("h1")["state"] == "on"
    assert sum("routes: overlay_routes_failed" in line for line in lines) == 1


def test_a_connect_before_any_look_reads_the_networks_first():
    """Networks not yet read would read as no overlap."""
    subject, engines, _hubs, _steps = subject_for(
        {"h1": [NETBIRD]}, networks=["192.168.1.0/24"], routes_accepted=[True]
    )

    subject.connect("h1")

    assert engines["netbird"].routes[-1] == (True, ["192.168.1.0/24"])


def test_a_read_that_finds_no_network_keeps_the_last_networks():
    """PowerShell or ifconfig that does not answer reads as no network."""
    networks = ["192.168.1.0/24"]
    subject, engines, _hubs, _steps = subject_for(
        {"h1": [NETBIRD]}, networks=networks, routes_accepted=[True]
    )
    subject.look_here()
    subject.connect("h1")
    networks.clear()

    subject.apply_routes()
    subject.watch()

    assert engines["netbird"].routes[-1] == (True, ["192.168.1.0/24"])


# --- the routes the Network card draws ---

HELD = {
    "state": "held",
    "accepted": [],
    "overlaps": [{"route": "192.168.1.0/24", "network": "192.168.1.0/24"}],
}


def test_a_held_network_names_each_overlap_with_its_interface():
    subject, engines, _hubs, _steps = subject_for(
        {"h1": [NETBIRD]}, networks=["192.168.1.0/24"], routes_accepted=[True]
    )
    engines["netbird"].choice = HELD

    subject.connect("h1")

    assert subject.routes_view() == {
        "is_routes_accepted": True,
        "state": "held",
        "accepted": [],
        "overlaps": [
            {"route": "192.168.1.0/24", "network": "192.168.1.0/24", "name": "lan0"}
        ],
    }


def test_the_view_follows_the_next_poll_back_to_accepted():
    subject, engines, _hubs, _steps = subject_for(
        {"h1": [NETBIRD]}, networks=["192.168.1.0/24"], routes_accepted=[True]
    )
    engines["netbird"].choice = HELD
    subject.connect("h1")
    engines["netbird"].choice = {
        "state": "accepted",
        "accepted": ["192.168.1.0/24"],
        "overlaps": [],
    }

    subject.watch()

    view = subject.routes_view()
    assert (view["state"], view["accepted"]) == ("accepted", ["192.168.1.0/24"])


def test_no_view_while_the_switch_is_off_or_no_network_is_on():
    switch = [True]
    subject, engines, _hubs, _steps = subject_for(
        {"h1": [NETBIRD]}, networks=["192.168.1.0/24"], routes_accepted=switch
    )
    engines["netbird"].choice = HELD
    assert subject.routes_view() is None
    subject.connect("h1")
    assert subject.routes_view() is not None

    switch[0] = False
    subject.watch()
    assert subject.routes_view() is None

    switch[0] = True
    subject.disconnect("h1")
    assert subject.routes_view() is None


def test_networks_not_read_take_no_route():
    subject, engines, _hubs, _steps = subject_for(
        {"h1": [NETBIRD]}, networks=[], routes_accepted=[True]
    )

    subject.connect("h1")

    assert engines["netbird"].routes[-1] == (False, [])


def test_a_network_whose_range_overlaps_this_machines_is_not_joined():
    """The hub's EasyTier on 192.168.1.1/24 and this machine's LAN on the
    same /24: the LAN holds the hub's address, and the refusal still names
    the overlap rather than an engine running here."""
    subject, engines, hubs, steps = subject_for(
        {
            "h1": [
                dict(EASYTIER, hub_address="192.168.1.1", hub_network="192.168.1.0/24")
            ]
        },
        networks=["192.168.1.0/24"],
    )
    subject.look_here()
    subject.connect("h1")

    row = subject.hub_row("h1")
    assert row["state"] == "off"
    assert row["error"] == {
        "code": "overlay_range_overlap",
        "params": {
            "range": "192.168.1.0/24",
            "network": "192.168.1.0/24",
            "name": "lan0",
        },
    }
    assert steps == []


def test_a_connect_right_after_a_disconnect_reads_the_adapter_gone():
    """The EasyTier adapter of the network just left is gone by the press."""
    networks = ["192.168.1.0/24"]
    subject, _engines, _hubs, steps = subject_for(
        {"h1": [dict(EASYTIER, hub_network="10.144.144.0/24")]}, networks=networks
    )
    subject.connect("h1")
    networks.append("10.144.144.0/24")
    subject.look_here()
    subject.disconnect("h1")
    networks.remove("10.144.144.0/24")

    subject.connect("h1")

    assert subject.hub_row("h1")["state"] == "on"
    assert subject.hub_row("h1")["error"] is None
    assert steps == [("join", "easytier"), ("leave", "easytier"), ("join", "easytier")]


def test_a_range_no_network_of_this_machine_overlaps_is_joined():
    subject, _engines, _hubs, steps = subject_for(
        {"h1": [dict(NETBIRD, hub_network="100.88.0.0/16")]},
        networks=["192.168.1.0/24"],
    )
    subject.look_here()

    subject.connect("h1")

    assert subject.hub_row("h1")["state"] == "on"
    assert steps == [("join", "netbird")]


def test_a_network_naming_no_range_is_joined_unchecked():
    subject, _engines, _hubs, steps = subject_for(
        {"h1": [dict(NETBIRD, hub_network="")]}, networks=["100.88.0.0/16"]
    )
    subject.look_here()

    subject.connect("h1")

    assert steps == [("join", "netbird")]


def test_a_range_this_machine_is_already_on_through_its_own_engine_is_joined():
    """The client's own engine left on: the range holds the hub's address."""
    subject, _engines, hubs, steps = subject_for(
        {"h1": [dict(NETBIRD_HERE, hub_network="100.88.0.0/16")]},
        networks=["100.88.0.0/16"],
    )
    hubs.choices = {"h1": (True, "netbird")}
    subject.refresh_bindings()
    subject.look_here()

    subject.connect("h1")

    assert steps == [("join", "netbird")]
