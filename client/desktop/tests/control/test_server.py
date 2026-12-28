"""The control channel end to end: one route table, one person answered.

The socket answers every request of the account the kernel says is this
person, elevated or not; an elevated caller of another account may only ask
the client to quit, and any other account is refused, never guessed. The socket is 0600, a live socket is not
stolen: the resident holds the lock beside its path, so a second instance binds
nothing and removes nothing, a resident whose accept loop is stuck included,
and of two processes racing to start one binds; a socket a crashed resident
left is cleaned and bound; a child of a killed resident keeps no lock; a stop
leaves a socket another process bound at the path, and the lock goes with the
resident; a handler exception answers typed without dropping the wire.
"""

import json
import multiprocessing
import os
import signal
import socket
import subprocess
import sys
import time

import pytest

from neutrino_client.control import client, routes
from neutrino_client.control.server import ControlServer
from neutrino_client.exceptions import PlatformUnsupportedError
from tests.conftest import OTHER_USER, SAME_USER, FakeClientPlatform, FakeResident


@pytest.fixture(scope="module")
def control_stack(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("control")
    resident = FakeResident()
    platform = FakeClientPlatform()
    server = ControlServer(
        resident=resident,
        platform=platform,
        log=lambda message: None,
        socket_path=str(tmp / "client.sock"),
    )
    assert server.start()
    assert server.socket_path
    yield server, resident, platform
    server.stop()


@pytest.fixture
def control(control_stack):
    server, resident, platform = control_stack
    FakeResident.__init__(resident, platform=platform)
    FakeClientPlatform.__init__(platform)
    return server, resident, platform


def over_socket(server, method, path, body=None):
    return client.request(
        socket_path=server.socket_path, method=method, path=path, body=body
    )


def test_the_socket_is_the_persons_own(control):
    server, _resident, _platform = control

    assert oct(os.stat(server.socket_path).st_mode & 0o777) == "0o600"


def test_the_same_user_is_answered(control):
    server, _resident, platform = control
    platform.peer = dict(SAME_USER)

    status, state = over_socket(server, "GET", "/api/state")

    assert status == 200
    assert state["hostname"] == "box"
    assert "tok" not in json.dumps(state)


def test_another_account_is_refused_on_every_route(control):
    server, resident, platform = control
    platform.peer = dict(OTHER_USER)

    for method, path, body in (
        ("GET", "/api/state", None),
        ("GET", "/api/fs?path=/srv", None),
        ("POST", "/api/leave", {}),
        ("POST", "/api/services/port", {"id": "svc_tcp", "is_enabled": True}),
        ("POST", "/api/show", {}),
    ):
        status, reply = over_socket(server, method, path, body)
        assert (status, reply["code"]) == (403, "control_peer_refused"), path
    assert resident.service_calls == []
    assert resident.disconnected == []
    assert resident.shows == 0


def test_an_unreadable_peer_is_refused_not_guessed(control):
    server, _resident, platform = control
    platform.peer_error = PlatformUnsupportedError("no peers here")

    status, reply = over_socket(server, "GET", "/api/state")

    assert (status, reply["code"]) == (403, "unsupported_platform")


def test_service_actions_reach_the_resident_with_their_body(control):
    server, resident, _platform = control

    status, state = over_socket(
        server, "POST", "/api/services/port", {"id": "svc_tcp", "is_enabled": True}
    )

    assert status == 200
    assert resident.service_calls == [("port", {"id": "svc_tcp", "is_enabled": True})]
    assert "services" in state


def test_a_garbage_body_acts_on_nothing_and_never_crashes(control):
    server, resident, _platform = control

    connection = client._ControlSocketHttpConnection(server.socket_path, timeout_s=5)
    connection.request(
        "POST",
        "/api/services/ai",
        body=b"not json at all",
        headers={"Content-Type": "application/json"},
    )
    reply = connection.getresponse()
    status = reply.status
    reply.read()
    connection.close()

    assert status == 200
    assert resident.service_calls == [("ai", {})]


def test_a_handler_exception_answers_typed_and_keeps_the_server_answering(control):
    server, resident, _platform = control
    resident.service_error = OSError("a secret-bearing message")

    status, reply = over_socket(
        server, "POST", "/api/services/file", {"action": "mount"}
    )

    assert status == 500
    assert reply == {"code": "client_internal", "params": {"error": "OSError"}}
    assert "secret-bearing" not in json.dumps(reply)

    resident.service_error = None
    status, state = over_socket(server, "GET", "/api/state")
    assert status == 200
    assert state["hostname"] == "box"


def test_the_show_route_answers_the_same_user(control):
    server, resident, _platform = control

    status, reply = over_socket(server, "POST", "/api/show", {})

    assert (status, reply) == (200, {})
    assert resident.shows == 1


def test_a_live_socket_is_not_stolen(control, tmp_path):
    server, resident, platform = control

    second = ControlServer(
        resident=resident,
        platform=platform,
        log=lambda message: None,
        socket_path=server.socket_path,
    )

    assert second.bind() is False
    status, _state = over_socket(server, "GET", "/api/state")
    assert status == 200


def test_a_second_instance_that_starts_and_quits_leaves_the_residents_socket(
    control,
):
    server, resident, platform = control
    held = os.stat(server.socket_path).st_ino

    second = ControlServer(
        resident=FakeResident(),
        platform=FakeClientPlatform(),
        log=lambda message: None,
        socket_path=server.socket_path,
    )
    assert second.start() is False
    second.stop()

    assert os.stat(server.socket_path).st_ino == held
    status, _state = over_socket(server, "GET", "/api/state")
    assert status == 200


def test_a_socket_a_crashed_resident_left_is_cleaned_and_bound(tmp_path):
    path = tmp_path / "client.sock"
    left = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    left.bind(str(path))
    left.close()
    server = ControlServer(
        resident=FakeResident(),
        platform=FakeClientPlatform(),
        log=lambda message: None,
        socket_path=str(path),
    )

    assert server.start()
    status, _state = over_socket(server, "GET", "/api/state")
    server.stop()

    assert status == 200
    assert not path.exists()


def _race_to_bind(path: str, ready, go, results) -> None:
    """One process of the race: bind at the signal, report, then hold a while."""
    server = ControlServer(
        resident=FakeResident(),
        platform=FakeClientPlatform(),
        log=lambda message: None,
        socket_path=path,
    )
    ready.release()
    go.wait()
    results.put(server.bind())
    time.sleep(1)
    server.stop()


def test_of_two_processes_racing_to_start_exactly_one_binds(tmp_path):
    path = str(tmp_path / "client.sock")
    context = multiprocessing.get_context("fork")
    ready = context.Semaphore(0)
    go = context.Event()
    results = context.Queue()
    racers = [
        context.Process(target=_race_to_bind, args=(path, ready, go, results))
        for _ in range(2)
    ]
    for racer in racers:
        racer.start()
    for _ in racers:
        ready.acquire()
    go.set()
    bound = sorted(results.get(timeout=10) for _ in racers)
    for racer in racers:
        racer.join(10)

    assert bound == [False, True]


def _resident_with_a_child(path: str, pids) -> None:
    """A resident that binds, starts a long child sharing every inheritable
    descriptor, reports the child's pid, and waits to be killed."""
    server = ControlServer(
        resident=FakeResident(),
        platform=FakeClientPlatform(),
        log=lambda message: None,
        socket_path=path,
    )
    assert server.bind()
    child = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"], close_fds=False
    )
    pids.put(child.pid)
    time.sleep(60)


