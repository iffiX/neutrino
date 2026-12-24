"""Which client holds this machine, kept by the client daemon.

A machine runs one person's client at a time. The resident asks ``hold``
once its own control socket is bound and again on a timer; the daemon reads
the asking account and process from its socket or pipe. Only ``hold`` makes
a holder: a process whose program is the installed client, watched through
a handle until it ends. While the holder runs, a ``hold`` from any other
process is refused ``client_held``. Every request that changes the machine
comes from the holding process. Anyone may ask ``holder``.

    {"verb": "hold"}    -> {"holder", "is_holder"} or the refusal
    {"verb": "holder"}  -> {"holder", "is_holder"}

``holder`` is the holding account, empty for none; ``is_holder`` is whether
the asking account is it. The refusals are ``{"code": "client_held",
"params": {"account"}}`` and ``{"code": "client_binary_invalid", "params":
{}}``.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import threading

VERB_HOLD = "hold"
VERB_HOLDER = "holder"
CLIENT_HELD_CODE = "client_held"
CLIENT_BINARY_INVALID_CODE = "client_binary_invalid"
CLIENT_NOT_HOLDER_CODE = "client_not_holder"


def client_held(account: str) -> dict:
    """The refusal of a hold while a client holds the machine.

    Args:
        account: The holding account.

    Returns:
        ``{"code": "client_held", "params": {"account"}}``.
    """
    return {"code": CLIENT_HELD_CODE, "params": {"account": account}}


def client_binary_invalid() -> dict:
    """The refusal of a hold from a process that is not the installed client.

    Returns:
        ``{"code": "client_binary_invalid", "params": {}}``.
    """
    return {"code": CLIENT_BINARY_INVALID_CODE, "params": {}}


def client_not_holder() -> dict:
    """The refusal of a request from a process that does not hold the machine.

    Returns:
        ``{"code": "client_not_holder", "params": {}}``.
    """
    return {"code": CLIENT_NOT_HOLDER_CODE, "params": {}}


def _account_of(peer) -> str:
    """The account a peer names, empty for none."""
    return str((peer or {}).get("account", "") or "")


def _pid_of(peer) -> int:
    """The process id a peer names, 0 for none."""
    pid = (peer or {}).get("pid")
    return pid if isinstance(pid, int) and not isinstance(pid, bool) else 0


def _is_same_account(one: str, other: str) -> bool:
    """Whether two account names are one account; Windows names ignore case."""
    return bool(one) and one.lower() == other.lower()


def _close(watch) -> None:
    """Close a watch, whatever it raises."""
    try:
        watch.close()
    except OSError:
        pass


class ClientHold:
    """The one client process that holds this machine."""

    def __init__(self, *, watch_process, log=print):
        """
        Args:
            watch_process: ``watch_process(pid)`` returns a watch on one
                process, with ``is_client_program()``, ``is_running()`` and
                ``close()``; it raises OSError or NotImplementedError for a
                process it cannot open.
            log: Callable used for progress messages.
        """
        self._watch_process = watch_process
        self._log = log
        self._lock = threading.Lock()
        # The holder's peer, ``{"account", "pid"}`` and what else its socket
        # named, and the watch on its process.
        self._holder: "dict | None" = None
        self._watch = None

    def handle(self, verb: str, peer) -> dict:
        """Answer one ``hold`` or ``holder``.

        Args:
            verb: ``hold`` or ``holder``.
            peer: The asking account and process, ``{"account", "pid"}``, as
                read from the socket; None never holds.

        Returns:
            ``{"holder", "is_holder"}``, or the refusal ``client_held`` or
            ``client_binary_invalid``.
        """
        account = _account_of(peer)
        with self._lock:
            self._free_when_ended()
            if verb == VERB_HOLD and account and not self._is_holder(peer):
                if self._holder is not None:
                    holder = _account_of(self._holder)
                    self._log(
                        f"hold from {account} refused: the client of {holder} "
                        "holds this machine"
                    )
                    return client_held(holder)
                if not self._hold_for(peer):
                    return client_binary_invalid()
            holder = _account_of(self._holder)
            return {
                "holder": holder,
                "is_holder": _is_same_account(holder, account),
            }

    def holder(self, peer) -> "dict | None":
        """The holder, when a peer is its process.

        Args:
            peer: The asking account and process, ``{"account", "pid"}``.

        Returns:
            The holder's peer as its ``hold`` read it; None when nobody
            holds the machine, the holder has ended, or ``peer`` is another
            process.
        """
        with self._lock:
            self._free_when_ended()
            return dict(self._holder) if self._is_holder(peer) else None

    def is_held(self) -> bool:
        """Whether a running client holds the machine.

        Returns:
            True while the holding process runs.
        """
        with self._lock:
            self._free_when_ended()
            return self._holder is not None

    def close(self) -> None:
        """Forget the holder and close its watch. Idempotent."""
        with self._lock:
            self._release()

    def _is_holder(self, peer) -> bool:
        """Whether a peer is the holding account and process; under the lock."""
        return (
            self._holder is not None
            and bool(_pid_of(peer))
            and _pid_of(peer) == _pid_of(self._holder)
            and _is_same_account(_account_of(self._holder), _account_of(peer))
        )

    def _free_when_ended(self) -> None:
        """Forget a holder whose process has ended; under the lock."""
        if self._holder is None or self._is_holder_running():
            return
        self._log(
            f"the client of {_account_of(self._holder)} that held this machine "
            "has ended"
        )
        self._release()

    def _is_holder_running(self) -> bool:
        """Whether the holding process still runs; under the lock."""
        try:
            return bool(self._watch.is_running())
        except OSError:
            return False

    def _hold_for(self, peer: dict) -> bool:
        """Make a running client process the holder; under the lock.

        The program is read while the watch is open, and the process is
        checked again after the read. A process id reused meanwhile fails
        the second check.

        Returns:
            False for a process that cannot be watched, has ended, or whose
            program is not the installed client.
        """
        account, pid = _account_of(peer), _pid_of(peer)
        if not pid:
            self._log(f"hold from {account} refused: its process was not read")
            return False
        try:
            watch = self._watch_process(pid)
        except (OSError, NotImplementedError) as error:
            self._log(f"hold from {account} refused: no watch on {pid}: {error}")
            return False
        try:
            is_client = bool(watch.is_client_program()) and bool(watch.is_running())
        except OSError as error:
            self._log(f"hold from {account} refused: {pid} was not read: {error}")
            is_client = False
        if not is_client:
            self._log(
                f"hold from {account} refused: process {pid} is not the "
                "installed client"
            )
            _close(watch)
            return False
        self._holder = dict(peer, account=account, pid=pid)
        self._watch = watch
        self._log(f"the client of {account} holds this machine")
        return True

    def _release(self) -> None:
        """Forget the holder and close its watch; under the lock."""
        watch = self._watch
        self._holder = None
        self._watch = None
        if watch is not None:
            _close(watch)
