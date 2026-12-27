"""The shared router of the account-layer modules.

What these pin: one router per account-layer row and none for any other
module, each serving the module's read, apply and set at the module's own
path; the view lists every available account with whether the module
enables it and what the machine reports of its instance, with each
module's own field, a file share's row running only while the module is
active; a set replaces the enabled accounts, generates each
newly enabled account's secrets once and keeps them across a disable,
checks the section on the agent as the state will carry it, wants the
module running and pushes; a set on a stopped module keeps it stopped and
pushes; an account that is not available or named twice is refused; VS Code's set waits for its terms; the terms route
answers the same view; an apply on a failed module of any of the account layer's
puts a retry mark and pushes; the rows of a command line program whose
settings the AI tools switch writes carry each account's last AI tools
result, no module serves ``copy`` or ``prefer``, and CodeBuddy Code and Kimi
Code are among an account's programs; the
view names the machine's default account, a set puts it first, and a list
that leaves it out is refused ``account_is_default``; SiYuan's and
DeepSeek Harness's key is held by an enabled account whose AI switch is on
alone.
"""

import json

import pytest

from neutrino_hub.modules.devices.accounts import DeviceAccount, DeviceAccountStore
from neutrino_hub.modules.devices.desired_state import DesiredStateStore
from neutrino_hub.modules.devices.retry_marks import DeviceRetryMarks
from neutrino_hub.web.routers.agent import module_instances, module_vscode_terms
from tests.conftest import unlock_vault
from tests.web.module_api_box import DEVICE, OFFLINE, module_box

ACCEPTED_AT = "2026-10-05T08:00:00+00:00"
ACCOUNT_LAYER = [
    "terminal",
    "ssh_server",
    "samba",
    "vscode",
    "vs_codium",
    "code_server",
    "cloudcli",
    "codeg",
    "dsh",
    "codebuddy_code",
    "kimi_code",
    "claude_code",
    "codex",
    "opencode",
    "grok_build",
    "minimax_code",
    "qoder_cli",
    "copilot_cli",
    "gemini_cli",
    "pi",
    "agy",
    "openidea",
    "siyuan",
]


@pytest.fixture
def api(monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)
    client, runtime = module_box(
        monkeypatch,
        tmp_path,
        [*module_instances.ROUTERS.values(), module_vscode_terms.router],
    )
    store = DesiredStateStore()
    accounts = DeviceAccountStore(store)
    accounts.add(DEVICE, DeviceAccount(account="alice", shell_path="/bin/zsh"))
    accounts.add(DEVICE, DeviceAccount(account="bob", share_path="/srv/bob"))
    store.write(DEVICE, "vscode", {"terms_accepted_at": ACCEPTED_AT})
    runtime.device_platform[DEVICE] = {
        "os": "linux",
        "family": "debian",
        "arch": "amd64",
    }
    with client:
        yield client, runtime


def stored(tmp_path, module: str) -> dict:
    path = tmp_path / "devices" / DEVICE / f"{module}.json"
    return json.loads(path.read_text())


def test_the_table_gives_every_account_layer_module_a_router_and_no_other():
    assert list(module_instances.ROUTERS) == ACCOUNT_LAYER
    assert "gitea" not in module_instances.ROUTERS
    assert "remote_desktop" not in module_instances.ROUTERS


@pytest.mark.parametrize("module", ACCOUNT_LAYER)
def test_each_router_serves_the_read_the_apply_and_the_set_at_its_own_path(module):
    paths = sorted(
        (sorted(route.methods - {"HEAD", "OPTIONS"})[0], route.path)
        for route in module_instances.ROUTERS[module].routes
    )

    assert paths == sorted(
        [
            ("GET", f"/api/agent/module/{module}"),
            ("POST", f"/api/agent/module/{module}/apply"),
            ("POST", f"/api/agent/module/{module}/set"),
        ]
    )


@pytest.mark.parametrize("state", ["failed", "install_failed"])
@pytest.mark.parametrize("module", ACCOUNT_LAYER)
def test_an_apply_on_a_failed_module_puts_a_retry_mark_and_pushes(api, module, state):
    client, runtime = api
    runtime.report(DEVICE, module, state=state)
    pushes = len(runtime.agent_sessions.pushes)

    answer = client.post(
        f"/api/agent/module/{module}/apply", json={"device_id": DEVICE}
    )

    assert answer.status_code == 200
    assert module in DeviceRetryMarks().marks(DEVICE)
    assert len(runtime.agent_sessions.pushes) == pushes + 1


