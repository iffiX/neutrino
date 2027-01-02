"""Each Claude account's Claude Code turns, and how many were continued.

The turns come from the gateway's usage records. Whether a turn was continued
comes from the ids the incremental plugin lists (third_party/cliproxyapi.md, "What
the hub counts"). The store has two counts per account and hour, for 7 days.
"""

import json
import threading
from datetime import datetime, timedelta, timezone

from neutrino_hub.modules.cliproxyapi.constants import (
    CLIPROXYAPI_THREAD_TURNS_DAYS_KEPT,
    CLIPROXYAPI_THREAD_TURNS_RELATIVE,
)
from neutrino_hub.utils import constants
from neutrino_hub.utils.json_file import write_generated

CLAUDE_PROVIDER = "claude"
CLAUDE_CODE_AGENT = "claude-cli/"
MESSAGES_ENDPOINT = "POST /v1/messages"
# The family Claude Code sends its titles and summaries to.
HELPER_FAMILY = "haiku"
HOUR_FORMAT = "%Y-%m-%dT%H"
# Locked through a read and the write that follows it. The collector adds
# turns while a request removes an account.
STORE_LOCK = threading.Lock()


def claude_code_turns(records: list, account_ids: dict[str, str]) -> list:
    """The turns of Claude Code a Claude account answered.

    Args:
        records: What the gateway's usage queue returned. Each attempt of a
            request is a record with the request's ``request_id``.
        account_ids: Credential handle (the record's ``auth_index``) to
            token file.

    Returns:
        ``(account, hour, request_id)`` per request with an attempt that
        succeeded.
    """
    turns = {}
    for record in records:
        if not isinstance(record, dict) or not _is_turn(record):
            continue
        account = account_ids.get(str(record.get("auth_index", "")), "")
        request_id = str(record.get("request_id", "") or "")
        hour = _hour(record.get("timestamp"))
        if account and request_id and hour:
            turns[request_id] = (account, hour, request_id)
    return list(turns.values())


def add_thread_turns(turns: list, continued, *, now: datetime | None = None) -> None:
    """Add turns to the store, and drop the hours older than 7 days.

    Args:
        turns: What :func:`claude_code_turns` returned.
        continued: The ids of the requests the plugin continued.
        now: The moment of the poll; None is the real clock.

    Raises:
        OSError: If the store cannot be written.
    """
    with STORE_LOCK:
        accounts = _read_store()
        for account, hour, request_id in turns:
            counts = accounts.setdefault(account, {}).setdefault(hour, [0, 0])
            counts[0] += 1
            counts[1] += request_id in continued
        oldest = _oldest_hour(now)
        for account, hours in list(accounts.items()):
            accounts[account] = {
                hour: counts for hour, counts in hours.items() if hour >= oldest
            }
            if not accounts[account]:
                del accounts[account]
        _write_store(accounts)


def read_thread_turns(*, now: datetime | None = None) -> dict:
    """Each account's turns of the last 7 days.

    Args:
        now: The moment the days end at; None is the real clock.

    Returns:
        Token file to ``{total, continued}``, with no entry for an account
        with no turn.
    """
    oldest = _oldest_hour(now)
    found = {}
    for account, hours in _read_store().items():
        counted = [counts for hour, counts in hours.items() if hour >= oldest]
        if counted:
            found[account] = {
                "total": sum(counts[0] for counts in counted),
                "continued": sum(counts[1] for counts in counted),
            }
    return found


def forget_thread_turns(name: str) -> None:
    """Remove one account's turns, as its account is removed.

    Args:
        name: The account's token file.

    Raises:
        OSError: If the store cannot be written.
    """
    with STORE_LOCK:
        accounts = _read_store()
        if accounts.pop(name, None) is not None:
            _write_store(accounts)


def _is_turn(record: dict) -> bool:
    """Whether a record is an answered turn of Claude Code."""
    return (
        not record.get("failed")
        and record.get("provider") == CLAUDE_PROVIDER
        and record.get("endpoint") == MESSAGES_ENDPOINT
        and str(record.get("user_agent", "")).startswith(CLAUDE_CODE_AGENT)
        and HELPER_FAMILY not in str(record.get("model", "")).lower()
    )


def _hour(timestamp) -> str:
    """The UTC hour of a record's time, empty for one that does not parse."""
    try:
        moment = datetime.fromisoformat(str(timestamp).replace("Z", "+00:00"))
    except ValueError:
        return ""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).strftime(HOUR_FORMAT)


def _oldest_hour(now: "datetime | None") -> str:
    """The first hour that counts."""
    moment = now or datetime.now(timezone.utc)
    return (moment - timedelta(days=CLIPROXYAPI_THREAD_TURNS_DAYS_KEPT)).strftime(
        HOUR_FORMAT
    )


def _read_store() -> dict:
    """Token file to ``{hour: [total, continued]}``, without the entries that do not parse."""
    try:
        held = json.loads(_store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    accounts = held.get("accounts") if isinstance(held, dict) else None
    if not isinstance(accounts, dict):
        return {}
    return {
        account: {hour: counts for hour, counts in hours.items() if _is_counts(counts)}
        for account, hours in accounts.items()
        if isinstance(hours, dict)
    }


def _is_counts(value) -> bool:
    """Whether a stored value is ``[total, continued]``."""
    return (
        isinstance(value, list)
        and len(value) == 2
        and all(type(count) is int for count in value)
        and 0 <= value[1] <= value[0]
    )


def _write_store(accounts: dict) -> None:
    write_generated(
        _store_path(),
        json.dumps({"accounts": accounts}, sort_keys=True) + "\n",
        mode=0o600,
    )


def _store_path():
    # Resolved per call, against the state root as it is right now.
    return constants.UTILS_STATE_ROOT / CLIPROXYAPI_THREAD_TURNS_RELATIVE
