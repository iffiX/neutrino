"""The panel's words for a module refusing a stored setting.

What these pin: ``code.config_invalid`` is a sentence in every language that
names the setting by its ``{field}``, and the English and Chinese words are
the ones ui_text.md writes.
"""

import json
from pathlib import Path

import pytest

HUB_DIR = Path(__file__).resolve().parents[2]
LOCALES_DIR = HUB_DIR / "frontend/src/locales"
UI_TEXT = HUB_DIR.parent / "skills/core-code-author/design/ui/ui_text.md"
LANGUAGES = sorted(path.name for path in LOCALES_DIR.iterdir() if path.is_dir())


def word(language: str) -> str:
    codes = json.loads((LOCALES_DIR / language / "codes.json").read_text("utf-8"))
    return codes.get("code.config_invalid", "")


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_language_names_the_setting(language):
    assert "{field}" in word(language)


def test_english_and_chinese_are_what_ui_text_writes():
    (row,) = [
        line
        for line in UI_TEXT.read_text("utf-8").splitlines()
        if line.startswith("| `code.config_invalid`")
    ]

    assert f"| {word('en')} | {word('zh-CN')} |" in row
