"""Ollama on Windows: the module's own account, the task under its login, its script, the publisher's app.

What these pin: the script sets ``OLLAMA_HOST``, ``OLLAMA_MODELS`` and
``OLLAMA_NO_CLOUD`` and appends the server's output to its log; an apply
registers the task under the login of ``neutrino_ollama``, never SYSTEM,
under a digest of the script and the login, at the normal priority, and
starts it; a task to be started that does not run is registered again
first; a task an earlier build registered as SYSTEM is registered again
under the account; the account step makes the account and gives it a data
directory that is not its own, an earlier build's SYSTEM-only one among
them, and leaves one it owns; the uninstall removes the account;
leaves a running task with the same script alone, registers a changed one
again after ending the old server, and under ``stopped`` disables a task it
registered; a stop ends the task and every process of the module's
program; an uninstall unregisters the task and deletes the program and
keeps the data. The settings' variables, the default context length among
them, are set in the script, and a change of them registers the task again
and restarts the server. The uninstall keeps the account, which its own
removal takes off the folders it lists before it goes. The publisher's app
in any profile is a person's copy, its version the program's; its removal
ends the app, moves each profile's models into the module's and gives them
the folder's inherited access, runs nothing of the profile's, its
uninstaller among it, and deletes the app's folder, its own data and its
Start menu and Startup shortcuts; a profile path behind a junction is not
touched.
"""

import ntpath
import os
from types import SimpleNamespace

import pytest

from neutrino_agent.modules.ollama.config import OllamaConfig
from neutrino_agent.modules.ollama.windows_applier import (
    OllamaWindowsApplier,
    render_script,
    task_description,
)
from neutrino_agent.modules.shared import installers
from neutrino_agent.modules.shared.data_paths import remove_data_tree

STATE = "C:\\ProgramData\\Neutrino\\agent\\state"


ACCOUNT_SID = "S-1-5-21-1-1-1-1009"


class FakeServiceAccount:
    """The module's account: made, its password, removed."""

    def __init__(self):
        self.calls: list = []

    def ensure(self):
        self.calls.append("ensure")
        return True

    def password(self):
        return "kept-password"

    def read(self):
        return {"is_present": "remove" not in self.calls}

    def remove(self):
        self.calls.append("remove")


class FakeAccess:
    """A folder's own allowed SIDs, and the folders left to an account."""

    def __init__(self, held=None):
        self.held = dict(held or {})
        self.left: list = []

    def allowed_sids(self, path, *, is_folder=True):
        return list(self.held.get(path, []))

    def leave_to(self, path, account, right):
        self.left.append((path, account, right))
        self.held[path] = ["S-1-5-18", "S-1-5-32-544", ACCOUNT_SID]


class FakeHost:
    def __init__(self):
        self.calls: list = []
        self.task = {"is_present": False, "description": "", "state": ""}

    def call(self, op, request):
        self.calls.append((op, dict(request)))
        if op == "task_read":
            return dict(self.task)
        if op == "task_write":
            self.task = {
                "is_present": True,
                "description": request["description"],
                "state": "Ready",
            }
        if op == "task_start":
            self.task["state"] = "Running"
        if op == "task_stop":
            self.task["state"] = "Disabled"
        return {}


class FakeProcesses:
    def __init__(self, images):
        self.images = dict(images)
        self.ended: list = []

    def entries(self):
        return [SimpleNamespace(pid=pid) for pid in self.images]

    def image_path(self, pid):
        return self.images.get(pid, "")

    def end(self, pids):
        self.ended += pids
        for pid in pids:
            self.images.pop(pid, None)


def _applier(tmp_path, host, processes=None, access=None, account=None, run=None):
    applier = OllamaWindowsApplier(
        state_dir=str(tmp_path),
        powershell=host,
        processes=processes or FakeProcesses({}),
        users_dir=str(tmp_path / "Users"),
        join=os.path.join,
        sleep=lambda seconds: None,
        folder_access=access or FakeAccess(),
        account_sid_of={"neutrino_ollama": ACCOUNT_SID}.get,
        service_account=account or FakeServiceAccount(),
        run_command=run or FakeCommands().run,
    )
    return applier


