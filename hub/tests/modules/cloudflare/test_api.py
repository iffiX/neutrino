"""Cloudflare's API as the hub calls it, against an account in memory.

What is pinned: every call carries the token as a bearer token and names
the hub, a refused token is ``cloudflare_token_refused`` with Cloudflare's
words, another failure is ``cloudflare_api_failed``, an unreachable API is
``cloudflare_unreachable``, a delete of something gone is no failure, and
no refusal's words hold the token.
"""

import pytest

from neutrino_hub.exceptions import CloudflareApiError
from neutrino_hub.modules.cloudflare.api import CloudflareApi
from neutrino_hub.modules.cloudflare.constants import CLOUDFLARE_USER_AGENT
from neutrino_hub.modules.frp.vendor_api import FrpHttpAnswer
from tests.modules.cloudflare.fake_cloudflare import (
    CLOUDFLARE_ACCOUNT,
    CLOUDFLARE_TOKEN,
    FakeCloudflare,
)


@pytest.fixture
def account():
    return FakeCloudflare()


def test_the_zones_are_listed_with_their_account(account):
    zones = CloudflareApi(CLOUDFLARE_TOKEN, transport=account).zones()

    assert [(zone.name, zone.account_id) for zone in zones] == [
        ("example.com", CLOUDFLARE_ACCOUNT),
        ("example.net", CLOUDFLARE_ACCOUNT),
    ]
    _method, _path, _body, headers = account.calls[0]
    assert headers["Authorization"] == f"Bearer {CLOUDFLARE_TOKEN}"
    assert headers["User-Agent"] == CLOUDFLARE_USER_AGENT


def test_a_refused_token_carries_cloudflares_words_and_not_the_token(account):
    with pytest.raises(CloudflareApiError) as refused:
        CloudflareApi("wrong", transport=account).zones()

    assert refused.value.code == "cloudflare_token_refused"
    assert refused.value.params == {
        "detail": "Cloudflare API 401: Invalid API Token (1000)"
    }
    assert "wrong" not in str(refused.value.params)


def test_a_token_of_another_shape_is_refused_whatever_the_status():
    def malformed(method, url, *, headers, body):
        return FrpHttpAnswer(
            status=400,
            headers={},
            body=b'{"success": false, "errors": [{"code": 6003, '
            b'"message": "Invalid request headers"}]}',
        )

    with pytest.raises(CloudflareApiError) as refused:
        CloudflareApi("not a token", transport=malformed).zones()

    assert refused.value.code == "cloudflare_token_refused"
    assert refused.value.params["detail"] == (
        "Cloudflare API 400: Invalid request headers (6003)"
    )


def test_an_unreachable_api_is_its_own_code(account):
    account.is_reachable = False

    with pytest.raises(CloudflareApiError) as refused:
        CloudflareApi(CLOUDFLARE_TOKEN, transport=account).zones()

    assert refused.value.code == "cloudflare_unreachable"


def test_the_tunnel_its_ingress_and_its_record(account):
    api = CloudflareApi(CLOUDFLARE_TOKEN, transport=account)

    tunnel_id = api.create_tunnel(CLOUDFLARE_ACCOUNT, "neutrino-hub-0a0b")
    token = api.tunnel_token(CLOUDFLARE_ACCOUNT, tunnel_id)
    api.put_ingress(
        CLOUDFLARE_ACCOUNT, tunnel_id, hostname="hub.example.com", port=18447
    )
    record_id = api.create_tunnel_record("z1", "hub.example.com", tunnel_id)

    assert token == f"tunnel-token-{tunnel_id}"
    created = [call for call in account.calls if call[0] == "POST"][0]
    assert created[2] == {"name": "neutrino-hub-0a0b", "config_src": "cloudflare"}
    assert account.tunnels[tunnel_id]["config"] == {
        "ingress": [
            {"hostname": "hub.example.com", "service": "tcp://127.0.0.1:18447"},
            {"service": "http_status:404"},
        ]
    }
    record = account.records[record_id]
    assert record["type"] == "CNAME"
    assert record["content"] == f"{tunnel_id}.cfargotunnel.com"
    assert record["proxied"] is True


def test_another_failure_carries_cloudflares_words(account):
    account.add_record("hub.example.com")
    api = CloudflareApi(CLOUDFLARE_TOKEN, transport=account)

    with pytest.raises(CloudflareApiError) as refused:
        api.create_tunnel_record("z1", "hub.example.com", "t9")

    assert refused.value.code == "cloudflare_api_failed"
    assert "(81053)" in refused.value.params["detail"]


def test_deleting_what_is_gone_is_no_failure(account):
    api = CloudflareApi(CLOUDFLARE_TOKEN, transport=account)

    api.delete_record("z1", "r404")
    api.delete_tunnel(CLOUDFLARE_ACCOUNT, "t404")

    assert [call[0] for call in account.calls] == ["DELETE", "DELETE", "DELETE"]
