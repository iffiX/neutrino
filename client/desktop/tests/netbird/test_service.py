"""NetBird's root half in the client daemon.

A scripted ``netbird`` stands in for the CLI. Pinned here: ``netbird_on``
keeps the in-use file, starts the service, waits for the daemon just
started, and runs ``netbird up`` with the setup key in a file only root
reads, deleted after it, the management URL, ``--disable-dns`` and the
client's own WireGuard interface and port; the key stands in no command
line, no answer and no log line; a management URL or a setup key of
another shape runs nothing; a daemon on another management server is
refused and left alone; ``netbird_off`` is ``netbird down``, then the
service stopped and the file removed, also with the daemon already down; a
restart starts or stops the service as the file says; a status the CLI
times out or fails on is not read, and a daemon that does not answer reads
as None; the routes switch selects every route but an exit route and one
broader than a /8 while none overlaps this machine's networks, and none
while one does or the switch is off, answers the routes chosen, and runs
nothing while the selection already matches; every command names the
client's own daemon address.
"""

import json
import os
import subprocess

import pytest

from neutrino_client.netbird import service
from neutrino_client.netbird.service import (
    ClientNetbirdRoot,
    is_management_url,
    netbird_management_key,
    parse_networks,
    parse_status,
)
from tests.conftest import completed

KEY = "A1B2C3D4-0000-4000-8000-SETUPKEY0001"  # scan: allow
URL = "https://nb.example:443"
ON = {"verb": "netbird_on", "management_url": URL, "setup_key": KEY}
DAEMON_DOWN = "failed to connect to daemon error: context deadline exceeded"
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


def netbird_status(url=URL, is_connected=True, peers=()):
    return json.dumps(
        {
            "management": {"url": url, "connected": is_connected},
            "netbirdIp": "100.64.0.7/16",
            "peers": {"details": list(peers)},
        }
    )


class Platform:
    """The service switch and the names the root half reads."""

    os_name = "linux"

    def __init__(self):
        self.switches = []
        self.error = None

    def switch_netbird_service(self, is_on):
        self.switches.append(is_on)
        if self.error is not None:
            raise self.error

    def netbird_daemon_address(self):
        return "unix:///run/neutrino/client/netbird/netbird.sock"


class Netbird:
    """A scripted ``netbird``: each run recorded, answered by its first word."""

    def __init__(self, key_path):
        self.runs = []
        self.keys = []
        self.modes = []
        self.answers = {
            "status": [completed(stdout=netbird_status(is_connected=False))]
        }
        self._key_path = key_path

    def answer(self, word, *results):
        self.answers[word] = list(results)

    def __call__(self, words, timeout_s):
        self.runs.append(list(words))
        if words[0] == "up":
            with open(self._key_path, encoding="utf-8") as handle:
                self.keys.append(handle.read())
            self.modes.append(os.stat(self._key_path).st_mode & 0o777)
        found = self.answers.get(words[0]) or [completed()]
        result = found.pop(0) if len(found) > 1 else found[0]
        if isinstance(result, Exception):
            raise result
        return result


@pytest.fixture
def made(tmp_path):
    """The root half over a scripted platform and CLI: ``(root, platform, netbird, lines)``."""
    platform = Platform()
    netbird = Netbird(str(tmp_path / "netbird_setup_key"))
    lines = []
    root = ClientNetbirdRoot(
        platform=platform,
        state_dir=str(tmp_path),
        log=lines.append,
        run=netbird,
        sleep=lambda _seconds: None,
    )
    return root, platform, netbird, lines


# --- on ---


def test_on_starts_the_service_and_brings_the_daemon_up_with_the_key_in_a_file(
    made, tmp_path
):
    root, platform, netbird, lines = made

    assert root.on(dict(ON)) is None

    key_path = str(tmp_path / "netbird_setup_key")
    assert netbird.runs == [
        ["status", "--json"],
        [
            "up",
            f"--setup-key-file={key_path}",
            "--management-url=https://nb.example:443",
            "--disable-dns",
            "--interface-name",
            "nbclient0",
            "--wireguard-port",
            "51821",
        ],
    ]
    assert netbird.keys == [KEY] and netbird.modes == [0o600]
    assert not os.path.exists(key_path)
    assert platform.switches == [True]
    assert root.is_in_use is True
    assert os.stat(tmp_path / "netbird_in_use").st_mode & 0o777 == 0o600
    assert not any(KEY in word for run in netbird.runs for word in run)
    assert not any(KEY in line for line in lines)


