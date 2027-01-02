"""The gateway block of the AI page: keys, accounts, usage and the journal.

The client keys are sealed where they are stored and whole where shown. The
accounts stub answers exactly what CLIProxyAPI 8.1.5's management API
answered a probe of the pinned binary, trimmed to the fields the panel
reads. Usage answers come from the store the panel's collector fills.
"""

import json
from types import SimpleNamespace
from datetime import datetime, timezone

import httpx
import pytest
import yaml
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.exceptions import AgentOfflineError, VaultLockedError
from neutrino_hub.modules.cliproxyapi import accounts as accounts_module
from neutrino_hub.modules.cliproxyapi import config as config_module
from neutrino_hub.modules.cliproxyapi import ops as cliproxyapi_ops
from neutrino_hub.modules.cliproxyapi.accounts import CliproxyApiAccountClient
from neutrino_hub.modules.cliproxyapi import usage_store as usage_store_module
from neutrino_hub.modules.cliproxyapi.constants import (
    CLIPROXYAPI_GENERATED_NAME,
    CLIPROXYAPI_LOGIN_KINDS,
)
from neutrino_hub.modules.cliproxyapi.ops import CliproxyApiConfigApplier
from neutrino_hub.modules.cliproxyapi.plugins import CliproxyApiPlugin, no_settings
from neutrino_hub.modules.cliproxyapi.thread_turns import (
    add_thread_turns,
    read_thread_turns,
)
from neutrino_hub.modules.cliproxyapi.usage_store import CliproxyApiUsageStore
from neutrino_hub.modules.clients.ai_keys import ensure_client_key
from neutrino_hub.modules.clients.registry import Client, ClientRegistry
from neutrino_hub.modules.credentials.vault import SecretVault
from neutrino_hub.modules.channel.constants import CHANNEL_ROLE_CLIENT
from neutrino_hub.modules.channel.sessions import ChannelSessionRegistry
from neutrino_hub.system.systemd_ctl import SystemdServiceController
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.routers.hub import ai as ai_router
from neutrino_hub.web.routers.hub import ai_gateway as cliproxyapi_router
from tests.conftest import unlock_vault

LOGIN_PATH = "/api/hub/ai/gateway/account_login"
LEVEL_PATH = "/api/hub/ai/gateway/account/level/set"
CONTINUED_PATH = "/v0/management/plugins/neutrino-incremental/continued-requests"


# --- the client keys: sealed where they are stored, whole where shown ---


CONFIG_RELATIVE = "cliproxyapi/cliproxyapi.json"


def _inactive_service(self, name):
    return type("Service", (), {"is_active": False})()


class KeysRuntime:
    """Only what a key change and an apply reach for: the client sockets, none
    open, and the word to the open panels, counted."""

    told: list = []

    def __init__(self):
        self.client_sessions = ChannelSessionRegistry(CHANNEL_ROLE_CLIENT)

    def publish_ai_usage(self) -> None:
        KeysRuntime.told.append(1)


