"""A Unix socket path a server binds: whether a server answers on it, and its removal by the server that bound it alone.

A path names a socket file, and another process can replace the file while
a server runs. The server keeps the device and the inode of the file it
bound, and removes the path, before it closes its socket, only while the
path still names that file. While the socket is open the file's inode is
held, so no new file takes its number. A path that
refuses a connection is tried again before it is judged dead; a try that
waits past its time finds a server whose queue is full, which is alive.

Not pure: connects to sockets and removes files.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import os
import socket
import time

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
