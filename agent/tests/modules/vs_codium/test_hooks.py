"""VSCodium's hooks: the web server and the desktop program, each instance's socket or port, the cookies.

What these pin: the web server's archive lands through the shared unpack in
``web``, read-only, and the version is the one its ``package.json`` names,
else the desktop program's; after an install the desktop program's sandbox
helper is setuid on Linux; a socket path the system cannot bind, a missing
secret and, on Windows, a missing password are refused; while the recipe
leaves the web server out, no instance runs; each instance runs the
server's Node.js as the account on its socket in its own run directory on
Linux and macOS and on its loopback port on Windows, with a connection
token file derived from the secret; and the forwarder, driven against a
fake server on a socket, trades a token once for its login cookie and the
server's token cookie and a redirect without the token, refuses a request
with neither, and passes a request with a good cookie on with the server's
cookie in it.
"""

import io
import os
import shutil
import socket
import socketserver
import stat
import tarfile
import tempfile
import threading
import time

import pytest

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.shared.account_service import (
    AccountEntry,
    ServiceMachine,
)
from neutrino_agent.modules.shared.http_forward import (
    InstanceForwarder,
    mint_login,
    mint_token,
)
from neutrino_agent.modules.shared.package import unpack_artifact
from neutrino_agent.modules.vs_codium.config import connection_token, cookie_key
from neutrino_agent.modules.vs_codium.hooks import (
    VsCodiumHooks,
    address_without_token,
    cookie_name,
)
from neutrino_agent.platforms.base import AgentPlatform

SECRET = "instance-secret"  # scan: allow
COOKIE = "neutrino_0123456789ab"
INSTANCE = {
    "account": "ann",
    "secret": SECRET,
    "local_name": "vscodium-ann.m.localhost",
    "cookie_name": COOKIE,
}
CONFIG = {"instances": [INSTANCE]}
ANN = AccountEntry(1001, 1002, "/home/ann", "/bin/bash")
MAC_ANN = AccountEntry(501, 20, "/Users/ann", "")


class Platform(AgentPlatform):
    def __init__(self, os_name="linux"):
        self.os_name = os_name


def hooks_for(os_name, module_dir, **kwargs) -> VsCodiumHooks:
    hooks = VsCodiumHooks(platform=Platform(os_name), log=lambda line: None, **kwargs)
    machine = ServiceMachine(
        os_name=os_name,
        module_dir=module_dir,
        record_dir=os.path.join(os.path.dirname(module_dir), "config", "vs_codium"),
        lookup_account=lambda account: ANN,
    )
    hooks.bind(machine, None)
    return hooks


def web_archive(path, version="1.143.17232") -> str:
    members = {
        "./node": b"\x7fELF",
        "./out/server-main.js": b"//",
        "./package.json": ('{"name": "VSCodium", "version": "%s"}' % version).encode(),
    }
    with tarfile.open(path, "w:gz") as archive:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o755
            archive.addfile(info, io.BytesIO(data))
    return str(path)


# --- the software ---


def test_the_web_server_lands_in_web_read_only_and_names_the_version(tmp_path):
    hooks = hooks_for("linux", str(tmp_path / "vs_codium"))
    assert hooks.verify() is False
    assert hooks.module_details() == {"version": ""}

    unpack_artifact(
        {"name": "web", "kind": "tar_gz", "directory": "web"},
        web_archive(tmp_path / "web.tar.gz"),
        module_dir=str(tmp_path / "vs_codium"),
        join=os.path.join,
    )

    assert hooks.verify() is True
    assert hooks.node_path() == str(tmp_path / "vs_codium" / "web" / "node")
    assert stat.S_IMODE(os.stat(hooks.server_path()).st_mode) & 0o222 == 0
    assert hooks.module_details() == {"version": "1.143.17232"}


def test_without_the_web_server_the_version_is_the_desktop_programs(tmp_path):
    package = tmp_path / "vs_codium" / "desktop" / "resources" / "app"
    package.mkdir(parents=True)
    (package / "package.json").write_text('{"version": "1.143.17232"}')

    hooks = hooks_for("linux", str(tmp_path / "vs_codium"))

    assert hooks.module_details() == {"version": "1.143.17232"}
    assert hooks_for("windows", str(tmp_path / "vs_codium")).module_details() == {
        "version": ""
    }


def test_after_an_install_the_sandbox_helper_is_setuid_on_linux_alone(tmp_path):
    helper = tmp_path / "vs_codium" / "desktop" / "chrome-sandbox"
    helper.parent.mkdir(parents=True)
    helper.write_bytes(b"\x7fELF")
    os.chmod(helper, 0o755)

    hooks_for("darwin", str(tmp_path / "vs_codium")).after_install()
    assert stat.S_IMODE(helper.stat().st_mode) == 0o755
    hooks_for("linux", str(tmp_path / "vs_codium")).after_install()

    assert stat.S_IMODE(helper.stat().st_mode) == 0o4555


# --- the configuration ---