def test_the_script_sets_the_environment_and_appends_the_output():
    script = render_script(
        port=11434,
        program=STATE + "\\ollama\\ollama\\ollama.exe",
        data_dir=STATE + "\\ollama_data",
        log=STATE + "\\ollama_data\\ollama.log",
    )
    lines = script.split("\r\n")
    assert lines[0] == "@echo off"
    assert 'set "OLLAMA_HOST=127.0.0.1:11434"' in lines
    assert 'set "OLLAMA_MODELS=' + STATE + '\\ollama_data\\models"' in lines
    assert 'set "OLLAMA_NO_CLOUD=1"' in lines
    assert lines[-2] == (
        STATE
        + '\\ollama\\ollama\\ollama.exe serve >> "'
        + STATE
        + '\\ollama_data\\ollama.log" 2>&1'
    )
    described = task_description(script, "neutrino_ollama", "a")
    assert described.startswith("neutrino:")
    assert described != task_description(script, "neutrino_ollama", "b")


def test_an_apply_registers_the_task_under_the_account_s_login_and_starts_it(
    tmp_path,
):
    host = FakeHost()
    applier = _applier(tmp_path, host)
    assert applier.account == "neutrino_ollama"
    assert applier.apply(port=11434, is_started=True) == "started"
    written = [request for op, request in host.calls if op == "task_write"][0]
    assert written["task"] == "neutrino_ollama"
    assert written["account"] == "neutrino_ollama"
    assert written["password"] == "kept-password"
    assert written["priority"] == 4
    assert not [op for op, _request in host.calls if op == "task_write_system"]
    assert "SYSTEM" not in repr(host.calls) and "S-1-5-18" not in repr(host.calls)
    assert written["program"] == "cmd.exe"
    assert written["arguments"].endswith("serve.cmd")
    assert host.calls[-1] == ("task_start", {"task": "neutrino_ollama"})
    host.calls.clear()
    assert applier.apply(port=11434, is_started=True) == "unchanged"
    assert [op for op, _request in host.calls] == ["task_read"]


def test_a_changed_script_ends_the_old_server_and_registers_again(tmp_path):
    host = FakeHost()
    own = os.path.join(str(tmp_path), "ollama", "ollama", "ollama.exe")
    processes = FakeProcesses({41: own, 42: "C:\\Windows\\explorer.exe"})
    applier = _applier(tmp_path, host, processes)
    host.task = {"is_present": True, "description": "neutrino:old", "state": "Running"}
    assert applier.apply(port=11434, is_started=True) == "restarted"
    ops = [op for op, _request in host.calls]
    assert ops == ["task_read", "task_stop", "task_write", "task_start"]
    assert processes.ended == [41]


def test_a_system_task_of_an_earlier_build_is_registered_again_under_the_account(
    tmp_path,
):
    host = FakeHost()
    applier = _applier(tmp_path, host)
    script = render_script(
        port=11434,
        program=applier.program_path,
        data_dir=applier.data_dir,
        log=applier.log_path,
    )
    earlier = (
        "neutrino:" + __import__("hashlib").sha256(script.encode()).hexdigest()[:16]
    )
    host.task = {"is_present": True, "description": earlier, "state": "Running"}
    assert applier.apply(port=11434, is_started=True) == "restarted"
    written = [request for op, request in host.calls if op == "task_write"]
    assert written[0]["account"] == "neutrino_ollama"


def test_a_task_to_be_started_that_does_not_run_is_registered_again(tmp_path):
    host = FakeHost()
    applier = _applier(tmp_path, host)
    applier.apply(port=11434, is_started=True)
    host.task["state"] = "Ready"
    host.calls.clear()
    assert applier.apply(port=11434, is_started=True) == "started"
    assert [op for op, _request in host.calls] == [
        "task_read",
        "task_write",
        "task_start",
    ]


def test_the_account_step_makes_the_account_and_gives_it_a_new_data_directory(
    tmp_path,
):
    access = FakeAccess()
    account = FakeServiceAccount()
    commands = FakeCommands()
    applier = _applier(
        tmp_path, FakeHost(), access=access, account=account, run=commands.run
    )
    assert applier.ensure_account() is False
    assert account.calls == ["ensure"]
    assert access.left == [(applier.data_dir, "neutrino_ollama", "M")]
    assert os.path.isdir(applier.data_dir)
    assert commands.commands == [
        ["icacls.exe", str(tmp_path), "/grant", "neutrino_ollama:(S,RD)"],
        ["icacls.exe", str(tmp_path.parent), "/grant", "neutrino_ollama:(S,RD)"],
    ]


def test_the_account_step_gives_it_an_earlier_build_s_system_data_directory_once(
    tmp_path,
):
    access = FakeAccess()
    applier = _applier(tmp_path, FakeHost(), access=access)
    os.makedirs(os.path.join(applier.data_dir, "models"))
    assert applier.ensure_account() is True
    assert access.left == [(applier.data_dir, "neutrino_ollama", "M")]
    assert applier.ensure_account() is False
    assert len(access.left) == 1


