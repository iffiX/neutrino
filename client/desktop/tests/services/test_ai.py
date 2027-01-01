"""The AI service: one person's apply, converged on the exit hub's grant.

The key comes from the exit hub's ``ai`` entry over its ``service`` stream,
opened on every reconcile, and the tools are pointed at the entry's forward
on the loopback, ``http://127.0.0.1:<local port><path>``, never at the
gateway's own address; the forward is made at activation and ends when the
tools are pointed away or the exit moves. The staged choices are what each tool is
pointed with, and the grant's model is only the prefill default for a slot
nobody has chosen. The store never holds a key and never holds the toggle:
a handler starts with the tools pointed nowhere, restore puts them back the
way activation found them, and letting go of the hub the tools point at
restores them too, unless another hub is the exit, where the refresh that
follows moves them in one activation and the adopt record stands.
"""

import json

import pytest

from neutrino_client.exceptions import (
    GatewayRefusedDetail,
    GatewayUnreachable,
    GatewayUntrusted,
    ToolSwitchError,
)
from neutrino_client.services.ai import (
    AiServiceHandler,
    ai_entry_id,
    clean_tool_configs,
    endpoint_port,
    local_base_url,
    resolved_configs,
    rows_of,
)
from neutrino_client.services.store import ClientServiceStore
from neutrino_client.services.switcher import SWITCHER_APPS
from tests.conftest import SERVICES, discard


def run_inline(target):
    """The lane's thread starter, running the job right here."""
    target()


ENTRY = {
    "hub_id": "h1",
    "id": "ai",
    "type": "ai",
    "title": "AI tools",
    "payload": {
        "endpoint": "http://hub:8080",
        "protocol": "anthropic",
        "models": ["m1", "m2", "m3"],
    },
    "is_healthy": True,
    "source": "module",
    "description": "",
}
CREDENTIAL = {"api_key": "key-1", "model": "m1"}  # scan: allow
# Where the forward of each hub's gateway listens, as the fake registry
# hands it out.
HOME_LOCAL = "http://127.0.0.1:21001"
OFFICE_LOCAL = "http://127.0.0.1:21002"


class FakeForwards:
    """The forward registry, its ports handed out by hub and nothing listening."""

    PORTS = {"h1": 21001, "h2": 21002}

    def __init__(self):
        self.running = {}
        self.ensured = []
        self.error = None

    def ensure(self, *, hub_id, entry_id, own_port, kind, local_port=0):
        if self.error is not None:
            raise self.error
        self.ensured.append((hub_id, entry_id, own_port, kind))
        self.running[(hub_id, entry_id)] = self.PORTS[hub_id]
        return self.PORTS[hub_id]

    def stop(self, hub_id, entry_id):
        return self.running.pop((hub_id, entry_id), None) is not None


class FakeHub:
    """The close a hub answers the ai entry's service stream with, scripted.

    Attributes:
        exit_hub_id: What the resident names as the exit hub.
        opened: ``(hub_id, entry_id)`` for every stream opened, in order.
    """

    def __init__(self, reply=None, error=None):
        self.reply = dict(CREDENTIAL) if reply is None else reply
        self.error = error
        self.exit_hub_id = "h1"
        self.opened = []

    def open_service(self, hub_id, entry_id):
        self.opened.append((hub_id, entry_id))
        if self.error is not None:
            raise self.error
        return dict(self.reply)

    def exit(self) -> str:
        return self.exit_hub_id


class FakeSwitcher:
    """A switcher that keeps cc-switch's adopt record the way the real one does.

    Attributes:
        provider: The provider Claude Code stands on right now.
        records: The adopt record per tool: what was current before the hub.
    """

    def __init__(self):
        self.active = None
        self.has_cli = True
        self.calls = []
        self.lengths = []
        self.activate_error = None
        self.deactivate_error = None
        self.active_apps = set()
        self.provider = "official"
        self.records = {}

    def is_left_over(self):
        return bool(self.active_apps)

    def is_installed(self):
        return self.has_cli

    def find_cli(self):
        return "/opt/neutrino/client/bin/cc-switch" if self.has_cli else None

    def is_active(self, *, base_url, api_key="", model=""):
        return self.active == (base_url, api_key, model)

    def activate(self, *, base_url, api_key, tool_configs=None, context_lengths=None):
        if self.activate_error is not None:
            raise self.activate_error
        self.calls.append(("activate", base_url, api_key, tool_configs))
        self.lengths.append(context_lengths)
        if "claude" not in self.records:
            self.records["claude"] = {"previous": self.provider}
        self.provider = "neutrino"
        default = (tool_configs or {}).get("claude", {}).get("default", "")
        if self.active == (base_url, api_key, default):
            return ""
        self.active = (base_url, api_key, default)
        return "claude"

    def deactivate(self, *, base_url=""):
        if self.deactivate_error is not None:
            raise self.deactivate_error
        self.calls.append(("deactivate", base_url))
        self.provider = self.records.pop("claude", {}).get("previous", "official")
        self.active = None
        return "claude → as it was"


