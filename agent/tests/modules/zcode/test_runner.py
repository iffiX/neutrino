"""ZCode's runner: a desktop program whose AppImage is ``ZCode.AppImage``."""

import os

from neutrino_agent.modules.zcode.runner import ZcodeModuleRunner
from neutrino_agent.platforms.base import AgentPlatform


class StatePlatform(AgentPlatform):
    os_name = "linux"

    def __init__(self, root):
        self.root = str(root)

    def agent_var_dir(self):
        return self.root


def test_zcode_is_a_desktop_program_kept_as_its_appimage(tmp_path):
    runner = ZcodeModuleRunner(platform=StatePlatform(tmp_path))

    assert (runner.runner, runner.name, runner.is_service) == ("zcode", "zcode", False)
    assert runner.binary_path({}, {}) == os.path.join(
        str(tmp_path), "zcode", "ZCode.AppImage"
    )
