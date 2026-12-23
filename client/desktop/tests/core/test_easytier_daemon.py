"""The EasyTier daemon's state and the requests that change it.

A recording supervisor stands in for the core. Pinned here: every refusal
the daemon answers and with which code, what a join writes and with which
mode, that the state directory alone is what a restart reads back, the
core's argument vector and environment for each kind of state (never a
core with nothing configured, a console as ``--config-server``, a manual
network only through its directory, no inherited ``ET_`` variable), that an
unchanged join restarts nothing, that each start or stop of the core is
followed by the restore of the routes to this machine's networks, and that
no answer carries a secret or a console's address. The NetBird service:
``netbird_on`` keeps its file and starts it, ``netbird_off`` removes the
file and stops it, and a restart starts or stops it as the file says.
"""

import json
import os

import pytest

from neutrino_client.constants import CLIENT_EASYTIER_RPC_PORTAL
from neutrino_client.core.easytier_daemon import EasytierDaemon, console_digest
from tests.conftest import discard

SECRET = 's3cret "quoted"'  # scan: allow
CONSOLE = "tcp://et-web.console.easytier.net:22020/etk_abc123"  # scan: allow
CORE = "/opt/neutrino/client/easytier/easytier-core"


class RecordingSupervisor:
    """Counts each restart and reads the command the daemon would run."""

    def __init__(self):
        self.commands = []
        self.is_running = False
        self.daemon = None

    def apply(self):
        command = self.daemon.core_command()
        self.commands.append(command)
        self.is_running = command is not None


def make_daemon(tmp_path, core_path=CORE, switches=None):
    supervisor = RecordingSupervisor()
    daemon = EasytierDaemon(
        state_dir=str(tmp_path / "state"),
        core_path=core_path,
        supervisor=supervisor,
        log=discard,
        switch_netbird=switches.append if switches is not None else None,
    )
    supervisor.daemon = daemon
    return daemon, supervisor


def join_request(**changes):
    request = {
        "verb": "join",
        "network_name": "home",
        "network_secret": SECRET,
        "peer": "tcp://203.0.113.7:11010",
        "hostname": "box",
    }
    request.update(changes)
    return request


def console_request(**changes):
    request = {"verb": "join_console", "config_server": CONSOLE, "is_secure_mode": True}
    request.update(changes)
    return request


# --- refusals ---


@pytest.mark.parametrize(
    "request_, code",
    [
        (None, "overlay_request_invalid"),
        ("join", "overlay_request_invalid"),
        ({}, "overlay_request_invalid"),
        ({"verb": "delete"}, "overlay_request_invalid"),
        (join_request(network_name="../etc"), "overlay_network_invalid"),
        (join_request(network_name=""), "overlay_network_invalid"),
        (join_request(network_name=7), "overlay_network_invalid"),
        (join_request(peer="http://203.0.113.7:11010"), "overlay_peer_invalid"),
        (join_request(peer="tcp://203.0.113.7"), "overlay_peer_invalid"),
        (join_request(peer="tcp://h:1/path"), "overlay_peer_invalid"),
        (join_request(network_secret=""), "overlay_secret_missing"),
        (join_request(network_secret="x" * 5000), "overlay_secret_missing"),
        (join_request(hostname="a b"), "overlay_request_invalid"),
        (
            console_request(config_server="http://c.example:1/t"),
            "overlay_console_invalid",
        ),
        (console_request(config_server="tcp://c.example/t"), "overlay_console_invalid"),
        (console_request(config_server="tcp://c.example:1"), "overlay_console_invalid"),
        (
            console_request(config_server="tcp://c.example:1/a/b"),
            "overlay_console_invalid",
        ),
        (
            console_request(config_server="tcp://u@c.example:1/t"),
            "overlay_console_invalid",
        ),
        (console_request(is_secure_mode="yes"), "overlay_request_invalid"),
        (join_request(routes="10.80.0.0/24"), "overlay_request_invalid"),
        (join_request(routes=["0.0.0.0/0"]), "overlay_request_invalid"),
        (join_request(routes=["10.80.0.0/24"] * 257), "overlay_request_invalid"),
        ({"verb": "leave", "network_name": "a/b"}, "overlay_network_invalid"),
    ],
)
def test_every_refusal_is_typed_and_changes_nothing(tmp_path, request_, code):
    daemon, supervisor = make_daemon(tmp_path)

    answer = daemon.handle(request_)

    assert answer["code"] == code
    assert supervisor.commands == []
    assert daemon.networks() == [] and daemon.console() is None


