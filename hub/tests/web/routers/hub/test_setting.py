"""The Settings page: the panel's port, its name, backup and restore, About.

Moving the port: the process serving the request is the one being restarted,
so the write happens first and the restart is queued behind the response.
Moving the agent port hands every online agent and client its state first,
then the converge step runs and the panel restarts; the settings count the
peers with a binding and no live session, which a move loses.
The port also names the session cookie, so a hub on another port of the
same host cannot be signed in to with this one's. The hub's name is written
with the rest of the settings and lands in the identity file. Restore runs as root, so an archive is hostile input: what
these pin is that the destination is checked after the path resolves, and
that a refused restore is one that changed nothing. About answers one
version per carried component.
"""

import asyncio
import base64
import hashlib
import io
import json
import os
import stat
import subprocess
import sys
import tarfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from hypothesis import given, settings, strategies
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.testclient import TestClient

import neutrino_hub.utils.json_file
from neutrino_hub.exceptions import (
    AgentOfflineError,
    DownloadFailedError,
    DownloadStoppedError,
    NetworkApplyError,
    VaultLockedError,
)
from neutrino_hub.modules.clients.registry import ClientRegistry
from neutrino_hub.modules.devices.registry import DeviceRegistry
from neutrino_hub import edition
from neutrino_hub.modules.ai.constants import AI_PROVIDERS_PATH
from neutrino_hub.modules.ai.registry import AiProviderRegistry
from neutrino_hub.modules.cliproxyapi.constants import CLIPROXYAPI_VERSION
from neutrino_hub.modules.credentials.vault import SecretVault
from neutrino_hub.web import auth as web_auth
from neutrino_hub.web import channel_state, identity
from neutrino_hub.web.auth import SessionStore, hash_password
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.identity import ensure_hub_identity
from neutrino_hub.web.models import HubUpdateRequest
from neutrino_hub.web.panel_port import read_panel_port
from neutrino_hub.web.routers.hub import auth as auth_router
from neutrino_hub.modules.transport import ops as transport_ops
from neutrino_hub.web.routers.hub import setting as settings_router
from neutrino_hub.web.routers.hub.setting import _checked_member, _renamed_member
from neutrino_hub.web.task_stream import TaskStreamRegistry
from tests.conftest import FakeChannelSessions

AI_GOLDEN_DIR = Path(__file__).resolve().parents[3] / "modules/ai/golden"

# --- the port: the write happens first and the restart is queued behind ---


class RecordingSessions(FakeChannelSessions):
    """Live sessions that write each push into the one list of what happened."""

    def __init__(self, happened: list):
        super().__init__()
        self._happened = happened

    def push_state_from_thread(self, key, document, timeout=5.0) -> None:
        super().push_state_from_thread(key, document, timeout)
        self._happened.append(("push", key, document["urls"]))


class HeldPorts:
    """The box's listening ports as the route reads them, and the reads."""

    def __init__(self):
        self.held: set = set()
        self.reads = 0

    def ports(self, *, ignoring: str = "") -> set:
        self.reads += 1
        return set(self.held)


class PortRuntime:
    """The settings the panel keeps in memory, its live sessions, the box's
    listening ports, and a converge step that writes when it ran into the
    list of what happened."""

    def __init__(self, happened: list):
        self.settings = {"listen_port": 8080}
        self.agent_sessions = RecordingSessions(happened)
        self.client_sessions = RecordingSessions(happened)
        self.listening_ports = HeldPorts()
        self.converge_failure = None
        self._happened = happened

    def converge_network_blocking(self, only=None) -> list:
        self._happened.append("converge")
        if self.converge_failure is not None:
            raise self.converge_failure
        return []


def composed_state(runtime, key) -> dict:
    """A state naming the agent port the runtime holds at the push."""
    port = runtime.settings.get("agent_listen_port", 8443)
    return {"hash": key, "urls": [f"tcp://192.168.100.1:{port}"]}


@pytest.fixture
def port_client(monkeypatch, tmp_path):
    stored: dict = {"listen_port": 8080}
    restarts: list = []
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(settings_router, "read_config", lambda name: dict(stored))
    monkeypatch.setattr(settings_router, "hub_name", lambda: "gateway")
    monkeypatch.setattr(
        settings_router, "write_config", lambda name, data: stored.update(data)
    )
    monkeypatch.setattr(
        settings_router, "_restart_panel", lambda: restarts.append("restarted")
    )
    monkeypatch.setattr(channel_state, "agent_state", composed_state)
    monkeypatch.setattr(channel_state, "client_state", composed_state)
    runtime = PortRuntime(restarts)
    app = FastAPI()
    app.include_router(settings_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as opened:
        yield opened, runtime, stored, restarts


def test_the_port_is_read_back(port_client):
    opened, _, _, _ = port_client

    assert opened.get("/api/hub/setting").json()["listen_port"] == 8080


def test_a_new_port_is_written_and_the_panel_moves_to_it(port_client):
    opened, runtime, stored, restarts = port_client

    response = opened.post("/api/hub/setting/set", json={"listen_port": 9443})

    assert response.status_code == 200
    assert response.json()["listen_port"] == 9443
    assert stored["listen_port"] == 9443
    assert runtime.settings["listen_port"] == 9443
    assert read_panel_port() == 9443
    assert restarts == ["restarted"]


def test_the_port_it_is_already_on_restarts_nothing(port_client):
    """Saving a form nobody changed must not drop the connection it was
    saved over."""
    opened, _, _, restarts = port_client

    opened.post("/api/hub/setting/set", json={"listen_port": 8080})

    assert restarts == []


@pytest.mark.parametrize("port", [0, -1, 65536, 100000])
def test_a_port_no_listener_can_take_is_refused(port_client, port):
    opened, _, stored, restarts = port_client

    response = opened.post("/api/hub/setting/set", json={"listen_port": port})

    assert response.status_code == 400
    assert stored["listen_port"] == 8080
    assert restarts == []


def test_the_https_port_is_read_back_with_its_default(port_client):
    opened, _, _, _ = port_client

    assert opened.get("/api/hub/setting").json()["https_listen_port"] == 443


def test_a_new_https_port_is_written_and_the_panel_moves_to_it(port_client):
    opened, runtime, stored, restarts = port_client

    response = opened.post(
        "/api/hub/setting/set", json={"listen_port": 8080, "https_listen_port": 8444}
    )

    assert response.json()["https_listen_port"] == 8444
    assert stored["https_listen_port"] == 8444
    assert runtime.settings["https_listen_port"] == 8444
    assert restarts == ["restarted"]


def test_a_body_without_the_https_port_keeps_it(port_client):
    opened, runtime, stored, _ = port_client
    runtime.settings["https_listen_port"] = 8444
    stored["https_listen_port"] = 8444

    response = opened.post("/api/hub/setting/set", json={"listen_port": 9080})

    assert response.json()["https_listen_port"] == 8444
    assert stored["https_listen_port"] == 8444


@pytest.mark.parametrize(
    "body, value",
    [
        ({"listen_port": 8080, "https_listen_port": 8080}, 8080),
        ({"listen_port": 8443, "https_listen_port": 443}, 8443),
        ({"listen_port": 8080, "https_listen_port": 8443}, 8443),
    ],
)
def test_a_port_another_listener_holds_is_refused_by_code(port_client, body, value):
    opened, _, stored, restarts = port_client

    response = opened.post("/api/hub/setting/set", json=body)

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "port_already_in_use",
        "params": {"value": value},
    }
    assert stored == {"listen_port": 8080}
    assert restarts == []


def test_an_https_port_no_listener_can_take_is_refused(port_client):
    opened, _, _, restarts = port_client

    response = opened.post(
        "/api/hub/setting/set", json={"listen_port": 8080, "https_listen_port": 0}
    )

    assert response.json()["detail"]["code"] == "port_out_of_range"
    assert restarts == []


# --- the agent port: every online peer is pushed its state before the move ---


def test_the_agent_port_is_read_back_with_its_default(port_client):
    opened, _, _, _ = port_client

    assert opened.get("/api/hub/setting").json()["agent_listen_port"] == 8443


def test_an_agent_port_change_pushes_every_online_peer_before_the_restart(
    port_client,
):
    opened, runtime, stored, happened = port_client
    runtime.agent_sessions.online = {"device-one"}
    runtime.client_sessions.online = {"client-one"}

    response = opened.post(
        "/api/hub/setting/set", json={"listen_port": 8080, "agent_listen_port": 9443}
    )

    assert response.status_code == 200
    assert response.json()["agent_listen_port"] == 9443
    assert stored["agent_listen_port"] == 9443
    assert runtime.settings["agent_listen_port"] == 9443
    new_urls = ["tcp://192.168.100.1:9443"]
    assert happened == [
        ("push", "device-one", new_urls),
        ("push", "client-one", new_urls),
        "converge",
    ]


def test_a_peer_that_cannot_take_its_state_holds_up_no_move(port_client):
    opened, runtime, _, happened = port_client
    runtime.agent_sessions.online = {"device-one"}
    runtime.client_sessions.online = {"client-one"}

    def gone(key, document, timeout=5.0):
        raise AgentOfflineError(key)

    runtime.agent_sessions.push_state_from_thread = gone

    opened.post(
        "/api/hub/setting/set", json={"listen_port": 8080, "agent_listen_port": 9443}
    )

    assert happened == [
        ("push", "client-one", ["tcp://192.168.100.1:9443"]),
        "converge",
    ]


def test_a_failed_converge_step_still_restarts_on_the_new_agent_port(port_client):
    opened, runtime, stored, happened = port_client
    runtime.converge_failure = NetworkApplyError("nft refused", [])

    response = opened.post(
        "/api/hub/setting/set", json={"listen_port": 8080, "agent_listen_port": 9443}
    )

    assert response.status_code == 200
    assert stored["agent_listen_port"] == 9443
    assert happened == ["converge"]


def test_the_agent_port_it_is_already_on_moves_nothing(port_client):
    opened, runtime, _, happened = port_client
    runtime.agent_sessions.online = {"device-one"}

    opened.post(
        "/api/hub/setting/set", json={"listen_port": 8080, "agent_listen_port": 8443}
    )

    assert happened == []


def test_a_panel_port_change_pushes_no_peer(port_client):
    opened, runtime, _, happened = port_client
    runtime.agent_sessions.online = {"device-one"}

    opened.post("/api/hub/setting/set", json={"listen_port": 9080})

    assert happened == ["restarted"]


@pytest.mark.parametrize(
    "body, value",
    [
        ({"listen_port": 8080, "agent_listen_port": 8080}, 8080),
        ({"listen_port": 8080, "agent_listen_port": 443}, 443),
        (
            {"listen_port": 8080, "https_listen_port": 8444, "agent_listen_port": 8444},
            8444,
        ),
    ],
)
def test_an_agent_port_a_panel_port_holds_is_refused_by_code(port_client, body, value):
    opened, runtime, stored, happened = port_client

    response = opened.post("/api/hub/setting/set", json=body)

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "port_already_in_use",
        "params": {"value": value},
    }
    assert stored == {"listen_port": 8080}
    assert "agent_listen_port" not in runtime.settings
    assert happened == []


