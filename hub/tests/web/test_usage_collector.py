"""The usage collector: what one poll pops, maps, and folds into the store."""

import json
from datetime import datetime, timezone

import pytest

from neutrino_hub.exceptions import AiAccountRefusedError
from neutrino_hub.modules.cliproxyapi.accounts import CliproxyApiAccount
from neutrino_hub.modules.cliproxyapi.config import (
    CliproxyApiClientKey,
    CliproxyApiConfig,
)
from neutrino_hub.modules.cliproxyapi.constants import CLIPROXYAPI_CLIENT_KEY_AAD
from neutrino_hub.modules.cliproxyapi.thread_turns import read_thread_turns
from neutrino_hub.modules.cliproxyapi.usage_store import CliproxyApiUsageStore
from neutrino_hub.modules.credentials.vault import seal_bytes
from neutrino_hub.web import usage_collector as collector_module
from neutrino_hub.web.usage_collector import PanelUsageCollector
from tests.conftest import unlock_vault

# One success and one failure, as CLIProxyAPI 8.1.5's usage-queue answers
# them, trimmed to the fields the pipeline reads.
QUEUE_ANSWER = [
    {
        "timestamp": "2026-09-04T06:16:24.186798+08:00",
        "api_key": "client-key-one",
        "source": "sk-upstream",
        "provider": "openai-compatible-relay",
        "failed": False,
        "token_breakdown": {
            "input": {
                "total_tokens": 120,
                "cache_read_tokens": 40,
                "cache_write_tokens": 0,
            },
            "output": {"total_tokens": 30},
        },
    },
    {
        "timestamp": "2026-09-04T06:17:07.520137+08:00",
        "api_key": "client-key-one",
        "source": "sk-upstream",
        "provider": "openai-compatible-relay",
        "failed": True,
        "token_breakdown": {
            "input": {
                "total_tokens": 0,
                "cache_read_tokens": 0,
                "cache_write_tokens": 0,
            },
            "output": {"total_tokens": 0},
        },
    },
]


# One request served by a subscription account instead of a key, as 8.1.5
# queues it: ``source`` is the account's email, and only ``auth_index`` names
# the credential the gateway lists.
ACCOUNT_ANSWER = [
    {
        "timestamp": "2026-09-04T06:18:11.004512+08:00",
        "api_key": "client-key-one",
        "source": "person@example.com",
        "auth_index": "a14afd0dfcb7d3e3",  # scan: allow
        "provider": "claude",
        "auth_type": "oauth",
        "failed": False,
        "token_breakdown": {
            "input": {
                "total_tokens": 80,
                "cache_read_tokens": 0,
                "cache_write_tokens": 0,
            },
            "output": {"total_tokens": 20},
        },
    }
]

ACCOUNT = CliproxyApiAccount(
    name="claude-person.json",
    auth_index="a14afd0dfcb7d3e3",  # scan: allow
    provider="claude",
    label="person@example.com",
    email="person@example.com",
    account_type="oauth",
    status="active",
    status_message="",
    is_disabled=False,
    is_unavailable=False,
    failed_count=0,
    success_count=12,
    created_at="2026-09-04T17:59:47+08:00",
    updated_at="2026-09-04T17:59:47+08:00",
)


class FakeResponse:
    def __init__(self, payload, *, status_code=200):
        self._payload = payload
        self.is_success = status_code == 200

    def json(self):
        return self._payload


class FakeRegistry:
    def __init__(self):
        pass

    def list_records(self):
        record = type(
            "Record",
            (),
            {
                "id": "p1",
                "is_enabled": True,
                "secret_id": "s1",
                "kind": "custom",
                "base_url": "https://api.deepseek.com",
            },
        )
        return [record()]

    def open_api_key(self, record):
        return "sk-upstream"


class FakeAccountClient:
    """The gateway's auth-file list, as one signed-in account."""

    def __init__(self, *, port, management_key):
        pass

    # The ids the gateway plugin lists; None while it is off.
    continued: "frozenset | None" = None

    def list_accounts(self):
        return [ACCOUNT]

    def continued_requests(self):
        return self.continued


class UnreachableAccountClient:
    """A gateway that does not answer the auth-file list."""

    def __init__(self, *, port, management_key):
        raise AiAccountRefusedError("gateway_unreachable")


