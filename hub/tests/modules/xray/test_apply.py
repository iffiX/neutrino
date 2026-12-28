"""Believing a restart of xray.

Two things say a configuration is good and neither of them is: ``xray run
-test`` builds the whole server without binding a single listener, and the unit
is ``Type=simple``, so systemd reports the restart done at fork. A port
something else holds passes both, and the panel used to report the apply a
success with no proxy running at all.
"""

import os
import stat

import pytest

from neutrino_hub.modules.xray import apply as apply_module
from neutrino_hub.modules.xray.apply import XrayConfigApplier
from neutrino_hub.utils import json_file
from neutrino_hub.utils.subprocess_run import CommandResult

JOURNAL = "failed to listen on 0.0.0.0:1080: address already in use"


def _answering(monkeypatch, *, state: str, journal: str = JOURNAL):
    monkeypatch.setattr(apply_module.time, "sleep", lambda seconds: None)

    def fake_run(command, **kwargs):
        output = state if command[0] == "systemctl" else journal
        return CommandResult(command=command, exit_code=0, stdout=output, stderr="")

    monkeypatch.setattr(apply_module, "run", fake_run)
    return XrayConfigApplier()


def test_a_service_that_stayed_up_is_believed(monkeypatch):
    _answering(monkeypatch, state="active").confirm_running()


def test_a_service_that_died_after_the_restart_fails_the_apply(monkeypatch):
    with pytest.raises(RuntimeError):
        _answering(monkeypatch, state="failed").confirm_running()


def test_the_reason_it_died_is_carried_out_of_its_journal(monkeypatch):
    """The port it could not take is named there and nowhere else."""
    with pytest.raises(RuntimeError) as failure:
        _answering(monkeypatch, state="failed").confirm_running()

    assert "address already in use" in str(failure.value)


def test_an_empty_journal_still_reports_the_failure(monkeypatch):
    with pytest.raises(RuntimeError) as failure:
        _answering(monkeypatch, state="failed", journal="").confirm_running()

    assert "no reason" in str(failure.value)


# --- outside Linux ------------------------------------------------------------


def _refusing(command, **kwargs):
    if command[0] in ("systemctl", "journalctl"):
        raise AssertionError(f"ran {command}")
    return CommandResult(command=command, exit_code=0, stdout="", stderr="")


def test_elsewhere_the_restart_goes_through_the_controller(
    elsewhere, fake_controller, monkeypatch
):
    monkeypatch.setattr(apply_module, "run", _refusing)

    XrayConfigApplier().restart()

    assert fake_controller.verbs() == [("restart", "xray")]
    assert XrayConfigApplier().is_running()


def test_elsewhere_a_child_that_died_names_its_log(
    elsewhere, fake_controller, monkeypatch
):
    monkeypatch.setattr(apply_module, "run", _refusing)
    monkeypatch.setattr(apply_module.time, "sleep", lambda seconds: None)
    fake_controller.journals["xray"] = JOURNAL

    with pytest.raises(RuntimeError) as failure:
        XrayConfigApplier().confirm_running()

    assert "address already in use" in str(failure.value)
    assert ("journal", "xray") in fake_controller.calls


def test_elsewhere_a_child_that_runs_is_believed(
    elsewhere, fake_controller, monkeypatch
):
    monkeypatch.setattr(apply_module, "run", _refusing)
    monkeypatch.setattr(apply_module.time, "sleep", lambda seconds: None)
    fake_controller.active.add("xray")

    XrayConfigApplier().confirm_running()


# --- the written configuration ------------------------------------------------


class _Group:
    gr_gid = os.getgid()


def _writing(monkeypatch, tmp_path, *, is_on_linux: bool):
    path = tmp_path / "xray_config.json"
    monkeypatch.setattr(apply_module, "XRAY_CONFIG_PATH", path)
    monkeypatch.setattr(apply_module, "is_linux", lambda: is_on_linux)
    monkeypatch.setattr(XrayConfigApplier, "validate", lambda self, config: None)
    looked_up = []

    def group_named(name):
        looked_up.append(name)
        return _Group()

    monkeypatch.setattr(json_file.grp, "getgrnam", group_named)
    XrayConfigApplier().write({"outbounds": []})
    return path, looked_up


def test_on_linux_the_configuration_is_read_by_xrays_group_alone(monkeypatch, tmp_path):
    path, looked_up = _writing(monkeypatch, tmp_path, is_on_linux=True)

    assert stat.S_IMODE(path.stat().st_mode) == 0o640
    assert looked_up == ["xray"]


def test_elsewhere_the_configuration_is_roots_alone(monkeypatch, tmp_path):
    path, looked_up = _writing(monkeypatch, tmp_path, is_on_linux=False)

    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert looked_up == []


def test_the_copy_xray_tests_is_roots_alone(monkeypatch, tmp_path):
    path = tmp_path / "xray_config.json"
    monkeypatch.setattr(apply_module, "XRAY_CONFIG_PATH", path)
    modes = []

    def fake_run(command, **kwargs):
        modes.append(stat.S_IMODE(os.stat(command[-1]).st_mode))
        return CommandResult(command=command, exit_code=0, stdout="", stderr="")

    monkeypatch.setattr(apply_module, "run", fake_run)
    XrayConfigApplier().validate({"outbounds": []})
    XrayConfigApplier().warnings({"outbounds": []})

    assert modes == [0o600, 0o600]
