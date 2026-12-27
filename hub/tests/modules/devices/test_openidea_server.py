"""The recipe ``openidea_server``: OpenIDEA's server program out of its gzip file.

What these pin: the program lands as ``dist/openidea-server``, executable,
owned by root with time 0, ``.exe`` added for a Windows file; the same file
makes the same tree; a file that is no gzip stream, or one cut short, is
refused as ValueError and leaves no scratch file.
"""

import gzip
import tarfile

import pytest

from neutrino_hub.utils.git_tree import tar_gz_tree_hex
from neutrino_hub.modules.devices.openidea_server import make_openidea_server

PROGRAM = b"\x7fELF" + bytes(range(256)) * 64


def packed(tmp_path, name: str, data: bytes = PROGRAM):
    path = tmp_path / name
    path.write_bytes(gzip.compress(data))
    return path


@pytest.mark.parametrize(
    "name, member",
    [
        ("openidea-server-linux-x86_64.gz", "dist/openidea-server"),
        ("openidea-server-macos-aarch64.gz", "dist/openidea-server"),
        ("openidea-server-windows-x86_64.gz", "dist/openidea-server.exe"),
    ],
)
def test_the_program_lands_under_dist_executable_with_time_0(tmp_path, name, member):
    target = tmp_path / "made.tar.gz"

    count = make_openidea_server(packed(tmp_path, name), target)

    with tarfile.open(target) as archive:
        members = archive.getmembers()
        assert [item.name for item in members] == ["dist", member]
        program = members[1]
        assert archive.extractfile(program).read() == PROGRAM
    assert count == 1
    assert (program.mode, program.mtime, program.uid) == (0o755, 0, 0)
    assert sorted(path.name for path in tmp_path.iterdir()) == ["made.tar.gz", name]


def test_the_same_file_makes_the_same_tree(tmp_path):
    source = packed(tmp_path, "openidea-server-linux-x86_64.gz")
    first, second = tmp_path / "one.tar.gz", tmp_path / "two.tar.gz"

    make_openidea_server(source, first)
    make_openidea_server(source, second)

    assert tar_gz_tree_hex(first) == tar_gz_tree_hex(second)


def test_a_file_that_is_no_gzip_is_refused(tmp_path):
    source = tmp_path / "openidea-server-linux-x86_64.gz"
    source.write_bytes(b"not gzip at all")
    target = tmp_path / "made.tar.gz"

    with pytest.raises(ValueError):
        make_openidea_server(source, target)

    assert not (tmp_path / "made.tar.gz.program").exists()


def test_a_file_cut_short_is_refused(tmp_path):
    whole = gzip.compress(PROGRAM)
    source = tmp_path / "openidea-server-linux-x86_64.gz"
    source.write_bytes(whole[: len(whole) // 2])

    with pytest.raises(ValueError):
        make_openidea_server(source, tmp_path / "made.tar.gz")
