"""The AI provider registry: token references in, resolved keys out."""

import json
from pathlib import Path

import pytest

import neutrino_hub.utils.json_file
from neutrino_hub.modules.ai.constants import AI_PROVIDERS_PATH
from neutrino_hub.modules.ai.registry import AiProviderRegistry
from neutrino_hub.modules.credentials.vault import SecretVault
from tests.conftest import unlock_vault

GOLDEN_DIR = Path(__file__).parent / "golden"


@pytest.fixture()
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(neutrino_hub.utils.json_file, "UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    return tmp_path


def _stored_text(config_dir) -> str:
    return (config_dir / AI_PROVIDERS_PATH).read_text(encoding="utf-8")


def _token(value: str = "sk-ant-x") -> str:
    return SecretVault().add(kind="token", name="a key", secret={"value": value}).id


def test_add_and_list(config_dir):
    token_id = _token()
    record = AiProviderRegistry().add(
        name="Anthropic direct",
        kind="anthropic",
        base_url="",
        secret_id=token_id,
    )
    assert record.id
    stored = AiProviderRegistry().list_records()
    assert [r.name for r in stored] == ["Anthropic direct"]
    assert stored[0].secret_id == token_id
    assert AiProviderRegistry().open_api_key(stored[0]) == "sk-ant-x"


def test_only_the_reference_is_written_beside_the_provider(config_dir):
    token_id = _token("sk-plain")
    AiProviderRegistry().add(
        name="relay", kind="custom", base_url="", secret_id=token_id
    )
    text = _stored_text(config_dir)
    assert token_id in text
    assert "sk-plain" not in text


def test_add_without_a_reference_stores_none(config_dir):
    record = AiProviderRegistry().add(name="relay", kind="custom", base_url="")
    assert record.secret_id is None
    assert AiProviderRegistry().open_api_key(record) == ""


def test_an_untouched_update_keeps_the_reference(config_dir):
    token_id = _token()
    registry = AiProviderRegistry()
    record = registry.add(name="relay", kind="custom", base_url="", secret_id=token_id)
    registry.update(record.id, name="renamed")
    reloaded = AiProviderRegistry().get(record.id)
    assert reloaded is not None
    assert reloaded.name == "renamed"
    assert reloaded.secret_id == token_id


def test_update_repoints_or_clears_the_reference(config_dir):
    first = _token("old")
    second = _token("new")
    registry = AiProviderRegistry()
    record = registry.add(name="relay", kind="custom", base_url="", secret_id=first)

    registry.update(record.id, secret_id=second)
    reloaded = AiProviderRegistry().get(record.id)
    assert reloaded.secret_id == second
    assert AiProviderRegistry().open_api_key(reloaded) == "new"

    registry.update(record.id, secret_id=None)
    assert AiProviderRegistry().get(record.id).secret_id is None
    # The token itself is untouched: its lifecycle is the Credentials page's.
    assert SecretVault().get(second) is not None


def test_delete_leaves_the_token_in_the_vault(config_dir):
    token_id = _token()
    registry = AiProviderRegistry()
    record = registry.add(name="relay", kind="custom", base_url="", secret_id=token_id)
    registry.delete(record.id)
    assert json.loads(_stored_text(config_dir))["providers"] == []
    assert SecretVault().get(token_id) is not None


def test_unknown_kind_is_refused(config_dir):
    with pytest.raises(ValueError):
        AiProviderRegistry().add(name="x", kind="acme", base_url="")


def test_delete_unknown_id_raises(config_dir):
    with pytest.raises(KeyError):
        AiProviderRegistry().delete("nope")


def test_missing_file_reads_empty(config_dir):
    assert AiProviderRegistry().list_records() == []


def test_a_dangling_secret_reference_reads_as_no_key(config_dir):
    token_id = _token("sk-x")
    registry = AiProviderRegistry()
    record = registry.add(name="p", kind="openai", base_url="", secret_id=token_id)
    SecretVault().delete(token_id)

    assert AiProviderRegistry().open_api_key(record) == ""


def _added(*names) -> list:
    """Each new provider's id, one provider per name."""
    registry = AiProviderRegistry()
    return [registry.add(name=name, kind="custom", base_url="").id for name in names]


def _stored(config_dir) -> dict:
    return json.loads(_stored_text(config_dir))


def test_a_new_provider_is_a_level_of_its_own_at_the_end(config_dir):
    a, b = _added("a", "b")
    AiProviderRegistry().set_levels([[b, a]])
    (c,) = _added("c")

    assert AiProviderRegistry().levels([]) == [[b, a], [c]]


def test_the_levels_are_stored_and_the_providers_follow_them(config_dir):
    a, b, c = _added("a", "b", "c")

    AiProviderRegistry().set_levels([[c], [], ["ollama:x", a], [b]])

    assert _stored(config_dir)["levels"] == [[c], ["ollama:x", a], [b]]
    assert [entry["id"] for entry in _stored(config_dir)["providers"]] == [c, a, b]
    assert [record.id for record in AiProviderRegistry().list_records()] == [c, a, b]


def test_an_engine_the_levels_lack_is_a_level_of_its_own_at_the_top(config_dir):
    (a,) = _added("a")
    registry = AiProviderRegistry()

    assert registry.levels(["ollama:x", "ollama:y"]) == [
        ["ollama:x"],
        ["ollama:y"],
        [a],
    ]

    registry.set_levels([[a, "ollama:x"]])
    assert registry.levels(["ollama:x", "ollama:y"]) == [["ollama:y"], [a, "ollama:x"]]


def test_an_engine_that_does_not_serve_keeps_its_place(config_dir):
    (a,) = _added("a")
    AiProviderRegistry().set_levels([[a], ["ollama:x"]])
    AiProviderRegistry().update(a, name="renamed")

    assert AiProviderRegistry().levels([]) == [[a], ["ollama:x"]]


def test_a_removed_provider_leaves_its_level_and_an_empty_level_goes(config_dir):
    a, b, c = _added("a", "b", "c")
    registry = AiProviderRegistry()
    registry.set_levels([[a, b], [c]])

    registry.delete(a)
    assert AiProviderRegistry().levels([]) == [[b], [c]]
    registry.delete(b)
    assert AiProviderRegistry().levels([]) == [[c]]


def test_a_file_of_0_7_9_serves_each_provider_from_a_level_in_the_file_s_order(
    config_dir,
):
    """The file is 0.7.9's own, its ids counted up: it holds no levels."""
    golden = GOLDEN_DIR / "providers_0_7_9.json"
    path = config_dir / AI_PROVIDERS_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(golden.read_bytes())
    ids = [entry["id"] for entry in json.loads(golden.read_text())["providers"]]
    levels = [["ollama:x"], ["ollama:y"], *([id_] for id_ in ids)]

    registry = AiProviderRegistry()
    assert registry.levels(["ollama:x", "ollama:y"]) == levels
    assert [record.name for record in registry.list_records()] == [
        "last",
        "off",
        "anth",
        "nokey",
        "relay",
    ]
    assert path.read_bytes() == golden.read_bytes()

    registry.update(ids[1], is_enabled=True)
    assert _stored(config_dir)["levels"] == [[id_] for id_ in ids]
    assert AiProviderRegistry().levels(["ollama:x", "ollama:y"]) == levels
