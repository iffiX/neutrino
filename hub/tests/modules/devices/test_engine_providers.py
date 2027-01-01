"""The gateway's providers generated from the machines' local engines.

What these pin: a report's engine read with its port and its models, and
none where the port is no port; one row per engine and machine, two engines
on one machine and one engine on two; the rows stored and said to have
changed only when they did; a machine that went offline or whose engine
stopped out of the gateway with its models kept for the lengths, a module
uninstalled or a machine removed out of both; a panel that starts serving
the stored rows until the machines that reported nothing are due; each
engine's key made once, sealed, sent to its own machine and no key made
while the vault is locked.
"""

import threading

import pytest

from neutrino_hub.exceptions import VaultLockedError
from neutrino_hub.modules.cliproxyapi import ops
from neutrino_hub.modules.devices import desired_state, engine_providers
from neutrino_hub.modules.devices.desired_state import DesiredStateStore
from neutrino_hub.modules.devices.engine_providers import (
    EngineProviderTable,
    ensure_engine_key,
    pool_machines,
    reported_engine,
)
from tests.conftest import unlock_vault

LOCAL = "127.0.0.1:"


def engine(port: int, *names: str, setting=65536, trained=32768) -> dict:
    return {
        "port": port,
        "models": [
            {
                "name": name,
                "setting_context_length": setting,
                "trained_context_length": trained,
            }
            for name in names
        ],
    }


@pytest.fixture
def changes() -> list:
    return []


@pytest.fixture
def store(monkeypatch, tmp_path) -> DesiredStateStore:
    config = tmp_path / "config"
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", config)
    monkeypatch.setattr(desired_state, "UTILS_CONFIG_DIR", config)
    unlock_vault(monkeypatch, tmp_path)
    return DesiredStateStore()


