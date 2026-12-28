"""The build scripts on the import path, the way they put each other there,
and stand-in release sites for the install scripts.

``hub/packaging`` is scripts rather than a package — importing it as one would
shadow the ``packaging`` distribution the tooling itself uses — so the
directory goes on the path and its modules are imported by their own names.
The repository's own ``packaging`` and its ``build`` directory go there too,
the shared modules imported as ``shared.<module>`` and the target scripts by
their own names.
"""

import json
import re
import select
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

PACKAGING_DIR = Path(__file__).resolve().parent.parent.parent / "packaging"
SHARED_PACKAGING_DIR = PACKAGING_DIR.parent.parent / "packaging"
BUILD_SCRIPTS_DIR = SHARED_PACKAGING_DIR / "build"

for directory in (SHARED_PACKAGING_DIR, BUILD_SCRIPTS_DIR, PACKAGING_DIR):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

# What a stand-in site writes at a time, and how long at most it holds a
# request it hangs or a download it stalls; the hold ends when the client
# hangs up. curl reads a stall from its speed over the last five seconds, so
# the hold outlasts that.
SITE_CHUNK_BYTES = 64 * 1024
# What a site serving other bytes turns each byte into, at once, so its
# answer comes as soon as a right site's.
WRONG_BYTES = bytes(byte ^ 0xFF for byte in range(256))
SITE_HOLD_S = 15
# The ranges the install scripts' test of the sites asks for, and the one
# that asks a file's size.
SITE_TEST_RANGES = ("bytes=0-4194303", "bytes=4194304-8388607", "bytes=0-0")
SITE_FILE_PATH = re.compile(r"^/download/([^/]+)/([^/]+)$")
SITE_RANGE = re.compile(r"^bytes=(\d+)-(\d*)$")
# Where a site that redirects its files to a hold sends them.
SITE_HELD_PREFIX = "/held"
# The first-byte delay sites share where their speeds alone order them: a
# probe's latency score then holds them level whatever the machine's load.
SITE_LEVEL_FIRST_BYTE_S = 0.1


def level_first_bytes(*sites) -> None:
    """Delay every file's first byte alike on each site, so speed orders them."""
    for site in sites:
        site.first_byte_delay_s = SITE_LEVEL_FIRST_BYTE_S


class ReleaseSite:
    """One stand-in release site on 127.0.0.1: a tag's files under
    ``/download/<tag>/``, read from one directory whatever the tag, and
    ``latest.json`` at ``/latest.json``, read from the same directory.

    Every request is recorded as ``(path, range)``. What the site does
    otherwise is set on it: ``is_missing`` answers 404 for every file,
    ``is_wrong`` serves other bytes of the same length for every file but
    ``SHA256SUMS``, ``is_hanging`` answers nothing,
    ``is_redirecting_to_hold`` answers 302 for every file and nothing at
    the address it names, ``is_rangeless`` ignores a Range request, ``first_byte_delay_s`` sleeps
    before a file's answer, ``chunk_delay_s`` sleeps after
    each chunk, ``latest_text`` is served as ``latest.json`` after
    ``latest_delay_s``, and ``stall_at`` holds a download from the start
    once that many bytes are out. ``held`` lists how long each held request
    was held before the client hung up.
    """

    def __init__(self, served: Path):
        self.served = served
        self.requests = []
        self.held = []
        self.is_missing = False
        self.is_wrong = False
        self.is_hanging = False
        self.is_redirecting_to_hold = False
        self.is_rangeless = False
        self.first_byte_delay_s = 0.0
        self.chunk_delay_s = 0.0
        self.latest_text = None
        self.latest_delay_s = 0.0
        self.stall_at = None
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _ReleaseSiteHandler)
        self._server.daemon_threads = True
        self._server.site = self
        threading.Thread(
            target=self._server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True,
        ).start()

    @property
    def host(self) -> str:
        return f"127.0.0.1:{self._server.server_address[1]}"

    @property
    def files(self) -> str:
        return f"http://{self.host}/download/{{tag}}/"

    @property
    def latest(self) -> str:
        return f"http://{self.host}/latest.json"

    def downloads(self, name: str) -> list:
        """The ranges this site was asked for one file with, the test's
        connections and the ask for its size aside."""
        return [
            asked
            for path, asked in self.requests
            if path.endswith("/" + name) and asked not in SITE_TEST_RANGES
        ]

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


