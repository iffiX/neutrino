"""The YAML renderer: provider buckets, aliases, and what gets left out."""

import re

import pytest
import yaml

from neutrino_hub.modules.cliproxyapi.config import CliproxyApiConfig
from neutrino_hub.modules.cliproxyapi.constants import CLIPROXYAPI_PLUGIN_DIR
from neutrino_hub.modules.cliproxyapi.plugins import CliproxyApiPlugin, no_settings
from neutrino_hub.modules.cliproxyapi.renderer import CliproxyApiConfigRenderer
from neutrino_hub.modules.ai.registry import AiProviderRecord


def _provider(**overrides) -> AiProviderRecord:
    base = dict(
        id="p1",
        name="Anthropic direct",
        kind="anthropic",
        base_url="",
        secret_id="s1",
        is_enabled=True,
        models=[],
        created_at="2026-01-01T00:00:00+00:00",
    )
    base.update(overrides)
    return AiProviderRecord(**base)


def _render(
    providers,
    api_keys,
    management_key: str = "",
    order: "list | None" = None,
    engines: "list | tuple" = (),
) -> dict:
    """The document, the providers serving in the list's order unless one is given."""
    text = CliproxyApiConfigRenderer(
        config=CliproxyApiConfig(listen_port=8317),
        providers=providers,
        api_keys=api_keys,
        client_keys=["client-key-1"],
        management_key=management_key,
        order=[provider.id for provider in providers] if order is None else order,
        engines=engines,
    ).render()
    return yaml.safe_load(text)


def test_the_container_modules_keys_follow_the_client_keys():
    text = CliproxyApiConfigRenderer(
        config=CliproxyApiConfig(listen_port=8317),
        providers=[],
        api_keys={},
        client_keys=["client-key-1"],
        management_key="",
        order=[],
        module_keys=["module-key-1"],
    ).render()

    assert yaml.safe_load(text)["api-keys"] == ["client-key-1", "module-key-1"]


def test_kinds_land_in_their_blocks():
    document = _render(
        [
            _provider(),
            _provider(id="p2", kind="openai"),
            _provider(id="p3", kind="gemini"),
            _provider(
                id="p4",
                kind="custom",
                name="My Relay",
                base_url="https://relay.example/v1",
            ),
        ],
        {"p1": "sk-x", "p2": "sk-o", "p3": "AI-g", "p4": "rk"},
    )
    assert document["claude-api-key"][0]["api-key"] == "sk-x"
    assert document["codex-api-key"][0]["api-key"] == "sk-o"
    assert document["gemini-api-key"][0]["api-key"] == "AI-g"
    compat = document["openai-compatibility"][0]
    assert compat["name"] == "my-relay"
    assert compat["api-key-entries"] == [{"api-key": "rk"}]
    assert document["api-keys"] == ["client-key-1"]
    assert document["port"] == 8317


def test_the_gateway_listens_on_the_loopback_alone():
    document = _render([], {})
    assert document["host"] == "127.0.0.1"


def test_the_accounts_requests_are_compressed():
    assert _render([], {})["upstream"] == {
        "claude": {"upstream-request-compression": True},
        "codex": {"upstream-request-compression": True},
    }


@pytest.mark.parametrize(
    ("status", "text", "is_rested"),
    [
        (426, "", False),
        (426, '{"error": {"message": "websocket unavailable"}}', False),
        (503, "upstream is busy\ntry later", False),
        (403, "", False),
        (403, "\n<!DOCTYPE html><html></html>", False),
        (403, '{"detail": "This account may not use Codex."}', True),
        (403, '\n {"detail": "This account may not use Codex."}', True),
        (401, '{"error": {"code": "account_deactivated"}}', True),
        (429, '{"error": {"type": "usage_limit_reached"}}', True),
    ],
)
def test_a_refused_websocket_rests_no_codex_account(status, text, is_rested):
    rules = _render([], {})["oauth"]["request-scoped-errors"]
    assert list(rules) == ["codex"]
    matched = [
        rule["action"]
        for rule in rules["codex"]
        if rule["status"] == status
        and any(re.search(pattern, text) for pattern in rule["match-regexr"])
    ]
    assert matched == ([] if is_rested else ["continue"])


def test_disabled_and_keyless_providers_are_left_out():
    document = _render(
        [
            _provider(is_enabled=False),
            _provider(id="p2"),
            _provider(id="p3"),
        ],
        {"p1": "sk-x", "p2": ""},
    )
    assert "claude-api-key" not in document


def test_model_aliases_render_with_alias_defaulting_to_name():
    document = _render(
        [
            _provider(
                models=[
                    {"name": "claude-fable-5", "alias": "fast"},
                    {"name": "claude-opus-5"},
                    {"name": "   "},
                ]
            )
        ],
        {"p1": "sk-x"},
    )
    models = document["claude-api-key"][0]["models"]
    assert models == [
        {"name": "claude-fable-5", "alias": "fast"},
        {"name": "claude-opus-5", "alias": "claude-opus-5"},
    ]


