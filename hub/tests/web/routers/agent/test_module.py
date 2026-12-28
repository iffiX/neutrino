"""A device's Modules page, and the one door every module block goes through.

The page: management is a completed handshake, so a failed install or a
forgotten device never reads managed here; each row is what the agent last
reported beside what the hub asks of it; the four presses write one
``want`` each and push it, refuse an offline device before writing, and a
module the agent carries takes none; a press on a module whose last report is
``failed`` or ``install_failed`` puts a fresh retry mark, and one on any other
module puts none; a failed install reads its code beside the want it keeps;
each row carries its module's task as the agent reported it, and the hub
task with that task's lines is named on the row; on Windows and macOS the list advises the Podman
machine's memory while the container modules need more; a person's Podman,
its details saying ``has_package_mark`` false, reads locked at the version
it reports and refuses a version press ``version_locked``, while a mark or a
report with no such field lists every version. A person's conflicting copy
reads on its row as text and refuses every press ``module_conflict`` until
its removal, which names the module and puts a fresh conflict mark; an
uninstall keeps the data paths it deletes beside its want and refuses an id
the row does not report. The door: the per-device read carrying the module's own
fields beside the shared ones, an import that writes what the machine
reports only where the hub holds no configuration yet, a configuration
checked on the agent as the module's ``validate`` verb before it is stored
and pushed, and a module verb run on the agent and answering the fresh
view.
"""

import asyncio
import json
import threading

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.modules.devices import auto_update
from neutrino_hub.modules.devices.manifests import (
    load_module_manifests as shipped_manifests,
)
from neutrino_hub.modules.devices.module_releases import ModuleReleaseStore
from neutrino_hub.modules.devices.module_table import module_row
from neutrino_hub.web.channel_serve import module_task_label
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.models import ModuleDeviceFields
from neutrino_hub.web.routers.agent import module as device_modules
from tests.conftest import FakeDeviceRegistry, FakeModuleRuntime, managed_device
from tests.web.device_api_box import DEVICE, device_box

MODULE_PATH = "/api/agent/module"


# --- the Modules page of a device: what it is told, and what it can act on ---


@pytest.fixture
def api(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(
        "neutrino_hub.modules.devices.desired_state.UTILS_CONFIG_DIR", tmp_path
    )
    client, runtime = device_box(monkeypatch, device_modules)
    with client:
        yield client, runtime


def modules_file(tmp_path) -> dict:
    path = tmp_path / "devices" / DEVICE / "modules.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())["modules"]


def test_an_agent_with_no_socket_is_not_online(api):
    client, _ = api

    answer = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()

    assert answer["is_agent_managed"]
    assert not answer["is_agent_online"]


def test_an_agent_holding_a_socket_is_online(api):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)

    answer = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()

    assert answer["is_agent_online"]


def test_an_agent_whose_socket_closed_is_not_online(api):
    """Which is the reported bug: the install flag stays true for ever, so
    this device drew every module as absent while its remote desktop was
    plainly running."""
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.agent_sessions.online.discard(DEVICE)

    answer = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()

    assert answer["is_agent_managed"]
    assert not answer["is_agent_online"]


def test_the_journal_is_read_on_the_agent_under_the_modules_name(api):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.agent_sessions.outcome = {
        "exit_code": 0,
        "code": "",
        "params": {},
        "output": "one\ntwo\nthree\n",
    }

    answer = client.get(
        f"{MODULE_PATH}/journal",
        params={"device_id": DEVICE, "module": "fakedesk", "lines": 2},
    )

    assert answer.status_code == 200
    assert answer.json() == {"text": "two\nthree"}
    assert runtime.agent_sessions.commands == [
        (DEVICE, "fakedesk", "journal", {"lines": 2})
    ]


def test_a_journal_read_waits_for_no_report(api):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.agent_sessions.outcome = {
        "exit_code": 0,
        "code": "",
        "params": {},
        "output": "one\n",
    }

    answer = client.get(
        f"{MODULE_PATH}/journal", params={"device_id": DEVICE, "module": "fakedesk"}
    )

    assert answer.status_code == 200
    assert runtime.agent_sessions.waited == []


def test_a_journal_of_200_lines_and_61_kb_reaches_the_route_whole(api):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    lines = [
        f"2026-11-07T10:{n // 60:02d}:{n % 60:02d}Z INFO codeg_server: 读取 "
        + "x" * 280
        for n in range(200)
    ]
    runtime.agent_sessions.outcome = {
        "exit_code": 0,
        "code": "",
        "params": {},
        "output": "\n".join(lines),
    }

    answer = client.get(
        f"{MODULE_PATH}/journal",
        params={"device_id": DEVICE, "module": "fakedesk", "lines": 200},
    )

    assert sum(len(line.encode("utf-8")) + 1 for line in lines) > 61_000
    assert answer.status_code == 200
    assert answer.json() == {"text": "\n".join(lines)}


def test_a_journal_of_a_module_nobody_ships_is_refused_by_name(api):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)

    answer = client.get(
        f"{MODULE_PATH}/journal", params={"device_id": DEVICE, "module": "nope"}
    )

    assert answer.status_code == 404
    assert answer.json()["detail"]["code"] == "module_unknown"
    assert runtime.agent_sessions.commands == []


def test_a_row_is_what_the_agent_reported_beside_what_the_hub_asks(api):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_modules[DEVICE] = {
        "fakedesk": {
            "state": "running",
            "is_active": True,
            "code": "",
            "params": {},
            "details": {"port": 21118},
        }
    }
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running")

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["state"] == "running"
    assert row["is_active"] is True
    assert row["details"] == {"port": 21118}
    assert row["want"] == "running"
    assert row["task_id"] == ""


@pytest.mark.parametrize(
    "module, accounts, is_without",
    [
        ("samba", [], True),
        ("samba", ["ann"], False),
        ("terminal", [], True),
        ("gitea", [], False),
    ],
)
def test_a_row_says_a_module_of_the_account_layer_enables_no_account(
    api, monkeypatch, module, accounts, is_without
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.desired_states.enabled_accounts = lambda key, name: list(accounts)

    rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"]

    assert {row["name"]: row for row in rows}[module]["is_without_accounts"] is (
        is_without
    )


def test_a_failed_row_can_follow_the_tested_version_again(api, tmp_path, monkeypatch):
    """The way back from a version that failed: the press writes no version,
    so the next state's recipe is the tested one."""
    client, runtime = api
    monkeypatch.setattr(device_modules, "is_locked", lambda manifest, entry: False)
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_modules[DEVICE] = {
        "fakedesk": {"state": "failed", "code": "download_failed", "params": {}}
    }
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running")
    runtime.desired_states.set_version(DEVICE, "fakedesk", "1.37.2")

    answer = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": "fakedesk", "version": ""},
    )

    assert answer.status_code == 200
    assert answer.json()["chosen"] == ""
    assert modules_file(tmp_path)["fakedesk"]["version"] == ""
    assert modules_file(tmp_path)["fakedesk"]["want"] == "running"


@pytest.mark.parametrize("state", ["installed", "stopped", "running"])
def test_a_version_press_on_a_module_with_no_want_keeps_what_it_reports(
    api, tmp_path, monkeypatch, state
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "is_locked", lambda manifest, entry: False)
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": state}}

    answer = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": "fakedesk", "version": ""},
    )

    assert answer.status_code == 200
    assert modules_file(tmp_path)["fakedesk"]["want"] == state
    assert len(runtime.agent_sessions.pushes) == 1


def test_a_version_press_on_a_module_the_machine_has_not_keeps_it_out_of_the_state(
    api, tmp_path, monkeypatch
):
    """The press keeps the choice for an **Install**, and asks the machine nothing."""
    client, runtime = api
    monkeypatch.setattr(device_modules, "is_locked", lambda manifest, entry: False)
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": "absent"}}

    answer = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": "fakedesk", "version": ""},
    )

    assert answer.status_code == 200
    assert modules_file(tmp_path)["fakedesk"] == {
        "want": "absent",
        "is_settled": True,
        "version": "",
    }


def test_a_row_s_version_is_the_one_its_reported_details_name(api):
    client, runtime = api
    runtime.device_modules[DEVICE] = {
        "fakedesk": {"state": "running", "details": {"version": "6.3.1"}}
    }
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running")

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["version"] == "6.3.1"


def persons_podman(runtime, tmp_path, has_package_mark) -> None:
    """A machine reporting fakedesk running at 6.1.3, with the package mark
    standing or not, or with no such field, beside two listed versions."""
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")
    runtime.module_releases.versions = lambda module, platform: [
        {"version": "6.2.0", "is_tested": False, "is_untested": True},
        {"version": "6.1.4", "is_tested": True, "is_untested": False},
    ]
    details = {"version": "6.1.3"}
    if has_package_mark is not None:
        details["has_package_mark"] = has_package_mark
    runtime.device_modules[DEVICE] = {
        "fakedesk": {"state": "running", "details": details}
    }
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running")


def test_a_persons_podman_reads_locked_at_the_version_it_prints(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "is_locked", lambda manifest, entry: False)
    persons_podman(runtime, tmp_path, has_package_mark=False)

    view = client.get(
        f"{MODULE_PATH}/version", params={"device_id": DEVICE, "module": "fakedesk"}
    ).json()

    assert view["is_locked"] is True
    assert view["installed"] == "6.1.3"
    assert view["newest"] == "6.1.3"
    assert view["tested"] == "6.1.4"
    assert view["versions"] == [
        {
            "version": "6.1.3",
            "is_tested": False,
            "is_untested": False,
            "is_older_than_run": False,
        }
    ]


@pytest.mark.parametrize("has_package_mark", [True, None])
def test_a_podman_the_module_installed_or_an_earlier_agent_s_lists_every_version(
    api, tmp_path, monkeypatch, has_package_mark
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "is_locked", lambda manifest, entry: False)
    persons_podman(runtime, tmp_path, has_package_mark=has_package_mark)

    view = client.get(
        f"{MODULE_PATH}/version", params={"device_id": DEVICE, "module": "fakedesk"}
    ).json()

    assert view["is_locked"] is False
    assert view["newest"] == "6.2.0"
    assert [row["version"] for row in view["versions"]] == ["6.2.0", "6.1.4"]


def test_a_version_press_on_a_persons_podman_is_refused_version_locked(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "is_locked", lambda manifest, entry: False)
    runtime.agent_sessions.online.add(DEVICE)
    persons_podman(runtime, tmp_path, has_package_mark=False)

    answer = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": "fakedesk", "version": "6.1.4"},
    )

    assert answer.status_code == 409
    assert answer.json()["detail"]["code"] == "version_locked"
    assert modules_file(tmp_path)["fakedesk"]["version"] == ""
    assert runtime.agent_sessions.pushes == []


def forward_only(runtime, tmp_path, monkeypatch, *, row, is_flagged=True) -> None:
    """Gitea's case: fakedesk listed at 28.0.0, the tested 1.27.3 and 1.27.2,
    its manifest saying ``is_data_forward_only`` or not, the machine
    reporting ``row``."""
    manifest = dict(device_box_manifest(), is_data_forward_only=is_flagged)
    monkeypatch.setattr(
        device_modules, "load_module_manifests", lambda: {"fakedesk": manifest}
    )
    monkeypatch.setattr(device_modules, "is_locked", lambda manifest, entry: False)
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")
    runtime.module_releases.versions = lambda module, platform: [
        {"version": "28.0.0", "is_tested": False, "is_untested": True},
        {"version": "1.27.3", "is_tested": True, "is_untested": False},
        {"version": "1.27.2", "is_tested": False, "is_untested": False},
    ]
    runtime.device_modules[DEVICE] = {"fakedesk": dict(row)}
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running")
    runtime.agent_sessions.online.add(DEVICE)


def device_box_manifest() -> dict:
    from tests.web.device_api_box import MANIFESTS

    return json.loads(json.dumps(MANIFESTS["fakedesk"]))


FAILED_UPGRADE = {
    "state": "failed",
    "code": "apply_failed",
    "details": {"version": "28.0.0"},
    "newest_run": "28.0.0",
}


def test_every_version_older_than_the_newest_run_is_marked(api, tmp_path, monkeypatch):
    client, runtime = api
    forward_only(runtime, tmp_path, monkeypatch, row=FAILED_UPGRADE)

    view = client.get(
        f"{MODULE_PATH}/version", params={"device_id": DEVICE, "module": "fakedesk"}
    ).json()

    assert view["newest_run"] == "28.0.0"
    assert {row["version"]: row["is_older_than_run"] for row in view["versions"]} == {
        "28.0.0": False,
        "1.27.3": True,
        "1.27.2": True,
    }


@pytest.mark.parametrize("version, refused", [("1.27.2", "1.27.2"), ("", "1.27.3")])
def test_a_version_older_than_the_newest_run_is_refused_tested_one_too(
    api, tmp_path, monkeypatch, version, refused
):
    client, runtime = api
    forward_only(runtime, tmp_path, monkeypatch, row=FAILED_UPGRADE)
    runtime.desired_states.set_version(DEVICE, "fakedesk", "28.0.0")

    answer = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": "fakedesk", "version": version},
    )

    assert answer.status_code == 409
    assert answer.json()["detail"] == {
        "code": "version_older_than_run",
        "params": {"module": "fakedesk", "version": refused, "newest_run": "28.0.0"},
    }
    assert modules_file(tmp_path)["fakedesk"]["version"] == "28.0.0"
    assert runtime.agent_sessions.pushes == []


