"""Kimi Code's hooks: ``kimi`` on each account's PATH, ``kimi web`` per account, its token, the forwarder's rule.

What these pin: the launcher beside the module's copy and each account's
PATH are a program's way in, which the hooks write at every configure and
every account's preparation and give back when an account's instance goes,
its record a dot file the instances' record store does not read; the
version is what ``kimi --version`` prints; the verify runs with the
launcher's variables and
the home folder in the module's directory; the instance token derived from
the secret is written as the account into ``~/.kimi-code/server.token``,
mode 600, its folder 700, and only when it differs; each instance runs
``kimi web`` on its loopback port with ``--no-open`` and the app's local
name as its allowed host, from an environment written from scratch with the
automatic update off, under ``umask 077``, its output discarded; the
forwarder's rule trades a token once for its login cookie and a redirect to
the same path whose fragment names the instance token, and passes the
instance token as Bearer or as the WebSocket's subprotocol, or a good cookie,
answering 401 to everything else; the journal reads Kimi Code's own log as
the account.
"""

import json
import ntpath
import os
import stat
import urllib.parse

import pytest

from neutrino_agent.modules.kimi_code.config import (
    KimiCodeConfig,
    KimiCodeInstance,
    cookie_key,
    instance_token,
)
from neutrino_agent.modules.kimi_code.hooks import (
    KimiCodeHooks,
    cookie_name,
    page_address,
    token_path,
)
from neutrino_agent.modules.shared.account_service import (
    AccountEntry,
    ServiceMachine,
)
from neutrino_agent.modules.shared.http_forward import (
    ForwardDecision,
    ForwardRequest,
    mint_login,
)
from neutrino_agent.modules.shared.record_store import InstanceRecordStore
from neutrino_agent.modules.shared.subprocess_run import CommandResult
from neutrino_agent.platforms.base import AgentPlatform

SECRET = "instance-secret"  # scan: allow
TOKEN = instance_token(SECRET)
COOKIE = "neutrino_0123456789ab"
NOW = 1_800_000_000
RECORD = {
    "account": "ann",
    "port": 3200,
    "upstream_port": 15001,
    "secret": SECRET,
    "local_name": "kimi-code-ann.m.localhost",
    "cookie_name": COOKIE,
}
LINUX_STATE = "/var/lib/neutrino/agent/kimi_code"


class Platform(AgentPlatform):
    """A machine whose accounts' commands run as the test's own user."""

    def __init__(self, os_name="linux"):
        self.os_name = os_name
        self.as_accounts: list = []

    def account_process(self, account, argv):
        self.as_accounts.append((account, list(argv)))
        return list(argv), {}


class WayIn:
    """A program's way in, every call recorded."""

    def __init__(self):
        self.calls: list = []
        self.is_changed = True

    def write_launcher(self, text, labelled=()):
        self.calls.append(("write_launcher", text, tuple(labelled)))
        return self.is_changed

    def put_first(self, item, **fields):
        self.calls.append(("put_first", item.account, item.password))

    def let_go(self, account):
        self.calls.append(("let_go", account))

    def remove_ways_in(self, passwords):
        self.calls.append(("remove_ways_in", dict(passwords)))
        return ["kimi_code: gave back the PATH of ann"]


def hooks_for(
    os_name="linux", home="/home/ann", log=None, module_dir=LINUX_STATE, run=None
):
    lines = log if log is not None else []
    hooks = KimiCodeHooks(
        platform=Platform(os_name),
        log=lines.append,
        clock=lambda: NOW,
    )
    entry = AccountEntry(1000, 1000, home, "/bin/bash")

    def lookup(account):
        if account != "ann":
            raise KeyError(account)
        return entry

    machine = {
        "os_name": os_name,
        "module_dir": module_dir,
        "record_dir": os.path.join(module_dir, "records"),
        "lookup_account": lookup,
    }
    if run is not None:
        machine["run"] = run
    hooks.bind(ServiceMachine(**machine), None)
    return hooks


