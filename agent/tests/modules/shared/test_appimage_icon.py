"""The icon an AppImage carries, read out of its squashfs image.

What these pin: the image is found after the ELF section headers of a
64-bit and a 32-bit head; ``.DirIcon`` is read whole through a link to a
file three directories down, its first block compressed, its second stored
whole and its tail in a fragment, from a gzip image and from a zstd image;
a ``.DirIcon`` that is the file itself is read as an SVG; and a link that
leaves the image by ``..`` or an absolute path, a ``.DirIcon`` that is no
picture, an image with no ``.DirIcon``, a file with no image and a
compression the reader does not decode are refused; so are a block size
squashfs does not make, an image cut short, a metadata read past its limit
and a zstd block that unpacks past its size, each a ``ValueError``. The images under
``appimage_images/`` were made by mksquashfs 4.5 with 4096-byte blocks from
trees whose picture is ``PICTURE`` below.
"""

import hashlib
import shutil
import struct
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from neutrino_agent.modules.shared import appimage_icon
from neutrino_agent.modules.shared.appimage_icon import read_appimage_icon

IMAGES = Path(__file__).parent / "appimage_images"
# The sha256 of the 10,000-byte picture the trees hold: a PNG's first bytes,
# "neutrino" 512 times, then bytes drawn from random.Random(7).
PICTURE_SHA256 = (
    "1ae26cb6649b7b84e51d4232323e5f128b7bb0e011b887a379e3e40d6e9c8bd1"  # scan: allow
)
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"/>\n'
needs_zstd = pytest.mark.skipif(
    shutil.which("zstd") is None, reason="the system's zstd is not installed"
)


def elf_head(*, is_64: bool = True) -> bytes:
    """An ELF head whose section headers end at its last byte."""
    if is_64:
        head = bytearray(128)
        head[:6] = b"\x7fELF\x02\x01"
        struct.pack_into("<Q", head, 0x28, 64)
        struct.pack_into("<HH", head, 0x3A, 64, 1)
    else:
        head = bytearray(92)
        head[:6] = b"\x7fELF\x01\x01"
        struct.pack_into("<I", head, 0x20, 52)
        struct.pack_into("<HH", head, 0x2E, 40, 1)
    return bytes(head)


def appimage(tmp_path, image: str, *, is_64: bool = True) -> str:
    path = tmp_path / "App.AppImage"
    path.write_bytes(elf_head(is_64=is_64) + (IMAGES / image).read_bytes())
    return str(path)


@pytest.mark.parametrize("is_64", [True, False])
def test_a_linked_icon_is_read_whole_from_a_gzip_image(tmp_path, is_64):
    data, extension = read_appimage_icon(
        appimage(tmp_path, "nested_link_gzip.squashfs", is_64=is_64)
    )

    assert extension == ".png"
    assert hashlib.sha256(data).hexdigest() == PICTURE_SHA256


@needs_zstd
def test_a_linked_icon_is_read_whole_from_a_zstd_image(tmp_path):
    data, extension = read_appimage_icon(
        appimage(tmp_path, "nested_link_zstd.squashfs")
    )

    assert extension == ".png"
    assert hashlib.sha256(data).hexdigest() == PICTURE_SHA256


@needs_zstd
def test_an_icon_that_is_the_file_itself_is_read_as_an_svg(tmp_path):
    assert read_appimage_icon(appimage(tmp_path, "plain_svg_zstd.squashfs")) == (
        SVG,
        ".svg",
    )


@pytest.mark.parametrize(
    "image",
    [
        "outside_link_gzip.squashfs",
        "absolute_link_gzip.squashfs",
        "not_an_image_gzip.squashfs",
        "no_icon_gzip.squashfs",
    ],
)
def test_an_icon_that_leaves_the_image_is_no_picture_or_is_missing_is_refused(
    tmp_path, image
):
    with pytest.raises(ValueError):
        read_appimage_icon(appimage(tmp_path, image))


def test_a_file_with_no_image_is_refused(tmp_path):
    plain = tmp_path / "App.AppImage"
    plain.write_bytes(elf_head() + b"\x00" * 64)
    with pytest.raises(ValueError):
        read_appimage_icon(str(plain))
    plain.write_bytes(b"#!/bin/sh\n")
    with pytest.raises(ValueError):
        read_appimage_icon(str(plain))


def test_a_compression_the_reader_does_not_decode_is_refused(tmp_path):
    image = bytearray((IMAGES / "no_icon_gzip.squashfs").read_bytes())
    struct.pack_into("<H", image, 20, 4)
    path = tmp_path / "App.AppImage"
    path.write_bytes(elf_head() + bytes(image))

    with pytest.raises(ValueError):
        read_appimage_icon(str(path))


@needs_zstd
def test_a_zstd_that_fails_is_an_os_error(tmp_path, monkeypatch):
    monkeypatch.setattr(appimage_icon, "ZSTD_COMMAND", ("false",))

    with pytest.raises(OSError):
        read_appimage_icon(appimage(tmp_path, "plain_svg_zstd.squashfs"))


@pytest.mark.parametrize("block_bytes", [0, 1, 4095, 6000, 1 << 21, 0xFFFFFFFF])
def test_a_block_size_squashfs_does_not_make_is_refused(tmp_path, block_bytes):
    image = bytearray((IMAGES / "nested_link_gzip.squashfs").read_bytes())
    struct.pack_into("<I", image, 12, block_bytes)
    path = tmp_path / "App.AppImage"
    path.write_bytes(elf_head() + bytes(image))

    with pytest.raises(ValueError):
        read_appimage_icon(str(path))


@pytest.mark.parametrize("cut", [100, 400, 1000])
def test_an_image_cut_short_is_a_value_error(tmp_path, cut):
    image = (IMAGES / "nested_link_gzip.squashfs").read_bytes()
    path = tmp_path / "App.AppImage"
    path.write_bytes(elf_head() + image[:cut])

    with pytest.raises(ValueError):
        read_appimage_icon(str(path))


def test_a_metadata_read_past_its_limit_is_refused(tmp_path):
    image = SimpleNamespace(_offset=0)

    with pytest.raises(ValueError):
        appimage_icon.SquashfsImage._metadata(
            image, 0, 0, appimage_icon.METADATA_LIMIT_BYTES + 1
        )


@needs_zstd
def test_a_zstd_block_that_unpacks_past_its_size_is_refused():
    """A small block that unpacks to far more than any block holds."""
    bomb = subprocess.run(
        ["zstd", "-19", "-c", "-q"],
        input=bytes(64 << 20),
        capture_output=True,
        check=True,
    ).stdout

    with pytest.raises(ValueError):
        appimage_icon._unzstd(bomb, 4096)
    assert (
        appimage_icon._unzstd(
            subprocess.run(
                ["zstd", "-c", "-q"], input=b"x" * 4096, capture_output=True, check=True
            ).stdout,
            4096,
        )
        == b"x" * 4096
    )


def test_a_metadata_block_of_no_bytes_is_refused(tmp_path):
    """A header of size 0 would cost one unpack per two bytes to the image's end."""
    image = bytearray((IMAGES / "nested_link_gzip.squashfs").read_bytes())
    (inode_table,) = struct.unpack_from("<Q", image, 64)
    struct.pack_into("<H", image, inode_table, 0)
    path = tmp_path / "App.AppImage"
    path.write_bytes(elf_head() + bytes(image))

    with pytest.raises(ValueError, match="no bytes"):
        read_appimage_icon(str(path))
