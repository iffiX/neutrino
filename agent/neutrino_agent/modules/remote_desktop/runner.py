"""The Remote desktop module: one switch, made true by the desktop host.

Nothing is installed: the agent's package carries its copy of RustDesk. The
module reads ``running`` while the agent's RustDesk service runs, whoever
sits at the screen, and ``stopped`` otherwise. Applying the configuration
hands the switch to the
:class:`~neutrino_agent.modules.remote_desktop.rdp.host.RdpShareHost`. A
RustDesk the person installed is a conflict: a system package on Linux,
removed through the package manager, and the publisher's app on Windows
and macOS, removed by the host's applier.

Not pure: drives the desktop host and the package manager.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.shared.base import ModuleRunner
from neutrino_agent.modules.shared.conflict import conflict
from neutrino_agent.modules.shared.subprocess_run import command_detail
from neutrino_agent.modules.remote_desktop.config import RemoteDesktopConfig
from neutrino_agent.modules.remote_desktop.constants import (
    REMOTE_DESKTOP_RUNNER,
    REMOTE_DESKTOP_LINUX_UNIT,
    REMOTE_DESKTOP_NAME,
    REMOTE_DESKTOP_TITLE,
)


class RemoteDesktopModuleRunner(ModuleRunner):
    """Applies the hub's desktop switch and reports whether the copy listens."""

    runner = REMOTE_DESKTOP_RUNNER
    name = REMOTE_DESKTOP_NAME
    is_service = False

    def __init__(self, *, platform, log=print, publish=None):
        """
        Args:
            platform: The machine's platform, behind the contract.
            log: Callable used for progress messages.
            publish: Called with ``(name, status)`` for transient states.
        """
        super().__init__(platform=platform, log=log, publish=publish)
        self._host = None

    def bind_host(self, host) -> None:
        """Say which desktop host makes the switch true.

        Args:
            host: The :class:`~neutrino_agent.modules.remote_desktop.rdp.host.RdpShareHost`.
        """
        self._host = host

    def verify(self, recipe: dict) -> bool:
        """Always there: the agent's package carries it."""
        return True

    def is_active(self) -> bool:
        """Whether the agent's RustDesk service runs, with nobody at the
        screen too."""
        return self._host is not None and self._host.is_service_running()

    def apply(self, config: dict) -> None:
        """Turn the share on or off as the switch says.

        Args:
            config: ``{is_enabled}``.

        Raises:
            ModuleApplyError: ``rdp_takeover_failed`` or
                ``rdp_restore_failed {step, detail}``.
        """
        if self._host is None:
            raise ModuleApplyError(
                "rdp_takeover_failed", {"step": "host", "detail": "not ready"}
            )
        self._host.set_switch(RemoteDesktopConfig.from_dict(config).is_enabled)

    def conflict(self) -> dict:
        """A RustDesk the person installed.

        Returns:
            ``{name, version, source}``; empty for none.
        """
        copy = self._host.person_copy() if self._host is not None else {}
        if not copy:
            return {}
        return conflict(
            REMOTE_DESKTOP_TITLE, str(copy.get("version", "") or ""), copy["source"]
        )

    def remove_conflict(self) -> None:
        """Remove a RustDesk the person installed, the way it came.

        The next apply of the switch registers the agent's copy again where
        the removal took its registration with it.

        Raises:
            ModuleApplyError: ``conflict_remove_failed {detail}``.
        """
        copy = self._host.person_copy() if self._host is not None else {}
        if not copy:
            return
        try:
            if copy.get("package"):
                output = self._platform.remove_system_packages([copy["package"]])
                self._log(f"remote_desktop: removed the package {copy['package']}")
                if output.strip():
                    self._log(output.strip()[-2000:])
            else:
                self._host.remove_person_copy(copy)
        except Exception as error:  # noqa: BLE001 - reported as the step's code
            raise ModuleApplyError(
                "conflict_remove_failed", {"detail": command_detail(error)[:500]}
            )
        if self._host.person_copy():
            raise ModuleApplyError(
                "conflict_remove_failed", {"detail": "the copy is still there"}
            )

    def journal_units(self) -> list:
        """RustDesk's unit on Linux; nothing elsewhere."""
        if self._platform.os_name == "linux":
            return [REMOTE_DESKTOP_LINUX_UNIT]
        return []

    def journal_text(self, lines: int) -> list:
        """The unit's journal on Linux, then the agent's lines that name the
        module.

        Args:
            lines: How many lines to return at most.

        Returns:
            The lines, oldest first.
        """
        return self._with_agent_lines(super().journal_text(lines), lines)
