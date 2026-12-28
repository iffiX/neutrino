"""Port forwards: a local port carried to a host and a port through a machine with SSH.

A forward listens on ``127.0.0.1:<local port>`` and reaches ``<target
host>:<target port>`` from a machine's SSH server, or from a jump host,
which goes through one. The person keeps each forward in the store; one
that runs is one system ``ssh`` process::

    ssh -N -F ~/.ssh/neutrino_config -o ExitOnForwardFailure=yes
        -o ServerAliveInterval=15 -o ServerAliveCountMax=3 -o BatchMode=yes
        -L 127.0.0.1:<local port>:<target host>:<target port>
        <account>@<machine>.nt | <jump host>

started with no shell and no window, from the one thread that watches every
forward, so the kernel's parent-death signal on Linux and the job on Windows
end it with the resident. A forward is stopped, running, or failing with a
code: the local port in use, ``ssh`` missing, or ``ssh`` ended. A started
forward whose process ends is started again after 5 s, then 10, 20, 40 and
60 s, while it stays started; a run of 60 s or more starts that count over.

A forward whose machine no connected hub lists with the account, or whose
jump host is gone, is stopped: its process ends, nothing retries, and Start
is refused until the way is back. A forward the client starts with waits for
its way instead, since the hubs answer after the client starts.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time

from neutrino_client.services.forward import FORWARD_BIND_HOST, is_port_free
from neutrino_client.services.ssh import (
    SSH_HOST_SUFFIX,
    SSH_JUMP_HOST_SHAPE,
    SSH_JUMP_NAME_SHAPE,
    jump_via,
)

SSH_FORWARD_PROGRAM = "ssh"
# The fields of a forward, as the store keeps them and the page reads them.
SSH_FORWARD_FIELDS = (
    "name",
    "local_port",
    "target_host",
    "target_port",
    "via_kind",
    "via_hub_id",
    "via_device_id",
    "via_account",
    "via_jump",
    "is_autostart",
)
SSH_FORWARD_TEXT_FIELDS = (
    "name",
    "target_host",
    "via_kind",
    "via_hub_id",
    "via_device_id",
    "via_account",
    "via_jump",
)
SSH_FORWARD_VIA_MACHINE = "machine"
SSH_FORWARD_VIA_JUMP = "jump"
SSH_FORWARD_VIA_KINDS = (SSH_FORWARD_VIA_MACHINE, SSH_FORWARD_VIA_JUMP)
SSH_FORWARD_LOCAL_PORT_FIRST = 1024
SSH_FORWARD_TARGET_PORT_FIRST = 1
SSH_FORWARD_PORT_LAST = 65535
SSH_FORWARD_STATE_RUNNING = "running"
SSH_FORWARD_STATE_STOPPED = "stopped"
SSH_FORWARD_STATE_FAILING = "failing"
# The options every forward's ssh runs with, after -N and -F.
SSH_FORWARD_OPTIONS = (
    "-o",
    "ExitOnForwardFailure=yes",
    "-o",
    "ServerAliveInterval=15",
    "-o",
    "ServerAliveCountMax=3",
    "-o",
    "BatchMode=yes",
)
# The waits before each start again of a forward whose process ended; the
# last holds for every later one.
SSH_FORWARD_RETRY_S = (5, 10, 20, 40, 60)
# A run at least this long starts the waits over.
SSH_FORWARD_RUN_RESET_S = 60
# How often the watching thread looks at the processes.
SSH_FORWARD_TURN_S = 1.0
# How long a press waits for the thread's turn that acts on it.
SSH_FORWARD_SETTLE_S = 3.0
# How long an ended process is given before it is killed.
SSH_FORWARD_END_WAIT_S = 3.0
# What a line of ssh's errors means, by a piece of it.
SSH_FORWARD_STDERR_CODES = (
    ("address already in use", "ssh_forward_port_in_use"),
    ("cannot listen to port", "ssh_forward_port_in_use"),
    ("could not request local forwarding", "ssh_forward_port_in_use"),
    ("permission denied", "ssh_forward_denied"),
    ("host key verification failed", "ssh_forward_host_key"),
)
SSH_FORWARD_DETAIL_MAX = 200
SSH_FORWARD_LOG_PREFIX = "ssh_forward_"
SSH_FORWARD_LOG_SUFFIX = ".log"


def ssh_forward_refusal(forward: dict, others: list) -> dict:
    """Whether a forward can be kept.

    Args:
        forward: The forward, its fields as :data:`SSH_FORWARD_FIELDS`
            names them.
        others: The other forwards.

    Returns:
        Empty when it can; ``ssh_forward_invalid {field}`` for the first
        field it cannot take, ``ssh_forward_name_taken {name}``, or
        ``ssh_forward_port_taken {port}``.
    """
    name = forward.get("name")
    checks = (
        ("name", isinstance(name, str) and bool(SSH_JUMP_NAME_SHAPE.match(name))),
        (
            "local_port",
            _is_port(forward.get("local_port"), SSH_FORWARD_LOCAL_PORT_FIRST),
        ),
        (
            "target_host",
            bool(SSH_JUMP_HOST_SHAPE.match(str(forward.get("target_host", "")))),
        ),
        (
            "target_port",
            _is_port(forward.get("target_port"), SSH_FORWARD_TARGET_PORT_FIRST),
        ),
        ("via_kind", forward.get("via_kind") in SSH_FORWARD_VIA_KINDS),
        ("is_autostart", isinstance(forward.get("is_autostart"), bool)),
    )
    for field, is_taken in checks:
        if not is_taken:
            return {"code": "ssh_forward_invalid", "params": {"field": field}}
    if any(other.get("name") == name for other in others):
        return {"code": "ssh_forward_name_taken", "params": {"name": name}}
    port = forward["local_port"]
    if any(other.get("local_port") == port for other in others):
        return {"code": "ssh_forward_port_taken", "params": {"port": port}}
    return {}


def ssh_forward_target(
    forward: dict, machines: list, jumps: list
) -> "tuple[str, dict]":
    """The host a forward's ssh logs in to, among the machines listed now.

    Args:
        forward: The forward.
        machines: The machines as
            :func:`~neutrino_client.services.ssh.ssh_machines` gives them.
        jumps: The jump hosts.

    Returns:
        ``(target, {})``, the target ``<account>@<machine>.nt`` or the jump
        host's name; ``("", refusal)`` while its way is gone:
        ``ssh_forward_via_gone`` for a machine no connected hub lists with
        the account, or a jump host whose machine none lists, and
        ``ssh_forward_jump_gone {name}`` for a jump host deleted.
    """
    gone = {"code": "ssh_forward_via_gone", "params": {}}
    if forward.get("via_kind") == SSH_FORWARD_VIA_JUMP:
        name = str(forward.get("via_jump", ""))
        jump = next((row for row in jumps if row.get("name") == name), None)
        if jump is None:
            return "", {"code": "ssh_forward_jump_gone", "params": {"name": name}}
        if jump_via(jump, machines) is None:
            return "", gone
        return name, {}
    account = str(forward.get("via_account", ""))
    for row in machines:
        if (
            row["hub_id"] == forward.get("via_hub_id")
            and row["device_id"] == forward.get("via_device_id")
            and account in row["accounts"]
        ):
            return f"{account}@{row['host']}{SSH_HOST_SUFFIX}", {}
    return "", gone


def forward_command(program: str, config_path: str, forward: dict, target: str) -> list:
    """The argument list of one forward's ssh, run with no shell.

    Args:
        program: The system's ``ssh``.
        config_path: ``~/.ssh/neutrino_config``.
        forward: The forward.
        target: What :func:`ssh_forward_target` gave.

    Returns:
        ``[ssh, -N, -F, <config>, <options>, -L, 127.0.0.1:<local
        port>:<target host>:<target port>, <target>]``, an IPv6 target host
        in brackets.
    """
    host = str(forward["target_host"])
    if ":" in host:
        host = f"[{host}]"
    spec = (
        f"{FORWARD_BIND_HOST}:{forward['local_port']}:{host}:{forward['target_port']}"
    )
    return [program, "-N", "-F", config_path, *SSH_FORWARD_OPTIONS, "-L", spec, target]


def exit_refusal(stderr_tail: str, local_port: int) -> dict:
    """The code an ended forward's ssh fails with, from the last line of its errors.

    Args:
        stderr_tail: That line; empty when ssh wrote none.
        local_port: The forward's local port.

    Returns:
        ``ssh_forward_port_in_use {port}``, ``ssh_forward_denied``,
        ``ssh_forward_host_key``, or ``ssh_forward_exited {detail}`` with
        the line itself.
    """
    lowered = stderr_tail.lower()
    for piece, code in SSH_FORWARD_STDERR_CODES:
        if piece in lowered:
            params = {"port": local_port} if code == "ssh_forward_port_in_use" else {}
            return {"code": code, "params": params}
    return {
        "code": "ssh_forward_exited",
        "params": {"detail": stderr_tail[:SSH_FORWARD_DETAIL_MAX]},
    }


def retry_wait(tries: int) -> float:
    """How long a forward waits before its next start, after this many in a row.

    Args:
        tries: The starts again so far.

    Returns:
        5, 10, 20, 40, then 60 seconds.
    """
    return float(SSH_FORWARD_RETRY_S[min(tries, len(SSH_FORWARD_RETRY_S) - 1)])


def _is_port(value, first: int) -> bool:
    """Whether a value is a port number from ``first`` to 65535."""
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and first <= value <= SSH_FORWARD_PORT_LAST
    )


def _system_ssh() -> str:
    """The system's ``ssh`` by its full path; empty where the search path finds none."""
    return shutil.which(SSH_FORWARD_PROGRAM) or ""


