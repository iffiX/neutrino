"""``nclient gui``: the resident, walked as the person invokes it.

One process binds the socket, starts the resident and the socket server,
and runs the window on the main thread; when the loop ends everything shuts
down. The tray's Quit reaches the resident, and so does every signal that
means this process is ending. The window's own show is what a second
invocation's ask lands on. That second invocation finds the socket held,
asks the running one to show its window, and exits 0. Refusals are the
wording tables' own.
"""

import os
import signal
import socket

import pytest

import neutrino_client.cli.gui as gui_cli
from neutrino_client import words
from neutrino_client.cli import wording
from neutrino_client.constants import CLIENT_TRAY_FACES
from neutrino_client.control import client
from neutrino_client.control.server import ControlServer
from neutrino_client.exceptions import (
    ControlSocketUnavailableError,
    GuiShellUnavailableError,
)
from tests.conftest import FakeClientPlatform, FakeResident, discard


class FakeResidentFactory:
    """Stands in for ``ClientResident``, remembering the one it made."""

    def __init__(self):
        self.made = []

    def __call__(self, *, platform, log=print):
        resident = FakeResident(platform=platform)
        resident.started = 0
        resident.shutdowns = 0
        resident.start = lambda: setattr(resident, "started", resident.started + 1)
        resident.shutdown = lambda: setattr(
            resident, "shutdowns", resident.shutdowns + 1
        )
        self.made.append(resident)
        return resident


@pytest.fixture(autouse=True)
def _no_renew_thread(monkeypatch):
    """No test starts ``main``'s renew thread, which runs until the process ends."""
    monkeypatch.setattr(gui_cli, "_keep_holding", lambda: None)


@pytest.fixture
def platform(monkeypatch):
    platform = FakeClientPlatform()
    monkeypatch.setattr(gui_cli, "detect_platform", lambda: platform)
    return platform


@pytest.fixture
def residents(monkeypatch):
    factory = FakeResidentFactory()
    monkeypatch.setattr(gui_cli, "ClientResident", factory)
    return factory


def test_a_platform_without_a_socket_is_refused(monkeypatch, capsys):
    class NoSocketPlatform(FakeClientPlatform):
        def control_socket_path(self):
            raise ControlSocketUnavailableError("none")

    monkeypatch.setattr(gui_cli, "detect_platform", NoSocketPlatform)

    assert gui_cli.main() == 1
    assert wording.word_code("control_socket_unavailable") in capsys.readouterr().err


def test_the_resident_binds_starts_serves_and_shows_the_window(
    platform, residents, monkeypatch
):
    opened = []

    def fake_shell(*, os_name, title, html, bridge, icon_path, **rest):
        status, _state = client.request(
            socket_path=platform.control_socket_path(), method="GET", path="/api/state"
        )
        reply = bridge.handle({"id": 1, "method": "GET", "path": "/api/state"})
        opened.append({"os_name": os_name, "title": title, "html": html})
        opened[-1]["socket"] = status
        opened[-1]["reply"] = reply

    monkeypatch.setattr(gui_cli, "open_shell_window", fake_shell)

    assert gui_cli.main() == 0

    (resident,) = residents.made
    window = opened[0]
    assert window["os_name"] == "linux"
    assert window["title"] == "Neutrino Client"
    assert "const CATALOGS" in window["html"]
    assert '"ui.tray.open"' in window["html"]
    assert window["socket"] == 200
    assert window["reply"]["body"]["hostname"] == "box"
    assert resident.started == 1
    assert resident.shutdowns == 1


def test_quit_shuts_the_resident_down_before_the_loop_ends(
    platform, residents, monkeypatch
):
    order = []

    def fake_shell(*, on_quit, on_show_ready, **rest):
        on_quit()
        order.append("quit")

    monkeypatch.setattr(gui_cli, "open_shell_window", fake_shell)

    assert gui_cli.main() == 0

    (resident,) = residents.made
    assert order == ["quit"]
    assert resident.shutdowns >= 1


