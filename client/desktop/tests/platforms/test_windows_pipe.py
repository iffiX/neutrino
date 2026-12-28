"""The named-pipe transport: the same handler set over a scripted pipe.

A fake pipe API stands in for Win32, so a whole HTTP exchange runs through
the real request handler: the request bytes go in as a connected client,
the platform reads the peer from the connection's ``pipe_handle``, and the
JSON answer lands in the fake's write buffer. The pipe's descriptor names
the current user alone.
"""

import io
import json
import threading
import time
import types

import pytest

import neutrino_client.platforms.windows_pipe as windows_pipe

from neutrino_client.control.server import ControlServer, _ControlRequestHandler
from neutrino_client.platforms.windows_pipe import (
    ControlPipeHttpServer,
    PipeConnection,
    pipe_security_sddl,
)
from neutrino_client.platforms.base import ClientPlatform
from tests.conftest import FakeClientPlatform, FakeResident, discard

PIPE_NAME = "\\\\.\\pipe\\neutrino_client_test"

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


class RecordingPlatform(FakeClientPlatform):
    """The client platform fake, remembering each peer connection."""

    def __init__(self):
        FakeClientPlatform.__init__(self)
        self.peers = []

    def read_peer_identity(self, connection):
        self.peers.append(connection)
        return FakeClientPlatform.read_peer_identity(self, connection)


def serve_one_exchange(api, platform):
    """Run the pipe server over the scripted client until it answers."""
    server = ControlPipeHttpServer(PIPE_NAME, _ControlRequestHandler, api=api)
    server.control_resident = FakeResident()
    server.control_platform = platform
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


def test_the_descriptor_names_the_owner_and_lets_administrators_only_talk():
    """An elevated installer asks any account's client to quit; no
    administrator may stand up an instance of the pipe."""
    sddl = pipe_security_sddl("S-1-5-21-1-2-3-1001")

    assert sddl == "D:(A;;GA;;;S-1-5-21-1-2-3-1001)(A;;0x12019b;;;BA)"
    assert "WD" not in sddl and "IU" not in sddl


def test_the_first_instance_refuses_a_second_resident():
    api = FakePipeApi([])

    ControlPipeHttpServer(PIPE_NAME, _ControlRequestHandler, api=api)

    assert api.created == [(PIPE_NAME, True)]


def test_the_pipe_serves_the_same_handler_set():
    api = FakePipeApi([STATE_REQUEST])
    platform = RecordingPlatform()

    serve_one_exchange(api, platform)

    head, state = answered_json(api)
    assert head.startswith("HTTP/1.0 200") or head.startswith("HTTP/1.1 200")
    assert state["hostname"] == "box"


def test_another_account_is_refused_over_the_pipe():
    api = FakePipeApi([STATE_REQUEST])
    platform = RecordingPlatform()
    platform.peer = {"account": "bob", "uid": -1, "is_same_user": False}

    serve_one_exchange(api, platform)

    head, reply = answered_json(api)
    assert "403" in head
    assert reply["code"] == "control_peer_refused"


def test_the_platform_reads_the_peer_from_the_pipe_handle():
    api = FakePipeApi([STATE_REQUEST])
    platform = RecordingPlatform()

    serve_one_exchange(api, platform)

    assert len(platform.peers) == 1
    assert platform.peers[0].pipe_handle in api.readers


def test_shutdown_dials_the_pipe_to_wake_the_accept():
    api = FakePipeApi([STATE_REQUEST])

    serve_one_exchange(api, RecordingPlatform())

    assert api.opened_clients == [PIPE_NAME]


def test_a_served_client_is_closed_and_never_waited_on():
    api = FakePipeApi([STATE_REQUEST])
    platform = RecordingPlatform()

    serve_one_exchange(api, platform)

    handle = platform.peers[0].pipe_handle
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and handle not in api.closed:
        time.sleep(0.01)
    assert handle in api.closed
    assert api.disconnected == []


def test_the_control_server_builds_the_pipe_transport_for_a_pipe_path():
    api = FakePipeApi([])

    class PipePlatform(ClientPlatform):
        def control_socket_path(self):
            return PIPE_NAME

    import neutrino_client.platforms.windows_pipe as windows_pipe

    original = windows_pipe.ControlPipeHttpServer

    class InjectedServer(original):
        def __init__(self, pipe_name, handler_class, **kwargs):
            original.__init__(self, pipe_name, handler_class, api=api)

    windows_pipe.ControlPipeHttpServer = InjectedServer
    try:
        server = ControlServer(
            resident=FakeResident(), platform=PipePlatform(), log=discard
        )
        assert server.start()
        assert server.socket_path == PIPE_NAME
        assert api.created
        server.stop()
    finally:
        windows_pipe.ControlPipeHttpServer = original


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


