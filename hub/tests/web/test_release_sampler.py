"""The daily read of the module version feeds.

What these pin: a panel's first start reads; a start inside a day of the last
good read reads nothing and waits out what is left of the day; a start a day
later reads; a start over an empty list or an unreadable time reads whatever
the time says; a read that failed leaves the wait at a whole day; a read
that leaves a module with a feed holding no list reads again in a minute,
the wait doubling at each such read up to an hour, until every such module
holds one; a new hub whose network comes up after the panel's start lists
the versions within minutes on a fake clock, with one warning per failed
read; the feeds are read with a 30 second wait for data; and each read that
did not fail runs the modules' automatic update.
"""

import json
from datetime import datetime, timedelta, timezone

import pytest

from neutrino_hub.exceptions import DownloadFailedError
from neutrino_hub.modules.devices import module_releases
from neutrino_hub.modules.devices.module_releases import (
    ModuleReleaseReader,
    ModuleReleaseStore,
)
from neutrino_hub.web.release_sampler import PanelReleaseSampler

DAY_S = 24 * 60 * 60
LISTED = {"app": {"linux": [{"version": "1.2.0", "artifacts": {}}]}}


class CountingReader:
    """Stands in for the feeds: each read lands in the store, or fails."""

    def __init__(self, store, *, error=None):
        self.store = store
        self.reads = 0
        self.error = error

    def read(self):
        self.reads += 1
        if self.error is not None:
            raise self.error
        self.store.replace(LISTED)
        return LISTED


class OneRound:
    """The sampler's stop event: a wait of 0 goes on, and any other ends the loop."""

    def __init__(self):
        self.waits: list = []

    def wait(self, timeout):
        self.waits.append(timeout)
        return timeout > 0

    def set(self):
        pass


def only_app() -> set:
    """The modules with a feed, in these tests: app alone."""
    return {"app"}


def app_and_other() -> set:
    """Two modules with a feed, of which the reads list app alone."""
    return {"app", "other"}


def panel_start(store, reader, *, feed_modules=only_app, stop=None) -> list:
    """One panel's start up to its first long wait, in this thread.

    Returns:
        The waits the loop asked for.
    """
    sampler = PanelReleaseSampler(
        store=store, fetcher=object(), feed_modules=feed_modules
    )
    sampler._reader = reader
    sampler._is_stopped = stop if stop is not None else OneRound()
    sampler._loop()
    return sampler._is_stopped.waits


class WaitsUpTo:
    """The sampler's stop event, ending the loop at a given count of waits."""

    def __init__(self, count: int):
        self.count = count
        self.waits: list = []

    def wait(self, timeout):
        self.waits.append(timeout)
        return len(self.waits) >= self.count

    def set(self):
        pass


class FillingReader:
    """The feeds on a new hub: the first read lists app and misses other,
    the second lists both."""

    def __init__(self, store):
        self.store = store
        self.reads = 0

    def read(self):
        self.reads += 1
        listed = dict(LISTED)
        if self.reads > 1:
            listed["other"] = LISTED["app"]
        self.store.replace(listed)
        return listed


def hours_ago(hours: float) -> str:
    moment = datetime.now(timezone.utc) - timedelta(hours=hours)
    return moment.isoformat(timespec="seconds")


@pytest.fixture
def store(tmp_path):
    return ModuleReleaseStore(path=tmp_path / "module_releases.json")


def test_two_restarts_inside_a_day_read_the_feeds_once(store):
    reader = CountingReader(store)

    panel_start(store, reader)
    panel_start(store, reader)
    panel_start(store, reader)

    assert reader.reads == 1
    assert store.listed_by_key("app", "linux") == LISTED["app"]["linux"]


def test_a_start_inside_a_day_waits_out_what_is_left_of_it(store):
    store.replace(LISTED, read_at=hours_ago(6))
    reader = CountingReader(store)

    waits = panel_start(store, reader)

    assert reader.reads == 0
    assert len(waits) == 1
    assert 18 * 3600 - 60 < waits[0] <= 18 * 3600