class _ReleaseSiteHandler(BaseHTTPRequestHandler):
    def log_message(self, *_arguments):
        pass

    def do_GET(self):
        site = self.server.site
        asked = self.headers.get("Range", "")
        site.requests.append((self.path, asked))
        try:
            self._answer(site, asked)
        except (ConnectionError, OSError):
            pass

    def _hold(self):
        """Send nothing until the client hangs up or ``SITE_HOLD_S`` ends,
        and record how long that took."""
        started = time.monotonic()
        select.select([self.connection], [], [], SITE_HOLD_S)
        self.server.site.held.append(time.monotonic() - started)

    def _answer(self, site, asked):
        if site.is_hanging or self.path.startswith(SITE_HELD_PREFIX):
            self._hold()
            return
        if site.is_redirecting_to_hold and SITE_FILE_PATH.match(self.path):
            self.send_response(302)
            self.send_header("Location", SITE_HELD_PREFIX + self.path)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if self.path == "/latest.json":
            time.sleep(site.latest_delay_s)
            if site.latest_text is not None:
                self._send_bytes(site.latest_text.encode())
            elif (site.served / "latest.json").is_file():
                self._send_bytes((site.served / "latest.json").read_bytes())
            else:
                self.send_error(404)
            return
        found = SITE_FILE_PATH.match(self.path)
        path = site.served / found.group(2) if found else None
        if site.is_missing or path is None or not path.is_file():
            self.send_error(404)
            return
        data = path.read_bytes()
        time.sleep(site.first_byte_delay_s)
        if site.is_wrong and path.name != "SHA256SUMS":
            data = data.translate(WRONG_BYTES)
        start, end = 0, len(data) - 1
        ranged = SITE_RANGE.match(asked) if asked and not site.is_rangeless else None
        if ranged:
            start = int(ranged.group(1))
            if ranged.group(2):
                end = min(end, int(ranged.group(2)))
            if start > end:
                self.send_error(416)
                return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{len(data)}")
        else:
            self.send_response(200)
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        sent = start
        while sent <= end:
            chunk = data[sent : min(sent + SITE_CHUNK_BYTES, end + 1)]
            self.wfile.write(chunk)
            self.wfile.flush()
            sent += len(chunk)
            if site.stall_at is not None and not asked and sent >= site.stall_at:
                self._hold()
                return
            time.sleep(site.chunk_delay_s)

    def _send_bytes(self, data: bytes):
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class GitHubStandIn:
    """A stand-in of GitHub on 127.0.0.1, one port for its release page, its
    API, its file servers and the hosts file, told apart by path.

    The page redirects a tag's file to a signed address on the file server,
    ``?sig=<n>`` counting up; the API lists the release and redirects an
    asset asked for as ``application/octet-stream`` the same way. With
    ``is_resolvable`` false the page, the API and the file server are named
    ``*.invalid``, which DNS never answers, so only the hosts file's
    addresses reach them; else they are all ``localhost``.
    ``extra_addresses`` are more loopback addresses it answers on, at the
    same port. Every request is recorded as ``(host, path, range, accept,
    address)``, the address the request came to. ``is_hosts_missing``
    answers 404 for the hosts file, ``is_page_broken`` 503 for every file
    of the page, ``is_api_broken`` 503 for the API, ``is_wrong`` serves
    other bytes for every file but ``SHA256SUMS``. With ``is_expiring``,
    every signature issued before the first ranged download of a package is
    refused with 403 from then on. ``slow_starts`` holds the first bytes of
    the ranges whose every request from that byte sends half its bytes and
    then holds, so the range ends only by a request from where it stopped;
    ``chunk_delay_s`` sleeps after each chunk the file server sends.
    """

    REPOSITORY = "owner/neutrino"

    def __init__(self, served: Path, *, is_resolvable: bool, extra_addresses=()):
        self.served = served
        self.requests = []
        self.held = []
        self.is_hosts_missing = False
        self.is_page_broken = False
        self.is_api_broken = False
        self.is_wrong = False
        self.is_expiring = False
        self.expired_below = 0
        self.slow_starts = set()
        self.chunk_delay_s = 0.0
        self.signatures = 0
        self.page_name = "localhost" if is_resolvable else "github.invalid"
        self.api_name = "localhost" if is_resolvable else "api.invalid"
        self.file_name = "localhost" if is_resolvable else "files.invalid"
        self._servers = []
        for address in ("127.0.0.1", *extra_addresses):
            server = ThreadingHTTPServer(
                (address, self._servers[0].server_address[1] if self._servers else 0),
                _GitHubHandler,
            )
            server.daemon_threads = True
            server.site = self
            threading.Thread(
                target=server.serve_forever,
                kwargs={"poll_interval": 0.05},
                daemon=True,
            ).start()
            self._servers.append(server)
        self._server = self._servers[0]

    @property
    def port(self) -> int:
        return self._server.server_address[1]

    @property
    def host(self) -> str:
        return f"{self.page_name}:{self.port}"

    @property
    def files(self) -> str:
        return f"http://{self.host}/{self.REPOSITORY}/releases/download/{{tag}}/"

    @property
    def latest(self) -> str:
        return (
            f"http://{self.host}/{self.REPOSITORY}/releases/latest/download/"
            "latest.json"
        )

    @property
    def api(self) -> str:
        return f"http://{self.api_name}:{self.port}/repos"

    @property
    def hosts_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/hosts"

    def asset_id(self, name: str) -> int:
        return 1000 + sorted(path.name for path in self.served.iterdir()).index(name)

    def signed(self, tag: str, name: str) -> str:
        self.signatures += 1
        return (
            f"http://{self.file_name}:{self.port}/signed/{tag}/{name}"
            f"?sig={self.signatures}"
        )

    def ranges(self, name: str) -> list:
        """The ranges the file server was asked for one file with."""
        return [
            asked
            for _host, path, asked, _accept, _address in self.requests
            if path.startswith("/signed/") and path.split("?")[0].endswith("/" + name)
        ]

    def close(self) -> None:
        for server in self._servers:
            server.shutdown()
            server.server_close()


