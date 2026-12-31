"""The module cache: one artifact by its digest, fetched once, and what it refuses.

Nothing here reaches the network. The manifests are the test's own, every
fetch goes through a fake fetcher or a source served on loopback, and the
cache's root is a temporary directory. What is pinned is the judgment
around the fetch: which entry and which artifact a ``package {module,
artifact, digest}`` names, the file named by its digest, the head check, the
2 GiB limit, two askers sharing one fetch, and the files a new one leaves.
A lock comes from the hub's own package while its sha256 holds, and a tag's
archive is checked and kept by the git tree of its files. A made file is
made once from its upstream file by its recipe, checked and kept by the git
tree of what the recipe wrote, and recorded by its upstream file's digest.
"""

import base64
import hashlib
import io
import tarfile
import threading

import pytest

from neutrino_hub.exceptions import DownloadTooLargeError
from neutrino_hub.exceptions import AgentArtifactFetchError
from neutrino_hub.modules.devices import agent_module_cache
from neutrino_hub.modules.devices.agent_module_cache import (
    AgentModuleCache,
    AgentModuleSendProgress,
    clear_module_cache,
    file_tail,
    looks_like_kind,
)
from neutrino_hub.modules.devices.constants import AGENT_MODULE_FETCH_LIMIT_BYTES
from neutrino_hub.modules.devices.made_files import made_digest
from neutrino_hub.modules.devices.openidea_frontend import make_openidea_frontend
from neutrino_hub.utils.git_tree import tar_gz_tree_hex
from neutrino_hub.utils.partial_file import PartialFile
from neutrino_hub.utils.source_fetch import unchecked_digest
from tests.conftest import FakeSourceFetcher
from tests.modules.devices.test_openidea_frontend import (
    build_deb,
    build_program,
    golden_assets,
)
from tests.utils.test_source_fetch import Behaviour, Source
from tests.utils.test_source_fetch import fetcher as loopback_fetcher

GZIP = b"\x1f\x8b"
ZSTD = b"\x28\xb5\x2f\xfd"
MACHO = b"\xcf\xfa\xed\xfe"
MSI = b"\xd0\xcf\x11\xe0"
APP = GZIP + b"the app's archive"
IMAGE = ZSTD + b"the machine image"
BINARY = MACHO + b"a release binary"
INSTALLER = MSI + b"a windows installer"
OTHER = GZIP + b"another module's archive"
SWITCH = GZIP + b"cc-switch's archive"
OLD = GZIP + b"an artifact no manifest pins any more"
MEGABYTE = 1024 * 1024
# The first bytes of real files, read on 2026-12-26: Grok Build 3.36.4's
# Inno Setup installer for Windows x64, its AppImage for Linux x64, ZCode
# 4.2.1's AppImage for Linux x64, and an ELF program that is no AppImage.
INNO_HEAD = bytes.fromhex(
    "4d5a50000200000004000f00ffff0000b80000000000000040001a0000000000"
)
APPIMAGE_HEAD = bytes.fromhex(
    "7f454c4602010100414902000000000003003e000100000087ae020000000000"
)
ZCODE_APPIMAGE_HEAD = bytes.fromhex(
    "7f454c4602010100414902000000000002003e00010000009046400000000000"
)
ELF_HEAD = bytes.fromhex("7f454c4602010100000000000000000003003e0001000000")

LINUX = {"os": "linux", "family": "debian", "arch": "amd64"}
DARWIN = {"os": "darwin", "family": "", "arch": "arm64", "version": "15.1"}
WINDOWS = {"os": "windows", "family": "", "arch": "amd64", "version": "26100"}
OLD_WINDOWS = {"os": "windows", "family": "", "arch": "amd64", "version": "17763"}
FREEBSD = {"os": "freebsd", "family": "", "arch": "amd64"}


def digest(body: bytes) -> str:
    return "sha256:" + hashlib.sha256(body).hexdigest()


