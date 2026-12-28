"""The committing button's glow, held against visual.md.

What these pin: the rule for a disabled button comes after every rule that
gives a button the glow and takes the glow away, so a disabled button of
every tier has none.
"""

import re
from pathlib import Path

THEME_CSS = Path(__file__).resolve().parents[2] / "frontend/src/theme.css"


def rules() -> list:
    """Each rule of theme.css as ``(selectors, body)``, in order."""
    text = re.sub(r"/\*.*?\*/", "", THEME_CSS.read_text(encoding="utf-8"), flags=re.S)
    found = []
    for match in re.finditer(r"([^{}]+)\{([^{}]*)\}", text):
        selectors = [part.strip() for part in match.group(1).split(",")]
        found.append((selectors, match.group(2)))
    return found


def test_a_disabled_button_has_no_glow_whatever_its_tier():
    ordered = rules()
    glowing = [
        index
        for index, (selectors, body) in enumerate(ordered)
        if "--shadow-commit" in body
        and any(".button" in selector for selector in selectors)
    ]
    disabled = [
        index
        for index, (selectors, body) in enumerate(ordered)
        if ".button:disabled" in selectors and re.search(r"box-shadow:\s*none", body)
    ]

    assert glowing
    assert disabled
    assert disabled[-1] > glowing[-1]