def _nobody() -> None:
    """Nobody listening."""


def _last_line(path: str) -> str:
    """The last line of a file that holds text, empty when it holds none."""
    try:
        with open(path, "rb") as stream:
            lines = stream.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return ""
    for line in reversed(lines):
        if line.strip():
            return line.strip()
    return ""


class SshForwardSupervisor:
    """Runs each started forward's ssh, and starts it again when it ends."""

    def __init__(
        self,
        *,
        config_path: str,
        log_dir: str,
        ssh_program=None,
        launch=None,
        is_free=None,
        clock=time.monotonic,
        start_options=None,
        bind_child=None,
        log=print,
        on_change=None,
    ):
        """
        Args:
            config_path: ``~/.ssh/neutrino_config``.
            log_dir: Where each forward's ssh writes its errors.
            ssh_program: ``ssh_program() -> str`` finds the system's
                ``ssh``, empty when there is none; None searches the path.
            launch: ``launch(argv, stderr_path) -> process`` starts one ssh;
                None starts it with ``subprocess.Popen``.
            is_free: ``is_free(port, is_kept) -> bool`` probes a local port;
                None probes every address.
            clock: The monotonic clock the waits are read on.
            start_options: What ``subprocess.Popen`` takes so the child ends
                with the resident.
            bind_child: ``bind_child(process)`` ties a started child to the
                resident; None does nothing.
            log: Callable used for progress messages.
            on_change: Called after a forward's state changed.
        """
        self._config_path = config_path
        self._log_dir = log_dir
        self._ssh_program = ssh_program if ssh_program is not None else _system_ssh
        self._launch = launch if launch is not None else self._popen
        self._is_free = is_free if is_free is not None else is_port_free
        self._clock = clock
        self._start_options = dict(start_options or {})
        self._bind_child = bind_child
        self._log = log
        self._on_change = on_change if on_change is not None else _nobody
        self._lock = threading.RLock()
        # One record per forward, by name, in the store's order.
        self._records: dict = {}
        self._machines: list = []
        self._jumps: list = []
        self._wake = threading.Condition()
        self._asked = 0
        self._done = 0
        self._is_stopping = False
        self._thread: "threading.Thread | None" = None

    def start(self) -> None:
        """Run the watching thread, and return at once."""
        thread = threading.Thread(
            target=self._run, name="client_ssh_forwards", daemon=True
        )
        self._thread = thread
        thread.start()

    def stop(self) -> int:
        """End every forward's process and the watching thread. Idempotent.

        Returns:
            How many processes were ended.
        """
        with self._wake:
            self._is_stopping = True
            self._wake.notify_all()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=SSH_FORWARD_END_WAIT_S * 2)
        ended = 0
        with self._lock:
            for record in self._records.values():
                record["is_started"] = False
                if record["process"] is not None:
                    self._end(record)
                    ended += 1
        return ended

    def keep(self, forwards: list) -> None:
        """Take the store's forwards: a new one stopped, a changed one started
        again when it ran, one taken out ended.

        Args:
            forwards: The forwards as the store keeps them.
        """
        with self._lock:
            records = {}
            for forward in forwards:
                record = self._records.get(forward["name"])
                if record is None:
                    record = self._new_record(forward)
                elif record["forward"] != forward:
                    record["forward"] = dict(forward)
                    record["tries"] = 0
                    record["retry_at"] = 0.0
                    record["has_run"] = False
                    if record["process"] is not None:
                        self._end(record)
                records[forward["name"]] = record
            for name, record in self._records.items():
                if name not in records and record["process"] is not None:
                    self._end(record)
            self._records = records
        self._settle()

    def set_ways(self, machines: list, jumps: list) -> None:
        """Take the machines every connected hub lists with SSH now, and the jump hosts.

        Args:
            machines: The machines as
                :func:`~neutrino_client.services.ssh.ssh_machines` gives them.
            jumps: The jump hosts.
        """
        with self._lock:
            self._machines = list(machines)
            self._jumps = list(jumps)
        self._settle()

    def autostart(self) -> None:
        """Start each forward the client starts with, once its way is there."""
        with self._lock:
            for record in self._records.values():
                if record["forward"].get("is_autostart"):
                    record["is_waiting_way"] = True
        self._settle()

    def way_refusal(self, name: str) -> dict:
        """Why a forward cannot start now.

        Args:
            name: The forward's name.

        Returns:
            Empty when its way is there; ``ssh_forward_via_gone`` or
            ``ssh_forward_jump_gone {name}`` otherwise.
        """
        with self._lock:
            record = self._records.get(name)
            if record is None:
                return {}
            _target, refusal = ssh_forward_target(
                record["forward"], self._machines, self._jumps
            )
        return refusal

    def start_forward(self, name: str) -> dict:
        """Start one forward, as its Start does.

        Args:
            name: The forward's name.

        Returns:
            Empty when started; ``ssh_forward_unknown {name}``, or the
            refusal :meth:`way_refusal` gives while its way is gone.
        """
        with self._lock:
            record = self._records.get(name)
            if record is None:
                return {"code": "ssh_forward_unknown", "params": {"name": name}}
            refusal = self.way_refusal(name)
            if refusal:
                return refusal
            if not record["is_started"]:
                record["is_started"] = True
                record["tries"] = 0
                record["retry_at"] = 0.0
                record["code"] = ""
                record["params"] = {}
        self._settle()
        return {}

    def stop_forward(self, name: str) -> dict:
        """Stop one forward, as its Stop does: its process ends and nothing retries.

        Args:
            name: The forward's name.

        Returns:
            Empty when stopped; ``ssh_forward_unknown {name}`` otherwise.
        """
        with self._lock:
            record = self._records.get(name)
            if record is None:
                return {"code": "ssh_forward_unknown", "params": {"name": name}}
            record["is_started"] = False
            record["is_waiting_way"] = False
        self._settle()
        return {}

    def rows(self) -> list:
        """Every forward as the page lists it.

        Returns:
            ``[{<fields>, state, code, params}]`` in the store's order,
            ``state`` ``running``, ``stopped`` or ``failing``, and ``code``
            the failure while it fails.
        """
        with self._lock:
            return [self._row(record) for record in self._records.values()]

    def turn(self) -> None:
        """Look at every forward once: an ended process, a way gone, a start due."""
        is_changed = False
        now = self._clock()
        with self._lock:
            for record in self._records.values():
                is_changed = self._turn_one(record, now) or is_changed
        if is_changed:
            self._on_change()

    def _turn_one(self, record: dict, now: float) -> bool:
        """One forward's part of a turn; whether its state changed."""
        before = self._row(record)
        process = record["process"]
        if process is not None and process.poll() is not None:
            record["process"] = None
            if record["is_started"]:
                tail = _last_line(record["stderr_path"])
                refusal = exit_refusal(tail, record["forward"]["local_port"])
                self._log(
                    f"the forward {record['forward']['name']} ended: {tail or refusal['code']}"
                )
                self._fail(record, refusal, now, now - record["started_at"])
        target, gone = ssh_forward_target(
            record["forward"], self._machines, self._jumps
        )
        if gone:
            if record["is_started"]:
                self._log(
                    f"the forward {record['forward']['name']} stopped: {gone['code']}"
                )
            record["is_started"] = False
            record["code"] = ""
            record["params"] = {}
            if record["process"] is not None:
                self._end(record)
            return self._row(record) != before
        if record["is_waiting_way"]:
            record["is_waiting_way"] = False
            record["is_started"] = True
            record["retry_at"] = 0.0
        if not record["is_started"]:
            record["code"] = ""
            record["params"] = {}
            if record["process"] is not None:
                self._end(record)
            return self._row(record) != before
        if record["process"] is not None and record["target"] != target:
            self._end(record)
        if record["process"] is None and now >= record["retry_at"]:
            self._launch_one(record, target, now)
        return self._row(record) != before

    def _launch_one(self, record: dict, target: str, now: float) -> None:
        """Start one forward's ssh, or fail it with the reason it cannot start."""
        forward = record["forward"]
        program = self._ssh_program()
        if not program:
            self._fail(
                record, {"code": "ssh_forward_ssh_missing", "params": {}}, now, 0
            )
            return
        if not self._is_free(forward["local_port"], record["has_run"]):
            refusal = {
                "code": "ssh_forward_port_in_use",
                "params": {"port": forward["local_port"]},
            }
            self._fail(record, refusal, now, 0)
            return
        argv = forward_command(program, self._config_path, forward, target)
        try:
            process = self._launch(argv, record["stderr_path"])
        except OSError as error:
            refusal = {
                "code": "ssh_forward_exited",
                "params": {"detail": str(error)[:SSH_FORWARD_DETAIL_MAX]},
            }
            self._fail(record, refusal, now, 0)
            return
        record["process"] = process
        record["target"] = target
        record["started_at"] = now
        record["has_run"] = True
        record["code"] = ""
        record["params"] = {}
        self._log(f"the forward {forward['name']} started through {target}")

    def _fail(self, record: dict, refusal: dict, now: float, ran_s: float) -> None:
        """Mark a forward failing and set when it is started again."""
        if ran_s >= SSH_FORWARD_RUN_RESET_S:
            record["tries"] = 0
        record["code"] = refusal["code"]
        record["params"] = dict(refusal.get("params") or {})
        record["retry_at"] = now + retry_wait(record["tries"])
        record["tries"] += 1

    def _end(self, record: dict) -> None:
        """End one forward's process: asked first, then killed when it lingers."""
        process = record["process"]
        record["process"] = None
        if process is None:
            return
        try:
            process.terminate()
            process.wait(timeout=SSH_FORWARD_END_WAIT_S)
        except subprocess.TimeoutExpired:
            process.kill()
            try:
                process.wait(timeout=SSH_FORWARD_END_WAIT_S)
            except subprocess.TimeoutExpired:
                pass
        except OSError:
            pass

    def _row(self, record: dict) -> dict:
        """One forward as :meth:`rows` lists it."""
        if not record["is_started"]:
            state = SSH_FORWARD_STATE_STOPPED
        elif record["code"]:
            state = SSH_FORWARD_STATE_FAILING
        else:
            state = SSH_FORWARD_STATE_RUNNING
        return dict(
            record["forward"],
            state=state,
            code=record["code"] if record["is_started"] else "",
            params=dict(record["params"]) if record["is_started"] else {},
        )

    def _new_record(self, forward: dict) -> dict:
        """A forward's record, stopped."""
        return {
            "forward": dict(forward),
            "is_started": False,
            "is_waiting_way": False,
            "process": None,
            "target": "",
            "code": "",
            "params": {},
            "retry_at": 0.0,
            "tries": 0,
            "started_at": 0.0,
            "has_run": False,
            "stderr_path": os.path.join(
                self._log_dir,
                SSH_FORWARD_LOG_PREFIX + forward["name"] + SSH_FORWARD_LOG_SUFFIX,
            ),
        }

    def _popen(self, argv: list, stderr_path: str):
        """Start one ssh with no shell, its errors in its own file.

        Raises:
            OSError: When the program cannot be started.
        """
        os.makedirs(self._log_dir, exist_ok=True)
        with open(stderr_path, "wb") as errors:
            process = subprocess.Popen(
                argv,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=errors,
                close_fds=True,
                **self._start_options,
            )
        if self._bind_child is not None:
            try:
                self._bind_child(process)
            except OSError as error:
                self._log(f"could not tie the forward's ssh to the client: {error}")
        return process

    def _settle(self) -> None:
        """Have the watching thread turn now and wait for it; turn here without one."""
        if self._thread is None:
            self.turn()
            return
        with self._wake:
            if self._is_stopping:
                return
            self._asked += 1
            asked = self._asked
            self._wake.notify_all()
            self._wake.wait_for(
                lambda: self._done >= asked or self._is_stopping,
                timeout=SSH_FORWARD_SETTLE_S,
            )

    def _run(self) -> None:
        """Turn every second, and at once when a press asks."""
        while True:
            with self._wake:
                if self._is_stopping:
                    return
                asked = self._asked
            try:
                self.turn()
            except Exception as error:  # noqa: BLE001 - the loop must survive
                self._log(f"the forwards' turn failed: {error}")
            with self._wake:
                self._done = asked
                self._wake.notify_all()
                if self._asked == asked and not self._is_stopping:
                    self._wake.wait(timeout=SSH_FORWARD_TURN_S)
