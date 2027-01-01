"""The Update card's row: a check that names the newer client,
the job a press writes before it returns, an update that downloads this
machine's package, checks it and hands it to the platform's installer, a
failure's code on the row, a press while a job runs dropped, and what an
earlier update left removed at start."""

import collections
import hashlib
import io
import json
import threading
import time

import pytest

from neutrino_client.core import client_update
from neutrino_client.core.client_update import ClientUpdater
from neutrino_client.exceptions import ClientUpdateError, PlatformUnsupportedError

SITE = {
    "files": "https://example.test/download/{tag}/",
    "latest": "https://example.test/latest.json",
}
PACKAGE = b"the new client" * 100
PACKAGE_NAME = "neutrino-client_0.7.0_amd64.deb"
LINUX = {"os": "linux", "family": "debian", "arch": "amd64"}


class Response(io.BytesIO):
    status = 200


class Sites:
    """The release site, by address; a missing address is a 404."""

    def __init__(self, files: dict):
        self.files = files
        self.asked = []

    def __call__(self, url, *, offset, timeout_s):
        self.asked.append(url)
        if url not in self.files:
            raise OSError(f"no {url}")
        return Response(self.files[url][offset:])


def release(version="0.7.0", package=PACKAGE, name=PACKAGE_NAME):
    base = f"https://example.test/download/v{version}"
    digest = hashlib.sha256(package).hexdigest()
    return {
        SITE["latest"]: json.dumps({"tag": f"v{version}", "version": version}).encode(),
        f"{base}/SHA256SUMS": f"{digest}  {name}\n".encode(),
        f"{base}/{name}": package,
    }


class Platform:
    """The installer seam, recording what it was handed."""

    def __init__(self, failure=None):
        self.failure = failure
        self.handed = []

    def install_update(self, path, *, kind):
        with open(path, "rb") as stream:
            self.handed.append((path, kind, stream.read()))
        if self.failure is not None:
            raise self.failure


def updater(
    tmp_path, *, files=None, version="0.6.4", sites=(SITE,), platform=None, **kwargs
):
    changes = []
    made = ClientUpdater(
        version=version,
        sites=sites,
        machine=kwargs.pop("machine", LINUX),
        platform=platform or Platform(),
        log=lambda line: None,
        on_change=lambda: changes.append(made.row()),
        start_thread=kwargs.pop("start_thread", lambda target: target()),
        clock=lambda: 1000.0,
        opener=Sites(release() if files is None else files),
        temp_dir=str(tmp_path),
        **kwargs,
    )
    return made, changes


def test_the_row_before_any_check_names_nothing(tmp_path):
    made, _ = updater(tmp_path)

    assert made.row() == {
        "version": "",
        "job": "",
        "checked_at": None,
        "download": None,
        "last_error": None,
    }


def test_a_check_names_a_newer_release_and_pushes_its_job_first(tmp_path):
    made, changes = updater(tmp_path)

    made.check()

    assert changes[0]["job"] == "checking"
    assert made.row() == {
        "version": "0.7.0",
        "job": "",
        "checked_at": 1000.0,
        "download": None,
        "last_error": None,
    }


def test_a_check_on_the_newest_names_no_version(tmp_path):
    made, _ = updater(tmp_path, version="0.7.0")

    made.check()

    assert made.row()["version"] == ""
    assert made.row()["checked_at"] == 1000.0


def test_a_checkout_checks_nothing_and_says_so(tmp_path):
    made, _ = updater(tmp_path, sites=())

    made.check()

    assert made.row()["last_error"] == {"code": "update_not_packaged", "params": {}}


def test_no_site_answering_is_download_failed(tmp_path):
    made, _ = updater(tmp_path, files={})

    made.check()

    assert made.row()["last_error"] == {
        "code": "download_failed",
        "params": {"file": "latest.json"},
    }
    assert made.row()["job"] == ""


def test_an_update_with_no_room_for_its_directory_fails_and_ends(tmp_path):
    made, _ = updater(tmp_path)
    made.check()
    made._temp_dir = str(tmp_path / "missing")

    made.update()

    assert made.row()["job"] == ""
    assert made.row()["last_error"] == {
        "code": "download_failed",
        "params": {"file": PACKAGE_NAME},
    }


