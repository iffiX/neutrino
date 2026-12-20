"""DeepSeek Harness's hooks: CloudCLI's install, ``dsh web``, the token, the gateway.

What these pin: npm installs DSH for each account by CloudCLI's own steps,
under DSH's directory, unit and codes and with no native module checked;
a prefix holds a whole install with npm's lockfile and DSH at the recipe's
version; each instance runs ``dsh web`` with the module's Node.js on the
port the agent took, through its environment on Linux, ``--trusted-host``
naming the local name and left out without one, the key in the root-only
environment while the switch is on, under ``umask 077``; DSH's cookie name
is its hash of the ``Host``; the launch token is read from DSH's output of
the current start; the forwarder trades a verified token for DSH's cookie
under the browser's ``Host`` and sets it under the entry's name with
``SameSite=Lax`` on a page that goes on to the path itself, answers 502
when DSH sets none of its name, 401 to DSH's own token query, to
``/connect``, to a token that does not verify and to a request with
neither, and passes a request holding the entry's cookie; the gateway's key
line and provider are written as the account once per change, and taken out
alone at a switch off and at a retire, the files and folders the agent made
with them, a failure ending ``dsh_gateway_failed`` with the record kept;
each model's keys of the person's reported at a take-out are kept in the
record alone and handed back at the next write. pnpm's launcher in ``bin``
runs the module's pnpm with its Node.js, the service's ``PATH`` names it
after Node's directory and on Windows the Visual C++ runtime's folder after
it, and an installed module owes the install of an archive not in its
directory alone.
"""

import json
import os
import socket
import subprocess

import pytest

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.cloudcli.hooks import render_install_script
from neutrino_agent.modules.dsh.config import DshConfig
from neutrino_agent.constants import AGENT_FORWARD_UPSTREAM_TIMEOUT_S
from neutrino_agent.modules.dsh import hooks as dsh_hooks
from neutrino_agent.modules.dsh.hooks import (
    DshHooks,
    version_key,
    exchanged_cookie,
    launch_exchange,
    launch_token,
    lax_cookie,
    sign_in_page,
    page_cookie_name,
)
from neutrino_agent.modules.shared.account_service import (
    AccountEntry,
    ServiceMachine,
)
from neutrino_agent.modules.shared.base import ModuleStep
from neutrino_agent.modules.shared.http_forward import RELAY, ForwardRequest
from neutrino_agent.modules.shared.subprocess_run import CommandResult
from neutrino_agent.platforms.base import AgentPlatform

SECRET = "instance-secret"  # scan: allow
KEY = "gateway-key-of-ann-0123456789abc"  # scan: allow
LAUNCH = "launch-token-0123456789abcdefghij"  # scan: allow
COOKIE = "neutrino_0123456789ab"
URL = "http://127.0.0.1:8317"
VERSION = "0.3.0-rc.4"
RECIPE = {
    "runner": "dsh",
    "method": "hub",
    "params": {
        "version": VERSION,
        "artifacts": [
            {"name": "node", "kind": "tar_gz", "directory": "node"},
            {
                "name": "dsh",
                "kind": "npm",
                "package": "@deepseek-ai/dsh",
                "digest": "sha512-x",
                "source_set": "npm",
            },
        ],
    },
}


class Platform(AgentPlatform):
    """A platform whose runs as an account are recorded and answered with what the test says."""

    def __init__(self, os_name="linux", answer=None):
        self.os_name = os_name
        self.runs: list = []
        self.answer = answer or (lambda order: {})

    def run_as_account(self, account, argv, *, stdin="", timeout_s=0, **unused):
        order = json.loads(stdin) if stdin else {}
        self.runs.append((account, list(argv), order))
        answered = self.answer(order)
        if isinstance(answered, subprocess.CompletedProcess):
            return answered
        return subprocess.CompletedProcess(argv, 0, json.dumps(answered), "")


