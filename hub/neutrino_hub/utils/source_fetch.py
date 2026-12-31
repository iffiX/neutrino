"""Fetching a file or a document from every address that serves the same bytes.

Every download the hub makes names a list of sources and the digest of what
they serve, so every source is equal and the best one serves. A file's
download probes every source at once with a Range request for its first
bytes, ranks the ones that answered by a total of half the speed score and
half the latency score, starts on the first, measures the others again at
the current offset while enough of the download is left, moves to one whose
total is clearly higher, resumes on the next source when one
stalls or fails, and checks the digest when the last byte arrives. A slow
source serves over several connections (``range_fetch.py``), and a checked
download that was cut goes on from its partial (``partial_file.py``). The
digest is a sha256, a SHA-512 in npm's integrity form, or the git tree of a gzip
tarball's files; a file whose publisher names no digest is named by its
address and checked by nothing. A document, a version list or a
``latest.json``, is read from every source at once and the first valid
answer wins. Nothing remembers a past result.

When every source fails, :class:`DownloadFailedError` names each source and
why it failed.

Not pure: opens network connections and writes files.
"""

import base64
import binascii
import collections
import contextlib
import hashlib
import http.client
import os
import socket
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from neutrino_hub.exceptions import DownloadFailedError, DownloadTooLargeError
from neutrino_hub.utils.constants import (
    UTILS_FETCH_CHUNK_BYTES,
    UTILS_FETCH_DOCUMENT_LIMIT_BYTES,
    UTILS_FETCH_HEAD_BYTES,
    UTILS_FETCH_HEADERS,
    UTILS_FETCH_LATENCY_FLOOR_S,
    UTILS_FETCH_LATENCY_WEIGHT,
    UTILS_FETCH_MEASURE_INTERVAL_S,
    UTILS_FETCH_MOVE_FACTOR,
    UTILS_FETCH_PARALLEL_AFTER_S,
    UTILS_FETCH_PARALLEL_BELOW_BYTES_S,
    UTILS_FETCH_PARALLEL_MIN_BYTES,
    UTILS_FETCH_PARALLEL_SETTLE_S,
    UTILS_FETCH_PROBE_BYTES,
    UTILS_FETCH_PROBE_TIMEOUT_S,
    UTILS_FETCH_PROGRESS_INTERVAL_S,
    UTILS_FETCH_PROGRESS_PERCENT_STEP,
    UTILS_FETCH_REPORT_INTERVAL_S,
    UTILS_FETCH_SPEED_WEIGHT,
    UTILS_FETCH_SPEED_WINDOW_S,
    UTILS_FETCH_STALL_S,
)
from neutrino_hub.utils.download_route import (
    is_proxied,
    release_file_parts,
    route_to,
)
from neutrino_hub.utils.git_tree import GIT_TREE_PREFIX, is_git_tree, tar_gz_tree_hex
from neutrino_hub.utils.partial_file import PartialFile
from neutrino_hub.utils.range_fetch import RangeFetch
from neutrino_hub.utils.tls_trust import public_ssl_context

DIGEST_PREFIX = "sha256:"
# npm's ``integrity``: the base64 of a tarball's SHA-512.
INTEGRITY_PREFIX = "sha512-"
INTEGRITY_BYTES = 64
# The hex characters of a git tree's SHA-1.
GIT_TREE_HEX_CHARS = 40
# The digest of a file whose publisher names none: this prefix and the
# SHA-256 of the file's address in hex. It names the file in the cache and
# checks none of its bytes.
UNCHECKED_PREFIX = "none:"
# The reasons a source fails, as ``download_failed`` names them.
REASON_UNREACHABLE = "unreachable"
REASON_TIMEOUT = "timeout"
REASON_STALLED = "stalled"
REASON_DIGEST_MISMATCH = "digest_mismatch"
REASON_HTTP = "http_{status}"
DETAIL_LIMIT = 200
# The shortest span a speed is measured over, so bytes that arrived in one
# read give a finite speed.
SPEED_SPAN_MIN_S = 0.001


@dataclass(frozen=True)
class DownloadProgress:
    """How far one download is.

    Attributes:
        file: The file's name.
        site: The host serving it.
        received_bytes: How many bytes are here, those of an earlier start
            among them.
        total_bytes: The whole file's size, 0 while unknown.
        speed_bytes: Bytes per second over the last seconds.
        connections: How many connections serve it.
    """

    file: str
    site: str
    received_bytes: int
    total_bytes: int
    speed_bytes: int
    connections: int = 1


class DownloadedFile:
    """One finished download in a temporary file, not yet in its place.

    Attributes:
        path: The temporary file.
        size: How many bytes it holds.
        digest_hex: Their digest in hex, of the algorithm the download's
            digest names.
        head: Its first bytes, for a check of what kind of file it is.
        source: The source that served its last byte.
    """

    def __init__(
        self, *, path: Path, size: int, digest_hex: str, head: bytes, source: str = ""
    ):
        """
        Args:
            path: The temporary file.
            size: How many bytes it holds.
            digest_hex: Their digest, in hex.
            head: Its first bytes.
            source: The source that served its last byte.
        """
        self.path = path
        self.size = size
        self.digest_hex = digest_hex
        self.head = head
        self.source = source

    def place(self, target: Path) -> None:
        """Move the file to where it is kept, in one rename.

        Args:
            target: Its place, in the same directory.

        Raises:
            OSError: When it cannot be moved; the temporary file is gone.
        """
        try:
            os.replace(self.path, target)
        except OSError:
            self.discard()
            raise

    def discard(self) -> None:
        """Delete the temporary file."""
        with contextlib.suppress(OSError):
            os.unlink(self.path)


