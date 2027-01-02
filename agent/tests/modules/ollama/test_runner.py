"""The Ollama runner: install from bytes, a person's conflicting copy, apply, details, data.

What these pin: the runner's own check finds the module's program alone,
whatever a person installed; the Linux ``tar_zst`` lands under ``ollama/``
through the system's ``zstd``; the server's account is a step of its own
before ``configure`` taking ``system_accounts``, none on Windows; a
configure that runs the server waits until ``/api/version`` answers and fails
``apply_failed`` when it never does; a person's copy is the row's
``conflict`` with its source and version, the person's server answering
names the version where nothing else does, and its removal goes through
the applier and fails ``conflict_remove_failed`` while the copy stands; the
port is the first free one from 11434 up, kept in a root-only record, the
server's own while it runs; the details name the version, and as ``engine``
the port and the chat models while the module's own server answers; the data paths are the data
directory and its models apart, and the account on every system.
"""

import io
import json
import os
import sys
import tarfile

import pytest

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.ollama import runner as runner_module
from neutrino_agent.modules.ollama.runner import (
    OllamaModuleRunner,
    version_in,
)
from neutrino_agent.modules.shared import data_paths as data_paths_module
from neutrino_agent.modules.shared import unpacked_tree
from neutrino_agent.modules.shared.base import ModuleStep
from neutrino_agent.platforms.base import AgentPlatform


class RecordingPlatform(AgentPlatform):
    def __init__(self, root, os_name="linux"):
        self.root = str(root)
        self.os_name = os_name
        self.labelled: list = []

    def agent_var_dir(self) -> str:
        return self.root

    def label_programs(self, path):
        self.labelled.append(path)

    def open_to_accounts(self, directory):
        os.chmod(directory, 0o755)


class FakeApplier:
    """An applier of one system, recording what the runner asks."""

    def __init__(self, root, *, account="neutrino_ollama"):
        self.program_path = os.path.join(str(root), "ollama", "ollama", "bin", "ollama")
        self.data_dir = os.path.join(str(root), "ollama_data")
        self.account = account
        self.copy: dict = {}
        self.is_copy_left = False
        self.has_own_account = True
        self.calls: list = []
        self.ports: list = []
        self.is_running = False

    def person_copy(self):
        return dict(self.copy)

    def copy_source(self, copy):
        return copy.get("source", "script")

    def remove_person_copy(self, copy, *, log=print):
        self.calls.append(("remove_person_copy", dict(copy)))
        if not self.is_copy_left:
            self.copy = {}

    def has_account(self):
        return self.has_own_account

    def remove_account(self):
        self.calls.append("remove_account")
        self.has_own_account = False

    def ensure_account(self, *, log=None):
        self.calls.append("ensure_account")
        return False

    def apply(self, *, port, environment=None, is_started=True):
        self.calls.append(("apply", is_started))
        self.ports.append(port)
        self.environment = dict(environment or {})
        if is_started:
            self.is_running = True
        return "started" if is_started else "written"

    def stop(self):
        self.calls.append("stop")
        self.is_running = False

    def is_active(self):
        return self.is_running

    def uninstall(self):
        self.calls.append("uninstall")
        return ""

    def journal_units(self):
        return ["neutrino_ollama.service"]

    def output_path(self):
        return ""


class FakeModels:
    """The server's model list, its asks recorded."""

    def __init__(self, held=()):
        self.held = held
        self.asks: list = []

    def models(self, port, setting):
        self.asks.append((port, setting))
        return None if self.held is None else list(self.held)


def _runner(
    tmp_path,
    applier,
    *,
    os_name="linux",
    answers=None,
    clock=None,
    taken=(),
    models=None,
):
    platform = RecordingPlatform(tmp_path, os_name)
    answers = answers if answers is not None else {"version": None}
    ticks = clock if clock is not None else iter(range(0, 10**6))
    return OllamaModuleRunner(
        platform=platform,
        log=lambda line: None,
        applier=applier,
        read_version=lambda port: answers["version"],
        is_listening=lambda port: answers["version"] is not None,
        is_free=lambda port: port not in taken,
        models=models if models is not None else FakeModels(),
        clock=lambda: next(ticks),
        sleep=lambda seconds: None,
    )


def _place_program(applier):
    os.makedirs(os.path.dirname(applier.program_path), exist_ok=True)
    with open(applier.program_path, "w", encoding="utf-8") as stream:
        stream.write("#!/bin/sh\necho 'ollama version is 0.40.16'\n")
    os.chmod(applier.program_path, 0o755)