class _GitHubHandler(_ReleaseSiteHandler):
    def do_GET(self):
        site = self.server.site
        asked = self.headers.get("Range", "")
        site.requests.append(
            (
                self.headers.get("Host", ""),
                self.path,
                asked,
                self.headers.get("Accept", ""),
                self.connection.getsockname()[0],
            )
        )
        try:
            self._route(site, asked)
        except (ConnectionError, OSError):
            pass

    def _redirect(self, location):
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _tag(self, site):
        latest = site.served / "latest.json"
        return json.loads(latest.read_text())["tag"] if latest.is_file() else ""

    def _route(self, site, asked):
        path = self.path.split("?")[0]
        page = f"/{site.REPOSITORY}/releases/"
        api = f"/repos/{site.REPOSITORY}/releases/"
        if path == "/hosts":
            if site.is_hosts_missing:
                self.send_error(404)
                return
            names = {site.page_name, site.api_name, site.file_name}
            self._send_bytes(
                "".join(f"127.0.0.1 {name}\n" for name in sorted(names)).encode()
            )
            return
        if path == page + "latest/download/latest.json":
            self._redirect(f"{page}download/{self._tag(site)}/latest.json")
            return
        if path.startswith(page + "download/"):
            tag, name = path[len(page + "download/") :].split("/", 1)
            if site.is_page_broken:
                self.send_error(503)
                return
            if not (site.served / name).is_file():
                self.send_error(404)
                return
            self._redirect(site.signed(tag, name))
            return
        if path.startswith(api):
            if site.is_api_broken:
                self.send_error(503)
                return
            rest = path[len(api) :]
            if rest.startswith("assets/"):
                names = sorted(item.name for item in site.served.iterdir())
                index = int(rest[len("assets/") :]) - 1000
                if self.headers.get("Accept") != "application/octet-stream":
                    self.send_error(415)
                    return
                self._redirect(site.signed(self._tag(site), names[index]))
                return
            tag = self._tag(site) if rest == "latest" else rest[len("tags/") :]
            assets = [
                {
                    "url": f"http://{site.api_name}:{site.port}{api}assets/"
                    f"{site.asset_id(item.name)}",
                    "id": site.asset_id(item.name),
                    "name": item.name,
                }
                for item in sorted(site.served.iterdir())
            ]
            self._send_bytes(json.dumps({"tag_name": tag, "assets": assets}).encode())
            return
        if path.startswith("/signed/"):
            self._serve_file(site, path, asked)
            return
        self.send_error(404)

    def _serve_file(self, site, path, asked):
        name = path.rsplit("/", 1)[1]
        signature = int(self.path.split("sig=")[1])
        if (
            site.is_expiring
            and not site.expired_below
            and asked
            and asked not in SITE_TEST_RANGES
            and name != "SHA256SUMS"
        ):
            site.expired_below = site.signatures + 1
        if signature < site.expired_below:
            self.send_error(403)
            return
        data = (site.served / name).read_bytes()
        if site.is_wrong and name != "SHA256SUMS":
            data = data.translate(WRONG_BYTES)
        start, end = 0, len(data) - 1
        ranged = SITE_RANGE.match(asked) if asked else None
        if ranged:
            start = int(ranged.group(1))
            if ranged.group(2):
                end = min(end, int(ranged.group(2)))
            if start > end:
                self.send_error(416)
                return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{len(data)}")
        else:
            self.send_response(200)
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        if start in site.slow_starts:
            self.wfile.write(data[start : start + (end - start + 1) // 2])
            self.wfile.flush()
            self._hold()
            return
        sent = start
        while sent <= end:
            chunk = data[sent : min(sent + SITE_CHUNK_BYTES, end + 1)]
            self.wfile.write(chunk)
            self.wfile.flush()
            sent += len(chunk)
            time.sleep(site.chunk_delay_s)


@pytest.fixture
def github_site(tmp_path):
    """A factory of GitHub stand-ins serving the release directory."""
    served = tmp_path / "release"
    served.mkdir(exist_ok=True)
    opened = []

    def open_site(*, is_resolvable: bool = False, extra_addresses=()) -> GitHubStandIn:
        site = GitHubStandIn(
            served, is_resolvable=is_resolvable, extra_addresses=extra_addresses
        )
        opened.append(site)
        return site

    yield open_site
    for site in opened:
        site.close()


@pytest.fixture
def release_sites(tmp_path):
    """A factory of stand-in release sites serving one directory, and the
    address of a site nothing listens on."""
    served = tmp_path / "release"
    served.mkdir(exist_ok=True)
    opened = []

    def open_site() -> ReleaseSite:
        site = ReleaseSite(served)
        opened.append(site)
        return site

    # Bound and never listening for the test's length, so connections to it
    # are refused and no other process takes its port.
    dead = socket.socket()
    dead.bind(("127.0.0.1", 0))
    dead_port = dead.getsockname()[1]
    open_site.served = served
    open_site.dead = (
        f"http://127.0.0.1:{dead_port}/download/{{tag}}/",
        f"http://127.0.0.1:{dead_port}/latest.json",
    )
    open_site.dead_host = f"127.0.0.1:{dead_port}"
    yield open_site
    for site in opened:
        site.close()
    dead.close()
