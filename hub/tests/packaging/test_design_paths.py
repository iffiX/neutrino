"""The design pages that code, unit templates and packaging name.

What these pin: every ``design/<path>.md`` named in the source of the hub,
the agent, the clients, the transport, the share page or packaging is a page
under ``skills/core-code-author/``.
"""

import re
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
STANDARD_ROOT = REPOSITORY_ROOT / "skills" / "core-code-author"
SOURCE_ROOTS = (
    "hub/neutrino_hub",
    "hub/packaging",
    "agent/neutrino_agent",
    "agent/sshserver",
    "client/desktop/neutrino_client",
    "client/desktop/packaging",
    "client/android/app/src",
    "client/ios/Neutrino",
    "transport",
    "share_page",
    "packaging",
)
SOURCE_SUFFIXES = {
    ".py",
    ".service",
    ".sh",
    ".ps1",
    ".go",
    ".kt",
    ".swift",
    ".js",
    ".json",
    ".plist",
    ".toml",
    ".xml",
    ".md",
    ".txt",
    ".yml",
    ".c",
}
SKIPPED_PARTS = {"node_modules", "frontend", "build", "__pycache__", ".gradle"}
DESIGN_PATH = re.compile(r"(?<![A-Za-z0-9_.-])design/[A-Za-z0-9_/.-]+?\.md")


def named_paths() -> dict:
    """Every design page path named in the source, and one file naming it."""
    found = {}
    for root in SOURCE_ROOTS:
        for path in sorted((REPOSITORY_ROOT / root).rglob("*")):
            if not path.is_file() or path.suffix not in SOURCE_SUFFIXES:
                continue
            if SKIPPED_PARTS & set(path.relative_to(REPOSITORY_ROOT).parts):
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            for match in DESIGN_PATH.findall(text):
                found.setdefault(match, str(path.relative_to(REPOSITORY_ROOT)))
    return found


def test_the_scan_finds_the_pages_the_code_names():
    assert "design/general/privilege.md" in named_paths()


def test_every_design_page_the_source_names_exists():
    missing = {
        path: where
        for path, where in named_paths().items()
        if not (STANDARD_ROOT / path).is_file()
    }

    assert not missing
