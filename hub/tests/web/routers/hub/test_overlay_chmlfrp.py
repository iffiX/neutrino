"""The ChmlFrp section's API against a fake ChmlFrp.

What is pinned: the token is stored sealed only once ChmlFrp accepts it, a
refused one is ``frp_credential_refused``, forgetting it clears the picked
tunnel, the view calls nobody, and the list and the pick read ChmlFrp's
tunnels and its node's INI.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.modules.frp import ops
from neutrino_hub.modules.frp.config import FrpConfig, read_frp, write_frp
from neutrino_hub.modules.frp.constants import FRP_CHMLFRP, FRP_CHMLFRP_API
from neutrino_hub.modules.frp.ops import frp_file
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.routers.hub import overlay_chmlfrp
from tests.conftest import unlock_vault
from tests.modules.frp.fake_vendors import CHMLFRP_TOKEN, FakeVendors, chmlfrp_answer


class FakeFrpMonitor:
    def __init__(self):
        self.state = "not_signed_in"

    def view(self) -> dict:
        return {"state": self.state, "last_error": "", "checked_at": ""}


class FakeRuntime:
    def __init__(self):
        self.settings = {"agent_listen_port": 8443}
        self.frp_monitors = {FRP_CHMLFRP: FakeFrpMonitor()}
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
    monkeypatch.setattr(ops, "UTILS_STATE_ROOT", tmp_path / "state")
    vendors = FakeVendors()
    monkeypatch.setattr("neutrino_hub.modules.frp.vendor_api.http_call", vendors)
    monkeypatch.setattr(ops, "connect_ms", lambda host, port: 17)
    runtime = FakeRuntime()
    app = FastAPI()
    app.include_router(overlay_chmlfrp.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime, vendors


def signed_in(**fields) -> FrpConfig:
    config = FrpConfig(vendor=FRP_CHMLFRP, is_enabled=True, **fields)
    config.set_credential(CHMLFRP_TOKEN)
    write_frp(config)
    return config


def test_the_view_reads_the_file_and_calls_nobody(api):
    client, _, vendors = api
    signed_in(
        tunnel_id="73001",
        node_name="重庆联通",
        local_port=8443,
        public_host="cq.chmlfrp.example",
        public_port=45678,
    )

    view = client.get("/api/hub/overlay/chmlfrp").json()

    assert view["url"] == "tcp://cq.chmlfrp.example:45678"
    assert view["console_url"] == "https://panel.chmlfrp.net/"
    assert (view["is_signed_in"], view["node_name"]) == (True, "重庆联通")
    assert vendors.requests == []


def test_an_accepted_token_is_stored_sealed_and_converges(api, tmp_path):
    client, runtime, vendors = api

    response = client.post(
        "/api/hub/overlay/chmlfrp/access_key/set",
        json={"access_key": f" {CHMLFRP_TOKEN} "},
    )

    assert response.status_code == 200
    assert response.json()["is_signed_in"] is True
    assert read_frp(FRP_CHMLFRP).credential() == CHMLFRP_TOKEN
    assert CHMLFRP_TOKEN not in (tmp_path / "overlay" / "chmlfrp.json").read_text()
    assert vendors.urls() == [f"{FRP_CHMLFRP_API}/userinfo"]
    assert runtime.converged == 1


def test_a_token_chmlfrp_refuses_is_not_stored(api):
    client, runtime, vendors = api
    vendors.answers[("GET", f"{FRP_CHMLFRP_API}/userinfo")] = chmlfrp_answer(
        None, code=401, msg="无效的登录状态"
    )

    response = client.post(
        "/api/hub/overlay/chmlfrp/access_key/set", json={"access_key": "wrong"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "frp_credential_refused",
        "params": {"title": "ChmlFrp"},
    }
    assert read_frp(FRP_CHMLFRP).is_signed_in is False
    assert runtime.converged == 0


def test_forgetting_the_token_clears_the_tunnel_and_calls_nobody(api):
    client, _, vendors = api
    signed_in(tunnel_id="73001", public_host="cq.chmlfrp.example", public_port=1)

    response = client.post(
        "/api/hub/overlay/chmlfrp/access_key/set", json={"access_key": ""}
    )

    assert response.json()["is_signed_in"] is False
    assert read_frp(FRP_CHMLFRP).tunnel_id == ""
    assert vendors.requests == []


def test_the_list_holds_the_tcp_tunnels_to_the_connection_port(api):
    client, _, _ = api
    signed_in(tunnel_id="73004")

    tunnels = client.get("/api/hub/overlay/chmlfrp/tunnel").json()["tunnels"]

    assert [
        (row["name"], row["region"], row["latency_ms"], row["is_picked"])
        for row in tunnels
    ] == [
        ("neutrino", "mainland", 17, False),
        ("hk", "hk_mo_tw", 17, True),
        ("london", "abroad", 17, False),
    ]


def test_the_list_before_signing_in_is_frp_not_signed_in(api):
    client, _, _ = api

    response = client.get("/api/hub/overlay/chmlfrp/tunnel")

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "frp_not_signed_in"


def test_picking_a_tunnel_writes_frpcs_file_stores_it_and_restarts(api):
    client, runtime, _ = api
    signed_in()

    response = client.post(
        "/api/hub/overlay/chmlfrp/tunnel/set", json={"tunnel_id": "73001"}
    )

    assert response.status_code == 200
    stored = read_frp(FRP_CHMLFRP)
    assert (stored.tunnel_id, stored.public_host, stored.public_port) == (
        "73001",
        "cq.chmlfrp.example",
        45678,
    )
    assert "localPort = 18445" in frp_file(FRP_CHMLFRP).read_text()
    assert runtime.applied == [(FRP_CHMLFRP, True)]
    assert runtime.converged == 1


def test_picking_an_unknown_tunnel_is_frp_tunnel_unknown(api):
    client, _, _ = api
    signed_in()

    response = client.post(
        "/api/hub/overlay/chmlfrp/tunnel/set", json={"tunnel_id": "73003"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "frp_tunnel_unknown",
        "params": {"title": "ChmlFrp", "tunnel_id": "73003"},
    }
