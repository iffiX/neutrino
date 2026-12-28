"""A Unix socket path's liveness, and its removal by the server that bound it alone.

Pinned here, over real sockets in a temporary directory: a path that refuses
a connection is tried again and counts live once a later try connects; a
path every try refuses is dead after the set number of tries; a path that
names nothing is dead at once; a server whose queue is full counts live; and
a path removed only while it names the file the server bound; and a path's
lock held by one holder at a time until it lets it go.
"""

import socket
import sys

import pytest

from neutrino_client.control.unix_socket import (
    is_socket_live,
    release_path_lock,
    remove_own_socket,
    socket_file_id,
    take_path_lock,
)

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="Unix sockets")


def stale_socket(path) -> None:
    """A socket file no server listens on."""
    held = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    held.bind(str(path))
    held.close()


def test_a_path_refused_once_counts_live_when_a_later_try_connects(tmp_path):
    path = tmp_path / "client.sock"
    stale_socket(path)
    listeners = []

    def start_listening(_seconds):
        path.unlink()
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        listener.bind(str(path))
        listener.listen(4)
        listeners.append(listener)

    try:
        assert is_socket_live(str(path), tries=3, sleep=start_listening) is True
    finally:
        for listener in listeners:
            listener.close()
    assert len(listeners) == 1


def test_a_path_every_try_refuses_is_dead_after_the_set_tries(tmp_path):
    path = tmp_path / "client.sock"
    stale_socket(path)
    waits = []

    assert is_socket_live(str(path), tries=3, sleep=waits.append) is False
    assert len(waits) == 2


def test_a_path_that_names_nothing_is_dead_at_once(tmp_path):
    waits = []

    assert is_socket_live(str(tmp_path / "none.sock"), sleep=waits.append) is False
    assert waits == []


def test_a_server_whose_queue_is_full_counts_live(tmp_path):
    path = str(tmp_path / "client.sock")
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    listener.bind(path)
    listener.listen(0)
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

        assert is_socket_live(path, tries=1, timeout_s=0.2) is True
    finally:
        for pending in queued:
            pending.close()
        listener.close()


def test_a_path_is_removed_while_it_names_the_file_bound(tmp_path):
    path = tmp_path / "client.sock"
    stale_socket(path)
    bound = socket_file_id(str(path))

    assert remove_own_socket(str(path), bound) is True
    assert not path.exists()


def test_a_path_another_server_took_over_is_left(tmp_path):
    path = tmp_path / "client.sock"
    own = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    own.bind(str(path))
    bound = socket_file_id(str(path))
    try:
        path.unlink()
        stale_socket(path)

        assert remove_own_socket(str(path), bound) is False
        assert path.exists()
        assert remove_own_socket(str(path), ()) is False
    finally:
        own.close()


def test_one_process_holds_a_paths_lock_until_it_lets_it_go(tmp_path):
    path = str(tmp_path / "client.sock")

    held = take_path_lock(path)
    assert held is not None
    assert take_path_lock(path) is None
    release_path_lock(held)
    again = take_path_lock(path)
    assert again is not None
    release_path_lock(again)
    release_path_lock(None)