@pytest.mark.parametrize(
    "body, value",
    [
        ({"listen_port": 8080, "agent_listen_port": 18443}, 18443),
        ({"listen_port": 8080, "agent_listen_port": 18444}, 18444),
        ({"listen_port": 18443}, 18443),
        ({"listen_port": 8080, "https_listen_port": 18444}, 18444),
        ({"listen_port": 8080, "agent_listen_port": 18447}, 18447),
        ({"listen_port": 18448}, 18448),
        ({"listen_port": 19000}, 19000),
        ({"listen_port": 8080, "agent_listen_port": 19099}, 19099),
    ],
)
def test_a_port_of_a_frp_loopback_listener_is_refused_open_or_not(
    port_client, body, value
):
    opened, _, stored, happened = port_client

    response = opened.post("/api/hub/setting/set", json=body)

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "port_already_in_use",
        "params": {"value": value},
    }
    assert stored == {"listen_port": 8080}
    assert happened == []


@pytest.mark.parametrize("port", [0, 65536])
def test_an_agent_port_no_listener_can_take_is_refused_by_code(port_client, port):
    opened, _, stored, happened = port_client

    response = opened.post(
        "/api/hub/setting/set", json={"listen_port": 8080, "agent_listen_port": port}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "port_out_of_range",
        "params": {"minimum": 1, "maximum": 65535, "value": port},
    }
    assert stored == {"listen_port": 8080}
    assert happened == []


@pytest.mark.parametrize(
    "body, value",
    [
        ({"listen_port": 9080}, 9080),
        ({"listen_port": 8080, "https_listen_port": 8444}, 8444),
        ({"listen_port": 8080, "agent_listen_port": 9443}, 9443),
    ],
)
def test_a_new_port_another_program_listens_on_is_refused_by_code(
    port_client, body, value
):
    opened, runtime, stored, happened = port_client
    runtime.agent_sessions.online = {"device-one"}
    runtime.listening_ports.held = {22, value}

    response = opened.post("/api/hub/setting/set", json=body)

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "port_already_in_use",
        "params": {"value": value},
    }
    assert stored == {"listen_port": 8080}
    assert runtime.settings == {"listen_port": 8080}
    assert happened == []


def test_the_panels_own_ports_can_trade_places(port_client):
    opened, runtime, stored, happened = port_client
    runtime.listening_ports.held = {8080, 443, 8443}

    response = opened.post(
        "/api/hub/setting/set",
        json={"listen_port": 8443, "https_listen_port": 443, "agent_listen_port": 8080},
    )

    assert response.status_code == 200
    assert stored["listen_port"] == 8443
    assert stored["agent_listen_port"] == 8080
    assert happened == ["converge"]


def test_a_save_that_moves_no_port_reads_no_listening_port(port_client):
    opened, runtime, _, _ = port_client

    opened.post("/api/hub/setting/set", json={"listen_port": 8080, "theme": "light"})

    assert runtime.listening_ports.reads == 0


def test_the_settings_count_the_peers_with_a_binding_and_no_session(port_client):
    opened, runtime, _, _ = port_client
    clients = ClientRegistry()
    online_client = clients.create("online")
    offline_client = clients.create("offline")
    clients.create("never joined")
    for client_id in (online_client, offline_client):
        clients.issue_token(client_id)
    devices = DeviceRegistry()
    online_device = devices.create("online").id
    offline_device = devices.create("offline").id
    devices.create("no agent")
    for device_id in (online_device, offline_device):
        devices.issue_token(device_id)
    runtime.client_sessions.online = {online_client}
    runtime.agent_sessions.online = {online_device}

    settings = opened.get("/api/hub/setting").json()

    assert settings["offline_client_count"] == 1
    assert settings["offline_agent_count"] == 1


# --- the session cookie, named after the hub, on the auth and Settings routes ---

PANEL_PORT = 9443
PANEL_PASSWORD = "right"
HUB_ID = "a9cae9416662417c8f1e2d3c4b5a6978"  # scan: allow
HUB_COOKIE = "neutrino_session_a9cae9416662"


class CookieRuntime:
    """A panel on its own port, with a real session store behind it."""

    def __init__(self):
        self.settings = {"listen_port": PANEL_PORT, "session_ttl_hours": 1}
        self.sessions = SessionStore(
            password_hash=hash_password(PANEL_PASSWORD), session_ttl_hours=1
        )


@pytest.fixture
def hub_identity(monkeypatch, tmp_path):
    """A config directory whose identity file holds ``HUB_ID``."""
    monkeypatch.setattr(neutrino_hub.utils.json_file, "UTILS_CONFIG_DIR", tmp_path)
    (tmp_path / "web").mkdir(exist_ok=True)
    (tmp_path / "web" / "identity.json").write_text(
        json.dumps({"id": HUB_ID, "name": "argon"})
    )
    monkeypatch.setattr(
        web_auth, "WEB_LOGIN_LOCKOUT_STATE_PATH", tmp_path / "login_lockout.json"
    )
    return tmp_path


@pytest.fixture
def cookie_client(hub_identity):
    runtime = CookieRuntime()
    app = FastAPI()
    app.include_router(auth_router.router)

    @app.get("/api/hub/thing", dependencies=[Depends(require_session)])
    def read_thing():
        return {"read": True}

    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as opened:
        yield opened


def signed_in_token(opened) -> str:
    """Log in and hand back the token the cookie carries."""
    response = opened.post("/api/hub/auth/login", json={"password": PANEL_PASSWORD})
    assert response.json()["is_authenticated"] is True
    token = response.cookies[HUB_COOKIE]
    opened.cookies.clear()
    return token


def test_the_session_view_names_the_https_port(cookie_client):
    runtime = cookie_client.app.dependency_overrides[get_runtime]()
    runtime.settings["https_listen_port"] = 8444

    assert (
        cookie_client.get("/api/hub/auth/session").json()["https_listen_port"] == 8444
    )


def test_switching_https_ends_the_session_on_the_scheme_left(cookie_client):
    runtime = cookie_client.app.dependency_overrides[get_runtime]()
    token = runtime.sessions.login(PANEL_PASSWORD)
    request = SimpleNamespace(
        url=SimpleNamespace(scheme="https"),
        cookies={HUB_COOKIE: token},
    )
    response = Response()

    settings_router._end_session(runtime, request, response)

    assert runtime.sessions.is_valid(token) is False
    header = response.headers["set-cookie"]
    assert header.startswith(f"{HUB_COOKIE}=")
    assert "Max-Age=0" in header and "Secure" in header


def test_logout_clears_the_hub_cookie(cookie_client):
    token = signed_in_token(cookie_client)

    response = cookie_client.post(
        "/api/hub/auth/logout",
        headers={"cookie": f"{HUB_COOKIE}={token}"},
    )

    assert response.json()["is_authenticated"] is False
    assert HUB_COOKIE in response.headers["set-cookie"]
    assert (
        cookie_client.get(
            "/api/hub/thing",
            headers={"cookie": f"{HUB_COOKIE}={token}"},
        ).status_code
        == 401
    )


# --- the hub's name, written with the rest and kept in the identity file ---


class NameRuntime:
    """Just the settings dictionary the panel keeps in memory."""

    def __init__(self, settings: dict):
        self.settings = settings


