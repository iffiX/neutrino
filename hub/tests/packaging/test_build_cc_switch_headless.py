"""The build of cc-switch-headless, with nothing compiled.

What is asserted: the changes made to a stand-in checkout of the desktop
cc-switch, each upstream text a change needs refused by name when it is
gone; the checks a built binary passes or fails, on stand-in ELF and PE
files; the archive with the binary and its licence at its top, where the
client's and the hub's container builds take it.
"""

import struct
import tarfile
import zipfile

import pytest

import build_cc_switch_headless as build
import build_client_desktop
import build_hub

# Every device directory site the stand-in checkout holds: the fewest the
# build takes.
SITES = build.HEADLESS_DEVICE_DIR_SITES


def checkout(root, *, sites=SITES):
    """A stand-in checkout holding each upstream text the changes look for."""
    src = root / "src-tauri" / "src"
    (src / "deeplink").mkdir(parents=True)
    (src / "services").mkdir()
    (src / "lib.rs").write_text("mod config;\n")
    (src / "deeplink" / "provider.rs").write_text(
        "pub(crate) fn build_provider_from_request(\n"
    )
    (src / "deeplink" / "mod.rs").write_text("mod provider;\n")
    (src / "app_store.rs").write_text(
        "pub fn get_app_config_dir_override() -> Option<PathBuf> {\n" "    None\n}\n"
    )
    (src / "config.rs").write_text("pub fn get_home_dir() -> PathBuf { todo!() }\n")
    for index in range(sites):
        (src / "services" / f"site_{index}.rs").write_text(
            'let dir = crate::config::get_home_dir()\n    .join(".cc-switch");\n'
        )
    (root / "src-tauri" / "Cargo.toml").write_text(
        '[package]\nname = "cc-switch"\n\n[[bin]]\nname = "cc-switch"\n'
    )
    (root / "rust-toolchain.toml").write_text('[toolchain]\nchannel = "1.95"\n')
    return root


def test_the_changes_put_the_driver_into_the_crate(tmp_path):
    tree = checkout(tmp_path)

    build.apply_headless(tree, is_musl=False)

    src = tree / "src-tauri" / "src"
    assert (src / "headless.rs").read_bytes() == (
        build.HEADLESS_SOURCE_DIR / "headless.rs"
    ).read_bytes()
    assert (src / "headless" / "tests.rs").read_bytes() == (
        build.HEADLESS_SOURCE_DIR / "headless_tests.rs"
    ).read_bytes()
    assert (src / "bin" / "cc-switch-headless.rs").is_file()
    assert (src / "lib.rs").read_text().endswith("pub mod headless;\n")
    assert build.HEADLESS_BUILDER_EXPORT in (src / "deeplink" / "mod.rs").read_text()
    assert "CC_SWITCH_CONFIG_DIR" in (src / "app_store.rs").read_text()
    assert "pub(crate) fn device_dir()" in (src / "config.rs").read_text()
    for index in range(SITES):
        text = (src / "services" / f"site_{index}.rs").read_text()
        assert "crate::config::device_dir()" in text
        assert ".cc-switch" not in text
    cargo = (tree / "src-tauri" / "Cargo.toml").read_text()
    assert cargo.index('name = "cc-switch-headless"') < cargo.index(
        '[[bin]]\nname = "cc-switch"\n'
    )
    assert "vendored" not in cargo
    assert (tree / "dist" / "index.html").is_file()


def test_a_musl_build_takes_openssl_from_source(tmp_path):
    tree = checkout(tmp_path)

    build.apply_headless(tree, is_musl=True)

    assert 'features = ["vendored"]' in (tree / "src-tauri" / "Cargo.toml").read_text()


def test_the_changes_made_twice_change_nothing_more(tmp_path):
    tree = checkout(tmp_path)
    build.apply_headless(tree, is_musl=True)
    files = {
        path: path.read_bytes() for path in sorted(tree.rglob("*")) if path.is_file()
    }

    build.apply_headless(tree, is_musl=True)

    assert {
        path: path.read_bytes() for path in sorted(tree.rglob("*")) if path.is_file()
    } == files


@pytest.mark.parametrize(
    "path, text",
    [
        ("deeplink/provider.rs", "pub(crate) fn build_provider_from_request("),
        ("app_store.rs", "pub fn get_app_config_dir_override() -> Option<PathBuf> {"),
    ],
)
def test_an_upstream_text_gone_stops_the_build_by_name(tmp_path, path, text):
    tree = checkout(tmp_path)
    target = tree / "src-tauri" / "src" / path
    target.write_text(target.read_text().replace(text, "fn moved("))

    with pytest.raises(SystemExit) as refused:
        build.apply_headless(tree, is_musl=False)

    assert path.split("/")[-1] in str(refused.value)


