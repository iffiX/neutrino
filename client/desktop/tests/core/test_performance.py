"""One hub's performance test, against a scripted transport command.

Each path goes to the transport's ``path_test`` in turn, with the probe's
hello for a full test, with no hello for a reach-only one and as the live
session for a hub of 4, each direction at half the traffic chosen; a path
whose network is off is not dialled; each step the transport names moves
the path's bar; the finished test keeps each path's figures; a
``bench_busy`` ends the test with no result and runs no further path; a
second start while one runs is refused; a stop keeps nothing; the report
names no address, port, hub id, device or account.
"""

import json

from neutrino_client.constants import (
    CLIENT_TEST_PATH_TIMEOUT_S,
    CLIENT_TEST_REPORT_FORMAT,
)
from neutrino_client.control.page import gui_asset
from neutrino_client.core.performance import (
    HubPathTest,
    path_row,
    report_html,
    report_of,
    report_text,
)
from neutrino_client.exceptions import GatewayUnreachable

HELLO = {"type": "hello", "protocol": 5, "is_probe": True}
LAN = [{"address": "tcp://192.168.1.2:8443", "path": "lan"}]
DIRECT = [{"address": "tcp://203.0.113.9:8443", "path": "direct"}]
FIGURES = {
    "result": "closed",
    "handshake_ms": 4,
    "rtt_p50_ms": 2,
    "rtt_p95_ms": 3,
    "rtt_p99_ms": None,
    "jitter_ms": 0.4,
    "timeout_pct": 1.5,
    "down_mbps": 800.0,
    "up_mbps": 700.0,
    "down_loss_pct": 0.0,
    "up_loss_pct": 0.1,
    "loaded_rtt_p95_ms": {"idle": 3, "download": 9, "upload": 8},
}


class Commands:
    """The transport's ``path_test``, answering each path from a script."""

    def __init__(self, answers):
        self.answers = dict(answers)
        self.sent = []

    def __call__(self, name, fields, timeout_s):
        self.sent.append((name, fields, timeout_s))
        path = fields["candidates"][0]["path"] if fields["candidates"] else "live"
        answer = self.answers[path]
        if isinstance(answer, Exception):
            raise answer
        return dict(answer)


class Held:
    def __init__(self):
        self.done = []
        self.refused = []


def subject_for(answers, clock=lambda: 1000.0):
    commands = Commands(answers)
    held = Held()
    test = HubPathTest(
        command=commands,
        log=lambda line: None,
        on_done=held.done.append,
        on_refused=held.refused.append,
        start_thread=lambda target: target(),
        wall_clock=clock,
    )
    return test, commands, held


def plan(**fields):
    return {
        "binding": "c1",
        "traffic_mb": 10,
        "is_reach_only": False,
        "is_live": False,
        "hello": HELLO,
        "paths": [
            {"path": "lan", "candidates": LAN},
            {"path": "direct", "candidates": DIRECT},
        ],
        **fields,
    }


def test_each_path_is_tested_in_turn_with_the_probes_hello():
    test, commands, held = subject_for({"lan": FIGURES, "direct": FIGURES})

    assert test.start(plan()) is True

    assert [fields["candidates"] for _, fields, _ in commands.sent] == [LAN, DIRECT]
    name, fields, timeout_s = commands.sent[0]
    assert (name, timeout_s) == ("path_test", CLIENT_TEST_PATH_TIMEOUT_S)
    assert fields == {
        "binding": "c1",
        "candidates": LAN,
        "down_bytes": 5_000_000,
        "up_bytes": 5_000_000,
        "hello": HELLO,
    }
    (finished,) = held.done
    assert finished == {
        "traffic_mb": 10,
        "round_trip_timeout_ms": 3000,
        "started_at": 1000.0,
        "finished_at": 1000.0,
        "is_reach_only": False,
        "paths": [{"path": "lan", **FIGURES}, {"path": "direct", **FIGURES}],
    }
    assert test.is_running() is False
    assert test.run_row() is None


def test_a_reach_only_test_sends_no_hello():
    test, commands, held = subject_for(
        {"lan": {"result": "closed", "handshake_ms": 4}, "direct": {}}
    )

    test.start(plan(is_reach_only=True))

    assert all("hello" not in fields for _, fields, _ in commands.sent)
    assert held.done[0]["paths"] == [
        {"path": "lan", "result": "closed", "handshake_ms": 4},
        {"path": "direct", "result": "no_answer", "handshake_ms": None},
    ]
    assert held.done[0]["is_reach_only"] is True


def test_a_hub_of_4_measures_the_live_session():
    test, commands, held = subject_for({"live": {"result": "closed"}})

    test.start(plan(is_live=True, paths=[{"path": "lan", "candidates": []}]))

    ((_, fields, _),) = commands.sent
    assert fields["is_live"] is True
    assert "hello" not in fields
    assert held.done[0]["paths"][0]["path"] == "lan"


def test_a_path_whose_network_is_off_is_not_dialled():
    test, commands, held = subject_for({"lan": FIGURES})

    test.start(
        plan(
            paths=[
                {"path": "lan", "candidates": LAN},
                {"path": "easytier", "candidates": [], "result": "overlay_off"},
            ]
        )
    )

    assert len(commands.sent) == 1
    assert held.done[0]["paths"][1] == {
        "path": "easytier",
        "result": "overlay_off",
        "handshake_ms": None,
    }


