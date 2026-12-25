"""``nclient hub``: the hubs this client joined.

``list`` prints one line per hub with the state line the Hubs page draws;
``join`` and ``leave`` are the page's **Join a hub** and **Leave**, and
``open`` its **Panel**, waited for until the browser is told to open.
``show`` prints the hub's **Details**, ``set`` changes the switches of its
**Configure** but **Use**, and ``test`` runs its performance test and
prints the summary table once it ends. A hub is named by its name, its id
or its number in ``list``.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import json
import math
import time

from neutrino_client import words
from neutrino_client.cli import names, wording
from neutrino_client.constants import (
    CLIENT_DEFAULT_LANGUAGE,
    CLIENT_REFUSAL_CODE_PROTOCOL_TOO_OLD,
    CLIENT_TEST_PATH_TIMEOUT_S,
    CLIENT_TEST_TRAFFIC_DEFAULT_MB,
    CLIENT_USAGE_FEATURES,
)

CONNECTION_CONNECTED = "connected"
CONNECTION_WAITING = "waiting"
CONNECTION_REPLACED = "replaced"
WAIT_JOIN_REFUSED = "join_refused"
WAIT_TOO_OLD = "too_old"
# The ways a hub is reached, each with its word in the catalog, as the
# window's THROUGH_WAYS lists them.
THROUGH_WAYS = (
    "lan",
    "netbird",
    "easytier",
    "tailscale",
    "ssh_relay",
    "frps",
    "direct",
    "ddns",
    "sakurafrp",
    "openfrp",
    "chmlfrp",
    "cloudflare",
)
BYTE_UNITS = ("B", "KB", "MB", "GB", "TB")
EMPTY_VALUE = "-"
RESULT_CLOSED = "closed"
# The seconds a waiting ``test`` allows past its paths' own limits.
TEST_WAIT_MARGIN_S = 30


def main_list() -> int:
    """Print each hub: its number, its name and its state line.

    Returns:
        0, or 1 when the client does not answer.
    """
    state = wording.read_state()
    if state is None:
        return 1
    rows = names.hub_rows(state)
    if not rows:
        wording.say(wording.line("not_joined"))
        return 0
    width = max(len(wording.hub_name(row)) for row in rows)
    for position, row in enumerate(rows, start=1):
        wording.say(
            f"{position}  {wording.hub_name(row):<{width}}  {state_line(row)}".rstrip()
        )
    return 0


def main_join(link: str) -> int:
    """Join the hub a link names, as **Join a hub** does.

    Args:
        link: The enrollment link; empty asks for one at a prompt.

    Returns:
        0 once the binding is stored and its first round starts, 1 for a
        refusal.
    """
    link = link.strip() or wording.ask_text(wording.line("link_prompt"))
    if not link:
        wording.refuse("link_missing")
        return 1
    before = wording.read_state()
    if before is None:
        return 1
    reply = wording.post("/api/join", {"link": link})
    if reply is None:
        return 1
    wording.say(wording.line("joined", url=_joined_url(before, reply)))
    return 0


def main_leave(hub: str, *, is_forced: bool = False) -> int:
    """Leave one hub, as **Leave** does, after a question ``--yes`` answers.

    Args:
        hub: The hub's name, id or number.
        is_forced: Leave without asking.

    Returns:
        0 when the hub is left, 1 for a refusal or a no.
    """
    state = wording.read_state()
    if state is None:
        return 1
    row = wording.choose_hub(names.hub_rows(state), hub)
    if row is None:
        return 1
    name = wording.hub_name(row)
    if not is_forced and not wording.is_confirmed(
        wording.line("leave_question", hub=name)
    ):
        wording.say(wording.line("nothing_changed"))
        return 1
    hub_id = str(row.get("hub_id") or row.get("binding_id", ""))
    if wording.post("/api/leave", {"hub_id": hub_id}) is None:
        return 1
    wording.say(wording.line("left", hub=name))
    return 0


def main_open(hub: str) -> int:
    """Open one hub's panel in the browser, as **Panel** does.

    Args:
        hub: The hub's name, id or number.

    Returns:
        0 once the browser was told to open, 1 for a refusal.
    """
    state = wording.read_state()
    if state is None:
        return 1
    row = wording.choose_hub(names.hub_rows(state), hub)
    if row is None:
        return 1
    hub_id = str(row.get("hub_id") or row.get("binding_id", ""))
    if wording.post("/api/panel/open", {"hub_id": hub_id}) is None:
        return 1

    def is_opened(fresh: dict) -> bool:
        return not (_hub_row(fresh, hub_id).get("jobs") or {}).get("is_opening_panel")

    fresh = wording.settled_state(is_opened)
    if fresh is None:
        return 1
    failure = wording.refusal_of(_hub_row(fresh, hub_id).get("last_error") or {})
    if failure is not None:
        wording.refuse(failure["code"], failure["params"])
        return 1
    wording.say(wording.line("panel_opening", hub=wording.hub_name(row)))
    return 0


def main_show(hub: str) -> int:
    """Print one hub's **Details**.

    Args:
        hub: The hub's name, id or number.

    Returns:
        0, or 1 for a hub that matches nothing.
    """
    state = wording.read_state()
    if state is None:
        return 1
    row = wording.choose_hub(names.hub_rows(state), hub)
    if row is None:
        return 1
    wording.say(f"{wording.hub_name(row)}  {state_line(row)}".rstrip())
    is_connected = row.get("connection") == CONNECTION_CONNECTED
    way = str(row.get("reached_through", "") or "")
    if is_connected:
        connected_at = row.get("connected_at")
        length = (
            _duration(time.time() - connected_at)
            if _is_number(connected_at)
            else EMPTY_VALUE
        )
        figures = [
            ("ui.details.path", _path_title(row, way)),
            ("ui.details.rtt", _ms(row.get("rtt_ms"))),
            ("ui.details.connected_for", length),
            ("ui.details.session_up", _size(row.get("session_up_bytes"))),
            ("ui.details.session_down", _size(row.get("session_down_bytes"))),
        ]
    else:
        last = row.get("last_connected_at")
        when = (
            _ago(time.time() - last)
            if _is_number(last)
            else _word("ui.details.never", "")
        )
        figures = [
            ("ui.details.last_connected", when),
            ("ui.details.last_path", _path_title(row, way)),
        ]
    wording.print_table([["", _word(key, ""), value] for key, value in figures])
    if is_connected:
        usage = (row.get("usage_today") or {}).get("features") or {}
        wording.say(_word("ui.details.usage", ""))
        cells = [
            ["", _word(f"ui.feature.{feature}", feature), _size(usage[feature])]
            for feature in CLIENT_USAGE_FEATURES
            if feature in usage
        ]
        if cells:
            wording.print_table(cells)
    last_round_at = row.get("last_round_at")
    title = _word("ui.details.paths", "")
    if _is_number(last_round_at):
        title += " · " + _word(
            "ui.details.last_round", "", {"time": _clock(last_round_at)}
        )
    wording.say(title)
    paths = row.get("paths") or []
    if paths:
        wording.print_table(
            [
                [
                    "",
                    _path_title(row, str(path.get("path", ""))),
                    str(path.get("address", "") or EMPTY_VALUE),
                    _result_word(str(path.get("result", "") or "")),
                    _ms(path.get("handshake_ms")),
                ]
                for path in paths
            ]
        )
    test = row.get("test")
    if isinstance(test, dict):
        _print_test(row, test)
    return 0


def main_set(hub: str, *, paths: list, auto_connect: "bool | None") -> int:
    """Change the switches of one hub's **Configure** but **Use**.

    Args:
        hub: The hub's name, id or number.
        paths: ``<path>=on|off`` as typed, one per ``--path``.
        auto_connect: **Use at start**; None leaves it.

    Returns:
        0 once saved, 1 for a refusal.
    """
    if not paths and auto_connect is None:
        wording.say(wording.line("hub_flags_missing"), is_error=True)
        return 1
    state = wording.read_state()
    if state is None:
        return 1
    row = wording.choose_hub(names.hub_rows(state), hub)
    if row is None:
        return 1
    switches = {
        str(path.get("path", "")): path.get("is_enabled") is not False
        for path in row.get("paths") or []
    }
    for typed in paths:
        path, _, value = typed.partition("=")
        if value not in ("on", "off"):
            wording.say(wording.line("path_value_invalid", value=typed), is_error=True)
            return 1
        if path not in switches:
            wording.unknown_name("what_path", path, list(switches))
            return 1
        switches[path] = value == "on"
    if auto_connect is None:
        auto_connect = (row.get("overlay") or {}).get("is_auto_connect") is True
    hub_id = str(row.get("hub_id") or row.get("binding_id", ""))
    body = {"hub_id": hub_id, "paths": switches, "is_auto_connect": auto_connect}
    if wording.post("/api/hub/config", body) is None:
        return 1
    wording.say(wording.line("hub_saved", hub=wording.hub_name(row)))
    return 0


def main_test(hub: str, *, traffic_mb: int = 0, export: str = "") -> int:
    """Run one hub's performance test, as **Start test** does.

    Args:
        hub: The hub's name, id or number.
        traffic_mb: About how many MB each path moves; 0 for 10.
        export: A file to write the report to; empty writes none.

    Returns:
        0 once the test ended, 1 for a refusal.
    """
    state = wording.read_state()
    if state is None:
        return 1
    row = wording.choose_hub(names.hub_rows(state), hub)
    if row is None:
        return 1
    hub_id = str(row.get("hub_id") or row.get("binding_id", ""))
    body = {
        "hub_id": hub_id,
        "traffic_mb": traffic_mb or CLIENT_TEST_TRAFFIC_DEFAULT_MB,
    }
    if wording.post("/api/test/start", body) is None:
        return 1
    wait_s = max(len(row.get("paths") or []), 1) * CLIENT_TEST_PATH_TIMEOUT_S

    def is_done(fresh: dict) -> bool:
        return not (_hub_row(fresh, hub_id).get("jobs") or {}).get("is_testing")

    fresh = wording.settled_state(is_done, timeout_s=wait_s + TEST_WAIT_MARGIN_S)
    if fresh is None:
        return 1
    ended = _hub_row(fresh, hub_id)
    failure = wording.refusal_of(ended.get("last_error") or {})
    if failure is not None:
        wording.refuse(failure["code"], failure["params"])
        return 1
    test = ended.get("test")
    if not isinstance(test, dict):
        wording.refuse("test_missing")
        return 1
    _print_test(ended, test)
    if not export:
        return 0
    reply = wording.post("/api/test/report", {"hub_id": hub_id})
    if reply is None:
        return 1
    try:
        with open(export, "w", encoding="utf-8") as stream:
            stream.write(json.dumps(reply.get("report") or {}, indent=2) + "\n")
    except OSError as error:
        wording.refuse("export_failed", {"detail": str(error)})
        return 1
    wording.say(wording.line("test_exported", path=export))
    return 0


def state_line(hub: dict) -> str:
    """One hub's state line, in the window's words and the client's language.

    Args:
        hub: The hub's row of the state payload.

    Returns:
        The state word, its way in and round trip while connected, or what
        ends a wait: the seconds until the next round, a refused join's
        reason, Reconnect, or the step that ends a wait on a client too old.
    """
    connection = str(hub.get("connection", ""))
    if connection == CONNECTION_CONNECTED:
        return _connected_line(hub)
    if connection == CONNECTION_WAITING:
        return _waiting_line(hub)
    if connection == CONNECTION_REPLACED:
        return f"{_word('ui.state.replaced', connection)} · {_word('ui.reconnect', '')}"
    return _word(f"ui.state.{connection}", connection)


def _connected_line(hub: dict) -> str:
    """A connected hub's word with its way in and its round trip."""
    way = str(hub.get("reached_through", "") or "")
    catalog = words.words(CLIENT_DEFAULT_LANGUAGE)
    if way and f"ui.through.{way}" in catalog:
        text = _word(
            "ui.state.connected_through",
            "",
            {"way": _word(f"ui.through.{way}", way)},
        )
    else:
        text = _word("ui.state.connected", CONNECTION_CONNECTED)
    rtt = hub.get("rtt_ms")
    if isinstance(rtt, (int, float)) and not isinstance(rtt, bool):
        text += " · " + _word("ui.state.rtt", "", {"ms": round(rtt)})
    return text


