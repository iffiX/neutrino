"""The module versions' feeds: each version's digest for the artifact the feed answers for.

What these pin, against a fake fetcher that serves a registry: an anonymous
token taken from the service the registry's bearer challenge names, with
``scope`` for the repository; the dotted tags newest first, at most ten
read for a digest; each tag's digest the SHA-256 of the index the registry
serves, a single-architecture manifest refused; the digest going to the
image whose sources name the feed's repository alone, every other image
keeping its own; and the recipe of a chosen version naming that digest.
Against a fake that serves documents: an ``npm`` feed's ``dist.integrity``
going to the npm artifact of its package alone, no version above the
package's ``latest`` listed and every dotted one where no dotted ``latest``
is named, a ``vscode_update`` feed's
digest and address going to the entry's artifact, or to the one artifact
its ``artifact`` names, and every module's manifest
naming a digest of the chosen version for each artifact that changes with it.
Against a fake that refuses: a feed read once in one read however many entries
name it, and one warning with each source's reason. Through the real fetcher:
a release listing as large as Gitea's read whole. A person's software, its
details saying ``has_package_mark`` false, having the one version the
machine reports, and a report with no such field naming none. A list read
from feeds other than the ones its entry names now, or kept in a file that
names no feeds, listing no version and making the next read due at once,
and a failed read of the new feeds keeping the old list with its old feeds.
A module's list written while another module's read still waits, that one
keeping the list the file held. A made file listed by its upstream file's
digest, and a version's recipe naming the made file's recorded tree, or no
recipe while it is not made.

Against the publishers' own answers, saved in ``release_feeds/``: a
``cursor_download`` feed listing the newest build of each of the Grok Build
desktop app's lines, its version read from the Linux file of the line and
its address from the platform's own link, with the digest that names the
address and checks nothing; a line whose links disagree left out. A
``zcode_cdn`` feed listing the versions ZCode's page links for the
platform, each file of a version with the SHA-512 its ``latest.yml`` names.
"""

import copy
import hashlib
import json
import pathlib
import threading
import time

import pytest

from neutrino_hub.exceptions import DownloadFailedError
from neutrino_hub.modules.devices import made_files, module_releases
from neutrino_hub.modules.devices.manifests import (
    entry_artifacts,
    load_module_manifests,
)
from neutrino_hub.modules.devices.module_releases import (
    ModuleReleaseReader,
    ModuleReleaseStore,
    bearer_token_address,
    cursor_lines,
    is_persons_package,
    oci_index_digest,
    parse_cursor_address,
    parse_electron_latest,
    parse_zcode_page,
    persons_versions,
)
from neutrino_hub.utils.source_fetch import SourceFetcher, unchecked_digest

REPOSITORY = "acme/app"
FEED = {
    "kind": "oci",
    "sources": ["https://registry.example"],
    "repository": REPOSITORY,
    "tag": "{version}",
}
SIDE_DIGEST = "sha256:" + "b" * 64
TESTED_DIGEST = "sha256:" + "a" * 64
ENTRY = {
    "runner": "container",
    "install": {
        "method": "container",
        "params": {
            "version": "1.2.0",
            "releases": [FEED],
            "artifacts": [
                {
                    "name": "app",
                    "kind": "image",
                    "digest": TESTED_DIGEST,
                    "sources": ["registry.example/acme/app", "mirror.example/acme/app"],
                },
                {
                    "name": "db",
                    "kind": "image",
                    "digest": SIDE_DIGEST,
                    "sources": ["docker.io/library/db"],
                },
            ],
        },
    },
}
MANIFEST = {"name": "app", "platforms": {"linux": ENTRY}}
CHALLENGE = (
    'Bearer realm="https://registry.example/token",'
    'service="registry.example",scope="repository:user/image:pull"'
)


def index(version: str) -> bytes:
    return json.dumps(
        {
            "mediaType": "application/vnd.oci.image.index.v1+json",
            "manifests": [{"digest": "sha256:" + version.replace(".", "") * 10}],
        }
    ).encode()


class FakeRegistry:
    """The fetcher's two calls, answered as a registry that wants a token."""

    def __init__(self, tags):
        self.tags = list(tags)
        self.asked: list = []
        self.broken: set = set()

    def bearer_challenge(self, url):
        self.asked.append(("challenge", url, None))
        return CHALLENGE

    def fetch_document(self, *, file, sources, parse, headers=None, limit=0):
        (url,) = sources
        self.asked.append(("document", url, dict(headers or {})))
        if url.startswith("https://registry.example/token?"):
            return parse(json.dumps({"token": "anonymous"}).encode()), url
        assert (headers or {}).get("Authorization") == "Bearer anonymous"
        if url.endswith("/tags/list"):
            body = json.dumps({"name": REPOSITORY, "tags": self.tags}).encode()
            return parse(body), url
        tag = url.rsplit("/", 1)[1]
        if tag in self.broken:
            raise DownloadFailedError(file, [])
        return parse(index(tag)), url


@pytest.fixture
def reader(tmp_path, monkeypatch):
    registry = FakeRegistry(
        ["1.0.0", "1.2.0", "1.1.0", "latest", "1.2.0-amd64", "1.3.0"]
    )
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"app": MANIFEST}
    )
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")
    return ModuleReleaseReader(fetcher=registry, store=store), registry, store


def digest_of(version: str) -> str:
    return "sha256:" + hashlib.sha256(index(version)).hexdigest()


def test_each_dotted_tag_takes_the_digest_of_the_index_it_names(reader):
    read, registry, _ = reader

    listed = read.read_entry(MANIFEST, ENTRY)

    assert [item["version"] for item in listed] == ["1.3.0", "1.2.0", "1.1.0", "1.0.0"]
    assert listed[0]["artifacts"] == {"app": {"digest": digest_of("1.3.0")}}
    token = registry.asked[1]
    assert token[1] == (
        "https://registry.example/token?service=registry.example"
        "&scope=repository%3Aacme%2Fapp%3Apull"
    )
    assert "application/vnd.oci.image.index.v1+json" in (registry.asked[2][2]["Accept"])


def test_a_chosen_version_s_recipe_names_its_digest_and_keeps_the_side_image(reader):
    read, _, store = reader
    read.read()

    recipe = store.recipe("app", {"os": "linux"}, "1.3.0")
    tested = store.recipe("app", {"os": "linux"}, "1.2.0")

    app, db = recipe["params"]["artifacts"]
    assert (app["digest"], db["digest"]) == (digest_of("1.3.0"), SIDE_DIGEST)
    assert recipe["params"]["version"] == "1.3.0"
    assert tested["params"]["artifacts"][0]["digest"] == TESTED_DIGEST