def test_the_default_port_of_a_management_url_is_filled(made):
    root, _platform, netbird, _lines = made

    root.on(dict(ON, management_url="https://NB.example/"))

    assert "--management-url=https://nb.example:443" in netbird.runs[-1]


@pytest.mark.parametrize(
    "changes",
    [
        {"management_url": ""},
        {"management_url": 7},
        {"management_url": "nb.example"},
        {"management_url": "ftp://nb.example"},
        {"management_url": "https://nb.example --flag"},
        {"management_url": "https://user@nb.example"},
        {"management_url": "https://nb.example/path?x=1"},
        {"management_url": "https://nb.example:99999"},
        {"management_url": "-https://nb.example"},
        {"setup_key": ""},
        {"setup_key": None},
        {"setup_key": 7},
        {"setup_key": "two words"},
        {"setup_key": "line\nbreak"},
        {"setup_key": "k" * 513},
    ],
)
def test_a_url_or_a_key_of_another_shape_runs_nothing(made, changes):
    root, platform, netbird, _lines = made

    assert root.on(dict(ON, **changes)) == {
        "code": "overlay_request_invalid",
        "params": {},
    }
    assert netbird.runs == [] and platform.switches == []
    assert root.is_in_use is False


def test_on_waits_for_the_daemon_just_started(made):
    root, _platform, netbird, _lines = made
    down = completed(returncode=1, stderr="failed to connect to daemon")
    unread = completed(returncode=1, stderr="rpc error: Unknown")
    netbird.answer(
        "status", down, unread, completed(stdout=netbird_status(is_connected=False))
    )

    assert root.on(dict(ON)) is None

    assert [run[0] for run in netbird.runs] == ["status", "status", "status", "up"]


def test_a_daemon_that_never_answers_is_daemon_down_and_no_key_is_written(
    made, tmp_path
):
    root, _platform, netbird, _lines = made
    netbird.answer("status", completed(returncode=1, stderr=DAEMON_DOWN))

    assert root.on(dict(ON)) == {"code": "overlay_daemon_down", "params": {}}
    assert all(run[0] == "status" for run in netbird.runs)
    assert not (tmp_path / "netbird_setup_key").exists()


def test_a_daemon_on_another_management_server_is_refused_and_left_alone(made):
    root, _platform, netbird, _lines = made
    netbird.answer(
        "status", completed(stdout=netbird_status(url="https://api.netbird.io:443"))
    )

    assert root.on(dict(ON)) == {"code": "overlay_other_network", "params": {}}
    assert all(run[0] != "up" for run in netbird.runs)


def test_a_daemon_already_on_this_management_server_is_brought_up_again(made):
    root, _platform, netbird, _lines = made
    netbird.answer("status", completed(stdout=netbird_status()))

    assert root.on(dict(ON)) is None
    assert netbird.runs[-1][0] == "up"


def test_an_up_netbird_refuses_is_join_failed_without_the_key_in_its_words(
    made, tmp_path
):
    root, _platform, netbird, _lines = made
    netbird.answer("up", completed(returncode=1, stderr=f"setup key {KEY} is invalid"))

    answer = root.on(dict(ON))

    assert answer == {
        "code": "overlay_join_failed",
        "params": {"detail": "setup key *** is invalid"},
    }
    assert not (tmp_path / "netbird_setup_key").exists()


def test_an_up_that_runs_out_its_time_is_join_failed_and_deletes_the_key(
    made, tmp_path
):
    root, _platform, netbird, _lines = made
    netbird.answer("up", subprocess.TimeoutExpired(["netbird"], 60))

    assert root.on(dict(ON)) == {
        "code": "overlay_join_failed",
        "params": {"detail": "netbird up timed out"},
    }
    assert not (tmp_path / "netbird_setup_key").exists()


