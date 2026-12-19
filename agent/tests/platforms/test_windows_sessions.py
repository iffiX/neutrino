"""The accounts signed in at a Windows machine.

The session API is a fake that fills the buffers it is handed. What is
pinned is which sessions count as an account signed in, that every buffer
the API hands out is freed, and that an API that cannot be asked reads as
unknown.
"""

import ctypes

from neutrino_agent.platforms import win32
from neutrino_agent.platforms.windows_sessions import signed_in_accounts


class FakeWtsapi32:
    """WTSEnumerateSessionsW listing ``sessions``, ``(id, state, user)``."""

    def __init__(self, sessions, *, is_answering=True):
        self.sessions = sessions
        self.is_answering = is_answering
        self.freed = 0
        self._listed = None
        self._names = []

    def WTSEnumerateSessionsW(self, server, reserved, version, listed, count):
        if not self.is_answering:
            return 0
        array = (win32.WtsSessionInfoW * len(self.sessions))()
        for index, (session, state, _user) in enumerate(self.sessions):
            array[index].SessionId = session
            array[index].State = state
        self._listed = array
        listed._obj.contents = array[0]
        count._obj.value = len(self.sessions)
        return 1

    def WTSQuerySessionInformationW(self, server, session, info_class, buffer, size):
        name = {entry[0]: entry[2] for entry in self.sessions}[session]
        self._names.append(ctypes.c_wchar_p(name))
        buffer._obj.value = name
        return 1

    def WTSFreeMemory(self, memory):
        self.freed += 1


def test_an_active_or_a_disconnected_session_signs_its_account_in():
    api = FakeWtsapi32(
        [(0, 4, ""), (1, 0, "Ann"), (2, 4, "bob"), (3, 1, "cy"), (65536, 6, "")]
    )

    assert signed_in_accounts(api) == {"ann", "bob"}
    assert api.freed == 1 + 3


def test_a_session_api_that_cannot_be_asked_reads_unknown():
    assert signed_in_accounts(FakeWtsapi32([], is_answering=False)) is None