def test_a_tag_whose_manifest_cannot_be_read_is_left_out(reader):
    read, registry, _ = reader
    registry.broken.add("1.1.0")

    listed = read.read_entry(MANIFEST, ENTRY)

    assert [item["version"] for item in listed] == ["1.3.0", "1.2.0", "1.0.0"]


def test_at_most_ten_tags_are_read_for_a_digest(reader):
    read, registry, _ = reader
    registry.tags = [f"1.{minor}.0" for minor in range(15)]

    listed = read.read_entry(MANIFEST, ENTRY)

    assert len(listed) == 10
    assert listed[0]["version"] == "1.14.0"


def test_a_feed_is_read_once_for_every_entry_of_one_read(reader, monkeypatch):
    read, registry, _ = reader
    manifest = {"name": "app", "platforms": {"linux": ENTRY, "windows-amd64": ENTRY}}
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"app": manifest}
    )

    read.read()

    assert [kind for kind, _, _ in registry.asked].count("challenge") == 1


class RefusingFeed:
    """A publisher's API that refuses every read, as GitHub past its hourly limit."""

    def __init__(self):
        self.reads = 0

    def fetch_document(self, *, file, sources, parse, headers=None, limit=0):
        self.reads += 1
        failures = [{"source": sources[0], "reason": "http_403", "detail": "limit"}]
        raise DownloadFailedError(file, failures)


class ListingAnswer:
    """A publisher's answer, as the fetcher opens and reads it."""

    def __init__(self, body: bytes):
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, *_details):
        return False

    def read(self, size: int = -1) -> bytes:
        return self._body if size < 0 else self._body[:size]


def test_a_release_listing_as_large_as_gitea_s_is_read(tmp_path):
    """Gitea's newest 100 releases weighed 15 MB and Codeg's 6.7 MB on 2026-11-01."""
    feed = {
        "kind": "github",
        "sources": ["https://api.github.com"],
        "repository": REPOSITORY,
        "tag": "v{version}",
    }
    artifact = {
        "name": "app",
        "kind": "binary",
        "file": "app-{version}",
        "digest": TESTED_DIGEST,
        "sources": ["https://app.example/{file}"],
    }
    entry = {
        "runner": "app",
        "install": {
            "method": "hub",
            "params": {"version": "1.2.0", "releases": [feed], "artifacts": [artifact]},
        },
    }
    digest = "sha256:" + "c" * 64
    release = {
        "tag_name": "v1.3.0",
        "body": "x" * (15 * 1024 * 1024),
        "assets": [{"name": "app-1.3.0", "digest": digest}],
    }
    body = json.dumps([release]).encode()

    def opener(_request, _timeout):
        return ListingAnswer(body)

    read = ModuleReleaseReader(
        fetcher=SourceFetcher(opener=opener),
        store=ModuleReleaseStore(path=tmp_path / "module_releases.json"),
    )

    listed = read.read_entry({"name": "app", "platforms": {"linux": entry}}, entry)

    assert listed == [{"version": "1.3.0", "artifacts": {"app": {"digest": digest}}}]


def test_a_feed_that_failed_is_read_and_warned_of_once_in_one_read(
    tmp_path, monkeypatch, caplog
):
    feed = {
        "kind": "github",
        "sources": ["https://api.github.com"],
        "repository": REPOSITORY,
        "tag": "v{version}",
    }
    entry = {
        "runner": "app",
        "install": {
            "method": "hub",
            "params": {"version": "1.2.0", "releases": [feed], "artifacts": []},
        },
    }
    manifest = {
        "name": "app",
        "platforms": {"linux": entry, "darwin": entry, "windows": entry},
    }
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"app": manifest}
    )
    fetcher = RefusingFeed()
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")

    ModuleReleaseReader(fetcher=fetcher, store=store).read()

    warnings = [record.getMessage() for record in caplog.records]
    assert fetcher.reads == 1
    assert warnings == [
        "module versions of app not read: "
        "no source served acme/app releases: http_403 limit"
    ]


def app_manifest() -> dict:
    """A module whose one entry reads one GitHub feed."""
    feed = {
        "kind": "github",
        "sources": ["https://api.github.com"],
        "repository": REPOSITORY,
        "tag": "v{version}",
    }
    entry = {
        "runner": "app",
        "install": {
            "method": "hub",
            "params": {"version": "1.2.0", "releases": [feed], "artifacts": []},
        },
    }
    return {"name": "app", "platforms": {"linux": entry}}


def test_a_read_in_which_no_feed_answers_leaves_the_last_good_read_and_its_list(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"app": app_manifest()}
    )
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")
    listed = {"app": {"linux": [{"version": "1.2.0", "artifacts": {}}]}}
    store.replace(listed, read_at="2026-10-30T01:02:03+00:00")

    ModuleReleaseReader(fetcher=RefusingFeed(), store=store).read()

    assert store.read_at() == "2026-10-30T01:02:03+00:00"
    assert store.listed_by_key("app", "linux") == listed["app"]["linux"]


def moved_app_manifest() -> dict:
    """The module of :func:`app_manifest` whose entry now reads another repository's feed."""
    manifest = copy.deepcopy(app_manifest())
    entry = manifest["platforms"]["linux"]
    entry["install"]["params"]["releases"][0]["repository"] = "acme/app2"
    return manifest


def test_a_list_read_from_other_feeds_lists_no_version_and_the_read_is_due_at_once(
    tmp_path, monkeypatch
):
    manifests = {"app": app_manifest()}
    monkeypatch.setattr(module_releases, "load_module_manifests", lambda: manifests)
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")
    listed = {"app": {"linux": [{"version": "1.1.0", "artifacts": {}}]}}
    store.replace(listed, read_at="2026-11-28T01:02:03+00:00")
    assert store.listed_by_key("app", "linux") == listed["app"]["linux"]

    manifests["app"] = moved_app_manifest()

    assert store.listed_by_key("app", "linux") == []
    assert store.listed("app", {"os": "linux", "arch": "amd64"}) == []
    assert store.modules_without_list(["app"]) == {"app"}
    assert store.seconds_until_due(86400.0) == 0.0