class Files:
    """An account's files, touched as the test itself."""

    def read(self, path):
        try:
            with open(path, "rb") as stream:
                return stream.read()
        except FileNotFoundError:
            return None

    def write(self, path, data, mode=0o600):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as stream:
            stream.write(data)
        os.chmod(path, mode)

    def existing(self, paths):
        return [path for path in paths if os.path.exists(path)]

    def make_dir(self, path, umask=0o077):
        if os.path.isdir(path):
            return False
        os.makedirs(path, mode=0o700)
        return True

    def remove(self, path):
        if os.path.exists(path):
            os.unlink(path)

    def remove_empty_dirs(self, paths):
        for path in paths:
            if os.path.isdir(path) and not os.listdir(path):
                os.rmdir(path)


class Recorder:
    """Every command the hooks run on the machine, none of them run."""

    def __init__(self, answers=None):
        self.calls: list = []
        self.answers = answers or {}

    failing = ""

    def __call__(self, command, *, is_checked=True, input_text=None, timeout_s=0):
        self.calls.append(list(command))
        code = 1 if command[0] == self.failing else 0
        return CommandResult(list(command), code, self.answers.get(command[0], ""), "")


def hooks_for(tmp_path, os_name="linux", answer=None, **kwargs):
    home = str(tmp_path / "home" / "ann")
    os.makedirs(home, exist_ok=True)
    module_dir = str(tmp_path / "state" / "dsh")
    node = os.path.join(module_dir, "node", "bin", "node")
    os.makedirs(os.path.dirname(node), exist_ok=True)
    open(node, "w").close()
    recorder = Recorder()
    platform = Platform(os_name, answer)
    hooks = DshHooks(
        platform=platform,
        log=lambda line: None,
        files_for=lambda account, password: Files(),
        **kwargs,
    )
    entry = AccountEntry(1000, 1000, home, "/bin/bash")

    def lookup(account):
        if account != "ann":
            raise KeyError(account)
        return entry

    machine = ServiceMachine(
        os_name=os_name,
        module_dir=module_dir,
        record_dir=module_dir,
        lookup_account=lookup,
        run=recorder,
    )
    hooks.bind(machine, lambda account, **changes: None)
    hooks.take_recipe(RECIPE)
    return hooks, entry, recorder, platform


def config(
    gateway_key=KEY, models=("deepseek-flash",), local_name="dsh-ann.m.localhost"
):
    return DshConfig.from_dict(
        {
            "instances": [
                {
                    "account": "ann",
                    "secret": SECRET,
                    "gateway_key": gateway_key,
                    "local_name": local_name,
                    "cookie_name": COOKIE,
                }
            ],
            "gateway_url": URL,
            "models": list(models),
            "context_lengths": {
                "deepseek-flash": {"context_length": 1000000, "output_limit": 384000}
            },
        }
    )


def request(path="/", token="", taken=True, headers=(), query=None):
    return ForwardRequest(
        method="GET",
        path=path,
        query=query or ({"tkn": [token]} if token else {}),
        headers=tuple(headers),
        token=token,
        take_token=lambda: taken,
    )


RECORD = {
    "account": "ann",
    "port": 3080,
    "upstream_port": 15000,
    "secret": SECRET,
    "local_name": "dsh-ann.m.localhost",
    "cookie_name": COOKIE,
}


def test_the_cookie_name_is_dsh_s_hash_of_the_host():
    assert (
        page_cookie_name("127.0.0.1:24100")
        == "dsh-auth-rLp6nhCJggBUytNoj2V3rTaCM7U0Y57pir1fwOWPjcI"
    )
    assert page_cookie_name("127.0.0.1:24100") == page_cookie_name("127.0.0.1:24100 ")


def test_the_launch_token_is_the_last_line_s():
    text = (
        f"dsh web: http://127.0.0.1:15000/?token=old\n"
        f"something\n"
        f"dsh web: http://127.0.0.1:15000/?token={LAUNCH}\n"
        f"later\n"
    )

    assert launch_token(text) == LAUNCH
    assert launch_token("no address here\n") == ""


