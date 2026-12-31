"""A slow or a cut download, against one loopback server.

The server speaks HTTP/1.1 with connections kept open, and a test tells it how
fast each connection is and what breaks. The fetcher's clock runs a number of
times faster than the real one, so its waits of seconds pass in a fraction and
the server's connections look that many times slower.
"""

import errno
import hashlib
import json
import os
import random
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from neutrino_hub.exceptions import DownloadFailedError, DownloadTooLargeError
from neutrino_hub.utils import partial_file
from neutrino_hub.utils.partial_file import PartialFile
from neutrino_hub.utils.range_fetch import RangeFetch
from neutrino_hub.utils.source_fetch import SourceFetcher, unchecked_digest

HUB_DIR = Path(__file__).resolve().parents[2]
BODY = random.Random(7).randbytes(3 * 1024 * 1024)
HEX = hashlib.sha256(BODY).hexdigest()
DIGEST = "sha256:" + HEX
CHUNK = 8 * 1024
CLOCK_FACTOR = 20.0
# A connection of about 60 KB/s on the fetcher's clock.
SLOW_CHUNK_S = CHUNK / (60_000 * CLOCK_FACTOR)


class Server:
    """One file on loopback, served as slowly and as badly as a test says.

    Attributes:
        body: The bytes served.
        chunk_s: Seconds between two chunks of one connection.
        is_probe_slow: Whether only the probe's answer comes slowly.
        fast_bytes: How many bytes of the probe's answer, and of one to the
            file's end, come at once before that.
        cut_after: How many bytes each answer sends before it breaks off.
        stalls: How many of the next range answers send nothing more after
            their first chunk.
        refusals: The status each of the next range requests is refused with.
        connections_max: The connections served at once; a further one is
            refused with 503.
        wrong_ranges: How many of the next range answers hold wrong bytes.
        is_range_honoured: Whether a range is answered with that range.
        asked: The Range header of each request.
        sent: How many bytes of the body went out.
    """

    def __init__(self, **behaviour):
        self.body = BODY
        self.chunk_s = SLOW_CHUNK_S
        self.is_probe_slow = False
        self.fast_bytes = 0
        self.cut_after = 0
        self.stalls = 0
        self.refusals: list = []
        self.connections_max = 0
        self.wrong_ranges = 0
        self.is_range_honoured = True
        self.links: list = []
        self.asked: list = []
        self.sent = 0
        self.serving = 0
        self.peak = 0
        self.is_closed = False
        self.lock = threading.Lock()
        for name, value in behaviour.items():
            setattr(self, name, value)
        handler = type("Handler", (_Handler,), {"served": self})
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.http.daemon_threads = True
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.http.server_port}/file.bin"

    def close(self) -> None:
        self.is_closed = True
        self.http.shutdown()
        self.http.server_close()


class _Handler(BaseHTTPRequestHandler):
    served: Server
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_GET(self):
        served = self.served
        if served.is_closed:
            self.close_connection = True
            return
        asked = self.headers.get("Range", "")
        first, _, last = asked.removeprefix("bytes=").partition("-")
        is_probe = first == "0" and last != ""
        with served.lock:
            served.asked.append(asked)
            if served.links and self.path == "/file.bin":
                self._refuse(302, served.links[0])
                return
            if served.links and not self.path.endswith(served.links[0]):
                self._refuse(403)
                return
            if served.refusals and not is_probe:
                self._refuse(served.refusals.pop(0))
                return
            if served.connections_max and served.serving >= served.connections_max:
                self._refuse(503)
                return
            is_stalled = not is_probe and served.stalls > 0
            served.stalls -= is_stalled
            is_wrong = not is_probe and served.wrong_ranges > 0
            served.wrong_ranges -= is_wrong
            served.serving += 1
            served.peak = max(served.peak, served.serving)
        try:
            self._send(asked, first, last, is_stalled, is_wrong)
        except OSError:
            self.close_connection = True
        finally:
            with served.lock:
                served.serving -= 1

    def _refuse(self, status: int, location: str = ""):
        self.send_response(status)
        if location:
            self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send(self, asked, first, last, is_stalled, is_wrong):
        served = self.served
        size = len(served.body)
        start, end = 0, size
        if asked and served.is_range_honoured:
            start = int(first)
            end = min(int(last) + 1, size) if last else size
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end - 1}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Length", str(end - start))
        self.end_headers()
        position = start
        while position < end and not served.is_closed:
            piece = served.body[position : min(position + CHUNK, end)]
            self.wfile.write(bytes(len(piece)) if is_wrong else piece)
            position += len(piece)
            with served.lock:
                served.sent += len(piece)
            done = position - start
            if is_stalled:
                time.sleep(3)
                break
            if served.cut_after and done >= served.cut_after:
                break
            is_fast = (first == "0" or not last) and done < served.fast_bytes
            is_fast = is_fast or (served.is_probe_slow and first != "0")
            if served.chunk_s and not is_fast:
                time.sleep(served.chunk_s)
        if position < end:
            self.close_connection = True


