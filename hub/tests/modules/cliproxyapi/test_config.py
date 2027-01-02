"""The gateway's stored settings: a client key is sealed, or it is not kept."""

import json

import pytest

import neutrino_hub.utils.json_file
from neutrino_hub.modules.cliproxyapi import config as config_module
from neutrino_hub.modules.cliproxyapi.config import (
    CliproxyApiClientKey,
    CliproxyApiConfig,
)
from neutrino_hub.modules.cliproxyapi.ops import load_config, save_config
from neutrino_hub.modules.cliproxyapi.plugins import (
    CliproxyApiPlugin,
    no_settings,
)
from neutrino_hub.exceptions import VaultLockedError
from neutrino_hub.utils.json_file import write_config
from tests.conftest import unlock_vault

CONFIG_RELATIVE = "cliproxyapi/cliproxyapi.json"


@pytest.fixture()
def box(tmp_path, monkeypatch):
    """A config root of its own, with the vault unlocked."""
    monkeypatch.setattr(neutrino_hub.utils.json_file, "UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    return tmp_path


def test_a_generated_key_seals_and_opens_again(box):
    key = CliproxyApiClientKey.generated("laptop")
    material = key.open_key()

    assert material
    assert key.name == "laptop"
    stored = key.to_dict()
    assert set(stored) == {"id", "name", "key_sealed", "created_at"}
    assert material not in json.dumps(stored)
    assert CliproxyApiClientKey.from_dict(stored).open_key() == material


def test_the_stored_file_carries_no_key_material(box):
    config = CliproxyApiConfig(client_keys=[CliproxyApiClientKey.generated("laptop")])
    material = config.client_keys[0].open_key()

    save_config(config)

    assert material not in (box / CONFIG_RELATIVE).read_text(encoding="utf-8")
    assert load_config().client_keys[0].open_key() == material


@pytest.mark.parametrize(
    "record",
    [
        {"id": "old", "name": "laptop", "key": "no-longer-a-shape"},
        {"id": "old", "name": "laptop"},
        {"id": "old", "name": "laptop", "key_sealed": {}},
        {"id": "old", "name": "laptop", "key_sealed": "not-an-object"},
    ],
)
def test_a_record_without_a_seal_is_dropped_on_load(box, record):
    kept = CliproxyApiClientKey.generated("desktop")
    write_config(
        CONFIG_RELATIVE,
        {"listen_port": 8317, "client_keys": [record, kept.to_dict()]},
    )

    loaded = load_config()

    assert loaded.listen_port == 8317
    assert [key.id for key in loaded.client_keys] == [kept.id]


def test_generating_a_key_needs_an_unlocked_vault(box, monkeypatch):
    monkeypatch.setattr(
        "neutrino_hub.utils.constants.UTILS_STATE_ROOT", box / "no-state"
    )
    with pytest.raises(VaultLockedError):
        CliproxyApiClientKey.generated("laptop")


def test_a_device_key_is_kept_by_device_and_counted_with_the_client_keys(box):
    config = CliproxyApiConfig(
        client_keys=[CliproxyApiClientKey.generated("laptop")],
        device_keys={"dev-1": CliproxyApiClientKey.generated("device/box")},
    )
    save_config(config)

    loaded = load_config()

    assert list(loaded.device_keys) == ["dev-1"]
    assert [key.name for key in loaded.gateway_keys()] == ["laptop", "device/box"]
    assert loaded.device_key_material() == [config.device_keys["dev-1"].open_key()]
    assert "key_sealed" in json.dumps(loaded.to_dict()["device_keys"])


def test_the_default_model_is_the_pick_while_served_and_else_the_first_by_name():
    picked = CliproxyApiConfig(default_model="m2")

    assert picked.resolved_default_model(["m1", "m2", "m3"]) == "m2"
    assert picked.resolved_default_model(["m1", "m3"]) == "m1"
    assert picked.resolved_default_model([]) == ""
    assert CliproxyApiConfig().resolved_default_model(["m1", "m2"]) == "m1"
    assert CliproxyApiConfig().resolved_default_model([]) == ""


def test_the_default_model_is_kept_in_the_file_while_the_gateway_does_not_serve_it(
    box,
):
    config = load_config()
    assert config.default_model == ""
    config.default_model = "m9"
    save_config(config)

    stored = json.loads((box / CONFIG_RELATIVE).read_text(encoding="utf-8"))
    assert stored["default_model"] == "m9"
    assert load_config().default_model == "m9"
    assert load_config().resolved_default_model(["m1"]) == "m1"


@pytest.fixture()
def two_plugins(monkeypatch):
    """A plugin that is on by default and one that is off."""
    rows = tuple(
        CliproxyApiPlugin(
            key=key,
            priority=priority,
            is_enabled_by_default=is_enabled,
            configure=no_settings,
        )
        for key, priority, is_enabled in (("first", 2, True), ("second", 1, False))
    )
    monkeypatch.setattr(config_module, "CLIPROXYAPI_PLUGINS", rows)
    return rows


def test_a_file_that_names_no_plugin_gives_each_its_default(box, two_plugins):
    """An upgrade from a version with no plugin reads such a file."""
    write_config(CONFIG_RELATIVE, {"listen_port": 8317, "client_keys": []})

    loaded = load_config()

    assert [loaded.is_plugin_enabled(row) for row in two_plugins] == [True, False]
    assert loaded.to_dict()["plugins"] == {}


def test_the_switches_moved_are_all_the_file_holds(box, two_plugins):
    config = load_config()

    assert config.switch_plugins({"first": True, "second": False}) is False
    assert config.switch_plugins({"first": False, "second": False}) is True
    save_config(config)

    stored = json.loads((box / CONFIG_RELATIVE).read_text(encoding="utf-8"))
    assert stored["plugins"] == {"first": {"is_enabled": False}}
    assert [load_config().is_plugin_enabled(row) for row in two_plugins] == [
        False,
        False,
    ]
    assert config.switch_plugins({"first": True}) is True
    assert config.to_dict()["plugins"] == {"first": {"is_enabled": True}}


@pytest.mark.parametrize(
    "held",
    [None, [], {"gone": {"is_enabled": False}}, {"first": False}, {"first": {}}],
)
def test_a_switch_that_is_not_the_table_s_is_dropped(box, two_plugins, held):
    write_config(CONFIG_RELATIVE, {"listen_port": 8317, "plugins": held})

    loaded = load_config()

    assert loaded.plugin_switches == {}
    assert loaded.to_dict()["plugins"] == {}


def test_a_key_the_table_does_not_have_moves_nothing(two_plugins):
    config = CliproxyApiConfig()

    with pytest.raises(KeyError):
        config.switch_plugins({"first": False, "gone": True})
    assert config.plugin_switches == {}
