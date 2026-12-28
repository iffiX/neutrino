"""ComfyUI on Windows: the task registered under the login of ``neutrino_comfyui``, never LOCAL SERVICE or SYSTEM, under a digest of its script and its login, and left running while both are the same; a command as the account run in a one-shot task under its login whose script sets ``UV_STACK_SIZE`` and writes its output to a file in the data directory, its last result and output read back and the task removed; the shared folders' rights set on each handle, the default account's pass-through on the data directory and its and the service account's rights on every file and folder under them; the account step making the account and giving it a data directory an earlier build gave LOCAL SERVICE, LOCAL SERVICE's entries taken off every file of the shared folders; and the uninstall removing the account."""

import os
import types

from neutrino_agent.modules.comfyui.server import ComfyuiServer
from neutrino_agent.modules.comfyui.windows_applier import (
    ComfyuiWindowsApplier,
    render_script,
    task_description,
)

SERVER = ComfyuiServer(port=15000, index_url="https://pypi.org/simple", is_cpu=True)
SERVICE_SID = "S-1-5-21-1-1-1-1008"


class FakeServiceAccount:
    def __init__(self):
        self.calls = []

    def ensure(self):
        self.calls.append("ensure")
        return False

    def password(self):
        return "kept-password"

    def remove(self):
        self.calls.append("remove")


class Host:
    def __init__(self):
        self.calls = []
        self.task = {"is_present": False, "description": "", "state": ""}
        self.step_states = []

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
        if op == "task_states":
            state = self.step_states.pop(0) if self.step_states else ("Ready", 0)
            return {
                "tasks": [
                    {
                        "name": request["prefix"],
                        "state": state[0],
                        "last_result": state[1],
                    }
                ]
            }
        return {}


def windows(tmp_path, host, access=None, account=None):
    return ComfyuiWindowsApplier(
        state_dir=str(tmp_path),
        powershell=host,
        processes=None,
        folder_access=access,
        account_sid={"anna": "S-1-5-21-1-1001", "neutrino_comfyui": SERVICE_SID}.get,
        service_account=account or FakeServiceAccount(),
        join=os.path.join,
        sleep=lambda seconds: None,
        run_command=lambda argv, is_checked=True: types.SimpleNamespace(exit_code=0),
    )


def test_the_windows_task_runs_under_the_account_s_login_and_stays_while_its_script_is_the_same(
    tmp_path,
):
    host = Host()
    applier = windows(tmp_path, host)
    assert applier.account == "neutrino_comfyui"
    assert applier.apply(SERVER) == "started"
    written = [request for op, request in host.calls if op == "task_write"]
    assert written[0]["account"] == "neutrino_comfyui"
    assert written[0]["password"] == "kept-password"
    assert written[0]["priority"] == 4
    assert written[0]["program"] == "cmd.exe"
    assert "S-1-5-19" not in repr(host.calls) and "SYSTEM" not in repr(host.calls)
    script = open(applier.script_path, newline="").read()
    assert written[0]["description"] == task_description(
        script, "neutrino_comfyui", "kept-password"
    )
    assert 'set "UV_STACK_SIZE=16777216"' in script
    assert script.rstrip().endswith(f">> {applier.log_path} 2>&1")
    host.calls.clear()
    assert applier.apply(SERVER) == "unchanged"
    assert not [op for op, _request in host.calls if op == "task_write"]


def test_a_local_service_task_of_an_earlier_build_is_registered_again_under_the_account(
    tmp_path,
):
    import hashlib

    host = Host()
    applier = windows(tmp_path, host)
    script = applier.service_text(SERVER)
    earlier = "neutrino:" + hashlib.sha256(script.encode()).hexdigest()[:16]
    host.task = {"is_present": True, "description": earlier, "state": "Running"}
    assert applier.apply(SERVER) == "restarted"
    written = [request for op, request in host.calls if op == "task_write"]
    assert written[0]["account"] == "neutrino_comfyui"