def test_a_file_that_names_no_feeds_lists_no_version_and_the_read_is_due_at_once(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"app": app_manifest()}
    )
    path = tmp_path / "module_releases.json"
    listed = {"app": {"linux": [{"version": "1.1.0", "artifacts": {}}]}}
    path.write_text(
        json.dumps({"read_at": "2026-11-28T01:02:03+00:00", "modules": listed})
    )
    store = ModuleReleaseStore(path=path)

    assert store.listed_by_key("app", "linux") == []
    assert store.seconds_until_due(86400.0) == 0.0


def test_a_failed_read_of_new_feeds_keeps_the_old_list_unlisted(tmp_path, monkeypatch):
    manifests = {"app": app_manifest()}
    monkeypatch.setattr(module_releases, "load_module_manifests", lambda: manifests)
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")
    listed = {"app": {"linux": [{"version": "1.1.0", "artifacts": {}}]}}
    store.replace(listed, read_at="2026-11-28T01:02:03+00:00")
    manifests["app"] = moved_app_manifest()
    other = copy.deepcopy(app_manifest())
    other["name"] = "other"
    manifests["other"] = other
    reader = ModuleReleaseReader(fetcher=RefusingFeed(), store=store)
    monkeypatch.setattr(reader, "read_entry", read_other_alone)

    reader.read()

    assert store.listed_by_key("other", "linux") == [
        {"version": "3.0.0", "artifacts": {}}
    ]
    assert store.listed_by_key("app", "linux") == []
    held = json.loads((tmp_path / "module_releases.json").read_text())
    assert held["modules"]["app"]["linux"] == listed["app"]["linux"]
    assert (
        held["feeds"]["app"]["linux"]
        == app_manifest()["platforms"]["linux"]["install"]["params"]["releases"]
    )


def read_other_alone(manifest: dict, entry: dict) -> list:
    """A read in which the module ``other`` lists 3.0.0 and every other feed refuses."""
    if manifest["name"] == "other":
        return [{"version": "3.0.0", "artifacts": {}}]
    raise DownloadFailedError(
        "acme/app2", [{"source": "https://api.github.com", "reason": "http_403"}]
    )


def test_a_first_read_in_which_no_feed_answers_writes_no_time(tmp_path, monkeypatch):
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"app": app_manifest()}
    )
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")

    ModuleReleaseReader(fetcher=RefusingFeed(), store=store).read()

    assert store.read_at() == ""
    assert store.seconds_until_due(100.0) == 0.0


def named_manifest(name: str) -> dict:
    """The module of :func:`app_manifest` named ``name``, reading the feed of ``acme/<name>``."""
    manifest = copy.deepcopy(app_manifest())
    manifest["name"] = name
    entry = manifest["platforms"]["linux"]
    entry["install"]["params"]["releases"][0]["repository"] = f"acme/{name}"
    return manifest


class HeldFeed:
    """GitHub listing 1.3.0 for every repository, one of them only once let go."""

    def __init__(self, held: str):
        self.held = held
        self.release = threading.Event()

    def fetch_document(self, *, file, sources, parse, headers=None, limit=0):
        if file.startswith(f"{self.held} "):
            assert self.release.wait(10)
        release = {"tag_name": "v1.3.0", "assets": []}
        return parse(json.dumps([release]).encode()), sources[0]


def listed_versions(store: ModuleReleaseStore, module: str) -> list:
    return [item["version"] for item in store.listed_by_key(module, "linux")]


def test_a_module_s_list_is_written_while_another_module_s_read_waits(
    tmp_path, monkeypatch
):
    """module_install.md: a slow feed holds back no other module's list, and a
    module not read yet keeps what the file held."""
    manifests = {name: named_manifest(name) for name in ("slow", "fast")}
    monkeypatch.setattr(module_releases, "load_module_manifests", lambda: manifests)
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")
    store.replace({"slow": {"linux": [{"version": "1.0.0", "artifacts": {}}]}})
    feed = HeldFeed("acme/slow")
    reading = threading.Thread(
        target=ModuleReleaseReader(fetcher=feed, store=store).read
    )

    reading.start()
    deadline = time.monotonic() + 5
    while not listed_versions(store, "fast") and time.monotonic() < deadline:
        time.sleep(0.01)
    while_slow_waits = {name: listed_versions(store, name) for name in ("slow", "fast")}
    feed.release.set()
    reading.join(10)

    assert while_slow_waits == {"slow": ["1.0.0"], "fast": ["1.3.0"]}
    assert listed_versions(store, "slow") == ["1.3.0"]
    assert listed_versions(store, "fast") == ["1.3.0"]


def test_an_index_digest_is_the_sha256_of_the_bytes_served():
    body = index("2.0.0")

    assert oci_index_digest(body) == "sha256:" + hashlib.sha256(body).hexdigest()
    single = json.dumps(
        {"mediaType": "application/vnd.oci.image.manifest.v1+json"}
    ).encode()
    with pytest.raises(ValueError):
        oci_index_digest(single)
    with pytest.raises(ValueError):
        oci_index_digest(b"not json")


def test_the_token_address_names_the_realm_the_service_and_the_scope():
    assert bearer_token_address(CHALLENGE, "acme/app") == (
        "https://registry.example/token?service=registry.example"
        "&scope=repository%3Aacme%2Fapp%3Apull"
    )
    assert bearer_token_address('Basic realm="x"', "acme/app") == ""
    assert bearer_token_address('Bearer realm="http://x/token"', "acme/app") == ""


NPM_FEED = {
    "kind": "npm",
    "sources": ["https://registry.example"],
    "package": "@acme/app",
}
NODE_DIGEST = "sha256:" + "c" * 64
TESTED_INTEGRITY = "sha512-tested"
NPM_ENTRY = {
    "runner": "cloudcli",
    "install": {
        "method": "hub",
        "params": {
            "version": "1.2.0",
            "releases": [NPM_FEED],
            "artifacts": [
                {
                    "name": "node",
                    "kind": "tar_gz",
                    "directory": "node",
                    "file": "node.tar.gz",
                    "digest": NODE_DIGEST,
                    "sources": ["https://nodejs.example/{file}"],
                },
                {
                    "name": "app",
                    "kind": "npm",
                    "package": "@acme/app",
                    "digest": TESTED_INTEGRITY,
                    "source_set": "npm",
                },
            ],
        },
    },
}
NPM_MANIFEST = {"name": "app", "platforms": {"linux": NPM_ENTRY}}
VSCODE_FEED = {
    "kind": "vscode_update",
    "sources": ["https://update.example"],
    "platform": "cli-alpine-x64",
}
VSCODE_ENTRY = {
    "runner": "vscode",
    "install": {
        "method": "hub",
        "params": {
            "version": "1.2.0",
            "releases": [VSCODE_FEED],
            "artifacts": [
                {
                    "name": "cli",
                    "kind": "tar_gz",
                    "directory": "cli",
                    "file": "cli.tar.gz",
                    "digest": TESTED_DIGEST,
                    "sources": ["https://download.example/stable/abc/{file}"],
                }
            ],
        },
    },
}
VSCODE_MANIFEST = {"name": "vs", "platforms": {"linux": VSCODE_ENTRY}}
# The artifacts that keep their own digest for every version of their module.
PINNED_ARTIFACTS = ("node", "wsl", "mongo", "redis", "git", "pnpm", "vc_runtime")


