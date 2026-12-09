"""``nclient update-runner``: the package tool under pkexec, its exit status
written beside the package, and the new client started again, apart, only
after a 0."""

import subprocess

from neutrino_client.cli import update_runner
from neutrino_client.platforms import linux


class Recorder:
    """Stands in for ``subprocess.run`` and ``subprocess.Popen``."""

    def __init__(self, status: int):
        self.status = status
        self.ran = []
        self.started = []

    def run(self, argv, **kwargs):
        self.ran.append(list(argv))
        return subprocess.CompletedProcess(argv, self.status)

    def popen(self, argv, **kwargs):
        self.started.append((list(argv), kwargs))


def recorder_for(monkeypatch, status: int) -> Recorder:
    recorder = Recorder(status)
    monkeypatch.setattr(update_runner.subprocess, "run", recorder.run)
    monkeypatch.setattr(update_runner.subprocess, "Popen", recorder.popen)
    return recorder


def test_a_successful_install_starts_the_new_client_apart(monkeypatch, tmp_path):
    package = str(tmp_path / "client.deb")
    recorder = recorder_for(monkeypatch, 0)

    assert update_runner.main(kind="deb", path=package) == 0

    assert recorder.ran == [linux.update_command("deb", package)]
    assert linux.read_update_result(package) == 0
    ((argv, kwargs),) = recorder.started
    assert argv == ["/opt/neutrino/client/nclient", "gui"]
    assert kwargs["start_new_session"] is True


def test_a_declined_install_writes_its_status_and_starts_nothing(monkeypatch, tmp_path):
    package = str(tmp_path / "client.rpm")
    recorder = recorder_for(monkeypatch, 126)

    assert update_runner.main(kind="rpm", path=package) == 1

    assert linux.read_update_result(package) == 126
    assert recorder.started == []


def test_a_kind_no_family_installs_runs_nothing(monkeypatch, tmp_path):
    package = str(tmp_path / "client.msi")
    recorder = recorder_for(monkeypatch, 0)

    assert update_runner.main(kind="msi", path=package) == 1

    assert recorder.ran == []
    assert linux.read_update_result(package) == update_runner.NOT_RUN_STATUS