def test_a_running_version_counts_as_run_with_no_note(api, tmp_path, monkeypatch):
    client, runtime = api
    forward_only(
        runtime,
        tmp_path,
        monkeypatch,
        row={"state": "running", "details": {"version": "1.27.3"}},
    )

    older = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": "fakedesk", "version": "1.27.2"},
    )
    newer = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": "fakedesk", "version": "28.0.0"},
    )

    assert older.status_code == 409
    assert newer.status_code == 200
    assert newer.json()["newest_run"] == "1.27.3"


def test_a_module_without_the_flag_installs_an_older_version(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    forward_only(runtime, tmp_path, monkeypatch, row=FAILED_UPGRADE, is_flagged=False)

    answer = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": "fakedesk", "version": "1.27.2"},
    )

    assert answer.status_code == 200
    assert not any(row["is_older_than_run"] for row in answer.json()["versions"])
    assert modules_file(tmp_path)["fakedesk"]["version"] == "1.27.2"


# --- a module's automatic update (module_install.md, "Module versions") ---


def auto_updated(runtime, tmp_path, monkeypatch, *, row) -> None:
    """fakedesk with a version list, 1.2.0 newest and the tested 1.0, outside
    the category whose switch is on by default; the machine online on
    Debian and reporting ``row``."""
    monkeypatch.setattr(device_modules, "is_locked", lambda manifest, entry: False)
    monkeypatch.setattr(auto_update, "is_locked", lambda manifest, entry: False)
    monkeypatch.setattr(
        auto_update,
        "load_module_manifests",
        lambda: {"fakedesk": device_box_manifest()},
    )
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")
    runtime.module_releases.versions = lambda module, platform: [
        {"version": "1.2.0", "is_tested": False, "is_untested": True},
        {"version": "1.0", "is_tested": True, "is_untested": False},
    ]
    runtime.device_platform[DEVICE] = {"os": "linux", "family": "debian"}
    runtime.device_modules[DEVICE] = {"fakedesk": dict(row)}
    runtime.agent_sessions.online.add(DEVICE)


def set_auto_update(client, is_auto_update: bool):
    return client.post(
        f"{MODULE_PATH}/version/auto_update/set",
        json={
            "device_id": DEVICE,
            "module": "fakedesk",
            "is_auto_update": is_auto_update,
        },
    )


RUNNING_TESTED = {"state": "running", "version": "1.0"}


def test_the_version_view_carries_the_automatic_update_switch(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    auto_updated(runtime, tmp_path, monkeypatch, row=RUNNING_TESTED)
    params = {"device_id": DEVICE, "module": "fakedesk"}

    before = client.get(f"{MODULE_PATH}/version", params=params).json()
    runtime.desired_states.set_auto_update(DEVICE, "fakedesk", True)
    after = client.get(f"{MODULE_PATH}/version", params=params).json()

    assert before["is_auto_update"] is False
    assert after["is_auto_update"] is True


def test_turning_the_automatic_update_on_chooses_the_newest_version(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    auto_updated(runtime, tmp_path, monkeypatch, row=RUNNING_TESTED)
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running")

    answer = set_auto_update(client, True)

    assert answer.status_code == 200
    assert answer.json()["is_auto_update"] is True
    assert answer.json()["chosen"] == "1.2.0"
    assert modules_file(tmp_path)["fakedesk"] == {
        "want": "running",
        "is_settled": False,
        "version": "1.2.0",
        "is_auto_update": True,
    }
    assert len(runtime.agent_sessions.pushes) == 1


def test_turning_the_automatic_update_off_writes_the_switch_alone(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    auto_updated(runtime, tmp_path, monkeypatch, row=RUNNING_TESTED)
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running")

    answer = set_auto_update(client, False)

    assert answer.status_code == 200
    assert answer.json()["is_auto_update"] is False
    assert modules_file(tmp_path)["fakedesk"]["version"] == ""
    assert modules_file(tmp_path)["fakedesk"]["is_auto_update"] is False
    assert runtime.agent_sessions.pushes == []


def test_a_switch_on_a_module_the_machine_has_not_keeps_it_out_of_the_state(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    auto_updated(runtime, tmp_path, monkeypatch, row={"state": "absent"})

    answer = set_auto_update(client, True)

    assert answer.status_code == 200
    assert modules_file(tmp_path)["fakedesk"] == {
        "want": "absent",
        "is_settled": True,
        "version": "",
        "is_auto_update": True,
    }
    assert runtime.agent_sessions.pushes == []


def test_a_module_whose_version_is_locked_has_no_switch(api, tmp_path):
    """fakedesk's entry names no ``releases``, so its one version is locked."""
    client, runtime = api
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")
    runtime.agent_sessions.online.add(DEVICE)

    answer = set_auto_update(client, True)

    assert answer.status_code == 409
    assert answer.json()["detail"] == {
        "code": "version_locked",
        "params": {"module": "fakedesk"},
    }
    assert modules_file(tmp_path) == {}


def test_a_switch_on_an_offline_machine_is_refused(api, tmp_path, monkeypatch):
    client, runtime = api
    auto_updated(runtime, tmp_path, monkeypatch, row=RUNNING_TESTED)
    runtime.agent_sessions.online.discard(DEVICE)

    answer = set_auto_update(client, True)

    assert answer.status_code == 409
    assert answer.json()["detail"]["code"] == "agent_offline"
    assert modules_file(tmp_path) == {}


@pytest.mark.parametrize(
    "version, is_left_on", [("1.0", False), ("", False), ("1.2.0", True)]
)
def test_a_choice_other_than_the_newest_turns_the_switch_off(
    api, tmp_path, monkeypatch, version, is_left_on
):
    client, runtime = api
    auto_updated(runtime, tmp_path, monkeypatch, row=RUNNING_TESTED)
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running")
    runtime.desired_states.set_auto_update(DEVICE, "fakedesk", True)

    answer = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": "fakedesk", "version": version},
    )

    assert answer.status_code == 200
    assert answer.json()["is_auto_update"] is is_left_on
    assert modules_file(tmp_path)["fakedesk"]["is_auto_update"] is is_left_on
    assert modules_file(tmp_path)["fakedesk"]["version"] == version


def test_an_install_takes_the_newest_version_while_the_switch_is_on(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    auto_updated(runtime, tmp_path, monkeypatch, row={"state": "absent"})
    runtime.desired_states.set_auto_update(DEVICE, "fakedesk", True)

    answer = client.post(
        f"{MODULE_PATH}/install", json={"device_id": DEVICE, "module": "fakedesk"}
    )

    assert answer.status_code == 200
    assert modules_file(tmp_path)["fakedesk"] == {
        "want": "installed",
        "is_settled": False,
        "version": "1.2.0",
        "is_auto_update": True,
    }
    assert len(runtime.agent_sessions.pushes) == 1


def test_an_install_follows_the_tested_version_while_the_switch_is_off(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    auto_updated(runtime, tmp_path, monkeypatch, row={"state": "absent"})

    answer = client.post(
        f"{MODULE_PATH}/install", json={"device_id": DEVICE, "module": "fakedesk"}
    )

    assert answer.status_code == 200
    assert modules_file(tmp_path)["fakedesk"]["version"] == ""


@pytest.mark.parametrize("is_flagged", [True, False])
def test_a_row_carries_the_manifest_s_forward_only_flag(
    api, tmp_path, monkeypatch, is_flagged
):
    client, runtime = api
    forward_only(
        runtime, tmp_path, monkeypatch, row=FAILED_UPGRADE, is_flagged=is_flagged
    )

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["is_data_forward_only"] is is_flagged


def test_an_uninstall_the_machine_confirmed_reads_absent_on_both_halves(api):
    """The row after an uninstall the machine carried out: what was asked
    and what the machine reports are the same word, which is how a page or
    a walk knows the press is done."""
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.desired_states.set_want(DEVICE, "fakedesk", "absent")
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": "absent"}}
    runtime.desired_states.settle_want(DEVICE, "fakedesk")

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert (row["want"], row["state"]) == ("absent", "absent")


def test_a_failed_install_reads_install_failed_with_its_code_beside_its_want(api):
    """The row is the machine's report: the want stays, and the code with it."""
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.desired_states.set_want(DEVICE, "fakedesk", "installed")
    runtime.device_modules[DEVICE] = {
        "fakedesk": {
            "state": "install_failed",
            "code": "download_failed",
            "params": {"file": "fake.tar.gz", "sources": []},
        }
    }

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert (row["state"], row["want"], row["code"], row["params"]) == (
        "install_failed",
        "installed",
        "download_failed",
        {"file": "fake.tar.gz", "sources": []},
    )


def test_a_module_nobody_touched_reads_unknown_with_no_want(api):
    client, _ = api

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert (row["state"], row["want"], row["is_active"]) == ("unknown", "", False)


def test_a_containers_environment_reaches_the_row_as_names_alone(api):
    """The values stay in the report the hub keeps, where the import reads them."""
    client, runtime = api
    containers = [
        {"name": "web", "environment": ["TOKEN=mine", "EMPTY=", "A=b=c"]},
        {"name": "neutrino_demo", "module": "demo", "environment": []},
        {"name": "old", "image": "alpine"},
    ]
    runtime.device_modules[DEVICE] = {
        "fakedesk": {"state": "running", "details": {"containers": containers}}
    }

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["details"]["containers"] == [
        {"name": "web", "environment": ["TOKEN", "EMPTY", "A"]},
        {"name": "neutrino_demo", "module": "demo", "environment": []},
        {"name": "old", "image": "alpine"},
    ]
    held = runtime.device_modules[DEVICE]["fakedesk"]["details"]["containers"]
    assert held[0]["environment"] == ["TOKEN=mine", "EMPTY=", "A=b=c"]


def system_entry(runner: str, packages: list, **uninstall) -> dict:
    """A ``system`` platform entry naming its packages."""
    return {
        "runner": runner,
        "install": {
            "method": "system",
            "params": {
                "version": "system",
                "packages": packages,
                "verify": f"{runner} --version",
                "uninstall": {"packages": packages, "post_uninstall": [], **uninstall},
            },
        },
    }


def test_the_runner_and_the_method_of_the_platforms_entry_reach_the_row(
    api, monkeypatch
):
    client, runtime = api
    monkeypatch.setattr(
        device_modules,
        "load_module_manifests",
        lambda: {
            "ssh_server": {
                "title": "SSH server",
                "publisher": "OpenSSH",
                "platforms": {
                    "linux-debian": system_entry("openssh", ["openssh-server"])
                },
            }
        },
    )
    runtime.device_platform[DEVICE] = {
        "os": "linux",
        "family": "debian",
        "arch": "amd64",
    }

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert (row["runner"], row["method"], row["publisher"]) == (
        "openssh",
        "system",
        "OpenSSH",
    )
    assert "license" not in row and "corresponding_source" not in row


def test_a_builtin_entry_reads_builtin_where_the_system_holds_the_software(
    api, monkeypatch
):
    client, runtime = api
    monkeypatch.setattr(
        device_modules,
        "load_module_manifests",
        lambda: {
            "samba_mount": {
                "title": "Samba mount",
                "platforms": {
                    "linux-debian": system_entry("samba_mount", ["cifs-utils"]),
                    "windows": {
                        "runner": "samba_mount_native",
                        "install": {"method": "builtin", "params": {}},
                    },
                },
            }
        },
    )

    runtime.device_platform[DEVICE] = {"os": "windows", "family": "", "arch": "amd64"}
    native = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]
    assert (native["method"], native["runner"]) == ("builtin", "samba_mount_native")

    runtime.device_platform[DEVICE] = {
        "os": "linux",
        "family": "debian",
        "arch": "amd64",
    }
    package = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]
    assert package["method"] == "system"


@pytest.mark.parametrize(
    "platform, data_dir",
    [
        (
            {"os": "linux", "family": "debian", "arch": "amd64"},
            "~/.local/share/neutrino/agent/cloudcli/",
        ),
        (
            {"os": "darwin", "arch": "arm64"},
            "~/Library/Application Support/Neutrino/agent/cloudcli/",
        ),
        (
            {"os": "windows", "arch": "amd64"},
            "%LOCALAPPDATA%\\Neutrino\\agent\\cloudcli\\",
        ),
    ],
)
def test_the_uninstall_line_names_the_machine_s_data_directory(
    api, monkeypatch, platform, data_dir
):
    """The row carries the manifest's line with ``{data_dir}`` written in for
    the machine's system, in both languages."""
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.device_platform[DEVICE] = platform

    rows = {
        row["name"]: row
        for row in client.get(MODULE_PATH, params={"device_id": DEVICE}).json()[
            "modules"
        ]
    }

    held = rows["cloudcli"]["uninstall_data"]
    assert held["is_deleted"] is False
    assert held["text"]["en"] == f"Each account's CloudCLI data stays in {data_dir}."
    assert held["text"]["zh-CN"] == f"每个账户的 CloudCLI 数据留在 {data_dir}。"
    assert all(data_dir in line for line in held["text"].values())


def test_the_uninstall_line_says_whether_the_data_goes(api, monkeypatch):
    """A container module's data goes with it, a system module's stays, and
    a module the agent carries has no line."""
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.device_platform[DEVICE] = {
        "os": "linux",
        "family": "debian",
        "arch": "amd64",
    }

    rows = {
        row["name"]: row
        for row in client.get(MODULE_PATH, params={"device_id": DEVICE}).json()[
            "modules"
        ]
    }

    assert rows["hermes_webui"]["uninstall_data"]["text"]["en"] == (
        "The conversations, settings and workspace files stay in its volumes."
    )
    assert rows["samba"]["uninstall_data"]["is_deleted"] is False
    assert rows["terminal"]["uninstall_data"] is None


def test_the_method_reaches_the_row(api):
    client, runtime = api
    runtime.device_platform[DEVICE] = {
        "os": "linux",
        "family": "debian",
        "arch": "amd64",
    }

    answer = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()

    assert answer["modules"][0]["method"] == "hub"


@pytest.mark.parametrize(
    "press, want",
    [
        ("install", "installed"),
        ("start", "running"),
        ("stop", "stopped"),
        ("uninstall", "absent"),
    ],
)
def test_each_press_writes_its_want_and_pushes_the_state(api, tmp_path, press, want):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)

    answer = client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "fakedesk"}
    )

    assert answer.status_code == 200
    assert answer.json()["modules"][0]["want"] == want
    assert modules_file(tmp_path) == {
        "fakedesk": {"want": want, "is_settled": False, "version": ""}
    }
    assert [push[0] for push in runtime.agent_sessions.pushes] == [DEVICE]


