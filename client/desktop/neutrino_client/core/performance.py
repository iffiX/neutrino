"""One hub's performance test: each path in turn through the transport.

The core plans the test and the transport measures it: each path's
candidates go to the transport's ``path_test``, which dials them, opens a
probe with the hello it is given and runs the path's steps, or for a hub
that is not connected stops at the handshake, or for a hub of 4 measures the
live session's round trips (transport.md, "The performance test, in the
transport"). A path whose virtual network is not on is not dialled. The
answer of each path is its row of the finished test; a ``bench_busy`` ends
the test with no new result. The report the test exports names no address,
port, hub id, device or account.

Not pure: runs a thread that waits on the transport.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import json
import threading
import time

from neutrino_client.constants import (
    CLIENT_TEST_IDLE_ROUND_TRIPS,
    CLIENT_TEST_LOAD_SECONDS,
    CLIENT_TEST_PATH_TIMEOUT_S,
    CLIENT_TEST_REPORT_FORMAT,
    CLIENT_TEST_ROUND_TRIP_TIMEOUT_MS,
)
from neutrino_client.exceptions import GatewayUnreachable

# The figures a path's answer may carry, in the order the state holds them.
FIGURE_FIELDS = (
    "handshake_ms",
    "rtt_p50_ms",
    "rtt_p95_ms",
    "rtt_p99_ms",
    "jitter_ms",
    "timeout_pct",
    "down_mbps",
    "up_mbps",
    "down_loss_pct",
    "up_loss_pct",
    "loaded_rtt_p95_ms",
)
# The steps a path goes through, and the stage a path waits in or ends at.
STAGE_WAITING = "waiting"
STAGE_DONE = "done"
STAGES = ("handshake", "idle", "download", "upload")
CODE_BENCH_BUSY = "bench_busy"
# The provider each frp path's report names.
FRP_PROVIDERS = {"sakurafrp": "SakuraFrp", "openfrp": "OpenFrp"}
OVERLAY_PATHS = ("netbird", "easytier")
IP_PATHS = ("lan", "direct")


def _start_daemon_thread(target) -> None:
    threading.Thread(target=target, daemon=True).start()


def path_row(path: str, answer: dict) -> dict:
    """A finished path's row of the test from the transport's answer.

    Args:
        path: The path.
        answer: ``path_test``'s answer.

    Returns:
        ``{path, result, ...figures}``: the figures the answer carries, and
        ``result`` alone with ``handshake_ms`` for a path that ended early.
    """
    row = {"path": path, "result": str(answer.get("result", "") or "no_answer")}
    for field in FIGURE_FIELDS:
        if field in answer:
            row[field] = answer[field]
    if "handshake_ms" not in row:
        row["handshake_ms"] = None
    return row


class HubPathTest:
    """The one test of one hub that runs, and the plan it follows."""

    def __init__(
        self,
        *,
        command,
        log=print,
        on_change=None,
        on_done=None,
        on_refused=None,
        start_thread=None,
        wall_clock=time.time,
    ):
        """
        Args:
            command: ``command(name, fields, timeout_s)`` sends a command to
                the transport and returns its answer, raising
                GatewayUnreachable when the transport is not there.
            log: Called with one line per path and at the end.
            on_change: Called with nothing after every change of the run.
            on_done: Called with the finished test.
            on_refused: Called with ``{code, params}`` when the test ended
                with no result.
            start_thread: ``start_thread(target)`` runs the test; None uses
                a daemon thread.
            wall_clock: Seconds since the epoch.
        """
        self._command = command
        self._log = log
        self._on_change = on_change or (lambda: None)
        self._on_done = on_done or (lambda test: None)
        self._on_refused = on_refused or (lambda code: None)
        self._start_thread = start_thread or _start_daemon_thread
        self._wall_clock = wall_clock
        self._lock = threading.Lock()
        self._run: "dict | None" = None
        self._is_stopped = False

    def run_row(self) -> "dict | None":
        """The running test's ``{traffic_mb, started_at, is_reach_only, paths}``."""
        with self._lock:
            if self._run is None:
                return None
            return {
                "traffic_mb": self._run["traffic_mb"],
                "started_at": self._run["started_at"],
                "is_reach_only": self._run["is_reach_only"],
                "paths": [dict(step) for step in self._run["steps"]],
            }

    def is_running(self) -> bool:
        """Whether a test runs."""
        with self._lock:
            return self._run is not None

    def start(self, plan: dict) -> bool:
        """Start a test unless one runs.

        Args:
            plan: ``{binding, traffic_mb, is_reach_only, is_live, hello,
                paths: [{path, candidates, result}]}``: ``result`` set for a
                path that is not dialled, ``overlay_off``.

        Returns:
            True when the test started; False while one runs.
        """
        with self._lock:
            if self._run is not None:
                return False
            self._is_stopped = False
            self._run = {
                "traffic_mb": plan["traffic_mb"],
                "started_at": self._wall_clock(),
                "is_reach_only": plan["is_reach_only"],
                "steps": [
                    {"path": item["path"], "stage": STAGE_WAITING, "progress": 0.0}
                    for item in plan["paths"]
                ],
                "current": -1,
            }
        self._on_change()
        self._start_thread(lambda: self._run_plan(plan))
        return True

    def take_step(self, line: dict) -> None:
        """Take the transport's ``path_test_step`` of the path that runs."""
        stage = str(line.get("stage", "") or "")
        try:
            progress = float(line.get("progress") or 0)
        except (TypeError, ValueError):
            return
        with self._lock:
            if self._run is None or self._run["current"] < 0:
                return
            step = self._run["steps"][self._run["current"]]
            if stage in STAGES:
                step["stage"] = stage
            step["progress"] = min(max(progress, 0.0), 1.0)
        self._on_change()

    def stop(self) -> None:
        """End the test: no further path is dialled, and none is kept."""
        with self._lock:
            self._is_stopped = True
            self._run = None
        self._on_change()

    def _run_plan(self, plan: dict) -> None:
        """Run each path in turn and keep the finished test."""
        rows = []
        down_bytes = int(plan["traffic_mb"] * 1_000_000 // 2)
        for index, item in enumerate(plan["paths"]):
            with self._lock:
                if self._is_stopped or self._run is None:
                    return
                self._run["current"] = index
                self._run["steps"][index]["stage"] = STAGES[0]
            self._on_change()
            if item.get("result"):
                row = {
                    "path": item["path"],
                    "result": item["result"],
                    "handshake_ms": None,
                }
            else:
                fields = {
                    "binding": plan["binding"],
                    "candidates": item["candidates"],
                    "down_bytes": down_bytes,
                    "up_bytes": down_bytes,
                }
                if plan["is_live"]:
                    fields["is_live"] = True
                elif not plan["is_reach_only"]:
                    fields["hello"] = plan["hello"]
                try:
                    answer = self._command(
                        "path_test", fields, CLIENT_TEST_PATH_TIMEOUT_S
                    )
                except GatewayUnreachable as error:
                    answer = {
                        "result": "no_answer",
                        "code": "transport_unavailable",
                        "params": {"detail": str(error)},
                    }
                if answer.get("code") == CODE_BENCH_BUSY:
                    self._log(
                        f"test: the hub runs another test; {item['path']} not measured"
                    )
                    self._end_refused(
                        {
                            "code": CODE_BENCH_BUSY,
                            "params": dict(answer.get("params") or {}),
                        }
                    )
                    return
                row = path_row(item["path"], answer)
            self._log(f"test: {item['path']} {row['result']}")
            rows.append(row)
            with self._lock:
                if self._run is None:
                    return
                self._run["steps"][index].update(stage=STAGE_DONE, progress=1.0)
            self._on_change()
        with self._lock:
            if self._run is None:
                return
            test = {
                "traffic_mb": self._run["traffic_mb"],
                "round_trip_timeout_ms": CLIENT_TEST_ROUND_TRIP_TIMEOUT_MS,
                "started_at": self._run["started_at"],
                "finished_at": self._wall_clock(),
                "is_reach_only": self._run["is_reach_only"],
                "paths": rows,
            }
            self._run = None
        self._on_done(test)
        self._on_change()

    def _end_refused(self, code: dict) -> None:
        with self._lock:
            self._run = None
        self._on_refused(code)
        self._on_change()


def report_of(test: dict, *, client: dict, hub: dict, paths: list) -> dict:
    """The exported report of a finished test, naming no place or person.

    Args:
        test: The finished test.
        client: ``{version, os, arch}``.
        hub: ``{version, os}``.
        paths: The hub's ``paths[]``, for each path's node, link and IP
            version.

    Returns:
        The document ``neutrino-path-test-<date>.json`` holds.
    """
    by_path = {row.get("path"): row for row in paths}
    rows = []
    for tested in test.get("paths") or []:
        path = tested.get("path", "")
        base = by_path.get(path) or {}
        row = {"path": path}
        if path in FRP_PROVIDERS:
            row["provider"] = FRP_PROVIDERS[path]
            row["node"] = str(base.get("node", "") or "")
        if path in OVERLAY_PATHS and base.get("link"):
            row["link"] = base["link"]
        if path in IP_PATHS and base.get("ip_version"):
            row["ip_version"] = base["ip_version"]
        for key, value in tested.items():
            if key != "path":
                row[key] = value
        rows.append(row)
    return {
        "format": CLIENT_TEST_REPORT_FORMAT,
        "date": time.strftime("%Y-%m-%d", time.localtime(test.get("finished_at") or 0)),
        "client": dict(client),
        "hub": dict(hub),
        "test": {
            "traffic_mb": test.get("traffic_mb"),
            "round_trip_timeout_ms": test.get("round_trip_timeout_ms"),
            "idle_round_trips": CLIENT_TEST_IDLE_ROUND_TRIPS,
            "load_seconds": CLIENT_TEST_LOAD_SECONDS,
            "is_reach_only": test.get("is_reach_only") is True,
        },
        "paths": rows,
    }


def report_text(report: dict) -> str:
    """The text Export JSON writes.

    Args:
        report: The report, as ``report_of`` builds it.

    Returns:
        The report as indented JSON, a newline at its end.
    """
    return json.dumps(report, indent=2) + "\n"


def report_html(template: str, report: str, page: dict, catalog: dict) -> str:
    """The HTML report: the template with its three blocks filled.

    Args:
        template: ``report.html``, holding ``<!--report-->``, ``<!--page-->``
            and ``<!--words-->`` once each.
        report: The text Export JSON writes.
        page: What the Details page shows beside the report.
        catalog: The words of the language the page shows.

    Returns:
        The document, every ``<`` of a block written as ``\\u003c``.
    """
    for marker, text in (
        ("<!--report-->", report),
        ("<!--page-->", json.dumps(page, ensure_ascii=False)),
        ("<!--words-->", json.dumps(catalog, ensure_ascii=False)),
    ):
        template = template.replace(marker, text.replace("<", "\\u003c"))
    return template
