"""The Wi-Fi networks the box knows, each passphrase sealed under the vault's data key."""

import json

from neutrino_hub.modules.router.connections import (
    RouterConnection,
    RouterConnectionSet,
    has_passphrase_in_clear,
)
from tests.conftest import unlock_vault


def test_a_passphrase_is_kept_sealed_and_read_back(monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)
    stored = RouterConnectionSet(
        connections=[RouterConnection(ssid="home", psk="hunter2hunter2")]
    ).to_dict()

    assert "hunter2hunter2" not in json.dumps(stored)
    assert "psk" not in stored["connections"][0]
    assert RouterConnectionSet.from_dict(stored).find("home").psk == "hunter2hunter2"


def test_an_unchanged_passphrase_keeps_its_seal(monkeypatch, tmp_path):
    """A write that changed nothing leaves the file as it was."""
    unlock_vault(monkeypatch, tmp_path)
    stored = RouterConnectionSet(
        connections=[RouterConnection(ssid="home", psk="hunter2hunter2")]
    ).to_dict()

    assert RouterConnectionSet.from_dict(stored).to_dict() == stored


def test_a_seal_opens_for_its_own_network_alone(monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)
    entry = RouterConnection(ssid="home", psk="hunter2hunter2").to_dict()
    entry["ssid"] = "office"

    assert RouterConnection.from_dict(entry).psk == ""


def test_a_locked_vault_keeps_the_seal_it_cannot_open(monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)
    stored = RouterConnection(ssid="home", psk="hunter2hunter2").to_dict()
    monkeypatch.setattr(
        "neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path / "empty"
    )

    read = RouterConnection.from_dict(stored)

    assert read.psk == ""
    assert not read.has_secret
    assert read.to_dict()["psk_sealed"] == stored["psk_sealed"]


def test_an_open_network_keeps_no_seal(monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)

    entry = RouterConnection(ssid="cafe", key_mgmt="NONE").to_dict()

    assert entry["psk_sealed"] == {}


def test_a_passphrase_an_earlier_version_kept_in_the_clear_is_read_and_sealed(
    monkeypatch, tmp_path
):
    unlock_vault(monkeypatch, tmp_path)
    earlier = {"connections": [{"ssid": "home", "psk": "hunter2hunter2"}]}

    assert has_passphrase_in_clear(earlier)
    sealed = RouterConnectionSet.from_dict(earlier).to_dict()

    assert not has_passphrase_in_clear(sealed)
    assert RouterConnectionSet.from_dict(sealed).find("home").psk == "hunter2hunter2"
