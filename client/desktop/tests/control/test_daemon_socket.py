"""The client daemon's socket: one JSON line in, one JSON line out.

On Linux and macOS a real Unix socket in a temporary directory, served by
the real server and asked by the real client; on Windows the named pipe,
served over a fake pipe API. Pinned here: the socket is open to every
account, a request reaches the daemon as sent and its answer comes back
whole, an oversized or unreadable request is refused without reaching the
daemon, a daemon that raises answers ``client_internal`` and keeps serving,
a stale socket is replaced, a stop takes the socket away and leaves one another
daemon bound at the path, a second daemon leaves the first one's socket, and the pipe's
descriptor admits interactive users without letting them make an instance;
a request asked as the holder of a daemon that started again is answered
after one ``hold``, and a refusal that stands after the ``hold`` is the
answer.
"""

import io
import json
import os
import socket
import threading
import time

import pytest

from neutrino_client.constants import CLIENT_DAEMON_REQUEST_LIMIT_BYTES
from neutrino_client.control.daemon_socket import (
    CLIENT_DAEMON_PIPE_SDDL,
    DaemonSocketServer,
    ask_as_holder,
    ask_client_daemon,
    is_answer_late,
)
from neutrino_client.core.client_hold import ClientHold, client_not_holder
from tests.conftest import FakeProcessWatches, discard

PIPE_NAME = "\\\\.\\pipe\\neutrino_client_daemon_test"


class RecordingDaemon:
    """Answers every request with what it was asked, or raises."""

    def __init__(self):
        self.requests = []
        self.error = None

    def handle(self, request):
        self.requests.append(request)
        if self.error is not None:
            raise self.error
        return {"networks": [], "console": None, "is_running": False, "echo": request}


@pytest.fixture
def served(tmp_path):
    address = str(tmp_path / "run" / "daemon.sock")
    daemon = RecordingDaemon()
    server = DaemonSocketServer(daemon=daemon, address=address, log=discard)
    server.start()
    yield address, daemon, server
    server.stop()


def test_the_socket_is_open_to_every_account(served):
    address, _daemon, _server = served

    assert os.stat(address).st_mode & 0o777 == 0o666


def test_a_request_crosses_whole_and_its_answer_comes_back(served):
    address, daemon, _server = served
    request = {"verb": "join", "network_secret": "s3cret é"}  # scan: allow

    answer = ask_client_daemon(address, request)

    assert daemon.requests == [request]
    assert answer["echo"] == request


def test_each_connection_carries_one_request(served):
    address, daemon, _server = served

    for number in range(3):
        ask_client_daemon(address, {"verb": "status", "n": number})

    assert [request["n"] for request in daemon.requests] == [0, 1, 2]


def raw_exchange(address, payload: bytes) -> dict:
    connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    connection.settimeout(5)
    connection.connect(address)
    try:
        connection.sendall(payload)
        reader = connection.makefile("rb")
        return json.loads(reader.readline().decode("utf-8"))
    finally:
        connection.close()


def test_an_oversized_request_is_refused_before_the_daemon(served):
    address, daemon, _server = served
    payload = b'{"verb": "' + b"x" * (CLIENT_DAEMON_REQUEST_LIMIT_BYTES + 10) + b'"}\n'

    answer = raw_exchange(address, payload)

    assert answer == {"code": "overlay_request_invalid", "params": {}}
    assert daemon.requests == []


def test_an_unreadable_request_reaches_the_daemon_as_nothing(served):
    address, daemon, _server = served

    raw_exchange(address, b"not json\n")

    assert daemon.requests == [None]


def test_a_daemon_that_raises_answers_internal_and_keeps_serving(served):
    address, daemon, _server = served
    daemon.error = RuntimeError("boom")

    answer = ask_client_daemon(address, {"verb": "status"})

    assert answer == {"code": "client_internal", "params": {"kind": "RuntimeError"}}
    daemon.error = None
    assert ask_client_daemon(address, {"verb": "status"})["is_running"] is False


