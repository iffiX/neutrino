"""The table of the gateway's plugins against everything made from a key.

What these pin: a row has the four fields and no other, every row has its
command folder and its two texts in each of the panel's languages, no two rows
share a key or a priority, and each name of a plugin comes from its key.
"""

import dataclasses
import json
import re
from pathlib import Path

import pytest

from neutrino_hub.modules.cliproxyapi.plugins import (
    CLIPROXYAPI_PLUGINS,
    CliproxyApiPlugin,
    no_settings,
    plugin_library_path,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]
PLUGIN_MODULE = REPOSITORY_ROOT / "third_party" / "cliproxyapi"
LOCALES = REPOSITORY_ROOT / "hub" / "frontend" / "src" / "locales"
LANGUAGES = ("de", "en", "ja", "ko", "ru", "tr", "zh-CN", "zh-TW")
STATE = {"config": None, "providers": [], "engines": []}


def _row(**overrides) -> CliproxyApiPlugin:
    fields = dict(
        key="schema_guard",
        priority=50,
        is_enabled_by_default=False,
        configure=no_settings,
    )
    return CliproxyApiPlugin(**{**fields, **overrides})


def test_a_row_has_four_fields_and_takes_no_other():
    assert [field.name for field in dataclasses.fields(CliproxyApiPlugin)] == [
        "key",
        "priority",
        "is_enabled_by_default",
        "configure",
    ]
    with pytest.raises(TypeError):
        _row(is_carried=True)


def test_every_name_of_a_plugin_comes_from_its_key(monkeypatch):
    row = _row()

    assert row.id == "neutrino-schema-guard"
    assert row.command == "neutrino_schema_guard"
    assert row.library("linux") == "neutrino-schema-guard.so"
    assert row.library("darwin") == "neutrino-schema-guard.dylib"
    assert row.library("windows") == "neutrino-schema-guard.dll"
    assert row.route("counts") == "/v0/management/plugins/neutrino-schema-guard/counts"
    monkeypatch.setattr(
        "neutrino_hub.modules.cliproxyapi.plugins.hub_os", lambda: "windows"
    )
    path = plugin_library_path(row)
    assert (path.parent.name, path.name) == ("plugins", "neutrino-schema-guard.dll")


def test_no_two_rows_share_a_key_or_a_priority():
    keys = [plugin.key for plugin in CLIPROXYAPI_PLUGINS]
    priorities = [plugin.priority for plugin in CLIPROXYAPI_PLUGINS]

    assert len(set(keys)) == len(keys)
    assert len(set(priorities)) == len(priorities)


@pytest.mark.parametrize("plugin", CLIPROXYAPI_PLUGINS, ids=lambda plugin: plugin.key)
def test_every_row_has_its_command_folder_and_gives_its_settings_as_a_dict(plugin):
    assert re.fullmatch(r"[a-z]+(_[a-z]+)*", plugin.key)
    assert (PLUGIN_MODULE / "cmd" / plugin.command / "main.go").is_file()
    assert isinstance(plugin.configure(STATE), dict)
    names = "".join(
        path.read_text(encoding="utf-8") for path in PLUGIN_MODULE.rglob("*.go")
    )
    assert f'PluginName = "{plugin.id}"' in names


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("plugin", CLIPROXYAPI_PLUGINS, ids=lambda plugin: plugin.key)
def test_every_row_has_its_two_texts_in_every_language(plugin, language):
    path = LOCALES / language / "modules.json"
    catalog = json.loads(path.read_text(encoding="utf-8"))

    assert catalog[f"ui.ai.plugin_{plugin.key}"].strip()
    assert catalog[f"ui.ai.plugin_{plugin.key}_about"].strip()


def test_the_languages_are_all_the_panel_has():
    assert sorted(path.name for path in LOCALES.iterdir()) == sorted(LANGUAGES)


def test_the_page_draws_the_plugins_it_is_sent_and_names_none():
    """Only the order of the answer places a row, and the texts come from the key."""
    source = (LOCALES.parent / "pages" / "ai_page.tsx").read_text(encoding="utf-8")

    assert "{plugins.map((plugin) => (" in source
    assert "t(`ui.ai.plugin_${plugin.key}`)" in source
    for plugin in CLIPROXYAPI_PLUGINS:
        assert f'"{plugin.key}"' not in source
