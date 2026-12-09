"""``nclient update-runner``: an update's outlasting half on Linux.

The resident starts it in a process group of its own and waits for it. It
runs the family's package tool on the package under ``pkexec``, which asks
for the administrator's consent, and writes the tool's exit status beside
the package. The package's scripts end every resident before they replace
its files; after a 0 the runner starts ``nclient gui`` again, as the person
and in the session it was started from. No person types it.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import subprocess

from neutrino_client.constants import CLIENT_PROGRAM_LINUX
from neutrino_client.platforms import linux

# The status written when the tool could not be run at all.
NOT_RUN_STATUS = 1


def main(*, kind: str, path: str) -> int:
    """Install the package, then start the new client after a success.

    Args:
        kind: ``deb``, ``rpm`` or ``arch``.
        path: The checked package.

    Returns:
        0 after a successful install, 1 otherwise.
    """
    try:
        status = subprocess.run(
            linux.update_command(kind, path),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode
    except (OSError, KeyError):
        status = NOT_RUN_STATUS
    try:
        linux.write_update_result(path, status)
    except OSError:
        pass
    if status != 0:
        return 1
    try:
        subprocess.Popen(
            [CLIENT_PROGRAM_LINUX, "gui"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError:
        return 1
    return 0
