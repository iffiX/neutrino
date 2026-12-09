"""Reading every module's publisher feeds once a day.

A publisher's new release is no write anybody makes on the hub, so nothing
else would list it. This reads every manifest's feeds through the fetcher,
every ``DEVICE_MODULE_RELEASES_INTERVAL_S``, into the module releases store the
version routes read (module_install.md, "Module versions"), every module at
once and each module's lists written as its read ends, each read waiting
``DEVICE_MODULE_RELEASES_WAIT_S`` for data at each wait. While a module with a
feed holds no list, the next read comes ``DEVICE_MODULE_RELEASES_RETRY_S``
after the last, the wait doubling at each read that still leaves one without
a list, up to ``DEVICE_MODULE_RELEASES_RETRY_MAX_S``. A panel's start counts
its first wait from the last good read, and reads at once while the store
lists no version. A read that fails leaves the last list. After each read the
sampler calls its ``on_read``, which runs the modules' automatic update.
"""

import logging
import threading

from neutrino_hub.modules.devices.constants import (
    DEVICE_MODULE_RELEASES_INTERVAL_S,
    DEVICE_MODULE_RELEASES_RETRY_MAX_S,
    DEVICE_MODULE_RELEASES_RETRY_S,
    DEVICE_MODULE_RELEASES_WAIT_S,
)
from neutrino_hub.modules.devices.module_releases import (
    ModuleReleaseReader,
    modules_with_feeds,
)
from neutrino_hub.utils.monotonic_wait import MonotonicEvent
from neutrino_hub.utils.source_fetch import SourceFetcher

LOGGER = logging.getLogger(__name__)


class PanelReleaseSampler:
    """Reads the module release feeds on a daemon thread."""

    def __init__(
        self,
        *,
        store,
        fetcher=None,
        interval_s: float = DEVICE_MODULE_RELEASES_INTERVAL_S,
        retry_s: float = DEVICE_MODULE_RELEASES_RETRY_S,
        retry_max_s: float = DEVICE_MODULE_RELEASES_RETRY_MAX_S,
        feed_modules=modules_with_feeds,
        on_read=None,
    ):
        """
        Args:
            store: The :class:`ModuleReleaseStore` the read lands in.
            fetcher: The :class:`SourceFetcher` the feeds are read with; None
                makes one whose document reads wait
                ``DEVICE_MODULE_RELEASES_WAIT_S`` for data.
            interval_s: Seconds between reads.
            retry_s: Seconds before the next read while a module with a
                feed holds no list, doubled at each read that leaves one
                without a list.
            retry_max_s: The most that wait doubles to.
            feed_modules: Returns the modules whose manifests name a feed.
            on_read: Called with no argument after each read that did not
                fail; None calls nothing.
        """
        self._store = store
        self._reader = ModuleReleaseReader(
            fetcher=(
                fetcher
                if fetcher is not None
                else SourceFetcher(document_wait_s=DEVICE_MODULE_RELEASES_WAIT_S)
            ),
            store=store,
        )
        self._interval_s = interval_s
        self._retry_s = retry_s
        self._retry_max_s = retry_max_s
        self._feed_modules = feed_modules
        self._on_read = on_read
        self._is_stopped = MonotonicEvent()
        self._thread: "threading.Thread | None" = None

    def start(self) -> None:
        """Run the read loop on a daemon thread; a second start is a no-op."""
        if self._thread is not None:
            return
        self._thread = threading.Thread(
            target=self._loop, name="panel_releases", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        """Stop the loop; the read in flight finishes."""
        self._is_stopped.set()

    def read_once(self) -> bool:
        """Read every feed once.

        Returns:
            True when the store was written.
        """
        try:
            self._reader.read()
        except (OSError, ValueError) as error:
            LOGGER.warning("module releases not read: %s", error)
            return False
        if self._on_read is not None:
            self._on_read()
        return True

    def _loop(self) -> None:
        retry_s = self._retry_s
        wait_s = self._store.seconds_until_due(
            retry_s if self._is_list_missing() else self._interval_s
        )
        while not self._is_stopped.wait(wait_s):
            self.read_once()
            if self._is_list_missing():
                wait_s = retry_s
                retry_s = min(retry_s * 2, self._retry_max_s)
            else:
                wait_s = self._interval_s
                retry_s = self._retry_s

    def _is_list_missing(self) -> bool:
        """Whether a module with a feed holds no list."""
        return bool(self._store.modules_without_list(self._feed_modules()))
