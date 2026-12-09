"""pi's part of the shared runner: its program at the package's top and a launcher that turns the version check off."""

import pytest

from neutrino_agent.modules.pi.hooks import PiHooks
from neutrino_agent.platforms.base import AgentPlatform


class Platform(AgentPlatform):
    def __init__(self, os_name):
        self.os_name = os_name


@pytest.mark.parametrize(
    "os_name, program", [("linux", "pi"), ("darwin", "pi"), ("windows", "pi.exe")]
)
def test_the_program_is_pi(os_name, program):
    assert PiHooks(platform=Platform(os_name)).program_parts() == (program,)


def test_the_launcher_turns_the_version_check_off():
    assert PiHooks.name == PiHooks.runner == "pi"
    assert PiHooks.program == "pi"
    assert PiHooks.launcher_variables == (("PI_SKIP_VERSION_CHECK", "1"),)
    assert PiHooks.home_variable == ""
    assert PiHooks.version_argument == ""