class BusyKernel32:
    """CreateFileW refused busy a number of times, then a handle; the waits."""

    def __init__(self, busy: int):
        self.busy = busy
        self.waits = []

    def CreateFileW(self, *_args):
        if self.busy:
            self.busy -= 1
            return windows_pipe.win32.INVALID_HANDLE_VALUE
        return 77

    def WaitNamedPipeW(self, name, timeout_ms):
        self.waits.append((name, timeout_ms))
        return 1


def busy_api(monkeypatch, busy: int):
    """A real pipe API over a kernel32 that answers busy first."""
    kernel32 = BusyKernel32(busy)
    api = object.__new__(windows_pipe.Win32PipeApi)
    api._kernel32 = kernel32
    monkeypatch.setattr(
        windows_pipe,
        "ctypes",
        types.SimpleNamespace(
            get_last_error=lambda: windows_pipe.win32.ERROR_PIPE_BUSY,
            WinError=lambda code: OSError(code, "busy"),
        ),
    )
    return api, kernel32


def test_a_busy_pipe_is_waited_for_and_opened(monkeypatch):
    """The server makes its next instance only after it took a client."""
    api, kernel32 = busy_api(monkeypatch, busy=2)

    assert api.open_client(r"\\.\pipe\neutrino_client_daemon") == 77
    assert kernel32.waits == [(r"\\.\pipe\neutrino_client_daemon", 1000)] * 2


def test_a_pipe_busy_past_the_timeout_is_refused(monkeypatch):
    api, kernel32 = busy_api(monkeypatch, busy=10**6)
    monkeypatch.setattr(windows_pipe, "PIPE_BUSY_TIMEOUT_S", 0.0)

    with pytest.raises(OSError):
        api.open_duplex(r"\\.\pipe\neutrino_client_daemon")
    assert kernel32.waits == []


class SilentKernel32:
    """An overlapped ReadFile left pending: the wait times out, the cancel lands."""

    def __init__(self):
        self.waits = []
        self.cancelled = []
        self.closed = []

    def CreateEventW(self, *_args):
        return 31

    def ReadFile(self, *_args):
        return 0

    def WaitForSingleObject(self, event, timeout_ms):
        self.waits.append((event, timeout_ms))
        return windows_pipe.win32.WAIT_TIMEOUT

    def CancelIoEx(self, handle, _overlapped):
        self.cancelled.append(handle)
        return 1

    def GetOverlappedResult(self, *_args):
        return 0

    def CloseHandle(self, handle):
        self.closed.append(handle)
        return 1


def test_a_read_that_waits_past_its_timeout_is_cancelled_and_late(monkeypatch):
    kernel32 = SilentKernel32()
    api = object.__new__(windows_pipe.Win32PipeApi)
    api._kernel32 = kernel32
    real = windows_pipe.ctypes
    monkeypatch.setattr(
        windows_pipe,
        "ctypes",
        types.SimpleNamespace(
            create_string_buffer=real.create_string_buffer,
            byref=real.byref,
            get_last_error=lambda: windows_pipe.win32.ERROR_IO_PENDING,
            WinError=lambda code: OSError(code, "failed"),
        ),
    )

    with pytest.raises(TimeoutError):
        api.read_overlapped(9, 64, timeout_s=0.25)
    assert kernel32.waits == [(31, 250)]
    assert kernel32.cancelled == [9]
    assert kernel32.closed == [31]


def test_the_daemons_pipe_is_opened_at_identification_level(monkeypatch):
    """The daemon may read who called and never act as the caller."""
    api, kernel32 = busy_api(monkeypatch, busy=0)
    flags = []
    kernel32.CreateFileW = lambda *args: flags.append(args[5]) or 77

    api.open_duplex(r"\\.\pipe\neutrino_client_daemon", is_identified=True)
    api.open_duplex(r"\\.\pipe\neutrino_client_transport_lab")

    win32 = windows_pipe.win32
    assert flags == [
        win32.FILE_FLAG_OVERLAPPED
        | win32.SECURITY_SQOS_PRESENT
        | win32.SECURITY_IDENTIFICATION,
        win32.FILE_FLAG_OVERLAPPED,
    ]


def test_a_control_pipe_is_opened_at_identification_level(monkeypatch):
    """The resident may read who called and never act as the caller."""
    api, kernel32 = busy_api(monkeypatch, busy=0)
    flags = []
    kernel32.CreateFileW = lambda *args: flags.append(args[5]) or 77

    api.open_client(r"\\.\pipe\neutrino_client_lab", is_identified=True)

    win32 = windows_pipe.win32
    assert flags == [win32.SECURITY_SQOS_PRESENT | win32.SECURITY_IDENTIFICATION]


