"""Gemini CLI's part of the shared runner: the bundle run by the module's Node.js, its home folder's variable, and the updater off in the account's own settings."""

import json

import pytest

from neutrino_agent.modules.gemini_cli.hooks import GeminiCliHooks, with_updater_off
from neutrino_agent.platforms.base import AgentPlatform


class Platform(AgentPlatform):
    def __init__(self, os_name):
        self.os_name = os_name


@pytest.mark.parametrize(
    "os_name, node, variable",
    [
        ("linux", ("node", "bin", "node"), "HOME"),
        ("darwin", ("node", "bin", "node"), "HOME"),
        ("windows", ("node", "node.exe"), "USERPROFILE"),
    ],
)
def test_the_bundle_runs_on_the_module_s_node(os_name, node, variable):
    hooks = GeminiCliHooks(platform=Platform(os_name))

    assert hooks.program_parts() == ("bundle", "gemini.js")
    assert hooks.runtime_parts() == node
    assert hooks.home_variable == variable


def test_the_launcher_sets_nothing_and_the_updater_goes_off_in_the_account_s_settings():
    assert GeminiCliHooks.name == GeminiCliHooks.runner == "gemini_cli"
    assert GeminiCliHooks.program == "gemini"
    assert GeminiCliHooks.launcher_variables == ()
    assert GeminiCliHooks.path_variables == ()


def test_the_updater_goes_off_with_every_other_key_as_it_was():
    held = b'{"model": {"name": "x"}, "general": {"vimMode": true}}'

    assert json.loads(with_updater_off(held)) == {
        "model": {"name": "x"},
        "general": {
            "vimMode": True,
            "enableAutoUpdate": False,
            "enableAutoUpdateNotification": False,
        },
    }
    assert json.loads(with_updater_off(None)) == {
        "general": {"enableAutoUpdate": False, "enableAutoUpdateNotification": False}
    }
    assert with_updater_off(with_updater_off(None)) is None


@pytest.mark.parametrize(
    "held", [b"[]", b'{"general": []}', b'{\n  // mine\n  "general": {}\n}\n']
)
def test_settings_gemini_cli_cannot_take_are_refused(held):
    with pytest.raises(ValueError):
        with_updater_off(held)