class FakeDocuments:
    """The fetcher's document call, answered from a table of addresses."""

    def __init__(self, documents):
        self.documents = dict(documents)
        self.asked: list = []

    def fetch_document(self, *, file, sources, parse, headers=None, limit=0):
        (url,) = sources
        self.asked.append((url, dict(headers or {}), limit))
        return parse(json.dumps(self.documents[url]).encode()), url


def npm_document():
    return {
        "versions": {
            "1.3.0": {"dist": {"integrity": "sha512-newer"}},
            "1.2.0": {"dist": {"integrity": TESTED_INTEGRITY}},
            "1.1.0": {"dist": {"integrity": "sha512-older"}},
        }
    }


def test_an_npm_feed_gives_each_version_its_own_integrity(tmp_path, monkeypatch):
    """CloudCLI: a chosen version with the tested version's digest fails
    ``digest_mismatch`` on every registry."""
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"app": NPM_MANIFEST}
    )
    fetcher = FakeDocuments(
        {
            "https://registry.example"
            + module_releases.NPM_PACKAGE_PATH.format(package="@acme/app"): (
                npm_document()
            )
        }
    )
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")
    read = ModuleReleaseReader(fetcher=fetcher, store=store)

    listed = read.read_entry(NPM_MANIFEST, NPM_ENTRY)
    read.read()
    recipe = store.recipe("app", {"os": "linux"}, "1.1.0")

    assert listed[2] == {
        "version": "1.1.0",
        "artifacts": {"app": {"digest": "sha512-older"}},
    }
    node, app = recipe["params"]["artifacts"]
    assert (node["digest"], app["digest"]) == (NODE_DIGEST, "sha512-older")
    assert recipe["params"]["version"] == "1.1.0"


def npm_versions_listed(tmp_path, monkeypatch, document) -> list:
    """The versions an npm feed of ``@acme/app`` lists from a document."""
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"app": NPM_MANIFEST}
    )
    fetcher = FakeDocuments(
        {
            "https://registry.example"
            + module_releases.NPM_PACKAGE_PATH.format(package="@acme/app"): document
        }
    )
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")
    read = ModuleReleaseReader(fetcher=fetcher, store=store)
    return [row["version"] for row in read.read_entry(NPM_MANIFEST, NPM_ENTRY)]


def test_an_npm_feed_lists_no_version_above_latest(tmp_path, monkeypatch):
    """Grok Build: xAI's alpha builds are dotted numbers above ``latest``."""
    document = npm_document()
    document["versions"]["1.4.0"] = {"dist": {"integrity": "sha512-alpha"}}
    document["dist-tags"] = {"latest": "1.3.0", "alpha": "1.4.0"}

    listed = npm_versions_listed(tmp_path, monkeypatch, document)

    assert listed == ["1.3.0", "1.2.0", "1.1.0"]


@pytest.mark.parametrize(
    "tags",
    [None, {"alpha": "1.4.0"}, {"latest": "1.4.0-rc.1"}, {"latest": ""}, ["1.3.0"]],
)
def test_an_npm_feed_with_no_dotted_latest_lists_every_dotted_version(
    tmp_path, monkeypatch, tags
):
    document = npm_document()
    document["versions"]["1.4.0"] = {"dist": {"integrity": "sha512-alpha"}}
    if tags is not None:
        document["dist-tags"] = tags

    listed = npm_versions_listed(tmp_path, monkeypatch, document)

    assert listed == ["1.4.0", "1.3.0", "1.2.0", "1.1.0"]


def dsh_document():
    """DeepSeek Harness's package: every version before a release, ``latest`` one too."""
    names = (
        "0.2.2-rc.5",
        "0.2.3-alpha.4",
        "0.3.0-alpha.1",
        "0.3.0-rc.1",
        "0.3.0-rc.4",
        "0.3.1-alpha.1",
    )
    return {
        "dist-tags": {"latest": "0.3.0-rc.4", "alpha": "0.3.1-alpha.1"},
        "versions": {name: {"dist": {"integrity": "sha512-" + name}} for name in names},
    }


def dsh_versions_listed(tmp_path, monkeypatch, feed: dict) -> list:
    """The versions an npm feed of DeepSeek Harness's shape lists."""
    entry = copy.deepcopy(NPM_ENTRY)
    entry["install"]["params"]["version"] = "0.3.0-rc.4"
    entry["install"]["params"]["releases"] = [{**NPM_FEED, **feed}]
    manifest = {"name": "app", "platforms": {"linux": entry}}
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"app": manifest}
    )
    fetcher = FakeDocuments(
        {
            "https://registry.example"
            + module_releases.NPM_PACKAGE_PATH.format(package="@acme/app"): (
                dsh_document()
            )
        }
    )
    read = ModuleReleaseReader(
        fetcher=fetcher, store=ModuleReleaseStore(path=tmp_path / "r.json")
    )
    return [row["version"] for row in read.read_entry(manifest, entry)]


def test_an_npm_feed_lists_versions_before_a_release_only_where_it_says_so(
    tmp_path, monkeypatch
):
    """DeepSeek Harness publishes alphas and release candidates alone."""
    assert dsh_versions_listed(tmp_path, monkeypatch, {}) == []
    assert dsh_versions_listed(
        tmp_path, monkeypatch, {"is_prerelease_listed": True}
    ) == ["0.3.0-rc.4", "0.3.0-rc.1", "0.3.0-alpha.1", "0.2.3-alpha.4", "0.2.2-rc.5"]


def test_a_feed_lists_no_version_below_its_min_release(tmp_path, monkeypatch):
    """DSH 0.2.x writes the gateway otherwise, and its sessions only move forward."""
    listed = dsh_versions_listed(
        tmp_path,
        monkeypatch,
        {"is_prerelease_listed": True, "min_release": "0.3.0"},
    )

    assert listed == ["0.3.0-rc.4", "0.3.0-rc.1", "0.3.0-alpha.1"]


