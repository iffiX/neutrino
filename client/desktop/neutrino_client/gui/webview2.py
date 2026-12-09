"""The Windows shell: WebView2, embedded through pywebview.

The page loads into an Edge Chromium view; its bridge adapter calls
``window.pywebview.api.request``, which pywebview routes to the window's
:class:`~neutrino_client.gui.bridge.GuiWindowApi`. The pywebview wheels are
vendored by the packaging build; the WebView2 runtime itself comes with the
installer's bootstrapper.

Closing the window hides it and leaves the client running; the tray icon
brings it back and its Quit is what ends the loop.
"""

import json

from neutrino_client import words
from neutrino_client.constants import (
    CLIENT_DEFAULT_LANGUAGE,
    CLIENT_GUI_WINDOW_MIN_HEIGHT,
    CLIENT_GUI_WINDOW_MIN_WIDTH,
    CLIENT_TRAY_OPEN_LABEL_KEY,
    CLIENT_TRAY_QUIT_LABEL_KEY,
)
from neutrino_client.exceptions import GuiShellUnavailableError
from neutrino_client.gui.bridge import GuiWindowApi
from neutrino_client.gui.shell import downloads_folder, save_chosen, window_size
from neutrino_client.gui.tray_windows import WindowsTrayIcon

WEBVIEW2_RUNTIME = "the Microsoft Edge WebView2 Runtime"


def open_window(
    *,
    title: str,
    html: str,
    bridge,
    language: str = CLIENT_DEFAULT_LANGUAGE,
    icon_path: str = "",
    is_hidden: bool = False,
    on_quit=None,
    on_show_ready=None,
    on_push_ready=None,
    on_tray_ready=None,
    on_title_ready=None,
    on_saver_ready=None,
) -> None:
    """Open the window and block until Quit ends the loop.

    Args:
        title: The window title.
        html: The page, as one document.
        bridge: The window's bridge.
        language: The language the tray menu is worded in.
        icon_path: The tray icon's file path, empty for the stock icon;
            pywebview windows take their own icon from the installed
            application.
        is_hidden: Whether to start in the tray with no window shown.
        on_quit: Called when the person picks Quit, before the loop ends.
        on_show_ready: Called with a callable that brings the window up.
        on_push_ready: Called with a callable that hands the page one
            state payload; the page redraws from it without asking.
        on_tray_ready: Called with a callable that shows another tray icon,
            safe to call from any thread.
        on_title_ready: Called with a callable that sets the window title,
            safe to call from any thread.
        on_saver_ready: Called with a callable that saves a file where the
            system's save dialog points, from any thread but the window's.

    Raises:
        GuiShellUnavailableError: When the embedding library is not in this
            install.
    """
    try:
        import webview
    except ImportError as error:
        raise GuiShellUnavailableError(
            "gui_webview2_missing", {"runtime": WEBVIEW2_RUNTIME}
        ) from error
    width, height = window_size(*_screen_area(webview))
    window = webview.create_window(
        title,
        html=html,
        js_api=GuiWindowApi(bridge),
        width=width,
        height=height,
        min_size=(CLIENT_GUI_WINDOW_MIN_WIDTH, CLIENT_GUI_WINDOW_MIN_HEIGHT),
        hidden=is_hidden,
    )

    # The close button hides the window into the tray; the tray's Quit is
    # the one close that may go through, or the loop never ends.
    state = {"is_quitting": False}

    def on_closing() -> bool:
        if state["is_quitting"]:
            return True
        window.hide()
        return False

    def show_window() -> None:
        window.show()

    def quit_window() -> None:
        state["is_quitting"] = True
        if on_quit is not None:
            on_quit()
        window.destroy()

    def push_state(state: dict) -> None:
        window.evaluate_js(f"window.neutrinoState({json.dumps(state)})")

    window.events.closing += on_closing
    tray = WindowsTrayIcon(
        title=title,
        open_label=words.word(language, CLIENT_TRAY_OPEN_LABEL_KEY),
        quit_label=words.word(language, CLIENT_TRAY_QUIT_LABEL_KEY),
        icon_path=icon_path,
        on_open=show_window,
        on_quit=quit_window,
    )
    tray.start()
    if on_show_ready is not None:
        on_show_ready(show_window)
    if on_push_ready is not None:
        on_push_ready(push_state)
    if on_tray_ready is not None:
        on_tray_ready(tray.set_icon)
    if on_title_ready is not None:
        on_title_ready(window.set_title)
    if on_saver_ready is not None:

        def save_file(name: str, text: str) -> str:
            chosen = window.create_file_dialog(
                webview.FileDialog.SAVE,
                directory=downloads_folder(),
                save_filename=name,
            )
            return save_chosen(str(chosen[0]) if chosen else "", text)

        on_saver_ready(save_file)
    try:
        webview.start(gui="edgechromium")
    finally:
        tray.stop()


def _screen_area(webview) -> tuple:
    """The first screen's size as pywebview reports it.

    Returns:
        ``(width, height)``; ``(0, 0)`` when pywebview does not say.
    """
    try:
        screen = webview.screens[0]
        return int(screen.width), int(screen.height)
    except Exception:  # noqa: BLE001 - the default size stands without it
        return 0, 0
