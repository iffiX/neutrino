"""Each Claude account's turns: which records count, and the 7 days kept."""

import json
from datetime import datetime, timedelta, timezone

import pytest

from neutrino_hub.modules.cliproxyapi import thread_turns as turns_module
from neutrino_hub.modules.cliproxyapi.thread_turns import (
    add_thread_turns,
    claude_code_turns,
    forget_thread_turns,
    read_thread_turns,
)

NOW = datetime(2027, 1, 8, 12, 30, tzinfo=timezone.utc)
HOUR = "2027-01-08T12"
ACCOUNTS = {"index-a": "claude-a.json", "index-b": "claude-b.json"}


def record(request_id: str = "one", **fields) -> dict:
    """One answered turn, trimmed to the fields the count reads, as 8.1.43 queues it."""
    return {
        "timestamp": "2027-01-08T20:15:04.123456789+08:00",
        "request_id": request_id,
        "auth_index": "index-a",
        "provider": "claude",
        "endpoint": "POST /v1/messages",
        "user_agent": "claude-cli/2.1.358 (external, cli)",
        "model": "claude-opus-5-6",
        "failed": False,
        "stream": True,
        **fields,
    }


@pytest.fixture
def state_root(monkeypatch, tmp_path):
    monkeypatch.setattr(turns_module.constants, "UTILS_STATE_ROOT", tmp_path)
    return tmp_path


def test_a_turn_is_a_request_whatever_its_attempts():
    records = [
        record("one", failed=True),
        record("one", failed=True),
        record("one", auth_index="index-b"),
        record("two"),
        record("three", failed=True),
    ]
    assert claude_code_turns(records, ACCOUNTS) == [
        ("claude-b.json", HOUR, "one"),
        ("claude-a.json", HOUR, "two"),
    ]


@pytest.mark.parametrize(
    "fields",
    [
        {"model": "claude-haiku-5-5"},
        {"user_agent": "curl/8"},
        {"provider": "codex"},
        {"endpoint": "POST /v1/messages/count_tokens"},
        {"auth_index": "index-of-an-api-key"},
        {"timestamp": "no time"},
        {"request_id": ""},
    ],
)
def test_what_is_no_turn_of_an_account(fields):
    assert claude_code_turns([{**record(), **fields}, "no record"], ACCOUNTS) == []


def test_a_turn_without_a_stream_counts():
    assert len(claude_code_turns([record("one", stream=False)], ACCOUNTS)) == 1


def test_two_accounts_are_counted_apart_and_read_after_a_restart(state_root):
    turns = claude_code_turns(
        [record("one"), record("two"), record("three", auth_index="index-b")], ACCOUNTS
    )
    add_thread_turns(turns, {"two", "three", "another"}, now=NOW)
    add_thread_turns([("claude-a.json", HOUR, "four")], {"four"}, now=NOW)

    # Nothing but the file carries the counts.
    assert read_thread_turns(now=NOW) == {
        "claude-a.json": {"total": 3, "continued": 2},
        "claude-b.json": {"total": 1, "continued": 1},
    }
    path = state_root / "cliproxyapi/thread_turns.json"
    assert path.stat().st_mode & 0o777 == 0o600
    assert json.loads(path.read_text()) == {
        "accounts": {"claude-a.json": {HOUR: [3, 2]}, "claude-b.json": {HOUR: [1, 1]}}
    }


def test_a_removed_account_loses_its_turns(state_root):
    del state_root
    add_thread_turns(
        [("claude-a.json", HOUR, "one"), ("claude-b.json", HOUR, "two")], set(), now=NOW
    )
    forget_thread_turns("claude-a.json")
    forget_thread_turns("claude-gone.json")
    assert set(read_thread_turns(now=NOW)) == {"claude-b.json"}


def test_an_hour_counts_for_7_days_and_is_then_dropped(state_root):
    add_thread_turns([("claude-a.json", HOUR, "one")], {"one"}, now=NOW)
    last = NOW + timedelta(days=7)
    assert read_thread_turns(now=last) == {
        "claude-a.json": {"total": 1, "continued": 1}
    }
    past = last + timedelta(hours=1)
    assert read_thread_turns(now=past) == {}

    add_thread_turns([("claude-b.json", "2027-01-15T13", "two")], set(), now=past)
    stored = json.loads((state_root / "cliproxyapi/thread_turns.json").read_text())
    assert set(stored["accounts"]) == {"claude-b.json"}


@pytest.mark.parametrize(
    "text",
    [
        "{",
        "[]",
        '{"accounts": []}',
        '{"accounts": {"a": [1]}}',
        '{"accounts": {"a": {"2027-01-08T12": [1, 2]}}}',
        '{"accounts": {"a": {"2027-01-08T12": [true, 0]}}}',
    ],
)
def test_a_store_that_does_not_parse_reads_as_empty(state_root, text):
    path = state_root / "cliproxyapi/thread_turns.json"
    path.parent.mkdir()
    path.write_text(text)
    assert read_thread_turns(now=NOW) == {}