@pytest.fixture
def name_client(monkeypatch, tmp_path):
    stored: dict = {"listen_port": 8080}
    restarts: list = []
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(identity.socket, "gethostname", lambda: "gateway")
    ensure_hub_identity()
    monkeypatch.setattr(settings_router, "read_config", lambda name: dict(stored))
    monkeypatch.setattr(
        settings_router, "write_config", lambda name, data: stored.update(data)
    )
    monkeypatch.setattr(
        settings_router, "_restart_panel", lambda: restarts.append("restarted")
    )
    runtime = NameRuntime(stored)
    app = FastAPI()
    app.include_router(settings_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as opened:
        yield opened, tmp_path, restarts


def identity_file(config_dir) -> dict:
    return json.loads((config_dir / "web" / "identity.json").read_text())


def test_the_settings_carry_the_name(name_client):
    opened, _, _ = name_client

    assert opened.get("/api/hub/setting").json()["hub_name"] == "gateway"


def test_a_new_name_is_written_and_nothing_restarts(name_client):
    opened, config_dir, restarts = name_client
    before = identity_file(config_dir)

    response = opened.post(
        "/api/hub/setting/set", json={"listen_port": 8080, "hub_name": "lab"}
    )

    assert response.status_code == 200
    assert response.json()["hub_name"] == "lab"
    assert identity_file(config_dir) == {"id": before["id"], "name": "lab"}
    assert restarts == []


def test_a_write_naming_no_hub_name_leaves_the_stored_one(name_client):
    opened, config_dir, _ = name_client
    opened.post("/api/hub/setting/set", json={"listen_port": 8080, "hub_name": "lab"})

    response = opened.post(
        "/api/hub/setting/set", json={"listen_port": 8080, "theme": "light"}
    )

    assert response.status_code == 200
    assert response.json()["hub_name"] == "lab"
    assert identity_file(config_dir)["name"] == "lab"


def test_a_blank_name_is_refused(name_client):
    opened, config_dir, _ = name_client

    response = opened.post(
        "/api/hub/setting/set", json={"listen_port": 8080, "hub_name": "  "}
    )

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "hub_name_required"
    assert identity_file(config_dir)["name"] == "gateway"


# --- About: one version per piece of software the hub carries ---


XRAY_OUTPUT = "Xray 25.8.3 (Xray, Penetrates Everything.) Custom\nA unified platform\n"


def about_payload(monkeypatch, xray_stdout: str = XRAY_OUTPUT) -> dict:
    """Read /about with xray's own output stubbed."""
    monkeypatch.setattr(
        settings_router,
        "run",
        lambda *args, **kwargs: SimpleNamespace(stdout=xray_stdout),
    )
    if edition.has_feature("proxy"):
        monkeypatch.setattr(
            "neutrino_hub.web.routers.hub.proxy.run",
            lambda *args, **kwargs: SimpleNamespace(stdout=xray_stdout),
        )
    app = FastAPI()
    app.include_router(settings_router.router)
    app.dependency_overrides[require_session] = lambda: None
    with TestClient(app) as client:
        response = client.get("/api/hub/setting/about")
    assert response.status_code == 200, response.text
    return response.json()


def test_every_carried_component_reports_a_version(monkeypatch):
    payload = about_payload(monkeypatch)

    carried = [
        "gateway_version",
        "cliproxyapi_version",
        "python_version",
        *(["xray_version", "geodata_version"] if edition.has_feature("proxy") else []),
    ]
    assert all(payload[field] != "" for field in carried)


def test_the_ai_gateway_reports_the_version_the_package_pins(monkeypatch):
    payload = about_payload(monkeypatch)

    assert payload["cliproxyapi_version"] == CLIPROXYAPI_VERSION


def test_the_interpreter_is_the_one_running_the_panel(monkeypatch):
    payload = about_payload(monkeypatch)

    assert payload["python_version"] == sys.version.split()[0]


@pytest.mark.feature("proxy")
def test_the_geodata_line_names_the_release_each_database_is(monkeypatch):
    """What the box loads, which on a box that has taken a newer release is
    not what the package carries."""
    from neutrino_hub.modules.xray.geodata import XrayGeodataState

    monkeypatch.setattr(
        "neutrino_hub.modules.xray.geodata.installed",
        lambda: XrayGeodataState(
            releases={"geoip.dat": "202609050329", "geosite.dat": "20260914091725"},
            source="release",
        ),
    )

    payload = about_payload(monkeypatch)

    assert payload["geodata_version"] == "geoip 202609050329 · geosite 20260914091725"


@pytest.mark.feature("proxy")
def test_xray_answers_with_its_first_line(monkeypatch):
    payload = about_payload(monkeypatch)

    assert payload["xray_version"] == XRAY_OUTPUT.splitlines()[0]


@pytest.mark.feature("proxy")
def test_an_absent_xray_binary_is_reported_not_blank(monkeypatch):
    payload = about_payload(monkeypatch, xray_stdout="")

    assert payload["xray_version"] == "not installed"


@pytest.mark.parametrize(
    "system, version",
    [("linux", "6.8.0-100-generic"), ("darwin", "15.3.1"), ("windows", "10.0.26100")],
)
def test_the_about_names_the_system_and_its_version(monkeypatch, system, version):
    monkeypatch.setattr(settings_router, "hub_os", lambda: system)
    monkeypatch.setattr(
        settings_router.platform, "release", lambda: "6.8.0-100-generic"
    )
    monkeypatch.setattr(
        settings_router.platform, "mac_ver", lambda: ("15.3.1", ("", "", ""), "arm64")
    )
    monkeypatch.setattr(settings_router.platform, "version", lambda: "10.0.26100")

    payload = about_payload(monkeypatch)

    assert payload["os"] == system
    assert payload["os_version"] == version
    assert payload["kernel"] == "6.8.0-100-generic"


@pytest.mark.parametrize(
    "asset, family",
    [
        ("neutrino-hub_{version}_amd64.deb", "deb"),
        ("neutrino-hub-{version}-1.x86_64.rpm", "rpm"),
        ("neutrino-hub-{version}-1-x86_64.pkg.tar.zst", "arch"),
        ("neutrino-hub-{version}-windows-amd64.msi", "msi"),
        ("neutrino-hub-{version}-macos-arm64.pkg", "pkg"),
        ("", ""),
    ],
)
def test_the_release_names_the_package_family_the_build_stamped(
    update_box, monkeypatch, asset, family
):
    opened, _, _ = update_box
    monkeypatch.setattr(settings_router, "HUB_PACKAGE_ASSET", asset)

    body = opened.get("/api/hub/setting/release").json()

    assert body["package_family"] == family


@pytest.mark.feature("proxy")
def test_the_hub_credits_every_component_it_carries(monkeypatch):
    """The binaries in the hub package, at the exact tag each was built from,
    and the geodata it ships; nothing a module installs on a machine."""
    from neutrino_hub.modules.cliproxyapi.constants import CLIPROXYAPI_VERSION
    from neutrino_hub.modules.easytier.constants import EASYTIER_VERSION
    from neutrino_hub.modules.cloudflare.constants import CLOUDFLARED_VERSION
    from neutrino_hub.modules.frp.constants import FRP_VERSION
    from neutrino_hub.modules.netbird.constants import NETBIRD_VERSION
    from neutrino_hub.modules.xray.constants import XRAY_VERSION

    monkeypatch.setattr(settings_router, "hub_os", lambda: "linux")
    credits = settings_router._acknowledgements()
    by_name = {credit.name: credit for credit in credits}

    assert [credit.name for credit in credits] == [
        "CLIProxyAPI",
        "NetBird",
        "EasyTier",
        "frp",
        "cloudflared",
        "Brotli",
        "Xray-core",
        "v2fly geoip",
        "v2fly domain-list-community",
    ]
    assert by_name["Xray-core"].version == XRAY_VERSION
    assert by_name["Xray-core"].corresponding_source.endswith(f"/tree/v{XRAY_VERSION}")
    assert by_name["CLIProxyAPI"].version == CLIPROXYAPI_VERSION
    assert by_name["NetBird"].version == NETBIRD_VERSION
    assert by_name["NetBird"].license == "BSD-3-Clause"
    assert by_name["EasyTier"].version == EASYTIER_VERSION
    assert by_name["EasyTier"].license == "LGPL-3.0"
    assert by_name["frp"].version == FRP_VERSION
    assert by_name["frp"].license == "Apache-2.0"
    assert by_name["frp"].corresponding_source == (
        f"https://github.com/fatedier/frp/tree/v{FRP_VERSION}"
    )
    assert by_name["cloudflared"].version == CLOUDFLARED_VERSION
    assert by_name["cloudflared"].corresponding_source == (
        f"https://github.com/cloudflare/cloudflared/tree/{CLOUDFLARED_VERSION}"
    )
    assert by_name["v2fly geoip"].corresponding_source.endswith(
        f"/tree/{by_name['v2fly geoip'].version}"
    )


@pytest.mark.parametrize("system", ["linux", "windows", "darwin"])
def test_the_about_card_credits_no_module_s_software(monkeypatch, system):
    """A module only installs its publisher's software, so neither a module
    nor cc-switch, which the client's package carries, is credited here."""
    from neutrino_hub.modules.devices.manifests import (
        load_module_manifests,
        load_tool_manifests,
    )

    monkeypatch.setattr(settings_router, "hub_os", lambda: system)
    credited = {credit.name.lower() for credit in settings_router._acknowledgements()}
    installed = {
        str(manifest["title"]).lower()
        for manifest in {**load_module_manifests(), **load_tool_manifests()}.values()
    }

    assert credited and not credited & installed


@pytest.mark.feature("proxy")
@pytest.mark.parametrize(
    "system, added",
    [
        ("darwin", ["tun2socks"]),
        ("windows", ["Wintun", "tun2socks"]),
    ],
)
def test_a_package_off_linux_credits_what_it_adds(monkeypatch, system, added):
    from neutrino_hub import HUB_CARRIED_VERSIONS

    monkeypatch.setattr(settings_router, "hub_os", lambda: system)
    names = [credit.name for credit in settings_router._acknowledgements()]
    tun2socks = next(
        credit
        for credit in settings_router._acknowledgements()
        if credit.name == "tun2socks"
    )

    assert [name for name in names if name in ("tun2socks", "Wintun")] == added
    assert tun2socks.version == HUB_CARRIED_VERSIONS.get("tun2socks", "")


def test_a_tree_without_the_proxy_credits_netbird_and_no_proxy(monkeypatch):
    monkeypatch.setattr(settings_router, "hub_os", lambda: "windows")
    monkeypatch.setattr(edition, "has_feature", lambda name: False)

    names = [credit.name for credit in settings_router._acknowledgements()]

    assert names == [
        "CLIProxyAPI",
        "NetBird",
        "EasyTier",
        "frp",
        "cloudflared",
        "Wintun",
        "Brotli",
    ]


def test_no_module_a_machine_installs_is_credited(monkeypatch):
    monkeypatch.setattr(settings_router, "hub_os", lambda: "linux")
    names = {credit.name for credit in settings_router._acknowledgements()}

    assert not names & {
        "Gitea",
        "VS Code",
        "code-server",
        "CloudCLI",
        "DeepSeek Harness",
    }


# --- backup and restore: what the archive carries, and what unpacking checks ---


PASSPHRASE = "correct horse battery"  # scan: allow
THIS_MACHINE = "machine-of-this-box"
SEALED_PASSWORD = "hunter2hunter2"  # scan: allow


def member(name: str, kind: bytes = tarfile.REGTYPE) -> tarfile.TarInfo:
    """One archive entry of a given name and type."""
    entry = tarfile.TarInfo(name)
    entry.type = kind
    entry.size = 0
    return entry


@pytest.mark.parametrize(
    "name",
    [
        "config",
        "config/",
        "config/xray/nodes.json",
        "config/credentials/vault.json",
        "config/sub/../still_inside.json",
    ],
)
def test_paths_inside_config_are_accepted(name):
    checked = _checked_member(_renamed_member(member(name)))
    assert checked.name.split("/")[0] == settings_router.UTILS_CONFIG_DIR.name


def test_the_archive_root_is_mapped_to_the_real_directory(monkeypatch, tmp_path):
    """An installed hub keeps config/ at /etc/neutrino/hub; the archive says config."""
    real = tmp_path / "hub"
    real.mkdir()
    monkeypatch.setattr(settings_router, "UTILS_CONFIG_DIR", real, raising=True)

    renamed = _renamed_member(member("config/xray/nodes.json"))

    assert renamed.name == "hub/xray/nodes.json"
    assert _checked_member(renamed).name == "hub/xray/nodes.json"


def test_a_member_outside_the_config_root_is_refused():
    with pytest.raises(HTTPException) as raised:
        _renamed_member(member("etc/passwd"))
    assert raised.value.status_code == 400


@pytest.mark.parametrize(
    "name",
    [
        "config/../../etc/passwd",
        "config/../../../root/.ssh/authorized_keys",
        "config/../.gitignore",
        "/etc/passwd",
        "../etc/passwd",
        "etc/passwd",
        "",
        "config/\x00",
    ],
)
def test_paths_that_would_land_outside_config_are_refused(name):
    with pytest.raises(HTTPException) as raised:
        _checked_member(_renamed_member(member(name)))
    assert raised.value.status_code == 400


# The parts a member's name is made of, the ones that move a path among them.
MEMBER_NAME_PARTS = ("config", "..", ".", "", "x", "etc", "\\", "/", "config\\..")


@settings(database=None, deadline=None, max_examples=300)
@given(
    name=strategies.lists(
        strategies.sampled_from(MEMBER_NAME_PARTS) | strategies.text(max_size=6),
        max_size=6,
    ).map("/".join),
    kind=strategies.sampled_from((tarfile.REGTYPE, tarfile.DIRTYPE, tarfile.SYMTYPE)),
)
def test_any_member_is_refused_or_lands_inside_config(name, kind):
    try:
        checked = _checked_member(_renamed_member(member(name, kind)))
    except HTTPException as error:
        assert error.status_code == 400
        return
    root = settings_router.UTILS_CONFIG_DIR.resolve()
    landed = (settings_router.UTILS_CONFIG_DIR.parent / checked.name).resolve()
    assert checked.isreg() or checked.isdir()
    assert landed == root or landed.is_relative_to(root)


@pytest.mark.parametrize(
    "kind",
    [
        tarfile.SYMTYPE,
        tarfile.LNKTYPE,
        tarfile.CHRTYPE,
        tarfile.BLKTYPE,
        tarfile.FIFOTYPE,
    ],
)
def test_only_files_and_directories_are_unpacked(kind):
    with pytest.raises(HTTPException) as raised:
        _checked_member(member("config/anything", kind))
    assert raised.value.status_code == 400


def test_a_directory_inside_config_is_accepted():
    root = settings_router.UTILS_CONFIG_DIR.name
    assert _checked_member(member(f"{root}/xray", tarfile.DIRTYPE)).isdir()


@pytest.fixture
def client(monkeypatch, tmp_path):
    """The Settings router over a config directory and state root of its own."""
    # Named like an installed box's directory, not like a checkout's, so the
    # archive-root mapping is what these tests exercise.
    config_dir = tmp_path / "hub"
    config_dir.mkdir()
    state_dir = tmp_path / "state"
    state_dir.mkdir()
    monkeypatch.setattr(
        neutrino_hub.utils.json_file, "UTILS_CONFIG_DIR", config_dir, raising=True
    )
    monkeypatch.setattr(settings_router, "UTILS_CONFIG_DIR", config_dir, raising=True)
    monkeypatch.setattr("neutrino_hub.utils.constants.UTILS_STATE_ROOT", state_dir)
    monkeypatch.setattr(
        settings_router,
        "WEB_RESTORE_LOCAL_AGENT_PATH",
        state_dir / "restore_local_agent",
    )
    monkeypatch.setattr(settings_router, "machine_id", lambda: THIS_MACHINE)
    app = FastAPI()
    app.include_router(settings_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[settings_router.get_runtime] = lambda: _FakeRuntime()
    with TestClient(app) as opened:
        yield opened, config_dir


class _FakeTasks:
    def start(self, *, label, source):
        source.aclose()
        return SimpleNamespace(id="restore-task")


class _FakeChannel:
    commands: list = []

    async def send_command(self, command, **fields):
        _FakeChannel.commands.append(command)
        return {}


class _FakeRuntime:
    def __init__(self):
        self.tasks = _FakeTasks()
        self.channel = _FakeChannel()


def seed_config(config_dir) -> str:
    """Initialize the vault and store one secret and one ordinary file."""
    (config_dir / "xray").mkdir()
    (config_dir / "xray" / "nodes.json").write_text(json.dumps({"nodes": []}))
    SecretVault().initialize(PASSPHRASE)
    record = SecretVault().add(
        kind="login", name="a password", secret={"password": SEALED_PASSWORD}
    )
    return record.id


def wipe_box(config_dir) -> None:
    """Leave the box with an empty ``config/`` and a locked vault."""
    for path in sorted(config_dir.rglob("*"), reverse=True):
        path.unlink() if path.is_file() else path.rmdir()
    state_key = config_dir.parent / "state" / "vault.key"
    state_key.unlink(missing_ok=True)


def download_backup(opened) -> bytes:
    """Ask for a backup and hand back the archive."""
    response = opened.post("/api/hub/setting/backup")
    assert response.status_code == 200
    return response.content


def archive_contents(archive_bytes: bytes) -> dict:
    """Every regular member's bytes, in archive order."""
    with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:gz") as archive:
        return {
            entry.name: archive.extractfile(entry).read()
            for entry in archive.getmembers()
            if entry.isreg()
        }


def repacked(contents: dict) -> bytes:
    """An archive built by hand, for the tests that forge or damage one."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for name, blob in contents.items():
            entry = tarfile.TarInfo(name)
            entry.size = len(blob)
            archive.addfile(entry, io.BytesIO(blob))
    return buffer.getvalue()


def upload_restore(opened, payload: bytes, passphrase: str, name="backup.tar.gz"):
    return opened.post(
        "/api/hub/setting/restore",
        files={"file": (name, payload, "application/gzip")},
        data={"vault_passphrase": passphrase},
    )


def test_a_backup_is_the_manifest_the_digests_and_the_plain_tree(client):
    opened, config_dir = client
    seed_config(config_dir)

    contents = archive_contents(download_backup(opened))
    names = list(contents)

    assert names[0] == "neutrino_backup.json"
    assert names[1] == "SHA256SUMS"
    assert json.loads(contents["neutrino_backup.json"]) == {
        "kind": "neutrino_config_backup",
        "version": 2,
        "hub_machine_id": THIS_MACHINE,
    }
    listed = {
        path: digest
        for digest, _, path in (
            line.partition("  ")
            for line in contents["SHA256SUMS"].decode().splitlines()
        )
    }
    for name in names[2:]:
        assert name.startswith("config/")
        assert (
            listed[name[len("config/") :]] == hashlib.sha256(contents[name]).hexdigest()
        )
    assert set(listed) == {name[len("config/") :] for name in names[2:]}


def test_a_backup_carries_the_wrapped_key_and_no_key_file(client):
    opened, config_dir = client
    seed_config(config_dir)

    contents = archive_contents(download_backup(opened))

    store = json.loads(contents["config/credentials/vault.json"])
    assert "wrapped_key" in store
    assert not any(name.endswith("vault.key") for name in contents)


def transport_key(monkeypatch, config_dir) -> bytes:
    """The transport's key pair under this box's config, the private half 32 bytes."""
    key_dir = config_dir / "transport"
    key_dir.mkdir(exist_ok=True)
    private = bytes(range(32))
    (key_dir / "static_key").write_bytes(private)
    (key_dir / "public_key").write_text("ab" * 32)
    monkeypatch.setattr(transport_ops, "TRANSPORT_KEY_DIR", key_dir)
    monkeypatch.setattr(transport_ops, "has_account", lambda: False)
    return private


def test_a_backup_carries_the_static_key_sealed_and_not_in_the_clear(
    client, monkeypatch
):
    opened, config_dir = client
    seed_config(config_dir)
    private = transport_key(monkeypatch, config_dir)

    contents = archive_contents(download_backup(opened))

    assert "config/transport/static_key" not in contents
    assert "config/transport/public_key" in contents
    sealed = json.loads(contents["config/transport/static_key.sealed"])
    assert set(sealed) >= {"nonce", "data"}
    assert private not in contents["config/transport/static_key.sealed"]


def test_a_backup_is_refused_while_the_vault_is_locked_and_a_key_exists(
    client, monkeypatch
):
    opened, config_dir = client
    seed_config(config_dir)
    transport_key(monkeypatch, config_dir)
    (config_dir.parent / "state" / "vault.key").unlink()

    with pytest.raises(VaultLockedError):
        opened.post("/api/hub/setting/backup")


def test_a_restore_puts_the_static_key_back_and_reloads_the_transports_keys(
    client, monkeypatch
):
    opened, config_dir = client
    seed_config(config_dir)
    private = transport_key(monkeypatch, config_dir)
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)
    _FakeChannel.commands.clear()

    response = upload_restore(opened, archive_bytes, PASSPHRASE)

    assert response.status_code == 200, response.text
    assert (config_dir / "transport" / "static_key").read_bytes() == private
    assert not (config_dir / "transport" / "static_key.sealed").exists()
    assert not (config_dir / "transport" / "public_key").exists()
    assert _FakeChannel.commands == ["keys_reload"]


def dtls_key(config_dir) -> bytes:
    """The guest path's certificate files beside the static key."""
    key_dir = config_dir / "transport"
    private = b"-----BEGIN EC PRIVATE KEY-----\nkey\n-----END EC PRIVATE KEY-----\n"
    (key_dir / "dtls_key.pem").write_bytes(private)
    (key_dir / "dtls_certificate.pem").write_text("certificate")
    (key_dir / "dtls_fingerprint").write_text(":".join(["AB"] * 32) + "\n")
    return private


def test_a_backup_carries_the_dtls_key_sealed_and_a_restore_puts_it_back(
    client, monkeypatch
):
    opened, config_dir = client
    seed_config(config_dir)
    transport_key(monkeypatch, config_dir)
    private = dtls_key(config_dir)

    archive_bytes = download_backup(opened)
    contents = archive_contents(archive_bytes)

    assert "config/transport/dtls_key.pem" not in contents
    assert "config/transport/dtls_certificate.pem" in contents
    assert "config/transport/dtls_fingerprint" in contents
    assert private not in contents["config/transport/dtls_key.pem.sealed"]

    wipe_box(config_dir)
    _FakeChannel.commands.clear()
    response = upload_restore(opened, archive_bytes, PASSPHRASE)

    assert response.status_code == 200, response.text
    assert (config_dir / "transport" / "dtls_key.pem").read_bytes() == private
    assert not (config_dir / "transport" / "dtls_key.pem.sealed").exists()
    assert _FakeChannel.commands == ["keys_reload"]


def test_a_backup_restores_the_vault_it_left_with(client):
    opened, config_dir = client
    secret_id = seed_config(config_dir)
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)

    response = upload_restore(opened, archive_bytes, PASSPHRASE)

    assert response.status_code == 200
    assert response.json() == {"is_restored": True, "task_id": "restore-task"}
    assert SecretVault().open(secret_id) == {"password": SEALED_PASSWORD}
    state_key = config_dir.parent / "state" / "vault.key"
    assert stat.S_IMODE(state_key.stat().st_mode) == 0o600


def test_a_backup_a_windows_hub_wrote_with_backslashes_restores(client):
    opened, config_dir = client
    secret_id = seed_config(config_dir)
    contents = archive_contents(download_backup(opened))
    wipe_box(config_dir)
    windows = {}
    for name, blob in contents.items():
        if name == "SHA256SUMS":
            blob = blob.decode().replace("/", "\\").encode()
        elif name.startswith("config/"):
            name = "config/" + name[len("config/") :].replace("/", "\\")
        windows[name] = blob

    response = upload_restore(opened, repacked(windows), PASSPHRASE)

    assert response.status_code == 200
    assert SecretVault().open(secret_id) == {"password": SEALED_PASSWORD}
    assert json.loads((config_dir / "xray" / "nodes.json").read_text()) == {"nodes": []}


def test_a_backup_in_a_mode_this_hub_does_not_offer_writes_nothing(client, monkeypatch):
    """A side gateway's backup on a hub without the proxy, which offers
    router and server alone: refused by name before anything is written."""
    opened, config_dir = client
    seed_config(config_dir)
    (config_dir / "router").mkdir()
    (config_dir / "router" / "network.json").write_text(
        json.dumps({"mode": "side_gateway", "interfaces": []})
    )
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)
    monkeypatch.setattr(settings_router, "ROUTER_MODES_KEYS", ("server", "router"))

    response = upload_restore(opened, archive_bytes, PASSPHRASE)

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "backup_mode_unavailable",
        "params": {"mode": "side_gateway"},
    }
    assert list(config_dir.rglob("*")) == []


