"""The client's own update: whether a newer client exists, and the install of it.

The state document's ``client_update`` is this object's row: ``version``,
the newest client when it is newer than this one, else
empty; ``job``, empty, ``checking`` or ``updating``; ``checked_at``, when
the last check ended; ``download``, the update's numbers until its install
starts, else None; and ``last_error``. A check reads ``latest.json``
from the release sites the build stamped, at start, every
``CLIENT_UPDATE_CHECK_INTERVAL_S`` and at **Check for updates**. A check at
start or on the interval that failed is tried again after
``CLIENT_UPDATE_RETRY_FIRST_S``, doubling, ``CLIENT_UPDATE_RETRY_COUNT``
times, its job ``checking`` and no error on the row until the last try; a
press during a wait reads at once and ends the job with that read. An update
reads the release's ``SHA256SUMS``, downloads this machine's package into a
directory of its own under the system's temporary directory, checks it, and
hands it to the platform's installer, which asks for the administrator's
consent and brings the new client back. A cancel before that leaves the row
as it was before the press. A press while a job runs is dropped
and logged; the next start removes what an update left in the temporary
directory.

Not pure: reads the network, writes files and starts the installer.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import collections
import os
import shutil
import tempfile
import threading
import time

from neutrino_client.constants import (
    CLIENT_UPDATE_CHECK_INTERVAL_S,
    CLIENT_UPDATE_CHECKSUMS_NAME,
    CLIENT_UPDATE_DIR_PREFIX,
    CLIENT_UPDATE_LATEST_NAME,
    CLIENT_UPDATE_RETRY_COUNT,
    CLIENT_UPDATE_RETRY_FIRST_S,
    CLIENT_UPDATE_SPEED_WINDOW_S,
    CLIENT_UPDATE_TELL_S,
)
from neutrino_client.core import client_release, release_fetch
from neutrino_client.core.monotonic_wait import MonotonicEvent
from neutrino_client.exceptions import (
    ClientUpdateCancelledError,
    ClientUpdateError,
    PlatformUnsupportedError,
)

JOB_CHECKING = "checking"
JOB_UPDATING = "updating"


def _start_daemon_thread(target) -> None:
    threading.Thread(target=target, daemon=True).start()


class ClientUpdater:
    """The Update card's one job and what it last found."""

    def __init__(
        self,
        *,
        version: str,
        sites,
        machine: dict,
        platform,
        log=print,
        on_change=None,
        start_thread=None,
        clock=time.time,
        opener=release_fetch.open_url,
        temp_dir: str = "",
    ):
        """
        Args:
            version: This client's version.
            sites: The release sites the build stamped; empty in a checkout.
            machine: ``{os, family, arch}`` of this machine.
            platform: The platform whose ``install_update`` takes a package.
            log: Called with one line per check and update.
            on_change: Called with nothing after every change of the row.
            start_thread: ``start_thread(target)`` runs a job; None uses a
                daemon thread. Tests pass one that runs inline.
            clock: Seconds since the epoch.
            opener: What reads a site's file, :func:`release_fetch.open_url`.
            temp_dir: Where the package directories are made; empty is the
                system's temporary directory.
        """
        self._version = version
        self._sites = tuple(sites or ())
        self._machine = dict(machine)
        self._platform = platform
        self._log = log
        self._on_change = on_change
        self._start_thread = (
            start_thread if start_thread is not None else _start_daemon_thread
        )
        self._clock = clock
        self._opener = opener
        self._temp_dir = temp_dir or tempfile.gettempdir()
        self._lock = threading.Lock()
        self._newer = ""
        self._job = ""
        self._checked_at: "float | None" = None
        self._last_error: "dict | None" = None
        # The numbers of the update's download and what cancels it, both None
        # once its install starts.
        self._download: "dict | None" = None
        self._cancel: "MonotonicEvent | None" = None
        self._stop = MonotonicEvent()
        # Set by a press or a stop during a scheduled check's wait to try
        # again; ``_is_retry_waiting`` while that wait runs.
        self._wake = MonotonicEvent()
        self._is_retry_waiting = False

    def row(self) -> dict:
        """The state document's ``client_update``.

        Returns:
            ``{version, job, checked_at, download, last_error}``, ``download``
            as ``{site, received_bytes, total_bytes, speed_bytes}``.
        """
        with self._lock:
            return {
                "version": self._newer,
                "job": self._job,
                "checked_at": self._checked_at,
                "download": dict(self._download) if self._download else None,
                "last_error": dict(self._last_error) if self._last_error else None,
            }

    def start(self) -> None:
        """Remove what an earlier update left, then check now and every interval."""
        self._remove_leftovers()
        _start_daemon_thread(self._check_forever)

    def stop(self) -> None:
        """End the checks on their interval."""
        self._stop.set()
        self._wake.set()

    def check(self) -> None:
        """**Check for updates**: read ``latest.json`` now, as a job; during a
        scheduled check's wait to try again, that check reads now."""
        with self._lock:
            is_retry_waiting = self._is_retry_waiting
        if is_retry_waiting:
            self._wake.set()
            return
        if not self._take_job(JOB_CHECKING):
            return
        self._start_thread(self._run_check)

    def update(self) -> None:
        """**Update to <version>**: download, check and hand over the package."""
        with self._lock:
            is_known = bool(self._newer)
        if not is_known:
            self._log("an update asked with no newer client known; dropped")
            return
        if not self._take_job(JOB_UPDATING):
            return
        self._start_thread(self._run_update)

    def cancel_update(self) -> None:
        """**Cancel**: end the update while its package downloads. Once the
        installer has the package it is too late, and the press is dropped."""
        with self._lock:
            if self._cancel is not None:
                self._cancel.set()

    # --- the jobs ---

    def _check_forever(self) -> None:
        """Check at start and every interval, skipping a turn a job holds."""
        while not self._stop.is_set():
            if self._take_job(JOB_CHECKING):
                self._check_with_retries()
            self._stop.wait(CLIENT_UPDATE_CHECK_INTERVAL_S)

    def _check_with_retries(self) -> None:
        """Read until one read finds the newest release, the last try fails,
        or a press during a wait reads once more, then end the job."""
        wait_s = CLIENT_UPDATE_RETRY_FIRST_S
        newer, failure = self._read_newest()
        for _ in range(CLIENT_UPDATE_RETRY_COUNT):
            if failure is None or self._stop.is_set():
                break
            self._log(
                f"the update check failed: {failure['code']}; again in {wait_s} s"
            )
            with self._lock:
                self._is_retry_waiting = True
                self._wake.clear()
            is_woken = self._wake.wait(wait_s)
            with self._lock:
                self._is_retry_waiting = False
            if self._stop.is_set():
                break
            newer, failure = self._read_newest()
            if is_woken:
                break
            wait_s *= 2
        self._end_check(newer, failure)

    def _take_job(self, job: str) -> bool:
        """Start a job when none runs, and say so in the row.

        Returns:
            Whether the job was taken; a press while another runs is dropped.
        """
        with self._lock:
            if self._job:
                running = self._job
            else:
                running = ""
                self._job = job
                self._last_error = None
                if job == JOB_UPDATING:
                    self._cancel = MonotonicEvent()
                    self._download = _numbers(release_fetch.FileProgress(), 0)
        if running:
            self._log(f"{job} asked while {running}; dropped")
            return False
        self._changed()
        return True

    def _run_check(self) -> None:
        """Read the newest release's version, and end the job."""
        self._end_check(*self._read_newest())

    def _read_newest(self) -> tuple:
        """One read of the release sites.

        Returns:
            ``(newer, failure)``: the newer version or empty, and None or
            the refusal as ``{code, params}``.
        """
        try:
            return self._newest_if_newer(), None
        except ClientUpdateError as error:
            return "", {"code": error.code, "params": dict(error.params)}

    def _end_check(self, newer: str, failure: "dict | None") -> None:
        """End the check's job with what its last read found."""
        with self._lock:
            self._job = ""
            self._checked_at = self._clock()
            if failure is None:
                self._newer = newer or ""
            self._last_error = failure
        if failure is not None:
            self._log(f"the update check failed: {failure['code']}")
        elif newer:
            self._log(f"neutrino_client {newer} is out")
        self._changed()

    def _run_update(self) -> None:
        """Download, check and hand over the package, and end the job."""
        with self._lock:
            version = self._newer
        failure = None
        try:
            path, kind = self._download_package(version)
            self._platform.install_update(path, kind=kind)
        except ClientUpdateCancelledError:
            self._log(f"the update to {version} was cancelled")
        except ClientUpdateError as error:
            failure = {"code": error.code, "params": dict(error.params)}
        except PlatformUnsupportedError as error:
            failure = {"code": error.code, "params": {}}
        with self._lock:
            self._job = ""
            self._last_error = failure
        if failure is not None:
            self._log(f"the update to {version} failed: {failure['code']}")
        self._changed()

    def _newest_if_newer(self) -> str:
        """The newest release's version when it is newer than this client.

        Returns:
            The version, or empty.

        Raises:
            ClientUpdateError: ``update_not_packaged`` with no release site,
                ``download_failed`` when no site answered.
        """
        sources = client_release.latest_addresses(self._sites)
        if not sources:
            raise ClientUpdateError("update_not_packaged")
        latest, _ = release_fetch.fetch_document(
            CLIENT_UPDATE_LATEST_NAME,
            sources,
            client_release.latest_version,
            opener=self._opener,
            log=self._log,
        )
        return latest if client_release.is_newer(self._version, latest) else ""

    def _download_package(self, version: str) -> tuple:
        """Download the package on a thread of its own, telling its numbers,
        until it is here or the person cancels.

        Returns:
            ``(path, kind)`` of the checked package. Nothing cancels it then.

        Raises:
            ClientUpdateCancelledError: When the person cancelled; the thread
                ends by itself and removes what it downloaded.
            ClientUpdateError: As :meth:`_fetch_package` raises it.
        """
        cancel = self._cancel
        progress = release_fetch.FileProgress()
        outcome = []

        def fetch() -> None:
            try:
                outcome.append(self._fetch_package(version, progress, cancel))
            except (ClientUpdateCancelledError, ClientUpdateError) as error:
                outcome.append(error)

        thread = threading.Thread(target=fetch, daemon=True)
        thread.start()
        samples = collections.deque()
        while thread.is_alive() and not cancel.wait(CLIENT_UPDATE_TELL_S):
            speed = _speed(samples, progress.received_bytes)
            with self._lock:
                self._download = _numbers(progress, speed)
            self._changed()
        with self._lock:
            is_cancelled = cancel.is_set()
            self._cancel = self._download = None
        if is_cancelled:
            raise ClientUpdateCancelledError()
        self._changed()
        if isinstance(outcome[0], Exception):
            raise outcome[0]
        return outcome[0]

    def _fetch_package(self, version: str, progress, cancel) -> tuple:
        """Read the release's digests, then download and check its package.

        Returns:
            ``(path, kind)`` of the package.

        Raises:
            ClientUpdateCancelledError: When ``cancel`` was set.
            ClientUpdateError: ``update_no_package {os, arch}`` for a release
                with none for this machine, or ``download_failed {file}``.
                Nothing is left.
        """
        addresses = client_release.release_addresses(version, self._sites)
        if not addresses:
            raise ClientUpdateError("update_not_packaged")
        listing, _ = release_fetch.fetch_document(
            CLIENT_UPDATE_CHECKSUMS_NAME,
            [f"{address}/{CLIENT_UPDATE_CHECKSUMS_NAME}" for address in addresses],
            client_release.digest_listing,
            opener=self._opener,
            log=self._log,
        )
        kind = client_release.package_kind(self._machine)
        arch = str(self._machine.get("arch", "") or "")
        name, sha256 = client_release.find_package(listing, kind, arch)
        if not name:
            raise ClientUpdateError(
                "update_no_package",
                {"os": str(self._machine.get("os", "") or ""), "arch": arch},
            )
        try:
            directory = tempfile.mkdtemp(
                prefix=CLIENT_UPDATE_DIR_PREFIX, dir=self._temp_dir
            )
        except OSError as error:
            self._log(f"no directory for {name}: {error}")
            raise ClientUpdateError(
                release_fetch.CODE_DOWNLOAD_FAILED, {"file": name}
            ) from error
        try:
            path = release_fetch.fetch_file(
                name,
                [f"{address}/{name}" for address in addresses],
                sha256,
                os.path.join(directory, name),
                opener=self._opener,
                log=self._log,
                progress=progress,
                cancel=cancel,
            )
        except (ClientUpdateCancelledError, ClientUpdateError):
            shutil.rmtree(directory, ignore_errors=True)
            raise
        self._log(f"{name} matches its {CLIENT_UPDATE_CHECKSUMS_NAME} line")
        return path, kind

    def _remove_leftovers(self) -> None:
        """Remove every package directory an earlier update made."""
        try:
            names = os.listdir(self._temp_dir)
        except OSError:
            return
        for name in names:
            if name.startswith(CLIENT_UPDATE_DIR_PREFIX):
                shutil.rmtree(os.path.join(self._temp_dir, name), ignore_errors=True)

    def _changed(self) -> None:
        if self._on_change is not None:
            self._on_change()


def _numbers(progress, speed: int) -> dict:
    """A download's numbers as the row's ``download``."""
    return {
        "site": progress.site,
        "received_bytes": progress.received_bytes,
        "total_bytes": progress.total_bytes,
        "speed_bytes": speed,
    }


def _speed(samples, received: int) -> int:
    """Bytes per second over the last seconds, the newest reading added."""
    now = time.monotonic()
    samples.append((now, received))
    while now - samples[0][0] > CLIENT_UPDATE_SPEED_WINDOW_S:
        samples.popleft()
    first_at, first = samples[0]
    return int(max(received - first, 0) / max(now - first_at, CLIENT_UPDATE_TELL_S))