@pytest.mark.parametrize("press", ["install", "start", "stop", "uninstall"])
def test_each_press_ends_the_takeover_of_its_module(api, tmp_path, press):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running", is_taken_over=True)

    client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "fakedesk"}
    )

    assert "is_taken_over" not in modules_file(tmp_path)["fakedesk"]


def test_a_version_press_ends_the_takeover_and_keeps_the_want(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    monkeypatch.setattr(device_modules, "is_locked", lambda manifest, entry: False)
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running", is_taken_over=True)

    answer = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": "fakedesk", "version": ""},
    )

    assert answer.status_code == 200, answer.text
    assert modules_file(tmp_path) == {
        "fakedesk": {"want": "running", "is_settled": False, "version": ""}
    }


def test_a_press_on_an_offline_device_is_refused_before_anything_is_written(
    api, tmp_path
):
    client, runtime = api

    refused = client.post(
        f"{MODULE_PATH}/start", json={"device_id": DEVICE, "module": "fakedesk"}
    )

    assert refused.status_code == 409
    assert refused.json()["detail"]["code"] == "agent_offline"
    assert modules_file(tmp_path) == {}


def test_a_module_with_no_manifest_is_refused(api):
    client, _ = api

    refused = client.post(
        f"{MODULE_PATH}/install", json={"device_id": DEVICE, "module": "nonsense"}
    )

    assert refused.status_code == 404
    assert refused.json()["detail"]["code"] == "module_unknown"


def test_a_module_with_no_build_for_the_platform_is_refused(api, tmp_path):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_platform[DEVICE] = {"os": "linux", "family": "arch", "arch": "x"}

    refused = client.post(
        f"{MODULE_PATH}/install", json={"device_id": DEVICE, "module": "fakedesk"}
    )

    assert refused.status_code == 409
    assert refused.json()["detail"]["code"] == "no_platform_build"
    assert modules_file(tmp_path) == {}


@pytest.mark.parametrize("press", ["install", "start"])
def test_vscode_is_not_installed_or_started_before_its_terms_are_accepted(
    api, monkeypatch, tmp_path, press
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_platform[DEVICE] = WINDOWS

    refused = client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "vscode"}
    )
    (tmp_path / "devices" / DEVICE).mkdir(parents=True, exist_ok=True)
    (tmp_path / "devices" / DEVICE / "vscode.json").write_text(
        json.dumps({"terms_accepted_at": "2026-10-05T08:00:00+00:00"})
    )
    taken = client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "vscode"}
    )

    assert refused.status_code == 409
    assert refused.json()["detail"] == {
        "code": "terms_not_accepted",
        "params": {"module": "vscode"},
    }
    assert taken.status_code == 200
    assert list(modules_file(tmp_path)) == ["vscode"]


def test_vscode_is_stopped_and_uninstalled_without_its_terms(api, monkeypatch):
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_platform[DEVICE] = WINDOWS

    for press in ("stop", "uninstall"):
        answer = client.post(
            f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "vscode"}
        )
        assert answer.status_code == 200, press


# What each shipped manifest offers a Windows machine and a Mac: the modules
# the picker lets a person choose there.
SUPPORTED_OFF_LINUX = {
    "remote_desktop": (True, True),
    "ssh_server": (True, True),
    "terminal": (True, True),
    "cloudcli": (True, True),
    "vs_codium": (True, True),
    "code_server": (False, True),
    "codeg": (True, True),
    "dsh": (True, True),
    "kimi_code": (True, True),
    "claude_code": (True, True),
    "codex": (True, True),
    "opencode": (True, True),
    "grok_build": (True, True),
    "minimax_code": (True, True),
    "codebuddy_code": (True, True),
    "qoder_cli": (True, True),
    "copilot_cli": (True, True),
    "gemini_cli": (True, True),
    "pi": (True, True),
    "agy": (True, True),
    # A machine that reports no desktop takes no desktop program.
    "grok_build_desktop": (False, False),
    "zcode": (False, False),
    "openidea": (True, True),
    "siyuan": (True, True),
    "gitea": (True, True),
    "ollama": (True, True),
    "comfyui": (True, True),
    "podman": (True, True),
    "samba": (True, True),
    "vscode": (True, True),
    "hermes_webui": (True, True),
    "ayakaleaf": (True, True),
    "astrbot": (True, True),
}
WINDOWS = {"os": "windows", "family": "", "arch": "amd64", "version": "26100"}
DARWIN = {"os": "darwin", "family": "", "arch": "arm64", "version": "15.3.1"}
LINUX_DESKTOP = {"os": "linux", "family": "debian", "arch": "amd64", "version": "2.36"}


def test_each_shipped_module_is_supported_off_linux_as_its_manifest_says(
    api, monkeypatch
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)

    seen = {}
    for platform in (WINDOWS, DARWIN):
        runtime.device_platform[DEVICE] = platform
        rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()
        for row in rows["modules"]:
            seen.setdefault(row["name"], []).append(row["is_supported"])

    assert {name: tuple(flags) for name, flags in seen.items()} == (SUPPORTED_OFF_LINUX)


@pytest.mark.parametrize("platform", [WINDOWS, DARWIN, LINUX_DESKTOP])
def test_a_desktop_program_is_supported_where_the_machine_has_a_desktop(
    api, monkeypatch, platform
):
    """Grok Build's desktop app and ZCode on every system that reports one;
    Grok Build's files alone name no digest."""
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.device_platform[DEVICE] = {**platform, "has_desktop": True}

    rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"]
    supported = {row["name"]: row["is_supported"] for row in rows}

    assert (supported["grok_build_desktop"], supported["zcode"]) == (True, True)
    checked = {row["name"]: row["is_digest_checked"] for row in rows}
    assert (checked["grok_build_desktop"], checked["zcode"]) == (False, True)
    assert all(checked[name] for name in checked if name != "grok_build_desktop")


def test_a_persons_grok_build_desktop_reads_locked_as_a_persons_podman(
    api, tmp_path, monkeypatch
):
    """A Grok Build installed for the whole Windows machine before the
    module, its details saying ``has_package_mark`` false: one version, the
    one the machine reports, locked, and a version press refused."""
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.device_platform[DEVICE] = {**WINDOWS, "has_desktop": True}
    runtime.agent_sessions.online.add(DEVICE)
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")
    runtime.module_releases.versions = lambda module, platform: [
        {"version": "3.37.1", "is_tested": False, "is_untested": True},
        {"version": "3.36.4", "is_tested": True, "is_untested": False},
    ]
    runtime.device_modules[DEVICE] = {
        "grok_build_desktop": {
            "state": "installed",
            "details": {"version": "3.35.2", "has_package_mark": False},
        }
    }
    runtime.desired_states.set_want(DEVICE, "grok_build_desktop", "installed")

    view = client.get(
        f"{MODULE_PATH}/version",
        params={"device_id": DEVICE, "module": "grok_build_desktop"},
    ).json()
    answer = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": "grok_build_desktop", "version": "3.36.4"},
    )

    assert view["is_locked"] is True
    assert [row["version"] for row in view["versions"]] == ["3.35.2"]
    assert answer.status_code == 409
    assert answer.json()["detail"]["code"] == "version_locked"


@pytest.mark.parametrize("module", ["vs_codium", "openidea"])
def test_a_persons_msi_desktop_program_reads_locked_as_a_persons_podman(
    api, tmp_path, monkeypatch, module
):
    """A VSCodium or an OpenIDEA the person installed from the same msi, its
    details saying ``has_package_mark`` false: one version, the one the
    machine reports, locked, and a version press refused."""
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.device_platform[DEVICE] = {**WINDOWS, "has_desktop": True}
    runtime.agent_sessions.online.add(DEVICE)
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")
    runtime.module_releases.versions = lambda module, platform: [
        {"version": "9.2.0", "is_tested": False, "is_untested": True},
        {"version": "9.1.0", "is_tested": True, "is_untested": False},
    ]
    runtime.device_modules[DEVICE] = {
        module: {
            "state": "installed",
            "details": {"instances": [], "has_package_mark": False},
            "version": "9.0.0",
        }
    }
    runtime.desired_states.set_want(DEVICE, module, "installed")

    view = client.get(
        f"{MODULE_PATH}/version", params={"device_id": DEVICE, "module": module}
    ).json()
    answer = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": module, "version": "9.1.0"},
    )

    assert view["is_locked"] is True
    assert answer.status_code == 409
    assert answer.json()["detail"]["code"] == "version_locked"


