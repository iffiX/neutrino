"""NetBird's driver in the client.

The driver runs on the scripted platform of the overlay tests. Pinned here:
every ``netbird`` call names the client's own daemon with ``--daemon-addr``;
NetBird's join asks the EasyTier daemon to start the NetBird service first,
waits for the daemon to answer, carries the setup key, the management URL,
``--disable-dns`` and the client's own WireGuard interface and port, and
refuses without running while the daemon is on another network; a leave is
``netbird down`` and then the service stopped, also with the daemon already
down; a status the CLI times out or fails on is not read; the hub is seen at
its address or by its name; two hubs on one
management URL are one network; the hub's host is its own address, then an
address of the binding inside NetBird's network, then its name; the routes
switch selects every route but a default route and one overlapping this
machine's networks, deselects every route while off, and runs nothing while
the selection already matches.
"""

import json
import subprocess

import pytest

from neutrino_client.core.overlay import overlay_hub_host, overlay_key
from neutrino_client.exceptions import OverlayControlError
from neutrino_client.netbird.driver import (
    OverlayNetbirdDriver,
    netbird_management_key,
    parse_networks,
)
from tests.core.test_overlay import NETBIRD, NETBIRD_DAEMON, ScriptedPlatform

KEY = NETBIRD["setup_key"]


def netbird_status(url="https://nb.example:443", is_connected=True, peers=()):
    return json.dumps(
        {
            "management": {"url": url, "connected": is_connected},
            "netbirdIp": "100.64.0.7/16",
            "peers": {"details": list(peers)},
        }
    )


class EasytierDaemonAsks:
    """The EasyTier daemon's socket, recording each verb asked."""

    def __init__(self):
        self.verbs = []

    def __call__(self, address, request):
        self.verbs.append(request["verb"])
        return {"networks": [], "console": None, "is_running": False}


def drivers(tmp_path):
    """NetBird's driver over one scripted platform."""
    platform = ScriptedPlatform(tmp_path)
    platform.asks = EasytierDaemonAsks()
    driver = OverlayNetbirdDriver(
        platform=platform, ask=platform.asks, sleep=lambda _s: None
    )
    return driver, None, platform


def without_address(args):
    """A call's arguments less the daemon's address it ends with."""
    assert args[-2:] == ["--daemon-addr", NETBIRD_DAEMON]
    return args[:-2]


def test_the_hubs_address_is_its_own_then_a_url_inside_the_network_then_its_name():
    urls = ["https://192.168.10.1:8443", "https://100.88.92.30:8443"]
    netbird = dict(NETBIRD, hub_address="100.88.92.31")

    assert overlay_hub_host(netbird, urls) == "100.88.92.31"
    assert overlay_hub_host(NETBIRD, urls) == "100.88.92.30"
    assert overlay_hub_host(NETBIRD, urls[:1]) == "hub.nb.example"
    assert overlay_hub_host(dict(NETBIRD, fqdn=""), urls[:1]) == ""