@pytest.fixture
def table(monkeypatch, tmp_path, changes):
    monkeypatch.setattr("neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path)
    return EngineProviderTable(on_change=lambda: changes.append(serving()))


def serving() -> list:
    """What the gateway's next render writes, in short."""
    return [
        (held["module"], held["device_id"], held["address"], held["models"])
        for held in ops.serving_engines()
    ]


# --- the report ---


def test_an_engine_is_read_with_its_port_and_its_models():
    details = {
        "version": "1",
        "engine": {
            "port": 11435,
            "models": [
                {"name": "a:1", "setting_context_length": 8192},
                {"name": "", "setting_context_length": 1},
                {"name": "b", "trained_context_length": -3},
                "c",
            ],
        },
    }

    assert reported_engine(details) == {
        "port": 11435,
        "models": [
            {
                "name": "a:1",
                "setting_context_length": 8192,
                "trained_context_length": 0,
            },
            {"name": "b", "setting_context_length": 0, "trained_context_length": 0},
        ],
    }


@pytest.mark.parametrize(
    "details",
    [
        None,
        {},
        {"engine": None},
        {"engine": {"models": []}},
        {"engine": {"port": True}},
        {"engine": {"port": 70000}},
        {"port": 11434},
    ],
)
def test_a_row_with_no_port_serves_nothing(details):
    assert reported_engine(details) is None


# --- the table ---


def test_two_engines_on_one_machine_and_one_engine_on_two_are_a_row_each(
    table, changes
):
    table.follow("ollama", "one", engine(11434, "a:1"), LOCAL + "40001")
    table.follow("lab_engine", "one", engine(18080, "a:1", "b"), LOCAL + "40002")
    table.follow("ollama", "two", engine(11435, "a:1"), LOCAL + "40003")

    assert table.settle() is True

    assert changes == [
        [
            ("lab_engine", "one", LOCAL + "40002", ["a:1", "b"]),
            ("ollama", "one", LOCAL + "40001", ["a:1"]),
            ("ollama", "two", LOCAL + "40003", ["a:1"]),
        ]
    ]
    assert (table.port("ollama", "one"), table.port("ollama", "two")) == (11434, 11435)


def test_the_same_report_again_changes_nothing(table, changes):
    for _ in range(2):
        table.follow("ollama", "one", engine(11434, "a:1"), LOCAL + "40001")
        table.settle()
    assert len(changes) == 1

    table.follow("ollama", "one", engine(11434, "a:1", "b:1"), LOCAL + "40001")
    assert table.settle() is True
    table.follow(
        "ollama", "one", engine(11434, "a:1", "b:1", setting=8192), LOCAL + "40001"
    )
    assert table.settle() is True


def test_an_engine_that_stops_or_a_machine_that_leaves_keeps_its_models(table):
    table.follow("ollama", "one", engine(11434, "a:1"), LOCAL + "40001")
    table.follow("ollama", "two", engine(11434, "a:1", setting=4096), LOCAL + "40002")
    table.follow("ollama", "three", engine(11434, "a:1"), LOCAL + "40003")
    table.settle()

    table.follow("ollama", "one", None)
    table.drop("two")
    table.settle()

    assert [row[1] for row in serving()] == ["three"]
    assert table.port("ollama", "one") == 0
    wants = {"one": "stopped", "two": "running", "three": "absent"}
    pool = pool_machines(
        ops.read_engines(),
        names={"one": "One", "two": "", "three": "Three"},
        want_of=lambda device_id, module: wants[device_id],
    )
    assert [(held.name, held.model_window("a:1")) for held in pool] == [
        ("One", 32768),
        ("two", 4096),
    ]


def test_an_uninstall_and_a_removed_machine_take_the_models_too(table):
    table.follow("ollama", "one", engine(11434, "a:1"), LOCAL + "40001")
    table.follow("lab_engine", "one", engine(18080, "b"), LOCAL + "40002")
    table.follow("ollama", "two", engine(11434, "a:1"), LOCAL + "40003")
    table.settle()

    table.forget("one", "ollama")
    table.settle()
    assert [row[:2] for row in serving()] == [("lab_engine", "one"), ("ollama", "two")]

    table.forget("one")
    table.settle()
    assert [held["device_id"] for held in ops.read_engines()] == ["two"]


def test_a_new_panel_serves_the_stored_rows_until_the_silent_machines_are_due(table):
    table.follow("ollama", "one", engine(11434, "a:1"), LOCAL + "40001")
    table.follow("ollama", "two", engine(11434, "a:1"), LOCAL + "40002")
    table.settle()

    again = EngineProviderTable(on_change=lambda: None)
    again.follow("ollama", "one", engine(11434, "a:1"), LOCAL + "40001")
    assert again.settle() is False
    assert [row[1] for row in serving()] == ["one", "two"]

    assert again.settle(is_due=True) is True
    assert [row[1] for row in serving()] == ["one"]
    assert [held["device_id"] for held in ops.read_engines()] == ["one", "two"]


def test_the_thread_settles_a_report_and_the_machines_that_stay_silent(
    monkeypatch, tmp_path
):
    monkeypatch.setattr("neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path)
    settled = threading.Semaphore(0)
    table = EngineProviderTable(on_change=settled.release, offline_after_s=0.2)
    table.start()
    try:
        table.follow("ollama", "one", engine(11434, "a:1"), LOCAL + "40001")
        assert settled.acquire(timeout=5)
        assert [row[1] for row in serving()] == ["one"]
        # A new control connection, after which the machine says nothing.
        table.forget_all()
        assert settled.acquire(timeout=5)
        assert serving() == []
    finally:
        table.stop()


# --- the key ---


def test_each_engine_of_each_machine_has_one_key_sent_to_it_alone(
    store,
):
    store.write("one", "ollama", {"keep_alive": "4h"})

    assert ensure_engine_key(store, "one", "ollama") is True
    assert ensure_engine_key(store, "one", "ollama") is False
    assert ensure_engine_key(store, "two", "ollama") is True

    sent = [
        store.agent_config(key, "ollama", store.read(key, "ollama"), {})
        for key in ("one", "two")
    ]
    assert all(len(config["engine_key"]) >= 32 for config in sent)
    assert sent[0]["engine_key"] != sent[1]["engine_key"]
    assert sent[0]["keep_alive"] == "4h"
    assert not any("engine_key_sealed" in config for config in sent)
    assert sent[0]["engine_key"] not in str(store.read("one", "ollama"))


def test_a_locked_vault_makes_no_key_and_the_next_try_does(monkeypatch, store):

    def locked(*args):
        raise VaultLockedError()

    with monkeypatch.context() as patch:
        patch.setattr(engine_providers, "seal_bytes", locked)
        assert ensure_engine_key(store, "one", "ollama") is False
    assert store.read("one", "ollama") == {}

    assert ensure_engine_key(store, "one", "ollama") is True