@pytest.mark.parametrize(
    ("platform", "identity"),
    [
        (
            {"os": "linux", "family": "debian", "arch": "amd64", "version": "2.36"},
            ("podman", "system", "podman-container-tools/podman"),
        ),
        (
            WINDOWS,
            (
                "podman_machine",
                "hub",
                "podman-container-tools/podman",
            ),
        ),
        (
            {**DARWIN, "arch": "amd64"},
            (
                "podman_machine",
                "hub",
                "podman-container-tools/podman",
            ),
        ),
    ],
)
def test_the_containers_row_carries_the_runner_and_method_of_the_platforms_entry(
    api, monkeypatch, platform, identity
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.device_platform[DEVICE] = platform

    rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()

    row = {entry["name"]: entry for entry in rows["modules"]}["podman"]
    assert (row["runner"], row["method"], row["publisher"]) == identity
    assert "license" not in row and "corresponding_source" not in row
    assert row["is_supported"] is True


def test_a_windows_machine_takes_the_file_share_as_its_own_server(
    api, monkeypatch, tmp_path
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_platform[DEVICE] = WINDOWS

    answer = client.post(
        f"{MODULE_PATH}/start", json={"device_id": DEVICE, "module": "samba"}
    )

    assert answer.status_code == 200
    assert modules_file(tmp_path)["samba"]["want"] == "running"


def test_a_machine_below_the_entry_floor_cannot_run_the_module(api, monkeypatch):
    client, runtime = api
    monkeypatch.setattr(
        device_modules,
        "load_module_manifests",
        lambda: {
            "floored": {
                "title": "Floored",
                "platforms": {
                    "linux-amd64": {
                        **system_entry("floored", ["floored"]),
                        "min_version": "2.28",
                    }
                },
            }
        },
    )
    runtime.agent_sessions.online.add(DEVICE)
    old = {"os": "linux", "family": "rhel", "arch": "amd64", "version": "2.17"}
    new = {**old, "version": "2.34"}

    runtime.device_platform[DEVICE] = old
    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]
    refused = client.post(
        f"{MODULE_PATH}/install", json={"device_id": DEVICE, "module": "floored"}
    )
    runtime.device_platform[DEVICE] = new
    newer = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["is_supported"] is False
    assert refused.json()["detail"]["code"] == "no_platform_build"
    assert newer["is_supported"] is True


# A container module's install at its fourth step, waiting for Containers'
# configure task, as the agent reports it (protocol.md, "The sections").
TASK = {
    "steps": [
        {"name": "wait_module", "params": {"module": "podman"}},
        {"name": "pull", "params": {"image": "app"}},
        {"name": "verify", "params": {}},
        {"name": "render", "params": {}},
        {"name": "start", "params": {}},
    ],
    "index": 4,
    "wait": {"code": "waiting_for_module", "params": {"module": "podman"}},
    "is_running": True,
}


def test_a_row_carries_its_modules_task_as_the_agent_reported_it(api):
    client, runtime = api
    runtime.device_modules[DEVICE] = {
        "fakedesk": {"state": "installing", "task": TASK},
    }

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["task"] == TASK


def test_a_step_that_works_reads_an_empty_wait(api):
    """The agent sends ``{}`` while the step works; the row reads an empty code."""
    client, runtime = api
    runtime.device_modules[DEVICE] = {
        "fakedesk": {
            "state": "running",
            "task": {
                "steps": [{"name": "configure"}, {"name": "start"}],
                "index": 2,
                "wait": {},
                "is_running": False,
            },
        },
    }

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["task"] == {
        "steps": [
            {"name": "configure", "params": {}},
            {"name": "start", "params": {}},
        ],
        "index": 2,
        "wait": {"code": "", "params": {}},
        "is_running": False,
    }


@pytest.mark.parametrize(
    "task", [None, "pull", {"steps": [{"params": {}}], "index": 1}]
)
def test_a_row_with_no_task_or_an_unreadable_one_reads_none(api, task):
    client, runtime = api
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": "running", "task": task}}

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["task"] is None


def test_a_row_carries_the_step_its_kept_failure_failed_at(api):
    client, runtime = api
    step = {"name": "tex", "params": {}, "index": 12, "count": 12}
    runtime.device_modules[DEVICE] = {
        "fakedesk": {"state": "install_failed", "code": "x", "step": step},
    }

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["step"] == step
    assert row["task"] is None


@pytest.mark.parametrize("step", [None, "tex", {"index": 1}])
def test_a_row_with_no_step_or_an_unreadable_one_reads_none(api, step):
    client, runtime = api
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": "failed", "step": step}}

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["step"] is None


def test_the_row_names_the_newest_task_carrying_the_modules_lines(api):
    client, runtime = api
    label = module_task_label(DEVICE, "fakedesk")

    async def two_tasks():
        async def one_line():
            yield "installing\n"

        runtime.tasks.start(label=label, source=one_line())
        newest = runtime.tasks.start(label=label, source=one_line())
        for _ in range(3):
            await asyncio.sleep(0)
        return newest.id

    newest_id = asyncio.run(two_tasks())

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["task_id"] == newest_id


def test_the_list_advises_memory_while_the_container_modules_pass_the_machine(
    api, monkeypatch, demo_container_module
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    demo = json.loads((demo_container_module / "demo.json").read_text())
    (demo_container_module / "demo.json").write_text(
        json.dumps(dict(demo, memory_mib=2600))
    )
    runtime.desired_states.set_want(DEVICE, "demo", "installed")
    runtime.desired_states.write(DEVICE, "podman", {"machine": {"memory_gib": 0}})
    runtime.desired_states.write(
        DEVICE,
        "accounts",
        {"default_account": "lab", "accounts": [{"account": "lab"}]},
    )
    runtime.device_modules[DEVICE] = {
        "podman": {
            "state": "running",
            "details": {
                "machine": {"account": "lab", "is_running": True, "memory_gib": 2}
            },
        }
    }

    runtime.device_platform[DEVICE] = {"os": "windows", "arch": "amd64"}
    windows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()
    runtime.device_platform[DEVICE] = {"os": "linux", "arch": "amd64"}
    linux = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()

    assert windows["memory_need"] == {"need_gib": 3, "memory_gib": 2}
    assert linux["memory_need"] is None


# --- the one door every module block goes through ---


HUB_BOX = "1" * 32
LAPTOP = "2" * 32
OFFLINE = "3" * 32
HUB_MACHINE = "machine-of-the-hub"
MODULE = "samba"
BLOCK_PATH = f"/api/agent/module/{MODULE}"


class SampleView(ModuleDeviceFields):
    users: list = []
    sessions: int = 0


def sample_view(runtime, context) -> SampleView:
    return SampleView(
        **context.fields(),
        users=list(context.config.get("users", [])),
        sessions=len(context.details.get("sessions", [])),
    )


def sample_import(details: dict) -> dict:
    return {"users": [entry["username"] for entry in details.get("sessions", [])]}


@pytest.fixture
def box(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(
        "neutrino_hub.modules.devices.desired_state.UTILS_CONFIG_DIR", tmp_path
    )
    runtime = FakeModuleRuntime(
        devices=[
            managed_device("zed laptop", device_id=LAPTOP),
            managed_device("hub box", device_id=HUB_BOX, machine_id=HUB_MACHINE),
            managed_device("attic", device_id=OFFLINE),
        ],
        online=[HUB_BOX, LAPTOP],
        lan_addresses=["192.168.100.1"],
    )
    runtime.device_address = {
        HUB_BOX: "192.168.100.1",
        LAPTOP: "192.168.100.7",
        OFFLINE: "192.168.100.9",
    }
    runtime.device_platform = {
        key: {"os": "linux", "family": "debian", "arch": "amd64"}
        for key in (HUB_BOX, LAPTOP, OFFLINE)
    }
    FakeDeviceRegistry.runtime = runtime
    monkeypatch.setattr(device_modules, "DeviceRegistry", FakeDeviceRegistry)
    router = device_modules.module_router(
        MODULE,
        view_model=SampleView,
        build_view=sample_view,
        import_config=sample_import,
    )
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime


# --- the per-device read ---


def test_the_device_read_carries_the_shared_fields_beside_the_modules_own(box):
    client, runtime = box
    runtime.desired_states.write(LAPTOP, MODULE, {"users": ["ann"]})
    runtime.report(LAPTOP, MODULE, "running", sessions=[{"username": "ann"}])

    payload = client.get(BLOCK_PATH, params={"device_id": LAPTOP}).json()

    assert payload == {
        "device_id": LAPTOP,
        "host": "192.168.100.7",
        "is_online": True,
        "state": "running",
        "code": "",
        "params": {},
        "task": None,
        "users": ["ann"],
        "sessions": 1,
    }


def test_the_device_read_carries_the_modules_task(box):
    client, runtime = box
    runtime.device_modules[LAPTOP] = {MODULE: {"state": "installing", "task": TASK}}

    payload = client.get(BLOCK_PATH, params={"device_id": LAPTOP}).json()

    assert payload["task"] == TASK


def test_an_offline_device_reads_its_configuration_with_the_flag_down(box):
    client, runtime = box
    runtime.desired_states.write(OFFLINE, MODULE, {"users": ["bob"]})

    payload = client.get(BLOCK_PATH, params={"device_id": OFFLINE}).json()

    assert payload["is_online"] is False
    assert payload["users"] == ["bob"]
    assert payload["sessions"] == 0


def test_a_failure_the_agent_reported_reads_on_the_row(box):
    client, runtime = box
    runtime.device_modules[LAPTOP] = {
        MODULE: {
            "state": "failed",
            "is_active": False,
            "code": "install_failed",
            "params": {"detail": "apt refused"},
            "details": {},
        }
    }

    payload = client.get(BLOCK_PATH, params={"device_id": LAPTOP}).json()

    assert payload["state"] == "failed"
    assert (payload["code"], payload["params"]) == (
        "install_failed",
        {"detail": "apt refused"},
    )


def test_an_unknown_device_is_refused_typed(box):
    client, _ = box

    response = client.get(BLOCK_PATH, params={"device_id": "nonsense"})

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "device_unknown"


# --- the import ---


def test_import_writes_what_the_machine_reports_where_the_hub_holds_nothing(box):
    client, runtime = box
    runtime.report(LAPTOP, MODULE, "installed", sessions=[{"username": "ann"}])

    response = client.post(f"{BLOCK_PATH}/import", json={"device_id": LAPTOP})

    assert response.status_code == 200
    assert response.json()["users"] == ["ann"]
    assert runtime.desired_states.read(LAPTOP, MODULE) == {"users": ["ann"]}
    # Nothing is wanted of the module yet, so nothing is pushed.
    assert runtime.agent_sessions.pushes == []
    assert runtime.published_services.refreshes == 1


def test_import_pushes_where_the_module_is_already_wanted_configured(box):
    client, runtime = box
    runtime.desired_states.set_want(LAPTOP, MODULE, "running")
    runtime.report(LAPTOP, MODULE, "running", sessions=[{"username": "ann"}])

    client.post(f"{BLOCK_PATH}/import", json={"device_id": LAPTOP})

    assert [push[0] for push in runtime.agent_sessions.pushes] == [LAPTOP]


def test_import_refuses_to_overwrite_a_configuration_the_hub_holds(box):
    client, runtime = box
    runtime.desired_states.write(LAPTOP, MODULE, {"users": ["bob"]})
    runtime.report(LAPTOP, MODULE, "running", sessions=[{"username": "ann"}])

    response = client.post(f"{BLOCK_PATH}/import", json={"device_id": LAPTOP})

    assert response.status_code == 409
    assert response.json()["detail"] == {
        "code": "module_configured",
        "params": {"device_id": LAPTOP, "module": MODULE},
    }
    assert runtime.desired_states.read(LAPTOP, MODULE) == {"users": ["bob"]}


def test_import_on_an_offline_device_writes_nothing(box):
    client, runtime = box

    response = client.post(f"{BLOCK_PATH}/import", json={"device_id": OFFLINE})

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "agent_offline"
    assert runtime.desired_states.read(OFFLINE, MODULE) == {}


def test_a_module_that_imports_nothing_has_no_import_route(monkeypatch, tmp_path):
    router = device_modules.module_router(
        MODULE, view_model=SampleView, build_view=sample_view
    )

    assert [route.path for route in router.routes] == [
        f"{BLOCK_PATH}",
        f"{BLOCK_PATH}/apply",
    ]


# --- the helpers the sub-routes share ---


def test_a_configuration_is_checked_on_the_agent_then_stored_then_pushed(box):
    _, runtime = box
    context = device_modules.device_context(runtime, MODULE, LAPTOP)

    device_modules.store_config(runtime, context, {"accounts": []})

    # The agent checks the section the state will carry, not the file.
    assert runtime.agent_sessions.validations == [
        (LAPTOP, MODULE, {"shares": [], "users": [], "passwords": {}})
    ]
    assert runtime.desired_states.read(LAPTOP, MODULE) == {"accounts": []}
    assert [push[0] for push in runtime.agent_sessions.pushes] == [LAPTOP]
    assert context.config == {"accounts": []}
    # What a machine shares is what the published list reads.
    assert runtime.published_services.refreshes == 1


@pytest.mark.parametrize("state", ["installed", "stopped", "failed", "queued"])
def test_a_configuration_stored_on_a_module_with_no_want_writes_none(box, state):
    _, runtime = box
    runtime.report(LAPTOP, MODULE, state)
    context = device_modules.device_context(runtime, MODULE, LAPTOP)

    device_modules.store_config(runtime, context, {"accounts": []})

    assert runtime.desired_states.read(LAPTOP, MODULE) == {"accounts": []}
    assert runtime.desired_states.want_of(LAPTOP, MODULE) == ""


def test_a_running_module_with_no_want_takes_running_ahead_of_the_push(box):
    from neutrino_hub.modules.devices.retry_marks import DeviceRetryMarks

    _, runtime = box
    runtime.report(LAPTOP, MODULE, "running")
    context = device_modules.device_context(runtime, MODULE, LAPTOP)
    wants_at_push = []
    push = runtime.push_desired_state

    def push_noting_the_want(key):
        wants_at_push.append(runtime.desired_states.want_of(key, MODULE))
        push(key)

    runtime.push_desired_state = push_noting_the_want

    device_modules.store_config(runtime, context, {"accounts": []})

    assert runtime.desired_states.read(LAPTOP, MODULE) == {"accounts": []}
    assert wants_at_push == ["running"]
    assert DeviceRetryMarks().marks(LAPTOP) == {}


def test_a_row_is_read_as_it_stands_when_the_configuration_is_stored(box):
    _, runtime = box
    runtime.report(LAPTOP, MODULE, "running")
    context = device_modules.device_context(runtime, MODULE, LAPTOP)
    runtime.report(LAPTOP, MODULE, "stopped")

    device_modules.store_config(runtime, context, {"accounts": []})

    assert runtime.desired_states.want_of(LAPTOP, MODULE) == ""


@pytest.mark.parametrize(
    "state, want",
    [("running", "running"), ("installed", ""), ("stopped", ""), ("failed", "")],
)
def test_an_apply_writes_running_only_on_a_running_module_with_no_want(
    box, state, want
):
    client, runtime = box
    runtime.report(LAPTOP, MODULE, state)

    answer = client.post(f"{BLOCK_PATH}/apply", json={"device_id": LAPTOP})

    assert answer.status_code == 200, answer.text
    assert runtime.desired_states.want_of(LAPTOP, MODULE) == want


def test_an_apply_ends_the_takeover_and_keeps_the_want(box):
    client, runtime = box
    runtime.report(LAPTOP, MODULE, "running")
    runtime.desired_states.set_want(LAPTOP, MODULE, "running", is_taken_over=True)

    answer = client.post(f"{BLOCK_PATH}/apply", json={"device_id": LAPTOP})

    assert answer.status_code == 200, answer.text
    assert runtime.desired_states.modules(LAPTOP)[MODULE] == {
        "want": "running",
        "is_settled": False,
        "version": "",
    }


def test_a_configuration_stored_ends_the_takeover_ahead_of_the_push(box):
    _, runtime = box
    runtime.report(LAPTOP, MODULE, "stopped")
    runtime.desired_states.set_want(LAPTOP, MODULE, "stopped", is_taken_over=True)
    context = device_modules.device_context(runtime, MODULE, LAPTOP)
    marks_at_push = []
    push = runtime.push_desired_state

    def push_noting_the_mark(key):
        marks_at_push.append(runtime.desired_states.modules(key)[MODULE])
        push(key)

    runtime.push_desired_state = push_noting_the_mark

    device_modules.store_config(runtime, context, {"accounts": []})

    assert marks_at_push == [{"want": "stopped", "is_settled": False, "version": ""}]


@pytest.mark.parametrize("want", ["installed", "stopped", "absent"])
def test_an_apply_on_a_running_module_leaves_the_want_it_has(box, want):
    client, runtime = box
    runtime.report(LAPTOP, MODULE, "running")
    runtime.desired_states.set_want(LAPTOP, MODULE, want)

    client.post(f"{BLOCK_PATH}/apply", json={"device_id": LAPTOP})

    assert runtime.desired_states.want_of(LAPTOP, MODULE) == want


@pytest.mark.parametrize("want", ["installed", "stopped", "running"])
def test_a_configuration_stored_leaves_the_want_as_it_is(box, want):
    _, runtime = box
    runtime.report(LAPTOP, MODULE, "installed")
    runtime.desired_states.set_want(LAPTOP, MODULE, want)
    context = device_modules.device_context(runtime, MODULE, LAPTOP)

    device_modules.store_config(runtime, context, {"accounts": []})

    assert runtime.desired_states.want_of(LAPTOP, MODULE) == want


def test_a_configuration_the_agent_refuses_is_neither_stored_nor_pushed(box):
    _, runtime = box
    runtime.agent_sessions.verdict = {
        "is_valid": False,
        "code": "share_name_reserved",
        "params": {"name": "global"},
    }
    context = device_modules.device_context(runtime, MODULE, LAPTOP)

    with pytest.raises(device_modules.HTTPException) as refused:
        device_modules.store_config(runtime, context, {"users": ["ann"]})

    assert refused.value.status_code == 400
    assert refused.value.detail == {
        "code": "share_name_reserved",
        "params": {"name": "global"},
    }
    assert runtime.desired_states.read(LAPTOP, MODULE) == {}
    assert runtime.agent_sessions.pushes == []
    assert runtime.published_services.refreshes == 0


def test_an_offline_device_cannot_be_edited(box):
    _, runtime = box
    context = device_modules.device_context(runtime, MODULE, OFFLINE)

    with pytest.raises(device_modules.HTTPException) as refused:
        device_modules.store_config(runtime, context, {"users": []})

    assert refused.value.status_code == 409
    assert refused.value.detail == {
        "code": "agent_offline",
        "params": {"device_id": OFFLINE},
    }
    assert runtime.agent_sessions.validations == []


def test_a_verb_runs_on_the_agent_under_the_modules_name_to_its_close(box):
    _, runtime = box
    runtime.agent_sessions.outcome = {
        "exit_code": 0,
        "code": "",
        "params": {},
        "output": "ok\n",
    }
    context = device_modules.device_context(runtime, MODULE, LAPTOP)

    info = device_modules.run_command(runtime, context, "set_password", {"name": "ann"})

    assert runtime.agent_sessions.commands == [
        (LAPTOP, MODULE, "set_password", {"name": "ann"})
    ]
    assert info["output"] == "ok\n"


def test_a_verb_the_agent_fails_is_answered_with_its_code(box):
    _, runtime = box
    runtime.agent_sessions.outcome = {
        "exit_code": 1,
        "code": "user_unknown",
        "params": {"user": "ghost"},
        "output": "",
    }
    context = device_modules.device_context(runtime, MODULE, LAPTOP)

    with pytest.raises(device_modules.HTTPException) as refused:
        device_modules.run_command(runtime, context, "set_password", {})

    assert refused.value.status_code == 502
    assert refused.value.detail == {"code": "user_unknown", "params": {"user": "ghost"}}


def test_a_failed_verb_with_only_output_names_it_in_the_detail(box):
    _, runtime = box
    runtime.agent_sessions.outcome = {
        "exit_code": 2,
        "code": "",
        "params": {},
        "output": "zpool: no\n",
    }
    context = device_modules.device_context(runtime, MODULE, LAPTOP)

    with pytest.raises(device_modules.HTTPException) as refused:
        device_modules.run_command(runtime, context, "op", {})

    assert refused.value.detail == {
        "code": "command_failed",
        "params": {"detail": "zpool: no"},
    }


def test_a_verb_on_an_offline_device_is_refused_before_it_is_sent(box):
    _, runtime = box
    context = device_modules.device_context(runtime, MODULE, OFFLINE)

    with pytest.raises(device_modules.HTTPException) as refused:
        device_modules.run_command(runtime, context, "set_password", {})

    assert refused.value.status_code == 409
    assert runtime.agent_sessions.commands == []


def test_apply_pushes_the_state_again(box):
    client, runtime = box

    response = client.post(f"{BLOCK_PATH}/apply", json={"device_id": LAPTOP})

    assert response.json() == {"is_applied": True, "changes": [], "failures": []}
    assert [push[0] for push in runtime.agent_sessions.pushes] == [LAPTOP]
    assert (
        client.post(f"{BLOCK_PATH}/apply", json={"device_id": OFFLINE}).status_code
        == 409
    )


@pytest.mark.parametrize(
    ("state", "is_marked"),
    [("installed", True), ("stopped", True), ("failed", True), ("running", False)],
)
def test_apply_marks_a_module_whose_state_is_not_its_want(box, state, is_marked):
    from neutrino_hub.modules.devices.retry_marks import DeviceRetryMarks

    client, runtime = box
    runtime.desired_states.set_want(LAPTOP, MODULE, "running")
    runtime.report(LAPTOP, MODULE, state)

    client.post(f"{BLOCK_PATH}/apply", json={"device_id": LAPTOP})

    assert (MODULE in DeviceRetryMarks().marks(LAPTOP)) is is_marked


# --- a press on a failed module tries again ---


def retry_marks() -> dict:
    from neutrino_hub.modules.devices.retry_marks import DeviceRetryMarks

    return DeviceRetryMarks().marks(DEVICE)


@pytest.mark.parametrize("state", ["failed", "install_failed"])
@pytest.mark.parametrize("press", ["install", "start", "stop", "uninstall"])
def test_a_press_on_a_failed_module_puts_a_fresh_retry_mark(api, press, state):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_modules[DEVICE] = {
        "fakedesk": {"state": state, "code": "download_failed", "params": {}}
    }

    client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "fakedesk"}
    )
    first = retry_marks()
    client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "fakedesk"}
    )
    second = retry_marks()

    assert set(first) == {"fakedesk"}
    assert first["fakedesk"] != second["fakedesk"]
    assert len(runtime.agent_sessions.pushes) == 2


