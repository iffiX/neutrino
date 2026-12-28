"""The named-pipe transport: the same handler set over a scripted pipe.

A fake pipe API stands in for Win32, so a whole HTTP exchange runs through
the real request handler: the request bytes go in as a connected client and
the JSON answer lands in the fake's write buffer. The pipe's descriptor
admits SYSTEM and the administrators alone, and the client side dials the
pipe for a pipe path.
"""

import io
import json
import threading
import time

import neutrino_agent.control.windows_pipe as windows_pipe
from neutrino_agent.control import client
from neutrino_agent.control.server import ControlServer, _ControlRequestHandler
from neutrino_agent.control.windows_pipe import (
    PIPE_SECURITY_SDDL,
    ControlPipeHttpServer,
    PipeConnection,
)
from neutrino_agent.platforms.base import AgentPlatform
from tests.conftest import FakeControlAgent, FakeControlPlatform, discard

PIPE_NAME = "\\\\.\\pipe\\neutrino_agent"

STATE_REQUEST = b"GET /api/state HTTP/1.1\r\nHost: pipe\r\nConnection: close\r\n\r\n"


class FakePipeApi:
    """Win32 named pipes as in-memory byte buffers."""

    def __init__(self, requests):
        self.requests = list(requests)
        self.readers = {}
        self.written = {}
        self.created = []
        self.closed = []
        self.disconnected = []
        self.opened_clients = []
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
        self.opened_clients.append(pipe_name)
        self._wake.set()
        return 999

    def read(self, handle, size):
        reader = self.readers.get(handle)
        return reader.read(size) if reader is not None else b""

    def write(self, handle, data):
        self.written.setdefault(handle, bytearray()).extend(data)

    def disconnect(self, handle):
        self.disconnected.append(handle)

    def close(self, handle):
        self.closed.append(handle)


def serve_one_exchange(api):
    """Run the pipe server over the scripted client until it answers."""
    server = ControlPipeHttpServer(PIPE_NAME, _ControlRequestHandler, api=api)
    server.control_agent = FakeControlAgent()
    server.control_platform = FakeControlPlatform()
    server.control_log = discard
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if any(b"\r\n\r\n" in bytes(body) for body in api.written.values()):
            break
        time.sleep(0.01)
    server.shutdown()
    thread.join(timeout=5)
    server.server_close()
    assert not thread.is_alive()
    return server


def answered_json(api):
    """The one JSON body the fake's write buffers hold."""
    for body in api.written.values():
        raw = bytes(body)
        if b"\r\n\r\n" in raw:
            head, _, payload = raw.partition(b"\r\n\r\n")
            return head.decode("latin-1"), json.loads(payload.decode("utf-8"))
    raise AssertionError("no response landed in the pipe")


def test_the_descriptor_admits_system_and_the_administrators_alone():
    assert PIPE_SECURITY_SDDL == "D:(A;;GA;;;SY)(A;;GA;;;BA)"
    for everyone_else in ("WD", "AU", "BU", "IU"):
        assert everyone_else not in PIPE_SECURITY_SDDL


def test_the_first_instance_refuses_a_second_agent():
    api = FakePipeApi([])

    ControlPipeHttpServer(PIPE_NAME, _ControlRequestHandler, api=api)

    assert api.created == [(PIPE_NAME, True)]


def test_the_pipe_serves_the_same_handler_set(monkeypatch):
    monkeypatch.setattr("neutrino_agent.control.server.hostname", lambda: "box")
    api = FakePipeApi([STATE_REQUEST])

    serve_one_exchange(api)

    head, state = answered_json(api)
    assert head.startswith("HTTP/1.1 200")
    assert state["hostname"] == "box"
    assert state["modules"]["remote_desktop"]["state"] == "stopped"


def test_shutdown_dials_the_pipe_to_wake_the_accept():
    api = FakePipeApi([STATE_REQUEST])

    serve_one_exchange(api)

    assert api.opened_clients == [PIPE_NAME]


def test_a_served_client_is_closed_and_never_waited_on():
    api = FakePipeApi([STATE_REQUEST])

    serve_one_exchange(api)

    handle = next(iter(api.readers))
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and handle not in api.closed:
        time.sleep(0.01)
    assert handle in api.closed
    assert api.disconnected == []