def test_a_socket_path_the_system_cannot_bind_is_refused():
    hooks = hooks_for("linux", "/" + "d" * 90)

    with pytest.raises(ModuleApplyError) as refused:
        hooks.parse(CONFIG)

    assert refused.value.code == "account_invalid"
    assert hooks_for("windows", "C:\\" + "d" * 80).parse(
        {"instances": [{**INSTANCE, "password": "pw"}]}
    )


@pytest.mark.parametrize(
    "os_name, instance, code",
    [
        ("linux", {**INSTANCE, "secret": ""}, "secret_missing"),
        ("windows", INSTANCE, "credential_missing"),
        ("linux", {**INSTANCE, "account": "a b"}, "account_invalid"),
    ],
)
def test_a_configuration_missing_what_it_needs_is_refused(
    tmp_path, os_name, instance, code
):
    with pytest.raises(ModuleApplyError) as refused:
        hooks_for(os_name, str(tmp_path)).parse({"instances": [instance]})

    assert refused.value.code == code


def test_no_instance_runs_while_the_recipe_leaves_the_web_server_out(tmp_path):
    hooks = hooks_for("linux", str(tmp_path))

    hooks.take_recipe({"runner": "vs_codium", "components": ["desktop"]})
    assert hooks.parse(CONFIG).instances == []
    hooks.take_recipe({"runner": "vs_codium", "components": ["web"]})
    assert len(hooks.parse(CONFIG).instances) == 1


# --- each instance's service ---


def test_a_linux_instance_runs_on_its_socket_with_its_connection_token(tmp_path):
    module_dir = str(tmp_path / "vs_codium")
    hooks = hooks_for("linux", module_dir)
    instance = hooks.parse(CONFIG).instances[0]

    service = hooks.service(instance, ANN, {"account": "ann", "port": 8111})

    token_path = os.path.join(module_dir, "tokens", "ann.token")
    assert service.command == (
        os.path.join(module_dir, "web", "node"),
        os.path.join(module_dir, "web", "out", "server-main.js"),
        "--socket-path",
        os.path.join(module_dir, "run", "ann", "vs_codium.sock"),
        "--connection-token-file",
        token_path,
    )
    assert service.files == ((token_path, connection_token(SECRET)),)
    assert service.directories == (os.path.join(module_dir, "run", "ann"),)
    assert service.stale_files == (
        os.path.join(module_dir, "run", "ann", "vs_codium.sock"),
    )
    assert service.listen_port == 0
    assert service.working_directory == "~"
    assert hooks.page_port_field == ""


def test_a_windows_instance_listens_on_its_loopback_port_with_its_password():
    hooks = hooks_for("windows", "C:\\ProgramData\\Neutrino\\agent\\state\\vs_codium")
    instance = hooks.parse({"instances": [{**INSTANCE, "password": "pw"}]}).instances[0]

    service = hooks.service(
        instance, ANN, {"account": "ann", "port": 8111, "upstream_port": 40001}
    )

    assert service.command[0].endswith("vs_codium\\web\\node.exe")
    assert service.command[2:6] == ("--host", "127.0.0.1", "--port", "40001")
    assert service.command[-1].endswith("vs_codium\\tokens\\ann.token")
    assert service.password == "pw"
    assert service.listen_port == 40001
    assert service.directories == ()
    assert service.stale_files == ()
    assert hooks.page_port_field == "upstream_port"


def test_a_mac_instance_carries_the_accounts_home_and_shell(tmp_path):
    hooks = hooks_for("darwin", str(tmp_path))
    instance = hooks.parse(CONFIG).instances[0]

    service = hooks.service(instance, MAC_ANN, {"account": "ann"})

    assert service.environment["HOME"] == "/Users/ann"
    assert service.environment["SHELL"] == "/bin/zsh"
    assert service.environment["USER"] == "ann"
    assert service.stale_files == (
        os.path.join(str(tmp_path), "run", "ann", "vs_codium.sock"),
    )


def test_the_connection_token_and_the_cookie_key_differ_per_secret():
    assert connection_token(SECRET) != connection_token("other")
    assert len(connection_token(SECRET)) == 64
    assert cookie_key(SECRET) != cookie_key("other")
    assert cookie_name({"port": 8111}) == "neutrino_vs_codium_8111"
    assert cookie_name({"cookie_name": COOKIE}) == COOKIE


def test_a_token_s_redirect_keeps_the_rest_of_the_address():
    assert address_without_token("/a", {"tkn": ["t"], "x": ["1"]}) == "/a?x=1"
    assert address_without_token("", {"tkn": ["t"]}) == "/"


# --- the forwarder, against a fake server on a socket ---


class FakeServer(socketserver.ThreadingUnixStreamServer):
    """Every request kept and answered 200, on a Unix socket."""

    daemon_threads = True

    def __init__(self, path):
        self.requests: list = []
        super().__init__(path, FakeServerConnection)
        threading.Thread(
            target=self.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
        ).start()

    def stop(self):
        self.shutdown()
        self.server_close()


