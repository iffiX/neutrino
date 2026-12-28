"""One control server, one transport, one route table.

The control socket, a Unix socket on Linux and a named pipe on Windows,
authenticates every request by the kernel's peer credentials. The person
the resident runs as is answered, elevated or not. An elevated caller of
another account may only ask it to quit, and is refused with
``control_quit_only`` for anything else; any other peer is refused with
``control_peer_refused``. What a request may do is then the route table's,
shared with the window's in-process channel.

A handler exception never drops the connection: the caller gets
``client_internal`` carrying only the exception's class name, and the
traceback goes to the resident's own log. A route that answers 101 keeps
the connection: the handler writes the status line and the terminal's id,
and the connection carries that terminal's bytes until it ends.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import json
import os
import socket
import socketserver
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from neutrino_client.constants import (
    CLIENT_CONTROL_ELEVATED_ROUTE,
    CLIENT_CONTROL_LOCK_NAME,
    CLIENT_CONTROL_PIPE_PREFIX,
)
from neutrino_client.control import routes
from neutrino_client.control.identity import peer_identity
from neutrino_client.control.unix_socket import (
    release_path_lock,
    remove_own_socket,
    socket_file_id,
    take_path_lock,
)
from neutrino_client.exceptions import PlatformUnsupportedError


class ControlServer:
    """Serves the control socket or pipe from the shared route table."""

    def __init__(self, *, resident, platform, log=print, socket_path: str = ""):
        """
        Args:
            resident: The running :class:`~neutrino_client.core.resident.ClientResident`.
            platform: The machine's platform, behind the contract.
            log: Callable used for progress messages.
            socket_path: The control socket path; empty asks the platform.
        """
        self._resident = resident
        self._platform = platform
        self._log = log
        self._socket_path = socket_path
        self._socket_server = None
        self._is_serving = False

    @property
    def socket_path(self) -> str:
        """The path the socket transport serves on, empty when it is not."""
        return self._socket_path if self._socket_server is not None else ""

    def bind(self) -> bool:
        """Bind the socket or pipe without serving yet.

        Returns:
            True when bound; False when the platform has no socket or the
            path is already held, logged either way.
        """
        if self._socket_server is not None:
            return True
        path = self._socket_path
        if not path:
            try:
                path = self._platform.control_socket_path()
            except PlatformUnsupportedError as error:
                self._log(f"control socket not available: {error}")
                return False
        try:
            if path.startswith(CLIENT_CONTROL_PIPE_PREFIX):
                from neutrino_client.platforms.windows_pipe import ControlPipeHttpServer

                server = ControlPipeHttpServer(path, _ControlRequestHandler)
            else:
                server = _ControlSocketHttpServer(path, _ControlRequestHandler)
        except OSError as error:
            self._log(f"control socket not available: {error}")
            return False
        server.control_resident = self._resident
        server.control_platform = self._platform
        server.control_log = self._log
        self._socket_path = path
        self._socket_server = server
        return True

    def start(self) -> bool:
        """Bind and serve on a thread.

        Returns:
            True when serving.
        """
        if not self.bind():
            return False
        threading.Thread(target=self._socket_server.serve_forever, daemon=True).start()
        self._is_serving = True
        self._log(f"control socket on {self._socket_path}")
        return True

    def stop(self) -> None:
        """Stop serving, and let the socket or pipe go, bound or serving. Idempotent."""
        server = self._socket_server
        is_serving = self._is_serving
        self._socket_server = None
        self._is_serving = False
        if server is None:
            return
        if is_serving:
            server.shutdown()
        server.server_close()


class _ControlSocketHttpServer(ThreadingHTTPServer):
    """An HTTP server bound to a Unix socket path, one thread per client."""

    # AF_UNIX is absent on Windows, where the pipe transport serves instead;
    # the fallback only keeps this module importable there.
    address_family = getattr(socket, "AF_UNIX", socket.AF_INET)
    is_bound = False
    # The device and inode of the socket file this server bound; empty
    # before the bind.
    bound_id: tuple = ()
    # The descriptor of the path's lock file while this server owns the
    # path; None before.
    lock_descriptor = None

    def handle_error(self, request, client_address) -> None:
        """A dropped client goes to the resident's log, never to stderr."""
        self.control_log(traceback.format_exc())

    def server_bind(self) -> None:
        """Take the lock beside the path, then bind the path: make its directory, drop a file left there, mode 0600.

        Raises:
            OSError: When another process holds the lock, which leaves the
                path alone.
        """
        directory = os.path.dirname(self.server_address)
        if directory and not os.path.isdir(directory):
            os.makedirs(directory, mode=0o700, exist_ok=True)
        self.lock_descriptor = take_path_lock(
            os.path.join(directory, CLIENT_CONTROL_LOCK_NAME)
        )
        if self.lock_descriptor is None:
            raise OSError(f"{self.server_address} is already served")
        try:
            if os.path.lexists(self.server_address):
                os.unlink(self.server_address)
            socketserver.TCPServer.server_bind(self)
            os.chmod(self.server_address, 0o600)
        except OSError:
            release_path_lock(self.lock_descriptor)
            self.lock_descriptor = None
            raise
        self.bound_id = socket_file_id(self.server_address)
        self.server_name = "neutrino_client"
        self.server_port = 0
        self.is_bound = True

    def server_close(self) -> None:
        """Remove the path while it names the file this server bound, close the socket, then let the lock go."""
        if self.is_bound:
            remove_own_socket(self.server_address, self.bound_id)
        super().server_close()
        release_path_lock(self.lock_descriptor)
        self.lock_descriptor = None


