"""The AI gateway's providers generated from the machines' local engines.

An engine is a module whose row is marked ``is_engine``. While it serves, its
machine's report carries its port and its chat models, each with its two
context lengths, and that report is all the hub knows of it (hub_components/
ai.md, "Every machine's engines"). The table keeps one row per module and
machine, stores the rows under the state root, where every render of the
gateway reads them, and keeps the models of a machine that is offline or
whose engine is stopped for the context lengths. Each engine has a key the
hub makes and seals in the module's file.

Not pure: holds a thread, writes the stored rows and the modules' files.
"""

import logging
import secrets
import threading
import time

from neutrino_hub.exceptions import VaultLockedError
from neutrino_hub.modules.ai.context_lengths import AiEnginePoolMachine
from neutrino_hub.modules.channel.constants import CHANNEL_MODULE_STATE_ABSENT
from neutrino_hub.modules.cliproxyapi.ops import (
    read_engines,
    remove_retired_engine_files,
    write_engines,
)
from neutrino_hub.modules.credentials.vault import seal_bytes
from neutrino_hub.modules.devices.constants import (
    DEVICE_ENGINE_KEY_KEY,
    DEVICE_ENGINE_OFFLINE_AFTER_S,
)
from neutrino_hub.modules.devices.module_table import module_row
from neutrino_hub.utils.json_file import CONFIG_WRITE_LOCK
from neutrino_hub.utils.monotonic_wait import MonotonicEvent

LOGGER = logging.getLogger(__name__)

PORT_MAX = 65535


def reported_engine(details) -> "dict | None":
    """The engine one module's row reports. Pure.

    Args:
        details: The row's ``details`` in the machine's report.

    Returns:
        ``{port, models}``, each model ``{name, setting_context_length,
        trained_context_length}``, a length 0 where the row names none; None
        for a module that does not serve.
    """
    engine = details.get("engine") if isinstance(details, dict) else None
    if not isinstance(engine, dict):
        return None
    port = engine.get("port")
    if isinstance(port, bool) or not isinstance(port, int) or not 0 < port <= PORT_MAX:
        return None
    return {
        "port": port,
        "models": [
            {
                "name": str(model["name"]),
                "setting_context_length": _count(model.get("setting_context_length")),
                "trained_context_length": _count(model.get("trained_context_length")),
            }
            for model in engine.get("models") or []
            if isinstance(model, dict) and model.get("name")
        ],
    }


def ensure_engine_key(store, device_id: str, module: str) -> bool:
    """Make one engine's key and seal it in the module's file, once.

    A locked vault seals nothing, and the next report or press tries again.

    Args:
        store: The desired state store.
        device_id: The machine.
        module: The engine.

    Returns:
        Whether a key was made.

    Raises:
        OSError: When the file cannot be written.
    """
    sealed = module_row(module).sealed_field(DEVICE_ENGINE_KEY_KEY)
    if store.read(device_id, module).get(sealed.key):
        return False
    with CONFIG_WRITE_LOCK:
        held = store.read(device_id, module)
        if held.get(sealed.key):
            return False
        try:
            value = seal_bytes(
                secrets.token_urlsafe(sealed.secret_bytes).encode(), sealed.aad
            )
        except VaultLockedError:
            return False
        store.write(device_id, module, {**held, sealed.key: value})
    return True