def test_the_exchanged_cookie_is_dsh_s_for_the_host_alone():
    host = "127.0.0.1:3080"
    name = page_cookie_name(host)
    headers = [
        ("Location", "./"),
        ("Set-Cookie", f"{name}=VALUE; Max-Age=2592000; Path=/; HttpOnly"),
    ]

    assert exchanged_cookie(headers, host) == "VALUE; Max-Age=2592000; Path=/; HttpOnly"
    assert exchanged_cookie(headers, "127.0.0.1:3081") == ""


def test_the_entry_s_cookie_is_lax_whatever_dsh_s_was():
    assert (
        lax_cookie("V; Max-Age=60; Path=/; HttpOnly; SameSite=Strict; Secure")
        == "V; Max-Age=60; Path=/; HttpOnly; Secure; SameSite=Lax"
    )
    assert lax_cookie("V; Path=/") == "V; Path=/; SameSite=Lax"
    assert lax_cookie("V; samesite=none") == "V; SameSite=Lax"


def test_the_sign_in_page_goes_on_to_the_path_from_itself():
    assert b'location.replace("/a/b")' in sign_in_page("/a/b")
    assert b"</script>x" not in sign_in_page("/</script>x")
    assert b"\\u003c/script>x" in sign_in_page("/</script>x")


def test_a_whole_install_holds_the_lockfile_and_the_version(tmp_path, monkeypatch):
    hooks, entry, _, _ = hooks_for(tmp_path)
    prefix = os.path.join(entry.home, ".local/share/neutrino/agent/dsh/npm")
    package = os.path.join(prefix, "node_modules", "@deepseek-ai", "dsh")
    os.makedirs(package)
    with open(os.path.join(package, "package.json"), "w") as stream:
        json.dump({"version": VERSION}, stream)
    instance = config().instances[0]
    monkeypatch.setattr(
        "neutrino_agent.modules.dsh.hooks.AccountFiles",
        lambda **kwargs: Files(),
    )

    assert not hooks._is_whole(prefix, instance)
    open(os.path.join(prefix, "package-lock.json"), "w").close()
    assert hooks._is_whole(prefix, instance)


def test_npm_runs_as_cloudcli_s_does_under_dsh_s_names(tmp_path, monkeypatch):
    hooks, entry, recorder, _ = hooks_for(tmp_path)
    monkeypatch.setattr(
        hooks, "_attempts", lambda: [("https://registry.npmjs.org", {})]
    )
    parsed = config(gateway_key="")

    notes = hooks.prepare(parsed, parsed.instances[0], entry)

    started = [call for call in recorder.calls if call[0] == "systemd-run"]
    assert len(started) == 1
    command = started[0]
    assert "--unit=neutrino_dsh_install_ann.service" in command
    assert f"@deepseek-ai/dsh@{VERSION}" in command
    assert os.path.join(entry.home, ".local/share/neutrino/agent/dsh/npm") in command
    assert "RES_OPTIONS=single-request-reopen" in command
    assert not any("-e" in call for call in recorder.calls if call[0] == "runuser")
    assert notes == ["installed DeepSeek Harness for ann"]


def test_a_failed_npm_is_dsh_s_code(tmp_path, monkeypatch):
    hooks, entry, recorder, _ = hooks_for(tmp_path)
    monkeypatch.setattr(
        hooks, "_attempts", lambda: [("https://registry.npmjs.org", {})]
    )

    recorder.answers["systemd-run"] = "npm error code E404"
    recorder.failing = "systemd-run"
    parsed = config(gateway_key="")

    with pytest.raises(ModuleApplyError) as raised:
        hooks.prepare(parsed, parsed.instances[0], entry)

    assert raised.value.code == "dsh_npm_install_failed"
    assert raised.value.params["account"] == "ann"


