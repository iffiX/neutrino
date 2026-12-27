"""Reading the device module manifests, and resolving one machine's entry.

The manifests under ``manifests/`` are the one record of where a module's
software comes from and how a machine checks for it: the module's identity
at the top, and one entry per platform, ``{runner, min_version, install:
{method, params}, requires}``, the ``params`` shaped by the method and
``requires`` naming the modules the entry runs on. A ``uv_lock`` artifact
names a lock of Python packages beside the manifest, under
``<module>/<version>/``, one per build where it names ``builds``; an entry
that names one names no ``releases``. A manifest that
says ``is_module: false`` names a program the agent runs itself, cc-switch,
with ``artifacts`` alone in each entry; the release builds it, so the
build's stamp gives its version and each file's digest. A
``hub`` artifact whose file is a package of an ecosystem with a source set
names the set in place of its sources, and the set's sources serve it. A
module of several components names them at its top, a ``verify`` per
component in each ``hub`` entry, and each artifact's ``component``; a
machine installs the components it chose among those it supports. The
loader refuses a manifest whose keys or ``params`` fall outside those shapes,
so a wrong file fails the suite instead of shipping. Comment keys are
stripped the same way the rest of ``config/`` is.

:func:`resolve_platform_entry` is the one function that picks a machine's
entry; the catalog's row, the Modules page's list, the cache and the state's
recipe all read it.

**The modules come back in the order every list of modules shows them**, the
description table's, and a manifest the table lacks after them by title.
"""

import json
import re

from neutrino_hub import HUB_BUILT_TOOLS, HUB_VERSION
from neutrino_hub.modules.devices.module_table import DEVICE_MODULE_ROWS
from neutrino_hub.modules.devices.source_sets import load_source_sets
from neutrino_hub.modules.devices.constants import (
    DEVICE_ACCOUNT_DATA_DIR_DEFAULT_OS,
    DEVICE_ACCOUNT_DATA_DIRS,
    DEVICE_ARTIFACT_DIRECTORY_KINDS,
    DEVICE_ARTIFACT_FILE_KINDS,
    DEVICE_ARTIFACT_KIND_DMG,
    DEVICE_ARTIFACT_KIND_IMAGE,
    DEVICE_ARTIFACT_KIND_NPM,
    DEVICE_ARTIFACT_KIND_TAR_GZ,
    DEVICE_ARTIFACT_KIND_UV_LOCK,
    DEVICE_ARTIFACT_KIND_ZIP,
    DEVICE_ARTIFACT_PROGRAM_KINDS,
    DEVICE_CAPABILITIES,
    DEVICE_CAPABILITY_DESKTOP,
    DEVICE_CAPABILITY_NETWORK_APP,
    DEVICE_COMPONENT_PATTERN,
    DEVICE_COMPONENTS_KEY,
    DEVICE_DESKTOPS_KEY,
    DEVICE_FEED_ARTIFACT_KEY,
    DEVICE_FEED_KEYS,
    DEVICE_FEED_MIN_RELEASE_KEY,
    DEVICE_FEED_OPTIONAL_KEYS,
    DEVICE_FEED_PRERELEASE_KEY,
    DEVICE_GUEST_LOGINS,
    DEVICE_METHOD_AGENT,
    DEVICE_METHOD_BUILTIN,
    DEVICE_METHOD_CONTAINER,
    DEVICE_METHOD_HUB,
    DEVICE_METHOD_SYSTEM,
    DEVICE_PLATFORM_DESKTOP_KEY,
    DEVICE_PLATFORM_OS,
    DEVICE_RECIPES,
    DEVICE_SYSTEM_VERSION,
)
from neutrino_hub.utils.constants import (
    UTILS_DATA_DIR,
    UTILS_SOURCE_FILE,
    UTILS_SOURCE_RELEASE,
    UTILS_SOURCE_VERSION,
)
from neutrino_hub.utils.json_file import strip_comments
from neutrino_hub.utils.source_fetch import UNCHECKED_PREFIX, is_unchecked
from neutrino_hub.utils.release_sites import release_addresses

MANIFESTS_DIR = UTILS_DATA_DIR / "manifests"
# What a platform entry's ``min_version`` looks like: 2.28, 26100, 12.3.
MANIFEST_VERSION_PATTERN = r"\d+(\.\d+)*"
# A platform key: the system, then a family or an architecture, or both.
MANIFEST_PLATFORM_PATTERN = r"[a-z]+(-[a-z0-9]+){0,2}"
MANIFEST_SHA256_PATTERN = r"sha256:[0-9a-f]{64}"
MANIFEST_INTEGRITY_PATTERN = r"sha512-[A-Za-z0-9+/]+={0,2}"
MANIFEST_GIT_TREE_PATTERN = r"git-tree:[0-9a-f]{40}"
# The digest of a file whose publisher names none: ``none:`` and the SHA-256
# of the file's address. It names the file and checks no byte of it.
MANIFEST_UNCHECKED_PATTERN = re.escape(UNCHECKED_PREFIX) + r"[0-9a-f]{64}"
# The digests a file artifact may name: a sha256 digest, a SHA-512 in npm's
# integrity form, or a ``none:`` digest.
MANIFEST_FILE_DIGEST_PATTERN = (
    f"{MANIFEST_SHA256_PATTERN}|{MANIFEST_INTEGRITY_PATTERN}"
    f"|{MANIFEST_UNCHECKED_PATTERN}"
)
# A build a lock names, and the place its name takes in the lock's file.
MANIFEST_BUILD_PATTERN = r"[a-z][a-z0-9_]*"
MANIFEST_BUILD_PLACEHOLDER = "{build}"
# A lock's file under ``<module>/<version>/``: letters, digits and ``._-``,
# with ``{build}`` in it where the lock names builds.
MANIFEST_LOCK_FILE_PATTERN = r"[A-Za-z0-9._{}-]+\.txt"
# The path of the file a probe reads under each host.
MANIFEST_PROBE_PATTERN = r"/.+"
MODULE_KEYS = {
    "name",
    "title",
    "description",
    "publisher",
    "is_data_forward_only",
    "is_obsolete",
    "uninstall_data",
    "web_share",
    "memory_mib",
    "components",
    "platforms",
}
TOOL_KEYS = (
    MODULE_KEYS
    - {
        "is_data_forward_only",
        "is_obsolete",
        "uninstall_data",
        "web_share",
        "memory_mib",
        "components",
    }
) | {
    "is_module",
    "version",
}
# What ``uninstall_data`` holds, the languages its line may be in, and the two
# it must be in; the panel reads English for a language the line lacks.
UNINSTALL_DATA_KEYS = {"is_deleted", "text"}
UNINSTALL_DATA_LANGUAGES = {"en", "zh-CN", "zh-TW", "ja", "ko", "tr", "ru", "de"}
UNINSTALL_DATA_REQUIRED_LANGUAGES = {"en", "zh-CN"}
# What ``web_share`` holds.
WEB_SHARE_KEYS = {"guest_login"}
# What a component of ``components`` holds, and what its ``desktop`` holds.
COMPONENT_KEYS = {"title", "capabilities", "desktop"}
DESKTOP_KEYS = {"name", "programs", "icon", "environment"}
# A path a shortcut names under the module's directory: parts joined by ``/``,
# none of them ``..``.
MANIFEST_DESKTOP_PATH_PATTERN = r"[A-Za-z0-9 _.+-]+(/[A-Za-z0-9 _.+-]+)*"
# A shortcut's name, and a variable a Linux shortcut sets.
MANIFEST_DESKTOP_NAME_PATTERN = r"[A-Za-z0-9][A-Za-z0-9 _.+-]*"
MANIFEST_VARIABLE_PATTERN = r"[A-Za-z_][A-Za-z0-9_]*"
ENTRY_KEYS = {"runner", "min_version", "install", "requires"}
# What each method's params hold: the keys it must name, and those it may.
PARAMS_REQUIRED = {
    DEVICE_METHOD_AGENT: set(),
    DEVICE_METHOD_BUILTIN: set(),
    DEVICE_METHOD_SYSTEM: {"version", "packages", "verify", "uninstall"},
    DEVICE_METHOD_HUB: {"version", "artifacts", "verify", "uninstall"},
    DEVICE_METHOD_CONTAINER: {"version", "artifacts"},
}
PARAMS_OPTIONAL = {
    DEVICE_METHOD_SYSTEM: {"pre_install"},
    DEVICE_METHOD_HUB: {"packages", "releases"},
    DEVICE_METHOD_CONTAINER: {"releases", "source_sets"},
}
UNINSTALL_KEYS = {
    DEVICE_METHOD_SYSTEM: {"packages", "post_uninstall"},
    DEVICE_METHOD_HUB: {"post_uninstall", "is_data_kept"},
}
# The artifact keys each kind names, beside ``name``, ``kind`` and ``digest``.
# A file artifact names ``sources``, or ``source_set`` where its file is an
# npm package's tarball.
FILE_ARTIFACT_KEYS = {
    "name",
    "kind",
    "digest",
    "file",
    "sources",
    "source_set",
    "directory",
    "member",
}
NPM_ARTIFACT_KEYS = {
    "name",
    "kind",
    "digest",
    "package",
    "source_set",
    "hosts",
    "hosts_probe",
}
IMAGE_ARTIFACT_KEYS = {"name", "kind", "digest", "sources"}
# A lock of Python packages: ``digest``, or ``builds`` naming each build's
# digest, and the sets the files it names come from.
LOCK_ARTIFACT_KEYS = {
    "name",
    "kind",
    "file",
    "digest",
    "builds",
    "directory",
    "source_sets",
}
# A file the hub's cache makes: a tarball whose digest is the git tree of
# what its recipe wrote, and ``from``, the upstream file of the same version
# the recipe reads, ``{file, digest, sources}``.
MADE_ARTIFACT_KEYS = {
    "name",
    "kind",
    "digest",
    "directory",
    "recipe",
    "from",
    "component",
}
MADE_FROM_KEYS = {"file", "digest", "sources"}
# What the recipe keeps of a hub artifact the agent takes from the package
# stream: the bytes come down the stream, so no source is sent. A lock keeps
# the sets its files come from, which the machine fetches.
RECIPE_FILE_ARTIFACT_KEYS = (
    "name",
    "kind",
    "digest",
    "directory",
    "member",
    "component",
)
RECIPE_LOCK_ARTIFACT_KEYS = (
    "name",
    "kind",
    "digest",
    "directory",
    "source_sets",
    "component",
)