def test_a_stopped_apply_disables_the_task_it_registers(tmp_path):
    host = FakeHost()
    applier = _applier(tmp_path, host)
    assert applier.apply(port=11434, is_started=False) == "written"
    assert host.calls[-1] == ("task_stop", {"task": "neutrino_ollama"})
    assert host.task["state"] == "Disabled"


def test_an_uninstall_unregisters_the_task_and_keeps_the_data_and_the_account(
    tmp_path,
):
    host = FakeHost()
    applier = _applier(tmp_path, host)
    applier.apply(port=11434, is_started=True)
    (tmp_path / "ollama_data" / "models" / "blob").write_text("x")
    account = applier._service_account
    applier.uninstall()
    assert host.calls[-1] == ("task_remove", {"task": "neutrino_ollama"})
    assert account.calls == []
    assert applier.has_account() is True
    assert not (tmp_path / "ollama").exists()
    assert (tmp_path / "ollama_data" / "models" / "blob").exists()


def test_the_account_s_removal_takes_it_off_the_listed_folders_first(tmp_path):
    commands = FakeCommands()
    applier = _applier(tmp_path, FakeHost(), run=commands.run)

    applier.remove_account()

    assert applier._service_account.calls == ["remove"]
    assert ["icacls.exe", str(tmp_path), "/remove:g", "neutrino_ollama"] in (
        commands.commands
    )
    assert applier.has_account() is False


class FakeCommands:
    def __init__(self):
        self.commands: list = []

    def run(self, command, *, is_checked=True, **kwargs):
        self.commands.append(list(command))
        return SimpleNamespace(exit_code=0, stdout="", stderr="", is_success=True)


def _profile(tmp_path, name, *, is_started=True):
    root = tmp_path / "Users" / name
    app = root / "AppData" / "Local" / "Programs" / "Ollama"
    app.mkdir(parents=True)
    (app / "ollama app.exe").write_text("")
    startup = (
        root
        / "AppData"
        / "Roaming"
        / "Microsoft"
        / "Windows"
        / "Start Menu"
        / "Programs"
        / "Startup"
    )
    startup.mkdir(parents=True)
    if is_started:
        (startup / "Ollama.lnk").write_bytes(b"lnk of " + name.encode())
    return app, startup


class ProfileFiles:
    """Deletes in a profile as the real one does on its handles, here by descriptor."""

    def __init__(self):
        self.removed: list = []

    def remove_tree(self, path, *, kept=(), left=None):
        self.removed.append(path)
        remove_data_tree(path, keep=kept, left=left)

    def remove(self, path):
        self.removed.append(path)
        os.unlink(path)


def _taking_applier(tmp_path, processes, *, is_plain=None, traces=None):
    commands = FakeCommands()
    applier = OllamaWindowsApplier(
        state_dir=str(tmp_path / "state"),
        powershell=FakeHost(),
        processes=processes,
        users_dir=str(tmp_path / "Users"),
        join=os.path.join,
        sleep=lambda seconds: None,
        run_command=commands.run,
        is_plain=is_plain or (lambda path: True),
        service_account=FakeServiceAccount(),
        read_file_version=lambda program: "0.6.1.0",
        user_traces=lambda profile, folder, **kwargs: (
            traces.append((profile, folder)) if traces is not None else None
        ),
        plain_files=ProfileFiles(),
    )
    return applier, commands


def test_the_settings_variables_are_set_in_the_script_and_restart_the_server(
    tmp_path,
):
    script = render_script(
        port=11434,
        program="C:\\o\\ollama.exe",
        data_dir="C:\\d",
        log="C:\\d\\ollama.log",
        environment={"OLLAMA_KEEP_ALIVE": "4h", "CUDA_VISIBLE_DEVICES": "1"},
    )
    lines = script.split("\r\n")
    assert 'set "OLLAMA_KEEP_ALIVE=4h"' in lines
    assert 'set "CUDA_VISIBLE_DEVICES=1"' in lines
    assert lines.index('set "OLLAMA_KEEP_ALIVE=4h"') < len(lines) - 2
    host = FakeHost()
    applier = _applier(tmp_path, host)
    applier.apply(port=11434, environment={"OLLAMA_KEEP_ALIVE": "30m"}, is_started=True)
    host.calls.clear()
    assert (
        applier.apply(port=11434, environment={"OLLAMA_KEEP_ALIVE": "30m"})
        == "unchanged"
    )
    assert (
        applier.apply(port=11434, environment={"OLLAMA_KEEP_ALIVE": "-1"})
        == "restarted"
    )
    with open(applier.script_path, encoding="utf-8") as stream:
        assert 'set "OLLAMA_KEEP_ALIVE=-1"' in stream.read()