@pytest.fixture
def subject(tmp_path):
    store = ClientServiceStore(path=str(tmp_path / "state.json"))
    fake = FakeSwitcher()
    hub = FakeHub()
    hub.forwards = FakeForwards()
    hub.has_agent = False
    handler = AiServiceHandler(
        store=store,
        original_dir=str(tmp_path / "original"),
        open_service=hub.open_service,
        exit_hub_id=hub.exit,
        forwards=hub.forwards,
        log=discard,
        switcher_module=fake,
        start_thread=run_inline,
        is_managed=lambda: hub.has_agent,
    )
    return handler, store, fake, hub


def activations(fake) -> list:
    return [call for call in fake.calls if call[0] == "activate"]


def test_apply_opens_the_entrys_stream_and_activates_with_the_prefill_default(
    subject,
):
    handler, store, fake, hub = subject

    outcome = handler.act(entries=[ENTRY], body={"is_enabled": True})

    assert outcome == {}
    assert hub.opened == [("h1", "ai")]
    kind, base_url, api_key, tool_configs = fake.calls[-1]
    assert (kind, base_url, api_key) == ("activate", HOME_LOCAL, "key-1")
    assert hub.forwards.ensured == [("h1", "ai", 8080, "ai")]
    assert hub.forwards.running == {("h1", "ai"): 21001}
    assert tool_configs["claude"] == {
        "default": "m1",
        "opus": "m1",
        "sonnet": "m1",
        "haiku": "m1",
        "has_hour_cache": False,
    }
    row = handler.state()["ai"]
    assert row["is_enabled"] is True and row["is_active"] is True
    assert row["code"] == ""


def test_staged_choices_beat_the_grants_model(subject):
    handler, store, fake, _hub = subject

    handler.act(
        entries=[ENTRY],
        body={
            "is_enabled": True,
            "tool_configs": {
                "claude": {"default": "m2", "haiku": "m3"},
                "codex": {"model": "m2", "model_reasoning_effort": "high"},
                "gemini": {"model": "m3"},
            },
        },
    )

    tool_configs = fake.calls[-1][3]
    assert tool_configs["claude"] == {
        "default": "m2",
        "opus": "m1",
        "sonnet": "m1",
        "haiku": "m3",
        "has_hour_cache": False,
    }
    assert tool_configs["codex"] == {"model": "m2", "model_reasoning_effort": "high"}
    assert tool_configs["gemini"] == {"model": "m3"}
    assert handler.state()["ai_tool_configs"]["codex"]["model"] == "m2"


def test_a_missing_cli_is_a_bundle_refusal_never_an_install(subject):
    handler, store, fake, _hub = subject
    fake.has_cli = False

    handler.act(entries=[ENTRY], body={"is_enabled": True})

    row = handler.state()["ai"]
    assert row["state"] == "absent"
    assert row["code"] == "bundle_missing"
    assert row["params"] == {"binary": "cc-switch"}
    assert activations(fake) == []


def test_enabling_with_no_ai_entry_published_waits_for_one(subject):
    handler, store, fake, hub = subject

    handler.act(entries=[], body={"is_enabled": True})
    assert handler.state()["ai"]["code"] == "no_endpoint"
    assert hub.opened == []
    assert activations(fake) == []

    handler.refresh(entries=[ENTRY])

    assert hub.opened == [("h1", "ai")]
    assert handler.state()["ai"]["is_active"] is True


def test_only_the_exit_hubs_entry_is_asked(subject):
    """Another hub's gateway, even one with the same entry id, is not it."""
    handler, _store, fake, hub = subject
    office = dict(ENTRY, hub_id="h2", payload=dict(ENTRY["payload"], endpoint="o"))
    hub.exit_hub_id = "h2"

    handler.act(entries=[ENTRY], body={"is_enabled": True})
    assert handler.state()["ai"]["code"] == "no_endpoint"
    assert hub.opened == []

    handler.refresh(entries=[ENTRY, office])

    assert hub.opened == [("h2", "ai")]
    assert handler.state()["ai"]["is_active"] is True
    assert handler._granted["hub_id"] == "h2"


