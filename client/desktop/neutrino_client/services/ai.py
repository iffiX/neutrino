"""The ai service type: pointing this person's AI tools at the exit hub's gateway.

The page stages one Enabled toggle and a row per tool, on or off with its
model choices, and Apply commits them here in one step: the tools whose row
is on are pointed at once the exit hub has answered its ``ai`` entry's
``service`` stream with this client's key, and a tool whose row is off is
switched back. A tool the store holds no row for is on for Claude Code,
Codex, Gemini CLI and OpenCode and off for every other tool.
The endpoint the tools are given is the entry's forward of the local port
table, ``http://127.0.0.1:<local port><path>``, which listens while the hub
is the exit of the tools and carries every request to the gateway as a
``connect`` stream: the tools work only while the client runs. The store
keeps the model choices only; whether the tools point at a hub, and which
hub and endpoint the last activation granted, are this run's own and go
with it.

The staged choices are what each tool is pointed with; the grant's ``model``
is only the prefill default for a slot nobody has chosen. Each tool is given
its model's context length from the entry's ``context_lengths``, and
DeepSeek Harness every model the entry's ``models`` lists. A change of exit
is one activation at the new hub, never a deactivation first. Deactivation
uses the endpoint activation recorded, because by then the hub may no
longer name it.

A run that ended without putting the tools back leaves cc-switch standing on
the hub and an adopt record beside it; :meth:`AiServiceHandler.clear_leftovers`
is what the resident calls at start to undo that.

On a machine the agent is installed on, the agent sets the tools from the
hub's panel: while :meth:`AiServiceHandler.check_gate` finds it, every apply
is refused ``ai_tools_managed``, the toggle stays off, and a toggle that was
on when the agent first appeared is turned off by one deactivation.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import os
import threading
import urllib.parse

from neutrino_client.exceptions import (
    GatewayUnreachable,
    GatewayUntrusted,
    ToolSwitchError,
)
from neutrino_client.services import switcher
from neutrino_client.services.base import ServiceTypeHandler, channel_refusal
from neutrino_client.services.forward import FORWARD_BIND_HOST
from neutrino_client.services.worker import IF_BUSY_KEEP_ONE, ServiceWorker

AI_CLAUDE_SLOTS = ("default", "opus", "sonnet", "haiku")
AI_REASONING_EFFORT_KEY = "model_reasoning_effort"
# Each tool's choices, in the switcher's order: Claude Code's four slots,
# Codex's model and effort, DeepSeek Harness none, every other tool's model.
AI_TOOL_OWN_KEYS = {
    "claude": AI_CLAUDE_SLOTS,
    "codex": ("model", AI_REASONING_EFFORT_KEY),
    "dsh": (),
}
AI_TOOL_CONFIG_KEYS = {
    tool: AI_TOOL_OWN_KEYS.get(tool, ("model",)) for tool in switcher.SWITCHER_APPS
}
AI_REASONING_EFFORTS = ("minimal", "low", "medium", "high")
# The tools whose row is on while the store holds none: the four a client
# of 0.6.4 pointed at the hub with its one chip.
AI_TOOLS_ON_BY_DEFAULT = ("claude", "codex", "gemini", "opencode")
AI_ENABLED_KEY = "is_enabled"
# Claude Code's switch: whether it keeps its prompt cache one hour where the
# hub's signed-in Claude accounts serve it. A row holds it only while off.
AI_CACHE_AUTOMATIC_KEY = "is_cache_time_automatic"


def clean_tool_configs(raw: dict) -> dict:
    """The staged rows with unknown tools and knobs dropped.

    Args:
        raw: What the page sent.

    Returns:
        ``{tool: {is_enabled, knob: value}}`` holding only the tools and
        knobs that exist; ``is_enabled`` only where the page sent one, and
        an effort outside its scale dropped, and Claude Code's
        ``is_cache_time_automatic`` only where the page sent false.
    """
    configs = {}
    for tool, knobs in AI_TOOL_CONFIG_KEYS.items():
        values = raw.get(tool)
        if not isinstance(values, dict):
            values = {}
        kept = {}
        if isinstance(values.get(AI_ENABLED_KEY), bool):
            kept[AI_ENABLED_KEY] = values[AI_ENABLED_KEY]
        for knob in knobs:
            value = str(values.get(knob, "") or "")
            if knob == AI_REASONING_EFFORT_KEY and value not in AI_REASONING_EFFORTS:
                value = ""
            if value:
                kept[knob] = value
        if tool == "claude" and values.get(AI_CACHE_AUTOMATIC_KEY) is False:
            kept[AI_CACHE_AUTOMATIC_KEY] = False
        configs[tool] = kept
    return configs


def is_tool_on(tool: str, config: dict) -> bool:
    """Whether a tool's row is on, a row the store lacks read by the default."""
    value = config.get(AI_ENABLED_KEY) if isinstance(config, dict) else None
    if isinstance(value, bool):
        return value
    return tool in AI_TOOLS_ON_BY_DEFAULT