def test_the_control_server_builds_the_pipe_transport_for_a_pipe_path(monkeypatch):
    api = FakePipeApi([])

    class PipePlatform(AgentPlatform):
        def control_socket_path(self):
            return PIPE_NAME

    original = windows_pipe.ControlPipeHttpServer

    class InjectedServer(original):
        def __init__(self, pipe_name, handler_class, **kwargs):
            original.__init__(self, pipe_name, handler_class, api=api)

    monkeypatch.setattr(windows_pipe, "ControlPipeHttpServer", InjectedServer)
    server = ControlServer(
        agent=FakeControlAgent(), platform=PipePlatform(), log=discard
    )

    server.start()
    try:
        assert server.socket_path == PIPE_NAME
        assert api.created == [(PIPE_NAME, True)]
    finally:
        server.stop()


def test_the_client_dials_the_pipe_for_a_pipe_path(monkeypatch):
    api = FakePipeApi([])
    body = b'{"ok": true}'
    reply = b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n" % len(body) + body
    dialed = []

    def open_pipe_connection(pipe_name):
        dialed.append(pipe_name)
        api.readers[999] = io.BytesIO(reply)
        return PipeConnection(api=api, handle=999)

    monkeypatch.setattr(windows_pipe, "open_pipe_connection", open_pipe_connection)

    status, body = client.request(
        socket_path=PIPE_NAME, method="GET", path="/api/state"
    )

    assert dialed == [PIPE_NAME]
    assert (status, body) == (200, {"ok": True})
    assert bytes(api.written[999]).startswith(b"GET /api/state HTTP/1.1")


def test_a_pipe_connection_is_shaped_like_a_socket():
    api = FakePipeApi([])
    api.readers[5] = io.BytesIO(b"hello")
    api.written[5] = bytearray()
    connection = PipeConnection(api=api, handle=5)

    connection.settimeout(10)
    stream = connection.makefile("rb", -1)
    assert stream.read(5) == b"hello"
    assert stream.read(1) == b""

    connection.sendall(b"back")
    assert bytes(api.written[5]) == b"back"

    connection.shutdown(1)
    stream.close()
    connection.close()
    connection.close()
    assert api.disconnected == []
    assert api.closed == [5]


def test_a_body_survives_a_connection_close_until_the_reader_closes():
    api = FakePipeApi([])
    api.readers[7] = io.BytesIO(b"the body")
    connection = PipeConnection(api=api, handle=7)

    reader = connection.makefile("rb", -1)
    connection.close()

    assert api.closed == []
    assert reader.read() == b"the body"

    reader.close()
    assert api.closed == [7]


class OwnedClientPipe(FakePipeApi):
    """A client end whose pipe one account owns."""

    def __init__(self, owner):
        super().__init__([])
        self.owner = owner

    def owner_sid(self, handle):
        return self.owner


def test_the_agents_pipe_owned_by_system_or_the_administrators_is_used():
    for owner in ("S-1-5-18", "S-1-5-32-544"):
        api = OwnedClientPipe(owner)

        connection = windows_pipe.open_pipe_connection(PIPE_NAME, api=api)

        assert connection.pipe_handle == 999
        assert api.closed == []


def test_a_pipe_of_the_agents_name_another_account_made_gets_nothing():
    """Any account may make the pipe while the agent is stopped."""
    api = OwnedClientPipe("S-1-5-21-1-2-3-1001")

    try:
        windows_pipe.open_pipe_connection(PIPE_NAME, api=api)
    except PermissionError:
        pass
    else:
        raise AssertionError("the pipe was used")

    assert api.closed == [999]
    assert api.written == {}


def test_a_client_opens_the_pipe_at_identification_level(monkeypatch):
    """The server may read who called and never act as the caller."""
    opened = []

    class Kernel32:
        def CreateFileW(self, name, access, share, security, disposition, flags, t):
            opened.append(flags)
            return 77

    api = object.__new__(windows_pipe.Win32PipeApi)
    api._kernel32 = Kernel32()

    assert api.open_client(PIPE_NAME) == 77
    assert opened == [
        windows_pipe.win32.SECURITY_SQOS_PRESENT
        | windows_pipe.win32.SECURITY_IDENTIFICATION
    ]
