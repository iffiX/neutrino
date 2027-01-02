"""An account's quota windows: from the gateway's signals and from a vendor's usage answer.

The auth-file entries are shaped as CLIProxyAPI 8.1.5 lists them
(``internal/api/handlers/management/auth_files.go``): the signals under
their canonical header names, ``observed_at`` and ``next_retry_after`` with
nanoseconds, a Codex ID token already reduced to its claims. The vendor
answers are shaped as each vendor's usage endpoint answers, trimmed to the
fields the read takes.
"""

from datetime import datetime, timezone

import httpx
import pytest

from neutrino_hub.modules.cliproxyapi import accounts as accounts_module
from neutrino_hub.modules.cliproxyapi.accounts import (
    CliproxyApiAccountClient,
    _account,
    forget_quota_read,
    merged_windows,
    read_quota_store,
    read_windows,
    signal_windows,
    store_quota_read,
)

CLAUDE_ENTRY = {
    "name": "claude-person.json",
    "auth_index": "a14afd0dfcb7d3e3",  # scan: allow
    "provider": "claude",
    "status": "active",
    "unavailable": False,
    "next_retry_after": "2026-11-26T09:00:00.123456789Z",
    "quota": {
        "observed_at": "2026-11-26T08:10:05.987654321Z",
        "signals": {
            "Anthropic-Ratelimit-Unified-5h-Utilization": "0.23",
            "Anthropic-Ratelimit-Unified-5h-Reset": "1795680000",
            "Anthropic-Ratelimit-Unified-7d-Utilization": "0.61",
            "Anthropic-Ratelimit-Unified-7d-Reset": "1796112000",
            "Anthropic-Ratelimit-Unified-Status": "allowed",
        },
    },
}

CODEX_ENTRY = {
    "name": "codex-person.json",
    "auth_index": "b25bfe1e0dc8e4f4",  # scan: allow
    "provider": "codex",
    "unavailable": True,
    "next_retry_after": "2026-11-26T09:30:00Z",
    "id_token": {
        "chatgpt_account_id": "acct-1",
        "plan_type": "plus",
        "chatgpt_subscription_active_start": "2026-11-01T00:00:00Z",
        "chatgpt_subscription_active_until": "2026-12-01T00:00:00+00:00",
    },
    "quota": {
        "observed_at": "2026-11-26T08:00:00Z",
        "signals": {
            "X-Codex-Primary-Used-Percent": "42",
            "X-Codex-Primary-Window-Minutes": "300",
            "X-Codex-Primary-Reset-At": "1795680000",
            "X-Codex-Secondary-Used-Percent": "7.5",
            "X-Codex-Secondary-Window-Minutes": "10080",
            "X-Codex-Secondary-Reset-At": "1796112000",
            "X-Codex-Plan-Type": "plus",
        },
    },
}

# A Codex login's entry whole, as 8.1.5 listed it in the lab on 2026-11-26
# after its usage limit, the person's names replaced and the ten-minute
# request counts left out.
CODEX_ENTRY_RECORDED = {
    "account": "person@example.com",
    "account_type": "oauth",
    "auth_index": "6a4a91aca5cc7abe",  # scan: allow
    "cooldowns": [
        {
            "scope": "credential",
            "reason": "credential_quota",
            "retry_at": "2026-11-27T00:50:19.460898001Z",
            "remaining_seconds": 3600,
        },
        {
            "scope": "model",
            "model_key": "gpt-6.2-sol",
            "reason": "quota",
            "retry_at": "2026-11-27T00:50:19.460898001Z",
            "remaining_seconds": 3600,
            "backoff_level": 0,
            "http_status": 429,
        },
    ],
    "created_at": "2026-11-26T23:48:21.289269833Z",
    "disabled": False,
    "email": "person@example.com",
    "failed": 1,
    "id": "codex-person.json",
    "id_token": {
        "chatgpt_account_id": "acct-1",
        "chatgpt_subscription_active_until": "2026-12-24T00:00:00Z",
        "plan_type": "plus",
    },
    "label": "person@example.com",
    "model_quotas": {
        "gpt-6.2-sol": {
            "observed_at": "2026-11-26T23:50:17.664818762Z",
            "signals": {"X-Codex-Primary-Used-Percent": "37"},
        }
    },
    "modtime": "2026-11-26T23:48:21.289269833Z",
    "name": "codex-person.json",
    "next_retry_after": "2026-11-27T00:50:19.460898001Z",
    "path": "/var/lib/neutrino/hub/cliproxyapi/auth/codex-person.json",
    "provider": "codex",
    "quota": {
        "observed_at": "2026-11-26T23:50:17.664818762Z",
        "signals": {
            "X-Codex-Plan-Type": "plus",
            "X-Codex-Primary-Reset-At": "1795744062",
            "X-Codex-Primary-Used-Percent": "37",
            "X-Codex-Primary-Window-Minutes": "300",
            "X-Codex-Secondary-Reset-At": "1795909662",
            "X-Codex-Secondary-Used-Percent": "64",
            "X-Codex-Secondary-Window-Minutes": "10080",
        },
    },
    "runtime_only": False,
    "size": 567,
    "source": "file",
    "status": "error",
    "status_message": '{"error": {"type": "usage_limit_reached"}}',
    "success": 1,
    "type": "codex",
    "unavailable": True,
    "updated_at": "2026-11-26T23:50:19.460898001Z",
}