def test_a_child_of_a_killed_resident_keeps_no_lock(tmp_path):
    path = str(tmp_path / "client.sock")
    context = multiprocessing.get_context("fork")
    pids = context.Queue()
    resident = context.Process(target=_resident_with_a_child, args=(path, pids))
    resident.start()
    child = pids.get(timeout=10)
    try:
        os.kill(resident.pid, signal.SIGKILL)
        resident.join(10)
        os.kill(child, 0)
        after = ControlServer(
            resident=FakeResident(),
            platform=FakeClientPlatform(),
            log=lambda message: None,
            socket_path=path,
        )

        assert after.start()
        status, _state = over_socket(after, "GET", "/api/state")
        after.stop()
        assert status == 200
    finally:
        os.kill(child, signal.SIGKILL)


def test_a_stop_leaves_a_socket_another_process_bound_at_the_path(tmp_path):
    path = tmp_path / "client.sock"
    first = ControlServer(
        resident=FakeResident(),
        platform=FakeClientPlatform(),
        log=lambda message: None,
        socket_path=str(path),
    )
    assert first.start()
    path.unlink()
    other = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    other.bind(str(path))
    held = os.stat(path).st_ino
    try:
        first.stop()

        assert os.stat(path).st_ino == held
    finally:
        other.close()


