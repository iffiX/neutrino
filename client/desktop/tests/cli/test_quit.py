"""``nclient quit``: the ask that stops the running client.

The resident does the stopping itself; this command only carries the ask
over the control socket and words what came back. Nothing running is an
honest line, not a failure of this machine.
"""

import pytest

from neutrino_client.cli import quit as quit_cli
from neutrino_client.cli import wording
from neutrino_client.control import routes
from neutrino_client.control.server import ControlServer
from neutrino_client.exceptions import ControlSocketUnavailableError
from tests.conftest import FakeClientPlatform, FakeResident, discard


@pytest.fixture
def platform(monkeypatch):
    platform = FakeClientPlatform()
    monkeypatch.setattr(quit_cli, "detect_platform", lambda: platform)
    return platform


@pytest.fixture
def resident(platform, monkeypatch):
    """A live resident on this person's socket, its process end recorded."""
    monkeypatch.setattr(routes, "QUIT_ANSWER_GRACE_S", 0)
    monkeypatch.setattr(routes, "end_process", lambda: None)
    resident = FakeResident()
    server = ControlServer(
        resident=resident,
        platform=platform,
        log=discard,
        socket_path=platform.control_socket_path(),
    )
    assert server.start()
    yield resident
    server.stop()


def test_the_running_client_is_asked_to_quit(resident, capsys):
    assert quit_cli.main() == 0

    assert resident.is_shut_down.wait(timeout=5)
    assert capsys.readouterr().out.strip() == wording.line("quit_asked")


def test_nothing_running_is_said_plainly(platform, capsys):
    assert quit_cli.main() == 1

    assert capsys.readouterr().err.strip() == wording.word_code("client_not_running")


def test_a_refusal_is_worded_from_its_code(resident, platform, capsys):
    platform.peer = {"account": "bob", "uid": 1001, "is_same_user": False}

    assert quit_cli.main() == 1

    assert wording.word_code("control_peer_refused") in capsys.readouterr().err
    assert resident.shutdowns == 0


def test_a_platform_without_a_socket_is_refused(monkeypatch, capsys):
    class NoSocketPlatform(FakeClientPlatform):
        def control_socket_path(self):
            raise ControlSocketUnavailableError("none")

    monkeypatch.setattr(quit_cli, "detect_platform", NoSocketPlatform)

    assert quit_cli.main() == 1
    assert wording.word_code("control_socket_unavailable") in capsys.readouterr().err


def test_an_installer_asks_for_the_client_to_come_back(resident):
    assert quit_cli.main(is_upgrade=True) == 0

    assert resident.is_shut_down.wait(timeout=5)
    assert resident.relaunches == 1


def test_a_plain_quit_arranges_no_return(resident):
    assert quit_cli.main() == 0

    assert resident.is_shut_down.wait(timeout=5)
    assert resident.relaunches == 0


def test_with_none_of_its_own_it_asks_the_client_that_holds_the_machine(
    platform, monkeypatch, capsys, tmp_path
):
    """An installer runs as whichever administrator started it; the client it
    must ask is the one running, whoever's it is."""
    monkeypatch.setattr(routes, "QUIT_ANSWER_GRACE_S", 0)
    monkeypatch.setattr(routes, "end_process", lambda: None)
    resident = FakeResident()
    holder_socket = str(tmp_path / "lab.sock")
    server = ControlServer(
        resident=resident, platform=platform, log=discard, socket_path=holder_socket
    )
    assert server.start()
    monkeypatch.setattr(
        wording, "ask_hold", lambda verb: {"holder": "lab", "is_holder": False}
    )
    named = []

    def path_of(account):
        named.append(account)
        return holder_socket

    platform.control_socket_path_of = path_of
    try:
        assert quit_cli.main(is_upgrade=True) == 0
        assert resident.is_shut_down.wait(timeout=5)
    finally:
        server.stop()

    assert named == ["lab"]
    assert resident.relaunches == 1
    assert capsys.readouterr().out.strip() == wording.line("quit_asked")


def test_a_holders_client_it_cannot_reach_is_named(platform, monkeypatch, capsys):
    monkeypatch.setattr(
        wording, "ask_hold", lambda verb: {"holder": "lab", "is_holder": False}
    )

    assert quit_cli.main() == 1

    assert capsys.readouterr().err.strip() == wording.word_code(
        "client_held", {"account": "lab"}
    )


def test_the_holders_pipe_is_asked_as_that_accounts(platform, monkeypatch):
    """The pipe is used only while the holder's SID owns it."""
    monkeypatch.setattr(
        wording, "ask_hold", lambda verb: {"holder": "lab", "is_holder": False}
    )
    asked = []

    def answer(**kwargs):
        asked.append(kwargs)
        if not kwargs.get("account"):
            raise OSError("nothing answers")
        return 200, {}

    monkeypatch.setattr(quit_cli.client, "request", answer)
    platform.control_socket_path_of = "holder-{}.sock".format

    assert quit_cli.main() == 0

    assert [held.get("account", "") for held in asked] == ["", "lab"]
