"""One hub's Details facts: rounds, heartbeats, the session, usage, switches.

A round keeps one result per path, the best of its candidates' and the
fastest handshake of that result; the heartbeats of the last ten minutes
make the round trip line, a ping with no pong a gap; the session's figures
start at a welcome and its end keeps when it ended; each stream counts
toward its feature by the entry it opened, toward its app by the entry's
app and toward its path, and the counts start again at local midnight; the
switches, today's counts and the last test start from the binding.
"""

import time

from neutrino_client.core.hub_details import (
    HubDetails,
    best_result,
    empty_usage,
    local_day,
)

NOON = time.mktime((2026, 12, 9, 12, 0, 0, 0, 0, -1))
ENTRIES = [
    {"id": "gitea_web", "type": "web", "app_id": "gitea_d1"},
    {"id": "desk", "type": "rdp", "app_id": ""},
    {"id": "share", "type": "file", "app_id": ""},
    {"id": "gateway", "type": "ai", "app_id": ""},
]
APPS = [{"id": "gitea_d1", "title": "Gitea", "device_name": "nas"}]


class Clock:
    def __init__(self, now: float = NOON):
        self.now = now

    def __call__(self) -> float:
        return self.now


def details(binding=None, clock=None) -> HubDetails:
    return HubDetails(binding=binding or {}, wall_clock=clock or Clock())


def stream(kind="connect", entry_id="", path="lan", up=0, down=0, is_panel=False):
    return {
        "kind": kind,
        "id": entry_id,
        "path": path,
        "is_panel": is_panel,
        "up": up,
        "down": down,
    }


# --- rounds ---


def test_the_best_result_is_taken_in_the_rounds_order():
    assert best_result(["no_answer", "closed", "refused"]) == "closed"
    assert best_result(["refused", "won"]) == "won"
    assert best_result([]) == ""


def test_a_round_keeps_one_result_per_path_with_its_fastest_handshake():
    subject = details()
    subject.take_round(
        [
            {"address": "a", "path": "lan", "result": "no_answer"},
            {"address": "b", "path": "lan", "result": "won", "handshake_ms": 9},
            {"address": "c", "path": "direct", "result": "closed", "handshake_ms": 40},
            {"address": "d", "path": "direct", "result": "closed", "handshake_ms": 30},
            {"address": "e", "path": "", "result": "won"},
        ]
    )

    assert subject.result_of("lan") == {"result": "won", "handshake_ms": 9}
    assert subject.result_of("direct") == {"result": "closed", "handshake_ms": 30}
    assert subject.result_of("easytier") == {"result": "", "handshake_ms": None}
    assert subject.last_round_at() == NOON


def test_a_new_round_replaces_the_last():
    subject = details()
    subject.take_round([{"path": "lan", "result": "won", "handshake_ms": 3}])
    subject.take_round([{"path": "direct", "result": "won", "handshake_ms": 5}])

    assert subject.result_of("lan")["result"] == ""


# --- the heartbeat ---


def test_the_history_holds_ten_minutes_with_a_lost_ping_as_a_gap():
    clock = Clock()
    subject = details(clock=clock)
    subject.note_ping(NOON - 700)
    subject.note_ping(NOON - 20)
    subject.note_pong(NOON - 20, 12)
    subject.note_ping(NOON - 10)

    assert subject.rtt_history() == [
        {"at": NOON - 20, "rtt_ms": 12},
        {"at": NOON - 10, "rtt_ms": None},
    ]


# --- the session ---


def test_a_session_starts_its_figures_and_its_end_keeps_when():
    clock = Clock()
    subject = details(clock=clock)
    subject.note_connected()
    subject.take_usage({"session_up_bytes": 70, "session_down_bytes": 900}, [], [])

    assert subject.session_figures() == {
        "connected_at": NOON,
        "last_connected_at": None,
        "session_up_bytes": 70,
        "session_down_bytes": 900,
    }
    clock.now = NOON + 60
    subject.note_ended()
    assert subject.session_figures() == {
        "connected_at": None,
        "last_connected_at": NOON + 60,
        "session_up_bytes": 0,
        "session_down_bytes": 0,
    }


