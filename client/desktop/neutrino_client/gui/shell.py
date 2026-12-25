"""One window seam, one shell per platform.

Each shell embeds the platform's own web view, WebKitGTK on Linux,
WebView2 on Windows and WKWebView on macOS, loads the page, registers the message handler the
page's bridge adapter posts to, and puts an icon in the status area. The
window is built in the language it is opened with; a language picked later
reaches the page and the window title at once and the tray at the next start. The
window opens at its default size cut to the screen and is never made smaller
than its minimum. Each shell hands back a saver that asks where to save a
file through the system's save dialog. The toolkit imports are guarded at
call time, so a machine without one still imports the client, and opening
the window there refuses with a typed code naming what to install.
"""

import os

from neutrino_client.constants import (
    CLIENT_DEFAULT_LANGUAGE,
    CLIENT_GUI_WINDOW_FRAME_ROOM,
    CLIENT_GUI_WINDOW_HEIGHT,
    CLIENT_GUI_WINDOW_WIDTH,
)
from neutrino_client.exceptions import GuiShellUnavailableError


def window_size(work_width: int, work_height: int) -> tuple:
    """The size the window opens at: its default, cut to the screen's work area.

    Args:
        work_width: The work area's width, 0 when the system did not say.
        work_height: The work area's height, 0 when the system did not say.

    Returns:
        ``(width, height)``: each side the default, or the work area's side
        less the frame's room where that is smaller.
    """
    sizes = []
    for default, work in (
        (CLIENT_GUI_WINDOW_WIDTH, work_width),
        (CLIENT_GUI_WINDOW_HEIGHT, work_height),
    ):
        room = int(work or 0) - CLIENT_GUI_WINDOW_FRAME_ROOM
        sizes.append(min(default, room) if room > 0 else default)
    return sizes[0], sizes[1]


def downloads_folder(named: str = "") -> str:
    """The folder the save dialog opens in: the person's Downloads folder.

    Args:
        named: The Downloads folder the system names, such as XDG's on Linux;
            empty to look for ``Downloads`` in the home folder.

    Returns:
        ``named`` or ``~/Downloads``, the first that exists, else the home
        folder.
    """
    home = os.path.expanduser("~")
    for folder in (named, os.path.join(home, "Downloads")):
        if folder and os.path.isdir(folder):
            return folder
    return home


def save_chosen(path: str, text: str) -> str:
    """Write a file where the save dialog pointed.

    Args:
        path: The path the person chose; empty when they cancelled.
        text: The file's text.

    Returns:
        The path written, empty when the dialog was cancelled.

    Raises:
        OSError: When the file cannot be written.
    """
    if not path:
        return ""
    with open(path, "w", encoding="utf-8") as stream:
        stream.write(text)
    return path


def open_shell_window(
    *,
    os_name: str,
    title: str,
    html: str,
    bridge,
    language: str = CLIENT_DEFAULT_LANGUAGE,
    icon_path="",
    is_hidden: bool = False,
    on_quit=None,
    on_show_ready=None,
    on_push_ready=None,
    on_tray_ready=None,
    on_title_ready=None,
    on_saver_ready=None,
    on_link=None,
):
    """Open the platform's window and block until its Quit ends the loop.

    Args:
        os_name: The platform's ``os_name``.
        title: The window title.
        html: The page, as one document.
        bridge: The window's bridge.
        language: The language the tray menu is worded in.
        icon_path: The window icon's file path, empty for none.
        is_hidden: Whether to start in the tray with no window shown.
        on_quit: Called when the person picks Quit, before the loop ends.
        on_show_ready: Called with a callable that brings the window up.
        on_push_ready: Called with a callable that hands the page one state
            payload to redraw from, or one piece of a terminal it shows.
        on_tray_ready: Called with a callable that shows another tray icon,
            safe to call from any thread.
        on_title_ready: Called with a callable that sets the window title,
            safe to call from any thread.
        on_saver_ready: Called with ``save(name, text)``, which asks where
            to save through the system's save dialog, writes the file and
            returns its path, empty when the person cancelled; it blocks
            its caller, which must not be the window's own thread.
        on_link: Called with each link the system opens the running app
            with, as macOS hands a ``neutrino://`` link to the app; Linux
            and Windows start ``nclient gui <link>`` instead.

    Raises:
        GuiShellUnavailableError: When the platform has no shell, or its
            toolkit is not on the machine.
    """
    shell = _shell_for(os_name)
    if shell is None:
        raise GuiShellUnavailableError("unsupported_platform")
    shell.open_window(
        title=title,
        html=html,
        bridge=bridge,
        language=language,
        icon_path=icon_path,
        is_hidden=is_hidden,
        on_quit=on_quit,
        on_show_ready=on_show_ready,
        on_push_ready=on_push_ready,
        on_tray_ready=on_tray_ready,
        on_title_ready=on_title_ready,
        on_saver_ready=on_saver_ready,
        **({"on_link": on_link} if os_name == "darwin" else {}),
    )


def _shell_for(os_name: str):
    """The platform's shell module, or None.

    Args:
        os_name: The platform's ``os_name``.

    Returns:
        The shell module, or None for a platform without one.
    """
    if os_name == "linux":
        from neutrino_client.gui import webkitgtk

        return webkitgtk
    if os_name == "windows":
        from neutrino_client.gui import webview2

        return webview2
    if os_name == "darwin":
        from neutrino_client.gui import wkwebview

        return wkwebview
    return None