def test_moving_the_exit_is_one_activation_at_the_new_hub(subject):
    handler, _store, fake, hub = subject
    office = dict(ENTRY, hub_id="h2")
    handler.act(entries=[ENTRY, office], body={"is_enabled": True})
    hub.exit_hub_id = "h2"
    hub.reply = dict(CREDENTIAL)

    handler.refresh(entries=[ENTRY, office])

    assert hub.opened == [("h1", "ai"), ("h2", "ai")]
    assert [call[0] for call in fake.calls] == ["activate", "activate"]
    assert fake.calls[-1][1] == OFFICE_LOCAL
    assert handler._granted["hub_id"] == "h2"
    assert hub.forwards.running == {("h2", "ai"): 21002}


def test_two_exit_switches_leave_one_adopt_record_and_the_endpoint_follows(
    subject,
):
    handler, _store, fake, hub = subject
    office = dict(ENTRY, hub_id="h2")
    handler.act(entries=[ENTRY, office], body={"is_enabled": True})

    hub.exit_hub_id = "h2"
    hub.reply = dict(CREDENTIAL)
    handler.refresh(entries=[ENTRY, office])
    hub.exit_hub_id = "h1"
    hub.reply = dict(CREDENTIAL)
    handler.refresh(entries=[ENTRY, office])

    assert [call[0] for call in fake.calls] == ["activate", "activate", "activate"]
    assert fake.records == {"claude": {"previous": "official"}}
    assert fake.provider == "neutrino"
    assert handler._granted == {
        "hub_id": "h1",
        "entry_id": "ai",
        "base_url": HOME_LOCAL,
        "model": "m1",
    }
    assert [call[1] for call in activations(fake)] == [
        HOME_LOCAL,
        OFFICE_LOCAL,
        HOME_LOCAL,
    ]


def test_letting_go_of_the_exit_leaves_the_tools_for_the_refresh_to_move(subject):
    """The hub the tools point at goes and another is the exit: no
    deactivation, one activation at the new hub."""
    handler, _store, fake, hub = subject
    office = dict(ENTRY, hub_id="h2")
    handler.act(entries=[ENTRY, office], body={"is_enabled": True})
    hub.exit_hub_id = "h2"
    hub.reply = dict(CREDENTIAL)

    assert handler.release_hub("h1") == 0
    assert [call for call in fake.calls if call[0] == "deactivate"] == []
    assert handler._granted["hub_id"] == "h1"

    handler.refresh(entries=[office])

    assert [call[0] for call in fake.calls] == ["activate", "activate"]
    assert handler._granted == {
        "hub_id": "h2",
        "entry_id": "ai",
        "base_url": OFFICE_LOCAL,
        "model": "m1",
    }
    assert fake.records == {"claude": {"previous": "official"}}


def test_letting_go_of_the_exit_with_the_toggle_off_restores_the_tools(subject):
    handler, _store, fake, hub = subject
    office = dict(ENTRY, hub_id="h2")
    handler.act(entries=[ENTRY, office], body={"is_enabled": True})
    with handler._lock:
        handler._is_enabled = False
    hub.exit_hub_id = "h2"

    assert handler.release_hub("h1") == 0

    assert [call for call in fake.calls if call[0] == "deactivate"] == [
        ("deactivate", HOME_LOCAL)
    ]
    assert handler._granted == {}


def test_letting_go_of_the_hub_the_tools_point_at_restores_them(subject):
    handler, _store, fake, _hub = subject
    handler.act(entries=[ENTRY], body={"is_enabled": True})

    assert handler.release_hub("h2") == 0
    assert [call for call in fake.calls if call[0] == "deactivate"] == []

    assert handler.release_hub("h1") == 0
    assert handler.release_hub("h1") == 0

    assert [call for call in fake.calls if call[0] == "deactivate"] == [
        ("deactivate", HOME_LOCAL)
    ]
    assert handler.state()["ai"]["is_enabled"] is True
    assert handler.state()["ai"]["is_active"] is False


