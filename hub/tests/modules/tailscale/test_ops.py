"""The hub's tailscaled: its status read from ``tailscale status --json``,
the prefs every ``tailscale up`` states, and when a join or an ``up`` runs."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from neutrino_hub.modules.tailscale import ops
from neutrino_hub.utils.subprocess_run import CommandResult
from neutrino_hub.modules.tailscale.config import TailscaleConfig
from neutrino_hub.modules.tailscale.ops import (
    TailscaleJoinRecord,
    TailscaleSession,
    TailscaleStatus,
    TailscaleStatusReader,
    is_prefs_current,
    parse_status,
    up_flags,
)
from tests.conftest import unlock_vault
from tests.modules.tailscale.fake_tailscale import (
    FAKE_CLIENT_ID,
    FAKE_CLIENT_SECRET,
    FAKE_KEY,
    FakeTailscale,
    json_answer,
)

# ``tailscale status --json`` of a running node with one direct and one
# relayed peer, in the shape tailscale 1.104 prints.
RUNNING_STATUS = {
    "Version": "1.104.5-t1234567-gabcdef",
    "BackendState": "Running",
    "TailscaleIPs": ["100.101.102.103", "fd7a:115c:a1e0::1"],
    "Self": {
        "DNSName": "hub.tail1234.ts.net.",
        "HostName": "hub",
        "TailscaleIPs": ["100.101.102.103", "fd7a:115c:a1e0::1"],
    },
    "MagicDNSSuffix": "tail1234.ts.net",
    "CurrentTailnet": {"Name": "tag", "MagicDNSSuffix": "tail1234.ts.net"},
    "Peer": {
        "nodekey:aa": {
            "DNSName": "phone.tail1234.ts.net.",
            "HostName": "phone",
            "TailscaleIPs": ["100.88.21.7"],
            "Online": True,
            "Active": True,
            "CurAddr": "203.0.113.9:41641",
            "Relay": "fra",
            "RxBytes": 1200,
            "TxBytes": 3400,
            "LastHandshake": "2026-12-22T10:00:00Z",
        },
        "nodekey:bb": {
            "DNSName": "laptop.tail1234.ts.net.",
            "TailscaleIPs": ["100.88.21.8"],
            "Online": True,
            "Active": True,
            "CurAddr": "",
            "Relay": "fra",
            "LastHandshake": "0001-01-01T00:00:00Z",
        },
        "nodekey:cc": {
            "DNSName": "old.tail1234.ts.net.",
            "TailscaleIPs": ["100.88.21.9"],
            "Online": False,
        },
    },
}
ROUTES = ["192.168.10.0/24"]


def test_a_running_node_is_read():
    status = parse_status(json.dumps(RUNNING_STATUS))

    assert status.is_running
    assert status.version == "1.104.5"
    assert status.address == "100.101.102.103"
    assert status.fqdn == "hub.tail1234.ts.net"
    assert status.tailnet == "tail1234.ts.net"
    assert status.peer_endpoints == ["203.0.113.9:41641"]
    laptop, phone, old = status.peers
    assert (laptop.fqdn, laptop.is_connected, laptop.is_relayed) == (
        "laptop.tail1234.ts.net",
        True,
        True,
    )
    assert laptop.last_handshake_s is None
    assert (phone.is_connected, phone.is_relayed, phone.rx_bytes) == (True, False, 1200)
    assert phone.last_handshake_s is not None
    assert (old.is_connected, old.address) == (False, "100.88.21.9")


@pytest.mark.parametrize("state", ["NeedsLogin", "NoState", "NeedsMachineAuth"])
def test_a_daemon_without_a_node_is_not_logged_in(state):
    status = parse_status(json.dumps({"BackendState": state}))

    assert status.is_installed
    assert not status.is_logged_in
    assert not status.is_running


def test_text_that_is_not_the_status_reads_as_no_daemon():
    assert parse_status("failed to connect to local tailscaled") == TailscaleStatus(
        is_installed=False
    )


def test_every_up_keeps_dns_routes_and_on_linux_the_firewall_the_hubs(monkeypatch):
    monkeypatch.setattr("sys.platform", "linux")

    flags = up_flags(tag="tag:neutrino", routes=["192.168.10.0/24", "10.0.0.0/24"])

    assert flags == [
        "--reset",
        "--advertise-tags=tag:neutrino",
        "--advertise-routes=192.168.10.0/24,10.0.0.0/24",
        "--accept-dns=false",
        "--accept-routes=false",
        "--netfilter-mode=off",
    ]


@pytest.mark.parametrize(
    ("system", "last"), [("darwin", "--accept-routes=false"), ("win32", "--unattended")]
)
def test_outside_linux_no_netfilter_flag_is_stated(monkeypatch, system, last):
    monkeypatch.setattr("sys.platform", system)

    flags = up_flags(tag="tag:n", routes=[])

    assert "--netfilter-mode=off" not in flags
    assert flags[-1] == last


def current_prefs(**changes) -> dict:
    prefs = {
        "WantRunning": True,
        "AdvertiseTags": ["tag:neutrino"],
        "AdvertiseRoutes": ["192.168.10.0/24"],
        "CorpDNS": False,
        "RouteAll": False,
        "NetfilterMode": 0,
    }
    return {**prefs, **changes}


@pytest.mark.parametrize(
    "changes",
    [
        {"WantRunning": False},
        {"AdvertiseTags": ["tag:other"]},
        {"AdvertiseRoutes": []},
        {"CorpDNS": True},
        {"NetfilterMode": 2},
    ],
)
def test_prefs_that_differ_in_anything_are_not_current(monkeypatch, changes):
    monkeypatch.setattr("sys.platform", "linux")

    assert is_prefs_current(current_prefs(), tag="tag:neutrino", routes=ROUTES)
    assert not is_prefs_current(
        current_prefs(**changes), tag="tag:neutrino", routes=ROUTES
    )


def test_whether_the_tailnets_routes_are_taken_is_the_switchs_not_the_prefs(
    monkeypatch,
):
    monkeypatch.setattr("sys.platform", "linux")

    assert is_prefs_current(
        current_prefs(RouteAll=True), tag="tag:neutrino", routes=ROUTES
    )


class FakeReader:
    def __init__(self, status: TailscaleStatus, prefs: dict | None = None):
        self.status = status
        self.prefs_held = prefs or {}

    def survey(self):
        return self.status

    def prefs(self):
        return self.prefs_held


@pytest.fixture
def commands(monkeypatch, tmp_path):
    """Every command run, with the key file's content at the moment it ran."""
    ran = []
    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.setattr(ops, "TAILSCALE_STATE_DIR", tmp_path / "tailscale")

    def run(command, **keywords):
        key_file = next(
            (
                word.split("file:", 1)[1]
                for word in command
                if "--auth-key=file:" in word
            ),
            "",
        )
        ran.append((command, Path(key_file).read_text() if key_file else ""))
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(ops, "run", run)
    return ran


