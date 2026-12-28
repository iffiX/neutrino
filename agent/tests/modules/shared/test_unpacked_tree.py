"""A module's software from the hub, unpacked and sealed.

What these pin: a tarball and a zip land whole, each zip member with the
Unix mode its entry names; a zip's symbolic links land as links and one
reaching outside is refused; a macOS bundle's one top directory is kept;
a zip's ``member`` folder places its own files alone, and a folder with none is refused; an unknown kind and a member outside the
directory are refused; a sealed tree has no write bit
left; removing a sealed tree takes all of it; and an archive placed beside
what a directory holds replaces its namesakes and leaves the rest. A disk
image, against faked ``hdiutil`` and ``ditto`` on ``PATH``, is attached
read-only at a mount point of its own, its one folder copied out and sealed,
an app bundle copied whole under its own name, and detached also when the
folder is missing; an installer's 7z archive
lands whole under the artifact's directory.
"""

import io
import os
import stat
import sys
import tarfile
import threading
import time
import warnings
import zipfile

import pytest

try:
    from hypothesis import given, settings, strategies
except ImportError:  # a run with pytest alone, the agent's 3.9 job among them
    given = None

from neutrino_agent.modules.shared import unpacked_tree
from neutrino_agent.modules.shared.unpacked_tree import (
    extract_archive,
    is_bundle_member,
    remove_tree,
    replace_when_free,
    seal_tree,
    unpack_beside,
    unpack_into,
)
from neutrino_agent.platforms import win32

needs_hypothesis = pytest.mark.skipif(
    given is None, reason="Hypothesis is not installed"
)


def _tarball(path, members: dict) -> str:
    with tarfile.open(path, "w:gz") as archive:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o755
            archive.addfile(info, io.BytesIO(data))
    return str(path)


def test_a_tarball_and_a_zip_land_whole(tmp_path):
    tarball = _tarball(tmp_path / "a.tar.gz", {"top/bin/run": b"#!/bin/sh\n"})
    with zipfile.ZipFile(tmp_path / "b.zip", "w") as archive:
        archive.writestr("top/file.txt", "z")

    extract_archive(tarball, "tar_gz", str(tmp_path / "t"))
    extract_archive(str(tmp_path / "b.zip"), "zip", str(tmp_path / "z"))

    assert (tmp_path / "t" / "top" / "bin" / "run").read_bytes() == b"#!/bin/sh\n"
    assert (tmp_path / "z" / "top" / "file.txt").read_text() == "z"


def test_a_zip_members_unix_mode_survives_the_unpack_and_the_seal(tmp_path):
    with zipfile.ZipFile(tmp_path / "cli.zip", "w") as archive:
        program = zipfile.ZipInfo("code")
        program.external_attr = 0o104755 << 16
        archive.writestr(program, "#!/bin/sh\n")
        plain = zipfile.ZipInfo("notes.txt")
        plain.external_attr = 0o100640 << 16
        archive.writestr(plain, "n")
        archive.writestr("bare.txt", "b")

    unpack_into(str(tmp_path / "cli.zip"), "zip", str(tmp_path / "vscode"))

    def mode(name):
        return stat.S_IMODE((tmp_path / "vscode" / name).stat().st_mode)

    assert mode("code") == 0o555
    assert mode("notes.txt") == 0o440
    assert mode("bare.txt") & 0o222 == 0


def _zip_link(archive, name: str, target: str) -> None:
    link = zipfile.ZipInfo(name)
    link.external_attr = (stat.S_IFLNK | 0o755) << 16
    archive.writestr(link, target)


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX links")
def test_a_zip_s_links_land_as_links_and_a_bundle_keeps_its_top(tmp_path):
    with zipfile.ZipFile(tmp_path / "app.zip", "w") as archive:
        archive.writestr("Code.app/Contents/Frameworks/F.framework/Versions/A/F", "b")
        _zip_link(
            archive, "Code.app/Contents/Frameworks/F.framework/Versions/Current", "A"
        )
        _zip_link(
            archive, "Code.app/Contents/Frameworks/F.framework/F", "Versions/Current/F"
        )

    unpack_into(str(tmp_path / "app.zip"), "zip", str(tmp_path / "desktop"))

    framework = (
        tmp_path / "desktop" / "Code.app" / "Contents" / "Frameworks" / "F.framework"
    )
    assert os.readlink(framework / "Versions" / "Current") == "A"
    assert os.readlink(framework / "F") == "Versions/Current/F"
    assert (framework / "F").read_text() == "b"
    remove_tree(str(tmp_path / "desktop"))