def test_a_release_follows_its_candidates_and_a_candidate_its_alphas():
    from neutrino_hub.modules.devices.manifests import release_parts

    ordered = ["0.2.2", "0.3.0-alpha.1", "0.3.0-alpha.2", "0.3.0-rc.1", "0.3.0-rc.10"]
    ordered += ["0.3.0", "0.3.1-alpha.1", "1.0.0"]
    assert sorted(reversed(ordered), key=release_parts) == ordered
    assert release_parts("1.2.0") > release_parts("1.1.9")
    assert release_parts("1.2.0+build") == release_parts("1.2.0")


def test_a_vscode_feed_gives_each_version_its_digest_and_address(tmp_path, monkeypatch):
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"vs": VSCODE_MANIFEST}
    )
    version_path = module_releases.VSCODE_VERSION_PATH.format(
        version="1.1.0", platform="cli-alpine-x64"
    )
    fetcher = FakeDocuments(
        {
            "https://update.example" + module_releases.VSCODE_RELEASES_PATH: ["1.1.0"],
            "https://update.example"
            + version_path: {"sha256hash": "d" * 64, "url": "https://ms.example/1.1.0"},
        }
    )
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")
    read = ModuleReleaseReader(fetcher=fetcher, store=store)

    read.read()
    recipe = store.recipe("vs", {"os": "linux"}, "1.1.0")

    digest = "sha256:" + "d" * 64
    assert recipe["params"]["artifacts"][0]["digest"] == digest
    assert store.artifact_sources("vs", {"os": "linux"}, "cli", digest) == [
        "https://ms.example/1.1.0"
    ]


def test_two_vscode_feeds_each_give_the_artifact_they_name_its_digest(
    tmp_path, monkeypatch
):
    desktop = {
        "name": "desktop",
        "kind": "tar_gz",
        "directory": "desktop",
        "file": "desktop.tar.gz",
        "digest": TESTED_DIGEST,
        "sources": ["https://download.example/stable/abc/{file}"],
    }
    params = VSCODE_ENTRY["install"]["params"]
    entry = {
        "runner": "vscode",
        "install": {
            "method": "hub",
            "params": {
                **params,
                "releases": [
                    {**VSCODE_FEED, "artifact": "cli"},
                    {**VSCODE_FEED, "platform": "linux-x64", "artifact": "desktop"},
                ],
                "artifacts": [*params["artifacts"], desktop],
            },
        },
    }
    monkeypatch.setattr(
        module_releases,
        "load_module_manifests",
        lambda: {"vs": {"name": "vs", "platforms": {"linux": entry}}},
    )
    documents = {
        "https://update.example" + module_releases.VSCODE_RELEASES_PATH: ["1.1.0"]
    }
    for platform, mark in (("cli-alpine-x64", "c"), ("linux-x64", "d")):
        path = module_releases.VSCODE_VERSION_PATH.format(
            version="1.1.0", platform=platform
        )
        documents["https://update.example" + path] = {
            "sha256hash": mark * 64,
            "url": f"https://ms.example/{platform}",
        }
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")

    ModuleReleaseReader(fetcher=FakeDocuments(documents), store=store).read()
    recipe = store.recipe("vs", {"os": "linux"}, "1.1.0")

    digests = {
        artifact["name"]: artifact["digest"]
        for artifact in recipe["params"]["artifacts"]
    }
    assert digests == {"cli": "sha256:" + "c" * 64, "desktop": "sha256:" + "d" * 64}


def test_each_artifact_of_a_module_with_feeds_follows_the_version_or_stays_pinned():
    """An artifact left out of a listing keeps the tested version's digest
    beside another version's number."""
    for name, manifest in load_module_manifests().items():
        for key, entry in (manifest.get("platforms") or {}).items():
            feeds = (entry.get("install") or {}).get("params", {}).get("releases") or []
            if not feeds:
                continue
            for artifact in entry_artifacts(manifest, entry):
                follows = module_releases._is_versioned(
                    artifact, feeds
                ) or module_releases._feed_repository(artifact, feeds)
                is_pinned = artifact["name"] in PINNED_ARTIFACTS
                assert bool(follows) != is_pinned, (name, key, artifact["name"])


def tarball(package: str, version: str) -> str:
    name = package.rsplit("/", 1)[-1]
    return f"https://registry.example/{package}/-/{name}-{version}.tgz"


CODEX_FEED = {
    "kind": "npm",
    "sources": ["https://registry.example"],
    "package": "@openai/codex",
}
CODEX_ENTRY = {
    "runner": "codex",
    "install": {
        "method": "hub",
        "params": {
            "version": "0.166.0",
            "releases": [CODEX_FEED],
            "artifacts": [
                {
                    "name": "codex",
                    "kind": "tar_gz",
                    "directory": "package",
                    "file": "@openai/codex/-/codex-{version}-linux-x64.tgz",
                    "digest": "sha512-linux-0.166.0",
                    "source_set": "npm",
                }
            ],
        },
    },
}
CODEX_MANIFEST = {"name": "codex", "platforms": {"linux-amd64": CODEX_ENTRY}}


def codex_document() -> dict:
    """@openai/codex as the registry's short document names it: the wrapper
    of each version, its platform builds as versions of their own, an alpha,
    and a version whose linux-x64 build is not published yet."""
    versions = {}
    for version, builds in (
        ("0.165.0", ("linux-x64", "darwin-arm64")),
        ("0.166.0", ("linux-x64", "darwin-arm64")),
        ("0.167.0", ("darwin-arm64",)),
        ("0.168.0-alpha.1", ("linux-x64",)),
    ):
        versions[version] = {
            "dist": {
                "integrity": f"sha512-wrapper-{version}",
                "tarball": tarball("@openai/codex", version),
            }
        }
        for build in builds:
            built = f"{version}-{build}"
            versions[built] = {
                "dist": {
                    "integrity": f"sha512-{build.split('-')[0]}-{version}",
                    "tarball": tarball("@openai/codex", built),
                }
            }
    return {"name": "@openai/codex", "versions": versions}


def codex_reader(tmp_path, monkeypatch):
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"codex": CODEX_MANIFEST}
    )
    fetcher = FakeDocuments(
        {
            "https://registry.example"
            + module_releases.NPM_PACKAGE_PATH.format(package="@openai/codex"): (
                codex_document()
            )
        }
    )
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")
    return ModuleReleaseReader(fetcher=fetcher, store=store), fetcher, store


