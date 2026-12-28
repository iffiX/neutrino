"""The client daemon's state and the requests that change it.

A recording supervisor stands in for the core. Pinned here: who is
answered, ``status``, ``hold`` and ``holder`` to anyone and every other
verb to the holding process alone, ``client_not_holder`` otherwise with
nothing changed; every refusal the daemon answers and with which code, what
a join writes and with which mode, that the state directory alone is what a
restart reads back, the core's argument vector and environment for each
kind of state (never a core with nothing configured, a console as
``--config-server``, a manual network only through its directory, no
inherited ``ET_`` variable), that an unchanged join restarts nothing, that
a join takes a route of a /8 or longer and writes nothing for a broader
one, that
each start or stop of the core is followed by the restore of the routes to
this machine's networks, and that no answer carries a secret or a
console's address. The other parts: each of NetBird's and Tailscale's verbs
reaches its engine's root half and no other, a ``*_routes`` naming a
default route, too many networks or a value of another type reaches
nothing, an engine this install does not carry is ``bundle_missing``, a
start sweeps the mount's credentials and restores both engines, ``mount``
and ``unmount`` reach the mount with the holder, ``files_up`` and
``files_down`` the adapter, and ``easytier_status`` the reader.
"""

import json
import os

import pytest
from hypothesis import HealthCheck, given, settings, strategies

from neutrino_client.constants import CLIENT_EASYTIER_RPC_PORTAL
from neutrino_client.core.client_daemon import ClientDaemon, console_digest
from neutrino_client.core.easytier_supervisor import start_core_process
from tests.conftest import FakeProcessWatches, discard

SECRET = 's3cret "quoted"'  # scan: allow
CONSOLE = "tcp://et-web.console.easytier.net:22020/etk_abc123"  # scan: allow
CORE = "/opt/neutrino/client/easytier/easytier-core"
# The client that holds the machine, as the daemon's socket reads it.
HOLDER = {"account": "lab", "pid": 4100, "uid": 1000}
NOT_HOLDER = {"code": "client_not_holder", "params": {}}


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


def make_daemon(tmp_path, core_path=CORE, **parts):
    """A daemon the client ``HOLDER`` holds, with its recording supervisor."""
    supervisor = RecordingSupervisor()
    parts.setdefault("log", discard)
    parts.setdefault("watch_process", FakeProcessWatches())
    daemon = ClientDaemon(
        state_dir=str(tmp_path / "state"),
        core_path=core_path,
        supervisor=supervisor,
        **parts,
    )
    supervisor.daemon = daemon
    assert daemon.handle({"verb": "hold"}, peer=HOLDER)["is_holder"] is True
    return daemon, supervisor


def ask(daemon, request):
    """One request from the holding client."""
    return daemon.handle(request, peer=HOLDER)


# The upper half of the IPv4 addresses, as a route.
HIGH_HALF = "128.0.0.0/1"  # scan: allow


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


class RecordingEngine:
    """Stands in for an engine's root half: records each step it is asked."""

    def __init__(self, *, is_in_use=False, refusal=None, error=None):
        self.is_in_use = is_in_use
        self.steps = []
        self._refusal = refusal
        self._error = error

    def restore(self):
        self._step("restore", None)

    def on(self, request):
        return self._step("on", request)

    def off(self, request):
        return self._step("off", request)

    def routes(self, request):
        return self._step("routes", request)

    def status(self):
        self._step("status", None)
        return {"engine": {"is_read": True}}

    def _step(self, name, request):
        self.steps.append((name, request))
        if self._error is not None:
            raise self._error
        return self._refusal


