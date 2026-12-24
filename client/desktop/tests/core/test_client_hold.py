"""Which client process holds the machine, as the client daemon keeps it.

Pinned here: the first installed client to ask holds; while it runs, a hold
from another account and from another process of its own account are both
refused ``client_held`` with the holder's account; the holding process
asking again keeps its hold; a process whose program is not the installed
client is refused ``client_binary_invalid`` and holds nothing, and so is
one that cannot be watched, has ended, or whose process the socket did not
read; a holder whose process has ended frees the machine at the next ask;
``holder`` tells anyone who holds and whether the asking account is it;
only the holding account and process together are the holder; and the
daemon answers ``hold`` and ``holder`` with the peer its socket read.
"""

from neutrino_client.core.client_daemon import ClientDaemon
from neutrino_client.core.client_hold import ClientHold
from tests.conftest import FakeProcessWatches, discard

LAB = {"account": "lab", "pid": 4100, "uid": 1000}
OTHER = {"account": "second", "pid": 5200, "uid": 1001}
HELD = {"code": "client_held", "params": {"account": "lab"}}
INVALID = {"code": "client_binary_invalid", "params": {}}


def make_hold(**keywords):
    watches = FakeProcessWatches(**keywords)
    return ClientHold(watch_process=watches, log=discard), watches


def test_the_first_client_holds_and_is_told_so():
    hold, _watches = make_hold()

    assert hold.handle("hold", LAB) == {"holder": "lab", "is_holder": True}
    assert hold.handle("holder", OTHER) == {"holder": "lab", "is_holder": False}
    assert hold.is_held() is True


def test_another_account_is_refused_with_the_holders_account():
    hold, _watches = make_hold()
    hold.handle("hold", LAB)

    assert hold.handle("hold", OTHER) == HELD
    assert hold.handle("holder", LAB) == {"holder": "lab", "is_holder": True}


def test_another_process_of_the_holders_account_is_refused():
    hold, watches = make_hold()
    hold.handle("hold", LAB)

    assert hold.handle("hold", {"account": "lab", "pid": 4200}) == HELD
    assert hold.holder(LAB)["pid"] == 4100
    assert watches.closed == []


def test_the_holding_process_asking_again_keeps_its_hold():
    hold, watches = make_hold()
    hold.handle("hold", LAB)

    assert hold.handle("hold", LAB) == {"holder": "lab", "is_holder": True}
    assert watches.closed == []


def test_a_program_that_is_not_the_installed_client_holds_nothing():
    hold, watches = make_hold(foreign={4100})

    assert hold.handle("hold", LAB) == INVALID
    assert hold.is_held() is False
    assert hold.holder(LAB) is None
    assert watches.closed == [4100]
    assert hold.handle("hold", OTHER) == {"holder": "second", "is_holder": True}


def test_a_process_that_ended_before_its_hold_holds_nothing():
    hold, watches = make_hold()
    watches.ended.add(4100)

    assert hold.handle("hold", LAB) == INVALID
    assert hold.is_held() is False


def test_a_process_that_cannot_be_watched_holds_nothing():
    def refuse(pid):
        raise OSError("no such process")

    hold = ClientHold(watch_process=refuse, log=discard)

    assert hold.handle("hold", LAB) == INVALID
    assert hold.is_held() is False


def test_a_program_that_cannot_be_read_holds_nothing():
    class Unreadable:
        def is_client_program(self):
            raise OSError("no such file")

        def close(self):
            pass

    hold = ClientHold(watch_process=lambda pid: Unreadable(), log=discard)

    assert hold.handle("hold", LAB) == INVALID


def test_a_peer_whose_process_was_not_read_holds_nothing():
    hold, _watches = make_hold()

    assert hold.handle("hold", {"account": "lab"}) == INVALID
    assert hold.handle("hold", {"account": "lab", "pid": True}) == INVALID
    assert hold.is_held() is False


def test_a_peer_the_socket_could_not_read_never_holds():
    hold, _watches = make_hold()

    assert hold.handle("hold", None) == {"holder": "", "is_holder": False}
    hold.handle("hold", LAB)
    assert hold.handle("hold", None) == {"holder": "lab", "is_holder": False}
    assert hold.holder(None) is None


def test_a_holder_that_ended_frees_the_machine():
    hold, watches = make_hold()
    hold.handle("hold", LAB)
    watches.ended.add(4100)

    assert hold.handle("holder", OTHER) == {"holder": "", "is_holder": False}
    assert hold.is_held() is False
    assert watches.closed == [4100]
    assert hold.handle("hold", OTHER) == {"holder": "second", "is_holder": True}


def test_only_the_holding_account_and_process_together_are_the_holder():
    hold, watches = make_hold()
    hold.handle("hold", LAB)

    assert hold.holder(LAB) == LAB
    assert hold.holder({"account": "lab", "pid": 4200}) is None
    assert hold.holder({"account": "second", "pid": 4100}) is None
    assert hold.holder({"account": "lab"}) is None
    watches.ended.add(4100)
    assert hold.holder(LAB) is None


def test_an_account_asking_about_its_own_hold_is_told_so_from_any_process():
    hold, _watches = make_hold()
    hold.handle("hold", LAB)

    answer = hold.handle("holder", {"account": "lab", "pid": 4300})

    assert answer == {"holder": "lab", "is_holder": True}


def test_closing_forgets_the_holder_and_closes_its_watch():
    hold, watches = make_hold()
    hold.handle("hold", LAB)

    hold.close()
    hold.close()

    assert hold.is_held() is False
    assert watches.closed == [4100]


def test_the_client_daemon_answers_the_hold_with_the_peer(tmp_path):
    daemon = ClientDaemon(
        state_dir=str(tmp_path / "state"),
        core_path="",
        log=discard,
        watch_process=FakeProcessWatches(),
    )

    assert daemon.handle({"verb": "hold"}, peer=LAB) == {
        "holder": "lab",
        "is_holder": True,
    }
    assert daemon.handle({"verb": "hold"}, peer=OTHER) == HELD
    assert daemon.handle({"verb": "holder"}) == {"holder": "lab", "is_holder": False}
    assert daemon.is_held() is True