def load_module_manifests() -> dict:
    """Read every module manifest, keyed by module name, in display order.

    Returns:
        Module name to its parsed manifest, comment keys removed, in the
        description table's order.

    Raises:
        ValueError: For a manifest whose keys or ``params`` fall outside the
            shapes module_install.md fixes, naming the file and what is wrong.
    """
    loaded = []
    for path, manifest in _read_manifests():
        if manifest.get("is_module") is False:
            continue
        _check_module(path.name, manifest)
        loaded.append((manifest["name"], manifest))
    loaded.sort(key=_display_order)
    return dict(loaded)


def guest_login_of(manifests: dict, module: str) -> str:
    """How an App share's visitor is signed in to one module's page.

    Args:
        manifests: The module manifests, as :func:`load_module_manifests`
            returns them.
        module: The module name.

    Returns:
        The ``guest_login`` its manifest's ``web_share`` names, empty for a
        module with no page or no manifest.
    """
    web_share = (manifests.get(module) or {}).get("web_share")
    if not isinstance(web_share, dict):
        return ""
    return str(web_share.get("guest_login", "") or "")


def is_obsolete(manifest: "dict | None") -> bool:
    """Whether a module is no longer supported: it runs and uninstalls, and installs nowhere new.

    Args:
        manifest: The module's manifest; None for no manifest.

    Returns:
        True when the manifest says ``is_obsolete``.
    """
    return isinstance(manifest, dict) and manifest.get("is_obsolete") is True


def module_components(manifest: "dict | None") -> dict:
    """The components a module's manifest names, by id, in its order.

    Args:
        manifest: The module's manifest; None for no manifest.

    Returns:
        ``{id: {title, capabilities, desktop}}``; empty for a module of one
        component, whose manifest names none.
    """
    held = (manifest or {}).get("components")
    return dict(held) if isinstance(held, dict) else {}


def entry_components(manifest: "dict | None", entry: "dict | None") -> list:
    """The components one platform entry installs.

    Args:
        manifest: The module's manifest.
        entry: Its entry for one platform; None for no entry.

    Returns:
        Each component the entry's ``verify`` names, in the order of the
        manifest's ``components``; empty for a module of one component or
        for no entry.
    """
    verify = entry_params(entry).get("verify")
    if not isinstance(verify, dict):
        return []
    return [name for name in module_components(manifest) if name in verify]


def supported_components(
    manifest: "dict | None", entry: "dict | None", platform: dict
) -> list:
    """The components one machine can install.

    Args:
        manifest: The module's manifest.
        entry: Its entry for the machine's platform.
        platform: The tuple the agent reported; a component with a
            ``desktop`` needs ``has_desktop`` true in it.

    Returns:
        The entry's components, those with a ``desktop`` left out on a
        machine that reports no desktop, in the manifest's order.
    """
    components = module_components(manifest)
    is_desktop = platform.get(DEVICE_PLATFORM_DESKTOP_KEY) is True
    return [
        name
        for name in entry_components(manifest, entry)
        if is_desktop or "desktop" not in components[name]
    ]


def chosen_components(
    manifest: "dict | None", entry: "dict | None", platform: dict, chosen
) -> list:
    """The components one machine installs: its choice among those it can install.

    Args:
        manifest: The module's manifest.
        entry: Its entry for the machine's platform.
        platform: The tuple the agent reported.
        chosen: The ids ``modules.json`` names for the module; None for
            none named, which chooses every component the machine can
            install, as does a choice of none the machine can install,
            such as a desktop program's on a machine that lost its desktop.

    Returns:
        The ids, in the manifest's order; empty for a module of one
        component.
    """
    supported = supported_components(manifest, entry, platform)
    if chosen is None:
        return supported
    return [name for name in supported if name in chosen] or supported


def is_network_app_chosen(
    manifest: "dict | None", entry: "dict | None", platform: dict, chosen
) -> bool:
    """Whether one machine installs the component of a module that serves its network app.

    Args:
        manifest: The module's manifest.
        entry: Its entry for the machine's platform; None for none known.
        platform: The tuple the agent reported.
        chosen: The ids ``modules.json`` names for the module; None for
            none named.

    Returns:
        True for a module of one component and for no entry known; for a
        module of several, whether a component the machine installs names
        ``network_app``.
    """
    components = module_components(manifest)
    if not components or entry is None:
        return True
    return any(
        DEVICE_CAPABILITY_NETWORK_APP in (components[name].get("capabilities") or [])
        for name in chosen_components(manifest, entry, platform, chosen)
    )


def component_capabilities(manifest: "dict | None", entry: "dict | None") -> list:
    """The capabilities a module's components give on one platform.

    Args:
        manifest: The module's manifest.
        entry: Its entry for the platform; None reads every component.

    Returns:
        Each capability any of the entry's components names, in the order
        ``DEVICE_CAPABILITIES`` lists them; empty for a module of one
        component.
    """
    components = module_components(manifest)
    names = entry_components(manifest, entry) if entry is not None else components
    given = {
        capability
        for name in names
        for capability in components[name].get("capabilities") or []
    }
    return [capability for capability in DEVICE_CAPABILITIES if capability in given]