class RecordingPart:
    """Stands in for the mount, the files adapter or the status reader."""

    def __init__(self, refusal=None):
        self.calls = []
        self._refusal = refusal

    def sweep(self):
        self.calls.append(("sweep",))

    def mount(self, request, holder):
        self.calls.append(("mount", request, holder))
        return self._refusal

    def unmount(self, request, holder):
        self.calls.append(("unmount", request, holder))
        return self._refusal

    def up(self, request):
        self.calls.append(("up", request))
        return {"is_up": True, "port": request["port"]}

    def down(self):
        self.calls.append(("down",))
        return {"is_up": False, "port": 0}

    def read(self, request):
        self.calls.append(("read", request))
        return {"easytier": {"is_read": True, "is_instance_missing": False, "rows": []}}


# The requests only the holder is answered, one of each verb.
HOLDER_REQUESTS = [
    join_request(),
    console_request(),
    {"verb": "leave", "network_name": "home"},
    {"verb": "leave_console"},
    {"verb": "easytier_status", "table": "peer", "instance": "home"},
    {"verb": "netbird_on", "management_url": "https://nb.example", "setup_key": "k"},
    {"verb": "netbird_off"},
    {"verb": "netbird_routes", "is_routes_accepted": True, "local_networks": []},
    {"verb": "netbird_status"},
    {"verb": "tailscale_on", "tailnet": "", "hostname": "box", "auth_key": ""},
    {"verb": "tailscale_off"},
    {"verb": "tailscale_routes", "is_routes_accepted": True, "local_networks": []},
    {"verb": "tailscale_status"},
    {"verb": "mount", "share": "lab", "port": 1445, "location": "/home/lab/remote"},
    {"verb": "unmount", "location": "/home/lab/remote"},
    {"verb": "files_up", "port": 1500, "user": "u", "password": "p"},
    {"verb": "files_down"},
    {"verb": "delete"},
]


def make_full_daemon(tmp_path, **parts):
    """A held daemon with a recorder for every part, and the recorders by name."""
    recorders = {
        "netbird": RecordingEngine(),
        "tailscale": RecordingEngine(),
        "share_mount": RecordingPart(),
        "files_adapter": RecordingPart(),
        "easytier_status": RecordingPart(),
    }
    recorders.update(parts)
    daemon, supervisor = make_daemon(tmp_path, **recorders)
    return daemon, supervisor, recorders


def _recorded(recorders) -> list:
    """Everything every recorder was asked."""
    return [
        call
        for recorder in recorders.values()
        for call in getattr(recorder, "steps", None) or getattr(recorder, "calls", [])
    ]


# --- who is answered ---


@pytest.mark.parametrize("request_", HOLDER_REQUESTS, ids=lambda r: r["verb"])
@pytest.mark.parametrize(
    "peer",
    [
        None,
        {"account": "lab", "pid": 4200, "uid": 1000},
        {"account": "second", "pid": 4100, "uid": 1001},
        {"account": "root", "pid": 1, "uid": 0},
        {"account": "lab"},
    ],
    ids=["unread", "same_account", "other_account", "root", "no_pid"],
)
def test_a_process_that_does_not_hold_the_machine_is_refused(tmp_path, request_, peer):
    daemon, supervisor, recorders = make_full_daemon(tmp_path)

    assert daemon.handle(request_, peer=peer) == NOT_HOLDER
    assert supervisor.commands == [] and _recorded(recorders) == []
    assert daemon.networks() == [] and daemon.console() is None


@pytest.mark.parametrize("request_", HOLDER_REQUESTS, ids=lambda r: r["verb"])
def test_nobody_is_answered_while_no_client_holds(tmp_path, request_):
    supervisor = RecordingSupervisor()
    daemon = ClientDaemon(
        state_dir=str(tmp_path / "state"),
        core_path=CORE,
        supervisor=supervisor,
        log=discard,
        watch_process=FakeProcessWatches(),
    )
    supervisor.daemon = daemon

    assert daemon.handle(request_, peer=HOLDER) == NOT_HOLDER
    assert supervisor.commands == [] and daemon.networks() == []