def test_a_start_over_a_day_after_the_last_good_read_reads(store):
    store.replace(LISTED, read_at=hours_ago(25))
    reader = CountingReader(store)

    waits = panel_start(store, reader)

    assert reader.reads == 1
    assert waits == [0.0, DAY_S]


@pytest.mark.parametrize("modules", [{}, {"app": {"linux": []}}])
def test_a_start_over_an_empty_list_reads_whatever_its_time_says(store, modules):
    store.replace(modules, read_at=hours_ago(1))
    reader = CountingReader(store)

    panel_start(store, reader)

    assert reader.reads == 1


@pytest.mark.parametrize("read_at", ["yesterday", "2026-10-30T01:02:03"])
def test_a_start_over_a_time_that_does_not_read_reads(store, read_at):
    store.replace(LISTED, read_at=read_at)
    reader = CountingReader(store)

    panel_start(store, reader)

    assert reader.reads == 1


def test_a_time_in_the_future_waits_one_day_at_most(store):
    moment = datetime.now(timezone.utc) + timedelta(days=30)
    store.replace(LISTED, read_at=moment.isoformat(timespec="seconds"))

    assert store.seconds_until_due(DAY_S) == DAY_S


def test_a_read_that_fails_leaves_the_list_and_waits_the_whole_interval(store):
    store.replace(LISTED, read_at=hours_ago(25))
    reader = CountingReader(store, error=OSError("no network"))

    waits = panel_start(store, reader)

    assert waits == [0.0, DAY_S]
    assert store.listed_by_key("app", "linux") == LISTED["app"]["linux"]


MINUTE_S = 60
HOUR_S = 60 * 60


def test_a_read_that_leaves_a_module_without_a_list_reads_again_in_a_minute(store):
    reader = FillingReader(store)

    waits = panel_start(store, reader, feed_modules=app_and_other, stop=WaitsUpTo(3))

    assert waits == [0.0, MINUTE_S, DAY_S]
    assert reader.reads == 2


def test_the_wait_doubles_at_each_read_that_leaves_a_list_missing_up_to_an_hour(
    store,
):
    reader = CountingReader(store)

    waits = panel_start(store, reader, feed_modules=app_and_other, stop=WaitsUpTo(10))

    assert waits == [0.0, 60, 120, 240, 480, 960, 1920, HOUR_S, HOUR_S, HOUR_S]
    assert reader.reads == 9


class GapReader:
    """The feeds listing app and other, then app alone, then both again."""

    def __init__(self, store):
        self.store = store
        self.reads = 0

    def read(self):
        self.reads += 1
        listed = dict(LISTED)
        if self.reads in (1, 2, 4):
            listed["other"] = LISTED["app"]
        else:
            listed["other"] = {"linux": []}
        self.store.replace(listed)
        return listed


def test_a_list_missing_again_after_a_full_read_waits_a_minute_again(store):
    reader = GapReader(store)

    waits = panel_start(store, reader, feed_modules=app_and_other, stop=WaitsUpTo(5))

    assert waits == [0.0, DAY_S, DAY_S, MINUTE_S, DAY_S]


@pytest.mark.parametrize(
    ("read_s_ago", "least_wait", "most_wait", "reads"),
    [(2 * HOUR_S, 0.0, 0.0, 1), (30, 25.0, 30.0, 0)],
)
def test_a_start_over_a_module_without_a_list_waits_a_minute_from_the_last_read(
    store, read_s_ago, least_wait, most_wait, reads
):
    store.replace(LISTED, read_at=hours_ago(read_s_ago / HOUR_S))
    reader = CountingReader(store)

    waits = panel_start(store, reader, feed_modules=app_and_other)

    assert least_wait <= waits[0] <= most_wait
    assert reader.reads == reads


