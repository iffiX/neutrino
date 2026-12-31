"""The ways to one source's bytes: the address that serves them, and the
servers it is asked of.

A source's address often leads to another one, a signed address of a file
server. A route finds it, finds it again once the server refuses it, and
names the network addresses its server is reached at. The route of a GitHub
release file asks ``github.com`` and ``api.github.com`` at once, each through
DNS and through the public hosts file's address, and names the file servers'
known addresses beside DNS. Every connection checks the server's certificate
against the server's name, whichever address it opened to.

Not pure: opens network connections.
"""

import http.client
import ipaddress
import json
import queue
import re
import socket
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable

from neutrino_hub.utils.constants import (
    UTILS_FETCH_CONNECT_S,
    UTILS_FETCH_DOCUMENT_LIMIT_BYTES,
    UTILS_FETCH_HEADERS,
    UTILS_GITHUB_API_HOST,
    UTILS_GITHUB_FILE_ADDRESSES,
    UTILS_GITHUB_FILE_HOSTS,
    UTILS_GITHUB_HOST,
    UTILS_GITHUB_HOSTS_FILE_NAME,
    UTILS_GITHUB_HOSTS_LIMIT_BYTES,
    UTILS_GITHUB_HOSTS_URL,
    UTILS_GITHUB_HOSTS_WAIT_S,
    UTILS_GITHUB_LINK_TRY_S,
    UTILS_GITHUB_LINK_WAIT_S,
)
from neutrino_hub.utils.tls_trust import public_ssl_context

# The address that stands for a lookup of the server's name.
ADDRESS_DNS = ""
RELEASE_FILE_PATTERN = re.compile(r"/([^/]+)/([^/]+)/releases/download/([^/]+)/([^/]+)")
REDIRECT_STATUSES = (301, 302, 303, 307, 308)


class HostConnection(http.client.HTTPConnection):
    """A connection to a server by name, opened at an address of its own."""

    def __init__(
        self,
        parts: urllib.parse.SplitResult,
        *,
        address: str = ADDRESS_DNS,
        context: "ssl.SSLContext | None" = None,
        timeout: float = UTILS_FETCH_CONNECT_S,
        dial: Callable = socket.create_connection,
    ):
        """
        Args:
            parts: The address asked for, split. Its host is the name the
                certificate is checked against.
            address: The network address opened; empty looks the name up.
            context: What an https connection is verified with.
            timeout: Seconds the opening may take.
            dial: Opens a socket to ``(address, port)`` within a timeout.
        """
        is_tls = parts.scheme == "https"
        if is_tls:
            self.default_port = http.client.HTTPS_PORT
        super().__init__(parts.hostname, parts.port, timeout=timeout)
        self._address = address
        self._context = context if is_tls else None
        self._dial = dial
        # The socket under the answer being read. ``sock`` is gone once an
        # answer ends its connection.
        self.stream_sock: "socket.socket | None" = None

    def connect(self) -> None:
        """Open the connection, its certificate checked against the name.

        Raises:
            OSError: When the address does not answer, or its certificate is
                not the name's.
        """
        opened = self._dial((self._address or self.host, self.port), self.timeout)
        if self._context is not None:
            opened = self._context.wrap_socket(opened, server_hostname=self.host)
        self.sock = self.stream_sock = opened


