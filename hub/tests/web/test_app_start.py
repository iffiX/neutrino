"""What the panel settles in config/ as it starts."""

import json

import pytest

from neutrino_hub.exceptions import VaultLockedError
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


class _Applier:
    """The gateway applier, whose start answers or raises what it is given."""

    def __init__(self, outcome):
        self.outcome = outcome

    def settle_plugins(self) -> str:
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


@pytest.mark.parametrize(
    "outcome",
    ["", "reloaded", OSError("full"), ValueError("bad"), VaultLockedError()],
)
def test_no_trouble_with_the_gateway_s_plugins_stops_the_start(
    monkeypatch, caplog, outcome
):
    monkeypatch.setattr(app, "CliproxyApiConfigApplier", lambda: _Applier(outcome))
    caplog.set_level("INFO")

    app._settle_gateway_plugins()

    assert bool(caplog.records) is (outcome != "")
