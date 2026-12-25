"""What a network is, and what the panel refuses to store as one.

The secret is the whole of the network's security: it admits a node and keys
the traffic. So the sealing is pinned here, and so is every refusal that keeps
a name, an address or a peer from reaching the engine as something it would
read differently than it looks.
"""

import ipaddress

import pytest

from neutrino_hub.modules.easytier import config as easytier_config
from neutrino_hub.modules.easytier.config import (
    EasyTierConfig,
    generated_address,
    generated_name,
    generated_secret,
    validate_address,
    validate_config_server,
    validate_mode,
    validate_name,
    validate_network,
    validate_peer,
)
from tests.conftest import unlock_vault


@pytest.fixture
def vault(monkeypatch, tmp_path):
    """A box whose vault is open, so a secret can be sealed."""
    return unlock_vault(monkeypatch, tmp_path)


def test_the_secret_is_sealed_and_comes_back(vault):
    config = EasyTierConfig(network_name="neutrino-1234")
    config.set_secret("a-network-secret")

    assert config.secret() == "a-network-secret"
    assert "a-network-secret" not in str(config.to_dict())
    assert config.is_configured


def test_a_stored_network_survives_a_round_trip(vault):
    config = EasyTierConfig(
        network_name="neutrino-1234",
        address="10.0.0.1/24",
        peers=["tcp://198.51.100.7:11010"],
        exported_networks=["192.168.100.0/24"],
    )
    config.set_secret("a-network-secret")

    parsed = EasyTierConfig.from_dict(config.to_dict())

    assert parsed.network_name == "neutrino-1234"
    assert parsed.address == "10.0.0.1/24"
    assert parsed.peers == ["tcp://198.51.100.7:11010"]
    assert parsed.exported_networks == ["192.168.100.0/24"]
    assert parsed.secret() == "a-network-secret"


def test_a_box_with_no_network_is_not_configured():
    assert not EasyTierConfig().is_configured
    assert EasyTierConfig().secret() == ""


CONSOLE = "tcp://et-web.console.easytier.net:22020/etk_example"  # scan: allow


def test_the_console_address_is_sealed_with_its_mode_and_comes_back(vault):
    config = EasyTierConfig(mode="console", is_secure_mode=True)
    config.set_config_server(CONSOLE)

    parsed = EasyTierConfig.from_dict(config.to_dict())

    assert "etk_example" not in str(config.to_dict())
    assert parsed.is_console_mode
    assert parsed.is_secure_mode is True
    assert parsed.config_server() == CONSOLE
    assert parsed.is_configured


def test_console_mode_is_configured_by_its_address_alone(vault):
    config = EasyTierConfig(mode="console", network_name="neutrino-1234")
    config.set_secret("a-network-secret")

    assert not config.is_configured

    config.set_config_server(CONSOLE)
    config.clear_config_server()

    assert not config.has_config_server


def test_a_file_from_before_the_modes_reads_as_manual():
    config = EasyTierConfig.from_dict({"network_name": "neutrino-1234"})

    assert config.mode == "manual"
    assert config.is_secure_mode is False
    assert EasyTierConfig.from_dict({"mode": "other"}).mode == "manual"


@pytest.mark.parametrize(
    "address",
    [CONSOLE, "udp://127.0.0.1:22020/admin", "etk_example", "wss://[::1]:443/me"],
)
def test_a_console_address_or_a_bare_token_is_accepted(address):
    validate_config_server(address)


@pytest.mark.parametrize(
    "address",
    [
        "",
        "http://console.example.com:22020/etk_example",
        "tcp://console.example.com/etk_example",
        "tcp://console.example.com:22020/",
        "tcp://console.example.com:22020/etk example",
        "tcp://console.example.com:22020/etk$HOME",
        "tcp://console.example.com:22020/etk_example?x=1",
        "two words",
    ],
)
def test_anything_that_is_not_one_start_argument_is_refused(address):
    with pytest.raises(ValueError):
        validate_config_server(address)


