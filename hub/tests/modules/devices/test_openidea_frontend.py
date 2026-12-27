"""The recipe ``openidea_frontend``: the front end read out of OpenIDEA's deb.

The real program is 263 MB at 0.1.54 and 403 MB at 0.1.63, so the test
builds a small x86-64 PIE program that lays its table out the way Tauri's
does: four words per entry, each address a relative relocation. Its files are
real assets of 0.1.54 and of 0.1.63, the Brotli bytes as the programs store
them, under ``golden/openidea/<version>/``; ``assets.json`` names each one's
path and the sha256 the ``brotli`` package decoded it to.
"""

import gzip
import hashlib
import io
import json
import struct
import tarfile
import threading
from pathlib import Path

import pytest

from neutrino_hub.modules.devices.openidea_frontend import (
    front_end_entries,
    make_openidea_frontend,
)

GOLDEN = Path(__file__).parent / "golden" / "openidea"
VERSIONS = ("0.1.54", "0.1.63")
BASE = 0x10000
ELF_HEADER = struct.Struct("<16sHHIQQQIHHHHHH")
PROGRAM_HEADER = struct.Struct("<IIQQQQQQ")
SECTION_HEADER = struct.Struct("<IIQQQQIIQQ")
RELA = struct.Struct("<QQq")
RELATIVE = 8


def golden_assets(version: str) -> list:
    """The version's assets as ``(path, Brotli bytes, sha256 of the file)``."""
    held = json.loads((GOLDEN / version / "assets.json").read_text())
    return [
        (
            "/" + row["path"],
            (GOLDEN / version / row["file"]).read_bytes(),
            row["sha256"],
        )
        for row in held["assets"]
    ]


def build_program(tables: list, *, machine: int = 62) -> bytes:
    """A PIE program holding each table, a list of ``(path, data)``.

    Every pointer word is left 0, and a relative relocation names its
    address. One load segment maps the whole file at ``BASE``.
    """
    body = bytearray()
    relocations = []
    start = ELF_HEADER.size + PROGRAM_HEADER.size
    for entries in tables:
        places = []
        for path, data in entries:
            path_at = start + len(body)
            body += path.encode("ascii")
            data_at = start + len(body)
            body += data
            places.append((path_at, len(path), data_at, len(data)))
        body += bytes(-len(body) % 8)
        for path_at, path_size, data_at, data_size in places:
            slot = start + len(body)
            relocations.append((BASE + slot, BASE + path_at))
            relocations.append((BASE + slot + 16, BASE + data_at))
            body += struct.pack("<QQQQ", 0, path_size, 0, data_size)
    rela_at = start + len(body)
    for place, address in relocations:
        body += RELA.pack(place, RELATIVE, address)
    rela_size = len(relocations) * RELA.size
    sections_at = start + len(body)
    size = sections_at + 2 * SECTION_HEADER.size
    ident = b"\x7fELF\x02\x01\x01" + bytes(9)
    header = ELF_HEADER.pack(
        ident, 3, machine, 1, 0, ELF_HEADER.size, sections_at, 0, 64, 56, 1, 64, 2, 0
    )
    segment = PROGRAM_HEADER.pack(1, 5, 0, BASE, BASE, size, size, 0x1000)
    sections = bytes(SECTION_HEADER.size) + SECTION_HEADER.pack(
        0, 4, 2, BASE + rela_at, rela_at, rela_size, 0, 0, 8, RELA.size
    )
    return header + segment + bytes(body) + sections


def build_deb(program: "bytes | None", tmp_path: Path) -> Path:
    """A deb whose ``data.tar.gz`` holds the program as ``./usr/bin/openidea``."""
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as archive:
        docs = tarfile.TarInfo("./usr/share/doc/openidea/copyright")
        docs.size = 4
        archive.addfile(docs, io.BytesIO(b"text"))
        if program is not None:
            member = tarfile.TarInfo("./usr/bin/openidea")
            member.size = len(program)
            member.mode = 0o755
            archive.addfile(member, io.BytesIO(program))
    deb = bytearray(b"!<arch>\n")
    for name, content in (
        ("debian-binary", b"2.0\n"),
        ("control.tar.gz", gzip.compress(b"control")),
        ("data.tar.gz", data.getvalue()),
    ):
        deb += f"{name:<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(content):<10}`\n".encode()
        deb += content + bytes(len(content) & 1)
    path = tmp_path / "OpenIDEA_amd64.deb"
    path.write_bytes(bytes(deb))
    return path