@pytest.fixture
def stored(monkeypatch, tmp_path) -> TailscaleConfig:
    unlock_vault(monkeypatch, tmp_path)
    config = TailscaleConfig(client_id=FAKE_CLIENT_ID, tag="tag:neutrino")
    config.set_client_secret(FAKE_CLIENT_SECRET)
    return config


def test_a_daemon_with_no_node_joins_with_a_new_key_in_a_file(
    commands, stored, tmp_path
):
    fake = FakeTailscale()
    record = TailscaleJoinRecord()
    session = TailscaleSession(
        reader=FakeReader(
            TailscaleStatus(is_installed=True, backend_state="NeedsLogin")
        ),
        transport=fake,
        record=record,
    )

    note = session.converge(stored, ROUTES)

    assert note == "Tailscale joined"
    ((command, key_in_file),) = commands
    assert key_in_file == FAKE_KEY
    assert not any(FAKE_KEY in word for word in command)
    assert command[2] == "up"
    assert "--advertise-tags=tag:neutrino" in command
    assert not (tmp_path / "tailscale" / "join_key").exists()
    assert record.get().code == ""


def test_a_refused_client_is_kept_for_the_page_and_runs_nothing(commands, stored):
    fake = FakeTailscale()
    fake.key_answer = json_answer(
        400, {"message": "requested tags [tag:neutrino] are invalid"}
    )
    record = TailscaleJoinRecord()
    session = TailscaleSession(
        reader=FakeReader(
            TailscaleStatus(is_installed=True, backend_state="NeedsLogin")
        ),
        transport=fake,
        record=record,
    )

    assert session.converge(stored, ROUTES) == ""

    assert commands == []
    assert record.get().code == "tailscale_tag_refused"


def test_a_node_whose_prefs_agree_costs_no_reconnection(commands, stored):
    running = parse_status(json.dumps(RUNNING_STATUS))
    session = TailscaleSession(
        reader=FakeReader(running, current_prefs()), transport=FakeTailscale()
    )

    assert session.converge(stored, ROUTES) == ""
    assert commands == []


def test_a_node_whose_prefs_differ_is_brought_up_again_without_a_key(commands, stored):
    running = parse_status(json.dumps(RUNNING_STATUS))
    fake = FakeTailscale()
    session = TailscaleSession(
        reader=FakeReader(running, current_prefs(CorpDNS=True)), transport=fake
    )

    assert session.converge(stored, ROUTES) == "Tailscale prefs set"

    ((command, key_in_file),) = commands
    assert key_in_file == ""
    assert "--accept-dns=false" in command
    assert fake.calls == []


def test_without_a_daemon_or_a_client_nothing_runs(commands):
    session = TailscaleSession(reader=FakeReader(TailscaleStatus(is_installed=False)))
    assert session.converge(TailscaleConfig(), ROUTES) == ""
    session = TailscaleSession(
        reader=FakeReader(
            TailscaleStatus(is_installed=True, backend_state="NeedsLogin")
        )
    )
    assert session.converge(TailscaleConfig(), ROUTES) == ""
    assert commands == []


