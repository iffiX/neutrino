"""The catalog reader every Python surface of the client words itself from.

The catalogs themselves are held complete by ``tests/control/test_page.py``;
what is checked here is the reading: which directory wins, the fallback
chain, the ``{name}`` holes, and the locale mapping the first start takes.
"""

import json
import re

import pytest

from neutrino_client import words
from neutrino_client.constants import (
    CLIENT_DEFAULT_LANGUAGE,
    CLIENT_LANGUAGES,
    CLIENT_TRAY_OPEN_LABEL_KEY,
)


def test_a_checkout_reads_the_frontend_catalogs():
    assert words.locales_dir() == words.LOCALES_SOURCE_DIR
    assert set(words.catalogs()) == set(CLIENT_LANGUAGES)


def test_a_built_package_reads_the_catalogs_beside_the_page(tmp_path, monkeypatch):
    built = tmp_path / "locales"
    built.mkdir()
    (built / "en.json").write_text(json.dumps({"ui.tray.open": "Open"}))
    monkeypatch.setattr(words, "LOCALES_DATA_DIR", built)

    assert words.locales_dir() == built
    assert words.word("en", CLIENT_TRAY_OPEN_LABEL_KEY) == "Open"


def test_a_machine_with_no_catalog_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(words, "LOCALES_DATA_DIR", tmp_path / "none")
    monkeypatch.setattr(words, "LOCALES_SOURCE_DIR", tmp_path / "neither")

    with pytest.raises(FileNotFoundError):
        words.locales_dir()


def test_each_language_says_the_tray_in_its_own_words():
    english = words.word("en", CLIENT_TRAY_OPEN_LABEL_KEY)
    chinese = words.word("zh-CN", CLIENT_TRAY_OPEN_LABEL_KEY)

    assert english == "Open"
    assert chinese != english


def test_a_language_the_client_does_not_offer_reads_as_english():
    assert words.words("fr") == words.words(CLIENT_DEFAULT_LANGUAGE)
    assert words.word("fr", CLIENT_TRAY_OPEN_LABEL_KEY) == "Open"


def test_a_key_no_catalog_carries_reads_as_itself():
    assert words.word("en", "ui.nothing_like_this") == "ui.nothing_like_this"


def test_a_wording_fills_its_holes_and_leaves_a_missing_one_empty():
    filled = words.word("en", "code.bundle_missing", {"binary": "rustdesk"})

    assert "rustdesk" in filled
    assert "{binary}" not in words.word("en", "code.bundle_missing")


@pytest.mark.parametrize(
    "tag, language",
    [
        ("zh", "zh-CN"),
        ("zh_CN.UTF-8", "zh-CN"),
        ("ZH_cn", "zh-CN"),
        ("zh-Hans-SG", "zh-CN"),
        ("zh-TW", "zh-TW"),
        ("zh_HK.UTF-8", "zh-TW"),
        ("zh-Hant", "zh-TW"),
        ("zh_MO", "zh-TW"),
        ("ja_JP.UTF-8", "ja"),
        ("ko-KR", "ko"),
        ("tr_TR", "tr"),
        ("ru_RU.UTF-8", "ru"),
        ("de_AT@euro", "de"),
    ],
)
def test_a_locale_tag_maps_to_the_language_it_names(tag, language):
    assert words.language_for_tag(tag) == language


def test_every_other_locale_tag_maps_to_english():
    for tag in ("", "C", "POSIX", "en_GB.UTF-8", "fr_FR", "pt-BR"):
        assert words.language_for_tag(tag) == CLIENT_DEFAULT_LANGUAGE


@pytest.mark.parametrize("language", list(CLIENT_LANGUAGES))
def test_every_language_carries_every_key_of_english(language):
    catalogs = words.catalogs()
    assert set(catalogs[language]) == set(catalogs[CLIENT_DEFAULT_LANGUAGE])


@pytest.mark.parametrize("language", list(CLIENT_LANGUAGES))
def test_every_sentence_fills_english_s_placeholders_and_none_is_empty(language):
    catalogs = words.catalogs()
    english = catalogs[CLIENT_DEFAULT_LANGUAGE]
    for key, sentence in catalogs[language].items():
        assert isinstance(sentence, str) and sentence.strip(), key
        assert set(re.findall(r"\{(\w+)\}", sentence)) == set(
            re.findall(r"\{(\w+)\}", english[key])
        ), key


def test_a_key_a_language_lacks_reads_in_english(tmp_path, monkeypatch):
    (tmp_path / "en.json").write_text('{"ui.a": "A", "ui.b": "B"}', encoding="utf-8")
    (tmp_path / "ja.json").write_text('{"ui.a": "エー"}', encoding="utf-8")
    monkeypatch.setattr(words, "LOCALES_DATA_DIR", tmp_path)

    assert (words.word("ja", "ui.a"), words.word("ja", "ui.b")) == ("エー", "B")
