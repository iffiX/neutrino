"""Each module's versions as its publisher's feeds listed them.

A ``hub`` or ``container`` entry names ``releases``, the feeds the hub reads
once a day (module_install.md, "Module versions"): the first lists the
versions, each read as a dotted number, newest first, and each artifact takes
its digest from the feed whose release holds its file. An ``oci`` feed gives
the digest the registry names for each tag to the image whose sources name
the feed's repository, and every other image keeps its own. An ``npm`` feed
reads the registry's short document of its package: an ``npm`` artifact of
the package takes the integrity of the version itself, and a ``tar_gz``
artifact the integrity of the version whose ``dist.tarball`` path is the
artifact's file, such as Codex's ``0.166.0-linux-x64`` at 0.166.0; it lists
no version above the package's ``latest``. A ``cursor_download`` feed reads
the download links of the Grok Build desktop app's newest lines, each the
address of one build with no digest; a ``zcode_cdn`` feed reads the versions
ZCode's download page links to, and each version's ``latest.yml`` on the
CDN, which names each file's SHA-512. What was read is kept
in ``module_releases.json`` under the state root, ``{read_at, modules:
{<module>: {<platform key>: [{version, artifacts: {<name>: {digest,
sources}}}]}}, feeds: {<module>: {<platform key>: <the entry's releases>}}}``,
and a version is listed for a platform only when every
artifact of its entry whose file names ``{version}`` was found in it. A list
read from feeds other than the ones its entry names now lists no version,
and makes the next read due at once. A
module whose entry names no ``releases``, and every ``agent``, ``builtin``
and ``system`` entry, has one version, its tested one, locked. A person's
software, which the machine reports with ``has_package_mark`` false in its
details, has one version too, the one the machine reports, locked.

The parsers are pure functions of a feed's answer; the store reads and
writes the file; the reader drives the fetcher over every manifest, every
module on a thread of its own, and writes each module's lists as its read
ends.
"""

import base64
import binascii
import functools
import hashlib
import json
import logging
import queue
import re
import threading
import urllib.parse
from datetime import datetime, timezone

from neutrino_hub.exceptions import DownloadFailedError
from neutrino_hub.modules.channel.constants import CHANNEL_MODULE_STATE_RUNNING
from neutrino_hub.modules.devices.constants import (
    DEVICE_ARTIFACT_KIND_NPM,
    DEVICE_FEED_ARTIFACT_KEY,
    DEVICE_FEED_MIN_RELEASE_KEY,
    DEVICE_FEED_PRERELEASE_KEY,
    DEVICE_METHOD_AGENT,
    DEVICE_METHOD_BUILTIN,
    DEVICE_METHOD_SYSTEM,
    DEVICE_MODULE_RELEASES_LISTING_LIMIT_BYTES,
    DEVICE_MODULE_RELEASES_PATH,
    DEVICE_MODULE_RELEASES_VERSIONS_MAX,
)
from neutrino_hub.modules.devices.made_files import made_digest
from neutrino_hub.modules.devices.manifests import (
    artifact_file,
    artifact_sources,
    entry_artifacts,
    entry_method,
    entry_params,
    entry_version,
    is_made_artifact,
    load_module_manifests,
    module_recipe,
    release_parts,
    resolve_platform_entry,
    version_parts,
)
from neutrino_hub.utils.constants import UTILS_SOURCE_VERSION
from neutrino_hub.utils.json_file import write_generated
from neutrino_hub.utils.source_fetch import INTEGRITY_BYTES, unchecked_digest

LOGGER = logging.getLogger(__name__)

FEED_GITHUB = "github"
FEED_VSCODE_UPDATE = "vscode_update"
FEED_OCI = "oci"
FEED_NPM = "npm"
FEED_CURSOR_DOWNLOAD = "cursor_download"
FEED_ZCODE_CDN = "zcode_cdn"
# What a version looks like: a dotted number, as module_install.md reads a tag.
VERSION_PATTERN = re.compile(r"^\d+(\.\d+)*$")
# A version before a release, as an npm feed that names
# ``is_prerelease_listed`` lists it: a dotted number, ``-`` and its stage,
# such as ``0.3.0-rc.4``.
PRERELEASE_PATTERN = re.compile(r"^\d+(\.\d+)*-[0-9A-Za-z]+(\.[0-9A-Za-z]+)*$")
# The documents each feed kind reads under its sources.
GITHUB_RELEASES_PATH = "/repos/{repository}/releases?per_page=100"
VSCODE_RELEASES_PATH = "/api/releases/stable"
VSCODE_VERSION_PATH = "/api/versions/{version}/{platform}/stable"
OCI_TAGS_PATH = "/v2/{repository}/tags/list"
OCI_MANIFEST_PATH = "/v2/{repository}/manifests/{tag}"
OCI_BASE_PATH = "/v2/"
# The manifests an image's tag names: an index of every architecture, as
# OCI and Docker each write it.
OCI_INDEX_TYPES = (
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
)
# A registry's bearer challenge: ``Bearer realm="…",service="…"``.
BEARER_FIELD_PATTERN = re.compile(r'(\w+)="([^"]*)"')
NPM_PACKAGE_PATH = "/{package}"
# The registry's short document of a package, which still holds each
# version's ``dist``.
NPM_SHORT_DOCUMENT_HEADERS = {"Accept": "application/vnd.npm.install-v1+json"}
# What leads a version string: its dotted number, ``0.166.0`` of
# ``0.166.0-linux-x64``.
VERSION_HEAD_PATTERN = re.compile(r"^\d+(\.\d+)*")
# How many of Microsoft's newest releases are read for their hash, and of a
# registry's newest tags for their digest, since each one is a document of
# its own.
VSCODE_VERSIONS_READ = 10
OCI_VERSIONS_READ = 10
# The download link of one line of the Grok Build desktop app: the newest
# build of a minor version such as ``3.35``, or of ``latest``. It redirects
# to the build's file under ``/production/<commit>/``, as the app's download
# page links it.
CURSOR_LINE_PATH = "/updates/download/golden/{platform}/cursor/{line}"
CURSOR_LATEST_LINE = "latest"
# The platform whose file names its version in every line, as
# ``Cursor-3.36.4-x86_64.AppImage``; a macOS file names none.
CURSOR_VERSION_PLATFORM = "linux-x64"
# How many lines are read, the newest first.
CURSOR_LINES_READ = 10
# The commit a build's address names, and the version its file names.
CURSOR_COMMIT_PATTERN = re.compile(r"/production/([0-9a-f]{40})/")
CURSOR_FILE_VERSION_PATTERN = re.compile(r"-(\d+(?:\.\d+)+)[-.]")
# One version's ``latest.yml`` under ZCode's CDN, and how many of the newest
# versions are read for it.
ZCODE_LATEST_PATH = "/{version}/{platform}/latest.yml"
ZCODE_VERSIONS_READ = 10
# A comment after a value in a YAML line.
YAML_COMMENT_PATTERN = re.compile(r"\s+#.*$")
# The methods whose version is locked at the tested one.
LOCKED_METHODS = (DEVICE_METHOD_AGENT, DEVICE_METHOD_BUILTIN, DEVICE_METHOD_SYSTEM)


