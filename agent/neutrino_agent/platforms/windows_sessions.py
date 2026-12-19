"""The accounts signed in at a Windows machine, read from its sessions.

``WTSEnumerateSessionsW`` lists every session, and
``WTSQuerySessionInformationW`` names each one's user. An account is signed
in while a session of its own is active, attached to the console or a
remote desktop, or disconnected with its desktop still running.

Not pure: calls the session API.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import ctypes

from neutrino_agent.platforms import win32

# The session states of a signed-in account: ``WTSActive`` and
# ``WTSDisconnected``.
SIGNED_IN_STATES = (0, 4)
# What ``WTSQuerySessionInformationW`` is asked for: the session's user name.
WTS_USER_NAME = 5


def signed_in_accounts(wtsapi32=None) -> "set | None":
    """The names of the accounts signed in at this machine, lower case.

    Args:
        wtsapi32: The bound wtsapi32; None binds the real one.

    Returns:
        Each account with an active or a disconnected session; None where
        the session API cannot be asked.
    """
    try:
        wtsapi32 = wtsapi32 if wtsapi32 is not None else win32.libraries().wtsapi32
    except (OSError, AttributeError):
        return None
    listed = ctypes.POINTER(win32.WtsSessionInfoW)()
    count = win32.DWORD(0)
    if not wtsapi32.WTSEnumerateSessionsW(
        None, 0, 1, ctypes.byref(listed), ctypes.byref(count)
    ):
        return None
    try:
        sessions = [
            listed[index].SessionId
            for index in range(count.value)
            if listed[index].State in SIGNED_IN_STATES
        ]
    finally:
        wtsapi32.WTSFreeMemory(listed)
    names = set()
    for session in sessions:
        name = _user_name(wtsapi32, session)
        if name:
            names.add(name.lower())
    return names


def _user_name(wtsapi32, session: int) -> str:
    """One session's user, empty for none or a session that cannot be asked."""
    buffer = ctypes.c_wchar_p()
    size = win32.DWORD(0)
    if not wtsapi32.WTSQuerySessionInformationW(
        None, session, WTS_USER_NAME, ctypes.byref(buffer), ctypes.byref(size)
    ):
        return ""
    try:
        return buffer.value or ""
    finally:
        wtsapi32.WTSFreeMemory(buffer)