def test_a_mode_that_is_not_one_is_refused():
    validate_mode("console")
    with pytest.raises(ValueError):
        validate_mode("cloud")


def test_an_empty_secret_is_refused(vault):
    with pytest.raises(ValueError):
        EasyTierConfig().set_secret("")


# --- generation -------------------------------------------------------------


def test_a_generated_network_is_its_own():
    assert generated_name() != generated_name()
    assert generated_secret() != generated_secret()
    assert len(generated_secret()) >= 24


def test_the_generated_address_is_a_random_slash24_in_ten_slash8():
    addresses = {generated_address(["192.168.100.0/24"]) for _ in range(20)}

    assert len(addresses) > 1
    for address in addresses:
        network = ipaddress.ip_interface(address).network
        assert ipaddress.ip_interface(address).ip == network.network_address + 1
        assert network.prefixlen == 24
        assert network.subnet_of(ipaddress.ip_network("10.0.0.0/8"))


def test_the_generated_address_avoids_the_first_networks_other_software_picks(
    monkeypatch,
):
    picks = iter([0, 0, 0, 1, 7, 9])
    monkeypatch.setattr(easytier_config.secrets, "randbelow", lambda n: next(picks))

    assert generated_address([]) == "10.7.9.1/24"


def test_the_generated_address_avoids_every_network_in_use(monkeypatch):
    picks = iter([5, 5, 5, 6])
    monkeypatch.setattr(easytier_config.secrets, "randbelow", lambda n: next(picks))

    assert generated_address(["10.5.5.0/24"]) == "10.5.6.1/24"


def test_with_every_random_pick_taken_the_first_free_slash24_is_given(monkeypatch):
    monkeypatch.setattr(easytier_config.secrets, "randbelow", lambda n: 0)

    assert generated_address(["10.0.2.0/23"]) == "10.0.4.1/24"


def test_with_ten_slash8_taken_no_address_is_given():
    with pytest.raises(ValueError):
        generated_address(["10.0.0.0/8"])


# --- refusals ---------------------------------------------------------------


@pytest.mark.parametrize("name", ["neutrino-1234", "home_net", "a"])
def test_a_name_the_whitelist_can_carry_is_taken(name):
    validate_name(name)


@pytest.mark.parametrize("name", ["", "two words", "star*", "a" * 65, "semi;colon"])
def test_a_name_that_could_hide_in_a_whitelist_is_refused(name):
    with pytest.raises(ValueError):
        validate_name(name)


@pytest.mark.parametrize("address", ["", "10.0.0.1/24", "10.13.2.9/16"])
def test_an_address_with_its_prefix_is_taken(address):
    validate_address(address)


@pytest.mark.parametrize("address", ["10.0.0.1", "not-an-address", "fd00::1/64"])
def test_an_address_the_engine_would_not_take_is_refused(address):
    with pytest.raises(ValueError):
        validate_address(address)


@pytest.mark.parametrize(
    "uri",
    [
        "tcp://198.51.100.7:11010",
        "udp://198.51.100.7:11010",
        "wss://relay.example.com:11012",
        "https://discovery.example.com/peer",
        "txt://network.example.com",
    ],
)
def test_an_address_the_engine_dials_is_taken(uri):
    validate_peer(uri)


@pytest.mark.parametrize(
    "uri", ["", "198.51.100.7:11010", "tcp://198.51.100.7", "ftp://example.com"]
)
def test_an_address_the_engine_would_not_dial_is_refused(uri):
    with pytest.raises(ValueError):
        validate_peer(uri)


def test_a_network_is_taken_and_the_whole_internet_is_not():
    validate_network("192.168.100.0/24")
    with pytest.raises(ValueError):
        validate_network("0.0.0.0/0")
    with pytest.raises(ValueError):
        validate_network("not-a-network")