def _step(name):
    return ModuleStep(name=name, run=lambda context: None)


def test_the_own_check_finds_the_module_s_program_alone(tmp_path):
    applier = FakeApplier(tmp_path)
    runner = _runner(tmp_path, applier)
    applier.copy = {"program": "/usr/local/bin/ollama", "version": "0.3.14"}
    assert runner.verify({}) is False
    _place_program(applier)
    assert runner.verify({}) is True


@pytest.mark.parametrize(
    "copy, answer, conflict",
    [
        ({}, None, {}),
        (
            {"package": "ollama", "version": "0.5.7", "source": "package"},
            "0.9.0",
            {"name": "Ollama", "version": "0.5.7", "source": "package"},
        ),
        (
            {"version": "", "source": "script"},
            "0.3.14",
            {"name": "Ollama", "version": "0.3.14", "source": "script"},
        ),
        (
            {"version": "0.6.1", "source": "app"},
            None,
            {"name": "Ollama", "version": "0.6.1", "source": "app"},
        ),
    ],
)
def test_a_person_s_copy_is_the_row_s_conflict(tmp_path, copy, answer, conflict):
    applier = FakeApplier(tmp_path)
    applier.copy = dict(copy)
    runner = _runner(tmp_path, applier, answers={"version": answer})

    assert runner.conflict() == conflict


def test_the_conflict_is_removed_through_the_applier(tmp_path):
    applier = FakeApplier(tmp_path)
    applier.copy = {"version": "0.3.14", "source": "script"}
    runner = _runner(tmp_path, applier)

    runner.remove_conflict()

    assert applier.calls == [
        ("remove_person_copy", {"version": "0.3.14", "source": "script"})
    ]
    assert runner.conflict() == {}


def test_a_copy_that_stands_after_its_removal_fails_the_step(tmp_path):
    applier = FakeApplier(tmp_path)
    applier.copy = {"version": "0.3.14", "source": "script"}
    applier.is_copy_left = True
    runner = _runner(tmp_path, applier)

    with pytest.raises(ModuleApplyError) as failed:
        runner.remove_conflict()

    assert failed.value.code == "conflict_remove_failed"
    assert failed.value.params == {"detail": "the copy is still there"}


class FakeAccounts:
    """The account database, holding the module's account alone."""

    def __init__(self, home):
        self.home = home
        self.deleted: list = []

    def getpwnam(self, name):
        if name != "neutrino_ollama" or "neutrino_ollama" in self.deleted:
            raise KeyError(name)
        return type("Entry", (), {"pw_dir": self.home})()

    def getpwall(self):
        return []


@pytest.fixture
def accounts(tmp_path, monkeypatch):
    held = FakeAccounts(str(tmp_path / "ollama_data"))
    monkeypatch.setattr(data_paths_module, "pwd", held)

    def delete(os_name, account, run=None):
        held.deleted.append(account)

    monkeypatch.setattr(data_paths_module, "delete_service_account", delete)
    return held


def test_the_data_paths_are_the_directory_its_models_and_the_account(
    tmp_path, accounts
):
    applier = FakeApplier(tmp_path)
    runner = _runner(tmp_path, applier)
    os.makedirs(os.path.join(applier.data_dir, "models", "blobs"))

    paths = runner.data_paths()

    assert [(path["id"], path["kind"]) for path in paths] == [
        ("data", "data"),
        ("models", "data"),
        ("service_account:neutrino_ollama", "service_account"),
    ]
    assert paths[1]["path"] == os.path.join(applier.data_dir, "models")
    assert (paths[2]["account"], paths[2]["path"]) == (
        "neutrino_ollama",
        applier.data_dir,
    )


def test_the_windows_account_is_a_data_path_while_it_stands(tmp_path):
    applier = FakeApplier(tmp_path)
    runner = _runner(tmp_path, applier, os_name="windows")

    assert runner.service_accounts() == [("neutrino_ollama", "")]
    runner.remove_service_account("neutrino_ollama")
    assert applier.calls == ["remove_account"]
    assert runner.service_accounts() == []


