"""The one route table the socket handler and the window share.

Every request is ``(method, path, body)`` and every answer is a status and
a JSON object. The identity was already judged by the transport: the socket
refuses any peer that is not this person, and the window is this person's
own process.

Every refusal is ``{"code", "params"}``; each surface does its own wording.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import base64
import binascii
import threading
import time
import urllib.parse

from neutrino_client import CLIENT_CARRIED_VERSIONS, CLIENT_VERSION
from neutrino_client.control import page
from neutrino_client.core.resident import end_process
from neutrino_client.exceptions import EnrollmentError, PlatformUnsupportedError

SERVICES_PREFIX = "/api/services/"
# The routes that answer 101 and hand their connection to a terminal: the
# two that carry what is typed, to a shell or to a command, and the one that
# carries the output.
TERMINAL_ATTACH_ROUTE = "/api/terminal/attach"
TERMINAL_EXEC_ROUTE = "/api/terminal/exec"
TERMINAL_OUTPUT_ROUTE = "/api/terminal/output"
# The route that answers 101 and carries ``nclient ssh proxy``'s standard
# input up an ``ssh`` entry's ``connect`` stream.
SSH_PROXY_ROUTE = "/api/ssh/proxy"
# The two flags a persist may carry.
TERMINAL_PERSIST_FLAGS = ("is_persistent", "is_shared")
# The header a 101 names the terminal in.
TERMINAL_HEADER = "X-Neutrino-Terminal"
# The routes of a port forward's presses, by the resident's method each calls.
SSH_FORWARD_PRESSES = {
    "/api/ssh/forward/remove": "remove_ssh_forward",
    "/api/ssh/forward/start": "start_ssh_forward",
    "/api/ssh/forward/stop": "stop_ssh_forward",
}
# How long the answer is given to reach the caller before the process ends.
QUIT_ANSWER_GRACE_S = 0.3


def state_payload(resident) -> dict:
    """Everything the page draws.

    Args:
        resident: The running :class:`~neutrino_client.core.resident.ClientResident`.

    Returns:
        The state document: the machine, the
        versions of the programs the package carries as
        ``carried_versions``, empty in a checkout, the
        hubs joined as ``hubs``, each with its connection, its virtual
        network and its jobs, the apps they publish as ``apps``, each with
        its job and whether it is in use, the services they publish as
        ``services``, each with its job, the machines they offer a
        terminal on, each with its enabled accounts, and the
        sessions they list as ``terminals`` ``{machines, sessions}``, each
        stamped with its ``hub_id``, the notices above the hubs, the
        Update card's ``client_update``, the machines with SSH as
        ``ssh_machines``, the jump hosts as ``ssh_jump_hosts``, the port
        forwards and their states as ``ssh_forwards``, how many
        join links the system handed over as ``join_link_serial``, then
        every handler's state; no
        token, password or network secret is in it, the join link itself
        among them.
    """
    state = {
        "version": CLIENT_VERSION,
        "carried_versions": dict(CLIENT_CARRIED_VERSIONS),
        "language": resident.language(),
        "theme": resident.theme(),
        "terminal_font_size": resident.terminal_font_size(),
        "hostname": resident.hostname(),
        "platform": resident.platform_tuple(),
        "mount_location_shape": resident.mount_location_shape(),
        "mount_location_suggestion": resident.suggest_mount_location(),
        "mount_location_choices": resident.mount_location_choices(),
        "home": resident.home(),
        "is_ssh_include_enabled": resident.is_ssh_include_enabled(),
        "is_overlay_routes_wanted": resident.is_overlay_routes_wanted(),
        "overlay_routes": resident.overlay_routes(),
        "ssh_machines": resident.ssh_machine_rows(),
        "ssh_jump_hosts": resident.ssh_jump_hosts(),
        "ssh_forwards": resident.ssh_forward_rows(),
        "is_connected": resident.is_connected(),
        "exit_hub_id": resident.exit_hub_id(),
        "hubs": resident.hubs(),
        "notices": resident.notices(),
        "apps": resident.app_rows(),
        "services": resident.entry_rows(),
        "terminals": {
            "machines": resident.terminal_entries(),
            "sessions": resident.terminal_sessions(),
        },
        "client_update": resident.client_update(),
        "join_link_serial": resident.join_link_serial(),
    }
    state.update(resident.service_states())
    return state


def dispatch(method: str, path: str, body: "dict | None", resident):
    """Answer one request.

    Args:
        method: ``GET`` or ``POST``.
        path: The request path, query included.
        body: The JSON body of a POST, or None.
        resident: The running resident.

    Returns:
        ``(status, reply)``.
    """
    route, _, query = path.partition("?")
    payload = body if isinstance(body, dict) else {}
    if method == "GET":
        if route == "/api/state":
            return 200, state_payload(resident)
        if route == "/api/fs":
            return _list_directories(resident, query)
        if route == "/api/font":
            return _font_piece(query)
        if route == "/api/clipboard":
            outcome = resident.read_clipboard()
            if outcome.get("code"):
                return refusal_status(str(outcome["code"])), outcome
            return 200, outcome
        if route == "/api/ssh/config":
            return 200, resident.ssh_config()
        return 404, {"code": "unknown_request", "params": {}}
    if method == "POST":
        if route == "/api/join":
            return _join(resident, payload)
        if route == "/api/settings/set":
            return _answer(resident, resident.apply_settings(payload))
        if route == "/api/app/use":
            return _answer(
                resident, resident.open_app(_hub_id(payload), _app_id(payload))
            )
        if route == "/api/app/open":
            return _answer(
                resident, resident.open_app_page(_hub_id(payload), _app_id(payload))
            )
        if route == "/api/app/stop":
            return _answer(
                resident, resident.stop_app(_hub_id(payload), _app_id(payload))
            )
        if route == "/api/app/set":
            ports = payload.get("ports")
            return _answer(
                resident,
                resident.configure_app(
                    _hub_id(payload),
                    _app_id(payload),
                    ports if isinstance(ports, dict) else {},
                ),
            )
        if route == SSH_PROXY_ROUTE:
            return _open_ssh_proxy(resident, payload)
        if route == "/api/ssh/jump/set":
            return _answer(resident, resident.set_ssh_jump_host(payload))
        if route == "/api/ssh/jump/remove":
            return _answer(
                resident,
                resident.remove_ssh_jump_host(str(payload.get("name", "") or "")),
            )
        if route == "/api/ssh/forward/set":
            return _answer(resident, resident.set_ssh_forward(payload))
        if route in SSH_FORWARD_PRESSES:
            press = getattr(resident, SSH_FORWARD_PRESSES[route])
            return _answer(resident, press(str(payload.get("name", "") or "")))
        if route == "/api/terminal/font":
            resident.set_terminal_font_size(_size(payload, "size"))
            return 200, state_payload(resident)
        if route == "/api/leave":
            return _leave(resident, payload)
        if route == "/api/session/start":
            return _start_session(resident, payload)
        if route == "/api/refresh":
            resident.refresh()
            return 200, state_payload(resident)
        if route == "/api/notice/close":
            resident.close_notice(str(payload.get("id", "") or ""))
            return 200, state_payload(resident)
        if route == "/api/exit/set":
            return _set_exit(resident, payload)
        if route == "/api/panel/open":
            return _answer(resident, resident.open_panel(_hub_id(payload)))
        if route == TERMINAL_ATTACH_ROUTE:
            return _attach_terminal(resident, payload)
        if route == TERMINAL_EXEC_ROUTE:
            return _open_exec(resident, payload)
        if route == TERMINAL_OUTPUT_ROUTE:
            return _terminal_output(resident, payload)
        if route == "/api/terminal/resize":
            return _answer(
                resident,
                resident.resize_terminal(
                    _terminal_id(payload),
                    _size(payload, "cols"),
                    _size(payload, "rows"),
                ),
            )
        if route == "/api/terminal/result":
            outcome = resident.terminal_result(_terminal_id(payload))
            if outcome.get("code") == "unknown_terminal":
                return refusal_status("unknown_terminal"), outcome
            return 200, outcome
        if route == "/api/terminal/open":
            return _open_window_terminal(resident, payload)
        if route == "/api/terminal/input":
            return _terminal_input(resident, payload)
        if route == "/api/terminal/clear":
            return _answer_empty(resident.clear_terminal(_terminal_id(payload)))
        if route == "/api/terminal/persist":
            return _persist_terminal(resident, payload)
        if route == "/api/terminal/stop":
            return _answer_empty(
                resident.stop_terminal_session(
                    _hub_id(payload), str(payload.get("session_id", "") or "")
                )
            )
        if route == "/api/terminal/close":
            outcome = resident.close_terminal(_terminal_id(payload))
            if outcome.get("code"):
                return refusal_status(outcome["code"]), outcome
            return 200, {}
        if route == "/api/overlay/connect":
            return _answer(resident, resident.connect_overlay(_hub_id(payload)))
        if route == "/api/overlay/cancel":
            return _answer(resident, resident.cancel_overlay(_hub_id(payload)))
        if route == "/api/overlay/disconnect":
            return _answer(resident, resident.disconnect_overlay(_hub_id(payload)))
        if route == "/api/clipboard":
            return _answer_empty(
                resident.write_clipboard(str(payload.get("text", "") or ""))
            )
        if route == "/api/overlay/pick":
            return _answer(
                resident,
                resident.pick_overlay(
                    _hub_id(payload), str(payload.get("provider", "") or "")
                ),
            )
        if route.startswith(SERVICES_PREFIX):
            return _service_action(resident, route[len(SERVICES_PREFIX) :], payload)
        if route == "/api/fs":
            return _make_directory(resident, payload)
        if route == "/api/show":
            link = payload.get("link")
            if isinstance(link, str) and link:
                resident.offer_join_link(link)
            else:
                resident.request_show()
            return 200, {}
        if route == "/api/join_link/take":
            return 200, {"link": resident.take_join_link()}
        if route == "/api/open_link":
            return _open_link(resident, payload)
        if route == "/api/hub/config":
            paths = payload.get("paths")
            return _answer(
                resident,
                resident.configure_hub(
                    _hub_id(payload),
                    paths if isinstance(paths, dict) else {},
                    payload.get("is_auto_connect") is True,
                ),
            )
        if route == "/api/test/start":
            try:
                traffic_mb = int(payload.get("traffic_mb") or 0)
            except (TypeError, ValueError):
                traffic_mb = 0
            return _answer(resident, resident.start_test(_hub_id(payload), traffic_mb))
        if route == "/api/test/export":
            return _answer_empty(resident.export_test(_hub_id(payload)))
        if route == "/api/test/export_html":
            shown = payload.get("page")
            return _answer_empty(
                resident.export_test_html(
                    _hub_id(payload), shown if isinstance(shown, dict) else {}
                )
            )
        if route == "/api/test/report":
            outcome = resident.last_test_report(_hub_id(payload))
            if outcome.get("code"):
                return refusal_status(str(outcome["code"])), outcome
            return 200, outcome
        if route == "/api/client/check":
            resident.check_client_update()
            return 200, state_payload(resident)
        if route == "/api/client/update":
            resident.update_client()
            return 200, state_payload(resident)
        if route == "/api/client/update/stop":
            resident.cancel_client_update()
            return 200, state_payload(resident)
        if route == "/api/quit":
            return _quit(resident, payload)
        return 404, {"code": "unknown_request", "params": {}}
    return 404, {"code": "unknown_request", "params": {}}


def serve_upgrade(route: str, reply: dict, resident, *, read, write) -> None:
    """Hand a connection a 101 answered to its terminal, until the terminal ends.

    Args:
        route: The route that answered 101.
        reply: What it answered, naming ``terminal_id``.
        resident: The running resident.
        read: ``read(size)`` reads the connection, empty at its end.
        write: ``write(data)`` writes the connection.
    """
    terminal_id = str(reply.get("terminal_id", ""))
    if route in (TERMINAL_ATTACH_ROUTE, TERMINAL_EXEC_ROUTE, SSH_PROXY_ROUTE):
        resident.attach_terminal(terminal_id, read)
    elif route == TERMINAL_OUTPUT_ROUTE:
        resident.terminal_output(terminal_id, write)


def refusal_status(code: str) -> int:
    """The HTTP status one typed refusal answers with.

    Args:
        code: The refusal code.

    Returns:
        404 for an unknown request or hub, 409 for an app in use or not in
        use, 403 for a refused scope, path or authorization, 400 otherwise.
    """
    if code in ("unknown_request", "unknown_hub", "unknown_terminal", "unknown_app"):
        return 404
    if code in ("app_in_use", "app_not_in_use"):
        return 409
    if code in (
        "control_peer_refused",
        "control_quit_only",
        "fs_refused",
        "client_disabled",
        "overlay_not_authorized",
    ):
        return 403
    return 400


def _quit(resident, body: dict):
    """Answer, then shut the resident down and end its process.

    Args:
        resident: The running resident.
        body: ``{"is_upgrade": true}`` when an installer asks, which has the
            client started again once the install ends.

    Returns:
        ``(200, {})``, sent before the shutdown begins.
    """
    if body.get("is_upgrade") is True:
        resident.arrange_relaunch()
    threading.Thread(
        target=_shut_down_and_end, args=(resident,), name="client_quit", daemon=True
    ).start()
    return 200, {}


def _shut_down_and_end(resident) -> None:
    """Let the answer land, then shut down and end the process.

    Args:
        resident: The running resident.
    """
    time.sleep(QUIT_ANSWER_GRACE_S)
    resident.shutdown()
    end_process()


def _join(resident, body: dict):
    try:
        resident.connect(str(body.get("link", "")))
    except EnrollmentError as error:
        state = state_payload(resident)
        state["error"] = {"code": error.code, "params": dict(error.params)}
        return 200, state
    return 200, state_payload(resident)


def _leave(resident, body: dict):
    hub_id = str(body.get("hub_id", ""))
    try:
        resident.leave(hub_id)
    except KeyError:
        return _unknown_hub(hub_id)
    return 200, state_payload(resident)


def _start_session(resident, body: dict):
    hub_id = str(body.get("hub_id", ""))
    try:
        resident.reconnect(hub_id)
    except KeyError:
        return _unknown_hub(hub_id)
    return 200, state_payload(resident)


def _set_exit(resident, body: dict):
    outcome = resident.set_exit(str(body.get("hub_id", "")))
    if outcome:
        return refusal_status(str(outcome.get("code", ""))), outcome
    return 200, state_payload(resident)


def _hub_id(body: dict) -> str:
    return str(body.get("hub_id", "") or "")


def _app_id(body: dict) -> str:
    return str(body.get("app_id", "") or "")


def _terminal_id(body: dict) -> str:
    return str(body.get("terminal_id", "") or "")


def _size(body: dict, name: str) -> int:
    """A terminal dimension from a body; anything unreadable reads as 0."""
    try:
        return max(int(body.get(name) or 0), 0)
    except (TypeError, ValueError):
        return 0


def _attach_terminal(resident, body: dict):
    """Open the shell and answer 101 naming it, or the refusal."""
    outcome = resident.open_terminal(
        _hub_id(body),
        str(body.get("device_id", "") or ""),
        _size(body, "cols"),
        _size(body, "rows"),
        str(body.get("session_id", "") or ""),
        is_shared=body.get("is_shared") is True,
        account=str(body.get("account", "") or ""),
    )
    if "code" in outcome:
        return refusal_status(str(outcome["code"])), outcome
    return 101, outcome


def _open_exec(resident, body: dict):
    """Run the command and answer 101 naming it, or the refusal."""
    argv = body.get("argv")
    outcome = resident.open_exec(
        _hub_id(body),
        str(body.get("device_id", "") or ""),
        [str(part) for part in argv] if isinstance(argv, list) else [],
        body.get("is_tty") is True,
        _size(body, "cols"),
        _size(body, "rows"),
        str(body.get("account", "") or ""),
    )
    if "code" in outcome:
        return refusal_status(str(outcome["code"])), outcome
    return 101, outcome


def _open_ssh_proxy(resident, body: dict):
    """Open an ``ssh`` entry's stream and answer 101 naming it, or the refusal."""
    outcome = resident.open_ssh_proxy(
        _hub_id(body), str(body.get("entry_id", "") or "")
    )
    if "code" in outcome:
        return refusal_status(str(outcome["code"])), outcome
    return 101, outcome