def hexed(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def hub_entry(version: str, artifacts: list, **extra) -> dict:
    """One platform entry of the hub method."""
    return {
        "runner": "fakedesk",
        **extra,
        "install": {
            "method": "hub",
            "params": {
                "version": version,
                "releases": [],
                "artifacts": artifacts,
                "verify": "true",
                "uninstall": {"post_uninstall": []},
            },
        },
    }


def desk_manifest(sources: "list | None" = None) -> dict:
    return {
        "name": "fakedesk",
        "title": "Fake desk",
        "platforms": {
            "linux-amd64": hub_entry(
                "2.0",
                [
                    {
                        "name": "app",
                        "kind": "tar_gz",
                        "directory": "app",
                        "file": "desk-{version}-amd64.tar.gz",
                        "digest": digest(APP),
                        "sources": sources
                        or [
                            "https://vendor.example/{version}/{file}",
                            "https://mirror.example/{file}",
                        ],
                    },
                    {
                        "name": "image",
                        "kind": "tar_zst",
                        "directory": "image",
                        "file": "image.tar.zst",
                        "digest": digest(IMAGE),
                        "sources": ["https://vendor.example/{file}"],
                    },
                    {
                        "name": "agentpkg",
                        "kind": "npm",
                        "package": "@fake/desk",
                        "digest": "sha512-AAAA",
                        "sources": ["https://registry.example"],
                    },
                ],
            ),
            "darwin-arm64": hub_entry(
                "2.0",
                [
                    {
                        "name": "desk",
                        "kind": "binary",
                        "file": "desk-{version}-darwin",
                        "digest": digest(BINARY),
                        "sources": ["https://vendor.example/{file}"],
                    }
                ],
            ),
            "windows-amd64": hub_entry(
                "2.0",
                [
                    {
                        "name": "installer",
                        "kind": "msi",
                        "directory": "installer",
                        "file": "desk.msi",
                        "digest": digest(INSTALLER),
                        "sources": ["https://vendor.example/{file}"],
                    }
                ],
                min_version="19041",
            ),
        },
    }


OTHER_MANIFEST = {
    "name": "otherdesk",
    "title": "Other desk",
    "platforms": {
        "linux-amd64": hub_entry(
            "1.0",
            [
                {
                    "name": "app",
                    "kind": "tar_gz",
                    "directory": "app",
                    "file": "other.tar.gz",
                    "digest": digest(OTHER),
                    "sources": ["https://other.example/{file}"],
                }
            ],
        )
    },
}
SWITCH_MANIFEST = {
    "name": "cc_switch",
    "title": "cc-switch",
    "is_module": False,
    "version": "5.0",
    "platforms": {
        "linux-amd64": {
            "artifacts": [
                {
                    "name": "cc_switch",
                    "kind": "tar_gz",
                    "file": "cc-switch-{version}.tar.gz",
                    "digest": digest(SWITCH),
                    "sources": ["https://switch.example/{file}", "{release}/{file}"],
                }
            ]
        }
    },
}


@pytest.fixture
def manifests(monkeypatch):
    """The test's own manifests in place of the shipped ones."""
    held = {"fakedesk": desk_manifest(), "otherdesk": OTHER_MANIFEST}
    monkeypatch.setattr(agent_module_cache, "load_module_manifests", lambda: held)
    monkeypatch.setattr(
        agent_module_cache,
        "load_tool_manifests",
        lambda: {"cc_switch": SWITCH_MANIFEST},
    )
    return held


@pytest.fixture
def root(tmp_path):
    return tmp_path / "agent_module_cache"


def make_cache(root, fetcher, named=None) -> AgentModuleCache:
    return AgentModuleCache(
        root=root,
        fetcher=fetcher,
        named_modules=(lambda: set(named)) if named is not None else None,
    )


def serving_app() -> FakeSourceFetcher:
    """A fetcher whose mirror alone serves the app's archive."""
    return FakeSourceFetcher({"https://mirror.example/desk-2.0-amd64.tar.gz": APP})


def ask(cache, module="fakedesk", artifact="app", body=APP, platform=LINUX, **kw):
    return cache.artifact(
        module=module,
        artifact=artifact,
        digest=digest(body),
        platform=platform,
        **kw,
    )


def test_an_artifact_is_fetched_from_its_sources_and_kept_under_its_digest(
    manifests, root
):
    fetcher = serving_app()
    lines: list = []

    held = ask(make_cache(root, fetcher), on_progress=lines.append)

    assert fetcher.asked == [
        (
            "file",
            "desk-2.0-amd64.tar.gz",
            [
                "https://vendor.example/2.0/desk-2.0-amd64.tar.gz",
                "https://mirror.example/desk-2.0-amd64.tar.gz",
            ],
        )
    ]
    assert held.path == root / hexed(APP)
    assert held.path.read_bytes() == APP
    assert held.digest == digest(APP)
    assert held.file == "desk-2.0-amd64.tar.gz"
    assert held.title == "Fake desk 2.0 (app)"
    assert lines == ["hub: fetching desk-2.0-amd64.tar.gz from mirror.example"]


def test_a_held_file_is_served_with_no_fetch_and_says_it_is_in_the_cache(
    manifests, root
):
    root.mkdir()
    (root / hexed(APP)).write_bytes(APP)
    lines: list = []

    held = ask(make_cache(root, FakeSourceFetcher()), on_progress=lines.append)

    assert held.path.read_bytes() == APP
    assert lines == ["hub: Fake desk 2.0 (app) is in the cache"]


def test_a_held_file_that_no_longer_hashes_to_its_name_is_fetched_again(
    manifests, root
):
    root.mkdir()
    (root / hexed(APP)).write_bytes(b"a cut download")
    fetcher = serving_app()

    held = ask(make_cache(root, fetcher))

    assert held.path.read_bytes() == APP
    assert len(fetcher.asked) == 1


def test_a_one_artifact_entry_is_titled_by_its_module_and_version(manifests, root):
    fetcher = FakeSourceFetcher({"https://vendor.example/desk-2.0-darwin": BINARY})

    held = ask(make_cache(root, fetcher), artifact="desk", body=BINARY, platform=DARWIN)

    assert held.title == "Fake desk 2.0"
    assert held.path.read_bytes() == BINARY


def test_a_name_no_manifest_names_is_refused(manifests, root):
    with pytest.raises(AgentArtifactFetchError) as refused:
        ask(make_cache(root, FakeSourceFetcher()), module="nosuch")

    assert refused.value.code == "module_unknown"
    assert refused.value.params == {"name": "nosuch"}


@pytest.mark.parametrize("platform", [FREEBSD, OLD_WINDOWS])
def test_a_platform_the_manifest_names_no_entry_for_is_refused(
    manifests, root, platform
):
    """A system the manifest leaves out, and one below an entry's floor, have
    no entry; nothing is fetched for either."""
    fetcher = FakeSourceFetcher()

    with pytest.raises(AgentArtifactFetchError) as refused:
        ask(make_cache(root, fetcher), platform=platform)

    assert refused.value.code == "no_platform_build"
    assert refused.value.params == {"module": "fakedesk"}
    assert fetcher.asked == []


@pytest.mark.parametrize(
    "artifact, body",
    [
        ("nosuch", APP),
        ("app", IMAGE),
        ("installer", INSTALLER),
        ("agentpkg", APP),
    ],
)
def test_an_artifact_the_entry_does_not_name_with_that_digest_is_refused(
    manifests, root, artifact, body
):
    """A name the entry lacks, another artifact's digest, another platform's
    artifact and an npm artifact the machine fetches itself are all unknown
    to the cache."""
    fetcher = FakeSourceFetcher()

    with pytest.raises(AgentArtifactFetchError) as refused:
        ask(make_cache(root, fetcher), artifact=artifact, body=body)

    assert refused.value.code == "module_artifact_unknown"
    assert refused.value.params == {
        "module": "fakedesk",
        "artifact": artifact,
        "digest": digest(body),
    }
    assert fetcher.asked == []


def test_no_source_serving_it_names_each_source_and_leaves_nothing(manifests, root):
    fetcher = FakeSourceFetcher(
        {"https://vendor.example/2.0/desk-2.0-amd64.tar.gz": GZIP + b"other bytes"}
    )

    with pytest.raises(AgentArtifactFetchError) as refused:
        ask(make_cache(root, fetcher))

    assert refused.value.code == "download_failed"
    assert refused.value.params == {
        "file": "desk-2.0-amd64.tar.gz",
        "sources": [
            {
                "source": "https://vendor.example/2.0/desk-2.0-amd64.tar.gz",
                "reason": "digest_mismatch",
                "detail": "",
            },
            {
                "source": "https://mirror.example/desk-2.0-amd64.tar.gz",
                "reason": "http_404",
                "detail": "",
            },
        ],
    }
    assert list(root.glob("*")) == []


def test_a_source_serving_other_bytes_is_dropped_for_the_next_on_loopback(
    manifests, root, tmp_path
):
    """The real fetcher: a source whose file hashes otherwise is dropped and
    the file comes from the next one; when every source does it, nothing is
    kept and each source is named."""
    wrong = Source(Behaviour(body=GZIP + b"x" * len(APP)))
    right = Source(Behaviour(body=APP, chunk_delay_s=0.01))
    try:
        manifests["fakedesk"] = desk_manifest([wrong.url, right.url])
        held = ask(make_cache(root, loopback_fetcher()))
        assert held.path.read_bytes() == APP

        manifests["fakedesk"] = desk_manifest([wrong.url])
        (root / hexed(APP)).unlink()
        with pytest.raises(AgentArtifactFetchError) as refused:
            ask(make_cache(root, loopback_fetcher()))
    finally:
        wrong.close()
        right.close()

    assert refused.value.code == "download_failed"
    assert [item["reason"] for item in refused.value.params["sources"]] == [
        "digest_mismatch"
    ]
    assert list(root.glob("*")) == []


def test_a_file_with_no_digest_is_kept_under_its_address_and_served_while_there(
    manifests, root
):
    """Grok Build's desktop installer: the real fetcher keeps what the
    source serves, a PE program, and the cache serves it again with no
    fetch."""
    source = Source(Behaviour(body=INNO_HEAD + b"the installer"))
    try:
        base = source.url.removesuffix("file.bin")
        address = base + "GrokBuildSetup-x64-3.36.4.exe"
        named = unchecked_digest(address)
        manifests["grok"] = {
            "name": "grok",
            "title": "Grok Build",
            "platforms": {
                "windows-amd64": hub_entry(
                    "3.36.4",
                    [
                        {
                            "name": "app",
                            "kind": "inno",
                            "directory": "app",
                            "file": "GrokBuildSetup-x64-{version}.exe",
                            "digest": named,
                            "sources": [base + "{file}"],
                        }
                    ],
                )
            },
        }
        cache = make_cache(root, loopback_fetcher())
        held = cache.artifact(
            module="grok", artifact="app", digest=named, platform=WINDOWS
        )
        lines: list = []
        again = cache.artifact(
            module="grok",
            artifact="app",
            digest=named,
            platform=WINDOWS,
            on_progress=lines.append,
        )
    finally:
        source.close()

    assert held.path == root / hashlib.sha256(address.encode()).hexdigest()
    assert held.path.read_bytes() == INNO_HEAD + b"the installer"
    assert again.path == held.path
    assert lines == ["hub: Grok Build 3.36.4 is in the cache"]


class LimitFetcher:
    """A fetcher that records the limit it was given and refuses as too large."""

    def __init__(self):
        self.limits: list = []

    def fetch_file(self, *, limit, **kwargs):
        self.limits.append(limit)
        raise DownloadTooLargeError(limit)


def test_the_limit_is_two_gib_and_a_file_past_it_is_refused(manifests, root):
    fetcher = LimitFetcher()

    with pytest.raises(AgentArtifactFetchError) as refused:
        ask(make_cache(root, fetcher))

    assert AGENT_MODULE_FETCH_LIMIT_BYTES == 2 * 1024 * 1024 * 1024
    assert fetcher.limits == [AGENT_MODULE_FETCH_LIMIT_BYTES]
    assert refused.value.code == "module_fetch_too_large"
    assert refused.value.params == {"limit_mb": 2048}


class BrokenDiskFetcher:
    def fetch_file(self, **kwargs):
        raise OSError("No space left on device")


def test_a_cache_that_cannot_be_written_says_so(manifests, root):
    with pytest.raises(AgentArtifactFetchError) as refused:
        ask(make_cache(root, BrokenDiskFetcher()))

    assert refused.value.code == "module_cache_unwritable"
    assert "No space left" in refused.value.params["detail"]


@pytest.mark.parametrize(
    "kind, head",
    [
        ("tar_zst", ZSTD),
        ("raw_zst", ZSTD),
        ("binary", b"\x7fELF"),
        ("binary", MACHO),
        ("binary", b"MZ"),
        ("msi", MSI),
        ("pkg", b"xar!"),
        ("tar_gz", GZIP),
        ("zip", b"PK\x03\x04"),
        ("nsis", b"MZ"),
        ("inno", INNO_HEAD),
        ("appimage", APPIMAGE_HEAD),
    ],
)
def test_each_kind_is_recognised_by_its_head(kind, head):
    assert looks_like_kind(head + b"the rest", kind)
    assert not looks_like_kind(b"<html>an error page</html>", kind)


def test_an_appimage_is_an_elf_program_marked_as_one():
    """A release binary is no AppImage: its ELF header holds no ``AI`` 2."""
    assert looks_like_kind(ZCODE_APPIMAGE_HEAD, "appimage")
    assert not looks_like_kind(ELF_HEAD, "appimage")
    assert looks_like_kind(ELF_HEAD, "binary")


def test_a_disk_image_is_recognised_by_its_trailer(tmp_path):
    image = tmp_path / "app.dmg"
    image.write_bytes(b"\x00" * 4096 + b"koly" + b"\x00" * 508)
    page = tmp_path / "page.dmg"
    page.write_bytes(b"<html>an error page</html>" * 40)

    assert looks_like_kind(b"", "dmg", file_tail(image, image.stat().st_size))
    assert not looks_like_kind(b"", "dmg", file_tail(page, page.stat().st_size))
    assert file_tail(tmp_path / "gone.dmg", 600) == b""


def test_a_file_whose_head_is_not_its_kind_is_refused_and_kept_nowhere(manifests, root):
    """The digest matched, so the manifest names the wrong kind; the cache
    still keeps nothing that does not open like its kind."""
    page = b"<html>an error page served as the archive</html>"
    manifests["fakedesk"]["platforms"]["linux-amd64"]["install"]["params"]["artifacts"][
        0
    ]["digest"] = digest(page)
    fetcher = FakeSourceFetcher({"https://mirror.example/desk-2.0-amd64.tar.gz": page})

    with pytest.raises(AgentArtifactFetchError) as refused:
        ask(make_cache(root, fetcher), body=page)

    assert refused.value.code == "download_failed"
    assert refused.value.params["sources"] == [
        {
            "source": "https://mirror.example/desk-2.0-amd64.tar.gz",
            "reason": "digest_mismatch",
            "detail": "the file does not open like a tar_gz",
        }
    ]
    assert list(root.glob("*")) == []


def test_a_new_file_deletes_the_files_no_named_version_holds(manifests, root):
    """After a new file is placed, a file of a version no manifest pins and a
    module no machine names go; every file of a named module's version, on
    every platform, cc-switch's pinned files and a file not named by a
    digest stay."""
    root.mkdir()
    for body in (OLD, BINARY, INSTALLER, IMAGE, OTHER, SWITCH):
        (root / hexed(body)).write_bytes(body)
    (root / "notes.txt").write_text("kept")

    ask(make_cache(root, serving_app(), named={"fakedesk"}))

    assert sorted(path.name for path in root.iterdir()) == sorted(
        [hexed(APP), hexed(BINARY), hexed(INSTALLER), hexed(IMAGE), hexed(SWITCH)]
        + ["notes.txt"]
    )


def test_a_new_file_deletes_every_file_of_a_0_5_hubs_naming(manifests, root):
    """An upgrade from 0.5 left ``<module>-<platform>-<digest16>`` files, 1.5 GB
    on the lab hub, which no hub serves."""
    root.mkdir()
    for name in (
        "vscode-linux-amd64-82a1956cf354a293",
        "codeg-node-darwin-amd64-4505455b62ce2619",
        "cc_switch-linux-amd64-d501e05187c45205",
    ):
        (root / name).write_bytes(b"old")
    (root / "podman-image-windows-amd64-51f8fbca7a7ec68a").mkdir()
    (root / "podman-image-windows-amd64-51f8fbca7a7ec68a" / "part").write_text("x")
    (root / "notes-2026-0123456789abcdef.txt").write_text("kept")

    ask(make_cache(root, serving_app(), named={"fakedesk"}))

    assert sorted(path.name for path in root.iterdir()) == sorted(
        [hexed(APP), "notes-2026-0123456789abcdef.txt"]
    )


def test_with_no_named_modules_given_every_module_keeps_its_files(manifests, root):
    root.mkdir()
    for body in (OLD, OTHER):
        (root / hexed(body)).write_bytes(body)

    ask(make_cache(root, serving_app()))

    assert sorted(path.name for path in root.iterdir()) == sorted(
        [hexed(APP), hexed(OTHER)]
    )


class ChosenRelease:
    """The feeds' listing of a fakedesk version some machine chose."""

    def __init__(self, artifacts: dict):
        self._artifacts = artifacts

    def listed_by_key(self, module, platform_key):
        if module != "fakedesk" or platform_key != "linux-amd64":
            return []
        return [{"version": "2.1", "artifacts": self._artifacts}]


def chosen_cache(root, artifacts: dict) -> AgentModuleCache:
    """A cache for machines naming both modules, one choosing fakedesk 2.1."""
    return AgentModuleCache(
        root=root,
        fetcher=FakeSourceFetcher({"https://other.example/other.tar.gz": OTHER}),
        named_modules=lambda: {"fakedesk", "otherdesk"},
        named_versions=lambda: {"fakedesk": ("2.1",)},
        releases=ChosenRelease(artifacts),
    )


def test_a_chosen_npm_version_stops_no_other_module_s_download(manifests, root):
    """A listed version names its npm package by npm's ``sha512-`` integrity.
    That digest names no file, and a new file of any module runs the prune
    that reads it."""
    root.mkdir()
    chosen = GZIP + b"the app's archive of the chosen version"
    for body in (OLD, chosen):
        (root / hexed(body)).write_bytes(body)
    cache = chosen_cache(
        root,
        {
            "app": {"digest": digest(chosen)},
            "agentpkg": {
                "digest": "sha512-jwhcx2fbX9dALdH99v/WX4fYgO13cqm97=="  # scan: allow
            },
        },
    )

    held = ask(cache, module="otherdesk", artifact="app", body=OTHER)

    assert held.path.read_bytes() == OTHER
    assert hexed(chosen) in {path.name for path in root.iterdir()}
    assert hexed(OLD) not in {path.name for path in root.iterdir()}


def test_a_digest_the_cache_cannot_read_deletes_nothing_and_fails_no_download(
    manifests, root
):
    root.mkdir()
    (root / hexed(OLD)).write_bytes(OLD)
    cache = chosen_cache(root, {"app": {"digest": "sha3-AAAA"}})

    held = ask(cache, module="otherdesk", artifact="app", body=OTHER)

    assert held.path.read_bytes() == OTHER
    assert hexed(OLD) in {path.name for path in root.iterdir()}


def test_cc_switch_is_served_from_the_cache_and_a_checkout_names_no_release_site(
    manifests, root
):
    fetcher = FakeSourceFetcher({"https://switch.example/cc-switch-5.0.tar.gz": SWITCH})

    held = ask(
        make_cache(root, fetcher, named=set()),
        module="cc_switch",
        artifact="cc_switch",
        body=SWITCH,
    )

    assert fetcher.asked == [
        (
            "file",
            "cc-switch-5.0.tar.gz",
            ["https://switch.example/cc-switch-5.0.tar.gz"],
        )
    ]
    assert held.title == "cc-switch 5.0"
    assert held.path.read_bytes() == SWITCH


class SlowFetcher(FakeSourceFetcher):
    """A fake fetcher that holds its first fetch until it is let go."""

    def __init__(self, bodies):
        super().__init__(bodies)
        self.started = threading.Event()
        self.release = threading.Event()

    def fetch_file(self, **kwargs):
        self.started.set()
        self.release.wait(timeout=5)
        return super().fetch_file(**kwargs)


def test_a_second_asker_of_one_digest_waits_on_the_first_fetch(manifests, root):
    fetcher = SlowFetcher({"https://mirror.example/desk-2.0-amd64.tar.gz": APP})
    cache = make_cache(root, fetcher)
    results: list = []

    def asking():
        results.append(ask(cache))

    first = threading.Thread(target=asking)
    first.start()
    fetcher.started.wait(timeout=5)
    second = threading.Thread(target=asking)
    second.start()
    fetcher.release.set()
    first.join(timeout=5)
    second.join(timeout=5)

    assert len(fetcher.asked) == 1
    assert [held.path for held in results] == [root / hexed(APP)] * 2


class StoppedClock:
    """A monotonic clock that moves only when told."""

    def __init__(self):
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def test_a_send_is_counted_in_sending_lines_naming_the_machine():
    lines: list = []
    clock = StoppedClock()
    progress = AgentModuleSendProgress(
        title="Containers 6.1.4 (image)",
        recipient="nmxwin",
        on_line=lines.append,
        clock=clock,
    )

    progress.note(MEGABYTE, 40 * MEGABYTE)
    progress.note(MEGABYTE + 1, 40 * MEGABYTE)
    progress.note(3 * MEGABYTE, 40 * MEGABYTE)
    clock.now += 2.0
    progress.note(4 * MEGABYTE, 40 * MEGABYTE)
    progress.note(40 * MEGABYTE, 40 * MEGABYTE, is_done=True)

    assert lines == [
        "hub: sending Containers 6.1.4 (image), 1.0 / 40.0 MB to nmxwin",
        "hub: sending Containers 6.1.4 (image), 3.0 / 40.0 MB to nmxwin",
        "hub: sending Containers 6.1.4 (image), 4.0 / 40.0 MB to nmxwin",
        "hub: sending Containers 6.1.4 (image), 40.0 / 40.0 MB to nmxwin",
    ]


# A command line program's tarball on the npm set, under npm's integrity.
TARBALL = GZIP + b"codex's npm build"
TARBALL_FILE = "@openai/codex/-/codex-{version}-linux-x64.tgz"


def integrity(body: bytes) -> str:
    return "sha512-" + base64.b64encode(hashlib.sha512(body).digest()).decode()


def sha512_hexed(body: bytes) -> str:
    return hashlib.sha512(body).hexdigest()


@pytest.fixture
def program_manifests(monkeypatch):
    """A command line program whose tarball names the npm set."""
    held = {
        "codex": {
            "name": "codex",
            "title": "Codex",
            "platforms": {
                "linux-amd64": hub_entry(
                    "0.166.0",
                    [
                        {
                            "name": "codex",
                            "kind": "tar_gz",
                            "directory": "package",
                            "file": TARBALL_FILE,
                            "digest": integrity(TARBALL),
                            "source_set": "npm",
                        }
                    ],
                )
            },
        }
    }
    monkeypatch.setattr(agent_module_cache, "load_module_manifests", lambda: held)
    monkeypatch.setattr(agent_module_cache, "load_tool_manifests", lambda: {})
    return held


def ask_program(cache, body=TARBALL, **kw):
    return cache.artifact(
        module="codex",
        artifact="codex",
        digest=integrity(body),
        platform=LINUX,
        **kw,
    )


def test_a_tarball_on_the_npm_set_is_fetched_from_each_registry_under_its_integrity(
    program_manifests, root
):
    file = TARBALL_FILE.format(version="0.166.0")
    fetcher = FakeSourceFetcher({f"https://registry.npmmirror.com/{file}": TARBALL})
    lines: list = []

    held = ask_program(make_cache(root, fetcher), on_progress=lines.append)

    assert fetcher.asked == [
        (
            "file",
            file,
            [
                f"https://registry.npmjs.org/{file}",
                f"https://registry.npmmirror.com/{file}",
                f"https://mirrors.cloud.tencent.com/npm/{file}",
            ],
        )
    ]
    assert held.path == root / sha512_hexed(TARBALL)
    assert held.path.read_bytes() == TARBALL
    assert held.title == "Codex 0.166.0"
    assert lines == [f"hub: fetching {file} from registry.npmmirror.com"]


def test_a_held_tarball_is_checked_by_its_sha512(program_manifests, root):
    root.mkdir()
    (root / sha512_hexed(TARBALL)).write_bytes(TARBALL)

    held = ask_program(make_cache(root, FakeSourceFetcher()))

    assert held.path.read_bytes() == TARBALL
    (root / sha512_hexed(TARBALL)).write_bytes(b"a cut download")
    with pytest.raises(AgentArtifactFetchError) as refusal:
        ask_program(make_cache(root, FakeSourceFetcher()))
    assert refusal.value.code == "download_failed"


def test_a_tarball_no_version_pins_is_pruned_and_the_pinned_one_kept(
    program_manifests, root
):
    root.mkdir()
    stale = GZIP + b"an older codex build"
    (root / sha512_hexed(stale)).write_bytes(stale)
    file = TARBALL_FILE.format(version="0.166.0")
    fetcher = FakeSourceFetcher({f"https://registry.npmjs.org/{file}": TARBALL})

    ask_program(make_cache(root, fetcher, named={"codex"}))

    assert [path.name for path in root.iterdir()] == [sha512_hexed(TARBALL)]


def test_clearing_the_cache_drops_every_file(manifests, root):
    ask(make_cache(root, serving_app()))

    clear_module_cache(root)

    assert not root.exists()


# --- a lock in the hub's package and a tag's archive named by its tree ---


def lock_manifest(manifests_dir, source_url: str = "") -> dict:
    """A module whose entry names a tag's archive by its tree and two locks."""
    locks = manifests_dir / "lockdesk" / "3.0"
    locks.mkdir(parents=True, exist_ok=True)
    (locks / "tool.txt").write_bytes(b"tool==1\n")
    (locks / "cpu_x.txt").write_bytes(b"torch==2 cpu\n")
    (locks / "gpu_x.txt").write_bytes(b"torch==2 gpu\n")
    return {
        "name": "lockdesk",
        "title": "Lock desk",
        "platforms": {
            "linux-amd64": hub_entry(
                "3.0",
                [
                    {
                        "name": "source",
                        "kind": "tar_gz",
                        "directory": "source",
                        "file": "v{version}",
                        "digest": f"git-tree:{GIT_TREE}",
                        "sources": [source_url or "https://host.example/{file}"],
                    },
                    {
                        "name": "tool",
                        "kind": "uv_lock",
                        "file": "tool.txt",
                        "digest": digest(b"tool==1\n"),
                        "source_sets": ["pypi"],
                    },
                    {
                        "name": "venv",
                        "kind": "uv_lock",
                        "file": "{build}_x.txt",
                        "builds": {
                            "gpu": digest(b"torch==2 gpu\n"),
                            "cpu": digest(b"torch==2 cpu\n"),
                        },
                        "source_sets": ["pytorch", "pypi"],
                    },
                ],
            )
        },
    }


def tag_archive() -> bytes:
    """A tag's archive of one file, whose tree is :data:`GIT_TREE`."""
    import io
    import tarfile

    held = io.BytesIO()
    with tarfile.open(fileobj=held, mode="w:gz") as tar:
        folder = tarfile.TarInfo("desk-3.0")
        folder.type = tarfile.DIRTYPE
        tar.addfile(folder)
        member = tarfile.TarInfo("desk-3.0/a.txt")
        member.size = 6
        member.mode = 0o664
        tar.addfile(member, io.BytesIO(b"hello\n"))
    return held.getvalue()


# The tree ``git write-tree`` gives a repository holding ``a.txt``,
# ``hello\n``.
GIT_TREE = "2e81171448eb9f2ee3821e3d447aa6b2fe3ddba1"  # scan: allow


@pytest.fixture
def lock_manifests(monkeypatch, tmp_path):
    held = {"lockdesk": lock_manifest(tmp_path / "manifests")}
    monkeypatch.setattr(agent_module_cache, "load_module_manifests", lambda: held)
    monkeypatch.setattr(agent_module_cache, "load_tool_manifests", lambda: {})
    monkeypatch.setattr(
        "neutrino_hub.modules.devices.manifests.MANIFESTS_DIR", tmp_path / "manifests"
    )
    return held


def test_a_lock_is_served_from_the_hub_s_package_with_no_fetch(lock_manifests, root):
    fetcher = FakeSourceFetcher()
    lines: list = []
    cache = make_cache(root, fetcher)

    gpu = cache.artifact(
        module="lockdesk",
        artifact="venv",
        digest=digest(b"torch==2 gpu\n"),
        platform=LINUX,
        on_progress=lines.append,
    )
    tool = cache.artifact(
        module="lockdesk",
        artifact="tool",
        digest=digest(b"tool==1\n"),
        platform=LINUX,
    )

    assert gpu.path.read_bytes() == b"torch==2 gpu\n"
    assert (gpu.file, gpu.title) == ("gpu_x.txt", "Lock desk 3.0 (venv)")
    assert tool.path.read_bytes() == b"tool==1\n"
    assert fetcher.asked == []
    assert lines == ["hub: Lock desk 3.0 (venv) is in the hub's package"]
    assert not root.exists()


def test_a_lock_whose_file_no_longer_hashes_to_its_digest_is_refused(
    lock_manifests, tmp_path, root
):
    (tmp_path / "manifests/lockdesk/3.0/cpu_x.txt").write_bytes(b"torch==3\n")

    with pytest.raises(AgentArtifactFetchError) as refusal:
        make_cache(root, FakeSourceFetcher()).artifact(
            module="lockdesk",
            artifact="venv",
            digest=digest(b"torch==2 cpu\n"),
            platform=LINUX,
        )

    assert refusal.value.code == "module_artifact_unknown"


def test_a_tag_s_archive_is_checked_by_its_tree_and_kept_under_it(
    monkeypatch, tmp_path, root
):
    """The real fetcher on loopback: an archive whose files make the tree is
    kept under the tree's hex whatever its bytes; one whose files differ is
    dropped for the next source."""
    body = tag_archive()
    wrong = Source(Behaviour(body=GZIP + b"x" * 64))
    right = Source(Behaviour(body=body))
    try:
        held = {"lockdesk": lock_manifest(tmp_path / "manifests", right.url)}
        held["lockdesk"]["platforms"]["linux-amd64"]["install"]["params"]["artifacts"][
            0
        ]["sources"] = [wrong.url, right.url]
        monkeypatch.setattr(agent_module_cache, "load_module_manifests", lambda: held)
        monkeypatch.setattr(agent_module_cache, "load_tool_manifests", lambda: {})
        cache = make_cache(root, loopback_fetcher())
        served = cache.artifact(
            module="lockdesk",
            artifact="source",
            digest=f"git-tree:{GIT_TREE}",
            platform=LINUX,
        )
        lines: list = []
        again = cache.artifact(
            module="lockdesk",
            artifact="source",
            digest=f"git-tree:{GIT_TREE}",
            platform=LINUX,
            on_progress=lines.append,
        )
    finally:
        wrong.close()
        right.close()

    assert served.path == root / GIT_TREE
    assert served.path.read_bytes() == body
    assert again.path == served.path
    assert lines == ["hub: Lock desk 3.0 (source) is in the cache"]


# --- A file the hub makes ---

DEB = b"!<arch>\nthe upstream deb of 2.0"
DEB_LISTED = b"!<arch>\nthe upstream deb of 2.1"
DEB_URL = "https://vendor.example/v{version}/{file}"


def made_tarball(source, target) -> int:
    """A recipe that packs the upstream file's bytes as ``dist/upstream``."""
    data = source.read_bytes()
    with tarfile.open(target, "w:gz") as archive:
        member = tarfile.TarInfo("dist/upstream")
        member.size = len(data)
        member.mode = 0o644
        archive.addfile(member, io.BytesIO(data))
    return 1


def failing_recipe(source, target) -> int:
    """A recipe that finds no front end in the upstream file."""
    raise ValueError("the program holds no front end table with /index.html")


def made_tree(upstream: bytes, tmp_path) -> str:
    """The git tree :func:`made_tarball` writes for an upstream file."""
    source = tmp_path / "upstream_for_tree"
    source.write_bytes(upstream)
    made_tarball(source, tmp_path / "tree.tar.gz")
    return "git-tree:" + tar_gz_tree_hex(tmp_path / "tree.tar.gz")


def made_manifest(tree: str) -> dict:
    """A module of one archive and one made file, its tested version 2.0."""
    return {
        "name": "webdesk",
        "title": "Web desk",
        "platforms": {
            "linux-amd64": hub_entry(
                "2.0",
                [
                    {
                        "name": "front",
                        "kind": "tar_gz",
                        "directory": "dist",
                        "digest": tree,
                        "recipe": "openidea_frontend",
                        "from": {
                            "file": "desk_{version}_amd64.deb",
                            "digest": digest(DEB),
                            "sources": [DEB_URL],
                        },
                    }
                ],
            )
        },
    }


class ListedRelease:
    """The feeds' listing of webdesk 2.1, its made file's upstream deb."""

    def listed(self, module, platform):
        return self.listed_by_key(module, "linux-amd64")

    def listed_by_key(self, module, platform_key):
        if module != "webdesk" or platform_key != "linux-amd64":
            return []
        return [
            {
                "version": "2.1",
                "artifacts": {"front": {"from": {"digest": digest(DEB_LISTED)}}},
            }
        ]


@pytest.fixture
def made(monkeypatch, tmp_path):
    """The webdesk manifest with the test's recipe in place of the real one."""
    tree = made_tree(DEB, tmp_path)
    held = {"webdesk": made_manifest(tree)}
    monkeypatch.setattr(agent_module_cache, "load_module_manifests", lambda: held)
    monkeypatch.setattr(agent_module_cache, "load_tool_manifests", lambda: {})
    monkeypatch.setattr(
        agent_module_cache, "RECIPES", {"openidea_frontend": made_tarball}
    )
    return tree


def made_cache(root, bodies: dict, **kw) -> AgentModuleCache:
    return AgentModuleCache(
        root=root,
        fetcher=FakeSourceFetcher(bodies),
        named_modules=lambda: {"webdesk"},
        named_versions=lambda: {"webdesk": ("2.1",)},
        releases=ListedRelease(),
        **kw,
    )


def test_a_made_file_is_made_from_its_upstream_file_and_kept_under_its_tree(made, root):
    lines: list = []
    cache = made_cache(root, {"https://vendor.example/v2.0/desk_2.0_amd64.deb": DEB})

    held = cache.artifact(
        module="webdesk",
        artifact="front",
        digest=made,
        platform=LINUX,
        on_progress=lines.append,
    )

    assert held.path == root / made.split(":")[1]
    assert held.digest == made
    assert held.file == "openidea_frontend-2.0.tar.gz"
    assert tar_gz_tree_hex(held.path) == made.split(":")[1]
    assert lines == [
        "hub: fetching desk_2.0_amd64.deb from vendor.example",
        "hub: making Web desk 2.0 from desk_2.0_amd64.deb",
    ]
    assert sorted(path.name for path in root.iterdir()) == sorted(
        [made.split(":")[1], "made.json"]
    )
    assert made_digest("openidea_frontend", digest(DEB), root=root) == made


def test_a_made_file_held_is_served_with_no_fetch(made, root):
    cache = made_cache(root, {"https://vendor.example/v2.0/desk_2.0_amd64.deb": DEB})
    cache.artifact(module="webdesk", artifact="front", digest=made, platform=LINUX)
    lines: list = []

    cache.artifact(
        module="webdesk",
        artifact="front",
        digest=made,
        platform=LINUX,
        on_progress=lines.append,
    )

    assert lines == ["hub: Web desk 2.0 is in the cache"]
    assert len(cache._fetcher.asked) == 1


def test_a_listed_version_is_made_from_its_own_upstream_file_and_recorded(
    made, root, tmp_path
):
    cache = made_cache(
        root, {"https://vendor.example/v2.1/desk_2.1_amd64.deb": DEB_LISTED}
    )

    tree = cache.make(module="webdesk", artifact="front", platform=LINUX, version="2.1")
    held = cache.artifact(
        module="webdesk", artifact="front", digest=tree, platform=LINUX
    )

    assert tree == made_tree(DEB_LISTED, tmp_path)
    assert made_digest("openidea_frontend", digest(DEB_LISTED), root=root) == tree
    assert held.file == "openidea_frontend-2.1.tar.gz"
    assert root.joinpath(tree.split(":")[1]).is_file()


def test_a_version_no_feed_lists_is_refused(made, root):
    cache = made_cache(root, {})

    with pytest.raises(AgentArtifactFetchError) as raised:
        cache.make(module="webdesk", artifact="front", platform=LINUX, version="2.2")

    assert raised.value.code == "module_artifact_unknown"


def test_a_tree_that_differs_from_the_manifest_s_is_refused_and_kept_nowhere(
    made, root, monkeypatch
):
    monkeypatch.setitem(
        agent_module_cache.load_module_manifests()["webdesk"]["platforms"][
            "linux-amd64"
        ]["install"]["params"]["artifacts"][0],
        "digest",
        "git-tree:" + "0" * 40,
    )
    cache = made_cache(root, {"https://vendor.example/v2.0/desk_2.0_amd64.deb": DEB})

    with pytest.raises(AgentArtifactFetchError) as raised:
        cache.artifact(
            module="webdesk",
            artifact="front",
            digest="git-tree:" + "0" * 40,
            platform=LINUX,
        )

    assert raised.value.code == "module_make_failed"
    assert raised.value.params["file"] == "desk_2.0_amd64.deb"
    assert made.split(":")[1] in raised.value.params["detail"]
    assert list(root.iterdir()) == []


def test_a_recipe_that_fails_names_the_upstream_file_and_why(made, root, monkeypatch):
    monkeypatch.setattr(
        agent_module_cache, "RECIPES", {"openidea_frontend": failing_recipe}
    )
    cache = made_cache(root, {"https://vendor.example/v2.0/desk_2.0_amd64.deb": DEB})

    with pytest.raises(AgentArtifactFetchError) as raised:
        cache.artifact(module="webdesk", artifact="front", digest=made, platform=LINUX)

    assert raised.value.code == "module_make_failed"
    assert raised.value.params == {
        "file": "desk_2.0_amd64.deb",
        "detail": "the program holds no front end table with /index.html",
    }
    assert list(root.iterdir()) == []


def test_a_recipe_reads_the_upstream_file_under_the_name_the_manifest_gives(
    made, root, monkeypatch
):
    """The server's recipe tells a Windows program by its file's name."""
    names: list = []

    def recorded(source, target):
        names.append(source.name)
        return made_tarball(source, target)

    monkeypatch.setattr(agent_module_cache, "RECIPES", {"openidea_frontend": recorded})
    cache = made_cache(root, {"https://vendor.example/v2.0/desk_2.0_amd64.deb": DEB})

    cache.artifact(module="webdesk", artifact="front", digest=made, platform=LINUX)

    assert names == ["desk_2.0_amd64.deb"]


@pytest.mark.parametrize(
    "error",
    [
        tarfile.ReadError("not a gzip file"),
        IndexError("index out of range"),
        KeyError("table"),
    ],
)
def test_a_recipe_failing_any_other_way_is_a_make_failure_too(
    made, root, monkeypatch, error
):
    """A zstd ``data.tar`` the tar reader cannot open, a short ELF table."""

    def broken(source, target):
        raise error

    monkeypatch.setattr(agent_module_cache, "RECIPES", {"openidea_frontend": broken})
    cache = made_cache(root, {"https://vendor.example/v2.0/desk_2.0_amd64.deb": DEB})

    with pytest.raises(AgentArtifactFetchError) as raised:
        cache.artifact(module="webdesk", artifact="front", digest=made, platform=LINUX)

    assert raised.value.code == "module_make_failed"
    assert raised.value.params["file"] == "desk_2.0_amd64.deb"
    assert list(root.iterdir()) == []


def test_an_upstream_file_of_other_bytes_fails_its_download(made, root):
    cache = made_cache(
        root, {"https://vendor.example/v2.0/desk_2.0_amd64.deb": DEB_LISTED}
    )

    with pytest.raises(AgentArtifactFetchError) as raised:
        cache.artifact(module="webdesk", artifact="front", digest=made, platform=LINUX)

    assert raised.value.code == "download_failed"
    assert raised.value.params["sources"][0]["reason"] == "digest_mismatch"


def test_a_prune_keeps_the_made_files_of_the_tested_and_a_named_version(
    made, root, tmp_path
):
    cache = made_cache(
        root,
        {
            "https://vendor.example/v2.0/desk_2.0_amd64.deb": DEB,
            "https://vendor.example/v2.1/desk_2.1_amd64.deb": DEB_LISTED,
        },
    )
    listed = cache.make(
        module="webdesk", artifact="front", platform=LINUX, version="2.1"
    )
    (root / hexed(OLD)).write_bytes(OLD)

    cache.artifact(module="webdesk", artifact="front", digest=made, platform=LINUX)

    assert {path.name for path in root.iterdir()} == {
        made.split(":")[1],
        listed.split(":")[1],
        "made.json",
    }


def test_a_prune_keeps_the_partial_of_a_file_still_wanted(made, root):
    """The partial of an upstream file a recipe reads, whose own file never
    stays, and of no digest a version names."""
    root.mkdir(parents=True, exist_ok=True)
    for name in (hexed(DEB), hexed(OLD)):
        partial = PartialFile(directory=root, file=f"{name}.deb", name=name)
        partial.set_size(100)
        partial.write(0, b"x")
        partial.close(is_kept=True)

    made_cache(root, {})._prune()

    assert sorted(path.name for path in root.iterdir()) == [
        f".partial_{hexed(DEB)}",
        f".partial_{hexed(DEB)}.json",
    ]


def test_the_real_recipe_makes_the_front_end_of_a_deb(monkeypatch, root, tmp_path):
    """The deb holds three real assets of 0.1.63 in a program built like Tauri's."""
    assets = golden_assets("0.1.63")[:3]
    deb = build_deb(
        build_program([[(path, data) for path, data, _ in assets]]), tmp_path
    ).read_bytes()
    reference = tmp_path / "reference.tar.gz"
    source = tmp_path / "reference.deb"
    source.write_bytes(deb)
    make_openidea_frontend(source, reference)
    tree = "git-tree:" + tar_gz_tree_hex(reference)
    held = {"webdesk": made_manifest(tree)}
    held["webdesk"]["platforms"]["linux-amd64"]["install"]["params"]["artifacts"][0][
        "from"
    ]["digest"] = digest(deb)
    monkeypatch.setattr(agent_module_cache, "load_module_manifests", lambda: held)
    monkeypatch.setattr(agent_module_cache, "load_tool_manifests", lambda: {})
    cache = made_cache(root, {"https://vendor.example/v2.0/desk_2.0_amd64.deb": deb})

    served = cache.artifact(
        module="webdesk", artifact="front", digest=tree, platform=LINUX
    )

    with tarfile.open(served.path, "r:gz") as archive:
        names = sorted(member.name for member in archive if member.isfile())
    assert names == sorted(f"dist{path}" for path, _, _ in assets)
