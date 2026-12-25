"""The panel's catalogs, held against each other and against the sources.

A key the current language has no sentence for falls back to English, so a
missing translation is invisible in a review and obvious to whoever reads the
panel in another language. These assert what cannot be seen by reading one
file: every language carries English's keys in the same file, fills the same
placeholders and leaves no sentence empty, and every key a source names is one
English has.
"""

import json
import re
from pathlib import Path

import pytest

from neutrino_hub.modules.channel.constants import CHANNEL_MODULE_STATES
from neutrino_hub.modules.devices.constants import (
    DEVICE_ARTIFACT_KIND_NPM,
    DEVICE_METHOD_CONTAINER,
    DEVICE_METHOD_HUB,
)
from neutrino_hub.modules.devices.manifests import (
    entry_artifacts,
    entry_method,
    load_module_manifests,
)
from neutrino_hub.web.constants import WEB_DEFAULT_LANGUAGE, WEB_LANGUAGES

FRONTEND_SRC_DIR = Path(__file__).resolve().parents[2] / "frontend/src"
LOCALES_DIR = FRONTEND_SRC_DIR / "locales"

# Anything that reads as a catalog key, wherever a source writes one: the call
# itself, and the tables of keys a page steps through.
KEY_PATTERN = re.compile(r'"((?:ui|state|code)\.[a-z0-9_]+(?:\.[a-z0-9_]+)*)"')
PLACEHOLDER_PATTERN = re.compile(r"\{(\w+)\}")

# The keys whose Chinese keeps 设备 or 电脑, by the device each names.
KEYS_KEEPING_DEVICE_WORDS = {
    "code.static_lease_address_invalid": "a host on a served network",
    "ui.clients.kind_panel_description": "a client device of the person's own",
    "ui.network.diagram_more_devices": "the hosts on a served network",
    "ui.network.inter_lan_description": "the hosts on the gateway's networks",
    "ui.network.upstream_hint": "a host naming the hub its gateway",
    "ui.overlay.peers_empty": "a NetBird peer",
    "ui.overlay.topology_more_devices": "the hosts on a served network",
    "ui.overlay.topology_no_devices": "the hosts on a served network",
    "ui.setup.port_lan": "the hosts on a served network",
    "ui.setup.vlan_tag": "the hosts on a served network",
    "ui.setup.proxy_lead_router": "the hosts on a served network",
    "ui.setup.install_title": "the device the browser runs on",
}


def catalog(language: str, name: str) -> dict:
    """One catalog file's sentences.

    Args:
        language: The language directory.
        name: The file name.

    Returns:
        The parsed object.
    """
    return json.loads((LOCALES_DIR / language / name).read_text(encoding="utf-8"))


def catalog_names() -> list:
    """Every catalog file name English carries."""
    return sorted(
        path.name for path in (LOCALES_DIR / WEB_DEFAULT_LANGUAGE).glob("*.json")
    )


def english_keys() -> set:
    """Every key English words."""
    keys: set = set()
    for name in catalog_names():
        keys |= set(catalog(WEB_DEFAULT_LANGUAGE, name))
    return keys


def source_paths() -> list:
    """Every TypeScript source that could name a key."""
    return sorted(
        path
        for pattern in ("*.ts", "*.tsx")
        for path in FRONTEND_SRC_DIR.rglob(pattern)
    )


@pytest.mark.parametrize("language", list(WEB_LANGUAGES))
def test_every_language_carries_the_same_files(language):
    assert sorted(path.name for path in (LOCALES_DIR / language).glob("*.json")) == (
        catalog_names()
    )


@pytest.mark.parametrize("name", catalog_names())
@pytest.mark.parametrize("language", list(WEB_LANGUAGES))
def test_every_file_carries_the_same_keys(language, name):
    assert set(catalog(language, name)) == set(catalog(WEB_DEFAULT_LANGUAGE, name))


@pytest.mark.parametrize("name", catalog_names())
@pytest.mark.parametrize("language", list(WEB_LANGUAGES))
def test_every_sentence_fills_the_same_placeholders(language, name):
    """A translation that drops `{url}` is a sentence missing its address."""
    english = catalog(WEB_DEFAULT_LANGUAGE, name)
    for key, sentence in catalog(language, name).items():
        assert set(PLACEHOLDER_PATTERN.findall(sentence)) == set(
            PLACEHOLDER_PATTERN.findall(english[key])
        ), key


@pytest.mark.parametrize("name", catalog_names())
@pytest.mark.parametrize("language", list(WEB_LANGUAGES))
def test_no_sentence_is_empty(language, name):
    for key, sentence in catalog(language, name).items():
        assert isinstance(sentence, str) and sentence.strip(), key


@pytest.mark.parametrize("name", catalog_names())
def test_chinese_names_a_computer_joined_to_the_hub_only_as_a_system(name):
    """Chinese writes 系统 for it and never 机器, 设备 or 电脑 (ui_text.md, "Names
    that are fixed"). 机器人, a chat bot, is another word, and a kept key names
    another device."""
    for key, sentence in catalog("zh-CN", name).items():
        assert "机器" not in sentence.replace("机器人", ""), key
        if key not in KEYS_KEEPING_DEVICE_WORDS:
            assert "设备" not in sentence and "电脑" not in sentence, key


def test_every_key_kept_with_a_device_word_still_has_one():
    sentences = {
        key: sentence
        for name in catalog_names()
        for key, sentence in catalog("zh-CN", name).items()
    }
    for key in KEYS_KEEPING_DEVICE_WORDS:
        assert "设备" in sentences[key] or "电脑" in sentences[key], key