def test_a_grant_with_no_endpoint_is_no_endpoint(subject):
    handler, _store, fake, hub = subject
    hub.reply = {"api_key": "", "model": "m1"}

    handler.act(entries=[ENTRY], body={"is_enabled": True})

    row = handler.state()["ai"]
    assert (row["code"], row["is_active"], row["state"]) == (
        "no_endpoint",
        False,
        "installed",
    )
    assert activations(fake) == []


@pytest.mark.parametrize(
    "error, code",
    [
        (GatewayUnreachable("down"), "hub_unreachable"),
        (GatewayUntrusted("pin"), "hub_untrusted"),
        (GatewayRefusedDetail(code="client_disabled", params={}), "client_disabled"),
    ],
)
def test_a_hub_that_does_not_grant_is_typed_and_the_tools_stay(subject, error, code):
    handler, _store, fake, hub = subject
    hub.error = error

    handler.act(entries=[ENTRY], body={"is_enabled": True})

    row = handler.state()["ai"]
    assert row["code"] == code
    assert row["is_active"] is False
    assert row["state"] == "installed"
    assert row["is_enabled"] is True
    assert activations(fake) == []


def test_a_refresh_activates_once_the_hub_grants(subject):
    handler, _store, fake, hub = subject
    hub.error = GatewayUnreachable("down")
    handler.act(entries=[ENTRY], body={"is_enabled": True})

    hub.error = None
    handler.refresh(entries=SERVICES)

    assert hub.opened == [("h1", "ai"), ("h1", "ai")]
    assert handler.state()["ai"]["is_active"] is True


def test_a_rotated_key_is_applied_on_the_next_refresh(subject):
    handler, _store, fake, hub = subject
    handler.act(entries=[ENTRY], body={"is_enabled": True})
    before = len(activations(fake))

    hub.reply = dict(CREDENTIAL, api_key="key-2")
    handler.refresh(entries=[ENTRY])

    assert fake.calls[-1][2] == "key-2"
    assert len(activations(fake)) == before + 1


def test_a_refresh_while_the_tools_are_off_opens_no_stream(subject):
    handler, _store, fake, hub = subject

    handler.refresh(entries=[ENTRY])

    assert hub.opened == []
    assert fake.calls == []
    assert handler.state()["ai"]["is_enabled"] is False


def test_an_already_pointed_person_is_looked_at_and_left_as_they_stand(subject):
    """Every tool is asked each time, so an upgrade that changes one tool's
    endpoint reaches a person whose Claude Code already stood on the hub."""
    handler, _store, fake, _hub = subject
    fake.active = (HOME_LOCAL, "key-1", "m1")

    handler.act(entries=[ENTRY], body={"is_enabled": True})

    assert activations(fake)
    assert fake.active == (HOME_LOCAL, "key-1", "m1")
    assert handler.state()["ai"]["is_active"] is True


def test_disabling_uses_the_endpoint_the_activation_granted(subject):
    handler, _store, fake, hub = subject
    handler.act(entries=[ENTRY], body={"is_enabled": True})

    outcome = handler.act(entries=[ENTRY], body={"is_enabled": False})

    assert outcome == {}
    assert ("deactivate", HOME_LOCAL) in fake.calls
    assert handler.state()["ai"]["is_active"] is False
    assert hub.opened == [("h1", "ai")]

    handler.act(entries=[ENTRY], body={"is_enabled": False})
    assert len([call for call in fake.calls if call[0] == "deactivate"]) == 1


def test_a_failed_activation_is_a_typed_failed_state(subject):
    handler, store, fake, _hub = subject
    fake.activate_error = ToolSwitchError("cc-switch refused")

    handler.act(entries=[ENTRY], body={"is_enabled": True})

    row = handler.state()["ai"]
    assert row["state"] == "failed"
    assert row["code"] == "switch_failed"
    assert row["params"] == {"detail": "cc-switch refused"}


def test_restore_puts_the_tools_back_and_keeps_the_choice(subject):
    handler, _store, fake, _hub = subject
    handler.act(entries=[ENTRY], body={"is_enabled": True})

    handler.restore()
    handler.restore()

    assert [call for call in fake.calls if call[0] == "deactivate"] == [
        ("deactivate", HOME_LOCAL)
    ]
    assert handler.state()["ai"]["is_enabled"] is True
    assert handler.state()["ai"]["is_active"] is False