def test_a_zip_link_reaching_outside_is_refused(tmp_path):
    with zipfile.ZipFile(tmp_path / "bad.zip", "w") as archive:
        archive.writestr("a/file", "x")
        _zip_link(archive, "a/out", "../../etc/passwd")

    with pytest.raises(ValueError):
        extract_archive(str(tmp_path / "bad.zip"), "zip", str(tmp_path / "x"))
    assert not os.path.lexists(tmp_path / "x" / "a" / "out")


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX links")
def test_a_chain_of_zip_links_reaching_outside_is_refused(tmp_path):
    """Each link alone stays inside by its name; through the one before it
    the second reaches above the unpack, and the third would land there."""
    root = tmp_path / "deep" / "er" / "x"
    with zipfile.ZipFile(tmp_path / "chain.zip", "w") as archive:
        _zip_link(archive, "a/b/c/l1", "../../..")
        _zip_link(archive, "a/b/c/l1/a/b/c/l2", "../../../../../..")
        _zip_link(archive, "a/b/c/l1/a/b/c/l2/planted", "anything")

    with pytest.raises(ValueError):
        extract_archive(str(tmp_path / "chain.zip"), "zip", str(root))
    assert not os.path.lexists(tmp_path / "deep" / "planted")
    assert not os.path.lexists(tmp_path / "planted")
    assert [str(path) for path in tmp_path.rglob("planted")] == []


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX links")
def test_a_zip_mode_never_follows_a_link(tmp_path):
    """A link and a file of the same name: the file's mode is not given to
    what the link names."""
    with zipfile.ZipFile(tmp_path / "twice.zip", "w") as archive:
        target = zipfile.ZipInfo("a/g")
        target.external_attr = (stat.S_IFREG | 0o644) << 16
        archive.writestr(target, "g")
        _zip_link(archive, "a/f", "g")
        same = zipfile.ZipInfo("a/f")
        same.external_attr = (stat.S_IFREG | 0o777) << 16
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            archive.writestr(same, "x")

    extract_archive(str(tmp_path / "twice.zip"), "zip", str(tmp_path / "x"))

    assert stat.S_IMODE((tmp_path / "x" / "a" / "g").stat().st_mode) == 0o644


def test_a_zip_s_member_folder_places_its_own_files_alone(tmp_path):
    wheel = tmp_path / "msvc_runtime.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("msvc_runtime.pyd", "p")
        archive.writestr("msvc_runtime-1.data/data/msvcp140.dll", "data")
        archive.writestr("msvc_runtime-1.data/data/Scripts/msvcp140.dll", "msvcp")
        archive.writestr("msvc_runtime-1.data/data/Scripts/vcruntime140.dll", "vc")
        archive.writestr("msvc_runtime-1.data/data/Scripts/deeper/x.dll", "x")
        archive.writestr("msvc_runtime-1.dist-info/RECORD", "r")
    target = tmp_path / "dsh" / "vc_runtime"

    unpack_into(
        str(wheel), "zip", str(target), member="msvc_runtime-1.data/data/Scripts"
    )

    assert sorted(os.listdir(target)) == ["msvcp140.dll", "vcruntime140.dll"]
    assert (target / "msvcp140.dll").read_text() == "msvcp"
    assert stat.S_IMODE((target / "vcruntime140.dll").stat().st_mode) & 0o222 == 0
    with pytest.raises(ValueError):
        unpack_into(str(wheel), "zip", str(tmp_path / "none"), member="absent")