def test_a_second_instance_never_takes_the_path_of_a_resident_that_accepts_nothing(
    tmp_path,
):
    """A resident whose accept loop is stuck, its queue full, holds its lock:
    a second instance binds nothing, removes nothing, and leaves the path."""
    path = str(tmp_path / "client.sock")
    resident = ControlServer(
        resident=FakeResident(),
        platform=FakeClientPlatform(),
        log=lambda message: None,
        socket_path=path,
    )
    assert resident.bind()
    held = os.stat(path).st_ino
    queued = []
    try:
        while True:
            pending = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            pending.setblocking(False)
            queued.append(pending)
            try:
                pending.connect(path)
            except BlockingIOError:
                break
        second = ControlServer(
            resident=FakeResident(),
            platform=FakeClientPlatform(),
            log=lambda message: None,
            socket_path=path,
        )

        assert second.bind() is False
        second.stop()
        assert os.stat(path).st_ino == held
    finally:
        for pending in queued:
            pending.close()
        resident.stop()
    assert not os.path.exists(path)


def test_the_lock_goes_with_the_resident_and_the_next_one_binds(tmp_path):
    path = str(tmp_path / "client.sock")
    first = ControlServer(
        resident=FakeResident(),
        platform=FakeClientPlatform(),
        log=lambda message: None,
        socket_path=path,
    )
    assert first.start()
    first.stop()
    after = ControlServer(
        resident=FakeResident(),
        platform=FakeClientPlatform(),
        log=lambda message: None,
        socket_path=path,
    )

    assert after.start()
    status, _state = over_socket(after, "GET", "/api/state")
    after.stop()
    assert status == 200


def test_a_dead_socket_file_is_replaced(tmp_path):
    path = tmp_path / "stale.sock"
    path.write_text("")
    server = ControlServer(
        resident=FakeResident(),
        platform=FakeClientPlatform(),
        log=lambda message: None,
        socket_path=str(path),
    )

    assert server.start()
    status, _state = over_socket(server, "GET", "/api/state")
    server.stop()

    assert status == 200
    assert not path.exists()


def test_a_platform_without_a_socket_does_not_bind():
    class NoSocketPlatform(FakeClientPlatform):
        def control_socket_path(self):
            raise PlatformUnsupportedError("none")

    lines = []
    server = ControlServer(
        resident=FakeResident(), platform=NoSocketPlatform(), log=lines.append
    )

    assert server.bind() is False
    assert server.socket_path == ""
    assert lines


# --- a terminal's two connections ---


def test_attach_answers_101_with_the_header_and_what_is_typed_reaches_the_bridge(
    control,
):
    server, resident, _platform = control

    status, reply, connection = client.upgrade(
        socket_path=server.socket_path,
        path="/api/terminal/attach",
        body={"hub_id": "h1", "device_id": "d_lepton", "cols": 80, "rows": 24},
    )
    connection.send(b"ls\n")
    connection.close()
    deadline = time.monotonic() + 5
    while ("attach", "t1") not in resident.terminal_calls or not resident.typed:
        assert time.monotonic() < deadline
        time.sleep(0.01)

    assert (status, reply) == (101, {"terminal_id": "t1"})
    assert resident.terminal_calls[0] == ("open", "h1", "d_lepton", 80, 24)
    assert b"".join(resident.typed) == b"ls\n"