def tag_pattern(template: str) -> re.Pattern:
    """The pattern a feed's tag template matches, the version captured.

    Args:
        template: The feed's ``tag``, such as ``v{version}``.

    Returns:
        A pattern whose first group is the version.
    """
    head, _, tail = template.partition(UTILS_SOURCE_VERSION)
    return re.compile(f"^{re.escape(head)}(.+){re.escape(tail)}$")


def parse_github_releases(document, template: str) -> dict:
    """The versions a GitHub releases listing names, with each asset's digest.

    Args:
        document: The API's answer, a list of releases.
        template: The feed's ``tag``.

    Returns:
        Version to ``{asset name: digest}``, drafts and prereleases left out,
        a tag that is no dotted number left out, an asset with no digest
        left out.

    Raises:
        ValueError: When the document is not a list of releases.
    """
    if not isinstance(document, list):
        raise ValueError("a releases listing is a list")
    pattern = tag_pattern(template)
    versions: dict = {}
    for release in document:
        if not isinstance(release, dict):
            continue
        if release.get("draft") or release.get("prerelease"):
            continue
        match = pattern.match(str(release.get("tag_name", "") or ""))
        if match is None or not VERSION_PATTERN.match(match.group(1)):
            continue
        assets = {}
        for asset in release.get("assets") or []:
            if not isinstance(asset, dict):
                continue
            digest = str(asset.get("digest", "") or "")
            name = str(asset.get("name", "") or "")
            if name and digest:
                assets[name] = {"digest": digest}
        versions[match.group(1)] = assets
    return versions


def parse_vscode_releases(document) -> list:
    """The versions Microsoft's stable list names, newest first.

    Args:
        document: The API's answer, a list of version strings.

    Returns:
        The versions that are dotted numbers, in the list's order.

    Raises:
        ValueError: When the document is not a list.
    """
    if not isinstance(document, list):
        raise ValueError("a release list is a list")
    return [str(item) for item in document if VERSION_PATTERN.match(str(item))]


def parse_vscode_version(document) -> dict:
    """One version's file for one platform, as Microsoft's version document gives it.

    Args:
        document: The API's answer for one version and platform.

    Returns:
        ``{digest, sources}``: ``sha256:`` and the document's ``sha256hash``,
        and its ``url`` as the one source.

    Raises:
        ValueError: When the document names no hash or url.
    """
    if not isinstance(document, dict):
        raise ValueError("a version document is an object")
    digest = str(document.get("sha256hash", "") or "")
    url = str(document.get("url", "") or "")
    if not digest or not url:
        raise ValueError("a version document names sha256hash and url")
    return {"digest": f"sha256:{digest}", "sources": [url]}


def parse_oci_tags(document, template: str) -> list:
    """The versions a registry's tag list names.

    Args:
        document: The registry's answer, ``{name, tags}``.
        template: The feed's ``tag``.

    Returns:
        The versions whose tag matches the template and is a dotted number.

    Raises:
        ValueError: When the document names no tags.
    """
    if not isinstance(document, dict) or not isinstance(document.get("tags"), list):
        raise ValueError("a tag list names tags")
    pattern = tag_pattern(template)
    versions = []
    for tag in document["tags"]:
        match = pattern.match(str(tag))
        if match is not None and VERSION_PATTERN.match(match.group(1)):
            versions.append(match.group(1))
    return versions


def oci_index_digest(body: bytes) -> str:
    """The digest of an image index as a registry served it.

    Args:
        body: The manifest's bytes, as the registry sent them.

    Returns:
        ``sha256:`` and the SHA-256 of the bytes.

    Raises:
        ValueError: When the bytes are not an index of every architecture.
    """
    try:
        document = json.loads(body)
    except ValueError as error:
        raise ValueError(f"a manifest is JSON: {error}") from error
    if (
        not isinstance(document, dict)
        or document.get("mediaType") not in OCI_INDEX_TYPES
    ):
        raise ValueError("a tag names an index of every architecture")
    return "sha256:" + hashlib.sha256(body).hexdigest()


def bearer_token_address(challenge: str, repository: str) -> str:
    """Where a registry hands an anonymous token for pulling one repository.

    Args:
        challenge: The ``WWW-Authenticate`` of the registry's 401.
        repository: The repository, such as ``ayaka-notes/overleaf-pro``.

    Returns:
        The realm with ``service`` and ``scope`` in its query; empty for a
        challenge that is no bearer one or names no realm.
    """
    if not challenge.lower().startswith("bearer "):
        return ""
    fields = dict(BEARER_FIELD_PATTERN.findall(challenge))
    realm = fields.pop("realm", "")
    if not realm.startswith("https://"):
        return ""
    fields["scope"] = f"repository:{repository}:pull"
    return f"{realm}?{urllib.parse.urlencode(fields)}"