def _waiting_line(hub: dict) -> str:
    """A waiting hub's reason, then what ends the wait."""
    reason = str(hub.get("wait_reason", "") or "")
    text = _word(f"ui.state.{reason}", reason)
    code = hub.get("wait_code")
    if reason == WAIT_JOIN_REFUSED and isinstance(code, dict) and code.get("code"):
        return f"{text} · {wording.word_code(str(code['code']), code.get('params'))}"
    if (
        reason == WAIT_TOO_OLD
        and isinstance(code, dict)
        and code.get("code") == CLIENT_REFUSAL_CODE_PROTOCOL_TOO_OLD
    ):
        return f"{text} · {_word('ui.action.update_client', '')}"
    next_round_at = hub.get("next_round_at")
    if isinstance(next_round_at, bool) or not isinstance(next_round_at, (int, float)):
        return text
    left = math.ceil(next_round_at - time.time())
    if left <= 0:
        return _word("ui.state.connecting", "connecting")
    return f"{text} · {_word('ui.action.retry_in', '', {'s': left})}"


def _print_test(hub: dict, test: dict) -> None:
    """Print a finished test's title line and its summary table."""
    started_at, finished_at = test.get("started_at"), test.get("finished_at")
    paths = test.get("paths") or []
    if _is_number(started_at) and _is_number(finished_at):
        params = {
            "date": time.strftime("%Y-%m-%d %H:%M", time.localtime(finished_at)),
            "count": len(paths),
            "duration": _duration(finished_at - started_at),
        }
        wording.say(_word("ui.test.last", "", params))
    limit = test.get("round_trip_timeout_ms")
    path_word = _word("ui.details.col_path", "")
    handshake_word = _word("ui.details.col_handshake", "")
    if test.get("is_reach_only") is True:
        rows = [["", path_word, _word("ui.details.col_result", ""), handshake_word]]
        for path in paths:
            rows.append(
                [
                    "",
                    _path_title(hub, str(path.get("path", ""))),
                    _result_word(str(path.get("result", "") or "")),
                    _ms(path.get("handshake_ms")),
                ]
            )
        wording.print_table(rows)
        return
    header = ["", path_word, handshake_word, "p50", "p95", "p99"]
    header += [
        _word(f"ui.test.{key}", key)
        for key in (
            "col_jitter",
            "col_timeouts",
            "col_down",
            "col_up",
            "col_down_loss",
            "col_up_loss",
            "col_loaded_down",
            "col_loaded_up",
        )
    ]
    rows = [header]
    for path in paths:
        title = _path_title(hub, str(path.get("path", "")))
        if path.get("result") != RESULT_CLOSED:
            rows.append(["", title, _result_word(str(path.get("result", "") or ""))])
            continue
        loaded = path.get("loaded_rtt_p95_ms") or {}
        rows.append(
            [
                "",
                title,
                _ms(path.get("handshake_ms")),
                _rtt(path, "rtt_p50_ms", limit),
                _rtt(path, "rtt_p95_ms", limit),
                _rtt(path, "rtt_p99_ms", limit),
                _ms(path.get("jitter_ms")),
                _unit(path.get("timeout_pct"), "%"),
                _unit(path.get("down_mbps"), "Mbit/s"),
                _unit(path.get("up_mbps"), "Mbit/s"),
                _unit(path.get("down_loss_pct"), "%"),
                _unit(path.get("up_loss_pct"), "%"),
                _rtt(loaded, "download", limit),
                _rtt(loaded, "upload", limit),
            ]
        )
    width = len(header)
    wording.print_table([cells + [""] * (width - len(cells)) for cells in rows])


