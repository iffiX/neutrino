"""Running one test at a time on one source of the gateway.

The thread gives the source the test's prefix, sends the first short request
and then each kind's requests, stores the result and takes the prefix away.
It also takes away a prefix an earlier panel left when it stopped in the
middle of a test.

Not pure: holds a thread, talks to the gateway and stores the results.
"""

import asyncio
import logging
import subprocess
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from neutrino_hub.exceptions import (
    AiAccountRefusedError,
    AiTestRefusedError,
    VaultLockedError,
)
from neutrino_hub.modules.ai_test.constants import (
    AI_TEST_KIND_PARALLEL,
    AI_TEST_KIND_SPEED,
    AI_TEST_KIND_TOOL_CALLS,
    AI_TEST_KINDS,
    AI_TEST_ORIGIN_ENGINE,
    AI_TEST_PARALLEL_AGENTS,
    AI_TEST_SPEED_ROUNDS,
    AI_TEST_STEP_REQUEST,
    AI_TEST_STOP_WAIT_S,
    AI_TEST_UNMARK_RETRY_S,
)
from neutrino_hub.modules.ai_test.prompts import (
    first_body,
    parallel_body,
    speed_body,
    token_estimates,
    tool_body,
)
from neutrino_hub.modules.ai_test.readings import speed_reading, written_per_s
from neutrino_hub.modules.ai_test.results import add_result
from neutrino_hub.modules.ai_test.sender import GatewayTestSender
from neutrino_hub.modules.ai_test.tool_questions import (
    TOOL_QUESTIONS,
    is_right_answer,
)
from neutrino_hub.modules.ai.constants import AI_CONTEXT_ORIGIN_ACCOUNT
from neutrino_hub.modules.cliproxyapi.ops import (
    CliproxyApiConfigApplier,
    load_config,
)
from neutrino_hub.modules.cliproxyapi.tested_source import marked_name
from neutrino_hub.utils.monotonic_wait import MonotonicEvent

LOGGER = logging.getLogger(__name__)

# How many parts each step has.
STEP_PARTS = {
    AI_TEST_STEP_REQUEST: 1,
    AI_TEST_KIND_SPEED: AI_TEST_SPEED_ROUNDS,
    AI_TEST_KIND_TOOL_CALLS: len(TOOL_QUESTIONS),
    AI_TEST_KIND_PARALLEL: len(AI_TEST_PARALLEL_AGENTS),
}
# What keeps the prefix from being written: the gateway, the disk, a locked
# vault or the gateway's restart.
MARK_ERRORS = (
    AiAccountRefusedError,
    OSError,
    ValueError,
    subprocess.SubprocessError,
)


@dataclass
class AiTest:
    """One test, and where it stands.

    Attributes:
        model: The served name.
        source: ``{origin, id, name, module}``.
        kinds: What it measures.
        context_length: The most tokens the source takes; 0 for no limit.
        settings: The engine's settings, ``{name, parameter, value}`` each;
            empty for an account or a provider.
        step: The step running.
        done: The step's finished parts.
        used_tokens: What the finished requests took.
    """

    model: str
    source: dict
    kinds: list
    context_length: int = 0
    settings: list = field(default_factory=list)
    step: str = AI_TEST_STEP_REQUEST
    done: int = 0
    used_tokens: int = 0

    @property
    def is_engine(self) -> bool:
        """Whether the source is a machine's engine."""
        return self.source["origin"] == AI_TEST_ORIGIN_ENGINE

    def view(self) -> dict:
        """The test as the page shows it, ``share`` by the tokens of its parts."""
        estimates = token_estimates()
        steps = [kind for kind in AI_TEST_KINDS if kind in self.kinds]
        whole = sum(estimates[kind] for kind in steps)
        past = 0.0
        if self.step in steps:
            past = sum(estimates[kind] for kind in steps[: steps.index(self.step)])
            past += estimates[self.step] * self.done / STEP_PARTS[self.step]
        return {
            "model": self.model,
            "source": self.source,
            "kinds": steps,
            "step": self.step,
            "done": self.done,
            "total": STEP_PARTS[self.step],
            "share": past / whole,
            "used_tokens": self.used_tokens,
        }


