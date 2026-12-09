"""CodeBuddy Code's hooks: CloudCLI's install, ``codebuddy --serve``, its login, the account's ``PATH``.

What these pin: npm installs CodeBuddy Code for each account under the
module's unit and codes; each instance runs ``codebuddy --serve`` on
loopback with the module's Node.js, through its environment on Linux, the
page's login on with the password derived from the secret, the host check
off, every origin answered and the updater off, the environment root-only,
the output discarded, under ``umask 077``; the forwarder trades a verified
token for the page's ``gateway_session`` cookie asked with that password,
sets it under the entry's name and redirects, answers 502 when the page
sets none, 401 to a token that does not verify and to a request with
neither, and passes a request holding the entry's cookie; the launcher
starts the account's own ``bin/codebuddy`` with the updater off; a record
keeps the version npm installed.
"""

import json
import os

import pytest

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.codebuddy_code.config import (
    CodebuddyCodeConfig,
    page_password,
)
from neutrino_agent.modules.codebuddy_code.hooks import (
    CodebuddyCodeHooks,
    page_cookie,
)
from neutrino_agent.modules.shared.account_service import AccountEntry, ServiceMachine
from neutrino_agent.modules.shared.http_forward import RELAY, ForwardRequest
from neutrino_agent.modules.shared.record_store import InstanceRecordStore
from neutrino_agent.modules.shared.subprocess_run import CommandResult
from neutrino_agent.platforms.base import AgentPlatform

SECRET = "instance-secret"  # scan: allow
COOKIE = "neutrino_0123456789ab"
VERSION = "2.190.0"
SCRIPT = ".local/share/neutrino/agent/codebuddy_code/npm/node_modules/@tencent-ai/codebuddy-code/bin/codebuddy"
RECIPE = {
    "runner": "codebuddy_code",
    "method": "hub",
    "params": {
        "version": VERSION,
        "artifacts": [
            {"name": "node", "kind": "tar_gz", "directory": "node"},
            {
                "name": "codebuddy_code",
                "kind": "npm",
                "package": "@tencent-ai/codebuddy-code",
                "digest": "sha512-x",
                "source_set": "npm",
            },
        ],
    },
}
RECORD = {
    "account": "ann",
    "port": 3301,
    "upstream_port": 15000,
    "secret": SECRET,
    "local_name": "codebuddy-ann.m.localhost",
    "cookie_name": COOKIE,
}


class Platform(AgentPlatform):
    def __init__(self, os_name="linux"):
        self.os_name = os_name
        self.labelled: list = []

    def label_programs(self, path):
        self.labelled.append(path)


class Recorder:
    """Every command the hooks run on the machine, none of them run."""

    failing = ""

    def __init__(self):
        self.calls: list = []

    def __call__(self, command, *, is_checked=True, input_text=None, timeout_s=0):
        self.calls.append(list(command))
        code = 1 if command[0] == self.failing else 0
        return CommandResult(list(command), code, "npm error" if code else "", "")


class Login:
    """The page's answers to the forwarder's login, recorded."""

    def __init__(self, status=200, headers=None):
        self.asked: list = []
        self.status = status
        self.headers = (
            headers
            if headers is not None
            else [("Set-Cookie", "gateway_session=VALUE; Path=/; HttpOnly")]
        )

    def __call__(self, port, password):
        self.asked.append((port, password))
        return self.status, self.headers


def hooks_for(tmp_path, os_name="linux", login=None):
    home = str(tmp_path / "home" / "ann")
    os.makedirs(home, exist_ok=True)
    module_dir = str(tmp_path / "state" / "codebuddy_code")
    node = os.path.join(module_dir, "node", "bin", "node")
    os.makedirs(os.path.dirname(node), exist_ok=True)
    open(node, "w").close()
    recorder = Recorder()
    hooks = CodebuddyCodeHooks(
        platform=Platform(os_name), log=lambda line: None, login=login or Login()
    )
    entry = AccountEntry(1000, 1000, home, "/bin/bash")
    hooks.bind(
        ServiceMachine(
            os_name=os_name,
            module_dir=module_dir,
            record_dir=module_dir,
            lookup_account=lambda account: entry,
            run=recorder,
        ),
        lambda account, **changes: None,
    )
    hooks.take_recipe(RECIPE)
    return hooks, entry, recorder


