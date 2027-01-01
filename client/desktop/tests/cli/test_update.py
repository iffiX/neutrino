"""``nclient update``: the Update card's two presses. ``check`` waits for the
check's job and prints the versions; ``install`` checks, asks its ``[y/N]``
unless ``--yes``, posts the update, and says the installer took over once the
job ends or the client stops answering; a failure prints its code's words."""

import pytest

from neutrino_client.cli import update, wording
from tests.cli.conftest import _SocketPlatform

NEWER = {"version": "0.7.0", "job": "", "checked_at": 1000.0, "last_error": None}
NEWEST = {"version": "", "job": "", "checked_at": 1000.0, "last_error": None}


@pytest.fixture
def updating(running, monkeypatch):
    monkeypatch.setattr(update, "detect_platform", _SocketPlatform)
    monkeypatch.setattr(update, "UPDATE_POLL_S", 0)
    running.state["version"] = "0.6.4"
    running.state["client_update"] = dict(NEWER)
    return running


def test_check_prints_the_newer_client(updating, capsys):
    assert update.main_check() == 0

    assert updating.posts("/api/client/check") == [{}]
    assert capsys.readouterr().out.strip() == "this client is 0.6.4; 0.7.0 is out"


def test_check_on_the_newest_says_so(updating, capsys):
    updating.state["client_update"] = dict(NEWEST)

    assert update.main_check() == 0

    assert capsys.readouterr().out.strip() == (
        "this client is 0.6.4, the newest version"
    )


def test_check_waits_for_its_job(updating, capsys):
    updating.state["client_update"] = dict(NEWER, version="", job="checking")
    turns = []

    def settle(state):
        turns.append(1)
        if len(turns) > 2:
            state["client_update"] = dict(NEWER)

    updating.on_state = settle

    assert update.main_check() == 0
    assert "0.7.0 is out" in capsys.readouterr().out


def test_a_failed_check_prints_its_code_and_exits_1(updating, capsys):
    updating.state["client_update"] = dict(
        NEWEST, last_error={"code": "update_not_packaged", "params": {}}
    )

    assert update.main_check() == 1

    assert capsys.readouterr().err.strip() == wording.word_code("update_not_packaged")


def test_install_asks_first_and_a_no_changes_nothing(updating, monkeypatch, capsys):
    monkeypatch.setattr(wording, "is_confirmed", lambda question: False)

    assert update.main_install() == 1

    assert updating.posts("/api/client/update") == []
    assert "nothing changed" in capsys.readouterr().out


def test_install_with_yes_posts_the_update_and_hands_it_over(updating, capsys):
    def install(state):
        state["client_update"] = dict(NEWER)

    updating.on_state = install

    assert update.main_install(is_forced=True) == 0

    assert updating.posts("/api/client/update") == [{}]
    out = capsys.readouterr().out
    assert "downloading 0.7.0" in out
    assert "the system's installer took 0.7.0" in out


def test_a_client_that_stops_answering_was_closed_by_the_installer(updating, capsys):
    def answer_update(body):
        updating.is_running = False
        return 200, {}

    updating.answers["/api/client/update"] = answer_update

    assert update.main_install(is_forced=True) == 0

    assert "the system's installer took 0.7.0" in capsys.readouterr().out


def test_an_update_that_fails_prints_its_code(updating, capsys):
    def answer_update(body):
        updating.state["client_update"] = dict(
            NEWER, last_error={"code": "update_declined", "params": {}}
        )
        return 200, {}

    updating.answers["/api/client/update"] = answer_update

    assert update.main_install(is_forced=True) == 1

    assert capsys.readouterr().err.strip() == wording.word_code("update_declined")


def test_an_update_cancelled_in_the_window_installs_nothing(
    updating, capsys, monkeypatch
):
    def answer_update(body):
        updating.state["client_update"] = dict(
            NEWER, job="updating", download={"received_bytes": 1}
        )
        return 200, {}

    updating.answers["/api/client/update"] = answer_update
    monkeypatch.setattr(
        update.time,
        "sleep",
        lambda seconds: updating.state.update(client_update=dict(NEWER)),
    )

    assert update.main_install(is_forced=True) == 1

    assert "took" not in capsys.readouterr().out


def test_install_on_the_newest_installs_nothing(updating):
    updating.state["client_update"] = dict(NEWEST)

    assert update.main_install(is_forced=True) == 0

    assert updating.posts("/api/client/update") == []
