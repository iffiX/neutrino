"""The addresses of the gateway's management API.

What these pin: nothing in the repository's Python names an address of the
gateway's own under ``/v0/management``, where the gateway keeps the routes its
plugins add and nothing else.
"""

import re
from pathlib import Path

from neutrino_hub.modules.cliproxyapi import constants

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]
SOURCE_ROOTS = (
    "hub/neutrino_hub",
    "agent/neutrino_agent",
    "client/desktop/neutrino_client",
    "packaging",
)
FIRST_PREFIX = re.compile(r"/v0/management(?!/plugins\b)")


def test_no_address_of_the_gateway_s_own_is_under_the_first_prefix():
    found = [
        f"{path.relative_to(REPOSITORY_ROOT)}:{number}"
        for root in SOURCE_ROOTS
        for path in sorted((REPOSITORY_ROOT / root).rglob("*.py"))
        for number, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1
        )
        if FIRST_PREFIX.search(line)
    ]

    assert found == []


def test_every_management_address_is_under_the_version_s_own_prefix():
    addresses = {
        name: value
        for name, value in vars(constants).items()
        if isinstance(value, str) and "/management" in value and "/" == value[0]
    }

    plugins = addresses.pop("CLIPROXYAPI_PLUGINS_PATH")
    assert plugins == "/v0/management/plugins"
    assert len(addresses) >= 12
    for name, value in addresses.items():
        assert value.startswith("/v8/management"), name