def test_an_npm_feed_asks_for_the_short_document(tmp_path, monkeypatch):
    read, fetcher, _ = codex_reader(tmp_path, monkeypatch)

    read.read_entry(CODEX_MANIFEST, CODEX_ENTRY)

    ((url, headers, limit),) = fetcher.asked
    assert url == "https://registry.example/@openai/codex"
    assert headers == {"Accept": "application/vnd.npm.install-v1+json"}
    # @openai/codex's short document was 5.4 MB on 2026-11-04.
    assert limit >= 32 * 1024 * 1024


def test_an_npm_tarball_takes_the_integrity_of_the_version_whose_tarball_is_its_file(
    tmp_path, monkeypatch
):
    """Codex at 0.166.0 takes 0.166.0-linux-x64's integrity, never the
    wrapper's; a version whose build is not published yet is not listed,
    and an alpha is no version."""
    read, _, store = codex_reader(tmp_path, monkeypatch)

    listed = read.read_entry(CODEX_MANIFEST, CODEX_ENTRY)
    read.read()
    recipe = store.recipe("codex", {"os": "linux", "arch": "amd64"}, "0.165.0")

    assert listed == [
        {
            "version": "0.166.0",
            "artifacts": {"codex": {"digest": "sha512-linux-0.166.0"}},
        },
        {
            "version": "0.165.0",
            "artifacts": {"codex": {"digest": "sha512-linux-0.165.0"}},
        },
    ]
    assert recipe["params"]["version"] == "0.165.0"
    assert recipe["params"]["artifacts"][0]["digest"] == "sha512-linux-0.165.0"


def test_an_npm_tarball_of_a_version_above_latest_is_not_listed(tmp_path, monkeypatch):
    """Codex with ``latest`` at 0.165.0: 0.166.0's linux-x64 build is
    published and still not listed."""
    read, fetcher, _ = codex_reader(tmp_path, monkeypatch)
    (document,) = fetcher.documents.values()
    document["dist-tags"] = {"latest": "0.165.0"}

    listed = read.read_entry(CODEX_MANIFEST, CODEX_ENTRY)

    assert [row["version"] for row in listed] == ["0.165.0"]


def test_a_platform_package_feed_gives_each_version_its_own_tarball(
    tmp_path, monkeypatch
):
    """Claude Code: the feed of each platform's own package lists its
    versions, and each version's tarball names its integrity."""
    package = "@anthropic-ai/claude-code-linux-x64"
    entry = copy.deepcopy(CODEX_ENTRY)
    params = entry["install"]["params"]
    params["releases"] = [{**CODEX_FEED, "package": package}]
    params["artifacts"][0].update(
        name="claude_code",
        file=f"{package}/-/claude-code-linux-x64-{{version}}.tgz",
    )
    manifest = {"name": "claude_code", "platforms": {"linux-amd64": entry}}
    document = {
        "versions": {
            version: {
                "dist": {
                    "integrity": f"sha512-{version}",
                    "tarball": tarball(package, version),
                }
            }
            for version in ("2.1.311", "2.1.318")
        }
    }
    fetcher = FakeDocuments(
        {
            "https://registry.example"
            + module_releases.NPM_PACKAGE_PATH.format(package=package): document
        }
    )
    read = ModuleReleaseReader(
        fetcher=fetcher, store=ModuleReleaseStore(path=tmp_path / "releases.json")
    )

    assert read.read_entry(manifest, entry) == [
        {
            "version": "2.1.318",
            "artifacts": {"claude_code": {"digest": "sha512-2.1.318"}},
        },
        {
            "version": "2.1.311",
            "artifacts": {"claude_code": {"digest": "sha512-2.1.311"}},
        },
    ]


def test_a_person_s_package_is_one_whose_details_say_no_mark():
    assert is_persons_package({"has_package_mark": False}) is True
    assert is_persons_package({"has_package_mark": True}) is False
    assert is_persons_package({"version": "6.1.3"}) is False
    assert is_persons_package({}) is False


def test_a_person_s_package_has_the_one_version_the_machine_reports():
    assert persons_versions("6.1.3", "6.1.4") == [
        {"version": "6.1.3", "is_tested": False, "is_untested": False}
    ]
    assert persons_versions("6.2.0", "6.1.4") == [
        {"version": "6.2.0", "is_tested": False, "is_untested": True}
    ]
    assert persons_versions("6.1.4", "6.1.4") == [
        {"version": "6.1.4", "is_tested": True, "is_untested": False}
    ]
    assert persons_versions("", "6.1.4") == []


def test_the_modules_with_a_feed_are_those_with_an_entry_not_locked():
    from neutrino_hub.modules.devices.module_releases import modules_with_feeds

    named = modules_with_feeds()

    assert {"gitea", "cloudcli", "ayakaleaf", "dsh"} <= named
    assert not {"samba", "terminal", "hermes_webui"} & named


# A module of a server archive and a front end the hub makes from its deb.
WEB_FEED = {
    "kind": "github",
    "sources": ["https://api.example"],
    "repository": "acme/desk",
    "tag": "v{version}",
}
WEB_ENTRY = {
    "runner": "webdesk",
    "install": {
        "method": "hub",
        "params": {
            "version": "2.0",
            "releases": [WEB_FEED],
            "artifacts": [
                {
                    "name": "server",
                    "kind": "tar_gz",
                    "directory": "server",
                    "file": "server-{version}.tar.gz",
                    "digest": "sha256:" + "1" * 64,
                    "sources": ["https://vendor.example/v{version}/{file}"],
                },
                {
                    "name": "front",
                    "kind": "tar_gz",
                    "directory": "dist",
                    "digest": "git-tree:" + "2" * 40,
                    "recipe": "openidea_frontend",
                    "from": {
                        "file": "desk_{version}_amd64.deb",
                        "digest": "sha256:" + "3" * 64,
                        "sources": ["https://vendor.example/v{version}/{file}"],
                    },
                },
            ],
            "verify": "true",
            "uninstall": {"post_uninstall": [], "is_data_kept": True},
        },
    },
}
WEB_MANIFEST = {
    "name": "webdesk",
    "title": "Web desk",
    "platforms": {"linux": WEB_ENTRY},
}
SERVER_21 = "sha256:" + "4" * 64
DEB_21 = "sha256:" + "5" * 64


def web_feed_answer(feed: dict) -> dict:
    """The GitHub feed's answer: 2.1 with both files, 2.2 without its deb."""
    return {
        "2.1": {
            "server-2.1.tar.gz": {"digest": SERVER_21},
            "desk_2.1_amd64.deb": {"digest": DEB_21},
        },
        "2.2": {"server-2.2.tar.gz": {"digest": SERVER_21}},
    }


