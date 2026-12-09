"""The pinned cc-switch-headless files every release carries, with the
downloads faked.

What is asserted is the list the release takes: every pinned file under the
pre-release's name, fetched from its pinned url, and the licence beside them;
that a download which is not the pinned file stops the build; that a pin not
published, or of another recipe than the tree's, stops it before any
download; and the recipe itself.
"""

import io

import pytest

from shared import cc_switch_assets
from shared.constants import (
    PACKAGING_CC_SWITCH_ASSETS,
    PACKAGING_CC_SWITCH_UNPUBLISHED,
    PACKAGING_CC_SWITCH_UPSTREAM_VERSION,
    PACKAGING_CC_SWITCH_VERSION,
)

# A published pin's hash of each target archive, by asset name.
PUBLISHED = {
    key: (asset, f"{index:064x}")
    for index, (key, (asset, _digest)) in enumerate(
        sorted(PACKAGING_CC_SWITCH_ASSETS.items()), start=1
    )
}


@pytest.fixture
def published(monkeypatch):
    """A pin published from this tree: hashes set, the tree's own recipe."""
    monkeypatch.setattr(cc_switch_assets, "PACKAGING_CC_SWITCH_ASSETS", PUBLISHED)
    monkeypatch.setattr(
        cc_switch_assets, "PACKAGING_CC_SWITCH_RECIPE", cc_switch_assets.recipe()
    )


@pytest.fixture
def fetched(monkeypatch):
    """Every pinned download answered with its own name; the urls asked for."""
    asked = []

    def fetch(url, digest):
        asked.append((url, digest))
        return url.rsplit("/", 1)[-1].encode()

    monkeypatch.setattr(cc_switch_assets, "_fetch", fetch)
    return asked


def test_the_release_takes_every_pinned_file_under_its_pre_release_name(
    tmp_path, published, fetched
):
    written = cc_switch_assets.write_release_files(tmp_path)

    names = sorted(path.name for path in written)
    expected = sorted(
        {
            f"cc-switch-headless-v{PACKAGING_CC_SWITCH_VERSION}-{asset}"
            for asset, _digest in PACKAGING_CC_SWITCH_ASSETS.values()
        }
    ) + [f"cc-switch-headless-v{PACKAGING_CC_SWITCH_VERSION}-LICENSE.txt"]
    assert names == sorted(expected)
    assert len(names) == 6
    for url, _digest in fetched:
        assert url.startswith(
            "https://github.com/iffiX/neutrino/releases/download/"
            f"cc-switch-headless-v{PACKAGING_CC_SWITCH_VERSION}/"
        )
        assert (tmp_path / url.rsplit("/", 1)[-1]).read_bytes() == (
            url.rsplit("/", 1)[-1].encode()
        )


def test_the_licence_goes_beside_them(tmp_path, published, fetched):
    cc_switch_assets.write_release_files(tmp_path)

    licence = (tmp_path / cc_switch_assets.license_name()).read_text()
    assert "MIT License" in licence
    assert f"tree/v{PACKAGING_CC_SWITCH_UPSTREAM_VERSION}" in licence


def test_a_download_that_is_not_the_pinned_file_stops_the_build(
    monkeypatch, tmp_path, published
):
    class Response(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(
        cc_switch_assets.download.urllib.request,
        "urlopen",
        lambda url, timeout: Response(b"not the release"),
    )

    with pytest.raises(SystemExit) as refused:
        cc_switch_assets.write_release_files(tmp_path)

    assert "not the pinned" in str(refused.value)


def test_an_unpublished_pin_stops_the_release_before_any_download(
    monkeypatch, tmp_path, fetched
):
    unpublished = dict(PUBLISHED)
    unpublished[("linux", "aarch64")] = (
        "linux-arm64.tar.gz",
        PACKAGING_CC_SWITCH_UNPUBLISHED,
    )
    monkeypatch.setattr(cc_switch_assets, "PACKAGING_CC_SWITCH_ASSETS", unpublished)

    with pytest.raises(SystemExit) as refused:
        cc_switch_assets.write_release_files(tmp_path)

    assert "is not published" in str(refused.value)
    assert fetched == []


def test_a_pin_of_another_recipe_stops_the_release_before_any_download(
    monkeypatch, tmp_path, fetched
):
    monkeypatch.setattr(cc_switch_assets, "PACKAGING_CC_SWITCH_ASSETS", PUBLISHED)
    monkeypatch.setattr(cc_switch_assets, "PACKAGING_CC_SWITCH_RECIPE", "ffffffff")
    monkeypatch.setattr(cc_switch_assets, "recipe", lambda: "0123abcd")

    with pytest.raises(SystemExit) as refused:
        cc_switch_assets.write_release_files(tmp_path)

    assert "recipe ffffffff and this tree is 0123abcd" in str(refused.value)
    assert fetched == []


def test_an_unpublished_build_is_never_staged(tmp_path, fetched):
    with pytest.raises(SystemExit) as refused:
        cc_switch_assets.stage(tmp_path / "cc-switch-headless", "linux", "x86_64")

    assert "is not published" in str(refused.value)
    assert fetched == []


def test_the_recipe_covers_the_driver_and_the_build_script_whatever_line_ends(
    monkeypatch, tmp_path
):
    source = tmp_path / "cc_switch_headless"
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