def request(
    path="/", *, token="", headers=(), query=None, is_taken=True
) -> ForwardRequest:
    taken: list = []

    def take_token(secret=None):
        taken.append(token)
        return is_taken

    return ForwardRequest(
        method="GET",
        path=path,
        query=query if query is not None else ({"tkn": [token]} if token else {}),
        headers=tuple(headers),
        token=token,
        take_token=take_token,
    )


# --- the program ---


def test_the_program_is_kimi_in_the_module_s_copy_on_every_system():
    assert hooks_for().program_path == f"{LINUX_STATE}/package/kimi"
    assert hooks_for("darwin").program_path == f"{LINUX_STATE}/package/kimi"
    assert hooks_for("windows").program_path == ntpath.join(
        LINUX_STATE, "package", "kimi.exe"
    )


def test_the_launcher_is_written_while_the_copy_is_there_and_versions_it(tmp_path):
    calls: list = []

    def run(command, **kwargs):
        calls.append((list(command), dict(kwargs)))
        return CommandResult(list(command), 0, "kimi, version 2.9.1\n", "")

    module_dir = str(tmp_path / "kimi_code")
    hooks = hooks_for(module_dir=module_dir, run=run)
    way_in = WayIn()
    hooks._way_in = way_in
    assert hooks.verify() is False
    assert hooks.prepare_module() == []
    assert hooks.module_details() == {"version": ""}

    os.makedirs(os.path.dirname(hooks.program_path))
    open(hooks.program_path, "w").close()
    environment = {
        "KIMI_CODE_NO_AUTO_UPDATE": "1",
        "HOME": os.path.join(module_dir, "verify_home"),
    }

    assert hooks.verify() is True
    assert hooks.verify_environment() == environment
    assert stat.S_IMODE(os.stat(environment["HOME"]).st_mode) == 0o700
    assert hooks.prepare_module() == ["wrote the launcher"]
    assert way_in.calls[-1] == (
        "write_launcher",
        "#!/bin/sh\nKIMI_CODE_NO_AUTO_UPDATE=1\nexport KIMI_CODE_NO_AUTO_UPDATE\n"
        f'exec "{hooks.program_path}" "$@"\n',
        (os.path.join(module_dir, "package"),),
    )
    way_in.is_changed = False
    assert hooks.prepare_module() == []
    assert hooks.module_details() == {"version": "2.9.1"}
    assert hooks.module_details() == {"version": "2.9.1"}
    assert calls == [
        (
            [hooks.program_path, "--version"],
            {"is_checked": False, "timeout_s": 30, "environment": environment},
        )
    ]


def test_a_version_read_that_fails_is_kept_nowhere_and_read_again(tmp_path):
    answers = [
        CommandResult(["kimi"], 1, "", "busy"),
        CommandResult(["kimi"], 0, "nothing\n", ""),
        CommandResult(["kimi"], 0, "kimi, version 2.9.1\n", ""),
    ]
    calls: list = []

    def run(command, **kwargs):
        calls.append(list(command))
        return answers.pop(0)

    hooks = hooks_for(module_dir=str(tmp_path / "kimi_code"), run=run)
    os.makedirs(os.path.dirname(hooks.program_path))
    open(hooks.program_path, "w").close()

    assert hooks.module_details() == {"version": ""}
    assert hooks.module_details() == {"version": ""}
    assert hooks.module_details() == {"version": "2.9.1"}
    assert hooks.module_details() == {"version": "2.9.1"}
    assert len(calls) == 3


def test_an_instance_that_goes_gives_its_account_s_path_back():
    lines: list = []
    hooks = hooks_for(log=lines)
    way_in = WayIn()
    hooks._way_in = way_in

    hooks.retire(dict(RECORD))
    hooks.forget_module()

    assert way_in.calls == [("let_go", "ann"), ("remove_ways_in", {})]
    assert lines == ["kimi_code: gave back the PATH of ann"]


