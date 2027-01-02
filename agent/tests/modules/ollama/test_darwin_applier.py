"""Ollama on macOS: the LaunchDaemon, the hidden account, the publisher's app.

What these pin: the LaunchDaemon runs ``ollama serve`` as
``neutrino_ollama`` with the module's environment and its output in the
agent's log folder; an apply loads it and reloads it only on a change, and
under ``stopped`` writes it alone; a stop disables and unloads it; an
uninstall deletes the plist and the program and keeps the data directory
and the account. The settings' variables join the job's environment, the
default context length among them, and a change of them reloads it. The
publisher's app is a person's copy, its version from its ``Info.plist``; its
removal boots the login job out of each account's gui domain, moves each
account's models into the module's, ends the app, and deletes the bundle
and the command line link that points into it.
"""

import os
import plistlib
import time

from neutrino_agent.modules.ollama import darwin_applier as darwin_applier_module
from neutrino_agent.modules.ollama.config import OllamaConfig
from neutrino_agent.modules.ollama.darwin_applier import (
    OllamaDarwinApplier,
    render_plist,
)


class Result:
    def __init__(self, exit_code=0, stdout=""):
        self.exit_code = exit_code
        self.stdout = stdout
        self.stderr = ""

    @property
    def is_success(self):
        return self.exit_code == 0


class FakeLaunchd:
    def __init__(self):
        self.commands: list = []
        self.is_loaded = False

    def run(self, command, *, is_checked=True, **kwargs):
        self.commands.append(list(command))
        if command[:2] == ["dscl", "."] and command[2] == "-read":
            keys = "".join(f"{key}: x\n" for key in command[4:])
            return Result(0, keys)
        if command[:2] == ["launchctl", "print"]:
            return Result(0 if self.is_loaded else 113, "state = running\n")
        if command[:2] == ["launchctl", "bootstrap"]:
            self.is_loaded = True
        if command[:2] == ["launchctl", "bootout"]:
            self.is_loaded = False
        return Result(0)


def _applier(tmp_path, launchd):
    applier = OllamaDarwinApplier(
        state_dir=str(tmp_path / "state"),
        run=launchd.run,
        lookup_account=lambda account: (os.getuid(), os.getgid()),
        chown=lambda path, uid, gid: None,
        launchd_dir=str(tmp_path / "LaunchDaemons"),
        output_path=str(tmp_path / "Logs" / "ollama.log"),
        app_paths=(str(tmp_path / "Applications" / "Ollama.app"),),
        app_link=str(tmp_path / "bin" / "ollama"),
        sleep=lambda seconds: None,
        accounts=lambda: [("anna", 501)],
        kill=lambda pid: None,
    )
    (tmp_path / "LaunchDaemons").mkdir()
    applier._prepare_data = lambda uid, gid: None
    return applier


def test_the_job_runs_ollama_serve_as_the_account_with_the_environment():
    job = plistlib.loads(
        render_plist(program="/s/ollama/ollama/ollama", data_dir="/d", port=11434)
    )
    assert job["Label"] == "com.neutrino.ollama"
    assert job["UserName"] == "neutrino_ollama"
    assert job["ProgramArguments"] == ["/s/ollama/ollama/ollama", "serve"]
    assert job["EnvironmentVariables"]["OLLAMA_HOST"] == "127.0.0.1:11434"
    assert job["EnvironmentVariables"]["OLLAMA_MODELS"] == "/d/models"
    assert job["EnvironmentVariables"]["OLLAMA_NO_CLOUD"] == "1"
    assert job["EnvironmentVariables"]["HOME"] == "/d"
    assert job["StandardOutPath"] == "/Library/Logs/Neutrino/agent/ollama.log"


def test_an_apply_loads_the_job_and_reloads_it_only_on_a_change(tmp_path):
    launchd = FakeLaunchd()
    applier = _applier(tmp_path, launchd)
    assert applier.apply(port=11434, is_started=False) == "written"
    assert not launchd.is_loaded
    assert applier.apply(port=11434, is_started=True) == "started"
    assert ["launchctl", "enable", "system/com.neutrino.ollama"] in launchd.commands
    assert applier.apply(port=11434, is_started=True) == "unchanged"
    (tmp_path / "LaunchDaemons" / "com.neutrino.ollama.plist").write_text("old")
    assert applier.apply(port=11434, is_started=True) == "restarted"
    assert applier.is_active() is True