def config():
    return CodebuddyCodeConfig.from_dict(
        {
            "instances": [
                {
                    "account": "ann",
                    "secret": SECRET,
                    "local_name": "codebuddy-ann.m.localhost",
                    "cookie_name": COOKIE,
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


def test_npm_runs_under_the_module_s_unit_and_a_failure_is_its_code(
    tmp_path, monkeypatch
):
    hooks, entry, recorder = hooks_for(tmp_path)
    monkeypatch.setattr(
        hooks, "_attempts", lambda: [("https://registry.npmjs.org", {})]
    )
    recorder.failing = "systemd-run"
    parsed = config()

    with pytest.raises(ModuleApplyError) as raised:
        hooks.prepare(parsed, parsed.instances[0], entry)

    (command,) = [call for call in recorder.calls if call[0] == "systemd-run"]
    assert "--unit=neutrino_codebuddy_code_install_ann.service" in command
    assert f"@tencent-ai/codebuddy-code@{VERSION}" in command
    assert raised.value.code == "codebuddy_code_npm_install_failed"


def test_the_linux_service_serves_on_loopback_with_its_own_login(tmp_path):
    hooks, entry, _ = hooks_for(tmp_path)
    instance = config().instances[0]

    service = hooks.service(instance, entry, RECORD)

    assert service.command == (
        hooks.node,
        "${NEUTRINO_CODEBUDDY_BIN}",
        "--serve",
        "--host",
        "127.0.0.1",
        "--port",
        "${NEUTRINO_CODEBUDDY_PORT}",
    )
    environment = service.environment
    assert environment["NEUTRINO_CODEBUDDY_BIN"] == os.path.join(entry.home, SCRIPT)
    assert environment["NEUTRINO_CODEBUDDY_PORT"] == "15000"
    assert environment["CODEBUDDY_GATEWAY_AUTH"] == "password"
    assert environment["CODEBUDDY_GATEWAY_PASSWORD"] == page_password(SECRET)
    assert environment["CODEBUDDY_DISABLE_HOST_VALIDATION"] == "1"
    assert environment["CODEBUDDY_CODE_CORS_ORIGINS"] == "*"
    assert environment["DISABLE_AUTOUPDATER"] == "1"
    assert environment["HOME"] == entry.home
    assert environment["PATH"].split(":")[0] == os.path.dirname(hooks.node)
    assert (service.umask, service.listen_port) == ("077", 15000)
    assert service.is_environment_secret and service.is_output_discarded


def test_the_windows_service_names_the_script_and_puts_node_first(tmp_path):
    hooks, entry, _ = hooks_for(tmp_path, os_name="windows")
    instance = config().instances[0]

    service = hooks.service(instance, entry, RECORD)

    assert service.command[1:] == (
        hooks.entry_of(entry.home),
        "--serve",
        "--host",
        "127.0.0.1",
        "--port",
        "15000",
    )
    assert service.environment["PATH"].endswith(";%PATH%")


def test_a_verified_token_trades_for_the_page_s_cookie_under_the_entry_s_name(
    tmp_path,
):
    login = Login()
    hooks, _, _ = hooks_for(tmp_path, login=login)

    decision = hooks.admit(request(path="/chat", token="t"), RECORD)

    assert login.asked == [(15000, page_password(SECRET))]
    assert decision.status == 302
    assert ("Location", "/chat") in decision.headers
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
    assert hooks.page_cookie == "gateway_session"


def test_the_page_s_cookie_is_read_by_its_name_alone():
    headers = [
        ("Set-Cookie", "other=1"),
        ("set-cookie", "gateway_session=ABC; Max-Age=60"),
    ]

    assert page_cookie(headers) == "ABC; Max-Age=60"
    assert page_cookie([("Set-Cookie", "other=1")]) == ""


def test_the_launcher_starts_the_account_s_own_copy_with_the_updater_off(tmp_path):
    hooks, _, _ = hooks_for(tmp_path)

    notes = hooks.prepare_module()

    launcher = os.path.join(hooks.machine.module_dir, "bin", "codebuddy")
    with open(launcher, encoding="utf-8") as stream:
        lines = stream.read().splitlines()
    assert lines == [
        "#!/bin/sh",
        "DISABLE_AUTOUPDATER=1",
        "export DISABLE_AUTOUPDATER",
        f'exec "{hooks.node}" "$HOME/{SCRIPT}" "$@"',
    ]
    assert "wrote the launcher" in notes


def test_a_record_keeps_the_version_npm_installed(tmp_path):
    hooks, _, _ = hooks_for(tmp_path)
    parsed = config()

    record = hooks.record(
        parsed, parsed.instances[0], {"port": 3301, "version": "2.189.0"}
    )

    assert record == {
        "account": "ann",
        "port": 3301,
        "upstream_port": 0,
        "secret": SECRET,
        "local_name": "codebuddy-ann.m.localhost",
        "cookie_name": COOKIE,
        "version": "2.189.0",
    }


def test_the_path_record_stays_apart_from_the_instances_records(tmp_path):
    hooks, _, _ = hooks_for(tmp_path)
    module_dir = hooks.machine.module_dir
    store = InstanceRecordStore(directory=module_dir, fields=hooks.record_fields)
    with open(os.path.join(module_dir, "ann.json"), "w", encoding="utf-8") as stream:
        json.dump(RECORD, stream)
    with open(hooks.way_in.record_path, "w", encoding="utf-8") as stream:
        json.dump({"accounts": {"ann": {"account": "ann"}}}, stream)

    assert os.path.basename(hooks.way_in.record_path) == ".path_record.json"
    assert store.accounts() == ["ann"]
    assert [record["account"] for record in store.read_all()] == ["ann"]