GITHUB_DIGEST = "sha256:" + "c" * 64


def network_manifest() -> dict:
    """A module whose one entry reads one GitHub feed."""
    feed = {
        "kind": "github",
        "sources": ["https://api.github.com"],
        "repository": "acme/app",
        "tag": "v{version}",
    }
    artifact = {
        "name": "app",
        "kind": "binary",
        "file": "app-{version}",
        "digest": "sha256:" + "a" * 64,
        "sources": ["https://app.example/{file}"],
    }
    entry = {
        "runner": "app",
        "install": {
            "method": "hub",
            "params": {"version": "1.2.0", "releases": [feed], "artifacts": [artifact]},
        },
    }
    return {"name": "app", "platforms": {"linux": entry}}


class Clock:
    """A fake clock the sampler's waits move forward; it ends the loop at a
    time."""

    def __init__(self, end_s: float):
        self.now_s = 0.0
        self.end_s = end_s
        self.waits: list = []

    def wait(self, timeout):
        self.waits.append(timeout)
        self.now_s += timeout
        return self.now_s >= self.end_s

    def set(self):
        pass


class BootNetwork:
    """GitHub as a machine reaches it whose lease comes at ``up_s``: every
    read before then is unreachable."""

    def __init__(self, clock: Clock, up_s: float):
        self.clock = clock
        self.up_s = up_s
        self.reads_at: list = []

    def fetch_document(self, *, file, sources, parse, headers=None, limit=0):
        self.reads_at.append(self.clock.now_s)
        if self.clock.now_s < self.up_s:
            failure = {
                "source": sources[0],
                "reason": "unreachable",
                "detail": "Temporary failure in name resolution",
            }
            raise DownloadFailedError(file, [failure])
        release = {
            "tag_name": "v1.3.0",
            "assets": [{"name": "app-1.3.0", "digest": GITHUB_DIGEST}],
        }
        return parse(json.dumps([release]).encode()), sources[0]


def test_a_new_hub_whose_network_comes_up_late_lists_the_versions_in_minutes(
    store, monkeypatch, caplog
):
    """module_install.md: a read before the network is up fails every feed,
    and the list fills at the read after the network comes up, one warning
    for each failed read."""
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"app": network_manifest()}
    )
    clock = Clock(end_s=DAY_S)
    network = BootNetwork(clock, up_s=90)
    sampler = PanelReleaseSampler(store=store, fetcher=object(), feed_modules=only_app)
    sampler._reader = ModuleReleaseReader(fetcher=network, store=store)
    sampler._is_stopped = clock

    sampler._loop()

    assert network.reads_at == [0.0, 60.0, 180.0]
    assert clock.waits == [0.0, 60, 120, DAY_S]
    assert [item["version"] for item in store.listed_by_key("app", "linux")] == [
        "1.3.0"
    ]
    warnings = [
        record.getMessage()
        for record in caplog.records
        if record.name == module_releases.LOGGER.name
    ]
    assert (
        warnings
        == [
            "module versions of app not read: no source served acme/app releases: "
            "unreachable Temporary failure in name resolution"
        ]
        * 2
    )


def test_the_feeds_are_read_with_a_thirty_second_wait_for_data(store):
    sampler = PanelReleaseSampler(store=store)

    assert sampler._reader._fetcher._document_wait_s == 30.0
    assert sampler._reader._fetcher._probe_timeout_s == 5.0


@pytest.mark.parametrize("error, calls", [(None, 1), (OSError("no network"), 0)])
def test_each_read_that_did_not_fail_runs_the_automatic_update(store, error, calls):
    ran: list = []
    sampler = PanelReleaseSampler(
        store=store, fetcher=object(), on_read=lambda: ran.append(True)
    )
    sampler._reader = CountingReader(store, error=error)

    sampler.read_once()

    assert len(ran) == calls
