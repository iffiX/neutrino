"""Antigravity CLI's part of the shared runner: the launcher ``agy`` starts the archive's ``antigravity`` with the automatic update off, and the version is what it prints."""

import pytest

from neutrino_agent.modules.agy.hooks import AgyHooks
from neutrino_agent.platforms.base import AgentPlatform


class Platform(AgentPlatform):
    def __init__(self, os_name):
        self.os_name = os_name


@pytest.mark.parametrize(
    "os_name, program",
    [
        ("linux", "antigravity"),
        ("darwin", "antigravity"),
        ("windows", "antigravity.exe"),
    ],
)
def test_the_launcher_agy_starts_the_archive_s_antigravity(os_name, program):
    assert AgyHooks(platform=Platform(os_name)).program_parts() == (program,)


def test_the_launcher_turns_the_automatic_update_off_and_the_version_is_printed():
    assert AgyHooks.name == AgyHooks.runner == "agy"
    assert AgyHooks.program == "agy"
    assert AgyHooks.launcher_variables == (("AGY_CLI_DISABLE_AUTO_UPDATE", "true"),)
    assert AgyHooks.version_argument == "--version"
    assert AgyHooks.home_variable == ""