def parse_npm_package(document, *, is_prerelease_listed: bool = False) -> dict:
    """The versions an npm package document names, with each one's integrity.

    Args:
        document: The registry's answer for the package.
        is_prerelease_listed: Whether a version before a release, such as
            ``0.3.0-rc.4``, is listed beside the dotted numbers.

    Returns:
        Version to its ``dist.integrity``, versions that are dotted numbers
        alone, or such versions too where asked, none above the one
        ``dist-tags`` name ``latest``; every such version where ``latest``
        is absent or not one of them.

    Raises:
        ValueError: When the document names no versions.
    """
    if not isinstance(document, dict) or not isinstance(document.get("versions"), dict):
        raise ValueError("a package document names versions")

    def is_listed(version: str) -> bool:
        return bool(
            VERSION_PATTERN.match(version)
            or (is_prerelease_listed and PRERELEASE_PATTERN.match(version))
        )

    tags = document.get("dist-tags")
    latest = str(tags.get("latest", "") or "") if isinstance(tags, dict) else ""
    ceiling = release_parts(latest) if is_listed(latest) else None
    found = {}
    for version, entry in document["versions"].items():
        if not is_listed(str(version)) or not isinstance(entry, dict):
            continue
        if ceiling is not None and release_parts(str(version)) > ceiling:
            continue
        integrity = str((entry.get("dist") or {}).get("integrity", "") or "")
        if integrity:
            found[str(version)] = integrity
    return found


def parse_npm_tarballs(document) -> dict:
    """The tarball of every version an npm package document names, with its integrity.

    Args:
        document: The registry's answer for the package.

    Returns:
        Each version's ``dist.tarball`` path, with no leading ``/``, to
        ``(version, integrity)``; every version, a platform build and an
        alpha among them.

    Raises:
        ValueError: When the document names no versions.
    """
    if not isinstance(document, dict) or not isinstance(document.get("versions"), dict):
        raise ValueError("a package document names versions")
    found = {}
    for version, entry in document["versions"].items():
        if not isinstance(entry, dict):
            continue
        dist = entry.get("dist") or {}
        integrity = str(dist.get("integrity", "") or "")
        path = urllib.parse.urlsplit(str(dist.get("tarball", "") or "")).path
        if integrity and path:
            found[path.lstrip("/")] = (str(version), integrity)
    return found


def parse_cursor_address(address: str) -> tuple:
    """The commit and the version one build's address names. Pure.

    Args:
        address: Where a line's download link leads, such as
            ``https://downloads.cursor.com/production/<commit>/linux/x64/Cursor-3.36.4-x86_64.AppImage``.

    Returns:
        ``(commit, version)``; the version empty for a file that names
        none, as a macOS disk image.

    Raises:
        ValueError: When the address names no commit.
    """
    path = urllib.parse.urlsplit(address).path
    commit = CURSOR_COMMIT_PATTERN.search(path)
    if commit is None:
        raise ValueError(f"{address!r} names no build")
    found = CURSOR_FILE_VERSION_PATTERN.search(path.rsplit("/", 1)[-1])
    return commit.group(1), found.group(1) if found else ""


def cursor_lines(newest: str, count: int) -> list:
    """The lines read below and with the newest version, newest first. Pure.

    Args:
        newest: The newest version, such as ``3.36.4``.
        count: How many lines at most.

    Returns:
        Its minor version and the ones below it within its major version,
        such as ``["3.36", "3.35", …]``.

    Raises:
        ValueError: For a version that is no dotted number of two parts or
            more.
    """
    parts = newest.split(".")
    if len(parts) < 2 or not VERSION_PATTERN.match(newest):
        raise ValueError(f"{newest!r} is no version of a line")
    major, minor = parts[0], int(parts[1])
    return [f"{major}.{line}" for line in range(minor, max(minor - count, -1), -1)]


def parse_zcode_page(body: bytes, sources: list, platform: str) -> list:
    """The versions ZCode's download page links one platform's ``latest.yml`` of.

    Args:
        body: The page.
        sources: The feed's CDN addresses, under which a link names
            ``/<version>/<platform>/latest.yml``.
        platform: The CDN's folder of the platform, such as ``linux-x64``.

    Returns:
        Each version a link names, once each.

    Raises:
        ValueError: When the page links none.
    """
    text = body.decode("utf-8", "replace")
    found = []
    for source in sources:
        pattern = re.compile(
            re.escape(str(source).rstrip("/"))
            + r"/(\d+(?:\.\d+)*)/"
            + re.escape(platform)
            + r"/latest\.yml"
        )
        for version in pattern.findall(text):
            if version not in found:
                found.append(version)
    if not found:
        raise ValueError(f"the page links no latest.yml of {platform}")
    return found


def parse_electron_latest(body: bytes) -> tuple:
    """The version and each file's SHA-512 an electron-builder ``latest.yml`` names.

    The document is read line by line: ``version`` at the top, and under
    ``files`` each ``- url`` with its ``sha512``, in base64; a comment after
    a value is left out.

    Args:
        body: The document.

    Returns:
        ``(version, {file: "sha512-<base64>"})``, a file whose SHA-512 is no
        64 bytes in base64 left out.

    Raises:
        ValueError: When the document names no version or no file.
    """
    version = ""
    files: dict = {}
    is_in_files = False
    current = ""
    for line in body.decode("utf-8", "replace").splitlines():
        line = YAML_COMMENT_PATTERN.sub("", line)
        if line and not line[0].isspace():
            key, _, value = line.partition(":")
            is_in_files = key == "files"
            if key == "version":
                version = value.strip().strip("'\"")
            continue
        if not is_in_files:
            continue
        item = line.strip()
        if item.startswith("- "):
            item = item[2:].strip()
            current = ""
        key, _, value = item.partition(":")
        value = value.strip().strip("'\"")
        if key == "url":
            current = value
        elif key == "sha512" and current and _is_sha512(value):
            files[current] = f"sha512-{value}"
    if not version or not files:
        raise ValueError("a latest.yml names its version and its files")
    return version, files


def _is_sha512(value: str) -> bool:
    """Whether a value is a SHA-512 in base64."""
    try:
        return len(base64.b64decode(value, validate=True)) == INTEGRITY_BYTES
    except (binascii.Error, ValueError):
        return False


