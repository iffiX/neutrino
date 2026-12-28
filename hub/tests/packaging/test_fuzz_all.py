"""The fuzz run's target list: every ``func Fuzz`` of the Go modules' tests."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "packaging" / "ci" / "fuzz_all.py"


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("ci_fuzz_all", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_each_target_is_found_with_its_module_and_package(script, tmp_path):
    (tmp_path / "transport" / "knock").mkdir(parents=True)
    (tmp_path / "transport" / "knock" / "knock_test.go").write_text(
        "package knock\n\nfunc FuzzParse(f *testing.F) {}\nfunc TestParse(t *testing.T) {}\n"
    )
    (tmp_path / "client" / "android" / "engine").mkdir(parents=True)
    (tmp_path / "client" / "android" / "engine" / "control_channel_test.go").write_text(
        "package engine\n\nfunc FuzzControlChannelRead(f *testing.F) {}\n"
    )
    (tmp_path / "agent" / "sshserver").mkdir(parents=True)

    assert script.find_targets(tmp_path) == [
        ("transport", "knock", "FuzzParse"),
        ("client/android/engine", ".", "FuzzControlChannelRead"),
    ]


def test_the_tree_has_a_target_in_each_module(script):
    modules = {
        module for module, _package, _name in script.find_targets(script.REPO_ROOT)
    }

    assert modules == set(script.FUZZ_MODULES)