def test_a_stale_socket_is_replaced_and_a_stop_takes_it_away(tmp_path):
    address = str(tmp_path / "daemon.sock")
    stale = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    stale.bind(address)
    stale.close()
    server = DaemonSocketServer(daemon=RecordingDaemon(), address=address, log=discard)

    server.start()
    assert ask_client_daemon(address, {"verb": "status"})["is_running"] is False
    server.stop()

    assert not os.path.exists(address)
    with pytest.raises(OSError):
        ask_client_daemon(address, {"verb": "status"}, timeout_s=1)


def test_a_second_daemon_that_starts_and_stops_leaves_the_first_ones_socket(
    served,
):
    address, _daemon, _server = served
    held = os.stat(address).st_ino
    second = DaemonSocketServer(daemon=RecordingDaemon(), address=address, log=discard)

    with pytest.raises(OSError):
        second.start()
    second.stop()

    assert os.stat(address).st_ino == held
    assert ask_client_daemon(address, {"verb": "status"})["is_running"] is False


def test_a_stop_leaves_a_socket_another_daemon_bound_at_the_path(tmp_path):
    address = str(tmp_path / "daemon.sock")
    first = DaemonSocketServer(daemon=RecordingDaemon(), address=address, log=discard)
    first.start()
    os.unlink(address)
    later = DaemonSocketServer(daemon=RecordingDaemon(), address=address, log=discard)
    later.start()

    first.stop()

    assert ask_client_daemon(address, {"verb": "status"})["is_running"] is False
    later.stop()
    assert not os.path.exists(address)


def test_nothing_listening_is_an_os_error(tmp_path):
    with pytest.raises(OSError):
        ask_client_daemon(str(tmp_path / "none.sock"), {"verb": "status"})


# --- the named pipe ---


def test_the_pipe_admits_interactive_users_but_not_as_instance_makers():
    assert CLIENT_DAEMON_PIPE_SDDL.startswith("D:P")
    assert "(A;;GA;;;SY)" in CLIENT_DAEMON_PIPE_SDDL
    assert "(A;;GA;;;BA)" in CLIENT_DAEMON_PIPE_SDDL
    interactive = CLIENT_DAEMON_PIPE_SDDL.split("(A;;")[-1]
    assert interactive.endswith(";;;IU)")
    rights = int(interactive.split(";")[0], 16)
    file_create_pipe_instance = 0x0004
    assert rights & 0x0001 and rights & 0x0002
    assert not rights & file_create_pipe_instance
    assert (
        ";WD)" not in CLIENT_DAEMON_PIPE_SDDL and ";BU)" not in CLIENT_DAEMON_PIPE_SDDL
    )


class FakePipeApi:
    """Win32 named pipes as in-memory buffers, one scripted client each."""

    def __init__(self, requests):
        self.requests = list(requests)
        self.readers = {}
        self.written = {}
        self.created = []
        self.next_handle = 100
        self._wake = threading.Event()

    def create_instance(self, pipe_name, *, is_first=False):
        self.created.append((pipe_name, is_first))
        self.next_handle += 1
        return self.next_handle

    def wait_for_client(self, handle):
        if self.requests:
            self.readers[handle] = io.BytesIO(self.requests.pop(0))
            self.written[handle] = bytearray()
            return True
        self._wake.wait(timeout=5)
        return False

    def open_client(self, pipe_name):
        self._wake.set()
        return 999

    def read(self, handle, size):
        reader = self.readers.get(handle)
        return reader.read(size) if reader is not None else b""

    def write(self, handle, data):
        self.written.setdefault(handle, bytearray()).extend(data)

    def disconnect(self, handle):
        pass

    def close(self, handle):
        pass