def test_the_data_directory_s_entry_keeps_the_models_left_unchecked(tmp_path, accounts):
    applier = FakeApplier(tmp_path)
    runner = _runner(tmp_path, applier)
    models = os.path.join(applier.data_dir, "models", "blobs")
    os.makedirs(models)
    with open(os.path.join(models, "sha256-1"), "w") as stream:
        stream.write("model")
    with open(os.path.join(applier.data_dir, "ollama.log"), "w") as stream:
        stream.write("log")
    held = {path["id"]: path for path in runner.data_paths()}

    runner.remove_data([held["data"], held["service_account:neutrino_ollama"]])

    assert os.path.isfile(os.path.join(models, "sha256-1"))
    assert not os.path.exists(os.path.join(applier.data_dir, "ollama.log"))
    assert accounts.deleted == ["neutrino_ollama"]

    runner.remove_data([held["models"]])

    assert not os.path.exists(os.path.join(applier.data_dir, "models"))


@pytest.mark.skipif(os.geteuid() == 0, reason="root deletes a locked folder's files")
@pytest.mark.parametrize("os_name", ["linux", "darwin"])
def test_a_refused_file_leaves_the_rest_deleted_and_is_named(
    tmp_path, accounts, os_name
):
    applier = FakeApplier(tmp_path)
    runner = _runner(tmp_path, applier, os_name=os_name)
    lines: list = []
    runner._log = lines.append
    locked = os.path.join(applier.data_dir, "Library", "Mail")
    os.makedirs(locked)
    with open(os.path.join(locked, "kept"), "w") as stream:
        stream.write("x")
    with open(os.path.join(applier.data_dir, "ollama.log"), "w") as stream:
        stream.write("log")
    os.chmod(locked, 0o500)
    held = {path["id"]: path for path in runner.data_paths()}
    try:
        if os_name == "linux":
            with pytest.raises(OSError, match="kept"):
                runner.remove_data(
                    [held["data"], held["service_account:neutrino_ollama"]]
                )
        else:
            runner.remove_data([held["data"], held["service_account:neutrino_ollama"]])
            assert any("macOS keeps" in line and "kept" in line for line in lines)
    finally:
        os.chmod(locked, 0o700)

    assert not os.path.exists(os.path.join(applier.data_dir, "ollama.log"))
    assert accounts.deleted == ["neutrino_ollama"]


def test_the_linux_archive_lands_under_ollama_through_zstd(tmp_path, monkeypatch):
    tar_path = tmp_path / "plain.tar"
    with tarfile.open(tar_path, "w") as archive:
        for name, data in (("bin/ollama", b"program"), ("lib/ollama/x.so", b"lib")):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o755
            archive.addfile(info, io.BytesIO(data))
    copy = "import shutil, sys; shutil.copyfileobj(open(sys.argv[1], 'rb'), sys.stdout.buffer)"
    monkeypatch.setattr(unpacked_tree, "ZSTD_COMMAND", (sys.executable, "-c", copy))
    state = tmp_path / "state"
    applier = FakeApplier(state)
    runner = _runner(state, applier)
    artifact = {"name": "ollama", "kind": "tar_zst", "directory": "ollama"}
    runner.install_artifact({}, artifact, str(tar_path))
    program = state / "ollama" / "ollama" / "bin" / "ollama"
    assert program.read_bytes() == b"program"
    assert (state / "ollama" / "ollama" / "lib" / "ollama" / "x.so").exists()
    assert not os.stat(program).st_mode & 0o222
    assert runner._platform.labelled == [str(state / "ollama" / "ollama")]


def test_a_failing_zstd_fails_the_install(tmp_path, monkeypatch):
    fail = "import sys; sys.stderr.write('bad magic'); sys.exit(1)"
    monkeypatch.setattr(unpacked_tree, "ZSTD_COMMAND", (sys.executable, "-c", fail))
    applier = FakeApplier(tmp_path)
    runner = _runner(tmp_path, applier)
    archive = tmp_path / "x.tar.zst"
    archive.write_bytes(b"")
    with pytest.raises(ModuleApplyError) as failed:
        runner.install_artifact(
            {},
            {"name": "ollama", "kind": "tar_zst", "directory": "ollama"},
            str(archive),
        )
    assert failed.value.code == "install_failed"


def test_the_account_comes_before_configure_and_takes_system_accounts(tmp_path):
    applier = FakeApplier(tmp_path)
    runner = _runner(tmp_path, applier)
    steps = runner.configure_steps({}, "running", [_step("configure"), _step("start")])
    assert [step.name for step in steps] == ["account", "configure", "start"]
    assert steps[0].params == {"account": "neutrino_ollama"}
    assert runner.step_locks("account") == (("system_accounts", "alone"),)
    assert runner.step_locks("uninstall") == (("system_accounts", "alone"),)
    assert runner.step_locks("configure") == ()

    windows = FakeApplier(tmp_path / "w", account="")
    runner = _runner(tmp_path / "w", windows, os_name="windows")
    steps = runner.configure_steps({}, "running", [_step("configure"), _step("start")])
    assert [step.name for step in steps] == ["configure", "start"]