def test_a_restore_that_fails_raises_and_keeps_the_grant(subject):
    handler, _store, fake, _hub = subject
    handler.act(entries=[ENTRY], body={"is_enabled": True})
    fake.deactivate_error = ToolSwitchError("cc-switch kept the hub's provider")

    with pytest.raises(ToolSwitchError):
        handler.release()

    assert handler.state()["ai"]["is_active"] is True
    fake.deactivate_error = None
    assert handler.release() == 0
    assert handler.state()["ai"]["is_active"] is False


def test_restore_after_shutdown_reactivates_on_the_next_refresh(subject):
    handler, _store, fake, _hub = subject
    handler.act(entries=[ENTRY], body={"is_enabled": True})
    handler.release()

    handler.refresh(entries=[ENTRY])

    assert fake.calls[-1][0] == "activate"


def test_an_apply_without_the_toggle_is_refused(subject):
    handler, _store, fake, hub = subject

    refused = handler.act(entries=[ENTRY], body={"tool_configs": {}})

    assert refused == {"code": "unknown_request", "params": {}}
    assert fake.calls == []
    assert hub.opened == []


def test_a_fresh_handler_points_the_tools_nowhere(subject):
    handler, _store, fake, hub = subject

    row = handler.state()["ai"]

    assert row["is_enabled"] is False
    assert row["is_active"] is False
    assert fake.calls == []

    handler.refresh(entries=[ENTRY])

    assert activations(fake) == []
    assert hub.opened == []


def test_the_toggle_of_a_previous_run_is_not_kept(subject, tmp_path):
    handler, store, fake, hub = subject
    handler.act(entries=[ENTRY], body={"is_enabled": True})

    fresh = AiServiceHandler(
        store=store,
        original_dir=str(tmp_path / "original"),
        open_service=hub.open_service,
        exit_hub_id=hub.exit,
        forwards=FakeForwards(),
        log=discard,
        switcher_module=fake,
        start_thread=run_inline,
    )
    fresh.refresh(entries=[ENTRY])

    assert fresh.state()["ai"]["is_enabled"] is False
    assert fresh.state()["ai"]["is_active"] is False


def test_leftovers_of_an_unclean_exit_are_put_back(subject):
    handler, _store, fake, _hub = subject
    fake.active_apps = {"store"}

    handler.clear_leftovers()

    assert [call for call in fake.calls if call[0] == "deactivate"] == [
        ("deactivate", "")
    ]


def test_an_adopt_record_alone_is_a_leftover(subject, tmp_path):
    handler, _store, fake, _hub = subject
    original = tmp_path / "original"
    original.mkdir()
    (original / "claude.json").write_text("{}")

    handler.clear_leftovers()

    assert [call for call in fake.calls if call[0] == "deactivate"] == [
        ("deactivate", "")
    ]


def test_a_clean_machine_has_nothing_to_put_back(subject):
    handler, _store, fake, _hub = subject

    handler.clear_leftovers()

    assert fake.calls == []


def test_the_key_never_reaches_the_store_or_the_state(subject, tmp_path):
    handler, _store, _fake, _hub = subject
    handler.act(
        entries=[ENTRY],
        body={"is_enabled": True, "tool_configs": {"claude": {"default": "m1"}}},
    )

    raw = (tmp_path / "state.json").read_text()
    assert "key-1" not in raw
    assert "api_key" not in raw
    assert "key-1" not in json.dumps(handler.state())


def test_the_ai_entry_is_found_by_hub_and_type_whatever_its_id():
    assert ai_entry_id(SERVICES, "h1") == "ai"
    assert ai_entry_id(SERVICES, "h2") == "ai"
    assert ai_entry_id(SERVICES, "h9") == ""
    assert ai_entry_id([dict(ENTRY, id="gateway")], "h1") == "gateway"
    assert ai_entry_id([SERVICES[1]], "h1") == ""
    assert ai_entry_id([], "h1") == ""
    assert ai_entry_id(None, "h1") == ""


def test_tool_configs_are_cleaned_of_unknown_knobs():
    cleaned = clean_tool_configs(
        {
            "claude": {"default": "m1", "bogus": "x"},
            "codex": {"model": "m2", "model_reasoning_effort": "extreme"},
            "vim": {"model": "m9"},
        }
    )

    assert list(cleaned) == list(SWITCHER_APPS)
    assert cleaned["claude"] == {"default": "m1"}
    assert cleaned["codex"] == {"model": "m2"}
    assert cleaned["gemini"] == {}
    assert "vim" not in cleaned


