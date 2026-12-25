"""The Services API: the apps, the entries of no app, declarations and codes.

What these pin: ``GET /api/hub/service`` answers ``apps``, a module's first,
then the declared, then the manual, each by title, with each entry's
``local_port``, 0 on an entry with none, and ``detail_code``, and
``services``, the entries of no app; no ``ssh`` entry and no row for a
machine's SSH server; ``terminals``, the machines' sessions with the owner's
name, oldest first; declaring an app with its entries answers
the list with it, a bad field ``declared_service_invalid {field}``;
removing and probing name the app by ``app_id``, an unknown one
``declared_service_unknown``; ``entry/open`` starts the entry's forward and
answers its port and token, each refusal under its status.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.modules.clients.registry import ClientRegistry
from neutrino_hub.modules.clients.services import AppOpen
from neutrino_hub.modules.devices.registry import DeviceRegistry
from neutrino_hub.modules.services.config import DeclaredAppRegistry
from neutrino_hub.modules.services.host_scope import HostScope
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web import shell_bridge
from neutrino_hub.web.app_forwards import AppForwardTarget
from neutrino_hub.web.routers.hub import service as services
from tests.conftest import FakeChannelSessions

DEVICE = "d1"
LAN = HostScope(
    id="192.168.100.0/24", cidr="192.168.100.0/24", hub_address="192.168.100.1"
)


class StubPublished:
    def __init__(self):
        self.expired = 0
        self.held_apps = [
            {
                "id": "zzz",
                "title": "Zed",
                "source": "manual",
                "device_id": DEVICE,
                "device_name": "argon",
                "local_name": "zed.argon.localhost",
                "description": "",
            },
            {
                "id": "gitea_d1",
                "title": "Gitea",
                "source": "module",
                "device_id": DEVICE,
                "device_name": "argon",
                "local_name": "gitea.argon.localhost",
                "description": "",
            },
        ]
        self.held_entries = [
            {
                "id": "gitea_d1_web",
                "type": "web",
                "title": "Gitea",
                "payload": {"url": "http://192.168.100.7:3000/"},
                "is_healthy": True,
                "source": "module",
                "description": "d",
                "description_code": "gitea_module",
                "description_params": {},
                "detail_code": None,
                "device_id": DEVICE,
                "app_id": "gitea_d1",
                "name": "web",
                "local_port": 25000,
            },
            {
                "id": "zzz_25565",
                "type": "port",
                "title": "Zed",
                "payload": {"host": "192.168.100.7", "port": 25565, "protocol": "tcp"},
                "is_healthy": False,
                "source": "manual",
                "description": "",
                "description_code": "container",
                "description_params": {},
                "detail_code": None,
                "device_id": DEVICE,
                "app_id": "zzz",
                "name": "25565",
                "local_port": 25001,
            },
            {
                "id": "ai",
                "type": "ai",
                "title": "AI",
                "payload": {
                    "endpoint": "http://192.168.100.1:8317",
                    "protocol": "openai",
                    "models": [],
                },
                "is_healthy": True,
                "source": "module",
                "description": "",
                "description_code": "ai_gateway",
                "description_params": {},
                "detail_code": None,
                "device_id": "",
                "app_id": "",
                "name": "",
                "local_port": 0,
            },
        ]

    def entries_for(self, scope):
        return list(self.held_entries)

    def apps(self):
        return list(self.held_apps)

    def expire(self):
        self.expired += 1


class Probe:
    def __init__(self):
        self.probed: list = []

    def probe(self, app):
        self.probed.append(app.id)
        return []


class StubForwards:
    """The app forwards as the route reaches them: each Open's target."""

    def __init__(self):
        self.opened: list = []
        self.is_full = False

    async def open(self, target):
        if self.is_full:
            raise OSError("no free port")
        self.opened.append(target)
        return 19000


class Runtime:
    def __init__(self):
        self.published_services = StubPublished()
        self.declared_probe = Probe()
        self.agent_sessions = FakeChannelSessions()
        self.app_forwards = StubForwards()
        self.device_hostname = {}

    def host_scopes(self):
        return [LAN]

    def device_names(self):
        return {DEVICE: "argon"}


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    app = FastAPI()
    app.include_router(services.router)
    app.dependency_overrides[require_session] = lambda: None
    runtime = Runtime()
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime


def test_the_list_is_the_apps_in_order_and_the_entries_of_no_app(api):
    client, _ = api

    body = client.get("/api/hub/service").json()

    assert [app["id"] for app in body["apps"]] == ["gitea_d1", "zzz"]
    assert body["apps"][0]["entries"] == [
        {
            "id": "gitea_d1_web",
            "name": "web",
            "type": "web",
            "payload": {"url": "http://192.168.100.7:3000/"},
            "is_healthy": True,
            "local_port": 25000,
            "detail_code": None,
            "guest_login": "app",
        }
    ]
    assert body["apps"][0]["local_name"] == "gitea.argon.localhost"
    assert [entry["id"] for entry in body["services"]] == ["ai"]
    assert body["services"][0]["app_id"] == ""


def test_an_entry_with_no_local_port_answers_0(api):
    client, runtime = api
    runtime.published_services.held_apps.append(
        {
            "id": "nas",
            "title": "NAS",
            "source": "declared",
            "device_id": "",
            "device_name": "",
            "local_name": "nas.hub.localhost",
            "description": "",
        }
    )
    runtime.published_services.held_entries.append(
        {
            "id": "nas_file_media",
            "type": "file",
            "title": "NAS",
            "payload": {"protocol": "smb", "host": "192.168.100.50", "share": "media"},
            "is_healthy": None,
            "source": "declared",
            "description": "",
            "description_code": "declared",
            "description_params": {},
            "detail_code": None,
            "device_id": "",
            "app_id": "nas",
            "name": "file_media",
        }
    )

    body = client.get("/api/hub/service").json()

    (nas,) = [app for app in body["apps"] if app["id"] == "nas"]
    assert [entry["local_port"] for entry in nas["entries"]] == [0]


def test_the_ssh_server_and_its_ssh_entries_are_not_on_the_page(api):
    client, runtime = api
    runtime.published_services.held_apps.append(
        {
            "id": "ssh_server_d1",
            "title": "SSH",
            "source": "module",
            "device_id": DEVICE,
            "device_name": "argon",
            "local_name": "ssh.argon.localhost",
            "description": "",
        }
    )
    runtime.published_services.held_entries.append(
        {
            "id": "ssh_server_d1_iffi",
            "type": "ssh",
            "title": "SSH (iffi)",
            "payload": {
                "host": "192.168.100.7",
                "port": 22000,
                "account": "iffi",
                "host_key_fingerprint": "SHA256:abc",
            },
            "is_healthy": True,
            "source": "module",
            "description": "",
            "description_code": "ssh_server_module",
            "description_params": {},
            "detail_code": None,
            "device_id": DEVICE,
            "app_id": "ssh_server_d1",
            "name": "iffi",
            "local_port": 26001,
        }
    )

    body = client.get("/api/hub/service").json()

    assert [app["id"] for app in body["apps"]] == ["gitea_d1", "zzz"]
    assert [entry["id"] for entry in body["services"]] == ["ai"]


def test_declaring_an_app_stores_it_and_answers_the_list(api):
    client, runtime = api

    answer = client.post(
        "/api/hub/service/declaration/add",
        json={
            "name": "NAS",
            "host": "192.168.100.50",
            "description": "",
            "entries": [
                {"type": "web", "port": 443, "scheme": "https"},
                {"type": "file", "share": "media"},
            ],
        },
    )

    assert answer.status_code == 200, answer.text
    (app,) = DeclaredAppRegistry().list_apps()
    assert [entry.name for entry in app.entries] == ["web_443", "file_media"]
    assert runtime.published_services.expired == 1


def test_a_bad_declaration_is_refused_by_field(api):
    client, _ = api

    answer = client.post(
        "/api/hub/service/declaration/add",
        json={"name": "x", "host": "h", "entries": [{"type": "web"}]},
    )

    assert answer.status_code == 400
    assert answer.json()["detail"] == {
        "code": "declared_service_invalid",
        "params": {"field": "entries.0.port"},
    }


def test_a_declaration_named_in_chinese_is_refused_naming_the_field(api):
    client, _ = api

    answer = client.post(
        "/api/hub/service/declaration/add",
        json={"name": "笔记", "host": "h", "entries": [{"type": "port", "port": 22}]},
    )

    assert answer.status_code == 400
    assert answer.json()["detail"] == {
        "code": "declared_service_name_invalid",
        "params": {"field": "name"},
    }
    assert DeclaredAppRegistry().list_apps() == []