class FakeOwnPipe:
    """The client end of a person's own pipe: who serves it and who owns it."""

    def __init__(self, *, served_by=4242, owner="S-1-5-21-1-2-3-1001"):
        self.served_by = served_by
        self.owner = owner
        self.sids = {
            "lab": "S-1-5-21-1-2-3-1001",
            "iris": "S-1-5-21-1-2-3-1002",
            "张三": "S-1-5-21-1-2-3-1003",
            "李四": "S-1-5-21-1-2-3-1004",
        }
        self.own_sid = "S-1-5-21-1-2-3-1001"
        self.opened = []
        self.written = []
        self.closed = []

    def open_duplex(self, pipe_name, *, is_identified=False):
        self.opened.append((pipe_name, is_identified))
        return 5

    def open_client(self, pipe_name, *, is_identified=False):
        self.opened.append((pipe_name, is_identified))
        return 6

    def server_pid(self, handle):
        if isinstance(self.served_by, OSError):
            raise self.served_by
        return self.served_by

    def owner_sid(self, handle):
        return self.owner

    def sid_of_account(self, account):
        if account not in self.sids:
            raise OSError(1332, "no account")
        return self.sids[account]

    def current_user_sid(self):
        return self.own_sid

    def write(self, handle, data):
        self.written.append(data)

    def write_overlapped(self, handle, data, *, timeout_s=None):
        self.written.append(data)

    def cancel(self, handle):
        pass

    def close(self, handle):
        self.closed.append(handle)


TRANSPORT_PIPE = r"\\.\pipe\neutrino_client_transport_lab"


def test_the_transport_pipe_served_by_the_started_transport_is_used():
    api = FakeOwnPipe(served_by=4242)

    connection = windows_pipe.open_duplex_pipe(TRANSPORT_PIPE, api=api, server_pid=4242)
    connection.sendall(b"secret\n")

    assert api.opened == [(TRANSPORT_PIPE, True)]
    assert api.written == [b"secret\n"]


@pytest.mark.parametrize("server_pid", [4242, 0])
def test_a_transport_pipe_another_process_serves_gets_nothing(server_pid):
    """Any account may make the pipe of a free name and wait for the secret."""
    api = FakeOwnPipe(served_by=999 if server_pid else 0)

    with pytest.raises(PermissionError):
        windows_pipe.open_duplex_pipe(TRANSPORT_PIPE, api=api, server_pid=server_pid)

    assert api.written == []
    assert api.closed == [5]


def test_a_transport_pipe_whose_server_cannot_be_read_is_closed():
    api = FakeOwnPipe(served_by=OSError(5, "denied"))

    with pytest.raises(OSError):
        windows_pipe.open_duplex_pipe(TRANSPORT_PIPE, api=api, server_pid=4242)

    assert api.closed == [5]


@pytest.mark.parametrize(
    "pipe_name, account, owner",
    [
        (r"\\.\pipe\neutrino_client_lab", "", "S-1-5-21-1-2-3-1001"),
        (r"\\.\pipe\neutrino_client_iris", "iris", "S-1-5-21-1-2-3-1002"),
        (r"\\.\pipe\neutrino_client___", "张三", "S-1-5-21-1-2-3-1003"),
        (r"\\.\pipe\neutrino_client_lab", "", "S-1-5-32-544"),
    ],
)
def test_a_control_pipe_its_account_owns_is_used(pipe_name, account, owner):
    api = FakeOwnPipe(owner=owner)

    connection = windows_pipe.open_pipe_connection(pipe_name, api=api, account=account)

    assert api.opened == [(pipe_name, True)]
    assert connection.pipe_handle == 6
    assert api.closed == []


@pytest.mark.parametrize(
    "account, owner",
    [
        ("", "S-1-5-21-1-2-3-1002"),
        ("", "S-1-5-21-9-9-9-1009"),
        ("张三", "S-1-5-21-1-2-3-1004"),
    ],
)
def test_a_control_pipe_another_account_owns_is_closed_unused(account, owner):
    """A join link sent to a pipe another account made reaches that account.

    张三 and 李四 both fold to the pipe name ``neutrino_client___``.
    """
    api = FakeOwnPipe(owner=owner)

    with pytest.raises(PermissionError):
        windows_pipe.open_pipe_connection(
            r"\\.\pipe\neutrino_client___", api=api, account=account
        )

    assert api.written == []
    assert api.closed == [6]
