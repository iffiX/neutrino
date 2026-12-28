"""How the hub's one service runs its own tailscaled outside Linux.

The daemon's start line, with its state and its logs under the state root,
its socket or named pipe, its device and its peer port, and no log uploads.
"""

from neutrino_hub.modules.tailscale.constants import (
    TAILSCALE_DAEMON_PATH,
    TAILSCALE_DARWIN_DEVICE,
    TAILSCALE_DEVICE_NAME,
    TAILSCALE_LOGS_DIR_VARIABLE,
    TAILSCALE_NO_LOG_UPLOAD_FLAG,
    TAILSCALE_PEER_PORT,
    TAILSCALE_STATE_DIR,
    TAILSCALE_STATE_FILE_NAME,
    TAILSCALE_SUPERVISED_NAME,
    TAILSCALE_WINDOWS_MODE_FLAG,
)
from neutrino_hub.modules.tailscale.ops import socket_address
from neutrino_hub.platforms.constants import PLATFORM_OS_DARWIN, PLATFORM_OS_WINDOWS
from neutrino_hub.platforms.detect import hub_os
from neutrino_hub.system.child_supervisor import ChildStartLine

TAILSCALE_CONSOLE_LOG_NAME = "tailscaled"


def child_start_lines() -> dict:
    """The daemon's start line, for the hub's one service.

    On Windows its pipe is open to SYSTEM alone.

    Returns:
        ``tailscale`` to its :class:`ChildStartLine`.
    """
    device = (
        TAILSCALE_DARWIN_DEVICE
        if hub_os() == PLATFORM_OS_DARWIN
        else TAILSCALE_DEVICE_NAME
    )
    argv = [
        str(TAILSCALE_DAEMON_PATH),
        TAILSCALE_NO_LOG_UPLOAD_FLAG,
        f"--state={TAILSCALE_STATE_DIR / TAILSCALE_STATE_FILE_NAME}",
        f"--statedir={TAILSCALE_STATE_DIR}",
        f"--socket={socket_address()}",
        f"--tun={device}",
        f"--port={TAILSCALE_PEER_PORT}",
    ]
    if hub_os() == PLATFORM_OS_WINDOWS:
        argv.append(TAILSCALE_WINDOWS_MODE_FLAG)
    return {
        TAILSCALE_SUPERVISED_NAME: ChildStartLine(
            argv=argv,
            env={TAILSCALE_LOGS_DIR_VARIABLE: str(TAILSCALE_STATE_DIR)},
            log_name=TAILSCALE_CONSOLE_LOG_NAME,
        )
    }
