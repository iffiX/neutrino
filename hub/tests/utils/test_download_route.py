"""The ways to a GitHub release file, against a TLS server on loopback that
stands in for GitHub under GitHub's own names."""

import datetime
import hashlib
import ipaddress
import json
import random
import re
import socket
import ssl
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from neutrino_hub.utils.constants import (
    UTILS_GITHUB_FILE_ADDRESSES,
    UTILS_GITHUB_HOSTS_URL,
)
from neutrino_hub.utils.download_route import (
    HostConnection,
    hosts_addresses,
    is_proxied,
    release_file_parts,
    route_to,
)
from neutrino_hub.utils.source_fetch import SourceFetcher

INSTALL_DIR = Path(__file__).resolve().parents[3] / "packaging" / "install"
SOURCE = "https://github.com/iris/tool/releases/download/v1.0/tool_1.0.deb"
SIGNED = "https://release-assets.githubusercontent.com/github/tool?sig=1"
FILE_HOST = "release-assets.githubusercontent.com"
BODY = random.Random(3).randbytes(2 * 1024 * 1024)
DIGEST = "sha256:" + hashlib.sha256(BODY).hexdigest()
HOSTS_ADDRESS = "140.82.112.3"  # scan: allow
HOSTS_FILE_ADDRESS = "185.199.108.99"  # scan: allow
FIRST_ADDRESS, OTHER_ADDRESS = UTILS_GITHUB_FILE_ADDRESSES[0::3][:2]
HOSTS = f"""# GitHub520 Host Start
{HOSTS_ADDRESS}    github.com
{HOSTS_ADDRESS}    api.github.com
{HOSTS_FILE_ADDRESS}     objects.githubusercontent.com
127.0.0.1          release-assets.githubusercontent.com
not-an-address     gist.github.com
"""


@pytest.fixture(scope="module")
def tls(tmp_path_factory):
    """A server's context for GitHub's names, one for another name, and what
    a client trusts."""
    directory = tmp_path_factory.mktemp("tls")

    def server_context(names):
        key = ec.generate_private_key(ec.SECP256R1())
        subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, names[0])])
        now = datetime.datetime.now(datetime.timezone.utc)
        certificate = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(subject)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=1))
            .add_extension(
                x509.SubjectAlternativeName([x509.DNSName(name) for name in names]),
                critical=False,
            )
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), True)
            .sign(key, hashes.SHA256())
        )
        path = directory / f"{names[0]}.pem"
        path.write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
            + certificate.public_bytes(serialization.Encoding.PEM)
        )
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(path)
        trusted.load_verify_locations(cafile=path)
        return context

    trusted = ssl.create_default_context()
    github = server_context(["github.com", "api.github.com", FILE_HOST])
    return github, server_context(["other.example"]), trusted


class Github:
    """GitHub on loopback, and the network in front of it.

    Attributes:
        dead: The ``(address, port)`` hosts no connection reaches.
        impostors: The addresses another name's server is behind.
        dialled: Each address dialled.
        paths: Each ``host path`` asked.
    """

    def __init__(self, tls, *, dead=(), impostors=(), chunk_s=0.0):
        self.dead, self.impostors = set(dead), set(impostors)
        self.chunk_s = chunk_s
        self.trusted = tls[2]
        self.dialled: list = []
        self.paths: list = []
        self.ports = []
        self.servers = []
        for context in tls[:2]:
            handler = type("Handler", (_GithubHandler,), {"github": self})
            server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            server.daemon_threads = True
            server.socket = context.wrap_socket(
                server.socket, server_side=True, do_handshake_on_connect=False
            )
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.servers.append(server)
            self.ports.append(server.server_port)

    def dial(self, address, timeout):
        self.dialled.append(address[0])
        if address[0] in self.dead:
            raise ConnectionRefusedError(f"{address[0]} refused")
        port = self.ports[1] if address[0] in self.impostors else self.ports[0]
        return socket.create_connection(("127.0.0.1", port), timeout)

    def close(self):
        for server in self.servers:
            server.shutdown()
            server.server_close()


class _GithubHandler(BaseHTTPRequestHandler):
    github: Github
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_GET(self):
        host = self.headers["Host"]
        self.github.paths.append(f"{host} {self.path}")
        if host == "github.com" or self.path.endswith("/assets/77"):
            self._answer(302, b"", {"Location": SIGNED})
        elif host == "api.github.com":
            asset = {"name": "tool_1.0.deb", "id": 77}
            self._answer(200, json.dumps({"assets": [asset]}).encode(), {})
        else:
            first, _, last = self.headers["Range"].removeprefix("bytes=").partition("-")
            start, end = int(first), min(int(last) + 1, len(BODY))
            span = {"Content-Range": f"bytes {start}-{end - 1}/{len(BODY)}"}
            self._answer(206, BODY[start:end], span)

    def _answer(self, status, body, headers):
        try:
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            for start in range(0, len(body), 32 * 1024):
                self.wfile.write(body[start : start + 32 * 1024])
                time.sleep(self.github.chunk_s)
        except OSError:
            self.close_connection = True


@pytest.fixture
def github(tls):
    started = []

    def start(**behaviour) -> Github:
        started.append(Github(tls, **behaviour))
        return started[-1]

    yield start
    for server in started:
        server.close()


class Hosts:
    """An opener that reaches the public hosts file alone."""

    def __init__(self, body=HOSTS.encode()):
        self.body = body

    def __call__(self, request, timeout):
        if request.full_url != UTILS_GITHUB_HOSTS_URL or self.body is None:
            raise ConnectionResetError("reset")
        return self

    def read(self, limit):
        return self.body[:limit]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def route(server, *, opener=None, link=""):
    return route_to(
        SOURCE,
        open_url=opener or Hosts(),
        link=link,
        context=server.trusted,
        dial=server.dial,
    )