@pytest.mark.parametrize(
    ("press", "state"),
    [
        ("install", "installed"),
        ("start", "running"),
        ("stop", "stopped"),
        ("uninstall", "absent"),
        ("install", "installing"),
        ("start", "queued"),
        ("start", "unsupported"),
        ("install", "unknown"),
    ],
)
def test_a_press_on_a_module_that_reads_its_want_or_moves_puts_no_mark(
    api, press, state
):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": state}}

    client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "fakedesk"}
    )

    assert retry_marks() == {}


@pytest.mark.parametrize(
    ("press", "state"),
    [
        ("start", "installed"),
        ("start", "stopped"),
        ("start", "absent"),
        ("stop", "running"),
        ("install", "absent"),
        ("uninstall", "installed"),
    ],
)
def test_a_press_on_a_module_whose_state_is_not_its_want_puts_a_mark(api, press, state):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": state}}

    client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "fakedesk"}
    )

    assert set(retry_marks()) == {"fakedesk"}


def test_a_press_writes_its_want_and_its_mark_in_one_hold_of_the_lock(api, monkeypatch):
    from neutrino_hub.modules.devices.retry_marks import DeviceRetryMarks
    from neutrino_hub.utils.json_file import CONFIG_WRITE_LOCK

    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": "running"}}
    marked = DeviceRetryMarks.mark
    taken_elsewhere: list = []

    def mark(self, device_id, name):
        def try_take():
            if CONFIG_WRITE_LOCK.acquire(timeout=0.1):
                CONFIG_WRITE_LOCK.release()
                taken_elsewhere.append(True)
            else:
                taken_elsewhere.append(False)

        other = threading.Thread(target=try_take)
        other.start()
        other.join()
        return marked(self, device_id, name)

    monkeypatch.setattr(DeviceRetryMarks, "mark", mark)

    client.post(f"{MODULE_PATH}/stop", json={"device_id": DEVICE, "module": "fakedesk"})

    assert taken_elsewhere == [False]
    assert modules_file_want(runtime) == "stopped"


def modules_file_want(runtime) -> str:
    return runtime.desired_states.want_of(DEVICE, "fakedesk")


def test_start_again_on_a_module_left_installed_under_running_asks_again(api):
    """The want is already running and the machine reads installed: the
    want alone would change nothing in the state, the mark does."""
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running")
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": "installed"}}

    client.post(
        f"{MODULE_PATH}/start", json={"device_id": DEVICE, "module": "fakedesk"}
    )
    first = retry_marks()
    client.post(
        f"{MODULE_PATH}/start", json={"device_id": DEVICE, "module": "fakedesk"}
    )

    assert set(first) == {"fakedesk"}
    assert retry_marks()["fakedesk"] != first["fakedesk"]
    assert len(runtime.agent_sessions.pushes) == 2


# --- the two modules the agent carries ---


@pytest.mark.parametrize("name", ["terminal", "remote_desktop"])
def test_a_module_the_agent_carries_is_a_row_on_every_system_with_its_want(
    api, monkeypatch, name
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    for platform in (WINDOWS, DARWIN, {"os": "linux", "family": "arch"}):
        runtime.device_platform[DEVICE] = platform
        rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()
        row = {entry["name"]: entry for entry in rows["modules"]}[name]
        assert (row["method"], row["runner"], row["is_supported"]) == (
            "agent",
            name,
            True,
        )
    assert row["want"] == ("running" if name == "terminal" else "stopped")


@pytest.mark.parametrize("press", ["install", "start", "stop", "uninstall"])
@pytest.mark.parametrize("name", ["terminal", "remote_desktop"])
def test_no_press_applies_to_a_module_the_agent_carries(
    api, monkeypatch, tmp_path, press, name
):
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)

    refused = client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": name}
    )

    assert refused.status_code == 400
    assert refused.json()["detail"] == {
        "code": "module_not_optional",
        "params": {"name": name},
    }
    assert modules_file(tmp_path) == {}


# --- container modules depend on Containers alone ---


@pytest.fixture
def containers_api(api, monkeypatch, demo_container_module):
    """The page over the shipped manifests and the test-only container module."""
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_platform[DEVICE] = {
        "os": "linux",
        "family": "debian",
        "arch": "amd64",
        "version": "2.36",
    }
    return client, runtime


@pytest.mark.parametrize(
    "press, want", [("install", "installed"), ("start", "running")]
)
def test_a_container_module_s_install_or_start_wants_containers_running_first(
    containers_api, tmp_path, press, want
):
    client, runtime = containers_api
    runtime.device_modules[DEVICE] = {"podman": {"state": "stopped"}}

    answer = client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "demo"}
    )

    assert answer.status_code == 200
    assert modules_file(tmp_path) == {
        "podman": {"want": "running", "is_settled": False, "version": ""},
        "demo": {"want": want, "is_settled": False, "version": ""},
    }
    # The report leaves demo out, so it reads absent and its press marks it.
    assert set(retry_marks()) == {"podman", "demo"}
    assert len(runtime.agent_sessions.pushes) == 1


def test_a_version_press_on_a_container_module_with_no_want_starts_neither_module(
    containers_api, tmp_path, monkeypatch
):
    client, runtime = containers_api
    monkeypatch.setattr(device_modules, "is_locked", lambda manifest, entry: False)
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")
    runtime.device_modules[DEVICE] = {
        "podman": {"state": "stopped"},
        "demo": {"state": "installed"},
    }

    answer = client.post(
        f"{MODULE_PATH}/version/set",
        json={"device_id": DEVICE, "module": "demo", "version": ""},
    )

    assert answer.status_code == 200
    assert modules_file(tmp_path) == {
        "demo": {"want": "installed", "is_settled": False, "version": ""},
    }


@pytest.mark.parametrize("press", ["install", "start"])
def test_a_container_module_s_press_ends_the_takeover_of_containers(
    containers_api, tmp_path, press
):
    client, runtime = containers_api
    runtime.desired_states.set_want(DEVICE, "podman", "running", is_taken_over=True)
    runtime.device_modules[DEVICE] = {"podman": {"state": "running"}}

    answer = client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "demo"}
    )

    assert answer.status_code == 200
    assert modules_file(tmp_path)["podman"] == {
        "want": "running",
        "is_settled": False,
        "version": "",
    }
    assert "podman" not in retry_marks()


def test_a_stop_of_a_failed_containers_wanted_running_writes_stopped_and_a_retry(
    containers_api, tmp_path
):
    client, runtime = containers_api
    runtime.desired_states.set_want(DEVICE, "podman", "running")
    runtime.device_modules[DEVICE] = {"podman": {"state": "failed", "code": "x"}}

    answer = client.post(
        f"{MODULE_PATH}/stop", json={"device_id": DEVICE, "module": "podman"}
    )

    assert answer.status_code == 200
    assert modules_file(tmp_path)["podman"]["want"] == "stopped"
    assert "podman" in retry_marks()
    assert len(runtime.agent_sessions.pushes) == 1


