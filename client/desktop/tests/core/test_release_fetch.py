"""Reading a release's files: a document from every site at once, the first
valid answer winning; a package from the sites in turn, going on from the
byte the last one reached and checked against its sha256; and
``download_failed`` naming the file when no site served it."""

import hashlib
import io
import urllib.error

import pytest

from neutrino_client.core import release_fetch
from neutrino_client.exceptions import ClientUpdateError

PACKAGE = b"0123456789" * 1000
PACKAGE_SHA256 = hashlib.sha256(PACKAGE).hexdigest()


class Response(io.BytesIO):
    """One site's answer, read as a urllib response is."""

    def __init__(self, body: bytes, *, status: int = 200, fail_after: int = -1):
        super().__init__(body)
        self.status = status
        self.fail_after = fail_after

    def read(self, size=-1):
        if self.fail_after >= 0 and self.tell() >= self.fail_after:
            raise TimeoutError("stalled")
        if self.fail_after >= 0:
            size = min(size, self.fail_after - self.tell())
        return super().read(size)


class Sites:
    """The sites a test serves, each a function of the offset asked for."""

    def __init__(self, answers: dict):
        self.answers = answers
        self.asked = []

    def __call__(self, url, *, offset, timeout_s):
        self.asked.append((url, offset))
        answer = self.answers[url]
        if isinstance(answer, BaseException):
            raise answer
        return answer(offset)


def whole(body: bytes, **kwargs):
    return lambda offset: Response(body, **kwargs)


def ranged(body: bytes):
    return lambda offset: Response(body[offset:], status=206 if offset else 200)


def test_the_first_valid_document_wins():
    sites = Sites({"a": whole(b"not a version"), "b": whole(b"0.7.0")})

    def parse(body):
        if body != b"0.7.0":
            raise ValueError("bad")
        return body.decode()

    assert release_fetch.fetch_document(
        "latest.json", ["a", "b"], parse, opener=sites
    ) == (
        "0.7.0",
        "b",
    )


def test_no_valid_document_is_download_failed_naming_the_file():
    lines = []
    sites = Sites(
        {
            "a": urllib.error.HTTPError("a", 404, "gone", {}, None),
            "b": OSError("refused"),
        }
    )

    with pytest.raises(ClientUpdateError) as caught:
        release_fetch.fetch_document(
            "latest.json", ["a", "b"], lambda body: body, opener=sites, log=lines.append
        )

    assert caught.value.code == "download_failed"
    assert caught.value.params == {"file": "latest.json"}
    assert "a (http_404)" in lines[0] and "b (unreachable)" in lines[0]


def test_no_site_at_all_is_download_failed():
    with pytest.raises(ClientUpdateError):
        release_fetch.fetch_document("latest.json", [], lambda body: body)


def test_a_document_past_its_limit_is_refused(monkeypatch):
    monkeypatch.setattr(release_fetch, "CLIENT_UPDATE_DOCUMENT_LIMIT_BYTES", 4)
    lines = []

    with pytest.raises(ClientUpdateError):
        release_fetch.fetch_document(
            "SHA256SUMS",
            ["a"],
            lambda body: body,
            opener=Sites({"a": whole(b"0123456789")}),
            log=lines.append,
        )
    assert "a (too_large)" in lines[0]


def test_a_package_is_downloaded_and_checked(tmp_path):
    target = tmp_path / "client.deb"

    path = release_fetch.fetch_file(
        "client.deb",
        ["a"],
        PACKAGE_SHA256,
        str(target),
        opener=Sites({"a": whole(PACKAGE)}),
    )

    assert path == str(target)
    assert target.read_bytes() == PACKAGE
    assert not (tmp_path / "client.deb.partial").exists()


def test_a_stalled_site_gives_way_to_the_next_from_the_byte_it_reached(tmp_path):
    sites = Sites({"a": whole(PACKAGE, fail_after=4000), "b": ranged(PACKAGE)})
    target = tmp_path / "client.deb"

    release_fetch.fetch_file(
        "client.deb", ["a", "b"], PACKAGE_SHA256, str(target), opener=sites
    )

    assert target.read_bytes() == PACKAGE
    assert sites.asked == [("a", 0), ("b", 4000)]


def test_a_site_that_ignores_the_range_starts_the_file_again(tmp_path):
    sites = Sites({"a": whole(PACKAGE, fail_after=4000), "b": whole(PACKAGE)})
    target = tmp_path / "client.deb"

    release_fetch.fetch_file(
        "client.deb", ["a", "b"], PACKAGE_SHA256, str(target), opener=sites
    )

    assert target.read_bytes() == PACKAGE


def test_a_package_that_does_not_match_is_read_again_from_the_next_site(tmp_path):
    sites = Sites({"a": whole(b"tampered" + PACKAGE), "b": whole(PACKAGE)})
    target = tmp_path / "client.deb"

    release_fetch.fetch_file(
        "client.deb", ["a", "b"], PACKAGE_SHA256, str(target), opener=sites
    )

    assert target.read_bytes() == PACKAGE
    assert sites.asked == [("a", 0), ("b", 0)]


def test_no_site_serving_the_package_whole_leaves_nothing(tmp_path):
    lines = []
    directory = tmp_path / "update"
    directory.mkdir()
    target = directory / "client.deb"

    with pytest.raises(ClientUpdateError) as caught:
        release_fetch.fetch_file(
            "client.deb",
            ["a"],
            PACKAGE_SHA256,
            str(target),
            opener=Sites({"a": whole(b"tampered")}),
            log=lines.append,
        )

    assert caught.value.params == {"file": "client.deb"}
    assert list(directory.iterdir()) == []
    assert "a (digest_mismatch)" in lines[0]