def test_a_stopped_configure_writes_the_service_and_starts_nothing(tmp_path):
    applier = FakeApplier(tmp_path)
    runner = _runner(tmp_path, applier)
    steps = runner.configure_steps({}, "stopped", [_step("configure"), _step("stop")])
    steps[1].run(None)
    assert applier.calls == [("apply", False)]


def test_a_configure_waits_for_the_server_and_fails_when_it_never_answers(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        runner_module, "units_journal", lambda units, lines: ["Error: listen tcp"]
    )
    applier = FakeApplier(tmp_path)
    answers = {"version": None}
    runner = _runner(
        tmp_path, applier, answers=answers, clock=iter(range(0, 10**6, 10))
    )
    with pytest.raises(ModuleApplyError) as failed:
        runner.apply({})
    assert failed.value.code == "apply_failed"
    assert failed.value.params["detail"] == (
        "ollama did not answer on 127.0.0.1:11434: Error: listen tcp"
    )

    answers["version"] = "0.40.16"
    runner.apply({})
    assert applier.calls[-1] == ("apply", True)


def test_the_module_s_own_uninstall_goes_through_its_applier(tmp_path):
    applier = FakeApplier(tmp_path)
    _place_program(applier)
    runner = _runner(tmp_path, applier)
    runner.uninstall({})
    assert applier.calls == ["uninstall"]


def test_the_port_is_the_first_free_one_from_11434_up_and_is_kept(tmp_path):
    applier = FakeApplier(tmp_path)
    answers = {"version": "0.40.21"}
    taken = {11434, 11435}
    runner = _runner(tmp_path, applier, answers=answers, taken=taken)

    runner.apply({})
    # Its own server holds the port it runs on.
    taken.add(11436)
    runner.apply({})
    applier.is_running = False
    taken.clear()
    runner.apply_stopped({})

    assert applier.ports == [11436, 11436, 11436]
    record = tmp_path / "ollama" / "ollama.json"
    assert json.loads(record.read_text())["port"] == 11436
    assert record.stat().st_mode & 0o777 == 0o600

    # A kept port another program took is given up at the next start.
    taken.add(11436)
    runner.apply({})
    assert applier.ports[-1] == 11434


def test_a_server_of_an_earlier_version_keeps_11434(tmp_path):
    applier = FakeApplier(tmp_path)
    applier.is_running = True
    runner = _runner(tmp_path, applier, answers={"version": "0.40.21"}, taken={11434})

    runner.apply({})

    assert applier.ports == [11434]


def test_the_engine_is_reported_while_the_module_s_own_server_answers(tmp_path):
    applier = FakeApplier(tmp_path)
    answers = {"version": "0.40.21"}
    held = [
        {
            "name": "qwen2.5:7b",
            "setting_context_length": 8192,
            "trained_context_length": 32768,
        }
    ]
    models = FakeModels(held)
    runner = _runner(tmp_path, applier, answers=answers, models=models)

    def details():
        runner.is_active()
        return runner.details({})

    # A person's Ollama answers on the port, and the module's service does
    # not run.
    runner.take_config({"context_length": 8192})
    assert "engine" not in details()

    applier.is_running = True
    assert details()["engine"] == {"port": 11434, "models": held}
    assert models.asks == [(11434, 8192)]

    # Before the first read, and once the port is silent.
    models.held = None
    assert "engine" not in details()
    models.held = held
    answers["version"] = None
    assert "engine" not in details()


def test_no_engine_is_reported_before_the_state_names_the_settings(tmp_path):
    applier = FakeApplier(tmp_path)
    applier.is_running = True
    runner = _runner(tmp_path, applier, answers={"version": "0.40.21"})

    assert runner.is_active() is True
    assert "engine" not in runner.details({})


def test_the_details_name_the_version(tmp_path, monkeypatch):
    applier = FakeApplier(tmp_path)
    answers = {"version": None}
    runner = _runner(tmp_path, applier, answers=answers)
    _place_program(applier)
    seen = {}

    def version(command, **kwargs):
        seen["env"] = kwargs["env"]
        return type(
            "Result",
            (),
            {"stdout": "Warning: client version is 0.40.16\n", "stderr": ""},
        )()

    monkeypatch.setattr(runner_module, "run_program", version)
    assert runner.details({}) == {"version": "0.40.16"}
    assert seen["env"]["OLLAMA_MODELS"] == os.path.join(
        str(tmp_path), "ollama_data", "models"
    )
    answers["version"] = "0.40.17"
    applier.is_running = True
    assert runner.is_active() is True
    assert runner.details({})["version"] == "0.40.17"


