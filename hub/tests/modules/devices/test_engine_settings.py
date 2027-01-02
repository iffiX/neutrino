"""The settings of an engine, as a test's result stores them."""

import pytest

from neutrino_hub.modules.devices.engine_settings import engine_settings
from neutrino_hub.modules.devices.module_table import engine_module_names

GPUS = [
    {"vendor": "nvidia", "name": "GeForce RTX 4070"},
    {"vendor": "nvidia", "name": "GeForce RTX 3060"},
]


def _values(stored, gpus=GPUS) -> dict:
    settings = engine_settings("ollama", version="0.40.16", stored=stored, gpus=gpus)
    return {setting["name"]: setting["value"] for setting in settings}


def test_ollama_has_its_version_and_its_four_settings_with_their_defaults():
    assert list(_values({}).items()) == [
        ("version", "0.40.16"),
        ("keep_alive", "30m"),
        ("context_length", 65536),
        ("answers", 1),
        ("gpus", "GeForce RTX 4070, GeForce RTX 3060"),
    ]


def test_the_gpus_are_the_ones_in_use():
    gpus = [
        {"vendor": "nvidia", "is_used": False},
        {"vendor": "nvidia", "is_used": True},
    ]
    stored = {"keep_alive": "1h", "context_length": 32768, "gpus": gpus}
    values = _values(stored)
    assert values["gpus"] == "GeForce RTX 3060"
    assert (values["keep_alive"], values["context_length"]) == ("1h", 32768)
    assert _values({}, gpus=[])["gpus"] == ""


@pytest.mark.parametrize("module", engine_module_names())
def test_every_engine_has_settings_to_store(module):
    assert engine_settings(module, version="1", stored={}, gpus=[])