def test_the_file_servers_addresses_are_the_install_scripts():
    shell = (INSTALL_DIR / "install.sh").read_text(encoding="utf-8")
    listed = re.search(r'^GITHUB_FILE_ADDRESSES="([^"]+)"', shell, re.M).group(1)
    powershell = (INSTALL_DIR / "install.ps1").read_text(encoding="utf-8-sig")
    start = powershell.index("'185.199.")
    block = powershell[start : powershell.index("\n)", start)]

    assert tuple(listed.split()) == UTILS_GITHUB_FILE_ADDRESSES
    assert tuple(re.findall(r"'([0-9.]+)'", block)) == UTILS_GITHUB_FILE_ADDRESSES
    assert all(
        ipaddress.ip_address(item).is_global for item in UTILS_GITHUB_FILE_ADDRESSES
    )


def test_a_hosts_file_gives_public_ipv4_addresses_alone():
    assert hosts_addresses(HOSTS.encode()) == {
        "github.com": HOSTS_ADDRESS,
        "api.github.com": HOSTS_ADDRESS,
        "objects.githubusercontent.com": HOSTS_FILE_ADDRESS,
    }
    assert hosts_addresses(b"\xff\x00 x\n<html>") == {}


@pytest.mark.parametrize(
    "address, parts",
    [
        (SOURCE, ("iris", "tool", "v1.0", "tool_1.0.deb")),
        ("https://github.com/iris/tool/archive/v1.0.tar.gz", None),
        ("http://github.com/iris/tool/releases/download/v1.0/a", None),
        ("https://github.com.example/iris/tool/releases/download/v1.0/a", None),
        ("https://cnb.cool/iris/tool/-/releases/download/v1.0/a", None),
    ],
)
def test_only_a_release_file_of_github_has_github_s_ways(address, parts):
    assert release_file_parts(address) == parts


def test_the_signed_address_comes_from_the_page(github):
    server = github(dead=["api.github.com"])

    assert route(server).link() == SIGNED


def test_the_signed_address_comes_from_the_api_when_the_page_is_not_reached(github):
    server = github(dead=["github.com", HOSTS_ADDRESS])

    assert route(server).link() == SIGNED
    assert "api.github.com /repos/iris/tool/releases/assets/77" in server.paths


def test_the_signed_address_comes_through_the_hosts_file_s_address(github):
    server = github(dead=["github.com", "api.github.com"])

    assert route(server).link() == SIGNED


def test_the_addresses_are_dns_the_hosts_file_s_and_the_list(github):
    found = route(github(), link=SIGNED)

    found.addresses()
    found._reading.join()

    assert found.addresses() == (
        "",
        HOSTS_FILE_ADDRESS,
        *UTILS_GITHUB_FILE_ADDRESSES,
    )
    unread = route(github(), link=SIGNED, opener=Hosts(None))
    unread.addresses()
    unread._reading.join()
    assert unread.addresses() == ("", *UTILS_GITHUB_FILE_ADDRESSES)
    assert route(github(), link="https://other.example/f").addresses() == ("",)


def test_a_connection_checks_the_certificate_against_the_name(github, tls):
    import urllib.parse

    server = github(impostors=[OTHER_ADDRESS])
    parts = urllib.parse.urlsplit(SIGNED)

    good = HostConnection(
        parts,
        address=FIRST_ADDRESS,
        context=tls[2],
        dial=server.dial,
    )
    good.connect()
    good.close()
    wrong = HostConnection(
        parts,
        address=OTHER_ADDRESS,
        context=tls[2],
        dial=server.dial,
    )
    with pytest.raises(ssl.SSLCertVerificationError):
        wrong.connect()


def test_github_is_fetched_when_its_page_and_most_addresses_are_dead(tmp_path, github):
    """The probe reaches nothing, one address holds another server, and the
    file comes from the three addresses that work."""
    working = UTILS_GITHUB_FILE_ADDRESSES[4:7]
    dead = {"github.com", HOSTS_ADDRESS, FILE_HOST, HOSTS_FILE_ADDRESS}
    dead |= set(UTILS_GITHUB_FILE_ADDRESSES[:3]) | set(UTILS_GITHUB_FILE_ADDRESSES[7:])
    server = github(dead=dead, impostors=[UTILS_GITHUB_FILE_ADDRESSES[3]], chunk_s=0.02)
    told = []

    download = SourceFetcher(
        opener=Hosts(),
        dial=server.dial,
        context=server.trusted,
        clock=lambda: time.monotonic() * 10,
    ).fetch_file(
        file="tool_1.0.deb",
        sources=[SOURCE],
        digest=DIGEST,
        directory=tmp_path,
        limit=10 * 1024 * 1024,
        on_progress=told.append,
    )

    assert download.path.read_bytes() == BODY
    assert set(working) <= set(server.dialled)
    assert told[-1].site == "github.com"
    assert told[-1].received_bytes == told[-1].total_bytes == len(BODY)


def test_a_proxy_in_the_environment_is_seen(monkeypatch):
    for name in ("https_proxy", "HTTPS_PROXY", "no_proxy", "NO_PROXY"):
        monkeypatch.delenv(name, raising=False)
    assert not is_proxied(SOURCE)
    monkeypatch.setenv("https_proxy", "http://10.0.0.1:3128")  # scan: allow
    assert is_proxied(SOURCE)
    monkeypatch.setenv("no_proxy", "github.com")
    assert not is_proxied(SOURCE)
