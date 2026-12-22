"""The cc-switch-headless archives the release builds, as the packages take
them, with the builds stood in for by archives written here.

What is asserted is what the packages read under ``dist/cc_switch_headless/``:
the binary of one target unpacked and runnable, a missing target refused by
the command that builds it, two versions refused, the hub's stamp of the
version and every archive's digest, a release missing a target refused, the
release files told apart, and the recipe itself.
"""

import hashlib
import io
import stat
import tarfile
import zipfile

import pytest

from shared import cc_switch_assets
from shared.constants import (
    PACKAGING_CC_SWITCH_ASSETS,
    PACKAGING_CC_SWITCH_UPSTREAM_VERSION,
)

# The version the stand-in archives are built as.
VERSION = f"{PACKAGING_CC_SWITCH_UPSTREAM_VERSION}-1a2b3c4d"
# Every distinct archive ending a release holds.
ASSETS = sorted(set(PACKAGING_CC_SWITCH_ASSETS.values()))


def write_archive(directory, asset, *, version=VERSION):
    """One stand-in archive holding the binary named for its system."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"cc-switch-headless-v{version}-{asset}"
    binary = f"binary for {asset}".encode()
    if asset.endswith(".zip"):
        with zipfile.ZipFile(path, "w") as opened:
            opened.writestr("cc-switch-headless.exe", binary)
            opened.writestr("LICENSE.txt", b"MIT")
        return path
    member = tarfile.TarInfo("cc-switch-headless")
    member.size = len(binary)
    with tarfile.open(path, "w:gz") as opened:
        opened.addfile(member, io.BytesIO(binary))
    return path


@pytest.fixture
def built(tmp_path):
    """A directory holding every target's archive, as the release jobs leave it."""
    directory = tmp_path / "dist" / "cc_switch_headless"
    for asset in ASSETS:
        write_archive(directory, asset)
    return directory


@pytest.mark.parametrize(
    "os_name, machine",
    sorted(PACKAGING_CC_SWITCH_ASSETS),
)
def test_a_package_unpacks_its_own_target_s_binary(tmp_path, built, os_name, machine):
    target = tmp_path / "bin" / cc_switch_assets.binary_name(os_name)

    staged = cc_switch_assets.stage(target, os_name, machine, built)

    asset = PACKAGING_CC_SWITCH_ASSETS[(os_name, machine)]
    assert staged == target
    assert target.read_bytes() == f"binary for {asset}".encode()
    assert stat.S_IMODE(target.stat().st_mode) == 0o755


def test_a_target_the_release_did_not_build_names_the_command_that_builds_it(
    tmp_path,
):
    directory = tmp_path / "cc_switch_headless"
    write_archive(directory, "linux-amd64.tar.gz")

    with pytest.raises(SystemExit) as refused:
        cc_switch_assets.stage(tmp_path / "x", "linux", "aarch64", directory)

    assert "build_cc_switch_headless.py --target linux-arm64" in str(refused.value)


def test_a_machine_no_target_serves_is_refused(tmp_path, built):
    with pytest.raises(SystemExit) as refused:
        cc_switch_assets.stage(tmp_path / "x", "linux", "riscv64", built)

    assert "no cc-switch-headless is built for linux riscv64" in str(refused.value)


def test_two_versions_in_one_directory_are_refused(built):
    write_archive(built, "linux-amd64.tar.gz", version=f"{VERSION[:-8]}ffffffff")

    with pytest.raises(SystemExit) as refused:
        cc_switch_assets.built_archives(built)

    assert "keep one build" in str(refused.value)


def test_the_hub_stamp_names_the_version_and_every_archive_s_digest(built):
    stamp = cc_switch_assets.hub_stamp(built)

    assert stamp["version"] == VERSION
    assert sorted(stamp["digests"]) == sorted(
        f"cc-switch-headless-v{VERSION}-{asset}" for asset in ASSETS
    )
    for name, digest in stamp["digests"].items():
        assert (
            digest
            == "sha256:" + hashlib.sha256((built / name).read_bytes()).hexdigest()
        )


def test_no_archive_is_no_stamp(tmp_path):
    assert cc_switch_assets.hub_stamp(tmp_path / "missing") == {}
    assert cc_switch_assets.hub_stamp(tmp_path) == {}


def test_a_file_of_another_name_is_no_archive(built):
    (built / "notes.txt").write_text("x")
    (built / f"cc-switch-headless-v{VERSION}-linux-riscv64.tar.gz").write_text("x")

    _version, archives = cc_switch_assets.built_archives(built)

    assert sorted(archives) == ASSETS


def test_a_release_holding_every_target_passes():
    cc_switch_assets.require_every_target(
        [f"cc-switch-headless-v{VERSION}-{asset}" for asset in ASSETS]
        + ["SHA256SUMS", "latest.json"]
    )


def test_a_release_missing_a_target_is_refused():
    names = [f"cc-switch-headless-v{VERSION}-{asset}" for asset in ASSETS]
    names.remove(f"cc-switch-headless-v{VERSION}-windows-arm64.zip")

    with pytest.raises(SystemExit) as refused:
        cc_switch_assets.require_every_target(names)

    assert "holds no cc-switch-headless windows-arm64.zip" in str(refused.value)


def test_the_release_files_are_the_archives_of_the_pinned_upstream_version():
    assert cc_switch_assets.is_release_file(
        f"cc-switch-headless-v{VERSION}-linux-amd64.tar.gz"
    )
    assert not cc_switch_assets.is_release_file(
        "cc-switch-headless-v0.0.1-1a2b3c4d-linux-amd64.tar.gz"
    )
    assert not cc_switch_assets.is_release_file(
        f"cc-switch-headless-v{VERSION}-LICENSE.txt"
    )


def test_the_recipe_covers_the_driver_and_the_build_script_whatever_line_ends(
    monkeypatch, tmp_path
):
    source = tmp_path / "third_party" / "cc_switch_headless"
    (source / "link").mkdir(parents=True)
    script = tmp_path / "packaging" / "build" / "build_cc_switch_headless.py"
    script.parent.mkdir(parents=True)
    (source / "headless.rs").write_bytes(b"fn a() {}\n")
    (source / "link" / "musl_linker.sh").write_bytes(b'cc "$@"\n')
    script.write_bytes(b"print()\n")
    monkeypatch.setattr(cc_switch_assets, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(cc_switch_assets, "CC_SWITCH_RECIPE_DIR", source)
    monkeypatch.setattr(cc_switch_assets, "CC_SWITCH_RECIPE_SCRIPT", script)

    first = cc_switch_assets.recipe()
    (source / "headless.rs").write_bytes(b"fn a() {}\r\n")
    crlf = cc_switch_assets.recipe()
    script.write_bytes(b"print(1)\n")
    changed = cc_switch_assets.recipe()

    assert len(first) == 8 and int(first, 16) >= 0
    assert crlf == first
    assert changed != first


def test_the_binary_is_cc_switch_headless_on_every_system():
    assert cc_switch_assets.binary_name("linux") == "cc-switch-headless"
    assert cc_switch_assets.binary_name("darwin") == "cc-switch-headless"
    assert cc_switch_assets.binary_name("windows") == "cc-switch-headless.exe"
