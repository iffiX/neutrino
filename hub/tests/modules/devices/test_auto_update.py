"""A module's automatic update, held against module_install.md, "Module versions".

What these pin: the switch is on by default for a module of the catalog
category ``ai_agent`` and off for every other, a stored switch beats the
default, and ``modules.json`` without the key reads the default while every
write keeps a key once stored; with the switch on, a newer listed version is
written as the machine's choice, at a first install too, and nothing older
than the version the machine runs, its choice or its newest run is ever
written; a module with no version list, a person's software, a running task,
a takeover, a ``want`` of ``absent`` and a module neither named nor present
are left as they are; and the hub's after-read check pushes the state of
each online machine it changed and touches no offline one.
"""

import pytest

from neutrino_hub.modules.devices import auto_update, catalog
from neutrino_hub.modules.devices import desired_state as desired_state_module
from neutrino_hub.modules.devices.auto_update import (
    auto_update_machine,
    is_auto_update,
    newer_version,
)
from neutrino_hub.modules.devices.desired_state import DesiredStateStore
from neutrino_hub.web.panel_runtime import PanelRuntime

DEVICE = "device-one"
OFFLINE = "device-two"
PLATFORM = {"os": "linux", "family": "debian", "arch": "amd64"}
FEED = {"kind": "npm", "package": "agentx", "sources": ["https://registry"]}


def hub_entry(*, releases) -> dict:
    return {
        "runner": "agentx",
        "install": {
            "method": "hub",
            "params": {
                "version": "1.0.0",
                "releases": releases,
                "artifacts": [],
                "verify": "agentx --version",
                "uninstall": {"post_uninstall": [], "is_data_kept": True},
            },
        },
    }


MANIFESTS = {
    "agentx": {"name": "agentx", "platforms": {"linux": hub_entry(releases=[FEED])}},
    "gitx": {"name": "gitx", "platforms": {"linux": hub_entry(releases=[FEED])}},
    "lockedx": {"name": "lockedx", "platforms": {"linux": hub_entry(releases=[])}},
    "sysx": {
        "name": "sysx",
        "platforms": {
            "linux": {
                "runner": "sysx",
                "install": {"method": "system", "params": {"version": "system"}},
            }
        },
    },
}
CATEGORIES = {
    "agentx": "ai_agent",
    "gitx": "code_hosting",
    "lockedx": "ai_agent",
    "sysx": "ai_agent",
}


class ListedReleases:
    """The feeds as read: 1.2.0 newest, then the tested 1.0.0."""

    def __init__(self, listed=("1.2.0", "1.0.0")):
        self.listed = list(listed)

    def versions(self, module, platform):
        return [
            {"version": version, "is_tested": version == "1.0.0"}
            for version in self.listed
        ]


