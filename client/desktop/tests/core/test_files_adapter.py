"""The files adapter in the client daemon: tun2socks on the adapter for the holder.

tun2socks is a fake process and giving the adapter its address a recorded
call, so the whole state machine runs here: up starts tun2socks towards the
endpoint and gives the adapter its address, the same up again changes
nothing, another endpoint restarts it, down ends it, and every failure is
the one refusal with what failed. No answer and no log line carries the
user name or the password. The adapter is taken down within a tick once no
client holds the machine, and stays up while one does.
"""

import pytest

from neutrino_client.core.files_adapter import (
    FilesAdapterRoot,
    adapter_carries,
    tun2socks_command,
)

UP = {"verb": "files_up", "port": 40001, "user": "u1", "password": "p-Secret_1"}


def answered():
    """A probe through the adapter that is answered at once."""
    return True


class FakeTun2socks:
    def __init__(self, argv, env):
        self.argv = argv
        self.env = env
        self.status = None
        self.stdout = None
        self.pid = 7

    def poll(self):
        return self.status

    def terminate(self):
        self.status = -15

    def kill(self):
        self.status = -9

    def wait(self, timeout=None):
        return self.status


class Adapter:
    """Records each time the adapter is given its address."""

    def __init__(self):
        self.count = 0
        self.error = None

    def configure(self):
        self.count += 1
        if self.error is not None:
            raise self.error


@pytest.fixture
def started():
    return []


@pytest.fixture
def adapter():
    return Adapter()


@pytest.fixture
def lines():
    return []


@pytest.fixture
def daemon(started, adapter, lines):
    def start(argv, env):
        process = FakeTun2socks(argv, env)
        started.append(process)
        return process

    return FilesAdapterRoot(
        tun2socks_path="C:\\nc\\bin\\tun2socks.exe",
        configure_adapter=adapter.configure,
        log=lines.append,
        start_process=start,
        probe=answered,
    )


def test_tun2socks_runs_on_the_adapter_towards_the_endpoint():
    assert tun2socks_command("t.exe", port=40001, user="u1", password="pw") == [
        "t.exe",
        "--device",
        "tun://neutrino_files",
        "--proxy",
        "socks5://u1:pw@127.0.0.1:40001",  # scan: allow
        "--mtu",
        "1500",
        "--loglevel",
        "warn",
    ]


def test_nothing_runs_until_the_holder_asks(daemon, started):
    assert daemon.command() is None
    assert daemon.status() == {"is_up": False, "port": 0}
    assert started == []


def test_up_starts_tun2socks_and_gives_the_adapter_its_address(
    daemon, started, adapter, lines
):
    answer = daemon.up(dict(UP))

    assert answer == {"is_up": True, "port": 40001}
    (process,) = started
    assert process.argv == tun2socks_command(
        "C:\\nc\\bin\\tun2socks.exe", port=40001, user="u1", password="p-Secret_1"
    )
    assert adapter.count == 1
    assert "p-Secret_1" not in repr(answer)
    assert not any("p-Secret_1" in line or "u1:" in line for line in lines)
    assert "up for the endpoint on 127.0.0.1:40001" in lines


def test_the_same_up_again_changes_nothing(daemon, started, adapter):
    daemon.up(dict(UP))
    answer = daemon.up(dict(UP))

    assert answer == {"is_up": True, "port": 40001}
    assert len(started) == 1
    assert adapter.count == 1


def test_another_endpoint_restarts_tun2socks_for_the_one_that_asked_last(
    daemon, started, adapter
):
    daemon.up(dict(UP))
    answer = daemon.up(dict(UP, port=40002, password="p2"))

    assert answer == {"is_up": True, "port": 40002}
    assert len(started) == 2
    assert started[0].status == -15
    assert "socks5://u1:p2@127.0.0.1:40002" in started[1].argv  # scan: allow
    assert adapter.count == 2


def test_down_ends_tun2socks(daemon, started, lines):
    daemon.up(dict(UP))
    answer = daemon.down()

    assert answer == {"is_up": False, "port": 0}
    assert started[0].status == -15
    assert daemon.command() is None
    assert lines[-1] == "down"