def test_removing_and_probing_name_the_app(api):
    client, runtime = api
    app = DeclaredAppRegistry().add(
        name="NAS", host="h", entries=[{"type": "port", "port": 22}], description=""
    )

    probed = client.post("/api/hub/service/declaration/probe", json={"app_id": app.id})
    removed = client.post(
        "/api/hub/service/declaration/remove", json={"app_id": app.id}
    )
    unknown = client.post(
        "/api/hub/service/declaration/remove", json={"app_id": app.id}
    )

    assert probed.status_code == 200
    assert runtime.declared_probe.probed == [app.id]
    assert removed.status_code == 200
    assert DeclaredAppRegistry().list_apps() == []
    assert unknown.status_code == 404
    assert unknown.json()["detail"]["code"] == "declared_service_unknown"


def test_the_terminals_are_the_machines_sessions_oldest_first(api, monkeypatch):
    client, runtime = api
    lepton = DeviceRegistry().create("lepton")
    alice = ClientRegistry().create("alice")
    runtime.agent_sessions = FakeChannelSessions(online=[lepton.id])
    reports = {
        lepton.id: {
            "machine": {
                "sessions": [
                    {
                        "session_id": "s2",
                        "account": "iffi",
                        "started_at": 20,
                        "title": "htop",
                        "owner": f"client:{alice}",
                        "attached_count": 2,
                        "is_persistent": True,
                    },
                    {"session_id": "s1", "started_at": 10, "owner": "hub"},
                ]
            }
        },
    }
    monkeypatch.setattr(runtime.agent_sessions, "reports", lambda: reports)
    monkeypatch.setattr(shell_bridge, "hub_name", lambda: "Neutrino")

    terminals = client.get("/api/hub/service").json()["terminals"]

    assert [row["session_id"] for row in terminals] == ["s1", "s2"]
    assert terminals[1] == {
        "device_id": lepton.id,
        "device_name": "lepton",
        "session_id": "s2",
        "account": "iffi",
        "title": "htop",
        "started_at": 20,
        "owner_name": "alice",
        "attached_count": 2,
        "is_persistent": True,
        "is_shared": False,
    }
    assert terminals[0]["owner_name"] == "Neutrino"


def test_an_open_starts_the_entry_s_forward_and_answers_its_port_and_token(
    api, monkeypatch
):
    client, runtime = api
    opened = AppOpen(
        entry_id="code_server_d1_iffi_web",
        scheme="http",
        device_id=DEVICE,
        host="",
        port=8444,
        token="tkn-1",
        has_forwarder=True,
    )
    monkeypatch.setattr(
        services, "app_open", lambda runtime, entry_id: ("", {}, opened)
    )

    answer = client.post(
        "/api/hub/service/entry/open", json={"entry_id": "code_server_d1_iffi_web"}
    )

    assert answer.status_code == 200
    assert answer.json() == {"port": 19000, "token": "tkn-1"}
    assert runtime.app_forwards.opened == [
        AppForwardTarget(
            entry_id="code_server_d1_iffi_web",
            scheme="http",
            device_id=DEVICE,
            host="",
            port=8444,
            has_forwarder=True,
        )
    ]


@pytest.mark.parametrize(
    ("code", "params", "status"),
    [
        ("entry_unknown", {"entry_id": "x"}, 404),
        ("agent_offline", {"device": DEVICE}, 409),
        ("vault_locked", {}, 400),
    ],
)
def test_an_open_s_refusal_carries_its_status(api, monkeypatch, code, params, status):
    client, runtime = api
    monkeypatch.setattr(
        services, "app_open", lambda runtime, entry_id: (code, params, None)
    )

    answer = client.post("/api/hub/service/entry/open", json={"entry_id": "x"})

    assert answer.status_code == status
    assert answer.json()["detail"] == {"code": code, "params": params}
    assert runtime.app_forwards.opened == []


def test_an_open_with_no_free_port_is_forward_port_unavailable(api, monkeypatch):
    client, runtime = api
    opened = AppOpen(entry_id="e", scheme="http", device_id="", host="h", port=80)
    monkeypatch.setattr(
        services, "app_open", lambda runtime, entry_id: ("", {}, opened)
    )
    runtime.app_forwards.is_full = True

    answer = client.post("/api/hub/service/entry/open", json={"entry_id": "e"})

    assert answer.status_code == 409
    assert answer.json()["detail"] == {
        "code": "forward_port_unavailable",
        "params": {"minimum": 19000, "maximum": 19099},
    }
