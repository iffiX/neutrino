"""``nclient gui``: the resident, its tray icon, and its window.

One process is the whole client: it binds this person's control socket,
holds one socket per hub joined, keeps the service handlers, and runs the
window on the main thread. Closing the window hides it; the tray's Quit is what
stops the resident. A second invocation finds the socket held, asks the
running one to show its window, and exits. One person's client runs on a
machine at a time: a resident the client daemon refuses to hold the
machine for, because another account's client holds it, exits with no
window and no word.

Every way out is the one way out: the tray's Quit, ``nclient quit``, and the
signals a service manager, a terminal or a logout sends all run the same
shutdown and then end the process.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import base64
import datetime
import os
import signal
import sys
import threading
import time

from neutrino_client import words
from neutrino_client.cli import wording
from neutrino_client.constants import (
    CLIENT_GUI_WINDOW_TITLE_KEY,
    CLIENT_HOLD_RENEW_S,
    CLIENT_LOG_FILE_NAME,
    CLIENT_LOG_KEEP_BYTES,
)
from neutrino_client.control import client, routes
from neutrino_client.control.page import (
    control_page_html,
    tray_icons,
    window_icon_path,
)
from neutrino_client.control.server import ControlServer
from neutrino_client.core.resident import ClientResident, end_process
from neutrino_client.gui.bridge import GuiBridge
from neutrino_client.gui.channel import InProcessChannel
from neutrino_client.exceptions import (
    GuiShellUnavailableError,
    PlatformUnsupportedError,
)
from neutrino_client.gui.shell import open_shell_window
from neutrino_client.gui.tray_face import tray_face
from neutrino_client.platforms.detect import detect_platform


def main(*, is_hidden: bool = False, link: str = "") -> int:
    """Run the resident, or hand the ask to the one already running.

    Args:
        is_hidden: Whether to start in the tray with no window shown.
        link: A ``neutrino://enroll/`` link the system opened the client
            with, for the join row; empty for none.

    Returns:
        Process exit status.
    """
    try:
        platform = detect_platform()
        socket_path = platform.control_socket_path()
    except PlatformUnsupportedError as error:
        print(wording.word_code(error.code), file=sys.stderr)
        return 1
    log = ResidentLog(path=os.path.join(platform.log_dir(), CLIENT_LOG_FILE_NAME))
    resident = ClientResident(platform=platform, log=log)
    server = ControlServer(
        resident=resident, platform=platform, log=log, socket_path=socket_path
    )
    if not server.bind():
        return _show_running(socket_path, link)
    if wording.hold_machine():
        server.stop()
        return 0
    _keep_holding()
    platform.forget_relaunch()
    resident.start()
    server.start()
    if link:
        resident.offer_join_link(link)
    _install_quit_signals(resident, server)
    try:
        status = _open(platform.os_name, resident, is_hidden=is_hidden)
    finally:
        resident.shutdown()
        server.stop()
    return _end(status)


def _keep_holding() -> None:
    """Ask the client daemon again on a timer to hold the machine."""

    def renew() -> None:
        while True:
            time.sleep(CLIENT_HOLD_RENEW_S)
            wording.hold_machine()

    threading.Thread(target=renew, name="client_hold", daemon=True).start()


def _end(status: int) -> int:
    """End the process, whatever the window's runtime left running.

    Args:
        status: What the window's own run came to.

    Returns:
        The status, on a platform where the plain return is enough.
    """
    if os.name != "nt":
        return status
    end_process(status)
    return status


def _install_quit_signals(resident, server) -> None:
    """Quit on the signals that mean this process is being ended.

    An installer, a package upgrade, ``systemctl --user stop`` and a logout
    all send one; each is the person asking the client to stop.

    Args:
        resident: The running resident.
        server: The control server serving beside it.
    """

    def on_signal(_number, _frame) -> None:
        resident.shutdown()
        server.stop()
        end_process()

    for name in ("SIGTERM", "SIGINT", "SIGHUP"):
        number = getattr(signal, name, None)
        if number is None:
            continue
        try:
            signal.signal(number, on_signal)
        except (OSError, ValueError):
            continue


class ResidentLog:
    """The resident's lines: to stderr where there is one, and to a file.

    The file is kept to ``CLIENT_LOG_KEEP_BYTES``; past that it is moved
    aside as ``.1`` and a new one started.
    """

    def __init__(self, *, path: str):
        """
        Args:
            path: The log file.
        """
        self._path = path
        self._lock = threading.Lock()

    def __call__(self, message: str) -> None:
        line = f"{datetime.datetime.now().isoformat(timespec='seconds')} {message}"
        print(message, file=sys.stderr)
        with self._lock:
            try:
                os.makedirs(os.path.dirname(self._path), exist_ok=True)
                self._turn()
                with open(self._path, "a", encoding="utf-8") as stream:
                    stream.write(line + "\n")
            except OSError:
                pass

    def _turn(self) -> None:
        try:
            if os.path.getsize(self._path) < CLIENT_LOG_KEEP_BYTES:
                return
        except OSError:
            return
        os.replace(self._path, self._path + ".1")


def _show_running(socket_path: str, link: str = "") -> int:
    """Ask the resident already holding the socket to show its window.

    Args:
        socket_path: The socket it holds.
        link: A join link to hand it with the ask; empty for none.

    Returns:
        0 when it answered, 1 when nothing did.
    """
    try:
        status, _state = client.request(
            socket_path=socket_path, method="GET", path="/api/state", timeout_s=2
        )
        if status == 200:
            client.request(
                socket_path=socket_path,
                method="POST",
                path="/api/show",
                body={"link": link} if link else None,
            )
            return 0
    except (OSError, ValueError):
        pass
    print(wording.word_code("control_socket_unavailable"), file=sys.stderr)
    return 1


def _open(os_name: str, resident, *, is_hidden: bool) -> int:
    """Open the platform's shell over the in-process channel.

    Args:
        os_name: The platform's ``os_name``.
        resident: The running resident.
        is_hidden: Whether to start in the tray with no window shown.

    Returns:
        Process exit status.
    """

    def register_show(show) -> None:
        resident.on_show = show

    def register_push(push) -> None:
        def push_state() -> None:
            push(routes.state_payload(resident))

        def push_terminal(chunk: dict) -> None:
            piece = {"id": chunk["id"]}
            if "data" in chunk:
                piece["data"] = base64.b64encode(chunk["data"]).decode("ascii")
            elif "clearing" in chunk:
                piece["clearing"] = bool(chunk["clearing"])
            else:
                piece["end"] = chunk["end"]
            push({"terminal": piece})

        resident.subscribe(push_state)
        resident.on_terminal_output = push_terminal

    def register_tray(set_icon) -> None:
        icons = tray_icons(os_name)
        shown = {"face": ""}

        def show_state() -> None:
            face = tray_face(resident.hubs())
            if face != shown["face"]:
                shown["face"] = face
                set_icon(icons[face])

        resident.subscribe(show_state)
        show_state()

    language = resident.language()

    def register_title(set_title) -> None:
        shown = {"language": language}

        def show_title() -> None:
            current = resident.language()
            if current != shown["language"]:
                shown["language"] = current
                set_title(words.word(current, CLIENT_GUI_WINDOW_TITLE_KEY))

        resident.subscribe(show_title)

    try:
        open_shell_window(
            os_name=os_name,
            title=words.word(language, CLIENT_GUI_WINDOW_TITLE_KEY),
            language=language,
            html=control_page_html(),
            bridge=GuiBridge(channel=InProcessChannel(resident=resident)),
            icon_path=window_icon_path(),
            is_hidden=is_hidden,
            on_quit=resident.shutdown,
            on_show_ready=register_show,
            on_push_ready=register_push,
            on_tray_ready=register_tray,
            on_title_ready=register_title,
            on_saver_ready=resident.set_file_saver,
            on_link=resident.offer_join_link,
        )
    except GuiShellUnavailableError as error:
        print(wording.word_code(error.code, error.params), file=sys.stderr)
        return 1
    return 0