def component_recipe(
    recipe: dict, manifest: "dict | None", platform: dict, chosen: list
) -> dict:
    """A recipe with the components one machine installs and their shortcuts.

    Args:
        recipe: The recipe :func:`module_recipe` composed.
        manifest: The module's manifest.
        platform: The tuple the agent reported, whose ``os`` picks each
            shortcut's program.
        chosen: The ids the machine installs, as :func:`chosen_components`
            gives them.

    Returns:
        The recipe with ``components``, the chosen ids, and ``desktops``,
        ``{id: {name, program, icon, environment}}`` for each component of
        the manifest whose ``desktop`` names a program for the machine's
        system; the recipe as it was for a module of one component.
    """
    components = module_components(manifest)
    if not components or not recipe:
        return recipe
    os_name = str(platform.get("os", "") or "")
    desktops = {}
    for name, component in components.items():
        desktop = component.get("desktop")
        program = ((desktop or {}).get("programs") or {}).get(os_name)
        if not program:
            continue
        desktops[name] = {
            "name": str(desktop["name"]),
            "program": str(program),
            "icon": str(desktop.get("icon", "") or ""),
            "environment": dict(desktop.get("environment") or {}),
        }
    return {
        **recipe,
        DEVICE_COMPONENTS_KEY: list(chosen),
        DEVICE_DESKTOPS_KEY: desktops,
    }


def load_tool_manifests() -> dict:
    """Read every manifest that names a program the agent runs rather than a module.

    A manifest that names no version is one the release builds, filled
    from the build's stamp by :func:`built_tool`.

    Returns:
        Name to its parsed manifest, comment keys removed, for each manifest
        that says ``is_module: false`` and is held.

    Raises:
        ValueError: For one whose keys or artifacts fall outside the shape
            module_install.md fixes for it.
    """
    loaded = {}
    for path, manifest in _read_manifests():
        if manifest.get("is_module") is not False:
            continue
        if "version" not in manifest:
            manifest = built_tool(
                manifest, HUB_BUILT_TOOLS.get(str(manifest.get("name", "")))
            )
            if manifest is None:
                continue
        _check_tool(path.name, manifest)
        loaded[manifest["name"]] = manifest
    return loaded


def built_tool(manifest: dict, built: "dict | None") -> "dict | None":
    """A tool manifest the release builds, filled from the build's stamp.

    Args:
        manifest: The manifest as its file says it, with no version and no
            digest.
        built: The stamp's ``{version, digests}`` for it, ``digests``
            mapping each file's name to its digest; None for no stamp.

    Returns:
        The manifest with the version, and each platform whose every
        artifact's file the stamp names, with that digest; None when the
        stamp names none.
    """
    if not built:
        return None
    version = str(built.get("version", ""))
    digests = built.get("digests") or {}
    platforms = {}
    for key, entry in (manifest.get("platforms") or {}).items():
        artifacts = [
            {**artifact, "digest": digests.get(artifact_file(artifact, version), "")}
            for artifact in entry.get("artifacts") or []
        ]
        if artifacts and all(artifact["digest"] for artifact in artifacts):
            platforms[key] = {**entry, "artifacts": artifacts}
    if not platforms:
        return None
    return {**manifest, "version": version, "platforms": platforms}


def platform_keys(platform: dict) -> list:
    """The manifest keys a platform tuple matches, in the order they are tried.

    Args:
        platform: The tuple the agent reported: ``os``, ``family``, ``arch``.

    Returns:
        ``<os>-<family>-<arch>``, ``<os>-<family>``, ``<os>-<arch>`` and
        ``<os>``; the first a manifest names wins. Empty when the machine
        has not reported a platform yet.
    """
    if not platform:
        return []
    os_name = str(platform.get("os", ""))
    family = str(platform.get("family", ""))
    arch = str(platform.get("arch", ""))
    keys = []
    if family:
        keys.append(f"{os_name}-{family}-{arch}")
        keys.append(f"{os_name}-{family}")
    keys.append(f"{os_name}-{arch}")
    keys.append(os_name)
    return keys


def resolve_platform_entry(manifest: dict, platform: dict) -> tuple:
    """The manifest's entry for one machine's platform, and the key it matched.

    Args:
        manifest: The module's manifest.
        platform: The tuple the agent reported.

    Returns:
        ``(platform_key, entry)``, or ``("", None)`` when the manifest names
        no entry for the platform. An entry whose ``min_version`` is above
        the tuple's ``version`` is no entry; a tuple with no ``version`` is
        not ruled out.
    """
    platforms = manifest.get("platforms", {})
    for key in platform_keys(platform):
        if key in platforms:
            entry = platforms[key]
            floor = str(entry.get("min_version", "") or "")
            if is_version_below(str(platform.get("version", "") or ""), floor):
                return "", None
            return key, entry
    return "", None


def is_version_below(version: str, floor: str) -> bool:
    """Whether a reported system version is below a manifest's floor.

    Both are dotted numbers compared part by part: ``2.27`` is below
    ``2.28``, ``15.3.1`` is not below ``12.3``.

    Args:
        version: What the agent reported; empty when it reported none.
        floor: The entry's ``min_version``; empty when it names none.

    Returns:
        True only when both are given and ``version`` is lower.
    """
    if not version or not floor:
        return False
    return version_parts(version) < version_parts(floor)


def version_parts(version: str) -> tuple:
    """A dotted version as the tuple of its leading numbers.

    Args:
        version: A version such as ``2.36``, ``26100`` or ``15.3.1``.

    Returns:
        One int per part, from each part's leading digits; 0 for a part
        with none.
    """
    parts = []
    for part in version.strip().split("."):
        lead = re.match(r"\d*", part).group()
        parts.append(int(lead) if lead else 0)
    return tuple(parts)


def release_parts(version: str) -> tuple:
    """A module version as the key that orders it among its publisher's releases.

    Args:
        version: A version such as ``1.37.3`` or ``0.3.0-rc.4``; a ``+suffix``
            is ignored.

    Returns:
        ``(numbers, stage)``: the dotted number's parts, as
        :func:`version_parts` reads them, then ``(1,)`` for a release and
        ``(0, ...)`` for one before it, whose parts after the ``-`` order
        numbers by value below words by their letters, so ``0.3.0-alpha.1``
        < ``0.3.0-rc.4`` < ``0.3.0``.
    """
    head, _, pre = version.strip().split("+", 1)[0].partition("-")
    numbers = version_parts(head)
    if not pre:
        return numbers, (1,)
    stage = tuple(
        (0, int(part), "") if part.isdigit() else (1, 0, part)
        for part in pre.split(".")
    )
    return numbers, (0,) + stage


def entry_method(entry: "dict | None") -> str:
    """The install method one platform entry names, empty for no entry."""
    if not isinstance(entry, dict):
        return ""
    return str((entry.get("install") or {}).get("method", "") or "")


def entry_params(entry: "dict | None") -> dict:
    """The install params one platform entry names, empty for no entry."""
    if not isinstance(entry, dict):
        return {}
    return dict((entry.get("install") or {}).get("params") or {})


def entry_version(manifest: dict, entry: "dict | None") -> str:
    """The tested version one entry installs.

    Args:
        manifest: The module's or the tool's manifest.
        entry: Its entry for one platform.

    Returns:
        A tool's top-level version, the params' ``version`` of a module
        entry (``system`` for a system entry), empty for an ``agent`` or a
        ``builtin`` entry or for no entry.
    """
    if manifest.get("is_module") is False:
        return str(manifest.get("version", "") or "")
    return str(entry_params(entry).get("version", "") or "")


def entry_requires(entry: "dict | None") -> list:
    """The modules one platform entry requires, empty for no entry."""
    if not isinstance(entry, dict):
        return []
    return [str(name) for name in entry.get("requires") or []]


def missing_requirement(manifests: dict, entry: "dict | None", platform: dict) -> str:
    """The first module an entry requires that resolves no entry for a platform.

    Args:
        manifests: The module manifests, as :func:`load_module_manifests`
            returns them.
        entry: The requiring module's entry for the platform.
        platform: The tuple the agent reported.

    Returns:
        The module's name; empty when every required module resolves an
        entry, or the entry requires none.
    """
    for name in entry_requires(entry):
        _, held = resolve_platform_entry(manifests.get(name) or {}, platform)
        if held is None:
            return name
    return ""