def test_a_press_while_a_job_runs_is_dropped(tmp_path):
    started = []
    made, changes = updater(tmp_path, start_thread=started.append)

    made.check()
    made.check()
    made.update()

    assert len(started) == 1
    assert [row["job"] for row in changes] == ["checking"]


def test_an_update_with_no_newer_client_known_is_dropped(tmp_path):
    platform = Platform()
    made, changes = updater(tmp_path, platform=platform)

    made.update()

    assert changes == [] and platform.handed == []


def test_an_update_hands_the_checked_package_to_the_installer(tmp_path):
    platform = Platform()
    made, changes = updater(tmp_path, platform=platform)
    made.check()

    made.update()

    ((path, kind, body),) = platform.handed
    assert kind == "deb" and body == PACKAGE
    assert path.endswith(PACKAGE_NAME)
    assert path.startswith(str(tmp_path / "neutrino_client_update_"))
    assert "updating" in [row["job"] for row in changes]
    assert made.row()["job"] == "" and made.row()["last_error"] is None


class StalledResponse(Response):
    """A package whose bytes stop after the first read until released."""

    headers = {"Content-Length": str(len(PACKAGE))}

    def __init__(self, body, released):
        super().__init__(body)
        self.released = released

    def read(self, size=-1):
        if self.tell():
            self.released.wait(5)
        return super().read(10)


@pytest.fixture
def stalled(tmp_path, monkeypatch):
    """An update whose package stalls, started, with its changes and its end."""
    monkeypatch.setattr(client_update, "CLIENT_UPDATE_TELL_S", 0.02)
    released = threading.Event()
    platform = Platform()
    made, changes = updater(tmp_path, platform=platform)
    made.check()
    site = made._opener

    def opener(url, *, offset, timeout_s):
        if url.endswith(PACKAGE_NAME):
            return StalledResponse(PACKAGE[offset:], released)
        return site(url, offset=offset, timeout_s=timeout_s)

    made._opener = opener
    job = threading.Thread(target=made.update)
    job.start()
    waited = time.monotonic() + 5
    while not (made.row()["download"] or {}).get("received_bytes"):
        assert time.monotonic() < waited
        time.sleep(0.01)
    yield made, changes, job, released, platform
    released.set()
    job.join(5)


def test_a_running_download_s_numbers_are_on_the_row_until_the_install(stalled):
    made, changes, job, released, platform = stalled

    row = made.row()
    released.set()
    job.join(5)

    assert row["job"] == "updating"
    assert row["download"]["site"] == "example.test"
    assert row["download"]["received_bytes"] == 10
    assert row["download"]["total_bytes"] == len(PACKAGE)
    assert changes[-2]["job"] == "updating" and changes[-2]["download"] is None
    assert len(platform.handed) == 1


def test_a_cancel_ends_the_update_at_once_and_leaves_nothing(stalled, tmp_path):
    made, _, job, released, platform = stalled

    made.cancel_update()
    job.join(1)

    assert not job.is_alive()
    row = made.row()
    assert (row["version"], row["job"]) == ("0.7.0", "")
    assert row["download"] is None and row["last_error"] is None
    released.set()
    waited = time.monotonic() + 5
    while list(tmp_path.glob("neutrino_client_update_*")):
        assert time.monotonic() < waited
        time.sleep(0.01)
    assert platform.handed == []


def test_a_cancel_once_the_installer_has_the_package_is_dropped(tmp_path):
    platform = Platform()
    made, _ = updater(tmp_path, platform=platform)
    made.check()
    platform.install_update = lambda path, *, kind: made.cancel_update()

    made.update()

    assert made.row()["last_error"] is None and made.row()["job"] == ""


def test_the_speed_is_over_the_last_seconds_and_reads_zero_once_nothing_comes(
    monkeypatch,
):
    now = [100.0]
    monkeypatch.setattr(client_update.time, "monotonic", lambda: now[0])
    samples = collections.deque()
    speeds = []
    for received in (0, 1000, 2000, 2000, 2000, 2000, 2000, 2000):
        speeds.append(client_update._speed(samples, received))
        now[0] += 1

    assert speeds[:3] == [0, 1000, 1000]
    assert speeds[-1] == 0


def test_a_release_with_no_package_for_this_machine_says_which(tmp_path):
    made, _ = updater(
        tmp_path, machine={"os": "linux", "family": "arch", "arch": "arm64"}
    )
    made.check()

    made.update()

    assert made.row()["last_error"] == {
        "code": "update_no_package",
        "params": {"os": "linux", "arch": "arm64"},
    }