def test_a_row_keeps_its_switch_and_drops_one_that_is_no_switch():
    cleaned = clean_tool_configs(
        {
            "kimi": {"is_enabled": True, "model": "k2"},
            "codex": {"is_enabled": "yes", "model": "m2"},
            "dsh": {"is_enabled": False, "model": "m9"},
        }
    )

    assert cleaned["kimi"] == {"is_enabled": True, "model": "k2"}
    assert cleaned["codex"] == {"model": "m2"}
    assert cleaned["dsh"] == {"is_enabled": False}


def test_four_tools_are_on_while_no_row_names_them_and_the_rest_off():
    rows = rows_of({"kimi": {"is_enabled": True}, "claude": {"is_enabled": False}})

    assert list(rows) == list(SWITCHER_APPS)
    on = [tool for tool, row in rows.items() if row["is_enabled"]]
    assert on == ["codex", "gemini", "opencode", "kimi"]


def test_only_the_tools_that_are_on_are_handed_to_the_switcher():
    resolved = resolved_configs(
        {"model": "m1"},
        {
            "codex": {"is_enabled": False, "model": "m3"},
            "copilot": {"is_enabled": True},
            "dsh": {"is_enabled": True},
        },
        ["m1", "m2"],
    )

    assert list(resolved) == ["claude", "gemini", "opencode", "dsh", "copilot"]
    assert resolved["copilot"] == {"model": "m1"}
    assert resolved["dsh"] == {"models": ["m1", "m2"]}


def test_resolved_configs_fill_every_unchosen_model():
    resolved = resolved_configs({"model": "m1"}, {"claude": {"opus": "m2"}})

    assert resolved["claude"] == {
        "default": "m1",
        "opus": "m2",
        "sonnet": "m1",
        "haiku": "m1",
        "has_hour_cache": False,
    }
    assert resolved["codex"] == {"model": "m1", "model_reasoning_effort": ""}
    assert resolved["gemini"] == {"model": "m1"}
    assert resolved["opencode"] == {"model": "m1"}


def test_claude_code_asks_for_one_hour_while_accounts_serve_all_four_slots():
    def has_hour(served, **choices) -> bool:
        rows = {"claude": {"is_enabled": True, **choices}}
        resolved = resolved_configs({"model": "m1"}, rows, None, served)
        return resolved["claude"]["has_hour_cache"]

    assert has_hour(["m1", "m2"], opus="m2") is True
    assert has_hour(["m1"], opus="m2") is False
    assert has_hour(["m1"], is_cache_time_automatic=False) is False


def test_the_cache_time_s_switch_is_kept_only_while_it_is_off():
    cleaned = clean_tool_configs({"claude": {"is_cache_time_automatic": False}})
    assert cleaned["claude"] == {"is_cache_time_automatic": False}
    cleaned = clean_tool_configs({"claude": {"is_cache_time_automatic": True}})
    assert cleaned["claude"] == {}


def test_the_entry_s_one_hour_names_reach_claude_code(subject):
    handler, _store, fake, _hub = subject
    payload = {**ENTRY["payload"], "hour_cache_models": ["m1", "m2", "m3"]}

    handler.act(entries=[{**ENTRY, "payload": payload}], body={"is_enabled": True})

    assert fake.calls[-1][3]["claude"]["has_hour_cache"] is True


def test_resolved_configs_keep_a_chosen_model_and_effort():
    resolved = resolved_configs(
        {"model": "m1"},
        {
            "codex": {"model": "m3", "model_reasoning_effort": "high"},
            "gemini": {"model": "m4"},
        },
    )

    assert resolved["codex"] == {"model": "m3", "model_reasoning_effort": "high"}
    assert resolved["gemini"] == {"model": "m4"}


def test_the_tools_get_the_endpoints_own_path_on_the_forward():
    assert local_base_url("http://hub:8080", 21001) == "http://127.0.0.1:21001"
    assert local_base_url("http://hub:8317/v1/", 20000) == "http://127.0.0.1:20000/v1"
    assert endpoint_port("http://hub:8317/v1") == 8317
    assert endpoint_port("http://hub/v1") == 0
    assert endpoint_port("http://hub:port/") == 0


def test_pointing_the_tools_away_ends_the_forward(subject):
    handler, _store, _fake, hub = subject
    handler.act(entries=[ENTRY], body={"is_enabled": True})
    assert hub.forwards.running == {("h1", "ai"): 21001}

    handler.act(entries=[ENTRY], body={"is_enabled": False})

    assert hub.forwards.running == {}