def _path_title(hub: dict, path: str) -> str:
    """A path's word, with its node, link or IP version after ``·``."""
    if not path:
        return EMPTY_VALUE
    word = _word(f"ui.through.{path}", path) if path in THROUGH_WAYS else path
    entry = next(
        (item for item in hub.get("paths") or [] if item.get("path") == path), {}
    )
    detail = ""
    if entry.get("node"):
        detail = str(entry["node"])
    elif entry.get("link") in ("p2p", "relayed"):
        detail = _word(f"ui.link.{entry['link']}", entry["link"])
    elif path == "direct" and entry.get("ip_version") in (4, 6):
        detail = _word(f"ui.ip.{entry['ip_version']}", "")
    return f"{word} · {detail}" if detail else word


def _result_word(result: str) -> str:
    """A path's result in a round, in the window's words."""
    if not result:
        return EMPTY_VALUE
    return _word(f"ui.path_result.{result}", result)


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _number(value: float) -> str:
    """A figure as the window writes it: whole from 10, one decimal below."""
    if abs(value) >= 10:
        return str(round(value))
    return f"{value:.1f}".removesuffix(".0")


def _unit(value, unit: str) -> str:
    """A figure with its unit, or the empty mark."""
    return f"{_number(value)} {unit}" if _is_number(value) else EMPTY_VALUE


