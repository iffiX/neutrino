"""The CodeBuddy Code module's configuration: one instance per account, each with its secret.

What these pin: the instances parse in their order with their fields; a
bad or repeated account, a missing secret and, on Windows, a missing login
are refused; the page's password is derived from the secret alone, 43
characters of base64url, the same for the same secret.
"""

import pytest

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.codebuddy_code.config import (
    CodebuddyCodeConfig,
    page_password,
)

SECRET = "instance-secret"  # scan: allow


def test_the_instances_parse_with_their_fields():
    parsed = CodebuddyCodeConfig.from_dict(
        {
            "instances": [
                {
                    "account": "ann",
                    "secret": SECRET,
                    "password": "pw",
                    "local_name": "codebuddy-ann.m.localhost",
                    "cookie_name": "neutrino_0123",
                },
                "not an instance",
            ]
        }
    )

    (instance,) = parsed.instances
    assert (instance.account, instance.secret, instance.password) == (
        "ann",
        SECRET,
        "pw",
    )
    assert (instance.local_name, instance.cookie_name, instance.port) == (
        "codebuddy-ann.m.localhost",
        "neutrino_0123",
        0,
    )
    parsed.validate(os_name="windows")


@pytest.mark.parametrize(
    "instances, os_name, code",
    [
        ([{"account": "a b", "secret": SECRET}], "linux", "account_invalid"),
        (
            [
                {"account": "ann", "secret": SECRET},
                {"account": "ANN", "secret": SECRET},
            ],
            "linux",
            "account_duplicate",
        ),
        ([{"account": "ann"}], "linux", "secret_missing"),
        ([{"account": "ann", "secret": SECRET}], "windows", "credential_missing"),
    ],
)
def test_a_configuration_that_does_not_hold_is_refused(instances, os_name, code):
    with pytest.raises(ModuleApplyError) as refused:
        CodebuddyCodeConfig.from_dict({"instances": instances}).validate(
            os_name=os_name
        )

    assert refused.value.code == code


def test_the_page_s_password_is_derived_from_the_secret():
    password = page_password(SECRET)

    assert password == page_password(SECRET)
    assert password != page_password(SECRET + "x")
    assert len(password) == 43
    assert "=" not in password and "+" not in password and "/" not in password
