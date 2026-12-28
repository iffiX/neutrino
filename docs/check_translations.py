#!/usr/bin/env python3
"""Check every translated tree of the site against the Chinese pages.

Run: python3 docs/check_translations.py [language ...]

Languages are the folders zh-tw, ja, ko, tr, ru and de; with none, every one is
checked. A translated page has the same path as its Chinese page and the same
frontmatter keys, headings by level, pictures, internal links and code blocks as
its source: the Chinese page for zh-tw, ja and ko, the English page for tr, ru
and de. zh-tw pages show the /guide/zh/ pictures, ja and ko the /guide/en/ file
where one exists, tr, ru and de the English page's pictures. Exits 1 when any page fails.
"""

import re
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent
LANGUAGES = ["zh-tw", "ja", "ko", "tr", "ru", "de"]
# The languages that translate the English page; the others translate the Chinese one.
FROM_ENGLISH = {"tr", "ru", "de"}
NOT_PAGES = {"README.md", "SOURCES.md", "app.md"}

FENCE = re.compile(r"^(```|~~~).*?^\1", re.S | re.M)
PICTURE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\((/[^)\s#]*)")
HEADING = re.compile(r"^(#{1,6}) ", re.M)
FRONT_KEY = re.compile(r"^([A-Za-z_]+):", re.M)


def chinese_pages() -> list[str]:
    """Every Chinese page, as a path relative to docs/."""
    skip = {"en", "node_modules", "public", ".vitepress", *LANGUAGES}
    pages = []
    for path in sorted(DOCS.rglob("*.md")):
        relative = path.relative_to(DOCS)
        if relative.parts[0] in skip or relative.name in NOT_PAGES:
            continue
        pages.append(str(relative))
    return pages


def english_picture(path: str) -> str:
    """The /guide/en/ file of a /guide/zh/ picture when it exists, else the picture itself."""
    english = path.replace("/guide/zh/", "/guide/en/")
    return english if (DOCS / "public" / english.lstrip("/")).exists() else path


def frontmatter(text: str) -> tuple[list[str], str]:
    """The frontmatter's keys and the body after it."""
    if not text.startswith("---\n"):
        return [], text
    end = text.index("\n---", 4)
    return FRONT_KEY.findall(text[4:end]), text[end + 4 :]


def shape(text: str, language: str, is_source: bool) -> dict[str, list[str]]:
    """What a page and its translation share, with the source mapped to the language."""
    keys, body = frontmatter(text)
    blocks = FENCE.findall(body)
    pictures = PICTURE.findall(body)
    links = LINK.findall(body)
    if is_source and language in FROM_ENGLISH:
        links = [f"/{language}{link.removeprefix('/en')}" for link in links]
    elif is_source:
        if language != "zh-tw":
            pictures = [english_picture(p) for p in pictures]
        links = [f"/{language}{link}" for link in links]
    return {
        "frontmatter keys": keys,
        "headings": HEADING.findall(FENCE.sub("", body)),
        "pictures": pictures,
        "links": links,
        "code blocks": [str(len(blocks))],
    }


def check(language: str) -> list[str]:
    """Every finding of one language, one line each."""
    findings = []
    for page in chinese_pages():
        target = DOCS / language / page
        if not target.exists():
            findings.append(f"{language}/{page}: missing")
            continue
        source_dir = DOCS / "en" if language in FROM_ENGLISH else DOCS
        source = (source_dir / page).read_text(encoding="utf-8")
        text = target.read_text(encoding="utf-8")
        want = shape(source, language, is_source=True)
        have = shape(text, language, is_source=False)
        for part, wanted in want.items():
            if have[part] != wanted:
                findings.append(
                    f"{language}/{page}: {part} differ: want {wanted}, have {have[part]}"
                )
    extra = {
        str(path.relative_to(DOCS / language))
        for path in (DOCS / language).rglob("*.md")
    } - set(chinese_pages())
    findings += [f"{language}/{page}: no Chinese page" for page in sorted(extra)]
    return findings


def main() -> int:
    """Checks the languages named on the command line, or all six."""
    languages = sys.argv[1:] or LANGUAGES
    failed = 0
    for language in languages:
        findings = (
            check(language)
            if (DOCS / language).is_dir()
            else [f"{language}: no folder"]
        )
        for finding in findings:
            print(finding)
        print(f"{language}: {len(chinese_pages())} pages, {len(findings)} findings")
        failed += bool(findings)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
