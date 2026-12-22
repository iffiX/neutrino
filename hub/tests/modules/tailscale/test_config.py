"""The stored OAuth client: the checks on what is typed, and the sealed
secret."""

import pytest

from neutrino_hub.modules.tailscale.config import (
    TailscaleConfig,
    checked_client_id,
    checked_tag,
    read_tailscale,
    write_tailscale,
)
from neutrino_hub.utils.json_file import read_config
from tests.conftest import unlock_vault


@pytest.mark.parametrize(
    ("typed", "stored"),
    [
        ("tag:neutrino", "tag:neutrino"),
        (" neutrino ", "tag:neutrino"),
        ("tag:a-1", "tag:a-1"),
    ],
)
def test_a_tag_is_stored_with_its_prefix(typed, stored):
    assert checked_tag(typed) == stored


@pytest.mark.parametrize(
    "typed", ["", "tag:", "tag:-x", "tag:a b", "tag:a_b", "tag:" + "a" * 64]
)
def test_a_tag_tailscale_does_not_take_is_refused(typed):
    with pytest.raises(ValueError) as raised:
        checked_tag(typed)

    assert raised.value.args == ("tailscale_invalid", "tag")


@pytest.mark.parametrize("typed", ["", "a b", "x" * 129])
def test_a_client_id_tailscale_does_not_take_is_refused(typed):
    with pytest.raises(ValueError) as raised:
        checked_client_id(typed)

    assert raised.value.args == ("tailscale_invalid", "client_id")


def test_the_secret_is_sealed_and_never_in_the_file(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    config = TailscaleConfig(client_id="kClient", tag="tag:neutrino")
    config.set_client_secret("tskey-client-secret-words")  # scan: allow

    write_tailscale(config)

    stored = read_config("overlay/tailscale.json")
    assert "tskey-client-secret-words" not in str(stored)  # scan: allow
    again = read_tailscale()
    assert again.is_configured
    assert again.client_secret() == "tskey-client-secret-words"  # scan: allow


def test_forgetting_clears_the_whole_client():
    config = TailscaleConfig(
        client_id="kClient", client_secret_sealed={"x": 1}, tag="tag:n"
    )

    config.forget()

    assert config == TailscaleConfig()


def test_an_empty_secret_forgets_the_kept_one():
    config = TailscaleConfig(client_secret_sealed={"x": 1})

    config.set_client_secret("")

    assert not config.has_client_secret


def test_a_missing_or_broken_file_reads_as_none(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    assert read_tailscale() == TailscaleConfig()
    (tmp_path / "overlay").mkdir()
    (tmp_path / "overlay" / "tailscale.json").write_text("{")
    assert read_tailscale() == TailscaleConfig()