def test_the_window_registers_the_show_the_resident_hands_asks_to(
    platform, residents, monkeypatch
):
    shown = []

    def show() -> None:
        shown.append(1)

    def fake_shell(*, on_show_ready, **rest):
        on_show_ready(show)

    monkeypatch.setattr(gui_cli, "open_shell_window", fake_shell)

    assert gui_cli.main() == 0

    (resident,) = residents.made
    resident.on_show()
    assert shown == [1]


def test_hidden_reaches_the_shell(platform, residents, monkeypatch):
    asked = []

    def fake_shell(*, is_hidden, **rest):
        asked.append(is_hidden)

    monkeypatch.setattr(gui_cli, "open_shell_window", fake_shell)

    assert gui_cli.main(is_hidden=True) == 0
    assert gui_cli.main() == 0

    assert asked == [True, False]


def test_a_second_invocation_posts_show_and_exits(platform, residents, monkeypatch):
    running = FakeResident()
    server = ControlServer(
        resident=running,
        platform=platform,
        log=discard,
        socket_path=platform.control_socket_path(),
    )
    assert server.start()
    monkeypatch.setattr(
        gui_cli, "open_shell_window", lambda **kwargs: pytest.fail("no window")
    )
    try:
        assert gui_cli.main() == 0
    finally:
        server.stop()

    assert running.shows == 1
    assert all(resident.started == 0 for resident in residents.made)


def test_a_second_invocation_leaves_a_resident_that_accepts_nothing_its_path(
    platform, residents, monkeypatch, capsys
):
    """A resident bound but accepting nothing, its queue full: the second
    ``main`` starts no resident, binds nothing and removes nothing."""
    path = platform.control_socket_path()
    running = ControlServer(
        resident=FakeResident(), platform=platform, log=discard, socket_path=path
    )
    assert running.bind()
    held = os.stat(path).st_ino
    queued = []
    monkeypatch.setattr(
        gui_cli, "open_shell_window", lambda **kwargs: pytest.fail("no window")
    )
    try:
        while True:
            pending = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            pending.setblocking(False)
            queued.append(pending)
            try:
                pending.connect(path)
            except BlockingIOError:
                break

        assert gui_cli.main() == 1
        assert os.stat(path).st_ino == held
    finally:
        for pending in queued:
            pending.close()
        running.stop()
    assert all(resident.started == 0 for resident in residents.made)


def test_a_second_invocation_with_a_link_hands_the_link_to_the_running_client(
    platform, residents, monkeypatch
):
    running = FakeResident()
    server = ControlServer(
        resident=running,
        platform=platform,
        log=discard,
        socket_path=platform.control_socket_path(),
    )
    assert server.start()
    monkeypatch.setattr(
        gui_cli, "open_shell_window", lambda **kwargs: pytest.fail("no window")
    )
    try:
        assert gui_cli.main(link="neutrino://enroll/abc") == 0
    finally:
        server.stop()

    assert running.links == ["neutrino://enroll/abc"]
    assert all(resident.started == 0 for resident in residents.made)


def test_a_first_invocation_with_a_link_hands_it_to_its_own_resident(
    platform, residents, monkeypatch
):
    seen = {}

    def fake_shell(*, on_link, **rest):
        seen["on_link"] = on_link

    monkeypatch.setattr(gui_cli, "open_shell_window", fake_shell)

    assert gui_cli.main(link="neutrino://enroll/abc") == 0

    (resident,) = residents.made
    assert resident.links == ["neutrino://enroll/abc"]
    assert seen["on_link"] == resident.offer_join_link


def test_a_held_socket_that_answers_nobody_is_worded(
    platform, residents, monkeypatch, capsys
):
    running = FakeResident()
    platform.peer = {"account": "bob", "uid": 1001, "is_same_user": False}
    server = ControlServer(
        resident=running,
        platform=platform,
        log=discard,
        socket_path=platform.control_socket_path(),
    )
    assert server.start()
    try:
        assert gui_cli.main() == 1
    finally:
        server.stop()

    assert running.shows == 0
    assert wording.word_code("control_socket_unavailable") in capsys.readouterr().err