def test_the_view_lists_every_available_account_with_the_modules_own_field(api):
    client, runtime = api
    runtime.report(
        DEVICE,
        "ssh_server",
        state="running",
        instances=[
            {
                "account": "alice",
                "port": 22001,
                "is_running": True,
                "host_key_fingerprint": "SHA256:abc",
            }
        ],
    )
    client.post(
        "/api/agent/module/ssh_server/set",
        json={"device_id": DEVICE, "accounts": ["alice"]},
    )

    view = client.get("/api/agent/module/ssh_server", params={"device_id": DEVICE})

    assert view.status_code == 200
    body = view.json()
    assert "host_key_fingerprint" not in body
    alice = next(row for row in body["accounts"] if row["account"] == "alice")
    assert alice["host_key_fingerprint"] == "SHA256:abc"
    assert [
        (
            row["account"],
            row["is_enabled"],
            row["port"],
            row["is_running"],
            row["shell_path"],
        )
        for row in body["accounts"]
    ] == [("alice", True, 22001, True, "/bin/zsh"), ("bob", False, 0, False, "")]


def test_the_file_shares_rows_carry_the_share_path_and_the_smb_user(api):
    client, runtime = api
    runtime.device_platform[DEVICE] = {"os": "windows", "family": "", "arch": "amd64"}

    body = client.get("/api/agent/module/samba", params={"device_id": DEVICE}).json()

    assert [
        (row["account"], row["share_path"], row["user"]) for row in body["accounts"]
    ] == [
        ("alice", "", "neutrino_alice"),
        ("bob", "/srv/bob", "neutrino_bob"),
    ]


@pytest.mark.parametrize(
    "module, sealed",
    [
        ("samba", {"password_sealed"}),
        ("ssh_server", {"private_key_sealed"}),
        ("vscode", {"token_sealed"}),
        ("vs_codium", {"secret_sealed"}),
        ("cloudcli", {"web_password_sealed", "token_secret_sealed"}),
        ("codeg", {"secret_sealed"}),
        ("terminal", set()),
        ("claude_code", set()),
        ("codex", set()),
        ("opencode", set()),
    ],
)
def test_a_set_enables_the_accounts_and_seals_each_ones_fields_once(
    api, tmp_path, module, sealed
):
    client, runtime = api

    first = client.post(
        f"/api/agent/module/{module}/set",
        json={"device_id": DEVICE, "accounts": ["bob", "alice"]},
    )
    held = stored(tmp_path, module)
    client.post(
        f"/api/agent/module/{module}/set", json={"device_id": DEVICE, "accounts": []}
    )
    again = client.post(
        f"/api/agent/module/{module}/set",
        json={"device_id": DEVICE, "accounts": ["bob"]},
    )

    assert first.status_code == 200, first.text
    assert [row["account"] for row in held["accounts"]] == ["bob", "alice"]
    assert set(held["accounts"][0]) == {"account", *sealed}
    assert again.status_code == 200
    kept = stored(tmp_path, module)["accounts"][0]
    assert kept == held["accounts"][0]
    assert [row["is_enabled"] for row in again.json()["accounts"]] == [False, True]
    assert [(key, mod) for key, mod, _ in runtime.agent_sessions.validations] == [
        (DEVICE, module)
    ] * 3
    assert runtime.desired_states.want_of(DEVICE, module) == ""
    assert [push[0] for push in runtime.agent_sessions.pushes] == [DEVICE] * 3


