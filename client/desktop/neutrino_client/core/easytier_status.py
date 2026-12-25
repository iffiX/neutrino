"""The EasyTier core's tables, read as root by the client daemon.

``easytier_status`` runs the carried ``easytier-cli`` against the core's RPC
portal and answers one table of one instance, cut down to the fields the
client reads:

    {"verb": "easytier_status", "table": "node"}
    {"verb": "easytier_status", "table": "peer", "instance"}
    {"verb": "easytier_status", "table": "route", "instance"}

The answer is ``{"easytier": {"is_read", "is_instance_missing", "rows"}}``.
A ``node`` row is ``{"instance_name"}``, a ``peer`` row ``{"cost", "ipv4",
"hostname"}`` and a ``route`` row ``{"path_len", "ipv4", "proxy_cidrs"}``. No row
carries a network's configuration or its secret.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import json
import re
import subprocess

from neutrino_client.constants import (
    CLIENT_EASYTIER_RPC_PORTAL,
    CLIENT_OVERLAY_STATUS_TIMEOUT_S,
)

VERB_EASYTIER_STATUS = "easytier_status"
EASYTIER_TABLE_NODE = "node"
EASYTIER_TABLE_PEER = "peer"
EASYTIER_TABLE_ROUTE = "route"
EASYTIER_TABLES = (EASYTIER_TABLE_NODE, EASYTIER_TABLE_PEER, EASYTIER_TABLE_ROUTE)
# What ``easytier-cli`` prints for an instance the core does not run.
EASYTIER_NO_INSTANCE_MARK = "No instance matches the selector"
# What an instance's name may be on the CLI's command line: one word that
# is no option.
EASYTIER_INSTANCE_PATTERN = re.compile(r"[^\x00-\x20\x7f-][^\x00-\x1f\x7f]{0,127}")
# The fields each table's rows keep.
EASYTIER_ROW_FIELDS = {
    EASYTIER_TABLE_PEER: ("cost", "ipv4", "hostname"),
    EASYTIER_TABLE_ROUTE: ("path_len", "ipv4", "proxy_cidrs"),
}
# The most rows an answer carries.
EASYTIER_ROWS_LIMIT = 1024


def _unread(is_instance_missing: bool = False) -> dict:
    """The answer for a table the CLI gave nothing to read of."""
    return {
        "easytier": {
            "is_read": False,
            "is_instance_missing": is_instance_missing,
            "rows": [],
        }
    }


def _instance_name(config) -> str:
    """The ``instance_name`` a lone instance's configuration text names."""
    for line in str(config or "").splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "instance_name":
            return value.strip().strip('"')
    return ""


def _node_rows(found) -> "list | None":
    """The instances ``easytier-cli node`` lists, each by its name alone."""
    if isinstance(found, dict):
        found = [{"instance_name": _instance_name(found.get("config"))}]
    if not isinstance(found, list):
        return None
    return [
        {"instance_name": str(node.get("instance_name"))}
        for node in found
        if isinstance(node, dict) and node.get("instance_name")
    ]


def _table_rows(found, fields: tuple) -> "list | None":
    """A table's rows, each cut down to its kept fields."""
    if not isinstance(found, list):
        return None
    return [
        {field: row[field] for field in fields if field in row}
        for row in found
        if isinstance(row, dict)
    ]


def _run_command(command: list, timeout_s: float):
    """Run one command, its output captured as text; None when it did not start or end in time."""
    try:
        return subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None


class EasytierStatusReader:
    """EasyTier's CLI, run as root against the daemon's core."""

    def __init__(self, *, cli_path: str, run=None):
        """
        Args:
            cli_path: The carried ``easytier-cli``, empty when this install
                carries none.
            run: ``run(command, timeout_s)`` returns a completed process, or
                None for a command that did not start or end in time; None
                runs the command.
        """
        self._cli_path = cli_path
        self._run = run if run is not None else _run_command

    def read(self, request: dict) -> dict:
        """Read one table of the core.

        Args:
            request: ``{table, instance}``; ``instance`` names the instance
                of a ``peer`` or ``route`` table, and a ``node`` table takes
                none.

        Returns:
            ``{"easytier": {"is_read", "is_instance_missing", "rows"}}``:
            ``is_read`` false when the CLI timed out, failed or printed no
            table, and ``is_instance_missing`` true when the core runs no
            instance of that name. The refusal ``overlay_request_invalid``
            for a table or an instance name it does not take, and
            ``bundle_missing`` when this install carries no CLI.
        """
        table = request.get("table")
        instance = request.get("instance", "")
        if table not in EASYTIER_TABLES or not isinstance(instance, str):
            return {"code": "overlay_request_invalid", "params": {}}
        if (table == EASYTIER_TABLE_NODE) == bool(instance):
            return {"code": "overlay_request_invalid", "params": {}}
        if instance and not EASYTIER_INSTANCE_PATTERN.fullmatch(instance):
            return {"code": "overlay_request_invalid", "params": {}}
        if not self._cli_path:
            return {"code": "bundle_missing", "params": {"binary": "easytier-cli"}}
        command = [self._cli_path, "-p", CLIENT_EASYTIER_RPC_PORTAL, "-o", "json"]
        if instance:
            command += ["-n", instance]
        result = self._run(command + [table], CLIENT_OVERLAY_STATUS_TIMEOUT_S)
        if result is None:
            return _unread()
        words = (result.stderr or "") + (result.stdout or "")
        if EASYTIER_NO_INSTANCE_MARK in words:
            return _unread(is_instance_missing=True)
        if result.returncode != 0:
            return _unread()
        try:
            found = json.loads(result.stdout or "")
        except ValueError:
            return _unread()
        if table == EASYTIER_TABLE_NODE:
            rows = _node_rows(found)
        else:
            rows = _table_rows(found, EASYTIER_ROW_FIELDS[table])
        if rows is None:
            return _unread()
        return {
            "easytier": {
                "is_read": True,
                "is_instance_missing": False,
                "rows": rows[:EASYTIER_ROWS_LIMIT],
            }
        }
