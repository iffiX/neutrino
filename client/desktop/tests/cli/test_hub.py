"""``nclient hub``: list, join, leave and open against a scripted client.

``list`` numbers each hub and draws its state line as the Hubs page does:
the way in and the round trip while connected, the reason and countdown
while waiting. ``join`` posts the link, ``leave`` asks ``[y/N]`` unless
``--yes``, and ``open`` waits for the panel's job and words its failure.
``show`` prints the Details page's figures, its paths and the last test;
``set`` posts every path's switch and Connect at start, refusing a path
the hub has not got; ``test`` posts the traffic, waits for the test's job,
prints the summary table with a figure past the timeout as ``> 3000 ms``,
words ``bench_busy`` and writes the report with ``--export``. Every verb
with no running client prints ``client_not_running`` and exits 1.
"""

import json
import time

import pytest

from neutrino_client.cli import hub, wording


def test_list_numbers_each_hub_with_its_state_line(running, capsys):
    running.state["hubs"][1]["next_round_at"] = time.time() + 30

    assert hub.main_list() == 0

    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split() == ["1", "home", "Connected", "·", "LAN", "·", "3", "ms"]
    assert lines[1].startswith("2  office  The hub did not answer · retrying in ")


def test_list_says_a_refused_join_and_a_client_too_old(running, capsys):
    running.state["hubs"][0].update(
        connection="waiting",
        wait_reason="join_refused",
        wait_code={"code": "ticket_spent", "params": {}},
    )
    running.state["hubs"][1].update(
        wait_reason="too_old",
        wait_code={"code": "protocol_too_old", "params": {}},
    )

    assert hub.main_list() == 0

    out = capsys.readouterr().out
    assert "Join refused · " + wording.word_code("ticket_spent") in out
    assert "Version too old · update the client" in out


def test_list_speaks_chinese_when_the_client_does(running, chinese, capsys):
    assert hub.main_list() == 0

    assert "已连接 · 局域网 · 3 ms" in capsys.readouterr().out


def test_list_says_no_hub_is_joined(running, capsys):
    running.state["hubs"] = []

    assert hub.main_list() == 0
    assert capsys.readouterr().out.strip() == wording.line("not_joined")


def test_join_posts_the_link_and_names_the_new_hub(running, capsys):
    after = dict(running.state)
    after["hubs"] = running.state["hubs"] + [
        {
            "hub_id": "",
            "hub_name": "",
            "binding_id": "p1",
            "gateway_url": "tcp://n:8443",
        }
    ]
    running.answers["/api/join"] = lambda body: (200, after)

    assert hub.main_join("neutrino://enroll/abc") == 0

    assert running.posts("/api/join") == [{"link": "neutrino://enroll/abc"}]
    assert capsys.readouterr().out.strip() == "joined tcp://n:8443; connecting"


def test_a_refused_link_prints_its_words_and_exits_1(running, capsys):
    refused = dict(running.state, error={"code": "link_unreadable", "params": {}})
    running.answers["/api/join"] = lambda body: (200, refused)

    assert hub.main_join("nonsense") == 1
    assert capsys.readouterr().err.strip() == wording.word_code("link_unreadable")


def test_join_asks_for_the_link_when_none_is_given(running, monkeypatch):
    monkeypatch.setattr(wording, "ask_text", lambda prompt: "neutrino://enroll/typed")

    assert hub.main_join("") == 0
    assert running.posts("/api/join") == [{"link": "neutrino://enroll/typed"}]


def test_leave_with_yes_asks_nothing(running, capsys):
    assert hub.main_leave("office", is_forced=True) == 0

    assert running.posts("/api/leave") == [{"hub_id": "h2"}]
    assert capsys.readouterr().out.strip() == "left office"


def test_leave_names_the_hub_by_its_number(running):
    assert hub.main_leave("1", is_forced=True) == 0
    assert running.posts("/api/leave") == [{"hub_id": "h1"}]


def test_leave_asks_first_and_a_no_changes_nothing(running, monkeypatch, capsys):
    asked = []
    monkeypatch.setattr(
        wording, "is_confirmed", lambda question: asked.append(question) or False
    )

    assert hub.main_leave("home") == 1
    assert running.posts("/api/leave") == []
    assert asked == [wording.line("leave_question", hub="home")]
    assert capsys.readouterr().out.strip() == "nothing changed"


def test_leave_of_a_hub_nobody_joined_prints_the_hubs_there_are(running, capsys):
    assert hub.main_leave("lab", is_forced=True) == 1

    assert capsys.readouterr().err.strip() == (
        "no hub named lab; there are: home, office"
    )


def test_open_waits_for_the_panel_and_says_it_opens(running, capsys):
    reads = []

    def opening(state):
        reads.append(1)
        state["hubs"][0]["jobs"]["is_opening_panel"] = len(reads) < 3

    running.on_state = opening

    assert hub.main_open("home") == 0
    assert running.posts("/api/panel/open") == [{"hub_id": "h1"}]
    assert len(reads) == 3
    assert capsys.readouterr().out.strip() == "opening the panel of home"