def test_an_unknown_kind_and_a_member_outside_are_refused(tmp_path):
    with zipfile.ZipFile(tmp_path / "bad.zip", "w") as archive:
        archive.writestr("../escape.txt", "x")

    with pytest.raises(ValueError):
        extract_archive(str(tmp_path / "bad.zip"), "rar", str(tmp_path / "x"))
    with pytest.raises(ValueError):
        extract_archive(str(tmp_path / "bad.zip"), "zip", str(tmp_path / "x"))
    assert not (tmp_path / "escape.txt").exists()


def test_a_sealed_tree_has_no_write_bit_and_removing_it_takes_all(tmp_path):
    tree = tmp_path / "tree"
    (tree / "sub").mkdir(parents=True)
    (tree / "sub" / "file").write_text("x")

    seal_tree(str(tree))
    modes = [
        stat.S_IMODE(os.stat(os.path.join(parent, name)).st_mode)
        for parent, directories, files in os.walk(tree)
        for name in [*directories, *files]
    ]

    assert all(mode & 0o222 == 0 for mode in modes)
    assert stat.S_IMODE(tree.stat().st_mode) == 0o555
    remove_tree(str(tree))
    assert not tree.exists()


def test_an_artifacts_archive_lands_without_its_one_top_directory(tmp_path):
    archive = _tarball(
        tmp_path / "a.tar.gz",
        {"node-v22/bin/node": b"#!node", "node-v22/LICENSE": b"x"},
    )

    unpack_into(archive, "tar_gz", str(tmp_path / "cloudcli" / "node"))

    node = tmp_path / "cloudcli" / "node"
    assert sorted(os.listdir(node)) == ["LICENSE", "bin"]
    assert (node / "bin" / "node").read_bytes() == b"#!node"
    assert stat.S_IMODE(node.stat().st_mode) == 0o555
    assert stat.S_IMODE((node / "bin" / "node").stat().st_mode) & 0o222 == 0
    assert sorted(os.listdir(tmp_path / "cloudcli")) == ["node"]


def test_an_archive_with_files_at_its_top_lands_as_it_is_and_replaces_what_was_there(
    tmp_path,
):
    first = _tarball(
        tmp_path / "a.tar.gz", {"codeg-server": b"1", "web/index.html": b"<html>"}
    )
    second = _tarball(tmp_path / "b.tar.gz", {"codeg-server": b"2"})
    target = str(tmp_path / "codeg" / "server")

    unpack_into(first, "tar_gz", target)
    assert sorted(os.listdir(target)) == ["codeg-server", "web"]
    unpack_into(second, "tar_gz", target)

    assert os.listdir(target) == ["codeg-server"]
    assert (tmp_path / "codeg" / "server" / "codeg-server").read_bytes() == b"2"


def test_a_broken_archive_leaves_the_directory_as_it_was(tmp_path):
    target = tmp_path / "demo" / "node"
    target.mkdir(parents=True)
    (target / "kept").write_text("x")
    junk = tmp_path / "junk.tar.gz"
    junk.write_bytes(b"not an archive")

    with pytest.raises(tarfile.TarError):
        unpack_into(str(junk), "tar_gz", str(target))

    assert (target / "kept").read_text() == "x"
    assert sorted(os.listdir(tmp_path / "demo")) == ["node"]


def test_removing_a_tree_gives_each_sealed_file_its_write_bit_first(
    tmp_path, monkeypatch
):
    """On Windows a file with no write bit is read-only and cannot be deleted:
    an uninstall of VS Code left its sealed ``code.exe`` and read
    ``uninstall_unconfirmed``."""
    tree = tmp_path / "vscode"
    (tree / "tokens").mkdir(parents=True)
    (tree / "code.exe").write_text("MZ")
    (tree / "tokens" / "lab.token").write_text("t")
    seal_tree(str(tree))
    seen = {}

    def rmtree(path, ignore_errors=False):
        for parent, _directories, files in os.walk(path):
            for name in files:
                full = os.path.join(parent, name)
                seen[name] = stat.S_IMODE(os.stat(full).st_mode) & stat.S_IWRITE
        real_rmtree(path, ignore_errors=ignore_errors)

    real_rmtree = unpacked_tree.shutil.rmtree
    monkeypatch.setattr(unpacked_tree.shutil, "rmtree", rmtree)

    remove_tree(str(tree))

    assert seen == {"code.exe": stat.S_IWRITE, "lab.token": stat.S_IWRITE}
    assert not tree.exists()


