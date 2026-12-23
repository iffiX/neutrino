"""The DDNS section's API, with the converge step replaced and the providers
faked.

What is pinned is what the routes store and refuse, when they read the
credential's domains, and that every write runs the converge step and wakes
the updater.
"""

import subprocess

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.modules.ddns.config import DdnsConfig, read_ddns, write_ddns
from neutrino_hub.modules.ddns.ops import DdnsUpdater
from neutrino_hub.modules.ddns.provider_api import provider_api
from neutrino_hub.utils.json_file import read_config
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.routers.hub import overlay_ddns as ddns_router
from tests.conftest import unlock_vault
from tests.modules.ddns.fake_providers import (
    FakeAliyun,
    FakeCloudflare,
    FakeHe,
    json_answer,
)


class FakeRuntime:
    """The DDNS routes' runtime: a real updater on fake providers."""

    def __init__(self):
        self.converged = 0
        self.refusal: Exception | None = None
        self.wakes = 0
        self.fakes = {
            "cloudflare": FakeCloudflare(["example.com", "example.org"]),
            "aliyun": FakeAliyun(["example.cn"]),
            "he": FakeHe({("home.example.com", "A"): "1.2.3.1"}),
        }
        self.ddns_updater = DdnsUpdater(
            fetch_text=self.fetch_text, network_of=lambda: None, api_of=self.api_of
        )
        self.ddns_updater.wake = self.wake

    def fetch_text(self, url, *, limit_bytes):
        return "1.2.3.7"

    def api_of(self, provider, *, key_id, secret):
        return provider_api(
            provider, key_id=key_id, secret=secret, transport=self.fakes[provider]
        )

    def wake(self) -> None:
        self.wakes += 1

    async def converge_network(self, *, only=None):
        self.converged += 1
        if self.refusal is not None:
            raise self.refusal
        return []


@pytest.fixture
def api(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    runtime = FakeRuntime()
    app = FastAPI()
    app.include_router(ddns_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime


def settings(**changes) -> dict:
    body = {
        "provider": "cloudflare",
        "zone": "",
        "subdomain": "",
        "public_port": 8443,
        "is_ipv4_enabled": True,
        "is_ipv6_enabled": False,
        "key_id": "",
        "secret": "",
    }
    body.update(changes)
    return body


def test_an_unset_ddns_reads_off_and_not_configured(api):
    client, _ = api

    assert client.get("/api/hub/overlay/ddns").json() == {
        "is_enabled": False,
        "provider": "cloudflare",
        "zones": [],
        "is_zone_list_refused": False,
        "zone": "",
        "subdomain": "",
        "hostname": "",
        "public_port": 8443,
        "is_ipv4_enabled": True,
        "is_ipv6_enabled": False,
        "key_id": "",
        "has_secret": False,
        "url": "",
        "state": "disabled",
        "ipv4": "",
        "ipv6": "",
        "updated_at": "",
        "last_error": "",
    }


def test_saving_a_token_stores_it_sealed_and_lists_its_domains(api):
    client, runtime = api

    view = client.post(
        "/api/hub/overlay/ddns/set", json=settings(secret="  the-token ")
    ).json()

    assert view["has_secret"] is True
    assert view["zones"] == ["example.com", "example.org"]
    assert view["is_zone_list_refused"] is False
    assert "the-token" not in str(read_config("overlay/ddns.json"))
    assert read_ddns().secret() == "the-token"
    assert runtime.converged == 1
    assert runtime.wakes == 1
    headers = runtime.fakes["cloudflare"].requests[0][2]
    assert headers["Authorization"] == "Bearer the-token"


def test_picking_a_domain_and_a_name_gives_the_address(api):
    client, runtime = api
    client.post("/api/hub/overlay/ddns/set", json=settings(secret="the-token"))

    view = client.post(
        "/api/hub/overlay/ddns/set",
        json=settings(zone="Example.com", subdomain="Home", public_port=443),
    ).json()

    assert (view["zone"], view["subdomain"]) == ("example.com", "home")
    assert view["url"] == "tcp://home.example.com:443"
    assert view["has_secret"] is True
    assert len(runtime.fakes["cloudflare"].requests) == 1


def test_a_domain_the_credential_does_not_list_is_refused(api):
    client, _ = api
    client.post("/api/hub/overlay/ddns/set", json=settings(secret="the-token"))

    response = client.post(
        "/api/hub/overlay/ddns/set",
        json=settings(zone="example.net", subdomain="home"),
    )

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "ddns_zone_unknown",
        "params": {"zone": "example.net"},
    }
    assert read_ddns().zone == ""


@pytest.mark.parametrize("subdomain", ["-home", "a b", "a..b"])
def test_a_subdomain_that_names_no_record_is_refused(api, subdomain):
    client, _ = api

    response = client.post(
        "/api/hub/overlay/ddns/set", json=settings(subdomain=subdomain)
    )

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "ddns_subdomain_invalid"


def test_a_port_out_of_range_is_refused(api):
    client, _ = api

    response = client.post("/api/hub/overlay/ddns/set", json=settings(public_port=0))

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "port_out_of_range",
        "params": {"minimum": 1, "maximum": 65535, "value": 0},
    }


