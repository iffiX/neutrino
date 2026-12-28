"""Port forwards: what a forward may hold, the ssh it runs, and how it is watched.

A forward's ssh is one argument list with no shell, its local side on
127.0.0.1 alone. A started forward whose ssh ends fails with a code from the
last line ssh wrote and starts again after 5, 10, 20, 40 and 60 s; Stop ends
it and every wait. A local port held before the start fails it with no ssh
run. A forward whose machine or jump host goes is stopped, its process ended,
and its Start refused; the way back starts nothing. A forward the client
starts with waits for its way. On Linux the ssh a crashed resident started
ends with it.
"""

import functools
import getpass
import http.server
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import textwrap
import threading
import time
import urllib.request

import pytest

from neutrino_client.services.ssh_forward import (
    SSH_FORWARD_OPTIONS,
    SshForwardSupervisor,
    exit_refusal,
    forward_command,
    retry_wait,
    ssh_forward_refusal,
    ssh_forward_target,
)

FORWARD = {
    "name": "jupyter",
    "local_port": 8888,
    "target_host": "127.0.0.1",
    "target_port": 8888,
    "via_kind": "machine",
    "via_hub_id": "h1",
    "via_device_id": "d1",
    "via_account": "alice",
    "via_jump": "",
    "is_autostart": False,
}
MACHINE = {"hub_id": "h1", "device_id": "d1", "host": "lab", "accounts": ["alice"]}
JUMP = {"name": "login", "via_hub_id": "h1", "via_device_id": "d1"}
THROUGH_JUMP = dict(
    FORWARD,
    name="grafana",
    local_port=3000,
    target_host="10.8.0.21",
    target_port=3000,
    via_kind="jump",
    via_hub_id="",
    via_device_id="",
    via_account="",
    via_jump="login",
)


class FakeProcess:
    """A started ssh: running until it is ended or told to exit."""

    def __init__(self, argv):
        self.argv = argv
        self.returncode = None
        self.is_terminated = False

    def poll(self):
        return self.returncode

    def exit(self, code: int = 255) -> None:
        self.returncode = code

    def terminate(self) -> None:
        self.is_terminated = True
        self.returncode = -15

    def kill(self) -> None:
        self.returncode = -9

    def wait(self, timeout=None):
        return self.returncode


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def made(tmp_path):
    """A supervisor over fakes: ``(supervisor, launched, clock, free_ports)``."""
    launched = []
    clock = Clock()
    held = set()

    def launch(argv, stderr_path):
        process = FakeProcess(argv)
        process.stderr_path = stderr_path
        launched.append(process)
        return process

    supervisor = SshForwardSupervisor(
        config_path="/home/alice/.ssh/neutrino_config",
        log_dir=str(tmp_path),
        ssh_program=lambda: "/usr/bin/ssh",
        launch=launch,
        is_free=lambda port, is_kept: port not in held,
        clock=clock,
        log=lambda line: None,
    )
    supervisor.set_ways([MACHINE], [JUMP])
    return supervisor, launched, clock, held


def state_of(supervisor, name="jupyter"):
    row = next(row for row in supervisor.rows() if row["name"] == name)
    return row["state"], row["code"], row["params"]


# --- what a forward may hold ---


@pytest.mark.parametrize(
    "change, field",
    [
        ({"name": "bad name"}, "name"),
        ({"local_port": 80}, "local_port"),
        ({"local_port": "8888"}, "local_port"),
        ({"target_host": "a b"}, "target_host"),
        ({"target_host": "alice@host"}, "target_host"),
        ({"target_port": 0}, "target_port"),
        ({"via_kind": "tunnel"}, "via_kind"),
        ({"is_autostart": "yes"}, "is_autostart"),
    ],
)
def test_a_forward_of_a_field_it_does_not_take_is_refused(change, field):
    assert ssh_forward_refusal(dict(FORWARD, **change), []) == {
        "code": "ssh_forward_invalid",
        "params": {"field": field},
    }


def test_a_name_or_a_local_port_another_forward_holds_is_refused():
    assert ssh_forward_refusal(FORWARD, [dict(FORWARD, local_port=9000)]) == {
        "code": "ssh_forward_name_taken",
        "params": {"name": "jupyter"},
    }
    assert ssh_forward_refusal(FORWARD, [dict(FORWARD, name="other")]) == {
        "code": "ssh_forward_port_taken",
        "params": {"port": 8888},
    }
    assert ssh_forward_refusal(FORWARD, [dict(FORWARD, name="o", local_port=1)]) == {}


