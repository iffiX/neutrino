"""The switcher's steps on this person's home; the agent runs the same steps.

What these pin: the order of the adoption and the switch (the store's two settings once, list, MCP import, the common snippet
extracted and set, add, use); a snippet already set is never replaced; the
provider current before is recorded once and the record never holds the
key; a tool whose record carries the wanted settings is not run; Codex's
effort and its ``supports_websockets`` are settled after the switch, a
value the person gave the hub's provider staying through the next switch;
Claude Code's file must name the hub;
each tool is switched on its own, a tool that fails is put back and the
others stay switched, and a tool whose row is off is switched back
alone; switching back returns to the provider before, deletes the hub's
entry with ``--yes`` and takes away a file cc-switch made; a hub provider
still current with nothing to go to is forgotten; Kimi Code's file is put
back before its delete; Copilot CLI's default model is ``neutrino/<model>``
and CodeBuddy Code's ``<model>``, the model its provider is named by; every one of the nineteen tools is
switched on and back alone to the files it had; a delete that did not take
is a refusal carrying the console's words; the records are kept under the
client's configuration and never in the home.
A tool with no directory gets one made, its files written,
and both taken away again on the switch back; every file a switch may write
comes back byte for byte; Codex's and Gemini's files must name the hub; a
switch back that cannot run cc-switch is a refusal that keeps the records
and the files. OpenCode's provider goes in whole as ``--config`` beside the
person's own, with no adoption step but the list, and its ``~/.config``
made for the switch is taken away again. OpenCode's top-level ``model``
names the hub's model when the file names none, follows a changed model
while it is the one written, and a ``model`` of the person's own stays; a
record without the wanted ``model`` is switched once more, and the switch
back takes away OpenCode's migration backup holding the hub's provider.
Codex is given its model's one number as ``model_context_window`` and Claude
Code the smallest one number of its slots that name no ``claude-`` model as
``CLAUDE_CODE_MAX_CONTEXT_TOKENS``, none while every slot names one, and
OpenCode its model's ``limit`` ``{context, output}`` inside ``--config``
with no ``input``, ``output`` never more than half of ``context`` and the
smaller of 32000 and half of ``context`` where the model states none, each
read back from its file; a changed length switches the tool again, a record
whose ``added`` lacks the lengths is switched once more, and no length is
left after the switch back. DeepSeek Harness's provider goes in whole with
every served model and its ``limit``. The client runs only the carried
program, as this person, on its own store unless the tool was switched
before the store existed; a kept file's bytes survive the round trip.
The provider list is read from the object ``--json`` prints, and a bare
list reads as none.
"""

import json
import os
import stat

import pytest

from neutrino_client.exceptions import ToolSwitchError
from neutrino_client.services import switcher as switcher_module
from neutrino_client.services.switcher import (
    SWITCHER_APPS,
    ClientToolSwitcher,
    app_dir,
    merge_toml_top_level,
    with_codex_websockets,
    opencode_limit,
    tool_window,
    with_codebuddy_key,
    with_default_model,
    with_yaml_default_model,
    without_own_keys,
)
from tests.services.fake_cc_switch import FakeCcSwitch, FakeSession

HUB = "http://192.168.10.1:8317"
KEY = "device-key"  # scan: allow
CONFIGS = {
    "claude": {"default": "m1", "opus": "mo"},
    "codex": {"model": "m2", "model_reasoning_effort": "high"},
    "gemini": {"model": "m3"},
    "opencode": {"model": "m4"},
}
SETTINGS = "/home/ann/.claude/settings.json"
OPENCODE = "/home/ann/.config/opencode/opencode.json"


def switcher_for(tmp_path, cc_switch, files=None):
    session = FakeSession(cc_switch, files=files)
    switcher = ClientToolSwitcher(
        session=session, record_dir=str(tmp_path / "ai_tools" / "ann")
    )
    return switcher, session


def activate(switcher, configs=CONFIGS, key=KEY):
    return switcher.activate(base_url=HUB, api_key=key, tool_configs=configs)


def test_a_tool_is_adopted_once_and_the_hub_added_with_its_snippet(tmp_path):
    cc_switch = FakeCcSwitch(extracted='{"hooks": {"x": 1}, "model": "own"}')
    switcher, session = switcher_for(
        tmp_path, cc_switch, {SETTINGS: '{"env": {}, "hooks": {"x": 1}}'}
    )

    assert activate(switcher) == ["claude", "codex", "gemini", "opencode"]

    assert cc_switch.made("claude") == [
        "settings set",
        "settings set",
        "provider list",
        "mcp import",
        "config common show",
        "config common extract",
        "config common set",
        "provider list",
        "config common show",
        "provider add",
        "use neutrino",
    ]
    assert cc_switch.settings == {"language": "en", "qoder-edition": "global"}
    assert cc_switch.snippet["claude"] == '{\n  "hooks": {\n    "x": 1\n  }\n}'
    added = cc_switch.added["claude"]
    assert added[:6] == (
        "provider",
        "add",
        "--id",
        "neutrino",
        "--name",
        "Neutrino Hub",
    )
    assert "--base-url=" + HUB in added and "--api-key=" + KEY in added
    assert "--model=m1" in added and "--opus-model=mo" in added
    assert "--common-config" in added
    assert session.payload_path() not in session.files


def test_codex_is_given_the_versioned_path_and_its_effort_after_the_switch(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)

    activate(switcher)

    assert "--base-url=" + HUB + "/v1" in cc_switch.added["codex"]
    toml = session.files["/home/ann/.codex/config.toml"]
    assert toml.startswith('model_reasoning_effort = "high"\n')


def test_a_snippet_already_set_is_never_replaced(tmp_path):
    cc_switch = FakeCcSwitch(extracted='{"hooks": {}}')
    cc_switch.snippet["claude"] = '{"own": true}'
    switcher, _session = switcher_for(tmp_path, cc_switch, {SETTINGS: "{}"})

    activate(switcher)

    assert cc_switch.snippet["claude"] == '{"own": true}'
    assert "config common extract" not in cc_switch.made("claude")


def test_the_record_keeps_what_was_before_and_never_the_key(tmp_path):
    cc_switch = FakeCcSwitch(current="mine")
    switcher, _session = switcher_for(tmp_path, cc_switch, {SETTINGS: "{}"})

    activate(switcher)

    path = tmp_path / "ai_tools" / "ann" / "claude.json"
    record = json.loads(path.read_text())
    assert record["is_present"] is True
    assert record["previous"] == "mine"
    assert KEY not in path.read_text()
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    assert (
        json.loads((tmp_path / "ai_tools" / "ann" / "codex.json").read_text())[
            "is_present"
        ]
        is False
    )