def test_the_windows_install_script_checks_no_native_module():
    script = render_install_script(
        directory="C:\\Users\\ann\\AppData\\Local\\Neutrino\\agent\\dsh",
        node="C:\\node\\node.exe",
        npm="C:\\node\\npm-cli.js",
        package="@deepseek-ai/dsh",
        version=VERSION,
        attempts=[("https://registry.npmjs.org", {})],
        native_check="",
    )

    assert "exit /b 0" in script
    assert "require('module')" not in script


def test_the_linux_service_reads_its_launcher_port_and_host_from_its_environment(
    tmp_path,
):
    hooks, entry, _, _ = hooks_for(tmp_path)
    instance = config().instances[0]

    service = hooks.service(instance, entry, RECORD)

    assert service.command == (
        hooks.node,
        "${NEUTRINO_DSH_BIN}",
        "web",
        "--host",
        "127.0.0.1",
        "--port",
        "${NEUTRINO_DSH_PORT}",
        "--no-open",
        "$NEUTRINO_DSH_TRUSTED",
    )
    assert service.environment["NEUTRINO_DSH_BIN"] == os.path.join(
        entry.home,
        ".local/share/neutrino/agent/dsh/npm/node_modules/@deepseek-ai/dsh/lib/bin.js",
    )
    assert service.environment["NEUTRINO_DSH_PORT"] == "15000"
    assert service.environment["NEUTRINO_DSH_TRUSTED"] == (
        "--trusted-host dsh-ann.m.localhost"
    )
    assert service.environment["NEUTRINO_GATEWAY_KEY"] == KEY
    assert service.environment["PATH"].startswith(os.path.dirname(hooks.node) + ":")
    assert service.environment["XDG_DOCUMENTS_DIR"] == os.path.join(
        entry.home, "Documents"
    )
    assert "DSH_HOME" not in service.environment
    assert service.umask == "077"
    assert service.is_environment_secret
    assert service.working_directory == "~"


def test_no_local_name_and_no_key_leave_both_out(tmp_path):
    hooks, entry, _, _ = hooks_for(tmp_path)
    instance = config(gateway_key="", local_name="").instances[0]

    service = hooks.service(instance, entry, RECORD)

    assert service.environment["NEUTRINO_DSH_TRUSTED"] == ""
    assert "NEUTRINO_GATEWAY_KEY" not in service.environment


@pytest.mark.parametrize("os_name", ["darwin", "windows"])
def test_macos_and_windows_name_the_launcher_and_the_port_on_the_command_line(
    tmp_path, os_name
):
    hooks, entry, _, _ = hooks_for(tmp_path, os_name=os_name)
    instance = config().instances[0]

    command = hooks.service(instance, entry, RECORD).command

    assert command[2:] == (
        "web",
        "--host",
        "127.0.0.1",
        "--port",
        "15000",
        "--no-open",
        "--trusted-host",
        "dsh-ann.m.localhost",
    )
    assert command[1].endswith("bin.js")


def exchanging(host_seen: list, cookie_host=None):
    def exchange(port, host, token):
        host_seen.append((port, host, token))
        name = page_cookie_name(cookie_host or host)
        return 303, [("Set-Cookie", f"{name}=VALUE; Path=/; HttpOnly; SameSite=Strict")]

    return exchange


def test_a_token_trades_for_dsh_s_cookie_under_the_entry_s_name(tmp_path):
    seen: list = []
    hooks, _, _, _ = hooks_for(
        tmp_path,
        exchange=exchanging(seen),
        read_launch=lambda account: f"dsh web: http://127.0.0.1:15000/?token={LAUNCH}\n",
    )

    decision = hooks.admit(
        request(path="/", token="t", headers=[("Host", "127.0.0.1:3080")]), RECORD
    )

    assert decision.status == 200
    assert decision.content_type == "text/html; charset=utf-8"
    assert b'location.replace("/")' in decision.body
    assert (
        "Set-Cookie",
        f"{COOKIE}=VALUE; Path=/; HttpOnly; SameSite=Lax",
    ) in decision.headers
    assert seen == [(15000, "127.0.0.1:3080", LAUNCH)]