def test_exec_answers_101_and_its_connection_reaches_the_bridge(control):
    server, resident, _platform = control

    status, reply, connection = client.upgrade(
        socket_path=server.socket_path,
        path="/api/terminal/exec",
        body={"hub_id": "h1", "device_id": "d_lepton", "argv": ["cat"]},
    )
    connection.send(b"piece")
    connection.close()
    deadline = time.monotonic() + 5
    while ("attach", "t1") not in resident.terminal_calls or not resident.typed:
        assert time.monotonic() < deadline
        time.sleep(0.01)

    assert (status, reply) == (101, {"terminal_id": "t1"})
    assert resident.terminal_calls[0] == (
        "exec",
        "h1",
        "d_lepton",
        ["cat"],
        False,
        0,
        0,
    )
    assert b"".join(resident.typed) == b"piece"


def test_a_terminal_nobody_types_in_stays_past_the_requests_deadline(
    control, monkeypatch
):
    """The fault on the Mac: the request's ten-second read deadline stayed on
    the kept connection, so a terminal left alone ended by itself."""
    from neutrino_client.control import server as server_module

    monkeypatch.setattr(server_module._ControlRequestHandler, "timeout", 0.2)
    server, resident, _platform = control

    status, _reply, connection = client.upgrade(
        socket_path=server.socket_path,
        path="/api/terminal/attach",
        body={"hub_id": "h1", "device_id": "d_lepton", "cols": 80, "rows": 24},
    )
    time.sleep(0.8)
    connection.send(b"late\n")
    connection.close()
    deadline = time.monotonic() + 5
    while not resident.typed:
        assert time.monotonic() < deadline
        time.sleep(0.01)

    assert status == 101
    assert b"".join(resident.typed) == b"late\n"


def test_the_output_connection_carries_the_shells_bytes_then_ends(control):
    server, resident, _platform = control
    resident.shown = [b"$ ", b"bye"]

    status, _reply, connection = client.upgrade(
        socket_path=server.socket_path,
        path="/api/terminal/output",
        body={"terminal_id": "t1"},
    )
    received = b""
    while True:
        data = connection.read(4096)
        if not data:
            break
        received += data
    connection.close()

    assert status == 101
    assert received == b"$ bye"


def test_a_refused_attach_is_an_ordinary_answer(control):
    server, resident, _platform = control
    resident.terminal_reply = {"code": "unknown_terminal", "params": {}}

    status, reply, connection = client.upgrade(
        socket_path=server.socket_path,
        path="/api/terminal/attach",
        body={"hub_id": "h1", "device_id": "x"},
    )

    assert (status, reply["code"], connection) == (404, "unknown_terminal", None)


def test_the_clients_own_account_elevated_is_answered_on_every_route(control):
    """R168, Windows: an administrator's SSH session runs elevated as the
    client's own account, and `nclient hub join` was refused."""
    server, resident, platform = control
    platform.peer = dict(SAME_USER, is_elevated=True)

    status, state = over_socket(server, "GET", "/api/state")
    assert (status, state["hostname"]) == (200, "box")
    status, _ = over_socket(
        server, "POST", "/api/services/port", {"id": "svc_tcp", "is_enabled": True}
    )

    assert status == 200
    assert resident.service_calls == [("port", {"id": "svc_tcp", "is_enabled": True})]


def test_an_elevated_caller_of_another_account_may_only_ask_the_client_to_quit(
    control, monkeypatch
):
    """An installer runs elevated, as whichever administrator started it, and
    asks the one running client to quit for an upgrade."""
    server, resident, platform = control
    platform.peer = dict(OTHER_USER, is_elevated=True)
    monkeypatch.setattr(routes, "QUIT_ANSWER_GRACE_S", 0)
    monkeypatch.setattr(routes, "end_process", lambda: None)

    for method, path, body in (
        ("GET", "/api/state", None),
        ("GET", "/api/fs?path=/srv", None),
        ("POST", "/api/leave", {}),
        ("POST", "/api/services/port", {"id": "svc_tcp", "is_enabled": True}),
        ("POST", "/api/show", {}),
        ("GET", "/api/quit", None),
    ):
        status, reply = over_socket(server, method, path, body)
        assert (status, reply["code"]) == (403, "control_quit_only"), path
    assert resident.service_calls == []
    assert resident.disconnected == []
    assert resident.shows == 0

    status, _reply = over_socket(server, "POST", "/api/quit", {"is_upgrade": True})

    assert status == 200
    assert resident.relaunches == 1
    assert resident.is_shut_down.wait(timeout=5)
