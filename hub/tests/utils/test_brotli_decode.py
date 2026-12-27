"""The pure-Python Brotli decoder against streams the reference encoder wrote.

Each sample's input is built here. Its stream under ``golden/brotli/`` was
written once by the ``brotli`` package 1.1.0 at the setting its name gives,
and decodes back to the input. Hand-made streams pin what the encoder never
writes: a metadata meta-block, and the refusals.
"""

import random
from pathlib import Path

import pytest

from neutrino_hub.utils import brotli_decode
from neutrino_hub.utils.brotli_decode import brotli_decompress

GOLDEN = Path(__file__).parent / "golden" / "brotli"
LIMIT = 1 << 24


def english() -> bytes:
    """Prose and markup, which the encoder writes with dictionary words."""
    prose = (
        b"The quick brown fox jumps over the lazy dog. This is the time of the "
        b"year when the people of the world come together. "
    )
    markup = (
        b'<html><head><title>Title</title></head><body class="main">Hello, '
        b"World. UPPERCASE Words Here.</body></html>"
    )
    return prose * 20 + markup * 10


def prose() -> bytes:
    """Text with no repeat, which the encoder writes from dictionary words."""
    return (
        b"Neutrino is a personal developer infrastructure hub on one box. It "
        b"routes traffic through a transparent proxy, serves a control panel, "
        b"and installs applications on the machines it manages. Every change "
        b"is a write to the configuration, then a render, a validation and an "
        b"apply. The Agent reconciles modules on Windows, Linux and macOS; "
        b"THE HUB DECIDES what is published, and who sees what. Remote access "
        b"works through several virtual networks, and the gateway meters each "
        b"request to the models it serves. Documentation explains the design "
        b"behind every component, with tables of rules and their reasons."
    )


def utf8() -> bytes:
    """Text in three scripts, which the UTF8 context mode reads."""
    return (
        "中文的测试文本，包含一些重复的内容。日本語のテキストも含まれています。"
        "Ünïcödé ÄÖÜ ß "
    ).encode("utf-8") * 30


def noise() -> bytes:
    """Bytes no encoder shrinks, which it stores uncompressed."""
    return random.Random(7).randbytes(5000)


def pattern() -> bytes:
    """A pattern longer than a small window."""
    generator = random.Random(11)
    return bytes(
        generator.getrandbits(8) if index % 3 else index & 0x7F
        for index in range(20000)
    )


def zeros() -> bytes:
    """A long run, which the encoder writes as copies."""
    return bytes(100000)


def empty() -> bytes:
    """No bytes at all."""
    return b""


# Each sample's stream file, and the input it decodes to.
SAMPLES = {
    "english_q0.br": english,
    "english_q1.br": english,
    "english_q11_text.br": english,
    "prose_q11_text.br": prose,
    "prose_q5.br": prose,
    "utf8_q11_text.br": utf8,
    "utf8_q5.br": utf8,
    "noise_q11.br": noise,
    "zeros_q11.br": zeros,
    "pattern_q9_w10.br": pattern,
    "pattern_q11_w10.br": pattern,
    "empty_q11.br": empty,
}


class BitWriter:
    """Writes bits least significant first, as a Brotli stream holds them."""

    def __init__(self):
        self._bits = 0
        self._count = 0

    def put(self, value: int, width: int) -> "BitWriter":
        self._bits |= value << self._count
        self._count += width
        return self

    def align(self) -> "BitWriter":
        self._count += -self._count % 8
        return self

    def bytes(self) -> bytes:
        return self._bits.to_bytes((self._count + 7) // 8, "little")


@pytest.mark.parametrize("name", sorted(SAMPLES))
def test_each_reference_stream_decodes_to_its_input(name):
    stream = (GOLDEN / name).read_bytes()

    assert brotli_decompress(stream, limit=LIMIT) == SAMPLES[name]()


def test_a_metadata_meta_block_is_skipped():
    """WBITS 16, a metadata block of three bytes, then an empty last block."""
    head = BitWriter().put(0, 1).put(0, 1).put(3, 2).put(0, 1).put(1, 2).put(2, 8)
    stream = head.align().bytes() + b"abc" + BitWriter().put(1, 1).put(1, 1).bytes()

    assert brotli_decompress(stream, limit=LIMIT) == b""


def test_an_uncompressed_meta_block_is_copied():
    """WBITS 16, one stored block of five bytes, then an empty last block."""
    head = BitWriter().put(0, 1).put(0, 1).put(0, 2).put(4, 16).put(1, 1)
    stream = head.align().bytes() + b"hello" + BitWriter().put(1, 1).put(1, 1).bytes()

    assert brotli_decompress(stream, limit=LIMIT) == b"hello"


@pytest.mark.parametrize("cut", [1, 10, 100, -1])
def test_a_stream_cut_short_is_refused(cut):
    stream = (GOLDEN / "english_q11_text.br").read_bytes()

    with pytest.raises(ValueError):
        brotli_decompress(stream[:cut], limit=LIMIT)


def test_a_stream_past_the_limit_is_refused():
    stream = (GOLDEN / "zeros_q11.br").read_bytes()

    with pytest.raises(ValueError, match="past 1000 bytes"):
        brotli_decompress(stream, limit=1000)


def test_a_large_window_is_refused():
    """The large window's header: 1, then 000, then 001."""
    stream = BitWriter().put(1, 1).put(0, 3).put(1, 3).put(30, 6).bytes()

    with pytest.raises(ValueError, match="large window"):
        brotli_decompress(stream, limit=LIMIT)


def test_a_dictionary_whose_sha256_differs_is_refused(monkeypatch, tmp_path):
    held = tmp_path / "dictionary.bin"
    held.write_bytes(b"not the dictionary")
    monkeypatch.setattr(brotli_decode, "UTILS_BROTLI_DICTIONARY_PATH", held)
    brotli_decode._read_dictionary.cache_clear()
    try:
        with pytest.raises(OSError, match="RFC 7932"):
            brotli_decompress(
                (GOLDEN / "english_q11_text.br").read_bytes(), limit=LIMIT
            )
    finally:
        brotli_decode._read_dictionary.cache_clear()


def test_the_shipped_dictionary_is_the_rfc_s():
    assert len(brotli_decode._dictionary()) == 122784


def test_bytes_after_the_last_meta_block_are_refused():
    stream = (GOLDEN / "english_q11_text.br").read_bytes() + b"\x00"

    with pytest.raises(ValueError, match="follow"):
        brotli_decompress(stream, limit=LIMIT)