@pytest.fixture
def store(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(desired_state_module, "UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(auto_update, "load_module_manifests", lambda: MANIFESTS)
    monkeypatch.setattr(
        auto_update, "module_category", lambda module: CATEGORIES.get(module, "")
    )
    return DesiredStateStore()


def running(version: str = "1.0.0", **row) -> dict:
    return {"state": "running", "version": version, **row}


def checked(store, rows, *, releases=None, names=None) -> list:
    return auto_update_machine(
        store=store,
        releases=releases or ListedReleases(),
        key=DEVICE,
        platform=PLATFORM,
        rows=rows,
        names=names,
    )


def test_the_switch_is_on_by_default_for_an_ai_agent_alone(store):
    assert is_auto_update(None, "agentx") is True
    assert is_auto_update({"want": "running"}, "agentx") is True
    assert is_auto_update(None, "gitx") is False
    assert is_auto_update(None, "unknown") is False


def test_a_stored_switch_beats_the_category(store):
    assert is_auto_update({"is_auto_update": False}, "agentx") is False
    assert is_auto_update({"is_auto_update": True}, "gitx") is True


def test_the_default_follows_the_category_the_shipped_catalog_names(monkeypatch):
    monkeypatch.setattr(
        catalog,
        "read_module_catalog",
        lambda: {
            "categories": ["ai_agent", "code_hosting"],
            "modules": [
                {"name": "agentx", "category": "ai_agent"},
                {"name": "gitx", "category": "code_hosting"},
            ],
        },
    )

    assert is_auto_update(None, "agentx") is True
    assert is_auto_update(None, "gitx") is False
    assert is_auto_update(None, "not_in_the_catalog") is False


def test_an_absent_key_reads_the_default_and_a_stored_one_survives_every_write(
    store,
):
    store.set_want(DEVICE, "agentx", "running")
    assert "is_auto_update" not in store.modules(DEVICE)["agentx"]
    assert store.auto_update_of(DEVICE, "agentx") is None

    store.set_auto_update(DEVICE, "agentx", False)
    store.set_want(DEVICE, "agentx", "stopped")
    store.set_version(DEVICE, "agentx", "1.2.0")
    store.settle_want(DEVICE, "agentx")

    assert store.auto_update_of(DEVICE, "agentx") is False
    assert store.modules(DEVICE)["agentx"]["version"] == "1.2.0"


def test_a_switch_on_a_module_the_file_does_not_name_is_kept_out_of_the_state(store):
    store.set_auto_update(DEVICE, "gitx", True)

    assert store.modules(DEVICE)["gitx"] == {
        "want": "absent",
        "is_settled": True,
        "version": "",
        "is_auto_update": True,
    }


def test_a_newer_listed_version_is_chosen(store):
    store.set_want(DEVICE, "agentx", "running")

    written = checked(store, {"agentx": running("1.0.0")})

    assert written == ["agentx"]
    assert store.version_of(DEVICE, "agentx") == "1.2.0"
    assert store.want_of(DEVICE, "agentx") == "running"


def test_an_obsolete_module_is_never_updated(store, monkeypatch):
    obsolete = {**MANIFESTS["agentx"], "is_obsolete": True}
    monkeypatch.setattr(
        auto_update, "load_module_manifests", lambda: {"agentx": obsolete}
    )
    store.set_want(DEVICE, "agentx", "running")

    assert checked(store, {"agentx": running("1.0.0")}) == []
    assert store.version_of(DEVICE, "agentx") == ""


def test_a_first_install_takes_the_newest_version(store):
    store.set_want(DEVICE, "agentx", "running")

    written = checked(store, {"agentx": {"state": "absent"}})

    assert written == ["agentx"]
    assert store.version_of(DEVICE, "agentx") == "1.2.0"


@pytest.mark.parametrize(
    "row, chosen",
    [
        (running("1.3.0"), ""),
        (running("1.0.0"), "1.2.0"),
        (running("1.0.0", newest_run="1.4.0"), ""),
        (running("1.2.0"), ""),
    ],
    ids=["runs newer", "chose it", "ran newer", "runs it"],
)
def test_an_older_or_the_same_version_is_never_chosen(store, row, chosen):
    store.set_want(DEVICE, "agentx", "running")
    store.set_version(DEVICE, "agentx", chosen)

    assert checked(store, {"agentx": row}) == []
    assert store.version_of(DEVICE, "agentx") == chosen


def test_newer_version_names_nothing_without_a_list():
    assert newer_version([], None, running("1.0.0")) == ""


@pytest.mark.parametrize("module", ["lockedx", "sysx"])
def test_a_module_without_a_version_list_is_left(store, module):
    store.set_want(DEVICE, module, "running")

    assert checked(store, {module: running("0.9.0")}) == []
    assert store.version_of(DEVICE, module) == ""


def test_a_persons_software_is_left(store):
    store.set_want(DEVICE, "agentx", "running")
    row = running("1.0.0", details={"has_package_mark": False})

    assert checked(store, {"agentx": row}) == []


def test_a_switch_that_is_off_is_left(store):
    store.set_want(DEVICE, "gitx", "running")
    store.set_want(DEVICE, "agentx", "running")
    store.set_auto_update(DEVICE, "agentx", False)

    assert checked(store, {"gitx": running(), "agentx": running()}) == []


@pytest.mark.parametrize(
    "row",
    [
        running("1.0.0", task={"steps": [], "index": 1, "is_running": True}),
        {"state": "installing"},
        {"state": "uninstalling"},
    ],
    ids=["task", "installing", "uninstalling"],
)
def test_nothing_is_written_while_a_task_runs(store, row):
    store.set_want(DEVICE, "agentx", "running")

    assert checked(store, {"agentx": row}) == []


def test_a_module_taken_over_or_asked_absent_is_left(store):
    store.set_want(DEVICE, "agentx", "running", is_taken_over=True)
    store.set_want(DEVICE, "gitx", "absent")
    store.set_auto_update(DEVICE, "gitx", True)

    assert checked(store, {"agentx": running(), "gitx": running()}) == []


@pytest.mark.parametrize(
    "state, written", [("running", ["agentx"]), ("absent", []), ("failed", [])]
)
def test_a_module_the_file_does_not_name_is_written_where_the_machine_has_it(
    store, state, written
):
    assert checked(store, {"agentx": running(state=state)}) == written
    if written:
        assert store.modules(DEVICE)["agentx"] == {
            "want": "running",
            "is_settled": False,
            "version": "1.2.0",
        }


def test_only_the_modules_named_are_checked(store):
    store.set_want(DEVICE, "agentx", "running")

    assert checked(store, {"agentx": running()}, names=["gitx"]) == []


class Session:
    def __init__(self, key):
        self.key = key


class Sessions:
    def __init__(self, keys):
        self.keys = keys

    def sessions(self):
        return [Session(key) for key in self.keys]


class OnlineRuntime:
    """What the after-read check reaches for: one machine online, one not."""

    def __init__(self, store):
        self.desired_states = store
        self.module_releases = ListedReleases()
        self.agent_sessions = Sessions([DEVICE])
        self.device_platform = {DEVICE: PLATFORM, OFFLINE: PLATFORM}
        self.device_modules = {
            DEVICE: {"agentx": running()},
            OFFLINE: {"agentx": running()},
        }
        self.pushed: list = []

    def push_desired_state(self, key):
        self.pushed.append(key)


def test_a_read_moves_each_online_machine_and_no_offline_one(store):
    store.set_want(DEVICE, "agentx", "running")
    store.set_want(OFFLINE, "agentx", "running")
    runtime = OnlineRuntime(store)

    PanelRuntime.auto_update_online(runtime)

    assert runtime.pushed == [DEVICE]
    assert store.version_of(DEVICE, "agentx") == "1.2.0"
    assert store.version_of(OFFLINE, "agentx") == ""


def test_a_read_that_moves_nothing_pushes_nothing(store):
    store.set_want(DEVICE, "agentx", "running")
    store.set_version(DEVICE, "agentx", "1.2.0")
    runtime = OnlineRuntime(store)

    PanelRuntime.auto_update_online(runtime)

    assert runtime.pushed == []
