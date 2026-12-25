"""The words of ``nclient`` in each language past English and Simplified
Chinese, one module per language.

Each module holds the five tables ``wording.py`` and ``help_pages.py`` keep
for English and Simplified Chinese, under the same keys: ``CODE_WORDS``,
``STATE_WORDS``, ``MOUNT_STATE_WORDS``, ``LINES`` and ``HELP``. A key a
module does not carry reads in English.
"""

from neutrino_client.cli.languages import de, ja, ko, ru, tr, zh_tw

# Each language's module, by the client's name for the language.
LANGUAGE_MODULES = {
    "zh-TW": zh_tw,
    "ja": ja,
    "ko": ko,
    "tr": tr,
    "ru": ru,
    "de": de,
}