def test_a_made_file_lists_its_upstream_digest_and_its_recipe_names_the_made_tree(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"webdesk": WEB_MANIFEST}
    )
    monkeypatch.setattr(made_files, "AGENT_MODULE_CACHE_DIR", tmp_path / "cache")
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")
    reader = ModuleReleaseReader(fetcher=None, store=store)
    monkeypatch.setattr(reader, "_read_feed", web_feed_answer)

    listed = reader.read_entry(WEB_MANIFEST, WEB_ENTRY)
    store.replace({"webdesk": {"linux": listed}})
    unmade = store.recipe("webdesk", {"os": "linux"}, "2.1")
    names = store.unmade("webdesk", {"os": "linux"}, "2.1")
    made_files.record_made("openidea_frontend", DEB_21, "git-tree:" + "6" * 40)
    recipe = store.recipe("webdesk", {"os": "linux"}, "2.1")

    assert listed == [
        {
            "version": "2.1",
            "artifacts": {
                "server": {"digest": SERVER_21},
                "front": {"from": {"digest": DEB_21}},
            },
        }
    ]
    assert unmade is None
    assert names == ["front"]
    assert store.unmade("webdesk", {"os": "linux"}, "2.1") == []
    assert store.unmade("webdesk", {"os": "linux"}, "2.0") == []
    assert store.unmade("webdesk", {"os": "linux"}, "9.9") == []
    assert recipe["params"]["artifacts"] == [
        {
            "name": "server",
            "kind": "tar_gz",
            "digest": SERVER_21,
            "directory": "server",
        },
        {
            "name": "front",
            "kind": "tar_gz",
            "digest": "git-tree:" + "6" * 40,
            "directory": "dist",
        },
    ]


# The publishers' own answers, read on 2026-12-26.
FEEDS_DIR = pathlib.Path(__file__).parent / "release_feeds"
GROK_SOURCE = "https://api2.cursor.sh"
GROK_LINUX_364 = (
    "https://downloads.cursor.com/production/5bc9968f8fd296fb222e9752a5194c9ae05aa76c"
    "/linux/x64/Cursor-3.36.4-x86_64.AppImage"
)
GROK_MAC_3519 = (
    "https://downloads.cursor.com/production/ce2cef4f36f84f4b6763c85bedfaa51fca51ce9c"
    "/darwin/arm64/GrokBuild-darwin-arm64.dmg"
)
GROK_WINDOWS_3519 = (
    "https://downloads.cursor.com/production/ce2cef4f36f84f4b6763c85bedfaa51fca51ce9c"
    "/win32/x64/system-setup/GrokBuildSetup-x64-3.35.19.exe"  # scan: allow
)
ZCODE_SOURCE = "https://cdn-zcode.z.ai/zcode/electron/releases"
ZCODE_PAGE = "https://zcode.z.ai/cn"


def grok_lines() -> dict:
    """Each line's download link, by its path, to the address it led to."""
    held = json.loads((FEEDS_DIR / "grok_build_lines.json").read_text())
    return {item["link"]: item["address"] for item in held}


class FakeAddresses:
    """The fetcher's redirect call, answered from a table of paths."""

    def __init__(self, targets: dict):
        self.targets = dict(targets)
        self.asked: list = []

    def final_address(self, *, file, source):
        self.asked.append(source)
        path = source.removeprefix(GROK_SOURCE)
        if path not in self.targets:
            raise DownloadFailedError(file, [{"source": source, "reason": "http_404"}])
        return self.targets[path]


def grok_manifest(platform_key: str, platform: str, file: str) -> dict:
    return {
        "name": "grok_build_desktop",
        "platforms": {
            platform_key: {
                "runner": "grok_build_desktop",
                "install": {
                    "method": "hub",
                    "params": {
                        "version": "3.36.4",
                        "releases": [
                            {
                                "kind": "cursor_download",
                                "sources": [GROK_SOURCE],
                                "platform": platform,
                            }
                        ],
                        "artifacts": [
                            {
                                "name": "app",
                                "kind": "dmg",
                                "member": "Grok Build.app",
                                "file": file,
                                "digest": unchecked_digest("https://tested.example"),
                                "sources": ["https://tested.example/{file}"],
                            }
                        ],
                    },
                },
            }
        },
    }


def test_a_grok_build_address_names_its_commit_and_the_version_its_file_names():
    assert parse_cursor_address(GROK_LINUX_364) == (
        "5bc9968f8fd296fb222e9752a5194c9ae05aa76c",  # scan: allow
        "3.36.4",
    )
    assert parse_cursor_address(GROK_WINDOWS_3519)[1] == "3.35.19"
    assert parse_cursor_address(GROK_MAC_3519) == (
        "ce2cef4f36f84f4b6763c85bedfaa51fca51ce9c",  # scan: allow
        "",
    )
    with pytest.raises(ValueError):
        parse_cursor_address("https://cursor.com/download")


def test_the_grok_build_lines_run_down_within_the_newest_major_version():
    assert cursor_lines("3.36.4", 10) == [f"3.{minor}" for minor in range(36, 26, -1)]
    assert cursor_lines("2.1.7", 10) == ["2.1", "2.0"]
    with pytest.raises(ValueError):
        cursor_lines("3", 10)


def test_a_grok_build_feed_lists_each_line_s_build_by_its_address_and_no_digest(
    tmp_path, monkeypatch
):
    """A macOS file names no version: the line's Linux file names it, and
    the line is listed only where both links name one commit."""
    monkeypatch.setattr(
        module_releases,
        "load_module_manifests",
        lambda: {
            "grok_build_desktop": grok_manifest(
                "darwin-arm64", "darwin-arm64", "GrokBuild-darwin-arm64.dmg"
            )
        },
    )
    targets = grok_lines()
    # A line whose macOS link leads to another commit than its Linux link.
    targets["/updates/download/golden/darwin-arm64/cursor/3.34"] = GROK_MAC_3519
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")

    ModuleReleaseReader(fetcher=FakeAddresses(targets), store=store).read()
    listed = {
        item["version"]: item["artifacts"]["app"]
        for item in store.listed(
            "grok_build_desktop", {"os": "darwin", "arch": "arm64"}
        )
    }

    assert list(listed) == [
        "3.36.4",
        "3.35.19",
        "3.33.38",
        "3.32.25",
        "3.31.15",
        "3.30.14",
        "3.29.15",
        "3.28.7",
        "3.27.22",
    ]
    assert listed["3.35.19"] == {
        "digest": unchecked_digest(GROK_MAC_3519),
        "sources": [GROK_MAC_3519],
    }
    recipe = store.recipe(
        "grok_build_desktop", {"os": "darwin", "arch": "arm64"}, "3.35.19"
    )
    assert recipe["params"]["artifacts"][0]["digest"] == unchecked_digest(GROK_MAC_3519)


