"""The Kimi Code module's configuration: one instance per account, its secret and the token derived from it."""

import base64
import hashlib
import hmac

import pytest

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.kimi_code.config import (
    KimiCodeConfig,
    cookie_key,
    instance_token,
    subprotocol_of,
)

SECRET = "instance-secret"  # scan: allow


def test_the_instances_parse_with_their_fields_in_order():
    parsed = KimiCodeConfig.from_dict(
        {
            "instances": [
                {
                    "account": "ann",
                    "secret": SECRET,
                    "local_name": "kimi-code-ann.m.localhost",
                    "cookie_name": "neutrino_0123456789ab",
                },
                {"account": "bob", "secret": "other", "password": "pw"},
                "not an instance",
            ]
        }
    )

    assert [
        (item.account, item.secret, item.password, item.local_name, item.cookie_name)
        for item in parsed.instances
    ] == [
        ("ann", SECRET, "", "kimi-code-ann.m.localhost", "neutrino_0123456789ab"),
        ("bob", "other", "pw", "", ""),
    ]
    parsed.validate()


@pytest.mark.parametrize(
    "instances, os_name, code, account",
    [
        ([{"account": "a b", "secret": "s"}], "linux", "account_invalid", "a b"),
        (
            [{"account": "ann", "secret": "s"}, {"account": "ANN", "secret": "t"}],
            "linux",
            "account_duplicate",
            "ANN",
        ),
        ([{"account": "ann"}], "linux", "secret_missing", "ann"),
        ([{"account": "ann", "secret": "s"}], "windows", "credential_missing", "ann"),
    ],
)
def test_a_refusal_names_the_first_problem(instances, os_name, code, account):
    with pytest.raises(ModuleApplyError) as refused:
        KimiCodeConfig.from_dict({"instances": instances}).validate(os_name=os_name)
    assert (refused.value.code, refused.value.params) == (code, {"account": account})


def test_the_token_and_the_cookie_key_are_derived_from_the_secret_apart():
    digest = hmac.new(
        SECRET.encode(), b"neutrino kimi_code token", hashlib.sha256
    ).digest()

    assert instance_token(SECRET) == base64.urlsafe_b64encode(digest).rstrip(
        b"="
    ).decode("ascii")
    assert len(cookie_key(SECRET)) == 32
    assert cookie_key(SECRET) != digest
    assert subprotocol_of("abc") == "kimi-code.bearer.abc"