class EngineProviderTable:
    """One row per engine and machine, kept in step with the reports and stored when it changes."""

    def __init__(
        self,
        *,
        on_change,
        offline_after_s: float = DEVICE_ENGINE_OFFLINE_AFTER_S,
    ):
        """
        Args:
            on_change: Called after the stored rows changed.
            offline_after_s: How long after a new control connection a
                machine that has not reported is taken as gone.
        """
        self._on_change = on_change
        self._offline_after_s = offline_after_s
        self._lock = threading.Lock()
        self._wake = MonotonicEvent()
        self._is_stopped = threading.Event()
        self._thread: "threading.Thread | None" = None
        # The port each engine last reported, by ``(module, device id)``.
        self._ports: dict = {}
        # ``(module, device id)`` to ``{address, models}``, ``address`` empty
        # while the engine does not serve; None until the stored rows are read.
        self._rows: "dict | None" = None
        # The rows as last stored.
        self._stored: dict = {}
        # When the machines that have not reported are taken as gone, on the
        # monotonic clock.
        self._due_at: "float | None" = time.monotonic() + offline_after_s

    def port(self, module: str, device_id: str) -> int:
        """The port one engine last reported on this control connection.

        Args:
            module: The engine.
            device_id: The machine.

        Returns:
            The port; 0 while it does not serve.
        """
        with self._lock:
            return self._ports.get((module, device_id), 0)

    def follow(
        self, module: str, device_id: str, engine: "dict | None", address: str = ""
    ) -> None:
        """Take one report's word on one engine.

        Args:
            module: The engine.
            device_id: The machine.
            engine: What :func:`reported_engine` read.
            address: The hub's forward to the engine's port, empty while
                there is none.
        """
        key = (module, device_id)
        with self._lock:
            rows = self._load()
            if engine is None:
                self._ports.pop(key, None)
                self._close(key)
            else:
                self._ports[key] = engine["port"]
                rows[key] = {"address": address, "models": engine["models"]}
            is_changed = rows != self._stored
        if is_changed:
            self._wake.set()

    def drop(self, device_id: str) -> None:
        """Take a machine's engines out of the gateway, their models kept for the lengths: it went offline.

        Args:
            device_id: The machine.
        """
        with self._lock:
            for key in [held for held in self._load() if held[1] == device_id]:
                self._close(key)
            is_changed = self._rows != self._stored
        if is_changed:
            self._wake.set()

    def forget(self, device_id: str, module: str = "") -> None:
        """Take engines out with their models: a module uninstalled, or a machine removed.

        Args:
            device_id: The machine.
            module: The engine; empty for every one of the machine's.
        """
        with self._lock:
            rows = self._load()
            for key in [held for held in rows if held[1] == device_id]:
                if module in ("", key[0]):
                    del rows[key]
                    self._ports.pop(key, None)
            is_changed = rows != self._stored
        if is_changed:
            self._wake.set()

    def forget_all(self) -> None:
        """Hold no machine's word and keep every provider: a new control connection to the transport.

        A machine that reports nothing for the time given is then taken as
        gone.
        """
        with self._lock:
            self._ports.clear()
            self._due_at = time.monotonic() + self._offline_after_s
        self._wake.set()

    def start(self) -> None:
        """Settle on a daemon thread from now on; a second start is a no-op."""
        if self._thread is not None:
            return
        remove_retired_engine_files()
        self._thread = threading.Thread(
            target=self._loop, name="engine_providers", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        """Stop the thread; the settle in flight finishes."""
        self._is_stopped.set()
        self._wake.set()

    def settle(self, *, is_due: bool = False) -> bool:
        """Store the rows when they changed, and say so.

        Args:
            is_due: Whether the machines that have not reported are taken as
                gone.

        Returns:
            Whether the rows changed.

        Raises:
            OSError: When the rows cannot be stored.
        """
        with self._lock:
            rows = self._load()
            if is_due:
                for key in [held for held in rows if held not in self._ports]:
                    self._close(key)
            if rows == self._stored:
                return False
            stored = {key: dict(row) for key, row in rows.items()}
        write_engines(
            [
                {"module": module, "device_id": device_id, **stored[module, device_id]}
                for module, device_id in sorted(stored)
            ]
        )
        with self._lock:
            self._stored = stored
        self._on_change()
        return True

    def _loop(self) -> None:
        """Settle at each wake, and once when the machines that have not reported are due."""
        while not self._is_stopped.is_set():
            with self._lock:
                due_at = self._due_at
            self._wake.wait(
                None if due_at is None else max(0.0, due_at - time.monotonic())
            )
            self._wake.clear()
            if self._is_stopped.is_set():
                return
            with self._lock:
                is_due = self._due_at is not None and time.monotonic() >= self._due_at
                if is_due:
                    self._due_at = None
            try:
                self.settle(is_due=is_due)
            except Exception:  # noqa: BLE001 - the loop must outlive one settle
                LOGGER.exception("the gateway's engine providers did not settle")

    def _close(self, key: tuple) -> None:
        """Leave one row its models alone. Call with the lock held."""
        row = self._load().get(key)
        if row is not None:
            self._rows[key] = {**row, "address": ""}

    def _load(self) -> dict:
        """The rows, read from the stored ones the first time. Call with the lock held."""
        if self._rows is None:
            self._rows = {
                (row["module"], row["device_id"]): {
                    "address": row["address"],
                    "models": row["models"],
                }
                for row in read_engines()
            }
            self._stored = {key: dict(row) for key, row in self._rows.items()}
        return self._rows


def pool_machines(engines: list, *, names: dict, want_of) -> list:
    """Every installed engine with the models it holds, as the context lengths count it.

    Args:
        engines: The stored rows, as :func:`read_engines` gives them.
        names: Device id to what the hub calls the machine, for every stored
            device; a machine not among them is left out.
        want_of: Called with ``(device id, module)``; the module's ``want``.
            An engine with none, or wanted ``absent``, is left out.

    Returns:
        :class:`AiEnginePoolMachine` each.
    """
    return [
        AiEnginePoolMachine(
            module=row["module"],
            device_id=row["device_id"],
            name=names[row["device_id"]] or row["device_id"],
            models={model["name"]: model for model in row["models"]},
        )
        for row in engines
        if row["device_id"] in names
        and want_of(row["device_id"], row["module"])
        not in ("", CHANNEL_MODULE_STATE_ABSENT)
    ]


def _count(value) -> int:
    """A token count, 0 for anything that is not a positive whole number."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(value, 0)