def test_an_install_without_the_core_refuses_a_join(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path, core_path="")

    assert daemon.handle(join_request()) == {
        "code": "bundle_missing",
        "params": {"binary": "easytier-core"},
    }
    assert daemon.handle(console_request())["code"] == "bundle_missing"


def test_a_second_console_is_another_network(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)
    daemon.handle(console_request())

    answer = daemon.handle(console_request(config_server="tcp://o.example:1/etk_o"))

    assert answer["code"] == "overlay_other_network"
    assert daemon.console()["config_server"] == CONSOLE
    assert len(supervisor.commands) == 1


# --- joining and leaving ---


def test_a_join_writes_the_networks_file_for_root_alone(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)

    answer = daemon.handle(join_request())

    path = tmp_path / "state" / "networks" / "home.toml"
    assert os.stat(path).st_mode & 0o777 == 0o600
    text = path.read_text()
    assert r'network_secret = "s3cret \"quoted\""' in text  # scan: allow
    assert 'uri = "tcp://203.0.113.7:11010"' in text
    assert 'hostname = "box"' in text
    assert answer == {
        "networks": ["home"],
        "console": None,
        "is_running": True,
        "is_netbird_on": False,
    }
    assert len(supervisor.commands) == 1


def test_a_join_writes_its_routes_and_a_change_restarts_the_core(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)
    daemon.handle(join_request())
    path = tmp_path / "state" / "networks" / "home.toml"
    assert "routes = []" in path.read_text().splitlines()

    daemon.handle(join_request(routes=["10.80.0.0/24"]))

    assert 'routes = ["10.80.0.0/24"]' in path.read_text().splitlines()
    assert len(supervisor.commands) == 2


def test_each_start_of_the_core_restores_the_routes_and_logs_each(tmp_path):
    lines = []
    restores = []
    supervisor = RecordingSupervisor()

    def restore_routes():
        restores.append(len(supervisor.commands))
        return ["192.168.1.0/24 on en0"]

    daemon = EasytierDaemon(
        state_dir=str(tmp_path / "state"),
        core_path=CORE,
        supervisor=supervisor,
        log=lines.append,
        restore_routes=restore_routes,
    )
    supervisor.daemon = daemon

    daemon.handle(join_request())
    daemon.handle(join_request())
    daemon.handle({"verb": "leave", "network_name": "home"})

    assert restores == [1, 2]
    assert lines.count("restored the route to 192.168.1.0/24 on en0") == 2


def test_an_unchanged_join_restarts_nothing(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)
    daemon.handle(join_request())
    daemon.handle(console_request())

    daemon.handle(join_request())
    daemon.handle(console_request())

    assert len(supervisor.commands) == 2


def test_a_changed_secret_or_secure_mode_restarts_the_core(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)
    daemon.handle(join_request())
    daemon.handle(console_request())

    daemon.handle(join_request(network_secret="other"))
    daemon.handle(console_request(is_secure_mode=False))

    assert len(supervisor.commands) == 4
    assert daemon.console()["is_secure_mode"] is False


def test_leaving_takes_the_network_and_the_console_away(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)
    daemon.handle(join_request())
    daemon.handle(console_request())

    assert daemon.handle({"verb": "leave", "network_name": "home"})["networks"] == []
    assert daemon.handle({"verb": "leave_console"})["console"] is None
    assert supervisor.commands[-1] is None
    assert supervisor.is_running is False


def test_leaving_what_is_not_there_restarts_nothing(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)

    daemon.handle({"verb": "leave", "network_name": "home"})
    daemon.handle({"verb": "leave_console"})

    assert supervisor.commands == []


# --- the core's command ---


def test_nothing_configured_runs_no_core(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path)

    assert daemon.core_command() is None


def test_manual_networks_run_the_core_on_their_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("ET_NETWORK_NAME", "stray")
    monkeypatch.setenv("PATH", "/usr/bin")
    daemon, _supervisor = make_daemon(tmp_path)
    daemon.handle(join_request())

    argv, env = daemon.core_command()

    assert argv == [
        CORE,
        "--rpc-portal",
        CLIENT_EASYTIER_RPC_PORTAL,
        "--console-log-level",
        "warn",
        "--config-dir",
        str(tmp_path / "state" / "networks"),
    ]
    assert "ET_NETWORK_NAME" not in env
    assert "ET_CONFIG_SERVER" not in env
    assert env["PATH"] == "/usr/bin"


