"""The ChmlFrp section's API against a fake QZhua Account and a fake ChmlFrp.

What is pinned: the login hands back the device code's page while it waits;
the view calls nobody, and a 0.7.4
token reads signed out with the tunnel kept; a logout revokes the refresh
token and forgets the sign-in; a refused renewal marks the sign-in expired
and refuses the list and the pick until the next login; the list and the
pick read ChmlFrp's tunnels and its node's INI under the bearer access
token.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.modules.frp import ops
from neutrino_hub.modules.frp.config import FrpConfig, read_frp, write_frp
from neutrino_hub.modules.frp.constants import (
    FRP_CHMLFRP,
    FRP_CHMLFRP_API,
    FRP_CHMLFRP_DEVICE_URL,
    FRP_CHMLFRP_REVOKE_URL,
    FRP_CHMLFRP_TOKEN_URL,
)
from neutrino_hub.modules.frp.ops import ChmlFrpLogin, frp_file
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.routers.hub import overlay_chmlfrp
from tests.conftest import unlock_vault
from tests.modules.frp.fake_vendors import (
    CHMLFRP_TOKEN,
    QZHUA_ACCESS_TOKEN,
    QZHUA_DEVICE_CODE,
    QZHUA_VERIFICATION_URL,
    FakeVendors,
    chmlfrp_sign_in,
    qzhua_error,
)


class FakeFrpMonitor:
    def __init__(self):
        self.state = "not_signed_in"

    def view(self) -> dict:
        return {"state": self.state, "last_error": "", "checked_at": ""}


class FakeRuntime:
    def __init__(self):
        self.settings = {"agent_listen_port": 8443}
        self.frp_monitors = {FRP_CHMLFRP: FakeFrpMonitor()}
        self.polls: list = []
        self.chmlfrp_login = ChmlFrpLogin(
            spawn=lambda target, args: self.polls.append(args[1].device_code),
        )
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


def signed_in(credential: str = "", **fields) -> FrpConfig:
    config = FrpConfig(vendor=FRP_CHMLFRP, is_enabled=True, **fields)
    config.set_credential(credential or chmlfrp_sign_in())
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
    assert view["is_login_expired"] is False
    assert view["login"] == {"state": "idle", "authorization_url": ""}
    assert vendors.requests == []


def test_a_0_7_4_token_reads_signed_out_and_keeps_the_tunnel(api):
    client, _, vendors = api
    signed_in(CHMLFRP_TOKEN, tunnel_id="73001", public_host="cq.example")

    view = client.get("/api/hub/overlay/chmlfrp").json()
    response = client.get("/api/hub/overlay/chmlfrp/tunnel")

    assert (view["is_signed_in"], view["is_login_expired"]) == (True, True)
    assert (view["tunnel_id"], view["is_enabled"]) == ("73001", True)
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "frp_not_signed_in"
    assert vendors.requests == []


def test_starting_the_login_answers_the_page_to_confirm_at(api):
    client, runtime, vendors = api

    view = client.post("/api/hub/overlay/chmlfrp/login/start").json()

    assert runtime.polls == [QZHUA_DEVICE_CODE]
    assert view["login"] == {
        "state": "waiting",
        "authorization_url": QZHUA_VERIFICATION_URL,
    }
    assert vendors.urls() == [FRP_CHMLFRP_DEVICE_URL]


def test_a_device_code_qzhua_account_refuses_is_502(api):
    client, _, vendors = api
    vendors.answers[("POST", FRP_CHMLFRP_DEVICE_URL)] = qzhua_error(
        "invalid_client", status=401
    )

    response = client.post("/api/hub/overlay/chmlfrp/login/start")

    assert response.status_code == 502
    assert response.json()["detail"] == {
        "code": "frp_vendor_unreachable",
        "params": {"title": "ChmlFrp", "detail": "HTTP 401: invalid_client"},
    }
    assert client.get("/api/hub/overlay/chmlfrp").json()["login"]["state"] == "failed"


def test_a_logout_revokes_the_refresh_token_and_forgets_the_tunnel(api):
    client, runtime, vendors = api
    signed_in(tunnel_id="73001", public_host="cq.chmlfrp.example", public_port=1)
    runtime.chmlfrp_login.is_expired = True

    view = client.post("/api/hub/overlay/chmlfrp/logout").json()

    assert (view["is_signed_in"], view["tunnel_id"], view["url"]) == (False, "", "")
    assert view["is_login_expired"] is False
    assert read_frp(FRP_CHMLFRP).is_enabled is True
    assert vendors.urls() == [FRP_CHMLFRP_REVOKE_URL]
    assert runtime.converged == 1


def test_the_list_holds_the_tcp_tunnels_to_the_connection_port(api):
    client, _, vendors = api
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
    assert vendors.urls().count(FRP_CHMLFRP_TOKEN_URL) == 1
    assert {
        headers["Authorization"]
        for _, url, headers, _ in vendors.requests
        if url.startswith(FRP_CHMLFRP_API)
    } == {f"Bearer {QZHUA_ACCESS_TOKEN}"}


def test_the_list_before_signing_in_is_frp_not_signed_in(api):
    client, _, _ = api

    response = client.get("/api/hub/overlay/chmlfrp/tunnel")

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "frp_not_signed_in"


def test_a_refused_renewal_marks_the_sign_in_expired_until_the_next(api):
    client, _, vendors = api
    signed_in(tunnel_id="73001")
    vendors.answers[("POST", FRP_CHMLFRP_TOKEN_URL)] = qzhua_error("invalid_grant")

    first = client.get("/api/hub/overlay/chmlfrp/tunnel")
    asked = len(vendors.requests)
    second = client.post(
        "/api/hub/overlay/chmlfrp/tunnel/set", json={"tunnel_id": "73001"}
    )

    for response in (first, second):
        assert response.status_code == 409
        assert response.json()["detail"] == {
            "code": "frp_not_signed_in",
            "params": {"title": "ChmlFrp"},
        }
    assert len(vendors.requests) == asked
    view = client.get("/api/hub/overlay/chmlfrp").json()
    assert (view["is_signed_in"], view["is_login_expired"]) == (True, True)
    assert read_frp(FRP_CHMLFRP).tunnel_id == "73001"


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
