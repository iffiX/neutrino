"""Tailscale's API from its documented shapes: the token, the key, and each
refusal's code."""

import pytest

from neutrino_hub.exceptions import TailscaleApiError
from neutrino_hub.modules.tailscale.api import TailscaleApi, key_description
from tests.modules.tailscale.fake_tailscale import (
    FAKE_CLIENT_ID,
    FAKE_CLIENT_SECRET,
    FAKE_KEY,
    FakeTailscale,
    json_answer,
)


def api_over(fake, secret=FAKE_CLIENT_SECRET) -> TailscaleApi:
    return TailscaleApi(client_id=FAKE_CLIENT_ID, client_secret=secret, transport=fake)


def test_a_key_is_one_time_approved_and_tagged():
    fake = FakeTailscale()

    key = api_over(fake).mint_key(tag="tag:neutrino", name="hub")

    assert key.key == FAKE_KEY
    assert key.key_id == "kFakeKey1CNTRL"
    (body,) = fake.sent_key_bodies()
    assert body["capabilities"]["devices"]["create"] == {
        "reusable": False,
        "ephemeral": False,
        "preauthorized": True,
        "tags": ["tag:neutrino"],
    }
    assert body["expirySeconds"] == 24 * 60 * 60
    assert body["description"] == "neutrino-hub"


def test_every_request_names_the_hub_and_the_token_is_a_client_grant():
    fake = FakeTailscale()

    api_over(fake).mint_key(tag="tag:neutrino", name="hub")

    token_call, key_call = fake.calls
    assert token_call[1] == "https://api.tailscale.com/api/v2/oauth/token"
    assert b"grant_type=client_credentials" in token_call[3]
    assert key_call[1] == "https://api.tailscale.com/api/v2/tailnet/-/keys"
    assert all(call[2]["User-Agent"] == "neutrino-hub" for call in fake.calls)


def test_a_refused_client_is_oauth_refused():
    with pytest.raises(TailscaleApiError) as raised:
        api_over(FakeTailscale(), secret="wrong").mint_key(tag="tag:n", name="hub")

    assert raised.value.code == "tailscale_oauth_refused"
    assert "invalid_client" in raised.value.detail


def test_a_tag_the_client_may_not_give_is_tag_refused():
    fake = FakeTailscale()
    fake.key_answer = json_answer(
        400, {"message": "requested tags [tag:nope] are invalid or not permitted"}
    )

    with pytest.raises(TailscaleApiError) as raised:
        api_over(fake).mint_key(tag="tag:nope", name="hub")

    assert raised.value.code == "tailscale_tag_refused"
    assert raised.value.detail.startswith("400: requested tags")


def test_a_client_without_the_scope_is_oauth_refused():
    fake = FakeTailscale()
    fake.key_answer = json_answer(
        403, {"message": "calling actor does not have enough permissions"}
    )

    with pytest.raises(TailscaleApiError) as raised:
        api_over(fake).mint_key(tag="tag:neutrino", name="hub")

    assert raised.value.code == "tailscale_oauth_refused"


@pytest.mark.parametrize("is_down", [True, False])
def test_no_answer_or_a_server_error_is_unreachable(is_down):
    fake = FakeTailscale()
    fake.is_down = is_down
    fake.key_answer = json_answer(503, {"message": "try later"})

    with pytest.raises(TailscaleApiError) as raised:
        api_over(fake).mint_key(tag="tag:neutrino", name="hub")

    assert raised.value.code == "tailscale_unreachable"


def test_an_answer_with_no_key_is_unreachable():
    fake = FakeTailscale()
    fake.key_answer = json_answer(200, {"id": "k1"})

    with pytest.raises(TailscaleApiError) as raised:
        api_over(fake).mint_key(tag="tag:neutrino", name="hub")

    assert raised.value.code == "tailscale_unreachable"


@pytest.mark.parametrize(
    ("name", "description"),
    [
        ("hub", "neutrino-hub"),
        ("Xiao Ming's phone", "neutrino-Xiao-Ming-s-phone"),
        ("小明", "neutrino"),
        ("x" * 80, "neutrino-" + "x" * 41),
    ],
)
def test_a_description_holds_only_what_tailscale_takes(name, description):
    assert key_description(name) == description
