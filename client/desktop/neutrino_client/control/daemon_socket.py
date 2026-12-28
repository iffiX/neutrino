"""The client daemon's local socket: one JSON request and one answer per connection.

A request is one line of JSON and so is its answer; the connection then
ends. On Linux and macOS the socket is a Unix socket every account may
open, mode 0666; on Windows it is a named pipe whose security
descriptor admits SYSTEM, the administrators and the accounts logged on at
the machine, none of which may create an instance of it. The server reads
the account and the process on the other end of each connection from the
system and hands them to the daemon with the request; the daemon judges
what the request may do.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import errno
import json
import os
import socket
import socketserver
import threading

from neutrino_client.constants import (
    CLIENT_CONTROL_PIPE_PREFIX,
    CLIENT_DAEMON_PIPE_SDDL,
    CLIENT_DAEMON_REQUEST_LIMIT_BYTES,
    CLIENT_DAEMON_REQUEST_TIMEOUT_S,
    CLIENT_DAEMON_SOCKET_MODE,
)
from neutrino_client.core.client_hold import CLIENT_NOT_HOLDER_CODE, VERB_HOLD
from neutrino_client.platforms import win32

# What a request over the size limit is answered with.
REQUEST_INVALID_CODE = "overlay_request_invalid"


def _is_pipe(address: str) -> bool:
    return address.startswith(CLIENT_CONTROL_PIPE_PREFIX)


def _is_answering(path: str) -> bool:
    """Whether something accepts a connection on a Unix socket path."""
    probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        probe.settimeout(1)
        probe.connect(path)
        return True
    except OSError:
        return False
    finally:
        probe.close()


def is_answer_late(error) -> bool:
    """Whether a request found the daemon there but got no answer in time.

    Args:
        error: What :func:`ask_client_daemon` raised.

    Returns:
        True for a timeout, and for a Windows pipe whose every instance
        stayed busy.
    """
    return isinstance(error, (TimeoutError, socket.timeout)) or (
        getattr(error, "winerror", None) == win32.ERROR_PIPE_BUSY
    )


def ask_client_daemon(
    address: str,
    request: dict,
    *,
    timeout_s: float = CLIENT_DAEMON_REQUEST_TIMEOUT_S,
    pipe_api=None,
) -> dict:
    """Send one request to the daemon and read its answer.

    Args:
        address: The daemon's socket path or pipe name.
        request: The request.
        timeout_s: How long connecting, the request and each read of the
            answer may take.
        pipe_api: The Win32 pipe seam; None uses the real one.

    Returns:
        The answer.

    Raises:
        TimeoutError: When the daemon took the connection but did not
            answer in time.
        OSError: When nothing answers.
        ValueError: When the answer is not one JSON object.
    """
    payload = (json.dumps(request) + "\n").encode("utf-8")
    if _is_pipe(address):
        from neutrino_client.platforms.windows_pipe import open_duplex_pipe

        connection = open_duplex_pipe(address, api=pipe_api, is_system_served=True)
        connection.settimeout(timeout_s)
    else:
        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        connection.settimeout(timeout_s)
        try:
            connection.connect(address)
        except OSError:
            connection.close()
            raise
    try:
        connection.sendall(payload)
        line = _read_line(connection)
    finally:
        connection.close()
    answer = json.loads(line.decode("utf-8") or "null")
    if not isinstance(answer, dict):
        raise ValueError("the daemon answered with no object")
    return answer


def _read_line(connection) -> bytes:
    """The answer's line, read up to its newline, its end or one byte past the limit."""
    taken = b""
    while b"\n" not in taken and len(taken) <= CLIENT_DAEMON_REQUEST_LIMIT_BYTES:
        chunk = connection.recv(CLIENT_DAEMON_REQUEST_LIMIT_BYTES + 1 - len(taken))
        if not chunk:
            break
        taken += chunk
    return taken.partition(b"\n")[0]


def ask_as_holder(
    address: str,
    request: dict,
    *,
    timeout_s: float = CLIENT_DAEMON_REQUEST_TIMEOUT_S,
    pipe_api=None,
    ask=ask_client_daemon,
) -> dict:
    """Send one request as the client that holds the machine.

    A daemon that answers ``client_not_holder`` is asked ``hold`` once and
    given the request once more.

    Args:
        address: The daemon's socket path or pipe name.
        request: The request.
        timeout_s: How long connecting, each request and each read of an
            answer may take.
        pipe_api: The Win32 pipe seam; None uses the real one.
        ask: Callable sending one request, :func:`ask_client_daemon` by
            default.

    Returns:
        The answer; ``client_not_holder`` when the daemon refused the
        request again after the ``hold``.

    Raises:
        OSError: When nothing answers.
        ValueError: When an answer is not one JSON object.
    """
    answer = ask(address, request, timeout_s=timeout_s, pipe_api=pipe_api)
    if answer.get("code") != CLIENT_NOT_HOLDER_CODE:
        return answer
    ask(address, {"verb": VERB_HOLD}, pipe_api=pipe_api)
    return ask(address, request, timeout_s=timeout_s, pipe_api=pipe_api)