@dataclass
class SourceProbe:
    """What one source answered to a probe or a measure.

    Attributes:
        source: The address asked.
        is_answered: Whether it answered in time with the bytes asked for.
        is_resumable: Whether it answered the Range request with part of
            the file, so a download can resume on it at an offset.
        first_byte_s: Seconds from the request to the first byte.
        speed: Bytes per second, from the first byte to the last.
        size: The whole file's size as the answer named it; 0 when unnamed.
        body: The bytes the answer carried.
        is_complete: Whether the body reached the end of the file.
        reason: Why it failed, empty when it did not; ``timeout`` for a
            source that did not answer in time, which has not failed.
        detail: The error's own words.
        link: The address that answered, after its redirects.
        score: Its total against the other sources of one ranking.
    """

    source: str
    is_answered: bool = False
    is_resumable: bool = False
    first_byte_s: float = 0.0
    speed: float = 0.0
    size: int = 0
    body: bytes = b""
    is_complete: bool = False
    reason: str = ""
    detail: str = ""
    link: str = ""
    score: float = 0.0

    @property
    def is_failed(self) -> bool:
        """Whether the answer failed the source: an error, not a late answer."""
        return bool(self.reason) and self.reason != REASON_TIMEOUT


def file_sha256(path: Path) -> str:
    """A file's SHA-256, read in chunks.

    Args:
        path: The file.

    Returns:
        The digest, in hex.

    Raises:
        OSError: When it cannot be read.
    """
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        while True:
            chunk = stream.read(UTILS_FETCH_CHUNK_BYTES)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def unchecked_digest(address: str) -> str:
    """The digest of a file whose publisher names none. Pure.

    Args:
        address: The file's address.

    Returns:
        ``none:`` and the SHA-256 of the address in hex.
    """
    return UNCHECKED_PREFIX + hashlib.sha256(address.encode("utf-8")).hexdigest()


def is_unchecked(digest: str) -> bool:
    """Whether a digest names a file whose publisher names no digest. Pure.

    Args:
        digest: The digest.

    Returns:
        True for a ``none:`` digest.
    """
    return str(digest or "").startswith(UNCHECKED_PREFIX)


def hex_of(digest: str) -> str:
    """The hex of a ``sha256:<hex>`` digest, of a ``sha512-<base64>`` integrity, of a ``git-tree:<hex>`` tree, or of a ``none:<hex>`` address.

    Args:
        digest: The digest as a manifest names it.

    Returns:
        The lowercase hex of the digest's bytes: 64 characters for a
        sha256 digest and an address's, 128 for an integrity, 40 for a tree.

    Raises:
        ValueError: For a digest of another form.
    """
    value = str(digest or "")
    if is_unchecked(value):
        hexed = value[len(UNCHECKED_PREFIX) :].lower()
        if len(hexed) != 64 or any(
            letter not in "0123456789abcdef" for letter in hexed
        ):
            raise ValueError(f"{digest!r} is no address digest")
        return hexed
    if is_git_tree(value):
        hexed = value[len(GIT_TREE_PREFIX) :].lower()
        if len(hexed) != GIT_TREE_HEX_CHARS or any(
            letter not in "0123456789abcdef" for letter in hexed
        ):
            raise ValueError(f"{digest!r} is no git tree")
        return hexed
    if value.startswith(INTEGRITY_PREFIX):
        try:
            held = base64.b64decode(value[len(INTEGRITY_PREFIX) :], validate=True)
        except (binascii.Error, ValueError) as error:
            raise ValueError(f"{digest!r} is no sha512 integrity") from error
        if len(held) != INTEGRITY_BYTES:
            raise ValueError(f"{digest!r} is no sha512 integrity")
        return held.hex()
    hexed = value[len(DIGEST_PREFIX) :].lower()
    if not value.startswith(DIGEST_PREFIX) or len(hexed) != 64:
        raise ValueError(f"{digest!r} is no sha256 digest")
    if any(letter not in "0123456789abcdef" for letter in hexed):
        raise ValueError(f"{digest!r} is no sha256 digest")
    return hexed


def digest_hash(digest: str):
    """A fresh hash of the algorithm one digest names.

    Args:
        digest: A ``sha256:<hex>`` digest or a ``sha512-<base64>`` integrity.

    Returns:
        A ``hashlib`` object: SHA-512 for an integrity, SHA-256 otherwise.
    """
    if str(digest or "").startswith(INTEGRITY_PREFIX):
        return hashlib.sha512()
    return hashlib.sha256()


def file_hex(path: Path, digest: str) -> str:
    """A file's hash in hex, of the algorithm one digest names, read in chunks.

    Args:
        path: The file.
        digest: The digest whose algorithm the file is hashed with; a git
            tree's hashes the files of the gzip tarball the file is.

    Returns:
        The hex; empty for a git tree's file that is no tarball git could
        record; for a ``none:`` digest, the digest's own hex once the file
        is there, since nothing checks its bytes.

    Raises:
        OSError: When it cannot be read.
    """
    if is_unchecked(digest):
        os.stat(path)
        return hex_of(digest)
    if is_git_tree(digest):
        try:
            return tar_gz_tree_hex(path)
        except ValueError:
            return ""
    hashed = digest_hash(digest)
    with open(path, "rb") as stream:
        while True:
            chunk = stream.read(UTILS_FETCH_CHUNK_BYTES)
            if not chunk:
                break
            hashed.update(chunk)
    return hashed.hexdigest()