def test_fewer_device_directory_sites_stop_the_build(tmp_path):
    tree = checkout(tmp_path, sites=SITES - 1)

    with pytest.raises(SystemExit) as refused:
        build.apply_headless(tree, is_musl=False)

    assert "device directory" in str(refused.value)


def test_the_toolchain_is_the_checkout_s_own(tmp_path):
    assert build.toolchain_channel(checkout(tmp_path)) == "1.95"


# --- the checks of a built binary ---


def elf(*, interpreter=False, needed=False):
    """A 64-bit little-endian ELF with one dynamic section and its segments."""
    header = bytearray(64)
    header[:4] = b"\x7fELF"
    header[4], header[5] = 2, 1
    segments = [(2, 0x100, 32)]
    if interpreter:
        segments.append((3, 0, 0))
    struct.pack_into("<Q", header, 0x20, 64)
    struct.pack_into("<HH", header, 0x36, 56, len(segments))
    table = b""
    for kind, offset, size in segments:
        table += struct.pack("<II", kind, 0) + struct.pack("<QQQQ", offset, 0, 0, size)
        table += b"\0" * 16
    data = bytearray(bytes(header) + table)
    data.extend(b"\0" * (0x100 - len(data)))
    data += struct.pack("<qQ", 1 if needed else 30, 0) + struct.pack("<qQ", 0, 0)
    return bytes(data)


def test_a_static_elf_passes():
    assert build.elf_problems(elf()) == []


def test_an_elf_with_an_interpreter_or_a_needed_library_fails():
    assert build.elf_problems(elf(interpreter=True)) == ["it names an interpreter"]
    assert build.elf_problems(elf(needed=True)) == ["it needs a shared library"]
    assert build.elf_problems(b"MZ") == ["not a 64-bit little-endian ELF"]


def pe(subsystem):
    """A PE file whose optional header names one subsystem."""
    data = bytearray(0x200)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", data, 0x80 + 24 + 68, subsystem)
    return bytes(data)


def test_only_a_console_program_passes():
    assert build.pe_problems(pe(3)) == []
    assert build.pe_problems(pe(2)) == ["its subsystem is 2, not the console's 3"]
    assert build.pe_problems(b"\x7fELF") == ["not a PE file"]


# --- the archive ---


@pytest.mark.parametrize("target", sorted(build.HEADLESS_TARGETS))
def test_the_archive_holds_the_binary_and_its_licence_at_its_top(tmp_path, target):
    binary = tmp_path / "built"
    binary.write_bytes(b"binary")
    licence = build.cc_switch_assets.CC_SWITCH_LICENSE_PATH.read_bytes()

    archive = build.write_archive(binary, target, "4.0.61-1a2b3c4d", tmp_path / "dist")

    assert archive.name == f"cc-switch-headless-v4.0.61-1a2b3c4d-{target}" + (
        ".zip" if target.startswith("windows") else ".tar.gz"
    )
    assert build.cc_switch_assets.is_release_file(archive.name)
    if archive.name.endswith(".zip"):
        with zipfile.ZipFile(archive) as opened:
            assert opened.namelist() == ["cc-switch-headless.exe", "LICENSE.txt"]
            assert opened.read("cc-switch-headless.exe") == b"binary"
            assert opened.getinfo("cc-switch-headless.exe").external_attr >> 16 == 0o755
            assert opened.read("LICENSE.txt") == licence
        return
    with tarfile.open(archive) as opened:
        program, notice = opened.getmembers()
        assert program.name == "cc-switch-headless"
        assert program.mode == 0o755
        assert opened.extractfile(program).read() == b"binary"
        assert notice.name == "LICENSE.txt"
        assert opened.extractfile(notice).read() == licence


def test_the_archives_go_where_the_packages_read_them():
    assert build.HEADLESS_DIST_NAME == "cc_switch_headless"
    assert build.cc_switch_assets.CC_SWITCH_RELEASE_DIR == (
        build.REPO_ROOT / "dist" / build.HEADLESS_DIST_NAME
    )
    assert (
        "cp -r /src/dist/cc_switch_headless /build/dist/cc_switch_headless"
        in build_client_desktop.CLIENT_CONTAINER_BUILD
    )
    assert (
        "if [ -d /src/dist/cc_switch_headless ]; then "
        "cp -r /src/dist/cc_switch_headless /build/dist/; fi"
    ) in build_hub.HUB_CONTAINER_BUILD


def test_newer_tags_order_by_their_numbers():
    tags = ["v4.0.9", "v4.0.51", "v4.0.10"]

    assert max(tags, key=build._tag_order) == "v4.0.51"