def test_a_service_that_does_not_start_raises_its_words(made):
    root, platform, netbird, _lines = made
    platform.error = OSError("systemctl start: unit failed")

    with pytest.raises(OSError, match="unit failed"):
        root.on(dict(ON))

    assert netbird.runs == []


# --- off and a restart ---


def test_off_is_netbird_down_then_the_service_stopped_and_the_file_removed(made):
    root, platform, netbird, _lines = made
    root.on(dict(ON))
    netbird.runs.clear()

    assert root.off({"verb": "netbird_off"}) is None

    assert netbird.runs == [["down"]]
    assert platform.switches == [True, False]
    assert root.is_in_use is False


def test_off_with_the_daemon_down_still_stops_the_service(made):
    root, platform, netbird, _lines = made
    root.on(dict(ON))
    netbird.answer(
        "down", completed(returncode=1, stderr="failed to connect to daemon")
    )

    assert root.off({}) is None
    assert platform.switches == [True, False] and root.is_in_use is False


def test_a_down_netbird_refuses_leaves_the_service_running(made):
    root, platform, netbird, _lines = made
    root.on(dict(ON))
    netbird.answer("down", completed(returncode=1, stderr="rpc error: busy"))

    assert root.off({}) == {
        "code": "overlay_leave_failed",
        "params": {"detail": "rpc error: busy"},
    }
    assert platform.switches == [True] and root.is_in_use is True


def test_off_while_not_in_use_runs_no_command_and_stops_the_service(made):
    root, platform, netbird, _lines = made

    assert root.off({}) is None
    assert netbird.runs == [] and platform.switches == [False]


@pytest.mark.parametrize("is_in_use", [True, False])
def test_a_restart_starts_or_stops_the_service_as_its_file_says(
    made, tmp_path, is_in_use
):
    root, _platform, _netbird, _lines = made
    if is_in_use:
        root.on(dict(ON))
    platform = Platform()
    again = ClientNetbirdRoot(
        platform=platform, state_dir=str(tmp_path), log=lambda _line: None
    )

    again.restore()

    assert platform.switches == [is_in_use]


# --- status ---


def test_a_connected_daemon_reads_with_its_address_and_its_peers(made):
    root, _platform, netbird, _lines = made
    peers = [
        {"fqdn": "hub.nb.example", "netbirdIp": "100.64.0.1/16", "status": "Connected"},
        {"fqdn": "idle.nb.example", "netbirdIp": "100.64.0.9", "status": "Idle"},
    ]
    netbird.answer("status", completed(stdout=netbird_status(peers=peers)))

    assert root.status() == {
        "netbird": {
            "is_read": True,
            "management_url": URL,
            "is_connected": True,
            "address": "100.64.0.7",
            "peers": [
                {
                    "address": "100.64.0.1",
                    "fqdn": "hub.nb.example",
                    "is_connected": True,
                },
                {
                    "address": "100.64.0.9",
                    "fqdn": "idle.nb.example",
                    "is_connected": False,
                },
            ],
        }
    }


def test_a_daemon_that_does_not_answer_reads_as_none(made):
    root, _platform, netbird, _lines = made
    netbird.answer("status", completed(returncode=1, stderr=DAEMON_DOWN))

    assert root.status() == {"netbird": None}


def test_a_status_the_cli_does_not_give_in_time_or_fails_is_not_read(made):
    root, _platform, netbird, _lines = made
    netbird.answer("status", completed(returncode=1, stderr="rpc error: Unknown"))
    assert root.status() == {"netbird": {"is_read": False}}

    netbird.answer("status", subprocess.TimeoutExpired(["netbird"], 10))
    assert root.status() == {"netbird": {"is_read": False}}


def test_a_daemon_that_needs_login_reads_not_connected():
    found = parse_status("Daemon status: NeedsLogin\n")

    assert (found["is_read"], found["is_connected"], found["peers"]) == (
        True,
        False,
        [],
    )