def test_a_program_that_is_not_the_installed_client_is_answered_nothing(tmp_path):
    supervisor = RecordingSupervisor()
    daemon = ClientDaemon(
        state_dir=str(tmp_path / "state"),
        core_path=CORE,
        supervisor=supervisor,
        log=discard,
        watch_process=FakeProcessWatches(foreign={4100}),
    )
    supervisor.daemon = daemon

    assert daemon.handle({"verb": "hold"}, peer=HOLDER) == {
        "code": "client_binary_invalid",
        "params": {},
    }
    assert daemon.handle(join_request(), peer=HOLDER) == NOT_HOLDER
    assert supervisor.commands == []


def test_a_holder_that_ended_is_answered_nothing(tmp_path):
    watches = FakeProcessWatches()
    daemon, supervisor = make_daemon(tmp_path, watch_process=watches)
    watches.ended.add(HOLDER["pid"])

    assert ask(daemon, join_request()) == NOT_HOLDER
    assert supervisor.commands == [] and daemon.is_held() is False


def test_the_status_is_answered_to_anyone(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path)
    ask(daemon, join_request())

    for peer in (None, {"account": "second", "pid": 5200, "uid": 1001}):
        assert daemon.handle({"verb": "status"}, peer=peer) == {
            "networks": ["home"],
            "console": None,
            "is_running": True,
            "is_netbird_on": False,
        }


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
        (join_request(routes=["::/0"]), "overlay_request_invalid"),
        (join_request(routes=["0.0.0.0/1"]), "overlay_request_invalid"),
        (join_request(routes=[HIGH_HALF]), "overlay_request_invalid"),
        (join_request(routes=["10.0.0.0/7"]), "overlay_request_invalid"),
        (
            join_request(routes=["10.80.0.0/24", "0.0.0.0/1"]),
            "overlay_request_invalid",
        ),
        (join_request(routes=["fd00::/64"]), "overlay_request_invalid"),
        (join_request(routes=[7]), "overlay_request_invalid"),
        ({"verb": "leave", "network_name": "a/b"}, "overlay_network_invalid"),
    ],
)
def test_every_refusal_is_typed_and_changes_nothing(tmp_path, request_, code):
    daemon, supervisor = make_daemon(tmp_path)

    answer = ask(daemon, request_)

    assert answer["code"] == code
    assert supervisor.commands == []
    assert daemon.networks() == [] and daemon.console() is None


def test_an_install_without_the_core_refuses_a_join(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path, core_path="")

    assert ask(daemon, join_request()) == {
        "code": "bundle_missing",
        "params": {"binary": "easytier-core"},
    }
    assert ask(daemon, console_request())["code"] == "bundle_missing"


def test_a_second_console_is_another_network(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)
    ask(daemon, console_request())

    answer = ask(daemon, console_request(config_server="tcp://o.example:1/etk_o"))

    assert answer["code"] == "overlay_other_network"
    assert daemon.console()["config_server"] == CONSOLE
    assert len(supervisor.commands) == 1


# --- joining and leaving ---


def test_a_join_writes_the_networks_file_for_root_alone(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)

    answer = ask(daemon, join_request())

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
    ask(daemon, join_request())
    path = tmp_path / "state" / "networks" / "home.toml"
    assert "routes = []" in path.read_text().splitlines()

    ask(daemon, join_request(routes=["10.80.0.0/24"]))

    assert 'routes = ["10.80.0.0/24"]' in path.read_text().splitlines()
    assert len(supervisor.commands) == 2


def test_a_join_takes_routes_from_a_slash_eight_down(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path)
    routes = ["10.0.0.0/8", "172.16.0.0/12", "192.168.7.0/24"]

    answer = ask(daemon, join_request(routes=routes))

    assert "code" not in answer
    path = tmp_path / "state" / "networks" / "home.toml"
    assert (
        'routes = ["10.0.0.0/8", "172.16.0.0/12", "192.168.7.0/24"]'
        in path.read_text().splitlines()
    )