def _persist_terminal(resident, body: dict):
    """Send the flags a persist names, for an open terminal or a session by id."""
    flags = {
        name: body[name] is True for name in TERMINAL_PERSIST_FLAGS if name in body
    }
    if _terminal_id(body):
        outcome = resident.persist_terminal(_terminal_id(body), **flags)
    else:
        outcome = resident.persist_terminal_session(
            _hub_id(body), str(body.get("session_id", "") or ""), **flags
        )
    return _answer_empty(outcome)


def _terminal_output(resident, body: dict):
    """Answer 101 for a terminal that is open, 404 otherwise."""
    terminal_id = _terminal_id(body)
    if not resident.has_terminal(terminal_id):
        outcome = {"code": "unknown_terminal", "params": {}}
        return refusal_status(outcome["code"]), outcome
    return 101, {"terminal_id": terminal_id}


def _open_window_terminal(resident, body: dict):
    """Open a shell for the window's terminal: its id, or the refusal."""
    outcome = resident.open_window_terminal(
        _hub_id(body),
        str(body.get("device_id", "") or ""),
        _size(body, "cols"),
        _size(body, "rows"),
        str(body.get("session_id", "") or ""),
        account=str(body.get("account", "") or ""),
    )
    if "code" in outcome:
        return refusal_status(str(outcome["code"])), outcome
    return 200, outcome


