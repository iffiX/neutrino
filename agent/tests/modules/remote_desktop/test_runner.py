"""The Remote desktop module: one switch handed to the desktop host,
running while the copy listens, and a person's RustDesk as the row's
conflict, a package removed through the package manager and an app through
the host."""

import pytest

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.remote_desktop.config import RemoteDesktopConfig
from neutrino_agent.modules.remote_desktop.runner import RemoteDesktopModuleRunner
from neutrino_agent.platforms.base import AgentPlatform


class FakeHost:
    def __init__(self):
        self.switches = []
        self.is_listening = False
        self.is_service = False
        self.copy = {}
        self.removed = []

    def person_copy(self):
        return dict(self.copy)

    def remove_person_copy(self, copy):
        self.removed.append(dict(copy))
        self.copy = {}

    def set_switch(self, is_enabled):
        self.switches.append(is_enabled)

    def is_running(self):
        return self.is_listening

    def is_service_running(self):
        return self.is_service


class Linux(AgentPlatform):
    os_name = "linux"

    def __init__(self):
        self.removed = []

    def remove_system_packages(self, names):
        self.removed.append(list(names))
        return ""


class Mac(AgentPlatform):
    os_name = "darwin"


@pytest.fixture()
def runner():
    made = RemoteDesktopModuleRunner(platform=Linux(), log=lambda message: None)
    made.host = FakeHost()
    made.bind_host(made.host)
    return made


def test_the_switch_reaches_the_host(runner):
    runner.apply({"is_enabled": True})
    runner.apply({"is_enabled": False})
    runner.apply({})

    assert runner.host.switches == [True, False, False]


@pytest.mark.parametrize(
    "data, expected",
    [({"is_enabled": True}, True), ({"is_enabled": "yes"}, False), (None, False)],
)
def test_only_a_true_switch_reads_as_on(data, expected):
    assert RemoteDesktopConfig.from_dict(data).is_enabled is expected


def test_the_module_runs_while_its_service_runs_with_nobody_at_the_screen(runner):
    """A headless machine with the switch on: nothing listens, the service
    runs, and the module reads running."""
    assert runner.verify({}) is True
    assert runner.is_active() is False

    runner.host.is_service = True

    assert runner.is_active() is True


def test_a_runner_with_no_host_yet_refuses_with_a_code():
    unbound = RemoteDesktopModuleRunner(platform=Linux(), log=lambda message: None)

    with pytest.raises(ModuleApplyError) as raised:
        unbound.apply({"is_enabled": True})

    assert raised.value.code == "rdp_takeover_failed"
    assert unbound.is_active() is False


def test_its_journal_is_rustdesks_unit_on_linux_only(runner):
    mac = RemoteDesktopModuleRunner(platform=Mac(), log=lambda message: None)

    assert runner.journal_units() == ["rustdesk.service"]
    assert mac.journal_units() == []


def test_no_person_s_rustdesk_is_no_conflict(runner):
    assert runner.conflict() == {}
    runner.remove_conflict()
    assert runner.host.removed == []


def test_a_packaged_rustdesk_is_the_conflict_and_goes_by_the_package_manager(
    runner,
):
    runner.host.copy = {"package": "rustdesk", "version": "1.4.2", "source": "package"}
    assert runner.conflict() == {
        "name": "RustDesk",
        "version": "1.4.2",
        "source": "package",
    }

    def gone(names):
        runner._platform.removed.append(list(names))
        runner.host.copy = {}
        return ""

    runner._platform.remove_system_packages = gone
    runner.remove_conflict()

    assert runner._platform.removed == [["rustdesk"]]
    assert runner.host.removed == []


def test_an_app_goes_through_the_host(runner):
    runner.host.copy = {
        "app": "/Applications/RustDesk.app",
        "version": "1.4.2",
        "source": "app",
    }

    runner.remove_conflict()

    assert runner.host.removed == [runner.host.removed[0]]
    assert runner.conflict() == {}


def test_a_copy_that_stands_after_its_removal_fails_the_step(runner):
    runner.host.copy = {"package": "rustdesk", "version": "1.4.2", "source": "package"}

    with pytest.raises(ModuleApplyError) as failed:
        runner.remove_conflict()

    assert failed.value.code == "conflict_remove_failed"