@pytest.fixture
def collector(monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)
    config = CliproxyApiConfig(
        listen_port=18317,
        client_keys=[
            CliproxyApiClientKey(
                id="k1",
                name="laptop",
                key_sealed=seal_bytes(b"client-key-one", CLIPROXYAPI_CLIENT_KEY_AAD),
            )
        ],
    )
    monkeypatch.setattr(collector_module, "load_config", lambda: config)
    monkeypatch.setattr(collector_module, "read_management_key", lambda: "mk-test")
    monkeypatch.setattr(collector_module, "AiProviderRegistry", FakeRegistry)
    monkeypatch.setattr(collector_module, "CliproxyApiAccountClient", FakeAccountClient)
    return PanelUsageCollector(
        store=CliproxyApiUsageStore(path=tmp_path / "usage.json")
    )


def test_a_poll_pops_maps_and_folds(collector, monkeypatch, tmp_path):
    seen = {}

    def fake_get(url, *, params, headers, timeout):
        seen["url"] = url
        seen["params"] = params
        seen["headers"] = headers
        return FakeResponse(QUEUE_ANSWER)

    monkeypatch.setattr(collector_module.httpx, "get", fake_get)
    assert collector.poll_once() == 2
    assert (
        seen["url"] == "http://127.0.0.1:18317/v8/management/observability/usage/queue"
    )
    assert seen["headers"] == {"authorization": "Bearer mk-test"}
    assert seen["params"] == {"count": 1000}

    data = json.loads((tmp_path / "usage.json").read_text())
    cell = data["cells"]["k1|p1|"]
    day = cell["days"]["2026-09-03"]
    assert day["requests"] == 2
    assert day["failed"] == 1
    assert day["input_tokens"] == 120
    assert data["keys"]["k1"]["name"] == "laptop"


def test_an_account_served_record_lands_on_its_token_file(
    collector, monkeypatch, tmp_path
):
    """The credential handle names the account; its email never identifies it."""
    monkeypatch.setattr(
        collector_module.httpx, "get", lambda *a, **k: FakeResponse(ACCOUNT_ANSWER)
    )
    assert collector.poll_once() == 1

    data = json.loads((tmp_path / "usage.json").read_text())
    assert list(data["cells"]) == ["k1|claude-person.json|"]
    day = data["cells"]["k1|claude-person.json|"]["days"]["2026-09-03"]
    assert day["requests"] == 1
    assert day["input_tokens"] == 80
    assert "claude-person.json" in data["providers"]