def test_a_stop_disables_and_an_uninstall_keeps_the_data_and_the_account(tmp_path):
    launchd = FakeLaunchd()
    applier = _applier(tmp_path, launchd)
    applier.apply(port=11434, is_started=True)
    applier.stop()
    assert ["launchctl", "disable", "system/com.neutrino.ollama"] in launchd.commands
    assert not launchd.is_loaded
    os.makedirs(os.path.dirname(applier.program_path))
    open(applier.program_path, "w").close()
    os.makedirs(os.path.join(applier.data_dir, "models"))
    applier.uninstall()
    assert not (tmp_path / "LaunchDaemons" / "com.neutrino.ollama.plist").exists()
    assert not os.path.exists(applier.module_dir)
    assert os.path.isdir(os.path.join(applier.data_dir, "models"))
    assert not any(
        command[:3] == ["dscl", ".", "-delete"] for command in launchd.commands
    )


class AppLaunchd(FakeLaunchd):
    """launchd, ps and the console as the take-over of the app reads them."""

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.disabled = {"501": False, "502": True}
        self.processes = {}
        self.console = "501"
        self.loaded_jobs: set = set()

    def run(self, command, *, is_checked=True, **kwargs):
        if command[:2] == ["launchctl", "print-disabled"]:
            self.commands.append(list(command))
            uid = command[2].split("/")[1]
            word = "disabled" if self.disabled.get(uid) else "enabled"
            return Result(
                0, f'disabled services = {{\n\t"com.ollama.ollama" => {word}\n}}\n'
            )
        if command[:2] in (
            ["launchctl", "disable"],
            ["launchctl", "enable"],
        ) and command[2].startswith("gui/"):
            self.commands.append(list(command))
            self.disabled[command[2].split("/")[1]] = command[1] == "disable"
            return Result(0)
        if command[0] == "ps":
            self.commands.append(list(command))
            lines = "".join(
                f"{pid} {uid} {path}\n" for pid, (uid, path) in self.processes.items()
            )
            return Result(0, lines)
        if command[:3] == ["stat", "-f", "%u"]:
            return Result(0, self.console + "\n")
        if command[:2] in (["launchctl", "print"], ["launchctl", "bootout"]) and (
            command[2].startswith("gui/")
        ):
            self.commands.append(list(command))
            uid = command[2].split("/")[1]
            is_loaded = uid in self.loaded_jobs
            if command[1] == "bootout":
                self.loaded_jobs.discard(uid)
            return Result(0 if is_loaded else 113, "state = not running\n")
        return super().run(command, is_checked=is_checked, **kwargs)


def _taking_applier(tmp_path):
    app = tmp_path / "Applications" / "Ollama.app"
    app.mkdir(parents=True)
    launchd = AppLaunchd(str(app))
    ended = []
    applier = OllamaDarwinApplier(
        state_dir=str(tmp_path / "state"),
        run=launchd.run,
        lookup_account=lambda account: (os.getuid(), os.getgid()),
        chown=lambda path, uid, gid: None,
        launchd_dir=str(tmp_path / "LaunchDaemons"),
        output_path=str(tmp_path / "Logs" / "ollama.log"),
        app_paths=(str(app),),
        sleep=lambda seconds: None,
        accounts=lambda: [("ann", 501), ("bob", 502)],
        kill=lambda pid: ended.append(pid),
    )
    (tmp_path / "LaunchDaemons").mkdir()
    applier._prepare_data = lambda uid, gid: None
    return applier, launchd, ended


def test_each_report_ends_an_app_opened_by_hand_on_the_mac(tmp_path):
    applier, launchd, ended = _taking_applier(tmp_path)
    launchd.processes = {90: (502, launchd.app + "/Contents/MacOS/Ollama")}
    assert applier.stop_apps() == [90]