def test_a_sealed_file_placed_beside_is_given_its_write_bit_before_it_goes(
    tmp_path, monkeypatch
):
    module = tmp_path / "vscode"
    module.mkdir()
    (module / "code").write_text("old")
    os.chmod(module / "code", 0o555)
    archive = _tarball(tmp_path / "cli.tar.gz", {"code": b"#!new"})
    modes = []
    real_unseal = unpacked_tree._unseal_file

    def unseal(path):
        real_unseal(path)
        modes.append(stat.S_IMODE(os.stat(path).st_mode) & stat.S_IWRITE)

    monkeypatch.setattr(unpacked_tree, "_unseal_file", unseal)

    unpack_beside(archive, "tar_gz", str(module))

    assert modes == [stat.S_IWRITE]
    assert (module / "code").read_bytes() == b"#!new"


def test_an_archive_placed_beside_replaces_its_namesakes_and_keeps_the_rest(
    tmp_path,
):
    module = tmp_path / "vscode"
    (module / "tokens").mkdir(parents=True)
    (module / "tokens" / "lab.token").write_text("secret")
    (module / "code").write_text("old")
    archive = _tarball(tmp_path / "cli.tar.gz", {"code": b"#!new"})

    placed = unpack_beside(archive, "tar_gz", str(module))

    assert placed == [str(module / "code")]
    assert (module / "code").read_bytes() == b"#!new"
    assert stat.S_IMODE((module / "code").stat().st_mode) & 0o222 == 0
    assert (module / "tokens" / "lab.token").read_text() == "secret"
    assert stat.S_IMODE(module.stat().st_mode) == 0o755
    assert sorted(os.listdir(module)) == ["code", "tokens"]


def test_an_archive_placed_beside_drops_its_one_top_directory(tmp_path):
    with zipfile.ZipFile(tmp_path / "cli.zip", "w") as archive:
        archive.writestr("top/code.exe", "MZ")

    unpack_beside(str(tmp_path / "cli.zip"), "zip", str(tmp_path / "module"))

    assert os.listdir(tmp_path / "module") == ["code.exe"]


# --- a disk image and an installer ---

FAKE_HDIUTIL = """#!/bin/sh
echo "hdiutil $*" >> "$FAKE_LOG"
if [ "$1" = attach ]; then
    [ -n "$FAKE_ATTACH_FAILS" ] && { echo "hdiutil: attach failed - corrupt image" >&2; exit 1; }
    for last; do :; done
    mount=""
    while [ $# -gt 0 ]; do
        [ "$1" = -mountpoint ] && mount="$2"
        shift
    done
    cp -R "$FAKE_IMAGE/." "$mount/"
    exit 0
fi
if [ "$1" = detach ]; then
    rm -rf "$2"/*
    exit 0
fi
exit 2
"""
FAKE_DITTO = """#!/bin/sh
echo "ditto $*" >> "$FAKE_LOG"
mkdir -p "$2" && cp -R "$1/." "$2/"
"""


def _fake_image_tools(tmp_path, monkeypatch) -> str:
    """hdiutil and ditto on PATH, an image holding SiYuan's app layout; the log they write."""
    tools = tmp_path / "bin"
    tools.mkdir()
    for name, text in (("hdiutil", FAKE_HDIUTIL), ("ditto", FAKE_DITTO)):
        (tools / name).write_text(text)
        (tools / name).chmod(0o755)
    image = tmp_path / "image" / "SiYuan.app" / "Contents" / "Resources" / "kernel"
    image.mkdir(parents=True)
    (image / "SiYuan-Kernel").write_text("kernel")
    (image.parent / "stage").mkdir()
    log = tmp_path / "tools.log"
    monkeypatch.setenv("PATH", f"{tools}:{os.environ['PATH']}")
    monkeypatch.setenv("FAKE_IMAGE", str(tmp_path / "image"))
    monkeypatch.setenv("FAKE_LOG", str(log))
    return str(log)