def score_probes(probes: list) -> list:
    """Each answered probe with its total, the highest first.

    The speed score is the speed over the best speed, the latency score the
    best first byte over the probe's, and the total is half the one and half
    the other.

    Args:
        probes: The probes, answered or not.

    Returns:
        The answered probes by total; two equal totals keep their order.
    """
    answered = [probe for probe in probes if probe.is_answered]
    if not answered:
        return []
    best_speed = max(probe.speed for probe in answered)
    best_latency = min(_latency(probe) for probe in answered)
    for probe in answered:
        speed_score = probe.speed / best_speed if best_speed > 0 else 1.0
        probe.score = (
            UTILS_FETCH_SPEED_WEIGHT * speed_score
            + UTILS_FETCH_LATENCY_WEIGHT * best_latency / _latency(probe)
        )
    return sorted(answered, key=_minus_score)


def rank_probes(probes: list) -> list:
    """The sources that answered, the highest total of half speed and half latency first.

    Args:
        probes: The probes, answered or not.

    Returns:
        The answered probes in rank order.
    """
    return score_probes(probes)


def move_target(current: SourceProbe, measured: list, factor: float) -> str:
    """The measured source that takes over a running download, empty for none.

    Args:
        current: The current source: its speed over the last window and the
            first byte of its last probe or measure.
        measured: The answered, resumable measures of the other sources.
        factor: How many times the current source's total a source's must be.

    Returns:
        The source whose total is the highest and at least ``factor`` times
        the current source's; empty when none is.
    """
    if not measured:
        return ""
    score_probes([current, *measured])
    best = max(measured, key=_score_of)
    return best.source if best.score >= factor * current.score else ""


def failure_entry(source: str, reason: str, detail: str = "") -> dict:
    """One source of a failed download, as ``download_failed`` names it.

    Args:
        source: The address.
        reason: Why it failed.
        detail: The error's own words.

    Returns:
        ``{source, reason, detail}``.
    """
    return {"source": source, "reason": reason, "detail": detail[:DETAIL_LIMIT]}


def http_reason(status: int) -> str:
    """The reason an error status gives a source.

    Args:
        status: The HTTP status.

    Returns:
        Such as ``http_404``.
    """
    return REASON_HTTP.format(status=status)


def _latency(probe: SourceProbe) -> float:
    """The first byte a score divides by, never below the floor."""
    return max(probe.first_byte_s, UTILS_FETCH_LATENCY_FLOOR_S)


def _minus_score(probe: SourceProbe) -> float:
    """The sort key that puts the highest total first."""
    return -probe.score


def _score_of(probe: SourceProbe) -> float:
    """A probe's total, for picking the highest."""
    return probe.score


def _open_url(request: urllib.request.Request, timeout: float):
    """Open one request over the network, verifying a public host's certificate."""
    return urllib.request.urlopen(
        request, timeout=timeout, context=public_ssl_context()
    )


def _error_reason(error: BaseException) -> tuple:
    """The reason and the detail an error opening or reading a source gives.

    Args:
        error: What the open or the read raised.

    Returns:
        ``(reason, detail)``: an HTTP refusal names its status, a wait that
        ran out is ``timeout``, anything else ``unreachable``.
    """
    detail = str(error)[:DETAIL_LIMIT]
    if isinstance(error, urllib.error.HTTPError):
        return http_reason(error.code), detail
    cause = error.reason if isinstance(error, urllib.error.URLError) else error
    if isinstance(cause, (TimeoutError, socket.timeout)):
        return REASON_TIMEOUT, detail
    return REASON_UNREACHABLE, detail


def _whole_size(response) -> int:
    """The whole file's size an answer names, 0 when it names none."""
    content_range = str(response.headers.get("Content-Range", "") or "")
    if "/" in content_range:
        total = content_range.rsplit("/", 1)[-1].strip()
        if total.isdigit():
            return int(total)
    if response.status == 200:
        length = str(response.headers.get("Content-Length", "") or "")
        if length.isdigit():
            return int(length)
    return 0


def _link_of(response, source: str) -> str:
    """The address an answer came from, after its redirects."""
    return str(response.geturl() or source)


def _range_start(response) -> int:
    """The offset a 206 answer starts at, -1 when it names none."""
    content_range = str(response.headers.get("Content-Range", "") or "")
    unit, _, span = content_range.partition(" ")
    start = span.partition("-")[0].strip()
    if unit.strip() != "bytes" or not start.isdigit():
        return -1
    return int(start)


@dataclass
class _Download:
    """The state of one file's download while it runs."""

    file: str
    partial: PartialFile
    limit: int
    on_line: "Callable[[str], None] | None" = None
    on_progress: "Callable[[DownloadProgress], None] | None" = None
    # The sources in the order they are tried.
    order: list = field(default_factory=list)
    # Each failed source's entry of ``download_failed``, by source.
    failures: dict = field(default_factory=dict)
    whole_only: set = field(default_factory=set)
    # Each source's first byte at its last probe or measure.
    latencies: dict = field(default_factory=dict)
    # Each source's speed as last measured, in bytes per second.
    speeds: dict = field(default_factory=dict)
    # The sources whose speed is a whole probe's, too short to call one slow.
    unproven: set = field(default_factory=set)
    # The sources whose size emptied the partial once.
    resized: set = field(default_factory=set)
    # The address each source led to at its last answer.
    links: dict = field(default_factory=dict)
    # Whether the bytes came over several connections or two starts.
    is_pieced: bool = False


