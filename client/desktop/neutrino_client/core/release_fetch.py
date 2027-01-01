"""Reading a release's files from every site that serves the same bytes.

A document, ``latest.json`` or ``SHA256SUMS``, is read from every site at
once, and the first valid answer wins, as the hub's own update reads it. A
package is read from one site after another: a site that answers nothing
for ``CLIENT_UPDATE_STALL_S`` counts as stalled, and the next one goes on
from the byte the last one reached; the whole file is checked against its
sha256, and a file that does not match is read again from the next site.
When every site fails, :class:`ClientUpdateError` ``download_failed`` names
the file, and the log line names each site and why it failed.

Not pure: opens network connections and writes files.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import hashlib
import os
import queue
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from neutrino_client.constants import (
    CLIENT_UPDATE_CHUNK_BYTES,
    CLIENT_UPDATE_DOCUMENT_LIMIT_BYTES,
    CLIENT_UPDATE_DOCUMENT_TIMEOUT_S,
    CLIENT_UPDATE_HEADERS,
    CLIENT_UPDATE_STALL_S,
    CLIENT_UPDATE_SYSTEM_CA_FILE,
)
from neutrino_client.exceptions import (
    ClientUpdateCancelledError,
    ClientUpdateError,
)

CODE_DOWNLOAD_FAILED = "download_failed"
# The reasons a site fails, as the log line names them.
REASON_UNREACHABLE = "unreachable"
REASON_INVALID = "invalid"
REASON_TOO_LARGE = "too_large"
REASON_DIGEST_MISMATCH = "digest_mismatch"
REASON_HTTP = "http_{status}"
PARTIAL_SUFFIX = ".partial"


@dataclass
class FileProgress:
    """How far a package's download is, written by :func:`fetch_file`.

    Attributes:
        site: The host serving it.
        received_bytes: How many bytes are here.
        total_bytes: The whole file's size, 0 while no site named it.
    """

    site: str = ""
    received_bytes: int = 0
    total_bytes: int = 0


def public_context() -> ssl.SSLContext:
    """The TLS context a release site is verified with.

    Returns:
        The system's certificate authorities, or macOS's file of them when
        the interpreter's own store holds none.
    """
    context = ssl.create_default_context()
    if not context.cert_store_stats().get("x509_ca") and os.path.isfile(
        CLIENT_UPDATE_SYSTEM_CA_FILE
    ):
        context.load_verify_locations(cafile=CLIENT_UPDATE_SYSTEM_CA_FILE)
    return context


def open_url(url: str, *, offset: int, timeout_s: float):
    """One GET of a site's file, from a byte on.

    Args:
        url: The file's address.
        offset: The first byte wanted; 0 for the whole file.
        timeout_s: How long the connection and each read may wait.

    Returns:
        The response, read with ``read(size)``; its ``status`` is 206 when
        the site honoured the range.

    Raises:
        OSError: When the site cannot be reached or answers with an error;
            ``urllib.error.HTTPError`` carries the status.
    """
    headers = dict(CLIENT_UPDATE_HEADERS)
    if offset:
        headers["Range"] = f"bytes={offset}-"
    request = urllib.request.Request(url, headers=headers)
    return urllib.request.urlopen(request, timeout=timeout_s, context=public_context())


def reason_of(error: BaseException) -> str:
    """The short reason a site failed, as the log line names it.

    Args:
        error: What the read raised.

    Returns:
        ``http_<status>`` for an HTTP error, ``unreachable`` otherwise.
    """
    if isinstance(error, urllib.error.HTTPError):
        return REASON_HTTP.format(status=error.code)
    return REASON_UNREACHABLE


def fetch_document(
    file: str,
    sources: list,
    parse,
    *,
    opener=open_url,
    timeout_s: float = CLIENT_UPDATE_DOCUMENT_TIMEOUT_S,
    log=None,
):
    """Read one small file from every site at once; the first valid answer wins.

    Args:
        file: The file's name, for the failure.
        sources: Each site's address of the file.
        parse: ``parse(body)`` returns the value or raises ``ValueError``.
        opener: ``opener(url, offset=, timeout_s=)``, :func:`open_url`.
        timeout_s: How long every site together is waited for.
        log: Called with the failure's line; None writes nothing.

    Returns:
        ``(value, source)``.

    Raises:
        ClientUpdateError: ``download_failed {file}`` when no site gave a
            valid answer, or there is no site.
    """
    answers: "queue.Queue" = queue.Queue()

    def read(source: str) -> None:
        try:
            with opener(source, offset=0, timeout_s=timeout_s) as response:
                body = response.read(CLIENT_UPDATE_DOCUMENT_LIMIT_BYTES + 1)
        except (OSError, ValueError) as error:
            answers.put((source, None, reason_of(error)))
            return
        if len(body) > CLIENT_UPDATE_DOCUMENT_LIMIT_BYTES:
            answers.put((source, None, REASON_TOO_LARGE))
            return
        try:
            answers.put((source, (parse(body),), ""))
        except ValueError:
            answers.put((source, None, REASON_INVALID))

    for source in sources:
        threading.Thread(target=read, args=(source,), daemon=True).start()
    failures = []
    deadline = time.monotonic() + timeout_s + 1
    for _ in sources:
        try:
            source, value, reason = answers.get(
                timeout=max(0.0, deadline - time.monotonic())
            )
        except queue.Empty:
            break
        if value is not None:
            return value[0], source
        failures.append((source, reason))
    _log_failures(log, file, sources, failures)
    raise ClientUpdateError(CODE_DOWNLOAD_FAILED, {"file": file})


def fetch_file(
    file: str,
    sources: list,
    sha256: str,
    target: str,
    *,
    opener=open_url,
    stall_s: float = CLIENT_UPDATE_STALL_S,
    log=None,
    progress: "FileProgress | None" = None,
    cancel=None,
) -> str:
    """Download one package from the sites in turn and check its sha256.

    Args:
        file: The file's name, for the failure.
        sources: Each site's address of the file, in the order tried.
        sha256: The digest ``SHA256SUMS`` lists for it, in hex.
        target: Where the whole, checked file is put.
        opener: ``opener(url, offset=, timeout_s=)``, :func:`open_url`.
        stall_s: How long a read may wait before its site counts as stalled.
        log: Called with the failure's line; None writes nothing.
        progress: Told the site and the bytes as they arrive.
        cancel: An event that ends the download once set, at its next byte or
            once its site counts as stalled.

    Returns:
        ``target``.

    Raises:
        ClientUpdateCancelledError: When ``cancel`` was set.
        ClientUpdateError: ``download_failed {file}`` when no site served
            the file whole and matching its digest.
    """
    partial = target + PARTIAL_SUFFIX
    progress = progress if progress is not None else FileProgress()
    failures = []
    received = 0
    _remove(partial)
    for source in sources:
        progress.site = urllib.parse.urlsplit(source).hostname or ""
        try:
            received = _read_into(
                partial, source, received, opener, stall_s, progress, cancel
            )
        except (OSError, ValueError) as error:
            failures.append((source, reason_of(error)))
            received = _size_of(partial)
            continue
        if _sha256_of(partial) != sha256.lower():
            failures.append((source, REASON_DIGEST_MISMATCH))
            _remove(partial)
            received = 0
            continue
        os.replace(partial, target)
        return target
    _remove(partial)
    _log_failures(log, file, sources, failures)
    raise ClientUpdateError(CODE_DOWNLOAD_FAILED, {"file": file})


def _read_into(
    path: str, source: str, offset: int, opener, stall_s: float, progress, cancel
) -> int:
    """Append a site's bytes to the partial file from ``offset`` on.

    Returns:
        The bytes the file holds once the site's answer ended.

    Raises:
        ClientUpdateCancelledError: When ``cancel`` was set.
        OSError: When the site fails or stalls.
    """
    with opener(source, offset=offset, timeout_s=stall_s) as response:
        if offset and getattr(response, "status", 200) != 206:
            offset = 0
        progress.received_bytes = offset
        progress.total_bytes = offset + _length_of(response)
        mode = "r+b" if offset else "w+b"
        with open(path, mode) as stream:
            stream.seek(offset)
            stream.truncate()
            while True:
                if cancel is not None and cancel.is_set():
                    raise ClientUpdateCancelledError()
                chunk = response.read(CLIENT_UPDATE_CHUNK_BYTES)
                if not chunk:
                    break
                stream.write(chunk)
                progress.received_bytes += len(chunk)
            return stream.tell()


def _length_of(response) -> int:
    """The bytes an answer says it holds, 0 when it says nothing."""
    length = str(getattr(response, "headers", {}).get("Content-Length", "") or "")
    return int(length) if length.isdigit() else 0


def _sha256_of(path: str) -> str:
    digest = hashlib.sha256()
    try:
        with open(path, "rb") as stream:
            for chunk in iter(lambda: stream.read(CLIENT_UPDATE_CHUNK_BYTES), b""):
                digest.update(chunk)
    except OSError:
        return ""
    return digest.hexdigest()


def _size_of(path: str) -> int:
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def _remove(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass


def _log_failures(log, file: str, sources: list, failures: list) -> None:
    """Write the one line that names each site and why it failed."""
    if log is None:
        return
    if not sources:
        log(f"no release site serves {file}")
        return
    named = ", ".join(f"{source} ({reason})" for source, reason in failures)
    log(f"no release site served {file}: {named or 'no answer in time'}")