def sorted_versions(versions, min_release: str = "") -> list:
    """Versions newest first, none below a floor.

    Args:
        versions: The versions, dotted numbers or versions before a release.
        min_release: The lowest dotted number listed, compared by its number
            alone, so ``0.3.0`` keeps ``0.3.0-rc.4``; empty lists every one.

    Returns:
        The versions ordered by :func:`release_parts`, the highest first.
    """
    floor = version_parts(min_release) if min_release else None
    return sorted(
        {
            version
            for version in versions
            if floor is None or version_parts(version.split("-", 1)[0]) >= floor
        },
        key=release_parts,
        reverse=True,
    )


def is_locked(manifest: dict, entry: "dict | None") -> bool:
    """Whether a module's version is locked at its tested one on one platform.

    Args:
        manifest: The module's manifest.
        entry: Its entry for the platform.

    Returns:
        True for an ``agent``, ``builtin`` or ``system`` entry, for a
        ``container`` or ``hub`` entry that names no ``releases``, a ``hub``
        entry that names a ``uv_lock`` among them, and for no entry.
    """
    method = entry_method(entry)
    if not method or method in LOCKED_METHODS:
        return True
    return not entry_params(entry).get("releases")


def modules_with_feeds() -> set:
    """Every module whose manifest names a feed on some platform.

    Returns:
        The names of the modules with an entry that is not locked.
    """
    return {
        name
        for name, manifest in load_module_manifests().items()
        for entry in (manifest.get("platforms") or {}).values()
        if not is_locked(manifest, entry)
    }


def is_persons_package(details: dict) -> bool:
    """Whether a machine reports a module's software as the person's.

    Args:
        details: The module's details as the machine last reported them.

    Returns:
        True when they say ``has_package_mark`` is false, as Containers'
        on a person's Podman; False with no such field, an earlier agent's.
    """
    return details.get("has_package_mark") is False


def reported_newest_run(row: dict) -> str:
    """The newest version a module has run at, as one report row of it says.

    Args:
        row: The module's row in the machine's last report.

    Returns:
        The newer of the row's ``newest_run`` and, on a row reading
        ``running``, the version it reports; empty while neither names one.
    """
    row = row if isinstance(row, dict) else {}
    details = row.get("details")
    details = details if isinstance(details, dict) else {}
    found = [str(row.get("newest_run") or "")]
    if str(row.get("state") or "") == CHANNEL_MODULE_STATE_RUNNING:
        found.append(str(row.get("version") or details.get("version") or ""))
    found = [version for version in found if version]
    return max(found, key=release_parts) if found else ""


def is_version_listed(releases, module: str, platform: dict, version: str) -> bool:
    """Whether the feeds list one version of a module for a platform.

    Args:
        releases: The feeds as last read; None lists nothing.
        module: The module.
        platform: The tuple the machine reported.
        version: The version.

    Returns:
        True when the feeds give a recipe of that version.
    """
    return (
        releases is not None and releases.recipe(module, platform, version) is not None
    )


def floored_version(
    manifest: dict, chosen: str, tested: str, newest_run: str, is_listed
) -> tuple:
    """The version a machine's state names for a module, never older than its newest run.

    Args:
        manifest: The module's manifest.
        chosen: The machine's choice in ``modules.json``; empty follows the
            tested version.
        tested: The tested version of the machine's platform entry.
        newest_run: The newest version the module has run at; empty for none.
        is_listed: Called with a version; whether the feeds list it for the
            machine's platform.

    Returns:
        ``(version, is_held)``: the version to send, empty for the tested
        one, the newest run's in place of an older one on a module whose
        manifest says ``is_data_forward_only``; and whether the module is
        held, its newest run listed nowhere.
    """
    target = chosen or tested
    if manifest.get("is_data_forward_only") is not True:
        return chosen, False
    if not newest_run or not target:
        return chosen, False
    if release_parts(target) >= release_parts(newest_run):
        return chosen, False
    if newest_run == tested:
        return "", False
    if is_listed(newest_run):
        return newest_run, False
    return chosen, True


def persons_versions(installed: str, tested: str) -> list:
    """The one version of a person's software: the one the machine reports.

    Args:
        installed: The version the machine reports.
        tested: The tested version.

    Returns:
        ``[{version, is_tested, is_untested}]``; empty while the machine
        reports none.
    """
    return [_version_row(installed, tested)] if installed else []


