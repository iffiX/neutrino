"""A Brotli decoder in pure Python, after RFC 7932.

Decodes a whole stream in memory. The static dictionary is the RFC's
Appendix A, a file of the hub's package whose sha256 is checked at its first
read. A stream that names a large window is refused.

Pure: reads its input and the dictionary file.
"""

import functools
import hashlib

from neutrino_hub.utils.constants import (
    UTILS_BROTLI_DICTIONARY_PATH,
    UTILS_BROTLI_DICTIONARY_SHA256,
)

# The order code length code lengths are read in (section 3.5).
_CODE_LENGTH_ORDER = (1, 2, 3, 4, 0, 5, 17, 6, 16, 7, 8, 9, 10, 11, 12, 13, 14, 15)
# The fixed code of the code length code lengths, by the next four bits: the
# bits it takes and the length it reads.
_CODE_LENGTH_BITS = (2, 2, 2, 3, 2, 2, 2, 4, 2, 2, 2, 3, 2, 2, 2, 4)
_CODE_LENGTH_VALUES = (0, 4, 3, 2, 0, 4, 3, 1, 0, 4, 3, 2, 0, 4, 3, 5)
# A code length symbol of 16 repeats the last length, and 17 repeats zero.
_REPEAT_LAST = 16
_REPEAT_ZERO = 17
_CODE_LENGTH_INITIAL = 8
_MAX_CODE_LENGTH = 15
# Block count codes: base and extra bits (section 6).
_BLOCK_LENGTHS = (
    (1, 2), (5, 2), (9, 2), (13, 2), (17, 3), (25, 3), (33, 3), (41, 3),
    (49, 4), (65, 4), (81, 4), (97, 4), (113, 5), (145, 5), (177, 5), (209, 5),
    (241, 6), (305, 6), (369, 7), (497, 8), (753, 9), (1265, 10), (2289, 11),
    (4337, 12), (8433, 13), (16625, 24),
)  # fmt: skip
# Insert length and copy length codes: base and extra bits (section 5).
_INSERT_LENGTHS = (
    (0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (6, 1), (8, 1), (10, 2),
    (14, 2), (18, 3), (26, 3), (34, 4), (50, 4), (66, 5), (98, 5), (130, 6),
    (194, 7), (322, 8), (578, 9), (1090, 10), (2114, 12), (6210, 14),
    (22594, 24),
)  # fmt: skip
_COPY_LENGTHS = (
    (2, 0), (3, 0), (4, 0), (5, 0), (6, 0), (7, 0), (8, 0), (9, 0), (10, 1),
    (12, 1), (14, 2), (18, 2), (22, 3), (30, 3), (38, 4), (54, 4), (70, 5),
    (102, 5), (134, 6), (198, 7), (326, 8), (582, 9), (1094, 10), (2118, 24),
)  # fmt: skip
# The first insert code and the first copy code of each 64 command symbols.
# The first two cells reuse the last distance and read none.
_COMMAND_CELLS = (
    (0, 0), (0, 8), (0, 0), (0, 8), (8, 0), (8, 8), (0, 16), (16, 0), (8, 16),
    (16, 8), (16, 16),
)  # fmt: skip
_IMPLICIT_DISTANCE_CELLS = 2
_COMMAND_ALPHABET = 704
_LITERAL_ALPHABET = 256
_BLOCK_COUNT_ALPHABET = 26
# Distance codes 0 to 15: which last distance each starts from, 0 the last,
# and what it adds (section 4).
_SHORT_DISTANCE_INDEX = (0, 1, 2, 3, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1)
_SHORT_DISTANCE_OFFSET = (0, 0, 0, 0, -1, 1, -2, 2, -3, 3, -1, 1, -2, 2, -3, 3)
_SHORT_DISTANCE_CODES = 16
_INITIAL_DISTANCES = (16, 15, 11, 4)
# How far past the stream's end the bit reader may have read ahead.
_READ_AHEAD_BYTES = 32
# The window lost to the ring buffer's slack (section 9.1).
_WINDOW_SLACK = 16
# Bits of the dictionary word index for each word length; lengths outside
# 4 to 24 name no word (section 8).
_DICTIONARY_INDEX_BITS = (
    0, 0, 0, 0, 10, 10, 11, 11, 10, 10, 10, 10, 10, 9, 9, 8, 7, 7, 8, 7, 7, 6,
    6, 5, 5,
)  # fmt: skip
_DICTIONARY_MIN_LENGTH = 4
_DICTIONARY_MAX_LENGTH = 24
# Word transform kinds: up to 9 bytes cut from the end, the first letter
# upper case, every letter upper case, and 1 to 9 bytes cut from the start.
_TRANSFORM_OMIT_LAST_MAX = 9
_TRANSFORM_UPPERCASE_FIRST = 10
_TRANSFORM_UPPERCASE_ALL = 11
_TRANSFORM_OMIT_FIRST_BASE = 11
# The ASCII half of the UTF8 context mode's lookups (section 7.1).
_UTF8_LAST_ASCII = bytes.fromhex(
    "0000000000000000000404000004000000000000000000000000000000000000"
    "080c100c0c140c10181c0c0c200c240c2c2c2c2c2c2c2c2c2c2c202018281c0c"
    "0c3034343430343434303434343434303434343434303434343434180c1c0c0c"
    "0c383c3c3c383c3c3c383c3c3c3c3c383c3c3c3c3c383c3c3c3c3c180c1c0c00"
)
_UTF8_SECOND_ASCII = bytes.fromhex(
    "0000000000000000000000000000000000000000000000000000000000000000"
    "0001010101010101010101010101010102020202020202020202010101010101"
    "0102020202020202020202020202020202020202020202020202020101010101"
    "0103030303030303030303030303030303030303030303030303030101010100"
)
# The context lookups of each mode, by the last byte and the byte before it:
# LSB6, MSB6, UTF8 and signed.
_SIGNED_CLASSES = bytes(
    [0] + [1] * 15 + [2] * 48 + [3] * 64 + [4] * 64 + [5] * 48 + [6] * 15 + [7]
)
_CONTEXT_LOOKUPS = (
    (bytes(value & 0x3F for value in range(256)), bytes(256)),
    (bytes(value >> 2 for value in range(256)), bytes(256)),
    (
        _UTF8_LAST_ASCII
        + bytes((value & 1) | (value >= 0xC0) << 1 for value in range(128, 256)),
        _UTF8_SECOND_ASCII + bytes((value >= 0xE0) << 1 for value in range(128, 256)),
    ),
    (bytes(value << 3 for value in _SIGNED_CLASSES), _SIGNED_CLASSES),
)
# Each command symbol: its insert length's base and extra bits, its copy
# length's base and extra bits, and whether it reuses the last distance.
_COMMANDS = tuple(
    (
        *_INSERT_LENGTHS[_COMMAND_CELLS[symbol >> 6][0] + ((symbol >> 3) & 7)],
        *_COPY_LENGTHS[_COMMAND_CELLS[symbol >> 6][1] + (symbol & 7)],
        symbol >> 6 < _IMPLICIT_DISTANCE_CELLS,
    )
    for symbol in range(_COMMAND_ALPHABET)
)
# Where the words of each length start in the dictionary.
_DICTIONARY_OFFSETS = (
    0, 0, 0, 0, 0, 4096, 9216, 21504, 35840, 44032, 53248, 63488, 74752, 87040,
    93696, 100864, 104704, 106752, 108928, 113536, 115968, 118528, 119872,
    121280, 122016,
)  # fmt: skip
# The RFC's 121 word transforms: prefix, kind and suffix (Appendix B).
_TRANSFORMS = (
    (b"", 0, b""),
    (b"", 0, b" "),
    (b" ", 0, b" "),
    (b"", 12, b""),
    (b"", 10, b" "),
    (b"", 0, b" the "),
    (b" ", 0, b""),
    (b"s ", 0, b" "),
    (b"", 0, b" of "),
    (b"", 10, b""),
    (b"", 0, b" and "),
    (b"", 13, b""),
    (b"", 1, b""),
    (b", ", 0, b" "),
    (b"", 0, b", "),
    (b" ", 10, b" "),
    (b"", 0, b" in "),
    (b"", 0, b" to "),
    (b"e ", 0, b" "),
    (b"", 0, b'"'),
    (b"", 0, b"."),
    (b"", 0, b'">'),
    (b"", 0, b"\n"),
    (b"", 3, b""),
    (b"", 0, b"]"),
    (b"", 0, b" for "),
    (b"", 14, b""),
    (b"", 2, b""),
    (b"", 0, b" a "),
    (b"", 0, b" that "),
    (b" ", 10, b""),
    (b"", 0, b". "),
    (b".", 0, b""),
    (b" ", 0, b", "),
    (b"", 15, b""),
    (b"", 0, b" with "),
    (b"", 0, b"'"),
    (b"", 0, b" from "),
    (b"", 0, b" by "),
    (b"", 16, b""),
    (b"", 17, b""),
    (b" the ", 0, b""),
    (b"", 4, b""),
    (b"", 0, b". The "),
    (b"", 11, b""),
    (b"", 0, b" on "),
    (b"", 0, b" as "),
    (b"", 0, b" is "),
    (b"", 7, b""),
    (b"", 1, b"ing "),
    (b"", 0, b"\n\t"),
    (b"", 0, b":"),
    (b" ", 0, b". "),
    (b"", 0, b"ed "),
    (b"", 20, b""),
    (b"", 18, b""),
    (b"", 6, b""),
    (b"", 0, b"("),
    (b"", 10, b", "),
    (b"", 8, b""),
    (b"", 0, b" at "),
    (b"", 0, b"ly "),
    (b" the ", 0, b" of "),
    (b"", 5, b""),
    (b"", 9, b""),
    (b" ", 10, b", "),
    (b"", 10, b'"'),
    (b".", 0, b"("),
    (b"", 11, b" "),
    (b"", 10, b'">'),
    (b"", 0, b'="'),
    (b" ", 0, b"."),
    (b".com/", 0, b""),
    (b" the ", 0, b" of the "),
    (b"", 10, b"'"),
    (b"", 0, b". This "),
    (b"", 0, b","),
    (b".", 0, b" "),
    (b"", 10, b"("),
    (b"", 10, b"."),
    (b"", 0, b" not "),
    (b" ", 0, b'="'),
    (b"", 0, b"er "),
    (b" ", 11, b" "),
    (b"", 0, b"al "),
    (b" ", 11, b""),
    (b"", 0, b"='"),
    (b"", 11, b'"'),
    (b"", 10, b". "),
    (b" ", 0, b"("),
    (b"", 0, b"ful "),
    (b" ", 10, b". "),
    (b"", 0, b"ive "),
    (b"", 0, b"less "),
    (b"", 11, b"'"),
    (b"", 0, b"est "),
    (b" ", 10, b"."),
    (b"", 11, b'">'),
    (b" ", 0, b"='"),
    (b"", 10, b","),
    (b"", 0, b"ize "),
    (b"", 11, b"."),
    (b"\xc2\xa0", 0, b""),
    (b" ", 0, b","),
    (b"", 10, b'="'),
    (b"", 11, b'="'),
    (b"", 0, b"ous "),
    (b"", 11, b", "),
    (b"", 10, b"='"),
    (b" ", 10, b","),
    (b" ", 11, b'="'),
    (b" ", 11, b", "),
    (b"", 11, b","),
    (b"", 11, b"("),
    (b"", 11, b". "),
    (b" ", 11, b"."),
    (b"", 11, b"='"),
    (b" ", 11, b". "),
    (b" ", 10, b'="'),
    (b" ", 11, b"='"),
    (b" ", 10, b"='"),
)


def brotli_decompress(data: bytes, *, limit: int) -> bytes:
    """The bytes a Brotli stream decodes to.

    Args:
        data: The whole stream.
        limit: The most bytes it may decode to.

    Returns:
        The decoded bytes.

    Raises:
        ValueError: For a stream RFC 7932 does not allow, one that ends early,
            one that decodes past ``limit``, one that names a large window,
            and one followed by more bytes.
        OSError: When the dictionary file cannot be read or its sha256 differs.
    """
    return _BrotliDecoder(data, limit).decode()


def _dictionary() -> bytes:
    """The static dictionary, read once and checked against its sha256.

    Raises:
        OSError: When the file cannot be read or its sha256 differs.
    """
    return _read_dictionary(str(UTILS_BROTLI_DICTIONARY_PATH))


@functools.lru_cache(maxsize=1)
def _read_dictionary(path: str) -> bytes:
    """The dictionary file's bytes once its sha256 matches."""
    with open(path, "rb") as stream:
        held = stream.read()
    if hashlib.sha256(held).hexdigest() != UTILS_BROTLI_DICTIONARY_SHA256:
        raise OSError(f"{path} is not the Brotli dictionary of RFC 7932")
    return held


def _transformed(word: bytes, transform: int) -> bytes:
    """A dictionary word with one of the RFC's transforms applied.

    Raises:
        ValueError: For a transform the RFC does not list.
    """
    if transform >= len(_TRANSFORMS):
        raise ValueError(f"Brotli dictionary transform {transform} is not listed")
    prefix, kind, suffix = _TRANSFORMS[transform]
    if kind <= _TRANSFORM_OMIT_LAST_MAX:
        word = word[: max(0, len(word) - kind)]
    elif kind > _TRANSFORM_OMIT_FIRST_BASE:
        word = word[kind - _TRANSFORM_OMIT_FIRST_BASE :]
    elif word:
        word = _uppercased(word, is_all=kind == _TRANSFORM_UPPERCASE_ALL)
    return prefix + word + suffix


def _uppercased(word: bytes, *, is_all: bool) -> bytes:
    """A word upper cased the RFC's way: the first character, or each one."""
    held = bytearray(word) + b"\0\0"
    index = 0
    while index < len(word):
        lead = held[index]
        if lead < 0xC0:
            if 0x61 <= lead <= 0x7A:
                held[index] ^= 0x20
            step = 1
        elif lead < 0xE0:
            held[index + 1] ^= 0x20
            step = 2
        else:
            held[index + 2] ^= 0x05
            step = 3
        if not is_all:
            break
        index += step
    return bytes(held[: len(word)])


def _code_table(lengths: list) -> tuple:
    """A prefix code's lookup table, from each symbol's code length.

    Returns:
        ``(mask, entries)``: the next bits of the stream under ``mask`` index
        ``entries``, each ``symbol << 5 | length``.
    """
    longest = max(lengths)
    size = 1 << longest
    entries = [0] * size
    counts = [0] * (longest + 1)
    for length in lengths:
        counts[length] += 1
    counts[0] = 0
    code = 0
    next_codes = [0] * (longest + 1)
    for length in range(1, longest + 1):
        code = (code + counts[length - 1]) << 1
        next_codes[length] = code
    for symbol, length in enumerate(lengths):
        if not length:
            continue
        code = next_codes[length]
        next_codes[length] += 1
        reversed_code = int(format(code, f"0{length}b")[::-1], 2)
        entries[reversed_code :: 1 << length] = [symbol << 5 | length] * (
            size >> length
        )
    return size - 1, entries


def _single_table(symbol: int) -> tuple:
    """The lookup table of a code with one symbol, which takes no bits."""
    return 0, [symbol << 5]


class _BrotliDecoder:
    """One stream's decode: the bit reader, the output and the distances."""

    def __init__(self, data: bytes, limit: int):
        """
        Args:
            data: The whole stream.
            limit: The most bytes it may decode to.
        """
        self._data = bytes(data)
        self._size = len(data)
        self._limit = limit
        self._position = 0
        self._bits = 0
        self._count = 0
        self._out = bytearray()
        self._distances = list(_INITIAL_DISTANCES)
        self._window = 0

    def decode(self) -> bytes:
        """The stream's bytes.

        Raises:
            ValueError: For a stream the RFC does not allow, or one past the limit.
        """
        self._window = (1 << self._window_bits()) - _WINDOW_SLACK
        is_last = False
        while not is_last:
            is_last = self._meta_block()
        if self._position * 8 - self._count > self._size * 8:
            raise ValueError("the Brotli stream ends early")
        if self._bits & ((1 << (self._count & 7)) - 1):
            raise ValueError("the Brotli stream's last byte is not padded with 0")
        self._align()
        if self._position * 8 - self._count < self._size * 8:
            raise ValueError("bytes follow the Brotli stream's last meta-block")
        return bytes(self._out)

    def _read(self, width: int) -> int:
        """The next ``width`` bits, at most 32."""
        if self._count < width:
            self._fill()
        value = self._bits & ((1 << width) - 1)
        self._bits >>= width
        self._count -= width
        return value

    def _fill(self) -> None:
        """Take the next 6 bytes into the bit buffer."""
        position = self._position
        self._bits |= (
            int.from_bytes(self._data[position : position + 6], "little") << self._count
        )
        self._position = position + 6
        self._count += 48
        if self._position > self._size + _READ_AHEAD_BYTES:
            raise ValueError("the Brotli stream ends early")

    def _symbol(self, table: tuple) -> int:
        """The next symbol of a prefix code."""
        if self._count < _MAX_CODE_LENGTH:
            self._fill()
        mask, entries = table
        entry = entries[self._bits & mask]
        length = entry & 31
        self._bits >>= length
        self._count -= length
        return entry >> 5

    def _align(self) -> None:
        """Drop the bits left in the current byte."""
        drop = self._count & 7
        self._bits >>= drop
        self._count -= drop

    def _bytes(self, size: int) -> bytes:
        """The next ``size`` bytes, from a byte boundary."""
        held = bytearray()
        while self._count and len(held) < size:
            held.append(self._read(8))
        rest = size - len(held)
        if rest:
            if self._position + rest > self._size:
                raise ValueError("the Brotli stream ends early")
            held += self._data[self._position : self._position + rest]
            self._position += rest
        return bytes(held)

    def _window_bits(self) -> int:
        """The stream header's window size in bits (section 9.1).

        Raises:
            ValueError: For a large window.
        """
        if not self._read(1):
            return 16
        value = self._read(3)
        if value:
            return 17 + value
        value = self._read(3)
        if value == 1:
            raise ValueError("the Brotli stream names a large window")
        return 8 + value if value else 17

    def _var_uint8(self) -> int:
        """A count of 0 to 255 in the RFC's variable length form."""
        if not self._read(1):
            return 0
        width = self._read(3)
        return (1 << width) + self._read(width) if width else 1

    def _meta_block(self) -> bool:
        """Decode one meta-block, returning whether it was the last.

        Raises:
            ValueError: For a meta-block the RFC does not allow.
        """
        is_last = bool(self._read(1))
        if is_last and self._read(1):
            return True
        nibbles = self._read(2)
        if nibbles == 3:
            self._skip_metadata()
            return is_last
        length = 0
        for index in range(nibbles + 4):
            nibble = self._read(4)
            if index == nibbles + 3 and index >= 4 and nibble == 0:
                raise ValueError("a Brotli meta-block length has a zero nibble")
            length |= nibble << (4 * index)
        length += 1
        if len(self._out) + length > self._limit:
            raise ValueError(f"the Brotli stream decodes past {self._limit} bytes")
        if not is_last and self._read(1):
            self._align()
            self._out += self._bytes(length)
            return False
        self._compressed(length)
        return is_last

    def _skip_metadata(self) -> None:
        """Skip a metadata meta-block.

        Raises:
            ValueError: For a set reserved bit or a length with a zero byte last.
        """
        if self._read(1):
            raise ValueError("a Brotli meta-block sets its reserved bit")
        width = self._read(2)
        skipped = 0
        for index in range(width):
            value = self._read(8)
            if index == width - 1 and width > 1 and value == 0:
                raise ValueError("a Brotli metadata length has a zero byte last")
            skipped |= value << (8 * index)
        if width:
            skipped += 1
        self._align()
        self._bytes(skipped)

    def _prefix_code(self, alphabet: int) -> tuple:
        """Read one prefix code over an alphabet of ``alphabet`` symbols.

        Raises:
            ValueError: For a code the RFC does not allow.
        """
        skip = self._read(2)
        if skip == 1:
            return self._simple_code(alphabet)
        code_lengths = [0] * 18
        space = 32
        used = 0
        for index in range(skip, 18):
            if self._count < 4:
                self._fill()
            peek = self._bits & 15
            width = _CODE_LENGTH_BITS[peek]
            self._bits >>= width
            self._count -= width
            value = _CODE_LENGTH_VALUES[peek]
            code_lengths[_CODE_LENGTH_ORDER[index]] = value
            if value:
                space -= 32 >> value
                used += 1
                if space <= 0:
                    break
        if used != 1 and space != 0:
            raise ValueError("a Brotli code length code is not complete")
        if used == 1:
            table = _single_table(next(i for i, v in enumerate(code_lengths) if v))
        else:
            table = _code_table(code_lengths)
        return _code_table(self._code_lengths(table, alphabet))

    def _simple_code(self, alphabet: int) -> tuple:
        """Read a simple prefix code of one to four symbols (section 3.4).

        Raises:
            ValueError: For a symbol outside the alphabet or named twice.
        """
        count = self._read(2) + 1
        width = (alphabet - 1).bit_length()
        symbols = [self._read(width) for _ in range(count)]
        if any(symbol >= alphabet for symbol in symbols):
            raise ValueError("a Brotli simple code names a symbol past its alphabet")
        if len(set(symbols)) != count:
            raise ValueError("a Brotli simple code names a symbol twice")
        if count == 1:
            return _single_table(symbols[0])
        widths = {2: (1, 1), 3: (1, 2, 2), 4: (2, 2, 2, 2)}[count]
        if count == 4 and self._read(1):
            widths = (1, 2, 3, 3)
        lengths = [0] * alphabet
        for symbol, length in zip(symbols, widths):
            lengths[symbol] = length
        return _code_table(lengths)

    def _code_lengths(self, table: tuple, alphabet: int) -> list:
        """Read each symbol's code length with the code length code (section 3.5).

        Raises:
            ValueError: For lengths that make no complete code, or a repeat past
                the alphabet.
        """
        lengths = [0] * alphabet
        symbol = 0
        last = _CODE_LENGTH_INITIAL
        repeat = 0
        repeated = 0
        space = 32768
        while symbol < alphabet and space > 0:
            value = self._symbol(table)
            if value < _REPEAT_LAST:
                repeat = 0
                lengths[symbol] = value
                symbol += 1
                if value:
                    last = value
                    space -= 32768 >> value
                continue
            width = 2 if value == _REPEAT_LAST else 3
            length = last if value == _REPEAT_LAST else 0
            if repeated != length:
                repeat = 0
                repeated = length
            before = repeat
            if repeat > 0:
                repeat = (repeat - 2) << width
            repeat += self._read(width) + 3
            added = repeat - before
            if symbol + added > alphabet:
                raise ValueError("a Brotli code length repeat runs past its alphabet")
            lengths[symbol : symbol + added] = [length] * added
            symbol += added
            if length:
                space -= added << (15 - length)
        if space != 0:
            raise ValueError("a Brotli prefix code is not complete")
        return lengths

    def _block_length(self, table: tuple) -> int:
        """Read one block count."""
        base, width = _BLOCK_LENGTHS[self._symbol(table)]
        return base + self._read(width)

    def _block_kind(self) -> list:
        """Read one category's block types, as ``[types, type code, count code,
        count, type, last type, type before it]``."""
        types = self._var_uint8() + 1
        if types < 2:
            return [1, None, None, 1 << 28, 0, 0, 1]
        type_code = self._prefix_code(types + 2)
        count_code = self._prefix_code(_BLOCK_COUNT_ALPHABET)
        return [types, type_code, count_code, self._block_length(count_code), 0, 0, 1]

    def _switch(self, kind: list) -> None:
        """Read a block switch and start the next block of one category."""
        types, type_code, count_code = kind[0], kind[1], kind[2]
        value = self._symbol(type_code)
        if value == 0:
            block_type = kind[6]
        elif value == 1:
            block_type = kind[5] + 1
        else:
            block_type = value - 2
        if block_type >= types:
            block_type -= types
        kind[6] = kind[5]
        kind[5] = block_type
        kind[4] = block_type
        kind[3] = self._block_length(count_code)

    def _context_map(self, size: int, trees: int) -> list:
        """Read a context map of ``size`` entries over ``trees`` codes (section 7.3).

        Raises:
            ValueError: For a run past the map, or a code outside ``trees``.
        """
        if trees < 2:
            return [0] * size
        run_codes = self._read(4) + 1 if self._read(1) else 0
        table = self._prefix_code(trees + run_codes)
        entries: list = []
        while len(entries) < size:
            value = self._symbol(table)
            if value == 0:
                entries.append(0)
            elif value <= run_codes:
                entries.extend([0] * ((1 << value) + self._read(value)))
            else:
                entries.append(value - run_codes)
        if len(entries) > size:
            raise ValueError("a Brotli context map runs past its size")
        if self._read(1):
            order = list(range(256))
            for index, value in enumerate(entries):
                moved = order[value]
                entries[index] = moved
                if value:
                    del order[value]
                    order.insert(0, moved)
        if any(value >= trees for value in entries):
            raise ValueError("a Brotli context map names a code it does not hold")
        return entries

    def _compressed(self, length: int) -> None:
        """Decode one compressed meta-block of ``length`` bytes (section 9.2).

        The loop keeps the bit reader's state in locals and stores it back
        before each block switch.

        Raises:
            ValueError: For a header, a command or a distance the RFC does not
                allow.
        """
        literal_kind = self._block_kind()
        command_kind = self._block_kind()
        distance_kind = self._block_kind()
        postfix = self._read(2)
        direct = self._read(4) << postfix
        modes = [self._read(2) for _ in range(literal_kind[0])]
        literal_trees = self._var_uint8() + 1
        literal_map = self._context_map(64 * literal_kind[0], literal_trees)
        distance_trees = self._var_uint8() + 1
        distance_map = self._context_map(4 * distance_kind[0], distance_trees)
        literal_codes = [
            self._prefix_code(_LITERAL_ALPHABET) for _ in range(literal_trees)
        ]
        command_codes = [
            self._prefix_code(_COMMAND_ALPHABET) for _ in range(command_kind[0])
        ]
        distance_alphabet = _SHORT_DISTANCE_CODES + direct + (48 << postfix)
        distance_codes = [
            self._prefix_code(distance_alphabet) for _ in range(distance_trees)
        ]
        postfix_mask = (1 << postfix) - 1
        direct_end = _SHORT_DISTANCE_CODES + direct
        window = self._window
        out = self._out
        distances = self._distances
        data = self._data
        bits, held, position = self._bits, self._count, self._position
        command_mask, command_entries = command_codes[command_kind[4]]
        last_lookup, second_lookup = _CONTEXT_LOOKUPS[modes[literal_kind[4]]]
        literal_base = 64 * literal_kind[4]
        remaining = length
        while remaining > 0:
            if command_kind[3] == 0:
                self._bits, self._count, self._position = bits, held, position
                self._switch(command_kind)
                bits, held, position = self._bits, self._count, self._position
                command_mask, command_entries = command_codes[command_kind[4]]
            command_kind[3] -= 1
            if held < 63:
                bits |= int.from_bytes(data[position : position + 8], "little") << held
                position += 8
                held += 64
            entry = command_entries[bits & command_mask]
            width = entry & 31
            bits >>= width
            held -= width
            insert, insert_width, copy, copy_width, is_implicit = _COMMANDS[entry >> 5]
            if insert_width:
                insert += bits & ((1 << insert_width) - 1)
                bits >>= insert_width
                held -= insert_width
            if copy_width:
                if held < copy_width:
                    bits |= (
                        int.from_bytes(data[position : position + 8], "little") << held
                    )
                    position += 8
                    held += 64
                copy += bits & ((1 << copy_width) - 1)
                bits >>= copy_width
                held -= copy_width
            if insert > remaining:
                raise ValueError("a Brotli insert runs past its meta-block")
            if insert:
                last = out[-1] if out else 0
                second = out[-2] if len(out) > 1 else 0
                for _ in range(insert):
                    if literal_kind[3] == 0:
                        self._bits, self._count, self._position = bits, held, position
                        self._switch(literal_kind)
                        bits, held, position = self._bits, self._count, self._position
                        last_lookup, second_lookup = _CONTEXT_LOOKUPS[
                            modes[literal_kind[4]]
                        ]
                        literal_base = 64 * literal_kind[4]
                    literal_kind[3] -= 1
                    mask, entries = literal_codes[
                        literal_map[
                            literal_base | last_lookup[last] | second_lookup[second]
                        ]
                    ]
                    if held < _MAX_CODE_LENGTH:
                        bits |= (
                            int.from_bytes(data[position : position + 8], "little")
                            << held
                        )
                        position += 8
                        held += 64
                    entry = entries[bits & mask]
                    width = entry & 31
                    bits >>= width
                    held -= width
                    second = last
                    last = entry >> 5
                    out.append(last)
                remaining -= insert
                if remaining == 0:
                    break
            if is_implicit:
                code = 0
            else:
                if distance_kind[3] == 0:
                    self._bits, self._count, self._position = bits, held, position
                    self._switch(distance_kind)
                    bits, held, position = self._bits, self._count, self._position
                distance_kind[3] -= 1
                mask, entries = distance_codes[
                    distance_map[4 * distance_kind[4] + (3 if copy > 4 else copy - 2)]
                ]
                if held < 39:
                    bits |= (
                        int.from_bytes(data[position : position + 8], "little") << held
                    )
                    position += 8
                    held += 64
                entry = entries[bits & mask]
                width = entry & 31
                bits >>= width
                held -= width
                code = entry >> 5
            if code < _SHORT_DISTANCE_CODES:
                distance = (
                    distances[-1 - _SHORT_DISTANCE_INDEX[code]]
                    + _SHORT_DISTANCE_OFFSET[code]
                )
                if distance <= 0:
                    raise ValueError("a Brotli distance is not positive")
            elif code < direct_end:
                distance = code - _SHORT_DISTANCE_CODES + 1
            else:
                rest = code - direct_end
                width = 1 + (rest >> (postfix + 1))
                offset = ((2 + ((rest >> postfix) & 1)) << width) - 4
                distance = (
                    ((offset + (bits & ((1 << width) - 1))) << postfix)
                    + (rest & postfix_mask)
                    + direct_end
                    - _SHORT_DISTANCE_CODES
                    + 1
                )
                bits >>= width
                held -= width
            size = len(out)
            reach = size if size < window else window
            if distance > reach:
                word = self._word(distance - reach - 1, copy)
                out += word
                remaining -= len(word)
            else:
                if code:
                    del distances[0]
                    distances.append(distance)
                start = size - distance
                if distance >= copy:
                    out += out[start : start + copy]
                else:
                    out += (out[start:] * (copy // distance + 1))[:copy]
                remaining -= copy
            if remaining < 0:
                raise ValueError("a Brotli copy runs past its meta-block")
        self._bits, self._count, self._position = bits, held, position
        if position > self._size + _READ_AHEAD_BYTES:
            raise ValueError("the Brotli stream ends early")

    def _word(self, word_id: int, length: int) -> bytes:
        """A static dictionary reference's bytes (section 8).

        Raises:
            ValueError: For a length no word has, or a transform not listed.
        """
        if not _DICTIONARY_MIN_LENGTH <= length <= _DICTIONARY_MAX_LENGTH:
            raise ValueError(f"no Brotli dictionary word is {length} bytes long")
        width = _DICTIONARY_INDEX_BITS[length]
        start = _DICTIONARY_OFFSETS[length] + (word_id & ((1 << width) - 1)) * length
        return _transformed(_dictionary()[start : start + length], word_id >> width)
