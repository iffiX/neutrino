"""Copilot CLI's part of the shared runner: its program at the package's top, a launcher that turns the automatic update off and names the package cache, its home folder's variable."""

import pytest

from neutrino_agent.modules.copilot_cli.hooks import CopilotCliHooks
from neutrino_agent.platforms.base import AgentPlatform


class Platform(AgentPlatform):
    def __init__(self, os_name):
        self.os_name = os_name


@pytest.mark.parametrize(
    "os_name, program, variable",
    [
        ("linux", "copilot", "HOME"),
        ("darwin", "copilot", "HOME"),
        ("windows", "copilot.exe", "USERPROFILE"),
    ],
)
def test_the_program_is_copilot_and_its_home_folder_s_variable(
    os_name, program, variable
):
    hooks = CopilotCliHooks(platform=Platform(os_name))

    assert hooks.program_parts() == (program,)
    assert hooks.home_variable == variable


def test_the_launcher_turns_the_automatic_update_off_and_names_the_package_cache():
    assert CopilotCliHooks.name == CopilotCliHooks.runner == "copilot_cli"
    assert CopilotCliHooks.program == "copilot"
    assert CopilotCliHooks.launcher_variables == (("COPILOT_AUTO_UPDATE", "false"),)
    assert CopilotCliHooks.path_variables == (("COPILOT_PKG_CACHE_HOME", ("package",)),)