def test_the_pipe_serves_one_request_to_the_daemon():
    api = FakePipeApi([b'{"verb": "status"}\n'])
    daemon = RecordingDaemon()
    server = DaemonSocketServer(
        daemon=daemon, address=PIPE_NAME, log=discard, pipe_api=api
    )

    server.start()
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and not any(
        body.endswith(b"\n") for body in api.written.values()
    ):
        time.sleep(0.01)
    server.stop()

    assert api.created[0] == (PIPE_NAME, True)
    assert daemon.requests == [{"verb": "status"}]
    (body,) = [bytes(body) for body in api.written.values() if body]
    assert json.loads(body.decode("utf-8"))["echo"] == {"verb": "status"}


class FakeClientPipe:
    """The client end of the daemon's pipe: one answer queued, or none ever."""

    def __init__(self, answer: "bytes | None", owner: str = "S-1-5-18"):
        self.answer = io.BytesIO(answer) if answer is not None else None
        self.owner = owner
        self.sent = bytearray()
        self.opened = []
        self.closed = []
        self.timeouts = []

    def open_duplex(self, pipe_name, *, is_identified=False):
        self.opened.append((pipe_name, is_identified))
        return 5

    def owner_sid(self, handle):
        return self.owner

    def read_overlapped(self, handle, size, *, timeout_s=None):
        self.timeouts.append(timeout_s)
        if self.answer is None:
            time.sleep(timeout_s)
            raise TimeoutError("the pipe did not answer in time")
        return self.answer.read(size)

    def write_overlapped(self, handle, data, *, timeout_s=None):
        self.sent.extend(data)

    def cancel(self, handle):
        pass

    def close(self, handle):
        self.closed.append(handle)


def test_the_client_asks_over_the_pipe_and_closes_it():
    api = FakeClientPipe(b'{"networks": ["home"]}\n')

    answer = ask_client_daemon(PIPE_NAME, {"verb": "status"}, pipe_api=api)

    assert answer == {"networks": ["home"]}
    assert api.opened == [(PIPE_NAME, True)]
    assert json.loads(bytes(api.sent)) == {"verb": "status"}
    assert api.closed == [5]


def test_a_pipe_daemon_that_never_answers_is_late_within_the_timeout():
    api = FakeClientPipe(None)
    started = time.monotonic()

    with pytest.raises(TimeoutError) as raised:
        ask_client_daemon(PIPE_NAME, {"verb": "status"}, timeout_s=0.2, pipe_api=api)

    assert time.monotonic() - started < 2
    assert is_answer_late(raised.value)
    assert api.timeouts == [0.2]
    assert api.closed == [5]


def test_a_unix_daemon_that_never_answers_is_late_within_the_timeout(tmp_path):
    address = str(tmp_path / "silent.sock")
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    listener.bind(address)
    listener.listen(1)
    started = time.monotonic()
    try:
        with pytest.raises(TimeoutError) as raised:
            ask_client_daemon(address, {"verb": "status"}, timeout_s=0.2)
    finally:
        listener.close()

    assert time.monotonic() - started < 2
    assert is_answer_late(raised.value)


def test_an_answer_that_is_no_object_is_a_value_error():
    api = FakeClientPipe(b"[1, 2]\n")

    with pytest.raises(ValueError):
        ask_client_daemon(PIPE_NAME, {"verb": "status"}, pipe_api=api)


class PeerDaemon:
    """Records the peer each request came with."""

    def __init__(self):
        self.peers = []

    def handle(self, request, peer=None):
        self.peers.append(peer)
        return {"is_up": False, "port": 0}


def test_a_server_that_identifies_hands_the_daemon_its_peer(tmp_path):
    address = str(tmp_path / "files.sock")
    daemon = PeerDaemon()
    seen = []

    def identify(connection):
        seen.append(connection)
        return {"account": "alice", "pid": 4100}

    server = DaemonSocketServer(
        daemon=daemon, address=address, log=discard, identify=identify
    )
    server.start()
    try:
        ask_client_daemon(address, {"verb": "status"})
    finally:
        server.stop()

    assert daemon.peers == [{"account": "alice", "pid": 4100}]
    assert len(seen) == 1