def test_claudes_windows_come_from_its_signals_with_the_time_they_were_seen():
    account = _account(CLAUDE_ENTRY)

    assert account.signal_windows == [
        {
            "name": "5h",
            "used_share": 0.23,
            "resets_at": "2026-11-26T08:00:00Z",
            "seen_at": "2026-11-26T08:10:05Z",
            "origin": "signal",
        },
        {
            "name": "7d",
            "used_share": 0.61,
            "resets_at": "2026-12-01T08:00:00Z",
            "seen_at": "2026-11-26T08:10:05Z",
            "origin": "signal",
        },
    ]
    # A time the gateway names is kept only while it cools the account.
    assert account.next_retry_after == ""
    assert (account.plan, account.subscription_ends_at) == ("", "")


def test_codexs_windows_are_named_by_their_minutes_and_its_plan_read_from_its_token():
    account = _account(CODEX_ENTRY)

    assert [
        (window["name"], window["used_share"]) for window in account.signal_windows
    ] == [("5h", 0.42), ("7d", 0.075)]
    assert account.next_retry_after == "2026-11-26T09:30:00Z"
    assert account.plan == "plus"
    assert account.subscription_ends_at == "2026-12-01T00:00:00Z"
    assert account.vendor_account_id == "acct-1"


def test_a_codex_entry_as_8_1_5_lists_it_gives_its_windows_limit_and_plan():
    account = _account(CODEX_ENTRY_RECORDED)

    assert account.signal_windows == [
        {
            "name": "5h",
            "used_share": 0.37,
            "resets_at": "2026-11-27T01:47:42Z",
            "seen_at": "2026-11-26T23:50:17Z",
            "origin": "signal",
        },
        {
            "name": "7d",
            "used_share": 0.64,
            "resets_at": "2026-11-28T23:47:42Z",
            "seen_at": "2026-11-26T23:50:17Z",
            "origin": "signal",
        },
    ]
    assert account.is_unavailable is True
    assert account.next_retry_after == "2026-11-27T00:50:19Z"
    assert (account.auth_index, account.status) == ("6a4a91aca5cc7abe", "error")
    assert (account.plan, account.subscription_ends_at) == (
        "plus",
        "2026-12-24T00:00:00Z",
    )
    assert account.vendor_account_id == "acct-1"


def test_a_codex_window_of_another_length_is_named_by_its_minutes():
    windows = signal_windows(
        "codex",
        {
            "observed_at": "2026-11-26T08:00:00Z",
            "signals": {
                "X-Codex-Primary-Used-Percent": "10",
                "X-Codex-Primary-Window-Minutes": "1440",
            },
        },
    )

    assert [(window["name"], window["resets_at"]) for window in windows] == [
        ("1440", "")
    ]