def made_files(target: Path) -> dict:
    """The tarball's members by name: a file's sha256 and mode, a folder's mode."""
    held = {}
    with tarfile.open(target, "r:gz") as archive:
        for member in archive:
            assert member.mtime == 0 and member.uid == 0 and member.gid == 0
            if member.isdir():
                held[member.name] = ("folder", member.mode)
            else:
                data = archive.extractfile(member).read()
                held[member.name] = (hashlib.sha256(data).hexdigest(), member.mode)
    return held


@pytest.mark.parametrize("version", VERSIONS)
def test_each_real_asset_is_decoded_to_the_reference_bytes_under_dist(
    version, tmp_path
):
    assets = golden_assets(version)
    deb = build_deb(
        build_program([[(path, data) for path, data, _ in assets]]), tmp_path
    )
    target = tmp_path / "made.tar.gz"

    count = make_openidea_frontend(deb, target)

    held = made_files(target)
    assert count == len(assets)
    for path, _, sha256 in assets:
        assert held[f"dist{path}"] == (sha256, 0o644)
    assert held["dist"] == ("folder", 0o755)
    assert held["dist/assets"] == ("folder", 0o755)
    with tarfile.open(target, "r:gz") as archive:
        names = [member.name for member in archive if member.isfile()]
    assert names == sorted(names)
    assert not list(tmp_path.glob("*.program"))


def test_the_longest_run_holding_index_html_is_the_table(tmp_path):
    """A shorter run with its own ``/index.html`` and a lone entry are left out."""
    assets = golden_assets("0.1.63")
    table = [(path, data) for path, data, _ in assets]
    decoy = [("/index.html", assets[1][1]), ("/other.js", assets[1][1])]
    program = build_program([decoy, table, [("/lone.css", assets[1][1])]])

    entries = front_end_entries(program)

    assert [path for path, _, _ in entries] == sorted(path[1:] for path, _ in table)


def test_a_deb_without_the_program_is_refused(tmp_path):
    with pytest.raises(ValueError, match="usr/bin/openidea"):
        make_openidea_frontend(build_deb(None, tmp_path), tmp_path / "made.tar.gz")
    assert not list(tmp_path.glob("made.tar.gz*"))


def test_a_file_that_is_no_deb_is_refused(tmp_path):
    source = tmp_path / "page.deb"
    source.write_bytes(b"<html>not found</html>")

    with pytest.raises(ValueError, match="no deb"):
        make_openidea_frontend(source, tmp_path / "made.tar.gz")


def test_a_deb_member_of_negative_size_is_refused(tmp_path):
    """A seek back by the size would read the same header again and again."""
    header = (
        b"debian-binary/".ljust(16)
        + b"0".ljust(12)
        + b"0".ljust(6)
        + b"0".ljust(6)
        + b"100644".ljust(8)
        + b"-60".ljust(10)
        + b"`\n"
    )
    source = tmp_path / "loop.deb"
    source.write_bytes(b"!<arch>\n" + header)
    raised: list = []

    def make():
        try:
            make_openidea_frontend(source, tmp_path / "made.tar.gz")
        except ValueError as error:
            raised.append(error)

    worker = threading.Thread(target=make, daemon=True)
    worker.start()
    worker.join(5)

    assert not worker.is_alive()
    assert "size" in str(raised[0])


def test_a_program_of_another_machine_is_refused():
    with pytest.raises(ValueError, match="x86-64"):
        front_end_entries(build_program([], machine=183))


def test_a_program_with_no_index_html_is_refused():
    program = build_program([[("/app.js", b"\x0b\x00\x80hi\x03")]])

    with pytest.raises(ValueError, match="index.html"):
        front_end_entries(program)


@pytest.mark.parametrize("path", ["/../escape.js", "/assets//double.js", "/./x.js"])
def test_a_path_outside_the_tree_is_refused(path):
    program = build_program([[("/index.html", b"\x01"), (path, b"\x01")]])

    with pytest.raises(ValueError, match="names"):
        front_end_entries(program)


def test_bytes_that_are_no_brotli_are_refused(tmp_path):
    deb = build_deb(build_program([[("/index.html", b"\xff\xff\xff\xff")]]), tmp_path)

    with pytest.raises(ValueError, match="/index.html does not decode"):
        make_openidea_frontend(deb, tmp_path / "made.tar.gz")