def test_the_default_context_length_is_set_in_the_script():
    script = render_script(
        port=11434,
        program="C:\\o\\ollama.exe",
        data_dir="C:\\d",
        log="C:\\d\\ollama.log",
        environment=OllamaConfig.from_dict({}).environment("windows"),
    )
    lines = script.split("\r\n")
    assert 'set "OLLAMA_CONTEXT_LENGTH=65536"' in lines
    assert lines.index('set "OLLAMA_CONTEXT_LENGTH=65536"') < len(lines) - 2
    assert "OLLAMA_NUM_PARALLEL" not in script


def test_two_answers_at_once_restart_the_server_and_one_leaves_the_script(tmp_path):
    applier = _applier(tmp_path, FakeHost())
    applier.apply(
        port=11434, environment=OllamaConfig.from_dict({}).environment("windows")
    )
    answers = [
        OllamaConfig.from_dict({"answers": count}).environment("windows")
        for count in (1, 2)
    ]
    assert applier.apply(port=11434, environment=answers[0]) == "unchanged"
    assert applier.apply(port=11434, environment=answers[1]) == "restarted"
    with open(applier.script_path, encoding="utf-8") as stream:
        assert 'set "OLLAMA_NUM_PARALLEL=2"' in stream.read()


def test_no_profile_with_the_app_is_no_copy(tmp_path):
    applier, _ = _taking_applier(tmp_path, FakeProcesses({}))
    assert applier.person_copy() == {}


def test_the_app_in_any_profile_is_a_person_s_copy(tmp_path):
    app, _ = _profile(tmp_path, "anna")
    (app / "ollama.exe").write_text("")
    _profile(tmp_path, "bob")
    applier, _ = _taking_applier(tmp_path, FakeProcesses({}))

    copy = applier.person_copy()

    assert [name for name, _folder in copy["profiles"]] == ["anna", "bob"]
    assert copy["version"] == "0.6.1.0"
    assert applier.copy_source(copy) == "app"


def test_the_removal_moves_the_models_and_deletes_the_app_running_nothing_of_it(
    tmp_path, monkeypatch
):
    """Any account can put a program of its own where the uninstaller lies."""
    app, startup = _profile(tmp_path, "anna")
    (app / "unins000.exe").write_text("")
    programs = startup.parent
    (programs / "Ollama.lnk").write_bytes(b"menu lnk")
    profile = tmp_path / "Users" / "anna"
    blob = profile / ".ollama" / "models" / "blobs" / "sha256-a"
    blob.parent.mkdir(parents=True)
    blob.write_text("model")
    (profile / ".ollama" / "id_ed25519").write_text("key")
    own = profile / "AppData" / "Local" / "Ollama"
    own.mkdir()
    (own / "app.log").write_text("log")
    processes = FakeProcesses({41: str(app / "ollama app.exe")})
    traces: list = []
    applier, commands = _taking_applier(tmp_path, processes, traces=traces)
    ran: list = []
    monkeypatch.setattr(
        installers,
        "run_checked",
        lambda command, **kwargs: ran.append(list(command)) or "",
    )

    applier.remove_person_copy(applier.person_copy(), log=lambda line: None)

    target = tmp_path / "state" / "ollama_data" / "models"
    assert (target / "blobs" / "sha256-a").read_text() == "model"
    assert ran == []
    assert not any("unins000" in " ".join(command) for command in commands.commands)
    assert processes.ended == [41]
    assert not app.exists() and not own.exists()
    assert not (startup / "Ollama.lnk").exists()
    assert not (programs / "Ollama.lnk").exists()
    assert (profile / ".ollama" / "id_ed25519").exists()
    assert traces == [(str(profile), str(app))]
    assert [
        "icacls",
        str(target),
        "/reset",
        "/T",
        "/C",
        "/L",
        "/Q",
    ] in commands.commands
    assert applier.person_copy() == {}


def test_a_profile_path_behind_a_junction_is_not_touched(tmp_path, monkeypatch):
    app, startup = _profile(tmp_path, "anna")
    (app / "unins000.exe").write_text("")
    profile = tmp_path / "Users" / "anna"
    blob = profile / ".ollama" / "models" / "blobs" / "sha256-a"
    blob.parent.mkdir(parents=True)
    blob.write_text("model")
    applier, _ = _taking_applier(
        tmp_path, FakeProcesses({}), is_plain=lambda path: ".ollama" not in path
    )
    monkeypatch.setattr(installers, "run_checked", lambda command, **kwargs: "")

    applier.remove_person_copy(applier.person_copy(), log=lambda line: None)

    assert blob.read_text() == "model"
    assert not (tmp_path / "state" / "ollama_data" / "models").exists()