# --- the ssh it runs ---


def test_the_command_is_one_argument_list_listening_on_the_loopback_alone():
    argv = forward_command(
        "/usr/bin/ssh", "/home/alice/.ssh/neutrino_config", FORWARD, "alice@lab.nt"
    )

    assert argv == [
        "/usr/bin/ssh",
        "-N",
        "-F",
        "/home/alice/.ssh/neutrino_config",
        "-o",
        "ExitOnForwardFailure=yes",
        "-o",
        "ServerAliveInterval=15",
        "-o",
        "ServerAliveCountMax=3",
        "-o",
        "BatchMode=yes",
        "-L",
        "127.0.0.1:8888:127.0.0.1:8888",
        "alice@lab.nt",
    ]
    assert tuple(argv[4:12]) == SSH_FORWARD_OPTIONS


def test_an_ipv6_target_host_is_written_in_brackets():
    argv = forward_command("ssh", "c", dict(FORWARD, target_host="fd00::5"), "t")

    assert argv[-2] == "127.0.0.1:8888:[fd00::5]:8888"


def test_the_target_is_the_account_at_the_machine_or_the_jump_hosts_name():
    assert ssh_forward_target(FORWARD, [MACHINE], []) == ("alice@lab.nt", {})
    assert ssh_forward_target(THROUGH_JUMP, [MACHINE], [JUMP]) == ("login", {})


def test_a_way_gone_names_the_machine_or_the_jump_host():
    gone = {"code": "ssh_forward_via_gone", "params": {}}
    assert ssh_forward_target(FORWARD, [], []) == ("", gone)
    assert ssh_forward_target(dict(FORWARD, via_account="bob"), [MACHINE], []) == (
        "",
        gone,
    )
    assert ssh_forward_target(THROUGH_JUMP, [], [JUMP]) == ("", gone)
    assert ssh_forward_target(THROUGH_JUMP, [MACHINE], []) == (
        "",
        {"code": "ssh_forward_jump_gone", "params": {"name": "login"}},
    )


@pytest.mark.parametrize(
    "line, code, params",
    [
        (
            "bind [127.0.0.1]:8888: Address already in use",
            "ssh_forward_port_in_use",
            {"port": 8888},
        ),
        ("alice@lab.nt: Permission denied (publickey).", "ssh_forward_denied", {}),
        ("Host key verification failed.", "ssh_forward_host_key", {}),
        (
            "kex_exchange_identification: read: Connection reset",
            "ssh_forward_exited",
            {"detail": "kex_exchange_identification: read: Connection reset"},
        ),
    ],
)
def test_the_last_line_ssh_wrote_names_the_failure(line, code, params):
    assert exit_refusal(line, 8888) == {"code": code, "params": params}


def test_the_waits_double_from_5_to_60_seconds_and_hold():
    assert [retry_wait(tries) for tries in range(7)] == [5, 10, 20, 40, 60, 60, 60]


# --- the watching ---


def test_a_new_forward_is_stopped_and_start_runs_its_ssh(made):
    supervisor, launched, _clock, _held = made
    supervisor.keep([FORWARD])

    assert state_of(supervisor) == ("stopped", "", {})
    assert launched == []
    assert supervisor.start_forward("jupyter") == {}
    assert state_of(supervisor) == ("running", "", {})
    assert launched[0].argv[-2:] == ["127.0.0.1:8888:127.0.0.1:8888", "alice@lab.nt"]


def test_an_ended_ssh_fails_and_starts_again_after_each_wait(made):
    supervisor, launched, clock, _held = made
    supervisor.keep([FORWARD])
    supervisor.start_forward("jupyter")

    for count, wait in ((1, 5), (2, 10), (3, 20)):
        with open(launched[-1].stderr_path, "w") as stream:
            stream.write("debug\nkex_exchange_identification: closed\n")
        launched[-1].exit()
        supervisor.turn()
        assert state_of(supervisor) == (
            "failing",
            "ssh_forward_exited",
            {"detail": "kex_exchange_identification: closed"},
        )
        clock.now += wait - 0.5
        supervisor.turn()
        assert len(launched) == count
        clock.now += 0.5
        supervisor.turn()
        assert len(launched) == count + 1
        assert state_of(supervisor) == ("running", "", {})