def test_a_share_that_does_not_parse_drops_its_window_and_a_reset_leaves_its_share():
    windows = signal_windows(
        "claude",
        {
            "signals": {
                "Anthropic-Ratelimit-Unified-5h-Utilization": "most",
                "Anthropic-Ratelimit-Unified-7d-Utilization": "0.5",
                "Anthropic-Ratelimit-Unified-7d-Reset": "soon",
            }
        },
    )

    assert [(w["name"], w["used_share"], w["resets_at"]) for w in windows] == [
        ("7d", 0.5, "")
    ]
    assert signal_windows("kimi", CLAUDE_ENTRY["quota"]) == []


# The quota of a Claude account with no 5-hour limit, as the gateway kept it
# on a hub on 2026-12-21: no 5h header, and one scope of its own weekly limit.
CLAUDE_QUOTA_NO_5H = {
    "observed_at": "2026-12-21T10:00:00.5Z",
    "signals": {
        "Anthropic-Ratelimit-Unified-7d-Reset": "1797994800",
        "Anthropic-Ratelimit-Unified-7d-Status": "allowed",
        "Anthropic-Ratelimit-Unified-7d-Utilization": "0.07",
        "Anthropic-Ratelimit-Unified-Fallback-Percentage": "0.5",
        "Anthropic-Ratelimit-Unified-Overage-Status": "rejected",
        "Anthropic-Ratelimit-Unified-Representative-Claim": "seven_day",
        "Anthropic-Ratelimit-Unified-Reset": "1797994800",
        "Anthropic-Ratelimit-Unified-Status": "allowed",
        "Anthropic-Ratelimit-Unified-Usage-Scopes": (
            '{"others":{"264d05e766ec":{"utilization":0.09,'
            '"resets_at":1797994800,"at_limit":false}}}'
        ),
    },
}


def test_a_claude_plan_with_no_5h_header_shows_its_week_and_each_scope_by_its_id():
    windows = signal_windows("claude", CLAUDE_QUOTA_NO_5H)

    assert [(w["name"], w["used_share"], w["resets_at"]) for w in windows] == [
        ("7d", 0.07, "2026-12-23T03:00:00Z"),
        ("7d_scope_264d05e766ec", 0.09, "2026-12-23T03:00:00Z"),
    ]
    assert {w["seen_at"] for w in windows} == {"2026-12-21T10:00:00Z"}


def test_a_scope_is_named_by_the_model_whose_own_snapshot_claims_it():
    model_quotas = {
        "claude-fable-5": {
            "observed_at": "2026-12-21T09:00:00Z",
            "signals": {
                "Anthropic-Ratelimit-Unified-7d-Utilization": "0.06",
                "Anthropic-Ratelimit-Unified-7d-Reset": "1797994800",
                "Anthropic-Ratelimit-Unified-Usage-Scopes": (
                    '{"claimed":{"usage_scope":"264d05e766ec","utilization":0.08,'
                    '"resets_at":1797994800,"at_limit":false},"others":{}}'
                ),
            },
        }
    }

    windows = signal_windows("claude", CLAUDE_QUOTA_NO_5H, model_quotas)

    assert [(w["name"], w["used_share"], w["seen_at"]) for w in windows] == [
        ("7d", 0.07, "2026-12-21T10:00:00Z"),
        ("7d_fable", 0.09, "2026-12-21T10:00:00Z"),
    ]


def test_each_window_comes_from_the_newest_snapshot_naming_it_in_any_case():
    model_quotas = {
        "claude-opus-5-5": {
            "observed_at": "2026-12-21T08:00:00Z",
            "signals": {
                "anthropic-ratelimit-unified-5h-utilization": "0.4",
                "ANTHROPIC-RATELIMIT-UNIFIED-5H-RESET": "1797000000",
                "Anthropic-Ratelimit-Unified-7d-Utilization": "0.01",
                "Anthropic-Ratelimit-Unified-7d-Reset": "1797994800",
            },
        }
    }

    windows = signal_windows("claude", CLAUDE_QUOTA_NO_5H, model_quotas)

    assert [(w["name"], w["used_share"], w["seen_at"]) for w in windows] == [
        ("7d", 0.07, "2026-12-21T10:00:00Z"),
        ("7d_scope_264d05e766ec", 0.09, "2026-12-21T10:00:00Z"),
        ("5h", 0.4, "2026-12-21T08:00:00Z"),
    ]