def test_a_backup_holding_a_left_out_features_files_restores_them_unread(
    client, monkeypatch
):
    """The proxy's files land beside the rest, and a hub without the proxy
    reads none of them."""
    opened, config_dir = client
    seed_config(config_dir)
    (config_dir / "router").mkdir()
    (config_dir / "router" / "network.json").write_text(
        json.dumps({"mode": "router", "interfaces": []})
    )
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)
    monkeypatch.setattr(settings_router, "ROUTER_MODES_KEYS", ("server", "router"))

    assert upload_restore(opened, archive_bytes, PASSPHRASE).status_code == 200
    assert (config_dir / "xray" / "nodes.json").is_file()


def test_a_backup_of_0_7_9_serves_its_providers_in_their_order(client):
    """0.7.9's providers file holds no levels."""
    opened, config_dir = client
    seed_config(config_dir)
    golden = (AI_GOLDEN_DIR / "providers_0_7_9.json").read_bytes()
    (config_dir / AI_PROVIDERS_PATH).parent.mkdir()
    (config_dir / AI_PROVIDERS_PATH).write_bytes(golden)
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)

    assert upload_restore(opened, archive_bytes, PASSPHRASE).status_code == 200
    assert (config_dir / AI_PROVIDERS_PATH).read_bytes() == golden
    assert AiProviderRegistry().levels(["ollama:x"]) == [
        ["ollama:x"],
        *([entry["id"]] for entry in json.loads(golden)["providers"]),
    ]


