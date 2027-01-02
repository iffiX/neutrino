"""The Test panel's routes: which source a test takes, its settings, and the stored results."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.modules.ai_test.results import add_result
from neutrino_hub.modules.ai_test.runner import AiTestRunner
from neutrino_hub.modules.cliproxyapi.ops import write_engines
from neutrino_hub.modules.devices.registry import DeviceRegistry
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.routers.hub import ai_test as ai_test_router

PATH = "/api/hub/ai/test"
ACCOUNT = {
    "origin": "account",
    "id": "claude-3fa91c07-a@example.com.json",
    "name": "claude",
    "account_label": "a@example.com",
    "price": None,
}
PROVIDER = {
    "origin": "provider",
    "id": "p1",
    "name": "Relay",
    "account_label": "",
    "price": None,
}
RESULT = {
    "id": "r1",
    "ended_at": "2027-01-01T10:00:00+00:00",
    "model": "m",
    "source": {
        "origin": "provider",
        "id": "p1",
        "name": "Relay",
        "account_label": "",
        "module": "",
    },
    "first_token_s": 1.5,
    "read_per_s": None,
    "write_per_s": 60.0,
    "tool_calls": {"right": 9, "total": 10},
    "parallel": [],
    "settings": [],
}


class TestRuntime:
    """A runtime whose runner's thread never starts, so a test stays at its first step."""

    __test__ = False

    def __init__(self, monkeypatch, device_id):
        self.ai_tests = AiTestRunner()
        self.device_metrics = {
            device_id: {"gpus": [{"vendor": "nvidia", "name": "RTX 4070"}]}
        }
        machine = {
            "module": "ollama",
            "device_id": device_id,
            "name": "shelf",
            "setting_context_length": 65536,
            "trained_context_length": 32768,
        }
        asleep = {**machine, "device_id": "d-asleep", "name": "asleep"}
        self.view = {
            "cloud": [{"model": "claude-opus-5-6", "sources": [ACCOUNT, PROVIDER]}],
            "engine": [
                {"model": "m", "machines": [machine, asleep], "sources": [PROVIDER]}
            ],
        }

        class Context:
            key = device_id
            config = {"keep_alive": "1h"}
            details = {"version": "0.40.16"}

        monkeypatch.setattr(ai_test_router, "device_context", lambda *args: Context())

    def model_view(self):
        return self.view


@pytest.fixture
def page(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr("neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path)
    device_id = DeviceRegistry().create("shelf").id
    model = {"name": "m", "setting_context_length": 0, "trained_context_length": 0}
    write_engines(
        [
            {
                "module": "ollama",
                "device_id": device_id,
                "address": "127.0.0.1:1",
                "models": [model],
            },
            {
                "module": "ollama",
                "device_id": "d-asleep",
                "address": "",
                "models": [model],
            },
        ]
    )
    app = FastAPI()
    app.include_router(ai_test_router.router)
    app.dependency_overrides[require_session] = lambda: None
    runtime = TestRuntime(monkeypatch, device_id)
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        client.runtime = runtime
        client.engine_id = f"ollama:{device_id}"
        yield client


def _start(page, model, source_id, *kinds):
    body = {"model": model, "source_id": source_id, "kinds": list(kinds or ["speed"])}
    return page.post(f"{PATH}/start", json=body)


def test_a_hub_that_ran_no_test_answers_the_estimates_alone(page):
    body = page.get(PATH).json()
    assert body["run"] is None and body["failure"] is None and body["results"] == []
    assert set(body["token_estimates"]) == {"speed", "tool_calls", "parallel"}


def test_a_test_starts_on_the_account_asked_for(page):
    answer = _start(page, "claude-opus-5-6", ACCOUNT["id"], "tool_calls", "speed")
    assert answer.status_code == 200
    assert answer.json()["run"] == {
        "model": "claude-opus-5-6",
        "source": {
            "origin": "account",
            "id": ACCOUNT["id"],
            "name": "claude",
            "account_label": "a@example.com",
            "module": "",
        },
        "kinds": ["speed", "tool_calls"],
        "step": "request",
        "done": 0,
        "total": 1,
        "share": 0.0,
        "used_tokens": 0,
    }


def test_an_engine_s_test_keeps_the_settings_the_engine_has(page):
    answer = _start(page, "m", page.engine_id, "speed", "parallel")
    assert answer.json()["run"]["source"] == {
        "origin": "engine",
        "id": page.engine_id,
        "name": "shelf",
        "account_label": "",
        "module": "ollama",
    }
    test = page.runtime.ai_tests._test
    assert test.context_length == 32768
    assert {row["name"]: row["value"] for row in test.settings} == {
        "version": "0.40.16",
        "keep_alive": "1h",
        "context_length": 65536,
        "answers": 1,
        "gpus": "RTX 4070",
    }


@pytest.mark.parametrize(
    ("model", "source_id"),
    [
        ("unknown", "p1"),
        ("claude-opus-5-6", "other.json"),
        ("m", ACCOUNT["id"]),
        ("m", "ollama:d-asleep"),
    ],
)
def test_a_source_that_does_not_serve_the_model_now_is_refused(page, model, source_id):
    answer = _start(page, model, source_id)
    assert answer.status_code == 400
    assert answer.json()["detail"] == {
        "code": "ai_test_source_unknown",
        "params": {"model": model, "source": source_id},
    }
    assert page.get(PATH).json()["run"] is None


def test_an_account_and_a_provider_have_no_parallel_test(page):
    for source_id in (ACCOUNT["id"], "p1"):
        answer = _start(page, "claude-opus-5-6", source_id, "parallel")
        assert answer.status_code == 400
        assert answer.json()["detail"]["code"] == "ai_test_kind_unsupported"


def test_a_second_test_waits_for_the_end_of_the_first(page):
    assert _start(page, "m", "p1").status_code == 200
    answer = _start(page, "m", "p1")
    assert answer.status_code == 409
    assert answer.json()["detail"] == {"code": "ai_test_running", "params": {}}
    stopped = page.post(f"{PATH}/stop").json()
    assert stopped["run"] is None and stopped["failure"] is None
    assert _start(page, "m", "p1").status_code == 200


@pytest.mark.parametrize("kinds", [[], ["memory"]])
def test_a_test_measures_at_least_one_known_thing(page, kinds):
    body = {"model": "m", "source_id": "p1", "kinds": kinds}
    assert page.post(f"{PATH}/start", json=body).status_code == 422


def test_results_are_read_and_removed(page):
    add_result(RESULT)
    add_result({**RESULT, "id": "r2"})
    assert page.get(PATH).json()["results"] == [{**RESULT, "id": "r2"}, RESULT]
    left = page.post(f"{PATH}/result/remove", json={"result_ids": ["r2", "gone"]})
    assert left.json()["results"] == [RESULT]