class ModuleReleaseStore:
    """Reads and writes what the feeds listed, under the state root."""

    def __init__(self, *, path=None):
        """
        Args:
            path: The file; the state root's when None.
        """
        self._path = path or DEVICE_MODULE_RELEASES_PATH

    def read_at(self) -> str:
        """When the feeds were last read, in ISO 8601; empty before the first."""
        return str(self._read().get("read_at", "") or "")

    def modules_without_list(self, names) -> set:
        """The modules among these that hold no version list on any platform.

        Args:
            names: The module names.

        Returns:
            Each name with no non-empty list kept from the feeds its entry
            names now.
        """
        held = self._read()
        modules = held.get("modules")
        modules = modules if isinstance(modules, dict) else {}
        return {
            name
            for name in names
            if not (
                isinstance(modules.get(name), dict)
                and any(
                    listed and _is_read_from_current(held, name, platform_key)
                    for platform_key, listed in modules[name].items()
                )
            )
        }

    def seconds_until_due(self, interval_s: float) -> float:
        """How long until the feeds are to be read again.

        Args:
            interval_s: The seconds between reads.

        Returns:
            0 while the store lists no version, holds a list read from
            feeds other than the ones its entry names now, or its last read
            is ``interval_s`` old or has no readable time; else what is
            left, ``interval_s`` at most.
        """
        held = self._read()
        modules = held.get("modules")
        if not isinstance(modules, dict) or not any(
            isinstance(entries, dict) and any(entries.values())
            for entries in modules.values()
        ):
            return 0.0
        if any(
            listed and not _is_read_from_current(held, name, platform_key)
            for name, entries in modules.items()
            if isinstance(entries, dict)
            for platform_key, listed in entries.items()
        ):
            return 0.0
        try:
            read_at = datetime.fromisoformat(str(held.get("read_at", "") or ""))
            age_s = (datetime.now(timezone.utc) - read_at).total_seconds()
        except (TypeError, ValueError):
            return 0.0
        return max(0.0, min(interval_s - age_s, interval_s))

    def listed(self, module: str, platform: dict) -> list:
        """The versions the feeds listed for one module on one platform.

        Args:
            module: The module.
            platform: The tuple the machine reported.

        Returns:
            ``[{version, artifacts}]`` newest first, empty when nothing was
            read for the entry the platform resolves to from the feeds it
            names now.
        """
        manifest = load_module_manifests().get(module)
        if manifest is None:
            return []
        platform_key, _ = resolve_platform_entry(manifest, platform)
        return self.listed_by_key(module, platform_key)

    def listed_by_key(self, module: str, platform_key: str) -> list:
        """The versions the feeds listed for one module's one platform entry.

        Args:
            module: The module.
            platform_key: The entry's key in the manifest.

        Returns:
            ``[{version, artifacts}]`` newest first, empty when nothing was
            read for it from the feeds it names now.
        """
        held = self._read()
        if not _is_read_from_current(held, module, platform_key):
            return []
        listed = ((held.get("modules") or {}).get(module) or {}).get(platform_key)
        return [dict(item) for item in listed] if isinstance(listed, list) else []

    def versions(self, module: str, platform: dict) -> list:
        """Every version one machine may choose for one module, newest first.

        Args:
            module: The module.
            platform: The tuple the machine reported.

        Returns:
            ``[{version, is_tested, is_untested}]``: the listed versions with
            the tested one among them, or the tested one alone for a locked
            module or while nothing was read.
        """
        manifest = load_module_manifests().get(module) or {}
        _, entry = resolve_platform_entry(manifest, platform)
        tested = entry_version(manifest, entry)
        if is_locked(manifest, entry):
            return [_version_row(tested, tested)] if tested else []
        found = [str(item.get("version", "")) for item in self.listed(module, platform)]
        if tested and tested not in found:
            found.append(tested)
        return [_version_row(version, tested) for version in sorted_versions(found)]

    def recipe(self, module: str, platform: dict, version: str) -> "dict | None":
        """The recipe of one listed version, for the state.

        Args:
            module: The module.
            platform: The tuple the machine reported.
            version: The version the machine chose.

        Returns:
            The tested recipe with ``version`` and each artifact's digest
            replaced by the version's, a made file's the one the hub's
            cache recorded for the version's upstream file; None when the
            feeds did not list the version for the platform, or a made file
            of it is not made yet.
        """
        manifest = load_module_manifests().get(module) or {}
        _, entry = resolve_platform_entry(manifest, platform)
        if entry is None or version == entry_version(manifest, entry):
            return module_recipe(entry) if entry is not None else None
        found = self._found(module, platform, version)
        if found is None:
            return None
        recipes = {
            artifact["name"]: artifact["recipe"]
            for artifact in entry_artifacts(manifest, entry)
            if is_made_artifact(artifact)
        }
        recipe = module_recipe(entry)
        recipe["params"] = dict(recipe["params"])
        recipe["params"]["version"] = version
        artifacts = []
        for artifact in recipe["params"].get("artifacts") or []:
            held = found.get(artifact["name"])
            if artifact["name"] in recipes:
                upstream = ((held or {}).get("from") or {}).get("digest", "")
                made = made_digest(recipes[artifact["name"]], upstream)
                if not made:
                    return None
                artifacts.append({**artifact, "digest": made})
                continue
            artifacts.append(
                {**artifact, "digest": held["digest"]} if held else dict(artifact)
            )
        recipe["params"]["artifacts"] = artifacts
        return recipe

    def unmade(self, module: str, platform: dict, version: str) -> list:
        """The made files of one listed version the hub's cache has not made yet.

        Args:
            module: The module.
            platform: The tuple the machine reported.
            version: The version the machine chose.

        Returns:
            Their names, in the entry's order; empty for the tested
            version, a version the feeds do not list, and one whose made
            files are all made.
        """
        manifest = load_module_manifests().get(module) or {}
        _, entry = resolve_platform_entry(manifest, platform)
        if entry is None or version == entry_version(manifest, entry):
            return []
        found = self._found(module, platform, version)
        if found is None:
            return []
        return [
            artifact["name"]
            for artifact in entry_artifacts(manifest, entry)
            if is_made_artifact(artifact)
            and not made_digest(
                artifact["recipe"],
                ((found.get(artifact["name"]) or {}).get("from") or {}).get(
                    "digest", ""
                ),
            )
        ]

    def artifact_sources(
        self, module: str, platform: dict, name: str, digest: str
    ) -> "list | None":
        """Where one artifact of one listed version comes from.

        Args:
            module: The module.
            platform: The tuple the machine reported.
            name: The artifact's name.
            digest: The digest the recipe named for it.

        Returns:
            The addresses that serve the file of the version whose artifact
            has that digest, or None when no listed version does.
        """
        manifest = load_module_manifests().get(module) or {}
        _, entry = resolve_platform_entry(manifest, platform)
        for item in self.listed(module, platform):
            held = (item.get("artifacts") or {}).get(name)
            if not held or held.get("digest") != digest:
                continue
            if held.get("sources"):
                return list(held["sources"])
            for artifact in entry_artifacts(manifest, entry):
                if artifact["name"] == name:
                    return artifact_sources(artifact, str(item["version"]))
        return None

    def replace(
        self,
        modules: dict,
        *,
        feeds: "dict | None" = None,
        read_at: "str | None" = None,
    ) -> None:
        """Write what a read listed, whole.

        Args:
            modules: Module to platform key to its version list.
            feeds: Module to platform key to the feeds each list was read
                from; None is the feeds each entry names now.
            read_at: When the read happened; None is now.

        Raises:
            OSError: When the file cannot be written.
        """
        stamp = read_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
        if feeds is None:
            feeds = {
                name: {key: current_feeds(name, key) for key in entries}
                for name, entries in modules.items()
            }
        write_generated(
            self._path,
            json.dumps(
                {"read_at": stamp, "modules": modules, "feeds": feeds}, indent=2
            ),
            mode=0o600,
        )

    def _found(self, module: str, platform: dict, version: str) -> "dict | None":
        for item in self.listed(module, platform):
            if str(item.get("version", "")) == version:
                return dict(item.get("artifacts") or {})
        return None

    def _read(self) -> dict:
        try:
            with open(self._path, encoding="utf-8") as stream:
                held = json.load(stream)
        except (OSError, ValueError):
            return {}
        return held if isinstance(held, dict) else {}