def test_open_words_the_failure_of_its_job(running, capsys):
    running.state["hubs"][0]["last_error"] = {
        "code": "permission_denied",
        "params": {"kind": "panel"},
    }

    assert hub.main_open("home") == 1
    assert capsys.readouterr().err.strip() == (
        "the hub gives this client no panel permission"
    )


def test_open_answered_with_a_refusal_exits_1(running, capsys):
    running.answers["/api/panel/open"] = lambda body: (
        403,
        {"code": "client_disabled", "params": {}},
    )

    assert hub.main_open("1") == 1
    assert capsys.readouterr().err.strip() == wording.word_code("client_disabled")


@pytest.mark.parametrize(
    "call",
    [
        lambda: hub.main_list(),
        lambda: hub.main_join("neutrino://enroll/x"),
        lambda: hub.main_leave("home", is_forced=True),
        lambda: hub.main_open("home"),
        lambda: hub.main_show("home"),
        lambda: hub.main_set("home", paths=["lan=off"], auto_connect=None),
        lambda: hub.main_test("home"),
    ],
)
def test_no_running_client_is_client_not_running(running, capsys, call):
    running.is_running = False

    assert call() == 1
    assert capsys.readouterr().err.strip() == wording.word_code("client_not_running")


PATHS = [
    {
        "path": "lan",
        "address": "192.168.1.2:8443",
        "node": "",
        "link": "",
        "ip_version": 4,
        "is_enabled": True,
        "result": "won",
        "handshake_ms": 3,
    },
    {
        "path": "ssh_relay",
        "address": "relay.example:9443",
        "node": "",
        "link": "",
        "ip_version": 0,
        "is_enabled": True,
        "result": "closed",
        "handshake_ms": 80,
    },
]
TEST = {
    "traffic_mb": 10,
    "round_trip_timeout_ms": 3000,
    "started_at": 1000.0,
    "finished_at": 1065.0,
    "is_reach_only": False,
    "paths": [
        {
            "path": "lan",
            "result": "closed",
            "handshake_ms": 3,
            "rtt_p50_ms": 1.2,
            "rtt_p95_ms": 2,
            "rtt_p99_ms": None,
            "jitter_ms": 0.3,
            "timeout_pct": 1,
            "down_mbps": 812.4,
            "up_mbps": 640,
            "down_loss_pct": 0,
            "up_loss_pct": 0.1,
            "loaded_rtt_p95_ms": {"idle": 2, "download": 9, "upload": 8},
        },
        {"path": "ssh_relay", "result": "no_answer", "handshake_ms": None},
    ],
}


def detailed(running, **fields) -> dict:
    home = running.state["hubs"][0]
    home.update(
        {
            "paths": [dict(path) for path in PATHS],
            "connected_at": time.time() - 125,
            "last_connected_at": None,
            "session_up_bytes": 1_500_000,
            "session_down_bytes": 42,
            "last_round_at": None,
            "usage_today": {"features": {"apps": 3_000_000, "terminals": 900}},
            "overlay": {"is_auto_connect": False},
            "test": None,
            **fields,
        }
    )
    home["jobs"]["is_testing"] = False
    return home


def test_show_prints_the_session_its_usage_its_paths_and_the_last_test(running, capsys):
    detailed(running, test=TEST)

    assert hub.main_show("home") == 0

    out = capsys.readouterr().out
    lines = [line.split("  ") for line in out.splitlines()]
    cells = [[cell.strip() for cell in line if cell.strip()] for line in lines]
    assert ["Path", "LAN"] in cells
    assert ["Connected for", "2 min 5 s"] in cells
    assert ["Up this session", "1.5 MB"] in cells
    assert ["Down this session", "42 B"] in cells
    assert ["Apps", "3 MB"] in cells
    assert ["Terminals", "900 B"] in cells
    assert "192.168.1.2:8443" in out and "Handshake completed" in out
    assert "Last test" in out and "took 1 min 5 s" in out
    assert "> 3000 ms" in out and "812 Mbit/s" in out
    assert "No answer in 10 s" in out


@pytest.mark.parametrize(
    "path, english, chinese_word",
    [
        ("tailscale", "Tailscale", "Tailscale"),
        ("ddns", "DDNS", "DDNS"),
        ("frps", "Own frp server", "自己的 frp"),
    ],
)
def test_every_way_in_prints_the_windows_word_in_each_language(
    running, capsys, path, english, chinese_word
):
    home = detailed(running)
    home["reached_through"] = path
    home["paths"] = [dict(PATHS[0], path=path)]

    assert hub.main_list() == 0
    assert hub.main_show("home") == 0
    wording.fix_language("zh-CN")
    assert hub.main_list() == 0
    assert hub.main_show("home") == 0

    out = capsys.readouterr().out
    assert f"Connected · {english} · 3 ms" in out
    assert ["Path", english] in _cells(out)
    assert f"已连接 · {chinese_word} · 3 ms" in out
    assert ["通路", chinese_word] in _cells(out)


def _cells(out: str) -> list:
    lines = [line.split("  ") for line in out.splitlines()]
    return [[cell.strip() for cell in line if cell.strip()] for line in lines]