@pytest.fixture
def serve():
    started = []

    def start(**behaviour) -> Server:
        server = Server(**behaviour)
        started.append(server)
        return server

    yield start
    for server in started:
        if not server.is_closed:
            server.close()


def fast_clock() -> float:
    """Seconds that pass a number of times faster than the real ones."""
    return time.monotonic() * CLOCK_FACTOR


def fetch(directory, server, *, sources=None, digest=DIGEST, **options):
    lines, told = [], []
    settings = {"probe_bytes": 64 * 1024, "stall_s": 40.0, "clock": fast_clock}
    settings.update(options)
    download = SourceFetcher(**settings).fetch_file(
        file="file.bin",
        sources=sources or [server.url],
        digest=digest,
        directory=directory,
        limit=10 * 1024 * 1024,
        on_line=lines.append,
        on_progress=told.append,
    )
    return download, lines, told


def partials(directory: Path) -> list:
    return sorted(item.name for item in directory.iterdir())


# --- a slow line ---


def test_a_slow_source_serves_over_up_to_sixteen_connections(tmp_path, serve):
    slow = serve()

    download, lines, told = fetch(tmp_path, slow)

    assert download.path.read_bytes() == BODY
    assert download.source == slow.url
    assert 4 < max(report.connections for report in told) <= 16
    assert slow.peak <= 16
    # A split range leaves some bytes of its first half's answer unread.
    assert slow.sent <= len(BODY) * 1.05
    assert any(line.endswith(" connections") for line in lines)
    assert partials(tmp_path) == [download.path.name]


def test_a_healthy_source_serves_over_one_connection(tmp_path, serve):
    healthy = serve(chunk_s=0)

    def refused(address, timeout):
        raise AssertionError("a healthy download opened a connection of its own")

    download, _, told = fetch(tmp_path, healthy, clock=time.monotonic, dial=refused)

    assert download.path.read_bytes() == BODY
    assert healthy.asked == ["bytes=0-65535", "bytes=65536-"]
    assert {report.connections for report in told} == {1}


def test_a_probe_that_measures_low_leaves_a_healthy_source_alone(tmp_path, serve):
    """A short probe measures low on a far or a busy line."""
    healthy = serve(is_probe_slow=True)

    download, _, told = fetch(tmp_path, healthy)

    assert download.path.read_bytes() == BODY
    assert healthy.asked == ["bytes=0-65535", "bytes=65536-"]
    assert {report.connections for report in told} == {1}


def test_a_probe_that_ran_out_of_time_starts_several_connections(tmp_path, serve):
    crawling = serve()

    download, _, _ = fetch(tmp_path, crawling, probe_timeout_s=0.5)

    assert download.path.read_bytes() == BODY
    assert "bytes=0-65535" in crawling.asked
    assert not any(asked.endswith("-") for asked in crawling.asked)


def test_a_source_that_slows_down_goes_on_over_several_connections(tmp_path, serve):
    slowing = serve(fast_bytes=512 * 1024)

    download, _, told = fetch(tmp_path, slowing)

    assert download.path.read_bytes() == BODY
    assert "bytes=65536-" in slowing.asked
    assert max(report.connections for report in told) > 1