def test_a_grok_build_feed_reads_each_link_once_in_one_read(tmp_path, monkeypatch):
    monkeypatch.setattr(
        module_releases,
        "load_module_manifests",
        lambda: {
            "grok_build_desktop": grok_manifest(
                "linux-amd64", "linux-x64", "Cursor-{version}-x86_64.AppImage"
            )
        },
    )
    fetcher = FakeAddresses(grok_lines())
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")

    ModuleReleaseReader(fetcher=fetcher, store=store).read()

    assert len(fetcher.asked) == len(set(fetcher.asked)) == 11
    assert store.listed("grok_build_desktop", {"os": "linux", "arch": "amd64"})[0][
        "artifacts"
    ]["app"]["sources"] == [GROK_LINUX_364]


def test_a_grok_build_feed_whose_newest_link_fails_reads_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(
        module_releases,
        "load_module_manifests",
        lambda: {
            "grok_build_desktop": grok_manifest(
                "linux-amd64", "linux-x64", "Cursor-{version}-x86_64.AppImage"
            )
        },
    )
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")

    ModuleReleaseReader(fetcher=FakeAddresses({}), store=store).read()

    assert store.read_at() == ""


def test_zcode_s_page_lists_every_version_it_links_for_the_platform():
    body = (FEEDS_DIR / "zcode_page.html").read_bytes()

    assert parse_zcode_page(body, [ZCODE_SOURCE], "linux-x64") == [
        "4.2.1",
        "4.2.0",
        "4.1.2",
    ]
    assert parse_zcode_page(body, [ZCODE_SOURCE + "/"], "windows-x64")[0] == "4.2.1"
    with pytest.raises(ValueError):
        parse_zcode_page(body, [ZCODE_SOURCE], "freebsd-x64")
    with pytest.raises(ValueError):
        parse_zcode_page(body, ["https://other.example"], "linux-x64")


def test_a_latest_yml_names_its_version_and_each_file_s_sha512():
    version, files = parse_electron_latest(
        (FEEDS_DIR / "zcode_4.2.1_linux-x64_latest.yml").read_bytes()
    )
    _, mac = parse_electron_latest(
        (FEEDS_DIR / "zcode_4.2.1_macos-arm64_latest.yml").read_bytes()
    )

    assert version == "4.2.1"
    assert list(files) == [
        "ZCode-4.2.1-linux-x64.AppImage",
        "ZCode-4.2.1-linux-x64.deb",
        "ZCode-4.2.1-linux-x64.rpm",
        "ZCode-4.2.1-linux-x64.pkg.tar.zst",
    ]
    assert files["ZCode-4.2.1-linux-x64.AppImage"] == (
        "sha512-R1j5h9mI0sftGyHjVgGjg8nBczY3DeQIMlqbCHRW9jq00yg3CQp2RDhDxomhhH66i47"  # scan: allow
        "+M6TpPn9TkBlSOo417w=="
    )
    assert list(mac) == ["ZCode-4.2.1-mac-arm64.zip", "ZCode-4.2.1-mac-arm64.dmg"]
    with pytest.raises(ValueError):
        parse_electron_latest(b"version: 4.2.1\nfiles:\n  - url: a.exe\n")
    with pytest.raises(ValueError):
        parse_electron_latest(b"<html>an error page</html>")


class FakeBodies:
    """The fetcher's document call, answered with the bytes of a table of addresses."""

    def __init__(self, bodies: dict):
        self.bodies = dict(bodies)
        self.asked: list = []

    def fetch_document(self, *, file, sources, parse, headers=None, limit=0):
        for url in sources:
            self.asked.append(url)
            if url in self.bodies:
                return parse(self.bodies[url]), url
        raise DownloadFailedError(file, [])


def zcode_manifest() -> dict:
    return {
        "name": "zcode",
        "platforms": {
            "linux-amd64": {
                "runner": "zcode",
                "install": {
                    "method": "hub",
                    "params": {
                        "version": "4.2.1",
                        "releases": [
                            {
                                "kind": "zcode_cdn",
                                "sources": [ZCODE_SOURCE],
                                "platform": "linux-x64",
                                "page": ZCODE_PAGE,
                            }
                        ],
                        "artifacts": [
                            {
                                "name": "app",
                                "kind": "appimage",
                                "file": "ZCode-{version}-linux-x64.AppImage",
                                "digest": "sha512-tested",
                                "sources": [
                                    ZCODE_SOURCE + "/{version}/linux-x64/{file}"
                                ],
                            }
                        ],
                    },
                },
            }
        },
    }


def test_a_zcode_feed_gives_each_version_the_sha512_of_its_file(tmp_path, monkeypatch):
    """4.2.0's ``latest.yml`` is not served and 4.1.2's names another
    version: both are left out."""
    monkeypatch.setattr(
        module_releases, "load_module_manifests", lambda: {"zcode": zcode_manifest()}
    )
    latest = (FEEDS_DIR / "zcode_4.2.1_linux-x64_latest.yml").read_bytes()
    fetcher = FakeBodies(
        {
            ZCODE_PAGE: (FEEDS_DIR / "zcode_page.html").read_bytes(),
            ZCODE_SOURCE + "/4.2.1/linux-x64/latest.yml": latest,
            ZCODE_SOURCE + "/4.1.2/linux-x64/latest.yml": latest,
        }
    )
    store = ModuleReleaseStore(path=tmp_path / "module_releases.json")

    ModuleReleaseReader(fetcher=fetcher, store=store).read()
    listed = store.listed("zcode", {"os": "linux", "arch": "amd64"})

    assert [item["version"] for item in listed] == ["4.2.1"]
    _, files = parse_electron_latest(latest)
    digest = files["ZCode-4.2.1-linux-x64.AppImage"]
    assert listed[0]["artifacts"] == {"app": {"digest": digest}}
    assert store.artifact_sources(
        "zcode", {"os": "linux", "arch": "amd64"}, "app", digest
    ) == [ZCODE_SOURCE + "/4.2.1/linux-x64/ZCode-4.2.1-linux-x64.AppImage"]
