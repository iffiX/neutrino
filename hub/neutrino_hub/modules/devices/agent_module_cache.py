"""The module cache: the files a module's installer fetches for managed machines.

The hub is the one thing that fetches a module's files. For a ``package
{module, artifact, digest}`` stream the cache resolves the module's entry for
the asking machine's platform, finds the artifact of that name and digest,
and serves the file it keeps under that digest, fetching it first when it is
not held: every source the manifest names, filled in, through the method
every download uses (:mod:`neutrino_hub.utils.source_fetch`), the digest and
the head checked, a file larger than 2 GiB refused. A tarball on the npm
source set is read under each of the set's registries and checked by npm's
integrity, its SHA-512, and a tag's archive named by a git tree is checked
and kept by the tree of its files. A file whose publisher names no digest
is kept under the hex of its ``none:`` digest, the SHA-256 of its address,
its head alone checked. A lock of Python packages is a file of
the hub's own package beside its manifest, served once its sha256 holds.
A made file is a tarball the cache makes once per version: it fetches the
upstream file the artifact's ``from`` names, runs the artifact's recipe, and
keeps the result under the git tree of its files, which it records.
Once a new file is in
place, the files of no module some machine names, and of no version the
manifests pin, are deleted; cc-switch's pinned files stay.

Not pure: fetches over the network and writes under the state root.
"""

import logging
import os
import re
import shutil
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from neutrino_hub.exceptions import (
    AgentArtifactFetchError,
    DownloadFailedError,
    DownloadTooLargeError,
)
from neutrino_hub.modules.devices.constants import (
    AGENT_MODULE_CACHE_DIR,
    AGENT_MODULE_FETCH_LIMIT_BYTES,
    AGENT_MODULE_PACKAGE_MAGIC,
    AGENT_MODULE_PACKAGE_MARK,
    AGENT_MODULE_PACKAGE_TAIL_BYTES,
    AGENT_MODULE_PACKAGE_TAIL_MAGIC,
    AGENT_MODULE_PROGRESS_INTERVAL_S,
    AGENT_MODULE_PROGRESS_PERCENT_STEP,
    DEVICE_ARTIFACT_FILE_KINDS,
    DEVICE_ARTIFACT_KIND_UV_LOCK,
    DEVICE_RECIPE_OPENIDEA_FRONTEND,
    DEVICE_RECIPE_OPENIDEA_SERVER,
)
from neutrino_hub.modules.devices.made_files import made_digest, record_made
from neutrino_hub.modules.devices.module_releases import ModuleReleaseStore
from neutrino_hub.modules.devices.manifests import (
    artifact_file,
    artifact_sources,
    entry_artifacts,
    entry_version,
    is_made_artifact,
    load_module_manifests,
    lock_digest,
    lock_path,
    load_tool_manifests,
    resolve_platform_entry,
)
from neutrino_hub.modules.devices.openidea_frontend import make_openidea_frontend
from neutrino_hub.modules.devices.openidea_server import make_openidea_server
from neutrino_hub.utils.git_tree import GIT_TREE_PREFIX, tar_gz_tree_hex
from neutrino_hub.utils.partial_file import drop_partials
from neutrino_hub.utils.source_fetch import (
    REASON_DIGEST_MISMATCH,
    SourceFetcher,
    failure_entry,
    file_hex,
    hex_of,
)

LOGGER = logging.getLogger(__name__)

# A file the cache keeps is named by the hex of its digest's bytes: a
# sha256 digest's, the SHA-512 an integrity names, a git tree's SHA-1, or the
# SHA-256 of the address a ``none:`` digest names.
CACHE_NAME_PATTERN = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}|[0-9a-f]{128}")
# A file a 0.5 hub kept, ``<module>-<platform>-<16 hex of its digest>``,
# which no hub serves any more.
CACHE_OLD_NAME_PATTERN = re.compile(r"[a-z0-9_]+(?:-[a-z0-9_]+)+-[0-9a-f]{16}")
# Each recipe's function, by the name a made file's ``recipe`` names. It reads
# the upstream file and writes the made tarball.
RECIPES = {
    DEVICE_RECIPE_OPENIDEA_FRONTEND: make_openidea_frontend,
    DEVICE_RECIPE_OPENIDEA_SERVER: make_openidea_server,
}
# The folder a recipe works in, named after the upstream file's digest, and
# the tarball it writes there.
MADE_WORK_PREFIX = ".make-"
MADE_FILE_NAME = "made.tar.gz"