def test_a_tool_whose_record_carries_the_settings_is_not_switched_again(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, _session = switcher_for(tmp_path, cc_switch)
    activate(switcher)
    cc_switch.calls.clear()

    assert activate(switcher) == []
    assert not [
        call
        for call in cc_switch.calls
        if call[2][:1] == ("provider",) and call[2][1] in ("add", "delete")
    ]
    assert activate(switcher, key="another") == [
        "claude",
        "codex",
        "gemini",
        "opencode",
    ]


def test_a_changed_model_is_switched_again_without_a_new_adoption(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, _session = switcher_for(tmp_path, cc_switch)
    activate(switcher)
    cc_switch.calls.clear()

    activate(switcher, {**CONFIGS, "claude": {"default": "m9"}})

    assert "mcp import" not in cc_switch.made("claude")
    assert "provider add" in cc_switch.made("claude")
    assert "--model=m9" in cc_switch.added["claude"]


def test_claude_must_end_up_naming_the_hub(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    original = cc_switch.answer

    def no_write(session_, arguments, app):
        answered = original(session_, arguments, app)
        if tuple(arguments)[:1] == ("use",):
            session.files.pop(SETTINGS, None)
        return answered

    cc_switch.answer = no_write

    with pytest.raises(ToolSwitchError) as caught:
        activate(switcher)

    assert "did not take the hub's endpoint" in str(caught.value)


def test_a_tool_that_fails_is_put_back_and_the_others_stay_switched(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, _session = switcher_for(tmp_path, cc_switch)
    original = cc_switch.answer

    def refuse_gemini(session_, arguments, app):
        if app == "gemini" and tuple(arguments)[:2] == ("provider", "add"):
            return 1, "", "gemini store is locked"
        return original(session_, arguments, app)

    cc_switch.answer = refuse_gemini

    with pytest.raises(ToolSwitchError) as caught:
        activate(switcher)

    assert str(caught.value) == "gemini: gemini store is locked"
    assert cc_switch.current["claude"] == "neutrino"
    assert cc_switch.current["gemini"] == "default"
    assert "neutrino" not in cc_switch.providers["gemini"]
    assert (tmp_path / "ai_tools" / "ann" / "claude.json").exists()
    assert not (tmp_path / "ai_tools" / "ann" / "gemini.json").exists()


def test_switching_back_returns_to_the_provider_before_and_deletes_the_hub(tmp_path):
    cc_switch = FakeCcSwitch(current="mine")
    switcher, session = switcher_for(tmp_path, cc_switch, {SETTINGS: "{}"})
    activate(switcher)

    notes = switcher.deactivate()

    assert notes[0] == "claude → mine"
    assert cc_switch.current["claude"] == "mine"
    assert "neutrino" not in cc_switch.providers["claude"]
    assert ("ann", "claude", ("provider", "delete", "neutrino", "--yes")) in (
        cc_switch.calls
    )
    assert not switcher.has_records()


def test_a_file_cc_switch_made_is_taken_away_again(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    activate(switcher)
    assert "/home/ann/.codex/config.toml" in session.files

    switcher.deactivate()

    assert "/home/ann/.codex/config.toml" not in session.files
    assert SETTINGS not in session.files


def test_a_hub_with_nothing_before_it_goes_to_the_seeded_provider(tmp_path):
    cc_switch = FakeCcSwitch(current="")
    switcher, _session = switcher_for(tmp_path, cc_switch)
    activate(switcher)

    assert switcher.deactivate()[1] == "codex → codex-official"


def test_a_delete_that_did_not_take_carries_the_console_s_words(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, _session = switcher_for(tmp_path, cc_switch)
    activate(switcher)
    cc_switch.is_delete_kept = True

    with pytest.raises(ToolSwitchError) as caught:
        switcher.deactivate()

    assert str(caught.value).startswith("cc-switch kept the hub's provider:")
    assert "Deleted" in str(caught.value)


def test_every_file_of_the_person_s_is_reached_through_the_session(tmp_path):
    cc_switch = FakeCcSwitch(extracted='{"hooks": {}}')
    switcher, session = switcher_for(tmp_path, cc_switch, {SETTINGS: "{}"})

    activate(switcher)
    switcher.deactivate()

    touched = {call[1] for call in session.file_calls}
    assert all(path.startswith("/home/ann/") for path in touched)
    assert not any(
        str(tmp_path) in call[1] for call in session.file_calls
    ), "the records are the client's own, never in the home"


def test_the_snippet_loses_the_provider_s_own_keys():
    assert without_own_keys("claude", '{"model": "x", "hooks": {}}') == (
        '{\n  "hooks": {}\n}'
    )
    assert without_own_keys("codex", 'model = "x"\napproval_policy = "never"') == (
        'approval_policy = "never"'
    )
    assert without_own_keys("gemini", '{"GEMINI_MODEL": "x"}') == ""


def test_codex_toml_merge_replaces_top_level_keys_only():
    text = (
        'model_reasoning_effort = "low"\nmodel = "a"\n[x]\nmodel_reasoning_effort = 1\n'
    )

    merged = merge_toml_top_level(text, {"model_reasoning_effort": "high"})

    assert merged == (
        'model_reasoning_effort = "high"\nmodel = "a"\n[x]\n'
        "model_reasoning_effort = 1\n"
    )


def test_a_tool_with_no_directory_gets_one_and_loses_it_again(tmp_path):
    cc_switch = FakeCcSwitch(current="")
    switcher, session = switcher_for(tmp_path, cc_switch)

    assert activate(switcher) == ["claude", "codex", "gemini", "opencode"]

    assert ("make_dir", "/home/ann/.claude") in session.file_calls
    assert json.loads(session.files[SETTINGS])["env"]["ANTHROPIC_BASE_URL"] == HUB
    assert HUB + "/v1" in session.files["/home/ann/.codex/config.toml"]
    assert KEY in session.files["/home/ann/.codex/config.toml"]
    assert "/home/ann/.codex/auth.json" not in session.files
    assert HUB in session.files["/home/ann/.gemini/.env"]

    switcher.deactivate()

    assert session.files == {}
    assert session.dirs == set()
    assert not switcher.has_records()


def test_every_file_a_switch_writes_comes_back_byte_for_byte(tmp_path):
    own = '{\n  "permissions": {\n    "allow": ["Bash(ls:*)"]\n  }\n}\n'
    toml = 'model = "mine"\n\n[tui]\nnotifications = true'
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(
        tmp_path,
        cc_switch,
        {SETTINGS: own, "/home/ann/.codex/config.toml": toml},
    )
    activate(switcher)
    assert session.files[SETTINGS] != own

    switcher.deactivate()

    assert session.files[SETTINGS] == own
    assert session.files["/home/ann/.codex/config.toml"] == toml
    assert "/home/ann/.codex/auth.json" not in session.files
    assert "/home/ann/.gemini/.env" not in session.files
    assert session.has_dir("/home/ann/.claude")
    assert session.has_dir("/home/ann/.codex")
    assert not session.has_dir("/home/ann/.gemini")


def test_codex_and_gemini_must_end_up_naming_the_hub(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    original = session.make_dir

    def made_elsewhere(path):
        if not path.endswith(".codex"):
            original(path)

    session.make_dir = made_elsewhere

    with pytest.raises(ToolSwitchError) as refused:
        activate(switcher)

    assert str(refused.value).startswith(
        "codex: the settings file did not take the hub's endpoint"
    )


def test_a_switch_back_that_cannot_run_cc_switch_keeps_the_records(tmp_path):
    cc_switch = FakeCcSwitch()
    own = '{"permissions": {}}\n'
    switcher, session = switcher_for(tmp_path, cc_switch, {SETTINGS: own})
    activate(switcher)
    switched = session.files[SETTINGS]
    cc_switch.refusals[("provider", "list")] = "Permission denied"

    with pytest.raises(ToolSwitchError) as refused:
        switcher.deactivate()

    assert "Permission denied" in str(refused.value)
    assert switcher.has_records()
    assert switcher.read_record("claude")["kept"]["settings.json"] == own
    assert session.files[SETTINGS] == switched

    del cc_switch.refusals[("provider", "list")]
    switcher.deactivate()

    assert session.files[SETTINGS] == own


def test_a_tool_that_refuses_is_put_back_itself(tmp_path):
    own = '{"permissions": {}}\n'
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {SETTINGS: own})
    original = cc_switch.answer

    def wrong_key(session_, arguments, app):
        answered = original(session_, arguments, app)
        if tuple(arguments) == ("use", "neutrino") and app == "claude":
            session.files[SETTINGS] = json.dumps({"env": {"ANTHROPIC_BASE_URL": HUB}})
        return answered

    cc_switch.answer = wrong_key

    with pytest.raises(ToolSwitchError) as caught:
        activate(switcher)

    assert str(caught.value).startswith(
        "claude: the settings file did not take the hub's endpoint"
    )
    assert session.files[SETTINGS] == own
    assert switcher.read_record("claude") is None
    assert "neutrino" not in cc_switch.providers["claude"]
    assert switcher.read_record("codex") is not None
    assert cc_switch.current["codex"] == "neutrino"


KEY_FILES = (
    SETTINGS,
    "/home/ann/.codex/config.toml",
    "/home/ann/.gemini/.env",
    OPENCODE,
)


def test_every_file_holding_the_key_is_the_person_s_alone_while_switched(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)

    activate(switcher)

    assert {path: session.modes.get(path) for path in KEY_FILES} == {
        path: 0o600 for path in KEY_FILES
    }


def test_the_switch_back_puts_each_file_s_own_mode_back(tmp_path):
    own = '{"permissions": {}}\n'
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {SETTINGS: own})
    session.modes[SETTINGS] = 0o640

    activate(switcher)
    assert session.modes[SETTINGS] == 0o600
    switcher.deactivate()

    assert session.files[SETTINGS] == own
    assert session.modes[SETTINGS] == 0o640


def test_every_cc_switch_run_uses_the_client_s_own_store_and_the_switch_back_removes_it(
    tmp_path,
):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {SETTINGS: "{}"})

    activate(switcher)
    switcher.deactivate()

    assert cc_switch.stores and all(cc_switch.stores)
    assert session.store_calls[0] == "prepare"
    assert session.store_calls[-1] == "remove"
    assert switcher.read_record("claude") is None


def test_a_tool_switched_before_the_store_existed_goes_back_in_the_person_s_own(
    tmp_path,
):
    import json as json_module

    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {SETTINGS: "{}"})
    activate(switcher)
    for app in ("claude", "codex", "gemini", "opencode"):
        record = switcher.read_record(app)
        del record["is_own_store"]
        with open(switcher._record_path(app), "w", encoding="utf-8") as stream:
            json_module.dump(record, stream)
    cc_switch.stores.clear()

    switcher.deactivate()

    assert cc_switch.stores and not any(cc_switch.stores)


def failing_store(session):
    """A store that is made, then refuses its mode, as macOS chmod once did."""

    def prepare():
        session.store_calls.append("prepare")
        session.dirs.add(session.store_path())
        raise session.failure("could not make the store: chmod refused")

    session.prepare_store = prepare


def test_a_store_that_could_not_be_made_is_taken_away_when_no_record_was_kept(
    tmp_path,
):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {SETTINGS: "{}"})
    failing_store(session)

    with pytest.raises(ToolSwitchError):
        activate(switcher)

    assert session.store_calls == ["prepare", "remove"]
    assert not session.has_dir(session.store_path())
    assert cc_switch.calls == []


def test_a_store_that_could_not_be_made_stays_while_a_record_stands(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {SETTINGS: "{}"})
    activate(switcher)
    session.store_calls.clear()
    failing_store(session)

    with pytest.raises(ToolSwitchError):
        activate(switcher, key="another-key")

    assert session.store_calls == ["prepare"]
    assert switcher.has_records()


def test_opencode_gets_the_hub_s_provider_whole_beside_the_person_s_own(tmp_path):
    own = json.dumps(
        {
            "model": "mine/x",
            "provider": {"mine": {"options": {"baseURL": "https://mine"}}},
            "mcp": {"fs": {"type": "local"}},
        }
    )
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {OPENCODE: own})

    activate(switcher)

    assert cc_switch.made("opencode") == [
        "provider list",
        "provider list",
        "provider add",
        "use neutrino",
    ]
    added = cc_switch.added["opencode"]
    assert not [flag for flag in added if flag.startswith(("--base-url", "--api-key"))]
    (given,) = [flag for flag in added if flag.startswith("--config=")]
    assert json.loads(given[len("--config=") :]) == {
        "npm": "@ai-sdk/openai-compatible",
        "name": "Neutrino Hub",
        "options": {"baseURL": HUB + "/v1", "apiKey": KEY},
        "models": {"m4": {"name": "m4"}},
    }
    live = json.loads(session.files[OPENCODE])
    assert sorted(live["provider"]) == ["mine", "neutrino"]
    assert live["model"] == "mine/x" and live["mcp"] == {"fs": {"type": "local"}}
    assert switcher.read_record("opencode")["previous"] == ""
    assert switcher.read_record("opencode")["written_model"] == ""

    switcher.deactivate()

    assert session.files[OPENCODE] == own
    assert "provider delete" in cc_switch.made("opencode")
    assert not [
        key for _a, app, key in cc_switch.calls if app == "opencode" and key[0] == "use"
    ][1:]


def test_opencode_s_config_folder_made_for_the_switch_is_taken_away_again(tmp_path):
    cc_switch = FakeCcSwitch(current="")
    switcher, session = switcher_for(tmp_path, cc_switch)

    activate(switcher)

    assert ("make_dir", "/home/ann/.config/opencode") in session.file_calls
    assert switcher.read_record("opencode")["is_parent_present"] is False
    assert HUB + "/v1" in session.files[OPENCODE]

    switcher.deactivate()

    assert ("remove_empty_dir", "/home/ann/.config/opencode") in session.file_calls
    assert ("remove_empty_dir", "/home/ann/.config") in session.file_calls
    assert OPENCODE not in session.files


def test_a_config_folder_that_was_there_stays(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    session.dirs.add("/home/ann/.config")

    activate(switcher)
    record = switcher.read_record("opencode")
    switcher.deactivate()

    assert record["is_dir_present"] is False
    assert record["is_parent_present"] is True
    assert ("remove_empty_dir", "/home/ann/.config") not in session.file_calls
    assert session.has_dir("/home/ann/.config")


def test_a_changed_opencode_model_replaces_the_hub_s_provider(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    activate(switcher)
    cc_switch.calls.clear()

    activate(switcher, {**CONFIGS, "opencode": {"model": "m5"}})

    assert cc_switch.made("opencode") == [
        "provider list",
        "provider delete",
        "provider list",
        "provider add",
        "use neutrino",
    ]
    live = json.loads(session.files[OPENCODE])
    assert live["provider"]["neutrino"]["models"] == {"m5": {"name": "m5"}}
    assert live["model"] == "neutrino/m5"
    assert switcher.read_record("opencode")["written_model"] == "neutrino/m5"


def test_an_opencode_file_cc_switch_cannot_read_fails_the_switch(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(
        tmp_path, cc_switch, {OPENCODE: '{\n  // mine\n  "model": "a/b"\n}\n'}
    )

    with pytest.raises(ToolSwitchError) as refused:
        activate(switcher)

    assert str(refused.value).startswith("opencode: Error: JSON")
    assert switcher.read_record("opencode") is None
    assert session.files[OPENCODE] == '{\n  // mine\n  "model": "a/b"\n}\n'
    assert switcher.read_record("claude") is not None


def test_opencode_with_no_model_of_its_own_starts_on_the_hub_s_model(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)

    activate(switcher)

    live = json.loads(session.files[OPENCODE])
    assert live["model"] == "neutrino/m4"
    assert live["provider"]["neutrino"]["models"] == {"m4": {"name": "m4"}}
    assert switcher.read_record("opencode")["written_model"] == "neutrino/m4"
    written = session.file_calls.index(("write", OPENCODE))
    assert session.file_calls.index(("set_mode", OPENCODE, 0o600)) > written
    assert session.modes[OPENCODE] == 0o600

    switcher.deactivate()

    assert OPENCODE not in session.files


def test_a_model_of_the_person_s_own_stays_when_the_model_changes(tmp_path):
    own = json.dumps({"model": "mine/x", "provider": {"mine": {}}})
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {OPENCODE: own})
    activate(switcher)

    activate(switcher, {**CONFIGS, "opencode": {"model": "m5"}})

    live = json.loads(session.files[OPENCODE])
    assert live["model"] == "mine/x"
    assert live["provider"]["neutrino"]["models"] == {"m5": {"name": "m5"}}
    assert switcher.read_record("opencode")["written_model"] == ""
    switcher.deactivate()
    assert session.files[OPENCODE] == own


def test_a_model_the_person_set_after_the_switch_is_its_own(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    activate(switcher)
    live = json.loads(session.files[OPENCODE])
    live["model"] = "neutrino/m4-large"
    session.files[OPENCODE] = json.dumps(live, indent=2)

    activate(switcher, {**CONFIGS, "opencode": {"model": "m5"}})

    assert json.loads(session.files[OPENCODE])["model"] == "neutrino/m4-large"
    assert switcher.read_record("opencode")["written_model"] == ""


def test_the_switch_back_takes_the_written_model_away_byte_for_byte(tmp_path):
    own = '{\n  "$schema": "https://opencode.ai/config.json",\n  "theme": "é"\n}\n'
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {OPENCODE: own})
    session.modes[OPENCODE] = 0o644

    activate(switcher)
    activate(switcher, {**CONFIGS, "opencode": {"model": "m5"}})
    live = json.loads(session.files[OPENCODE])
    assert live["model"] == "neutrino/m5" and live["theme"] == "é"
    switcher.deactivate()

    assert session.files[OPENCODE] == own
    assert session.modes[OPENCODE] == 0o644


def test_the_opencode_model_is_written_as_json_in_cc_switch_s_layout():
    text = '{\n  "$schema": "s",\n  "provider": {\n    "neutrino": {}\n  }\n}'

    merged, written = with_default_model(text, "neutrino/m4", "")

    assert merged == (
        '{\n  "$schema": "s",\n  "provider": {\n    "neutrino": {}\n  },\n'
        '  "model": "neutrino/m4"\n}'
    )
    assert written == "neutrino/m4"
    assert with_default_model(text + "\n", "neutrino/m4", "")[0] == merged + "\n"
    assert with_default_model(merged, "neutrino/m4", "neutrino/m4") == (
        merged,
        "neutrino/m4",
    )


def test_the_written_opencode_model_goes_when_the_tool_has_no_model():
    text = '{\n  "model": "neutrino/m4"\n}'

    assert with_default_model(text, "", "neutrino/m4") == ("{}", "")
    assert with_default_model(text, "", "") == (text, "")
    assert with_default_model("{}", "", "") == ("{}", "")


BACKUP = "/home/ann/.config/opencode/opencode.json.tui-migration.bak"


def test_an_opencode_record_without_the_wanted_model_is_switched_once_more(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    activate(switcher)
    path = tmp_path / "ai_tools" / "ann" / "opencode.json"
    record = json.loads(path.read_text())
    del record["added"]["model"]
    del record["written_model"]
    path.write_text(json.dumps(record))
    live = json.loads(session.files[OPENCODE])
    del live["model"]
    session.files[OPENCODE] = json.dumps(live, indent=2)
    cc_switch.calls.clear()

    assert activate(switcher) == ["opencode"]

    assert cc_switch.made("opencode") == [
        "provider list",
        "provider delete",
        "provider list",
        "provider add",
        "use neutrino",
    ]
    assert json.loads(session.files[OPENCODE])["model"] == "neutrino/m4"
    assert switcher.read_record("opencode")["added"]["model"] == "neutrino/m4"
    assert activate(switcher) == []


def test_the_switch_back_takes_away_the_migration_backup_holding_the_hub(tmp_path):
    cc_switch = FakeCcSwitch(current="")
    switcher, session = switcher_for(tmp_path, cc_switch)
    activate(switcher)
    session.files[BACKUP] = session.files[OPENCODE]

    switcher.deactivate()

    assert ("remove", BACKUP) in session.file_calls
    assert BACKUP not in session.files
    assert not session.has_dir("/home/ann/.config")


def test_a_migration_backup_without_the_hub_s_provider_stays(tmp_path):
    own = '{\n  "theme": "tokyonight",\n  "provider": {"mine": {}}\n}'
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {BACKUP: own})
    activate(switcher)

    switcher.deactivate()

    assert session.files[BACKUP] == own
    assert ("remove", BACKUP) not in session.file_calls


# --- each tool's context length ---

CODEX_FILE = "/home/ann/.codex/config.toml"
WIDE = {"context_length": 400000, "input_limit": 272000, "output_limit": 128000}
SMALL = {"context_length": 16384, "input_limit": 0, "output_limit": 0}
LENGTH_CONFIGS = {
    "claude": {"default": "lab-mini", "opus": "claude-opus-4-6", "haiku": "qwen"},
    "codex": {"model": "lab-mini", "model_reasoning_effort": "high"},
    "gemini": {"model": "qwen"},
    "opencode": {"model": "qwen"},
}
LENGTHS = {"lab-mini": WIDE, "qwen": SMALL, "claude-opus-4-6": dict(SMALL)}


def activate_with(switcher, lengths, configs=LENGTH_CONFIGS):
    return switcher.activate(
        base_url=HUB, api_key=KEY, tool_configs=configs, context_lengths=lengths
    )


def claude_env(session) -> dict:
    return json.loads(session.files[SETTINGS]).get("env", {})


def test_codex_and_claude_code_get_their_one_number_after_the_switch(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)

    activate_with(switcher, LENGTHS)

    toml = session.files[CODEX_FILE]
    assert "model_context_window = 272000\n" in toml
    assert 'model_reasoning_effort = "high"\n' in toml
    assert claude_env(session)["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] == "16384"
    assert switcher.read_record("codex")["added"]["model_context_window"] == 272000
    assert switcher.read_record("claude")["added"]["max_context_tokens"] == 16384
    assert "model_context_window" not in switcher.read_record("gemini")["added"]
    assert activate_with(switcher, LENGTHS) == []


def test_codex_reaches_the_hub_over_a_websocket_until_the_switch_back(tmp_path):
    own = 'model_provider = "mine"\n\n[model_providers.mine]\nname = "mine"\n'
    switcher, session = switcher_for(tmp_path, FakeCcSwitch(), {CODEX_FILE: own})

    activate_with(switcher, LENGTHS)

    table = session.files[CODEX_FILE].split("[model_providers.custom]\n")[1]
    assert table.startswith("supports_websockets = true\n")
    assert switcher.read_record("codex")["added"]["supports_websockets"] is True
    assert activate_with(switcher, LENGTHS) == []

    switcher.deactivate()
    assert session.files[CODEX_FILE] == own


def test_a_websocket_the_person_turned_off_stays_off_through_the_next_switch(tmp_path):
    switcher, session = switcher_for(tmp_path, FakeCcSwitch())
    activate_with(switcher, LENGTHS)
    held = session.files[CODEX_FILE]
    session.files[CODEX_FILE] = held.replace(
        "supports_websockets = true", "supports_websockets = false"
    )
    configs = {**LENGTH_CONFIGS, "codex": {"model": "qwen"}}

    assert activate_with(switcher, LENGTHS, configs) == ["codex"]

    assert session.files[CODEX_FILE].count("supports_websockets") == 1
    assert "supports_websockets = false\n" in session.files[CODEX_FILE]


@pytest.mark.parametrize(
    "text, expected",
    [
        (
            'model_provider = "a.b"\n[model_providers."a.b"]\nname = "x"\n[y]\nz = 1\n',
            'model_provider = "a.b"\n[model_providers."a.b"]\n'
            'supports_websockets = true\nname = "x"\n[y]\nz = 1\n',
        ),
        (
            'model_provider = "a"\n[model_providers.a]\nsupports_websockets = false\n',
            'model_provider = "a"\n[model_providers.a]\nsupports_websockets = false\n',
        ),
        (
            'model_provider = "a"\n[model_providers.b]\nname = "b"\n',
            'model_provider = "a"\n[model_providers.b]\nname = "b"\n',
        ),
        ("[model_providers.a]\n", "[model_providers.a]\n"),
        ("", ""),
    ],
)
def test_the_websocket_key_goes_into_the_table_of_the_provider_in_use(text, expected):
    assert with_codex_websockets(text, "true") == expected


def test_claude_code_gets_no_variable_while_every_slot_names_a_claude_model(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    configs = {**LENGTH_CONFIGS, "claude": {"default": "claude-opus-4-6"}}

    activate_with(switcher, LENGTHS, configs)

    assert "CLAUDE_CODE_MAX_CONTEXT_TOKENS" not in claude_env(session)
    assert switcher.read_record("claude")["added"]["max_context_tokens"] == 0


def test_claude_code_gets_the_one_hour_variable_while_its_choices_ask_for_it(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    hour = {"claude": {"default": "claude-opus-4-6", "has_hour_cache": True}}
    short = {"claude": {"default": "claude-opus-4-6", "has_hour_cache": False}}

    activate_with(switcher, LENGTHS, hour)
    assert claude_env(session)["ENABLE_PROMPT_CACHING_1H"] == "1"
    assert switcher.read_record("claude")["added"]["has_hour_cache"] is True
    assert activate_with(switcher, LENGTHS, hour) == []

    assert activate_with(switcher, LENGTHS, short) == ["claude"]
    assert "ENABLE_PROMPT_CACHING_1H" not in claude_env(session)


def test_a_cache_time_the_person_set_stays():
    for name in ("ENABLE_PROMPT_CACHING_1H", "CLAUDE_CODE_PROMPT_CACHE_TTL"):
        text = json.dumps({"env": {name: "own"}})
        assert switcher_module.with_claude_variables(text, 0, True) == text


def test_the_variable_is_the_smallest_of_the_slots_that_name_no_claude_model():
    lengths = {"a": {"context_length": 100000}, "b": WIDE, "claude-x": SMALL}
    config = {"default": "a", "opus": "claude-x", "sonnet": "b", "haiku": "none"}

    assert tool_window("claude", config, lengths) == 100000
    assert tool_window("codex", {"model": "b"}, lengths) == 272000
    assert tool_window("codex", {"model": "none"}, lengths) == 0
    assert tool_window("gemini", {"model": "a"}, lengths) == 0


def test_a_changed_length_switches_the_tool_again(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    activate_with(switcher, LENGTHS)
    changed = {**LENGTHS, "lab-mini": {"context_length": 100000}}

    assert activate_with(switcher, changed) == ["codex"]
    assert "model_context_window = 100000\n" in session.files[CODEX_FILE]

    smaller = {**changed, "qwen": {"context_length": 8192}}
    assert activate_with(switcher, smaller) == ["claude", "opencode"]
    assert claude_env(session)["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] == "8192"


def test_a_record_whose_added_lacks_the_lengths_is_switched_once_more(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    activate_with(switcher, LENGTHS)
    for app, key in (
        ("codex", "model_context_window"),
        ("claude", "max_context_tokens"),
    ):
        path = tmp_path / "ai_tools" / "ann" / f"{app}.json"
        record = json.loads(path.read_text())
        del record["added"][key]
        path.write_text(json.dumps(record))

    assert activate_with(switcher, LENGTHS) == ["claude", "codex"]
    assert activate_with(switcher, LENGTHS) == []


def test_a_length_the_file_did_not_take_fails_the_switch(tmp_path, monkeypatch):
    cc_switch = FakeCcSwitch()
    switcher, _session = switcher_for(tmp_path, cc_switch)
    monkeypatch.setattr(
        switcher_module, "with_claude_variables", lambda text, n, has_hour: text
    )

    with pytest.raises(ToolSwitchError) as caught:
        activate_with(switcher, LENGTHS)

    assert "did not take the context length" in str(caught.value)


def test_no_length_is_left_after_the_switch_back(tmp_path):
    cc_switch = FakeCcSwitch()
    own_toml = 'model = "own"\n'
    switcher, session = switcher_for(
        tmp_path, cc_switch, {CODEX_FILE: own_toml, SETTINGS: '{"env": {}}'}
    )
    activate_with(switcher, LENGTHS)

    switcher.deactivate()

    assert session.files[CODEX_FILE] == own_toml
    assert session.files[SETTINGS] == '{"env": {}}'


def opencode_provider(session) -> dict:
    return json.loads(session.files[OPENCODE])["provider"]["neutrino"]


def test_opencode_gets_its_model_s_limit_of_context_and_output_and_no_input(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    configs = {**LENGTH_CONFIGS, "opencode": {"model": "lab-mini"}}

    activate_with(switcher, LENGTHS, configs)

    given = json.loads(
        next(a for a in cc_switch.added["opencode"] if a.startswith("--config="))[9:]
    )
    assert given["models"]["lab-mini"]["limit"] == {"context": 272000, "output": 128000}
    assert opencode_provider(session)["models"]["lab-mini"] == {
        "name": "lab-mini",
        "limit": {"context": 272000, "output": 128000},
    }
    assert switcher.read_record("opencode")["added"]["limit"] == {
        "context": 272000,
        "output": 128000,
    }


def test_a_model_stating_no_longest_answer_gets_32000_or_half_its_window():
    small = {"context_length": 16384, "input_limit": 0, "output_limit": 0}
    large = {"context_length": 131072, "input_limit": 0, "output_limit": 0}

    assert opencode_limit({"model": "s"}, {"s": small}) == {
        "context": 16384,
        "output": 8192,
    }
    assert opencode_limit({"model": "l"}, {"l": large}) == {
        "context": 131072,
        "output": 32000,
    }
    assert opencode_limit({"model": "none"}, {"s": small}) == {}
    assert opencode_limit({}, None) == {}


def test_an_opencode_model_with_no_length_gets_no_limit(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)

    activate_with(switcher, {}, LENGTH_CONFIGS)

    assert opencode_provider(session)["models"]["qwen"] == {"name": "qwen"}
    assert switcher.read_record("opencode")["added"]["limit"] == {}


def test_a_limit_the_file_did_not_keep_fails_the_switch(tmp_path):
    cc_switch = FakeCcSwitch()
    cc_switch.dropped_limit_keys = ("input", "output")
    switcher, _session = switcher_for(tmp_path, cc_switch)

    with pytest.raises(ToolSwitchError) as caught:
        activate_with(switcher, LENGTHS)

    assert "did not take the context length" in str(caught.value)


def test_opencode_s_limit_goes_with_its_provider_at_the_switch_back(tmp_path):
    cc_switch = FakeCcSwitch()
    own = '{"provider": {"mine": {"name": "Mine"}}}'
    switcher, session = switcher_for(tmp_path, cc_switch, {OPENCODE: own})
    activate_with(switcher, LENGTHS)

    switcher.deactivate()

    assert session.files[OPENCODE] == own


def test_opencode_s_output_is_never_more_than_half_its_context():
    vendor = {"output_limit": 128000, "input_limit": 0}

    assert opencode_limit(
        {"model": "m"}, {"m": dict(vendor, context_length=100000)}
    ) == {"context": 100000, "output": 50000}
    assert opencode_limit(
        {"model": "m"}, {"m": dict(vendor, context_length=1000000)}
    ) == {"context": 1000000, "output": 128000}


def test_the_store_s_settings_are_set_once_per_store(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)

    activate(switcher)
    activate(switcher, {**CONFIGS, "gemini": {"model": "m9"}})

    settings = [key for _a, _app, key in cc_switch.calls if key[:1] == ("settings",)]
    assert settings == [
        ("settings", "set", "language", "en"),
        ("settings", "set", "qoder-edition", "global"),
    ]
    assert json.loads(session.files[session.store_file("settings.json")]) == {
        "language": "en",
        "qoder-edition": "global",
    }


def test_a_tool_the_state_no_longer_names_is_switched_back_alone(tmp_path):
    own = '{"permissions": {}}\n'
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {SETTINGS: own})
    activate(switcher)
    codex = session.files["/home/ann/.codex/config.toml"]

    assert activate(switcher, {"codex": CONFIGS["codex"]}) == []

    assert session.files[SETTINGS] == own
    assert switcher.read_record("claude") is None
    assert "neutrino" not in cc_switch.providers["claude"]
    assert session.files["/home/ann/.codex/config.toml"] == codex
    assert cc_switch.current["codex"] == "neutrino"


def test_antigravity_s_provider_goes_in_as_openai_chat(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)

    activate(switcher, {"agy": {"model": "m1"}})

    assert "--api-format=openai_chat" in cc_switch.added["agy"]
    assert "--base-url=" + HUB in cc_switch.added["agy"]
    live = json.loads(session.files["/home/ann/.gemini/config/config.json"])
    assert live["wireProtocol"] == "openai"
    assert switcher.read_record("agy")["added"]["flags"] == [
        "--model=m1",
        "--api-format=openai_chat",
    ]
    assert "--api-format=openai_chat" not in cc_switch.added.get("codex", ())


def test_a_hub_provider_with_nothing_to_go_to_is_forgotten(tmp_path):
    cc_switch = FakeCcSwitch(current="")
    switcher, session = switcher_for(tmp_path, cc_switch)
    activate(switcher, {"agy": {"model": "m1"}})
    assert cc_switch.current["agy"] == "neutrino"

    switcher.deactivate()

    assert (
        "ann",
        "agy",
        ("provider", "forget", "neutrino", "--yes"),
    ) in cc_switch.calls
    assert "neutrino" not in cc_switch.providers["agy"]
    assert not switcher.has_records()
    assert session.files == {}


def test_kimi_s_file_is_put_back_before_its_delete_and_on_a_new_model(tmp_path):
    own = '{"default_model": "mine/k2", "providers": {"mine": {}}}'
    kimi = "/home/ann/.kimi-code/config.toml"
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {kimi: own})

    activate(switcher, {"kimi": {"model": "m1"}})
    assert json.loads(session.files[kimi])["default_model"] == "neutrino/m1"
    activate(switcher, {"kimi": {"model": "m2"}})
    assert json.loads(session.files[kimi])["default_model"] == "neutrino/m2"
    assert "mine" in json.loads(session.files[kimi])["providers"]

    switcher.deactivate()

    assert session.files[kimi] == own
    assert "neutrino" not in cc_switch.providers["kimi"]


def test_copilot_and_codebuddy_start_on_the_hub_s_model(tmp_path):
    copilot = "/home/ann/.copilot/settings.json"
    codebuddy = "/home/ann/.codebuddy/settings.json"
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, {copilot: "{}"})

    activate(switcher, {"copilot": {"model": "m1"}, "codebuddy": {"model": "m2"}})

    assert json.loads(session.files[copilot])["model"] == "neutrino/m1"
    assert json.loads(session.files[codebuddy])["model"] == "m2"
    assert switcher.read_record("copilot")["written_model"] == "neutrino/m1"
    assert cc_switch.providers["copilot"] == {"neutrino"}
    assert cc_switch.providers["codebuddy"] == {"m2"}
    assert switcher.read_record("codebuddy")["provider_id"] == "m2"

    activate(switcher, {"copilot": {"model": "m1"}, "codebuddy": {"model": "m3"}})

    assert cc_switch.providers["codebuddy"] == {"m3"}
    assert json.loads(session.files[codebuddy])["model"] == "m3"

    switcher.deactivate()

    assert session.files[copilot] == "{}"
    assert codebuddy not in session.files
    assert cc_switch.providers["codebuddy"] == set()
    assert (
        "ann",
        "codebuddy",
        ("provider", "delete", "m3", "--yes"),
    ) in cc_switch.calls


def test_codebuddy_code_gets_a_session_key_beside_its_model(tmp_path):
    codebuddy = "/home/ann/.codebuddy/settings.json"
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)

    activate(switcher, {"codebuddy": {"model": "m2"}})

    settings = json.loads(session.files[codebuddy])
    assert settings["env"] == {"CODEBUDDY_API_KEY": "neutrino"}
    assert KEY not in session.files[codebuddy]

    switcher.deactivate()

    assert codebuddy not in session.files


def test_a_codebuddy_key_the_person_set_stays():
    text = '{\n  "env": {\n    "CODEBUDDY_API_KEY": "own"\n  }\n}\n'

    assert with_codebuddy_key(text) == text
    assert json.loads(with_codebuddy_key('{"env": {"A": "1"}}'))["env"] == {
        "A": "1",
        "CODEBUDDY_API_KEY": "neutrino",
    }
    assert with_codebuddy_key("not json") == "not json"


def test_minimax_code_starts_on_the_hub_s_model(tmp_path):
    mcode = "/home/ann/.minimax/config.yaml"
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)

    activate(switcher, {"mcode": {"model": "m1"}})

    assert session.files[mcode].startswith(
        'defaultModel: "custom_provider:neutrino/m1"\n'
    )

    activate(switcher, {"mcode": {"model": "m2"}})

    assert session.files[mcode].startswith(
        'defaultModel: "custom_provider:neutrino/m2"\n'
    )
    assert session.files[mcode].count("defaultModel:") == 1

    switcher.deactivate()

    assert mcode not in session.files
    assert cc_switch.providers["mcode"] == set()


def test_the_yaml_model_follows_the_json_model_s_rules():
    text = "custom_provider:\n  neutrino:\n    kind: custom\n"
    own = "defaultModel: minimax/M4\n" + text
    written = 'defaultModel: "custom_provider:neutrino/m1"\n' + text

    assert with_yaml_default_model(own, "defaultModel", "x/m1", "") == (own, "")
    assert with_yaml_default_model(
        written, "defaultModel", "x/m2", "custom_provider:neutrino/m1"
    ) == ('defaultModel: "x/m2"\n' + text, "x/m2")
    assert with_yaml_default_model(
        written, "defaultModel", "", "custom_provider:neutrino/m1"
    ) == (text, "")


@pytest.mark.parametrize("app", SWITCHER_APPS)
def test_each_tool_is_switched_on_and_back_alone(tmp_path, app):
    folder = "/".join(("/home/ann",) + app_dir(app, "linux"))
    own = {f"{folder}/own.txt": "mine"}
    config = {"default": "m1"} if app == "claude" else {"model": "claude-m1"}
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch, dict(own))

    assert activate(switcher, {app: config}) == [app]

    assert [path for path in session.files if path not in own] != []
    assert switcher.read_record(app) is not None
    assert [name for name in os.listdir(tmp_path / "ai_tools" / "ann")] == [
        app + ".json"
    ]

    switcher.deactivate()

    assert session.files == own
    assert "neutrino" not in cc_switch.providers[app]


def test_each_system_has_its_own_folder_for_some_tools():
    assert app_dir("claude_desktop", "linux") == (".config",)
    assert app_dir("claude_desktop", "darwin") == ("Library", "Application Support")
    assert app_dir("claude_desktop", "windows") == ("AppData", "Local")
    assert app_dir("hermes", "windows") == ("AppData", "Local", "hermes")
    assert app_dir("hermes", "darwin") == (".hermes",)


# --- the client's own: the carried program, the store, this person's files ---


def test_only_the_carried_program_is_run(monkeypatch):
    import neutrino_client.bundled as bundled

    monkeypatch.setattr(
        bundled, "cc_switch_path", lambda: "/opt/neutrino/client/bin/cc-switch"
    )
    assert switcher_module.find_cli() == "/opt/neutrino/client/bin/cc-switch"

    monkeypatch.setattr(bundled, "cc_switch_path", lambda: "")
    assert switcher_module.find_cli() is None
    assert switcher_module.is_installed() is False


def recording_run(monkeypatch, *, code=0, out="ok", err=""):
    """cc-switch, run quietly, recorded with every keyword it was given."""
    import subprocess

    import neutrino_client.bundled as bundled

    monkeypatch.setattr(bundled, "cc_switch_path", lambda: "/opt/cc")
    runs = []

    def run(command, **kwargs):
        runs.append((list(command), kwargs))
        return subprocess.CompletedProcess(command, code, stdout=out, stderr=err)

    monkeypatch.setattr(switcher_module, "run_quietly", run)
    return runs


def test_cc_switch_runs_as_this_person_on_the_client_s_own_store(monkeypatch, tmp_path):
    runs = recording_run(monkeypatch)
    session = switcher_module.ClientSwitchSession(home=str(tmp_path), os_name="linux")

    assert session.cc(["provider", "list"], "claude_desktop") == "ok"

    command, kwargs = runs[0]
    assert command == ["/opt/cc", "--app", "claude-desktop", "provider", "list"]
    assert kwargs["timeout_s"] == switcher_module.COMMAND_TIMEOUT_S
    assert kwargs["encoding"] == "utf-8"
    store = kwargs["environment"][switcher_module.SWITCHER_STORE_VARIABLE]
    assert store == switcher_module._store_path()
    assert not any("runuser" in part or "sudo" in part for part in command)


def test_a_tool_switched_before_the_store_runs_on_the_person_s_own(
    monkeypatch, tmp_path
):
    runs = recording_run(monkeypatch)
    monkeypatch.setenv(switcher_module.SWITCHER_STORE_VARIABLE, "/elsewhere")
    session = switcher_module.ClientSwitchSession(home=str(tmp_path), os_name="linux")
    session.is_own_store = False

    session.cc(["provider", "list"], "claude")

    assert switcher_module.SWITCHER_STORE_VARIABLE not in runs[0][1]["environment"]


def test_a_refusing_cc_switch_is_the_command_s_own_error_unless_unchecked(
    monkeypatch, tmp_path
):
    import subprocess

    recording_run(monkeypatch, code=1, out="", err="no store")
    session = switcher_module.ClientSwitchSession(home=str(tmp_path), os_name="linux")

    with pytest.raises(subprocess.CalledProcessError) as caught:
        session.cc(["use", "x"], "claude")
    assert caught.value.stderr == "no store"
    assert session.cc(["use", "x"], "claude", is_checked=False) == ""


def test_with_no_carried_program_nothing_runs(monkeypatch, tmp_path):
    import neutrino_client.bundled as bundled

    monkeypatch.setattr(bundled, "cc_switch_path", lambda: "")
    session = switcher_module.ClientSwitchSession(home=str(tmp_path), os_name="linux")

    with pytest.raises(ToolSwitchError):
        session.cc(["provider", "list"], "claude")


def test_a_kept_file_s_bytes_survive_the_round_trip(tmp_path):
    session = switcher_module.ClientSwitchSession(home=str(tmp_path), os_name="linux")
    path = session.path(".codex", "config.toml")
    os.makedirs(os.path.dirname(path))
    with open(path, "wb") as stream:
        stream.write(b'model = "m\xff"\r\n')

    text = session.read_text(path)
    session.remove(path)
    session.write_text(path, text)

    with open(path, "rb") as stream:
        assert stream.read() == b'model = "m\xff"\r\n'
    assert session.read_text(session.path("absent")) == ""


@pytest.mark.skipif(os.name == "nt", reason="modes are POSIX")
def test_a_file_s_mode_is_read_and_set_and_an_empty_folder_goes(tmp_path):
    session = switcher_module.ClientSwitchSession(home=str(tmp_path), os_name="linux")
    folder = session.path(".kimi-code")
    session.make_dir(folder)
    path = os.path.join(folder, "config.toml")
    session.write_text(path, "x")
    session.set_mode(path, 0o600)

    assert session.mode_of(path) == 0o600
    session.remove_empty_dir(folder)
    assert session.is_dir(folder)
    session.remove(path)
    session.remove_empty_dir(folder)
    assert not session.is_dir(folder)


def test_a_payload_file_is_gone_after_its_run(monkeypatch, tmp_path):
    seen = []
    session = switcher_module.ClientSwitchSession(home=str(tmp_path), os_name="linux")

    def cc(arguments, app, *, is_checked=True):
        with open(arguments[-1], encoding="utf-8") as stream:
            seen.append((arguments[-1], stream.read()))
        return "extracted"

    session.cc = cc

    assert (
        session.with_payload(
            '{"a": 1}', ["config", "common", "extract", "--file"], "claude"
        )
        == "extracted"
    )
    assert seen[0][1] == '{"a": 1}'
    assert not os.path.exists(seen[0][0])


def test_the_module_keeps_its_records_under_the_client_s_configuration(
    monkeypatch, tmp_path
):
    cc_switch = FakeCcSwitch()
    session = FakeSession(cc_switch)
    monkeypatch.setattr(switcher_module, "ClientSwitchSession", lambda: session)
    record_dir = os.path.join(
        switcher_module._platform().config_dir(),
        switcher_module.CLIENT_ORIGINAL_DIR_NAME,
    )

    assert (
        switcher_module.activate(
            base_url=HUB, api_key=KEY, tool_configs={"codex": CONFIGS["codex"]}
        )
        == "codex"
    )
    assert os.listdir(record_dir) == ["codex.json"]
    assert switcher_module.is_left_over()

    assert switcher_module.deactivate() == "codex → default"
    assert os.listdir(record_dir) == []
    assert not switcher_module.is_left_over()


DSH_WEB = "/home/ann/.dsh/profiles/web/cordis.patch.yml"


def test_deepseek_harness_gets_its_provider_whole_with_every_served_model(tmp_path):
    cc_switch = FakeCcSwitch()
    switcher, session = switcher_for(tmp_path, cc_switch)
    lengths = {"m1": {"context_length": 65536, "output_limit": 8192}}

    assert switcher.activate(
        base_url=HUB,
        api_key=KEY,
        tool_configs={"dsh": {"models": ["m1", "m2"]}},
        context_lengths=lengths,
    ) == ["dsh"]

    added = dict(
        argument.split("=", 1) for argument in cc_switch.added["dsh"] if "=" in argument
    )
    provider = json.loads(added["--config"])
    assert provider == {
        "name": "Neutrino Hub",
        "api": "openai-completions",
        "options": {"baseURL": HUB + "/v1", "apiKey": KEY},
        "compat": {"supportsDeveloperRole": False, "maxTokensField": "max_tokens"},
        "models": {
            "m1": {"name": "m1", "limit": {"context": 65536, "output": 8192}},
            "m2": {"name": "m2"},
        },
    }
    assert "--base-url=" + HUB + "/v1" not in cc_switch.added["dsh"]
    assert HUB + "/v1" in session.files[DSH_WEB]
    record = switcher.read_record("dsh")
    assert list(record["kept"]) == list(switcher_module.SWITCHER_APP_KEPT_FILES["dsh"])
    assert KEY not in json.dumps(record)

    assert switcher.activate(
        base_url=HUB,
        api_key=KEY,
        tool_configs={"dsh": {"models": ["m1", "m2", "m3"]}},
        context_lengths=lengths,
    ) == ["dsh"]

    switcher.deactivate()

    assert session.files == {}
    assert "neutrino" not in cc_switch.providers["dsh"]


def test_the_provider_list_is_read_from_the_object_cc_switch_prints():
    printed = json.dumps(
        {
            "app": "claude",
            "current": "neutrino",
            "providers": [
                {
                    "id": "default",
                    "name": "d",
                    "category": "custom",
                    "is_current": False,
                },
                {
                    "id": "neutrino",
                    "name": "n",
                    "category": "custom",
                    "is_current": True,
                },
            ],
        }
    )

    assert switcher_module.providers_of(printed) == {
        "default": False,
        "neutrino": True,
    }
    assert switcher_module.providers_of('[{"id": "neutrino", "isCurrent": true}]') == {}
    assert switcher_module.providers_of("not json") == {}
