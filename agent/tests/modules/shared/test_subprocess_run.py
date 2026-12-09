"""The module appliers' one command helper."""

import subprocess
import sys

import pytest

from neutrino_agent.modules.shared import subprocess_run
from neutrino_agent.modules.shared.subprocess_run import (
    bounded_detail,
    command_detail,
    run,
    run_shell_command,
    unit_state,
    units_journal,
)


class Completed:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def test_a_command_answers_its_output_and_exit(monkeypatch):
    seen: dict = {}

    def fake_run(command, **kwargs):
        seen["command"] = command
        seen["input"] = kwargs.get("input")
        return Completed(0, "out", "")

    monkeypatch.setattr(subprocess_run.subprocess, "run", fake_run)

    result = run(["smbpasswd", "-s", "-a", "ann"], input_text="pw\npw\n")

    assert result.is_success
    assert result.stdout == "out"
    assert seen["command"] == ["smbpasswd", "-s", "-a", "ann"]
    assert seen["input"] == "pw\npw\n"


def test_a_checked_failure_raises_with_the_commands_own_words(monkeypatch):
    monkeypatch.setattr(
        subprocess_run.subprocess,
        "run",
        lambda command, **kwargs: Completed(1, "", "no such pool"),
    )

    with pytest.raises(subprocess.CalledProcessError) as refused:
        run(["zpool", "destroy", "tank"])

    assert command_detail(refused.value) == "no such pool"
    assert refused.value.cmd == ["zpool", "destroy", "tank"]
    assert refused.value.returncode == 1


def test_an_unchecked_failure_is_answered_not_raised(monkeypatch):
    monkeypatch.setattr(
        subprocess_run.subprocess,
        "run",
        lambda command, **kwargs: Completed(3, "inactive\n", ""),
    )

    result = run(["systemctl", "is-active", "smbd"], is_checked=False)

    assert not result.is_success
    assert result.stdout == "inactive\n"


@pytest.mark.parametrize(
    "error", [OSError("no such file"), subprocess.TimeoutExpired("x", 1)]
)
def test_a_command_that_cannot_run_raises(monkeypatch, error):
    def fake_run(command, **kwargs):
        raise error

    monkeypatch.setattr(subprocess_run.subprocess, "run", fake_run)

    with pytest.raises(type(error)):
        run(["missing"])


def test_unit_state_reads_systemds_word_and_survives_no_systemd(monkeypatch):
    monkeypatch.setattr(
        subprocess_run.subprocess,
        "run",
        lambda command, **kwargs: Completed(0, "active\n", ""),
    )
    assert unit_state("smbd.service") == "active"

    def broken(command, **kwargs):
        raise OSError("no systemctl")

    monkeypatch.setattr(subprocess_run.subprocess, "run", broken)
    assert unit_state("smbd.service") == ""


def test_a_units_journal_asks_journald_for_its_lines_alone(monkeypatch):
    asked: list = []

    def fake_run(command, **kwargs):
        asked.append(command)
        return Completed(0, "2026-10-30T10:00:00+0000 box smbd[1]: up\n", "")

    monkeypatch.setattr(subprocess_run.subprocess, "run", fake_run)

    lines = units_journal(["smbd.service"], 200)

    assert lines == ["2026-10-30T10:00:00+0000 box smbd[1]: up"]
    assert "--quiet" in asked[0]


def test_on_started_takes_the_process_id_and_the_result_is_the_same():
    started = []

    result = subprocess_run.run(
        [sys.executable, "-c", "import sys; print(sys.stdin.read()); sys.exit(3)"],
        is_checked=False,
        input_text="words",
        on_started=started.append,
    )

    assert len(started) == 1 and started[0] > 0
    assert (result.exit_code, result.stdout.strip()) == (3, "words")


def test_on_started_a_command_past_its_time_is_killed_and_raises():
    with pytest.raises(subprocess.TimeoutExpired):
        subprocess_run.run(
            [sys.executable, "-c", "import time; time.sleep(30)"],
            timeout_s=1,
            on_started=lambda pid: None,
        )


