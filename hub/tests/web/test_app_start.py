"""What the panel settles in config/ as it starts."""

import json

from neutrino_hub.web import app
from tests.conftest import unlock_vault


def _connections(tmp_path, monkeypatch, entries):
    config = tmp_path / "config"
    (config / "router").mkdir(parents=True)
    path = config / "router" / "connections.json"
    path.write_text(json.dumps({"connections": entries}))
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", config)
    return path


def test_the_start_seals_a_passphrase_an_earlier_version_kept_in_the_clear(
    monkeypatch, tmp_path
):
    unlock_vault(monkeypatch, tmp_path)
    path = _connections(
        tmp_path, monkeypatch, [{"ssid": "home", "psk": "hunter2hunter2"}]
    )

    app._seal_wifi_passphrases()

    stored = path.read_text()
    assert "hunter2hunter2" not in stored
    assert json.loads(stored)["connections"][0]["psk_sealed"]


def test_a_locked_vault_leaves_the_file_for_a_later_start(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path / "empty"
    )
    path = _connections(
        tmp_path, monkeypatch, [{"ssid": "home", "psk": "hunter2hunter2"}]
    )
    before = path.read_text()

    app._seal_wifi_passphrases()

    assert path.read_text() == before
