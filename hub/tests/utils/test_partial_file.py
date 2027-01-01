"""The file a download arrives in: its ranges, its size and its end."""

from neutrino_hub.utils.partial_file import PartialFile


def test_ranges_join_and_the_gaps_are_what_is_left(tmp_path):
    partial = PartialFile(directory=tmp_path)
    partial.set_size(100)

    partial.write(40, b"b" * 20)
    partial.write(0, b"a" * 10)
    partial.write(10, b"a" * 10)

    assert partial.held == 40 and partial.offset == 20
    assert partial.gaps() == [(20, 40), (60, 100)]
    partial.write(20, b"c" * 20)
    partial.write(50, b"d" * 50)
    assert partial.is_complete and partial.gaps() == []
    assert partial.finish().read_bytes()[20:60] == b"c" * 20 + b"b" * 10 + b"d" * 10


def test_another_size_empties_the_file(tmp_path):
    partial = PartialFile(directory=tmp_path)
    partial.set_size(100)
    partial.write(0, b"x" * 10)

    partial.set_size(200)

    assert partial.gaps() == [(0, 200)] and partial.path.stat().st_size == 0


def test_a_discarded_file_is_gone(tmp_path):
    partial = PartialFile(directory=tmp_path)
    partial.write(0, b"x" * 10)

    partial.discard()

    assert list(tmp_path.iterdir()) == []
