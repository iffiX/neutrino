"""The AI page's Test panel: what it reads from a result and where it sends.

What these pin: each route the panel calls is one the hub has; the panel names
every step and every setting the hub sends, in each language; the parallel
number is the largest round's with every round in its title; a changed
setting is found by its name; an account has the hub's label for it; a reading
not taken is a dash; a model of pictures is not offered; and each column has a set width.
"""

import json
import re
from pathlib import Path

import pytest

from neutrino_hub.modules.ai_test.constants import AI_TEST_KINDS, AI_TEST_STEP_REQUEST
from neutrino_hub.modules.devices.engine_settings import engine_settings
from neutrino_hub.modules.devices.module_table import engine_module_names
from neutrino_hub.web.routers.hub import ai_test

FRONTEND_SRC_DIR = Path(__file__).resolve().parents[2] / "frontend/src"
PANEL_PATH = FRONTEND_SRC_DIR / "components/ai_test_panel.tsx"
RESULTS_PATH = FRONTEND_SRC_DIR / "components/ai_test_results.tsx"
RESULTS_CSS_PATH = RESULTS_PATH.with_suffix(".css")
SOURCES_PATH = FRONTEND_SRC_DIR / "ai_test_sources.ts"
KEYS_PATH = FRONTEND_SRC_DIR / "components/ai_usage_keys.tsx"
LOCALES = sorted((FRONTEND_SRC_DIR / "locales").iterdir())


def flat(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def test_the_panel_calls_the_routes_the_hub_has():
    panel = PANEL_PATH.read_text(encoding="utf-8")
    base = re.search(r'TEST_PATH = "([a-z_/]+)"', panel)[1]
    called = {f"/api{base}/{path}" for path in re.findall(r'press\("([a-z/]+)"', panel)}
    assert called | {f"/api{base}"} == {route.path for route in ai_test.router.routes}


def test_the_panel_names_every_step_and_every_setting():
    panel = flat(PANEL_PATH)
    for step in (AI_TEST_STEP_REQUEST, *AI_TEST_KINDS):
        assert re.search(rf'\b{step}: "ui\.ai_test\.', panel), step
    results = flat(RESULTS_PATH)
    for module in engine_module_names():
        for setting in engine_settings(module, version="1", stored={}, gpus=[]):
            assert f'case "{setting["name"]}": return t(' in results


def test_the_parallel_number_is_the_largest_round_s_with_every_round_in_its_title():
    results = flat(RESULTS_PATH)
    assert "const largest = result.parallel.at(-1);" in results
    assert 'title={result.parallel.map(roundText).join("\\n")}' in results


def test_an_account_is_named_by_the_label_the_hub_sends():
    words = flat(SOURCES_PATH)
    assert 'source.origin === "engine" ? source.name : source.account_label' in words
    assert ".json" not in words
    assert "account_label: source.account_label" in words


def test_a_model_of_pictures_is_not_offered_and_an_engine_s_always_is():
    words = flat(SOURCES_PATH)
    assert "return !source.is_media_model;" in words
    assert "row.sources.length === 0 || row.sources.some(isTested)" in words
    assert "const names = [...cloud, ...view.engine]" in words
    assert "(stored ?? []).filter(isTested).map(storedSource)" in words


def test_a_reading_not_taken_is_a_faint_dash():
    results = flat(RESULTS_PATH)
    assert 'const NO_READING = "—";' in results
    for reading in ("first_token_s", "tool_calls"):
        assert f"{{result.{reading} === null ? ( <NoReading />" in results
    for reading in ("read_per_s", "write_per_s"):
        assert f"<Rate value={{result.{reading}}} />" in results
    assert "{largest === undefined ? ( <NoReading />" in results


def test_each_column_of_the_results_has_a_set_width():
    """The model and the source alone share what the others leave."""
    results = flat(RESULTS_PATH)
    columns = re.findall(r'"([a-z_]+)"', re.search(r"COLUMNS = \[(.*?)\]", results)[1])
    css = flat(RESULTS_CSS_PATH)
    assert "table-layout: fixed;" in css
    set_ones = set(re.findall(r"\.ai_test_col--([a-z_]+)", css))
    assert set(columns) - set_ones == {"model", "source"}
    assert len(re.findall(r"<th\b", results)) == len(columns)


def test_a_changed_setting_is_found_by_its_name():
    assert "earlier.find((entry) => entry.name === setting.name)" in flat(RESULTS_PATH)


def test_the_hub_s_key_is_worded_as_the_page_s_tests():
    assert 'if (key.is_hub) { return t("ui.usage.hub_row"); }' in flat(KEYS_PATH)


@pytest.mark.parametrize("locale", LOCALES, ids=lambda path: path.name)
def test_every_word_of_the_panel_is_in_every_language(locale):
    words = json.loads((locale / "modules.json").read_text(encoding="utf-8"))
    used = set()
    for path in (PANEL_PATH, RESULTS_PATH, KEYS_PATH):
        text = path.read_text(encoding="utf-8")
        used |= set(re.findall(r'"(ui\.[a-z_.0-9]+)"', text))
    assert not {word for word in used if not words.get(word)}
