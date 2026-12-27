"""Installing, removing and verifying one ``hub`` module.

Execution, and nothing else. The recipe the hub resolved for this machine
names the module's artifacts, each ``{name, kind, digest, directory}`` and a
``dmg`` its ``member``, whose bytes come down a ``package {module, artifact,
digest}`` stream. Each
artifact lands as its kind says, the same way for every module: an archive
unpacked under ``<directory>`` in the module's own directory and sealed, or
directly in the module's directory when it names none; an installer package
or a zstd file kept as the publisher's bytes under ``<directory>``; a program
kept where its runner says and made executable. An npm artifact is installed
by its module's runner. A recipe of several components installs the
artifacts of the components its ``components`` names. Whether the module is
there is the recipe's ``verify`` command, one per component in a recipe of
several, and nothing here decides when to install.

Another version of an installed module is staged beside the files it
replaces, each under its name with ``.new``; swapped in, each file before it
kept under its name with ``.old``; and the ``.old`` files dropped once the
new version runs, or put back when it does not.

Not pure: runs the verify command and writes files.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import base64
import contextlib
import functools
import hashlib
import ntpath
import os
import shutil
import stat
import subprocess
import tarfile
import zipfile

from neutrino_agent.constants import (
    AGENT_ARTIFACT_ARCHIVE_KINDS,
    AGENT_ARTIFACT_KEPT_SUFFIXES,
    AGENT_ARTIFACT_KIND_NPM,
    AGENT_ARTIFACT_KIND_TAR_GZ,
    AGENT_ARTIFACT_PROGRAM_KINDS,
    AGENT_DIGEST_GIT_TREE_PREFIX,
    AGENT_DIGEST_SHA256_PREFIX,
    AGENT_DIGEST_SHA512_PREFIX,
    AGENT_DIGEST_UNCHECKED_PREFIX,
    AGENT_RECIPE_COMPONENTS_KEY,
    AGENT_RECIPE_DESKTOPS_KEY,
)
from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.shared.git_tree import archive_tree
from neutrino_agent.modules.shared.subprocess_run import run_shell_command
from neutrino_agent.modules.shared.unpacked_tree import (
    remove_tree,
    replace_when_free,
    unpack_beside,
    unpack_into,
)
from neutrino_agent.streams.package import CODE_DIGEST_MISMATCH

# How long a verify command runs at most: at a report's read, and right after
# an install, the program's first run.
VERIFY_TIMEOUT_S = 120
VERIFY_INSTALL_TIMEOUT_S = 600
# What a staged file and a replaced one are named after the file they stand
# beside during a version switch.
STAGED_SUFFIX = ".new"
REPLACED_SUFFIX = ".old"


def verify_passes(command: str, environment: "dict | None" = None) -> bool:
    """Whether a recipe's verify command exits zero on this machine.

    Args:
        command: The shell command the hub resolved for this platform.
        environment: Variables it runs with beside the agent's own; None
            adds none.

    Returns:
        True when it exits zero; False when it does not, cannot run, or is
        empty.
    """
    if not command:
        return False
    try:
        result = run_shell_command(
            command, timeout_s=VERIFY_TIMEOUT_S, env=_with_variables(environment)
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


def program_stamp(command: str) -> "tuple | None":
    """The program file a verify command runs first, as it stands now.

    The program is the command's first word, or its first quoted part, with
    the system's variables expanded.

    Args:
        command: The shell command the hub resolved for this platform.

    Returns:
        ``(path, mtime_ns, size, inode)``; None for a program named without
        an absolute path, or one that is not there.
    """
    text = command.strip()
    if text.startswith('"'):
        program = text[1:].split('"', 1)[0]
    else:
        program = text.split(None, 1)[0] if text else ""
    program = os.path.expandvars(program)
    if not program or not os.path.isabs(program):
        return None
    try:
        found = os.stat(program)
    except OSError:
        return None
    return (program, found.st_mtime_ns, found.st_size, found.st_ino)


def verify_detail(
    command: str,
    environment: "dict | None" = None,
    timeout_s: float = VERIFY_INSTALL_TIMEOUT_S,
) -> str:
    """Why a recipe's verify command fails on this machine, empty when it passes.

    Args:
        command: The shell command the hub resolved for this platform.
        environment: Variables it runs with beside the agent's own; None
            adds none.
        timeout_s: How long it runs at most.

    Returns:
        Empty when it exits zero; otherwise its exit code and its last
        output, the time it ran out of, or why it could not run.
    """
    if not command:
        return "no verify command"
    try:
        result = run_shell_command(
            command, timeout_s=timeout_s, env=_with_variables(environment)
        )
    except subprocess.TimeoutExpired:
        return f"no end within {timeout_s:g} seconds"
    except (OSError, subprocess.SubprocessError) as error:
        return str(error) or type(error).__name__
    if result.returncode == 0:
        return ""
    said = (result.stderr or result.stdout or b"").decode("utf-8", "replace").strip()
    return (
        f"exit {result.returncode}: {said[-500:]}"
        if said
        else f"exit {result.returncode}"
    )


def requires_of(recipe) -> list:
    """The modules a recipe requires, empty when it names none.

    Args:
        recipe: ``{runner, method, params, requires}`` as the state carries it.

    Returns:
        The module names, in the recipe's order.
    """
    held = recipe.get("requires") if isinstance(recipe, dict) else None
    return [str(name) for name in held] if isinstance(held, list) else []


def params_of(recipe) -> dict:
    """A recipe's ``params``, empty when it names none.

    Args:
        recipe: ``{runner, method, params}`` as the state carries it.

    Returns:
        The parameters.
    """
    params = recipe.get("params") if isinstance(recipe, dict) else None
    return dict(params) if isinstance(params, dict) else {}


def artifacts_of(recipe) -> list:
    """The artifacts a recipe installs, each a mapping.

    Args:
        recipe: ``{runner, method, params}``, and ``components`` for a
            module of several components.

    Returns:
        ``params.artifacts``, anything that is not a mapping left out, and
        an artifact of a component the recipe's ``components`` does not
        name.
    """
    chosen = components_of(recipe)
    return [
        artifact
        for artifact in all_artifacts(recipe)
        if chosen is None or artifact.get("component") in chosen
    ]


def all_artifacts(recipe) -> list:
    """Every artifact a recipe names, of every component, each a mapping.

    Args:
        recipe: ``{runner, method, params}``.

    Returns:
        ``params.artifacts``, anything that is not a mapping left out.
    """
    held = params_of(recipe).get("artifacts")
    if not isinstance(held, list):
        return []
    return [dict(artifact) for artifact in held if isinstance(artifact, dict)]


def components_of(recipe) -> "list | None":
    """The components a recipe installs.

    Args:
        recipe: ``{runner, method, params, components}``.

    Returns:
        The ids its ``components`` names; None for a module of one
        component, whose recipe names none.
    """
    held = recipe.get(AGENT_RECIPE_COMPONENTS_KEY) if isinstance(recipe, dict) else None
    return [str(name) for name in held] if isinstance(held, list) else None


def whole_recipe(recipe) -> dict:
    """A recipe that installs every component it names, as an uninstall removes them.

    Args:
        recipe: ``{runner, method, params, components}``.

    Returns:
        The recipe without ``components``.
    """
    held = dict(recipe) if isinstance(recipe, dict) else {}
    held.pop(AGENT_RECIPE_COMPONENTS_KEY, None)
    return held


def component_verify(recipe, component: str) -> str:
    """The ``verify`` command of one component of a recipe.

    Args:
        recipe: ``{runner, method, params}``.
        component: The component's id.

    Returns:
        The command; empty for a component ``verify`` names none of.
    """
    verify = params_of(recipe).get("verify")
    if not isinstance(verify, dict):
        return ""
    return str(verify.get(component, "") or "")


def verify_commands(recipe) -> list:
    """The ``verify`` commands whose passing says a recipe's software is there.

    Args:
        recipe: ``{runner, method, params}``, and ``components`` for a
            module of several components.

    Returns:
        ``[verify]`` for a ``verify`` that is one command; one command per
        component of the recipe's ``components`` for a ``verify`` per
        component, every component's where it names none. Empty commands
        are kept, so a recipe naming none fails.
    """
    verify = params_of(recipe).get("verify")
    if not isinstance(verify, dict):
        return [str(verify or "")]
    chosen = components_of(recipe)
    names = list(verify) if chosen is None else chosen
    return [component_verify(recipe, name) for name in names] or [""]


def desktops_of(recipe) -> dict:
    """The shortcuts a recipe names, by component.

    Args:
        recipe: ``{runner, method, params, desktops}``.

    Returns:
        ``{component: {name, program, icon, environment}}``; empty for a
        recipe that names none.
    """
    held = recipe.get(AGENT_RECIPE_DESKTOPS_KEY) if isinstance(recipe, dict) else None
    if not isinstance(held, dict):
        return {}
    return {
        str(name): dict(desktop)
        for name, desktop in held.items()
        if isinstance(desktop, dict)
    }


def received_artifacts(recipe) -> list:
    """The artifacts of a recipe whose bytes come down the package stream.

    Args:
        recipe: ``{runner, method, params}``.

    Returns:
        Every artifact but the npm packages, in the recipe's order.
    """
    return [
        artifact
        for artifact in artifacts_of(recipe)
        if artifact.get("kind") != AGENT_ARTIFACT_KIND_NPM
    ]


def npm_artifact(recipe) -> dict:
    """The npm artifact a recipe names.

    Args:
        recipe: ``{runner, method, params}``.

    Returns:
        The first artifact of kind ``npm``; empty when it names none.
    """
    for artifact in artifacts_of(recipe):
        if artifact.get("kind") == AGENT_ARTIFACT_KIND_NPM:
            return artifact
    return {}


def digest_hex(digest: str) -> str:
    """The SHA-256 a ``sha256:<hex>`` digest names. Pure.

    Args:
        digest: The artifact's digest.

    Returns:
        The hex, lower case; empty for any other form.
    """
    text = str(digest or "")
    if not text.startswith(AGENT_DIGEST_SHA256_PREFIX):
        return ""
    return text[len(AGENT_DIGEST_SHA256_PREFIX) :].lower()


def integrity_of(path: str) -> str:
    """A file's npm integrity: ``sha512-`` and the SHA-512 of its bytes in base64.

    Args:
        path: The file.

    Returns:
        The integrity; empty when the file cannot be read.
    """
    digest = hashlib.sha512()
    try:
        with open(path, "rb") as stream:
            for chunk in iter(functools.partial(stream.read, 1 << 20), b""):
                digest.update(chunk)
    except OSError:
        return ""
    return AGENT_DIGEST_SHA512_PREFIX + base64.b64encode(digest.digest()).decode(
        "ascii"
    )


def check_received(artifact: dict, received: dict) -> "dict | None":
    """Whether the bytes a package stream brought are the recipe's.

    A ``sha256:`` digest is checked against the stream's SHA-256, a
    ``sha512-`` integrity against the received file's, and a ``git-tree:``
    digest of a ``tar_gz`` against the tree its members hold, before any
    of them is unpacked. A ``none:`` digest names a file whose publisher
    names no digest, and takes the bytes the stream brought whole.

    Args:
        artifact: The recipe's artifact.
        received: The stream's ``{"path", "sha256"}``.

    Returns:
        None when the digest matches; ``package_digest_mismatch
        {artifact}`` otherwise.
    """
    digest = str(artifact.get("digest", "") or "")
    if digest.startswith(AGENT_DIGEST_UNCHECKED_PREFIX):
        return None
    if digest.startswith(AGENT_DIGEST_SHA512_PREFIX):
        path = str(received.get("path", "") or "")
        if path and integrity_of(path) == digest:
            return None
    if digest.startswith(AGENT_DIGEST_GIT_TREE_PREFIX):
        path = str(received.get("path", "") or "")
        if path and artifact.get("kind") == AGENT_ARTIFACT_KIND_TAR_GZ:
            expected = digest[len(AGENT_DIGEST_GIT_TREE_PREFIX) :].lower()
            try:
                if archive_tree(path) == expected:
                    return None
            except (OSError, ValueError, tarfile.TarError):
                pass
    expected = digest_hex(digest)
    if expected and str(received.get("sha256", "") or "").lower() == expected:
        return None
    return {
        "code": CODE_DIGEST_MISMATCH,
        "params": {"artifact": str(artifact.get("name", "") or "")},
    }


def is_plain_name(name: str) -> bool:
    """Whether a name is one plain path component. Pure.

    Args:
        name: The name.

    Returns:
        False for an empty name, ``.``, ``..`` and anything holding a
        separator.
    """
    return (
        bool(name)
        and name not in (".", "..")
        and not any(separator in name for separator in ("/", "\\"))
    )


def unpack_artifact(artifact: dict, path: str, *, module_dir: str, join) -> str:
    """Unpack an archive artifact under its directory in the module's, sealed.

    Args:
        artifact: The recipe's artifact, of kind ``tar_gz``, ``zip`` or
            ``dmg``, either of the two with the ``member`` it places, or
            ``nsis``.
        path: The archive on disk.
        module_dir: The module's directory under the state root.
        join: How the system joins a path.

    Returns:
        Where its files are: its directory, or the module's directory for
        an artifact that names none.

    Raises:
        ModuleApplyError: ``install_failed {detail}`` for a directory that is
            not a plain name or an archive that cannot be unpacked.
        OSError: When the module's directory cannot be written.
    """
    kind = str(artifact.get("kind", "") or "")
    directory = str(artifact.get("directory", "") or "")
    member = str(artifact.get("member", "") or "")
    if directory and not is_plain_name(directory):
        raise ModuleApplyError(
            "install_failed", {"detail": f"artifact directory {directory!r}"}
        )
    try:
        if not directory:
            unpack_beside(path, kind, module_dir, member=member)
            return module_dir
        target = join(module_dir, directory)
        unpack_into(path, kind, target, member=member)
        return target
    except (ValueError, tarfile.TarError, zipfile.BadZipFile) as error:
        raise ModuleApplyError(
            "install_failed", {"detail": str(error)[:200]}
        ) from error


def keep_artifact(artifact: dict, path: str, *, module_dir: str, join) -> str:
    """Keep an installer package or a zstd file as the publisher's bytes.

    The file moves to ``<directory>/<name><suffix>`` under the module's
    directory, replacing what the directory held.

    Args:
        artifact: The recipe's artifact, of kind ``msi``, ``pkg``,
            ``tar_zst`` or ``raw_zst``.
        path: The received file; it is moved, not copied.
        module_dir: The module's directory under the state root.
        join: How the system joins a path.

    Returns:
        The kept file's path.

    Raises:
        ModuleApplyError: ``install_failed {detail}`` for a name, directory
            or kind the module cannot keep.
        OSError: When the file cannot be kept.
    """
    name = str(artifact.get("name", "") or "")
    directory = str(artifact.get("directory", "") or "")
    kind = str(artifact.get("kind", "") or "")
    suffix = AGENT_ARTIFACT_KEPT_SUFFIXES.get(kind)
    if suffix is None or not is_plain_name(name) or not is_plain_name(directory):
        raise ModuleApplyError(
            "install_failed",
            {"detail": f"artifact {name!r} {directory!r} {kind!r}"},
        )
    target = join(module_dir, directory)
    remove_tree(target)
    os.makedirs(target, exist_ok=True)
    kept = kept_artifact_path(module_dir, name, kind, join, directory=directory)
    shutil.move(path, kept)
    return kept


def kept_artifact_path(
    module_dir: str, name: str, kind: str, join, *, directory: str = ""
) -> str:
    """Where a kept artifact's file is. Pure.

    Args:
        module_dir: The module's directory under the state root.
        name: The artifact's name.
        kind: Its kind.
        directory: The artifact's directory; empty for one named as the
            artifact.

    Returns:
        ``<module_dir>/<directory>/<name><suffix>``; empty for a kind that
        is not kept.
    """
    suffix = AGENT_ARTIFACT_KEPT_SUFFIXES.get(kind)
    if suffix is None:
        return ""
    return join(module_dir, directory or name, name + suffix)


def place_binary(path: str, target: str) -> str:
    """Keep a program as the publisher's bytes at its place, executable.

    The bytes go through a file beside the target and replace it in one
    rename.

    Args:
        path: The received program.
        target: Where the module's page puts it.

    Returns:
        The target.

    Raises:
        OSError: When the file cannot be written.
    """
    directory = os.path.dirname(target)
    if directory:
        os.makedirs(directory, exist_ok=True)
    temporary = target + ".new"
    shutil.copyfile(path, temporary)
    os.chmod(temporary, 0o755)
    os.replace(temporary, target)
    return target


def remove_received(path: str) -> None:
    """Delete a received file once it was installed, kept or refused.

    Args:
        path: The file; one already moved away is left so.
    """
    with contextlib.suppress(OSError):
        os.unlink(path)


def unpacked_paths(recipe, *, module_dir: str, join) -> list:
    """Where a recipe's archives are unpacked. Pure.

    Args:
        recipe: ``{runner, method, params}``.
        module_dir: The module's directory under the state root.
        join: How the system joins a path.

    Returns:
        Each archive artifact's directory under the module's, or the
        module's directory for one that names none, once each, in the
        recipe's order; a directory that is not a plain name is left out.
    """
    paths = []
    for artifact in artifacts_of(recipe):
        if not is_archive_kind(str(artifact.get("kind", "") or "")):
            continue
        directory = str(artifact.get("directory", "") or "")
        if directory and not is_plain_name(directory):
            continue
        path = join(module_dir, directory) if directory else module_dir
        if path not in paths:
            paths.append(path)
    return paths


def joiner(os_name: str):
    """How a system joins a path.

    Args:
        os_name: ``linux``, ``darwin`` or ``windows``.

    Returns:
        ``ntpath.join`` on Windows, ``os.path.join`` elsewhere.
    """
    return ntpath.join if os_name == "windows" else os.path.join


def is_archive_kind(kind: str) -> bool:
    """Whether a kind is one of the archives unpacked under the module."""
    return kind in AGENT_ARTIFACT_ARCHIVE_KINDS


def stage_artifact(
    artifact: dict, path: str, *, module_dir: str, join, binary_target: str = ""
) -> list:
    """Put another version's artifact beside the files it replaces.

    An archive with a directory is unpacked under ``<directory>.new``; one
    with none under ``.<name>.new`` in the module's directory, each of its
    files to stand in for its namesake there; a program is kept as
    ``<target>.new``, executable.

    Args:
        artifact: The recipe's artifact, an archive or a program.
        path: The received file, whose digest was checked.
        module_dir: The module's directory under the state root.
        join: How the system joins a path.
        binary_target: Where the module keeps a program.

    Returns:
        ``[(target, staged)]``: each path the switch replaces and the staged
        path that takes its place.

    Raises:
        ModuleApplyError: ``install_failed {detail}`` for an artifact that
            cannot be staged.
        OSError: When the files cannot be written.
    """
    kind = str(artifact.get("kind", "") or "")
    name = str(artifact.get("name", "") or "")
    directory = str(artifact.get("directory", "") or "")
    member = str(artifact.get("member", "") or "")
    if kind in AGENT_ARTIFACT_PROGRAM_KINDS and binary_target:
        staged = binary_target + STAGED_SUFFIX
        shutil.copyfile(path, staged)
        os.chmod(staged, 0o755)
        return [(binary_target, staged)]
    if not is_archive_kind(kind) or not is_plain_name(name):
        raise ModuleApplyError(
            "install_failed", {"detail": f"artifact {name!r} of kind {kind!r}"}
        )
    if directory and not is_plain_name(directory):
        raise ModuleApplyError(
            "install_failed", {"detail": f"artifact directory {directory!r}"}
        )
    try:
        if directory:
            target = join(module_dir, directory)
            unpack_into(path, kind, target + STAGED_SUFFIX, member=member)
            return [(target, target + STAGED_SUFFIX)]
        staging = join(module_dir, "." + name + STAGED_SUFFIX)
        unpack_into(path, kind, staging, member=member)
    except (ValueError, tarfile.TarError, zipfile.BadZipFile) as error:
        raise ModuleApplyError(
            "install_failed", {"detail": str(error)[:200]}
        ) from error
    return [
        (join(module_dir, entry), join(staging, entry))
        for entry in sorted(os.listdir(staging))
    ]


def swap_in(pairs: list) -> list:
    """Put each staged path in its target's place, the target kept as ``.old``.

    Args:
        pairs: ``[(target, staged)]`` as :func:`stage_artifact` gives them.

    Returns:
        The pairs swapped, in order, for :func:`swap_back`; when a rename
        fails the ones before it are in the list the error carries as its
        ``swapped`` attribute.

    Raises:
        OSError: When a rename fails, with ``swapped`` on it.
    """
    swapped = []
    try:
        for target, staged in pairs:
            parent = os.path.dirname(staged)
            if os.path.basename(parent).endswith(STAGED_SUFFIX):
                os.chmod(parent, stat.S_IMODE(os.stat(parent).st_mode) | 0o700)
            if os.path.lexists(target):
                remove_path(target + REPLACED_SUFFIX)
                replace_when_free(target, target + REPLACED_SUFFIX)
            replace_when_free(staged, target)
            swapped.append((target, staged))
    except OSError as error:
        error.swapped = swapped
        raise
    return swapped


def swap_back(pairs: list) -> None:
    """Put back what a switch replaced, and drop what it brought.

    Args:
        pairs: The pairs :func:`swap_in` swapped.
    """
    for target, _staged in reversed(pairs):
        remove_path(target)
        if os.path.lexists(target + REPLACED_SUFFIX):
            with contextlib.suppress(OSError):
                replace_when_free(target + REPLACED_SUFFIX, target)


def drop_replaced(pairs: list) -> None:
    """Delete what a switch replaced, and what is left of its staging.

    Args:
        pairs: ``[(target, staged)]`` of the switch.
    """
    for target, staged in pairs:
        remove_path(target + REPLACED_SUFFIX)
        remove_staged([(target, staged)])


def remove_staged(pairs: list) -> None:
    """Delete staged files a switch did not swap in, and their staging directory.

    Args:
        pairs: ``[(target, staged)]``.
    """
    for _target, staged in pairs:
        remove_path(staged)
        parent = os.path.dirname(staged)
        if os.path.basename(parent).endswith(STAGED_SUFFIX):
            remove_tree(parent)


def remove_path(path: str) -> None:
    """Delete one file or tree; nothing happens when it is not there.

    Args:
        path: The file or the tree's root.
    """
    if os.path.isdir(path) and not os.path.islink(path):
        remove_tree(path)
        return
    with contextlib.suppress(OSError):
        os.chmod(path, 0o700)
    with contextlib.suppress(OSError):
        os.unlink(path)


def _with_variables(environment: "dict | None") -> "dict | None":
    """The agent's own environment with a verify command's variables added; None for none added."""
    if not environment:
        return None
    return {**os.environ, **environment}