def test_a_poll_counts_the_turns_while_the_plugin_is_on(collector, monkeypatch):
    """A refused attempt and the one sent after it are one turn."""
    turn = {
        **ACCOUNT_ANSWER[0],
        "endpoint": "POST /v1/messages",
        "user_agent": "claude-cli/2.1.358 (external, cli)",
        "model": "claude-opus-5-6",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    answer = [
        {**turn, "request_id": "one"},
        {**turn, "request_id": "two", "failed": True},
        {**turn, "request_id": "two"},
        {**turn, "request_id": "three"},
    ]
    monkeypatch.setattr(
        collector_module.httpx, "get", lambda *a, **k: FakeResponse(answer)
    )
    assert collector.poll_once() == 4
    assert read_thread_turns() == {}

    monkeypatch.setattr(FakeAccountClient, "continued", frozenset({"three"}))
    assert collector.poll_once() == 4
    assert read_thread_turns() == {"claude-person.json": {"total": 3, "continued": 1}}


def test_an_unlistable_account_leaves_the_record_unattributed(
    collector, monkeypatch, tmp_path
):
    """A gateway that will not list its auth files is as quiet as a locked vault."""
    monkeypatch.setattr(
        collector_module.httpx, "get", lambda *a, **k: FakeResponse(ACCOUNT_ANSWER)
    )
    monkeypatch.setattr(
        collector_module, "CliproxyApiAccountClient", UnreachableAccountClient
    )
    assert collector.poll_once() == 1

    data = json.loads((tmp_path / "usage.json").read_text())
    assert list(data["cells"]) == ["k1||"]
    assert data["providers"] == {}


def test_a_missing_key_or_a_dead_gateway_is_a_quiet_zero(collector, monkeypatch):
    def refuse(*args, **kwargs):
        raise collector_module.httpx.ConnectError("down")

    monkeypatch.setattr(collector_module.httpx, "get", refuse)
    assert collector.poll_once() == 0

    monkeypatch.setattr(collector_module, "read_management_key", lambda: "")
    assert collector.poll_once() == 0


def test_a_locked_vault_folds_nothing(collector, monkeypatch, tmp_path):
    """No data key means no key map, and a record folded onto no key is worse."""
    monkeypatch.setattr(
        collector_module.httpx, "get", lambda *a, **k: FakeResponse(QUEUE_ANSWER)
    )
    monkeypatch.setattr(
        "neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path / "locked"
    )
    assert collector.poll_once() == 0
    assert not (tmp_path / "usage.json").exists()


def test_a_refusal_and_junk_bodies_fold_nothing(collector, monkeypatch):
    monkeypatch.setattr(
        collector_module.httpx,
        "get",
        lambda *a, **k: FakeResponse({"detail": "no"}, status_code=401),
    )
    assert collector.poll_once() == 0
    monkeypatch.setattr(
        collector_module.httpx, "get", lambda *a, **k: FakeResponse("not a list")
    )
    assert collector.poll_once() == 0


class StubServedModels:
    """The served-model cache, answering from what the test set."""

    def __init__(self, names=()):
        self.names = list(names)
        self.is_answered = True

    def served(self, *, port, client_key) -> tuple:
        del port, client_key
        return self.is_answered and bool(self.names), list(self.names)


class ChangeCounter:
    """Counts the times the collector said the AI page's numbers moved."""

    def __init__(self):
        self.count = 0

    def __call__(self) -> None:
        self.count += 1


def test_a_served_list_that_moved_is_worth_telling(collector, monkeypatch, tmp_path):
    del collector
    monkeypatch.setattr(
        collector_module.httpx,
        "get",
        lambda *a, **k: FakeResponse({"detail": "no"}, status_code=401),
    )
    served = StubServedModels(["gpt-5"])
    changes = ChangeCounter()
    served_changes = ChangeCounter()
    watcher = PanelUsageCollector(
        store=CliproxyApiUsageStore(path=tmp_path / "usage.json"),
        served_models=served,
        on_change=changes,
        on_served_change=served_changes,
    )

    assert watcher.sample_once() is False
    assert watcher.sample_once() is False
    assert changes.count == 0

    served.names = ["gpt-5", "claude-opus"]

    assert watcher.sample_once() is True
    assert (changes.count, served_changes.count) == (1, 1)
    assert watcher.sample_once() is False
    assert (changes.count, served_changes.count) == (1, 1)


def test_a_gateway_that_stops_or_starts_answering_is_worth_telling(
    collector, monkeypatch, tmp_path
):
    del collector
    monkeypatch.setattr(
        collector_module.httpx,
        "get",
        lambda *a, **k: FakeResponse({"detail": "no"}, status_code=401),
    )
    served = StubServedModels(["gpt-5"])
    changes = ChangeCounter()
    watcher = PanelUsageCollector(
        store=CliproxyApiUsageStore(path=tmp_path / "usage.json"),
        served_models=served,
        on_change=changes,
    )
    assert watcher.sample_once() is False

    served.is_answered = False

    assert watcher.sample_once() is True
    assert watcher.sample_once() is False

    served.is_answered = True

    assert watcher.sample_once() is True
    assert changes.count == 2


def test_records_folded_in_are_worth_telling(collector, monkeypatch, tmp_path):
    del collector
    monkeypatch.setattr(
        collector_module.httpx, "get", lambda *a, **k: FakeResponse(QUEUE_ANSWER)
    )
    changes = ChangeCounter()
    watcher = PanelUsageCollector(
        store=CliproxyApiUsageStore(path=tmp_path / "usage.json"),
        on_change=changes,
    )

    assert watcher.sample_once() is True
    assert changes.count == 1


def test_a_collector_asked_to_tell_nobody_still_folds(collector, monkeypatch, tmp_path):
    del collector
    monkeypatch.setattr(
        collector_module.httpx, "get", lambda *a, **k: FakeResponse(QUEUE_ANSWER)
    )
    watcher = PanelUsageCollector(
        store=CliproxyApiUsageStore(path=tmp_path / "usage.json")
    )

    assert watcher.sample_once() is True
    assert (tmp_path / "usage.json").exists()


class KeyRecordingServedModels(StubServedModels):
    """The served-model cache, recording the key each probe carried."""

    def __init__(self, names=()):
        super().__init__(names)
        self.keys = []

    def served(self, *, port, client_key) -> tuple:
        self.keys.append(client_key)
        return super().served(port=port, client_key=client_key)


def test_a_hub_with_no_access_key_probes_with_its_own_key(monkeypatch, tmp_path):
    """A fresh hub holds no Access key, and the AI page kept "no models" after an
    apply until a reload: the collector probed with Access keys alone."""
    unlock_vault(monkeypatch, tmp_path)
    hub_key = CliproxyApiClientKey(
        id="hub",
        name="hub",
        key_sealed=seal_bytes(b"hub-key", CLIPROXYAPI_CLIENT_KEY_AAD),
    )
    config = CliproxyApiConfig(listen_port=18317, hub_key=hub_key)
    monkeypatch.setattr(collector_module, "load_config", lambda: config)
    monkeypatch.setattr(collector_module, "read_management_key", lambda: None)
    served = KeyRecordingServedModels()
    changes = ChangeCounter()
    watcher = PanelUsageCollector(
        store=CliproxyApiUsageStore(path=tmp_path / "usage.json"),
        served_models=served,
        on_change=changes,
    )
    assert watcher.sample_once() is False

    served.names = ["deepseek-flash", "deepseek-v4-pro"]

    assert watcher.sample_once() is True
    assert changes.count == 1
    assert served.keys == ["hub-key", "hub-key"]


# A priced request through the DeepSeek provider, one through the
# account, and one a machine's Ollama served, in 8.1.5's v2 shape.
def priced(model: str, **fields) -> dict:
    return {
        "timestamp": "2026-09-04T06:20:00+08:00",
        "api_key": "client-key-one",
        "source": "sk-upstream",
        "provider": "openai-compatible-deepseek",
        "model": model,
        "alias": "",
        "failed": False,
        "token_breakdown": {
            "schema_version": 2,
            "quality": "complete",
            "input": {
                "total_tokens": 1000,
                "uncached_tokens": 1000,
                "cache_read_tokens": 0,
                "cache_write_tokens": 0,
            },
            "output": {"total_tokens": 0},
        },
        **fields,
    }


def test_a_poll_prices_each_record_at_the_prices_in_force_at_that_poll(
    collector, monkeypatch, tmp_path
):
    from neutrino_hub.modules.ai import model_prices
    from neutrino_hub.modules.cliproxyapi.ops import write_engines

    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(
        collector_module,
        "prices_in_force",
        lambda: {
            "fetched_at": "2026-09-01T00:00:00Z",
            "providers": {
                "deepseek": {"deepseek-v4-pro": {"input": 0.28, "output": 1.1}},
                "anthropic": {"claude-opus-5-5": {"input": 5, "output": 25}},
            },
        },
    )
    write_engines(
        [
            {
                "module": "ollama",
                "device_id": "dev-1",
                "address": "127.0.0.1:1",
                "models": [
                    {
                        "name": "qwen2.5:7b",
                        "setting_context_length": 65536,
                        "trained_context_length": 32768,
                    }
                ],
            }
        ]
    )
    answer = [
        priced("deepseek-v4-pro"),
        priced(
            "claude-opus-5-5",
            source="person@example.com",
            auth_index=ACCOUNT.auth_index,
            provider="claude",
        ),
        priced("qwen2.5:7b", source="", provider="openai-compatible-ollama-dev-1"),
    ]
    monkeypatch.setattr(
        collector_module.httpx, "get", lambda *a, **k: FakeResponse(answer)
    )
    assert collector.poll_once() == 3

    # A person's price counts from the next record folded.
    model_prices.write_set_prices(
        {"deepseek-v4-pro": {"input": 2, "output": 8, "currency": "CNY"}}
    )
    monkeypatch.setattr(
        collector_module.httpx,
        "get",
        lambda *a, **k: FakeResponse([priced("deepseek-v4-pro")]),
    )
    assert collector.poll_once() == 1

    store = CliproxyApiUsageStore(path=tmp_path / "usage.json")
    rows = {
        row["model"]: row
        for row in store.model_rows(
            "year", now=datetime(2026, 9, 4, tzinfo=timezone.utc)
        )
    }
    assert rows["deepseek-v4-pro"]["cost"] == {"USD": 280, "CNY": 2000}
    assert rows["claude-opus-5-5"]["api_value"] == {"USD": 5000}
    assert rows["claude-opus-5-5"]["cost"] == {}
    assert (
        rows["qwen2.5:7b"]["cost"],
        rows["qwen2.5:7b"]["api_value"],
        rows["qwen2.5:7b"]["unpriced_requests"],
    ) == ({}, {}, 0)


def test_a_test_s_request_counts_on_the_hub_s_key_under_the_served_name(
    collector, monkeypatch, tmp_path
):
    collector_module.load_config().hub_key = CliproxyApiClientKey(
        id="k0",
        name="hub",
        key_sealed=seal_bytes(b"hub-key", CLIPROXYAPI_CLIENT_KEY_AAD),
    )
    record = {
        **ACCOUNT_ANSWER[0],
        "api_key": "hub-key",
        "model": "claude-opus-5-6",
        "alias": "neutrino_test/claude-opus-5-6",
    }
    monkeypatch.setattr(
        collector_module.httpx, "get", lambda *a, **k: FakeResponse([record])
    )
    assert collector.poll_once() == 1

    data = json.loads((tmp_path / "usage.json").read_text())
    assert list(data["cells"]) == ["k0|claude-person.json|claude-opus-5-6"]
    assert data["keys"]["k0"]["name"] == "hub"