def test_a_missing_shell_prints_the_wording_that_names_the_package(
    platform, residents, monkeypatch, capsys
):
    def refuse(**kwargs):
        raise GuiShellUnavailableError(
            "gui_webkitgtk_missing", {"packages": "gir1.2-webkit2-4.1"}
        )

    monkeypatch.setattr(gui_cli, "open_shell_window", refuse)

    assert gui_cli.main() == 1

    streams = capsys.readouterr()
    assert streams.out == ""
    assert streams.err.strip().splitlines()[-1] == wording.word_code(
        "gui_webkitgtk_missing", {"packages": "gir1.2-webkit2-4.1"}
    )
    assert residents.made[0].shutdowns == 1


def test_the_socket_is_released_when_the_window_closes(
    platform, residents, monkeypatch
):
    monkeypatch.setattr(gui_cli, "open_shell_window", lambda **kwargs: None)

    assert gui_cli.main() == 0

    with pytest.raises(OSError):
        client.request(
            socket_path=platform.control_socket_path(), method="GET", path="/api/state"
        )


def test_hidden_is_accepted_and_starts_the_resident(platform, residents, monkeypatch):
    monkeypatch.setattr(gui_cli, "open_shell_window", lambda **kwargs: None)

    assert gui_cli.main(is_hidden=True) == 0
    assert residents.made[0].started == 1


def test_nothing_is_printed_for_a_person_to_copy(
    platform, residents, monkeypatch, capsys
):
    monkeypatch.setattr(gui_cli, "open_shell_window", lambda **kwargs: None)

    gui_cli.main()

    streams = capsys.readouterr()
    assert streams.out == ""
    # The resident's own log goes to stderr and names no link or token.
    assert "neutrino://" not in streams.err
    assert "token" not in streams.err


class FakeControlServer:
    """A control server that only remembers being stopped."""

    def __init__(self):
        self.stops = 0

    def stop(self) -> None:
        self.stops += 1


def test_a_signal_shuts_the_resident_down_and_ends_the_process(monkeypatch):
    """A terminal, an installer and a logout each send one of these."""
    installed = {}
    monkeypatch.setattr(
        gui_cli.signal,
        "signal",
        lambda number, handler: installed.setdefault(number, handler),
    )
    ended = []
    monkeypatch.setattr(gui_cli, "end_process", lambda: ended.append(1))
    resident = FakeResident()
    server = FakeControlServer()

    gui_cli._install_quit_signals(resident, server)
    installed[signal.SIGTERM](signal.SIGTERM, None)

    assert set(installed) >= {signal.SIGTERM, signal.SIGINT}
    assert resident.shutdowns == 1
    assert server.stops == 1
    assert ended == [1]


def test_the_resident_installs_them_as_it_starts(platform, residents, monkeypatch):
    installed = []
    monkeypatch.setattr(
        gui_cli.signal, "signal", lambda number, handler: installed.append(number)
    )
    monkeypatch.setattr(gui_cli, "open_shell_window", lambda **kwargs: None)

    assert gui_cli.main() == 0

    assert signal.SIGTERM in installed


def test_a_signal_a_thread_may_not_take_is_no_reason_to_refuse(monkeypatch):
    def refuse(number, handler):
        raise ValueError("signal only works in main thread")

    monkeypatch.setattr(gui_cli.signal, "signal", refuse)

    gui_cli._install_quit_signals(FakeResident(), FakeControlServer())


def test_the_windows_resident_ends_its_process_after_the_cleanup(monkeypatch):
    """.NET threads and the browser's helpers do not answer to this one."""
    monkeypatch.setattr(gui_cli.os, "name", "nt")
    ended = []
    monkeypatch.setattr(gui_cli.os, "_exit", lambda status: ended.append(status))

    gui_cli._end(3)

    assert ended == [3]


def test_elsewhere_the_resident_just_returns(monkeypatch):
    monkeypatch.setattr(gui_cli.os, "name", "posix")
    monkeypatch.setattr(
        gui_cli.os, "_exit", lambda status: pytest.fail("the process was killed")
    )

    assert gui_cli._end(0) == 0


def test_the_window_is_pushed_the_state_after_every_change(
    platform, residents, monkeypatch
):
    pushed = []

    def fake_shell(*, on_push_ready, **rest):
        on_push_ready(pushed.append)

    monkeypatch.setattr(gui_cli, "open_shell_window", fake_shell)

    assert gui_cli.main() == 0

    (resident,) = residents.made
    (watcher,) = resident.watchers
    watcher()
    assert pushed[0]["hostname"] == resident.hostname()
    assert "services" in pushed[0]