def test_containers_already_wanted_running_is_left_as_it_is(containers_api, tmp_path):
    client, runtime = containers_api
    runtime.desired_states.set_want(DEVICE, "podman", "running")
    runtime.device_modules[DEVICE] = {"podman": {"state": "running"}}

    client.post(f"{MODULE_PATH}/install", json={"device_id": DEVICE, "module": "demo"})

    assert modules_file(tmp_path)["podman"] == {
        "want": "running",
        "is_settled": False,
        "version": "",
    }
    assert "podman" not in retry_marks()


@pytest.mark.parametrize("state", ["failed", "install_failed"])
@pytest.mark.parametrize("press", ["install", "start"])
def test_a_press_retries_a_failed_containers_already_wanted_running(
    containers_api, tmp_path, press, state
):
    client, runtime = containers_api
    runtime.desired_states.set_want(DEVICE, "podman", "running")
    runtime.device_modules[DEVICE] = {
        "podman": {"state": state},
        "demo": {"state": "install_failed", "code": "module_needed"},
    }

    client.post(f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "demo"})

    assert modules_file(tmp_path)["podman"]["want"] == "running"
    assert set(retry_marks()) == {"podman", "demo"}
    assert len(runtime.agent_sessions.pushes) == 1


def test_stopping_a_container_module_leaves_containers_as_it_is(
    containers_api, tmp_path
):
    client, _runtime = containers_api

    client.post(f"{MODULE_PATH}/stop", json={"device_id": DEVICE, "module": "demo"})

    assert "podman" not in modules_file(tmp_path)


def test_containers_cannot_be_uninstalled_while_a_container_module_is_installed(
    containers_api, tmp_path
):
    client, runtime = containers_api
    runtime.desired_states.set_want(DEVICE, "podman", "running")
    runtime.desired_states.set_want(DEVICE, "demo", "stopped")

    refused = client.post(
        f"{MODULE_PATH}/uninstall", json={"device_id": DEVICE, "module": "podman"}
    )
    runtime.desired_states.set_want(DEVICE, "demo", "absent")
    taken = client.post(
        f"{MODULE_PATH}/uninstall", json={"device_id": DEVICE, "module": "podman"}
    )

    assert refused.status_code == 409
    assert refused.json()["detail"] == {
        "code": "module_in_use",
        "params": {"modules": ["demo"]},
    }
    assert taken.status_code == 200
    assert modules_file(tmp_path)["podman"]["want"] == "absent"


TRANSIT_STATES = ["installing", "queued"]


@pytest.mark.parametrize("state", TRANSIT_STATES)
def test_a_cancel_writes_want_absent_on_a_row_in_transit(api, tmp_path, state):
    """A first install's Cancel is the press of Uninstall, with no retry mark."""
    client, runtime = api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running")
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": state, "task": TASK}}

    answer = client.post(
        f"{MODULE_PATH}/uninstall", json={"device_id": DEVICE, "module": "fakedesk"}
    )

    assert answer.status_code == 200
    row = answer.json()["modules"][0]
    assert (row["want"], row["state"]) == ("absent", state)
    assert row["task"] == TASK
    assert modules_file(tmp_path)["fakedesk"]["want"] == "absent"
    assert retry_marks() == {}
    assert [push[0] for push in runtime.agent_sessions.pushes] == [DEVICE]


@pytest.mark.parametrize("state", TRANSIT_STATES)
def test_a_cancel_of_a_module_another_module_waits_on_is_refused(
    containers_api, tmp_path, state
):
    client, runtime = containers_api
    runtime.desired_states.set_want(DEVICE, "podman", "running")
    runtime.desired_states.set_want(DEVICE, "demo", "installed")
    runtime.device_modules[DEVICE] = {"podman": {"state": state, "task": TASK}}

    refused = client.post(
        f"{MODULE_PATH}/uninstall", json={"device_id": DEVICE, "module": "podman"}
    )

    assert refused.status_code == 409
    assert refused.json()["detail"] == {
        "code": "module_in_use",
        "params": {"modules": ["demo"]},
    }
    assert modules_file(tmp_path)["podman"]["want"] == "running"
    assert runtime.agent_sessions.pushes == []


def test_a_cancel_of_a_container_module_leaves_containers_wanted(
    containers_api, tmp_path
):
    client, runtime = containers_api
    runtime.desired_states.set_want(DEVICE, "podman", "running")
    runtime.desired_states.set_want(DEVICE, "demo", "installed")
    runtime.device_modules[DEVICE] = {
        "podman": {"state": "running"},
        "demo": {"state": "installing", "task": TASK},
    }

    answer = client.post(
        f"{MODULE_PATH}/uninstall", json={"device_id": DEVICE, "module": "demo"}
    )

    assert answer.status_code == 200
    assert modules_file(tmp_path)["demo"]["want"] == "absent"
    assert modules_file(tmp_path)["podman"]["want"] == "running"


def test_a_module_s_rows_name_the_modules_its_entry_requires(containers_api):
    client, runtime = containers_api

    rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"]
    catalog = client.get(f"{MODULE_PATH}/catalog", params={"device_id": DEVICE}).json()[
        "modules"
    ]

    by_name = {row["name"]: row for row in rows}
    assert by_name["demo"]["requires"] == ["podman"]
    assert by_name["hermes_webui"]["requires"] == ["podman"]
    assert by_name["samba"]["requires"] == []
    cards = {card["name"]: card for card in catalog}
    assert cards["ayakaleaf"]["requires"] == ["podman"]
    assert cards["ayakaleaf"]["is_supported"] is True


def test_the_catalog_s_cards_carry_no_is_available(containers_api):
    client, runtime = containers_api

    catalog = client.get(f"{MODULE_PATH}/catalog", params={"device_id": DEVICE}).json()

    assert catalog["modules"] != []
    assert [card["name"] for card in catalog["modules"] if "is_available" in card] == []


def test_the_catalog_sends_a_card_only_for_a_module_with_a_manifest(api, monkeypatch):
    client, runtime = api
    monkeypatch.setattr(
        device_modules,
        "read_module_catalog",
        lambda: {
            "categories": ["ai_editor"],
            "modules": [
                {"name": "fakedesk", "category": "ai_editor"},
                {"name": "unbuilt", "category": "ai_editor"},
            ],
        },
    )

    catalog = client.get(f"{MODULE_PATH}/catalog", params={"device_id": DEVICE}).json()

    assert [card["name"] for card in catalog["modules"]] == ["fakedesk"]


def test_a_module_whose_required_module_has_no_entry_cannot_run(containers_api):
    """Containers has no entry for a Linux whose agent reports no family,
    and Hermes WebUI's one ``linux`` entry resolves there."""
    client, runtime = containers_api
    runtime.device_platform[DEVICE] = {"os": "linux", "family": "", "arch": "amd64"}

    rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"]
    catalog = client.get(f"{MODULE_PATH}/catalog", params={"device_id": DEVICE}).json()[
        "modules"
    ]
    refused = client.post(
        f"{MODULE_PATH}/install", json={"device_id": DEVICE, "module": "hermes_webui"}
    )

    assert {row["name"]: row for row in rows}["hermes_webui"]["is_supported"] is False
    assert {card["name"]: card for card in catalog}["hermes_webui"][
        "is_supported"
    ] is False
    assert refused.status_code == 409
    assert refused.json()["detail"] == {
        "code": "no_platform_build",
        "params": {"module": "podman"},
    }


def test_a_container_module_s_start_writes_its_wants_and_its_file_in_one_hold(
    containers_api, monkeypatch
):
    """The gateway is handed the minted key after the hold, since it can
    wait seconds for the gateway's reload."""
    from neutrino_hub.utils.json_file import CONFIG_WRITE_LOCK

    client, runtime = containers_api
    runtime.device_modules[DEVICE] = {"podman": {"state": "stopped"}}
    store = runtime.desired_states
    held_at: list = []

    def is_held_here() -> bool:
        taken: list = []

        def try_take():
            if CONFIG_WRITE_LOCK.acquire(timeout=0.1):
                CONFIG_WRITE_LOCK.release()
                taken.append(True)
            else:
                taken.append(False)

        other = threading.Thread(target=try_take)
        other.start()
        other.join()
        return not taken[0]

    set_want = store.set_want

    def recorded_set_want(key, module, want):
        held_at.append((f"want {module}", is_held_here()))
        set_want(key, module, want)

    def recorded_config(held, key):
        held_at.append(("file", is_held_here()))
        held.write(key, "hermes_webui", {"secret": "s"})

    def recorded_mint(held, key, module, name):
        held_at.append(("key", is_held_here()))
        held.write(key, module, {**held.read(key, module), "gateway_key": "k"})
        return "material"

    def recorded_apply(new_key=None):
        held_at.append((f"apply {new_key}", is_held_here()))

    monkeypatch.setattr(store, "set_want", recorded_set_want)
    monkeypatch.setattr(device_modules.hermes_webui, "ensure_config", recorded_config)
    monkeypatch.setattr(device_modules, "mint_module_key", recorded_mint)
    monkeypatch.setattr(device_modules, "apply_keys", recorded_apply)

    answer = client.post(
        f"{MODULE_PATH}/start", json={"device_id": DEVICE, "module": "hermes_webui"}
    )

    assert answer.status_code == 200
    assert held_at == [
        ("want podman", True),
        ("file", True),
        ("key", True),
        ("want hermes_webui", True),
        ("apply material", False),
    ]


@pytest.mark.parametrize("want", ["running", "stopped", "installed"])
def test_an_installed_container_module_a_new_agent_s_report_leaves_out_reads_unknown(
    containers_api, want
):
    """An agent that just started reports before it read the module's row."""
    client, runtime = containers_api
    runtime.desired_states.set_want(DEVICE, "demo", want)
    runtime.device_modules[DEVICE] = {"podman": {"state": "running"}}

    rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"]

    assert {row["name"]: row["state"] for row in rows}["demo"] == "unknown"


def test_a_container_module_a_report_leaves_out_reads_absent(containers_api):
    """The agent has a runner for a container module only once a state names it."""
    client, runtime = containers_api
    runtime.device_modules[DEVICE] = {"podman": {"state": "running"}}

    rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"]

    by_name = {row["name"]: row for row in rows}
    assert by_name["demo"]["state"] == "absent"
    assert by_name["hermes_webui"]["state"] == "absent"
    assert by_name["samba"]["state"] == "unknown"


def test_a_container_module_reads_unknown_until_the_device_reports(containers_api):
    client, _runtime = containers_api

    rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"]

    assert {row["name"]: row["state"] for row in rows}["demo"] == "unknown"


@pytest.mark.parametrize("module", ["siyuan", "dsh"])
def test_a_keyed_programs_uninstall_voids_its_keys_and_its_install_settles_them(
    api, monkeypatch, module
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_platform[DEVICE] = WINDOWS
    called: list = []
    monkeypatch.setattr(
        device_modules,
        "revoke_instance_keys",
        lambda store, key, module: called.append(("revoke", key, module)),
    )
    monkeypatch.setattr(
        device_modules,
        "settle_instance_keys",
        lambda store, key, module, name: called.append(("settle", key, module)),
    )

    for press in ("install", "uninstall"):
        answer = client.post(
            f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": module}
        )
        assert answer.status_code == 200, press

    assert called == [("settle", DEVICE, module), ("revoke", DEVICE, module)]


# --- a command line program: no Start or Stop, and its two chips ---

LINUX = {"os": "linux", "family": "debian", "arch": "amd64"}
WINDOWS = {"os": "windows", "family": "", "arch": "amd64", "version": "26100"}


@pytest.fixture
def shipped(api, monkeypatch):
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_platform[DEVICE] = dict(LINUX)
    return client, runtime


def test_dsh_lists_its_versions_from_0_3_0_and_a_candidate_before_the_run_greys(
    shipped, tmp_path
):
    """DeepSeek Harness follows its npm feed; 0.3.0-rc.1 is older than a run of
    0.3.0-rc.4, which the dotted number alone does not tell."""
    client, runtime = shipped
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")
    runtime.module_releases.replace(
        {
            "dsh": {
                "linux-amd64": [
                    {"version": "0.3.0-rc.4", "artifacts": {"dsh": {"digest": "a"}}},
                    {"version": "0.3.0-rc.1", "artifacts": {"dsh": {"digest": "b"}}},
                ]
            }
        }
    )
    runtime.device_modules[DEVICE] = {
        "dsh": {"state": "running", "details": {"version": "0.3.0-rc.4"}}
    }

    view = client.get(
        f"{MODULE_PATH}/version", params={"device_id": DEVICE, "module": "dsh"}
    ).json()

    assert view["is_locked"] is False
    assert view["tested"] == "0.3.0-rc.4"
    assert [(row["version"], row["is_older_than_run"]) for row in view["versions"]] == [
        ("0.3.0-rc.4", False),
        ("0.3.0-rc.1", True),
    ]


@pytest.mark.parametrize(
    "module",
    ["claude_code", "codex", "opencode", "copilot_cli", "gemini_cli", "pi", "agy"],
)
def test_install_writes_running_on_a_command_line_program(shipped, tmp_path, module):
    client, runtime = shipped

    answer = client.post(
        f"{MODULE_PATH}/install", json={"device_id": DEVICE, "module": module}
    )

    assert answer.status_code == 200, answer.text
    assert modules_file(tmp_path) == {
        module: {"want": "running", "is_settled": False, "version": ""}
    }
    assert [push[0] for push in runtime.agent_sessions.pushes] == [DEVICE]


@pytest.mark.parametrize("press", ["start", "stop"])
@pytest.mark.parametrize(
    "module",
    ["claude_code", "codex", "opencode", "copilot_cli", "gemini_cli", "pi", "agy"],
)
def test_start_and_stop_are_refused_on_a_command_line_program(
    shipped, tmp_path, press, module
):
    client, runtime = shipped

    refused = client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": module}
    )

    assert refused.status_code == 400
    assert refused.json()["detail"] == {
        "code": "module_not_service",
        "params": {"module": module},
    }
    assert modules_file(tmp_path) == {}
    assert runtime.agent_sessions.pushes == []


