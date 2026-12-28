"""The stream kinds the hub names, held against protocol.md.

What these pin: every kind in ``CHANNEL_STREAM_KINDS`` is a row of
protocol.md's "The kinds" table.
"""

import re
from pathlib import Path

from neutrino_hub.modules.channel.constants import CHANNEL_STREAM_KINDS

PROTOCOL_PAGE = (
    Path(__file__).resolve().parents[4] / "skills/core-code-author/design/protocol.md"
)


def _table_kinds() -> set:
    text = PROTOCOL_PAGE.read_text(encoding="utf-8")
    section = text.split("### The kinds\n", 1)[1].split("\n### ", 1)[0]
    return set(re.findall(r"^\| [^|]+ \| `([a-z_]+)` \|", section, re.MULTILINE))


def test_every_stream_kind_is_a_row_of_the_kinds_table():
    kinds = _table_kinds()

    assert kinds
    for kind in CHANNEL_STREAM_KINDS:
        assert kind in kinds, kind