def test_a_console_reaches_the_core_as_its_arguments(tmp_path, monkeypatch):
    monkeypatch.setenv("ET_CONFIG_SERVER", "tcp://stray.example:1/etk_stray")
    monkeypatch.setenv("ET_SECURE_MODE", "false")
    daemon, _supervisor = make_daemon(tmp_path)
    daemon.handle(console_request())

    argv, env = daemon.core_command()

    assert argv == [
        CORE,
        "--rpc-portal",
        CLIENT_EASYTIER_RPC_PORTAL,
        "--console-log-level",
        "warn",
        "--config-server",
        CONSOLE,
        "--secure-mode=true",
    ]
    assert not [key for key in env if key.startswith("ET_")]


def test_a_console_and_a_network_run_one_core_with_both(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path)
    daemon.handle(join_request())
    daemon.handle(console_request(is_secure_mode=False))

    argv, env = daemon.core_command()

    assert argv[-4:] == [
        "--config-dir",
        str(tmp_path / "state" / "networks"),
        "--config-server",
        CONSOLE,
    ]
    assert "--secure-mode=true" not in argv
    assert not [key for key in env if key.startswith("ET_")]


# --- persistence ---


def test_a_restart_restores_what_the_directory_holds(tmp_path):
    first, _supervisor = make_daemon(tmp_path)
    first.handle(join_request())
    first.handle(join_request(network_name="office"))
    first.handle(console_request())

    second, supervisor = make_daemon(tmp_path)
    second.restore()

    assert second.networks() == ["home", "office"]
    assert second.console() == {"config_server": CONSOLE, "is_secure_mode": True}
    (command,) = supervisor.commands
    assert command is not None


def test_a_restore_with_nothing_runs_nothing_and_makes_the_directory(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)

    daemon.restore()

    assert (tmp_path / "state" / "networks").is_dir()
    assert supervisor.commands == [None]


def test_a_console_file_the_daemon_did_not_write_is_no_console(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "console.json").write_text(
        json.dumps({"config_server": "tcp://h:1/a b"})
    )

    assert daemon.console() is None
    assert daemon.core_command() is None


def test_the_console_file_is_root_alone(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path)
    daemon.handle(console_request())

    path = tmp_path / "state" / "console.json"
    assert os.stat(path).st_mode & 0o777 == 0o600


# --- what an answer carries ---


def test_no_answer_carries_a_secret_or_a_consoles_address(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path)
    answers = [
        daemon.handle(join_request()),
        daemon.handle(console_request()),
        daemon.handle({"verb": "status"}),
    ]

    words = json.dumps(answers)
    assert "s3cret" not in words and "etk_abc123" not in words  # scan: allow
    assert answers[-1]["console"] == {
        "digest": console_digest(CONSOLE),
        "is_secure_mode": True,
    }


def test_a_write_that_fails_is_a_typed_refusal(tmp_path, monkeypatch):
    daemon, supervisor = make_daemon(tmp_path)

    def refuse(*_args, **_kwargs):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr("neutrino_client.core.files.write_text", refuse)

    assert daemon.handle(join_request()) == {
        "code": "overlay_restart_failed",
        "params": {"detail": "Permission denied"},
    }
    assert supervisor.commands == []


# --- the NetBird service ---


def test_netbird_on_keeps_its_file_and_starts_the_service(tmp_path):
    switches = []
    daemon, _supervisor = make_daemon(tmp_path, switches=switches)

    answer = daemon.handle({"verb": "netbird_on"})

    assert answer["is_netbird_on"] is True
    assert switches == [True]
    assert os.stat(tmp_path / "state" / "netbird_in_use").st_mode & 0o777 == 0o600


def test_netbird_off_removes_the_file_and_stops_the_service(tmp_path):
    switches = []
    daemon, _supervisor = make_daemon(tmp_path, switches=switches)
    daemon.handle({"verb": "netbird_on"})

    answer = daemon.handle({"verb": "netbird_off"})

    assert answer["is_netbird_on"] is False
    assert switches == [True, False]
    assert not (tmp_path / "state" / "netbird_in_use").exists()


@pytest.mark.parametrize("is_in_use", [True, False])
def test_a_restart_starts_or_stops_the_service_as_its_file_says(tmp_path, is_in_use):
    first, _supervisor = make_daemon(tmp_path, switches=[])
    first.restore()
    if is_in_use:
        first.handle({"verb": "netbird_on"})
    switches = []
    second, _supervisor = make_daemon(tmp_path, switches=switches)

    second.restore()

    assert switches == [is_in_use]


def test_a_service_that_does_not_start_is_refused_with_its_words(tmp_path):
    def fail(is_on):
        raise OSError("systemctl start: unit failed")

    daemon = EasytierDaemon(
        state_dir=str(tmp_path / "state"),
        core_path=CORE,
        log=discard,
        switch_netbird=fail,
    )

    answer = daemon.handle({"verb": "netbird_on"})

    assert answer["code"] == "overlay_restart_failed"