def test_the_window_title_follows_the_language_and_stays_otherwise(
    platform, residents, monkeypatch
):
    titles = []

    def fake_shell(*, on_title_ready, **rest):
        on_title_ready(titles.append)

    monkeypatch.setattr(gui_cli, "open_shell_window", fake_shell)

    assert gui_cli.main() == 0

    (resident,) = residents.made
    (watcher,) = resident.watchers
    watcher()
    assert titles == []

    resident.set_language("zh-CN")
    watcher()
    watcher()
    assert titles == [words.word("zh-CN", "ui.window.title")]

    resident.set_language("en")
    watcher()
    assert titles[1:] == ["Neutrino Client"]


def test_the_tray_shows_the_hubs_state_and_changes_with_it(
    platform, residents, monkeypatch
):
    shown = []

    def fake_shell(*, on_tray_ready, **rest):
        residents.made[0].is_bound = False
        on_tray_ready(shown.append)

    monkeypatch.setattr(gui_cli, "open_shell_window", fake_shell)
    monkeypatch.setattr(gui_cli, "tray_icons", _face_is_the_icon)

    assert gui_cli.main() == 0

    (resident,) = residents.made
    (watcher,) = resident.watchers
    assert shown == ["sleep"]

    resident.is_bound = True
    resident.hubs_value = [{"connection": "connecting"}]
    watcher()
    watcher()
    resident.hubs_value = [{"connection": "connected"}]
    watcher()
    resident.hubs_value = [{"connection": "waiting"}]
    watcher()

    assert shown == ["sleep", "waiting", "wink", "error"]


def _face_is_the_icon(_os_name):
    """Each face's own name as its icon."""
    return {face: face for face in CLIENT_TRAY_FACES}


def test_a_terminals_output_its_clearing_and_its_end_are_pushed(
    platform, residents, monkeypatch
):
    pushed = []

    def fake_shell(*, on_push_ready, **rest):
        on_push_ready(pushed.append)

    monkeypatch.setattr(gui_cli, "open_shell_window", fake_shell)
    assert gui_cli.main() == 0
    (resident,) = residents.made

    resident.on_terminal_output({"id": "t1", "data": b"$ "})
    resident.on_terminal_output({"id": "t1", "clearing": True})
    resident.on_terminal_output({"id": "t1", "clearing": False})
    resident.on_terminal_output({"id": "t1", "end": {"exit_code": 0}})

    assert pushed == [
        {"terminal": {"id": "t1", "data": "JCA="}},
        {"terminal": {"id": "t1", "clearing": True}},
        {"terminal": {"id": "t1", "clearing": False}},
        {"terminal": {"id": "t1", "end": {"exit_code": 0}}},
    ]


def test_the_resident_writes_its_lines_to_a_file_and_turns_it(tmp_path):
    path = tmp_path / "logs" / "client.log"
    log = gui_cli.ResidentLog(path=str(path))

    log("starting")
    log("still here")

    lines = path.read_text(encoding="utf-8").splitlines()
    assert [line.split(" ", 1)[1] for line in lines] == ["starting", "still here"]

    path.write_text("x" * gui_cli.CLIENT_LOG_KEEP_BYTES, encoding="utf-8")
    log("after the turn")

    assert (tmp_path / "logs" / "client.log.1").stat().st_size == (
        gui_cli.CLIENT_LOG_KEEP_BYTES
    )
    assert path.read_text(encoding="utf-8").endswith("after the turn\n")


def test_the_log_lives_beside_the_state(platform, residents, monkeypatch):
    seen = []
    monkeypatch.setattr(gui_cli, "open_shell_window", lambda **kwargs: None)
    monkeypatch.setattr(
        gui_cli, "ResidentLog", lambda *, path: seen.append(path) or print
    )

    assert gui_cli.main() == 0

    assert seen[0].endswith("client.log")