def test_show_of_a_hub_not_connected_says_when_it_last_was(running, capsys):
    running.state["hubs"][1].update(paths=[], last_connected_at=None)

    assert hub.main_show("office") == 0

    out = capsys.readouterr().out
    assert "Last connected  Never" in out


def test_set_posts_every_paths_switch_and_connect_at_start(running, capsys):
    detailed(running)

    assert hub.main_set("home", paths=["ssh_relay=off"], auto_connect=True) == 0

    assert running.posts("/api/hub/config") == [
        {
            "hub_id": "h1",
            "paths": {"lan": True, "ssh_relay": False},
            "is_auto_connect": True,
        }
    ]
    assert capsys.readouterr().out.strip() == "saved the switches of home"


def test_set_keeps_connect_at_start_when_not_named(running):
    detailed(running, overlay={"is_auto_connect": True})

    assert hub.main_set("home", paths=["lan=on"], auto_connect=None) == 0

    assert running.posts("/api/hub/config")[0]["is_auto_connect"] is True


@pytest.mark.parametrize(
    ("paths", "said"),
    [
        ([], "name --path <path>=on|off, --auto-connect on|off, or both"),
        (["lan=maybe"], "give --path as <path>=on|off, not lan=maybe"),
        (["netbird=off"], "no path named netbird; there are: lan, ssh_relay"),
    ],
)
def test_set_refuses_what_it_cannot_send(running, capsys, paths, said):
    detailed(running)

    assert hub.main_set("home", paths=paths, auto_connect=None) == 1

    assert capsys.readouterr().err.strip() == said
    assert running.posts("/api/hub/config") == []


def test_set_words_the_resident_s_refusal(running, capsys):
    detailed(running)
    running.answers["/api/hub/config"] = lambda body: (
        400,
        {"code": "overlay_auto_connect_other", "params": {"hub": "office"}},
    )

    assert hub.main_set("home", paths=[], auto_connect=True) == 1

    assert capsys.readouterr().err.strip() == wording.word_code(
        "overlay_auto_connect_other", {"hub": "office"}
    )


def test_test_waits_for_the_job_and_prints_the_summary(running, capsys, tmp_path):
    detailed(running)
    reads = []

    def testing(state):
        reads.append(1)
        home = state["hubs"][0]
        home["jobs"]["is_testing"] = len(reads) < 2
        home["test"] = None if len(reads) < 2 else TEST

    running.on_state = testing
    report = {"format": "neutrino-path-test/1", "paths": []}
    running.answers["/api/test/report"] = lambda body: (
        200,
        {"name": "neutrino-path-test-x.json", "report": report},
    )
    target = tmp_path / "report.json"

    assert hub.main_test("home", traffic_mb=100, export=str(target)) == 0

    assert running.posts("/api/test/start") == [{"hub_id": "h1", "traffic_mb": 100}]
    out = capsys.readouterr().out
    assert "p50" in out and "> 3000 ms" in out
    assert out.strip().endswith(f"wrote the report to {target}")
    assert json.loads(target.read_text()) == report


def test_a_test_with_no_traffic_named_moves_10_mb(running):
    detailed(running, test=TEST)

    assert hub.main_test("home") == 0

    assert running.posts("/api/test/start") == [{"hub_id": "h1", "traffic_mb": 10}]
    assert running.posts("/api/test/report") == []


def test_a_test_the_hub_was_busy_for_is_bench_busy(running, capsys):
    detailed(running, last_error={"code": "bench_busy", "params": {}})

    assert hub.main_test("home") == 1

    assert capsys.readouterr().err.strip() == wording.word_code("bench_busy")


def test_a_reach_only_test_prints_each_paths_result(running, capsys):
    reach = {
        "traffic_mb": 10,
        "round_trip_timeout_ms": 3000,
        "started_at": 1000.0,
        "finished_at": 1003.0,
        "is_reach_only": True,
        "paths": [{"path": "lan", "result": "closed", "handshake_ms": 3}],
    }
    detailed(running, test=reach)

    assert hub.main_test("home") == 0

    out = capsys.readouterr().out
    assert "Handshake completed" in out and "p50" not in out


def test_a_live_path_test_marks_what_it_did_not_measure_as_empty(running, capsys):
    live = {
        "traffic_mb": 10,
        "round_trip_timeout_ms": 3000,
        "started_at": 1000.0,
        "finished_at": 1004.0,
        "is_reach_only": False,
        "paths": [
            {
                "path": "lan",
                "result": "closed",
                "handshake_ms": 1,
                "rtt_p50_ms": 0.4,
                "rtt_p95_ms": 0.5,
                "rtt_p99_ms": 0.5,
                "jitter_ms": 0.1,
                "timeout_pct": 0,
                "loaded_rtt_p95_ms": {"idle": 0.5},
            }
        ],
    }
    detailed(running, test=live)

    assert hub.main_test("home") == 0

    out = capsys.readouterr().out
    assert "> 3000" not in out
    assert out.splitlines()[-1].split()[-6:] == ["-", "-", "-", "-", "-", "-"]
