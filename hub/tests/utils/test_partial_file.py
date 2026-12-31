"""The partial of a download: its ranges, its record, and what deletes it."""

import json
import os
import time

import pytest

from neutrino_hub.utils.partial_file import PartialFile, drop_partials, partial_bytes

NAME = "a" * 64
OTHER = "b" * 64


def opened(directory, name=NAME, file="hub_1.0_amd64.deb") -> PartialFile:
    return PartialFile(directory=directory, file=file, name=name)


def left(directory, name=NAME, file="hub_1.0_amd64.deb", size=100) -> None:
    """Leave a partial of an earlier start."""
    partial = opened(directory, name, file)
    partial.set_size(size)
    partial.write(0, b"x" * 10)
    partial.close(is_kept=True)


def names(directory) -> list:
    return sorted(item.name for item in directory.iterdir())


def test_ranges_join_and_the_gaps_are_what_is_left(tmp_path):
    partial = opened(tmp_path)
    partial.set_size(100)

    partial.write(40, b"b" * 20)
    partial.write(0, b"a" * 10)
    partial.write(10, b"a" * 10)

    assert partial.held == 40 and partial.offset == 20
    assert partial.gaps() == [(20, 40), (60, 100)]
    partial.write(20, b"c" * 20)
    partial.write(50, b"d" * 50)
    assert partial.is_complete and partial.gaps() == []


def test_a_later_start_reads_the_ranges_back(tmp_path):
    partial = opened(tmp_path)
    partial.set_size(100)
    partial.write(0, b"a" * 10)
    partial.write(50, b"b" * 10)
    partial.close(is_kept=True)

    again = opened(tmp_path)

    assert again.is_resumed and again.size == 100
    assert again.gaps() == [(10, 50), (60, 100)]
    assert next(again.read_chunks(10)) == b"a" * 10


@pytest.mark.parametrize(
    "record",
    [
        b"",
        b"[]",
        b'{"size": 100}',
        b'{"size": "100", "ranges": [[0, 10]]}',
        b'{"size": 100, "ranges": [[0, 11]]}',
        b'{"size": 100, "ranges": [[5, 2]]}',
        b'{"size": 100, "ranges": [[0, 5], [5, 8]]}',
        b'{"size": 100, "ranges": [[-1, 5]]}',
        b'{"size": 4, "ranges": [[0, 5]]}',
        b'{"size": 100, "ranges": [[0, true]]}',
        b"\xff\xfe",
    ],
)
def test_a_record_that_does_not_fit_the_file_starts_it_over(tmp_path, record):
    left(tmp_path)
    (tmp_path / f".partial_{NAME}.json").write_bytes(record)

    partial = opened(tmp_path)

    assert not partial.is_resumed and partial.held == 0
    assert partial.path.stat().st_size == 0


def test_another_size_empties_the_partial(tmp_path):
    left(tmp_path)
    partial = opened(tmp_path)

    partial.set_size(200)

    assert partial.gaps() == [(0, 200)] and not partial.is_resumed


def test_a_partial_in_use_is_left_alone(tmp_path):
    writing = opened(tmp_path)
    writing.set_size(100)
    writing.write(0, b"x" * 10)

    second = opened(tmp_path)
    drop_partials(tmp_path, is_dropped=lambda name, file: True, keep_s=-1)

    assert second.path != writing.path
    second.close(is_kept=True)
    assert names(tmp_path) == [f".partial_{NAME}", f".partial_{NAME}.json"]
    assert writing.held == 10


def test_a_record_deleted_between_its_open_and_its_lock_is_made_again(
    tmp_path, monkeypatch
):
    import neutrino_hub.utils.partial_file as module

    open_own = module._open_own
    deleted = []

    def raced(path):
        descriptor = open_own(path)
        if path.name.endswith(".json") and not deleted:
            deleted.append(path)
            os.unlink(path)
        return descriptor

    monkeypatch.setattr(module, "_open_own", raced)
    partial = opened(tmp_path)
    partial.set_size(100)
    partial.write(0, b"x" * 10)
    partial.close(is_kept=True)

    assert deleted
    assert json.loads((tmp_path / f".partial_{NAME}.json").read_text())["size"] == 100


def test_another_digest_of_the_same_file_drops_the_partial_before_it(tmp_path):
    left(tmp_path, NAME, "geoip.dat")
    left(tmp_path, "c" * 64, "geosite.dat")

    opened(tmp_path, OTHER, "geoip.dat").close(is_kept=True)

    assert names(tmp_path) == [f".partial_{'c' * 64}", f".partial_{'c' * 64}.json"]


def test_an_old_partial_goes_and_a_recent_one_stays(tmp_path):
    left(tmp_path, NAME)
    left(tmp_path, OTHER, "other.deb")
    unnamed = tmp_path / ".partial_k3x9"
    unnamed.write_bytes(b"x")
    eight_days_ago = time.time() - 8 * 24 * 60 * 60
    for item in (tmp_path / f".partial_{NAME}.json", unnamed):
        os.utime(item, (eight_days_ago, eight_days_ago))

    drop_partials(tmp_path)

    assert names(tmp_path) == [f".partial_{OTHER}", f".partial_{OTHER}.json"]


def test_the_space_of_partials_counts_what_they_take(tmp_path):
    assert partial_bytes(tmp_path / "gone") == 0
    left(tmp_path)
    (tmp_path / "hub.deb").write_bytes(b"x" * 100_000)

    assert 0 < partial_bytes(tmp_path) < 100_000
