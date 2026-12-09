"""The parts of ``packaging/ci/check_cc_switch.py`` that run without the
binary: the run directory and the environment every command gets.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

CHECK_CC_SWITCH = (
    Path(__file__).resolve().parents[3] / "packaging" / "ci" / "check_cc_switch.py"
)


@pytest.fixture(scope="module")
def check():
    spec = importlib.util.spec_from_file_location("ci_check_cc_switch", CHECK_CC_SWITCH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_relative_run_directory_gives_every_command_an_absolute_home(
    check, tmp_path, monkeypatch
):
    seen = []

    class Recorded:
        def __init__(self, binary, run_dir):
            seen.append(check.environment(run_dir / "home"))
            self.apps = []

        def run(self):
            return []

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(check, "unpack", lambda archive, run_dir: run_dir / "bin")
    monkeypatch.setattr(check, "Check", Recorded)
    monkeypatch.setattr(
        sys, "argv", ["check_cc_switch.py", "ccs.tar.gz", "--run-dir", "check"]
    )

    assert check.main() == 0

    (variables,) = seen
    assert variables["HOME"] == str(tmp_path / "check" / "home")
    assert Path(variables["CC_SWITCH_CONFIG_DIR"]).is_absolute()
