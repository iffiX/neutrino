"""The levels of the gateway's sources: the flat order, what stays, and a set that is refused."""

import pytest

from neutrino_hub.modules.ai.source_levels import (
    kept_levels,
    level_mismatch,
    source_ids,
)


def test_the_ids_come_level_by_level():
    assert source_ids([["b", "a"], ["c"]]) == ["b", "a", "c"]
    assert source_ids([]) == []


def test_an_id_that_goes_leaves_its_level_and_an_emptied_level_goes():
    assert kept_levels([["a", "b"], ["c"], ["d"]], {"b", "d"}) == [["b"], ["d"]]


@pytest.mark.parametrize(
    "levels, mismatch",
    [
        ([["a", "b"], ["c"]], None),
        ([["c"], [], ["b"], ["a"]], None),
        ([["a"]], {"missing": ["b", "c"], "unknown": [], "duplicate": []}),
        (
            [["a", "b"], ["c", "x"]],
            {"missing": [], "unknown": ["x"], "duplicate": []},
        ),
        (
            [["a", "b"], ["c", "a"]],
            {"missing": [], "unknown": [], "duplicate": ["a"]},
        ),
    ],
)
def test_levels_hold_every_id_exactly_once(levels, mismatch):
    assert level_mismatch(levels, ["a", "b", "c"]) == mismatch