def rows_of(tool_configs: dict) -> dict:
    """Every tool's row as the page shows it, ``is_enabled`` read by the default.

    Args:
        tool_configs: The stored rows.

    Returns:
        ``{tool: {is_enabled, knob: value}}`` for every tool, in the
        switcher's order.
    """
    rows = {}
    for tool in AI_TOOL_CONFIG_KEYS:
        config = tool_configs.get(tool)
        config = dict(config) if isinstance(config, dict) else {}
        config[AI_ENABLED_KEY] = is_tool_on(tool, config)
        rows[tool] = config
    return rows


def resolved_configs(
    credential: dict, tool_configs: dict, models=None, hour_cache_models=()
) -> dict:
    """The tools whose row is on, the grant's model filling unchosen models.

    Args:
        credential: The grant, whose ``model`` is the prefill default.
        tool_configs: The stored rows.
        models: The names the ``ai`` entry lists, for DeepSeek Harness;
            None lists none.
        hour_cache_models: The names the hub's signed-in Claude accounts
            serve, which the ``ai`` entry lists.

    Returns:
        ``{tool: {knob: value}}`` ready for the switcher, naming only the
        tools that are on: every model carries a model, Codex's effort is
        the chosen one or empty, Claude Code's ``has_hour_cache`` is true
        while its switch is on and ``hour_cache_models`` names all four
        slots' models, and DeepSeek Harness's ``models`` lists every served
        name.
    """
    default_model = str(credential.get("model", ""))
    resolved = {}
    for tool, knobs in AI_TOOL_CONFIG_KEYS.items():
        config = tool_configs.get(tool)
        config = config if isinstance(config, dict) else {}
        if not is_tool_on(tool, config):
            continue
        if tool == "dsh":
            names = [str(name) for name in models or [] if name]
            resolved[tool] = {switcher.DSH_MODELS_KEY: names}
            continue
        resolved[tool] = {
            knob: (
                str(config.get(knob, "") or "")
                if knob == AI_REASONING_EFFORT_KEY
                else str(config.get(knob, "") or "") or default_model
            )
            for knob in knobs
        }
        if tool == "claude":
            resolved[tool][switcher.CLAUDE_HOUR_KEY] = config.get(
                AI_CACHE_AUTOMATIC_KEY
            ) is not False and all(
                resolved[tool][slot] in hour_cache_models for slot in AI_CLAUDE_SLOTS
            )
    return resolved


# The one step the AI lane runs, in the page's vocabulary.
AI_STEP_SWITCHING = "switching"


def ai_entry_id(entries: list, hub_id: str) -> str:
    """The id of the AI gateway entry one hub publishes.

    Args:
        entries: The merged service list, each entry stamped with ``hub_id``.
        hub_id: The hub whose entry is wanted.

    Returns:
        That hub's first ``ai`` entry's id, empty when it publishes none.
    """
    return str(ai_entry(entries, hub_id).get("id", "") or "")


def ai_entry(entries: list, hub_id: str) -> dict:
    """The AI gateway entry one hub publishes.

    Args:
        entries: The merged service list, each entry stamped with ``hub_id``.
        hub_id: The hub whose entry is wanted.

    Returns:
        That hub's first ``ai`` entry, empty when it publishes none.
    """
    for entry in entries or []:
        if (
            isinstance(entry, dict)
            and entry.get("type") == "ai"
            and entry.get("hub_id") == hub_id
        ):
            return entry
    return {}