def test_a_disk_image_is_attached_read_only_and_its_folder_copied_out(
    tmp_path, monkeypatch
):
    log = _fake_image_tools(tmp_path, monkeypatch)
    dmg = tmp_path / "siyuan.dmg"
    dmg.write_bytes(b"image")
    target = tmp_path / "state" / "siyuan" / "app"

    unpack_into(str(dmg), "dmg", str(target), member="SiYuan.app/Contents/Resources")

    assert (target / "kernel" / "SiYuan-Kernel").read_text() == "kernel"
    assert (target / "stage").is_dir()
    assert (
        stat.S_IMODE(os.stat(target / "kernel" / "SiYuan-Kernel").st_mode) & 0o222 == 0
    )
    lines = open(log).read().splitlines()
    attach = lines[0].split()
    assert attach[:5] == ["hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint"]
    assert attach[6] == str(dmg)
    mount = attach[5]
    assert (
        lines[1] == f"ditto {mount}/SiYuan.app/Contents/Resources {lines[1].split()[2]}"
    )
    assert lines[2] == f"hdiutil detach {mount}"
    assert not os.path.exists(mount)


def test_an_app_bundle_is_copied_whole_under_its_own_name(tmp_path, monkeypatch):
    """Grok Build's disk image: macOS opens ``Grok Build.app`` by its name,
    so the copy keeps it, its space too."""
    _fake_image_tools(tmp_path, monkeypatch)
    bundle = tmp_path / "image" / "Grok Build.app" / "Contents"
    bundle.mkdir(parents=True)
    (bundle / "Info.plist").write_text("plist")
    dmg = tmp_path / "grok.dmg"
    dmg.write_bytes(b"image")
    target = tmp_path / "state" / "grok_build_desktop" / "app"

    unpack_into(str(dmg), "dmg", str(target), member="Grok Build.app")

    assert os.listdir(target) == ["Grok Build.app"]
    assert (target / "Grok Build.app" / "Contents" / "Info.plist").read_text() == (
        "plist"
    )
    assert is_bundle_member("Grok Build.app")
    assert is_bundle_member("Apps/ZCode.app")
    assert not is_bundle_member("SiYuan.app/Contents/Resources")


def test_an_image_without_the_folder_is_refused_and_detached(tmp_path, monkeypatch):
    log = _fake_image_tools(tmp_path, monkeypatch)
    dmg = tmp_path / "siyuan.dmg"
    dmg.write_bytes(b"image")

    with pytest.raises(ValueError, match="no folder Other.app"):
        extract_archive(str(dmg), "dmg", str(tmp_path / "out"), member="Other.app")

    assert open(log).read().splitlines()[-1].startswith("hdiutil detach ")


def test_an_image_that_does_not_attach_or_a_member_outside_is_refused(
    tmp_path, monkeypatch
):
    _fake_image_tools(tmp_path, monkeypatch)
    dmg = tmp_path / "siyuan.dmg"
    dmg.write_bytes(b"image")

    with pytest.raises(ValueError, match="outside"):
        extract_archive(str(dmg), "dmg", str(tmp_path / "out"), member="../x")
    monkeypatch.setenv("FAKE_ATTACH_FAILS", "1")
    with pytest.raises(ValueError, match="corrupt image"):
        extract_archive(str(dmg), "dmg", str(tmp_path / "out"), member="SiYuan.app")


def test_an_installer_lands_whole_under_the_artifacts_directory(tmp_path):
    archive = (
        os.path.dirname(__file__) + os.sep + "seven_zip_archives" + os.sep + "copy.7z"
    )
    installer = tmp_path / "siyuan-win.exe"
    installer.write_bytes(b"MZ" + b"\x00" * 600 + open(archive, "rb").read())
    target = tmp_path / "state" / "siyuan" / "app"

    unpack_into(str(installer), "nsis", str(target))

    assert (target / "top.txt").read_bytes() == b"top level\n"
    assert (target / "dir" / "sub" / "notes.md").exists()
    assert stat.S_IMODE(os.stat(target / "top.txt").st_mode) & 0o222 == 0