def _terminal_input(resident, body: dict):
    """Hand keys the window's terminal sent as base64 to its shell."""
    try:
        data = base64.b64decode(str(body.get("data", "") or ""), validate=True)
    except binascii.Error:
        outcome = {"code": "unknown_request", "params": {}}
        return refusal_status(outcome["code"]), outcome
    outcome = resident.terminal_input(_terminal_id(body), data)
    if outcome.get("code"):
        return refusal_status(str(outcome["code"])), outcome
    return 200, {}


def _answer(resident, outcome: dict):
    """The whole state on success, the refusal and its status otherwise."""
    if outcome:
        return refusal_status(str(outcome.get("code", ""))), outcome
    return 200, state_payload(resident)


def _answer_empty(outcome: dict):
    """Empty on success, the refusal and its status otherwise."""
    if outcome.get("code"):
        return refusal_status(str(outcome["code"])), outcome
    return 200, {}


def _unknown_hub(hub_id: str):
    outcome = {"code": "unknown_hub", "params": {"hub_id": hub_id}}
    return refusal_status(outcome["code"]), outcome


def _service_action(resident, service_type: str, body: dict):
    outcome = resident.service_action(service_type, body)
    if outcome:
        return refusal_status(str(outcome.get("code", ""))), outcome
    return 200, state_payload(resident)


