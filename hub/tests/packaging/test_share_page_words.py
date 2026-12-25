"""The App share page's words in every language of the panel, and the one
each browser locale reads (ui_text.md, "The App share page's words" and
"Localization")."""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

from neutrino_hub.web.constants import WEB_LANGUAGES

REPOSITORY_ROOT = pathlib.Path(__file__).resolve().parents[3]
SHELL = (REPOSITORY_ROOT / "share_page" / "shell.js").read_text(encoding="utf-8")
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def source_of(opening: str, closing: str) -> str:
    """The text of the shell from one line through the closing line after it."""
    start = SHELL.index(opening)
    return SHELL[start : SHELL.index(closing, start) + len(closing)]


def words() -> dict:
    """The shell's ``WORDS`` object, read as JSON."""
    block = source_of("const WORDS = {", "\n};")
    block = block[block.index("{") : -1]
    block = re.sub(r"^(\s+)([A-Za-z]+):", r'\1"\2":', block, flags=re.M)
    block = re.sub(r",(\s*[}\]])", r"\1", block)
    return json.loads(block)


def test_the_page_carries_every_language_of_the_panel():
    assert sorted(words()) == sorted(WEB_LANGUAGES)


@pytest.mark.parametrize("language", list(WEB_LANGUAGES))
def test_every_language_carries_every_screen_of_english(language):
    english = words()["en"]
    own = words()[language]
    assert set(own) == set(english)
    for key, value in own.items():
        lines = value if isinstance(value, list) else [value]
        english_lines = (
            english[key] if isinstance(english[key], list) else [english[key]]
        )
        assert len(lines) == len(english_lines), key
        for line, english_line in zip(lines, english_lines):
            assert line.strip(), key
            assert set(PLACEHOLDER.findall(line)) == set(
                PLACEHOLDER.findall(english_line)
            ), key


@pytest.mark.parametrize(
    "tag, language",
    [
        ("zh-CN", "zh-CN"),
        ("zh", "zh-CN"),
        ("zh-Hans-SG", "zh-CN"),
        ("zh-TW", "zh-TW"),
        ("zh-HK", "zh-TW"),
        ("zh-Hant", "zh-TW"),
        ("ja-JP", "ja"),
        ("ko", "ko"),
        ("tr-TR", "tr"),
        ("ru", "ru"),
        ("de-AT", "de"),
        ("en-GB", "en"),
        ("fr-FR", "en"),
        ("", "en"),
    ],
)
def test_a_browser_locale_reads_its_language(tag, language):
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on this machine")
    script = "\n".join(
        [
            source_of("const TRADITIONAL_CHINESE_PARTS", ";"),
            source_of("const WORDS = {", "\n};"),
            source_of("function pageLanguage(tag) {", "\n}"),
            f"process.stdout.write(pageLanguage({json.dumps(tag)}));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, check=True
    )
    assert result.stdout == language