def test_the_staging_directory_takes_the_default_mode_and_a_new_name(tmp_path):
    old = os.umask(0o022)
    try:
        first = unpacked_tree.make_staging(str(tmp_path))
        second = unpacked_tree.make_staging(str(tmp_path))
    finally:
        os.umask(old)

    assert first != second
    assert os.path.basename(first).startswith(".unpack_")
    assert stat.S_IMODE(os.stat(first).st_mode) == 0o755


def test_a_zstd_tar_is_read_through_the_system_s_zstd(tmp_path, monkeypatch):
    plain = tmp_path / "plain.tar"
    with tarfile.open(plain, "w") as archive:
        for name, data in (("bin/ollama", b"program"), ("lib/ollama/a.so", b"a")):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o755
            archive.addfile(info, io.BytesIO(data))
        link = tarfile.TarInfo("lib/ollama/b.so")
        link.type = tarfile.SYMTYPE
        link.linkname = "a.so"
        archive.addfile(link)
    copy = "import shutil, sys; shutil.copyfileobj(open(sys.argv[-1], 'rb'), sys.stdout.buffer)"
    monkeypatch.setattr(unpacked_tree, "ZSTD_COMMAND", (sys.executable, "-c", copy))
    unpack_into(str(plain), "tar_zst", str(tmp_path / "out"))
    assert (tmp_path / "out" / "bin" / "ollama").read_bytes() == b"program"
    assert os.readlink(tmp_path / "out" / "lib" / "ollama" / "b.so") == "a.so"
    assert not os.stat(tmp_path / "out" / "bin" / "ollama").st_mode & 0o222


def test_a_zstd_tar_member_outside_is_refused(tmp_path, monkeypatch):
    plain = tmp_path / "plain.tar"
    with tarfile.open(plain, "w") as archive:
        info = tarfile.TarInfo("../escape")
        info.size = 1
        archive.addfile(info, io.BytesIO(b"x"))
    copy = "import shutil, sys; shutil.copyfileobj(open(sys.argv[-1], 'rb'), sys.stdout.buffer)"
    monkeypatch.setattr(unpacked_tree, "ZSTD_COMMAND", (sys.executable, "-c", copy))
    with pytest.raises((ValueError, tarfile.TarError)):
        extract_archive(str(plain), "tar_zst", str(tmp_path / "out"))
    assert not (tmp_path / "escape").exists()


def _linked_tarball(path, linkname):
    with tarfile.open(path, "w:gz") as archive:
        target = tarfile.TarInfo("python/share/terminfo/a/adm1178")
        target.size = 3
        archive.addfile(target, io.BytesIO(b"adm"))
        link = tarfile.TarInfo("python/share/terminfo/1/1178")
        link.type = tarfile.SYMTYPE
        link.linkname = linkname
        archive.addfile(link)
    return str(path)


def test_a_relative_link_is_judged_from_its_own_folder(tmp_path):
    inside = _linked_tarball(tmp_path / "inside.tar.gz", "../a/adm1178")
    unpack_into(inside, "tar_gz", str(tmp_path / "python"))
    link = tmp_path / "python" / "share" / "terminfo" / "1" / "1178"
    assert os.readlink(link) == "../a/adm1178"
    assert link.read_bytes() == b"adm"
    unpacked_tree.remove_tree(str(tmp_path / "python"))
    outside = _linked_tarball(tmp_path / "outside.tar.gz", "../../../../../etc/passwd")
    with pytest.raises((ValueError, tarfile.TarError)):
        unpack_into(outside, "tar_gz", str(tmp_path / "other"))