def current_feeds(module: str, platform_key: str) -> list:
    """The feeds one platform entry of a module's manifest names now.

    Args:
        module: The module.
        platform_key: The entry's key in the manifest.

    Returns:
        The entry's ``releases``, empty for a module or an entry the
        manifests do not hold.
    """
    manifest = load_module_manifests().get(module) or {}
    entry = (manifest.get("platforms") or {}).get(platform_key)
    if not isinstance(entry, dict):
        return []
    return list(entry_params(entry).get("releases") or [])


def _is_read_from_current(held: dict, module: str, platform_key: str) -> bool:
    """Whether the store's list of one entry was read from the feeds the entry names now."""
    feeds = ((held.get("feeds") or {}).get(module) or {}).get(platform_key)
    return feeds is not None and feeds == current_feeds(module, platform_key)


def _version_row(version: str, tested: str) -> dict:
    return {
        "version": version,
        "is_tested": version == tested,
        "is_untested": bool(tested)
        and version != tested
        and release_parts(version) > release_parts(tested),
    }


class ModuleReleaseReader:
    """Reads every manifest's feeds into the store."""

    def __init__(self, *, fetcher, store: "ModuleReleaseStore | None" = None):
        """
        Args:
            fetcher: The :class:`~neutrino_hub.utils.source_fetch.SourceFetcher`
                the documents are read with.
            store: Where the read lands; None is the state root's.
        """
        self._fetcher = fetcher
        self._store = store if store is not None else ModuleReleaseStore()
        # Each feed's answer or failure in the read now, by the feed's JSON.
        self._answers: dict = {}
        # Where each Grok Build download link led in the read now, or its
        # failure, by the link's path.
        self._addresses: dict = {}

    def read(self) -> dict:
        """Read every feed once, every module at once, and write each module's lists as its read ends.

        Each module with an entry that is not locked is read on a thread of
        its own, and the caller's thread alone writes the store: the whole
        file, each time a module's read ends with an entry that read, every
        module not read yet as the file held it. An entry whose feeds cannot
        be read keeps nothing new. A read in which no entry read writes
        nothing, so the time of the last good read stands.

        Returns:
            Module to platform key to its version list, as kept.
        """
        held = self._store._read()
        previous = held.get("modules") or {}
        previous_feeds = held.get("feeds") or {}
        self._answers = {}
        self._addresses = {}
        manifests = {
            name: manifest
            for name, manifest in load_module_manifests().items()
            if any(
                not is_locked(manifest, entry)
                for entry in (manifest.get("platforms") or {}).values()
            )
        }
        done: queue.Queue = queue.Queue()
        for manifest in manifests.values():
            threading.Thread(
                target=self._read_module,
                args=(manifest, done),
                name=f"releases_{manifest['name']}",
                daemon=True,
            ).start()
        modules: dict = {}
        feeds: dict = {}
        unread = set(manifests)
        for _ in manifests:
            name, answers = done.get()
            unread.discard(name)
            warned: set = set()
            is_any_read = False
            for platform_key, listed in answers.items():
                if isinstance(listed, Exception):
                    said = _failure_words(listed)
                    if said not in warned:
                        warned.add(said)
                        LOGGER.warning("module versions of %s not read: %s", name, said)
                    kept = (previous.get(name) or {}).get(platform_key)
                    kept_feeds = (previous_feeds.get(name) or {}).get(platform_key)
                    if kept is not None and kept_feeds is not None:
                        modules.setdefault(name, {})[platform_key] = kept
                        feeds.setdefault(name, {})[platform_key] = kept_feeds
                    continue
                entry = manifests[name]["platforms"][platform_key]
                modules.setdefault(name, {})[platform_key] = listed
                feeds.setdefault(name, {})[platform_key] = list(
                    entry_params(entry).get("releases") or []
                )
                is_any_read = True
            if is_any_read:
                self._store.replace(
                    {**_held_by(previous, unread), **modules},
                    feeds={**_held_by(previous_feeds, unread), **feeds},
                )
        return modules

    def _read_module(self, manifest: dict, done: queue.Queue) -> None:
        """Read each entry of one module that is not locked, on the module's thread.

        Hands the read ``(name, {platform key: version list or the
        failure})`` when it ends, however it ends.
        """
        answers: dict = {}
        try:
            for platform_key, entry in (manifest.get("platforms") or {}).items():
                if is_locked(manifest, entry):
                    continue
                try:
                    answers[platform_key] = self.read_entry(manifest, entry)
                except (DownloadFailedError, ValueError, OSError) as error:
                    answers[platform_key] = error
        finally:
            done.put((manifest["name"], answers))

    def read_entry(self, manifest: dict, entry: dict) -> list:
        """One entry's version list, from its feeds.

        Args:
            manifest: The module's manifest.
            entry: The platform entry.

        Returns:
            ``[{version, artifacts: {name: {digest, sources?}}}]`` newest
            first, versions every versioned artifact was found in alone; a
            made file's entry is ``{from: {digest, sources?}}``, its upstream
            file's.

        Raises:
            DownloadFailedError: When a feed's sources did not answer.
            ValueError: When a feed answered with something else.
        """
        feeds = entry_params(entry).get("releases") or []
        answers = [self._read_feed(feed) for feed in feeds]
        versions = sorted_versions(
            answers[0].keys(), str(feeds[0].get(DEVICE_FEED_MIN_RELEASE_KEY, "") or "")
        )[:DEVICE_MODULE_RELEASES_VERSIONS_MAX]
        artifacts = entry_artifacts(manifest, entry)
        listed = []
        for version in versions:
            found = {}
            is_whole = True
            for artifact in artifacts:
                if is_made_artifact(artifact):
                    held = _held_upstream(feeds, answers, artifact, version)
                    if held is None:
                        is_whole = False
                        break
                    found[artifact["name"]] = {"from": held}
                    continue
                repository = _feed_repository(artifact, feeds)
                if repository:
                    held = next(
                        (
                            answer[version][repository]
                            for answer in answers
                            if repository in answer.get(version, {})
                        ),
                        None,
                    )
                    if held is None:
                        is_whole = False
                        break
                    found[artifact["name"]] = dict(held)
                    continue
                if not _is_versioned(artifact, feeds):
                    continue
                file = artifact_file(artifact, version)
                held = next(
                    (
                        found_now
                        for feed, answer in zip(feeds, answers)
                        if version in answer
                        and (
                            found_now := _held_for(
                                answer[version], feed, artifact, file
                            )
                        )
                    ),
                    None,
                )
                if held is None:
                    is_whole = False
                    break
                found[artifact["name"]] = dict(held)
            if is_whole:
                listed.append({"version": version, "artifacts": found})
        return listed

    def _read_feed(self, feed: dict) -> dict:
        """One feed's answer as version to ``{file, name or repository: {digest, sources?}}``, each feed read once per read.

        Raises:
            DownloadFailedError: When the feed's sources did not answer, the
                same failure for every entry of the read that names the feed.
            ValueError: When the feed answered with something else.
            OSError: When a source could not be asked.
        """
        held = json.dumps(feed, sort_keys=True)
        if held not in self._answers:
            try:
                self._answers[held] = self._read_feed_now(feed)
            except (DownloadFailedError, ValueError, OSError) as error:
                self._answers[held] = error
        answer = self._answers[held]
        if isinstance(answer, Exception):
            raise answer
        return answer

    def _read_feed_now(self, feed: dict) -> dict:
        kind = feed["kind"]
        sources = [str(source).rstrip("/") for source in feed["sources"]]
        if kind == FEED_GITHUB:
            document, _ = self._fetcher.fetch_document(
                file=f"{feed['repository']} releases",
                sources=[
                    source + GITHUB_RELEASES_PATH.format(repository=feed["repository"])
                    for source in sources
                ],
                parse=json.loads,
                limit=DEVICE_MODULE_RELEASES_LISTING_LIMIT_BYTES,
            )
            return parse_github_releases(document, feed["tag"])
        if kind == FEED_VSCODE_UPDATE:
            document, _ = self._fetcher.fetch_document(
                file="vscode releases",
                sources=[source + VSCODE_RELEASES_PATH for source in sources],
                parse=json.loads,
            )
            versions = {}
            for version in parse_vscode_releases(document)[:VSCODE_VERSIONS_READ]:
                path = VSCODE_VERSION_PATH.format(
                    version=version, platform=feed["platform"]
                )
                try:
                    found, _ = self._fetcher.fetch_document(
                        file=f"vscode {version}",
                        sources=[source + path for source in sources],
                        parse=json.loads,
                    )
                except DownloadFailedError:
                    continue
                versions[version] = {_ANY_FILE: parse_vscode_version(found)}
            return versions
        if kind == FEED_OCI:
            return self._read_oci(feed, sources)
        if kind == FEED_CURSOR_DOWNLOAD:
            return self._read_cursor(feed, sources)
        if kind == FEED_ZCODE_CDN:
            return self._read_zcode(feed, sources)
        if kind == FEED_NPM:
            document, _ = self._fetcher.fetch_document(
                file=f"{feed['package']} package",
                sources=[
                    source + NPM_PACKAGE_PATH.format(package=feed["package"])
                    for source in sources
                ],
                parse=json.loads,
                limit=DEVICE_MODULE_RELEASES_LISTING_LIMIT_BYTES,
                headers=dict(NPM_SHORT_DOCUMENT_HEADERS),
            )
            versions = {
                version: {_ANY_FILE: {"digest": integrity}}
                for version, integrity in parse_npm_package(
                    document,
                    is_prerelease_listed=feed.get(DEVICE_FEED_PRERELEASE_KEY) is True,
                ).items()
            }
            for path, (version, integrity) in parse_npm_tarballs(document).items():
                head = VERSION_HEAD_PATTERN.match(version)
                if head is not None and head.group() in versions:
                    versions[head.group()][path] = {"digest": integrity}
            return versions
        raise ValueError(f"no feed of kind {kind!r}")

    def _read_oci(self, feed: dict, sources: list) -> dict:
        """A registry's newest tags, each with the digest of the index it names.

        A registry that wants a token is asked its token service for an
        anonymous one first. A tag whose manifest cannot be read is left
        out.
        """
        repository = feed["repository"]
        headers = {"Accept": ", ".join(OCI_INDEX_TYPES)}
        for source in sources:
            address = bearer_token_address(
                self._fetcher.bearer_challenge(source + OCI_BASE_PATH), repository
            )
            if not address:
                continue
            document, _ = self._fetcher.fetch_document(
                file=f"{repository} token", sources=[address], parse=json.loads
            )
            token = document.get("token") or document.get("access_token")
            if isinstance(token, str) and token:
                headers["Authorization"] = f"Bearer {token}"
            break
        document, _ = self._fetcher.fetch_document(
            file=f"{repository} tags",
            sources=[
                source + OCI_TAGS_PATH.format(repository=repository)
                for source in sources
            ],
            parse=json.loads,
            headers=headers,
        )
        versions = {}
        newest = sorted_versions(parse_oci_tags(document, feed["tag"]))
        for version in newest[:OCI_VERSIONS_READ]:
            tag = feed["tag"].replace(UTILS_SOURCE_VERSION, version)
            try:
                digest, _ = self._fetcher.fetch_document(
                    file=f"{repository}:{tag}",
                    sources=[
                        source
                        + OCI_MANIFEST_PATH.format(repository=repository, tag=tag)
                        for source in sources
                    ],
                    parse=oci_index_digest,
                    headers=headers,
                )
            except DownloadFailedError:
                continue
            versions[version] = {repository: {"digest": digest}}
        return versions

    def _read_cursor(self, feed: dict, sources: list) -> dict:
        """The builds of the newest lines of the Grok Build desktop app, each with its address and no digest.

        The newest version comes from the ``latest`` link of the platform
        whose files name their version; each line below it within the same
        major version is listed when that platform's link names a version of
        the line and the feed's platform's link names the same commit. A
        line whose links cannot be read is left out.
        """
        newest = self._cursor_build(
            sources, CURSOR_VERSION_PLATFORM, CURSOR_LATEST_LINE
        )
        _, version = parse_cursor_address(newest)
        versions = {}
        for line in cursor_lines(version, CURSOR_LINES_READ):
            try:
                commit, found = parse_cursor_address(
                    self._cursor_build(sources, CURSOR_VERSION_PLATFORM, line)
                )
                address = self._cursor_build(sources, feed["platform"], line)
                own, _ = parse_cursor_address(address)
            except (DownloadFailedError, ValueError):
                continue
            if not found.startswith(line + ".") or own != commit:
                continue
            versions[found] = {
                _ANY_FILE: {
                    "digest": unchecked_digest(address),
                    "sources": [address],
                }
            }
        return versions

    def _cursor_build(self, sources: list, platform: str, line: str) -> str:
        """The address one line's download link leads to, read once per read.

        Raises:
            DownloadFailedError: When no source answers.
        """
        path = CURSOR_LINE_PATH.format(platform=platform, line=line)
        if path not in self._addresses:
            failure: "DownloadFailedError | None" = None
            for source in sources:
                try:
                    self._addresses[path] = self._fetcher.final_address(
                        file=f"grok build {platform} {line}", source=source + path
                    )
                    break
                except DownloadFailedError as error:
                    failure = error
            else:
                self._addresses[path] = failure or DownloadFailedError(path, [])
        answer = self._addresses[path]
        if isinstance(answer, Exception):
            raise answer
        return answer

    def _read_zcode(self, feed: dict, sources: list) -> dict:
        """The newest versions ZCode's page links, each file of one with its SHA-512.

        A version whose ``latest.yml`` cannot be read, or names another
        version, is left out.
        """
        platform = feed["platform"]
        listed, _ = self._fetcher.fetch_document(
            file="zcode versions",
            sources=[feed["page"]],
            parse=functools.partial(
                parse_zcode_page, sources=sources, platform=platform
            ),
            limit=DEVICE_MODULE_RELEASES_LISTING_LIMIT_BYTES,
        )
        versions = {}
        for version in sorted_versions(listed)[:ZCODE_VERSIONS_READ]:
            path = ZCODE_LATEST_PATH.format(version=version, platform=platform)
            try:
                (named, files), _ = self._fetcher.fetch_document(
                    file=f"zcode {version}",
                    sources=[source + path for source in sources],
                    parse=parse_electron_latest,
                )
            except DownloadFailedError:
                continue
            if named != version:
                continue
            versions[version] = {
                file: {"digest": integrity} for file, integrity in files.items()
            }
        return versions


