"""``nclient update``: the Settings page's Update card.

``check`` is **Check for updates**: it reads the release sites through the
running client and prints this client's version and the newer one. ``install``
is **Update to <version>**: after a ``[y/N]`` question that ``--yes``
answers, the running client downloads the package and hands it to the
system's installer, which asks for the administrator's consent and closes
the client; the command then says the installer took over.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import time

from neutrino_client.cli import wording
from neutrino_client.control import client
from neutrino_client.exceptions import PlatformUnsupportedError
from neutrino_client.platforms.detect import detect_platform

# How often the command looks at the job, and how long it waits for the
# installer: the consent waits on the person.
UPDATE_POLL_S = 0.5
UPDATE_WAIT_S = 1800


def main_check() -> int:
    """Read the release sites for a newer client, as **Check for updates** does.

    Returns:
        0 once the check ended, 1 for a refusal.
    """
    if wording.post("/api/client/check", {}) is None:
        return 1
    state = wording.settled_state(lambda fresh: not _row(fresh).get("job"))
    if state is None:
        return 1
    row = _row(state)
    failure = wording.refusal_of(row.get("last_error") or {})
    if failure is not None:
        wording.refuse(failure["code"], failure["params"])
        return 1
    current = str(state.get("version", "") or "")
    if row.get("version"):
        wording.say(
            wording.line("update_newer", current=current, version=row["version"])
        )
    else:
        wording.say(wording.line("update_on_newest", current=current))
    return 0


def main_install(*, is_forced: bool = False) -> int:
    """Install the newer client, as **Update** does, after a question.

    Args:
        is_forced: Install without asking.

    Returns:
        0 once the installer took the package, or when no newer client
        exists; 1 for a refusal, a no or a cancel in the window.
    """
    if main_check() != 0:
        return 1
    state = wording.read_state()
    if state is None:
        return 1
    version = str(_row(state).get("version", "") or "")
    if not version:
        return 0
    current = str(state.get("version", "") or "")
    if not is_forced and not wording.is_confirmed(
        wording.line("update_question", current=current, version=version)
    ):
        wording.say(wording.line("nothing_changed"))
        return 1
    if wording.post("/api/client/update", {}) is None:
        return 1
    wording.say(wording.line("update_downloading", version=version))
    deadline = time.monotonic() + UPDATE_WAIT_S
    is_downloading = False
    while time.monotonic() < deadline:
        fresh = _quiet_state()
        if fresh is None:
            break
        row = _row(fresh)
        if not row.get("job"):
            failure = wording.refusal_of(row.get("last_error") or {})
            if failure is not None:
                wording.refuse(failure["code"], failure["params"])
                return 1
            if is_downloading:
                wording.say(wording.line("nothing_changed"))
                return 1
            break
        is_downloading = bool(row.get("download"))
        time.sleep(UPDATE_POLL_S)
    wording.say(wording.line("update_handed_over", version=version))
    return 0


def _row(state: dict) -> dict:
    """The state's ``client_update``, empty when it has none."""
    row = state.get("client_update")
    return row if isinstance(row, dict) else {}


def _quiet_state() -> "dict | None":
    """The running client's state, or None once it stopped answering.

    Returns:
        The state; None when no client answers, as when the installer
        closed it.
    """
    try:
        socket_path = detect_platform().control_socket_path()
        status, state = client.request(
            socket_path=socket_path, method="GET", path="/api/state"
        )
    except (OSError, ValueError, PlatformUnsupportedError):
        return None
    return state if status == 200 and isinstance(state, dict) else None