@dataclass
class AgentModuleArtifact:
    """One artifact's file on the hub's own disk.

    Attributes:
        path: Where the file is, named by its digest.
        digest: Its ``sha256:<hex>``, or npm's ``sha512-<base64>`` integrity.
        file: The artifact's file name, as its sources name it.
        title: What progress lines call it, from :func:`artifact_title`.
    """

    path: Path
    digest: str
    file: str
    title: str


def looks_like_kind(head: bytes, kind: str, tail: bytes = b"") -> bool:
    """Whether a file's first or last bytes open like its artifact kind.

    Args:
        head: The file's first bytes.
        kind: The artifact's kind.
        tail: The file's last bytes, which a disk image is told by.

    Returns:
        True when the head starts with one of the kind's magic prefixes and
        holds the kind's mark where it names one, or the tail starts with
        the kind's trailer, or when the kind names neither.
    """
    trailer = AGENT_MODULE_PACKAGE_TAIL_MAGIC.get(kind)
    if trailer:
        return tail.startswith(trailer)
    magic = AGENT_MODULE_PACKAGE_MAGIC.get(kind)
    if not magic:
        return True
    mark = AGENT_MODULE_PACKAGE_MARK.get(kind)
    if mark is not None:
        offset, held = mark
        if head[offset : offset + len(held)] != held:
            return False
    return any(head.startswith(prefix) for prefix in magic)


def file_tail(path, size: int) -> bytes:
    """A file's last bytes, as many as a disk image's trailer holds.

    Args:
        path: The file.
        size: How many bytes it holds.

    Returns:
        The bytes; empty when the file cannot be read.
    """
    try:
        with open(path, "rb") as stream:
            stream.seek(max(0, size - AGENT_MODULE_PACKAGE_TAIL_BYTES))
            return stream.read(AGENT_MODULE_PACKAGE_TAIL_BYTES)
    except OSError:
        return b""


def format_megabytes(size: int) -> str:
    """A byte count in megabytes with one decimal, as progress lines show it.

    Args:
        size: The count in bytes.

    Returns:
        Such as ``12.9``.
    """
    return f"{size / (1024 * 1024):.1f}"


def artifact_title(
    manifest: dict, entry: dict, artifact: dict, *, version: str = ""
) -> str:
    """What progress lines call one artifact: its module's title and version.

    Args:
        manifest: The module's or the tool's manifest.
        entry: The entry for the machine's platform.
        artifact: The artifact.
        version: The version installed; empty is the entry's tested one.

    Returns:
        Such as ``VS Code 1.140.0``, or ``Containers 6.1.4 (image)`` for an
        entry with more than one artifact.
    """
    title = str(manifest.get("title", "") or manifest.get("name", ""))
    version = version or entry_version(manifest, entry)
    titled = f"{title} {version}" if version else title
    if len(entry_artifacts(manifest, entry)) > 1:
        return f"{titled} ({artifact['name']})"
    return titled