def rows_by_name(client) -> dict:
    rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"]
    return {row["name"]: row for row in rows}


@pytest.mark.parametrize(
    "platform, sources",
    [
        (
            LINUX,
            {
                "terminal": "agent",
                "ssh_server": "agent",
                "remote_desktop": "agent",
                "samba": "system",
                "gitea": "upstream",
                "ollama": "upstream",
                "comfyui": "upstream",
                "vscode": "upstream",
                "vs_codium": "upstream",
                "code_server": "upstream",
                "cloudcli": "upstream",
                "codeg": "upstream",
                "dsh": "upstream",
                "kimi_code": "upstream",
                "claude_code": "upstream",
                "codex": "upstream",
                "opencode": "upstream",
                "grok_build": "upstream",
                "minimax_code": "upstream",
                "codebuddy_code": "upstream",
                "qoder_cli": "upstream",
                "copilot_cli": "upstream",
                "gemini_cli": "upstream",
                "pi": "upstream",
                "agy": "upstream",
                "grok_build_desktop": "upstream",
                "zcode": "upstream",
                "openidea": "upstream",
                "siyuan": "upstream",
                "podman": "system",
                "hermes_webui": "container",
                "ayakaleaf": "container",
                "astrbot": "container",
            },
        ),
        (
            WINDOWS,
            {
                "terminal": "agent",
                "ssh_server": "agent",
                "remote_desktop": "agent",
                "samba": "system",
                "gitea": "upstream",
                "ollama": "upstream",
                "comfyui": "upstream",
                "vscode": "upstream",
                "vs_codium": "upstream",
                "code_server": "",
                "cloudcli": "upstream",
                "codeg": "upstream",
                "dsh": "upstream",
                "kimi_code": "upstream",
                "claude_code": "upstream",
                "codex": "upstream",
                "opencode": "upstream",
                "grok_build": "upstream",
                "minimax_code": "upstream",
                "codebuddy_code": "upstream",
                "qoder_cli": "upstream",
                "copilot_cli": "upstream",
                "gemini_cli": "upstream",
                "pi": "upstream",
                "agy": "upstream",
                "grok_build_desktop": "upstream",
                "zcode": "upstream",
                "openidea": "upstream",
                "siyuan": "upstream",
                "podman": "upstream",
                "hermes_webui": "container",
                "ayakaleaf": "container",
                "astrbot": "container",
            },
        ),
    ],
)
def test_each_row_reads_its_source_from_its_method_and_its_kind_from_the_table(
    shipped, platform, sources
):
    client, runtime = shipped
    runtime.device_platform[DEVICE] = dict(platform)

    rows = rows_by_name(client)

    assert {name: row["source"] for name, row in rows.items()} == sources
    assert {name: row["kind"] for name, row in rows.items()} == {
        name: module_row(name).kind_chip for name in sources
    }


@pytest.mark.parametrize(
    "state, has_module_copy",
    [
        ("running", False),
        ("installed", False),
        ("failed", False),
        ("running", True),
        ("absent", False),
        ("installing", False),
    ],
)
def test_a_command_line_program_reads_upstream_in_every_state(
    shipped, state, has_module_copy
):
    client, runtime = shipped
    runtime.device_modules[DEVICE] = {
        "codex": {
            "state": state,
            "details": {"has_module_copy": has_module_copy, "accounts": []},
        }
    }

    assert rows_by_name(client)["codex"]["source"] == "upstream"


# --- the machine's default account ---


def with_default(runtime, *names: str) -> None:
    """Make the first name the device's default account, every name available."""
    runtime.desired_states.write(
        DEVICE,
        "accounts",
        {
            "default_account": names[0],
            "accounts": [{"account": name} for name in names],
        },
    )


@pytest.mark.parametrize("press", ["install", "start"])
def test_install_and_start_enable_the_default_first_under_the_lock(
    shipped, monkeypatch, tmp_path, press
):
    from neutrino_hub.utils.json_file import CONFIG_WRITE_LOCK
    from tests.conftest import unlock_vault

    unlock_vault(monkeypatch, tmp_path)
    client, runtime = shipped
    with_default(runtime, "lab", "ann")
    store = runtime.desired_states
    store.set_enabled_accounts(DEVICE, "vs_codium", ["ann"])
    held_at: list = []
    enable_default = store.enable_default

    def recorded(key, module):
        held_at.append(CONFIG_WRITE_LOCK._is_owned())
        return enable_default(key, module)

    monkeypatch.setattr(store, "enable_default", recorded)

    answer = client.post(
        f"{MODULE_PATH}/{press}", json={"device_id": DEVICE, "module": "vs_codium"}
    )

    assert answer.status_code == 200, answer.text
    assert held_at == [True]
    assert store.enabled_accounts(DEVICE, "vs_codium") == ["lab", "ann"]
    assert store.account_secret(DEVICE, "vs_codium", "lab", "secret_sealed")
    assert store.want_of(DEVICE, "vs_codium") in ("installed", "running")


def test_a_module_that_serves_no_accounts_enables_none(shipped, monkeypatch):
    client, runtime = shipped
    with_default(runtime, "lab")
    called: list = []
    monkeypatch.setattr(
        runtime.desired_states,
        "enable_default",
        lambda key, module: called.append(module),
    )

    answer = client.post(
        f"{MODULE_PATH}/install", json={"device_id": DEVICE, "module": "gitea"}
    )

    assert answer.status_code == 200, answer.text
    assert called == []


def test_the_file_shares_install_reads_the_defaults_folder_first(shipped, tmp_path):
    client, runtime = shipped
    with_default(runtime, "lab")
    runtime.account_details = lambda key: {"lab": {"home": "/home/lab"}}
    runtime.agent_sessions.outcomes["folder"] = {
        "exit_code": 1,
        "code": "share_path_link",
        "params": {"path": "/home/lab"},
    }

    answer = client.post(
        f"{MODULE_PATH}/install", json={"device_id": DEVICE, "module": "samba"}
    )

    assert answer.status_code == 400
    assert answer.json()["detail"] == {
        "code": "share_path_link",
        "params": {"name": "lab", "path": "/home/lab"},
    }
    assert runtime.agent_sessions.commands == [
        (DEVICE, "samba", "folder", {"path": "/home/lab"})
    ]
    assert modules_file(tmp_path) == {}
    assert runtime.agent_sessions.pushes == []


@pytest.mark.parametrize(
    "path, body",
    [
        ("install", {"module": "gitea"}),
        ("start", {"module": "gitea"}),
        ("stop", {"module": "gitea"}),
        ("uninstall", {"module": "gitea"}),
        ("version/set", {"module": "gitea", "version": ""}),
        ("gitea/apply", {}),
    ],
)
def test_every_write_on_a_machine_with_no_default_is_refused(
    shipped, monkeypatch, tmp_path, path, body
):
    from neutrino_hub.web import dependencies
    from tests.web.device_api_box import BoxRegistry

    client, runtime = shipped
    monkeypatch.setattr(dependencies, "DeviceRegistry", BoxRegistry)
    client.app.include_router(
        device_modules.module_router(
            "gitea", view_model=ModuleDeviceFields, build_view=lambda r, c: None
        )
    )

    answer = client.post(f"{MODULE_PATH}/{path}", json={"device_id": DEVICE, **body})
    read = client.get(MODULE_PATH, params={"device_id": DEVICE})

    assert answer.status_code == 409
    assert answer.json()["detail"] == {"code": "default_account_missing", "params": {}}
    assert read.status_code == 200
    assert modules_file(tmp_path) == {}
    assert runtime.agent_sessions.pushes == []


def test_a_write_on_a_machine_with_its_default_passes_the_check(
    shipped, monkeypatch, tmp_path
):
    from neutrino_hub.web import dependencies
    from tests.web.device_api_box import BoxRegistry

    client, runtime = shipped
    monkeypatch.setattr(dependencies, "DeviceRegistry", BoxRegistry)
    with_default(runtime, "lab")

    answer = client.post(
        f"{MODULE_PATH}/install", json={"device_id": DEVICE, "module": "gitea"}
    )

    assert answer.status_code == 200, answer.text


def test_every_write_of_the_machine_page_but_the_account_routes_checks_the_default():
    from neutrino_hub.web.app import API_ROUTERS
    from neutrino_hub.web.dependencies import require_default_account

    checked, unchecked = [], []
    for router in API_ROUTERS:
        for route in router.routes:
            if "POST" not in getattr(route, "methods", set()):
                continue
            calls = {dependant.call for dependant in route.dependant.dependencies}
            is_checked = require_default_account in calls
            (checked if is_checked else unchecked).append(route.path)
    agent_writes = [
        path for path in checked + unchecked if path.startswith(MODULE_PATH)
    ]

    assert len(agent_writes) > 30
    assert f"{MODULE_PATH}/account/add" in unchecked
    assert all(
        path in checked
        for path in agent_writes
        if not path.startswith(f"{MODULE_PATH}/account/")
    )
    assert all(
        path in unchecked
        for path in agent_writes
        if path.startswith(f"{MODULE_PATH}/account/")
    )
    assert "/api/hub/device/remote_desktop/password/set" in checked
    assert "/api/hub/device/desktop/seat_password/reset" in checked
    assert not [
        path
        for path in checked
        if not path.startswith(MODULE_PATH)
        and path
        not in (
            "/api/hub/device/remote_desktop/password/set",
            "/api/hub/device/desktop/seat_password/reset",
        )
    ]


# --- components, capabilities and a module no longer supported ---


def components_manifest(*, is_obsolete: bool = False) -> dict:
    """Fakedesk as a module of two components: a page and a desktop program."""
    manifest = device_box_manifest()
    manifest["components"] = {
        "web": {
            "title": {"en": "Web service", "zh-CN": "网页服务"},
            "capabilities": ["network_app"],
        },
        "desktop": {
            "title": {"en": "Desktop app", "zh-CN": "桌面版"},
            "capabilities": ["desktop"],
            "desktop": {"name": "FakeDesk", "programs": {"linux": "desktop/fakedesk"}},
        },
    }
    params = manifest["platforms"]["linux-debian"]["install"]["params"]
    params["verify"] = {"web": "fakedesk --version", "desktop": "fakedesk-ui -v"}
    if is_obsolete:
        manifest["is_obsolete"] = True
    return manifest


def with_components(runtime, monkeypatch, *, has_desktop=True, is_obsolete=False):
    manifest = components_manifest(is_obsolete=is_obsolete)
    monkeypatch.setattr(
        device_modules, "load_module_manifests", lambda: {"fakedesk": manifest}
    )
    runtime.device_platform[DEVICE] = {
        "os": "linux",
        "family": "debian",
        "arch": "amd64",
        "has_desktop": has_desktop,
    }
    runtime.agent_sessions.online.add(DEVICE)


def fakedesk_row(client) -> dict:
    rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"]
    return {row["name"]: row for row in rows}["fakedesk"]


def test_a_row_lists_its_components_every_one_chosen_while_none_is_stored(
    api, monkeypatch
):
    client, runtime = api
    with_components(runtime, monkeypatch)

    row = fakedesk_row(client)

    assert row["capabilities"] == ["network_app", "desktop"]
    assert [
        (item["id"], item["is_supported"], item["is_chosen"])
        for item in row["components"]
    ] == [("web", True, True), ("desktop", True, True)]
    assert row["components"][1]["title"]["zh-CN"] == "桌面版"
    assert row["is_obsolete"] is False


def test_a_desktop_component_reads_unsupported_on_a_machine_with_no_desktop(
    api, monkeypatch
):
    client, runtime = api
    with_components(runtime, monkeypatch, has_desktop=False)

    row = fakedesk_row(client)

    assert [
        (item["id"], item["is_supported"], item["is_chosen"])
        for item in row["components"]
    ] == [("web", True, True), ("desktop", False, False)]
    assert row["is_supported"] is True


def test_a_module_of_one_component_lists_none_and_reads_its_table_s_capabilities(
    api, monkeypatch
):
    client, runtime = api
    monkeypatch.setattr(device_modules, "load_module_manifests", shipped_manifests)

    rows = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"]
    by_name = {row["name"]: row for row in rows}

    assert by_name["codex"]["components"] == []
    assert by_name["codex"]["capabilities"] == ["cli"]
    assert by_name["kimi_code"]["capabilities"] == ["cli", "network_app"]
    assert by_name["gitea"]["capabilities"] == ["network_app"]
    assert by_name["samba"]["capabilities"] == []


