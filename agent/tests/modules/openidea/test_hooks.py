"""OpenIDEA's hooks: ``openidea-server --web``, its login, the service's ``PATH``, the AppImage's place.

What these pin: each instance runs the module's ``server/openidea-server
--web`` with its address, port, front end and a token derived from the
secret in its environment, the environment root-only, the output discarded,
under ``umask 077``; the launcher folders of the account's programs lead its
``PATH``; the forwarder trades a verified token for the page's
``openidea_token`` cookie, asked with a ``POST /api/auth`` of that token,
sets it under the entry's name and redirects, answers 502 when the page sets
none, 401 to a token that does not verify and to a request with neither, and
passes a request holding the entry's cookie; the AppImage is kept in the
module's directory; the configuration refuses what CodeBuddy Code's refuses.
"""

import json
import os
import plistlib
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.openidea.config import OpenideaConfig, page_token
from neutrino_agent.modules.openidea.hooks import (
    OpenideaHooks,
    page_cookie,
    page_login,
)
from neutrino_agent.modules.shared.account_service import AccountEntry, ServiceMachine
from neutrino_agent.modules.shared.http_forward import RELAY, ForwardRequest
from neutrino_agent.modules.shared.subprocess_run import CommandResult
from neutrino_agent.platforms.base import AgentPlatform

SECRET = "instance-secret"  # scan: allow
COOKIE = "neutrino_0123456789ab"
RECORD = {
    "account": "ann",
    "port": 3401,
    "upstream_port": 15000,
    "secret": SECRET,
    "local_name": "openidea-ann.m.localhost",
    "cookie_name": COOKIE,
}


class Platform(AgentPlatform):
    def __init__(self, os_name="linux", var_dir="/var/lib/neutrino/agent"):
        self.os_name = os_name
        self._var_dir = var_dir

    def agent_var_dir(self):
        return self._var_dir


class Login:
    """The page's answers to the forwarder's login, recorded."""

    def __init__(self, status=200, headers=None):
        self.asked: list = []
        self.status = status
        self.headers = (
            headers
            if headers is not None
            else [("Set-Cookie", "openidea_token=VALUE; Path=/; HttpOnly")]
        )

    def __call__(self, port, token):
        self.asked.append((port, token))
        return self.status, self.headers


def hooks_for(tmp_path, os_name="linux", login=None):
    home = str(tmp_path / "home" / "ann")
    os.makedirs(home, exist_ok=True)
    module_dir = str(tmp_path / "state" / "openidea")
    hooks = OpenideaHooks(
        platform=Platform(os_name), log=lambda line: None, login=login or Login()
    )
    entry = AccountEntry(1000, 1000, home, "/bin/bash")
    hooks.bind(
        ServiceMachine(
            os_name=os_name,
            module_dir=module_dir,
            record_dir=module_dir,
            lookup_account=lambda account: entry,
            run=lambda *args, **kwargs: None,
        ),
        lambda account, **changes: None,
    )
    return hooks, entry, module_dir


def config(**extra):
    return OpenideaConfig.from_dict(
        {
            "instances": [
                {
                    "account": "ann",
                    "secret": SECRET,
                    "local_name": "openidea-ann.m.localhost",
                    "cookie_name": COOKIE,
                    "programs": ["codex", "claude_code"],
                    **extra,
                }
            ]
        }
    )


def request(path="/", token="", taken=True, headers=()):
    return ForwardRequest(
        method="GET",
        path=path,
        query={"tkn": [token]} if token else {},
        headers=tuple(headers),
        token=token,
        take_token=lambda: taken,
    )