def test_a_daemon_whose_own_status_is_not_connected_reads_not_connected():
    text = json.dumps(
        {"management": {"url": URL, "connected": True}, "daemonStatus": "Idle"}
    )

    assert parse_status(text)["is_connected"] is False


def test_the_status_carries_no_more_than_the_driver_reads():
    text = json.dumps(
        {
            "management": {"url": URL, "connected": True},
            "netbirdIp": "100.64.0.7/16",
            "publicKey": "pub",
            "sshServer": {"enabled": True},
            "peers": {"details": [{"fqdn": "p", "publicKey": "k", "status": "Idle"}]},
        }
    )

    found = parse_status(text)

    assert sorted(found) == [
        "address",
        "is_connected",
        "is_read",
        "management_url",
        "peers",
    ]
    assert found["peers"] == [{"address": "", "fqdn": "p", "is_connected": False}]


# --- routes ---


def selections(netbird) -> list:
    """The ``networks`` runs that changed the selection."""
    return [run[1:] for run in netbird.runs if run[:2] != ["networks", "list"]]


def test_the_list_names_each_route_and_whether_it_is_selected():
    assert parse_networks(NETWORKS_LIST) == [
        {"id": "lan", "network": "192.168.1.0/24", "is_selected": False},
        {"id": "office", "network": "10.8.0.0/16", "is_selected": True},
        {"id": "exit", "network": "0.0.0.0/0", "is_selected": True},
        {"id": "docs", "network": "", "is_selected": False},
    ]
    assert parse_networks("No networks available.\n") == []


def test_the_switch_on_selects_every_route_but_the_default(made):
    root, _platform, netbird, _lines = made
    netbird.answer("networks", completed(stdout=NETWORKS_LIST), completed())

    answer = root.routes(
        {"is_routes_accepted": True, "local_networks": ["192.168.50.0/24"]}
    )

    assert answer == {
        "routes": {
            "state": "accepted",
            "accepted": ["10.8.0.0/16", "192.168.1.0/24"],
            "overlaps": [],
        }
    }
    assert selections(netbird) == [["select", "lan", "office", "docs"]]


def test_one_overlapping_route_deselects_every_route_and_names_it(made):
    root, _platform, netbird, _lines = made
    netbird.answer("networks", completed(stdout=NETWORKS_LIST), completed())

    answer = root.routes(
        {"is_routes_accepted": True, "local_networks": ["192.168.1.0/24"]}
    )

    assert answer == {
        "routes": {
            "state": "held",
            "accepted": [],
            "overlaps": [{"route": "192.168.1.0/24", "network": "192.168.1.0/24"}],
        }
    }
    assert selections(netbird) == [["deselect", "all"]]


def test_a_route_inside_netbirds_own_range_is_never_selected(made):
    root, _platform, netbird, _lines = made
    listed = """Available Networks:

  - ID: peer
    Network: 100.88.0.0/16
    Status: Not Selected

  - ID: office
    Network: 10.8.0.0/16
    Status: Not Selected
"""
    netbird.answer("networks", completed(stdout=listed), completed())

    answer = root.routes(
        {"is_routes_accepted": True, "local_networks": ["100.88.0.0/16"]}
    )

    assert answer["routes"]["state"] == "accepted"
    assert selections(netbird) == [["select", "office"]]


def test_the_switch_on_selects_no_route_broader_than_a_slash_eight(made):
    root, _platform, netbird, _lines = made
    high_half = "128.0.0.0/1"  # scan: allow
    listed = f"""Available Networks:

  - ID: low_half
    Network: 0.0.0.0/1
    Status: Selected

  - ID: high_half
    Network: {high_half}
    Status: Not Selected

  - ID: seven
    Network: 10.0.0.0/7
    Status: Not Selected

  - ID: eight
    Network: 10.0.0.0/8
    Status: Not Selected

  - ID: twelve
    Network: 172.16.0.0/12
    Status: Not Selected

  - ID: office
    Network: 192.168.7.0/24
    Status: Not Selected
"""
    netbird.answer("networks", completed(stdout=listed), completed())

    answer = root.routes(
        {"is_routes_accepted": True, "local_networks": ["11.0.0.0/24"]}
    )

    assert answer["routes"]["state"] == "accepted"
    assert selections(netbird) == [["select", "eight", "twelve", "office"]]