class _DaemonRequestHandler(socketserver.StreamRequestHandler):
    """Reads one request line, answers one line, and ends."""

    timeout = CLIENT_DAEMON_REQUEST_TIMEOUT_S

    def handle(self) -> None:
        daemon = self.server.client_daemon
        line = self.rfile.readline(CLIENT_DAEMON_REQUEST_LIMIT_BYTES + 1)
        if len(line) > CLIENT_DAEMON_REQUEST_LIMIT_BYTES:
            answer = {"code": REQUEST_INVALID_CODE, "params": {}}
        else:
            try:
                request = json.loads(line.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                request = None
            try:
                identify = self.server.daemon_identify
                if identify is None:
                    answer = daemon.handle(request)
                else:
                    answer = daemon.handle(request, peer=_peer(identify, self.request))
            except (
                Exception
            ) as error:  # noqa: BLE001 - one request must not end the daemon
                self.server.daemon_log(
                    f"a request failed: {type(error).__name__}: {error}"
                )
                answer = {
                    "code": "client_internal",
                    "params": {"kind": type(error).__name__},
                }
        self.wfile.write((json.dumps(answer) + "\n").encode("utf-8"))


def _peer(identify, connection) -> "dict | None":
    """Who is on the other end of one connection, None when it cannot be read."""
    try:
        return identify(connection)
    except (OSError, NotImplementedError):
        return None


def _unix_server(address: str, handler) -> socketserver.BaseServer:
    """A threading Unix stream server on ``address``.

    The class is made here rather than at import, since Windows has no
    ``socketserver.UnixStreamServer`` and the module must import there.

    Raises:
        OSError: When the socket cannot be bound.
    """

    class _DaemonUnixServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
        daemon_threads = True

    return _DaemonUnixServer(address, handler)


class DaemonSocketServer:
    """Serves the daemon's requests on its socket or pipe."""

    def __init__(
        self,
        *,
        daemon,
        address: str,
        log=print,
        pipe_api=None,
        identify=None,
    ):
        """
        Args:
            daemon: What answers each request through ``handle(request,
                peer=)``: the
                :class:`~neutrino_client.core.client_daemon.ClientDaemon`.
            address: The socket path or pipe name to serve on.
            log: Callable used for progress messages.
            pipe_api: The Win32 pipe seam; None uses the real one.
            identify: ``identify(connection)`` returns who is on the other
                end, ``{"account", "pid", "uid"}``, handed to the daemon as
                ``peer``; None hands nothing.
        """
        self._identify = identify
        self._daemon = daemon
        self._address = address
        self._log = log
        self._pipe_api = pipe_api
        self._server = None

    def bind(self) -> None:
        """Take the socket or the pipe, without serving yet.

        A Unix socket left by an earlier run is replaced; one a running
        daemon answers on is not.

        Raises:
            OSError: When it cannot be taken.
        """
        if _is_pipe(self._address):
            from neutrino_client.platforms.windows_pipe import (
                ControlPipeHttpServer,
                Win32PipeApi,
            )

            api = (
                self._pipe_api
                if self._pipe_api is not None
                else Win32PipeApi(sddl=CLIENT_DAEMON_PIPE_SDDL)
            )
            server = ControlPipeHttpServer(
                self._address, _DaemonRequestHandler, api=api
            )
        else:
            directory = os.path.dirname(self._address)
            if directory:
                os.makedirs(directory, exist_ok=True)
            if os.path.lexists(self._address):
                if _is_answering(self._address):
                    raise OSError(
                        errno.EADDRINUSE, "a daemon answers there", self._address
                    )
                os.unlink(self._address)
            server = _unix_server(self._address, _DaemonRequestHandler)
            os.chmod(self._address, CLIENT_DAEMON_SOCKET_MODE)
        server.client_daemon = self._daemon
        server.daemon_log = self._log
        server.daemon_identify = self._identify
        self._server = server

    def start(self) -> None:
        """Bind, then serve on a thread of its own.

        Raises:
            OSError: When the socket or the pipe cannot be taken.
        """
        if self._server is None:
            self.bind()
        threading.Thread(
            target=self._server.serve_forever, name="daemon_socket", daemon=True
        ).start()
        self._log(f"answering on {self._address}")

    def stop(self) -> None:
        """Stop serving and let the socket go. Idempotent."""
        server = self._server
        self._server = None
        if server is None:
            return
        server.shutdown()
        server.server_close()
        if not _is_pipe(self._address):
            try:
                os.unlink(self._address)
            except OSError:
                pass
