"""Reading a public list once a day.

A vendor's new price and a new exchange rate are no write anybody makes on
the hub, so this reads each list at the panel's start when the copy in force
is more than ``AI_DAILY_READ_INTERVAL_S`` old, and every
``AI_DAILY_READ_INTERVAL_S`` after, as the hub's own connection
(hub_components/ai.md, "Prices"). A read that fails is tried again after
``AI_DAILY_READ_RETRY_S``; a download the checks refuse waits for the next
day's read.
"""

import logging
import threading

from neutrino_hub.modules.ai.constants import (
    AI_DAILY_READ_INTERVAL_S,
    AI_DAILY_READ_RETRY_S,
)
from neutrino_hub.modules.ai.model_prices import (
    PRICES_FAILED,
    next_read_wait_s,
    seconds_until_due,
)
from neutrino_hub.utils.monotonic_wait import MonotonicEvent

LOGGER = logging.getLogger(__name__)


class PanelDailyReadSampler:
    """Reads one public list on a daemon thread."""

    def __init__(self, *, name: str, refresh, held):
        """
        Args:
            name: What the thread and the log call the list.
            refresh: Reads the list once and returns ``written``,
                ``refused`` or ``failed``.
            held: Returns the copy in force with its ``fetched_at``, None for
                none.
        """
        self._name = name
        self._refresh = refresh
        self._held = held
        self._is_stopped = MonotonicEvent()
        self._thread: "threading.Thread | None" = None

    def start(self) -> None:
        """Run the read loop on a daemon thread; a second start is a no-op."""
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, name=self._name, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop the loop; the read in flight finishes."""
        self._is_stopped.set()

    def read_once(self) -> str:
        """Read the list once.

        Returns:
            ``written``, ``refused`` or ``failed``.
        """
        try:
            return self._refresh()
        except Exception:  # noqa: BLE001 - the loop must outlive one read
            LOGGER.exception("the daily read of %s failed", self._name)
            return PRICES_FAILED

    def first_wait_s(self) -> float:
        """How long the panel's start waits before its first read.

        Returns:
            0 when the copy in force is the interval old, else what is left
            of the interval.
        """
        fetched_at = (self._held() or {}).get("fetched_at", "")
        return seconds_until_due(fetched_at, interval_s=AI_DAILY_READ_INTERVAL_S)

    def _loop(self) -> None:
        wait_s = self.first_wait_s()
        while not self._is_stopped.wait(wait_s):
            wait_s = next_read_wait_s(
                self.read_once(),
                interval_s=AI_DAILY_READ_INTERVAL_S,
                retry_s=AI_DAILY_READ_RETRY_S,
            )
