"""The Cloudflare Tunnel section's API against an account in memory.

What is pinned: a token is stored sealed only once Cloudflare lists its
zones; a zone and a subdomain set the tunnel, its ingress and its record up
and give cloudflared its token; a name the person holds is refused and
leaves the state ``hostname_taken``; forgetting stops cloudflared and
deletes the record and the tunnel, and a token Cloudflare refuses is
forgotten all the same; the view lists the zones once after the hub starts.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.modules.cloudflare.config import (
    CloudflareConfig,
    read_cloudflare,
    write_cloudflare,
)
from neutrino_hub.modules.cloudflare.ops import CloudflareStatus
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.routers.hub import overlay_cloudflare
from tests.conftest import unlock_vault
from tests.modules.cloudflare.fake_cloudflare import CLOUDFLARE_TOKEN, FakeCloudflare
from tests.modules.cloudflare.test_ops import FakeController


class FakeRuntime:
    def __init__(self):
        self.cloudflare_status = CloudflareStatus(
            controller=FakeController(), metrics=lambda: ""
        )
        self.cloudflare_zones = None
        self.converged = 0
        self.applied: list = []

    async def converge_network(self, *, only=None):
        self.converged += 1
        return []

    def apply_cloudflare(self, *, config=None, is_restarted=False):
        stored = read_cloudflare() if config is None else config
        self.applied.append((stored.is_enabled and stored.is_configured, is_restarted))
        return ""


@pytest.fixture
def api(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    account = FakeCloudflare()
    monkeypatch.setattr("neutrino_hub.modules.cloudflare.api.http_call", account)
    monkeypatch.setattr(overlay_cloudflare, "hub_name", lambda: "lab")
    runtime = FakeRuntime()
    app = FastAPI()
    app.include_router(overlay_cloudflare.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime, account


def _set(client, **body):
    return client.post("/api/hub/overlay/cloudflare/set", json=body)


def test_a_token_alone_is_kept_sealed_and_lists_the_zones(api, tmp_path):
    client, runtime, account = api

    view = _set(client, token=f" {CLOUDFLARE_TOKEN} ").json()

    assert view["has_token"] is True
    assert view["zones"] == ["example.com", "example.net"]
    assert view["state"] == "disabled"
    assert read_cloudflare().token() == CLOUDFLARE_TOKEN
    assert (
        CLOUDFLARE_TOKEN not in (tmp_path / "overlay" / "cloudflare.json").read_text()
    )
    assert account.tunnels == {}


def test_a_refused_token_is_not_kept(api):
    client, _, _ = api

    response = _set(client, token="wrong")

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "cloudflare_token_refused"
    assert read_cloudflare().has_token is False


def test_no_token_at_all_is_refused(api):
    client, _, _ = api

    response = _set(client, zone="example.com", subdomain="hub")

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "cloudflare_no_token"


def test_a_hostname_sets_the_tunnel_up_and_restarts_cloudflared(api):
    client, runtime, account = api
    config = CloudflareConfig(is_enabled=True)
    write_cloudflare(config)

    view = _set(
        client, token=CLOUDFLARE_TOKEN, zone="example.com", subdomain="Hub"
    ).json()

    stored = read_cloudflare()
    assert view["url"] == "cf://hub.example.com"
    assert view["tunnel_name"].startswith("neutrino-lab-")
    assert view["state"] == "connecting"
    assert stored.tunnel_token() == f"tunnel-token-{stored.tunnel_id}"
    assert list(account.records) == [stored.record_id]
    assert runtime.applied == [(True, True)]
    assert runtime.converged == 1


def test_a_name_the_person_holds_is_refused_and_named_in_the_state(api):
    client, runtime, account = api
    write_cloudflare(CloudflareConfig(is_enabled=True))
    account.add_record("hub.example.com", "A", "203.0.113.9")

    response = _set(client, token=CLOUDFLARE_TOKEN, zone="example.com", subdomain="hub")

    assert response.status_code == 409
    assert response.json()["detail"] == {
        "code": "cloudflare_hostname_taken",
        "params": {"hostname": "hub.example.com", "detail": "A 203.0.113.9"},
    }
    view = client.get("/api/hub/overlay/cloudflare").json()
    assert view["state"] == "hostname_taken"
    assert view["last_error"] == "A 203.0.113.9"
    assert read_cloudflare().has_token is True


def test_a_bad_subdomain_is_refused_before_cloudflare_is_called(api):
    client, _, account = api

    response = _set(client, token=CLOUDFLARE_TOKEN, zone="example.com", subdomain="a_b")

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "cloudflare_subdomain_invalid"
    assert account.calls == []


def test_forgetting_deletes_the_record_and_the_tunnel(api):
    client, runtime, account = api
    _set(client, token=CLOUDFLARE_TOKEN, zone="example.com", subdomain="hub")

    view = client.post(
        "/api/hub/overlay/cloudflare/token/set", json={"token": ""}
    ).json()

    assert view["has_token"] is False and view["url"] == ""
    assert account.records == {} and account.tunnels == {}
    assert read_cloudflare() == CloudflareConfig()
    assert runtime.applied[-2][0] is False


def test_a_refused_token_is_forgotten_all_the_same(api):
    client, _, account = api
    _set(client, token=CLOUDFLARE_TOKEN, zone="example.com", subdomain="hub")
    config = read_cloudflare()
    config.set_token("revoked")
    write_cloudflare(config)

    response = client.post("/api/hub/overlay/cloudflare/token/set", json={"token": ""})

    assert response.status_code == 200
    assert read_cloudflare().has_token is False
    assert len(account.tunnels) == 1


def test_an_unreachable_cloudflare_keeps_every_setting(api):
    client, _, account = api
    _set(client, token=CLOUDFLARE_TOKEN, zone="example.com", subdomain="hub")
    account.is_reachable = False

    response = client.post("/api/hub/overlay/cloudflare/token/set", json={"token": ""})

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "cloudflare_unreachable"
    assert read_cloudflare().is_configured


def test_the_view_lists_the_zones_once_after_the_start(api):
    client, runtime, account = api
    config = CloudflareConfig()
    config.set_token(CLOUDFLARE_TOKEN)
    write_cloudflare(config)

    first = client.get("/api/hub/overlay/cloudflare").json()
    client.get("/api/hub/overlay/cloudflare")

    assert first["zones"] == ["example.com", "example.net"]
    assert len(account.calls) == 1