def test_a_package_that_does_not_match_its_digest_is_never_handed_over(tmp_path):
    files = release()
    files[f"https://example.test/download/v0.7.0/{PACKAGE_NAME}"] = b"tampered"
    platform = Platform()
    made, _ = updater(tmp_path, files=files, platform=platform)
    made.check()

    made.update()

    assert platform.handed == []
    assert made.row()["last_error"] == {
        "code": "download_failed",
        "params": {"file": PACKAGE_NAME},
    }


@pytest.mark.parametrize(
    ("failure", "code"),
    [
        (ClientUpdateError("update_declined"), "update_declined"),
        (
            ClientUpdateError("update_install_failed", {"exit_code": 100}),
            "update_install_failed",
        ),
        (PlatformUnsupportedError("no installer"), "unsupported_platform"),
    ],
)
def test_the_installer_s_refusal_is_the_row_s_error(tmp_path, failure, code):
    made, _ = updater(tmp_path, platform=Platform(failure))
    made.check()

    made.update()

    assert made.row()["last_error"]["code"] == code
    assert made.row()["job"] == ""
    assert made.row()["version"] == "0.7.0"


def test_a_new_press_clears_the_last_error(tmp_path):
    made, changes = updater(tmp_path, files={})
    made.check()

    made.check()

    assert changes[-2] == {**changes[-2], "job": "checking", "last_error": None}


class Waits:
    """Both events of the checks' loop, the stop and the wake of a wait to
    try again: each wait recorded, the turn after it changed by ``on_wait``,
    a press's wake kept until cleared, and the loop ended after ``limit``."""

    def __init__(self, limit, on_wait=None):
        self.limit = limit
        self.on_wait = on_wait
        self.waited = []
        self.is_woken = False

    def is_set(self):
        return len(self.waited) >= self.limit

    def set(self):
        self.is_woken = True

    def clear(self):
        self.is_woken = False

    def wait(self, timeout):
        self.waited.append(timeout)
        if self.on_wait is not None:
            self.on_wait(len(self.waited))
        return self.is_woken or self.is_set()


def looping(made, waits):
    made._stop = waits
    made._wake = waits
    made._check_forever()


def test_a_failed_check_at_start_is_tried_again_and_reads_checking_meanwhile(
    tmp_path,
):
    made, _ = updater(tmp_path, files={})
    rows = []

    def release_after_two_waits(count):
        rows.append(made.row())
        if count == 2:
            made._opener.files.update(release())

    looping(made, Waits(3, release_after_two_waits))

    assert made._stop.waited == [10, 20, 86400]
    assert [(row["job"], row["last_error"]) for row in rows[:2]] == [
        ("checking", None),
        ("checking", None),
    ]
    assert made.row()["version"] == "0.7.0"
    assert made.row()["last_error"] is None


def test_a_check_that_keeps_failing_shows_its_error_after_the_last_try(tmp_path):
    made, _ = updater(tmp_path, files={})
    rows = []
    looping(made, Waits(6, lambda count: rows.append(made.row())))

    assert made._stop.waited == [10, 20, 40, 80, 160, 86400]
    assert len(made._opener.asked) == 6
    assert all(row["last_error"] is None for row in rows[:5])
    assert made.row()["job"] == ""
    assert made.row()["last_error"]["code"] == "download_failed"


def test_a_press_during_a_wait_reads_at_once_and_ends_the_check(tmp_path):
    made, _ = updater(tmp_path, files={})

    def press_in_the_first_wait(count):
        if count == 1:
            made.check()

    looping(made, Waits(2, press_in_the_first_wait))

    assert made._stop.waited == [10, 86400]
    assert len(made._opener.asked) == 2
    assert made.row()["last_error"]["code"] == "download_failed"


def test_the_start_removes_what_an_earlier_update_left(tmp_path):
    left = tmp_path / "neutrino_client_update_x1"
    left.mkdir()
    (left / PACKAGE_NAME).write_bytes(PACKAGE)
    kept = tmp_path / "someone_else"
    kept.mkdir()
    made, _ = updater(tmp_path, sites=())

    made.start()
    made.stop()

    assert not left.exists() and kept.exists()