class AiTestRunner:
    """The one place a test runs."""

    def __init__(
        self,
        *,
        applier: "CliproxyApiConfigApplier | None" = None,
        sender_of=GatewayTestSender,
    ):
        """
        Args:
            applier: Gives and takes the prefix; None uses the gateway's.
            sender_of: Makes what sends the requests, as
                :class:`GatewayTestSender`.
        """
        self._applier = applier or CliproxyApiConfigApplier()
        self._sender_of = sender_of
        self._lock = threading.Lock()
        self._wake = MonotonicEvent()
        self._is_stopped = False
        self._thread: "threading.Thread | None" = None
        self._test: "AiTest | None" = None
        self._failure: "dict | None" = None
        # The running requests and their loop, None outside them.
        self._work: "tuple | None" = None

    def start(self) -> None:
        """Run the thread; a second start is a no-op."""
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, name="ai_test", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """End a running test and the thread, as the panel stops."""
        self._is_stopped = True
        self.cancel()
        self._wake.set()
        if self._thread is not None:
            self._thread.join(AI_TEST_STOP_WAIT_S)

    def begin(self, test: AiTest) -> None:
        """Start a test.

        Args:
            test: The test, at its first step.

        Raises:
            AiTestRefusedError: ``ai_test_running`` while one runs.
        """
        with self._lock:
            if self._test is not None:
                raise AiTestRefusedError("ai_test_running")
            self._test = test
            self._failure = None
        self._wake.set()

    def cancel(self) -> None:
        """End the running test with no result; nothing while none runs."""
        with self._lock:
            self._test = None
            work = self._work
        if work is not None:
            task, loop = work
            loop.call_soon_threadsafe(task.cancel)

    def view(self) -> dict:
        """Where the test stands.

        Returns:
            ``{run, failure}``: the running test, and why the last one failed,
            each None without one.
        """
        with self._lock:
            return {
                "run": self._test.view() if self._test is not None else None,
                "failure": self._failure,
            }

    def _loop(self) -> None:
        while not self._is_stopped:
            self._wake.wait(None if self._unmark() else AI_TEST_UNMARK_RETRY_S)
            self._wake.clear()
            test = self._test
            if test is not None:
                self._run(test)
        self._unmark()

    def _run(self, test: AiTest) -> None:
        """Run one test to its end, and say how it ended."""
        failure = None
        result = None
        try:
            self._applier.mark_tested_source(
                test.source["id"],
                is_account=test.source["origin"] == AI_CONTEXT_ORIGIN_ACCOUNT,
            )
            result = asyncio.run(self._measure(test))
            if result is not None:
                add_result(result)
        except (AiTestRefusedError, AiAccountRefusedError) as error:
            failure = {"code": error.code, "params": error.params}
        except VaultLockedError as error:
            failure = {"code": error.code, "params": {}}
        except Exception as error:  # noqa: BLE001 - the thread must outlive one test
            LOGGER.exception("a test of %s failed", test.model)
            failure = {
                "code": "ai_test_request_failed",
                "params": {"detail": str(error)},
            }
        with self._lock:
            if self._test is not test:
                return
            self._test = None
            if failure is not None:
                self._failure = {
                    "model": test.model,
                    "source": test.source,
                    **failure,
                }

    async def _measure(self, test: AiTest) -> "dict | None":
        """Send every request of a test; None for a cancelled one."""
        config = load_config()
        sender = self._sender_of(
            port=config.listen_port, client_key=config.probe_key() or ""
        )
        task = asyncio.ensure_future(self._steps(test, sender))
        with self._lock:
            self._work = (task, asyncio.get_running_loop())
            if self._test is not test:
                task.cancel()
        try:
            return await task
        except asyncio.CancelledError:
            return None
        finally:
            with self._lock:
                self._work = None
            await sender.close()

    async def _steps(self, test: AiTest, sender: GatewayTestSender) -> dict:
        """The first request, then each kind, into the result."""
        name = marked_name(test.model)
        result = {
            "id": uuid.uuid4().hex,
            "model": test.model,
            "source": test.source,
            "first_token_s": None,
            "read_per_s": None,
            "write_per_s": None,
            "tool_calls": None,
            "parallel": [],
            "settings": test.settings,
        }
        await self._send(test, sender, [first_body(name)])
        if AI_TEST_KIND_SPEED in test.kinds:
            self._enter(test, AI_TEST_KIND_SPEED)
            answers = []
            for _ in range(AI_TEST_SPEED_ROUNDS):
                body = speed_body(name, test.context_length, is_engine=test.is_engine)
                answers += await self._send(test, sender, [body])
            result.update(speed_reading(answers, is_engine=test.is_engine))
        if AI_TEST_KIND_TOOL_CALLS in test.kinds:
            self._enter(test, AI_TEST_KIND_TOOL_CALLS)
            right = 0
            for question in TOOL_QUESTIONS:
                (answer,) = await self._send(test, sender, [tool_body(name, question)])
                right += is_right_answer(question, answer.calls)
            result["tool_calls"] = {"right": right, "total": len(TOOL_QUESTIONS)}
        if AI_TEST_KIND_PARALLEL in test.kinds:
            self._enter(test, AI_TEST_KIND_PARALLEL)
            for agents in AI_TEST_PARALLEL_AGENTS:
                bodies = [
                    parallel_body(name, test.context_length) for _ in range(agents)
                ]
                answers = await self._send(test, sender, bodies)
                result["parallel"].append(
                    {"agents": agents, "write_per_s": written_per_s(answers)}
                )
        result["ended_at"] = datetime.now(timezone.utc).isoformat()
        return result

    @staticmethod
    async def _send(test: AiTest, sender: GatewayTestSender, bodies: list) -> list:
        """Send the requests of one part at once, and count them."""
        try:
            async with asyncio.TaskGroup() as requests:
                tasks = [requests.create_task(sender.send(body)) for body in bodies]
        except ExceptionGroup as group:
            raise group.exceptions[0] from None
        answers = [task.result() for task in tasks]
        test.used_tokens += sum(answer.tokens for answer in answers)
        test.done += 1
        return answers

    @staticmethod
    def _enter(test: AiTest, step: str) -> None:
        """Go on to a test's next step."""
        test.step = step
        test.done = 0

    def _unmark(self) -> bool:
        """Take the test's prefix away; False when it has to be tried again."""
        try:
            self._applier.unmark_tested_source()
        except MARK_ERRORS as error:
            LOGGER.warning("the test's prefix was not taken away: %s", error)
            return False
        return True