def _ms(value) -> str:
    return _unit(value, "ms")


def _rtt(figures: dict, key: str, limit) -> str:
    """A test's round-trip figure.

    ``> limit`` for one past the timeout, which the test holds as null, and
    the empty mark for one the test did not measure.
    """
    if key not in figures:
        return EMPTY_VALUE
    value = figures[key]
    if value is None and _is_number(limit):
        return f"> {limit} ms"
    return _ms(value)


def _size(value) -> str:
    """Bytes in decimal units."""
    size = float(value) if _is_number(value) and value > 0 else 0.0
    unit = 0
    while size >= 1000 and unit < len(BYTE_UNITS) - 1:
        size /= 1000
        unit += 1
    figure = str(round(size)) if unit == 0 else _number(size)
    return f"{figure} {BYTE_UNITS[unit]}"


def _duration(seconds: float) -> str:
    """A length of time: hours and minutes, minutes and seconds, or seconds."""
    total = max(0, round(seconds))
    hours, minutes, rest = total // 3600, (total % 3600) // 60, total % 60
    if hours:
        return _word("ui.time.h_min", "", {"h": hours, "min": minutes})
    if minutes and rest:
        return _word("ui.time.min_s", "", {"min": minutes, "s": rest})
    if minutes:
        return _word("ui.time.min", "", {"min": minutes})
    return _word("ui.time.s", "", {"s": rest})


