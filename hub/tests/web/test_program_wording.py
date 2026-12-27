"""The command line programs' words and catalog entries, held against the standard.

What these pin: the command line programs are one catalog entry each in the
``ai_agent`` category, Codex, Claude Code and OpenCode its first three, the
one ``ai_cli`` entry and its words gone in both languages; each title is the
fixed name; and every key of
ui_text.md's "The command line programs' words" says in both languages what
the standard writes, the ``ui.*`` keys in ``modules.json`` and the
``code.*`` keys in ``codes.json``; the words of the read of a person's copy
are gone in both languages.
"""

import json
import re
from pathlib import Path

import pytest

from neutrino_hub.modules.devices.constants import DEVICE_MODULE_CATALOG_PATH

HUB_DIR = Path(__file__).resolve().parents[2]
LOCALES_DIR = HUB_DIR / "frontend/src/locales"
UI_TEXT = HUB_DIR.parent / "skills/core-code-author/design/ui/ui_text.md"
LANGUAGES = ("en", "zh-CN")
PROGRAMS = (
    "claude_code",
    "codex",
    "opencode",
    "copilot_cli",
    "gemini_cli",
    "pi",
    "agy",
)
# Each program's fixed title.
TITLES = {
    "claude_code": "Claude Code",
    "codex": "Codex",
    "opencode": "OpenCode",
    "copilot_cli": "Copilot CLI",
    "gemini_cli": "Gemini CLI",
    "pi": "pi",
    "agy": "Antigravity CLI",
}
ROW_PATTERN = re.compile(r"^\| `([a-z_.]+)` \| (.+) \| (.+) \|$")
# The words ui_text.md deletes with the read of a person's copy.
GONE_KEYS = (
    "ui.program.replace_title",
    "ui.program.replace_body",
    "ui.program.replace_body_unversioned",
    "ui.program.replace_detail",
    "ui.program.replace_confirm",
    "ui.program.system_copy_title",
    "ui.program.system_copy_close",
    "ui.program.prefer",
    "code.copy_runs_first",
    "code.copy_unreached",
    "code.copy_in_system_path",
)


def words(language: str, name: str) -> dict:
    return json.loads((LOCALES_DIR / language / name).read_text(encoding="utf-8"))


def standard_rows() -> dict:
    """Key to ``(English, Chinese)`` from the section of ui_text.md."""
    text = UI_TEXT.read_text(encoding="utf-8")
    start = text.index("## The command line programs' words")
    section = text[start : text.index("\n## ", start + 1)]
    rows = {}
    for line in section.splitlines():
        match = ROW_PATTERN.match(line.strip())
        if match:
            rows[match.group(1)] = (match.group(2), match.group(3))
    return rows


def test_each_program_is_one_of_the_first_entries_of_the_ai_agent_category():
    catalog = json.loads(DEVICE_MODULE_CATALOG_PATH.read_text(encoding="utf-8"))
    names = [item["name"] for item in catalog["modules"]]
    agents = [
        item["name"] for item in catalog["modules"] if item["category"] == "ai_agent"
    ]

    assert "ai_cli" not in names
    assert sorted(agents[:3]) == sorted(PROGRAMS[:3])
    assert set(PROGRAMS) <= set(agents)


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_ai_cli_entry_and_its_gemini_line_are_gone(language):
    held = words(language, "modules.json")

    assert "ui.module_catalog.ai_cli" not in held
    assert "ui.module_title.ai_cli" not in held
    assert not any("Gemini" in value for key, value in held.items() if "ai_cli" in key)


@pytest.mark.parametrize("language", LANGUAGES)
def test_each_program_s_title_is_its_fixed_name(language):
    held = words(language, "modules.json")

    for name, title in TITLES.items():
        assert held[f"ui.module_title.{name}"] == title


def test_the_standard_names_every_key_of_the_programs():
    assert set(standard_rows()) == {
        *(f"ui.module_catalog.{name}" for name in PROGRAMS),
        *(f"ui.{name}.apply" for name in PROGRAMS),
        "ui.program.apply_hint",
        "code.module_not_service",
        *(
            key
            for name in ("grok_build", "minimax_code", "qoder_cli")
            for key in (
                f"ui.module_catalog.{name}",
                f"ui.{name}.apply",
                f"code.{name}_npm_install_failed",
                f"code.{name}_install_out_of_memory",
            )
        ),
    }


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_words_of_the_read_of_a_person_s_copy_are_gone(language):
    held = {
        **words(language, "modules.json"),
        **words(language, "codes.json"),
    }

    for key in GONE_KEYS:
        assert key not in held


@pytest.mark.parametrize("key", sorted(standard_rows()))
def test_each_word_says_what_ui_text_writes_in_both_languages(key):
    english, chinese = standard_rows()[key]
    name = "codes.json" if key.startswith("code.") else "modules.json"

    assert words("en", name)[key] == english
    assert words("zh-CN", name)[key] == chinese