def test_a_cut_range_goes_on_from_its_byte(tmp_path, serve):
    cutting = serve(cut_after=100 * 1024)

    download, _, _ = fetch(tmp_path, cutting)

    assert download.path.read_bytes() == BODY
    # What broke off was kept: only the last chunk of a cut can be lost.
    assert cutting.sent < len(BODY) * 1.1


def test_the_last_source_goes_on_when_its_one_connection_breaks(tmp_path, serve):
    healthy = serve(chunk_s=0, cut_after=1024 * 1024)

    download, _, _ = fetch(tmp_path, healthy)

    assert download.path.read_bytes() == BODY
    assert "bytes=65536-" in healthy.asked
    assert healthy.sent < len(BODY) * 1.1


def test_a_connection_that_stalls_is_closed_and_its_range_goes_on(tmp_path, serve):
    stalling = serve(stalls=3)

    started = time.monotonic()
    download, _, _ = fetch(tmp_path, stalling, probe_timeout_s=0.5)

    assert download.path.read_bytes() == BODY
    # The stalled answers would hold their ranges for three seconds each.
    assert time.monotonic() - started < 3.0


def test_a_server_that_takes_few_connections_still_serves(tmp_path, serve):
    strict = serve(connections_max=3)

    download, _, _ = fetch(tmp_path, strict)

    assert download.path.read_bytes() == BODY
    assert strict.peak == 3


def test_connections_are_added_while_the_last_ones_raised_the_speed():
    fetch_ranges = RangeFetch(route=None, partial=None, limit=0)
    targets = []
    for now, speed in ((4, 100.0), (8, 200.0), (12, 205.0), (32, 190.0)):
        fetch_ranges.speed = lambda window_s, speed=speed: speed
        fetch_ranges._ramp(now)
        targets.append((fetch_ranges._target, fetch_ranges._ramp_at))

    # The step to 16 raised nothing: it goes back, and is tried again later.
    assert targets == [(8, 8.0), (16, 12.0), (8, 32.0), (16, 36.0)]


def test_a_source_that_ignores_ranges_serves_over_one_connection(tmp_path, serve):
    whole = serve(is_range_honoured=False, chunk_s=SLOW_CHUNK_S / 8)

    download, _, told = fetch(tmp_path, whole)

    assert download.path.read_bytes() == BODY
    assert {report.connections for report in told} == {1}


def test_a_request_refused_once_is_asked_again(tmp_path, serve):
    refusing = serve(refusals=[403])

    download, _, _ = fetch(tmp_path, refusing)

    assert download.path.read_bytes() == BODY


def test_a_signed_address_that_ran_out_is_asked_for_again(tmp_path, serve):
    signing = serve(links=["/signed/1"])
    timer = threading.Timer(0.4, signing.links.__setitem__, (0, "/signed/2"))
    timer.start()

    download, _, _ = fetch(tmp_path, signing)

    assert download.path.read_bytes() == BODY
    assert signing.links == ["/signed/2"]
    assert signing.sent < len(BODY) * 1.2


def test_a_source_that_keeps_refusing_fails_with_its_status(tmp_path, serve):
    refusing = serve(refusals=[404] * 1000)

    with pytest.raises(DownloadFailedError) as raised:
        fetch(tmp_path, refusing)

    assert raised.value.params["sources"][0]["reason"] == "http_404"


def test_a_failed_source_hands_its_ranges_to_the_next(tmp_path, serve):
    refusing = serve(refusals=[500] * 1000, chunk_s=SLOW_CHUNK_S / 2)
    steady = serve()

    download, _, _ = fetch(tmp_path, None, sources=[refusing.url, steady.url])

    assert download.path.read_bytes() == BODY
    assert download.source == steady.url


# --- wrong bytes ---