def entry_artifacts(manifest: dict, entry: "dict | None") -> list:
    """The artifacts one platform entry installs.

    Args:
        manifest: The module's or the tool's manifest.
        entry: Its entry for one platform.

    Returns:
        The artifacts as the manifest names them; empty for an entry of a
        method that names none, or for no entry.
    """
    if not isinstance(entry, dict):
        return []
    if manifest.get("is_module") is False:
        return [dict(item) for item in entry.get("artifacts") or []]
    return [dict(item) for item in entry_params(entry).get("artifacts") or []]


def is_digest_checked(manifest: dict, entry: "dict | None") -> bool:
    """Whether every file of one platform entry is checked against its publisher's digest.

    Args:
        manifest: The module's manifest.
        entry: Its entry for one platform.

    Returns:
        False when an artifact's digest is a ``none:`` one, its publisher
        naming none; True otherwise, and for no entry.
    """
    return not any(
        is_unchecked(str(artifact.get("digest", "") or ""))
        for artifact in entry_artifacts(manifest, entry)
    )


def is_made_artifact(artifact: dict) -> bool:
    """Whether an artifact is a file the hub's cache makes from an upstream file.

    Args:
        artifact: The artifact as the manifest names it.

    Returns:
        True when it names a ``recipe``.
    """
    return "recipe" in artifact


def artifact_file(artifact: dict, version: str) -> str:
    """The file one artifact names, its version filled in.

    Args:
        artifact: The artifact.
        version: The version installed.

    Returns:
        The file's name; the artifact's name for an artifact that names no
        file.
    """
    file = str(artifact.get("file", "") or artifact.get("name", "") or "")
    return file.replace(UTILS_SOURCE_VERSION, version)


def artifact_sources(
    artifact: dict, version: str, *, hub_version: str = HUB_VERSION, sites=None
) -> list:
    """Every address that serves one artifact, filled in.

    ``{file}`` is the artifact's file and ``{version}`` the version
    installed; a source naming ``{release}`` becomes one address per release
    site the hub's build stamped, at the release the hub came from, and none
    in a checkout. An artifact that names a source set is its file under each
    of the set's sources, the first source first.

    Args:
        artifact: The artifact.
        version: The version installed.
        hub_version: The hub's own version, the release ``{release}`` names.
        sites: The stamped sites; None reads this hub's stamp.

    Returns:
        The addresses, in the manifest's order.
    """
    file = artifact_file(artifact, version)
    if artifact.get("source_set"):
        held = load_source_sets().get(str(artifact["source_set"])) or {}
        return [
            f"{str(source).rstrip('/')}/{file}" for source in held.get("sources") or []
        ]
    filled = []
    for source in artifact.get("sources") or []:
        text = str(source).replace(UTILS_SOURCE_FILE, file)
        text = text.replace(UTILS_SOURCE_VERSION, version)
        if UTILS_SOURCE_RELEASE in text:
            filled += [
                text.replace(UTILS_SOURCE_RELEASE, address)
                for address in release_addresses(hub_version, sites=sites)
            ]
        else:
            filled.append(text)
    return filled


def module_recipe(entry: "dict | None", *, build: str = "") -> dict:
    """The recipe the state carries for one module on one machine.

    Args:
        entry: The module's entry for the machine's platform.
        build: The build a lock that names ``builds`` is sent for; a lock
            naming no such build is left out.

    Returns:
        ``{runner, method, params}``: the params without ``releases``, each
        artifact the agent takes from the package stream without its file
        and sources, a lock with its digest and the sets its files come
        from, and an ``npm`` or ``image`` artifact with its sources;
        ``requires`` beside them where the entry names it; empty for no
        entry.
    """
    if not isinstance(entry, dict):
        return {}
    method = entry_method(entry)
    params = {
        key: value for key, value in entry_params(entry).items() if key != "releases"
    }
    if "artifacts" in params:
        params["artifacts"] = [
            sent
            for sent in (_recipe_artifact(item, build) for item in params["artifacts"])
            if sent is not None
        ]
    recipe = {
        "runner": str(entry.get("runner", "") or ""),
        "method": method,
        "params": params,
    }
    if entry_requires(entry):
        recipe["requires"] = entry_requires(entry)
    return recipe


def lock_builds(manifest: dict, entry: "dict | None") -> list:
    """The builds one entry's locks name.

    Args:
        manifest: The module's manifest.
        entry: Its entry for one platform.

    Returns:
        Each build a ``uv_lock`` artifact's ``builds`` names, in the
        manifest's order; empty for an entry whose locks name none.
    """
    builds = []
    for artifact in entry_artifacts(manifest, entry):
        if artifact.get("kind") != DEVICE_ARTIFACT_KIND_UV_LOCK:
            continue
        for build in artifact.get("builds") or {}:
            if build not in builds:
                builds.append(str(build))
    return builds


def lock_path(manifest: dict, version: str, artifact: dict, build: str = ""):
    """Where the hub's package holds one lock.

    Args:
        manifest: The module's manifest.
        version: The version the lock is of.
        artifact: The ``uv_lock`` artifact.
        build: The build, for a lock that names ``builds``.

    Returns:
        ``manifests/<module>/<version>/<file>``, ``{build}`` in the file
        filled in.
    """
    file = str(artifact.get("file", "") or "").replace(
        MANIFEST_BUILD_PLACEHOLDER, build
    )
    return MANIFESTS_DIR / str(manifest.get("name", "")) / version / file


def lock_digest(artifact: dict, build: str = "") -> str:
    """The digest of one lock for one build.

    Args:
        artifact: The ``uv_lock`` artifact.
        build: The build, for a lock that names ``builds``.

    Returns:
        Its ``sha256:<hex>``; empty for a build the lock does not name.
    """
    builds = artifact.get("builds")
    if isinstance(builds, dict):
        return str(builds.get(build, "") or "")
    return str(artifact.get("digest", "") or "")


def manifest_methods(manifest: dict) -> list:
    """Every method a manifest's entries name, in entry order.

    Args:
        manifest: The module's manifest.

    Returns:
        The methods, each once.
    """
    methods = []
    for entry in (manifest.get("platforms") or {}).values():
        method = entry_method(entry)
        if method and method not in methods:
            methods.append(method)
    return methods


def uninstall_line(manifest: dict, platform: dict) -> "dict | None":
    """The line one machine's uninstall dialog shows for a module's data.

    Args:
        manifest: The module's manifest.
        platform: The tuple the machine reported, whose ``os`` picks the
            per-account data directory.

    Returns:
        ``{is_deleted, text}``, each line with ``{data_dir}`` written in for
        the machine's system. None for a module the agent carries.
    """
    held = manifest.get("uninstall_data")
    if not isinstance(held, dict):
        return None
    os_name = platform.get("os")
    if os_name not in DEVICE_ACCOUNT_DATA_DIRS:
        os_name = DEVICE_ACCOUNT_DATA_DIR_DEFAULT_OS
    data_dir = DEVICE_ACCOUNT_DATA_DIRS[os_name].format(module=manifest["name"])
    return {
        "is_deleted": held["is_deleted"] is True,
        "text": {
            language: line.replace("{data_dir}", data_dir)
            for language, line in held["text"].items()
        },
    }


def manifests_stamp() -> tuple:
    """A cheap fingerprint of the manifest files, for cache keys.

    Returns:
        A tuple that changes whenever a manifest is added, removed or edited.
    """
    if not MANIFESTS_DIR.is_dir():
        return ()
    entries = []
    for path in sorted(MANIFESTS_DIR.glob("*.json")):
        try:
            stat = path.stat()
        except OSError:
            continue
        entries.append((path.name, stat.st_mtime_ns, stat.st_size))
    return tuple(entries)


def _recipe_artifact(artifact: dict, build: str) -> "dict | None":
    """One artifact as the recipe carries it, None for a lock of no such build."""
    kind = artifact.get("kind")
    if kind in (DEVICE_ARTIFACT_KIND_NPM, DEVICE_ARTIFACT_KIND_IMAGE):
        return dict(artifact)
    if kind == DEVICE_ARTIFACT_KIND_UV_LOCK:
        digest = lock_digest(artifact, build)
        if not digest:
            return None
        sent = {
            key: artifact[key] for key in RECIPE_LOCK_ARTIFACT_KEYS if key in artifact
        }
        sent["digest"] = digest
        return sent
    return {key: artifact[key] for key in RECIPE_FILE_ARTIFACT_KEYS if key in artifact}