def test_a_long_run_starts_the_waits_over(made):
    supervisor, launched, clock, _held = made
    supervisor.keep([FORWARD])
    supervisor.start_forward("jupyter")
    for wait in (5, 10):
        launched[-1].exit()
        supervisor.turn()
        clock.now += wait
        supervisor.turn()

    clock.now += 61
    launched[-1].exit()
    supervisor.turn()
    clock.now += 5
    supervisor.turn()

    assert len(launched) == 4


def test_stop_ends_the_ssh_and_every_wait(made):
    supervisor, launched, clock, _held = made
    supervisor.keep([FORWARD])
    supervisor.start_forward("jupyter")
    launched[0].exit()
    supervisor.turn()

    assert supervisor.stop_forward("jupyter") == {}
    clock.now += 120
    supervisor.turn()

    assert state_of(supervisor) == ("stopped", "", {})
    assert len(launched) == 1
    supervisor.start_forward("jupyter")
    supervisor.stop_forward("jupyter")
    assert launched[1].is_terminated


def test_a_local_port_held_fails_with_no_ssh_run(made):
    supervisor, launched, clock, held = made
    held.add(8888)
    supervisor.keep([FORWARD])

    supervisor.start_forward("jupyter")

    assert state_of(supervisor) == (
        "failing",
        "ssh_forward_port_in_use",
        {"port": 8888},
    )
    assert launched == []
    held.clear()
    clock.now += 5
    supervisor.turn()
    assert state_of(supervisor) == ("running", "", {})


def test_no_ssh_program_fails_the_forward(made, tmp_path):
    supervisor = SshForwardSupervisor(
        config_path="c",
        log_dir=str(tmp_path),
        ssh_program=lambda: "",
        launch=lambda argv, path: pytest.fail("no ssh to run"),
        is_free=lambda port, is_kept: True,
        log=lambda line: None,
    )
    supervisor.set_ways([MACHINE], [])
    supervisor.keep([FORWARD])

    supervisor.start_forward("jupyter")

    assert state_of(supervisor) == ("failing", "ssh_forward_ssh_missing", {})


def test_a_machine_gone_stops_the_forward_and_refuses_its_start(made):
    supervisor, launched, _clock, _held = made
    supervisor.keep([FORWARD])
    supervisor.start_forward("jupyter")

    supervisor.set_ways([], [JUMP])

    assert launched[0].is_terminated
    assert state_of(supervisor) == ("stopped", "", {})
    assert supervisor.start_forward("jupyter") == {
        "code": "ssh_forward_via_gone",
        "params": {},
    }


def test_a_machine_back_starts_nothing_until_start(made):
    supervisor, launched, clock, _held = made
    supervisor.keep([FORWARD])
    supervisor.start_forward("jupyter")
    supervisor.set_ways([], [JUMP])

    supervisor.set_ways([MACHINE], [JUMP])
    clock.now += 120
    supervisor.turn()

    assert state_of(supervisor) == ("stopped", "", {})
    assert len(launched) == 1
    assert supervisor.start_forward("jupyter") == {}
    assert len(launched) == 2


def test_a_jump_host_deleted_stops_its_forwards(made):
    supervisor, launched, _clock, _held = made
    supervisor.keep([THROUGH_JUMP])
    supervisor.start_forward("grafana")
    assert launched[0].argv[-1] == "login"

    supervisor.set_ways([MACHINE], [])

    assert launched[0].is_terminated
    assert supervisor.start_forward("grafana") == {
        "code": "ssh_forward_jump_gone",
        "params": {"name": "login"},
    }


def test_a_forward_the_client_starts_with_waits_for_its_way(made):
    supervisor, launched, _clock, _held = made
    supervisor.set_ways([], [])
    supervisor.keep([dict(FORWARD, is_autostart=True), dict(FORWARD, name="other")])

    supervisor.autostart()
    assert launched == []
    supervisor.set_ways([MACHINE], [])

    assert state_of(supervisor) == ("running", "", {})
    assert state_of(supervisor, "other") == ("stopped", "", {})