def test_a_restored_key_replaces_the_one_already_on_the_box(client):
    """The restored store needs its own key, not the key this box was using."""
    opened, config_dir = client
    secret_id = seed_config(config_dir)
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)
    stale_id = seed_config(config_dir)

    assert upload_restore(opened, archive_bytes, PASSPHRASE).status_code == 200
    assert SecretVault().open(secret_id) == {"password": SEALED_PASSWORD}
    assert SecretVault().get(stale_id) is None


def web_shares_file(config_dir, *share_ids) -> Path:
    """An App shares file of bare shares under ``config/clients/``."""
    path = config_dir / "clients" / "web_shares.json"
    path.parent.mkdir(exist_ok=True)
    shares = [{"id": share_id, "ufrag": f"ufrag-{share_id}"} for share_id in share_ids]
    path.write_text(json.dumps({"shares": shares}))
    return path


def test_a_backup_leaves_the_web_shares_out(client):
    opened, config_dir = client
    seed_config(config_dir)
    web_shares_file(config_dir, "live")
    (config_dir / "clients" / "clients.json").write_text(json.dumps({"clients": {}}))

    contents = archive_contents(download_backup(opened))

    assert "config/clients/web_shares.json" not in contents
    assert "config/clients/clients.json" in contents
    assert b"web_shares.json" not in contents["SHA256SUMS"]


def test_a_restore_ends_the_boxs_web_shares_and_brings_back_none(client, monkeypatch):
    """An archive holding an App shares file, as an older hub wrote it."""
    opened, config_dir = client
    seed_config(config_dir)
    contents = archive_contents(download_backup(opened))
    revoked = json.dumps({"shares": [{"id": "revoked", "ufrag": "u"}]}).encode()
    contents["config/clients/web_shares.json"] = revoked
    digest = hashlib.sha256(revoked).hexdigest()
    contents["SHA256SUMS"] += f"{digest}  clients/web_shares.json\n".encode()
    web_shares_file(config_dir, "live")
    ended = []
    monkeypatch.setattr(
        settings_router, "end_shares", lambda runtime, shares: ended.extend(shares)
    )

    response = upload_restore(opened, repacked(contents), PASSPHRASE)

    assert response.status_code == 200, response.text
    assert not (config_dir / "clients" / "web_shares.json").exists()
    assert [share.id for share in ended] == ["live"]


def test_a_restore_without_a_passphrase_writes_nothing(client):
    opened, config_dir = client
    seed_config(config_dir)
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)

    response = upload_restore(opened, archive_bytes, "")

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "vault_passphrase_needed",
        "params": {},
    }
    assert list(config_dir.rglob("*")) == []


def test_a_wrong_passphrase_writes_nothing(client):
    opened, config_dir = client
    seed_config(config_dir)
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)

    response = upload_restore(opened, archive_bytes, "not the passphrase")

    assert response.status_code == 400
    assert response.json()["detail"] == {"code": "vault_passphrase_wrong", "params": {}}
    assert list(config_dir.rglob("*")) == []
    assert not (config_dir.parent / "state" / "vault.key").exists()


def test_a_wrong_file_extension_is_refused_by_name(client):
    opened, config_dir = client
    seed_config(config_dir)
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)

    response = upload_restore(opened, archive_bytes, PASSPHRASE, name="backup.bin")

    assert response.status_code == 400
    assert response.json()["detail"] == {"code": "backup_wrong_extension", "params": {}}
    assert list(config_dir.rglob("*")) == []


def test_a_foreign_tarball_is_refused_before_anything_is_read(client):
    opened, config_dir = client

    response = upload_restore(
        opened, repacked({"config/xray/nodes.json": b"{}"}), PASSPHRASE
    )

    assert response.status_code == 400
    assert response.json()["detail"] == {"code": "backup_unrecognized", "params": {}}
    assert list(config_dir.rglob("*")) == []


def test_another_kind_or_version_is_refused(client):
    opened, config_dir = client

    forged = repacked(
        {
            "neutrino_backup.json": json.dumps({"kind": "acme", "version": 2}).encode(),
            "SHA256SUMS": b"",
        }
    )
    response = upload_restore(opened, forged, PASSPHRASE)

    assert response.status_code == 400
    assert response.json()["detail"] == {"code": "backup_unrecognized", "params": {}}


def test_a_tampered_member_fails_its_digest(client):
    opened, config_dir = client
    seed_config(config_dir)
    contents = archive_contents(download_backup(opened))
    tampered = bytearray(contents["config/xray/nodes.json"])
    tampered[-1] ^= 0x01
    contents["config/xray/nodes.json"] = bytes(tampered)
    wipe_box(config_dir)

    response = upload_restore(opened, repacked(contents), PASSPHRASE)

    assert response.status_code == 400
    assert response.json()["detail"] == {"code": "backup_corrupt", "params": {}}
    assert list(config_dir.rglob("*")) == []


def test_a_member_the_digest_list_does_not_name_is_refused(client):
    opened, config_dir = client
    seed_config(config_dir)
    contents = archive_contents(download_backup(opened))
    contents["config/xray/extra.json"] = b"{}"
    wipe_box(config_dir)

    response = upload_restore(opened, repacked(contents), PASSPHRASE)

    assert response.status_code == 400
    assert response.json()["detail"] == {"code": "backup_corrupt", "params": {}}
    assert list(config_dir.rglob("*")) == []


def test_an_archive_without_a_vault_store_is_refused(client):
    opened, config_dir = client
    seed_config(config_dir)
    contents = archive_contents(download_backup(opened))
    del contents["config/credentials/vault.json"]
    sums = "".join(
        f"{hashlib.sha256(blob).hexdigest()}  {name[len('config/') :]}\n"
        for name, blob in contents.items()
        if name.startswith("config/")
    ).encode()
    contents["SHA256SUMS"] = sums
    wipe_box(config_dir)

    response = upload_restore(opened, repacked(contents), PASSPHRASE)

    assert response.status_code == 400
    assert response.json()["detail"] == {"code": "backup_corrupt", "params": {}}
    assert list(config_dir.rglob("*")) == []


def test_a_truncated_archive_writes_nothing(client):
    opened, config_dir = client
    seed_config(config_dir)
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)

    response = upload_restore(opened, archive_bytes[:60], PASSPHRASE)

    assert response.status_code == 400
    assert response.json()["detail"] == {"code": "backup_unrecognized", "params": {}}
    assert list(config_dir.rglob("*")) == []


# --- updating the hub itself ---


class _UpdateTasks:
    """The registry, remembering what it was asked to start."""

    def __init__(self):
        self.started = []
        self.running_stream = None

    def start(self, *, label, source):
        self.started.append((label, source))
        return SimpleNamespace(id="update-task", label=label)

    def running(self, label: str):
        return self.running_stream


class _UpdateRuntime:
    def __init__(self):
        self.settings = {"listen_port": 8090}
        self.tasks = _UpdateTasks()
        self.hub_download = None
        self.hub_staging_stop = threading.Event()

    def note_hub_download(self, progress):
        self.hub_download = progress


class _Release:
    def __init__(self, version: str, *, size: int = 100, has_package: bool = True):
        self.version = version
        self.tag = f"v{version}"
        self.asset_name = f"neutrino-hub_{version}_amd64.deb"
        self.sources = (f"https://example.invalid/{self.asset_name}",)
        self.digest = "sha256:" + "a" * 64
        self.asset_size = size
        self.has_package = has_package


def _sites_down() -> DownloadFailedError:
    return DownloadFailedError(
        "latest.json",
        [
            {
                "source": "https://one.invalid/latest.json",
                "reason": "unreachable",
                "detail": "no route",
            },
            {
                "source": "https://two.invalid/latest.json",
                "reason": "http_503",
                "detail": "",
            },
        ],
    )


class _Checker:
    def __init__(self, latest=None, *, failure=None):
        self.latest_release = latest
        self.failure = failure
        self.ages = []

    def latest(self, *, max_age_s=0):
        self.ages.append(max_age_s)
        if self.failure is not None:
            raise self.failure
        return self.latest_release


class _Installer:
    """An installer whose releases, unit and disk are the test's."""

    def __init__(self, state, *, latest=None, failure=None):
        self.checker = _Checker(latest, failure=failure)
        self.state = state
        self.is_active = False
        self.rollback_available = True
        self.rollback_present = False
        self.prepared = []
        self.launched = []
        self.prepare_failure = None
        self.is_stalled = False

    def is_unit_active(self):
        return self.is_active

    def settled_record(self, *, is_task_running):
        record = self.state.load()
        is_in_unit = record is not None and record.stage in (
            "installing",
            "rolling_back",
        )
        return self.state.settle(
            is_unit_active=self.is_active if is_in_unit else False,
            is_task_running=is_task_running,
        )

    def is_rollback_available(self, current):
        return self.rollback_available

    def is_rollback_present(self, current):
        return self.rollback_present

    def prepare(
        self,
        found,
        *,
        current,
        port,
        https_port,
        on_progress,
        on_download,
        stop,
        started_at,
    ):
        if self.is_stalled:
            on_progress("downloading neutrino-hub_0.3.1_amd64.deb  1 MB")
            stop.wait(10)
            on_progress("a line said after the cancel")
            raise DownloadStoppedError("stopped")
        on_progress("downloading neutrino-hub_0.3.1_amd64.deb  1 MB")
        on_progress("hub: fetching neutrino-hub_0.3.1_amd64.deb from github.com")
        on_progress(
            "hub: fetching neutrino-hub_0.3.1_amd64.deb from github.com, 1.0 / 1.0 MB"
        )
        if self.prepare_failure is not None:
            raise self.prepare_failure
        on_progress("checked")
        self.prepared.append((found.version, current, port, https_port, started_at))
        return SimpleNamespace(to_version=found.version)

    def launch(self, plan):
        self.launched.append(plan)