def test_the_switch_off_deselects_every_route(made):
    root, _platform, netbird, _lines = made
    netbird.answer("networks", completed(stdout=NETWORKS_LIST), completed())

    answer = root.routes({"is_routes_accepted": False, "local_networks": []})

    assert answer == {"routes": None}
    assert selections(netbird) == [["deselect", "all"]]


def test_a_selection_already_as_the_switch_says_runs_nothing(made):
    root, _platform, netbird, _lines = made
    unselected = NETWORKS_LIST.replace("Status: Selected", "Status: Not Selected")
    netbird.answer("networks", completed(stdout=unselected))

    answer = root.routes({"is_routes_accepted": False, "local_networks": []})

    assert answer == {"routes": None}
    assert selections(netbird) == []


def test_a_list_netbird_refuses_is_routes_failed(made):
    root, _platform, netbird, _lines = made
    netbird.answer("networks", completed(returncode=1, stderr="not connected"))

    assert root.routes({"is_routes_accepted": True, "local_networks": []}) == {
        "code": "overlay_routes_failed",
        "params": {"detail": "not connected"},
    }


def test_routes_with_the_daemon_down_are_daemon_down(made):
    root, _platform, netbird, _lines = made
    netbird.answer("networks", completed(returncode=1, stderr=DAEMON_DOWN))

    assert root.routes({"is_routes_accepted": True}) == {
        "code": "overlay_daemon_down",
        "params": {},
    }


def test_routes_that_run_out_their_time_are_routes_failed(made):
    root, _platform, netbird, _lines = made
    netbird.answer("networks", subprocess.TimeoutExpired(["netbird"], 10))

    assert root.routes({"is_routes_accepted": True})["code"] == "overlay_routes_failed"


# --- the command ---


def test_every_command_names_the_clients_own_daemon(tmp_path, monkeypatch):
    runs = []

    def run(command, **keywords):
        runs.append((command, keywords))
        return completed(stdout=netbird_status())

    monkeypatch.setattr(service.subprocess, "run", run)
    monkeypatch.setattr(
        service.bundled, "bundled_path", lambda name: f"/opt/neutrino/client/{name}"
    )
    root = ClientNetbirdRoot(
        platform=Platform(), state_dir=str(tmp_path), log=lambda _line: None
    )

    root.status()

    ((command, keywords),) = runs
    assert command == [
        "/opt/neutrino/client/netbird",
        "status",
        "--json",
        "--daemon-addr",
        "unix:///run/neutrino/client/netbird/netbird.sock",
    ]
    assert keywords["timeout"] > 0 and keywords["check"] is False


def test_a_netbird_that_cannot_run_reads_as_a_failed_command(tmp_path, monkeypatch):
    def run(command, **keywords):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(service.subprocess, "run", run)
    monkeypatch.setattr(service.bundled, "bundled_path", lambda name: "netbird")
    root = ClientNetbirdRoot(
        platform=Platform(), state_dir=str(tmp_path), log=lambda _line: None
    )

    assert root.status() == {"netbird": {"is_read": False}}


# --- the names ---


def test_the_default_management_url_is_netbirds_own():
    assert netbird_management_key("") == "https://api.netbird.io:443"
    assert netbird_management_key("http://nb.lan") == "http://nb.lan:80"


@pytest.mark.parametrize(
    "url, is_one",
    [
        ("https://nb.example", True),
        ("https://nb.example:33073", True),
        ("http://192.168.1.2:80/", True),
        ("https://[fd00::1]:443", True),
        ("", False),
        ("https://", False),
        ("https://nb.example/api", False),
        ("https://nb.example#x", False),
        ("https://nb exam.ple", False),
    ],
)
def test_a_management_url_is_a_scheme_a_host_and_a_port(url, is_one):
    assert is_management_url(url) is is_one
