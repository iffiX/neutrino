"""A Unix socket path a server binds: the lock that makes one process its owner, whether a server answers on it, and its removal by the server that bound it alone.

The owner of a path is the process that holds a lock file beside it under
``flock`` for as long as it serves; a process that cannot take the lock
binds nothing and removes nothing. The system lets the lock go when its
process ends, however it ends. A path names a socket file, and another
process can replace the file while a server runs. The server keeps the
device and the inode of the file it bound, and removes the path, before it
closes its socket, only while the path still names that file. While the
socket is open the file's inode is held, so no new file takes its number.
A server that takes no lock, the client daemon's, replaces a path only
where every try of a connection is refused; a try that waits past its time
finds a server whose queue is full, which is alive.

Not pure: connects to sockets, locks and removes files.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import os
import socket
import time

try:
    import fcntl
except ImportError:
    # Windows serves a named pipe and takes no lock file.
    fcntl = None

from neutrino_client.constants import (
    CLIENT_SOCKET_LIVENESS_RETRY_S,
    CLIENT_SOCKET_LIVENESS_TIMEOUT_S,
    CLIENT_SOCKET_LIVENESS_TRIES,
)


def is_socket_live(
    path: str,
    *,
    tries: int = CLIENT_SOCKET_LIVENESS_TRIES,
    retry_s: float = CLIENT_SOCKET_LIVENESS_RETRY_S,
    timeout_s: float = CLIENT_SOCKET_LIVENESS_TIMEOUT_S,
    sleep=time.sleep,
) -> bool:
    """Whether a server answers on a Unix socket path.

    Args:
        path: The socket path.
        tries: How many connections are tried before the path is judged dead.
        retry_s: The wait between two tries.
        timeout_s: How long one try waits.
        sleep: Waits a number of seconds.

    Returns:
        True when a connection is accepted or waits past its time; False
        when the path is gone, or every try is refused.
    """
    for attempt in range(tries):
        if attempt:
            sleep(retry_s)
        probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            probe.settimeout(timeout_s)
            probe.connect(path)
            return True
        except (socket.timeout, BlockingIOError):
            return True
        except FileNotFoundError:
            return False
        except OSError:
            continue
        finally:
            probe.close()
    return False


def socket_file_id(path: str) -> tuple:
    """The device and the inode of the file a path names.

    Args:
        path: The socket path.

    Returns:
        ``(st_dev, st_ino)``, the link itself where the path is one; empty
        when the path names nothing.
    """
    try:
        held = os.lstat(path)
    except OSError:
        return ()
    return (held.st_dev, held.st_ino)


def remove_own_socket(path: str, bound_id: tuple) -> bool:
    """Remove a socket path while it still names the file a server bound.

    Args:
        path: The socket path.
        bound_id: :func:`socket_file_id` of the path right after the bind,
            the server's socket still open.

    Returns:
        True when the path was removed; False when it names another file,
        or nothing.
    """
    if not bound_id or socket_file_id(path) != bound_id:
        return False
    try:
        os.unlink(path)
    except OSError:
        return False
    return True


def take_path_lock(lock_path: str) -> "int | None":
    """Take the lock that makes this process the owner of a socket path.

    Args:
        lock_path: The lock file beside the socket, opened following no
            link, made mode 0600.

    Returns:
        The lock file's descriptor, held until :func:`release_path_lock`;
        None while another process holds the lock.

    Raises:
        OSError: When the lock file cannot be opened, a link among them.
    """
    descriptor = os.open(
        lock_path,
        os.O_RDWR
        | os.O_CREAT
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0),
        0o600,
    )
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(descriptor)
        return None
    except OSError:
        os.close(descriptor)
        raise
    return descriptor


def release_path_lock(descriptor: "int | None") -> None:
    """Let a socket path's lock go; None lets nothing go.

    Args:
        descriptor: What :func:`take_path_lock` returned.
    """
    if descriptor is None:
        return
    try:
        os.close(descriptor)
    except OSError:
        pass