class DownloadRoute:
    """The address a source leads to, asked once and again when refused."""

    def __init__(
        self,
        source: str,
        *,
        open_url: Callable,
        link: str = "",
        context: "ssl.SSLContext | None" = None,
        dial: Callable = socket.create_connection,
        clock: Callable[[], float] = time.monotonic,
    ):
        """
        Args:
            source: The source's address.
            open_url: Opens a request as ``(request, timeout)``, following
                its redirects.
            link: The address it led to at the last answer; empty asks.
            context: What https connections are verified with; None is a
                public host's.
            dial: Opens a socket to ``(address, port)`` within a timeout.
            clock: Monotonic seconds.
        """
        self.source = source
        self._open_url = open_url
        self._link = link
        self._context = context
        self._dial = dial
        self._clock = clock
        # Held by the one ask, while every other connection waits for it.
        self._asking = threading.Lock()

    @property
    def is_asking(self) -> bool:
        """Whether the address is being asked for now."""
        return self._asking.locked()

    def link(self) -> str:
        """The address that serves the bytes.

        Returns:
            The address, asked for when none is known.

        Raises:
            OSError: When the source leads to none.
        """
        with self._asking:
            if not self._link:
                self._link = self._ask()
            return self._link

    def drop_link(self, link: str) -> bool:
        """Forget an address its server refused.

        Args:
            link: The address refused.

        Returns:
            True when it was the known one, so the next :meth:`link` asks.
        """
        with self._asking:
            if self._link != link:
                return False
            self._link = ""
            return True

    def addresses(self) -> tuple:
        """The network addresses the server is reached at.

        Returns:
            Each address, empty for a lookup of its name.
        """
        return (ADDRESS_DNS,)

    def connection(
        self, link: str, address: str, *, timeout: float = UTILS_FETCH_CONNECT_S
    ) -> HostConnection:
        """A connection to one address of a link's server, not yet open.

        Args:
            link: The address asked for.
            address: One of :meth:`addresses`.
            timeout: Seconds the opening may take.

        Returns:
            The connection.
        """
        if self._context is None:
            self._context = public_ssl_context()
        return HostConnection(
            urllib.parse.urlsplit(link),
            address=address,
            context=self._context,
            timeout=timeout,
            dial=self._dial,
        )

    def _ask(self) -> str:
        """Follow the source's redirects, reading one byte.

        Raises:
            OSError: When it does not answer.
        """
        headers = {**UTILS_FETCH_HEADERS, "Range": "bytes=0-0"}
        with self._open_url(
            urllib.request.Request(self.source, headers=headers), UTILS_FETCH_CONNECT_S
        ) as response:
            return str(response.geturl() or self.source)


class GithubRoute(DownloadRoute):
    """The ways to one file of a GitHub release."""

    def __init__(self, source: str, **options):
        """
        Args:
            source: The file's address on ``github.com``.
            options: What :class:`DownloadRoute` takes.
        """
        super().__init__(source, **options)
        # Each name of the public hosts file with its address, once read.
        self._hosts: dict = {}
        self._reading: "threading.Thread | None" = None

    def addresses(self) -> tuple:
        """The file servers' addresses: DNS, the hosts file's, then the list.

        Returns:
            Each address, empty for DNS; DNS alone for a link to another
            server.
        """
        if urllib.parse.urlsplit(self._link).hostname not in UTILS_GITHUB_FILE_HOSTS:
            return (ADDRESS_DNS,)
        self._read_hosts()
        listed = self._hosts.get(UTILS_GITHUB_HOSTS_FILE_NAME)
        named = (ADDRESS_DNS, listed) if listed else (ADDRESS_DNS,)
        return tuple(dict.fromkeys(named + UTILS_GITHUB_FILE_ADDRESSES))

    def _ask(self) -> str:
        """Ask every way for the signed address until one gives it.

        Raises:
            OSError: When none gave it in time, or GitHub holds no such file.
        """
        self._read_hosts()
        ends_at = self._clock() + UTILS_GITHUB_LINK_WAIT_S
        while True:
            answers: queue.SimpleQueue = queue.SimpleQueue()
            asks = (
                (self._from_page, UTILS_GITHUB_HOST),
                (self._from_api, UTILS_GITHUB_API_HOST),
            )
            for ask, host in asks:
                for listed_host in ("", host):
                    threading.Thread(
                        target=self._ask_into,
                        args=(ask, listed_host, answers),
                        daemon=True,
                    ).start()
            missing = None
            try_ends_at = time.monotonic() + UTILS_GITHUB_LINK_TRY_S
            for _ in range(2 * len(asks)):
                try:
                    answer = answers.get(
                        timeout=max(try_ends_at - time.monotonic(), 0.0)
                    )
                except queue.Empty:
                    break
                if isinstance(answer, str):
                    return answer
                if isinstance(answer, urllib.error.HTTPError) and answer.code == 404:
                    missing = answer
            if missing is not None:
                raise missing
            if self._clock() >= ends_at:
                raise ConnectionError(
                    f"{UTILS_GITHUB_HOST} and {UTILS_GITHUB_API_HOST} gave no "
                    "address of the file"
                )
            time.sleep(1.0)

    def _ask_into(self, ask: Callable, listed_host: str, answers) -> None:
        """Ask one way and put the link, or the error, in the queue."""
        address = ADDRESS_DNS
        try:
            if listed_host:
                self._reading.join(UTILS_GITHUB_HOSTS_WAIT_S)
                address = self._hosts.get(listed_host, "")
                if not address:
                    raise ConnectionError(f"no address of {listed_host} was read")
            answers.put(ask(address))
        except (OSError, http.client.HTTPException, ValueError, KeyError) as error:
            answers.put(error)

    def _from_page(self, address: str) -> str:
        """The signed address the file's own address redirects to."""
        return self._location(self.source, address, {})

    def _from_api(self, address: str) -> str:
        """The signed address GitHub's API redirects the file's id to."""
        owner, repository, tag, name = release_file_parts(self.source)
        base = f"https://{UTILS_GITHUB_API_HOST}/repos/{owner}/{repository}/releases"
        with self._get(f"{base}/tags/{tag}", address, {}) as response:
            if response.status != 200:
                raise _refused(self.source, response.status)
            listing = json.loads(response.read(UTILS_FETCH_DOCUMENT_LIMIT_BYTES))
        wanted = urllib.parse.unquote(name)
        for asset in listing["assets"]:
            if asset["name"] == wanted:
                return self._location(
                    f"{base}/assets/{int(asset['id'])}",
                    address,
                    {"Accept": "application/octet-stream"},
                )
        raise _refused(self.source, 404)

    def _location(self, url: str, address: str, headers: dict) -> str:
        """Where one address of GitHub redirects to.

        Raises:
            OSError: When it redirects to no https address of another host.
        """
        with self._get(url, address, headers) as response:
            location = str(response.headers.get("Location", "") or "")
            status = response.status
        parts = urllib.parse.urlsplit(location)
        if status not in REDIRECT_STATUSES:
            raise _refused(self.source, status)
        if (
            parts.scheme != "https"
            or not parts.hostname
            or parts.hostname in (UTILS_GITHUB_HOST, UTILS_GITHUB_API_HOST)
        ):
            raise ConnectionError("GitHub redirected to no file server")
        return location

    def _get(self, url: str, address: str, headers: dict):
        """One answer of a GitHub host, its redirect not followed."""
        connection = self.connection(url, address)
        parts = urllib.parse.urlsplit(url)
        connection.request(
            "GET", parts.path, headers={**UTILS_FETCH_HEADERS, **headers}
        )
        return connection.getresponse()

    def _read_hosts(self) -> None:
        """Start reading the public hosts file, once."""
        if self._reading is None:
            self._reading = threading.Thread(target=self._read_hosts_file, daemon=True)
            self._reading.start()

    def _read_hosts_file(self) -> None:
        """Read the public hosts file; one not reached names no address."""
        try:
            with self._open_url(
                urllib.request.Request(
                    UTILS_GITHUB_HOSTS_URL, headers=dict(UTILS_FETCH_HEADERS)
                ),
                UTILS_GITHUB_HOSTS_WAIT_S,
            ) as response:
                body = response.read(UTILS_GITHUB_HOSTS_LIMIT_BYTES)
        except (OSError, http.client.HTTPException):
            return
        self._hosts = hosts_addresses(body)


