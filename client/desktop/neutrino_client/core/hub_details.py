"""What one hub's Details page and Configure read, kept beside its session.

Each round leaves one result per path, the best of that path's candidates
as the transport's ``round_paths`` names them; the heartbeat pings of the
last ``CLIENT_RTT_HISTORY_S`` make the round trip line; the session's own
bytes and today's usage come from the transport's ``usage`` counts, each
stream counted by the feature its entry belongs to, by its app and by its
path, and started again at local midnight. The paths switched off,
**Connect at start**, today's usage and the last test are kept with the
binding.

Pure: the session hands it every fact and writes what it returns.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import threading
import time

from neutrino_client.constants import (
    CLIENT_RTT_HISTORY_S,
    CLIENT_ROUND_RESULTS,
    CLIENT_USAGE_FEATURES,
)

# The entry types each feature of today's usage counts.
FEATURE_OF_TYPE = {
    "web": "apps",
    "port": "apps",
    "rdp": "desktops",
    "file": "files",
    "ai": "ai",
    "ssh": "terminals",
}
# The stream kinds a terminal opens.
TERMINAL_KINDS = ("shell", "exec")


def local_day(at: float) -> str:
    """The local date of a moment, ``YYYY-MM-DD``."""
    return time.strftime("%Y-%m-%d", time.localtime(at))


def best_result(results: list) -> str:
    """The best of a path's candidates' results, in ``CLIENT_ROUND_RESULTS`` order."""
    for result in CLIENT_ROUND_RESULTS:
        if result in results:
            return result
    return ""


def empty_usage(day: str) -> dict:
    """No bytes yet on a day."""
    return {"day": day, "features": {}, "apps": [], "paths": {}}


class HubDetails:
    """One hub's rounds, heartbeats, session figures, usage and switches."""

    def __init__(self, *, binding: dict, wall_clock=time.time):
        """
        Args:
            binding: The binding, whose ``paths_off``, ``is_auto_connect``,
                ``usage`` and ``test`` start what this keeps.
            wall_clock: Seconds since the epoch.
        """
        self._wall_clock = wall_clock
        self._lock = threading.Lock()
        self._paths_off = set(binding.get("paths_off") or [])
        self._is_auto_connect = binding.get("is_auto_connect") is True
        self._results: dict = {}
        self._last_round_at: "float | None" = None
        self._beats: list = []
        self._connected_at: "float | None" = None
        self._last_connected_at: "float | None" = None
        self._session_bytes = (0, 0)
        usage = binding.get("usage")
        today = local_day(wall_clock())
        self._usage = (
            _clean_usage(usage)
            if isinstance(usage, dict) and usage.get("day") == today
            else empty_usage(today)
        )
        self._is_usage_dirty = False
        test = binding.get("test")
        self._test = dict(test) if isinstance(test, dict) else None

    # --- the switches of Configure ---

    def paths_off(self) -> set:
        """The paths switched off."""
        with self._lock:
            return set(self._paths_off)

    def is_auto_connect(self) -> bool:
        """Whether a start connects the hub's virtual network."""
        with self._lock:
            return self._is_auto_connect

    def set_config(self, paths_off, is_auto_connect: bool) -> bool:
        """Take the switches a Save sends.

        Returns:
            Whether the paths switched off changed.
        """
        with self._lock:
            paths = set(paths_off)
            is_changed = paths != self._paths_off
            self._paths_off = paths
            self._is_auto_connect = bool(is_auto_connect)
        return is_changed

    # --- rounds ---

    def take_round(self, candidates: list) -> None:
        """Keep one result per path from a round's candidates.

        Args:
            candidates: ``round_paths``'s ``[{address, path, result,
                handshake_ms}]``.
        """
        by_path: dict = {}
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            path = str(candidate.get("path", "") or "")
            if path:
                by_path.setdefault(path, []).append(candidate)
        results = {}
        for path, rows in by_path.items():
            result = best_result([str(row.get("result", "") or "") for row in rows])
            times = [
                row.get("handshake_ms")
                for row in rows
                if row.get("result") == result and row.get("handshake_ms") is not None
            ]
            results[path] = {
                "result": result,
                "handshake_ms": min(times) if times else None,
            }
        with self._lock:
            self._results = results
            self._last_round_at = self._wall_clock()

    def result_of(self, path: str) -> dict:
        """A path's result in the last round, ``{result, handshake_ms}``."""
        with self._lock:
            held = self._results.get(path)
        return dict(held) if held else {"result": "", "handshake_ms": None}

    def last_round_at(self) -> "float | None":
        """When the last round ended; None before the first."""
        with self._lock:
            return self._last_round_at

    # --- the heartbeat ---

    def note_ping(self, at: float) -> None:
        """A heartbeat ping went at ``at``; no pong yet."""
        with self._lock:
            self._beats.append({"at": at, "rtt_ms": None})
            self._prune()

    def note_pong(self, at: float, rtt_ms: int) -> None:
        """The pong of the ping sent at ``at`` came back after ``rtt_ms``."""
        with self._lock:
            for beat in reversed(self._beats):
                if beat["at"] == at:
                    beat["rtt_ms"] = rtt_ms
                    break

    def rtt_history(self) -> list:
        """The heartbeats of the last ``CLIENT_RTT_HISTORY_S``, oldest first."""
        with self._lock:
            self._prune()
            return [dict(beat) for beat in self._beats]

    def _prune(self) -> None:
        """Drop the heartbeats past the history; the lock is held."""
        since = self._wall_clock() - CLIENT_RTT_HISTORY_S
        self._beats = [beat for beat in self._beats if beat["at"] >= since]

    # --- the session ---

    def note_connected(self) -> None:
        """A session's welcome came."""
        with self._lock:
            self._connected_at = self._wall_clock()
            self._last_connected_at = None
            self._session_bytes = (0, 0)

    def note_ended(self) -> None:
        """The live session ended."""
        with self._lock:
            if self._connected_at is not None:
                self._last_connected_at = self._wall_clock()
            self._connected_at = None
            self._session_bytes = (0, 0)

    def session_figures(self) -> dict:
        """``{connected_at, last_connected_at, session_up_bytes, session_down_bytes}``."""
        with self._lock:
            return {
                "connected_at": self._connected_at,
                "last_connected_at": self._last_connected_at,
                "session_up_bytes": self._session_bytes[0],
                "session_down_bytes": self._session_bytes[1],
            }

    # --- usage ---

    def take_usage(self, answer: dict, entries: list, apps: list) -> bool:
        """Count one ``usage`` answer of the transport.

        Args:
            answer: ``{session_up_bytes, session_down_bytes, streams}``.
            entries: The hub's service entries, each ``{id, type, app_id}``.
            apps: The hub's apps, each ``{id, title, device_name}``.

        Returns:
            Whether today's counts grew.
        """
        entry_of = {str(entry.get("id", "")): entry for entry in entries}
        app_of = {str(app.get("id", "")): app for app in apps}
        today = local_day(self._wall_clock())
        with self._lock:
            if self._connected_at is not None:
                self._session_bytes = (
                    _count(answer.get("session_up_bytes")),
                    _count(answer.get("session_down_bytes")),
                )
            if self._usage.get("day") != today:
                self._usage = empty_usage(today)
            grew = False
            for stream in answer.get("streams") or []:
                if not isinstance(stream, dict):
                    continue
                size = _count(stream.get("up")) + _count(stream.get("down"))
                if size <= 0:
                    continue
                grew = True
                feature, app = _feature_of(stream, entry_of, app_of)
                features = self._usage["features"]
                features[feature] = features.get(feature, 0) + size
                path = str(stream.get("path", "") or "")
                if path:
                    paths = self._usage["paths"]
                    paths[path] = paths.get(path, 0) + size
                if app is not None:
                    _add_app(self._usage["apps"], app, size)
            if grew:
                self._is_usage_dirty = True
            return grew

    def usage_today(self) -> dict:
        """``{features, apps, paths}`` of today, the largest app first."""
        today = local_day(self._wall_clock())
        with self._lock:
            if self._usage.get("day") != today:
                self._usage = empty_usage(today)
            return {
                "features": {
                    feature: self._usage["features"][feature]
                    for feature in CLIENT_USAGE_FEATURES
                    if feature in self._usage["features"]
                },
                "apps": sorted(
                    (dict(app) for app in self._usage["apps"]),
                    key=lambda app: -app["bytes"],
                ),
                "paths": dict(self._usage["paths"]),
            }

    def usage_to_save(self) -> "dict | None":
        """Today's counts when they grew since the last save, else None."""
        with self._lock:
            if not self._is_usage_dirty:
                return None
            self._is_usage_dirty = False
            return _clean_usage(self._usage)

    # --- the test ---

    def test(self) -> "dict | None":
        """The last finished test, None before the first."""
        with self._lock:
            return dict(self._test) if self._test is not None else None

    def set_test(self, test: dict) -> None:
        """Keep a finished test as the last one."""
        with self._lock:
            self._test = dict(test)


