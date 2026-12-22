"""The own frp server's settings as ``config/overlay/frps.json`` stores them.

The token is sealed and never in the file in the clear; a box with no file,
or a file that does not read, has the way in off; the address is the
server's host at the public port, an IPv6 host in brackets.
"""

import json

import pytest

from neutrino_hub.modules.frp.config import (
    FrpConfig,
    FrpServerConfig,
    read_frps,
    read_way,
    write_frps,
)
from tests.conftest import unlock_vault


@pytest.fixture
def box(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    return tmp_path


def test_a_box_with_no_file_has_the_own_server_off_and_unnamed(box):
    config = read_frps()

    assert config.to_dict() == {
        "is_enabled": False,
        "host": "",
        "server_port": 7000,
        "token": {},
        "public_port": 8443,
        "is_tls_enabled": False,
    }
    assert (config.is_runnable, config.url, config.has_token) == (False, "", False)


def test_the_token_is_sealed_in_the_file_and_opens_again(box):
    config = FrpServerConfig(is_enabled=True, host="frp.example.net")
    config.set_token("lab-token")
    write_frps(config)

    text = (box / "overlay" / "frps.json").read_text()
    assert "lab-token" not in text
    assert read_frps().token() == "lab-token"
    assert json.loads(text)["host"] == "frp.example.net"


def test_an_empty_token_forgets_the_stored_one(box):
    config = FrpServerConfig(host="frp.example.net")
    config.set_token("lab-token")
    config.set_token("")

    assert (config.has_token, config.token()) == (False, "")


@pytest.mark.parametrize(
    ("host", "url"),
    [
        ("frp.example.net", "tcp://frp.example.net:8100"),
        ("2001:db8::9", "tcp://[2001:db8::9]:8100"),
        ("", ""),
    ],
)
def test_the_address_is_the_servers_host_at_the_public_port(host, url):
    assert FrpServerConfig(host=host, public_port=8100).url == url


def test_a_file_that_does_not_read_is_the_own_server_off(box):
    (box / "overlay").mkdir()
    (box / "overlay" / "frps.json").write_text('{"server_port": "seven"}')

    assert read_frps().is_enabled is False


def test_each_way_in_reads_from_its_own_file(box):
    assert isinstance(read_way("frps"), FrpServerConfig)
    assert isinstance(read_way("chmlfrp"), FrpConfig)
    assert read_way("chmlfrp").vendor == "chmlfrp"