def test_a_component_press_writes_the_choice_in_the_manifest_s_order_and_pushes(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    with_components(runtime, monkeypatch)
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running")

    answer = client.post(
        f"{MODULE_PATH}/component/set",
        json={"device_id": DEVICE, "module": "fakedesk", "components": ["web"]},
    )

    assert answer.status_code == 200
    assert modules_file(tmp_path)["fakedesk"]["components"] == ["web"]
    assert modules_file(tmp_path)["fakedesk"]["want"] == "running"
    assert len(runtime.agent_sessions.pushes) == 1
    row = {row["name"]: row for row in answer.json()["modules"]}["fakedesk"]
    assert [item["is_chosen"] for item in row["components"]] == [True, False]

    client.post(
        f"{MODULE_PATH}/component/set",
        json={
            "device_id": DEVICE,
            "module": "fakedesk",
            "components": ["desktop", "web"],
        },
    )
    assert modules_file(tmp_path)["fakedesk"]["components"] == ["web", "desktop"]


def test_a_later_press_keeps_the_chosen_components(api, tmp_path, monkeypatch):
    client, runtime = api
    with_components(runtime, monkeypatch)
    runtime.desired_states.set_components(DEVICE, "fakedesk", ["desktop"])

    runtime.desired_states.set_want(DEVICE, "fakedesk", "running")
    runtime.desired_states.set_version(DEVICE, "fakedesk", "1.1")

    assert modules_file(tmp_path)["fakedesk"]["components"] == ["desktop"]


@pytest.mark.parametrize(
    "components, has_desktop, code, params",
    [
        ([], True, "components_empty", {}),
        (["tray"], True, "component_unknown", {"component": "tray"}),
        (["desktop"], False, "component_unsupported", {"component": "desktop"}),
    ],
)
def test_a_component_press_outside_the_machine_s_components_is_refused(
    api, tmp_path, monkeypatch, components, has_desktop, code, params
):
    client, runtime = api
    with_components(runtime, monkeypatch, has_desktop=has_desktop)

    answer = client.post(
        f"{MODULE_PATH}/component/set",
        json={"device_id": DEVICE, "module": "fakedesk", "components": components},
    )

    assert answer.status_code == 400
    assert answer.json()["detail"] == {"code": code, "params": params}
    assert "fakedesk" not in modules_file(tmp_path)
    assert runtime.agent_sessions.pushes == []


def test_an_obsolete_module_reads_obsolete_and_takes_no_install(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    with_components(runtime, monkeypatch, is_obsolete=True)

    assert fakedesk_row(client)["is_obsolete"] is True
    for path, body in (
        ("install", {}),
        ("start", {}),
        ("version/set", {"version": ""}),
        ("version/auto_update/set", {"is_auto_update": True}),
        ("component/set", {"components": ["web"]}),
    ):
        answer = client.post(
            f"{MODULE_PATH}/{path}",
            json={"device_id": DEVICE, "module": "fakedesk", **body},
        )
        assert answer.status_code == 409, path
        assert answer.json()["detail"] == {
            "code": "module_obsolete",
            "params": {"module": "fakedesk"},
        }
    assert modules_file(tmp_path) == {}


def test_an_obsolete_module_installed_starts_stops_and_uninstalls(
    api, tmp_path, monkeypatch
):
    client, runtime = api
    with_components(runtime, monkeypatch, is_obsolete=True)
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": "stopped"}}

    for path, want in (("start", "running"), ("stop", "stopped")):
        answer = client.post(
            f"{MODULE_PATH}/{path}", json={"device_id": DEVICE, "module": "fakedesk"}
        )
        assert answer.status_code == 200, path
        assert modules_file(tmp_path)["fakedesk"]["want"] == want
    answer = client.post(
        f"{MODULE_PATH}/uninstall", json={"device_id": DEVICE, "module": "fakedesk"}
    )
    assert answer.status_code == 200
    assert modules_file(tmp_path)["fakedesk"]["want"] == "absent"


def test_an_obsolete_module_s_versions_read_locked(api, tmp_path, monkeypatch):
    client, runtime = api
    with_components(runtime, monkeypatch, is_obsolete=True)
    runtime.module_releases = ModuleReleaseStore(path=tmp_path / "releases.json")

    view = client.get(
        f"{MODULE_PATH}/version", params={"device_id": DEVICE, "module": "fakedesk"}
    ).json()

    assert view["is_locked"] is True


def fakedesk_catalog(client, monkeypatch) -> list:
    monkeypatch.setattr(
        device_modules,
        "read_module_catalog",
        lambda: {"categories": ["ai_editor"], "modules": [{"name": "fakedesk"}]},
    )
    return client.get(f"{MODULE_PATH}/catalog", params={"device_id": DEVICE}).json()[
        "modules"
    ]


def test_the_catalog_carries_each_module_s_capabilities_and_obsolete_flag(
    api, monkeypatch
):
    client, runtime = api
    with_components(runtime, monkeypatch, is_obsolete=True)
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": "stopped"}}

    rows = fakedesk_catalog(client, monkeypatch)

    assert rows[0]["capabilities"] == ["network_app", "desktop"]
    assert rows[0]["is_obsolete"] is True
    assert rows[0]["is_shown"] is True


@pytest.mark.parametrize("state", ["absent", ""])
def test_an_obsolete_module_the_machine_lacks_has_no_card_and_no_row(
    api, monkeypatch, state
):
    from tests.web.device_api_box import BoxRegistry

    client, runtime = api
    with_components(runtime, monkeypatch, is_obsolete=True)
    if state:
        runtime.device_modules[DEVICE] = {"fakedesk": {"state": state}}
        BoxRegistry.device.shown_modules = ["fakedesk"]

    assert fakedesk_catalog(client, monkeypatch) == []
    assert fakedesk_row(client)["is_shown"] is False


def test_an_obsolete_module_s_checked_card_keeps_its_row_while_its_state_is_unknown(
    api, monkeypatch
):
    from tests.web.device_api_box import BoxRegistry

    client, runtime = api
    with_components(runtime, monkeypatch, is_obsolete=True)
    BoxRegistry.device.shown_modules = ["fakedesk"]

    assert fakedesk_row(client)["is_shown"] is True
    assert [row["name"] for row in fakedesk_catalog(client, monkeypatch)] == [
        "fakedesk"
    ]


def test_a_supported_module_the_machine_lacks_keeps_its_card(api, monkeypatch):
    client, runtime = api
    with_components(runtime, monkeypatch)
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": "absent"}}

    rows = fakedesk_catalog(client, monkeypatch)

    assert [row["name"] for row in rows] == ["fakedesk"]
    assert rows[0]["is_shown"] is False


# --- a person's conflicting copy, and the data an uninstall deletes ---

CONFLICT = {"name": "FakeDesk", "version": "0.3.14", "source": "script"}
DATA_PATHS = [
    {
        "id": "data",
        "kind": "data",
        "path": "/var/lib/neutrino/agent/fakedesk_data",
        "account": "",
        "size_bytes": 4096,
    },
    {
        "id": "account:ann",
        "kind": "account_data",
        "path": "/home/ann/.local/share/neutrino/agent/fakedesk",
        "account": "ann",
        "size_bytes": None,
    },
]


def reporting(runtime, **row) -> None:
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": "running", **row}}


def conflict_marks() -> dict:
    return {
        name: mark for name, mark in retry_marks().items() if name.endswith("/conflict")
    }


def test_a_row_carries_the_conflict_and_the_data_paths_as_text(api):
    client, runtime = api
    reporting(
        runtime,
        conflict={**CONFLICT, "version": 3, "extra": "x"},
        data_paths=[
            *DATA_PATHS,
            {"kind": "data", "path": "/no/id"},
            "loose",
            {"id": "models", "kind": "data", "path": "/m", "size_bytes": -1},
        ],
    )

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["conflict"] == {"name": "FakeDesk", "version": "3", "source": "script"}
    assert row["data_paths"] == [
        *DATA_PATHS,
        {
            "id": "models",
            "kind": "data",
            "path": "/m",
            "account": "",
            "size_bytes": None,
        },
    ]


@pytest.mark.parametrize("held", [None, {}, {"version": "1"}, "FakeDesk"])
def test_a_row_without_a_named_copy_reads_no_conflict(api, held):
    client, runtime = api
    reporting(runtime, conflict=held)

    row = client.get(MODULE_PATH, params={"device_id": DEVICE}).json()["modules"][0]

    assert row["conflict"] is None
    assert row["data_paths"] == []


@pytest.mark.parametrize(
    "path, body",
    [
        ("install", {}),
        ("start", {}),
        ("stop", {}),
        ("uninstall", {}),
        ("version/set", {"version": ""}),
        ("version/auto_update/set", {"is_auto_update": True}),
    ],
)
def test_every_press_is_refused_while_a_conflict_stands(api, tmp_path, path, body):
    client, runtime = api
    reporting(runtime, conflict=CONFLICT)

    refused = client.post(
        f"{MODULE_PATH}/{path}",
        json={"device_id": DEVICE, "module": "fakedesk", **body},
    )

    assert refused.status_code == 409
    assert refused.json()["detail"] == {
        "code": "module_conflict",
        "params": {"module": "fakedesk"},
    }
    assert modules_file(tmp_path) == {}
    assert runtime.agent_sessions.pushes == []


def test_the_removal_names_the_module_absent_and_puts_a_fresh_mark(api, tmp_path):
    client, runtime = api
    reporting(runtime, state="absent", conflict=CONFLICT)

    answer = client.post(
        f"{MODULE_PATH}/conflict/remove",
        json={"device_id": DEVICE, "module": "fakedesk"},
    )
    first = conflict_marks()
    client.post(
        f"{MODULE_PATH}/conflict/remove",
        json={"device_id": DEVICE, "module": "fakedesk"},
    )
    second = conflict_marks()

    assert answer.status_code == 200, answer.text
    assert answer.json()["modules"][0]["conflict"] == CONFLICT
    assert modules_file(tmp_path) == {
        "fakedesk": {"want": "absent", "is_settled": False, "version": ""}
    }
    assert set(first) == {"fakedesk/conflict"}
    assert first != second
    assert "fakedesk" not in retry_marks()
    assert [push[0] for push in runtime.agent_sessions.pushes] == [DEVICE, DEVICE]


def test_the_removal_keeps_the_want_the_module_has(api, tmp_path):
    client, runtime = api
    reporting(runtime, state="absent", conflict=CONFLICT)
    runtime.desired_states.set_want(DEVICE, "fakedesk", "running", is_taken_over=True)

    client.post(
        f"{MODULE_PATH}/conflict/remove",
        json={"device_id": DEVICE, "module": "fakedesk"},
    )

    assert modules_file(tmp_path) == {
        "fakedesk": {"want": "running", "is_settled": False, "version": ""}
    }


def test_a_removal_with_no_conflict_reported_writes_nothing(api, tmp_path):
    client, runtime = api
    reporting(runtime)

    answer = client.post(
        f"{MODULE_PATH}/conflict/remove",
        json={"device_id": DEVICE, "module": "fakedesk"},
    )

    assert answer.status_code == 200
    assert modules_file(tmp_path) == {}
    assert conflict_marks() == {}
    assert runtime.agent_sessions.pushes == []


def test_a_removal_on_an_offline_machine_is_refused(api, tmp_path):
    client, runtime = api
    runtime.device_modules[DEVICE] = {"fakedesk": {"conflict": CONFLICT}}

    refused = client.post(
        f"{MODULE_PATH}/conflict/remove",
        json={"device_id": DEVICE, "module": "fakedesk"},
    )

    assert refused.status_code == 409
    assert refused.json()["detail"]["code"] == "agent_offline"
    assert conflict_marks() == {}


def test_an_uninstall_keeps_the_ids_it_deletes_beside_its_want(api, tmp_path):
    client, runtime = api
    reporting(runtime, data_paths=DATA_PATHS)

    answer = client.post(
        f"{MODULE_PATH}/uninstall",
        json={"device_id": DEVICE, "module": "fakedesk", "delete": ["data"]},
    )
    desired, _ = runtime.desired_states.compose(DEVICE, LINUX)

    assert answer.status_code == 200, answer.text
    assert modules_file(tmp_path)["fakedesk"]["delete"] == ["data"]
    assert desired["modules"]["fakedesk"]["delete"] == ["data"]


def test_an_uninstall_naming_no_ids_keeps_every_path(api, tmp_path):
    client, runtime = api
    reporting(runtime, data_paths=DATA_PATHS)
    client.post(
        f"{MODULE_PATH}/uninstall",
        json={"device_id": DEVICE, "module": "fakedesk", "delete": ["data"]},
    )

    client.post(
        f"{MODULE_PATH}/uninstall", json={"device_id": DEVICE, "module": "fakedesk"}
    )

    assert "delete" not in modules_file(tmp_path)["fakedesk"]


def test_an_uninstall_naming_an_id_the_row_lacks_is_refused(api, tmp_path):
    client, runtime = api
    reporting(runtime, data_paths=DATA_PATHS)

    refused = client.post(
        f"{MODULE_PATH}/uninstall",
        json={"device_id": DEVICE, "module": "fakedesk", "delete": ["data", "/etc"]},
    )

    assert refused.status_code == 400
    assert refused.json()["detail"] == {
        "code": "module_data_unknown",
        "params": {"id": "/etc"},
    }
    assert modules_file(tmp_path) == {}
    assert runtime.agent_sessions.pushes == []