def test_base_url_is_omitted_when_empty():
    document = _render([_provider()], {"p1": "sk-x"})
    assert "base-url" not in document["claude-api-key"][0]


def test_a_management_key_turns_metering_on():
    document = _render([], {}, management_key="mk-1")
    assert document["usage-statistics-enabled"] is True
    assert document["remote-management"] == {
        "allow-remote": False,
        "disable-control-panel": True,
        "secret-key": "mk-1",
    }


def test_no_management_key_leaves_the_management_api_off():
    document = _render([], {})
    assert "remote-management" not in document
    assert "usage-statistics-enabled" not in document


def test_provider_blocks_follow_the_given_order():
    document = _render(
        [
            _provider(id="p2", kind="custom", name="Second", base_url="https://b/v1"),
            _provider(id="p1", kind="custom", name="First", base_url="https://a/v1"),
        ],
        {"p1": "k1", "p2": "k2"},
    )
    names = [entry["name"] for entry in document["openai-compatibility"]]
    assert names == ["second", "first"]


def test_a_device_key_is_one_of_the_gateways_keys(monkeypatch, tmp_path):
    from tests.conftest import unlock_vault
    from neutrino_hub.modules.cliproxyapi.config import CliproxyApiClientKey

    unlock_vault(monkeypatch, tmp_path)
    key = CliproxyApiClientKey.generated("device/box")
    text = CliproxyApiConfigRenderer(
        config=CliproxyApiConfig(listen_port=8317, device_keys={"dev-1": key}),
        providers=[],
        api_keys={},
        client_keys=["client-key-1"],
        management_key="",
        order=[],
    ).render()

    assert yaml.safe_load(text)["api-keys"] == ["client-key-1", key.open_key()]


def test_the_machines_engines_serve_from_their_places_in_the_order_each_with_its_key():
    document = _render(
        [_provider(id="p1", kind="custom", name="Relay", base_url="https://a/v1")],
        {"p1": "k1"},
        order=["ollama:0a1b", "ollama:gone", "p1", "lab_engine:0a1b", "ollama:2c3d"],
        engines=[
            {
                "module": "ollama",
                "device_id": "2c3d",
                "address": "127.0.0.1:40002",
                "models": ["a:1"],
                "key": "",
            },
            {
                "module": "lab_engine",
                "device_id": "0a1b",
                "address": "127.0.0.1:40003",
                "models": ["a:1"],
                "key": "engine-key-2",
            },
            {
                "module": "ollama",
                "device_id": "0a1b",
                "address": "127.0.0.1:40001",
                "models": ["qwen2.5:0.5b", "smollm2:135m"],
                "key": "engine-key-1",
            },
        ],
    )

    entries = document["openai-compatibility"]
    # An engine that does not serve now takes no number.
    assert [(entry["name"], entry["priority"]) for entry in entries] == [
        ("ollama-0a1b", -1),
        ("relay", -2),
        ("lab_engine-0a1b", -3),
        ("ollama-2c3d", -4),
    ]
    assert entries[0] == {
        "name": "ollama-0a1b",
        "base-url": "http://127.0.0.1:40001/v1",
        "api-key-entries": [{"api-key": "engine-key-1"}],
        "models": [
            {"name": "qwen2.5:0.5b", "alias": "qwen2.5:0.5b"},
            {"name": "smollm2:135m", "alias": "smollm2:135m"},
        ],
        "priority": -1,
    }
    assert entries[2]["api-key-entries"] == [{"api-key": "engine-key-2"}]
    assert "api-key-entries" not in entries[3]


def test_a_native_kind_lands_in_its_own_block():
    document = _render(
        [
            _provider(id="p1", kind="xai"),
            _provider(id="p2", kind="meta"),
            _provider(id="p3", kind="vertex", models=[{"name": "gemini-4-neon"}]),
        ],
        {"p1": "k1", "p2": "k2", "p3": "k3"},
    )

    assert document["xai-api-key"] == [
        {"api-key": "k1", "priority": -1, "base-url": "https://api.x.ai/v1"}
    ]
    assert document["meta-api-key"] == [{"api-key": "k2", "priority": -2}]
    assert document["vertex-api-key"] == [
        {
            "api-key": "k3",
            "priority": -3,
            "models": [{"name": "gemini-4-neon", "alias": "gemini-4-neon"}],
        }
    ]
    assert "openai-compatibility" not in document


