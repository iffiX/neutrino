"""The control channel's Windows transport: a named pipe, same handler set.

This module shapes a pipe handle like an accepted socket, so the request
handler serves it unchanged. The pipe's security descriptor admits SYSTEM
and the administrators and nobody else, so the kernel refuses any other
account before a request is read, the way a 0600 socket does on Linux.

While the agent is stopped any account can make a pipe of the name, so a
client opens it at identification level, where the server reads who called
and cannot act as the caller, and sends nothing unless the pipe's owner is
SYSTEM or the administrators, which no other account can make it. Every
Win32 call rides one seam class, so nothing here needs Windows to import or
to test.

Not pure: creates pipes and threads.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import ctypes
import io
import threading
import time

from neutrino_agent.platforms import win32

# Full access for LocalSystem and the built-in administrators, and no entry
# for anyone else.
PIPE_SECURITY_SDDL = "D:(A;;GA;;;SY)(A;;GA;;;BA)"

# How long the accept loop waits after a failed ConnectNamedPipe before
# trying again with a fresh instance.
PIPE_RETRY_DELAY_S = 0.5


def open_pipe_connection(pipe_name: str, *, api=None) -> "PipeConnection":
    """Dial the agent's control pipe as a client.

    Args:
        pipe_name: The pipe to open.
        api: The Win32 seam; None uses the real one.

    Returns:
        A connection the HTTP client machinery can use.

    Raises:
        OSError: When nothing answers on the pipe, or the caller is not
            admitted to it.
        PermissionError: When the pipe is not the agent's: its owner is
            neither SYSTEM nor the administrators.
    """
    pipe_api = api if api is not None else Win32PipeApi()
    handle = pipe_api.open_client(pipe_name)
    try:
        owner = pipe_api.owner_sid(handle)
    except OSError:
        pipe_api.close(handle)
        raise
    if owner not in win32.SYSTEM_PIPE_OWNER_SIDS:
        pipe_api.close(handle)
        raise PermissionError(f"{pipe_name} is owned by {owner}, not the agent")
    return PipeConnection(api=pipe_api, handle=handle)


class Win32PipeApi:
    """The Win32 named-pipe calls, one seam the tests replace whole."""

    def __init__(self):
        """
        Raises:
            OSError: When the libraries cannot be loaded.
        """
        libraries = win32.libraries()
        self._kernel32 = libraries.kernel32
        self._advapi32 = libraries.advapi32
        self._security = None

    def create_instance(self, pipe_name: str, *, is_first: bool = False) -> int:
        """Create one server instance of the pipe, open to SYSTEM and admins.

        Args:
            pipe_name: The pipe name.
            is_first: Refuse when the pipe already exists, so two agents
                cannot serve one machine.

        Returns:
            The instance handle.

        Raises:
            OSError: When the pipe cannot be created.
        """
        open_mode = win32.PIPE_ACCESS_DUPLEX
        if is_first:
            open_mode |= win32.FILE_FLAG_FIRST_PIPE_INSTANCE
        handle = self._kernel32.CreateNamedPipeW(
            pipe_name,
            open_mode,
            win32.PIPE_TYPE_BYTE | win32.PIPE_WAIT,
            win32.PIPE_UNLIMITED_INSTANCES,
            win32.PIPE_BUFFER_BYTES,
            win32.PIPE_BUFFER_BYTES,
            0,
            ctypes.byref(self._security_attributes()),
        )
        if not handle or handle == win32.INVALID_HANDLE_VALUE:
            raise win32.last_error()
        return handle

    def wait_for_client(self, handle: int) -> bool:
        """Block until a client connects to this instance.

        Args:
            handle: The instance handle.

        Returns:
            True when a client is connected.
        """
        if self._kernel32.ConnectNamedPipe(handle, None):
            return True
        return ctypes.get_last_error() == win32.ERROR_PIPE_CONNECTED

    def open_client(self, pipe_name: str) -> int:
        """Open the pipe as a client, at identification level.

        Args:
            pipe_name: The pipe name.

        Returns:
            The client handle.

        Raises:
            OSError: When the pipe cannot be opened.
        """
        handle = self._kernel32.CreateFileW(
            pipe_name,
            win32.GENERIC_READ | win32.GENERIC_WRITE,
            0,
            None,
            win32.OPEN_EXISTING,
            win32.SECURITY_SQOS_PRESENT | win32.SECURITY_IDENTIFICATION,
            None,
        )
        if not handle or handle == win32.INVALID_HANDLE_VALUE:
            raise win32.last_error()
        return handle

    def owner_sid(self, handle: int) -> str:
        """The owner of the pipe a handle is open on, as a string SID.

        Args:
            handle: A client's handle.

        Returns:
            The SID.

        Raises:
            OSError: When Windows does not say.
        """
        owner = ctypes.c_void_p()
        descriptor = ctypes.c_void_p()
        code = self._advapi32.GetSecurityInfo(
            ctypes.c_void_p(handle),
            win32.SE_FILE_OBJECT,
            win32.OWNER_SECURITY_INFORMATION,
            ctypes.byref(owner),
            None,
            None,
            None,
            ctypes.byref(descriptor),
        )
        if code:
            raise OSError(code, "could not read the pipe's owner")
        try:
            text = ctypes.c_void_p()
            if not self._advapi32.ConvertSidToStringSidW(owner, ctypes.byref(text)):
                raise win32.last_error()
            try:
                return ctypes.wstring_at(text.value)
            finally:
                self._kernel32.LocalFree(text)
        finally:
            self._kernel32.LocalFree(descriptor)

    def read(self, handle: int, size: int) -> bytes:
        """Read up to ``size`` bytes; a broken pipe reads as end of stream.

        Args:
            handle: The pipe handle.
            size: The most to read.

        Returns:
            The bytes read, empty at end of stream.

        Raises:
            OSError: On any read failure other than a broken pipe.
        """
        buffer = ctypes.create_string_buffer(size)
        read_count = win32.DWORD(0)
        ok = self._kernel32.ReadFile(
            handle, buffer, size, ctypes.byref(read_count), None
        )
        if not ok:
            if ctypes.get_last_error() in (
                win32.ERROR_BROKEN_PIPE,
                win32.ERROR_NO_DATA,
            ):
                return b""
            raise win32.last_error()
        return buffer.raw[: read_count.value]

    def write(self, handle: int, data: bytes) -> None:
        """Write all the bytes.

        Args:
            handle: The pipe handle.
            data: What to write.

        Raises:
            OSError: When the pipe refuses the write.
        """
        view = memoryview(data)
        while view:
            written = win32.DWORD(0)
            ok = self._kernel32.WriteFile(
                handle, bytes(view), len(view), ctypes.byref(written), None
            )
            if not ok:
                raise win32.last_error()
            view = view[written.value :]

    def close(self, handle: int) -> None:
        """Close a handle. Best-effort."""
        self._kernel32.CloseHandle(handle)

    def _security_attributes(self):
        """Security attributes admitting SYSTEM and the administrators alone.

        Built once and kept: the descriptor must outlive every instance
        created with it.
        """
        if self._security is not None:
            return self._security
        convert = self._advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW
        descriptor = ctypes.c_void_p()
        if not convert(
            PIPE_SECURITY_SDDL, win32.SDDL_REVISION_1, ctypes.byref(descriptor), None
        ):
            raise win32.last_error()
        attributes = win32.SecurityAttributes()
        attributes.nLength = ctypes.sizeof(attributes)
        attributes.lpSecurityDescriptor = descriptor
        attributes.bInheritHandle = 0
        self._security = attributes
        return attributes


class PipeConnection:
    """One pipe end, shaped like the socket the request handler expects."""

    def __init__(self, *, api, handle: int):
        """
        Args:
            api: The Win32 seam.
            handle: The pipe handle this connection owns.
        """
        self.pipe_handle = handle
        self._api = api
        self._is_closed = False
        # Each makefile wrapper is counted here so the handle outlives an
        # http.client close until the last reader closes.
        self._io_refs = 0
        self._is_handle_closed = False

    def settimeout(self, value) -> None:
        """Accepted for socket shape; a blocking pipe carries no deadline."""

    def makefile(self, mode: str = "rb", buffering: int = -1):
        """A buffered reader over the pipe, for the handler's ``rfile``.

        Args:
            mode: Only binary reading is served.
            buffering: Buffer size; non-positive uses the default.

        Returns:
            The buffered stream.
        """
        self._io_refs += 1
        stream = _PipeStream(connection=self, api=self._api, handle=self.pipe_handle)
        size = buffering if buffering and buffering > 0 else io.DEFAULT_BUFFER_SIZE
        return io.BufferedReader(stream, size)

    def sendall(self, data: bytes) -> None:
        """Write all the bytes to the peer.

        Args:
            data: What to send.
        """
        self._api.write(self.pipe_handle, bytes(data))

    def shutdown(self, how) -> None:
        """Accept a shutdown for socket shape. The close ends the stream."""

    def close(self) -> None:
        """Close the handle once the last makefile wrapper is also closed."""
        if self._is_closed:
            return
        self._is_closed = True
        if self._io_refs <= 0:
            self._close_handle()

    def decref(self) -> None:
        """Drop one makefile wrapper; close the handle when both are gone."""
        if self._io_refs > 0:
            self._io_refs -= 1
        if self._is_closed and self._io_refs <= 0:
            self._close_handle()

    def _close_handle(self) -> None:
        """Close the handle at most once, and never wait for the peer to read.

        The peer reads every byte written before the close, then the end of
        the stream.
        """
        if self._is_handle_closed:
            return
        self._is_handle_closed = True
        self._api.close(self.pipe_handle)


class ControlPipeHttpServer:
    """Serves the control handler set over a named pipe.

    The shape mirrors what ``ControlServer`` asks of an ``HTTPServer``:
    ``serve_forever``, ``shutdown``, ``server_close``, and the control
    attributes it sets are read back by the handler through ``self.server``.
    """

    def __init__(self, pipe_name: str, handler_class, *, api=None):
        """
        Args:
            pipe_name: The pipe to serve on.
            handler_class: The request handler.
            api: The Win32 seam; None uses the real one.

        Raises:
            OSError: When the pipe already exists or cannot be created.
        """
        self._pipe_name = pipe_name
        self._handler_class = handler_class
        self._api = api if api is not None else Win32PipeApi()
        self._is_stopping = False
        probe = self._api.create_instance(pipe_name, is_first=True)
        self._standing_instance: "int | None" = probe

    def serve_forever(self) -> None:
        """Accept clients one instance at a time until shut down."""
        while not self._is_stopping:
            handle = self._take_instance()
            if handle is None:
                break
            if not self._api.wait_for_client(handle):
                self._api.close(handle)
                if not self._is_stopping:
                    time.sleep(PIPE_RETRY_DELAY_S)
                continue
            if self._is_stopping:
                self._api.close(handle)
                break
            threading.Thread(
                target=self._serve_one, args=(handle,), daemon=True
            ).start()

    def shutdown(self) -> None:
        """Stop accepting; a waiting instance is woken by a dialed client."""
        self._is_stopping = True
        try:
            self._api.close(self._api.open_client(self._pipe_name))
        except OSError:
            pass

    def server_close(self) -> None:
        """Close the instance still waiting, if any."""
        instance = self._standing_instance
        self._standing_instance = None
        if instance is not None:
            self._api.close(instance)

    def _take_instance(self) -> "int | None":
        """The instance to accept on next, created fresh when needed."""
        instance = self._standing_instance
        self._standing_instance = None
        if instance is not None:
            return instance
        try:
            return self._api.create_instance(self._pipe_name)
        except OSError:
            return None

    def _serve_one(self, handle: int) -> None:
        """Run the handler over one connected client."""
        connection = PipeConnection(api=self._api, handle=handle)
        try:
            self._handler_class(connection, ("pipe", 0), self)
        except Exception:  # noqa: BLE001 - one client must not kill the server
            pass
        finally:
            connection.close()


class _PipeStream(io.RawIOBase):
    """A raw stream over a pipe handle; the connection owns the handle."""

    def __init__(self, *, connection, api, handle: int):
        """
        Args:
            connection: The pipe connection whose reference count this holds.
            api: The Win32 seam.
            handle: The pipe handle to read.
        """
        super().__init__()
        self._connection = connection
        self._api = api
        self._handle = handle

    def readable(self) -> bool:
        return True

    def readinto(self, buffer) -> int:
        data = self._api.read(self._handle, len(buffer))
        buffer[: len(data)] = data
        return len(data)

    def close(self) -> None:
        """Release the connection's reference before closing the stream."""
        if self.closed:
            return
        super().close()
        connection = self._connection
        self._connection = None
        if connection is not None:
            connection.decref()