def test_a_starting_client_drops_the_return_an_upgrade_arranged(
    platform, residents, monkeypatch
):
    forgotten = []
    platform.forget_relaunch = lambda: forgotten.append(1)
    monkeypatch.setattr(gui_cli, "open_shell_window", lambda **rest: None)

    assert gui_cli.main() == 0

    assert forgotten == [1]


def test_a_resident_another_accounts_client_holds_the_machine_against_exits_quietly(
    platform, residents, monkeypatch, capsys
):
    opened = []
    monkeypatch.setattr(
        gui_cli, "open_shell_window", lambda **kwargs: opened.append(kwargs)
    )
    monkeypatch.setattr(
        wording,
        "ask_hold",
        lambda verb: {"code": "client_held", "params": {"account": "lab"}},
    )

    assert gui_cli.main() == 0

    (resident,) = residents.made
    assert resident.started == 0
    assert opened == []
    assert not os.path.exists(platform.control_socket_path())
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == ""


def test_a_resident_that_holds_the_machine_keeps_asking(
    platform, residents, monkeypatch
):
    asked = []
    renewed = []
    monkeypatch.setattr(gui_cli, "open_shell_window", lambda **kwargs: None)
    monkeypatch.setattr(
        wording,
        "ask_hold",
        lambda verb: asked.append(verb) or {"holder": "alice", "is_holder": True},
    )
    monkeypatch.setattr(gui_cli, "_keep_holding", lambda: renewed.append(1))

    assert gui_cli.main() == 0

    assert asked == ["hold"]
    assert renewed == [1]
    assert residents.made[0].started == 1


def test_the_windows_save_dialog_is_where_the_resident_saves(
    platform, residents, monkeypatch
):
    def save(name, text):
        return ""

    def fake_shell(*, on_saver_ready, **rest):
        on_saver_ready(save)

    monkeypatch.setattr(gui_cli, "open_shell_window", fake_shell)

    assert gui_cli.main() == 0

    (resident,) = residents.made
    assert resident.file_saver is save


LINK = "neutrino://enroll/abc"


def test_a_start_with_a_link_starts_the_client_without_it(
    platform, residents, monkeypatch, tmp_path
):
    program = str(tmp_path / "nclient")
    monkeypatch.setattr(platform, "client_programs", lambda: [program])
    started = []
    monkeypatch.setattr(gui_cli, "_start_detached", started.append)
    monkeypatch.setattr(
        gui_cli, "open_shell_window", lambda **kwargs: pytest.fail("no window")
    )

    assert gui_cli.main(link=LINK) == 0

    assert started == [[program, "gui"]]
    assert residents.made == []
    left = os.path.join(platform.config_dir(), gui_cli.CLIENT_JOIN_LINK_FILE_NAME)
    with open(left, encoding="utf-8") as stream:
        assert stream.read() == LINK
    assert os.stat(left).st_mode & 0o777 == 0o600


def test_the_client_a_link_started_takes_the_link_from_the_file_once(
    platform, residents, monkeypatch
):
    left = os.path.join(platform.config_dir(), gui_cli.CLIENT_JOIN_LINK_FILE_NAME)
    os.makedirs(os.path.dirname(left), exist_ok=True)
    gui_cli._write_private(left, LINK)
    monkeypatch.setattr(gui_cli, "open_shell_window", lambda **kwargs: None)

    assert gui_cli.main() == 0

    (resident,) = residents.made
    assert resident.links == [LINK]
    assert not os.path.exists(left)


def test_a_link_left_for_a_client_that_holds_nothing_is_dropped_and_logged(
    platform, residents, monkeypatch, capsys
):
    left = os.path.join(platform.config_dir(), gui_cli.CLIENT_JOIN_LINK_FILE_NAME)
    os.makedirs(os.path.dirname(left), exist_ok=True)
    gui_cli._write_private(left, LINK)
    monkeypatch.setattr(
        gui_cli, "open_shell_window", lambda **kwargs: pytest.fail("no window")
    )
    monkeypatch.setattr(
        wording,
        "ask_hold",
        lambda verb: {"code": "client_held", "params": {"account": "lab"}},
    )

    assert gui_cli.main() == 0

    (resident,) = residents.made
    assert resident.links == []
    assert not os.path.exists(left)
    err = capsys.readouterr().err
    assert "join link was dropped" in err and LINK not in err