def test_a_task_to_be_started_that_does_not_run_is_registered_again(tmp_path):
    host = Host()
    applier = windows(tmp_path, host)
    applier.apply(SERVER)
    host.task["state"] = "Ready"
    host.calls.clear()
    assert applier.apply(SERVER) == "started"
    assert [op for op, _request in host.calls] == [
        "task_read",
        "task_write",
        "task_start",
    ]


def test_a_command_as_the_account_runs_in_a_one_shot_task_under_its_login(tmp_path):
    host = Host()
    host.step_states = [("Ready", 0x41303), ("Running", 0x41301), ("Ready", 0)]
    applier = windows(tmp_path, host)
    os.makedirs(applier.data_dir)
    output = os.path.join(applier.data_dir, "step.log")
    open(output, "w").write("Installed 98 packages\n")
    code, words = applier.run_as_service(
        ["C:\\m\\uv\\uv.exe", "pip", "check"], {"UV_STACK_SIZE": "16777216"}, 600
    )
    assert code == 0 and "Installed 98 packages" in words
    run = [request for op, request in host.calls if op == "task_run_once"][0]
    assert run["account"] == "neutrino_comfyui"
    assert run["password"] == "kept-password"
    assert run["task"] == "neutrino_comfyui_step"
    assert run["timeout_s"] == 600
    script = open(
        os.path.join(applier.module_dir, "run", "step.cmd"), newline=""
    ).read()
    assert 'set "UV_STACK_SIZE=16777216"' in script
    assert f"> {output} 2>&1" in script
    assert script.rstrip().endswith("exit /b %ERRORLEVEL%")
    assert host.calls[-1] == ("task_remove", {"task": "neutrino_comfyui_step"})


class Access:
    def __init__(self, held=None):
        self.grants = []
        self.revoked = []
        self.left = []
        self.held = held or {}

    def grant_rights(self, path, rights, *, is_folder, is_inherited):
        self.grants.append((path, list(rights), is_folder, is_inherited))

    def allowed_sids(self, path, *, is_folder=True):
        return list(self.held.get(path, ["S-1-5-18", SERVICE_SID]))

    def revoke_sids(self, path, sids, *, is_folder=True):
        if sids:
            self.revoked.append((path, list(sids), is_folder))

    def leave_to(self, path, account, right):
        self.left.append((path, account, right))
        self.held[path] = ["S-1-5-18", "S-1-5-32-544", SERVICE_SID]


def test_the_windows_shared_folders_take_the_accounts_rights_on_each_handle(tmp_path):
    access = Access()
    applier = windows(tmp_path, Host(), access)
    for name in ("models", "input", "output", "user", "custom_nodes"):
        os.makedirs(os.path.join(applier.base_dir, name))
    os.makedirs(os.path.join(applier.base_dir, "models", "checkpoints"))
    open(
        os.path.join(applier.base_dir, "models", "checkpoints", "m.safetensors"), "w"
    ).close()
    open(os.path.join(applier.base_dir, "user", "comfyui.db"), "w").close()
    assert applier.write_access("anna") == []
    grants = {
        path: (rights, is_folder, is_inherited)
        for path, rights, is_folder, is_inherited in access.grants
    }
    assert grants[applier.data_dir] == ([("anna", "(S,X,RA)")], True, False)
    assert grants[applier.base_dir] == ([("anna", "RX")], True, False)
    assert grants[os.path.join(applier.base_dir, "models")] == (
        [("anna", "M")],
        True,
        True,
    )
    assert grants[os.path.join(applier.base_dir, "user")] == (
        [("anna", "RX")],
        True,
        True,
    )
    assert grants[
        os.path.join(applier.base_dir, "models", "checkpoints", "m.safetensors")
    ] == (
        [("anna", "M"), ("*" + SERVICE_SID, "M")],
        False,
        False,
    )
    assert grants[os.path.join(applier.base_dir, "user", "comfyui.db")][0] == [
        ("anna", "RX"),
        ("*" + SERVICE_SID, "M"),
    ]
    assert windows(tmp_path / "x", Host(), Access()).write_access("") == []