class AgentModuleSendProgress:
    """Turns a running byte count into ``hub: sending`` lines.

    A line is written for the first chunk, then each time the share of the
    bytes sent grows by :data:`AGENT_MODULE_PROGRESS_PERCENT_STEP` percent or
    :data:`AGENT_MODULE_PROGRESS_INTERVAL_S` seconds pass, and for the last.
    """

    def __init__(
        self,
        *,
        title: str,
        recipient: str,
        on_line: Callable[[str], None],
        clock: Callable[[], float] = time.monotonic,
    ):
        """
        Args:
            title: The artifact's title, from :func:`artifact_title`.
            recipient: The machine the bytes go to.
            on_line: Called with each line.
            clock: Seconds, monotonic; injected by tests.
        """
        self._title = title
        self._recipient = recipient
        self._on_line = on_line
        self._clock = clock
        self._last_at: "float | None" = None
        self._last_percent = 0

    def note(self, sent: int, total: int, *, is_done: bool = False) -> None:
        """Take the byte count after one chunk, writing a line when one is due.

        Args:
            sent: Bytes sent so far.
            total: The file's size; 0 when unknown.
            is_done: Whether the send has ended.
        """
        now = self._clock()
        percent = sent * 100 // total if total > 0 else 0
        is_due = (
            is_done
            or self._last_at is None
            or now - self._last_at >= AGENT_MODULE_PROGRESS_INTERVAL_S
            or percent - self._last_percent >= AGENT_MODULE_PROGRESS_PERCENT_STEP
        )
        if not is_due:
            return
        self._last_at = now
        self._last_percent = percent
        amount = format_megabytes(sent)
        if total > 0:
            amount = f"{amount} / {format_megabytes(total)}"
        self._on_line(f"hub: sending {self._title}, {amount} MB to {self._recipient}")