def test_restoring_the_tools_ends_the_forward(subject):
    handler, _store, _fake, hub = subject
    handler.act(entries=[ENTRY], body={"is_enabled": True})

    handler.restore()

    assert hub.forwards.running == {}


def test_a_forward_that_cannot_listen_points_no_tool(subject):
    handler, _store, fake, hub = subject
    hub.forwards.error = OSError("no free loopback port")

    handler.act(entries=[ENTRY], body={"is_enabled": True})

    row = handler.state()["ai"]
    assert (row["code"], row["is_active"]) == ("forward_failed", False)
    assert activations(fake) == []


def deactivations(fake) -> list:
    return [call for call in fake.calls if call[0] == "deactivate"]


def test_with_the_agent_installed_an_apply_is_refused_and_nothing_is_made(subject):
    handler, _store, fake, hub = subject
    hub.has_agent = True

    assert handler.check_gate() is True
    outcome = handler.act(entries=[ENTRY], body={"is_enabled": True})
    handler.refresh(entries=[ENTRY])

    assert outcome == {"code": "ai_tools_managed", "params": {}}
    assert hub.opened == [] and activations(fake) == []
    assert hub.forwards.ensured == []
    row = handler.state()["ai"]
    assert row["is_managed"] is True and row["is_enabled"] is False


def test_a_chip_on_when_the_agent_appears_is_deactivated_once(subject):
    handler, _store, fake, hub = subject
    handler.act(entries=[ENTRY], body={"is_enabled": True})
    hub.has_agent = True

    handler.check_gate()
    handler.refresh(entries=[ENTRY])
    handler.check_gate()
    handler.refresh(entries=[ENTRY])

    assert deactivations(fake) == [("deactivate", HOME_LOCAL)]
    assert hub.forwards.running == {}
    assert len(activations(fake)) == 1
    row = handler.state()["ai"]
    assert row["is_enabled"] is False and row["is_active"] is False


def test_leftovers_are_put_back_while_the_agent_is_installed(subject):
    handler, _store, fake, hub = subject
    hub.has_agent = True
    handler.check_gate()
    fake.active_apps = {"store"}

    handler.clear_leftovers()

    assert deactivations(fake) == [("deactivate", "")]


def test_the_gate_goes_away_with_the_agent(subject):
    handler, _store, fake, hub = subject
    hub.has_agent = True
    handler.check_gate()
    hub.has_agent = False

    assert handler.check_gate() is True
    outcome = handler.act(entries=[ENTRY], body={"is_enabled": True})

    assert outcome == {}
    assert handler.state()["ai"]["is_managed"] is False
    assert len(activations(fake)) == 1


def test_each_tool_is_given_the_entry_s_lengths_and_a_new_length_reaches_it(subject):
    handler, _store, fake, _hub = subject
    lengths = {"m1": {"context_length": 32768, "input_limit": 0, "output_limit": 0}}
    entry = {**ENTRY, "payload": {**ENTRY["payload"], "context_lengths": lengths}}

    handler.act(entries=[entry], body={"is_enabled": True})
    changed = {"m1": {"context_length": 16384, "input_limit": 0, "output_limit": 0}}
    handler.refresh(
        entries=[{**entry, "payload": {**entry["payload"], "context_lengths": changed}}]
    )

    assert fake.lengths == [lengths, changed]


def test_deepseek_harness_is_handed_every_model_the_entry_lists(subject):
    handler, _store, fake, _hub = subject

    handler.act(
        entries=[ENTRY],
        body={"is_enabled": True, "tool_configs": {"dsh": {"is_enabled": True}}},
    )

    (call,) = activations(fake)
    assert call[3]["dsh"] == {"models": ["m1", "m2", "m3"]}
    assert set(call[3]) == {"claude", "codex", "gemini", "opencode", "dsh"}


def test_the_state_shows_every_tool_s_row_with_its_switch(subject):
    handler, _store, _fake, _hub = subject

    handler.act(
        entries=[ENTRY],
        body={"is_enabled": False, "tool_configs": {"codex": {"is_enabled": False}}},
    )

    rows = handler.state()["ai_tool_configs"]
    assert list(rows) == list(SWITCHER_APPS)
    assert rows["codex"] == {"is_enabled": False}
    assert rows["claude"]["is_enabled"] is True
    assert rows["qoder"]["is_enabled"] is False