def _open_link(resident, body: dict):
    """Open an ``https`` link in the person's browser; any other is unknown."""
    url = str(body.get("url", "") or "")
    if urllib.parse.urlsplit(url).scheme != "https":
        return 404, {"code": "unknown_request", "params": {}}
    resident.platform.open_url(url)
    return 200, {}


def _font_piece(query: str):
    """One piece of a face of the terminal's font, by ``name`` and ``offset``."""
    values = urllib.parse.parse_qs(query)
    name = (values.get("name") or [""])[0]
    try:
        offset = int((values.get("offset") or ["0"])[0])
        return 200, page.terminal_font_piece(name, offset)
    except (KeyError, ValueError, OSError):
        return 404, {"code": "unknown_request", "params": {}}


def _list_directories(resident, query: str):
    values = urllib.parse.parse_qs(query).get("path", [])
    path = values[0] if values else ""
    if not path:
        path = resident.home() or "/"
    try:
        names = resident.list_directories(path)
    except (OSError, PlatformUnsupportedError):
        return 403, {"code": "fs_refused", "params": {}}
    return 200, {"path": path, "dirs": names}


def _make_directory(resident, body: dict):
    path = str(body.get("path", ""))
    if not path.startswith("/") and not _is_drive_path(path):
        return 403, {"code": "fs_refused", "params": {}}
    try:
        resident.make_directory(path)
    except (OSError, PlatformUnsupportedError):
        return 403, {"code": "fs_refused", "params": {}}
    return 200, {"path": path}


def _is_drive_path(path: str) -> bool:
    """Whether a path is absolute the Windows way, ``C:\\...``."""
    return len(path) > 2 and path[1] == ":" and path[2] in ("\\", "/")