def test_an_obsolete_module_keeps_its_accounts_and_takes_no_new_one(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    shipped = module_instances.load_module_manifests()
    monkeypatch.setattr(
        module_instances,
        "load_module_manifests",
        lambda: {**shipped, "codeg": {**shipped["codeg"], "is_obsolete": True}},
    )
    runtime.desired_states.set_enabled_accounts(DEVICE, "codeg", ["alice", "bob"])

    kept = client.post(
        "/api/agent/module/codeg/set",
        json={"device_id": DEVICE, "accounts": ["alice"]},
    )
    added = client.post(
        "/api/agent/module/codeg/set",
        json={"device_id": DEVICE, "accounts": ["alice", "bob"]},
    )

    assert kept.status_code == 200, kept.text
    assert added.status_code == 409
    assert added.json()["detail"] == {
        "code": "module_obsolete",
        "params": {"module": "codeg"},
    }
    assert [row["account"] for row in stored(tmp_path, "codeg")["accounts"]] == [
        "alice"
    ]


@pytest.mark.parametrize(
    "module", ["samba", "vscode", "vs_codium", "cloudcli", "codeg", "dsh", "siyuan"]
)
def test_a_set_on_a_stopped_module_keeps_it_stopped(api, tmp_path, monkeypatch, module):
    from neutrino_hub.modules.clients import ai_keys

    monkeypatch.setattr(ai_keys, "_apply", lambda **kwargs: None)
    client, runtime = api
    runtime.desired_states.set_want(DEVICE, module, "stopped")

    answer = client.post(
        f"/api/agent/module/{module}/set",
        json={"device_id": DEVICE, "accounts": ["bob"]},
    )

    assert answer.status_code == 200, answer.text
    assert [row["account"] for row in stored(tmp_path, module)["accounts"]] == ["bob"]
    assert runtime.desired_states.want_of(DEVICE, module) == "stopped"
    assert [push[0] for push in runtime.agent_sessions.pushes] == [DEVICE]


@pytest.mark.parametrize("want", ["", "installed"])
@pytest.mark.parametrize(
    "module", ["samba", "vscode", "vs_codium", "cloudcli", "codeg", "dsh", "siyuan"]
)
def test_a_set_on_a_module_never_started_writes_no_want(
    api, tmp_path, monkeypatch, module, want
):
    from neutrino_hub.modules.clients import ai_keys

    monkeypatch.setattr(ai_keys, "_apply", lambda **kwargs: None)
    client, runtime = api
    runtime.report(DEVICE, module, "installed")
    if want:
        runtime.desired_states.set_want(DEVICE, module, want)

    answer = client.post(
        f"/api/agent/module/{module}/set",
        json={"device_id": DEVICE, "accounts": ["bob"]},
    )

    assert answer.status_code == 200, answer.text
    assert [row["account"] for row in stored(tmp_path, module)["accounts"]] == ["bob"]
    assert runtime.desired_states.want_of(DEVICE, module) == want
    assert [push[0] for push in runtime.agent_sessions.pushes] == [DEVICE]


@pytest.mark.parametrize(
    "module", ["samba", "vscode", "vs_codium", "cloudcli", "codeg", "dsh", "siyuan"]
)
def test_a_set_on_a_running_module_with_no_want_writes_running(
    api, monkeypatch, module
):
    from neutrino_hub.modules.clients import ai_keys

    monkeypatch.setattr(ai_keys, "_apply", lambda **kwargs: None)
    client, runtime = api
    runtime.report(DEVICE, module, "running")

    answer = client.post(
        f"/api/agent/module/{module}/set",
        json={"device_id": DEVICE, "accounts": ["bob"]},
    )

    assert answer.status_code == 200, answer.text
    assert runtime.desired_states.want_of(DEVICE, module) == "running"
    assert [push[0] for push in runtime.agent_sessions.pushes] == [DEVICE]


@pytest.mark.parametrize("module", ["terminal", "ssh_server"])
def test_a_carried_module_reading_running_takes_no_want(api, module):
    client, runtime = api
    runtime.report(DEVICE, module, "running")

    client.post(
        f"/api/agent/module/{module}/set",
        json={"device_id": DEVICE, "accounts": ["bob"]},
    )
    client.post(f"/api/agent/module/{module}/apply", json={"device_id": DEVICE})

    assert runtime.desired_states.want_of(DEVICE, module) == ""


def test_a_set_on_a_running_module_keeps_it_running(api):
    client, runtime = api
    runtime.report(DEVICE, "samba", "running")
    runtime.desired_states.set_want(DEVICE, "samba", "running")

    client.post(
        "/api/agent/module/samba/set",
        json={"device_id": DEVICE, "accounts": ["bob"]},
    )

    assert runtime.desired_states.want_of(DEVICE, "samba") == "running"


def test_a_siyuan_account_gets_a_gateway_key_while_it_is_enabled(
    api, tmp_path, monkeypatch
):
    from neutrino_hub.modules.clients import ai_keys

    applied: list = []
    monkeypatch.setattr(ai_keys, "_apply", lambda **kwargs: applied.append(kwargs))
    client, runtime = api
    accounts = DeviceAccountStore(runtime.desired_states)
    for held in accounts.accounts(DEVICE):
        held.tool_configs = {"siyuan": {"is_enabled": True}}
        accounts.replace(DEVICE, held)

    first = client.post(
        "/api/agent/module/siyuan/set",
        json={"device_id": DEVICE, "accounts": ["bob", "alice"]},
    )
    held = stored(tmp_path, "siyuan")["accounts"]
    client.post(
        "/api/agent/module/siyuan/set", json={"device_id": DEVICE, "accounts": []}
    )
    disabled = stored(tmp_path, "siyuan")["disabled"]
    client.post(
        "/api/agent/module/siyuan/set", json={"device_id": DEVICE, "accounts": ["bob"]}
    )
    again = stored(tmp_path, "siyuan")["accounts"][0]

    assert first.status_code == 200, first.text
    assert set(held[0]) == {
        "account",
        "secret_sealed",
        "access_code_sealed",
        "gateway_key_sealed",
    }
    assert held[0]["gateway_key_sealed"]["name"].endswith("/siyuan/bob")
    assert all("gateway_key_sealed" not in record for record in disabled)
    assert again["secret_sealed"] == held[0]["secret_sealed"]
    assert again["access_code_sealed"] == held[0]["access_code_sealed"]
    assert again["gateway_key_sealed"]["id"] != held[0]["gateway_key_sealed"]["id"]
    assert len(applied) == 3
    _, module, section = runtime.agent_sessions.validations[0]
    assert module == "siyuan"
    assert [instance["account"] for instance in section["instances"]] == [
        "bob",
        "alice",
    ]
    assert all(instance["gateway_key"] for instance in section["instances"])
    assert section["gateway_url"] == "http://127.0.0.1:8317"


def test_a_dsh_account_gets_a_gateway_key_while_it_is_enabled(
    api, tmp_path, monkeypatch
):
    from neutrino_hub.modules.clients import ai_keys

    monkeypatch.setattr(ai_keys, "_apply", lambda **kwargs: None)
    client, runtime = api
    accounts = DeviceAccountStore(runtime.desired_states)
    for held in accounts.accounts(DEVICE):
        held.tool_configs = {"dsh": {"is_enabled": True}}
        accounts.replace(DEVICE, held)

    first = client.post(
        "/api/agent/module/dsh/set",
        json={"device_id": DEVICE, "accounts": ["bob", "alice"]},
    )
    held = stored(tmp_path, "dsh")["accounts"]
    client.post("/api/agent/module/dsh/set", json={"device_id": DEVICE, "accounts": []})
    disabled = stored(tmp_path, "dsh")["disabled"]

    assert first.status_code == 200, first.text
    assert set(held[0]) == {"account", "secret_sealed", "gateway_key_sealed"}
    assert held[0]["gateway_key_sealed"]["name"].endswith("/dsh/bob")
    assert all("gateway_key_sealed" not in record for record in disabled)
    _, module, section = runtime.agent_sessions.validations[0]
    assert module == "dsh"
    assert set(section) == {"instances", "gateway_url", "models", "context_lengths"}
    assert all(instance["gateway_key"] for instance in section["instances"])
    assert section["gateway_url"] == "http://127.0.0.1:8317"


def test_the_agent_checks_the_section_the_state_will_carry(api):
    client, runtime = api

    client.post(
        "/api/agent/module/terminal/set",
        json={"device_id": DEVICE, "accounts": ["alice"]},
    )

    assert runtime.agent_sessions.validations == [
        (
            DEVICE,
            "terminal",
            {
                "accounts": [
                    {"account": "alice", "shell_path": "/bin/zsh", "programs": []}
                ]
            },
        )
    ]


def test_the_terminal_and_the_ssh_server_carry_each_account_s_programs(api):
    """protocol.md: ``programs``, the command line programs whose ``want``
    is not ``absent`` and which enable the account, in the table's order."""
    client, runtime = api
    for module in ("codex", "claude_code", "terminal", "ssh_server"):
        client.post(
            f"/api/agent/module/{module}/set",
            json={"device_id": DEVICE, "accounts": ["alice"]},
        )
    store = runtime.desired_states
    store.set_want(DEVICE, "codex", "running")
    store.set_want(DEVICE, "claude_code", "absent")

    def section(name):
        return store.agent_config(
            DEVICE, name, store.read(DEVICE, name), {"os": "linux"}
        )

    assert section("terminal")["accounts"][0]["programs"] == ["codex"]
    assert section("ssh_server")["instances"][0]["programs"] == ["codex"]
    store.set_want(DEVICE, "claude_code", "running")
    assert section("terminal")["accounts"][0]["programs"] == ["claude_code", "codex"]
    assert store.programs_of(DEVICE) == {"alice": ["claude_code", "codex"]}
    for module in ("codebuddy_code", "grok_build"):
        client.post(
            f"/api/agent/module/{module}/set",
            json={"device_id": DEVICE, "accounts": ["alice"]},
        )
        store.set_want(DEVICE, module, "running")
    assert store.programs_of(DEVICE) == {
        "alice": ["codebuddy_code", "claude_code", "codex", "grok_build"]
    }


def test_kimi_code_s_launcher_is_among_an_account_s_programs_first(api):
    """protocol.md: ``programs`` names Kimi Code, whose program is on the
    account's ``PATH`` beside its page, before the command line programs."""
    client, runtime = api
    for module in ("pi", "kimi_code", "terminal"):
        client.post(
            f"/api/agent/module/{module}/set",
            json={"device_id": DEVICE, "accounts": ["alice"]},
        )
    store = runtime.desired_states
    store.set_want(DEVICE, "pi", "running")
    store.set_want(DEVICE, "kimi_code", "stopped")

    assert store.programs_of(DEVICE) == {"alice": ["kimi_code", "pi"]}
    store.set_want(DEVICE, "kimi_code", "absent")
    assert store.programs_of(DEVICE) == {"alice": ["pi"]}


def test_an_account_that_is_not_available_or_named_twice_is_refused(api, tmp_path):
    client, runtime = api

    unknown = client.post(
        "/api/agent/module/samba/set", json={"device_id": DEVICE, "accounts": ["eve"]}
    )
    twice = client.post(
        "/api/agent/module/samba/set",
        json={"device_id": DEVICE, "accounts": ["alice", "alice"]},
    )

    assert unknown.status_code == 400
    assert unknown.json()["detail"] == {
        "code": "account_unknown",
        "params": {"account": "eve"},
    }
    assert twice.json()["detail"] == {
        "code": "account_duplicate",
        "params": {"account": "alice"},
    }
    assert not (tmp_path / "devices" / DEVICE / "samba.json").exists()
    assert runtime.agent_sessions.pushes == []


def test_a_section_the_agent_refuses_is_put_back_and_not_pushed(api, tmp_path):
    client, runtime = api
    runtime.agent_sessions.verdict = {
        "is_valid": False,
        "code": "account_invalid",
        "params": {"account": "alice"},
    }

    answer = client.post(
        "/api/agent/module/codeg/set", json={"device_id": DEVICE, "accounts": ["alice"]}
    )

    assert answer.status_code == 400
    assert answer.json()["detail"]["code"] == "account_invalid"
    assert runtime.desired_states.enabled_accounts(DEVICE, "codeg") == []
    assert runtime.agent_sessions.pushes == []


def test_a_share_account_with_no_path_and_no_reported_home_reads_home_unknown(api):
    client, runtime = api
    runtime.device_platform[DEVICE] = {"os": "windows", "family": "", "arch": "amd64"}
    runtime.device_account_details[DEVICE] = {"alice": {"home": "", "shell": ""}}
    client.post(
        "/api/agent/module/samba/set",
        json={"device_id": DEVICE, "accounts": ["alice", "bob"]},
    )

    rows = {
        row["account"]: row
        for row in client.get(
            "/api/agent/module/samba", params={"device_id": DEVICE}
        ).json()["accounts"]
    }
    runtime.device_account_details[DEVICE] = {
        "alice": {"home": "C:\\Users\\alice", "shell": ""}
    }
    later = {
        row["account"]: row
        for row in client.get(
            "/api/agent/module/samba", params={"device_id": DEVICE}
        ).json()["accounts"]
    }

    assert (rows["alice"]["code"], rows["alice"]["params"]) == (
        "account_home_unknown",
        {"account": "alice"},
    )
    assert rows["bob"]["code"] == ""
    assert later["alice"]["code"] == ""
    pushed = runtime.agent_sessions.validations[-1][2]
    assert [share["name"] for share in pushed["shares"]] == ["bob"]


def test_an_offline_machine_is_refused_before_anything_is_written(api, tmp_path):
    client, _ = api

    answer = client.post(
        "/api/agent/module/samba/set", json={"device_id": OFFLINE, "accounts": []}
    )

    assert (answer.status_code, answer.json()["detail"]["code"]) == (
        409,
        "agent_offline",
    )


def test_vscode_waits_for_its_terms_and_the_terms_route_answers_the_view(api, tmp_path):
    client, _ = api
    client.post(
        "/api/agent/module/vscode/terms/set",
        json={"device_id": DEVICE, "is_accepted": False},
    )

    refused = client.post(
        "/api/agent/module/vscode/set",
        json={"device_id": DEVICE, "accounts": ["alice"]},
    )
    accepted = client.post(
        "/api/agent/module/vscode/terms/set",
        json={"device_id": DEVICE, "is_accepted": True},
    )
    allowed = client.post(
        "/api/agent/module/vscode/set",
        json={"device_id": DEVICE, "accounts": ["alice"]},
    )

    assert refused.status_code == 409
    assert refused.json()["detail"]["code"] == "terms_not_accepted"
    assert accepted.json()["is_terms_accepted"] is True
    assert accepted.json()["terms_url"]
    assert allowed.status_code == 200
    assert "terms_accepted_at" in stored(tmp_path, "vscode")


def test_a_file_share_row_runs_while_the_machine_serves_its_home_share(api):
    client, runtime = api
    client.post(
        "/api/agent/module/samba/set",
        json={"device_id": DEVICE, "accounts": ["alice", "bob"]},
    )
    runtime.report(
        DEVICE,
        "samba",
        state="running",
        is_active=True,
        shares=[{"name": "alice", "path": "/home/alice", "params": {}}],
    )

    rows = {
        row["account"]: row
        for row in client.get(
            "/api/agent/module/samba", params={"device_id": DEVICE}
        ).json()["accounts"]
    }

    assert (rows["alice"]["is_running"], rows["bob"]["is_running"]) == (True, False)


def test_a_stopped_file_shares_rows_run_none_of_its_home_shares(api):
    client, runtime = api
    client.post(
        "/api/agent/module/samba/set",
        json={"device_id": DEVICE, "accounts": ["alice", "bob"]},
    )
    runtime.report(
        DEVICE,
        "samba",
        state="stopped",
        is_active=False,
        shares=[
            {"name": "alice", "path": "/home/alice", "params": {}},
            {"name": "bob", "path": "/srv/bob", "params": {}},
        ],
    )

    rows = client.get("/api/agent/module/samba", params={"device_id": DEVICE}).json()[
        "accounts"
    ]

    assert [row["is_running"] for row in rows] == [False, False]


@pytest.mark.parametrize(
    "module", ["claude_code", "codex", "opencode", "gemini_cli", "pi"]
)
def test_a_command_line_program_s_rows_carry_each_account_s_ai_tools(api, module):
    """protocol.md: ``ai_tools`` as the account form gives it; an account the
    report does not name reads empty, and no row carries a copy's code."""
    client, runtime = api
    client.post(
        f"/api/agent/module/{module}/set",
        json={"device_id": DEVICE, "accounts": ["alice", "bob"]},
    )
    runtime.report(
        DEVICE, module, state="running", has_module_copy=True, version="2.1.311"
    )
    runtime.agent_sessions.held_reports[DEVICE] = {
        "ai_tools": {
            "accounts": [{"account": "alice", "state": "switched", "params": {}}]
        }
    }

    body = client.get(
        f"/api/agent/module/{module}", params={"device_id": DEVICE}
    ).json()

    assert body["version"] == "2.1.311"
    alice, bob = body["accounts"]
    assert alice["ai_tools"] == {"state": "switched", "code": "", "params": {}}
    assert (alice["is_enabled"], alice["port"], alice["is_running"]) == (True, 0, False)
    assert (alice["code"], bob["code"]) == ("", "")
    assert bob["ai_tools"] == {"state": "", "code": "", "params": {}}


def test_no_module_serves_copy_or_prefer():
    for name, router in module_instances.ROUTERS.items():
        paths = {route.path for route in router.routes}
        assert f"/api/agent/module/{name}/copy" not in paths
        assert f"/api/agent/module/{name}/prefer" not in paths


def test_the_view_names_the_default_and_a_set_puts_it_first(api, tmp_path):
    client, runtime = api
    DeviceAccountStore(runtime.desired_states).set_default_account(DEVICE, "bob")

    answer = client.post(
        "/api/agent/module/vs_codium/set",
        json={"device_id": DEVICE, "accounts": ["alice", "bob"]},
    )

    assert answer.status_code == 200, answer.text
    assert answer.json()["default_account"] == "bob"
    assert [
        record["account"] for record in stored(tmp_path, "vs_codium")["accounts"]
    ] == [
        "bob",
        "alice",
    ]


def test_a_list_that_leaves_the_default_out_is_refused(api, tmp_path):
    client, runtime = api
    DeviceAccountStore(runtime.desired_states).set_default_account(DEVICE, "bob")

    answer = client.post(
        "/api/agent/module/terminal/set",
        json={"device_id": DEVICE, "accounts": ["alice"]},
    )

    assert answer.status_code == 400
    assert answer.json()["detail"] == {
        "code": "account_is_default",
        "params": {"account": "bob"},
    }
    assert not (tmp_path / "devices" / DEVICE / "terminal.json").exists()
    assert runtime.agent_sessions.pushes == []


PROGRAM_TOOLS = {
    "claude_code": "claude",
    "codex": "codex",
    "opencode": "opencode",
    "grok_build": "grokbuild",
    "minimax_code": "mcode",
    "qoder_cli": "qoder",
    "copilot_cli": "copilot",
    "gemini_cli": "gemini",
    "pi": "pi",
    "agy": "agy",
}


@pytest.mark.parametrize("module", list(PROGRAM_TOOLS))
def test_a_command_line_program_s_rows_carry_each_account_s_ai_tools_switch(
    api, module
):
    """protocol.md: ``is_ai_tools_enabled`` beside ``ai_tools``, the account's
    row of the program's tool as its form set it, so a failed switch back
    reads as one."""
    client, runtime = api
    tool = PROGRAM_TOOLS
    DeviceAccountStore(DesiredStateStore()).add(
        DEVICE,
        DeviceAccount(
            account="carol", tool_configs={tool[module]: {"is_enabled": True}}
        ),
    )
    DeviceAccountStore(DesiredStateStore()).add(
        DEVICE,
        DeviceAccount(account="dave", tool_configs={"omp": {"is_enabled": True}}),
    )
    client.post(
        f"/api/agent/module/{module}/set",
        json={"device_id": DEVICE, "accounts": ["alice", "carol"]},
    )

    body = client.get(
        f"/api/agent/module/{module}", params={"device_id": DEVICE}
    ).json()

    switches = {row["account"]: row["is_ai_tools_enabled"] for row in body["accounts"]}
    assert switches == {"alice": False, "bob": False, "carol": True, "dave": False}


@pytest.mark.parametrize("module", ["codeg", "codebuddy_code", "kimi_code"])
def test_a_row_of_another_module_names_no_ai_tools(api, module):
    """A row of a module that is no command line program, one with a launcher
    among them, carries no AI tools state."""
    client, _ = api
    client.post(
        f"/api/agent/module/{module}/set",
        json={"device_id": DEVICE, "accounts": ["alice"]},
    )

    body = client.get(
        f"/api/agent/module/{module}", params={"device_id": DEVICE}
    ).json()

    assert all(
        row["ai_tools"] is None and row["is_ai_tools_enabled"] is None
        for row in body["accounts"]
    )


# --- a module whose network app's component is not chosen ---


def test_with_the_web_service_unchosen_no_account_turns_on_and_the_view_says_so(
    api, tmp_path
):
    client, runtime = api
    runtime.device_platform[DEVICE] = {
        "os": "linux",
        "family": "debian",
        "arch": "amd64",
        "has_desktop": True,
    }
    view = client.get(f"/api/agent/module/vs_codium?device_id={DEVICE}")
    assert view.json()["is_network_app_chosen"] is True
    runtime.desired_states.set_components(DEVICE, "vs_codium", ["desktop"])

    view = client.get(f"/api/agent/module/vs_codium?device_id={DEVICE}")
    answer = client.post(
        "/api/agent/module/vs_codium/set",
        json={"device_id": DEVICE, "accounts": ["alice"]},
    )

    assert view.json()["is_network_app_chosen"] is False
    assert answer.status_code == 409
    assert answer.json()["detail"] == {
        "code": "network_app_not_chosen",
        "params": {"module": "vs_codium"},
    }


def test_a_module_of_one_component_always_reads_its_network_app_chosen(api):
    client, _runtime = api

    view = client.get(f"/api/agent/module/codeg?device_id={DEVICE}")

    assert view.json()["is_network_app_chosen"] is True