def _ago(seconds: float) -> str:
    """How long ago a moment was, in its largest whole unit."""
    if seconds < 60:
        return _word("ui.time.just_now", "")
    if seconds < 3600:
        return _word("ui.time.minutes_ago", "", {"n": int(seconds // 60)})
    if seconds < 86400:
        return _word("ui.time.hours_ago", "", {"n": int(seconds // 3600)})
    return _word("ui.time.days_ago", "", {"n": int(seconds // 86400)})


def _clock(at: float) -> str:
    """A moment's local time of day."""
    return time.strftime("%H:%M", time.localtime(at))


def _word(key: str, fallback: str, params: "dict | None" = None) -> str:
    """One catalog key's English word, or the fallback."""
    if key not in words.words(CLIENT_DEFAULT_LANGUAGE):
        return fallback
    return words.word(CLIENT_DEFAULT_LANGUAGE, key, params or {})


def _hub_row(state: dict, hub_id: str) -> dict:
    """One hub's row by its id or its binding's, empty when it is gone."""
    for row in names.hub_rows(state):
        if hub_id in (row.get("hub_id"), row.get("binding_id")):
            return row
    return {}


def _joined_url(before: dict, after: dict) -> str:
    """The address of the hub a join added, empty when none was."""
    held = {str(row.get("binding_id", "")) for row in names.hub_rows(before)}
    rows = names.hub_rows(after)
    fresh = [row for row in rows if str(row.get("binding_id", "")) not in held]
    if fresh:
        return str(fresh[0].get("gateway_url", ""))
    return str(rows[-1].get("gateway_url", "")) if rows else ""