def release_file_parts(source: str) -> "tuple | None":
    """What a GitHub release file's address names. Pure.

    Args:
        source: The address.

    Returns:
        ``(owner, repository, tag, file)`` as the address spells them, or
        None for any other address.
    """
    parts = urllib.parse.urlsplit(source)
    if parts.scheme != "https" or parts.netloc != UTILS_GITHUB_HOST:
        return None
    found = RELEASE_FILE_PATTERN.fullmatch(parts.path)
    return found.groups() if found else None


def hosts_addresses(body: bytes) -> dict:
    """The public IPv4 address a hosts file gives each name. Pure.

    Args:
        body: The file.

    Returns:
        Name to address, the first of a name kept.
    """
    found: dict = {}
    for line in body.decode("utf-8", "replace").splitlines():
        words = line.split("#", 1)[0].split()
        if len(words) < 2:
            continue
        try:
            address = ipaddress.IPv4Address(words[0])
        except ValueError:
            continue
        if address.is_global:
            for name in words[1:]:
                found.setdefault(name, str(address))
    return found


def route_to(source: str, **options) -> DownloadRoute:
    """The route to one source.

    Args:
        source: The source's address.
        options: What :class:`DownloadRoute` takes.

    Returns:
        A GitHub release file's own route, or a plain one.
    """
    if release_file_parts(source) is not None:
        return GithubRoute(source, **options)
    return DownloadRoute(source, **options)


def is_proxied(url: str) -> bool:
    """Whether this process reaches an address through an HTTP proxy.

    Args:
        url: The address.

    Returns:
        True when the environment names a proxy for it.
    """
    parts = urllib.parse.urlsplit(url)
    return parts.scheme in urllib.request.getproxies() and not (
        urllib.request.proxy_bypass(parts.hostname or "")
    )


def _refused(url: str, status: int) -> urllib.error.HTTPError:
    """The error of an answer that is no redirect."""
    return urllib.error.HTTPError(
        url, status, http.client.responses.get(status, ""), None, None
    )
