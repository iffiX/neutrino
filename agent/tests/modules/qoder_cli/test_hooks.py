"""Qoder CLI's part of the shared runner: npm installs it into each account, its ``bundle/qodercli.js`` run by the module's Node.js, the launcher setting nothing, the account's settings holding its updater off.

What these pin: the hooks name the program, the launcher's variables and
the installer; npm runs as the account under the module's own unit, package
and codes; the launcher starts the running account's own copy; the settings
get ``general.enableAutoUpdate`` false with every other key and its order
kept, a file that is not there gets the one key, a file already off is not
written, and a file that is no JSON object or whose ``general`` is none is
refused; on Windows the file is ``%USERPROFILE%\\.qoder\\settings.json``,
written with the account's login.
"""

import json
import os

import pytest

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.qoder_cli.config import QoderCliConfig
from neutrino_agent.modules.qoder_cli.hooks import (
    QoderCliHooks,
    QoderCliInstall,
    with_updater_off,
)
from neutrino_agent.modules.shared.account_service import AccountEntry, ServiceMachine
from neutrino_agent.modules.shared.programs import ProgramAccount
from neutrino_agent.modules.shared.subprocess_run import CommandResult
from neutrino_agent.platforms.base import AgentPlatform

VERSION = "1.0.0"
RECIPE = {
    "runner": "qoder_cli",
    "method": "hub",
    "params": {
        "version": VERSION,
        "artifacts": [
            {"name": "node", "kind": "tar_gz", "directory": "node"},
            {
                "name": "qoder_cli",
                "kind": "npm",
                "package": "@qoder-ai/qodercli",
                "digest": "sha512-x",
                "source_set": "npm",
            },
        ],
    },
}


class Platform(AgentPlatform):
    def __init__(self, os_name="linux"):
        self.os_name = os_name


class Recorder:
    """Every command the install runs on the machine, none of them run."""

    failing = ""

    def __init__(self):
        self.calls: list = []

    def __call__(self, command, *, is_checked=True, input_text=None, timeout_s=0):
        self.calls.append(list(command))
        code = 1 if command[0] == self.failing else 0
        output = "npm error code E404" if code else ""
        return CommandResult(list(command), code, output, "")


def install_for(tmp_path, os_name="linux"):
    home = str(tmp_path / "home" / "ann")
    os.makedirs(home, exist_ok=True)
    module_dir = str(tmp_path / "state" / "qoder_cli")
    os.makedirs(os.path.join(module_dir, "node", "bin"), exist_ok=True)
    open(os.path.join(module_dir, "node", "bin", "node"), "w").close()
    recorder = Recorder()
    install = QoderCliInstall(platform=Platform(os_name), log=lambda line: None)
    entry = AccountEntry(1000, 1000, home, "/bin/bash")
    install.bind(
        ServiceMachine(
            os_name=os_name,
            module_dir=module_dir,
            record_dir=module_dir,
            lookup_account=lambda account: entry,
            run=recorder,
        ),
        None,
    )
    install.take_recipe(RECIPE)
    return install, entry, recorder


def test_the_hooks_name_the_program_its_variables_and_its_installer():
    assert QoderCliHooks.name == "qoder_cli"
    assert QoderCliHooks.program == "qodercli"
    assert QoderCliHooks.launcher_variables == ()
    assert QoderCliHooks.installer_class is QoderCliInstall
    assert QoderCliHooks.config_class is QoderCliConfig
    assert QoderCliInstall.is_entry_run_by_node is True


def test_npm_runs_as_the_account_under_the_module_s_unit_and_package(
    tmp_path, monkeypatch
):
    install, entry, recorder = install_for(tmp_path)
    monkeypatch.setattr(
        install, "_attempts", lambda: [("https://registry.npmjs.org", {})]
    )
    parsed = QoderCliConfig.from_dict({"accounts": [{"account": "ann"}]})

    notes = install.prepare(None, parsed.accounts[0], entry)

    started = [call for call in recorder.calls if call[0] == "systemd-run"]
    assert len(started) == 1
    command = started[0]
    assert "--unit=neutrino_qoder_cli_install_ann.service" in command
    assert "@qoder-ai/qodercli@" + VERSION in command
    assert (
        os.path.join(entry.home, ".local/share/neutrino/agent/qoder_cli/npm") in command
    )
    assert notes == ["installed Qoder CLI for ann"]