def test_the_linux_service_serves_the_front_end_on_loopback_with_its_token(
    tmp_path,
):
    hooks, entry, module_dir = hooks_for(tmp_path)

    service = hooks.service(config().instances[0], entry, RECORD)

    assert service.command == (
        os.path.join(module_dir, "server", "openidea-server"),
        "--web",
    )
    environment = service.environment
    assert environment["OPENIDEA_HOST"] == "127.0.0.1"
    assert environment["OPENIDEA_PORT"] == "15000"
    assert environment["OPENIDEA_WEB_DIR"] == os.path.join(module_dir, "dist")
    assert environment["OPENIDEA_WEB_TOKEN"] == page_token(SECRET)
    assert environment["HOME"] == entry.home
    assert (service.umask, service.listen_port) == ("077", 15000)
    assert service.is_environment_secret and service.is_output_discarded
    assert SECRET not in " ".join(service.command)


def test_the_account_s_programs_lead_the_path_in_the_agent_s_order(tmp_path):
    hooks, entry, _ = hooks_for(tmp_path)

    service = hooks.service(config().instances[0], entry, RECORD)

    assert service.environment["PATH"].split(":") == [
        "/var/lib/neutrino/agent/claude_code/bin",
        "/var/lib/neutrino/agent/codex/bin",
        os.path.join(entry.home, ".local", "bin"),
        os.path.join(entry.home, "bin"),
        "/usr/local/bin",
        "/usr/bin",
        "/bin",
    ]


def test_the_windows_service_names_the_exe_and_ends_with_the_account_s_path(
    tmp_path,
):
    hooks, entry, module_dir = hooks_for(tmp_path, os_name="windows")

    service = hooks.service(config(password="pw").instances[0], entry, RECORD)

    assert service.command[0].endswith("openidea-server.exe")
    assert service.environment["PATH"].endswith(";%PATH%")
    assert "HOME" not in service.environment


def test_a_verified_token_trades_for_the_page_s_cookie_under_the_entry_s_name(
    tmp_path,
):
    login = Login()
    hooks, _, _ = hooks_for(tmp_path, login=login)

    decision = hooks.admit(request(path="/project", token="t"), RECORD)

    assert login.asked == [(15000, page_token(SECRET))]
    assert decision.status == 302
    assert ("Location", "/project") in decision.headers
    assert ("Set-Cookie", f"{COOKIE}=VALUE; Path=/; HttpOnly") in decision.headers


def test_a_page_that_sets_no_cookie_answers_502(tmp_path):
    hooks, _, _ = hooks_for(tmp_path, login=Login(status=401, headers=[]))

    assert hooks.admit(request(token="t"), RECORD).status == 502


def test_a_token_that_does_not_verify_and_a_bare_request_answer_401(tmp_path):
    hooks, _, _ = hooks_for(tmp_path)

    assert hooks.admit(request(token="t", taken=False), RECORD).status == 401
    assert hooks.admit(request(), RECORD).status == 401


def test_the_entry_s_cookie_passes(tmp_path):
    hooks, _, _ = hooks_for(tmp_path)

    decision = hooks.admit(request(headers=[("Cookie", f"{COOKIE}=VALUE")]), RECORD)

    assert decision is RELAY
    assert hooks.page_cookie == "openidea_token"


def test_the_page_s_cookie_is_read_by_its_name_alone():
    headers = [
        ("Set-Cookie", "other=1"),
        ("set-cookie", "openidea_token=abc; Path=/; HttpOnly; SameSite=Strict"),
    ]

    assert page_cookie(headers) == "abc; Path=/; HttpOnly; SameSite=Strict"
    assert page_cookie([("Set-Cookie", "openidea_tokenx=1")]) == ""


def test_the_login_posts_the_token_as_json():
    seen: list = []

    class Page(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers["Content-Length"])
            seen.append((self.path, json.loads(self.rfile.read(length))))
            self.send_response(200)
            self.send_header("Set-Cookie", "openidea_token=S; Path=/")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Page)
    thread = threading.Thread(target=server.handle_request)
    thread.start()
    try:
        status, headers = page_login(server.server_address[1], "tok")
    finally:
        thread.join()
        server.server_close()

    assert status == 200
    assert seen == [("/api/auth", {"token": "tok"})]
    assert page_cookie(headers) == "S; Path=/"