def test_wrong_bytes_in_a_range_start_the_file_once_more(tmp_path, serve):
    once_wrong = serve(wrong_ranges=1)

    download, lines, _ = fetch(tmp_path, once_wrong)

    assert download.path.read_bytes() == BODY
    assert "hub: file.bin came out wrong, starting again" in lines


def test_a_source_of_wrong_bytes_fails_and_leaves_nothing(tmp_path, serve):
    wrong = serve(wrong_ranges=100_000)

    with pytest.raises(DownloadFailedError) as raised:
        fetch(tmp_path, wrong)

    assert raised.value.params["sources"][0]["reason"] == "digest_mismatch"
    assert partials(tmp_path) == []


def test_a_source_that_sends_nothing_or_two_sizes_fails(tmp_path):
    """Neither answer brings the download on, so neither is asked for long."""

    class Answer:
        def __init__(self, start, size, body):
            self.status = 206 if size else 200
            self.headers = {"Content-Range": f"bytes {start}-/{size}"} if size else {}
            self.body = body

        def geturl(self):
            return "https://vendor.example/file.bin"

        def read1(self, limit):
            body, self.body = self.body[:limit], self.body[limit:]
            return body

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    sizes = iter(range(5_000_000, 6_000_000))

    def empty(request, timeout):
        return Answer(0, 0, b"")

    def growing(request, timeout):
        start = int(request.get_header("Range").removeprefix("bytes=").split("-")[0])
        return Answer(start, next(sizes), b"x" * 1000)

    for opener in (empty, growing):
        with pytest.raises(DownloadFailedError) as raised:
            fetch(tmp_path, None, sources=["https://vendor.example/f"], opener=opener)
        assert raised.value.params["sources"][0]["reason"] in (
            "unreachable",
            "timeout",
        )


# --- a cut download ---


def test_a_download_whose_source_vanished_goes_on_at_the_next_start(tmp_path, serve):
    vanishing = serve()
    threading.Timer(0.5, vanishing.close).start()
    with pytest.raises(DownloadFailedError) as raised:
        fetch(tmp_path, vanishing)
    record = json.loads((tmp_path / f".partial_{HEX}.json").read_text())
    held = sum(end - start for start, end in record["ranges"])

    back = serve()
    download, lines, told = fetch(tmp_path, back)

    assert raised.value.params["sources"][0]["reason"] == "unreachable"
    assert record["size"] == len(BODY) and held > 100_000
    assert download.path.read_bytes() == BODY
    assert back.sent <= len(BODY) - held + 64 * 1024
    assert lines[0].startswith("hub: picked up file.bin at ")
    assert told[0].received_bytes >= held
    assert partials(tmp_path) == [download.path.name]


def test_a_killed_process_s_download_goes_on(tmp_path, serve):
    slow = serve(chunk_s=CHUNK / 300_000)
    code = (
        "import sys, time; from pathlib import Path;"
        "from neutrino_hub.utils.source_fetch import SourceFetcher;"
        "SourceFetcher(probe_bytes=65536).fetch_file(file='file.bin',"
        " sources=[sys.argv[1]], digest=sys.argv[2], directory=Path(sys.argv[3]),"
        " limit=1 << 30)"
    )
    process = subprocess.Popen(
        [sys.executable, "-c", code, slow.url, DIGEST, str(tmp_path)], cwd=HUB_DIR
    )
    record = tmp_path / f".partial_{HEX}.json"
    ends_at = time.monotonic() + 15
    while not (record.exists() and record.stat().st_size):
        assert process.poll() is None and time.monotonic() < ends_at
        time.sleep(0.02)
    process.send_signal(signal.SIGKILL)
    process.wait()
    held = sum(end - start for start, end in json.loads(record.read_text())["ranges"])
    modes = {item.stat().st_mode & 0o777 for item in tmp_path.iterdir()}

    slow.sent, slow.chunk_s = 0, 0
    download, _, _ = fetch(tmp_path, slow)

    assert modes == {0o600}
    assert held > 192 * 1024
    assert download.path.read_bytes() == BODY
    # The killed process's connections took a few more bytes meanwhile.
    assert slow.sent <= len(BODY) - held + 192 * 1024