def test_a_codex_reset_after_seconds_counts_from_the_snapshot():
    windows = signal_windows(
        "codex",
        {
            "observed_at": "2026-11-26T08:00:00Z",
            "signals": {
                "X-Codex-Primary-Used-Percent": "10",
                "X-Codex-Primary-Window-Minutes": "300",
                "X-Codex-Primary-Reset-After-Seconds": "3600",
            },
        },
    )

    assert [(w["name"], w["resets_at"]) for w in windows] == [
        ("5h", "2026-11-26T09:00:00Z")
    ]


def test_claudes_read_takes_its_percent_as_a_share():
    answer = {
        "five_hour": {"utilization": 12.0, "resets_at": "2026-11-26T15:00:00Z"},
        "seven_day": {"utilization": 25.0, "resets_at": None},
        "seven_day_opus": {"utilization": 8.0},
    }

    assert read_windows("claude", answer) == [
        {"name": "5h", "used_share": 0.12, "resets_at": "2026-11-26T15:00:00Z"},
        {"name": "7d", "used_share": 0.25, "resets_at": ""},
        {"name": "7d_opus", "used_share": 0.08, "resets_at": ""},
    ]


def test_claudes_idle_5h_is_not_started_and_a_null_5h_is_no_window():
    idle = {
        "five_hour": {"utilization": 0.0, "resets_at": None},
        "seven_day": {"utilization": 9.0, "resets_at": "2026-12-23T15:00:00Z"},
    }
    none = {
        "five_hour": None,
        "seven_day": {"utilization": None, "resets_at": None},
    }

    assert read_windows("claude", idle)[0] == {
        "name": "5h",
        "used_share": 0.0,
        "resets_at": "",
    }
    assert read_windows("claude", none) == [
        {"name": "7d", "used_share": 0.0, "resets_at": ""}
    ]


def test_claudes_limits_give_each_models_week_and_stand_in_for_a_missing_field():
    # The shape CodexBar recorded on 2026-07-03, with the flat fields gone.
    answer = {
        "five_hour": None,
        "seven_day_opus": None,
        "limits": [
            {"kind": "session", "percent": 0, "resets_at": None, "scope": None},
            {
                "kind": "weekly_all",
                "percent": 9,
                "resets_at": "2026-07-08T09:00:00.282694+00:00",
                "scope": None,
            },
            {
                "kind": "weekly_scoped",
                "percent": 5,
                "resets_at": "2026-07-08T09:00:00.283070+00:00",
                "scope": {"model": {"id": None, "display_name": "Fable"}},
            },
            {
                "kind": "weekly_scoped",
                "percent": 0,
                "resets_at": None,
                "scope": {"model": {"display_name": "Claude 3.5 Sonnet"}},
            },
        ],
    }

    assert read_windows("claude", answer) == [
        {"name": "7d", "used_share": 0.09, "resets_at": "2026-07-08T09:00:00Z"},
        {"name": "7d_fable", "used_share": 0.05, "resets_at": "2026-07-08T09:00:00Z"},
        {"name": "7d_sonnet", "used_share": 0.0, "resets_at": ""},
    ]


def test_codexs_read_names_each_window_by_its_seconds():
    answer = {
        "plan_type": "plus",
        "rate_limit": {
            "primary_window": {
                "used_percent": 42,
                "limit_window_seconds": 18000,
                "reset_at": 1795680000,
            },
            "secondary_window": {
                "used_percent": 100,
                "limit_window_seconds": 604800,
                "reset_at": 1796112000,
            },
        },
    }

    assert read_windows("codex", answer) == [
        {"name": "5h", "used_share": 0.42, "resets_at": "2026-11-26T08:00:00Z"},
        {"name": "7d", "used_share": 1.0, "resets_at": "2026-12-01T08:00:00Z"},
    ]


def test_kimis_read_takes_its_ratio_as_it_is():
    answer = {
        "usages": {
            "limit_5h": {"used_ratio": 0, "reset_time": "2026-10-06T13:23:46Z"},
            "limit_7d": {"used_ratio": 0.3, "reset_time": "2026-10-09T00:00:00Z"},
            "limit_month_total": {
                "used_ratio": 0.5531,
                "reset_time": "2026-10-22T14:26:29Z",
            },
        }
    }

    assert read_windows("kimi", answer) == [
        {"name": "5h", "used_share": 0.0, "resets_at": "2026-10-06T13:23:46Z"},
        {"name": "7d", "used_share": 0.3, "resets_at": "2026-10-09T00:00:00Z"},
        {"name": "month", "used_share": 0.5531, "resets_at": "2026-10-22T14:26:29Z"},
    ]