def test_a_changed_running_forward_starts_again_and_one_taken_out_ends(made):
    supervisor, launched, _clock, _held = made
    supervisor.keep([FORWARD])
    supervisor.start_forward("jupyter")

    supervisor.keep([dict(FORWARD, local_port=8889)])
    assert launched[0].is_terminated
    assert launched[1].argv[-2] == "127.0.0.1:8889:127.0.0.1:8888"

    supervisor.keep([])
    assert launched[1].is_terminated
    assert supervisor.rows() == []


def test_the_shutdown_ends_every_process(made):
    supervisor, launched, _clock, _held = made
    supervisor.keep([FORWARD, THROUGH_JUMP])
    supervisor.start_forward("jupyter")
    supervisor.start_forward("grafana")

    assert supervisor.stop() == 2
    assert all(process.is_terminated for process in launched)


def test_the_watching_thread_acts_on_a_press_before_it_returns(tmp_path):
    launched = []
    supervisor = SshForwardSupervisor(
        config_path="c",
        log_dir=str(tmp_path),
        ssh_program=lambda: "ssh",
        launch=lambda argv, path: launched.append(FakeProcess(argv)) or launched[-1],
        is_free=lambda port, is_kept: True,
        log=lambda line: None,
    )
    supervisor.start()
    try:
        supervisor.set_ways([MACHINE], [])
        supervisor.keep([FORWARD])
        supervisor.start_forward("jupyter")
        assert state_of(supervisor) == ("running", "", {})
    finally:
        assert supervisor.stop() == 1


# --- a crashed resident leaves no ssh behind ---

CHILD_SCRIPT = textwrap.dedent("""
    import json, sys, time
    from neutrino_client.platforms.linux import LinuxPlatform
    from neutrino_client.services.ssh_forward import SshForwardSupervisor

    forward, machine, log_dir, program = json.loads(sys.argv[1])
    platform = LinuxPlatform()
    supervisor = SshForwardSupervisor(
        config_path="unused",
        log_dir=log_dir,
        ssh_program=lambda: program,
        is_free=lambda port, is_kept: True,
        start_options=platform.child_start_options(),
        log=lambda line: None,
    )
    supervisor.start()
    supervisor.set_ways([machine], [])
    supervisor.keep([forward])
    supervisor.start_forward(forward["name"])
    print("started", flush=True)
    time.sleep(60)
    """)


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux alone")
def test_the_ssh_a_killed_resident_started_ends_with_it(tmp_path):
    pid_file = tmp_path / "child.pid"
    program = tmp_path / "ssh"
    program.write_text(
        f'#!/bin/sh\necho $$ > "{pid_file}"\nexec sleep 60\n', encoding="utf-8"
    )
    program.chmod(0o755)
    package_root = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    resident = subprocess.Popen(
        [
            sys.executable,
            "-c",
            CHILD_SCRIPT,
            json.dumps([FORWARD, MACHINE, str(tmp_path), str(program)]),
        ],
        stdout=subprocess.PIPE,
        cwd=package_root,
    )
    try:
        assert resident.stdout.readline().strip() == b"started"
        deadline = time.monotonic() + 10
        while not pid_file.exists() or not pid_file.read_text().strip():
            assert time.monotonic() < deadline
            time.sleep(0.05)
        child = int(pid_file.read_text().strip())
        os.kill(child, 0)

        resident.send_signal(signal.SIGKILL)
        resident.wait(timeout=10)

        deadline = time.monotonic() + 10
        while _is_alive(child):
            assert (
                time.monotonic() < deadline
            ), "the forward's ssh outlived the resident"
            time.sleep(0.05)
    finally:
        if resident.poll() is None:
            resident.kill()


def _is_alive(pid: int) -> bool:
    """Whether a process runs and is no zombie."""
    try:
        with open(f"/proc/{pid}/stat", encoding="ascii") as stream:
            return stream.read().split(") ")[-1][:1] != "Z"
    except OSError:
        return False


# --- end to end, through the agent's own SSH server ---

