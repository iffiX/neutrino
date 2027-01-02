"""The record of the tested source, and the names its prefix makes."""

import pytest

from neutrino_hub.modules.cliproxyapi.tested_source import (
    is_marked_name,
    read_tested_source,
    served_name,
    marked_name,
    write_tested_source,
)


@pytest.mark.parametrize("name", ["m", "copilot/gpt-6.2-sol", "qwen3.8:27b"])
def test_a_marked_name_leads_back_to_the_served_one(name):
    assert is_marked_name(marked_name(name))
    assert served_name(marked_name(name)) == name
    assert not is_marked_name(name)
    assert served_name(name) == name


def test_the_record_is_root_s_alone_and_goes_with_the_test(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path)
    path = tmp_path / "cliproxyapi/tested_source.json"
    assert read_tested_source() is None
    write_tested_source(None)

    source = {"id": "ollama:d1", "is_account": False}
    write_tested_source(source)
    assert read_tested_source() == source
    assert path.stat().st_mode & 0o777 == 0o600
    path.write_text("[]")
    assert read_tested_source() is None
    write_tested_source(None)
    assert not path.exists()