def _count(value) -> int:
    """A byte count, 0 for anything that is not one."""
    try:
        return max(int(value), 0)
    except (TypeError, ValueError):
        return 0


def _feature_of(stream: dict, entry_of: dict, app_of: dict) -> tuple:
    """The feature a stream counts toward, and its app's ``{name, machine}``.

    Returns:
        ``(feature, app)``, ``app`` None for a stream of no app.
    """
    if stream.get("is_panel") is True:
        return "panel", None
    kind = str(stream.get("kind", "") or "")
    if kind in TERMINAL_KINDS:
        return "terminals", None
    entry = entry_of.get(str(stream.get("id", "") or ""))
    if entry is None:
        return "apps", None
    feature = FEATURE_OF_TYPE.get(str(entry.get("type", "") or ""), "apps")
    if feature != "apps":
        return feature, None
    app = app_of.get(str(entry.get("app_id", "") or ""))
    if app is None:
        return feature, None
    return feature, {
        "name": str(app.get("title", "") or ""),
        "machine": str(app.get("device_name", "") or ""),
    }


def _add_app(apps: list, app: dict, size: int) -> None:
    """Add bytes to an app's row of today, making the row at its first bytes."""
    for row in apps:
        if row["name"] == app["name"] and row["machine"] == app["machine"]:
            row["bytes"] += size
            return
    apps.append({**app, "bytes": size})


def _clean_usage(usage: dict) -> dict:
    """A copy of kept usage, every count a whole number."""
    features = usage.get("features") if isinstance(usage.get("features"), dict) else {}
    paths = usage.get("paths") if isinstance(usage.get("paths"), dict) else {}
    apps = usage.get("apps") if isinstance(usage.get("apps"), list) else []
    return {
        "day": str(usage.get("day", "") or ""),
        "features": {str(key): _count(value) for key, value in features.items()},
        "paths": {str(key): _count(value) for key, value in paths.items()},
        "apps": [
            {
                "name": str(app.get("name", "") or ""),
                "machine": str(app.get("machine", "") or ""),
                "bytes": _count(app.get("bytes")),
            }
            for app in apps
            if isinstance(app, dict)
        ],
    }