def test_antigravitys_read_is_one_window_per_model_of_what_is_used():
    answer = {
        "models": {
            "gemini-4-neon": {
                "quotaInfo": {
                    "remainingFraction": 0.8,
                    "resetTime": "2026-11-26T12:00:00Z",
                }
            },
            "claude-opus-5-5": {"quotaInfo": {"remainingFraction": 1}},
            "gemini-4-spent": {"quotaInfo": {"resetTime": "2026-11-26T13:00:00Z"}},
            "no-quota-model": {"displayName": "No quota"},
        }
    }

    assert read_windows("antigravity", answer) == [
        {"name": "claude-opus-5-5", "used_share": 0.0, "resets_at": ""},
        {
            "name": "gemini-4-neon",
            "used_share": 0.2,
            "resets_at": "2026-11-26T12:00:00Z",
        },
        {
            "name": "gemini-4-spent",
            "used_share": 1.0,
            "resets_at": "2026-11-26T13:00:00Z",
        },
    ]


def test_a_share_that_does_not_parse_drops_its_window_and_none_left_reads_as_none():
    answer = {
        "usages": {
            "limit_5h": {"used_ratio": "half", "reset_time": "2026-10-06T13:23:46Z"},
            "limit_7d": {"used_ratio": 0.3, "reset_time": "next week"},
            "limit_month_total": {
                "used_ratio": 0.5,
                "reset_time": "2026-10-22T14:26:29Z",
            },
        }
    }

    assert [window["name"] for window in read_windows("kimi", answer)] == [
        "7d",
        "month",
    ]
    assert read_windows("kimi", {"usages": {"limit_5h": {"used": 3}}}) == []
    assert read_windows("codex", {"error": "moved"}) == []
    assert read_windows("claude", "not an object") == []


def test_the_later_of_a_signal_and_a_read_wins_for_a_window_both_name():
    signals = signal_windows("claude", CLAUDE_ENTRY["quota"])
    later_read = {
        "read_at": "2026-11-26T08:30:00Z",
        "windows": [{"name": "5h", "used_share": 0.4, "resets_at": ""}],
    }
    earlier_read = {
        "read_at": "2026-11-26T08:00:00Z",
        "windows": [
            {"name": "5h", "used_share": 0.1, "resets_at": ""},
            {"name": "month", "used_share": 0.9, "resets_at": ""},
        ],
    }

    merged = merged_windows(signals, later_read)
    assert [(w["name"], w["used_share"], w["origin"]) for w in merged] == [
        ("5h", 0.4, "read"),
        ("7d", 0.61, "signal"),
    ]
    merged = merged_windows(signals, earlier_read)
    assert [(w["name"], w["used_share"], w["origin"]) for w in merged] == [
        ("5h", 0.23, "signal"),
        ("7d", 0.61, "signal"),
        ("month", 0.9, "read"),
    ]