class AgentModuleCache:
    """Serves each module artifact by its digest, fetching it exactly once."""

    def __init__(
        self,
        *,
        root: "Path | None" = None,
        fetcher: "SourceFetcher | None" = None,
        named_modules: "Callable[[], set] | None" = None,
        named_versions: "Callable[[], dict] | None" = None,
        releases: "ModuleReleaseStore | None" = None,
    ):
        """
        Args:
            root: Where files are kept; the state root's own directory by
                default.
            fetcher: The fetcher every download goes through; a new one by
                default.
            named_modules: Returns the modules some machine names; their
                files are kept and every other module's go. None keeps every
                module's files.
            named_versions: Returns module to the versions some machine
                chose; the files of those listed versions are kept too. None
                keeps the tested versions' files alone.
            releases: The publishers' feeds as last read, where a chosen
                version's digests and sources come from; None reads the
                state root's.
        """
        self._root = Path(root) if root is not None else AGENT_MODULE_CACHE_DIR
        self._fetcher = fetcher if fetcher is not None else SourceFetcher()
        self._named_modules = named_modules
        self._named_versions = named_versions
        self._releases = releases if releases is not None else ModuleReleaseStore()
        self._guard = threading.Lock()
        self._fetch_locks: dict = {}

    def artifact(
        self,
        *,
        module: str,
        artifact: str,
        digest: str,
        platform: dict,
        on_progress: "Callable[[str], None] | None" = None,
    ) -> AgentModuleArtifact:
        """The file of one artifact of a module, fetched if it is not held.

        Two devices asking for one digest at once share the single fetch:
        the second waits on the first, and finds the file there when it is
        let through.

        Args:
            module: The module, or the tool, the stream names.
            artifact: The artifact's name.
            digest: The ``sha256:<hex>``, or npm's integrity, the stream asks
                for.
            platform: The tuple the asking agent reported.
            on_progress: Called on this thread with each ``hub:`` line: the
                fetch's ``hub: fetching`` lines, or that the file is in the
                cache. None writes no line.

        Returns:
            The artifact.

        Raises:
            AgentArtifactFetchError: ``module_unknown {name}`` for a name no
                manifest names, ``no_platform_build {module}`` when the
                manifest names no entry for the platform,
                ``module_artifact_unknown {module, artifact, digest}`` when
                the entry names no such artifact with that digest or a lock
                whose file does not hash to it,
                ``download_failed {file, sources}`` when no source serves
                it, ``module_fetch_too_large {limit_mb}`` for a file past 2
                GiB, ``module_make_failed {file, detail}`` when a made
                file's recipe fails or makes another tree than the digest,
                and ``module_cache_unwritable {detail}`` when the cache
                cannot be written.
        """
        manifest = load_module_manifests().get(module) or load_tool_manifests().get(
            module
        )
        if manifest is None:
            raise AgentArtifactFetchError("module_unknown", name=module)
        _, entry = resolve_platform_entry(manifest, platform)
        if entry is None:
            raise AgentArtifactFetchError("no_platform_build", module=module)
        version = entry_version(manifest, entry)
        lock = self._lock(manifest, entry, artifact, digest, version)
        if lock is not None:
            if on_progress is not None:
                on_progress(f"hub: {lock.title} is in the hub's package")
            return lock
        named = self._named_artifact(manifest, entry, artifact, digest)
        sources = None
        if named is None:
            named, version, sources = self._listed_artifact(
                manifest, entry, module, platform, artifact, digest
            )
        if named is None:
            raise AgentArtifactFetchError(
                "module_artifact_unknown",
                module=module,
                artifact=artifact,
                digest=digest,
            )
        if is_made_artifact(named):
            return self._made_file(
                manifest, entry, module, platform, named, version, digest, on_progress
            )
        file = artifact_file(named, version)
        title = artifact_title(manifest, entry, named, version=version)
        hexed = hex_of(digest)
        path = self._root / hexed
        with self._lock_for(hexed):
            if self._is_held(path, digest):
                if on_progress is not None:
                    on_progress(f"hub: {title} is in the cache")
            else:
                self._fetch(
                    named,
                    file,
                    digest,
                    path,
                    on_progress,
                    sources=(
                        sources
                        if sources is not None
                        else artifact_sources(named, version)
                    ),
                )
                self._prune()
        return AgentModuleArtifact(path=path, digest=digest, file=file, title=title)

    def make(
        self,
        *,
        module: str,
        artifact: str,
        platform: dict,
        version: str,
        on_progress: "Callable[[str], None] | None" = None,
    ) -> str:
        """Make one version's made file, or find it made, and give its digest.

        Args:
            module: The module.
            artifact: The made file's name.
            platform: The tuple the machine reported.
            version: The tested version or a listed one.
            on_progress: Called with each ``hub:`` line; None writes no line.

        Returns:
            The made file's ``git-tree:<hex>``, which :func:`made_digest`
            records.

        Raises:
            AgentArtifactFetchError: ``module_unknown {name}``,
                ``no_platform_build {module}``, ``module_artifact_unknown
                {module, artifact, digest}`` when the entry names no made
                file of that name or the feeds list no upstream file of the
                version, and every code :meth:`artifact` raises for a fetch
                or a make.
        """
        manifest = load_module_manifests().get(module)
        if manifest is None:
            raise AgentArtifactFetchError("module_unknown", name=module)
        _, entry = resolve_platform_entry(manifest, platform)
        if entry is None:
            raise AgentArtifactFetchError("no_platform_build", module=module)
        named = next(
            (
                held
                for held in entry_artifacts(manifest, entry)
                if held.get("name") == artifact and is_made_artifact(held)
            ),
            None,
        )
        if named is None:
            raise AgentArtifactFetchError(
                "module_artifact_unknown", module=module, artifact=artifact, digest=""
            )
        made = self._made_file(
            manifest, entry, module, platform, named, version, "", on_progress
        )
        return made.digest

    def kept_digests(self) -> set:
        """The digests the cache keeps files of.

        Returns:
            The hex digest of every file artifact of every entry of each
            module some machine names, and of every tool's artifacts. An
            upstream file a recipe reads is among them, for its partial.
        """
        named = self._named_modules() if self._named_modules is not None else None
        versions = self._named_versions() if self._named_versions is not None else {}
        kept = set()
        sources = list(load_module_manifests().items())
        sources += list(load_tool_manifests().items())
        tools = set(load_tool_manifests())
        for name, manifest in sources:
            if named is not None and name not in named and name not in tools:
                continue
            for platform_key, entry in (manifest.get("platforms") or {}).items():
                files = [
                    artifact
                    for artifact in entry_artifacts(manifest, entry)
                    if artifact.get("kind") in DEVICE_ARTIFACT_FILE_KINDS
                ]
                kept.update(hex_of(artifact["digest"]) for artifact in files)
                # A listed version also names its npm package and its images.
                # Their digests name no file here, and npm's is no sha256.
                file_names = {artifact.get("name") for artifact in files}
                recipes = {
                    artifact["name"]: artifact["recipe"]
                    for artifact in files
                    if is_made_artifact(artifact)
                }
                kept.update(
                    hex_of(artifact["from"]["digest"])
                    for artifact in files
                    if is_made_artifact(artifact)
                )
                for listed in self._releases.listed_by_key(name, platform_key):
                    if str(listed.get("version", "")) not in versions.get(name, ()):
                        continue
                    for artifact_name, held in (listed.get("artifacts") or {}).items():
                        if artifact_name in recipes:
                            upstream = (held.get("from") or {}).get("digest", "")
                            if upstream:
                                kept.add(hex_of(upstream))
                            made = made_digest(
                                recipes[artifact_name], upstream, root=self._root
                            )
                            if made:
                                kept.add(hex_of(made))
                        elif artifact_name in file_names and held.get("digest"):
                            kept.add(hex_of(held["digest"]))
        return kept

    def _listed_artifact(
        self,
        manifest: dict,
        entry: dict,
        module: str,
        platform: dict,
        name: str,
        digest: str,
    ) -> tuple:
        """One artifact of a listed version by its digest: the artifact, the
        version and its sources, or ``(None, "", None)``."""
        for artifact in entry_artifacts(manifest, entry):
            if artifact.get("name") != name:
                continue
            if artifact.get("kind") not in DEVICE_ARTIFACT_FILE_KINDS:
                return None, "", None
            for listed in self._releases.listed(module, platform):
                held = (listed.get("artifacts") or {}).get(name)
                if held and is_made_artifact(artifact):
                    upstream = (held.get("from") or {}).get("digest", "")
                    made = made_digest(artifact["recipe"], upstream, root=self._root)
                    if made and made == digest:
                        return artifact, str(listed.get("version", "")), None
                    continue
                if not held or held.get("digest") != digest:
                    continue
                version = str(listed.get("version", ""))
                sources = held.get("sources") or artifact_sources(artifact, version)
                return artifact, version, list(sources)
        return None, "", None

    @staticmethod
    def _lock(
        manifest: dict, entry: dict, name: str, digest: str, version: str
    ) -> "AgentModuleArtifact | None":
        """The entry's lock of that name and digest in the hub's package, or None.

        Raises:
            AgentArtifactFetchError: ``module_artifact_unknown`` for a lock
                whose file is missing or does not hash to the digest.
        """
        for artifact in entry_artifacts(manifest, entry):
            if (
                artifact.get("name") != name
                or artifact.get("kind") != DEVICE_ARTIFACT_KIND_UV_LOCK
            ):
                continue
            for build in artifact.get("builds") or [""]:
                if lock_digest(artifact, build) != digest:
                    continue
                path = lock_path(manifest, version, artifact, build)
                try:
                    is_held = file_hex(path, digest) == hex_of(digest)
                except OSError:
                    is_held = False
                if not is_held:
                    raise AgentArtifactFetchError(
                        "module_artifact_unknown",
                        module=str(manifest.get("name", "")),
                        artifact=name,
                        digest=digest,
                    )
                return AgentModuleArtifact(
                    path=path,
                    digest=digest,
                    file=path.name,
                    title=artifact_title(manifest, entry, artifact, version=version),
                )
        return None

    @staticmethod
    def _named_artifact(manifest: dict, entry: dict, name: str, digest: str):
        """The entry's file artifact of that name and digest, or None."""
        for artifact in entry_artifacts(manifest, entry):
            if (
                artifact.get("name") == name
                and artifact.get("digest") == digest
                and artifact.get("kind") in DEVICE_ARTIFACT_FILE_KINDS
            ):
                return artifact
        return None

    def _made_file(
        self, manifest, entry, module, platform, artifact, version, digest, on_progress
    ) -> AgentModuleArtifact:
        """One version's made file, made first when the cache does not hold it.

        Raises:
            AgentArtifactFetchError: ``module_artifact_unknown`` when no
                upstream file of the version is known, and every code of a
                fetch or a make.
        """
        upstream = self._upstream(manifest, entry, module, platform, artifact, version)
        if upstream is None:
            raise AgentArtifactFetchError(
                "module_artifact_unknown",
                module=module,
                artifact=artifact["name"],
                digest=digest,
            )
        title = artifact_title(manifest, entry, artifact, version=version)
        recipe = artifact["recipe"]
        with self._lock_for(MADE_WORK_PREFIX + hex_of(upstream["digest"])):
            known = digest or made_digest(recipe, upstream["digest"], root=self._root)
            if known and self._is_held(self._root / hex_of(known), known):
                if on_progress is not None:
                    on_progress(f"hub: {title} is in the cache")
            else:
                known = self._make(artifact, upstream, title, digest, on_progress)
                self._prune()
        return AgentModuleArtifact(
            path=self._root / hex_of(known),
            digest=known,
            file=f"{recipe}-{version}.tar.gz",
            title=title,
        )

    def _upstream(
        self, manifest, entry, module, platform, artifact, version
    ) -> "dict | None":
        """The upstream file a made file of one version is made from, as
        ``{file, digest, sources}``; None when the version is neither the
        tested one nor listed."""
        source = artifact["from"]
        file = artifact_file(source, version)
        if version == entry_version(manifest, entry):
            return {
                "file": file,
                "digest": source["digest"],
                "sources": artifact_sources(source, version),
            }
        for listed in self._releases.listed(module, platform):
            if str(listed.get("version", "")) != version:
                continue
            held = ((listed.get("artifacts") or {}).get(artifact["name"]) or {}).get(
                "from"
            ) or {}
            if not held.get("digest"):
                return None
            return {
                "file": file,
                "digest": held["digest"],
                "sources": list(
                    held.get("sources") or artifact_sources(source, version)
                ),
            }
        return None

    def _make(self, artifact, upstream, title, digest, on_progress) -> str:
        """Fetch the upstream file, run the recipe, and keep the tarball under
        the git tree of its files; return that tree as a digest.

        Raises:
            AgentArtifactFetchError: ``download_failed``,
                ``module_fetch_too_large`` and ``module_cache_unwritable`` as
                for a fetch, and ``module_make_failed {file, detail}`` when
                the recipe fails or makes another tree than ``digest``.
        """
        work = self._root / (MADE_WORK_PREFIX + hex_of(upstream["digest"]))
        try:
            shutil.rmtree(work, ignore_errors=True)
            work.mkdir(parents=True)
            download = self._fetch_download(
                upstream["file"],
                upstream["digest"],
                self._root,
                on_progress,
                sources=upstream["sources"],
            )
            if on_progress is not None:
                on_progress(f"hub: making {title} from {upstream['file']}")
            made = work / MADE_FILE_NAME
            upstream_path = work / Path(upstream["file"]).name
            os.replace(download.path, upstream_path)
            try:
                RECIPES[artifact["recipe"]](upstream_path, made)
                tree = GIT_TREE_PREFIX + tar_gz_tree_hex(made)
            except OSError:
                raise
            except (
                Exception
            ) as error:  # noqa: BLE001 - every way a recipe fails is the upstream file's
                raise AgentArtifactFetchError(
                    "module_make_failed",
                    file=upstream["file"],
                    detail=str(error)[:200],
                ) from error
            if digest and tree != digest:
                raise AgentArtifactFetchError(
                    "module_make_failed",
                    file=upstream["file"],
                    detail=f"made {tree}, the manifest names {digest}",
                )
            os.replace(made, self._root / hex_of(tree))
            record_made(artifact["recipe"], upstream["digest"], tree, root=self._root)
        except OSError as error:
            raise AgentArtifactFetchError(
                "module_cache_unwritable", detail=str(error)[:200]
            ) from error
        finally:
            shutil.rmtree(work, ignore_errors=True)
        return tree

    def _fetch_download(self, file, digest, directory, on_progress, *, sources):
        """Download one file into ``directory``, its digest checked.

        Raises:
            AgentArtifactFetchError: ``download_failed``,
                ``module_fetch_too_large`` or ``module_cache_unwritable``.
        """
        try:
            return self._fetcher.fetch_file(
                file=file,
                sources=sources,
                digest=digest,
                directory=directory,
                limit=AGENT_MODULE_FETCH_LIMIT_BYTES,
                on_line=on_progress,
            )
        except DownloadFailedError as error:
            raise AgentArtifactFetchError(error.code, **error.params) from error
        except DownloadTooLargeError as error:
            raise AgentArtifactFetchError(
                "module_fetch_too_large", limit_mb=error.limit // (1024 * 1024)
            ) from error
        except OSError as error:
            raise AgentArtifactFetchError(
                "module_cache_unwritable", detail=str(error)[:200]
            ) from error

    def _fetch(self, artifact, file, digest, path, on_progress, *, sources) -> None:
        """Fetch one artifact from its sources, check it, and put it in place.

        Raises:
            AgentArtifactFetchError: ``download_failed``,
                ``module_fetch_too_large`` or ``module_cache_unwritable``.
        """
        download = self._fetch_download(
            file, digest, self._root, on_progress, sources=sources
        )
        kind = str(artifact.get("kind", ""))
        tail = (
            file_tail(download.path, download.size)
            if kind in AGENT_MODULE_PACKAGE_TAIL_MAGIC
            else b""
        )
        if not looks_like_kind(download.head, kind, tail):
            download.discard()
            raise AgentArtifactFetchError(
                DownloadFailedError.code,
                file=file,
                sources=[
                    failure_entry(
                        download.source,
                        REASON_DIGEST_MISMATCH,
                        f"the file does not open like a {kind}",
                    )
                ],
            )
        try:
            download.place(path)
        except OSError as error:
            raise AgentArtifactFetchError(
                "module_cache_unwritable", detail=str(error)[:200]
            ) from error

    def _prune(self) -> None:
        """Delete every file the cache no longer keeps, and every file of a 0.5
        hub's naming; one that cannot go stays, and a digest that cannot be
        read deletes nothing."""
        try:
            kept = self.kept_digests()
        except ValueError as error:
            LOGGER.warning("module cache not pruned: %s", error)
            return
        try:
            held = list(self._root.iterdir())
        except OSError:
            return

        def is_unkept(name: str, file: str) -> bool:
            return name not in kept

        drop_partials(self._root, is_dropped=is_unkept)
        for path in held:
            is_dropped = bool(
                (CACHE_NAME_PATTERN.fullmatch(path.name) and path.name not in kept)
                or CACHE_OLD_NAME_PATTERN.fullmatch(path.name)
            )
            if not is_dropped:
                continue
            try:
                if path.is_dir() and not path.is_symlink():
                    shutil.rmtree(path)
                else:
                    path.unlink()
            except OSError:
                continue

    def _lock_for(self, key: str) -> threading.Lock:
        """The one lock every asker for this digest waits on."""
        with self._guard:
            lock = self._fetch_locks.get(key)
            if lock is None:
                lock = threading.Lock()
                self._fetch_locks[key] = lock
            return lock

    @staticmethod
    def _is_held(path: Path, digest: str) -> bool:
        """Whether the file is there and still hashes to its digest."""
        try:
            return file_hex(path, digest) == hex_of(digest)
        except OSError:
            return False


def clear_module_cache(root: "Path | None" = None) -> None:
    """Drop every fetched file.

    A reset hands the machine back with nothing of the hub's on it, and this
    directory is a cache: what it costs to lose is one download.

    Args:
        root: Where files are kept; the state root's own by default.
    """
    directory = Path(root) if root is not None else AGENT_MODULE_CACHE_DIR
    shutil.rmtree(directory, ignore_errors=True)