def test_an_exchange_with_no_cookie_of_dsh_s_name_answers_502(tmp_path):
    hooks, _, _, _ = hooks_for(
        tmp_path,
        exchange=exchanging([], cookie_host="other:1"),
        read_launch=lambda account: f"dsh web: http://x/?token={LAUNCH}\n",
    )

    decision = hooks.admit(
        request(token="t", headers=[("Host", "127.0.0.1:3080")]), RECORD
    )

    assert decision.status == 502


def test_no_launch_token_answers_502(tmp_path):
    hooks, _, _, _ = hooks_for(
        tmp_path, exchange=exchanging([]), read_launch=lambda account: ""
    )

    assert hooks.admit(request(token="t"), RECORD).status == 502


@pytest.mark.parametrize(
    "made",
    [
        request(path="/", query={"token": ["x"]}),
        request(path="/connect"),
        request(path="/CONNECT/"),
        request(token="t", taken=False),
        request(path="/"),
    ],
)
def test_dsh_s_own_logins_a_spent_token_and_neither_are_refused(tmp_path, made):
    hooks, _, _, _ = hooks_for(tmp_path, exchange=exchanging([]))

    assert hooks.admit(made, RECORD).status == 401


def test_the_entry_s_cookie_passes(tmp_path):
    hooks, _, _, _ = hooks_for(tmp_path)

    decision = hooks.admit(request(headers=[("Cookie", f"{COOKIE}=VALUE")]), RECORD)

    assert decision is RELAY
    assert hooks.page_cookie_prefix == "dsh-auth-"
    assert hooks.page_cookie_for("127.0.0.1:3080") == page_cookie_name("127.0.0.1:3080")


def written_answer(order):
    return {
        path: {"is_present": False, "has_entry": False, "is_changed": True}
        for path in order.get("files", [])
    }


def test_the_gateway_is_written_once_per_change_as_the_account(tmp_path):
    hooks, entry, _, platform = hooks_for(tmp_path, answer=written_answer)
    parsed = config()
    env = os.path.join(entry.home, ".dsh", ".env")
    os.makedirs(os.path.dirname(env))
    with open(env, "w") as stream:
        stream.write("DEEPSEEK_API_KEY=mine\n")

    notes = hooks._settle_gateway(parsed, parsed.instances[0], entry)

    assert notes == ["wrote the gateway into ann's DSH settings"]
    with open(env) as stream:
        assert stream.read() == f"DEEPSEEK_API_KEY=mine\nNEUTRINO_GATEWAY_KEY={KEY}\n"
    assert oct(os.stat(env).st_mode & 0o777) == "0o600"
    account, argv, order = platform.runs[0]
    assert account == "ann"
    assert argv == [hooks.node, os.path.join(hooks.machine.module_dir, "patch.mjs")]
    assert [os.path.basename(os.path.dirname(path)) for path in order["files"]] == [
        "web",
        "headless",
        "acp",
        "desktop",
    ]
    assert order["provider"]["baseURL"] == URL + "/v1"
    assert order["provider"]["models"] == [
        {"id": "deepseek-flash", "contextWindow": 1000000, "maxTokens": 384000}
    ]
    assert order["require_from"].endswith(
        "dsh/npm/node_modules/@deepseek-ai/dsh/package.json"
    )
    held = hooks._records_store().read("ann")
    assert held["is_env_made"] is False
    assert sorted(held["made_files"]) == sorted(order["files"])
    assert all(held["entries_made"].values())

    assert hooks._settle_gateway(parsed, parsed.instances[0], entry) == []
    assert len(platform.runs) == 1


def whole_install(entry, version=VERSION):
    prefix = os.path.join(entry.home, ".local/share/neutrino/agent/dsh/npm")
    package = os.path.join(prefix, "node_modules", "@deepseek-ai", "dsh")
    os.makedirs(package, exist_ok=True)
    with open(os.path.join(package, "package.json"), "w") as stream:
        json.dump({"version": version}, stream)
    open(os.path.join(prefix, "package-lock.json"), "w").close()