def test_the_script_sets_its_environment_first():
    assert render_script(["run"], {"B": "2", "A": "1"}) == (
        '@echo off\r\nset "A=1"\r\nset "B=2"\r\nrun\r\n'
    )


def test_another_accounts_own_entries_go_from_the_shared_folders(tmp_path):
    applier = windows(tmp_path, Host())
    models = os.path.join(applier.base_dir, "models")
    for name in ("models", "input", "output", "user", "custom_nodes"):
        os.makedirs(os.path.join(applier.base_dir, name))
    access = Access(
        {
            applier.data_dir: ["S-1-5-18", "S-1-5-21-1-1001", "S-1-5-21-1-1002"],
            applier.base_dir: ["S-1-5-21-1-1001", "S-1-5-21-1-1002", "S-1-5-18"],
            models: ["S-1-5-21-1-1002", SERVICE_SID, "S-1-5-19"],
        }
    )
    applier._folder_access = access
    applier.write_access("anna")
    assert access.revoked == [
        (applier.data_dir, ["S-1-5-21-1-1002"], True),
        (applier.base_dir, ["S-1-5-21-1-1002"], True),
        (models, ["S-1-5-21-1-1002", "S-1-5-19"], True),
    ]
    access.revoked.clear()
    access.grants.clear()
    applier.write_access("")
    assert (
        applier.data_dir,
        ["S-1-5-21-1-1001", "S-1-5-21-1-1002"],
        True,
    ) in access.revoked
    assert (
        applier.base_dir,
        ["S-1-5-21-1-1001", "S-1-5-21-1-1002"],
        True,
    ) in access.revoked
    assert access.grants == []


def test_the_account_step_gives_it_a_data_directory_of_local_service_s_once(
    tmp_path,
):
    account = FakeServiceAccount()
    applier = windows(tmp_path, Host(), account=account)
    models = os.path.join(applier.base_dir, "models")
    os.makedirs(os.path.join(models, "checkpoints"))
    open(os.path.join(models, "checkpoints", "m.safetensors"), "w").close()
    access = Access({applier.data_dir: ["S-1-5-18", "S-1-5-32-544", "S-1-5-19"]})
    applier._folder_access = access
    assert applier.ensure_account() is True
    assert account.calls == ["ensure"]
    assert access.left == [(applier.data_dir, "neutrino_comfyui", "M")]
    revoked = {path: is_folder for path, sids, is_folder in access.revoked}
    assert all(sids == ["S-1-5-19"] for _path, sids, _is_folder in access.revoked)
    assert revoked[models] is True
    assert revoked[os.path.join(models, "checkpoints")] is True
    assert revoked[os.path.join(models, "checkpoints", "m.safetensors")] is False
    access.revoked.clear()
    assert applier.ensure_account() is False
    assert len(access.left) == 1 and access.revoked == []


def test_the_account_step_leaves_a_new_data_directory_to_the_account(tmp_path):
    access = Access()
    applier = windows(tmp_path, Host(), access)
    assert applier.ensure_account() is False
    assert access.left == [(applier.data_dir, "neutrino_comfyui", "M")]
    assert os.path.isdir(os.path.join(applier.base_dir, "models"))


def test_the_uninstall_deletes_the_steps_output_and_keeps_the_servers_log(tmp_path):
    account = FakeServiceAccount()
    applier = windows(tmp_path, Host(), account=account)
    os.makedirs(os.path.join(applier.data_dir, "data", "models"))
    os.makedirs(applier.module_dir)
    open(os.path.join(applier.data_dir, "step.log"), "w").write("uv")
    open(applier.log_path, "w").write("comfyui")
    applier.uninstall()
    assert sorted(os.listdir(applier.data_dir)) == ["comfyui.log", "data"]
    assert not os.path.exists(applier.module_dir)
    assert account.calls == []
    applier.remove_account()
    assert account.calls == ["remove"]
    applier.uninstall()