def test_leaving_logs_a_node_out(commands):
    running = parse_status(json.dumps(RUNNING_STATUS))

    TailscaleSession(reader=FakeReader(running)).leave()

    ((command, _),) = commands
    assert command[1:] == ["--socket=" + str(ops.TAILSCALE_SOCKET_PATH), "logout"]


class FakeController:
    """The hub's process controller: what it was asked, and the state then."""

    def __init__(self, state_dir):
        self.state_dir = state_dir
        self.calls = []

    def stop(self, name):
        self.calls.append(("stop", name, sorted(os.listdir(self.state_dir))))

    def start(self, name):
        self.calls.append(("start", name, sorted(os.listdir(self.state_dir))))


def test_leaving_on_windows_starts_the_daemon_again_with_no_state(
    monkeypatch, commands, tmp_path
):
    """tailscaled refuses SYSTEM's logout on Windows."""
    monkeypatch.setattr("sys.platform", "win32")
    state_dir = tmp_path / "tailscale"
    state_dir.mkdir()
    (state_dir / "tailscaled.state").write_text("{}")
    controller = FakeController(state_dir)
    monkeypatch.setattr(ops, "process_controller", lambda: controller)
    running = parse_status(json.dumps(RUNNING_STATUS))

    TailscaleSession(reader=FakeReader(running)).leave()

    assert commands == []
    assert controller.calls == [
        ("stop", "tailscale", ["tailscaled.state"]),
        ("start", "tailscale", []),
    ]


def test_a_failed_up_keeps_its_words_without_the_key(monkeypatch, stored, tmp_path):
    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.setattr(ops, "TAILSCALE_STATE_DIR", tmp_path / "tailscale")

    def run(command, **keywords):
        raise subprocess.CalledProcessError(
            1, command, stderr=f"backend error {FAKE_KEY}"
        )

    monkeypatch.setattr(ops, "run", run)
    record = TailscaleJoinRecord()
    session = TailscaleSession(
        reader=FakeReader(
            TailscaleStatus(is_installed=True, backend_state="NeedsLogin")
        ),
        transport=FakeTailscale(),
        record=record,
    )

    with pytest.raises(subprocess.CalledProcessError):
        session.join(stored, ROUTES)

    assert record.get().code == "tailscale_join_failed"
    assert FAKE_KEY not in record.get().detail
    assert not (tmp_path / "tailscale" / "join_key").exists()


@pytest.mark.parametrize(
    ("system", "socket"),
    [
        ("linux", "--socket=/run/neutrino/hub/tailscaled.sock"),
        (
            "win32",
            r"--socket=\\.\pipe\ProtectedPrefix\Administrators\Neutrino\tailscaled_hub",
        ),
    ],
)
def test_every_command_names_the_hubs_own_daemon(monkeypatch, system, socket):
    monkeypatch.setattr("sys.platform", system)
    monkeypatch.setattr(
        ops, "TAILSCALE_SOCKET_PATH", Path("/run/neutrino/hub/tailscaled.sock")
    )

    assert ops.tailscale_command("status")[1:] == [socket, "status"]


def test_the_carried_daemon_is_run_as_its_cli(monkeypatch):
    """On Windows the package holds one program, and the variable makes it the
    CLI."""
    environments = []

    def run(command, **keywords):
        environments.append(keywords["environment"])
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(ops, "run", run)

    TailscaleStatusReader().prefs()

    assert environments == [{"TS_BE_CLI": "1"}]


def test_the_routes_the_peers_offer_are_read():
    status = dict(RUNNING_STATUS)
    status["Peer"] = {
        "nodekey:aa": {
            **RUNNING_STATUS["Peer"]["nodekey:aa"],
            "PrimaryRoutes": ["10.50.0.0/24"],
        },
        "nodekey:bb": {
            **RUNNING_STATUS["Peer"]["nodekey:bb"],
            "PrimaryRoutes": ["10.50.0.0/24", "192.168.1.0/24"],
        },
    }

    assert parse_status(json.dumps(status)).offered_routes == [
        "10.50.0.0/24",
        "192.168.1.0/24",
    ]


def test_the_routes_pref_is_set_only_when_it_differs(commands, monkeypatch):
    ran = []
    monkeypatch.setattr(
        ops,
        "run",
        lambda command, **keywords: ran.append(command)
        or CommandResult(command=command, exit_code=0, stdout="", stderr=""),
    )
    session = TailscaleSession(
        reader=FakeReader(TailscaleStatus(is_installed=True), {"RouteAll": False})
    )

    assert session.set_routes(False)
    assert ran == []
    assert session.set_routes(True)
    assert ran[-1][-2:] == ["set", "--accept-routes=true"]


def test_a_converge_keeps_the_routes_pref_the_switch_set(commands, stored):
    prefs = current_prefs(RouteAll=True, AdvertiseRoutes=[])
    session = TailscaleSession(
        reader=FakeReader(
            TailscaleStatus(
                is_installed=True, backend_state="Running", address="100.101.102.103"
            ),
            prefs,
        )
    )

    session.converge(stored, ROUTES)

    up = [command for command, _ in commands][-1]
    assert "--accept-routes=true" in up