class _ControlRequestHandler(BaseHTTPRequestHandler):
    """The one handler set the socket and the pipe share."""

    protocol_version = "HTTP/1.1"
    timeout = 10

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def log_message(self, *args) -> None:
        return

    def _dispatch(self, method: str) -> None:
        """Judge the peer, then run the route; an exception answers typed.

        Args:
            method: The HTTP method.
        """
        try:
            if not self._is_admitted(method):
                return
            body = self._read_body() if method == "POST" else None
            status, reply = routes.dispatch(
                method, self.path, body, self.server.control_resident
            )
            if status == 101:
                self._switch(reply)
                return
            self._send_json(reply, status=status)
        except Exception as error:  # noqa: BLE001 - answered, never a dropped wire
            self.server.control_log(traceback.format_exc())
            try:
                self._send_json(
                    {
                        "code": "client_internal",
                        "params": {"error": type(error).__name__},
                    },
                    status=500,
                )
            except OSError:
                return

    def _switch(self, reply: dict) -> None:
        """Answer 101 naming the terminal, then carry its bytes until it ends.

        The request's read deadline goes: a person may type nothing for as
        long as they like, and the kept connection waits for them.
        """
        self.connection.settimeout(None)
        self.send_response(101)
        self.send_header(routes.TERMINAL_HEADER, str(reply.get("terminal_id", "")))
        self.end_headers()
        self.wfile.flush()
        self.close_connection = True
        routes.serve_upgrade(
            self.path.partition("?")[0],
            reply,
            self.server.control_resident,
            read=self.rfile.read1,
            write=self._write_through,
        )

    def _write_through(self, data: bytes) -> None:
        """Put bytes on the connection at once."""
        self.wfile.write(data)
        self.wfile.flush()

    def _is_admitted(self, method: str) -> bool:
        """Whether the peer may make this request.

        The person this resident runs as may make any, elevated or not; an
        elevated caller of another account, as an installer runs, may only
        ask it to quit. A refusal is sent before False is returned.

        Args:
            method: The HTTP method.
        """
        try:
            identity = peer_identity(self.server.control_platform, self.connection)
        except PlatformUnsupportedError:
            self._send_json({"code": "unsupported_platform"}, status=403)
            return False
        is_quit = (method, self.path.partition("?")[0]) == (
            "POST",
            CLIENT_CONTROL_ELEVATED_ROUTE,
        )
        if identity.is_same_user or (identity.is_elevated and is_quit):
            return True
        if identity.is_elevated:
            self._send_json({"code": "control_quit_only"}, status=403)
        else:
            self._send_json({"code": "control_peer_refused"}, status=403)
        return False

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length", 0) or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return {}
        return body if isinstance(body, dict) else {}

    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