@pytest.mark.parametrize("language", list(WEB_LANGUAGES))
def test_every_module_state_has_a_word(language):
    """The state table is closed on every surface; a tab wears one of these."""
    worded: set = set()
    for name in catalog_names():
        worded |= set(catalog(language, name))
    for state in CHANNEL_MODULE_STATES:
        assert f"state.{state}" in worded, state


# The steps of a module's task, by the params each sends, and the step
# locks a wait names (agent.md, "The steps" and "Step locks").
MODULE_STEP_PARAMS = {
    "packages": set(),
    "artifact": {"name"},
    "verify": set(),
    "switch": {"version"},
    "configure": set(),
    "account": {"account"},
    "npm": {"account"},
    "start": set(),
    "stop": set(),
    "uninstall": set(),
    "wait_module": {"module"},
    "pull": {"image"},
    "render": set(),
    "windows_features": set(),
    "restart": set(),
    "machine": set(),
    "first_start": set(),
    "update_check": set(),
    "replica_set": set(),
    "wait_app": set(),
    "admin": set(),
    "tex": set(),
    "guests": set(),
    "tools": {"account"},
}
MODULE_STEP_LOCKS = ("containers", "package_manager", "system_accounts")


@pytest.mark.parametrize("step", sorted(MODULE_STEP_PARAMS))
@pytest.mark.parametrize("language", list(WEB_LANGUAGES))
def test_every_step_of_a_module_task_is_worded_with_its_params(language, step):
    words = catalog(language, "modules.json")[f"ui.modules.step.{step}"]
    assert set(PLACEHOLDER_PATTERN.findall(words)) == MODULE_STEP_PARAMS[step]


@pytest.mark.parametrize("language", list(WEB_LANGUAGES))
def test_the_one_artifact_step_of_a_plan_is_worded_with_no_params(language):
    words = catalog(language, "modules.json")["ui.modules.step.artifact_alone"]
    assert PLACEHOLDER_PATTERN.findall(words) == []


# The step each artifact of an install method takes (agent.md, "The steps").
ARTIFACT_STEPS = {DEVICE_METHOD_HUB: "artifact", DEVICE_METHOD_CONTAINER: "pull"}


@pytest.mark.parametrize("language", list(WEB_LANGUAGES))
def test_every_artifact_step_of_an_entry_naming_several_has_its_own_words(language):
    words = catalog(language, "modules.json")
    for module, manifest in load_module_manifests().items():
        for entry in manifest["platforms"].values():
            step = ARTIFACT_STEPS.get(entry_method(entry))
            artifacts = entry_artifacts(manifest, entry)
            if step is None or len(artifacts) < 2:
                continue
            for artifact in artifacts:
                if artifact.get("kind") == DEVICE_ARTIFACT_KIND_NPM:
                    continue
                key = f"ui.modules.step.{step}.{module}.{artifact['name']}"
                assert key in words, key
                assert PLACEHOLDER_PATTERN.findall(words[key]) == [], key


@pytest.mark.parametrize("lock", MODULE_STEP_LOCKS)
@pytest.mark.parametrize("language", list(WEB_LANGUAGES))
def test_every_step_lock_is_worded(language, lock):
    assert f"ui.modules.lock.{lock}" in catalog(language, "modules.json")


@pytest.mark.parametrize("language", list(WEB_LANGUAGES))
def test_every_module_has_a_title_of_its_own(language):
    words = catalog(language, "modules.json")
    for module, manifest in load_module_manifests().items():
        if manifest.get("is_module", True):
            assert f"ui.module_title.{module}" in words, module


@pytest.mark.parametrize("name", catalog_names())
@pytest.mark.parametrize("language", list(WEB_LANGUAGES))
def test_no_module_tab_carries_an_owner_notice(language, name):
    """ui_text.md, "Software the owner installs": VS Code's terms are the one
    line that names a module's licence or says the owner installs it."""
    for key in catalog(language, name):
        assert not key.endswith(("owner_notice", "owner_notice_version")), key


@pytest.mark.parametrize(
    "language, in_use, remove_body",
    [
        (
            "en",
            "First uninstall what requires this module: {modules}.",
            "What runs as {account} stops: {modules}. "
            "Its AI tools go back to their own settings.",
        ),
        (
            "zh-CN",
            "先卸载依赖这个模块的“{modules}”。",
            "{modules} 不再以 {account} 运行，它的 AI 工具改回原来的设置。",
        ),
    ],
)
def test_a_sentence_of_a_module_list_reads_for_one_or_several(
    language, in_use, remove_body
):
    assert catalog(language, "codes.json")["code.module_in_use"] == in_use
    assert catalog(language, "modules.json")["ui.accounts.remove_body"] == remove_body


def test_every_key_a_source_names_is_one_english_words():
    worded = english_keys()
    for path in source_paths():
        for key in KEY_PATTERN.findall(path.read_text(encoding="utf-8")):
            assert key in worded, f"{key} in {path.name}"


def test_a_key_defined_in_two_files_carries_one_sentence():
    """The loader merges the files; a key worded twice must not differ."""
    for language in WEB_LANGUAGES:
        seen = {}
        for path in sorted((LOCALES_DIR / language).glob("*.json")):
            for key, value in json.loads(path.read_text(encoding="utf-8")).items():
                if key in seen and seen[key][1] != value:
                    raise AssertionError(
                        f"{language}: {key} is {seen[key][1]!r} in {seen[key][0]} "
                        f"and {value!r} in {path.name}"
                    )
                seen.setdefault(key, (path.name, value))