def test_each_stored_provider_written_is_a_tier_of_its_own_down_the_list():
    document = _render(
        [
            _provider(id="p1", kind="custom", name="First", base_url="https://a/v1"),
            _provider(id="p2", kind="anthropic"),
            _provider(id="off", kind="custom", name="Off", is_enabled=False),
            _provider(id="keyless", kind="openai"),
            _provider(id="p3", kind="openai"),
            _provider(id="p4", kind="gemini"),
            _provider(id="p5", kind="custom", name="Last", base_url="https://b/v1"),
        ],
        {"p1": "k1", "p2": "k2", "off": "k-off", "p3": "k3", "p4": "k4", "p5": "k5"},
    )

    # A provider turned off or with no key takes no number, and the next
    # one moves up.
    assert [entry["priority"] for entry in document["openai-compatibility"]] == [
        -1,
        -5,
    ]
    assert document["claude-api-key"][0]["priority"] == -2
    assert document["codex-api-key"] == [
        {
            "api-key": "k3",
            "priority": -3,
            "base-url": "https://api.openai.com/v1",
        },
    ]
    assert document["gemini-api-key"][0]["priority"] == -4
    assert "routing" not in document


def test_a_drag_changes_the_tiers():
    first = _provider(id="p1", kind="custom", name="A", base_url="https://a/v1")
    second = _provider(id="p2", kind="custom", name="B", base_url="https://b/v1")

    in_order = _render([first, second], {"p1": "k1", "p2": "k2"})
    dragged = _render([second, first], {"p1": "k1", "p2": "k2"})

    assert {
        entry["name"]: entry["priority"] for entry in in_order["openai-compatibility"]
    } == {"a": -1, "b": -2}
    assert {
        entry["name"]: entry["priority"] for entry in dragged["openai-compatibility"]
    } == {"b": -1, "a": -2}


def _plugin(key, priority, *, is_enabled=True, configure=no_settings):
    return CliproxyApiPlugin(
        key=key,
        priority=priority,
        is_enabled_by_default=is_enabled,
        configure=configure,
    )


def _render_plugins(plugins, **renderer) -> dict:
    fields = dict(
        config=CliproxyApiConfig(listen_port=8317),
        providers=[],
        api_keys={},
        client_keys=["client-key-1"],
        management_key="",
        order=[],
        plugins=plugins,
    )
    return yaml.safe_load(CliproxyApiConfigRenderer(**{**fields, **renderer}).render())


def test_each_plugin_that_is_on_has_its_entry_with_its_own_settings():
    rules = _plugin("schema_guard", 50, configure=lambda state: {"rules": ["r"]})

    document = _render_plugins([_plugin("incremental", 100), rules])

    assert document["plugins"] == {
        "enabled": True,
        "dir": str(CLIPROXYAPI_PLUGIN_DIR),
        "configs": {
            "neutrino-incremental": {"enabled": True, "priority": 100},
            "neutrino-schema-guard": {
                "enabled": True,
                "priority": 50,
                "rules": ["r"],
            },
        },
    }


def test_no_plugin_that_is_on_leaves_no_block():
    """The gateway then loads nothing, as one of a checkout with no library."""
    assert "plugins" not in _render_plugins([])
    assert "plugins" not in _render_plugins([_plugin("a", 1, is_enabled=False)])

    switched_off = CliproxyApiConfig(
        listen_port=8317, plugin_switches={"incremental": False}
    )
    assert "plugins" not in _render_plugins(
        [_plugin("incremental", 100)], config=switched_off
    )


def test_a_plugin_reads_the_providers_and_the_engines_and_no_key():
    seen = []
    provider = _provider()
    engine = {"module": "ollama", "device_id": "d1", "address": "a", "models": ["m"]}

    _render_plugins(
        [_plugin("a", 1, configure=lambda state: seen.append(state) or {})],
        providers=[provider],
        api_keys={"p1": "sk-provider"},
        engines=[{**engine, "key": "sk-engine"}],
    )

    assert seen[0]["providers"] == [provider]
    assert seen[0]["engines"] == [engine]
    assert set(seen[0]) == {"config", "providers", "engines"}
    assert "sk-" not in str(seen[0])


@pytest.mark.parametrize(
    ("tested", "marked"),
    [
        ("p1", "openai-compatibility"),
        ("p2", "claude-api-key"),
        ("ollama:d1", "openai-compatibility"),
        ("claude-a.json", ""),
        ("", ""),
    ],
)
def test_the_prefix_is_on_the_tested_provider_alone(tested, marked):
    document = yaml.safe_load(
        CliproxyApiConfigRenderer(
            config=CliproxyApiConfig(listen_port=8317),
            providers=[
                _provider(id="p1", kind="custom", name="A", base_url="https://a/v1"),
                _provider(id="p2"),
            ],
            api_keys={"p1": "k1", "p2": "k2"},
            client_keys=["client-key-1"],
            management_key="",
            order=["p1", "ollama:d1", "p2"],
            engines=[
                {
                    "module": "ollama",
                    "device_id": "d1",
                    "address": "127.0.0.1:1",
                    "models": ["m"],
                    "key": "",
                }
            ],
            tested_source=tested,
        ).render()
    )
    entries = document["openai-compatibility"] + document["claude-api-key"]
    found = [entry for entry in entries if "prefix" in entry]
    assert len(found) == (1 if marked else 0)
    if marked:
        assert found[0]["prefix"] == "neutrino_test"
        assert found[0] in document[marked]