class SourceFetcher:
    """Downloads one file, or reads one document, from the fastest source."""

    def __init__(
        self,
        *,
        opener: "Callable | None" = None,
        clock: Callable[[], float] = time.monotonic,
        probe_bytes: int = UTILS_FETCH_PROBE_BYTES,
        probe_timeout_s: float = UTILS_FETCH_PROBE_TIMEOUT_S,
        measure_interval_s: float = UTILS_FETCH_MEASURE_INTERVAL_S,
        speed_window_s: float = UTILS_FETCH_SPEED_WINDOW_S,
        stall_s: float = UTILS_FETCH_STALL_S,
        move_factor: float = UTILS_FETCH_MOVE_FACTOR,
        document_wait_s: "float | None" = None,
        dial: Callable = socket.create_connection,
        context: "ssl.SSLContext | None" = None,
    ):
        """
        Args:
            opener: Called with ``(request, timeout)``; returns the response.
                None opens over the network.
            clock: Monotonic seconds; injected by tests.
            probe_bytes: How much of a file a probe or a measure asks for.
            probe_timeout_s: How long a probe waits for an answer, and then
                for its bytes.
            measure_interval_s: How often the other sources are measured.
            speed_window_s: The span the current source's speed is taken
                over.
            stall_s: How long a source may send no byte before it fails.
            move_factor: How many times faster a measured source must be to
                take over.
            document_wait_s: How long a document's read waits for data at
                each wait; None is ``probe_timeout_s``.
            dial: Opens a socket to ``(address, port)`` within a timeout, for
                a download over several connections.
            context: What those connections are verified with; None is a
                public host's.
        """
        self._open = opener if opener is not None else _open_url
        self._clock = clock
        self._probe_bytes = probe_bytes
        self._probe_timeout_s = probe_timeout_s
        self._document_wait_s = (
            probe_timeout_s if document_wait_s is None else document_wait_s
        )
        self._measure_interval_s = measure_interval_s
        self._speed_window_s = speed_window_s
        self._stall_s = stall_s
        self._move_factor = move_factor
        self._dial = dial
        self._context = context

    def fetch_file(
        self,
        *,
        file: str,
        sources: list,
        digest: str,
        directory: Path,
        limit: int,
        on_line: "Callable[[str], None] | None" = None,
        on_progress: "Callable[[DownloadProgress], None] | None" = None,
    ) -> DownloadedFile:
        """Download one file from its sources into a temporary file.

        A download that every source failed, or whose process ended, leaves
        its partial in ``directory``, and the next one of the same digest
        there goes on with it. A ``none:`` digest leaves nothing.

        Args:
            file: The file's name, as ``download_failed`` names it.
            sources: Every address that serves it.
            digest: Its ``sha256:<hex>`` digest, a ``sha512-<base64>``
                integrity, or a ``none:<hex>`` digest, which checks nothing.
            directory: Where the temporary file is made, beside its place. No
                other account writes there.
            limit: The largest file taken, in bytes.
            on_line: Called with ``hub: fetching <file> from <host>`` when a
                source starts serving, and with its progress; None writes no
                line.
            on_progress: Called with the download's numbers, at most twice a
                second; None tells nobody.

        Returns:
            The download, its digest checked.

        Raises:
            DownloadFailedError: When every source failed.
            DownloadTooLargeError: When a source names a size past ``limit``.
            ValueError: For a digest of neither form.
            OSError: When the temporary file cannot be written, or the disk
                has no room for the file.
        """
        wanted = hex_of(digest)
        listed = [str(source) for source in sources if source]
        if not listed:
            raise DownloadFailedError(file, [])
        directory.mkdir(parents=True, exist_ok=True)
        partial = PartialFile(
            directory=directory,
            file=file,
            name="" if is_unchecked(digest) else wanted,
            clock=self._clock,
        )
        state = _Download(
            file=file,
            partial=partial,
            limit=limit,
            on_line=on_line,
            on_progress=on_progress,
            is_pieced=partial.is_resumed,
        )
        is_kept = False
        try:
            source = self._fetch_checked(listed, state, digest)
            head = next(partial.read_chunks(UTILS_FETCH_HEAD_BYTES), b"")
            size = partial.size
            path = partial.finish()
        except (DownloadFailedError, KeyboardInterrupt, SystemExit):
            is_kept = True
            raise
        finally:
            partial.close(is_kept=is_kept)
        return DownloadedFile(
            path=path, size=size, digest_hex=wanted, head=head, source=source
        )

    def fetch_document(
        self,
        *,
        file: str,
        sources: list,
        parse: Callable[[bytes], object],
        limit: int = UTILS_FETCH_DOCUMENT_LIMIT_BYTES,
        headers: "dict | None" = None,
    ) -> tuple:
        """Read one document from every source at once; the first valid answer wins.

        Args:
            file: What the document is, as ``download_failed`` names it.
            sources: Every address that serves it.
            parse: Turns the bytes into the document; raises ``ValueError``
                for an answer that is not one.
            limit: The largest answer read.
            headers: More request headers, such as a registry's ``Accept``
                and its token.

        Returns:
            ``(document, source)``.

        Raises:
            DownloadFailedError: When no source gave a valid answer.
        """
        listed = [str(source) for source in sources if source]
        if not listed:
            raise DownloadFailedError(file, [])
        answers: "collections.deque" = collections.deque()
        arrived = threading.Condition()
        for source in listed:
            threading.Thread(
                target=self._read_document,
                args=(source, parse, limit, answers, arrived, dict(headers or {})),
                daemon=True,
            ).start()
        failures = {}
        with arrived:
            while len(failures) < len(listed):
                while not answers:
                    arrived.wait()
                source, document, failure = answers.popleft()
                if failure is None:
                    return document, source
                failures[source] = failure
        raise DownloadFailedError(file, [failures[source] for source in listed])

    def bearer_challenge(self, url: str) -> str:
        """The bearer challenge one address answers a request with no token with.

        Args:
            url: The address, such as a registry's ``/v2/``.

        Returns:
            The ``WWW-Authenticate`` of a 401 answer; empty for any other
            answer or none.
        """
        try:
            with self._open(
                urllib.request.Request(url, headers=dict(UTILS_FETCH_HEADERS)),
                self._probe_timeout_s,
            ):
                return ""
        except urllib.error.HTTPError as error:
            if error.code != 401:
                return ""
            return str(error.headers.get("WWW-Authenticate", "") or "")
        except (OSError, http.client.HTTPException):
            return ""

    def final_address(self, *, file: str, source: str) -> str:
        """The address one address leads to once its redirects are followed.

        Asks for the first byte alone, so a redirect to a large file reads
        none of it.

        Args:
            file: What the address names, as ``download_failed`` names it.
            source: The address.

        Returns:
            The address of the answer.

        Raises:
            DownloadFailedError: When the address gives no answer.
        """
        headers = {**UTILS_FETCH_HEADERS, "Range": "bytes=0-0"}
        try:
            with self._open(
                urllib.request.Request(source, headers=headers),
                self._document_wait_s,
            ) as response:
                return str(response.geturl() or source)
        except (OSError, http.client.HTTPException) as error:
            raise DownloadFailedError(
                file, [failure_entry(source, *_error_reason(error))]
            ) from error

    def _read_document(
        self, source, parse, limit, answers, arrived, headers=None
    ) -> None:
        """Read one source's answer and hand it to the waiting reader."""
        try:
            with self._open(
                urllib.request.Request(
                    source, headers={**UTILS_FETCH_HEADERS, **(headers or {})}
                ),
                self._document_wait_s,
            ) as response:
                body = response.read(limit + 1)
        except (OSError, http.client.HTTPException) as error:
            outcome = (source, None, failure_entry(source, *_error_reason(error)))
        else:
            try:
                if len(body) > limit:
                    raise ValueError(f"the answer is larger than {limit} bytes")
                outcome = (source, parse(body), None)
            except (ValueError, KeyError, TypeError) as error:
                outcome = (
                    source,
                    None,
                    failure_entry(source, REASON_DIGEST_MISMATCH, str(error)),
                )
        with arrived:
            answers.append(outcome)
            arrived.notify_all()

    def _probe_all(self, sources: list, *, offset: int) -> list:
        """Probe every source at once at one offset.

        Args:
            sources: The addresses.
            offset: Where the probe's Range starts.

        Returns:
            One probe per source, in the order given.
        """
        probes = [SourceProbe(source=source) for source in sources]
        threads = [
            threading.Thread(
                target=self._probe_into, args=(probes, index, offset), daemon=True
            )
            for index in range(len(probes))
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return probes

    def _probe_into(self, probes: list, index: int, offset: int) -> None:
        """Probe one source and keep its answer in its slot."""
        probes[index] = self.probe(probes[index].source, offset=offset)

    def probe(self, source: str, *, offset: int = 0) -> SourceProbe:
        """Ask one source for the probe's bytes at an offset and time them.

        A probe waits :attr:`probe_timeout_s` for an answer and as long again
        for its bytes, and measures its speed from the first byte to the last
        that arrived.

        Args:
            source: The address.
            offset: Where the Range starts.

        Returns:
            The probe.
        """
        headers = dict(UTILS_FETCH_HEADERS)
        headers["Range"] = f"bytes={offset}-{offset + self._probe_bytes - 1}"
        started = self._clock()
        try:
            response = self._open(
                urllib.request.Request(source, headers=headers), self._probe_timeout_s
            )
        except (OSError, http.client.HTTPException) as error:
            reason, detail = _error_reason(error)
            return SourceProbe(source=source, reason=reason, detail=detail)
        with response:
            status = response.status
            if status not in (200, 206):
                return SourceProbe(source=source, reason=http_reason(status))
            is_resumable = status == 206 and _range_start(response) == offset
            link = _link_of(response, source)
            if status == 200 and offset:
                # It cannot resume here; what it would serve is the start.
                return SourceProbe(
                    source=source, is_answered=True, size=_whole_size(response)
                )
            body = bytearray()
            first_at = last_at = 0.0
            is_ended = False
            try:
                while len(body) < self._probe_bytes:
                    chunk = response.read1(self._probe_bytes - len(body))
                    now = self._clock()
                    if not chunk:
                        is_ended = True
                        break
                    if not body:
                        first_at = now
                    body += chunk
                    last_at = now
                    if now - first_at > self._probe_timeout_s:
                        break
            except (OSError, http.client.HTTPException) as error:
                reason, detail = _error_reason(error)
                if not body:
                    return SourceProbe(source=source, reason=reason, detail=detail)
            size = _whole_size(response)
        if not body:
            return SourceProbe(source=source, reason=REASON_TIMEOUT)
        span = max(last_at - first_at, SPEED_SPAN_MIN_S)
        return SourceProbe(
            source=source,
            is_answered=True,
            is_resumable=is_resumable,
            first_byte_s=first_at - started,
            speed=len(body) / span,
            size=size,
            body=bytes(body),
            is_complete=is_ended or (size > 0 and offset + len(body) >= size),
            link=link,
        )

    def _fetch_checked(self, listed: list, state: _Download, digest: str) -> str:
        """Fetch until the partial holds the wanted bytes.

        A mismatch drops the source that served the last byte. When the bytes
        came over several connections or two starts, the first mismatch
        fetches the file again and drops no source.

        Args:
            listed: The sources.
            state: The download.
            digest: What the file must hash to.

        Returns:
            The source that served the last byte.

        Raises:
            DownloadFailedError: When every source failed.
            DownloadTooLargeError: When a source names a size past the limit.
            OSError: When the partial cannot be written.
        """
        partial = state.partial
        if partial.is_resumed:
            partial.check_room()
            if state.on_line is not None:
                state.on_line(
                    f"hub: picked up {state.file} at {_megabytes(partial.held)} MB"
                )
        source = listed[0] if partial.is_complete else None
        may_start_again = True
        while True:
            if source is None:
                if not state.order:
                    source = self._probe_sources(listed, state)
                source = source or self._serve(state)
                if source is None:
                    raise DownloadFailedError(
                        state.file,
                        [
                            state.failures.get(item)
                            or failure_entry(item, REASON_TIMEOUT)
                            for item in listed
                        ],
                    )
            found = self._partial_hex(partial, digest)
            if found == hex_of(digest):
                return source
            partial.clear()
            if not (state.is_pieced and may_start_again):
                said = (
                    f"the file hashes to {found}" if found else "the file is no tarball"
                )
                state.failures[source] = failure_entry(
                    source, REASON_DIGEST_MISMATCH, said
                )
            elif state.on_line is not None:
                state.on_line(f"hub: {state.file} came out wrong, starting again")
            may_start_again = state.is_pieced = False
            source = None

    def _probe_sources(self, listed: list, state: _Download) -> "str | None":
        """Probe every source where the partial ends, and rank them.

        A GitHub release file whose probe reached nothing stays in the order:
        a download over several connections asks for it in more ways.

        Returns:
            The source whose probe held the last byte, None when bytes are
            left.

        Raises:
            DownloadTooLargeError: When a source names a size past the limit.
            OSError: When the partial cannot be written.
        """
        offset = state.partial.offset
        probes = self._probe_all(listed, offset=offset)
        late = []
        for probe in probes:
            if probe.size > state.limit:
                raise DownloadTooLargeError(state.limit)
            if not probe.is_answered and release_file_parts(probe.source) is not None:
                if probe.reason in (REASON_TIMEOUT, REASON_UNREACHABLE):
                    state.speeds[probe.source] = 0.0
                    late.append(probe.source)
                    continue
            if probe.is_failed:
                state.failures[probe.source] = failure_entry(
                    probe.source, probe.reason, probe.detail
                )
            elif not probe.is_answered:
                late.append(probe.source)
            else:
                self._note_probe(probe, state)
        ranked = rank_probes(probes)
        state.order = [probe.source for probe in ranked] + late
        if not ranked:
            return None
        fastest = ranked[0]
        if not (fastest.is_resumable or fastest.is_complete):
            return None
        partial = state.partial
        size = fastest.size or (
            offset + len(fastest.body) if fastest.is_complete else 0
        )
        if size:
            partial.set_size(size)
        if partial.offset != offset:
            # The partial was of another size, and starts over.
            return None
        partial.write(offset, fastest.body)
        return fastest.source if partial.is_complete else None

    def _note_probe(self, probe: SourceProbe, state: _Download) -> None:
        """Take an answered probe's latency, speed, link and range support."""
        if not probe.is_resumable:
            state.whole_only.add(probe.source)
            return
        state.latencies[probe.source] = probe.first_byte_s
        state.speeds[probe.source] = probe.speed
        state.links[probe.source] = probe.link
        if len(probe.body) >= self._probe_bytes:
            state.unproven.add(probe.source)

    @staticmethod
    def _partial_hex(partial: PartialFile, wanted: str) -> str:
        """The hash of a partial's bytes, of the algorithm a digest names."""
        if is_unchecked(wanted) or is_git_tree(wanted):
            return file_hex(partial.path, wanted)
        digest = digest_hash(wanted)
        for chunk in partial.read_chunks(UTILS_FETCH_CHUNK_BYTES):
            digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def _next_source(state: _Download, *, preferred: str = "") -> str:
        """The source the download goes on with, empty when none is left."""
        if preferred and preferred not in state.failures:
            return preferred
        for source in state.order:
            if source not in state.failures:
                return source
        return ""

    def _serve(self, state: _Download) -> "str | None":
        """Download from the ranked sources until the last byte arrives.

        Args:
            state: The download.

        Returns:
            The source that served the last byte, or None when every source
            failed.

        Raises:
            DownloadTooLargeError: When a source names a size past the limit.
            OSError: When the partial cannot be written.
        """
        preferred = ""
        while True:
            source = self._next_source(state, preferred=preferred)
            if not source:
                return None
            host = urllib.parse.urlsplit(source).hostname or source
            progress = _Progress(state=state, site=host, clock=self._clock)
            progress.start()
            preferred = source
            while preferred == source and source not in state.failures:
                if self._is_slow(source, state):
                    preferred = self._serve_ranges(source, state, progress)
                else:
                    preferred = self._serve_one(source, state, progress)
                if state.partial.is_complete:
                    progress.note(is_done=True)
                    return source

    @staticmethod
    def _is_slow(source: str, state: _Download) -> bool:
        """Whether several connections serve what is left from a source."""
        partial = state.partial
        return (
            source not in state.whole_only
            and source not in state.unproven
            and state.speeds.get(source, UTILS_FETCH_PARALLEL_BELOW_BYTES_S)
            < UTILS_FETCH_PARALLEL_BELOW_BYTES_S
            and (
                partial.size - partial.held >= UTILS_FETCH_PARALLEL_MIN_BYTES
                or not partial.size
                and release_file_parts(source) is not None
            )
            and not is_proxied(source)
        )

    def _serve_ranges(self, source: str, state: _Download, progress) -> str:
        """Take the missing ranges over several connections.

        Returns:
            The source the download goes on with: this one, or a faster one.

        Raises:
            DownloadTooLargeError: When the source names a size past the limit.
            OSError: When the partial cannot be written.
        """
        route = route_to(
            source,
            link=state.links.get(source, ""),
            open_url=self._open,
            context=self._context,
            dial=self._dial,
            clock=self._clock,
        )
        fetch = RangeFetch(
            route=route,
            partial=state.partial,
            limit=state.limit,
            speed=state.speeds.get(source, 0.0),
            clock=self._clock,
            stall_s=self._stall_s,
            speed_window_s=self._speed_window_s,
        )
        state.is_pieced = True
        watch = _SourceWatch(self, state, source, self._clock)
        moved = []

        def tick(running: RangeFetch) -> bool:
            progress.note(speed=running.speed(), connections=running.connections)
            faster = watch.faster(running.speed())
            if faster:
                moved.append(faster)
            return bool(faster)

        error = fetch.run(on_tick=tick)
        if error is not None:
            reason, detail = _error_reason(error)
            if reason == REASON_TIMEOUT:
                reason = REASON_STALLED
            state.failures[source] = failure_entry(source, reason, detail)
        return moved[0] if moved else source

    def _serve_one(self, source: str, state: _Download, progress) -> str:
        """Take the first missing range over one connection.

        Returns:
            The source the download goes on with: this one, or a faster one.

        Raises:
            DownloadTooLargeError: When the source names a size past the limit.
            OSError: When the partial cannot be written.
        """
        partial = state.partial
        start, end = partial.gaps()[0]
        is_last = not end or end == partial.size
        headers = dict(UTILS_FETCH_HEADERS)
        headers["Range"] = f"bytes={start}-{'' if is_last else end - 1}"
        try:
            response = self._open(
                urllib.request.Request(source, headers=headers), self._stall_s
            )
        except (OSError, http.client.HTTPException) as error:
            self._note_break(source, state, *_error_reason(error))
            return source
        with response:
            status = response.status
            if status not in (200, 206):
                state.failures[source] = failure_entry(source, http_reason(status))
                return source
            size = _whole_size(response)
            if size > state.limit:
                raise DownloadTooLargeError(state.limit)
            if status == 206 and _range_start(response) != start:
                state.failures[source] = failure_entry(
                    source,
                    REASON_UNREACHABLE,
                    f"it answered a range at {start} with another range",
                )
                return source
            if status == 200:
                # It serves the file from its start alone.
                state.whole_only.add(source)
                partial.clear()
                start = end = 0
            else:
                state.links[source] = _link_of(response, source)
            if size:
                partial.set_size(size)
            if partial.offset != start:
                # The bytes held were of a file of another size.
                if source in state.resized:
                    state.failures[source] = failure_entry(
                        source, REASON_UNREACHABLE, "it named two sizes of the file"
                    )
                state.resized.add(source)
                return source
            return self._take(source, response, start, end, state, progress)

    def _take(self, source, response, start, end, state, progress) -> str:
        """Read one source's bytes into a gap, measuring the others meanwhile."""
        partial = state.partial
        position = start
        samples = collections.deque([(self._clock(), position)])
        started_at = self._clock()
        watch = _SourceWatch(self, state, source, self._clock)
        while not end or position < end:
            try:
                chunk = response.read1(UTILS_FETCH_CHUNK_BYTES)
            except (TimeoutError, socket.timeout) as error:
                self._note_break(source, state, REASON_STALLED, str(error))
                return source
            except (OSError, http.client.HTTPException) as error:
                self._note_break(source, state, REASON_UNREACHABLE, str(error))
                return source
            if not chunk:
                break
            if position + len(chunk) > state.limit:
                state.failures[source] = failure_entry(
                    source,
                    REASON_DIGEST_MISMATCH,
                    f"it served more than {state.limit} bytes",
                )
                return source
            partial.write(position, chunk)
            position += len(chunk)
            now = self._clock()
            samples.append((now, position))
            while len(samples) > 2 and now - samples[1][0] >= self._speed_window_s:
                samples.popleft()
            speed = _speed(samples)
            progress.note(speed=speed)
            faster = watch.faster(speed)
            if faster:
                return faster
            if now - started_at >= (
                UTILS_FETCH_PARALLEL_SETTLE_S + UTILS_FETCH_PARALLEL_AFTER_S
            ):
                state.unproven.discard(source)
                state.speeds[source] = _speed(samples, UTILS_FETCH_PARALLEL_AFTER_S)
                if self._is_slow(source, state):
                    return source
        if not position:
            state.failures[source] = failure_entry(
                source, REASON_UNREACHABLE, "it sent no byte"
            )
        elif not partial.size:
            partial.set_size(position)
        elif position < (end or partial.size):
            self._note_break(
                source,
                state,
                REASON_UNREACHABLE,
                f"the transfer broke off at {position} of {partial.size} bytes",
            )
        return source

    def _note_break(
        self, source: str, state: _Download, reason: str, detail: str
    ) -> None:
        """Fail a source whose one connection broke. The last source left goes
        on over several connections instead, where it can."""
        has_other = any(
            item != source and item not in state.failures for item in state.order
        )
        if not has_other and source in state.speeds:
            state.unproven.discard(source)
            state.speeds[source] = 0.0
            if self._is_slow(source, state):
                return
        state.failures[source] = failure_entry(source, reason, detail)

    def _is_long_left(self, state: _Download, speed: float) -> bool:
        """Whether the download has at least one measure interval left at its speed."""
        if not state.partial.size or speed <= 0:
            return True
        left = state.partial.size - state.partial.held
        return left / speed >= self._measure_interval_s

    @staticmethod
    def _measured(state: _Download, current: str) -> list:
        """The sources a measure asks: every one not failed, resumable, not current."""
        return [
            source
            for source in state.order
            if source != current
            and source not in state.whole_only
            and source not in state.failures
        ]

    def _faster(
        self, probes: list, speed: float, state: _Download, current: str
    ) -> str:
        """The measured source that takes over, empty when none is clearly better.

        A measure that answered with an error fails its source; one that
        answered the Range with the whole file is never moved to. The
        totals compare each measure's speed and first byte with the current
        source's speed over the window and its last first byte.
        """
        measured = []
        for probe in probes:
            if probe.is_failed:
                state.failures[probe.source] = failure_entry(
                    probe.source, probe.reason, probe.detail
                )
                continue
            if not probe.is_answered:
                continue
            if not probe.is_resumable:
                state.whole_only.add(probe.source)
                continue
            self._note_probe(probe, state)
            measured.append(probe)
        running = SourceProbe(
            source=current,
            is_answered=True,
            speed=speed,
            first_byte_s=state.latencies.get(current, 0.0),
        )
        return move_target(running, measured, self._move_factor)


class _Measure:
    """The other sources measured at one offset, on threads of their own."""

    def __init__(self, fetcher: SourceFetcher, sources: list, offset: int):
        self._probes: list = []
        self._thread = threading.Thread(
            target=self._run, args=(fetcher, sources, offset), daemon=True
        )
        self._thread.start()

    def _run(self, fetcher: SourceFetcher, sources: list, offset: int) -> None:
        self._probes = fetcher._probe_all(sources, offset=offset)

    def is_done(self) -> bool:
        """Whether every source answered or ran out of time."""
        return not self._thread.is_alive()

    def results(self) -> list:
        """The probes, once done."""
        return list(self._probes)


class _SourceWatch:
    """Measures the other sources of a running download, one round at a time."""

    def __init__(self, fetcher: SourceFetcher, state: _Download, source: str, clock):
        self._fetcher = fetcher
        self._state = state
        self._source = source
        self._clock = clock
        self._next_at = clock() + fetcher._measure_interval_s
        self._measure: "_Measure | None" = None

    def faster(self, speed: float) -> str:
        """The source that takes over from the current one, empty for none.

        Args:
            speed: The current source's speed now, in bytes per second.
        """
        fetcher, state = self._fetcher, self._state
        if self._measure is None:
            if self._clock() < self._next_at:
                return ""
            if fetcher._is_long_left(state, speed):
                self._measure = _Measure(
                    fetcher,
                    fetcher._measured(state, self._source),
                    state.partial.offset,
                )
            else:
                self._next_at = self._clock() + fetcher._measure_interval_s
            return ""
        if not self._measure.is_done():
            return ""
        found = fetcher._faster(self._measure.results(), speed, state, self._source)
        self._measure = None
        self._next_at = self._clock() + fetcher._measure_interval_s
        return found


class _Progress:
    """Tells a running download's numbers, as ``hub: fetching`` lines and as
    :class:`DownloadProgress`."""

    def __init__(self, *, state: _Download, site: str, clock):
        self._state = state
        self._site = site
        self._clock = clock
        self._line_at = clock()
        self._line_percent = 0
        self._told_at: "float | None" = None

    def start(self) -> None:
        """Say which host the file now comes from."""
        self._line_percent = self._percent()
        if self._state.on_line is not None:
            self._state.on_line(f"hub: fetching {self._state.file} from {self._site}")

    def note(
        self, *, speed: float = 0.0, connections: int = 1, is_done: bool = False
    ) -> None:
        """Tell the numbers and write a line, each when it is due.

        Args:
            speed: Bytes per second now.
            connections: How many connections serve the file.
            is_done: Whether the last byte is here, which is always told.
        """
        state, now = self._state, self._clock()
        received, total = state.partial.held, state.partial.size
        if state.on_progress is not None and (
            is_done
            or self._told_at is None
            or now - self._told_at >= UTILS_FETCH_REPORT_INTERVAL_S
        ):
            self._told_at = now
            state.on_progress(
                DownloadProgress(
                    file=state.file,
                    site=self._site,
                    received_bytes=received,
                    total_bytes=total,
                    speed_bytes=int(speed),
                    connections=connections,
                )
            )
        percent = self._percent()
        if state.on_line is None or not (
            is_done
            or now - self._line_at >= UTILS_FETCH_PROGRESS_INTERVAL_S
            or percent - self._line_percent >= UTILS_FETCH_PROGRESS_PERCENT_STEP
        ):
            return
        self._line_at = now
        self._line_percent = percent
        line = f"hub: fetching {state.file} from {self._site}, {_megabytes(received)}"
        if total:
            line += f" / {_megabytes(total)}"
        line += " MB"
        if connections > 1:
            line += f", {connections} connections"
        state.on_line(line)

    def _percent(self) -> int:
        """How much of the file is here, 0 while its size is unknown."""
        partial = self._state.partial
        return partial.held * 100 // partial.size if partial.size else 0


def _speed(samples, window_s: "float | None" = None) -> float:
    """Bytes per second over the samples kept, or over the last seconds of them."""
    (first_at, first_offset), (last_at, last_offset) = samples[0], samples[-1]
    if window_s is not None:
        for at, offset in reversed(samples):
            first_at, first_offset = at, offset
            if last_at - at >= window_s:
                break
    return (last_offset - first_offset) / max(last_at - first_at, SPEED_SPAN_MIN_S)


def _megabytes(size: int) -> str:
    """A byte count in megabytes with one decimal."""
    return f"{size / (1024 * 1024):.1f}"