def test_a_token_refused_the_list_is_saved_and_says_so(api):
    client, runtime = api
    runtime.fakes["cloudflare"].list_refusal = json_answer(
        403, {"success": False, "errors": [{"code": 9109, "message": "Unauthorized"}]}
    )

    view = client.post(
        "/api/hub/overlay/ddns/set", json=settings(secret="the-token")
    ).json()

    assert view["is_zone_list_refused"] is True
    assert view["zones"] == []
    assert view["has_secret"] is True


def test_a_provider_that_does_not_answer_stores_nothing(api):
    client, runtime = api

    def down(method, url, *, headers, body):
        raise ConnectionError("timed out")

    runtime.fakes["cloudflare"] = down

    response = client.post(
        "/api/hub/overlay/ddns/set", json=settings(secret="the-token")
    )

    assert response.status_code == 502
    assert response.json()["detail"] == {
        "code": "ddns_provider_unreachable",
        "params": {"title": "Cloudflare", "detail": "timed out"},
    }
    assert read_ddns().has_secret is False
    assert runtime.converged == 0


def test_aliyun_needs_its_key_id_beside_the_secret(api):
    client, runtime = api

    view = client.post(
        "/api/hub/overlay/ddns/set",
        json=settings(provider="aliyun", secret="aliyun-secret"),
    ).json()
    assert view["zones"] == []
    assert runtime.fakes["aliyun"].requests == []

    view = client.post(
        "/api/hub/overlay/ddns/set",
        json=settings(provider="aliyun", key_id="LTAI-id", zone="", subdomain="@"),
    ).json()

    assert view["key_id"] == "LTAI-id"
    assert view["zones"] == ["example.cn"]


def test_another_provider_does_not_keep_the_stored_secret(api):
    client, _ = api
    client.post("/api/hub/overlay/ddns/set", json=settings(secret="the-token"))

    view = client.post(
        "/api/hub/overlay/ddns/set", json=settings(provider="aliyun", key_id="x")
    ).json()

    assert view["provider"] == "aliyun"
    assert view["has_secret"] is False
    assert view["zones"] == []


def test_the_switch_is_kept_by_a_save(api):
    client, _ = api
    write_ddns(DdnsConfig(is_enabled=True))

    view = client.post("/api/hub/overlay/ddns/set", json=settings()).json()

    assert view["is_enabled"] is True
    assert view["state"] == "not_configured"


def test_replacing_the_secret_reads_the_new_ones_domains(api):
    client, runtime = api
    client.post("/api/hub/overlay/ddns/set", json=settings(secret="the-token"))

    view = client.post(
        "/api/hub/overlay/ddns/secret/set",
        json={"secret": "another-token"},  # scan: allow
    ).json()

    assert read_ddns().secret() == "another-token"
    assert view["zones"] == ["example.com", "example.org"]
    assert len(runtime.fakes["cloudflare"].requests) == 2


def test_forgetting_the_secret_forgets_the_key_id_and_the_address(api):
    client, runtime = api
    client.post(
        "/api/hub/overlay/ddns/set",
        json=settings(provider="aliyun", key_id="LTAI-id", secret="s"),
    )
    client.post(
        "/api/hub/overlay/ddns/set",
        json=settings(provider="aliyun", zone="example.cn", subdomain="@"),
    )

    view = client.post("/api/hub/overlay/ddns/secret/set", json={"secret": ""}).json()

    assert (view["has_secret"], view["key_id"], view["url"]) == (False, "", "")
    assert view["zone"] == "example.cn"
    assert runtime.converged == 3


def test_a_converge_that_fails_is_refused_and_still_wakes_the_updater(api):
    client, runtime = api
    runtime.refusal = subprocess.CalledProcessError(1, ["nft"], stderr="bad")

    response = client.post("/api/hub/overlay/ddns/set", json=settings())

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "ddns_apply_failed"
    assert runtime.wakes == 1


def test_hurricane_electric_takes_the_hostname_and_reads_no_list(api):
    client, runtime = api

    view = client.post(
        "/api/hub/overlay/ddns/set",
        json=settings(
            provider="he",
            hostname=" Home.Example.com ",
            zone="example.com",
            subdomain="www",
            key_id="ignored",
            secret="he-key",
        ),
    ).json()

    assert (view["provider"], view["hostname"]) == ("he", "home.example.com")
    assert (view["zone"], view["subdomain"], view["key_id"]) == ("", "", "")
    assert view["zones"] == []
    assert view["has_secret"] is True
    assert view["url"] == "tcp://home.example.com:8443"
    assert runtime.fakes["he"].requests == []
    assert read_ddns().secret() == "he-key"
    assert runtime.wakes == 1


def test_a_hostname_that_is_not_a_full_name_is_refused(api):
    client, _ = api

    answer = client.post(
        "/api/hub/overlay/ddns/set", json=settings(provider="he", hostname="home")
    )

    assert answer.status_code == 400
    assert answer.json()["detail"] == {
        "code": "ddns_hostname_invalid",
        "params": {"hostname": "home"},
    }