SERVER_ENV = "NEUTRINO_SSH_SERVER_BIN"
WAIT_S = 20
PAGE = b"through the forward\n"
END_TO_END = pytest.mark.skipif(
    not os.environ.get(SERVER_ENV)
    or not shutil.which("ssh")
    or not shutil.which("ssh-keygen")
    or os.name == "nt",
    reason=f"{SERVER_ENV}, ssh and ssh-keygen are needed",
)


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def wait_for(check, what: str):
    deadline = time.monotonic() + WAIT_S
    while True:
        outcome = check()
        if outcome:
            return outcome
        assert time.monotonic() < deadline, f"{what} within {WAIT_S} s"
        time.sleep(0.1)


def answers(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def fetched(port: int):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"http://127.0.0.1:{port}/page.txt", timeout=2) as reply:
            return reply.read()
    except OSError:
        return None


@pytest.fixture
def ssh_server(tmp_path, monkeypatch):
    """The SSH server on the loopback: ``(port, config path)``."""
    home = tmp_path / "forward_home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    key = tmp_path / "key"
    subprocess.run(
        ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)],
        check=True,
        stdin=subprocess.DEVNULL,
    )
    binary = os.environ[SERVER_ENV]
    host_key = tmp_path / "host_key"
    host_public = subprocess.run(
        [binary, "-make-host-key", str(host_key)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    port = free_port()
    server = subprocess.Popen(
        [
            binary,
            "-listen",
            f"127.0.0.1:{port}",
            "-host-key",
            str(host_key),
            "-authorized-key",
            str(key) + ".pub",
            "-shell",
            "/bin/sh",
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_for(lambda: answers(port), "the SSH server listens")
        known_hosts = tmp_path / "known_hosts"
        known_hosts.write_text(f"lab.nt {host_public}\n", encoding="utf-8")
        config = tmp_path / "neutrino_config"
        config.write_text(
            "Host lab.nt\n"
            "    HostName 127.0.0.1\n"
            f"    Port {port}\n"
            f'    IdentityFile "{key}"\n'
            "    IdentitiesOnly yes\n"
            "    HostKeyAlias lab.nt\n"
            f'    UserKnownHostsFile "{known_hosts}"\n'
            "    GlobalKnownHostsFile /dev/null\n"
            "    StrictHostKeyChecking yes\n",
            encoding="utf-8",
        )
        yield port, str(config)
    finally:
        server.terminate()
        server.wait(timeout=10)


@pytest.fixture
def web_port(tmp_path):
    """A small web server on the loopback, serving page.txt."""
    folder = tmp_path / "web"
    folder.mkdir()
    (folder / "page.txt").write_bytes(PAGE)
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(folder)
    )
    handler.log_message = lambda *args: None
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_address[1]
    finally:
        server.shutdown()
        server.server_close()


@END_TO_END
def test_a_forward_through_the_agents_ssh_server_reaches_a_web_server(
    tmp_path, ssh_server, web_port
):
    _ssh_port, config = ssh_server
    account = getpass.getuser()
    local_port = free_port()
    # The system's ssh, by a script under the temporary folder, which the
    # suite's guard lets a test start.
    program = tmp_path / "bin" / "ssh"
    program.parent.mkdir()
    program.write_text(f'#!/bin/sh\nexec "{shutil.which("ssh")}" "$@"\n')
    program.chmod(0o755)
    supervisor = SshForwardSupervisor(
        config_path=config,
        log_dir=str(tmp_path / "log"),
        ssh_program=lambda: str(program),
        log=lambda line: None,
    )
    supervisor.start()
    try:
        supervisor.set_ways(
            [{"hub_id": "h1", "device_id": "d1", "host": "lab", "accounts": [account]}],
            [],
        )
        supervisor.keep(
            [
                {
                    "name": "web",
                    "local_port": local_port,
                    "target_host": "127.0.0.1",
                    "target_port": web_port,
                    "via_kind": "machine",
                    "via_hub_id": "h1",
                    "via_device_id": "d1",
                    "via_account": account,
                    "via_jump": "",
                    "is_autostart": False,
                }
            ]
        )
        assert supervisor.start_forward("web") == {}

        page = wait_for(lambda: fetched(local_port), "a fetch through the forward")
        assert page == PAGE
        assert supervisor.rows()[0]["state"] == "running"

        supervisor.stop_forward("web")
        wait_for(lambda: not answers(local_port), "the local port closes")
    finally:
        supervisor.stop()