@pytest.fixture
def keys_client(monkeypatch, tmp_path):
    """The gateway routes over a config root of its own, nothing installed.

    The gateway is declared absent so a key change renders and stops: a test
    that reached ``systemctl restart`` would bounce the gateway it runs on.
    """
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    monkeypatch.setattr(cliproxyapi_ops, "UTILS_GENERATED_DIR", tmp_path / "generated")
    monkeypatch.setattr(
        CliproxyApiConfigApplier, "is_installed", property(lambda self: False)
    )
    monkeypatch.setattr(SystemdServiceController, "status", _inactive_service)
    app = FastAPI()
    app.include_router(cliproxyapi_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = KeysRuntime
    with TestClient(app) as test_client:
        yield test_client


def _stored(tmp_path) -> dict:
    return json.loads((tmp_path / CONFIG_RELATIVE).read_text(encoding="utf-8"))


def test_an_apply_with_no_gateway_installed_answers_that_code(keys_client):
    response = keys_client.post("/api/hub/ai/gateway/apply")

    assert response.json() == {
        "is_applied": True,
        "changes": [{"code": "gateway_not_installed", "params": {}}],
        "failures": [],
    }


def test_an_apply_tells_the_open_panels(keys_client, monkeypatch):
    """Another open panel drops its hint that the gateway serves an older file."""
    monkeypatch.setattr(KeysRuntime, "told", [])

    keys_client.post("/api/hub/ai/gateway/apply")

    assert KeysRuntime.told == [1]


def test_a_generated_key_is_served_whole_and_stored_sealed(keys_client, tmp_path):
    created = keys_client.post("/api/hub/ai/gateway/key/add", json={"name": "laptop"})
    assert created.status_code == 200
    keys = created.json()["client_keys"]
    assert len(keys) == 1
    assert keys[0]["name"] == "laptop"
    material = keys[0]["key"]
    assert material

    stored = _stored(tmp_path)
    assert set(stored["client_keys"][0]) == {"id", "name", "key_sealed", "created_at"}
    assert material not in json.dumps(stored)

    # The status view unseals server-side: the panel keeps its current shape.
    assert keys_client.get("/api/hub/ai/gateway").json()["client_keys"] == keys


def test_a_revoked_key_leaves_nothing_behind(keys_client, tmp_path):
    keys = keys_client.post(
        "/api/hub/ai/gateway/key/add", json={"name": "laptop"}
    ).json()
    key_id = keys["client_keys"][0]["id"]

    revoked = keys_client.post(
        "/api/hub/ai/gateway/key/remove", json={"key_id": key_id}
    )

    assert revoked.status_code == 200
    assert revoked.json()["client_keys"] == []
    assert _stored(tmp_path)["client_keys"] == []


def holder_of_a_minted_key() -> tuple:
    """A client with its gateway key minted; the client's id and the key's."""
    registry = ClientRegistry()
    client_id = registry.create("laptop")
    ensure_client_key(registry, registry.get(client_id))
    return client_id, ClientRegistry().get(client_id).ai_key_id


def test_revoking_a_clients_key_pushes_that_client_its_state(keys_client, monkeypatch):
    """The tools on that machine move to the next key on the push, and a
    key nobody holds tells no socket."""
    client_id, key_id = holder_of_a_minted_key()
    unheld = keys_client.post(
        "/api/hub/ai/gateway/key/add", json={"name": "spare"}
    ).json()["client_keys"]
    unheld_id = [key["id"] for key in unheld if key["id"] != key_id][0]
    pushed: list = []
    monkeypatch.setattr(
        cliproxyapi_router.channel_state,
        "push_state",
        lambda runtime, role, key: pushed.append((role, key)),
    )

    revoked = keys_client.post(
        "/api/hub/ai/gateway/key/remove", json={"key_id": key_id}
    )
    spare = keys_client.post(
        "/api/hub/ai/gateway/key/remove", json={"key_id": unheld_id}
    )

    assert revoked.status_code == 200 and spare.status_code == 200
    assert pushed == [(CHANNEL_ROLE_CLIENT, client_id)]


def test_revoking_the_key_of_a_client_that_is_away_still_revokes(
    keys_client, monkeypatch, tmp_path
):
    _, key_id = holder_of_a_minted_key()

    def away(runtime, role, key):
        raise AgentOfflineError(key)

    monkeypatch.setattr(cliproxyapi_router.channel_state, "push_state", away)

    revoked = keys_client.post(
        "/api/hub/ai/gateway/key/remove", json={"key_id": key_id}
    )

    assert revoked.status_code == 200
    assert _stored(tmp_path)["client_keys"] == []


def test_a_locked_vault_refuses_rather_than_serving_a_blank_key(
    keys_client, monkeypatch, tmp_path
):
    keys_client.post("/api/hub/ai/gateway/key/add", json={"name": "laptop"})
    monkeypatch.setattr(
        "neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path / "locked"
    )
    with pytest.raises(VaultLockedError):
        keys_client.get("/api/hub/ai/gateway")


# --- the default model: saved, handed on, never a gateway restart ---


class DefaultModelRuntime(KeysRuntime):
    """The keys' runtime, its hand-ons of a gateway change counted."""

    handed: list = []

    def __init__(self):
        super().__init__()
        self.served_models = None

    def hand_on_gateway_change(self) -> None:
        DefaultModelRuntime.handed.append(1)


@pytest.fixture
def model_client(keys_client, monkeypatch):
    """The gateway routes with the gateway serving m1 and m2, its applies and
    the states offered counted."""
    DefaultModelRuntime.handed = []
    applied: list = []
    keys_client.app.dependency_overrides[get_runtime] = DefaultModelRuntime
    monkeypatch.setattr(
        cliproxyapi_router, "gateway_models", lambda served: ["m1", "m2"]
    )
    monkeypatch.setattr(cliproxyapi_router, "_apply_quietly", lambda: applied.append(1))
    keys_client.applied = applied
    keys_client.handed = DefaultModelRuntime.handed
    return keys_client


def test_a_default_model_is_saved_and_handed_on_with_no_gateway_apply(
    model_client, tmp_path
):
    response = model_client.post(
        "/api/hub/ai/gateway/set", json={"default_model": "m2"}
    )

    assert response.status_code == 200
    assert response.json()["default_model"] == "m2"
    assert response.json()["listen_port"] == 8317
    assert _stored(tmp_path)["default_model"] == "m2"
    assert model_client.get("/api/hub/ai/gateway").json()["default_model"] == "m2"
    assert model_client.applied == []
    assert model_client.handed == [1]


def test_a_model_the_gateway_does_not_serve_is_refused_and_nothing_is_written(
    model_client, tmp_path
):
    response = model_client.post(
        "/api/hub/ai/gateway/set", json={"default_model": "m9"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "model_not_served",
        "params": {"model": "m9"},
    }
    assert not (tmp_path / CONFIG_RELATIVE).exists()
    assert model_client.handed == []


def test_a_port_change_applies_the_gateway_and_keeps_the_default_model(
    model_client, tmp_path
):
    model_client.post("/api/hub/ai/gateway/set", json={"default_model": "m2"})
    model_client.handed.clear()

    response = model_client.post("/api/hub/ai/gateway/set", json={"listen_port": 9317})

    assert response.status_code == 200
    assert model_client.applied == [1]
    assert model_client.handed == []
    assert _stored(tmp_path)["listen_port"] == 9317
    assert _stored(tmp_path)["default_model"] == "m2"


@pytest.fixture
def plugin_client(model_client, monkeypatch):
    """The gateway routes on a hub whose package has two plugins, the gateway
    running and each hand-over of the switches counted."""
    rows = tuple(
        CliproxyApiPlugin(
            key=key,
            priority=priority,
            is_enabled_by_default=True,
            configure=no_settings,
        )
        for key, priority in (("late", 1), ("early", 2))
    )
    monkeypatch.setattr(config_module, "CLIPROXYAPI_PLUGINS", rows)
    monkeypatch.setattr(cliproxyapi_router, "carried_plugins", lambda: list(rows))
    monkeypatch.setattr(
        SystemdServiceController,
        "status",
        lambda self, name: type("Service", (), {"is_active": True})(),
    )
    monkeypatch.setattr(
        CliproxyApiConfigApplier, "probe", lambda self, **asked: (True, None, [])
    )
    model_client.loaded = {"neutrino-late": True, "neutrino-early": True}
    monkeypatch.setattr(
        CliproxyApiAccountClient, "loaded_plugins", lambda self: model_client.loaded
    )
    monkeypatch.setattr(CliproxyApiAccountClient, "list_accounts", lambda self: [])
    model_client.switched = []
    monkeypatch.setattr(
        CliproxyApiConfigApplier,
        "apply_plugins",
        lambda self: model_client.switched.append(1),
    )
    return model_client


def _plugin_view(key, is_enabled=True, fault=None) -> dict:
    return {"key": key, "is_enabled": is_enabled, "fault": fault}


def test_the_plugins_are_listed_in_the_table_s_order(plugin_client):
    plugins = plugin_client.get("/api/hub/ai/gateway").json()["plugins"]

    assert plugins == [_plugin_view("late"), _plugin_view("early")]


def test_a_plugin_that_did_not_load_has_its_fault_while_its_switch_is_on(plugin_client):
    not_loaded = {"code": "plugin_not_loaded", "params": {}}
    plugin_client.loaded = {"neutrino-late": False}

    def plugins() -> list:
        return plugin_client.get("/api/hub/ai/gateway").json()["plugins"]

    assert plugins() == [
        _plugin_view("late", fault=not_loaded),
        _plugin_view("early", fault=not_loaded),
    ]
    plugin_client.loaded = None
    assert plugins() == [_plugin_view("late"), _plugin_view("early")]
    plugin_client.loaded = {"neutrino-early": True}
    switched = plugin_client.post(
        "/api/hub/ai/gateway/set",
        json={"plugins": [{"key": "late", "is_enabled": False}]},
    )
    assert switched.json()["plugins"] == [
        _plugin_view("late", is_enabled=False),
        _plugin_view("early"),
    ]


def test_the_page_s_whole_form_reaches_the_gateway_only_when_something_moved(
    plugin_client, tmp_path
):
    """The page sends the port and every switch at each Apply."""
    form = {
        "listen_port": 8317,
        "plugins": [
            {"key": "late", "is_enabled": True},
            {"key": "early", "is_enabled": True},
        ],
    }

    assert plugin_client.post("/api/hub/ai/gateway/set", json=form).status_code == 200
    assert (plugin_client.applied, plugin_client.switched) == ([], [])

    form["plugins"][1]["is_enabled"] = False
    plugin_client.post("/api/hub/ai/gateway/set", json=form)
    assert (plugin_client.applied, plugin_client.switched) == ([], [1])
    assert _stored(tmp_path)["plugins"] == {"early": {"is_enabled": False}}

    form["listen_port"] = 9317
    form["plugins"][1]["is_enabled"] = True
    plugin_client.post("/api/hub/ai/gateway/set", json=form)
    assert (plugin_client.applied, plugin_client.switched) == ([1], [1])


def test_an_unknown_plugin_is_refused_and_nothing_is_written(plugin_client, tmp_path):
    response = plugin_client.post(
        "/api/hub/ai/gateway/set",
        json={"listen_port": 9317, "plugins": [{"key": "gone", "is_enabled": True}]},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "plugin_unknown",
        "params": {"key": "gone"},
    }
    assert not (tmp_path / CONFIG_RELATIVE).exists()
    assert (plugin_client.applied, plugin_client.switched) == ([], [])


def test_the_view_says_whether_an_installed_ayakaleaf_follows_the_default_model(
    keys_client, monkeypatch, tmp_path
):
    from neutrino_hub.modules.devices import ayakaleaf
    from neutrino_hub.modules.devices.desired_state import DesiredStateStore

    monkeypatch.setattr(
        "neutrino_hub.modules.devices.desired_state.UTILS_CONFIG_DIR", tmp_path
    )
    stored = [type("Device", (), {"id": "dev-1"})()]
    monkeypatch.setattr(
        cliproxyapi_router,
        "DeviceRegistry",
        lambda: type("Registry", (), {"all_stored": lambda self: stored})(),
    )
    store = DesiredStateStore()

    def view() -> bool:
        return keys_client.get("/api/hub/ai/gateway").json()["has_ayakaleaf_on_default"]

    assert view() is False
    ayakaleaf.ensure_config(store, "dev-1")
    store.set_want("dev-1", "ayakaleaf", "running")
    assert view() is True
    store.write(
        "dev-1",
        "accounts",
        {
            "default_account": "lab",
            "accounts": [
                {
                    "account": "lab",
                    "tool_configs": {"ayakaleaf": {"is_enabled": True, "model": "m2"}},
                }
            ],
        },
    )
    assert view() is False


# --- the accounts: listing, signing in, polling, and signing out ---


# One signed-in Claude account, as GET /v8/management/credentials reports it.
ACCOUNT_ROW = {
    "account": "person@example.com",
    "account_type": "oauth",
    # A runtime diagnostic label the gateway derives, not a credential.
    "auth_index": "a14afd0dfcb7d3e3",  # scan: allow
    "created_at": "2026-09-04T17:59:47.075469741+08:00",
    "disabled": False,
    "email": "person@example.com",
    "failed": 0,
    "success": 12,
    "id": "claude-person.json",
    "label": "person@example.com",
    "modtime": "2026-09-04T17:59:47.075686814+08:00",
    "name": "claude-person.json",
    "path": "/var/lib/neutrino/hub/cliproxyapi/auth/claude-person.json",
    "provider": "claude",
    "quota": {"signals": {}},
    "recent_requests": [{"time": "17:20-17:30", "success": 0, "failed": 0}],
    "runtime_only": False,
    "size": 139,
    "source": "file",
    "status": "active",
    "status_message": "",
    "type": "claude",
    "unavailable": False,
    "updated_at": "2026-09-04T17:59:47.075686814+08:00",
}
# GET /v8/management/oauth/auth-url?provider=claude, whose redirect lands on a loopback
# address only the gateway's own box could serve.
AUTH_URL_ANSWER = {
    # The flow's one-time handle; it authorizes nothing and is long expired.
    "state": "1fcbe3daac3266d8345939083d1e5f68",  # scan: allow
    "status": "ok",
    "url": (
        "https://claude.ai/oauth/authorize?client_id=9d1c250a"
        "&redirect_uri=http%3A%2F%2Flocalhost%3A54545%2Fcallback"
        "&state=1fcbe3daac3266d8345939083d1e5f68"
    ),
}
# GET /v8/management/oauth/auth-url?provider=copilot: a device flow too.
COPILOT_URL_ANSWER = {
    "expires_in": 899,
    "flow": "device",
    "state": "cpl-1788515872655562421",
    "status": "ok",
    "url": "https://github.com/login/device",
    "user_code": "WDJB-MJHT",
}
# A Devin login's quota, as the gateway keeps its vendor's answer.
DEVIN_QUOTA = {
    "observed_at": "2027-01-01T08:00:00Z",
    "signals": {
        "daily_quota_remaining_percent": "80",
        "daily_quota_reset_at": "2027-01-02T00:00:00Z",
        "weekly_quota_remaining_percent": "35",
        "weekly_quota_reset_at": "2027-01-04T00:00:00Z",
    },
}
# GET /v8/management/oauth/auth-url?provider=kimi: a device flow the gateway finishes itself.
DEVICE_URL_ANSWER = {
    "expires_in": 1800,
    "flow": "device",
    "state": "kmi-1788515872655562421",
    "status": "ok",
    "url": "https://www.kimi.com/code/authorize_device?user_code=DNUT-SUG9",
    "user_code": "DNUT-SUG9",
}


class StubGateway:
    """Stands in for the management API on loopback.

    Attributes:
        files: What the credentials route lists.
        login_status: What a poll reports, in order; the last one repeats.
        calls: Every request made, as method and path.
    """

    def __init__(self):
        self.files = []
        self.login_status = [{"status": "wait"}]
        self.calls = []
        # The provider each sign-in was started with.
        self.providers = []
        self.is_down = False
        # What api-call answers: the gateway's own status, and its body.
        self.api_call_answer = (200, {"status_code": 200, "header": {}, "body": "{}"})
        # The ids the incremental plugin lists; None for a gateway without it.
        self.continued = None
        # What a refresh of an account answers, in the same shape.
        self.refresh_answer = (200, {"status": "ok"})

    def request(self, method, url, **kwargs):
        path = httpx.URL(url).path
        params = kwargs.get("params") or {}
        self.calls.append((method, path, params, kwargs.get("json")))
        if self.is_down:
            raise httpx.ConnectError("connection refused")
        if path == "/v8/management/credentials":
            return self._auth_files(method, params)
        if path == "/v8/management/credentials/status" and method == "PATCH":
            body = kwargs.get("json") or {}
            for entry in self.files:
                if entry["name"] == body.get("name"):
                    entry["disabled"] = body.get("disabled")
                    return _response(200, {"status": "ok"})
            return _response(404, {"error": "auth file not found"})
        if path == "/v8/management/credentials/fields" and method == "PATCH":
            body = kwargs.get("json") or {}
            for entry in self.files:
                if entry["name"] == body.get("name"):
                    entry.update(body)
                    return _response(200, {"status": "ok"})
            return _response(404, {"error": "auth file not found"})
        if path == "/v8/management/oauth/auth-url":
            self.providers.append(params["provider"])
            if params["provider"] == "copilot":
                return _response(200, COPILOT_URL_ANSWER)
            if "kimi" in params["provider"]:
                return _response(200, DEVICE_URL_ANSWER)
            return _response(200, AUTH_URL_ANSWER)
        if path == "/v8/management/credentials/refresh" and method == "POST":
            return _response(*self.refresh_answer)
        if path == CONTINUED_PATH and self.continued is not None:
            return _response(200, {"requests": self.continued})
        if path == "/v8/management/requests/api-call" and method == "POST":
            return _response(*self.api_call_answer)
        if path == "/v8/management/oauth/status":
            answer = self.login_status[0]
            if len(self.login_status) > 1:
                self.login_status.pop(0)
            return _response(200, answer)
        if path == "/v8/management/oauth/session":
            if params.get("state") != AUTH_URL_ANSWER["state"]:
                return _response(404, {"error": "unknown or expired state"})
            return _response(200, {"status": "ok", "cancelled": True})
        if path == "/v8/management/oauth/callback":
            body = kwargs.get("json") or {}
            if body.get("state") != AUTH_URL_ANSWER["state"]:
                return _response(
                    404, {"error": "unknown or expired state", "status": "error"}
                )
            return _response(200, {"status": "ok"})
        return _response(404, {"error": "not found"})

    def _auth_files(self, method, params):
        if method == "GET":
            return _response(200, {"files": self.files})
        if method == "DELETE":
            name = params.get("name")
            remaining = [f for f in self.files if f["name"] != name]
            if len(remaining) == len(self.files):
                return _response(404, {"error": "not found"})
            self.files = remaining
            return _response(200, {"status": "ok"})
        return _response(404, {"error": "not found"})


class _GatewayAnswer:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self.is_success = 200 <= status_code < 300
        self._payload = payload

    def json(self):
        return self._payload


def _response(status_code, payload):
    return _GatewayAnswer(status_code, payload)


@pytest.fixture
def accounts_gateway(monkeypatch, tmp_path):
    """A stubbed management API, with the panel pointed at it."""
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    stub = StubGateway()
    monkeypatch.setattr(accounts_module.httpx, "request", stub.request)
    monkeypatch.setattr(
        cliproxyapi_router, "resolve_management_key", lambda: "probe-management-key"
    )
    return stub


class AccountsRuntime:
    """Only what an account's change reaches for: the catalog reader, its wakes counted."""

    wakes: list = []

    def __init__(self):
        self.model_catalog = type(
            "Catalog", (), {"wake": lambda self: AccountsRuntime.wakes.append(1)}
        )()

    def publish_ai_usage(self) -> None:
        return None


@pytest.fixture
def accounts_client(accounts_gateway):
    del accounts_gateway
    AccountsRuntime.wakes = []
    app = FastAPI()
    app.include_router(cliproxyapi_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = AccountsRuntime
    with TestClient(app) as test_client:
        yield test_client


def test_lists_no_accounts_and_the_flows_that_exist(accounts_client):
    """An empty gateway still says which logins it can start."""
    answer = accounts_client.get("/api/hub/ai/gateway/account")
    assert answer.status_code == 200
    body = answer.json()
    assert body["accounts"] == []
    assert "anthropic" in body["login_kinds"]
    assert "codex" in body["login_kinds"]
    # 8.1.5 carries no Gemini OAuth flow; a Google model needs a key.
    assert "gemini" not in body["login_kinds"]


def test_lists_an_account_without_its_file_or_history(
    accounts_client, accounts_gateway
):
    """The row carries who is signed in, not where the token lives."""
    accounts_gateway.files = [ACCOUNT_ROW]
    body = accounts_client.get("/api/hub/ai/gateway/account").json()
    assert len(body["accounts"]) == 1
    account = body["accounts"][0]
    assert account["name"] == "claude-person.json"
    assert account["provider"] == "claude"
    assert account["label"] == "person@example.com"
    assert account["status"] == "active"
    assert account["is_disabled"] is False
    assert account["success_count"] == 12
    assert "path" not in account
    assert "recent_requests" not in account


def test_a_claude_account_has_its_turns_while_the_plugin_is_on(
    accounts_client, accounts_gateway
):
    """No turn, another login and a plugin that is off each give null."""
    hour = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H")
    names = ("claude-person.json", "codex-person.json")
    add_thread_turns(
        [(name, hour, request_id) for name in names for request_id in ("one", "two")],
        {"two"},
    )
    accounts_gateway.files = [
        ACCOUNT_ROW,
        {**ACCOUNT_ROW, "name": "claude-idle.json"},
        {**ACCOUNT_ROW, "name": "codex-person.json", "provider": "codex"},
    ]

    def turns() -> dict:
        listed = accounts_client.get("/api/hub/ai/gateway/account").json()["accounts"]
        return {account["name"]: account["thread_turns"] for account in listed}

    nothing = dict.fromkeys(("claude-idle.json", *names))
    assert turns() == nothing
    accounts_gateway.continued = []
    counted = {"total": 2, "continued": 1}
    assert turns() == {**nothing, "claude-person.json": counted}


def three_accounts(*priorities) -> list:
    """Accounts ``a``, ``b`` and ``c``, each with its priority, None for no such field."""
    return [
        {
            **ACCOUNT_ROW,
            "name": f"{letter}.json",
            **({} if priority is None else {"priority": priority}),
        }
        for letter, priority in zip("abc", priorities)
    ]


def _field_writes(gateway) -> list:
    return [
        call[3] for call in gateway.calls if call[1].endswith("/credentials/fields")
    ]


def test_accounts_are_listed_by_their_levels(accounts_client, accounts_gateway):
    accounts_gateway.files = three_accounts(1, None, 2)

    answer = accounts_client.get("/api/hub/ai/gateway/account").json()

    assert [account["name"] for account in answer["accounts"]] == [
        "c.json",
        "a.json",
        "b.json",
    ]
    assert answer["levels"] == [["c.json"], ["a.json"], ["b.json"]]
    # A read writes nothing.
    assert _field_writes(accounts_gateway) == []


def test_accounts_with_one_number_share_a_level(accounts_client, accounts_gateway):
    accounts_gateway.files = three_accounts(2, 1, 2)

    answer = accounts_client.get("/api/hub/ai/gateway/account").json()

    assert answer["levels"] == [["a.json", "c.json"], ["b.json"]]


@pytest.mark.parametrize(
    "levels, written, shown",
    [
        (
            [["b.json"], ["a.json"], ["c.json"]],
            {"b.json": 3, "a.json": 2},
            [["b.json"], ["a.json"], ["c.json"]],
        ),
        (
            [["c.json", "a.json"], [], ["b.json"]],
            {"c.json": 2, "a.json": 2, "b.json": 1},
            [["a.json", "c.json"], ["b.json"]],
        ),
        (
            [["a.json", "b.json", "c.json"]],
            {"a.json": 1, "b.json": 1},
            [["a.json", "b.json", "c.json"]],
        ),
    ],
)
def test_levels_are_written_to_each_account_whose_number_changes(
    accounts_client, accounts_gateway, levels, written, shown
):
    accounts_gateway.files = three_accounts(3, 2, 1)

    answer = accounts_client.post(LEVEL_PATH, json={"levels": levels})

    assert answer.status_code == 200
    assert answer.json()["levels"] == shown
    assert {
        call["name"]: call["priority"] for call in _field_writes(accounts_gateway)
    } == written
    assert AccountsRuntime.wakes == [1]


@pytest.mark.parametrize(
    "levels, params",
    [
        (
            [["a.json"]],
            {"missing": ["b.json", "c.json"], "unknown": [], "duplicate": []},
        ),
        (
            [["a.json", "b.json"], ["c.json", "d.json"]],
            {"missing": [], "unknown": ["d.json"], "duplicate": []},
        ),
        (
            [["a.json", "b.json"], ["c.json", "a.json"]],
            {"missing": [], "unknown": [], "duplicate": ["a.json"]},
        ),
    ],
)
def test_levels_that_do_not_hold_every_signed_in_account_once_are_refused(
    accounts_client, accounts_gateway, levels, params
):
    accounts_gateway.files = three_accounts(3, 2, 1)

    answer = accounts_client.post(LEVEL_PATH, json={"levels": levels})

    assert answer.status_code == 400
    assert answer.json()["detail"] == {
        "code": "account_level_mismatch",
        "params": params,
    }
    assert _field_writes(accounts_gateway) == []
    assert AccountsRuntime.wakes == []


@pytest.mark.parametrize(
    "priorities, written",
    [
        # Accounts no level was ever given: a level each, in the list's order.
        ((None, None, None), {"a.json": 3, "b.json": 2, "c.json": 1}),
        # A new sign-in goes last.
        ((None, 2, 1), {"b.json": 3, "c.json": 2, "a.json": 1}),
        # Two on one level stay there.
        ((1, 1, None), {"a.json": 2, "b.json": 2, "c.json": 1}),
        ((2, 2, 1), {}),
        # One signed out leaves a gap, which is no reason to write.
        ((5, 3, 1), {}),
    ],
)
def test_the_levels_are_settled_where_an_account_has_no_number(
    accounts_gateway, priorities, written
):
    accounts_gateway.files = three_accounts(*priorities)
    client = CliproxyApiAccountClient(port=8317, management_key="k")

    settled = client.settle_accounts()

    assert {
        call["name"]: call["priority"] for call in _field_writes(accounts_gateway)
    } == written
    assert [account.name for account in settled] == [
        account.name for account in client.list_accounts()
    ]


def test_every_codex_account_is_given_its_websocket_once(accounts_gateway):
    accounts_gateway.files = three_accounts(3, 2, 1)
    accounts_gateway.files[0]["provider"] = "claude"
    accounts_gateway.files[1].update(provider="codex", websockets=False)
    accounts_gateway.files[2]["provider"] = "codex"
    client = CliproxyApiAccountClient(port=8317, management_key="k")

    settled = client.settle_accounts()
    client.settle_accounts()

    assert _field_writes(accounts_gateway) == [
        {"name": "b.json", "websockets": True},
        {"name": "c.json", "websockets": True},
    ]
    assert [account.has_websockets for account in settled] == [False, True, True]


def test_the_apply_bar_s_requests_reach_the_gateway_s_file(
    accounts_client, accounts_gateway, monkeypatch, tmp_path
):
    """What the Sources panel sends for levels and a switch, in its order."""
    monkeypatch.setattr(cliproxyapi_ops, "UTILS_GENERATED_DIR", tmp_path / "generated")
    monkeypatch.setattr(
        CliproxyApiConfigApplier, "is_installed", property(lambda self: False)
    )
    accounts_client.app.include_router(ai_router.router)
    accounts_gateway.files = three_accounts(3, 2, 1)
    relays = [stored_provider(accounts_client) for _ in range(3)]

    def sent(path, body) -> dict:
        answer = accounts_client.post(f"/api/hub/ai/{path}", json=body)
        assert answer.status_code == 200
        return answer.json()

    accounts = [["c.json"], ["a.json", "b.json"]]
    providers = [[relays[2]], [relays[0], relays[1]]]
    sent("gateway/account/level/set", {"levels": accounts})
    sent("provider/level/set", {"levels": providers})
    sent("provider/set", {"provider_id": relays[1], "is_enabled": False})
    sent("gateway/apply", None)

    shown = accounts_client.get("/api/hub/ai/gateway/account").json()
    assert shown["levels"] == accounts
    shown = accounts_client.get("/api/hub/ai").json()
    assert shown["levels"] == providers
    assert [row["is_enabled"] for row in shown["providers"]] == [True, True, False]
    served = yaml.safe_load(
        (tmp_path / "generated" / CLIPROXYAPI_GENERATED_NAME).read_text()
    )
    assert [row["priority"] for row in served["openai-compatibility"]] == [-1, -2]


def test_deleting_an_account_signs_it_out(accounts_client, accounts_gateway):
    """A revocation acts at once and answers with what is left."""
    hour = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H")
    add_thread_turns([("claude-person.json", hour, "one")], set())
    accounts_gateway.files = [ACCOUNT_ROW]
    answer = accounts_client.post(
        "/api/hub/ai/gateway/account/remove", json={"name": "claude-person.json"}
    )
    assert answer.status_code == 200
    assert answer.json()["accounts"] == []
    assert accounts_gateway.files == []
    assert read_thread_turns() == {}
    assert AccountsRuntime.wakes == [1]


def test_deleting_an_account_the_gateway_lacks_is_404(accounts_client):
    """Signing out something already gone is worded, not a crash."""
    answer = accounts_client.post(
        "/api/hub/ai/gateway/account/remove", json={"name": "gone.json"}
    )
    assert answer.status_code == 404
    assert answer.json()["detail"]["code"] == "unknown_account"


def test_starting_a_login_returns_the_url_to_open(accounts_client):
    """A redirect flow hands back the URL and the handle to poll."""
    answer = accounts_client.post(
        "/api/hub/ai/gateway/account_login/start", json={"kind": "anthropic"}
    )
    assert answer.status_code == 200
    body = answer.json()
    assert body["state"] == AUTH_URL_ANSWER["state"]
    assert body["url"].startswith("https://claude.ai/oauth/authorize")
    assert body["flow"] == "redirect"
    assert body["kind"] == "anthropic"


def test_starting_a_device_login_carries_the_code_to_type(accounts_client):
    """A device flow says what to type and how long it stays open."""
    body = accounts_client.post(
        "/api/hub/ai/gateway/account_login/start", json={"kind": "kimi"}
    ).json()
    assert body["flow"] == "device"
    assert body["user_code"] == "DNUT-SUG9"
    assert body["expires_in"] == 1800


def test_copilots_login_starts_on_the_route_the_gateway_has_for_it(accounts_client):
    body = accounts_client.post(
        "/api/hub/ai/gateway/account_login/start", json={"kind": "copilot"}
    ).json()
    assert (body["kind"], body["flow"], body["user_code"]) == (
        "copilot",
        "device",
        "WDJB-MJHT",
    )
    assert body["state"] == COPILOT_URL_ANSWER["state"]


@pytest.mark.parametrize("kind", CLIPROXYAPI_LOGIN_KINDS)
def test_every_login_starts_by_the_gateway_s_own_name_of_it(
    accounts_client, accounts_gateway, kind
):
    """The panel's ``anthropic`` is the gateway's ``claude``."""
    started = accounts_client.post(
        "/api/hub/ai/gateway/account_login/start", json={"kind": kind}
    ).json()

    assert started["kind"] == kind
    assert accounts_gateway.calls[-1][1] == "/v8/management/oauth/auth-url"
    assert accounts_gateway.providers == ["claude" if kind == "anthropic" else kind]


def test_an_unknown_kind_is_refused(accounts_client):
    """A flow this gateway does not carry is named, not attempted."""
    answer = accounts_client.post(
        "/api/hub/ai/gateway/account_login/start", json={"kind": "gemini"}
    )
    assert answer.status_code == 400
    detail = answer.json()["detail"]
    assert detail["code"] == "unsupported_kind"
    assert detail["params"]["kind"] == "gemini"


def test_polling_reports_pending_then_complete(accounts_client, accounts_gateway):
    """The happy path: open, waiting, then signed in."""
    state = AUTH_URL_ANSWER["state"]
    accounts_gateway.login_status = [{"status": "wait"}, {"status": "ok"}]
    first = accounts_client.get(LOGIN_PATH, params={"state": state}).json()
    assert first["status"] == "pending"
    assert AccountsRuntime.wakes == []
    second = accounts_client.get(LOGIN_PATH, params={"state": state}).json()
    assert second["status"] == "complete"
    assert AccountsRuntime.wakes == [1]


def test_submitting_the_code_reports_the_flow_state(accounts_client, accounts_gateway):
    """The code goes back, and the outcome arrives on the poll after it."""
    state = AUTH_URL_ANSWER["state"]
    accounts_gateway.login_status = [{"status": "wait"}]
    answer = accounts_client.post(
        f"{LOGIN_PATH}/code/set", json={"state": state, "code": "abc123"}
    )
    assert answer.status_code == 200
    assert answer.json()["status"] == "pending"
    posted = [c for c in accounts_gateway.calls if c[1].endswith("oauth/callback")]
    assert posted[0][3] == {"state": state, "code": "abc123"}


def test_a_pasted_redirect_address_is_reduced_to_its_code(
    accounts_client, accounts_gateway
):
    """The browser lands on a dead loopback URL, so the address bar is enough."""
    state = AUTH_URL_ANSWER["state"]
    accounts_client.post(
        f"{LOGIN_PATH}/code/set",
        json={
            "state": state,
            "code": f"http://localhost:54545/callback?code=xyz789&state={state}",
        },
    )
    posted = [c for c in accounts_gateway.calls if c[1].endswith("oauth/callback")]
    assert posted[0][3]["code"] == "xyz789"


def test_a_login_the_gateway_forgot_is_expired(accounts_client):
    """A flow that timed out is worded as expired, not unreachable."""
    answer = accounts_client.post(
        f"{LOGIN_PATH}/code/set", json={"state": "deadbeef", "code": "abc"}
    )
    assert answer.status_code == 404
    assert answer.json()["detail"]["code"] == "login_expired"


def test_a_poll_on_a_flow_the_gateway_forgot_is_expired(
    accounts_client, accounts_gateway
):
    """The reported bug: the sign-in session ended before the provider
    answered, the poll read it as a failure with no words of its own, and the
    dialog went back to its first screen."""
    state = AUTH_URL_ANSWER["state"]
    accounts_gateway.login_status = [
        {"status": "error", "error": "unknown or expired state"}
    ]

    answer = accounts_client.get(LOGIN_PATH, params={"state": state})

    assert answer.status_code == 404
    assert answer.json()["detail"]["code"] == "login_expired"


def test_a_failed_flow_carries_the_gateways_reason(accounts_client, accounts_gateway):
    state = AUTH_URL_ANSWER["state"]
    accounts_gateway.login_status = [{"status": "error", "error": "access_denied"}]

    answer = accounts_client.get(LOGIN_PATH, params={"state": state}).json()

    assert (answer["status"], answer["message"]) == ("failed", "access_denied")


def test_cancelling_a_login_drops_it(accounts_client, accounts_gateway):
    """Closing the sign-in without finishing leaves nothing waiting."""
    answer = accounts_client.post(
        f"{LOGIN_PATH}/stop", json={"state": AUTH_URL_ANSWER["state"]}
    )
    assert answer.status_code == 204
    assert any(c[1].endswith("oauth/session") for c in accounts_gateway.calls)


def test_a_failed_exchange_reports_the_gateways_own_reason(
    accounts_client, accounts_gateway
):
    """What the provider refused is passed through, not reworded."""
    accounts_gateway.login_status = [
        {"error": "Failed to exchange authorization code for tokens", "status": "error"}
    ]
    body = accounts_client.get(
        LOGIN_PATH, params={"state": AUTH_URL_ANSWER["state"]}
    ).json()
    assert body["status"] == "failed"
    assert body["message"] == "Failed to exchange authorization code for tokens"


def test_a_gateway_that_is_down_is_worded(accounts_client, accounts_gateway):
    """Nothing here works with the gateway stopped, and it says so."""
    accounts_gateway.is_down = True
    answer = accounts_client.get("/api/hub/ai/gateway/account")
    assert answer.status_code == 502
    assert answer.json()["detail"]["code"] == "gateway_unreachable"


def test_no_management_key_is_worded(accounts_client, monkeypatch):
    """Before the first apply there is no key, and every route needs one."""
    monkeypatch.setattr(cliproxyapi_router, "resolve_management_key", lambda: "")
    answer = accounts_client.get("/api/hub/ai/gateway/account")
    assert answer.status_code == 502
    assert answer.json()["detail"]["code"] == "management_key_missing"


# --- quota: a Refresh through the gateway's api-call, Pause and Resume ---


SCAN_PATH = "/api/hub/ai/gateway/account/quota/scan"
CLAUDE_USAGE_BODY = (
    '{"five_hour": {"utilization": 12.0, "resets_at": "2026-11-26T15:00:00Z"},'
    ' "seven_day": {"utilization": 25.0, "resets_at": "2026-11-30T00:00:00Z"}}'
)


def _api_calls(gateway) -> list:
    return [
        call[3]
        for call in gateway.calls
        if call[1] == "/v8/management/requests/api-call"
    ]


def test_a_refresh_reads_the_vendor_through_api_call_and_shows_the_read(
    accounts_client, accounts_gateway
):
    accounts_gateway.files = [ACCOUNT_ROW]
    accounts_gateway.api_call_answer = (
        200,
        {"status_code": 200, "header": {}, "body": CLAUDE_USAGE_BODY},
    )

    answer = accounts_client.post(SCAN_PATH, json={"name": "claude-person.json"})

    assert answer.status_code == 200
    (call,) = _api_calls(accounts_gateway)
    assert call == {
        "auth_index": ACCOUNT_ROW["auth_index"],
        "method": "GET",
        "url": "https://api.anthropic.com/api/oauth/usage",
        "header": {
            "Authorization": "Bearer $TOKEN$",
            "anthropic-beta": "oauth-2025-04-20",
        },
        "data": "",
    }
    (account,) = answer.json()["accounts"]
    assert account["has_quota_read"] is True
    assert [
        (window["name"], window["used_share"], window["origin"])
        for window in account["windows"]
    ] == [("5h", 0.12, "read"), ("7d", 0.25, "read")]
    # The list shows the stored read with no vendor asked.
    listed = accounts_client.get("/api/hub/ai/gateway/account").json()["accounts"]
    assert listed[0]["windows"] == account["windows"]
    assert len(_api_calls(accounts_gateway)) == 1


def test_each_logins_refresh_names_its_own_endpoint(accounts_client, accounts_gateway):
    accounts_gateway.files = [
        {
            **ACCOUNT_ROW,
            "name": "codex-person.json",
            "provider": "codex",
            "id_token": {"chatgpt_account_id": "acct-1", "plan_type": "plus"},
        },
        {**ACCOUNT_ROW, "name": "kimi-person.json", "provider": "kimi"},
        {**ACCOUNT_ROW, "name": "ag-person.json", "provider": "antigravity"},
    ]
    accounts_gateway.api_call_answer = (
        200,
        {
            "status_code": 200,
            "body": '{"models": {"m": {"quotaInfo": {"remainingFraction": 0.5}}}}',
        },
    )

    for name in ("codex-person.json", "kimi-person.json", "ag-person.json"):
        accounts_client.post(SCAN_PATH, json={"name": name})

    codex, kimi, antigravity = _api_calls(accounts_gateway)
    assert codex["url"] == "https://chatgpt.com/backend-api/wham/usage"
    assert codex["header"]["ChatGPT-Account-Id"] == "acct-1"
    assert kimi["url"] == "https://api.kimi.com/coding/v1/usages"
    assert (antigravity["method"], antigravity["url"], antigravity["data"]) == (
        "POST",
        "https://daily-cloudcode-pa.googleapis.com/v1internal:fetchAvailableModels",
        "{}",
    )
    assert all(
        call["header"]["Authorization"] == "Bearer $TOKEN$"
        for call in (codex, kimi, antigravity)
    )


def test_an_xai_login_has_no_refresh(accounts_client, accounts_gateway):
    accounts_gateway.files = [
        {**ACCOUNT_ROW, "name": "xai-person.json", "provider": "xai"}
    ]

    answer = accounts_client.post(SCAN_PATH, json={"name": "xai-person.json"})

    assert answer.status_code == 400
    assert answer.json()["detail"] == {
        "code": "quota_read_unsupported",
        "params": {"provider": "xai"},
    }
    assert _api_calls(accounts_gateway) == []
    listed = accounts_client.get("/api/hub/ai/gateway/account").json()["accounts"]
    assert listed[0]["has_quota_read"] is False


def test_devins_windows_come_from_a_refresh_of_the_account(
    accounts_client, accounts_gateway
):
    devin = {**ACCOUNT_ROW, "name": "devin-person.json", "provider": "devin"}
    accounts_gateway.files = [devin]
    accounts_gateway.refresh_answer = (
        200,
        {"status": "ok", "auth": {**devin, "quota": DEVIN_QUOTA}},
    )

    answer = accounts_client.post(SCAN_PATH, json={"name": "devin-person.json"})

    assert answer.status_code == 200
    (account,) = answer.json()["accounts"]
    assert account["has_quota_read"] is True
    assert [
        (window["name"], window["used_share"], window["resets_at"])
        for window in account["windows"]
    ] == [
        ("1d", 0.2, "2027-01-02T00:00:00Z"),
        ("7d", 0.65, "2027-01-04T00:00:00Z"),
    ]
    assert _api_calls(accounts_gateway) == []

    accounts_gateway.refresh_answer = (502, {"error": "refresh failed"})
    failed = accounts_client.post(SCAN_PATH, json={"name": "devin-person.json"})
    assert failed.json()["detail"] == {
        "code": "quota_read_failed",
        "params": {"status": 0},
    }


def test_a_failed_refresh_keeps_the_stored_read(accounts_client, accounts_gateway):
    accounts_gateway.files = [ACCOUNT_ROW]
    accounts_gateway.api_call_answer = (
        200,
        {"status_code": 200, "body": CLAUDE_USAGE_BODY},
    )
    accounts_client.post(SCAN_PATH, json={"name": "claude-person.json"})

    accounts_gateway.api_call_answer = (200, {"status_code": 429, "body": "slow down"})
    limited = accounts_client.post(SCAN_PATH, json={"name": "claude-person.json"})
    accounts_gateway.api_call_answer = (502, {"error": "request failed"})
    unreached = accounts_client.post(SCAN_PATH, json={"name": "claude-person.json"})
    accounts_gateway.api_call_answer = (
        200,
        {"status_code": 200, "body": '{"moved": 1}'},
    )
    unparsed = accounts_client.post(SCAN_PATH, json={"name": "claude-person.json"})

    assert (limited.status_code, limited.json()["detail"]) == (
        502,
        {"code": "quota_read_failed", "params": {"status": 429}},
    )
    assert unreached.json()["detail"] == {
        "code": "quota_read_failed",
        "params": {"status": 0},
    }
    assert (unparsed.status_code, unparsed.json()["detail"]) == (
        502,
        {"code": "quota_read_unparsed", "params": {}},
    )
    listed = accounts_client.get("/api/hub/ai/gateway/account").json()["accounts"]
    assert [window["used_share"] for window in listed[0]["windows"]] == [0.12, 0.25]


def test_a_refresh_of_an_account_the_gateway_lacks_is_404(accounts_client):
    answer = accounts_client.post(SCAN_PATH, json={"name": "gone.json"})

    assert answer.status_code == 404
    assert answer.json()["detail"]["code"] == "unknown_account"


def test_removing_an_account_removes_its_stored_read(
    accounts_client, accounts_gateway, tmp_path
):
    accounts_gateway.files = [ACCOUNT_ROW]
    accounts_gateway.api_call_answer = (
        200,
        {"status_code": 200, "body": CLAUDE_USAGE_BODY},
    )
    accounts_client.post(SCAN_PATH, json={"name": "claude-person.json"})
    stored = tmp_path / "state/cliproxyapi/account_quota.json"
    assert "claude-person.json" in stored.read_text()

    accounts_client.post(
        "/api/hub/ai/gateway/account/remove", json={"name": "claude-person.json"}
    )

    assert json.loads(stored.read_text()) == {"accounts": {}}


def test_pause_and_resume_patch_the_accounts_status(accounts_client, accounts_gateway):
    accounts_gateway.files = [dict(ACCOUNT_ROW)]

    paused = accounts_client.post(
        "/api/hub/ai/gateway/account/disable", json={"name": "claude-person.json"}
    )
    resumed = accounts_client.post(
        "/api/hub/ai/gateway/account/enable", json={"name": "claude-person.json"}
    )

    patches = [call[3] for call in accounts_gateway.calls if call[0] == "PATCH"]
    assert patches == [
        {"name": "claude-person.json", "disabled": True},
        {"name": "claude-person.json", "disabled": False},
    ]
    assert paused.json()["accounts"][0]["is_disabled"] is True
    assert resumed.json()["accounts"][0]["is_disabled"] is False
    missing = accounts_client.post(
        "/api/hub/ai/gateway/account/disable", json={"name": "gone.json"}
    )
    assert missing.status_code == 404
    assert missing.json()["detail"]["code"] == "unknown_account"


def test_an_account_row_carries_its_signals_limit_plan_and_end(
    accounts_client, accounts_gateway
):
    accounts_gateway.files = [
        {
            **ACCOUNT_ROW,
            "name": "codex-person.json",
            "provider": "codex",
            "unavailable": True,
            "next_retry_after": "2026-11-26T09:30:00.5Z",
            "id_token": {
                "plan_type": "pro",
                "chatgpt_subscription_active_until": "2026-12-01T00:00:00Z",
            },
            "quota": {
                "observed_at": "2026-11-26T08:00:00Z",
                "signals": {
                    "X-Codex-Primary-Used-Percent": "80",
                    "X-Codex-Primary-Window-Minutes": "300",
                },
            },
        }
    ]

    (account,) = accounts_client.get("/api/hub/ai/gateway/account").json()["accounts"]

    assert account["next_retry_after"] == "2026-11-26T09:30:00Z"
    assert (account["plan"], account["subscription_ends_at"]) == (
        "pro",
        "2026-12-01T00:00:00Z",
    )
    assert account["windows"] == [
        {
            "name": "5h",
            "used_share": 0.8,
            "resets_at": "",
            "seen_at": "2026-11-26T08:00:00Z",
            "origin": "signal",
        }
    ]


def test_signing_in_never_makes_the_gateway_stale(monkeypatch, tmp_path):
    """Accounts are state: an auth file appearing is not a configuration change.

    The auth directory is one stable string in the YAML, so what the apply
    fingerprinted stays true however many accounts sign in afterwards.
    """
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    monkeypatch.setattr(CliproxyApiConfigApplier, "is_installed", True)
    applier = CliproxyApiConfigApplier()
    rendered, _ = applier._render()
    from neutrino_hub.modules.cliproxyapi.ops import (
        ensure_auth_dir,
        write_served_fingerprint,
    )

    write_served_fingerprint(rendered)
    assert applier.is_serving_stale is False
    auth_dir = ensure_auth_dir()
    (auth_dir / "claude-person.json").write_text('{"type":"claude"}')
    (auth_dir / "codex-person.json").write_text('{"type":"codex"}')
    assert applier.is_serving_stale is False


def test_the_auth_directory_is_private(monkeypatch, tmp_path):
    """Token files are readable by root alone, from the moment the dir exists."""
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    from neutrino_hub.modules.cliproxyapi.ops import ensure_auth_dir

    auth_dir = ensure_auth_dir()
    assert auth_dir.is_dir()
    assert auth_dir.stat().st_mode & 0o777 == 0o700


# --- usage and the journal: shapes, filters, and refusals ---


# One moment for the seeded rows and the store's clock alike, so a run
# that crosses an hour or a day boundary still lands its row in the last
# bucket.
NOW = datetime.now(timezone.utc)


class FrozenDatetime(datetime):
    """The store's clock, stopped at NOW."""

    @classmethod
    def now(cls, tz=None):
        return NOW if tz is None else NOW.astimezone(tz)


# One signed-in account, as GET /v8/management/credentials reports it, trimmed
# to what the usage answer reads.
USAGE_ACCOUNT_ROW = {
    "name": "claude-person.json",
    # A runtime diagnostic label the gateway derives, not a credential.
    "auth_index": "a14afd0dfcb7d3e3",  # scan: allow
    "provider": "claude",
    "label": "person@example.com",
    "email": "person@example.com",
    "account_type": "oauth",
    "status": "active",
    "success": 12,
    "failed": 1,
}


class StubAuthFiles:
    """The management API's auth-file list, empty until a test signs one in.

    Attributes:
        files: What the credentials route lists.
    """

    def __init__(self):
        self.files = []

    def request(self, method, url, **kwargs):
        return _UsageAnswer({"files": self.files})


class _UsageAnswer:
    status_code = 200
    is_success = True

    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


class StubClientRegistry:
    """Serves one client that holds gateway key ``k1``."""

    def all(self):
        return [Client(id="c1", name="laptop", ai_key_id="k1")]


@pytest.fixture
def usage_gateway(monkeypatch):
    """A stubbed auth-file list, with the panel pointed at it."""
    stub = StubAuthFiles()
    monkeypatch.setattr(accounts_module.httpx, "request", stub.request)
    monkeypatch.setattr(
        cliproxyapi_router, "resolve_management_key", lambda: "probe-management-key"
    )
    return stub


@pytest.fixture
def usage_client(monkeypatch, tmp_path, usage_gateway):
    monkeypatch.setattr(usage_store_module, "datetime", FrozenDatetime)
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    del usage_gateway
    monkeypatch.setattr(cliproxyapi_router, "ClientRegistry", StubClientRegistry)
    app = FastAPI()
    app.include_router(cliproxyapi_router.router)
    app.include_router(ai_router.router)
    app.dependency_overrides[require_session] = lambda: None
    with TestClient(app) as test_client:
        yield test_client


def seed_usage(provider_id: str = "p1") -> None:
    """One success on key k1 through one provider, as of right now."""
    CliproxyApiUsageStore().ingest(
        [
            {
                "timestamp": NOW.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
                "api_key": "client-key-one",
                "source": "sk-upstream",
                "failed": False,
                "token_breakdown": {
                    "input": {
                        "total_tokens": 100,
                        "cache_read_tokens": 20,
                        "cache_write_tokens": 5,
                    },
                    "output": {"total_tokens": 10},
                },
            }
        ],
        key_ids={"client-key-one": "k1"},
        key_names={"k1": "laptop key"},
        provider_ids={"sk-upstream": provider_id},
    )


def seed_account_usage() -> None:
    """One success on key k1 through the signed-in account, as of right now."""
    CliproxyApiUsageStore().ingest(
        [
            {
                "timestamp": NOW.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
                "api_key": "client-key-one",
                "source": "person@example.com",
                "auth_index": USAGE_ACCOUNT_ROW["auth_index"],
                "failed": False,
                "token_breakdown": {
                    "input": {"total_tokens": 40, "cache_read_tokens": 0},
                    "output": {"total_tokens": 5},
                },
            }
        ],
        key_ids={"client-key-one": "k1"},
        key_names={"k1": "laptop key"},
        provider_ids={},
        account_ids={USAGE_ACCOUNT_ROW["auth_index"]: USAGE_ACCOUNT_ROW["name"]},
    )


def stored_provider(client) -> str:
    token_id = (
        SecretVault().add(kind="token", name="key", secret={"value": "sk-upstream"}).id
    )
    view = client.post(
        "/api/hub/ai/provider/add",
        json={
            "name": "Relay",
            "kind": "custom",
            "base_url": "u",
            "secret_id": token_id,
        },
    ).json()
    return view["id"]


def test_an_empty_store_answers_zeros_in_shape(usage_client):
    answer = usage_client.get("/api/hub/ai/gateway/usage?range=day")
    assert answer.status_code == 200
    body = answer.json()
    assert body["range"] == "day"
    assert body["generated_at"].endswith("Z")
    assert body["rates"] == {"rpm": 0.0, "tpm": 0.0}
    assert body["totals"]["requests"] == 0
    assert len(body["series"]) == 24
    assert body["series"][0]["bucket"].endswith(":00:00Z")
    assert body["keys"] == []
    assert body["providers"] == []


@pytest.mark.parametrize("held, shown", [(None, None), (6.67, 6.67)])
def test_the_usage_carries_the_exchange_rate(usage_client, monkeypatch, held, shown):
    rate = held and {"fetched_at": "2026-12-31T08:00:00Z", "cny_per_usd": held}
    monkeypatch.setattr(cliproxyapi_router, "read_exchange_rate", lambda: rate)

    answer = usage_client.get("/api/hub/ai/gateway/usage?range=day").json()

    assert answer["cny_per_usd"] == shown


def test_usage_lands_on_keys_devices_and_providers(usage_client):
    provider_id = stored_provider(usage_client)
    seed_usage(provider_id)
    body = usage_client.get("/api/hub/ai/gateway/usage?range=week").json()
    assert body["totals"]["requests"] == 1
    assert body["totals"]["input_tokens"] == 100
    assert body["totals"]["cache_read_tokens"] == 20
    assert body["totals"]["cache_write_tokens"] == 5
    assert body["series"][-1]["requests"] == 1
    key = body["keys"][0]
    assert key["key_id"] == "k1"
    assert key["name"] == "laptop key"
    assert key["client_name"] == "laptop"
    assert key["first_seen_at"].endswith("Z")
    providers = {entry["provider_id"]: entry for entry in body["providers"]}
    assert set(providers) == {provider_id}
    row = providers[provider_id]
    assert row["name"] == "Relay"
    assert row["kind"] == "custom"
    assert row["requests"] == 1
    assert len(row["health"]) == 5
    assert row["health"][-1]["requests"] == 1


def test_an_account_gets_a_row_of_its_own_after_the_providers(
    usage_client, usage_gateway
):
    """Usage an account served is a row, not a hole in the totals."""
    usage_gateway.files = [USAGE_ACCOUNT_ROW]
    provider_id = stored_provider(usage_client)
    seed_usage(provider_id)
    seed_account_usage()

    body = usage_client.get("/api/hub/ai/gateway/usage?range=week").json()
    assert [row["provider_id"] for row in body["providers"]] == [
        provider_id,
        "claude-person.json",
    ]
    provider, account = body["providers"]
    assert provider["is_account"] is False
    assert provider["name"] == "Relay"
    assert provider["requests"] == 1

    assert account["is_account"] is True
    assert account["name"] == "person@example.com"
    assert account["kind"] == "claude"
    assert account["requests"] == 1
    assert account["input_tokens"] == 40
    assert account["health"][-1]["requests"] == 1
    assert body["totals"]["requests"] == 2


def test_an_account_the_gateway_dropped_keeps_its_cells_and_loses_its_row(
    usage_client, usage_gateway
):
    """Signing out is the deleted-provider behavior: stored, no longer served."""
    seed_account_usage()
    usage_gateway.files = []

    body = usage_client.get("/api/hub/ai/gateway/usage?range=week").json()
    assert body["providers"] == []
    assert body["totals"]["requests"] == 1


def test_the_key_filter_narrows_and_an_unknown_key_is_a_404(usage_client):
    seed_usage()
    narrowed = usage_client.get("/api/hub/ai/gateway/usage?range=day&key_id=k1")
    assert narrowed.status_code == 200
    body = narrowed.json()
    assert body["totals"]["requests"] == 1
    assert body["rates"]["rpm"] > 0
    # The filter never shrinks the key list: the filter itself is built from it.
    assert [key["key_id"] for key in body["keys"]] == ["k1"]

    unknown = usage_client.get("/api/hub/ai/gateway/usage?range=day&key_id=nope")
    assert unknown.status_code == 404
    assert unknown.json()["detail"] == {
        "code": "unknown_key",
        "params": {"key": "nope"},
    }


def test_an_unknown_range_is_a_coded_400(usage_client):
    answer = usage_client.get("/api/hub/ai/gateway/usage?range=fortnight")
    assert answer.status_code == 400
    assert answer.json()["detail"] == {
        "code": "invalid_range",
        "params": {"range": "fortnight"},
    }


def test_the_journal_returns_lines_most_recent_last(usage_client, monkeypatch):
    asked = {}

    def fake_journal(self, name, *, line_count):
        asked["name"] = name
        asked["line_count"] = line_count
        return "older line\nnewer line\n"

    monkeypatch.setattr(SystemdServiceController, "journal", fake_journal)
    answer = usage_client.get("/api/hub/ai/gateway/journal?lines=7")
    assert answer.status_code == 200
    assert answer.json() == {"lines": ["older line", "newer line"]}
    assert asked == {"name": "cliproxyapi", "line_count": 7}


def test_the_status_carries_the_day_counters(usage_client, monkeypatch):
    seed_usage()
    monkeypatch.setattr(
        SystemdServiceController,
        "status",
        lambda self, name: type("S", (), {"is_active": False})(),
    )
    body = usage_client.get("/api/hub/ai/gateway").json()
    assert body["requests_today"] == 1
    assert body["tokens_today"] == 110


def test_a_device_keys_usage_row_names_its_device(usage_client, monkeypatch):
    from neutrino_hub.modules.cliproxyapi.config import CliproxyApiClientKey
    from neutrino_hub.modules.cliproxyapi.ops import load_config, save_config

    config = load_config()
    key = CliproxyApiClientKey.generated("device/box")
    key.id = "k1"
    config.device_keys["dev-1"] = key
    save_config(config)
    monkeypatch.setattr(cliproxyapi_router, "DeviceRegistry", StubDeviceRegistry)
    seed_usage()

    (row,) = usage_client.get("/api/hub/ai/gateway/usage?range=day").json()["keys"]

    assert row["device_name"] == "box"
    assert (
        usage_client.get("/api/hub/ai/gateway/usage?range=day&key_id=k1").status_code
        == 200
    )


class StubDeviceRegistry:
    def get(self, device_id):
        class Device:
            name = "box"

        return Device() if device_id == "dev-1" else None


def seed_priced_usage(provider_id: str) -> None:
    """Two requests on key k1, one priced through a DeepSeek provider and one with no price."""
    from neutrino_hub.modules.ai.model_prices import AiPriceTable, AiRecordPricer
    from neutrino_hub.modules.ai.registry import AiProviderRegistry
    from neutrino_hub.modules.ai.vendors import load_vendors, vendor_endpoints

    def priced(model: str) -> dict:
        return {
            "timestamp": NOW.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
            "api_key": "client-key-one",
            "source": "sk-upstream",
            "model": model,
            "alias": "",
            "failed": False,
            "token_breakdown": {
                "schema_version": 2,
                "quality": "complete",
                "input": {
                    "total_tokens": 1000,
                    "uncached_tokens": 400,
                    "cache_read_tokens": 600,
                    "cache_write_tokens": 0,
                },
                "output": {"total_tokens": 50},
            },
        }

    CliproxyApiUsageStore().ingest(
        [priced("deepseek-v4-pro"), priced("not-priced")],
        key_ids={"client-key-one": "k1"},
        key_names={"k1": "laptop key"},
        provider_ids={"sk-upstream": provider_id},
        pricer=AiRecordPricer(
            table=AiPriceTable(
                {
                    "deepseek": {
                        "deepseek-v4-pro": {
                            "input": 0.28,
                            "output": 1.1,
                            "cache_read": 0.028,
                        }
                    }
                }
            ),
            set_prices={},
            providers={
                record.id: record for record in AiProviderRegistry().list_records()
            },
            accounts={},
            endpoints=vendor_endpoints(load_vendors()),
        ),
    )


def test_usage_carries_a_models_table_and_cost_on_every_counter_set(usage_client):
    token_id = (
        SecretVault().add(kind="token", name="key", secret={"value": "sk-upstream"}).id
    )
    provider_id = usage_client.post(
        "/api/hub/ai/provider/add",
        json={
            "name": "DeepSeek",
            "kind": "custom",
            "base_url": "https://api.deepseek.com",
            "secret_id": token_id,
        },
    ).json()["id"]
    seed_priced_usage(provider_id)

    body = usage_client.get("/api/hub/ai/gateway/usage?range=month").json()

    assert body["totals"]["cost"] == {"USD": 184}
    assert body["totals"]["unpriced_requests"] == 1
    assert body["keys"][0]["cost"] == {"USD": 184}
    assert body["providers"][0]["cost"] == {"USD": 184}
    assert body["series"][-1]["cost"] == {"USD": 184}
    models = {row["model"]: row for row in body["models"]}
    assert set(models) == {"deepseek-v4-pro", "not-priced"}
    assert models["deepseek-v4-pro"]["cost"] == {"USD": 184}
    assert models["deepseek-v4-pro"]["api_value"] == {}
    assert models["not-priced"]["cost"] == {}
    assert models["not-priced"]["unpriced_requests"] == 1


def test_the_days_before_the_model_field_are_a_model_unknown_row(usage_client):
    seed_usage()

    (row,) = usage_client.get("/api/hub/ai/gateway/usage?range=day").json()["models"]

    assert row["model"] == ""
    assert row["requests"] == 1
    assert row["cost"] == {}


def test_the_status_carries_todays_cost_and_api_value(usage_client, monkeypatch):
    token_id = (
        SecretVault().add(kind="token", name="key", secret={"value": "sk-upstream"}).id
    )
    provider_id = usage_client.post(
        "/api/hub/ai/provider/add",
        json={
            "name": "DeepSeek",
            "kind": "custom",
            "base_url": "https://api.deepseek.com/",
            "secret_id": token_id,
        },
    ).json()["id"]
    seed_priced_usage(provider_id)
    monkeypatch.setattr(
        SystemdServiceController,
        "status",
        lambda self, name: type("S", (), {"is_active": False})(),
    )

    body = usage_client.get("/api/hub/ai/gateway").json()

    assert body["cost_today"] == {"USD": 184}
    assert body["api_value_today"] == {}
    assert body["requests_today"] == 2


def test_the_hub_s_own_key_is_marked_among_the_keys(usage_client, monkeypatch):
    """The AI page's tests are counted under it."""
    seed_usage()
    key = SimpleNamespace(id="k1")
    config = cliproxyapi_router.load_config()
    config.hub_key = key
    monkeypatch.setattr(cliproxyapi_router, "load_config", lambda: config)
    body = usage_client.get("/api/hub/ai/gateway/usage?range=day&key_id=k1").json()
    assert [(row["key_id"], row["is_hub"]) for row in body["keys"]] == [("k1", True)]