def test_the_path_record_stays_apart_from_the_instances_records(tmp_path):
    module_dir = str(tmp_path / "kimi_code")
    os.makedirs(module_dir)
    hooks = hooks_for(module_dir=module_dir)
    store = InstanceRecordStore(directory=module_dir, fields=hooks.record_fields)
    with open(os.path.join(module_dir, "ann.json"), "w", encoding="utf-8") as stream:
        json.dump(RECORD, stream)
    with open(hooks.way_in.record_path, "w", encoding="utf-8") as stream:
        json.dump({"accounts": {"bob": {"account": "bob"}}}, stream)

    assert os.path.basename(hooks.way_in.record_path) == ".path_record.json"
    assert store.accounts() == ["ann"]


# --- the token ---


def test_the_token_is_written_as_the_account_once_its_folder_700_the_file_600(
    tmp_path,
):
    way_in = WayIn()
    home = str(tmp_path / "ann")
    os.makedirs(home)
    hooks = hooks_for(home=home)
    hooks._way_in = way_in
    parsed = KimiCodeConfig.from_dict({"instances": [dict(RECORD)]})
    instance = parsed.instances[0]
    entry = hooks.machine.lookup_account("ann")
    path = token_path(home)

    assert hooks.prepare(parsed, instance, entry) == ["wrote the server token of ann"]

    with open(path, "rb") as stream:
        assert stream.read() == TOKEN.encode("ascii")
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    assert stat.S_IMODE(os.stat(os.path.dirname(path)).st_mode) == 0o700
    assert ("put_first", "ann", "") in way_in.calls
    assert all(account == "ann" for account, _argv in hooks._platform.as_accounts)
    assert hooks.prepare(parsed, instance, entry) == []

    with open(path, "wb") as stream:
        stream.write(b"rotated-by-the-person")
    assert hooks.prepare(parsed, instance, entry) == ["wrote the server token of ann"]
    with open(path, "rb") as stream:
        assert stream.read() == TOKEN.encode("ascii")


def test_the_token_s_file_is_under_kimi_code_s_folder_on_every_system():
    assert token_path("/home/ann") == "/home/ann/.kimi-code/server.token"
    assert (
        token_path("C:\\Users\\ann", ntpath.join)
        == "C:\\Users\\ann\\.kimi-code\\server.token"
    )


# --- the service ---


def test_a_linux_instance_runs_kimi_web_from_the_template_s_environment():
    hooks = hooks_for()
    instance = KimiCodeInstance.from_dict(dict(RECORD))
    entry = hooks.machine.lookup_account("ann")

    service = hooks.service(instance, entry, dict(RECORD))

    assert service.command == (
        "/var/lib/neutrino/agent/kimi_code/package/kimi",
        "web",
        "--port",
        "${NEUTRINO_KIMI_CODE_PORT}",
        "--no-open",
        "$NEUTRINO_KIMI_CODE_ALLOWED",
    )
    assert service.environment == {
        "KIMI_CODE_NO_AUTO_UPDATE": "1",
        "HOME": "/home/ann",
        "PATH": "/home/ann/.local/bin:/home/ann/bin:/usr/local/bin:/usr/bin:/bin",
        "NEUTRINO_KIMI_CODE_PORT": "15001",
        "NEUTRINO_KIMI_CODE_ALLOWED": "--allowed-host kimi-code-ann.m.localhost",
    }
    assert service.umask == "077"
    assert service.working_directory == "~"
    assert service.listen_port == 15001
    assert service.is_output_discarded is True


@pytest.mark.parametrize("os_name", ["darwin", "windows"])
def test_a_macos_or_windows_instance_names_its_port_and_host_on_the_command(os_name):
    hooks = hooks_for(os_name)
    instance = KimiCodeInstance.from_dict({**RECORD, "password": "pw"})

    service = hooks.service(instance, hooks.machine.lookup_account("ann"), RECORD)

    assert service.command == (
        hooks.program_path,
        "web",
        "--port",
        "15001",
        "--no-open",
        "--allowed-host",
        "kimi-code-ann.m.localhost",
    )
    assert service.environment["KIMI_CODE_NO_AUTO_UPDATE"] == "1"
    if os_name == "windows":
        assert service.environment["PATH"] == "%PATH%"
        assert service.password == "pw"
    else:
        assert service.environment["PATH"].startswith("/home/ann/.local/bin:")