def test_the_configure_writes_and_takes_out_the_gateway_where_dsh_is_installed(
    tmp_path, monkeypatch
):
    hooks, entry, _, platform = hooks_for(tmp_path, answer=written_answer)
    monkeypatch.setattr(
        "neutrino_agent.modules.dsh.hooks.AccountFiles", lambda **kwargs: Files()
    )
    whole_install(entry)
    env = os.path.join(entry.home, ".dsh", ".env")
    parsed = config()

    notes = hooks.configure_account(parsed, parsed.instances[0], entry)

    assert notes == ["wrote the gateway into ann's DSH settings"]
    with open(env) as stream:
        assert stream.read() == f"NEUTRINO_GATEWAY_KEY={KEY}\n"
    assert platform.runs[0][2]["provider"]["baseURL"] == URL + "/v1"
    off = config(gateway_key="")
    assert hooks.configure_account(off, off.instances[0], entry) == [
        "took the gateway out of ann's DSH settings"
    ]
    assert not os.path.exists(env)


@pytest.mark.parametrize("version", ["", "0.2.2-rc.5"])
def test_the_configure_writes_nothing_where_dsh_is_not_installed_whole(
    tmp_path, monkeypatch, version
):
    hooks, entry, _, platform = hooks_for(tmp_path, answer=written_answer)
    monkeypatch.setattr(
        "neutrino_agent.modules.dsh.hooks.AccountFiles", lambda **kwargs: Files()
    )
    if version:
        whole_install(entry, version)
    parsed = config()

    assert hooks.configure_account(parsed, parsed.instances[0], entry) == []
    assert platform.runs == []
    assert not os.path.exists(os.path.join(entry.home, ".dsh"))


def test_no_models_write_the_key_line_and_no_provider(tmp_path):
    hooks, entry, _, platform = hooks_for(tmp_path, answer=written_answer)
    parsed = config(models=())

    hooks._settle_gateway(parsed, parsed.instances[0], entry)

    assert platform.runs[0][2]["provider"] is None


def test_a_switch_off_takes_out_the_gateway_alone(tmp_path):
    hooks, entry, _, platform = hooks_for(tmp_path, answer=written_answer)
    parsed = config()
    env = os.path.join(entry.home, ".dsh", ".env")
    os.makedirs(os.path.dirname(env))
    with open(env, "w") as stream:
        stream.write("DEEPSEEK_API_KEY=mine\n")
    hooks._settle_gateway(parsed, parsed.instances[0], entry)
    off = config(gateway_key="")

    notes = hooks._settle_gateway(off, off.instances[0], entry)

    assert notes == ["took the gateway out of ann's DSH settings"]
    with open(env) as stream:
        assert stream.read() == "DEEPSEEK_API_KEY=mine\n"
    order = platform.runs[-1][2]
    assert order["provider"] is None
    assert sorted(order["made_files"]) == sorted(order["files"])
    assert hooks._records_store().read("ann") == {}
    assert os.path.isdir(os.path.join(entry.home, ".dsh"))


def test_a_file_and_folders_the_agent_made_go_at_the_take_out(tmp_path):
    hooks, entry, _, _ = hooks_for(tmp_path, answer=written_answer)
    parsed = config()
    hooks._settle_gateway(parsed, parsed.instances[0], entry)

    hooks.retire(RECORD)

    assert not os.path.exists(os.path.join(entry.home, ".dsh"))
    assert hooks._records_store().read("ann") == {}


def test_a_failed_take_out_keeps_the_record(tmp_path):
    answers = {"fail": False}

    def answer(order):
        if answers["fail"]:
            return subprocess.CompletedProcess([], 1, "", "Error: not a list")
        return written_answer(order)

    hooks, entry, _, _ = hooks_for(tmp_path, answer=answer)
    parsed = config()
    hooks._settle_gateway(parsed, parsed.instances[0], entry)
    answers["fail"] = True

    with pytest.raises(ModuleApplyError) as raised:
        hooks.retire(RECORD)

    assert raised.value.code == "dsh_gateway_failed"
    assert raised.value.params["account"] == "ann"
    assert "not a list" in raised.value.params["detail"]
    assert hooks._records_store().read("ann")["written"]