def test_bench_busy_ends_the_test_with_no_result_and_no_further_path():
    test, commands, held = subject_for(
        {"lan": {"code": "bench_busy", "params": {"retry_after_s": 7}}, "direct": {}}
    )

    test.start(plan())

    assert len(commands.sent) == 1
    assert held.done == []
    assert held.refused == [{"code": "bench_busy", "params": {"retry_after_s": 7}}]
    assert test.is_running() is False


def test_a_transport_that_is_gone_reads_no_answer_with_its_code():
    test, _commands, held = subject_for(
        {"lan": GatewayUnreachable("gone"), "direct": FIGURES}
    )

    test.start(plan())

    assert held.done[0]["paths"][0] == {
        "path": "lan",
        "result": "no_answer",
        "handshake_ms": None,
    }


def test_the_bar_follows_each_step_and_a_second_start_is_refused():
    started = []
    test = HubPathTest(
        command=lambda *args: {},
        log=lambda line: None,
        start_thread=started.append,
        wall_clock=lambda: 50.0,
    )

    assert test.start(plan()) is True
    assert test.start(plan()) is False
    assert test.run_row() == {
        "traffic_mb": 10,
        "started_at": 50.0,
        "is_reach_only": False,
        "paths": [
            {"path": "lan", "stage": "waiting", "progress": 0.0},
            {"path": "direct", "stage": "waiting", "progress": 0.0},
        ],
    }
    test.take_step({"stage": "download", "progress": 0.5})
    assert test.run_row()["paths"][0]["stage"] == "waiting"

    test.stop()
    assert test.run_row() is None
    started[0]()
    assert test.run_row() is None


def test_a_step_moves_the_bar_of_the_path_that_runs():
    rows = []
    test = None

    def command(name, fields, timeout_s):
        test.take_step({"stage": "upload", "progress": 1.7})
        rows.append(test.run_row()["paths"][0])
        return FIGURES

    test = HubPathTest(
        command=command,
        log=lambda line: None,
        start_thread=lambda target: target(),
    )
    test.start(plan(paths=[{"path": "lan", "candidates": LAN}]))

    assert rows == [{"path": "lan", "stage": "upload", "progress": 1.0}]


def test_a_path_row_keeps_only_the_figures():
    assert path_row("lan", dict(FIGURES, address="tcp://x:1", extra=1)) == {
        "path": "lan",
        **FIGURES,
    }


def test_the_report_names_no_place_or_person():
    finished = {
        "traffic_mb": 10,
        "round_trip_timeout_ms": 3000,
        "started_at": 1000.0,
        "finished_at": 1000.0,
        "is_reach_only": False,
        "paths": [
            {"path": "lan", **FIGURES},
            {"path": "sakurafrp", "result": "no_answer", "handshake_ms": None},
            {"path": "easytier", "result": "overlay_off", "handshake_ms": None},
        ],
    }
    paths = [
        {"path": "lan", "address": "192.168.1.2:8443", "ip_version": 4, "link": ""},
        {"path": "sakurafrp", "address": "frp.example:3000", "node": "", "link": ""},
        {"path": "easytier", "address": "10.144.0.1:8443", "link": "p2p"},
    ]

    report = report_of(
        finished,
        client={"version": "0.7.0", "os": "linux", "arch": "amd64"},
        hub={"version": "0.7.0", "os": "linux"},
        paths=paths,
    )

    assert report["format"] == CLIENT_TEST_REPORT_FORMAT
    assert report["test"] == {
        "traffic_mb": 10,
        "round_trip_timeout_ms": 3000,
        "idle_round_trips": 200,
        "load_seconds": 10,
        "is_reach_only": False,
    }
    assert [row["path"] for row in report["paths"]] == ["lan", "sakurafrp", "easytier"]
    assert report["paths"][0]["ip_version"] == 4
    assert report["paths"][1]["provider"] == "SakuraFrp"
    assert report["paths"][2]["link"] == "p2p"
    text = json.dumps(report)
    for secret in ("192.168.1.2", "8443", "frp.example", "10.144.0.1", "c1"):
        assert secret not in text
    assert len(report["date"]) == 10


def html_block(html: str, name: str) -> str:
    """The text of one filled block of the HTML report."""
    opening = f'<script id="{name}" type="application/json">'
    return html.split(opening, 1)[1].split("</script>", 1)[0]


def test_the_html_report_fills_the_template_with_the_three_blocks():
    template = gui_asset("report.html")
    report = {"format": "neutrino-path-test/1", "paths": [{"node": "</script>x"}]}
    page = {"hub": "<!--words--></script><b>home</b>"}
    words = {"ui.test.title": "Performance test"}
    for marker in ("<!--report-->", "<!--page-->", "<!--words-->"):
        assert template.count(marker) == 1

    html = report_html(template, report_text(report), page, words)

    assert html.count("</script>") == template.count("</script>")
    assert "<b>" not in html and "<!--words-->" not in html
    assert html_block(html, "report") == report_text(report).replace("<", "\\u003c")
    assert json.loads(html_block(html, "report")) == report
    assert json.loads(html_block(html, "page")) == page
    assert json.loads(html_block(html, "words")) == words
