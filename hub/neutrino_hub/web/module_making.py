"""The hub's making of a chosen version's made files, ahead of the machine's install.

A machine's state holds a module with ``is_taken_over`` while the version it
chose names a made file the hub's cache has not made
(:meth:`DesiredStateStore.compose`). Each such version is made once, on a
thread of its own, its ``hub:`` lines in a hub task under the module's task
label of the machine that asked first; once every file is made, each agent
whose state changed is handed it. A failed make is asked again after
:data:`WEB_MODULE_MAKE_RETRY_S`.
"""

import asyncio
import functools
import json
import logging
import queue
import threading
import time

from neutrino_hub.exceptions import (
    AgentArtifactFetchError,
    AgentOfflineError,
    StreamRefusedError,
    TaskExitStatusError,
)
from neutrino_hub.modules.channel.constants import CHANNEL_ROLE_AGENT
from neutrino_hub.modules.devices.manifests import (
    load_module_manifests,
    resolve_platform_entry,
)
from neutrino_hub.web import channel_state
from neutrino_hub.web.constants import WEB_MODULE_MAKE_RETRY_S, WEB_TASK_LABEL_MODULE

LOGGER = logging.getLogger(__name__)


class ModuleMaking:
    """The made files the hub makes ahead of the machines that chose them."""

    def __init__(
        self,
        *,
        runtime,
        clock=time.monotonic,
        start=None,
        push=None,
    ):
        """
        Args:
            runtime: The shared runtime, with ``agent_modules`` and
                ``agent_sessions``.
            clock: The monotonic clock a failure's wait runs on.
            start: Called with a function of no arguments to run it on a
                thread of its own; None starts a daemon thread.
            push: Called once a version is made; None hands every agent
                whose state changed its state.
        """
        self._runtime = runtime
        self._clock = clock
        self._start = start if start is not None else _start_thread
        self._push = (
            push if push is not None else functools.partial(_push_agents, runtime)
        )
        self._lock = threading.Lock()
        self._running: set = set()
        self._failed_at: dict = {}

    def ask(self, key: str, platform: dict, module: str, version: str, names) -> None:
        """Make one version's made files unless they are being made or failed a moment ago.

        Args:
            key: The machine whose state named the version.
            platform: The tuple that machine reported.
            module: The module.
            version: The version.
            names: The made files of the version not made yet.
        """
        platform_key, _ = resolve_platform_entry(
            load_module_manifests().get(module) or {}, platform
        )
        held = (module, platform_key, version)
        with self._lock:
            if held in self._running:
                return
            failed_at = self._failed_at.get(held)
            if (
                failed_at is not None
                and self._clock() - failed_at < WEB_MODULE_MAKE_RETRY_S
            ):
                return
            self._running.add(held)
        self._start(
            functools.partial(
                self._make, held, key, dict(platform), module, version, list(names)
            )
        )

    def _make(self, held, key, platform, module, version, names) -> None:
        """Make each file, its lines in the machine's module task, then hand the agents their states."""
        lines = self._task_lines(key, module)
        is_made = False
        try:
            for name in names:
                self._runtime.agent_modules.make(
                    module=module,
                    artifact=name,
                    platform=platform,
                    version=version,
                    on_progress=lines.put,
                )
            is_made = True
        except AgentArtifactFetchError as error:
            LOGGER.warning(
                "making %s %s failed: %s %s",
                module,
                version,
                error.code,
                error.params,
            )
            lines.put(json.dumps({"code": error.code, "params": error.params}))
        finally:
            lines.put(None)
            with self._lock:
                self._running.discard(held)
                if is_made:
                    self._failed_at.pop(held, None)
                else:
                    self._failed_at[held] = self._clock()
        if is_made:
            self._push()

    def _task_lines(self, key: str, module: str) -> queue.Queue:
        """A queue whose lines a hub task under the module's label shows, on the machine's loop; the log's when it has none."""
        lines: queue.Queue = queue.Queue()
        session = self._runtime.agent_sessions.get(key)
        loop = getattr(session, "loop", None)
        if loop is None:
            return _LoggedLines()
        label = WEB_TASK_LABEL_MODULE.format(device_id=key, module=module)
        loop.call_soon_threadsafe(
            functools.partial(
                self._runtime.tasks.start, label=label, source=_task_source(lines)
            )
        )
        return lines


class _LoggedLines:
    """A sink for a make's lines with no task to show them: each goes to the log."""

    def put(self, line) -> None:
        if line is not None:
            LOGGER.info("%s", line)


async def _task_source(lines: queue.Queue):
    """A make's lines as they come, ending with its failure when it failed.

    Yields:
        Each ``hub:`` line, then a JSON line ``{"code", "params"}`` for a
        failure.

    Raises:
        TaskExitStatusError: After a failure's line.
    """
    is_failed = False
    while True:
        line = await asyncio.to_thread(lines.get)
        if line is None:
            break
        is_failed = line.startswith("{")
        yield line + "\n"
    if is_failed:
        raise TaskExitStatusError(1)


def _start_thread(run) -> None:
    """Run a function on a daemon thread of its own."""
    threading.Thread(target=run, name="module-making", daemon=True).start()


def _push_agents(runtime) -> None:
    """Hand every agent whose state changed its state."""
    try:
        channel_state.push_states(runtime, CHANNEL_ROLE_AGENT)
    except (AgentOfflineError, StreamRefusedError) as error:
        LOGGER.info("states after a make: %s", error)