@pytest.mark.parametrize(
    "request_",
    [
        dict(UP, port=0),
        dict(UP, port=65536),
        dict(UP, port=-1),
        dict(UP, port=True),
        dict(UP, port="40001"),
        dict(UP, user=""),
        dict(UP, user="u" * 129),
        dict(UP, user=7),
        dict(UP, password="has space"),
        dict(UP, password="has@at"),
        {"verb": "files_up"},
    ],
)
def test_a_request_of_another_shape_is_refused(daemon, started, request_):
    assert daemon.up(request_) == {
        "code": "files_adapter_unavailable",
        "params": {"detail": "request_invalid"},
    }
    assert started == []


def test_an_install_with_no_tun2socks_is_refused(adapter, lines):
    daemon = FilesAdapterRoot(
        tun2socks_path="",
        configure_adapter=adapter.configure,
        log=lines.append,
        probe=answered,
    )

    assert daemon.up(dict(UP)) == {
        "code": "files_adapter_unavailable",
        "params": {"detail": "bundle_missing"},
    }
    assert "no tun2socks in this install" in lines


def test_a_tun2socks_that_cannot_start_is_refused(adapter, lines):
    def refuse(argv, env):
        raise OSError("not a valid Win32 application")

    daemon = FilesAdapterRoot(
        tun2socks_path="t.exe",
        configure_adapter=adapter.configure,
        log=lines.append,
        start_process=refuse,
        probe=answered,
    )

    assert daemon.up(dict(UP)) == {
        "code": "files_adapter_unavailable",
        "params": {"detail": "tun2socks_not_started"},
    }
    assert "tun2socks could not start: not a valid Win32 application" in lines
    assert adapter.count == 0
    assert daemon.command() is None


def test_an_adapter_that_cannot_take_its_address_ends_tun2socks(
    daemon, started, adapter, lines
):
    adapter.error = OSError("the adapter neutrino_files is not up")

    answer = daemon.up(dict(UP))

    assert answer == {
        "code": "files_adapter_unavailable",
        "params": {"detail": "the adapter neutrino_files is not up"},
    }
    assert started[0].status == -15
    assert daemon.status() == {"is_up": False, "port": 0}
    assert (
        "the adapter could not be given its address: "
        "the adapter neutrino_files is not up"
    ) in lines


def test_a_tun2socks_that_ended_and_came_back_gets_the_address_again(
    daemon, started, adapter, lines
):
    daemon.up(dict(UP))
    started[0].status = 2

    assert daemon.status()["is_up"] is False
    daemon.supervisor.tick()
    daemon.supervisor.apply()
    daemon.tick()

    assert len(started) == 2
    assert adapter.count == 2
    assert daemon.status() == {"is_up": True, "port": 40001}
    assert "the adapter has its address again" in lines


def test_a_tick_with_nothing_due_does_nothing(daemon, adapter):
    daemon.tick()
    daemon.up(dict(UP))
    daemon.tick()

    assert adapter.count == 1


def test_a_started_tun2socks_is_tied_to_the_daemon(adapter):
    tied = []
    daemon = FilesAdapterRoot(
        tun2socks_path="t.exe",
        configure_adapter=adapter.configure,
        bind_child=tied.append,
        log=print,
        start_process=FakeTun2socks,
        probe=answered,
    )

    daemon.up(dict(UP))

    assert len(tied) == 1 and tied[0].argv[0] == "t.exe"


def test_a_stop_ends_tun2socks_and_serves_nobody(daemon, started):
    daemon.up(dict(UP))
    daemon.stop()

    assert started[0].status == -15
    assert daemon.status() == {"is_up": False, "port": 0}


class Clock:
    """Time that moves only when a probe or a pause spends it."""

    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class LateProbe:
    """Lost for the first probes, then answered, each probe spending its timeout."""

    def __init__(self, clock, lost):
        self.clock = clock
        self.lost = lost
        self.count = 0

    def __call__(self):
        self.count += 1
        self.clock.now += 2
        return self.count > self.lost