def test_a_page_that_does_not_answer_raises_os_error():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    with pytest.raises(OSError):
        page_login(port, "tok")


def test_the_appimage_is_kept_in_the_module_s_directory(tmp_path):
    hooks, _, module_dir = hooks_for(tmp_path)

    path = hooks.binary_path({"name": "desktop", "kind": "appimage"})

    assert path == os.path.join(module_dir, "OpenIDEA.AppImage")


def test_the_check_finds_the_web_server(tmp_path):
    hooks, _, module_dir = hooks_for(tmp_path)
    assert not hooks.verify()

    os.makedirs(os.path.join(module_dir, "server"))
    open(os.path.join(module_dir, "server", "openidea-server"), "w").close()

    assert hooks.verify()


@pytest.mark.parametrize(
    "instances, os_name, code",
    [
        ([{"account": "a b", "secret": "s"}], "linux", "account_invalid"),
        (
            [{"account": "ann", "secret": "s"}, {"account": "ANN", "secret": "s"}],
            "linux",
            "account_duplicate",
        ),
        ([{"account": "ann"}], "linux", "secret_missing"),
        ([{"account": "ann", "secret": "s"}], "windows", "credential_missing"),
    ],
)
def test_the_configuration_names_its_first_problem(instances, os_name, code):
    with pytest.raises(ModuleApplyError) as raised:
        OpenideaConfig.from_dict({"instances": instances}).validate(os_name=os_name)

    assert raised.value.code == code


def test_the_page_token_is_derived_and_stable():
    assert page_token(SECRET) == page_token(SECRET)
    assert len(page_token(SECRET)) == 43
    assert page_token(SECRET) != page_token("other")


class VersionRun:
    """``openidea-server --version``, answered and counted."""

    def __init__(self, printed="openidea-server 0.1.63 (protocol 5)\n"):
        self.calls: list = []
        self.printed = printed

    def __call__(self, command, *, is_checked=True, input_text=None, timeout_s=0):
        self.calls.append(list(command))
        return CommandResult(list(command), 0, self.printed, "")


def versioned_hooks(tmp_path, os_name, run):
    hooks = OpenideaHooks(platform=Platform(os_name), log=lambda line: None)
    module_dir = tmp_path / "state" / "openidea"
    hooks.bind(
        ServiceMachine(
            os_name=os_name,
            module_dir=str(module_dir),
            record_dir=str(module_dir),
            lookup_account=lambda account: None,
            run=run,
        ),
        None,
    )
    return hooks, module_dir


def test_the_version_is_what_the_server_prints_read_once_per_server_file(tmp_path):
    run = VersionRun()
    hooks, module_dir = versioned_hooks(tmp_path, "linux", run)
    assert hooks.module_details() == {"version": ""}

    (module_dir / "server").mkdir(parents=True)
    (module_dir / "server" / "openidea-server").write_bytes(b"\x7fELF")

    assert hooks.module_details() == {"version": "0.1.63"}
    assert hooks.module_details() == {"version": "0.1.63"}
    assert run.calls == [[str(module_dir / "server" / "openidea-server"), "--version"]]
    run.printed = "unexpected words\n"
    (module_dir / "server" / "openidea-server").write_bytes(b"\x7fELF2")
    assert hooks.module_details() == {"version": ""}


def test_a_mac_with_the_desktop_program_alone_reads_the_bundle_s_version(tmp_path):
    hooks, module_dir = versioned_hooks(tmp_path, "darwin", VersionRun())
    contents = module_dir / "desktop" / "OpenIDEA.app" / "Contents"
    contents.mkdir(parents=True)
    with open(contents / "Info.plist", "wb") as stream:
        plistlib.dump({"CFBundleShortVersionString": "0.1.63"}, stream)

    assert hooks.module_details() == {"version": "0.1.63"}