def test_a_peer_that_cannot_be_read_reaches_the_daemon_as_none(tmp_path):
    address = str(tmp_path / "files.sock")
    daemon = PeerDaemon()

    def identify(connection):
        raise OSError("no token")

    server = DaemonSocketServer(
        daemon=daemon, address=address, log=discard, identify=identify
    )
    server.start()
    try:
        ask_client_daemon(address, {"verb": "status"})
    finally:
        server.stop()

    assert daemon.peers == [None]


class HoldingDaemon:
    """Serves one verb to the process that holds it, as the client daemon does.

    Attributes:
        requests: The verb of every request, in order.
    """

    def __init__(self, *, foreign=()):
        self._hold = ClientHold(
            watch_process=FakeProcessWatches(foreign=foreign), log=discard
        )
        self.requests = []

    def handle(self, request, peer=None):
        verb = request.get("verb")
        self.requests.append(verb)
        if verb == "hold":
            return self._hold.handle(verb, peer)
        if self._hold.holder(peer) is None:
            return client_not_holder()
        return {"served": verb}


def one_client(connection):
    return {"account": "lab", "pid": 4100}


def holding_server(address, daemon):
    server = DaemonSocketServer(
        daemon=daemon, address=address, log=discard, identify=one_client
    )
    server.start()
    return server


def test_a_daemon_started_again_is_asked_to_hold_and_then_answers(tmp_path):
    address = str(tmp_path / "daemon.sock")
    first = HoldingDaemon()
    server = holding_server(address, first)
    try:
        assert ask_client_daemon(address, {"verb": "hold"})["is_holder"] is True
        assert ask_as_holder(address, {"verb": "netbird_status"}) == {
            "served": "netbird_status"
        }
    finally:
        server.stop()
    second = HoldingDaemon()
    server = holding_server(address, second)
    try:
        assert ask_client_daemon(address, {"verb": "netbird_status"}) == (
            client_not_holder()
        )
        answer = ask_as_holder(address, {"verb": "netbird_status"})
    finally:
        server.stop()

    assert answer == {"served": "netbird_status"}
    assert first.requests == ["hold", "netbird_status"]
    assert second.requests == [
        "netbird_status",
        "netbird_status",
        "hold",
        "netbird_status",
    ]


def test_a_refusal_that_stands_after_the_hold_is_the_answer(tmp_path):
    address = str(tmp_path / "daemon.sock")
    daemon = HoldingDaemon(foreign={4100})
    server = holding_server(address, daemon)
    try:
        answer = ask_as_holder(address, {"verb": "netbird_status"})
    finally:
        server.stop()

    assert answer == client_not_holder()
    assert daemon.requests == ["netbird_status", "hold", "netbird_status"]


def test_a_request_the_daemon_answers_is_asked_once(tmp_path):
    address = str(tmp_path / "daemon.sock")
    daemon = HoldingDaemon()
    server = holding_server(address, daemon)
    try:
        ask_client_daemon(address, {"verb": "hold"})
        ask_as_holder(address, {"verb": "tailscale_status"})
    finally:
        server.stop()

    assert daemon.requests == ["hold", "tailscale_status"]


@pytest.mark.parametrize("owner", ["S-1-5-18", "S-1-5-32-544"])
def test_the_daemons_pipe_is_opened_at_identification_level_and_used(owner):
    api = FakeClientPipe(b'{"ok": true}\n', owner=owner)

    answer = ask_client_daemon(PIPE_NAME, {"verb": "status"}, pipe_api=api)

    assert answer == {"ok": True}
    assert api.opened == [(PIPE_NAME, True)]


def test_a_pipe_of_the_daemons_name_made_by_another_account_gets_nothing():
    """Any account may make the pipe while the daemon is stopped."""
    api = FakeClientPipe(b'{"ok": true}\n', owner="S-1-5-21-1-2-3-1001")

    with pytest.raises(PermissionError):
        ask_client_daemon(PIPE_NAME, {"verb": "status"}, pipe_api=api)

    assert api.sent == bytearray()
    assert api.closed == [5]