def test_up_is_answered_only_once_a_connection_through_the_adapter_is(
    started, adapter, lines
):
    """For some seconds after its address the adapter loses what it accepts,
    and a mount sent then fails as a refused login."""
    clock = Clock()
    probe = LateProbe(clock, lost=3)
    daemon = FilesAdapterRoot(
        tun2socks_path="t.exe",
        configure_adapter=adapter.configure,
        log=lines.append,
        start_process=FakeTun2socks,
        probe=probe,
        clock=clock,
        sleep=clock.sleep,
    )

    answer = daemon.up(dict(UP))

    assert answer == {"is_up": True, "port": 40001}
    assert probe.count == 4
    assert "the adapter carries connections after 9.5 s" in lines


def test_an_adapter_that_never_carries_a_connection_is_refused(adapter, lines):
    clock = Clock()
    processes = []

    def start(argv, env):
        processes.append(FakeTun2socks(argv, env))
        return processes[-1]

    daemon = FilesAdapterRoot(
        tun2socks_path="t.exe",
        configure_adapter=adapter.configure,
        log=lines.append,
        start_process=start,
        probe=LateProbe(clock, lost=1000),
        clock=clock,
        sleep=clock.sleep,
    )

    answer = daemon.up(dict(UP))

    assert answer == {
        "code": "files_adapter_unavailable",
        "params": {"detail": "the adapter neutrino_files carries no connection"},
    }
    assert processes[0].status == -15
    assert daemon.status() == {"is_up": False, "port": 0}


class ProbeSocket:
    def __init__(self, outcome):
        self.outcome = outcome
        self.timeouts = []
        self.is_closed = False

    def settimeout(self, value):
        self.timeouts.append(value)

    def recv(self, size):
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        return self.outcome

    def close(self):
        self.is_closed = True


@pytest.mark.parametrize(
    "outcome, is_carried",
    [
        (b"", True),
        (ConnectionResetError(10054, "reset"), True),
        (TimeoutError("timed out"), False),
    ],
)
def test_the_probe_counts_an_ended_connection_and_not_a_silent_one(outcome, is_carried):
    dialled = []
    connection = ProbeSocket(outcome)

    def dial(address, timeout):
        dialled.append((address, timeout))
        return connection

    assert adapter_carries(dial) is is_carried
    assert dialled == [(("198.19.255.254", 9), 2)]  # scan: allow
    assert connection.is_closed


def test_a_probe_that_cannot_connect_is_not_carried():
    def dial(address, timeout):
        raise OSError("no route")

    assert adapter_carries(dial) is False


def held_daemon(started, adapter, lines, is_held):
    def start(argv, env):
        process = FakeTun2socks(argv, env)
        started.append(process)
        return process

    return FilesAdapterRoot(
        tun2socks_path="C:\\nc\\bin\\tun2socks.exe",
        configure_adapter=adapter.configure,
        log=lines.append,
        start_process=start,
        probe=answered,
        is_held=is_held,
    )


def test_a_holder_that_ended_without_down_frees_the_adapter_within_a_tick(
    started, adapter, lines
):
    held = [True]
    daemon = held_daemon(started, adapter, lines, lambda: held[0])
    daemon.up(dict(UP))
    held[0] = False

    daemon.tick()

    assert started[0].status == -15
    assert daemon.status() == {"is_up": False, "port": 0}
    assert "the client the adapter served has ended" in lines


def test_the_adapter_stays_up_while_a_client_holds_the_machine(started, adapter, lines):
    daemon = held_daemon(started, adapter, lines, lambda: True)
    daemon.up(dict(UP))

    daemon.tick()

    assert started[0].status is None
    assert daemon.status() == {"is_up": True, "port": 40001}


def test_a_tick_with_the_adapter_down_asks_nobody_who_holds(started, adapter, lines):
    asked = []
    daemon = held_daemon(started, adapter, lines, lambda: asked.append(1) or False)

    daemon.tick()

    assert asked == [] and started == []