def test_an_instance_with_no_local_name_names_no_allowed_host():
    hooks = hooks_for("darwin")
    instance = KimiCodeInstance.from_dict({**RECORD, "local_name": ""})

    service = hooks.service(instance, hooks.machine.lookup_account("ann"), RECORD)

    assert "--allowed-host" not in service.command


# --- the forwarder's rule ---


def test_a_token_trades_for_the_cookie_and_a_redirect_whose_fragment_hands_the_token():
    hooks = hooks_for()

    decision = hooks.admit(
        request("/sessions", token="t", query={"tkn": ["t"], "tab": ["2"]}), RECORD
    )

    assert decision.status == 302
    headers = dict(decision.headers)
    assert headers["Location"] == "/sessions?tab=2#token=" + urllib.parse.quote(TOKEN)
    login = mint_login(cookie_key(SECRET), NOW + 7 * 24 * 3600)
    assert headers["Set-Cookie"] == (
        f"{COOKIE}={login}; Path=/; HttpOnly; SameSite=Lax; Max-Age=604800"
    )
    assert headers["Cache-Control"] == "no-store"
    assert headers["Referrer-Policy"] == "no-referrer"


def test_a_token_that_does_not_verify_is_refused():
    decision = hooks_for().admit(request(token="t", is_taken=False), RECORD)
    assert decision == ForwardDecision(status=401)


def test_the_instance_token_as_bearer_or_subprotocol_or_a_good_cookie_passes():
    hooks = hooks_for()
    good = mint_login(cookie_key(SECRET), NOW + 60)

    for headers in (
        [("Authorization", f"Bearer {TOKEN}")],
        [
            ("Upgrade", "websocket"),
            ("Sec-WebSocket-Protocol", f"kimi-code.v1, kimi-code.bearer.{TOKEN}"),
        ],
        [("Cookie", f"{COOKIE}={good}")],
    ):
        assert hooks.admit(request(headers=headers), RECORD).status == 0


def test_everything_else_is_refused():
    hooks = hooks_for()
    expired = mint_login(cookie_key(SECRET), NOW - 1)
    forged = mint_login(b"another key" * 3, NOW + 60)

    for headers in (
        [],
        [("Authorization", "Bearer wrong")],
        [("Sec-WebSocket-Protocol", f"kimi-code.bearer.{TOKEN}")],
        [("Upgrade", "websocket"), ("Sec-WebSocket-Protocol", "kimi-code.bearer.x")],
        [("Cookie", f"{COOKIE}={expired}")],
        [("Cookie", f"{COOKIE}={forged}")],
        [("Cookie", f"neutrino_other={mint_login(cookie_key(SECRET), NOW + 60)}")],
    ):
        assert hooks.admit(request(headers=headers), RECORD).status == 401


def test_the_cookie_s_name_is_the_entry_s_else_the_port_s():
    assert cookie_name(RECORD) == COOKIE
    assert cookie_name({"port": 3200}) == "neutrino_kimi_code_3200"


def test_the_page_address_keeps_the_path_and_drops_the_token_alone():
    assert page_address(request("/", token="t"), "abc") == "/#token=abc"
    assert page_address(request("", query={}), "abc") == "/#token=abc"


# --- the journal ---


def test_the_journal_reads_kimi_code_s_own_log_as_the_account(tmp_path):
    home = str(tmp_path / "ann")
    log = os.path.join(home, ".kimi-code", "logs", "kimi-code.log")
    os.makedirs(os.path.dirname(log))
    with open(log, "w", encoding="utf-8") as stream:
        stream.write("one\ntwo\n")
    hooks = hooks_for(home=home)

    assert hooks.journal_log(RECORD) == log
    assert hooks.read_journal("ann", log, 1) == ["two"]
    assert hooks._platform.as_accounts
    assert hooks.journal_log({"account": "ghost"}) == ""