def test_a_join_naming_many_routes_writes_them_all(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path)
    routes = [f"10.{index // 256}.{index % 256}.0/24" for index in range(1000)]

    answer = ask(daemon, join_request(routes=routes))

    assert "code" not in answer
    path = tmp_path / "state" / "networks" / "home.toml"
    assert '"10.3.231.0/24"' in path.read_text()


@pytest.mark.parametrize("route", ["10.0.0.0/7", "0.0.0.0/1", HIGH_HALF])
def test_a_join_with_a_route_broader_than_a_slash_eight_writes_nothing(tmp_path, route):
    daemon, supervisor = make_daemon(tmp_path)
    ask(daemon, join_request(routes=["10.80.0.0/24"]))
    path = tmp_path / "state" / "networks" / "home.toml"
    before = path.read_text()
    commands = len(supervisor.commands)

    answer = ask(daemon, join_request(routes=["10.80.0.0/24", route]))

    assert answer == {"code": "overlay_request_invalid", "params": {}}
    assert path.read_text() == before
    assert len(supervisor.commands) == commands


def test_each_start_of_the_core_restores_the_routes_and_logs_each(tmp_path):
    lines = []
    restores = []
    made = {}

    def restore_routes():
        restores.append(len(made["supervisor"].commands))
        return ["192.168.1.0/24 on en0"]

    daemon, made["supervisor"] = make_daemon(
        tmp_path, log=lines.append, restore_routes=restore_routes
    )

    ask(daemon, join_request())
    ask(daemon, join_request())
    ask(daemon, {"verb": "leave", "network_name": "home"})

    assert restores == [1, 2]
    assert lines.count("restored the route to 192.168.1.0/24 on en0") == 2


def test_an_unchanged_join_restarts_nothing(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)
    ask(daemon, join_request())
    ask(daemon, console_request())

    ask(daemon, join_request())
    ask(daemon, console_request())

    assert len(supervisor.commands) == 2


def test_a_changed_secret_or_secure_mode_restarts_the_core(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)
    ask(daemon, join_request())
    ask(daemon, console_request())

    ask(daemon, join_request(network_secret="other"))
    ask(daemon, console_request(is_secure_mode=False))

    assert len(supervisor.commands) == 4
    assert daemon.console()["is_secure_mode"] is False


def test_leaving_takes_the_network_and_the_console_away(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)
    ask(daemon, join_request())
    ask(daemon, console_request())

    assert ask(daemon, {"verb": "leave", "network_name": "home"})["networks"] == []
    assert ask(daemon, {"verb": "leave_console"})["console"] is None
    assert supervisor.commands[-1] is None
    assert supervisor.is_running is False


def test_leaving_what_is_not_there_restarts_nothing(tmp_path):
    daemon, supervisor = make_daemon(tmp_path)

    ask(daemon, {"verb": "leave", "network_name": "home"})
    ask(daemon, {"verb": "leave_console"})

    assert supervisor.commands == []


# --- the core's command ---


def test_nothing_configured_runs_no_core(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path)

    assert daemon.core_command() is None


def test_manual_networks_run_the_core_on_their_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("ET_NETWORK_NAME", "stray")
    monkeypatch.setenv("PATH", "/usr/bin")
    daemon, _supervisor = make_daemon(tmp_path)
    ask(daemon, join_request())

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