def _read_manifests() -> list:
    """Every manifest file, parsed, as ``(path, manifest)``.

    Raises:
        ValueError: For a file that is not a JSON object.
    """
    if not MANIFESTS_DIR.is_dir():
        return []
    read = []
    for path in sorted(MANIFESTS_DIR.glob("*.json")):
        try:
            manifest = strip_comments(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as error:
            raise ValueError(f"manifest {path.name}: {error}") from error
        if not isinstance(manifest, dict):
            raise ValueError(f"manifest {path.name}: must be an object")
        read.append((path, manifest))
    return read


def _display_order(pair: tuple) -> tuple:
    """Where one ``(name, manifest)`` sorts: by its table row, then by title."""
    name, manifest = pair
    names = [row.name for row in DEVICE_MODULE_ROWS]
    rank = names.index(name) if name in names else len(names)
    return rank, str(manifest.get("title", name)).lower()


def _refuse(file_name: str, where: str, what: str) -> None:
    """Raise the loader's refusal for one part of one manifest.

    Raises:
        ValueError: Always.
    """
    named = f"{file_name}: {where}" if where else file_name
    raise ValueError(f"manifest {named} {what}")


def _check_keys(file_name: str, where: str, held: dict, allowed: set, required: set):
    """Refuse a mapping holding a key outside ``allowed`` or lacking one of ``required``.

    Raises:
        ValueError: Naming the first stray or missing key.
    """
    if not isinstance(held, dict):
        _refuse(file_name, where, "must be an object")
    stray = sorted(set(held) - allowed)
    if stray:
        _refuse(file_name, where, f"names {', '.join(stray)}, which it may not")
    missing = sorted(required - set(held))
    if missing:
        _refuse(file_name, where, f"must name {', '.join(missing)}")


def _check_text(file_name: str, where: str, value, *, pattern: str = "") -> None:
    """Refuse a value that is not a string that is not empty, or not of a pattern.

    Raises:
        ValueError: Naming the value.
    """
    if not isinstance(value, str) or not value:
        _refuse(file_name, where, "must be a string that is not empty")
    if pattern and not re.fullmatch(pattern, value):
        _refuse(file_name, where, f"is not of the form {pattern}, not {value!r}")


def _check_texts(file_name: str, where: str, value, *, is_empty_allowed=True) -> None:
    """Refuse a value that is not a list of strings that are not empty.

    Raises:
        ValueError: Naming the list.
    """
    if not isinstance(value, list) or (not value and not is_empty_allowed):
        _refuse(file_name, where, "must be a list of strings")
    for item in value:
        _check_text(file_name, where, item)


def _check_identity(file_name: str, manifest: dict) -> None:
    """Refuse a manifest whose identity is missing or not shaped.

    Raises:
        ValueError: Naming the field.
    """
    for field in ("name", "title", "description", "publisher"):
        _check_text(file_name, field, manifest.get(field))
    if manifest["name"] != file_name.removesuffix(".json"):
        _refuse(file_name, "name", "must be the file's own name")
    if "is_data_forward_only" in manifest and not isinstance(
        manifest["is_data_forward_only"], bool
    ):
        _refuse(file_name, "is_data_forward_only", "must be true or false")
    platforms = manifest.get("platforms")
    if not isinstance(platforms, dict) or not platforms:
        _refuse(file_name, "platforms", "must name at least one platform")
    for key in platforms:
        system = key.split("-", 1)[0]
        if not re.fullmatch(MANIFEST_PLATFORM_PATTERN, key) or (
            system not in DEVICE_PLATFORM_OS
        ):
            _refuse(file_name, f"platform {key}", "is no platform key")


def _check_module(file_name: str, manifest: dict) -> None:
    """Refuse a module manifest outside the shapes of module_install.md.

    Raises:
        ValueError: Naming the file, the place and what is wrong.
    """
    _check_keys(file_name, "", manifest, MODULE_KEYS, {"platforms"})
    _check_identity(file_name, manifest)
    is_carried = manifest_methods(manifest) == [DEVICE_METHOD_AGENT]
    if is_carried and "uninstall_data" in manifest:
        _refuse(
            file_name, "uninstall_data", "is not named by a module the agent carries"
        )
    if not is_carried and "uninstall_data" not in manifest:
        _refuse(file_name, "uninstall_data", "is missing")
    if "uninstall_data" in manifest:
        _check_uninstall_data(file_name, manifest)
    if "web_share" in manifest:
        _check_web_share(file_name, manifest["web_share"])
    if "memory_mib" in manifest:
        _check_memory(file_name, manifest)
    if "is_obsolete" in manifest and not isinstance(manifest["is_obsolete"], bool):
        _refuse(file_name, "is_obsolete", "must be true or false")
    components = ()
    if "components" in manifest:
        _check_components(file_name, manifest["components"])
        components = tuple(manifest["components"])
    for key, entry in manifest["platforms"].items():
        where = f"platform {key}"
        _check_keys(file_name, where, entry, ENTRY_KEYS, {"runner", "install"})
        _check_text(file_name, f"{where} runner", entry["runner"])
        if "min_version" in entry:
            _check_text(
                file_name,
                f"{where} min_version",
                entry["min_version"],
                pattern=MANIFEST_VERSION_PATTERN,
            )
        install = entry["install"]
        _check_keys(
            file_name,
            f"{where} install",
            install,
            {"method", "params"},
            {"method", "params"},
        )
        method = install["method"]
        if method not in PARAMS_REQUIRED:
            _refuse(
                file_name, f"{where} method", f"is no install method, not {method!r}"
            )
        _check_params(
            file_name, where, method, install["params"], components=components
        )
        if "requires" in entry:
            _check_requires(file_name, where, manifest["name"], entry["requires"])


def _check_components(file_name: str, components) -> None:
    """Refuse a ``components`` table of another shape.

    Raises:
        ValueError: For an empty table, an id not of its form, keys outside
            a component's, a title missing in English or Simplified Chinese,
            a capability outside the three or named twice, ``desktop``
            named in the capabilities without a ``desktop`` or the other way
            round, a ``desktop`` of another shape, or two components with a
            ``desktop``.
    """
    if not isinstance(components, dict) or not components:
        _refuse(file_name, "components", "must name at least one component")
    desktops = 0
    for name, component in components.items():
        where = f"component {name}"
        _check_text(file_name, where, name, pattern=DEVICE_COMPONENT_PATTERN)
        _check_keys(
            file_name, where, component, COMPONENT_KEYS, {"title", "capabilities"}
        )
        _check_keys(
            file_name,
            f"{where} title",
            component["title"],
            UNINSTALL_DATA_LANGUAGES,
            UNINSTALL_DATA_REQUIRED_LANGUAGES,
        )
        for language, title in component["title"].items():
            _check_text(file_name, f"{where} title {language}", title)
        capabilities = component["capabilities"]
        _check_texts(file_name, f"{where} capabilities", capabilities)
        if len(set(capabilities)) != len(capabilities) or not set(capabilities) <= set(
            DEVICE_CAPABILITIES
        ):
            _refuse(
                file_name,
                f"{where} capabilities",
                f"must name each of {', '.join(DEVICE_CAPABILITIES)} at most once",
            )
        if (DEVICE_CAPABILITY_DESKTOP in capabilities) != ("desktop" in component):
            _refuse(
                file_name,
                f"{where} desktop",
                "is named together with the desktop capability alone",
            )
        if "desktop" in component:
            desktops += 1
            _check_desktop(file_name, f"{where} desktop", component["desktop"])
    if desktops > 1:
        _refuse(file_name, "components", "name a desktop in one component at most")


def _check_desktop(file_name: str, where: str, desktop) -> None:
    """Refuse a component's ``desktop`` of another shape.

    Raises:
        ValueError: For keys outside a desktop's, a name not of its form, no
            program, a program of a system the manifests do not name, a path
            not inside the module's directory, or a variable not of its form.
    """
    _check_keys(file_name, where, desktop, DESKTOP_KEYS, {"name", "programs"})
    _check_text(
        file_name,
        f"{where} name",
        desktop["name"],
        pattern=MANIFEST_DESKTOP_NAME_PATTERN,
    )
    programs = desktop["programs"]
    if not isinstance(programs, dict) or not programs:
        _refuse(file_name, f"{where} programs", "must name at least one system")
    paths = list(programs.items())
    if "icon" in desktop:
        paths.append(("icon", desktop["icon"]))
    for system, path in paths:
        if system != "icon" and system not in DEVICE_PLATFORM_OS:
            _refuse(file_name, f"{where} programs", f"names no system, {system!r}")
        _check_text(
            file_name, f"{where} {system}", path, pattern=MANIFEST_DESKTOP_PATH_PATTERN
        )
        if ".." in path.split("/"):
            _refuse(file_name, f"{where} {system}", "must stay inside the module")
    environment = desktop.get("environment", {})
    if not isinstance(environment, dict):
        _refuse(file_name, f"{where} environment", "must be an object")
    for variable, value in environment.items():
        _check_text(
            file_name,
            f"{where} environment",
            variable,
            pattern=MANIFEST_VARIABLE_PATTERN,
        )
        _check_text(file_name, f"{where} environment {variable}", value)


def _check_requires(file_name: str, where: str, module: str, requires) -> None:
    """Refuse a ``requires`` that is no list of module names, names one twice or names its own module.

    Raises:
        ValueError: Naming the place and what is wrong.
    """
    _check_texts(file_name, f"{where} requires", requires, is_empty_allowed=False)
    if len(set(requires)) != len(requires):
        _refuse(file_name, f"{where} requires", "names a module twice")
    if module in requires:
        _refuse(file_name, f"{where} requires", "names its own module")


def _check_web_share(file_name: str, web_share) -> None:
    """Refuse a ``web_share`` of another shape.

    Raises:
        ValueError: For keys outside ``{guest_login}``, or a ``guest_login``
            outside the three.
    """
    _check_keys(file_name, "web_share", web_share, WEB_SHARE_KEYS, WEB_SHARE_KEYS)
    if web_share["guest_login"] not in DEVICE_GUEST_LOGINS:
        _refuse(
            file_name,
            "web_share guest_login",
            f"is no guest login, not {web_share['guest_login']!r}",
        )


def _check_uninstall_data(file_name: str, manifest: dict) -> None:
    """Refuse an ``uninstall_data`` of another shape, or one that disagrees with the entries.

    Raises:
        ValueError: For keys outside ``{is_deleted, text}``, a line missing in
            English or Simplified Chinese, a line in a language the panel does
            not speak, an empty line, or ``is_deleted`` against what an entry's
            method or ``is_data_kept`` says.
    """
    held = manifest["uninstall_data"]
    _check_keys(
        file_name, "uninstall_data", held, UNINSTALL_DATA_KEYS, UNINSTALL_DATA_KEYS
    )
    if not isinstance(held["is_deleted"], bool):
        _refuse(file_name, "uninstall_data is_deleted", "must be true or false")
    _check_keys(
        file_name,
        "uninstall_data text",
        held["text"],
        UNINSTALL_DATA_LANGUAGES,
        UNINSTALL_DATA_REQUIRED_LANGUAGES,
    )
    for language, line in held["text"].items():
        _check_text(file_name, f"uninstall_data text {language}", line)
    for key, entry in manifest["platforms"].items():
        install = entry.get("install") if isinstance(entry, dict) else None
        method = install.get("method") if isinstance(install, dict) else None
        params = install.get("params") if isinstance(install, dict) else None
        removal = params.get("uninstall") if isinstance(params, dict) else None
        is_deleted = method == DEVICE_METHOD_CONTAINER or (
            method == DEVICE_METHOD_HUB
            and isinstance(removal, dict)
            and removal.get("is_data_kept") is False
        )
        if method != DEVICE_METHOD_AGENT and held["is_deleted"] != is_deleted:
            _refuse(
                file_name,
                "uninstall_data is_deleted",
                f"disagrees with platform {key}",
            )


def _check_memory(file_name: str, manifest: dict) -> None:
    """Refuse a ``memory_mib`` of another shape, or on a module with no ``container`` entry.

    Raises:
        ValueError: Naming the field and what is wrong.
    """
    held = manifest["memory_mib"]
    if isinstance(held, bool) or not isinstance(held, int) or held <= 0:
        _refuse(file_name, "memory_mib", "must be a whole number above 0")
    if DEVICE_METHOD_CONTAINER not in manifest_methods(manifest):
        _refuse(file_name, "memory_mib", "is named by a container module alone")


def _check_params(
    file_name: str, where: str, method: str, params, *, components: tuple = ()
) -> None:
    """Refuse ``params`` outside the shape their method fixes.

    A module that names ``components`` has a ``hub`` entry on every
    platform, a ``verify`` per component the entry installs, and every
    artifact naming its component.

    Raises:
        ValueError: Naming the place and what is wrong.
    """
    required = PARAMS_REQUIRED[method]
    allowed = required | PARAMS_OPTIONAL.get(method, set())
    _check_keys(file_name, f"{where} params", params, allowed, required)
    if components and method != DEVICE_METHOD_HUB:
        _refuse(file_name, f"{where} method", "of a module with components is hub")
    if method in (DEVICE_METHOD_AGENT, DEVICE_METHOD_BUILTIN):
        return
    if method == DEVICE_METHOD_SYSTEM and params["version"] != DEVICE_SYSTEM_VERSION:
        _refuse(file_name, f"{where} version", "of a system entry must be system")
    _check_text(file_name, f"{where} version", params["version"])
    for field in ("packages", "pre_install"):
        if field in params:
            _check_texts(file_name, f"{where} {field}", params[field])
    if "verify" in required and components:
        _check_component_verify(file_name, where, params, components)
    elif "verify" in required:
        _check_text(file_name, f"{where} verify", params["verify"])
    if not components:
        for artifact in params.get("artifacts") or []:
            if isinstance(artifact, dict) and "component" in artifact:
                _refuse(file_name, f"{where} artifacts", "name no component")
    if method in UNINSTALL_KEYS:
        keys = UNINSTALL_KEYS[method]
        removal = params["uninstall"]
        _check_keys(file_name, f"{where} uninstall", removal, keys, keys)
        for field in ("packages", "post_uninstall"):
            if field in keys:
                _check_texts(file_name, f"{where} uninstall {field}", removal[field])
        if "is_data_kept" in keys and not isinstance(removal["is_data_kept"], bool):
            _refuse(file_name, f"{where} is_data_kept", "must be true or false")
    has_lock = any(
        isinstance(artifact, dict)
        and artifact.get("kind") == DEVICE_ARTIFACT_KIND_UV_LOCK
        for artifact in params.get("artifacts") or []
    )
    if method == DEVICE_METHOD_HUB and has_lock and "releases" in params:
        _refuse(file_name, f"{where} releases", "is named beside a uv_lock")
    if "releases" in params:
        feeds = params["releases"]
        if not isinstance(feeds, list) or not feeds:
            _refuse(file_name, f"{where} releases", "must list at least one feed")
        named = {
            artifact.get("name")
            for artifact in params.get("artifacts") or []
            if isinstance(artifact, dict)
        }
        for feed in feeds:
            _check_feed(file_name, f"{where} releases", feed)
            if DEVICE_FEED_ARTIFACT_KEY in feed:
                _check_text(
                    file_name,
                    f"{where} releases {DEVICE_FEED_ARTIFACT_KEY}",
                    feed[DEVICE_FEED_ARTIFACT_KEY],
                )
                if feed[DEVICE_FEED_ARTIFACT_KEY] not in named:
                    _refuse(
                        file_name,
                        f"{where} releases {DEVICE_FEED_ARTIFACT_KEY}",
                        "names no artifact of the entry",
                    )
    if "source_sets" in params:
        sets = params["source_sets"]
        _check_texts(file_name, f"{where} source_sets", sets)
        defined = load_source_sets()
        for name in sets:
            if name not in defined:
                _refuse(file_name, f"{where} source_sets", f"names no set, {name!r}")
    if "artifacts" in required:
        kinds = (
            (DEVICE_ARTIFACT_KIND_IMAGE,)
            if method == DEVICE_METHOD_CONTAINER
            else DEVICE_ARTIFACT_FILE_KINDS
            + (DEVICE_ARTIFACT_KIND_NPM, DEVICE_ARTIFACT_KIND_UV_LOCK)
        )
        _check_artifacts(
            file_name,
            where,
            params["artifacts"],
            kinds,
            locks=MANIFESTS_DIR / file_name.removesuffix(".json") / params["version"],
        )


def _check_component_verify(
    file_name: str, where: str, params: dict, components: tuple
) -> None:
    """Refuse a ``verify`` that is no command per component, or artifacts that do not match it.

    Raises:
        ValueError: For a ``verify`` that is no object naming at least one
            component of ``components``, a command that is no string, an
            artifact naming no component or one ``verify`` lacks, or a
            component ``verify`` names and no artifact installs.
    """
    verify = params["verify"]
    if not isinstance(verify, dict) or not verify:
        _refuse(file_name, f"{where} verify", "must name a command per component")
    for name, command in verify.items():
        if name not in components:
            _refuse(file_name, f"{where} verify", f"names no component, {name!r}")
        _check_text(file_name, f"{where} verify {name}", command)
    installed = set()
    for artifact in params.get("artifacts") or []:
        held = artifact.get("component") if isinstance(artifact, dict) else None
        if held not in verify:
            _refuse(
                file_name,
                f"{where} artifacts",
                f"name a component verify names, not {held!r}",
            )
        installed.add(held)
        is_placed = artifact.get("kind") in DEVICE_ARTIFACT_FILE_KINDS
        if len(components) > 1 and is_placed and "directory" not in artifact:
            if artifact.get("kind") not in DEVICE_ARTIFACT_PROGRAM_KINDS:
                _refuse(
                    file_name,
                    f"{where} artifact {artifact.get('name')}",
                    "of a module of several components names a directory",
                )
    for name in verify:
        if name not in installed:
            _refuse(
                file_name, f"{where} verify {name}", "names no artifact's component"
            )


def _check_feed(file_name: str, where: str, feed) -> None:
    """Refuse a feed whose kind is unknown, whose keys are not its kind's, or whose floor or prerelease switch is malformed.

    Raises:
        ValueError: Naming the feed.
    """
    kind = feed.get("kind") if isinstance(feed, dict) else None
    if kind not in DEVICE_FEED_KEYS:
        _refuse(file_name, where, f"names a feed of no known kind, {kind!r}")
    keys = {"kind", "sources"} | set(DEVICE_FEED_KEYS[kind])
    allowed = keys | set(DEVICE_FEED_OPTIONAL_KEYS[kind])
    _check_keys(file_name, f"{where} {kind}", feed, allowed, keys)
    _check_texts(
        file_name, f"{where} {kind} sources", feed["sources"], is_empty_allowed=False
    )
    for key in DEVICE_FEED_KEYS[kind]:
        _check_text(file_name, f"{where} {kind} {key}", feed[key])
    if DEVICE_FEED_MIN_RELEASE_KEY in feed:
        _check_text(
            file_name,
            f"{where} {kind} {DEVICE_FEED_MIN_RELEASE_KEY}",
            feed[DEVICE_FEED_MIN_RELEASE_KEY],
            pattern=r"\d+(\.\d+)*",
        )
    if not isinstance(feed.get(DEVICE_FEED_PRERELEASE_KEY, False), bool):
        _refuse(
            file_name, f"{where} {kind} {DEVICE_FEED_PRERELEASE_KEY}", "must be a bool"
        )


def _check_artifacts(
    file_name: str, where: str, artifacts, kinds: tuple, *, locks=None
) -> None:
    """Refuse an artifact list the cache, Podman, npm or uv could not act on.

    Raises:
        ValueError: For an empty list, an artifact of a kind the method does
            not take, a key outside its kind's, a digest not of its kind's
            form, a source that does not name the file, a lock whose file is
            not under ``locks``, or two artifacts sharing a name or a
            directory, a zip naming ``member`` aside.
    """
    if not isinstance(artifacts, list) or not artifacts:
        _refuse(file_name, f"{where} artifacts", "must list at least one artifact")
    names: set = set()
    directories: set = set()
    for named_artifact in artifacts:
        artifact = (
            {key: value for key, value in named_artifact.items() if key != "component"}
            if isinstance(named_artifact, dict)
            else named_artifact
        )
        kind = artifact.get("kind") if isinstance(artifact, dict) else None
        if kind not in kinds:
            _refuse(
                file_name, f"{where} artifacts", f"names an artifact of kind {kind!r}"
            )
        _check_text(file_name, f"{where} artifact name", artifact.get("name"))
        named = f"{where} artifact {artifact['name']}"
        if artifact["name"] in names:
            _refuse(file_name, named, "is named twice")
        names.add(artifact["name"])
        if kind == DEVICE_ARTIFACT_KIND_NPM:
            _check_keys(
                file_name,
                named,
                artifact,
                NPM_ARTIFACT_KEYS,
                NPM_ARTIFACT_KEYS - {"hosts", "hosts_probe"},
            )
            _check_text(file_name, f"{named} package", artifact["package"])
            _check_text(
                file_name,
                f"{named} digest",
                artifact["digest"],
                pattern=MANIFEST_INTEGRITY_PATTERN,
            )
            if artifact["source_set"] != DEVICE_ARTIFACT_KIND_NPM:
                _refuse(file_name, f"{named} source_set", "must be the npm set")
            if artifact["source_set"] not in load_source_sets():
                _refuse(file_name, f"{named} source_set", "names no set")
            settings = artifact.get("hosts") or {}
            for setting, hosts in settings.items():
                _check_texts(
                    file_name, f"{named} hosts {setting}", hosts, is_empty_allowed=False
                )
            probes = artifact.get("hosts_probe") or {}
            if set(probes) != set(settings):
                _refuse(
                    file_name, f"{named} hosts_probe", "must name each setting of hosts"
                )
            for setting, path in probes.items():
                _check_text(
                    file_name,
                    f"{named} hosts_probe {setting}",
                    path,
                    pattern=MANIFEST_PROBE_PATTERN,
                )
            continue
        if kind == DEVICE_ARTIFACT_KIND_UV_LOCK:
            _check_lock(file_name, named, artifact, locks)
            if "directory" in artifact:
                if artifact["directory"] in directories:
                    _refuse(
                        file_name,
                        named,
                        f"unpacks into {artifact['directory']!r} beside another",
                    )
                directories.add(artifact["directory"])
            continue
        if is_made_artifact(artifact):
            _check_made(file_name, named, artifact)
            if artifact["directory"] in directories:
                _refuse(
                    file_name,
                    named,
                    f"unpacks into {artifact['directory']!r} beside another",
                )
            directories.add(artifact["directory"])
            continue
        if kind == DEVICE_ARTIFACT_KIND_IMAGE:
            _check_keys(
                file_name, named, artifact, IMAGE_ARTIFACT_KEYS, IMAGE_ARTIFACT_KEYS
            )
        else:
            is_on_set = "source_set" in artifact
            required = FILE_ARTIFACT_KEYS - {"directory", "member", "source_set"}
            if kind in DEVICE_ARTIFACT_DIRECTORY_KINDS:
                required = FILE_ARTIFACT_KEYS - {"member", "source_set"}
            allowed = FILE_ARTIFACT_KEYS - {"member"}
            if kind in DEVICE_ARTIFACT_PROGRAM_KINDS:
                allowed = FILE_ARTIFACT_KEYS - {"directory", "member"}
            if kind == DEVICE_ARTIFACT_KIND_DMG:
                required = required | {"member"}
                allowed = FILE_ARTIFACT_KEYS
            if kind == DEVICE_ARTIFACT_KIND_ZIP:
                allowed = FILE_ARTIFACT_KEYS
            if is_on_set:
                required = (required - {"sources"}) | {"source_set"}
                allowed = allowed - {"sources"}
            _check_keys(file_name, named, artifact, allowed, required)
            _check_text(file_name, f"{named} file", artifact["file"])
            if "member" in artifact:
                _check_text(
                    file_name,
                    f"{named} member",
                    artifact["member"],
                    pattern=r"[A-Za-z0-9 _.-]+(/[A-Za-z0-9 _.-]+)*",
                )
                if ".." in artifact["member"].split("/"):
                    _refuse(file_name, f"{named} member", "must stay inside the image")
            if "directory" in artifact:
                directory = artifact["directory"]
                _check_text(
                    file_name, f"{named} directory", directory, pattern=r"[a-z0-9_]+"
                )
                is_placed = kind == DEVICE_ARTIFACT_KIND_ZIP and "member" in artifact
                if directory in directories and not is_placed:
                    _refuse(
                        file_name, named, f"unpacks into {directory!r} beside another"
                    )
                directories.add(directory)
            if is_on_set:
                _check_set_tarball(file_name, named, artifact)
                continue
        _check_text(
            file_name,
            f"{named} digest",
            artifact["digest"],
            pattern=(
                f"{MANIFEST_FILE_DIGEST_PATTERN}|{MANIFEST_GIT_TREE_PATTERN}"
                if kind == DEVICE_ARTIFACT_KIND_TAR_GZ
                else (
                    MANIFEST_SHA256_PATTERN
                    if kind == DEVICE_ARTIFACT_KIND_IMAGE
                    else MANIFEST_FILE_DIGEST_PATTERN
                )
            ),
        )
        _check_texts(
            file_name, f"{named} sources", artifact["sources"], is_empty_allowed=False
        )
        if kind != DEVICE_ARTIFACT_KIND_IMAGE:
            for source in artifact["sources"]:
                if UTILS_SOURCE_FILE not in source:
                    _refuse(
                        file_name,
                        f"{named} source",
                        f"must name {{file}}, not {source!r}",
                    )


def _check_lock(file_name: str, named: str, artifact: dict, locks) -> None:
    """Refuse a lock of another shape, or one whose file is not under ``locks``.

    Raises:
        ValueError: For keys outside a lock's, both or neither of ``digest``
            and ``builds``, a file without ``{build}`` beside ``builds`` or
            with it beside none, a build or a digest not of its form, a set
            no file defines, or a lock file missing.
    """
    _check_keys(
        file_name,
        named,
        artifact,
        LOCK_ARTIFACT_KEYS,
        {"name", "kind", "file", "source_sets"},
    )
    if ("digest" in artifact) == ("builds" in artifact):
        _refuse(file_name, named, "must name digest or builds, and not both")
    _check_text(
        file_name, f"{named} file", artifact["file"], pattern=MANIFEST_LOCK_FILE_PATTERN
    )
    is_built = "builds" in artifact
    if (MANIFEST_BUILD_PLACEHOLDER in artifact["file"]) != is_built:
        _refuse(file_name, f"{named} file", "must name {build} beside builds alone")
    if "directory" in artifact:
        _check_text(
            file_name,
            f"{named} directory",
            artifact["directory"],
            pattern=r"[a-z0-9_]+",
        )
    _check_texts(
        file_name,
        f"{named} source_sets",
        artifact["source_sets"],
        is_empty_allowed=False,
    )
    defined = load_source_sets()
    for name in artifact["source_sets"]:
        if name not in defined:
            _refuse(file_name, f"{named} source_sets", f"names no set, {name!r}")
    if is_built:
        builds = artifact["builds"]
        if not isinstance(builds, dict) or not builds:
            _refuse(file_name, f"{named} builds", "must name at least one build")
        for build, digest in builds.items():
            _check_text(
                file_name, f"{named} build", build, pattern=MANIFEST_BUILD_PATTERN
            )
            _check_text(
                file_name,
                f"{named} build {build}",
                digest,
                pattern=MANIFEST_SHA256_PATTERN,
            )
    else:
        _check_text(
            file_name,
            f"{named} digest",
            artifact["digest"],
            pattern=MANIFEST_SHA256_PATTERN,
        )
    if locks is None:
        return
    for build in artifact["builds"] if is_built else [""]:
        file = artifact["file"].replace(MANIFEST_BUILD_PLACEHOLDER, build)
        if not (locks / file).is_file():
            _refuse(file_name, f"{named} file", f"names no lock, {file!r}")


def _check_made(file_name: str, named: str, artifact: dict) -> None:
    """Refuse a made file of another shape (module_install.md, "A file the hub makes").

    Raises:
        ValueError: For keys outside a made file's, a kind other than
            ``tar_gz``, a recipe the hub does not hold, a digest that is no
            git tree, or a ``from`` whose file, digest or sources are wrong.
    """
    _check_keys(
        file_name,
        named,
        artifact,
        MADE_ARTIFACT_KEYS,
        MADE_ARTIFACT_KEYS - {"component"},
    )
    if artifact["kind"] != DEVICE_ARTIFACT_KIND_TAR_GZ:
        _refuse(file_name, f"{named} kind", "of a made file must be tar_gz")
    if artifact["recipe"] not in DEVICE_RECIPES:
        _refuse(
            file_name, f"{named} recipe", f"names no recipe, {artifact['recipe']!r}"
        )
    _check_text(
        file_name, f"{named} directory", artifact["directory"], pattern=r"[a-z0-9_]+"
    )
    _check_text(
        file_name,
        f"{named} digest",
        artifact["digest"],
        pattern=MANIFEST_GIT_TREE_PATTERN,
    )
    upstream = artifact["from"]
    if not isinstance(upstream, dict):
        _refuse(file_name, f"{named} from", "must be an object")
    _check_keys(file_name, f"{named} from", upstream, MADE_FROM_KEYS, MADE_FROM_KEYS)
    _check_text(file_name, f"{named} from file", upstream["file"])
    _check_text(
        file_name,
        f"{named} from digest",
        upstream["digest"],
        pattern=MANIFEST_SHA256_PATTERN,
    )
    _check_texts(
        file_name, f"{named} from sources", upstream["sources"], is_empty_allowed=False
    )
    for source in upstream["sources"]:
        if UTILS_SOURCE_FILE not in source:
            _refuse(
                file_name, f"{named} from source", f"must name {{file}}, not {source!r}"
            )


def _check_set_tarball(file_name: str, named: str, artifact: dict) -> None:
    """Refuse a file artifact on a source set other than an npm package's
    tarball under npm's integrity.

    Raises:
        ValueError: Naming the artifact and what is wrong.
    """
    if artifact["kind"] != DEVICE_ARTIFACT_KIND_TAR_GZ:
        _refuse(file_name, f"{named} source_set", "is named by a tar_gz alone")
    if artifact["source_set"] != DEVICE_ARTIFACT_KIND_NPM:
        _refuse(file_name, f"{named} source_set", "must be the npm set")
    if artifact["source_set"] not in load_source_sets():
        _refuse(file_name, f"{named} source_set", "names no set")
    _check_text(
        file_name,
        f"{named} digest",
        artifact["digest"],
        pattern=MANIFEST_INTEGRITY_PATTERN,
    )


def _check_tool(file_name: str, manifest: dict) -> None:
    """Refuse a tool manifest outside the shape module_install.md fixes for it.

    Raises:
        ValueError: Naming the file, the place and what is wrong.
    """
    _check_keys(
        file_name,
        "",
        manifest,
        TOOL_KEYS,
        {"platforms", "version", "is_module"},
    )
    _check_identity(file_name, manifest)
    _check_text(file_name, "version", manifest["version"])
    for key, entry in manifest["platforms"].items():
        where = f"platform {key}"
        _check_keys(file_name, where, entry, {"artifacts"}, {"artifacts"})
        _check_artifacts(
            file_name, where, entry["artifacts"], DEVICE_ARTIFACT_FILE_KINDS
        )