def test_an_end_with_no_session_keeps_no_time():
    subject = details()
    subject.note_ended()

    assert subject.session_figures()["last_connected_at"] is None


# --- usage ---


def test_each_stream_counts_toward_its_feature_its_app_and_its_path():
    subject = details()
    grew = subject.take_usage(
        {
            "streams": [
                stream(entry_id="gitea_web", up=100, down=900),
                stream(entry_id="desk", path="direct", down=500),
                stream(entry_id="share", down=50),
                stream(entry_id="gateway", up=5, down=5),
                stream(kind="shell", up=1, down=2),
                stream(entry_id="gitea_web", is_panel=True, down=30),
                stream(entry_id="nobody", down=4),
                stream(entry_id="desk", up=0, down=0),
            ]
        },
        ENTRIES,
        APPS,
    )

    assert grew is True
    assert subject.usage_today() == {
        "features": {
            "apps": 1004,
            "desktops": 500,
            "files": 50,
            "ai": 10,
            "terminals": 3,
            "panel": 30,
        },
        "apps": [{"name": "Gitea", "machine": "nas", "bytes": 1000}],
        "paths": {"lan": 1097, "direct": 500},
    }


def test_the_largest_app_comes_first():
    entries = ENTRIES + [{"id": "wiki_web", "type": "web", "app_id": "wiki_d2"}]
    apps = APPS + [{"id": "wiki_d2", "title": "Wiki", "device_name": "pc"}]
    subject = details()
    subject.take_usage(
        {
            "streams": [
                stream(entry_id="gitea_web", down=10),
                stream(entry_id="wiki_web", down=99),
                stream(entry_id="gitea_web", down=10),
            ]
        },
        entries,
        apps,
    )

    assert subject.usage_today()["apps"] == [
        {"name": "Wiki", "machine": "pc", "bytes": 99},
        {"name": "Gitea", "machine": "nas", "bytes": 20},
    ]


def test_the_counts_start_again_at_local_midnight():
    clock = Clock()
    subject = details(clock=clock)
    subject.take_usage({"streams": [stream(kind="shell", down=8)]}, [], [])

    clock.now = NOON + 86400

    assert subject.usage_today() == {"features": {}, "apps": [], "paths": {}}


def test_counts_are_saved_once_per_growth():
    subject = details()
    assert subject.usage_to_save() is None

    subject.take_usage({"streams": [stream(kind="exec", up=3)]}, [], [])

    assert subject.usage_to_save() == {
        "day": local_day(NOON),
        "features": {"terminals": 3},
        "paths": {"lan": 3},
        "apps": [],
    }
    assert subject.usage_to_save() is None


def test_todays_kept_counts_start_the_day_and_yesterdays_do_not():
    kept = {
        "day": local_day(NOON),
        "features": {"files": 7},
        "paths": {"lan": 7},
        "apps": [],
    }

    assert details({"usage": kept}).usage_today()["features"] == {"files": 7}
    stale = dict(kept, day=local_day(NOON - 86400))
    assert details({"usage": stale}).usage_today() == {
        "features": {},
        "apps": [],
        "paths": {},
    }


def test_empty_usage_names_its_day():
    assert empty_usage("2026-12-09") == {
        "day": "2026-12-09",
        "features": {},
        "apps": [],
        "paths": {},
    }


# --- the switches and the test ---


def test_the_switches_start_from_the_binding_and_a_save_says_what_changed():
    subject = details({"paths_off": ["direct"], "is_auto_connect": True})

    assert subject.paths_off() == {"direct"}
    assert subject.is_auto_connect() is True
    assert subject.set_config({"direct"}, False) is False
    assert subject.is_auto_connect() is False
    assert subject.set_config(set(), False) is True
    assert subject.paths_off() == set()


def test_the_last_test_starts_from_the_binding_and_a_new_one_replaces_it():
    subject = details({"test": {"traffic_mb": 10, "paths": []}})

    assert subject.test() == {"traffic_mb": 10, "paths": []}
    subject.set_test({"traffic_mb": 1, "paths": []})
    assert subject.test()["traffic_mb"] == 1
    assert details().test() is None