def test_a_program_version_that_reads_as_none_is_read_again(tmp_path, monkeypatch):
    applier = FakeApplier(tmp_path)
    runner = _runner(tmp_path, applier)
    _place_program(applier)
    printed = ["Error: busy\n", "ollama version is 0.40.16\n"]
    calls: list = []

    def version(command, **kwargs):
        calls.append(list(command))
        return type("Result", (), {"stdout": printed.pop(0), "stderr": ""})()

    monkeypatch.setattr(runner_module, "run_program", version)

    assert runner.details({})["version"] == ""
    assert runner.details({})["version"] == "0.40.16"
    assert runner.details({})["version"] == "0.40.16"
    assert len(calls) == 2


def test_version_in_reads_both_lines():
    assert version_in("ollama version is 0.40.16\n") == "0.40.16"
    assert (
        version_in("Warning: could not connect\nWarning: client version is 0.40.16")
        == "0.40.16"
    )
    assert version_in("nothing") == ""


def test_a_report_asks_the_server_s_version_at_most_every_ten_minutes(tmp_path):
    asked = []
    clock = {"now": 0.0}
    applier = FakeApplier(tmp_path)
    _place_program(applier)
    runner = OllamaModuleRunner(
        platform=RecordingPlatform(tmp_path),
        log=lambda line: None,
        applier=applier,
        read_version=lambda port: asked.append(1) or "0.40.16",
        is_listening=lambda port: True,
        models=FakeModels(),
        clock=lambda: clock["now"],
        sleep=lambda seconds: None,
    )
    applier.is_running = True
    runner.is_active()
    for _turn in range(5):
        assert runner.details({})["version"] == "0.40.16"
    assert len(asked) == 1
    clock["now"] = 601.0
    runner.details({})
    assert len(asked) == 2


def test_the_verify_runs_with_the_module_s_models_folder(tmp_path):
    """Ollama's --version stops at a missing HOME unless OLLAMA_MODELS names its folder."""
    runner = _runner(tmp_path, FakeApplier(tmp_path))
    assert runner.verify_environment() == {
        "OLLAMA_MODELS": os.path.join(str(tmp_path), "ollama_data", "models")
    }


def test_the_settings_are_checked_and_reach_the_module_s_own_service(tmp_path):
    applier = FakeApplier(tmp_path)
    runner = _runner(tmp_path, applier, answers={"version": "0.40.16"})
    with pytest.raises(ModuleApplyError) as refused:
        runner.validate({"keep_alive": "2h"})
    assert refused.value.code == "config_invalid"
    assert refused.value.params == {"field": "keep_alive"}
    with pytest.raises(ModuleApplyError) as refused:
        runner.validate({"keep_alive": "4h", "context_length": 2048})
    assert refused.value.params == {"field": "context_length"}
    runner.validate(
        {"keep_alive": "4h", "gpus": [{"vendor": "nvidia", "is_used": True}]}
    )
    gpus = [
        {"vendor": "nvidia", "is_used": False},
        {"vendor": "nvidia", "is_used": True},
    ]
    runner.apply(
        {"keep_alive": "4h", "context_length": 131072, "answers": 2, "gpus": gpus}
    )
    assert applier.environment == {
        "OLLAMA_KEEP_ALIVE": "4h",
        "OLLAMA_CONTEXT_LENGTH": "131072",
        "OLLAMA_NUM_PARALLEL": "2",
        "CUDA_VISIBLE_DEVICES": "1",
        "CUDA_DEVICE_ORDER": "PCI_BUS_ID",
    }
    runner.apply_stopped({})
    assert applier.calls[-1] == ("apply", False)
    assert applier.environment == {
        "OLLAMA_KEEP_ALIVE": "30m",
        "OLLAMA_CONTEXT_LENGTH": "65536",
    }


def test_a_mac_s_service_takes_no_gpu_variable(tmp_path):
    applier = FakeApplier(tmp_path)
    runner = _runner(
        tmp_path, applier, os_name="darwin", answers={"version": "0.40.16"}
    )
    runner.apply({"keep_alive": "1h", "gpus": [{"vendor": "apple", "is_used": False}]})
    assert applier.environment == {
        "OLLAMA_KEEP_ALIVE": "1h",
        "OLLAMA_CONTEXT_LENGTH": "65536",
    }