def test_a_consoles_address_reaches_the_core_in_its_environment_alone(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("ET_CONFIG_SERVER", "tcp://stray.example:1/etk_stray")
    monkeypatch.setenv("ET_SECURE_MODE", "false")
    daemon, _supervisor = make_daemon(tmp_path)
    ask(daemon, console_request())

    argv, env = daemon.core_command()

    assert argv == [
        CORE,
        "--rpc-portal",
        CLIENT_EASYTIER_RPC_PORTAL,
        "--console-log-level",
        "warn",
        "--secure-mode=true",
    ]
    assert not [part for part in argv if CONSOLE.rsplit("/", 1)[-1] in part]
    assert [key for key in env if key.startswith("ET_")] == ["ET_CONFIG_SERVER"]
    assert env["ET_CONFIG_SERVER"] == CONSOLE


@pytest.mark.skipif(os.name == "nt", reason="the stand-in core is a shell script")
def test_the_started_core_has_the_token_in_its_environment_and_no_line_names_it(
    tmp_path,
):
    core = tmp_path / "easytier-core"
    core.write_text('#!/bin/sh\necho "args: $*"\necho "server: $ET_CONFIG_SERVER"\n')
    core.chmod(0o755)
    lines = []
    daemon, _supervisor = make_daemon(tmp_path, core_path=str(core), log=lines.append)
    ask(daemon, console_request())
    status = ask(daemon, {"verb": "status"})

    process = start_core_process(*daemon.core_command())
    output, _ = process.communicate(timeout=10)
    token = CONSOLE.rsplit("/", 1)[-1]

    assert output.decode().splitlines() == [
        f"args: --rpc-portal {CLIENT_EASYTIER_RPC_PORTAL} --console-log-level warn"
        " --secure-mode=true",
        f"server: {CONSOLE}",
    ]
    assert lines and not [line for line in lines if token in line]
    assert token not in json.dumps(status)


def test_a_console_and_a_network_run_one_core_with_both(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path)
    ask(daemon, join_request())
    ask(daemon, console_request(is_secure_mode=False))

    argv, env = daemon.core_command()

    assert argv[-2:] == [
        "--config-dir",
        str(tmp_path / "state" / "networks"),
    ]
    assert "--secure-mode=true" not in argv
    assert [key for key in env if key.startswith("ET_")] == ["ET_CONFIG_SERVER"]
    assert env["ET_CONFIG_SERVER"] == CONSOLE


# --- persistence ---


def test_a_restart_restores_what_the_directory_holds(tmp_path):
    first, _supervisor = make_daemon(tmp_path)
    ask(first, join_request())
    ask(first, join_request(network_name="office"))
    ask(first, console_request())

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
    ask(daemon, console_request())

    path = tmp_path / "state" / "console.json"
    assert os.stat(path).st_mode & 0o777 == 0o600


# --- what an answer carries ---


def test_no_answer_carries_a_secret_or_a_consoles_address(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path)
    answers = [
        ask(daemon, join_request()),
        ask(daemon, console_request()),
        ask(daemon, {"verb": "status"}),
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

    assert ask(daemon, join_request()) == {
        "code": "overlay_restart_failed",
        "params": {"detail": "Permission denied"},
    }
    assert supervisor.commands == []


# --- NetBird and Tailscale ---


@pytest.mark.parametrize("name", ["netbird", "tailscale"])
def test_each_verb_of_an_engine_reaches_its_root_half_and_no_other(tmp_path, name):
    daemon, _supervisor, recorders = make_full_daemon(tmp_path)
    on = {"verb": f"{name}_on", "hostname": "box"}
    routes = {
        "verb": f"{name}_routes",
        "is_routes_accepted": False,
        "local_networks": ["192.168.1.0/24", "fd00::/64"],
    }

    answers = [
        ask(daemon, on),
        ask(daemon, routes),
        ask(daemon, {"verb": f"{name}_status"}),
        ask(daemon, {"verb": f"{name}_off"}),
    ]

    other = "tailscale" if name == "netbird" else "netbird"
    assert recorders[name].steps == [
        ("on", on),
        ("routes", routes),
        ("status", None),
        ("off", {"verb": f"{name}_off"}),
    ]
    assert recorders[other].steps == []
    assert answers[2] == {"engine": {"is_read": True}}
    assert [sorted(answer) for answer in (answers[0], answers[1], answers[3])] == [
        ["console", "is_netbird_on", "is_running", "networks"]
    ] * 3


@pytest.mark.parametrize("name", ["netbird", "tailscale"])
@pytest.mark.parametrize(
    "changes",
    [
        {"local_networks": ["0.0.0.0/0"]},
        {"local_networks": ["::/0"]},
        {"local_networks": ["not a network"]},
        {"local_networks": [7]},
        {"local_networks": "192.168.1.0/24"},
        {"is_routes_accepted": "yes"},
        {"is_routes_accepted": 1},
    ],
)
def test_routes_out_of_bounds_reach_no_engine(tmp_path, name, changes):
    daemon, _supervisor, recorders = make_full_daemon(tmp_path)
    request = {"verb": f"{name}_routes", "is_routes_accepted": True}
    request.update(changes)

    assert ask(daemon, request)["code"] == "overlay_request_invalid"
    assert recorders[name].steps == []


def test_a_routes_request_naming_many_networks_is_accepted(tmp_path):
    daemon, _supervisor, recorders = make_full_daemon(tmp_path)
    networks = [f"10.{index // 256}.{index % 256}.0/24" for index in range(1000)]
    request = {"verb": "netbird_routes", "local_networks": networks}

    assert "code" not in ask(daemon, request)
    assert recorders["netbird"].steps == [("routes", request)]


@pytest.mark.parametrize("name", ["netbird", "tailscale"])
@pytest.mark.parametrize("step", ["on", "off", "routes", "status"])
def test_an_engine_this_install_does_not_carry_is_bundle_missing(tmp_path, name, step):
    daemon, _supervisor = make_daemon(tmp_path)

    assert ask(daemon, {"verb": f"{name}_{step}"}) == {
        "code": "bundle_missing",
        "params": {"binary": name},
    }


def test_an_engines_refusal_is_the_answer(tmp_path):
    refusal = {"code": "overlay_other_network", "params": {}}
    daemon, _supervisor, _recorders = make_full_daemon(
        tmp_path, netbird=RecordingEngine(refusal=refusal)
    )

    assert ask(daemon, {"verb": "netbird_on"}) == refusal


def test_an_engine_whose_service_does_not_start_is_refused_with_its_words(tmp_path):
    daemon, _supervisor, _recorders = make_full_daemon(
        tmp_path, netbird=RecordingEngine(error=OSError("systemctl start: unit failed"))
    )

    assert ask(daemon, {"verb": "netbird_on"}) == {
        "code": "overlay_restart_failed",
        "params": {"detail": "systemctl start: unit failed"},
    }


@pytest.mark.parametrize("is_in_use", [True, False])
def test_the_status_says_whether_netbird_is_in_use(tmp_path, is_in_use):
    daemon, _supervisor, _recorders = make_full_daemon(
        tmp_path, netbird=RecordingEngine(is_in_use=is_in_use)
    )

    assert daemon.status()["is_netbird_on"] is is_in_use


def test_a_start_sweeps_the_mount_and_restores_both_engines(tmp_path):
    daemon, _supervisor, recorders = make_full_daemon(tmp_path)

    daemon.restore()

    assert recorders["share_mount"].calls == [("sweep",)]
    assert recorders["netbird"].steps == [("restore", None)]
    assert recorders["tailscale"].steps == [("restore", None)]


def test_an_engine_that_does_not_start_leaves_the_other_restored(tmp_path):
    lines = []
    daemon, _supervisor, recorders = make_full_daemon(
        tmp_path,
        log=lines.append,
        netbird=RecordingEngine(error=OSError("unit failed")),
    )

    daemon.restore()

    assert recorders["tailscale"].steps == [("restore", None)]
    assert "could not start NetBird: unit failed" in lines


# --- the mount, the files adapter and EasyTier's tables ---


def test_a_mount_and_an_unmount_reach_the_mount_with_the_holder(tmp_path):
    daemon, _supervisor, recorders = make_full_daemon(tmp_path)
    mount = {"verb": "mount", "share": "lab", "port": 1445, "location": "/home/lab/r"}
    unmount = {"verb": "unmount", "location": "/home/lab/r"}

    assert ask(daemon, mount) == {"is_mounted": True}
    assert ask(daemon, unmount) == {"is_mounted": False}
    assert recorders["share_mount"].calls == [
        ("mount", mount, HOLDER),
        ("unmount", unmount, HOLDER),
    ]


def test_a_mounts_refusal_is_the_answer(tmp_path):
    refusal = {"code": "mountpoint_invalid", "params": {}}
    daemon, _supervisor, _recorders = make_full_daemon(
        tmp_path, share_mount=RecordingPart(refusal)
    )

    assert ask(daemon, {"verb": "mount"}) == refusal
    assert ask(daemon, {"verb": "unmount"}) == refusal


@pytest.mark.parametrize("verb", ["mount", "unmount"])
def test_a_daemon_that_mounts_nothing_refuses_a_mount(tmp_path, verb):
    daemon, _supervisor = make_daemon(tmp_path)

    assert ask(daemon, {"verb": verb}) == {"code": "unsupported_platform", "params": {}}


def test_the_files_verbs_reach_the_adapter(tmp_path):
    daemon, _supervisor, recorders = make_full_daemon(tmp_path)
    up = {"verb": "files_up", "port": 1500, "user": "u", "password": "p"}

    assert ask(daemon, up) == {"is_up": True, "port": 1500}
    assert ask(daemon, {"verb": "files_down"}) == {"is_up": False, "port": 0}
    assert recorders["files_adapter"].calls == [("up", up), ("down",)]


@pytest.mark.parametrize("verb", ["files_up", "files_down"])
def test_a_daemon_without_the_adapter_refuses_the_files_verbs(tmp_path, verb):
    daemon, _supervisor = make_daemon(tmp_path)

    assert ask(daemon, {"verb": verb}) == {
        "code": "files_adapter_unavailable",
        "params": {"detail": "unsupported_platform"},
    }


def test_easytier_status_reaches_the_reader(tmp_path):
    daemon, _supervisor, recorders = make_full_daemon(tmp_path)
    request = {"verb": "easytier_status", "table": "peer", "instance": "home"}

    assert ask(daemon, request)["easytier"]["is_read"] is True
    assert recorders["easytier_status"].calls == [("read", request)]


def test_an_install_without_easytiers_cli_refuses_its_status(tmp_path):
    daemon, _supervisor = make_daemon(tmp_path)

    assert ask(daemon, {"verb": "easytier_status", "table": "peer"}) == {
        "code": "bundle_missing",
        "params": {"binary": "easytier-cli"},
    }


# --- any value in any field ---

# A JSON value of any shape, small enough for a test to send many of them.
JSON_VALUES = strategies.recursive(
    strategies.none()
    | strategies.booleans()
    | strategies.integers()
    | strategies.text(max_size=12),
    lambda inner: strategies.lists(inner, max_size=3)
    | strategies.dictionaries(strategies.text(max_size=6), inner, max_size=3),
    max_leaves=6,
)
# The fields the EasyTier verbs read.
EASYTIER_FIELDS = (
    "network_name",
    "network_secret",
    "peer",
    "hostname",
    "routes",
    "config_server",
    "is_secure_mode",
)


@settings(
    database=None,
    deadline=None,
    max_examples=200,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    verb=strategies.sampled_from(
        ("join", "join_console", "leave", "leave_console", "netbird_routes")
    )
    | strategies.text(max_size=8),
    fields=strategies.dictionaries(
        strategies.sampled_from(EASYTIER_FIELDS) | strategies.text(max_size=6),
        JSON_VALUES,
        max_size=5,
    ),
)
def test_a_refused_request_of_any_shape_runs_nothing(tmp_path_factory, verb, fields):
    daemon, supervisor, recorders = make_full_daemon(tmp_path_factory.mktemp("daemon"))

    answer = ask(daemon, {**fields, "verb": verb})

    if "code" in answer:
        assert supervisor.commands == [] and _recorded(recorders) == []
        assert daemon.networks() == [] and daemon.console() is None
