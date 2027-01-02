"""The exchange rate: what a list must hold, the hosts in turn, and the copy that stays."""

import json
from datetime import datetime, timezone

import pytest

from neutrino_hub.modules.ai import exchange_rate
from neutrino_hub.modules.ai.constants import AI_RATE_URLS
from neutrino_hub.modules.ai.exchange_rate import (
    checked_rate,
    read_exchange_rate,
    refresh_exchange_rate,
)
from neutrino_hub.modules.ai.model_prices import PRICES_FAILED, PRICES_WRITTEN

NOW = datetime(2026, 12, 31, 8, 0, tzinfo=timezone.utc)
STORED = {"fetched_at": "2026-12-31T08:00:00Z", "cny_per_usd": 6.67}


def body_of(cny=6.67, day="2026-12-31") -> bytes:
    return json.dumps({"date": day, "usd": {"cny": cny, "eur": 0.9}}).encode()


@pytest.fixture
def state(tmp_path, monkeypatch):
    monkeypatch.setattr("neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path)
    return tmp_path


def test_a_list_gives_how_many_cny_one_usd_is():
    assert checked_rate(body_of()) == (6.67, "")


@pytest.mark.parametrize(
    "body, reason",
    [
        (b"<html></html>", "not JSON"),
        (b"[]", "no list of USD"),
        (b'{"date": "2026-12-31", "cny": {}}', "no list of USD"),
        (b'{"usd": {"cny": 6.67}}', "no date"),
        (body_of(day="today"), "no date"),
        (body_of(cny=None), "no CNY from 2 to 20"),
        (body_of(cny="6.67"), "no CNY from 2 to 20"),
        (body_of(cny=True), "no CNY from 2 to 20"),
        (body_of(cny=float("nan")), "no CNY from 2 to 20"),
        (body_of(cny=0.15), "no CNY from 2 to 20"),
        (body_of(cny=667), "no CNY from 2 to 20"),
    ],
)
def test_a_list_with_no_date_no_number_or_a_rate_out_of_range_is_refused(body, reason):
    assert checked_rate(body) == (None, reason)


def test_a_list_above_the_limit_is_refused(monkeypatch):
    monkeypatch.setattr(exchange_rate, "AI_RATE_LIMIT_BYTES", 10)

    assert checked_rate(body_of()) == (None, "larger than 10 bytes")


def test_the_hosts_are_asked_in_turn_until_one_passes(state):
    asked = []

    def download(url):
        asked.append(url)
        if url == AI_RATE_URLS[0]:
            raise OSError("no route to host")
        return body_of(cny=0) if url == AI_RATE_URLS[1] else body_of()

    assert refresh_exchange_rate(download=download, now=NOW) == PRICES_WRITTEN
    assert asked == list(AI_RATE_URLS)
    assert read_exchange_rate() == STORED
    stored = state / "cliproxyapi/exchange_rate.json"
    assert stored.stat().st_mode & 0o777 == 0o600


def test_a_read_that_fails_at_every_host_keeps_the_last_rate(state):
    refresh_exchange_rate(download=lambda url: body_of(), now=NOW)

    assert refresh_exchange_rate(download=lambda url: b"{}") == PRICES_FAILED
    assert read_exchange_rate() == STORED


@pytest.mark.parametrize(
    "text", ["", "[]", '{"cny_per_usd": "6"}', '{"cny_per_usd": 0}']
)
def test_a_stored_file_that_is_no_rate_reads_as_none(state, text):
    assert read_exchange_rate() is None
    path = state / "cliproxyapi/exchange_rate.json"
    path.parent.mkdir()
    path.write_text(text)

    assert read_exchange_rate() is None