def _failure_words(error: Exception) -> str:
    """A failed read's words, with each source's reason and detail where the failure names them."""
    if not isinstance(error, DownloadFailedError):
        return str(error)
    reasons = [
        f"{item.get('reason', '')} {item.get('detail', '')}".strip()
        for item in error.params["sources"]
    ]
    return f"{error}: {', '.join(reasons)}" if reasons else str(error)


def _held_by(held: dict, names: set) -> dict:
    """What a store's mapping holds for the named modules alone."""
    return {name: held[name] for name in names if name in held}


def _feed_repository(artifact: dict, feeds: list) -> str:
    """The ``oci`` feed repository an image artifact's sources name, empty for none."""
    if artifact.get("kind") != "image":
        return ""
    for feed in feeds:
        if feed.get("kind") != FEED_OCI:
            continue
        repository = str(feed.get("repository", "") or "")
        if any(
            str(source).endswith("/" + repository)
            for source in artifact.get("sources") or []
        ):
            return repository
    return ""


# The one artifact a vscode_update, a cursor_download or an npm feed answers
# for, whatever its file is called: the feed names the platform or the
# package itself.
_ANY_FILE = "*"


def _is_versioned(artifact: dict, feeds: list) -> bool:
    """Whether an artifact's file or sources name ``{version}``, or a feed answers for any file of it.

    Args:
        artifact: The artifact.
        feeds: The entry's feeds.

    Returns:
        True when each listed version names the artifact's digest; for a made
        file, when its upstream file names ``{version}``.
    """
    if is_made_artifact(artifact):
        artifact = {"name": artifact["name"], **artifact["from"]}
    if UTILS_SOURCE_VERSION in str(artifact.get("file", "") or ""):
        return True
    if any(
        UTILS_SOURCE_VERSION in str(source) for source in artifact.get("sources") or []
    ):
        return True
    return any(_answers_for_any_file(feed, artifact) for feed in feeds)