def test_a_read_is_stored_by_token_file_and_removed_with_its_account(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(accounts_module.constants, "UTILS_STATE_ROOT", tmp_path)
    windows = [{"name": "5h", "used_share": 0.12, "resets_at": ""}]

    store_quota_read(
        "claude-person.json",
        windows,
        now=datetime(2026, 11, 26, 8, 30, tzinfo=timezone.utc),
    )
    store_quota_read("kimi-person.json", windows)

    assert read_quota_store()["claude-person.json"] == {
        "read_at": "2026-11-26T08:30:00Z",
        "windows": windows,
    }
    assert (tmp_path / "cliproxyapi/account_quota.json").stat().st_mode & 0o777 == 0o600
    forget_quota_read("claude-person.json")
    assert set(read_quota_store()) == {"kimi-person.json"}


@pytest.mark.parametrize(
    ("status", "body", "listed"),
    [
        (200, {"requests": ["one", "two"]}, {"one", "two"}),
        (200, {"requests": []}, set()),
        (200, {"requests": "one"}, None),
        (404, {}, None),
        (502, {}, None),
    ],
)
def test_the_continued_requests_are_none_without_the_plugin(
    monkeypatch, status, body, listed
):
    def request(method, url, **kwargs):
        del kwargs
        assert (method, url) == (
            "GET",
            "http://127.0.0.1:18317/v0/management/plugins/neutrino-incremental"
            "/continued-requests",
        )
        return httpx.Response(status, json=body)

    monkeypatch.setattr(accounts_module.httpx, "request", request)
    client = CliproxyApiAccountClient(port=18317, management_key="mk-test")
    assert client.continued_requests() == listed


def test_the_loaded_plugins_are_the_ones_the_configuration_turns_on(monkeypatch):
    """One the gateway could not load and one it put aside after a crash do
    not run, and one its configuration does not turn on is not listed."""
    rows = [
        {"id": "a", "enabled": True, "effective_enabled": True},
        {"id": "b", "enabled": True, "effective_enabled": False},
        {"id": "c", "enabled": True, "effective_enabled": True, "fused": True},
        {"id": "d", "enabled": False, "effective_enabled": False},
    ]
    answers = [(200, {"plugins": rows}), (200, {}), (404, {})]

    def request(method, url, **kwargs):
        del kwargs
        assert (method, url) == ("GET", "http://127.0.0.1:18317/v8/management/plugins")
        status, body = answers.pop(0)
        return httpx.Response(status, json=body)

    monkeypatch.setattr(accounts_module.httpx, "request", request)
    client = CliproxyApiAccountClient(port=18317, management_key="mk-test")

    assert client.loaded_plugins() == {"a": True, "b": False, "c": False}
    assert client.loaded_plugins() == {}
    assert client.loaded_plugins() is None


@pytest.mark.parametrize("channel", ["copilot", "devin", "claude"])
def test_a_channel_s_models_go_by_the_names_without_the_channel(monkeypatch, channel):
    """The gateway writes ``copilot/`` and ``devin/`` before their models' ids,
    and the lengths are looked up by the name behind it."""
    prefix = "" if channel == "claude" else f"{channel}/"
    models = [{"id": f"{prefix}m-1", "context_length": 9}, {"id": None}, "other"]

    def request(method, url, **kwargs):
        del kwargs
        assert (method, url) == (
            "GET",
            f"http://127.0.0.1:18317/v8/management/routing/model-definitions/{channel}",
        )
        return httpx.Response(200, json={"models": models})

    monkeypatch.setattr(accounts_module.httpx, "request", request)
    client = CliproxyApiAccountClient(port=18317, management_key="mk-test")

    assert client.model_definitions(channel) == [
        {"id": "m-1", "context_length": 9},
        {"id": ""},
    ]


def test_merged_windows_put_5h_7d_and_month_first():
    signals = signal_windows("claude", CLAUDE_QUOTA_NO_5H)
    read = {
        "read_at": "2026-12-21T09:00:00Z",
        "windows": [{"name": "5h", "used_share": 0.0, "resets_at": ""}],
    }

    assert [w["name"] for w in merged_windows(signals, read)] == [
        "5h",
        "7d",
        "7d_scope_264d05e766ec",
    ]


def test_an_account_gets_and_loses_a_test_s_prefix_and_its_names_stay(monkeypatch):
    """The names the prefix adds are not the account's."""
    calls = []

    def request(method, url, **kwargs):
        calls.append((method, url.partition("/v8/management")[2], kwargs["json"]))
        models = [{"id": "m"}, {"id": "neutrino_test/m"}]
        return httpx.Response(200, json={"models": models})

    monkeypatch.setattr(accounts_module.httpx, "request", request)
    client = CliproxyApiAccountClient(port=18317, management_key="mk-test")
    client.set_prefix("claude-a.json", "neutrino_test")
    client.set_prefix("claude-a.json", "")
    assert calls == [
        ("PATCH", "/credentials/fields", {"name": "claude-a.json", "prefix": prefix})
        for prefix in ("neutrino_test", "")
    ]
    assert client.account_models("claude-a.json") == ["m"]