def test_a_failed_npm_is_the_module_s_code(tmp_path, monkeypatch):
    install, entry, recorder = install_for(tmp_path)
    monkeypatch.setattr(
        install, "_attempts", lambda: [("https://registry.npmjs.org", {})]
    )
    recorder.failing = "systemd-run"
    parsed = QoderCliConfig.from_dict({"accounts": [{"account": "ann"}]})

    with pytest.raises(ModuleApplyError) as raised:
        install.prepare(None, parsed.accounts[0], entry)

    assert raised.value.code == "qoder_cli_npm_install_failed"
    assert raised.value.params["account"] == "ann"


def test_the_launcher_starts_the_account_s_own_copy(tmp_path):
    install, _, _ = install_for(tmp_path)

    lines = install.launcher_text(QoderCliHooks.launcher_variables).splitlines()

    assert lines[0] == "#!/bin/sh"
    assert lines[
        -1
    ] == 'exec "{node}" "$HOME/.local/share/neutrino/agent/qoder_cli/npm/node_modules/@qoder-ai/qodercli/bundle/qodercli.js" "$@"'.format(
        node=install.node
    )
    assert len(lines) == 2


def test_the_windows_launcher_names_the_copy_under_the_profile(tmp_path):
    install, _, _ = install_for(tmp_path, os_name="windows")

    lines = install.launcher_text(QoderCliHooks.launcher_variables).split("\r\n")

    assert lines[-3].endswith(
        '"%USERPROFILE%\\AppData\\Local\\Neutrino\\agent\\qoder_cli\\npm\\node_modules\\@qoder-ai\\qodercli\\bundle\\qodercli.js" %*'
    )


# --- the account's settings ---


def test_the_updater_goes_off_and_every_other_key_stays_in_its_place():
    held = {
        "model": "auto",
        "general": {"vimMode": True, "enableAutoUpdate": True, "plan": {"x": 1}},
        "mcpServers": {"one": {"command": "uvx", "args": ["ünï"]}},
    }

    changed = json.loads(with_updater_off(json.dumps(held).encode("utf-8")))

    assert changed == {
        **held,
        "general": {"vimMode": True, "enableAutoUpdate": False, "plan": {"x": 1}},
    }
    assert list(changed) == ["model", "general", "mcpServers"]
    assert list(changed["general"]) == ["vimMode", "enableAutoUpdate", "plan"]


@pytest.mark.parametrize(
    "held", [None, b"{}", b'\xef\xbb\xbf{"general": {}}', b'{"general": {"x": 1}}']
)
def test_settings_with_no_updater_key_get_it_off(held):
    changed = json.loads(with_updater_off(held))

    assert changed["general"]["enableAutoUpdate"] is False


def test_settings_already_off_are_not_written():
    assert with_updater_off(b'{"general": {"enableAutoUpdate": false}}') is None


@pytest.mark.parametrize(
    "held",
    [
        b'{\n  // mine\n  "general": {}\n}',
        b"[]",
        b"",
        b'{"general": "off"}',
        b"\xff\xfe",
    ],
)
def test_settings_that_are_no_json_object_are_refused(held):
    with pytest.raises(ValueError):
        with_updater_off(held)


class Files:
    """An account's files, as the hooks reach them, kept in a table."""

    made: list = []

    def __init__(self, *, platform, account, password):
        self.account = account
        self.password = password
        self.held: dict = {}
        self.written: list = []
        Files.made.append(self)

    def read(self, path):
        return self.held.get(path)

    def write(self, path, data, mode=0o600):
        self.written.append((path, data, mode))


def test_windows_writes_the_settings_under_the_profile_with_the_account_s_login(
    monkeypatch,
):
    monkeypatch.setattr(QoderCliHooks, "files_class", Files)
    Files.made = []
    hooks = QoderCliHooks(platform=Platform("windows"))

    notes = hooks.write_account_settings(
        ProgramAccount(account="ann", password="pw"),  # scan: allow
        "C:\\Users\\ann",
    )

    (files,) = Files.made
    assert (files.account, files.password) == ("ann", "pw")
    ((path, data, mode),) = files.written
    assert path == "C:\\Users\\ann\\.qoder\\settings.json"
    assert json.loads(data) == {"general": {"enableAutoUpdate": False}}
    assert mode == 0o600
    assert notes == [f"turned Qoder CLI's updater off in {path}"]
