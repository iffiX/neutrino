"""DDNS's settings as config/overlay/ddns.json stores them."""

import pytest

from neutrino_hub.modules.ddns.config import (
    DdnsConfig,
    is_hostname_refused,
    is_subdomain_refused,
    read_ddns,
    write_ddns,
)
from neutrino_hub.utils.json_file import read_config
from tests.conftest import unlock_vault


@pytest.fixture
def config_dir(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    return tmp_path


def test_a_box_with_no_file_has_ddns_off(config_dir):
    config = read_ddns()

    assert config == DdnsConfig()
    assert config.provider == "cloudflare"
    assert config.public_port == 8443
    assert config.is_ipv4_enabled is True
    assert config.is_ipv6_enabled is False
    assert config.url == ""


def test_the_secret_is_stored_sealed_and_reads_back(config_dir):
    config = DdnsConfig(provider="aliyun", key_id="LTAI-id", zone="example.cn")
    config.set_secret("the-secret")
    write_ddns(config)

    stored = read_config("overlay/ddns.json")
    assert "the-secret" not in str(stored)
    assert stored["key_id"] == "LTAI-id"
    assert read_ddns().secret() == "the-secret"


def test_a_name_is_configured_with_its_credential_and_one_record():
    config = DdnsConfig(provider="dnspod", zone="example.cn", subdomain="home")
    config.secret_sealed = {"sealed": "x"}
    assert config.is_configured is False

    config.key_id = "AKID"
    assert config.is_configured is True
    assert config.url == "tcp://home.example.cn:8443"

    config.is_ipv4_enabled = False
    assert config.is_configured is False


def test_the_apex_is_the_domain_itself():
    config = DdnsConfig(zone="Example.com", subdomain="@", public_port=443)
    config.secret_sealed = {"sealed": "x"}

    assert config.full_name == "example.com"
    assert config.url == "tcp://example.com:443"


def test_hurricane_electric_is_configured_by_its_key_and_the_hostname():
    config = DdnsConfig(provider="he", zone="example.com", subdomain="www")
    config.secret_sealed = {"sealed": "x"}
    assert config.is_configured is False

    config.hostname = "Home.Example.com"
    assert config.is_configured is True
    assert config.full_name == "home.example.com"
    assert config.url == "tcp://home.example.com:8443"
    assert DdnsConfig.from_dict(config.to_dict()) == config


def test_forgetting_the_credential_clears_the_key_id():
    config = DdnsConfig(provider="aliyun", key_id="LTAI", secret_sealed={"a": "b"})

    config.forget_credential()

    assert (config.key_id, config.secret_sealed) == ("", {})


def test_a_file_naming_another_provider_reads_as_none(config_dir):
    (config_dir / "overlay").mkdir()
    (config_dir / "overlay" / "ddns.json").write_text('{"provider": "route53"}')

    assert read_ddns() == DdnsConfig()


@pytest.mark.parametrize(
    "subdomain, is_refused",
    [
        ("", False),
        ("@", False),
        ("home", False),
        ("a.b_c", False),
        ("-home", True),
        ("home .x", True),
        ("a..b", True),
        ("x" * 64, True),
    ],
)
def test_a_subdomain_is_at_or_host_name_labels(subdomain, is_refused):
    assert is_subdomain_refused(subdomain) is is_refused


@pytest.mark.parametrize(
    "hostname, is_refused",
    [
        ("", False),
        ("home.example.com", False),
        ("example.com", False),
        ("home", True),
        ("home..example.com", True),
        ("-home.example.com", True),
        ("home.example.com.", True),
        ("x" * 250 + ".com", True),
    ],
)
def test_a_hostname_is_two_host_name_labels_or_more(hostname, is_refused):
    assert is_hostname_refused(hostname) is is_refused