class FakeServerConnection(socketserver.BaseRequestHandler):
    def handle(self):
        received = b""
        while b"\r\n\r\n" not in received:
            chunk = self.request.recv(65536)
            if not chunk:
                return
            received += chunk
        self.server.requests.append(received)
        self.request.sendall(
            b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok"
        )


@pytest.fixture
def module_dir():
    directory = tempfile.mkdtemp(prefix="vc", dir="/tmp")
    os.makedirs(os.path.join(directory, "run", "ann"))
    yield directory
    shutil.rmtree(directory, ignore_errors=True)


@pytest.fixture
def server(module_dir):
    fake = FakeServer(os.path.join(module_dir, "run", "ann", "vs_codium.sock"))
    yield fake
    fake.stop()


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@pytest.fixture
def listening(server, module_dir):
    record = {
        "account": "ann",
        "port": free_port(),
        "secret": SECRET,
        "cookie_name": COOKIE,
    }
    forwarder = InstanceForwarder(
        name="vs_codium",
        record=record,
        hooks=hooks_for("linux", module_dir),
        clock=time.time,
        log=lambda line: None,
        ready_poll_s=0.05,
        retry_s=0.05,
    )
    forwarder.start()
    deadline = time.monotonic() + 5
    while not forwarder.is_listening and time.monotonic() < deadline:
        time.sleep(0.02)
    yield forwarder.listen_address[1]
    forwarder.close()


def ask(port, request: bytes) -> bytes:
    request = request.replace(
        b"\r\n\r\n", b"\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n", 1
    )
    with socket.create_connection(("127.0.0.1", port), timeout=5) as client:
        client.sendall(request)
        received = b""
        while True:
            data = client.recv(65536)
            if not data:
                return received
            received += data


def status_of(answer: bytes) -> int:
    return int(answer.split(b" ", 2)[1])


def headers_of(answer: bytes, name: bytes) -> list:
    found = []
    for line in answer.split(b"\r\n\r\n")[0].split(b"\r\n")[1:]:
        key, _, value = line.partition(b":")
        if key.strip().lower() == name:
            found.append(value.strip().decode())
    return found


def test_a_token_is_traded_once_for_both_cookies_and_a_redirect(listening, server):
    token = mint_token(SECRET, expiry=int(time.time()) + 60, nonce=os.urandom(16))

    first = ask(listening, f"GET /a?x=1&tkn={token} HTTP/1.1\r\n\r\n".encode())
    second = ask(listening, f"GET /a?tkn={token} HTTP/1.1\r\n\r\n".encode())

    assert status_of(first) == 302
    assert headers_of(first, b"location") == ["/a?x=1"]
    login, server_cookie = headers_of(first, b"set-cookie")
    assert login.startswith(f"{COOKIE}=") and "HttpOnly" in login
    assert server_cookie.startswith(f"vscode-tkn={connection_token(SECRET)};")
    assert status_of(second) == 401
    assert server.requests == []


def test_a_request_with_neither_a_token_nor_a_cookie_is_refused(listening, server):
    assert status_of(ask(listening, b"GET / HTTP/1.1\r\n\r\n")) == 401
    assert server.requests == []


def test_a_good_cookie_reaches_the_socket_with_the_servers_cookie(listening, server):
    login = mint_login(cookie_key(SECRET), int(time.time()) + 3600)
    cookies = f"{COOKIE}={login}; vscode-tkn={connection_token(SECRET)}"

    answer = ask(listening, f"GET / HTTP/1.1\r\nCookie: {cookies}\r\n\r\n".encode())

    assert status_of(answer) == 200
    (request,) = server.requests
    assert f"vscode-tkn={connection_token(SECRET)}".encode() in request


def test_a_good_cookie_passes_the_page_s_own_tkn_untouched(listening, server):
    """VSCodium asks for ``vscode-remote-resource?path=…&tkn=<connection
    token>``; that ``tkn`` is the server's and no forwarder token."""
    login = mint_login(cookie_key(SECRET), int(time.time()) + 3600)
    cookies = f"{COOKIE}={login}; vscode-tkn={connection_token(SECRET)}"
    target = (
        "/stable-x/vscode-remote-resource?path=%2Fhome%2Fann%2Fa.png"
        f"&tkn={connection_token(SECRET)}"
    )

    answer = ask(
        listening, f"GET {target} HTTP/1.1\r\nCookie: {cookies}\r\n\r\n".encode()
    )

    assert status_of(answer) == 200
    (request,) = server.requests
    assert request.startswith(f"GET {target} HTTP/1.1".encode())


def test_a_token_still_logs_in_beside_a_stale_cookie(listening, server):
    stale = mint_login(cookie_key(SECRET), int(time.time()) - 10)
    token = mint_token(SECRET, expiry=int(time.time()) + 60, nonce=os.urandom(16))

    answer = ask(
        listening,
        f"GET /?tkn={token} HTTP/1.1\r\nCookie: {COOKIE}={stale}\r\n\r\n".encode(),
    )

    assert status_of(answer) == 302
    assert server.requests == []
