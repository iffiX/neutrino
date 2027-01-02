"""The stored results: their order, their number and who reads the file."""

import pytest

from neutrino_hub.modules.ai_test.results import (
    add_result,
    read_results,
    remove_results,
)


@pytest.fixture
def state(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path)
    return tmp_path


def _ids() -> list:
    return [result["id"] for result in read_results()]


def test_a_hub_with_no_file_has_no_results(state):
    assert read_results() == []
    remove_results(["a"])
    assert read_results() == []


def test_the_newest_stands_first_and_the_fifty_first_goes(state):
    for number in range(52):
        add_result({"id": str(number)})
    assert _ids() == [str(number) for number in range(51, 1, -1)]
    assert (state / "cliproxyapi/ai_tests.json").stat().st_mode & 0o777 == 0o600


def test_results_are_removed_by_id(state):
    for name in "abc":
        add_result({"id": name})
    remove_results(["a", "c", "x"])
    assert _ids() == ["b"]


@pytest.mark.parametrize("text", ["", "[]", '{"results": 1}', '{"results": [1]}'])
def test_a_file_that_does_not_read_holds_no_result(state, text):
    path = state / "cliproxyapi/ai_tests.json"
    path.parent.mkdir()
    path.write_text(text)
    assert read_results() == []