def test_a_netbird_join_carries_the_key_the_url_and_no_dns(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer("netbird", "status", stdout=netbird_status(is_connected=False))

    netbird.join(NETBIRD, "box")

    ups = [without_address(args) for binary, args in platform.runs if args[0] == "up"]
    assert ups == [
        [
            "up",
            "--setup-key",
            KEY,
            "--management-url",
            "https://nb.example:443",
            "--disable-dns",
            "--interface-name",
            "nbclient0",
            "--wireguard-port",
            "51821",
        ]
    ]
    assert platform.asks.verbs == ["netbird_on"]


def test_every_netbird_call_names_the_clients_own_daemon(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer("netbird", "status", stdout=netbird_status(is_connected=False))

    netbird.join(NETBIRD, "box")
    netbird.status(NETBIRD)
    netbird.leave(NETBIRD)

    assert len(platform.runs) == 4
    for _binary, args in platform.runs:
        without_address(args)


def test_a_join_waits_for_the_daemon_just_started(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    down = subprocess.CompletedProcess(
        ["netbird"], 1, stdout="", stderr="failed to connect to daemon"
    )
    up = subprocess.CompletedProcess(
        ["netbird"], 0, stdout=netbird_status(is_connected=False), stderr=""
    )
    answers = iter([down, down, up])
    platform.run_overlay = lambda binary, args, timeout_s: (
        platform.runs.append((binary, list(args)))
        or (next(answers) if args[0] == "status" else up)
    )

    netbird.join(NETBIRD, "box")

    verbs = [args[0] for _binary, args in platform.runs]
    assert verbs == ["status", "status", "status", "up"]


def test_a_daemon_on_another_network_is_refused_and_left_alone(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer(
        "netbird", "status", stdout=netbird_status(url="https://api.netbird.io:443")
    )

    with pytest.raises(OverlayControlError) as refused:
        netbird.join(NETBIRD, "box")

    assert refused.value.code == "overlay_other_network"
    assert refused.value.params == {"network": "nb.example"}
    assert all(args[0] != "up" for _binary, args in platform.runs)


def test_a_connected_daemon_reads_on_with_its_address_and_the_hub_seen(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer(
        "netbird",
        "status",
        stdout=netbird_status(
            peers=[{"fqdn": "hub.nb.example", "status": "Connected"}]
        ),
    )

    status = netbird.status(NETBIRD)

    assert (status["is_on"], status["address"], status["is_hub_seen"]) == (
        True,
        "100.64.0.7",
        True,
    )


def test_two_hubs_on_one_management_url_are_one_network():
    other = dict(NETBIRD, management_url="https://NB.example:443/", fqdn="o")

    assert overlay_key(NETBIRD) == overlay_key(other)


def test_a_daemon_that_does_not_answer_is_daemon_down(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer(
        "netbird",
        "status",
        returncode=1,
        stderr="failed to connect to daemon error: context deadline exceeded",
    )

    with pytest.raises(OverlayControlError) as refused:
        netbird.status(NETBIRD)

    assert refused.value.code == "overlay_daemon_down"


def test_a_daemon_that_needs_login_reads_off(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer("netbird", "status", stdout="Daemon status: NeedsLogin\n")

    assert netbird.status(NETBIRD)["is_on"] is False


def test_a_status_the_cli_does_not_give_in_time_or_fails_is_not_read(tmp_path):
    """A loaded machine's ``netbird status`` that times out or fails says
    nothing of the network, while a daemon that is not there is down."""
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer("netbird", "status", returncode=1, stderr="rpc error: Unknown")
    assert netbird.status(NETBIRD) is None

    def times_out(binary, args, timeout_s):
        raise subprocess.TimeoutExpired([binary], timeout_s)

    platform.run_overlay = times_out
    assert netbird.status(NETBIRD) is None


def test_a_join_waits_while_the_status_is_not_read(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer("netbird", "status", returncode=1, stderr="rpc error: Unknown")

    with pytest.raises(OverlayControlError) as refused:
        netbird.join(NETBIRD, "box")

    assert refused.value.code == "overlay_daemon_down"
    assert not any(args[0] == "up" for _binary, args in platform.runs)


def test_a_leave_is_netbird_down_then_the_service_stopped(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)

    netbird.leave(NETBIRD)

    assert [without_address(args) for _binary, args in platform.runs] == [["down"]]
    assert platform.asks.verbs == ["netbird_off"]


def test_a_leave_with_the_daemon_down_still_stops_the_service(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer(
        "netbird", "down", returncode=1, stderr="failed to connect to daemon"
    )

    netbird.leave(NETBIRD)

    assert platform.asks.verbs == ["netbird_off"]


def test_the_default_management_url_is_netbirds_own():
    assert netbird_management_key("") == "https://api.netbird.io:443"
    assert netbird_management_key("http://nb.lan") == "http://nb.lan:80"


def test_the_hub_is_seen_by_netbird_at_its_address_or_by_its_name(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer(
        "netbird",
        "status",
        stdout=netbird_status(
            peers=[
                {
                    "fqdn": "x.nb.example",
                    "netbirdIp": "100.88.92.30/16",
                    "status": "Connected",
                },
                {"fqdn": "hub.nb.example", "status": "Connecting"},
            ]
        ),
    )

    assert netbird.status(dict(NETBIRD, hub_address="100.88.92.30"))["is_hub_seen"]
    assert not netbird.status(NETBIRD)["is_hub_seen"]
    assert netbird.status(NETBIRD)["network"] == "100.64.0.0/10"


def test_the_peers_are_the_connected_ones_by_address_or_name(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer(
        "netbird",
        "status",
        stdout=netbird_status(
            peers=[
                {
                    "fqdn": "x.nb.example",
                    "netbirdIp": "100.88.92.30/16",
                    "status": "Connected",
                },
                {"fqdn": "hub.nb.example", "status": "Connected"},
                {
                    "fqdn": "idle.nb.example",
                    "netbirdIp": "100.88.1.1",
                    "status": "Idle",
                },
            ]
        ),
    )

    assert netbird.status(NETBIRD)["peers"] == ["100.88.92.30", "hub.nb.example"]


def test_a_daemon_off_the_network_names_no_peers(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer(
        "netbird",
        "status",
        stdout=netbird_status(
            is_connected=False,
            peers=[{"fqdn": "x", "netbirdIp": "100.88.92.30", "status": "Connected"}],
        ),
    )

    assert netbird.status(NETBIRD)["peers"] == []


NETWORKS_LIST = """Available Networks:

  - ID: lan
    Network: 192.168.1.0/24
    Status: Not Selected

  - ID: office
    Network: 10.8.0.0/16
    Status: Selected

  - ID: exit
    Network: 0.0.0.0/0
    Status: Selected

  - ID: docs
    Domains: docs.example.com
    Status: Not Selected
    Resolved IPs: -
"""


def selections(platform) -> list:
    """The ``networks`` calls that changed the selection."""
    return [
        without_address(args)[1:]
        for binary, args in platform.runs
        if binary == "netbird" and args[:2] != ["networks", "list"]
    ]


def test_the_list_names_each_route_and_whether_it_is_selected():
    assert parse_networks(NETWORKS_LIST) == [
        {"id": "lan", "network": "192.168.1.0/24", "is_selected": False},
        {"id": "office", "network": "10.8.0.0/16", "is_selected": True},
        {"id": "exit", "network": "0.0.0.0/0", "is_selected": True},
        {"id": "docs", "network": "", "is_selected": False},
    ]
    assert parse_networks("No networks available.\n") == []


def test_the_switch_on_selects_all_but_the_default_and_an_overlap(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer("netbird", "networks", stdout=NETWORKS_LIST)

    netbird.apply_routes(
        NETBIRD, hostname="box", is_accepted=True, networks=["192.168.1.0/24"]
    )

    assert selections(platform) == [["select", "office", "docs"]]


def test_the_switch_off_deselects_every_route(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer("netbird", "networks", stdout=NETWORKS_LIST)

    netbird.apply_routes(NETBIRD, hostname="box", is_accepted=False, networks=[])

    assert selections(platform) == [["deselect", "all"]]


def test_a_selection_already_as_the_switch_says_runs_nothing(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    unselected = NETWORKS_LIST.replace("Status: Selected", "Status: Not Selected")
    platform.answer("netbird", "networks", stdout=unselected)

    netbird.apply_routes(NETBIRD, hostname="box", is_accepted=False, networks=[])

    assert selections(platform) == []


def test_a_list_netbird_refuses_is_routes_failed(tmp_path):
    netbird, _easytier, platform = drivers(tmp_path)
    platform.answer("netbird", "networks", returncode=1, stderr="not connected")

    with pytest.raises(OverlayControlError) as raised:
        netbird.apply_routes(NETBIRD, hostname="box", is_accepted=True, networks=[])

    assert raised.value.code == "overlay_routes_failed"
