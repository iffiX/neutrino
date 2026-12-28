"""The control channel's Windows transport: a named pipe, same handler set.

On Windows the control socket is a named pipe of the person's own. This
module shapes a pipe handle like an accepted socket, so the request handler
serves it unchanged, and the platform reads the peer's identity from pipe
impersonation through the connection's ``pipe_handle``. The pipe's security
descriptor gives the current user's SID full access and the administrators,
as an elevated installer is, read and write without making an instance,
unless the server is given its own, as the client daemon's pipe is.

While the daemon is stopped any account can make a pipe of its name, so the
daemon's pipe is opened at identification level, where the server reads who
called and cannot act as the caller, and nothing is sent unless the pipe's
owner is SYSTEM or the administrators, which no other account can make it.
The same holds for a person's own pipes: the transport's is used only while
the transport the resident started serves it, by
``GetNamedPipeServerProcessId``, and a resident's control pipe only while its
owner's SID is the SID of the account whose resident it is, SYSTEM's or the
administrators'.
Every Win32 call rides one seam class, so nothing here needs Windows to
import or to test.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import ctypes
import io
import re
import threading
import time

from neutrino_client.constants import (
    CLIENT_CONTROL_PIPE_NAME_PREFIX,
    CLIENT_CONTROL_PIPE_PREFIX,
)
from neutrino_client.platforms import win32

# Read and write on a pipe, without FILE_CREATE_PIPE_INSTANCE: what an
# elevated installer needs to ask any account's client to quit.
PIPE_ADMINISTRATORS_ACCESS = "0x12019b"
# How long the accept loop waits after a failed ConnectNamedPipe before
# trying again with a fresh instance.
PIPE_RETRY_DELAY_S = 0.5
# How long a client waits for a busy pipe at a time, and in all. The server
# makes its next instance only after it took a client.
PIPE_BUSY_WAIT_MS = 1000
PIPE_BUSY_TIMEOUT_S = 10.0


def pipe_safe_name(account: str) -> str:
    """An account name with the characters a pipe name refuses replaced."""
    return re.sub(r"[^A-Za-z0-9_.-]", "_", account)


def control_pipe_name(account: str) -> str:
    """The control pipe of one account's resident.

    Args:
        account: The account.

    Returns:
        The pipe name.
    """
    return (
        CLIENT_CONTROL_PIPE_PREFIX
        + CLIENT_CONTROL_PIPE_NAME_PREFIX
        + pipe_safe_name(account)
    )


def pipe_security_sddl(owner_sid: str) -> str:
    """The security descriptor a pipe instance is created with.

    Args:
        owner_sid: The current user's string SID.

    Returns:
        An SDDL granting full access to that SID, and to the administrators
        read and write but not ``FILE_CREATE_PIPE_INSTANCE``; an
        administrator's token that is not elevated holds that group for
        denying alone.
    """
    return f"D:(A;;GA;;;{owner_sid})(A;;{PIPE_ADMINISTRATORS_ACCESS};;;BA)"


def open_duplex_pipe(
    pipe_name: str,
    *,
    api=None,
    is_system_served: bool = False,
    server_pid: int = 0,
) -> "DuplexPipeConnection":
    """Dial a pipe at identification level, to read and write at once.

    Args:
        pipe_name: The pipe to open.
        api: The Win32 seam; None uses the real one.
        is_system_served: The pipe of a service of SYSTEM's, used only while
            SYSTEM or the administrators own it.
        server_pid: Otherwise, the process the pipe must be served by, the
            transport the resident started.

    Returns:
        A connection with ``recv``, ``sendall``, ``shutdown`` and ``close``.

    Raises:
        OSError: When nothing answers on the pipe, or Windows does not say
            who serves it.
        PermissionError: When a pipe of SYSTEM's is owned by anyone else, or
            another process serves the transport's pipe; the handle is
            closed with nothing written.
    """
    pipe_api = api if api is not None else Win32PipeApi()
    handle = pipe_api.open_duplex(pipe_name, is_identified=True)
    try:
        if is_system_served:
            owner = pipe_api.owner_sid(handle)
            is_trusted = owner in win32.SYSTEM_PIPE_OWNER_SIDS
            refusal = f"{pipe_name} is owned by {owner}, not SYSTEM"
        else:
            served_by = pipe_api.server_pid(handle)
            is_trusted = bool(server_pid) and served_by == server_pid
            refusal = (
                f"{pipe_name} is served by process {served_by}, not the"
                f" transport {server_pid}"
            )
    except OSError:
        pipe_api.close(handle)
        raise
    if not is_trusted:
        pipe_api.close(handle)
        raise PermissionError(refusal)
    return DuplexPipeConnection(api=pipe_api, handle=handle)


def open_pipe_connection(
    pipe_name: str, *, api=None, account: str = ""
) -> "PipeConnection":
    """Dial a resident's control pipe as a client, at identification level.

    Args:
        pipe_name: The pipe to open.
        api: The Win32 seam; None uses the real one.
        account: The account whose resident serves it; empty for this
            process's own.

    Returns:
        A connection the HTTP client machinery can use.

    Raises:
        OSError: When nothing answers on the pipe, or Windows does not say
            who owns it or whose SID the account has.
        PermissionError: When the pipe's owner is neither that account,
            SYSTEM nor the administrators, by SID; the handle is closed
            with nothing written.
    """
    pipe_api = api if api is not None else Win32PipeApi()
    handle = pipe_api.open_client(pipe_name, is_identified=True)
    try:
        owner = pipe_api.owner_sid(handle)
        expected = (
            pipe_api.sid_of_account(account) if account else pipe_api.current_user_sid()
        )
    except OSError:
        pipe_api.close(handle)
        raise
    if owner not in win32.SYSTEM_PIPE_OWNER_SIDS and owner != expected:
        pipe_api.close(handle)
        raise PermissionError(f"{pipe_name} is owned by {owner}, not {expected}")
    return PipeConnection(api=pipe_api, handle=handle)


class Win32PipeApi:
    """The Win32 named-pipe calls, one seam the tests replace whole."""

    def __init__(self, *, sddl: str = ""):
        """
        Args:
            sddl: The security descriptor every instance is created with;
                empty admits the current user alone.

        Raises:
            OSError: When the libraries cannot be loaded.
        """
        libraries = win32.libraries()
        self._kernel32 = libraries.kernel32
        self._advapi32 = libraries.advapi32
        self._sddl = sddl
        self._security = None

    def create_instance(self, pipe_name: str, *, is_first: bool = False) -> int:
        """Create one server instance of the pipe, open to whom its descriptor admits.

        Args:
            pipe_name: The pipe name.
            is_first: Refuse when the pipe already exists, so two residents
                cannot serve one person.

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
            raise ctypes.WinError(ctypes.get_last_error())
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

    def open_client(self, pipe_name: str, *, is_identified: bool = False) -> int:
        """Open the pipe as a client.

        Args:
            pipe_name: The pipe name.
            is_identified: Let the server read who called and never act as
                the caller.

        Returns:
            The client handle.

        Raises:
            OSError: When the pipe cannot be opened.
        """
        flags = 0
        if is_identified:
            flags |= win32.SECURITY_SQOS_PRESENT | win32.SECURITY_IDENTIFICATION
        return self._open(pipe_name, flags)

    def open_duplex(self, pipe_name: str, *, is_identified: bool = False) -> int:
        """Open the pipe as a client for overlapped reads and writes.

        Args:
            pipe_name: The pipe name.
            is_identified: Let the server read who called and never act as
                the caller.

        Returns:
            The client handle.

        Raises:
            OSError: When the pipe cannot be opened.
        """
        flags = win32.FILE_FLAG_OVERLAPPED
        if is_identified:
            flags |= win32.SECURITY_SQOS_PRESENT | win32.SECURITY_IDENTIFICATION
        return self._open(pipe_name, flags)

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
            text = ctypes.c_wchar_p()
            if not self._advapi32.ConvertSidToStringSidW(owner, ctypes.byref(text)):
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                return text.value or ""
            finally:
                self._kernel32.LocalFree(text)
        finally:
            self._kernel32.LocalFree(descriptor)

    def server_pid(self, handle: int) -> int:
        """The process serving the pipe a handle is open on.

        Args:
            handle: A client's handle.

        Returns:
            The process id.

        Raises:
            OSError: When Windows does not say.
        """
        pid = win32.DWORD(0)
        if not self._kernel32.GetNamedPipeServerProcessId(
            ctypes.c_void_p(handle), ctypes.byref(pid)
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        return int(pid.value)

    def sid_of_account(self, account: str) -> str:
        """The SID of an account, as text.

        Args:
            account: The account's name.

        Returns:
            The SID.

        Raises:
            OSError: When Windows names no such account.
        """
        sid = ctypes.create_string_buffer(win32.SID_BYTES_MAX)
        sid_size = ctypes.c_ulong(len(sid))
        domain = ctypes.create_unicode_buffer(256)
        domain_size = ctypes.c_ulong(len(domain))
        use = ctypes.c_ulong(0)
        if not self._advapi32.LookupAccountNameW(
            None,
            account,
            sid,
            ctypes.byref(sid_size),
            domain,
            ctypes.byref(domain_size),
            ctypes.byref(use),
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        text = ctypes.c_wchar_p()
        if not self._advapi32.ConvertSidToStringSidW(sid, ctypes.byref(text)):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return text.value or ""
        finally:
            self._kernel32.LocalFree(text)

    def read_overlapped(
        self, handle: int, size: int, *, timeout_s: "float | None" = None
    ) -> bytes:
        """Read up to ``size`` bytes, waiting for them; an ended pipe reads empty.

        Args:
            handle: A handle opened by :meth:`open_duplex`.
            size: The most to read.
            timeout_s: How long the read may wait; None waits for ever.

        Returns:
            The bytes read, empty at end of stream or once cancelled.

        Raises:
            TimeoutError: When nothing came within ``timeout_s``.
            OSError: On any other read failure.
        """
        buffer = ctypes.create_string_buffer(size)
        done = self._overlapped(
            self._kernel32.ReadFile, handle, buffer, size, timeout_s=timeout_s
        )
        return buffer.raw[:done]

    def write_overlapped(
        self, handle: int, data: bytes, *, timeout_s: "float | None" = None
    ) -> None:
        """Write every byte, waiting for each write.

        Args:
            handle: A handle opened by :meth:`open_duplex`.
            data: What to write.
            timeout_s: How long each write may wait; None waits for ever.

        Raises:
            TimeoutError: When a write did not finish within ``timeout_s``.
            OSError: When the pipe refuses the write or has ended.
        """
        view = memoryview(data)
        while view:
            chunk = bytes(view)
            done = self._overlapped(
                self._kernel32.WriteFile, handle, chunk, len(chunk), timeout_s=timeout_s
            )
            if not done:
                raise ctypes.WinError(win32.ERROR_BROKEN_PIPE)
            view = view[done:]

    def cancel(self, handle: int) -> None:
        """Cancel every read and write waiting on a handle. Best-effort."""
        self._kernel32.CancelIoEx(handle, None)

    def _open(self, pipe_name: str, flags: int) -> int:
        """Open the pipe as a client, waiting while every instance is taken."""
        deadline = time.monotonic() + PIPE_BUSY_TIMEOUT_S
        while True:
            handle = self._kernel32.CreateFileW(
                pipe_name,
                win32.GENERIC_READ | win32.GENERIC_WRITE,
                0,
                None,
                win32.OPEN_EXISTING,
                flags,
                None,
            )
            if handle and handle != win32.INVALID_HANDLE_VALUE:
                return handle
            code = ctypes.get_last_error()
            if code != win32.ERROR_PIPE_BUSY or time.monotonic() >= deadline:
                raise ctypes.WinError(code)
            self._kernel32.WaitNamedPipeW(pipe_name, PIPE_BUSY_WAIT_MS)

    def _overlapped(
        self, call, handle: int, buffer, size: int, *, timeout_s=None
    ) -> int:
        """Run one overlapped ``ReadFile`` or ``WriteFile`` and wait for its
        count; an ended pipe counts 0.

        Raises:
            TimeoutError: When the call did not finish within ``timeout_s``;
                it is cancelled first.
            OSError: When the call fails for any other reason.
        """
        event = self._kernel32.CreateEventW(None, True, False, None)
        if not event:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            overlapped = win32.Overlapped()
            overlapped.hEvent = event
            if not call(handle, buffer, size, None, ctypes.byref(overlapped)):
                code = ctypes.get_last_error()
                if code in (win32.ERROR_BROKEN_PIPE, win32.ERROR_NO_DATA):
                    return 0
                if code != win32.ERROR_IO_PENDING:
                    raise ctypes.WinError(code)
                if timeout_s is not None and (
                    self._kernel32.WaitForSingleObject(
                        event, max(int(timeout_s * 1000), 0)
                    )
                    == win32.WAIT_TIMEOUT
                ):
                    self._kernel32.CancelIoEx(handle, ctypes.byref(overlapped))
                    count = win32.DWORD(0)
                    self._kernel32.GetOverlappedResult(
                        handle, ctypes.byref(overlapped), ctypes.byref(count), True
                    )
                    raise TimeoutError("the pipe did not answer in time")
            count = win32.DWORD(0)
            if not self._kernel32.GetOverlappedResult(
                handle, ctypes.byref(overlapped), ctypes.byref(count), True
            ):
                code = ctypes.get_last_error()
                if code in (
                    win32.ERROR_BROKEN_PIPE,
                    win32.ERROR_NO_DATA,
                    win32.ERROR_OPERATION_ABORTED,
                ):
                    return 0
                raise ctypes.WinError(code)
            return count.value
        finally:
            self._kernel32.CloseHandle(event)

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
        read_count = ctypes.c_ulong(0)
        ok = self._kernel32.ReadFile(
            handle, buffer, size, ctypes.byref(read_count), None
        )
        if not ok:
            if ctypes.get_last_error() in (
                win32.ERROR_BROKEN_PIPE,
                win32.ERROR_NO_DATA,
            ):
                return b""
            raise ctypes.WinError(ctypes.get_last_error())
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
            written = ctypes.c_ulong(0)
            ok = self._kernel32.WriteFile(
                handle, bytes(view), len(view), ctypes.byref(written), None
            )
            if not ok:
                raise ctypes.WinError(ctypes.get_last_error())
            view = view[written.value :]

    def close(self, handle: int) -> None:
        """Close a handle. Best-effort."""
        self._kernel32.CloseHandle(handle)

    def current_user_sid(self) -> str:
        """This process's user, as a string SID.

        Returns:
            The SID.

        Raises:
            OSError: When the process token cannot be read.
        """
        token = ctypes.c_void_p()
        ok = self._advapi32.OpenProcessToken(
            self._kernel32.GetCurrentProcess(), win32.TOKEN_QUERY, ctypes.byref(token)
        )
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            user = win32.TokenUser(advapi32=self._advapi32, token=token.value)
            string_sid = ctypes.c_wchar_p()
            if not self._advapi32.ConvertSidToStringSidW(
                ctypes.c_void_p(user.sid), ctypes.byref(string_sid)
            ):
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                return string_sid.value or ""
            finally:
                self._kernel32.LocalFree(string_sid)
        finally:
            self._kernel32.CloseHandle(token)

    def _security_attributes(self):
        """Security attributes whose descriptor admits whom the pipe is for.

        Built once and kept: the descriptor must outlive every instance
        created with it.
        """
        if self._security is not None:
            return self._security
        convert = self._advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW
        descriptor = ctypes.c_void_p()
        sddl = self._sddl or pipe_security_sddl(self.current_user_sid())
        if not convert(sddl, win32.SDDL_REVISION_1, ctypes.byref(descriptor), None):
            raise ctypes.WinError(ctypes.get_last_error())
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


class DuplexPipeConnection:
    """One client end of a pipe, read and written at once from two threads."""

    def __init__(self, *, api, handle: int):
        """
        Args:
            api: The Win32 seam.
            handle: A handle opened for overlapped reads and writes.
        """
        self._api = api
        self._handle = handle
        self._lock = threading.Lock()
        self._is_closed = False
        # How long each read and write may wait; None waits for ever.
        self._timeout_s: "float | None" = None

    def settimeout(self, value: "float | None") -> None:
        """How long each read and write may wait, as a socket's timeout.

        Args:
            value: Seconds; None waits for ever.
        """
        self._timeout_s = value

    def recv(self, size: int) -> bytes:
        """Up to ``size`` bytes; empty at the end.

        Raises:
            TimeoutError: When nothing came within the timeout.
            OSError: On a read failure.
        """
        if self._is_closed:
            return b""
        return self._api.read_overlapped(self._handle, size, timeout_s=self._timeout_s)

    def sendall(self, data: bytes) -> None:
        """Write every byte.

        Raises:
            TimeoutError: When a write did not finish within the timeout.
            OSError: When the pipe has ended or refuses.
        """
        if self._is_closed:
            raise OSError("the pipe is closed")
        self._api.write_overlapped(self._handle, bytes(data), timeout_s=self._timeout_s)

    def shutdown(self, how) -> None:
        """Wake every read and write waiting on the pipe."""
        if not self._is_closed:
            self._api.cancel(self._handle)

    def close(self) -> None:
        """Close the handle, once."""
        with self._lock:
            if self._is_closed:
                return
            self._is_closed = True
        self._api.cancel(self._handle)
        self._api.close(self._handle)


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
