"""The rows of an account's AI tools, and what the state sends of them.

Every row of the table is kept, off unless sent on, with only the choices
that exist. The section names exactly the tools cc-switch switches whose
row is on, every model nobody chose the default model it is given, and
never DeepSeek Harness, SiYuan or a container module's row. Codex and
Gemini given no model wrote cc-switch's own defaults, names the gateway did
not serve, and OpenCode's provider names its one model. The section holds
the length of each model its accounts' tools name. A 0.6.4 account whose
switch was on comes up with the six rows on, and the default account with
the three container apps too.
"""

from neutrino_hub.modules.devices.ai_tools import (
    clean_tool_configs,
    legacy_rows,
    resolved_tool_configs,
    rows_on,
)
from neutrino_hub.modules.devices.constants import DEVICE_AI_TOOL_CONFIG_KEYS


def on(*rows, **choices) -> dict:
    """Rows on, each with the choices given for it."""
    return {row: {"is_enabled": True, **choices.get(row, {})} for row in rows}


def test_every_row_is_kept_off_unless_sent_on_with_only_its_own_choices():
    cleaned = clean_tool_configs(
        {
            "codex": {"is_enabled": True, "model": "m2", "model_reasoning_effort": "x"},
            "dsh": {"is_enabled": True, "model": "m3"},
            "kimi": {"is_enabled": "yes", "model": "m4"},
            "nothing": {"is_enabled": True},
        }
    )

    assert list(cleaned) == list(DEVICE_AI_TOOL_CONFIG_KEYS)
    assert cleaned["codex"] == {"is_enabled": True, "model": "m2"}
    assert cleaned["dsh"] == {"is_enabled": True}
    assert cleaned["kimi"] == {"is_enabled": False, "model": "m4"}
    assert cleaned["claude"] == {"is_enabled": False}
    assert rows_on(cleaned) == ["codex", "dsh"]


def test_the_cache_time_s_switch_is_kept_only_while_it_is_off():
    for sent, kept in ((False, {"is_cache_time_automatic": False}), (True, {})):
        row = {"is_enabled": True, "is_cache_time_automatic": sent}
        cleaned = clean_tool_configs({"claude": row, "codex": row})
        assert cleaned["claude"] == {"is_enabled": True, **kept}
        assert cleaned["codex"] == {"is_enabled": True}


def test_claude_code_asks_for_one_hour_while_accounts_serve_all_four_slots():
    def has_hour(served, **choices) -> bool:
        rows = on("claude", claude=choices)
        return resolved_tool_configs(rows, "m1", served)["claude"]["has_hour_cache"]

    assert has_hour(["m1", "m2"], opus="m2") is True
    assert has_hour(["m1"], opus="m2") is False
    assert has_hour([]) is False
    assert has_hour(["m1"], is_cache_time_automatic=False) is False


def test_every_unchosen_model_is_the_default_model_given():
    resolved = resolved_tool_configs(
        on("claude", "codex", "gemini", "opencode", "kimi", claude={"opus": "m2"}),
        "m1",
    )

    assert resolved == {
        "claude": {
            "default": "m1",
            "opus": "m2",
            "sonnet": "m1",
            "haiku": "m1",
            "has_hour_cache": False,
        },
        "codex": {"model": "m1", "model_reasoning_effort": ""},
        "gemini": {"model": "m1"},
        "opencode": {"model": "m1"},
        "kimi": {"model": "m1"},
    }


def test_only_the_tools_cc_switch_switches_that_are_on_are_resolved():
    rows = clean_tool_configs(
        {
            **on("dsh", "siyuan", "hermes_webui", "ayakaleaf", "astrbot", "copilot"),
            "claude": {"is_enabled": False, "default": "m2"},
        }
    )

    assert resolved_tool_configs(rows, "m1") == {"copilot": {"model": "m1"}}


def test_a_chosen_model_and_effort_stay_as_chosen():
    resolved = resolved_tool_configs(
        on(
            "codex",
            "gemini",
            "opencode",
            codex={"model": "m3", "model_reasoning_effort": "high"},
            gemini={"model": "m4"},
            opencode={"model": "m5"},
        ),
        "m1",
    )

    assert resolved["codex"] == {"model": "m3", "model_reasoning_effort": "high"}
    assert resolved["gemini"] == {"model": "m4"}
    assert resolved["opencode"] == {"model": "m5"}


def test_a_0_6_4_switch_on_comes_up_as_its_six_rows_and_the_default_s_three():
    choices = {"codex": {"model": "m2"}, "claude": {"opus": "m3"}}

    every = legacy_rows(True, choices, is_default=False)
    default = legacy_rows(True, choices, is_default=True)
    off = legacy_rows(False, choices, is_default=True)

    assert rows_on(every) == ["claude", "codex", "gemini", "opencode", "dsh", "siyuan"]
    assert rows_on(default) == rows_on(every) + ["hermes_webui", "ayakaleaf", "astrbot"]
    assert rows_on(off) == []
    assert every["codex"]["model"] == "m2" and off["claude"]["opus"] == "m3"


def test_the_section_holds_the_length_of_each_model_its_accounts_name(
    monkeypatch, tmp_path
):
    from neutrino_hub.modules.devices.accounts import DeviceAccount
    from neutrino_hub.modules.devices.desired_state import ai_tools_agent_config

    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    wide = {"context_length": 400000, "input_limit": 272000, "output_limit": 128000}
    ollama = {"context_length": 16384, "input_limit": 0, "output_limit": 0}
    accounts = [
        DeviceAccount(
            account="dan",
            tool_configs=on("codex", codex={"model": "lab-mini"}),
        ),
        DeviceAccount(
            account="eve",
            tool_configs=on("claude", claude={"default": "qwen", "haiku": "lab-mini"}),
        ),
    ]

    section = ai_tools_agent_config(
        accounts,
        {"os": "linux"},
        {"gateway_url": "http://127.0.0.1:8317", "gateway_key": "k"},
        ["lab-mini", "qwen", "unused"],
        context_lengths={"lab-mini": wide, "qwen": ollama, "unused": ollama},
    )
    off = ai_tools_agent_config(
        accounts,
        {"os": "linux"},
        {"gateway_url": "", "gateway_key": ""},
        ["qwen"],
        context_lengths={"qwen": ollama},
    )

    assert section["context_lengths"] == {"lab-mini": wide, "qwen": ollama}
    assert [sent["tool_configs"] for sent in section["accounts"]] == [
        {"codex": {"model": "lab-mini", "model_reasoning_effort": ""}},
        {
            "claude": {
                "default": "qwen",
                "opus": "lab-mini",
                "sonnet": "lab-mini",
                "haiku": "lab-mini",
                "has_hour_cache": False,
            }
        },
    ]
    assert "context_lengths" not in off


def test_a_siyuan_or_dsh_key_opens_the_forward_with_no_tool_on(monkeypatch, tmp_path):
    """agent.md: the forward is open while a SiYuan or DeepSeek Harness
    instance holds a key, though no tool's row is on."""
    from neutrino_hub.modules.devices.desired_state import ai_tools_agent_config

    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)

    section = ai_tools_agent_config(
        [],
        {"os": "linux"},
        {"gateway_url": "http://127.0.0.1:8317", "gateway_key": "k"},
        ["m1"],
        has_instance_keys=True,
    )

    assert (section["is_enabled"], section["is_forwarded"]) == (False, True)
