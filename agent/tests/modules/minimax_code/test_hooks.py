"""MiniMax Code's part of the shared runner: npm installs it into each account, its ``cli.js`` run by the module's Node.js, the launcher setting nothing.

What these pin: the hooks name the program, the launcher's variables and
the installer; npm runs as the account under the module's own unit, package
and codes; the launcher starts the running account's own copy.
"""

import json
import os

import pytest

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.minimax_code.config import MinimaxCodeConfig
from neutrino_agent.modules.minimax_code.hooks import (
    MinimaxCodeHooks,
    MinimaxCodeInstall,
)
from neutrino_agent.modules.shared.account_service import AccountEntry, ServiceMachine
from neutrino_agent.modules.shared.subprocess_run import CommandResult
from neutrino_agent.platforms.base import AgentPlatform

VERSION = "1.0.0"
RECIPE = {
    "runner": "minimax_code",
    "method": "hub",
    "params": {
        "version": VERSION,
        "artifacts": [
            {"name": "node", "kind": "tar_gz", "directory": "node"},
            {
                "name": "minimax_code",
                "kind": "npm",
                "package": "@minimax-ai/code",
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
    module_dir = str(tmp_path / "state" / "minimax_code")
    os.makedirs(os.path.join(module_dir, "node", "bin"), exist_ok=True)
    open(os.path.join(module_dir, "node", "bin", "node"), "w").close()
    recorder = Recorder()
    install = MinimaxCodeInstall(platform=Platform(os_name), log=lambda line: None)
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
    assert MinimaxCodeHooks.name == "minimax_code"
    assert MinimaxCodeHooks.program == "mcode"
    assert MinimaxCodeHooks.launcher_variables == ()
    assert MinimaxCodeHooks.installer_class is MinimaxCodeInstall
    assert MinimaxCodeHooks.config_class is MinimaxCodeConfig
    assert MinimaxCodeInstall.is_entry_run_by_node is True


def test_npm_runs_as_the_account_under_the_module_s_unit_and_package(
    tmp_path, monkeypatch
):
    install, entry, recorder = install_for(tmp_path)
    monkeypatch.setattr(
        install, "_attempts", lambda: [("https://registry.npmjs.org", {})]
    )
    parsed = MinimaxCodeConfig.from_dict({"accounts": [{"account": "ann"}]})

    notes = install.prepare(None, parsed.accounts[0], entry)

    started = [call for call in recorder.calls if call[0] == "systemd-run"]
    assert len(started) == 1
    command = started[0]
    assert "--unit=neutrino_minimax_code_install_ann.service" in command
    assert "@minimax-ai/code@" + VERSION in command
    assert (
        os.path.join(entry.home, ".local/share/neutrino/agent/minimax_code/npm")
        in command
    )
    assert notes == ["installed MiniMax Code for ann"]


def test_a_failed_npm_is_the_module_s_code(tmp_path, monkeypatch):
    install, entry, recorder = install_for(tmp_path)
    monkeypatch.setattr(
        install, "_attempts", lambda: [("https://registry.npmjs.org", {})]
    )
    recorder.failing = "systemd-run"
    parsed = MinimaxCodeConfig.from_dict({"accounts": [{"account": "ann"}]})

    with pytest.raises(ModuleApplyError) as raised:
        install.prepare(None, parsed.accounts[0], entry)

    assert raised.value.code == "minimax_code_npm_install_failed"
    assert raised.value.params["account"] == "ann"


def test_the_launcher_starts_the_account_s_own_copy(tmp_path):
    install, _, _ = install_for(tmp_path)

    lines = install.launcher_text(MinimaxCodeHooks.launcher_variables).splitlines()

    assert lines[0] == "#!/bin/sh"
    assert lines[
        -1
    ] == 'exec "{node}" "$HOME/.local/share/neutrino/agent/minimax_code/npm/node_modules/@minimax-ai/code/cli.js" "$@"'.format(
        node=install.node
    )
    assert len(lines) == 2


def test_the_windows_launcher_names_the_copy_under_the_profile(tmp_path):
    install, _, _ = install_for(tmp_path, os_name="windows")

    lines = install.launcher_text(MinimaxCodeHooks.launcher_variables).split("\r\n")

    assert lines[-3].endswith(
        '"%USERPROFILE%\\AppData\\Local\\Neutrino\\agent\\minimax_code\\npm\\node_modules\\@minimax-ai\\code\\cli.js" %*'
    )