def test_the_default_context_length_joins_the_job():
    job = plistlib.loads(
        render_plist(
            port=11434,
            program="/s/ollama",
            data_dir="/d",
            environment=OllamaConfig.from_dict({}).environment("darwin"),
        )
    )
    assert job["EnvironmentVariables"]["OLLAMA_CONTEXT_LENGTH"] == "65536"
    assert job["EnvironmentVariables"]["OLLAMA_KEEP_ALIVE"] == "30m"
    assert "OLLAMA_NUM_PARALLEL" not in job["EnvironmentVariables"]


def test_two_answers_at_once_reload_the_job_and_one_leaves_it(tmp_path):
    applier = _applier(tmp_path, FakeLaunchd())
    applier.apply(
        port=11434, environment=OllamaConfig.from_dict({}).environment("darwin")
    )
    answers = [
        OllamaConfig.from_dict({"answers": count}).environment("darwin")
        for count in (1, 2)
    ]
    assert applier.apply(port=11434, environment=answers[0]) == "unchanged"
    assert applier.apply(port=11434, environment=answers[1]) == "restarted"


def test_the_settings_variables_join_the_job_and_reload_it(tmp_path):
    job = plistlib.loads(
        render_plist(
            port=11434,
            program="/s/ollama",
            data_dir="/d",
            environment={"OLLAMA_KEEP_ALIVE": "1h"},
        )
    )
    assert job["EnvironmentVariables"]["OLLAMA_KEEP_ALIVE"] == "1h"
    assert job["EnvironmentVariables"]["OLLAMA_HOST"] == "127.0.0.1:11434"
    launchd = FakeLaunchd()
    applier = _applier(tmp_path, launchd)
    applier.apply(port=11434, environment={"OLLAMA_KEEP_ALIVE": "30m"}, is_started=True)
    assert (
        applier.apply(port=11434, environment={"OLLAMA_KEEP_ALIVE": "30m"})
        == "unchanged"
    )
    assert (
        applier.apply(port=11434, environment={"OLLAMA_KEEP_ALIVE": "5m"})
        == "restarted"
    )


def _app(tmp_path, version="0.6.1"):
    app = tmp_path / "Applications" / "Ollama.app"
    (app / "Contents" / "Resources").mkdir(parents=True)
    (app / "Contents" / "Resources" / "ollama").write_text("")
    with open(app / "Contents" / "Info.plist", "wb") as stream:
        plistlib.dump({"CFBundleShortVersionString": version}, stream)
    return app


def test_the_publisher_s_app_is_a_person_s_copy(tmp_path):
    applier = _applier(tmp_path, FakeLaunchd())
    assert applier.person_copy() == {}
    app = _app(tmp_path)

    copy = applier.person_copy()

    assert copy == {"app": str(app), "version": "0.6.1"}
    assert applier.copy_source(copy) == "app"


def test_the_removal_boots_the_job_out_moves_the_models_and_deletes_the_bundle(
    tmp_path, monkeypatch
):
    launchd = FakeLaunchd()
    applier = _applier(tmp_path, launchd)
    app = _app(tmp_path)
    (tmp_path / "bin").mkdir()
    os.symlink(
        str(app / "Contents" / "Resources" / "ollama"), tmp_path / "bin" / "ollama"
    )
    home = tmp_path / "Users" / "anna"
    blob = home / ".ollama" / "models" / "blobs" / "sha256-a"
    blob.parent.mkdir(parents=True)
    blob.write_text("model")
    monkeypatch.setattr(applier, "_home_of", lambda account: str(home))

    applier.remove_person_copy(applier.person_copy(), log=lambda line: None)

    assert ["launchctl", "bootout", "gui/501/com.ollama.ollama"] in launchd.commands
    moved = tmp_path / "state" / "ollama_data" / "models" / "blobs" / "sha256-a"
    assert moved.read_text() == "model"
    assert not app.exists()
    assert not os.path.lexists(tmp_path / "bin" / "ollama")
    assert applier.person_copy() == {}