def held_rename(monkeypatch, failures: int, code: int = win32.ERROR_SHARING_VIOLATION):
    """``os.replace`` failing its first calls as Windows does on a held file.

    Only the test's own thread is counted; another thread left running in
    the process renames and sleeps as usual.
    """
    real_replace = os.replace
    real_sleep = time.sleep
    test_thread = threading.get_ident()
    calls: list = []
    waits: list = []

    def replace(source, target):
        if threading.get_ident() != test_thread:
            return real_replace(source, target)
        calls.append(os.path.basename(target))
        if len(calls) <= failures:
            error = PermissionError(13, "held by another process")
            error.winerror = code
            raise error
        return real_replace(source, target)

    def sleep(seconds):
        if threading.get_ident() != test_thread:
            return real_sleep(seconds)
        waits.append(seconds)
        return None

    monkeypatch.setattr(unpacked_tree.os, "replace", replace)
    monkeypatch.setattr(unpacked_tree.time, "sleep", sleep)
    return calls, waits


def test_a_rename_held_by_another_process_is_tried_again(tmp_path, monkeypatch):
    (tmp_path / "a").write_text("x")
    calls, waits = held_rename(monkeypatch, failures=2)

    replace_when_free(str(tmp_path / "a"), str(tmp_path / "b"))

    assert (tmp_path / "b").read_text() == "x"
    assert calls == ["b", "b", "b"]
    assert waits == [unpacked_tree.RENAME_BUSY_WAIT_S] * 2


def test_a_rename_held_through_every_try_or_refused_otherwise_fails(
    tmp_path, monkeypatch
):
    (tmp_path / "a").write_text("x")
    calls, waits = held_rename(monkeypatch, failures=99)

    with pytest.raises(PermissionError):
        replace_when_free(str(tmp_path / "a"), str(tmp_path / "b"))
    assert len(calls) == unpacked_tree.RENAME_BUSY_ATTEMPTS
    assert len(waits) == unpacked_tree.RENAME_BUSY_ATTEMPTS - 1

    calls, waits = held_rename(monkeypatch, failures=1, code=5)
    with pytest.raises(PermissionError):
        replace_when_free(str(tmp_path / "a"), str(tmp_path / "b"))
    assert (calls, waits) == (["b"], [])


def test_an_unpack_whose_rename_is_held_a_moment_still_lands(tmp_path, monkeypatch):
    archive = _tarball(tmp_path / "a.tar.gz", {"package/cli.js": b"js"})
    calls, waits = held_rename(monkeypatch, failures=1)

    unpack_beside(archive, "tar_gz", str(tmp_path / "gemini_cli"))

    assert (tmp_path / "gemini_cli" / "cli.js").read_bytes() == b"js"
    assert calls == ["cli.js", "cli.js"]
    assert len(waits) == 1


def test_a_tree_whose_folders_refuse_a_chmod_is_removed_still(tmp_path, monkeypatch):
    """macOS: a bundle a person opened carries ``com.apple.macl``; root's
    chmod of it fails with EPERM, its removal does not."""
    bundle = tmp_path / "desktop" / "Demo.app" / "Contents"
    bundle.mkdir(parents=True)
    (bundle / "Info.plist").write_text("plist")
    real_chmod = os.chmod

    def refusing(path, mode, *args, **kwargs):
        if os.path.isdir(path):
            raise PermissionError(1, "Operation not permitted", str(path))
        return real_chmod(path, mode, *args, **kwargs)

    monkeypatch.setattr(os, "chmod", refusing)

    remove_tree(str(tmp_path / "desktop"))

    assert not (tmp_path / "desktop").exists()


@needs_hypothesis
@pytest.mark.skipif(not hasattr(os, "symlink"), reason="makes a link")
def test_any_member_name_is_refused_or_lands_inside_the_folder(tmp_path):
    root = tmp_path / "unpacked"
    (root / "inner").mkdir(parents=True)
    os.symlink(tmp_path, root / "inner" / "out")
    real_root = os.path.realpath(root)

    @settings(database=None, deadline=None, max_examples=300)
    @given(
        name=strategies.lists(
            strategies.sampled_from(("..", ".", "inner", "out", "x", "", os.sep))
            | strategies.text(max_size=6),
            max_size=6,
        ).map("/".join)
    )
    def check(name):
        try:
            unpacked_tree._check_member(name, str(root))
        except ValueError:
            return
        landed = os.path.realpath(os.path.join(str(root), name))
        assert landed == real_root or landed.startswith(real_root + os.sep)

    check()