def _held_upstream(
    feeds: list, answers: list, artifact: dict, version: str
) -> "dict | None":
    """What a feed names for a made file's upstream file of one version, None for none."""
    upstream = {"name": artifact["name"], **artifact["from"]}
    file = artifact_file(upstream, version)
    for feed, answer in zip(feeds, answers):
        if version not in answer:
            continue
        held = _held_for(answer[version], feed, upstream, file)
        if held:
            return dict(held)
    return None


def _held_for(listed: dict, feed: dict, artifact: dict, file: str) -> "dict | None":
    """What one feed's answer for one version names for one artifact.

    Args:
        listed: The feed's answer for the version, file or name to
            ``{digest, sources?}``.
        feed: The feed.
        artifact: The artifact.
        file: The artifact's file at the version.

    Returns:
        The entry of the artifact's file or name; the feed's one entry for
        any file only where the feed answers for any file of the artifact;
        None otherwise.
    """
    held = listed.get(file) or listed.get(artifact["name"])
    if held is None and _answers_for_any_file(feed, artifact):
        held = listed.get(_ANY_FILE)
    return held


def _answers_for_any_file(feed: dict, artifact: dict) -> bool:
    """Whether a feed names an artifact of a ``vscode_update`` entry, the one its ``artifact`` names where it names one, the one artifact of a ``cursor_download`` entry, or an npm artifact of its package."""
    if feed.get("kind") == FEED_VSCODE_UPDATE:
        named = str(feed.get(DEVICE_FEED_ARTIFACT_KEY, "") or "")
        return not named or named == artifact.get("name")
    if feed.get("kind") == FEED_CURSOR_DOWNLOAD:
        return True
    return (
        feed.get("kind") == FEED_NPM
        and artifact.get("kind") == DEVICE_ARTIFACT_KIND_NPM
        and artifact.get("package") == feed.get("package")
    )
