"""The own frp server section's API.

What is pinned: the view reads the file and the monitor, a save validates
the host and the ports, keeps a stored token unless a new one is given and
never stores it in the clear, and every save and token change starts frpc
again and converges.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.modules.frp.config import FrpServerConfig, read_frps, write_frps
from neutrino_hub.modules.frp.constants import FRP_SERVER
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.routers.hub import overlay_frps
from tests.conftest import unlock_vault

SETTINGS = {
    "host": "frp.example.net",
    "server_port": 7000,
    "token": "lab-token",
    "public_port": 8100,
    "is_tls_enabled": True,
}


class FakeFrpMonitor:
    def __init__(self):
        self.state = "not_configured"

    def view(self) -> dict:
        return {"state": self.state, "last_error": "", "checked_at": ""}


class FakeRuntime:
    def __init__(self):
        self.frp_monitors = {FRP_SERVER: FakeFrpMonitor()}
        self.converged = 0
        self.applied: list = []

    async def converge_network(self, *, only=None):
        self.converged += 1
        return []

    def apply_frp(self, vendor, *, is_restarted=False):
        self.applied.append((vendor, is_restarted))
        return ""


@pytest.fixture
def api(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    runtime = FakeRuntime()
    app = FastAPI()
    app.include_router(overlay_frps.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime


def test_a_new_hubs_view_is_off_and_not_configured(api):
    client, _ = api

    assert client.get("/api/hub/overlay/frps").json() == {
        "is_enabled": False,
        "host": "",
        "server_port": 7000,
        "has_token": False,
        "public_port": 8443,
        "is_tls_enabled": False,
        "url": "",
        "state": "not_configured",
        "last_error": "",
        "checked_at": "",
    }


def test_a_save_stores_the_server_seals_the_token_and_restarts(api, tmp_path):
    client, runtime = api

    view = client.post("/api/hub/overlay/frps/set", json=SETTINGS).json()

    assert view["url"] == "tcp://frp.example.net:8100"
    assert (view["has_token"], view["is_tls_enabled"]) == (True, True)
    assert "lab-token" not in str(view)
    assert read_frps().token() == "lab-token"
    assert "lab-token" not in (tmp_path / "overlay" / "frps.json").read_text()
    assert runtime.applied == [(FRP_SERVER, True)]
    assert runtime.converged == 1


def test_a_save_with_no_token_keeps_the_stored_one(api):
    client, _ = api
    client.post("/api/hub/overlay/frps/set", json=SETTINGS)

    client.post(
        "/api/hub/overlay/frps/set",
        json={**SETTINGS, "token": "", "public_port": 8200},
    )

    stored = read_frps()
    assert (stored.token(), stored.public_port) == ("lab-token", 8200)


def test_a_save_keeps_the_switch_as_it_is(api):
    client, _ = api
    write_frps(FrpServerConfig(is_enabled=True))

    client.post("/api/hub/overlay/frps/set", json=SETTINGS)

    assert read_frps().is_enabled is True


@pytest.mark.parametrize("host", ["frp example", "-o", "a/b", "x" * 300])
def test_a_host_that_is_no_name_nor_address_is_refused(api, host):
    client, runtime = api

    response = client.post("/api/hub/overlay/frps/set", json={**SETTINGS, "host": host})

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "frps_host_invalid",
        "params": {"host": host},
    }
    assert runtime.applied == []


@pytest.mark.parametrize("field", ["server_port", "public_port"])
@pytest.mark.parametrize("value", [0, 65536])
def test_a_port_outside_the_range_is_refused(api, field, value):
    client, _ = api

    response = client.post("/api/hub/overlay/frps/set", json={**SETTINGS, field: value})

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "port_out_of_range",
        "params": {"minimum": 1, "maximum": 65535, "value": value},
    }


def test_forgetting_the_token_restarts_frpc_without_one(api):
    client, runtime = api
    client.post("/api/hub/overlay/frps/set", json=SETTINGS)

    view = client.post("/api/hub/overlay/frps/token/set", json={"token": ""}).json()

    assert view["has_token"] is False
    assert read_frps().has_token is False
    assert read_frps().host == "frp.example.net"
    assert runtime.applied[-1] == (FRP_SERVER, True)


def test_a_new_token_replaces_the_stored_one(api):
    client, _ = api
    client.post("/api/hub/overlay/frps/set", json=SETTINGS)

    client.post("/api/hub/overlay/frps/token/set", json={"token": " other "})

    assert read_frps().token() == "other"


def test_a_frpc_that_will_not_start_is_overlay_switch_failed(api):
    client, runtime = api

    def refuse(vendor, *, is_restarted=False):
        raise OSError("no room for frpc.toml")

    runtime.apply_frp = refuse

    response = client.post("/api/hub/overlay/frps/set", json=SETTINGS)

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "overlay_switch_failed"