def test_on_started_a_failure_of_the_callback_kills_the_command_and_raises():
    def refuse(pid):
        raise OSError("refused")

    with pytest.raises(OSError):
        subprocess_run.run(
            [sys.executable, "-c", "import time; time.sleep(30)"],
            timeout_s=20,
            on_started=refuse,
        )

    error = subprocess.CalledProcessError(
        56, ["dscl", ".", "-passwd"], output="DS Error: -14136\n", stderr="\n"
    )

    assert command_detail(error) == "DS Error: -14136"


def test_a_command_that_said_nothing_is_named_with_its_exit_status():
    error = subprocess.CalledProcessError(
        1, ["pwpolicy", "-u", "ann"], output="", stderr=" \n"
    )

    assert command_detail(error) == "pwpolicy exited 1"


def test_output_a_byte_the_encoding_cannot_read_is_replaced_not_lost():
    import sys

    from neutrino_agent.modules.shared.subprocess_run import run

    result = run(
        [sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'{\\x90}')"],
        is_checked=False,
        encoding="cp1252",
    )

    assert result.stdout == "{\ufffd}"


def test_bounded_words_that_fit_are_kept_whole():
    assert bounded_detail("  disk full\n", 50) == "disk full"


def test_bounded_words_keep_the_command_and_the_last_lines_that_fit():
    output = "\n".join(["Reading package lists..."] * 40)
    text = f"apt-get failed: {output}\nE: Unable to locate package nope"

    held = bounded_detail(text, 120)

    assert held == "apt-get failed: ... " + "\n".join(
        ["Reading package lists..."] * 2 + ["E: Unable to locate package nope"]
    )


def test_a_last_line_too_long_to_fit_keeps_its_end():
    text = "step failed: " + "x" * 300 + "END"

    held = bounded_detail(text, 60)

    assert len(held) == 60
    assert held.startswith("step failed: ... ")
    assert held.endswith("xEND")


def test_words_with_no_short_lead_keep_their_end_alone():
    text = "y" * 300 + "\nlast words"

    assert bounded_detail(text, 40) == "... last words"


class SlowShell:
    """``subprocess.Popen`` standing in for a shell whose program outlives its time."""

    def __init__(self, events: list):
        self.pid = 4321
        self.returncode = None
        self._events = events
        self._calls = 0

    def communicate(self, timeout=None):
        self._events.append(("communicate", timeout))
        self._calls += 1
        if self._calls == 1:
            raise subprocess.TimeoutExpired("shell", timeout)
        return b"", b""

    def kill(self):
        self._events.append(("kill", self.pid))


def slow_shell(monkeypatch, *, is_windows: bool) -> list:
    events: list = []
    monkeypatch.setattr(subprocess_run, "IS_WINDOWS", is_windows)
    monkeypatch.setattr(
        subprocess_run.subprocess, "Popen", lambda *a, **k: SlowShell(events)
    )
    monkeypatch.setattr(
        subprocess_run, "end_tree", lambda pid: events.append(("end_tree", pid))
    )
    return events


def test_a_shell_command_answers_its_exit_and_both_outputs():
    result = run_shell_command("echo out; echo said >&2; exit 3", timeout_s=10)

    assert result.returncode == 3
    assert result.stdout == b"out\n"
    assert result.stderr == b"said\n"


def test_a_shell_command_out_of_time_on_windows_ends_its_whole_tree(monkeypatch):
    events = slow_shell(monkeypatch, is_windows=True)

    with pytest.raises(subprocess.TimeoutExpired):
        run_shell_command("antigravity.exe --version", timeout_s=600)

    assert events == [
        ("communicate", 600),
        ("end_tree", 4321),
        ("kill", 4321),
        ("communicate", subprocess_run.SHELL_END_GRACE_S),
    ]


def test_a_shell_command_out_of_time_elsewhere_ends_the_shell(monkeypatch):
    events = slow_shell(monkeypatch, is_windows=False)

    with pytest.raises(subprocess.TimeoutExpired):
        run_shell_command("sleep 900", timeout_s=120)

    assert ("end_tree", 4321) not in events
    assert ("kill", 4321) in events