def local_base_url(endpoint: str, port: int) -> str:
    """The endpoint the tools are given: the forward, at the endpoint's own path.

    Args:
        endpoint: The ``ai`` entry's endpoint, where the gateway stands on
            the hub's networks.
        port: The loopback port the entry's forward listens on.

    Returns:
        ``http://127.0.0.1:<port><path>``, the path empty when the endpoint
        names none.
    """
    path = urllib.parse.urlsplit(endpoint).path.rstrip("/")
    return f"http://{FORWARD_BIND_HOST}:{port}{path}"


def endpoint_port(endpoint: str) -> int:
    """The port the gateway's endpoint names, which an auto pick takes first.

    Args:
        endpoint: The ``ai`` entry's endpoint.

    Returns:
        The port; 0 when the endpoint names none or one that is no number.
    """
    try:
        return urllib.parse.urlsplit(endpoint).port or 0
    except ValueError:
        return 0


def _nobody() -> None:
    """Nobody listening for changes."""


def _never() -> bool:
    """No agent on this machine."""
    return False


class AiServiceHandler(ServiceTypeHandler):
    """Commits the page's AI apply and keeps the tools converged on it."""

    service_type = "ai"

    def __init__(
        self,
        *,
        store,
        original_dir,
        open_service,
        exit_hub_id,
        forwards,
        log=print,
        switcher_module=None,
        on_change=None,
        start_thread=None,
        is_managed=None,
    ):
        """
        Args:
            store: The :class:`~neutrino_client.services.store.ClientServiceStore`.
            original_dir: Where the switcher keeps its adopt records.
            open_service: Callable ``(hub_id, entry_id) -> dict`` opening
                the entry's ``service`` stream on that hub and returning its
                close's params, the credential ``{"api_key", "model"}``;
                raises the channel's exceptions.
            exit_hub_id: Callable ``() -> str`` naming the hub whose
                gateway the tools point at, empty when there is none.
            forwards: The
                :class:`~neutrino_client.services.forward.ForwardListenerRegistry`
                the gateway's forward lives in.
            log: Callable used for progress messages.
            switcher_module: The switcher to drive; None uses the real one.
            on_change: Called after every change of standing; None for
                nobody listening.
            start_thread: The lane's thread starter; None uses a daemon
                thread.
            is_managed: Callable ``() -> bool`` saying whether the agent is
                installed on this machine; None for never.
        """
        self._store = store
        self._original_dir = original_dir
        self._open_service = open_service
        self._exit_hub_id = exit_hub_id
        self._forwards = forwards
        self._log = log
        self._switcher = switcher_module if switcher_module is not None else switcher
        self._lock = threading.Lock()
        # The exit hub, its ai entry, that entry's endpoint and its context
        # lengths, as of the last apply or refresh.
        self._hub_id = ""
        self._entry_id = ""
        self._endpoint = ""
        self._context_lengths: dict = {}
        self._hour_cache_models: list = []
        self._models: list = []
        self._is_enabled = False
        # What the last activation pointed the tools at: hub_id, entry_id,
        # base_url and the default model.
        self._granted: dict = {}
        self._status: dict = self._steady(is_active=False)
        self._on_change = on_change if on_change is not None else _nobody
        self._is_managed = is_managed if is_managed is not None else _never
        # What the last look at the agent's program directory found.
        self._is_held = False
        self._worker = ServiceWorker(
            name="ai", on_change=self._on_change, log=log, start_thread=start_thread
        )

    def act(self, *, entries: list, body: dict):
        """Commit one apply: the toggle and the tool configs together.

        Args:
            entries: The merged service list.
            body: ``{"is_enabled": bool, "tool_configs": {...}}``; the hub
                acted on is the exit hub.

        Returns:
            Empty on success, ``{"code", "params"}`` on a refusal.
        """
        if "is_enabled" not in body:
            return {"code": "unknown_request", "params": {}}
        with self._lock:
            is_held = self._is_held
        if is_held:
            return {"code": "ai_tools_managed", "params": {}}
        if self._worker.is_working:
            return self._worker.submit(AI_STEP_SWITCHING, self.reconcile)
        tool_configs = body.get("tool_configs")
        if isinstance(tool_configs, dict):
            self._store.set_ai_tool_configs(clean_tool_configs(tool_configs))
        self._aim(entries)
        with self._lock:
            self._is_enabled = bool(body.get("is_enabled"))
        return self._worker.submit(AI_STEP_SWITCHING, self.reconcile)

    def check_gate(self) -> bool:
        """Look again whether the agent is installed, and hold the page while it is.

        A toggle that is on when the agent is first found is turned off, and
        the lane runs its deactivation once.

        Returns:
            Whether the gate's standing changed.
        """
        is_managed = bool(self._is_managed())
        with self._lock:
            was_held = self._is_held
            self._is_held = is_managed
            is_turning_off = is_managed and self._is_enabled
            if is_managed:
                self._is_enabled = False
        if is_turning_off:
            self._log("ai service: the agent is installed; its tools are set there")
            self._worker.submit(
                AI_STEP_SWITCHING, self.reconcile, if_busy=IF_BUSY_KEEP_ONE
            )
        return was_held != is_managed

    def settle(self, timeout_s: float) -> dict:
        """Wait for the lane to be idle, and say how its last step ended.

        Args:
            timeout_s: How long to wait.

        Returns:
            The step's failure ``{"code", "params"}``, empty without one.
        """
        return self._worker.wait_idle(timeout_s)

    def state(self) -> dict:
        """This person's AI standing, for the state payload.

        Returns:
            ``{"ai": {"is_enabled", "is_active", "is_managed", "state",
            "code", "params", "work"}, "ai_tool_configs": {...}}``;
            ``is_managed`` is true while the agent is installed, and
            ``ai_tool_configs`` holds every tool's row.
        """
        with self._lock:
            status = dict(self._status)
            status["is_enabled"] = self._is_enabled
            status["is_managed"] = self._is_held
        status["work"] = self._worker.status()
        return {
            "ai": status,
            "ai_tool_configs": rows_of(self._store.ai_tool_configs()),
        }

    def refresh(self, *, entries: list) -> None:
        """Converge on what the exit hub grants now, after a state changed.

        Args:
            entries: The merged service list.
        """
        self._aim(entries)
        # The hub's word is never dropped: a lane at work runs it next.
        self._worker.submit(AI_STEP_SWITCHING, self.reconcile, if_busy=IF_BUSY_KEEP_ONE)

    def reconcile(self) -> None:
        """Point the tools where the choice says, once, and record it."""
        with self._lock:
            hub_id = self._hub_id
            entry_id = self._entry_id
            is_enabled = self._is_enabled
        try:
            if is_enabled:
                status = self._activate(hub_id, entry_id)
            else:
                status = self._deactivate()
        except ToolSwitchError as error:
            status = self._failure("switch_failed", error)
        except Exception as error:  # noqa: BLE001 - reported, not raised
            status = self._failure("reconcile_failed", error)
        with self._lock:
            self._status = status
        self._on_change()

    def restore(self) -> None:
        """Put the tools back the way activation found them.

        Raises:
            ToolSwitchError: If cc-switch refuses to put a tool back; the
                tools then still point at the hub.
        """
        with self._lock:
            granted = dict(self._granted)
        if not granted:
            return
        self._log("ai service: pointing the tools away from the hub")
        self._switcher.deactivate(base_url=granted.get("base_url", ""))
        with self._lock:
            self._granted = {}
            self._status = self._steady(is_active=False)
        self._end_forward(granted)

    def release(self) -> int:
        """Restore the tools; the toggle this run holds is kept.

        Returns:
            Zero: the tools are one thing, put back or already back.

        Raises:
            ToolSwitchError: If cc-switch refuses to put a tool back.
        """
        self.restore()
        return 0

    def release_hub(self, hub_id: str) -> int:
        """Restore the tools when they point at one hub; the toggle is kept.

        While the toggle is on and another hub is the exit, the tools are
        left standing: the refresh that follows moves them there in one
        activation.

        Args:
            hub_id: The hub let go of.

        Returns:
            Zero: the tools are one thing, put back or already back.

        Raises:
            ToolSwitchError: If cc-switch refuses to put a tool back.
        """
        with self._lock:
            is_pointed_there = self._granted.get("hub_id") == hub_id
            is_enabled = self._is_enabled
        if not is_pointed_there:
            return 0
        if is_enabled and str(self._exit_hub_id() or "") not in ("", hub_id):
            return 0
        self.restore()
        return 0

    def clear_leftovers(self) -> None:
        """Put the tools back when an earlier run did not.

        Raises:
            ToolSwitchError: If cc-switch refuses to put a tool back.
        """
        if not self._is_left_over():
            return
        self._switcher.deactivate()
        self._log("ai service: put the tools back after an unclean exit")

    def _is_left_over(self) -> bool:
        """Whether a record was kept, or the switcher's own store is there."""
        try:
            if os.listdir(self._original_dir):
                return True
        except OSError:
            pass
        return self._switcher.is_left_over()

    def _aim(self, entries: list) -> None:
        """Take the exit hub, its ai entry, the endpoint and what it says of its models from the merged list."""
        hub_id = str(self._exit_hub_id() or "")
        entry = ai_entry(entries, hub_id)
        payload = entry.get("payload") or {}
        lengths = payload.get("context_lengths")
        models = payload.get("models")
        hour_cache = payload.get("hour_cache_models")
        with self._lock:
            self._hub_id = hub_id
            self._entry_id = str(entry.get("id", "") or "")
            self._endpoint = str(payload.get("endpoint", ""))
            self._context_lengths = dict(lengths) if isinstance(lengths, dict) else {}
            self._models = list(models) if isinstance(models, list) else []
            self._hour_cache_models = (
                list(hour_cache) if isinstance(hour_cache, list) else []
            )

    def _activate(self, hub_id: str, entry_id: str) -> dict:
        if not entry_id:
            return self._no_endpoint()
        try:
            credential = self._open_service(hub_id, entry_id)
        except (GatewayUntrusted, GatewayUnreachable) as error:
            return dict(
                channel_refusal(error), state=self._steady_state(), is_active=False
            )
        api_key = str(credential.get("api_key", ""))
        if not api_key:
            return self._no_endpoint()
        with self._lock:
            endpoint = self._endpoint
            lengths = dict(self._context_lengths)
            models = list(self._models)
            hour_cache_models = list(self._hour_cache_models)
        try:
            port = self._forwards.ensure(
                hub_id=hub_id,
                entry_id=entry_id,
                own_port=endpoint_port(endpoint),
                kind=self.service_type,
            )
        except OSError as error:
            return {
                "state": self._steady_state(),
                "code": "forward_failed",
                "params": {"detail": str(error)[:200]},
                "is_active": False,
            }
        base_url = local_base_url(endpoint, port)
        resolved = resolved_configs(
            credential, self._store.ai_tool_configs(), models, hour_cache_models
        )
        default_model = str(credential.get("model", ""))
        if self._switcher.find_cli() is None:
            return {
                "state": "absent",
                "code": "bundle_missing",
                "params": {"binary": "cc-switch"},
                "is_active": False,
            }
        # Every tool is looked at each time: one whose provider must change
        # is switched, one whose row is off and that has a record is
        # switched back, the others are left as they stand.
        switched = self._switcher.activate(
            base_url=base_url,
            api_key=api_key,
            tool_configs=resolved,
            context_lengths=lengths,
        )
        if switched:
            self._log(f"ai service: pointed {switched} at the hub")
        with self._lock:
            before = dict(self._granted)
            self._granted = {
                "hub_id": hub_id,
                "entry_id": entry_id,
                "base_url": base_url,
                "model": default_model,
            }
        if (before.get("hub_id"), before.get("entry_id")) != (hub_id, entry_id):
            self._end_forward(before)
        return {"state": "installed", "code": "", "params": {}, "is_active": True}

    def _deactivate(self) -> dict:
        with self._lock:
            granted = dict(self._granted)
        if granted:
            self._log("ai service: pointing the tools away from the hub")
            self._switcher.deactivate(base_url=granted.get("base_url", ""))
            with self._lock:
                self._granted = {}
            self._end_forward(granted)
        return self._steady(is_active=False)

    def _end_forward(self, granted: dict) -> None:
        """End the forward an activation made, when it made one."""
        if granted.get("hub_id") and granted.get("entry_id"):
            self._forwards.stop(granted["hub_id"], granted["entry_id"])

    def _no_endpoint(self) -> dict:
        return {
            "state": self._steady_state(),
            "code": "no_endpoint",
            "params": {},
            "is_active": False,
        }

    def _steady(self, *, is_active: bool) -> dict:
        return {
            "state": self._steady_state(),
            "code": "",
            "params": {},
            "is_active": is_active,
        }

    def _steady_state(self) -> str:
        return "installed" if self._switcher.is_installed() else "absent"

    @staticmethod
    def _failure(code: str, error: Exception) -> dict:
        return {
            "state": "failed",
            "code": code,
            "params": {"detail": str(error)[:200]},
            "is_active": False,
        }