@pytest.fixture
def update_box(monkeypatch, tmp_path):
    """The update routes over a stub installer and a real state file."""
    from neutrino_hub.modules.hub_update.state import HubUpdateStateFile

    state = HubUpdateStateFile(path=tmp_path / "state.json")
    installer = _Installer(state)
    monkeypatch.setattr(settings_router, "_update_installer", lambda: installer)
    monkeypatch.setattr(settings_router, "is_packaged", lambda: True)
    monkeypatch.setattr(settings_router, "HUB_VERSION", "0.3.0")
    monkeypatch.setattr(
        settings_router,
        "free_bytes",
        lambda size, *, is_rollback_fetched: (size * 4, 10_000),
    )
    monkeypatch.setattr(
        settings_router, "check_space", lambda size, *, is_rollback_fetched: None
    )
    runtime = _UpdateRuntime()
    app = FastAPI()
    app.include_router(settings_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as opened:
        yield opened, installer, runtime


def _record(stage: str, **overrides):
    from neutrino_hub.modules.hub_update.state import HubUpdateRecord

    values = {
        "stage": stage,
        "from_version": "0.3.0",
        "to_version": "0.3.1",
        "started_at": "2026-09-20T15:00:00Z",
    }
    values.update(overrides)
    return HubUpdateRecord(**values)


def test_a_hub_that_never_updated_reads_its_version_and_no_record(update_box):
    opened, _, _ = update_box

    response = opened.get("/api/hub/setting/release")

    assert response.status_code == 200
    assert response.json() == {
        "current": "0.3.0",
        "is_packaged": True,
        "package_family": "",
        "log_root": str(settings_router.UTILS_LOG_ROOT),
        "update": None,
        "download": None,
        "task_id": None,
    }


def test_the_last_updates_record_is_read_as_written(update_box):
    opened, installer, _ = update_box
    installer.state.save(_record("installed", finished_at="f", output="done"))

    body = opened.get("/api/hub/setting/release").json()

    assert body["update"] == {
        "stage": "installed",
        "from_version": "0.3.0",
        "to_version": "0.3.1",
        "started_at": "2026-09-20T15:00:00Z",
        "finished_at": "f",
        "reason": "",
        "output": "done",
        "steps": [],
    }


def test_the_records_steps_are_read_beside_the_install_log(update_box):
    opened, installer, _ = update_box
    installer.state.save(
        _record(
            "installed",
            output="Setting up neutrino-hub (0.3.1) ...",
            steps=["installed 0.3.1", "panel answers", "done"],
        )
    )

    body = opened.get("/api/hub/setting/release").json()

    assert body["update"]["steps"] == ["installed 0.3.1", "panel answers", "done"]
    assert body["update"]["output"] == "Setting up neutrino-hub (0.3.1) ..."


def _aged(state, seconds: float = 60) -> None:
    moment = time.time() - seconds
    os.utime(state.path, (moment, moment))


def test_an_install_whose_unit_is_gone_reads_as_interrupted(update_box):
    opened, installer, _ = update_box
    installer.state.save(_record("installing"))
    _aged(installer.state)
    installer.is_active = False

    body = opened.get("/api/hub/setting/release").json()

    assert body["update"]["stage"] == "failed"
    assert body["update"]["reason"] == "update_interrupted"
    assert installer.state.load().stage == "failed"


def test_an_install_whose_unit_runs_reads_as_installing(update_box):
    opened, installer, _ = update_box
    installer.state.save(_record("installing"))
    installer.is_active = True

    body = opened.get("/api/hub/setting/release").json()

    assert body["update"]["stage"] == "installing"


def test_a_staging_under_way_names_its_task(update_box):
    opened, installer, runtime = update_box
    installer.state.save(_record("preparing"))
    runtime.tasks.running_stream = SimpleNamespace(id="update-task")

    body = opened.get("/api/hub/setting/release").json()

    assert body["update"]["stage"] == "preparing"
    assert body["task_id"] == "update-task"


def test_a_checkout_says_so(update_box, monkeypatch):
    opened, _, _ = update_box
    monkeypatch.setattr(settings_router, "is_packaged", lambda: False)

    assert opened.get("/api/hub/setting/release").json()["is_packaged"] is False
    scan = opened.post("/api/hub/setting/release/scan")
    assert scan.status_code == 409
    assert scan.json()["detail"]["code"] == "hub_not_packaged"
    install = opened.post("/api/hub/setting/release/install", json={"version": "0.3.1"})
    assert install.status_code == 409
    assert install.json()["detail"]["code"] == "hub_not_packaged"


def test_the_view_holds_the_numbers_of_the_download_while_the_staging_runs(
    update_box,
):
    from neutrino_hub.utils.source_fetch import DownloadProgress

    runtime = _UpdateRuntime()
    runtime.hub_download = DownloadProgress(
        site="github.com",
        received_bytes=40,
        total_bytes=100,
        speed_bytes=5,
        connections=16,
    )

    assert settings_router.read_release(runtime).download is None
    runtime.tasks.running_stream = SimpleNamespace(id="update-task")
    assert settings_router.read_release(runtime).download.model_dump() == {
        "site": "github.com",
        "received_bytes": 40,
        "total_bytes": 100,
        "speed_bytes": 5,
        "connections": 16,
    }


def test_a_scan_reads_the_newest_release_and_how_it_stands(update_box):
    opened, installer, _ = update_box
    installer.checker.latest_release = _Release("0.3.1", size=100)

    body = opened.post("/api/hub/setting/release/scan").json()

    assert body == {
        "current": "0.3.0",
        "latest": {"version": "0.3.1", "size_bytes": 100},
        "has_package": True,
        "is_newer": True,
        "is_major": False,
        "is_rollback_available": True,
        "needed_bytes": 400,
        "free_bytes": 10_000,
        "is_space_enough": True,
    }


def test_a_scan_with_nothing_published_says_so(update_box):
    opened, _, _ = update_box

    body = opened.post("/api/hub/setting/release/scan").json()

    assert body["latest"] is None
    assert body["is_newer"] is False


def test_a_release_without_this_hubs_package_is_a_scan_not_an_error(update_box):
    opened, installer, _ = update_box
    installer.checker.latest_release = _Release("0.3.1", size=0, has_package=False)

    response = opened.post("/api/hub/setting/release/scan")

    assert response.status_code == 200
    body = response.json()
    assert body["latest"]["version"] == "0.3.1"
    assert body["has_package"] is False


def test_a_scan_singles_out_a_new_major_and_a_missing_rollback(update_box):
    opened, installer, _ = update_box
    installer.checker.latest_release = _Release("1.0.0")
    installer.rollback_available = False

    body = opened.post("/api/hub/setting/release/scan").json()

    assert body["is_newer"] is True
    assert body["is_major"] is True
    assert body["is_rollback_available"] is False


def test_a_scan_says_when_the_disk_is_short(update_box, monkeypatch):
    opened, installer, _ = update_box
    installer.checker.latest_release = _Release("0.3.1", size=100)
    monkeypatch.setattr(
        settings_router, "free_bytes", lambda size, *, is_rollback_fetched: (400, 399)
    )

    body = opened.post("/api/hub/setting/release/scan").json()

    assert body["is_space_enough"] is False
    assert body["needed_bytes"] == 400
    assert body["free_bytes"] == 399


def test_a_scan_no_release_site_answers_is_a_bad_gateway_naming_each(update_box):
    opened, installer, _ = update_box
    installer.checker.failure = _sites_down()

    response = opened.post("/api/hub/setting/release/scan")

    assert response.status_code == 502
    assert response.json()["detail"] == {
        "code": "download_failed",
        "params": _sites_down().params,
    }


def test_an_install_stages_the_confirmed_release_as_a_task(update_box):
    opened, installer, runtime = update_box
    installer.checker.latest_release = _Release("0.3.1")

    response = opened.post(
        "/api/hub/setting/release/install", json={"version": "0.3.1"}
    )

    assert response.status_code == 200
    assert response.json() == {"task_id": "update-task"}
    assert [label for label, _ in runtime.tasks.started] == ["hub_update"]
    record = installer.state.load()
    assert record.stage == "preparing"
    assert record.from_version == "0.3.0"
    assert record.to_version == "0.3.1"
    assert record.started_at.endswith("Z")
    for _, source in runtime.tasks.started:
        asyncio.run(source.aclose())


def test_an_install_reuses_the_release_a_check_read_moments_before(update_box):
    opened, installer, runtime = update_box
    installer.checker.latest_release = _Release("0.3.1")

    opened.post("/api/hub/setting/release/scan")
    opened.post("/api/hub/setting/release/install", json={"version": "0.3.1"})

    assert installer.checker.ages == [0, 600]
    for _, source in runtime.tasks.started:
        asyncio.run(source.aclose())


@pytest.mark.parametrize(
    ("latest", "requested", "code"),
    [
        (None, "0.3.1", "release_not_latest"),
        (_Release("0.3.2"), "0.3.1", "release_not_latest"),
        (_Release("0.3.0"), "0.3.0", "release_not_newer"),
        (_Release("1.0.0"), "1.0.0", "release_major"),
    ],
)
def test_an_install_refuses_what_is_not_the_newest_newer_minor(
    update_box, latest, requested, code
):
    opened, installer, runtime = update_box
    installer.checker.latest_release = latest

    response = opened.post(
        "/api/hub/setting/release/install", json={"version": requested}
    )

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == code
    assert runtime.tasks.started == []
    assert installer.state.load() is None


def test_an_install_refuses_while_one_is_under_way(update_box):
    opened, installer, runtime = update_box
    installer.checker.latest_release = _Release("0.3.1")
    runtime.tasks.running_stream = SimpleNamespace(id="update-task")

    response = opened.post(
        "/api/hub/setting/release/install", json={"version": "0.3.1"}
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "update_in_progress"

    runtime.tasks.running_stream = None
    installer.is_active = True
    response = opened.post(
        "/api/hub/setting/release/install", json={"version": "0.3.1"}
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "update_in_progress"


def test_an_install_refuses_when_the_disk_is_short(update_box, monkeypatch):
    from neutrino_hub.exceptions import HubUpdateError

    opened, installer, runtime = update_box
    installer.checker.latest_release = _Release("0.3.1")

    def short(size, *, is_rollback_fetched):
        raise HubUpdateError(
            "disk_space_short", path="/var/lib", needed_bytes=400, free_bytes=1
        )

    monkeypatch.setattr(settings_router, "check_space", short)

    response = opened.post(
        "/api/hub/setting/release/install", json={"version": "0.3.1"}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == {
        "code": "disk_space_short",
        "params": {"path": "/var/lib", "needed_bytes": 400, "free_bytes": 1},
    }
    assert runtime.tasks.started == []


def test_an_install_that_cannot_reach_the_releases_is_a_bad_gateway(update_box):
    opened, installer, _ = update_box
    installer.checker.failure = _sites_down()

    response = opened.post(
        "/api/hub/setting/release/install", json={"version": "0.3.1"}
    )

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "download_failed"


async def _drained(source) -> list:
    lines = []
    async for line in source:
        lines.append(line)
    return lines


def test_the_staging_task_relays_progress_and_hands_over(update_box, monkeypatch):
    opened, installer, _ = update_box
    installer.state.save(_record("preparing", started_at="2026-10-14T01:00:00Z"))
    found = _Release("0.3.1")

    lines = asyncio.run(
        _drained(
            settings_router._update_source(
                installer, found, port=8090, https_port=8091, runtime=_UpdateRuntime()
            )
        )
    )

    assert lines == [
        "downloading neutrino-hub_0.3.1_amd64.deb  1 MB\n",
        "hub: fetching neutrino-hub_0.3.1_amd64.deb from github.com\n",
        "checked\n",
        "installing; the panel restarts now\n",
    ]
    assert installer.prepared == [
        ("0.3.1", "0.3.0", 8090, 8091, "2026-10-14T01:00:00Z")
    ]
    assert [plan.to_version for plan in installer.launched] == ["0.3.1"]


def test_the_staging_writes_each_line_into_the_record_as_it_goes(update_box):
    """A page that lost the stream reads the lines on the record."""
    opened, installer, _ = update_box
    installer.state.save(_record("preparing"))

    asyncio.run(
        _drained(
            settings_router._update_source(
                installer,
                _Release("0.3.1"),
                port=8090,
                https_port=8091,
                runtime=_UpdateRuntime(),
            )
        )
    )

    record = installer.state.load()
    assert record.stage == "preparing"
    assert record.steps == [
        "downloading neutrino-hub_0.3.1_amd64.deb  1 MB",
        "hub: fetching neutrino-hub_0.3.1_amd64.deb from github.com, 1.0 / 1.0 MB",
        "checked",
    ]


def test_no_line_of_the_update_names_the_systems_service_manager(update_box):
    opened, installer, _ = update_box
    lines = asyncio.run(
        _drained(
            settings_router._update_source(
                installer,
                _Release("0.3.1"),
                port=8090,
                https_port=8091,
                runtime=_UpdateRuntime(),
            )
        )
    )

    for line in lines:
        for word in ("systemd", "launchd", "PowerShell"):
            assert word not in line


@pytest.mark.parametrize("before", [None, "installed"])
def test_a_cancelled_staging_puts_the_record_back_and_installs_nothing(
    update_box, before
):
    opened, installer, runtime = update_box
    installer.checker.latest_release = _Release("0.3.1")
    previous = before and _record(before, finished_at="2026-09-20T15:10:00Z")
    if previous:
        installer.state.save(previous)
    installer.is_stalled = True
    runtime.tasks = TaskStreamRegistry()

    async def cancelled():
        started = await settings_router.install_release(
            HubUpdateRequest(version="0.3.1"), runtime
        )
        stream = runtime.tasks.get(started.task_id)
        while not stream.buffer:
            await asyncio.sleep(0.01)
        return stream, await settings_router.stop_staging(runtime)

    stream, view = asyncio.run(cancelled())

    assert stream.exit_code == 1
    assert stream.buffer == [
        "downloading neutrino-hub_0.3.1_amd64.deb  1 MB\n",
        "cancelled\n",
    ]
    assert view.task_id is None and view.download is None
    assert installer.state.load() == previous
    assert installer.launched == []
    refused = opened.post("/api/hub/setting/release/staging/stop")
    assert refused.status_code == 409
    assert refused.json()["detail"]["code"] == "update_not_staging"


def test_a_staging_that_fails_records_why_and_ends_the_task_failed(update_box):
    from neutrino_hub.exceptions import HubUpdateError

    opened, installer, _ = update_box
    installer.state.save(_record("preparing"))
    installer.prepare_failure = HubUpdateError(
        "download_failed",
        file="neutrino-hub_0.3.1_amd64.deb",
        sources=[
            {
                "source": "https://github.com/x/neutrino-hub_0.3.1_amd64.deb",
                "reason": "digest_mismatch",
                "detail": "",
            }
        ],
    )
    found = _Release("0.3.1")

    with pytest.raises(HubUpdateError):
        asyncio.run(
            _drained(
                settings_router._update_source(
                    installer,
                    found,
                    port=8090,
                    https_port=8091,
                    runtime=_UpdateRuntime(),
                )
            )
        )

    record = installer.state.load()
    assert record.stage == "failed"
    assert record.reason == "download_failed"
    assert record.output == (
        "https://github.com/x/neutrino-hub_0.3.1_amd64.deb: digest_mismatch"
    )
    assert record.started_at == "2026-09-20T15:00:00Z"
    assert record.finished_at.endswith("Z")
    assert record.steps == [
        "downloading neutrino-hub_0.3.1_amd64.deb  1 MB",
        "hub: fetching neutrino-hub_0.3.1_amd64.deb from github.com, 1.0 / 1.0 MB",
    ]
    assert installer.launched == []


# --- HTTPS: the scheme, the authority and the certificate the panel serves ---


class HttpsRuntime:
    """The settings and the network the HTTPS routes reach for."""

    def __init__(self):
        self.settings = {"listen_port": 8080}

    def network(self):
        return SimpleNamespace()


@pytest.fixture
def https_box(monkeypatch, tmp_path):
    """The Settings routers over a config directory and certificates of their own.

    Only the authority route is served without the session override, so a
    request without a cookie shows which route skips the session.
    """
    from functools import partial

    from neutrino_hub.web import panel_tls
    from tests.conftest import unlock_vault

    config_dir = tmp_path / "hub"
    (config_dir / "web").mkdir(parents=True)
    (config_dir / "web" / "settings.json").write_text(json.dumps({"listen_port": 8080}))
    (config_dir / "web" / "identity.json").write_text(
        json.dumps({"id": "a" * 32, "name": "Argon"})
    )
    monkeypatch.setattr(neutrino_hub.utils.json_file, "UTILS_CONFIG_DIR", config_dir)
    unlock_vault(monkeypatch, tmp_path)
    monkeypatch.setattr(panel_tls, "_served_contexts", [])
    monkeypatch.setattr(panel_tls, "_last_renewed_at", None)
    authority = {
        "certificate_path": tmp_path / "authority.pem",
        "sealed_key_path": tmp_path / "authority_key.sealed",
    }
    served = {
        "served_certificate_path": tmp_path / "leaf.pem",
        "served_key_path": tmp_path / "leaf_key.pem",
    }
    for name in ("ensure_authority", "reset_authority"):
        original = getattr(panel_tls, name)
        monkeypatch.setattr(
            panel_tls, name, partial(original, **authority, host_name="argon")
        )
    for name in ("authority_der", "authority_fingerprint"):
        original = getattr(panel_tls, name)
        monkeypatch.setattr(
            panel_tls,
            name,
            partial(original, certificate_path=authority["certificate_path"]),
        )
    monkeypatch.setattr(
        panel_tls,
        "renew_served_leaf",
        partial(panel_tls.renew_served_leaf, **authority, **served),
    )
    monkeypatch.setattr(
        settings_router,
        "WEB_PANEL_TLS_AUTHORITY_PATH",
        authority["certificate_path"],
    )
    monkeypatch.setattr(
        settings_router,
        "WEB_PANEL_TLS_SERVED_CERT_PATH",
        served["served_certificate_path"],
    )
    monkeypatch.setattr(
        settings_router,
        "channel_hosts",
        lambda network: ["192.168.100.1", "203.0.113.9"],
    )
    restarts: list = []
    monkeypatch.setattr(
        settings_router, "_restart_panel", lambda: restarts.append("restarted")
    )
    runtime = HttpsRuntime()
    runtime.sessions = SessionStore(
        password_hash=hash_password(PANEL_PASSWORD), session_ttl_hours=1
    )
    app = FastAPI()
    app.include_router(settings_router.router)
    app.include_router(settings_router.authority_router)
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as opened:
        yield opened, config_dir, restarts, runtime, app


def signed_in(https_box):
    opened, _, _, _, app = https_box
    app.dependency_overrides[require_session] = lambda: None
    return opened


def stored_https(config_dir) -> bool:
    settings = json.loads((config_dir / "web" / "settings.json").read_text())
    return settings.get("is_https_enabled", False)


def test_https_is_off_and_no_authority_exists_before_it_is_asked_for(https_box):
    opened = signed_in(https_box)

    view = opened.get("/api/hub/setting/https").json()

    assert view["is_https_enabled"] is False
    assert view["has_authority"] is False
    assert view["authority_file_name"] == "neutrino-argon-ca.crt"


def test_turning_https_on_makes_the_authority_and_restarts_nothing(https_box):
    opened = signed_in(https_box)
    _, config_dir, restarts, runtime, _ = https_box

    view = opened.post("/api/hub/setting/https/enable").json()

    assert view["is_https_enabled"] is True
    assert view["has_authority"] is True
    assert len(view["authority_fingerprint"]) == 64
    assert "192.168.100.1" in view["leaf_names"]
    assert "203.0.113.9" not in view["leaf_names"]
    assert view["leaf_expires_at"] > view["leaf_issued_at"]
    assert view["renewed_at"] is None
    assert stored_https(config_dir) is True
    assert runtime.settings["is_https_enabled"] is True
    assert restarts == []


def test_the_view_names_both_ports(https_box):
    opened = signed_in(https_box)
    _, _, _, runtime, _ = https_box
    runtime.settings["https_listen_port"] = 8444

    view = opened.get("/api/hub/setting/https").json()

    assert view["listen_port"] == 8080
    assert view["https_listen_port"] == 8444


def test_turning_https_off_keeps_the_certificates(https_box):
    opened = signed_in(https_box)
    _, config_dir, restarts, runtime, _ = https_box
    fingerprint = opened.post("/api/hub/setting/https/enable").json()[
        "authority_fingerprint"
    ]

    view = opened.post("/api/hub/setting/https/disable").json()

    assert view["is_https_enabled"] is False
    assert view["authority_fingerprint"] == fingerprint
    assert stored_https(config_dir) is False
    assert runtime.settings["is_https_enabled"] is False
    assert restarts == []


def test_a_reset_replaces_the_authority_and_returns_its_der(https_box):
    opened = signed_in(https_box)
    before = opened.post("/api/hub/setting/https/enable").json()

    after = opened.post("/api/hub/setting/https/authority/reset").json()

    assert after["authority_fingerprint"] != before["authority_fingerprint"]
    assert after["is_https_enabled"] is True
    assert after["renewed_at"] is not None
    der = base64.b64decode(after["authority_der"])
    assert hashlib.sha256(der).hexdigest() == after["authority_fingerprint"]


def test_a_reset_over_https_is_refused_and_changes_nothing(https_box):
    _, _, _, _, app = https_box
    app.dependency_overrides[require_session] = lambda: None
    with TestClient(app, base_url="https://testserver") as secure:
        before = secure.post("/api/hub/setting/https/enable").json()

        refused = secure.post("/api/hub/setting/https/authority/reset")
        after = secure.get("/api/hub/setting/https").json()

    assert refused.status_code == 409
    assert refused.json()["detail"] == {"code": "https_reset_over_https", "params": {}}
    assert after["authority_fingerprint"] == before["authority_fingerprint"]


def test_the_probe_answers_without_a_session(https_box):
    opened, _, _, _, _ = https_box

    probe = opened.get("/api/hub/setting/https/probe")

    assert probe.status_code == 204
    assert probe.content == b""


def redirecting(runtime) -> TestClient:
    """A panel behind the HTTPS redirect, answering every path with its own."""
    from neutrino_hub.web.https_redirect import PanelHttpsRedirectMiddleware

    app = FastAPI()
    app.add_middleware(PanelHttpsRedirectMiddleware, runtime=runtime)

    @app.get("/{path:path}")
    def echo(path: str) -> dict:
        return {"path": path}

    return TestClient(app, follow_redirects=False)


@pytest.mark.parametrize(
    "https_port, location",
    [
        (443, "https://192.168.100.1/devices?tab=all"),
        (8444, "https://192.168.100.1:8444/devices?tab=all"),
    ],
)
def test_http_answers_301_to_the_https_port_while_https_is_on(https_port, location):
    runtime = HttpsRuntime()
    runtime.settings.update(is_https_enabled=True, https_listen_port=https_port)
    plain = redirecting(runtime)

    answer = plain.get(
        "http://192.168.100.1:8080/devices?tab=all",
        headers={"host": "192.168.100.1:8080"},
    )

    assert answer.status_code == 301
    assert answer.headers["location"] == location


def test_http_serves_the_panel_while_https_is_off():
    plain = redirecting(HttpsRuntime())

    answer = plain.get("http://192.168.100.1:8080/devices")

    assert answer.status_code == 200
    assert answer.json() == {"path": "devices"}


def test_the_https_port_serves_the_panel_while_https_is_on():
    runtime = HttpsRuntime()
    runtime.settings["is_https_enabled"] = True
    secure = redirecting(runtime)

    answer = secure.get("https://192.168.100.1/devices")

    assert answer.status_code == 200


@pytest.mark.parametrize(
    "http_port, location",
    [
        (80, "http://192.168.100.1/devices?tab=all"),
        (8080, "http://192.168.100.1:8080/devices?tab=all"),
    ],
)
def test_the_https_port_answers_301_to_the_http_port_while_https_is_off(
    http_port, location
):
    runtime = HttpsRuntime()
    runtime.settings["listen_port"] = http_port
    secure = redirecting(runtime)

    answer = secure.get(
        "https://192.168.100.1/devices?tab=all", headers={"host": "192.168.100.1"}
    )

    assert answer.status_code == 301
    assert answer.headers["location"] == location


def test_the_redirect_deletes_the_session_cookie_of_the_port_left(hub_identity):
    off = redirecting(HttpsRuntime())
    on_runtime = HttpsRuntime()
    on_runtime.settings["is_https_enabled"] = True
    on = redirecting(on_runtime)

    from_https = off.get("https://192.168.100.1/").headers["set-cookie"]
    from_http = on.get("http://192.168.100.1:8080/").headers["set-cookie"]

    assert from_https.startswith(f"{HUB_COOKIE}=")
    assert "Max-Age=0" in from_https and "Secure" in from_https
    assert from_http.startswith(f"{HUB_COOKIE}=")
    assert "Max-Age=0" in from_http and "Secure" not in from_http


def test_the_probe_and_the_authority_are_served_on_both_ports():
    off = redirecting(HttpsRuntime())

    probe = off.get("https://192.168.100.1/api/hub/setting/https/probe")
    authority = off.get("https://192.168.100.1/api/hub/setting/https/authority")

    assert probe.status_code == 200
    assert authority.status_code == 200


def test_the_authority_still_downloads_over_http_while_https_is_on():
    runtime = HttpsRuntime()
    runtime.settings["is_https_enabled"] = True
    plain = redirecting(runtime)

    answer = plain.get("http://192.168.100.1:8080/api/hub/setting/https/authority")

    assert answer.status_code == 200


def test_turning_https_on_redirects_the_next_request(https_box):
    """The redirect reads the runtime's settings, which the enable route
    writes, so nothing restarts between the two."""
    opened = signed_in(https_box)
    _, _, _, runtime, _ = https_box
    plain = redirecting(runtime)
    assert plain.get("http://192.168.100.1:8080/").status_code == 200

    opened.post("/api/hub/setting/https/enable")

    assert plain.get("http://192.168.100.1:8080/").status_code == 301


def test_the_authority_downloads_without_a_session(https_box):
    opened, _, _, _, app = https_box
    app.dependency_overrides[require_session] = lambda: None
    fingerprint = opened.post("/api/hub/setting/https/enable").json()[
        "authority_fingerprint"
    ]
    app.dependency_overrides.pop(require_session)

    download = opened.get("/api/hub/setting/https/authority")

    assert opened.get("/api/hub/setting/https").status_code == 401
    assert download.status_code == 200
    assert download.headers["content-type"] == "application/x-x509-ca-cert"
    assert 'filename="neutrino-argon-ca.crt"' in download.headers["content-disposition"]
    assert hashlib.sha256(download.content).hexdigest() == fingerprint


def test_an_authority_download_before_there_is_one_is_refused_by_code(https_box):
    opened, _, _, _, _ = https_box

    download = opened.get("/api/hub/setting/https/authority")

    assert download.status_code == 404
    assert download.json()["detail"]["code"] == "https_authority_missing"


def test_a_locked_vault_turns_nothing_on(https_box, monkeypatch, tmp_path):
    from neutrino_hub.exceptions import VaultLockedError

    opened = signed_in(https_box)
    _, config_dir, restarts, _, _ = https_box
    (tmp_path / "state" / "vault.key").unlink()

    with pytest.raises(VaultLockedError):
        opened.post("/api/hub/setting/https/enable")

    assert stored_https(config_dir) is False
    assert restarts == []


def test_the_session_cookie_is_secure_on_the_https_port_only(hub_identity):
    runtime = CookieRuntime()
    runtime.settings["is_https_enabled"] = True
    app = FastAPI()
    app.include_router(auth_router.router)
    app.dependency_overrides[get_runtime] = lambda: runtime

    with TestClient(app) as opened:
        plain = opened.post("/api/hub/auth/login", json={"password": PANEL_PASSWORD})
    with TestClient(app, base_url="https://testserver") as opened:
        secure = opened.post("/api/hub/auth/login", json={"password": PANEL_PASSWORD})

    assert "secure" not in plain.headers["set-cookie"].lower()
    assert plain.headers["set-cookie"].startswith(f"{HUB_COOKIE}=")
    assert "secure" in secure.headers["set-cookie"].lower()
    assert secure.headers["set-cookie"].startswith(f"{HUB_COOKIE}=")


# --- macOS and Windows: the panel restarts by the service exiting ---


class _RecordingController:
    def __init__(self):
        self.restarted: list = []

    def restart(self, name: str) -> None:
        self.restarted.append(name)


@pytest.mark.parametrize("system", ["darwin", "win32"])
def test_restarting_the_panel_outside_linux_asks_the_controller(monkeypatch, system):
    controller = _RecordingController()
    monkeypatch.setattr(settings_router.sys, "platform", system)
    monkeypatch.setattr(settings_router, "process_controller", lambda: controller)
    monkeypatch.setattr(settings_router, "WEB_RESTART_DELAY_S", 0)
    monkeypatch.setattr(
        settings_router, "run", lambda *a, **k: pytest.fail("no systemctl here")
    )

    settings_router._restart_panel()

    assert controller.restarted == ["web"]


class _FinishedApply:
    """``nhub apply`` as asyncio started it, already done."""

    def __init__(self):
        self.stdout = asyncio.StreamReader()
        self.stdout.feed_data(b"rendered and applied\n")
        self.stdout.feed_eof()

    async def wait(self) -> int:
        return 0


@pytest.mark.parametrize("system", ["darwin", "win32"])
def test_a_restore_outside_linux_runs_nhub_itself_and_restarts_the_service(
    monkeypatch, system
):
    controller = _RecordingController()
    started: list = []

    async def fake_exec(*command, **keywords):
        started.append((command, keywords.get("env") or {}))
        return _FinishedApply()

    monkeypatch.setattr(settings_router.sys, "platform", system)
    monkeypatch.setattr(settings_router, "process_controller", lambda: controller)
    monkeypatch.setattr(settings_router, "is_dev_root_set", lambda: False)
    monkeypatch.setattr(settings_router.asyncio, "create_subprocess_exec", fake_exec)

    lines = asyncio.run(_drained(settings_router._restore_apply_source()))

    ((command, environment),) = started
    assert command[-1] == "apply"
    assert "systemd-run" not in command and "env" not in command
    assert environment["PYTHONUNBUFFERED"] == "1"
    assert controller.restarted == ["web"]
    assert lines[-1].startswith("restarting the panel")


def test_a_restore_on_linux_applies_outside_the_sandbox(monkeypatch):
    handed: list = []

    async def stream_outside_sandbox(command, *, environment=None):
        handed.append((command, environment))
        yield "rendered and applied\n"

    monkeypatch.setattr(settings_router.sys, "platform", "linux")
    monkeypatch.setattr(
        settings_router, "stream_outside_sandbox", stream_outside_sandbox
    )
    monkeypatch.setattr(settings_router, "is_dev_root_set", lambda: True)

    lines = asyncio.run(_drained(settings_router._restore_apply_source()))

    assert handed == [(["nhub", "apply"], {"PYTHONUNBUFFERED": "1"})]
    assert "rendered and applied\n" in lines


def test_a_failed_restore_apply_ends_the_task_with_its_exit_code(monkeypatch):
    async def stream_outside_sandbox(command, *, environment=None):
        yield "applying\n"
        raise subprocess.CalledProcessError(2, command)

    monkeypatch.setattr(settings_router.sys, "platform", "linux")
    monkeypatch.setattr(
        settings_router, "stream_outside_sandbox", stream_outside_sandbox
    )

    with pytest.raises(RuntimeError, match="nhub apply exited 2"):
        asyncio.run(_drained(settings_router._restore_apply_source()))


# --- the hub's own agent after a restore ---


def restored_mark(config_dir) -> dict:
    """The row a restore left for the restarted panel to join this machine's agent to."""
    mark = config_dir.parent / "state" / "restore_local_agent"
    return json.loads(mark.read_text(encoding="utf-8"))


def test_a_backup_restored_on_its_own_machine_joins_the_agent_to_that_machines_row(
    client,
):
    opened, config_dir = client
    seed_config(config_dir)
    own = DeviceRegistry().create("hub-box", machine_id=THIS_MACHINE)
    DeviceRegistry().create("laptop", machine_id="machine-of-a-laptop")
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)
    DeviceRegistry().create("hub-box", machine_id=THIS_MACHINE)

    assert upload_restore(opened, archive_bytes, PASSPHRASE).status_code == 200

    assert restored_mark(config_dir) == {"device_id": own.id}


def test_a_backup_from_another_machine_hands_this_machine_the_old_hubs_row(
    client, monkeypatch
):
    opened, config_dir = client
    seed_config(config_dir)
    monkeypatch.setattr(settings_router, "machine_id", lambda: "machine-of-the-old-box")
    old_hub = DeviceRegistry().create("old-box", machine_id="machine-of-the-old-box")
    DeviceRegistry().create("laptop", machine_id="machine-of-a-laptop")
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)
    monkeypatch.setattr(settings_router, "machine_id", lambda: THIS_MACHINE)

    assert upload_restore(opened, archive_bytes, PASSPHRASE).status_code == 200

    assert restored_mark(config_dir) == {"device_id": old_hub.id}


def test_a_backup_naming_no_row_of_either_machine_leaves_the_join_a_new_row(client):
    opened, config_dir = client
    seed_config(config_dir)
    DeviceRegistry().create("laptop", machine_id="machine-of-a-laptop")
    archive_bytes = download_backup(opened)
    wipe_box(config_dir)

    assert upload_restore(opened, archive_bytes, PASSPHRASE).status_code == 200

    assert restored_mark(config_dir) == {"device_id": ""}


@pytest.mark.parametrize("edition_name", ["intl", "cn"])
def test_easytiers_source_is_linked_on_github_in_both_editions(
    monkeypatch, edition_name
):
    """Both editions link EasyTier's and CLIProxyAPI's upstream repositories."""
    from neutrino_hub.modules.easytier.constants import EASYTIER_VERSION

    monkeypatch.setattr(edition, "EDITION", edition_name)
    monkeypatch.setattr(settings_router, "hub_os", lambda: "linux")
    by_name = {credit.name: credit for credit in settings_router._acknowledgements()}

    assert by_name["EasyTier"].corresponding_source == (
        f"https://github.com/EasyTier/EasyTier/tree/v{EASYTIER_VERSION}"
    )
    assert by_name["CLIProxyAPI"].corresponding_source.startswith(
        "https://github.com/router-for-me/CLIProxyAPI/tree/v"
    )