def test_a_partial_with_every_byte_is_checked_with_no_request(tmp_path):
    partial = PartialFile(directory=tmp_path, file="file.bin", name=HEX)
    partial.set_size(len(BODY))
    partial.write(0, BODY)
    partial.close(is_kept=True)

    download, _, _ = fetch(tmp_path, None, sources=["http://127.0.0.1:9/file.bin"])

    assert download.path.read_bytes() == BODY


def test_a_damaged_partial_is_fetched_again_from_the_same_source(tmp_path, serve):
    partial = PartialFile(directory=tmp_path, file="file.bin", name=HEX)
    partial.set_size(len(BODY))
    partial.write(0, bytes(len(BODY)))
    partial.close(is_kept=True)

    download, _, _ = fetch(tmp_path, serve(chunk_s=0))

    assert download.path.read_bytes() == BODY


def test_a_download_with_no_digest_leaves_no_partial(tmp_path, serve):
    vanishing = serve()
    threading.Timer(0.3, vanishing.close).start()

    with pytest.raises(DownloadFailedError):
        fetch(tmp_path, vanishing, digest=unchecked_digest(vanishing.url))

    assert partials(tmp_path) == []


def test_two_downloads_of_one_file_at_once_both_finish(tmp_path, serve):
    slow = serve()
    found = []
    threads = [
        threading.Thread(target=lambda: found.append(fetch(tmp_path, slow)[0]))
        for _ in range(2)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert [download.path.read_bytes() == BODY for download in found] == [True, True]
    assert found[0].path != found[1].path
    assert len(partials(tmp_path)) == 2


# --- the disk ---


def test_a_disk_with_no_room_stops_the_download_before_its_first_byte(
    tmp_path, serve, monkeypatch
):
    server = serve(chunk_s=0)

    class Usage:
        free = len(BODY) - 1

    monkeypatch.setattr(partial_file.shutil, "disk_usage", lambda path: Usage)
    with pytest.raises(OSError) as raised:
        fetch(tmp_path, server)

    assert raised.value.errno == errno.ENOSPC
    assert server.asked == ["bytes=0-65535"]
    assert partials(tmp_path) == []


@pytest.mark.parametrize("chunk_s", [0, SLOW_CHUNK_S])
def test_a_disk_that_fills_up_stops_the_download_and_is_cleared(
    tmp_path, serve, monkeypatch, chunk_s
):
    server = serve(chunk_s=chunk_s)
    write = PartialFile.write

    def filling(self, start, data):
        if self.held > 1024 * 1024:
            raise OSError(errno.ENOSPC, "No space left on device")
        write(self, start, data)

    monkeypatch.setattr(PartialFile, "write", filling)
    with pytest.raises(OSError) as raised:
        fetch(tmp_path, server)

    assert raised.value.errno == errno.ENOSPC
    assert partials(tmp_path) == []


def test_a_size_past_the_limit_is_refused_over_several_connections(tmp_path, serve):
    server = serve()

    with pytest.raises(DownloadTooLargeError):
        SourceFetcher(clock=fast_clock).fetch_file(
            file="file.bin",
            sources=[server.url],
            digest=DIGEST,
            directory=tmp_path,
            limit=2 * 1024 * 1024,
        )

    assert partials(tmp_path) == []


@pytest.mark.parametrize("suffix", ["", ".json"])
@pytest.mark.parametrize("link", [os.symlink, os.link])
def test_a_link_planted_at_the_partial_s_name_is_not_followed(
    tmp_path, serve, suffix, link
):
    victim = tmp_path / "victim"
    victim.write_bytes(b"keep me")
    victim.chmod(0o644)
    directory = tmp_path / "cache"
    directory.mkdir()
    link(victim, directory / f".partial_{HEX}{suffix}")

    download, _, _ = fetch(directory, serve(chunk_s=0))

    assert download.path.read_bytes() == BODY
    assert not download.path.is_symlink()
    assert victim.read_bytes() == b"keep me"
    assert victim.stat().st_mode & 0o777 == 0o644