def test_a_retire_of_an_account_the_machine_lacks_forgets_its_record(tmp_path):
    hooks, entry, _, platform = hooks_for(tmp_path, answer=written_answer)
    parsed = config()
    hooks._settle_gateway(parsed, parsed.instances[0], entry)
    runs = len(platform.runs)
    store = hooks._records_store()
    store.write({**store.read("ann"), "account": "bob"})

    hooks.retire({**RECORD, "account": "bob"})

    assert store.read("bob") == {}
    assert len(platform.runs) == runs


def test_the_patch_script_lands_beside_node(tmp_path):
    hooks, _, _, _ = hooks_for(tmp_path)

    hooks.prepare_module()

    path = os.path.join(hooks.machine.module_dir, "patch.mjs")
    with open(path) as stream:
        assert "llm-pi-ai" in stream.read()


def test_a_made_folder_the_person_used_stays_and_the_others_go(tmp_path):
    hooks, entry, _, _ = hooks_for(tmp_path, answer=written_answer)
    parsed = config()
    hooks._settle_gateway(parsed, parsed.instances[0], entry)
    used = os.path.join(entry.home, ".dsh", "profiles", "headless")
    os.makedirs(used, exist_ok=True)
    open(os.path.join(used, "cordis.yml"), "w").close()

    hooks.retire(RECORD)

    assert os.path.isfile(os.path.join(used, "cordis.yml"))
    assert not os.path.exists(os.path.join(entry.home, ".dsh", "profiles", "acp"))
    assert not os.path.exists(os.path.join(entry.home, ".dsh", "profiles", "desktop"))


def test_the_version_is_the_oldest_record_s_a_release_candidate_among_them(tmp_path):
    hooks, _, _, _ = hooks_for(tmp_path)

    details = hooks.module_details(
        [{"version": "0.2.2-rc.5"}, {"version": "0.2.2-rc.4"}, {"version": ""}]
    )

    assert details == {"version": "0.2.2-rc.4"}
    assert version_key("0.2.1") < version_key("0.2.2-rc.4") < version_key("0.2.2-rc.5")
    assert version_key("0.2.2-rc.5") < version_key("0.2.2")
    assert hooks.module_details([]) == {"version": ""}


def test_pnpm_s_launcher_runs_the_module_s_pnpm_with_its_node(tmp_path):
    hooks, _, _, _ = hooks_for(tmp_path)

    hooks.prepare_module()

    module_dir = hooks.machine.module_dir
    launcher = os.path.join(module_dir, "bin", "pnpm")
    script = os.path.join(module_dir, "pnpm", "bin", "pnpm.mjs")
    with open(launcher) as stream:
        assert stream.read() == f'#!/bin/sh\nexec "{hooks.node}" "{script}" "$@"\n'
    assert oct(os.stat(launcher).st_mode & 0o777) == "0o755"


def test_the_service_s_path_names_pnpm_s_launcher_and_on_windows_the_runtime(
    tmp_path,
):
    hooks, entry, _, _ = hooks_for(tmp_path / "linux")
    instance = config().instances[0]

    linux = hooks.service(instance, entry, RECORD).environment["PATH"].split(":")

    module_dir = hooks.machine.module_dir
    assert linux[:3] == [
        os.path.dirname(hooks.node),
        os.path.join(module_dir, "bin"),
        os.path.join(entry.home, ".local/bin"),
    ]
    hooks, entry, _, _ = hooks_for(tmp_path / "windows", os_name="windows")

    windows = hooks.service(instance, entry, RECORD).environment["PATH"].split(";")

    module_dir = hooks.machine.module_dir
    assert windows[1:] == [
        module_dir + "\\bin",
        module_dir + "\\vc_runtime",
        "%PATH%",
    ]


