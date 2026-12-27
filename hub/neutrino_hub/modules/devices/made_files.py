"""The record of each file the hub's cache made, by its recipe and its upstream file.

A made file's digest is the git tree the cache computed over what the recipe
wrote. The record maps each recipe's upstream digests to those trees, so a
version's recipe names a made file the cache holds or can make again.

Not pure: reads and writes one file under the cache's root.
"""

import json
from pathlib import Path

from neutrino_hub.modules.devices.constants import (
    AGENT_MODULE_CACHE_DIR,
    AGENT_MODULE_MADE_RECORD_NAME,
)
from neutrino_hub.utils.json_file import write_generated


def made_digest(recipe: str, upstream: str, *, root: "Path | None" = None) -> str:
    """The digest of the file one recipe made from one upstream file.

    Args:
        recipe: The recipe's name.
        upstream: The upstream file's digest.
        root: The cache's root; the state root's own by default.

    Returns:
        The made file's ``git-tree:<hex>``; empty when none was made.
    """
    held = _read(_record_path(root)).get(recipe) or {}
    return str(held.get(upstream, "") or "") if isinstance(held, dict) else ""


def record_made(
    recipe: str, upstream: str, digest: str, *, root: "Path | None" = None
) -> None:
    """Record the digest of the file one recipe made from one upstream file.

    Args:
        recipe: The recipe's name.
        upstream: The upstream file's digest.
        digest: The made file's ``git-tree:<hex>``.
        root: The cache's root; the state root's own by default.

    Raises:
        OSError: When the record cannot be written.
    """
    path = _record_path(root)
    held = _read(path)
    made = held.get(recipe)
    if not isinstance(made, dict):
        made = {}
    made[upstream] = digest
    held[recipe] = made
    write_generated(path, json.dumps(held, indent=2, sort_keys=True), mode=0o600)


def _record_path(root: "Path | None") -> Path:
    """Where the record is under the cache's root."""
    return (
        Path(root) if root is not None else AGENT_MODULE_CACHE_DIR
    ) / AGENT_MODULE_MADE_RECORD_NAME


def _read(path: Path) -> dict:
    """The record, empty when it is missing or unreadable."""
    try:
        with open(path, encoding="utf-8") as stream:
            held = json.load(stream)
    except (OSError, ValueError):
        return {}
    return held if isinstance(held, dict) else {}
