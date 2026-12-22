"""Cloudflare Tunnel's stored settings: both tokens sealed, the hostname and
the address the way in adds."""

import json

from neutrino_hub.modules.cloudflare.config import (
    CloudflareConfig,
    read_cloudflare,
    write_cloudflare,
)
from tests.conftest import unlock_vault


def _configured() -> CloudflareConfig:
    config = CloudflareConfig(
        is_enabled=True,
        account_id="acc1",
        zone="example.com",
        zone_id="z1",
        subdomain="hub",
        tunnel_id="t1",
        tunnel_name="neutrino-hub-0a0b",
        record_id="r1",
    )
    config.set_token("the-api-token")
    config.set_tunnel_token("the-tunnel-token")
    return config


def test_both_tokens_are_stored_sealed_and_read_back(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)

    write_cloudflare(_configured())

    text = (tmp_path / "overlay" / "cloudflare.json").read_text()
    assert "the-api-token" not in text and "the-tunnel-token" not in text
    stored = read_cloudflare()
    assert stored.token() == "the-api-token"
    assert stored.tunnel_token() == "the-tunnel-token"
    assert set(json.loads(text)) == set(CloudflareConfig().to_dict())


def test_the_address_is_cf_and_needs_every_part(monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)
    config = _configured()

    assert config.url == "cf://hub.example.com"
    config.record_id = ""
    assert config.url == ""


def test_forgetting_keeps_the_switch_alone(monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)
    config = _configured()

    config.forget()

    assert config == CloudflareConfig(is_enabled=True)


def test_a_box_with_no_file_has_the_way_in_off(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)

    assert read_cloudflare() == CloudflareConfig()