def test_an_installed_module_owes_the_archives_not_in_its_directory_alone(tmp_path):
    hooks, _, _, _ = hooks_for(tmp_path)
    recipe = {
        **RECIPE,
        "params": {
            **RECIPE["params"],
            "artifacts": RECIPE["params"]["artifacts"]
            + [
                {"name": "pnpm", "kind": "tar_gz", "directory": "pnpm"},
                {"name": "vc_runtime", "kind": "zip", "directory": "vc_runtime"},
            ],
        },
    }
    steps = [
        ModuleStep(name="artifact", run=None, params={"name": name})
        for name in ("node", "pnpm", "vc_runtime")
    ] + [ModuleStep(name="verify", run=None)]

    def planned():
        return [
            (step.name, step.params.get("name"))
            for step in hooks.install_steps(recipe, steps)
        ]

    assert hooks.is_install_owed(recipe)
    assert planned() == [
        ("artifact", "pnpm"),
        ("artifact", "vc_runtime"),
        ("verify", None),
    ]
    os.makedirs(os.path.join(hooks.machine.module_dir, "pnpm"))
    os.makedirs(os.path.join(hooks.machine.module_dir, "vc_runtime"))
    assert not hooks.is_install_owed(recipe)
    os.unlink(hooks.node)
    assert not hooks.is_install_owed(recipe)
    assert hooks.install_steps(recipe, steps) == steps


def test_the_person_s_model_keys_wait_in_the_record_from_a_take_out_to_the_next_write(
    tmp_path,
):
    fields = {"deepseek-flash": {"input": ["text", "image"], "name": "Flash"}}

    def answer(order):
        if order["provider"] is None:
            return {
                path: {"is_present": True, "has_entry": True, "is_changed": True}
                | ({"model_fields": fields} if "/web/" in path else {})
                for path in order["files"]
            }
        return written_answer(order)

    hooks, entry, _, platform = hooks_for(tmp_path, answer=answer)
    parsed = config()
    hooks._settle_gateway(parsed, parsed.instances[0], entry)
    assert platform.runs[0][2]["model_keys"] == ["id", "contextWindow", "maxTokens"]
    assert platform.runs[0][2]["kept"] == {}
    off = config(gateway_key="")

    hooks._settle_gateway(off, off.instances[0], entry)

    web = [path for path in platform.runs[-1][2]["files"] if "/web/" in path][0]
    held = hooks._records_store().read("ann")
    assert held["model_fields"] == {web: fields}
    assert not held["written"]
    assert hooks._settle_gateway(off, off.instances[0], entry) == []
    runs = len(platform.runs)
    hooks.retire(RECORD)
    assert len(platform.runs) == runs

    hooks._settle_gateway(parsed, parsed.instances[0], entry)

    assert platform.runs[-1][2]["kept"] == {web: fields}
    held = hooks._records_store().read("ann")
    assert held["written"]
    assert held["model_fields"] == {}


class SlowUpstream:
    """An ``HTTPConnection`` to a DSH that answers after ``delay_s``, refusing a shorter timeout."""

    delay_s = 15.0

    def __init__(self, host, port, timeout):
        self.timeout = timeout

    def request(self, method, path, headers):
        self.path = path

    def getresponse(self):
        if self.timeout < self.delay_s:
            raise socket.timeout("timed out")
        return self

    def read(self):
        return b""

    status = 303

    def getheaders(self):
        return [("Set-Cookie", "dsh-auth-x=1")]

    def close(self):
        pass


def test_an_exchange_dsh_answers_after_15_seconds_succeeds(monkeypatch):
    monkeypatch.setattr(dsh_hooks.http.client, "HTTPConnection", SlowUpstream)

    status, headers = launch_exchange(15000, "127.0.0.1:3080", LAUNCH)

    assert status == 303
    assert headers == [("Set-Cookie", "dsh-auth-x=1")]
    assert AGENT_FORWARD_UPSTREAM_TIMEOUT_S < SlowUpstream.delay_s
