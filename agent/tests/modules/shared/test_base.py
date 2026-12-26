"""The verbs every module runner answers, on a runner with no software.

What these pin: ``validate`` closes typed either way, and a refusal writes
one log line naming the module, the code and its params; ``journal``
sends the runner's own log up line by line, the units' journal by default,
capped at the newest lines, each line masked, and closes with its exit
status and no output; the agent's own lines about a module are the ones that
name it, from the file the last rotation left and then the current one,
less the lines the module's task writes about itself;
they follow the module's own lines and take at most half the box when
there are any; a source that cannot be read is one line in the agent's log
naming the module and the source, once until it reads again; and a module
with no forwarder has no forwarder port.
"""

import os

import neutrino_agent.modules.shared.base as base_module
from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.shared.base import ModuleRunner
from neutrino_agent.platforms.base import AgentPlatform


class PickyRunner(ModuleRunner):
    """A module that refuses any configuration naming a relative path."""

    name = "samba"

    def validate(self, config: dict) -> None:
        path = config.get("path", "")
        if not path.startswith("/"):
            raise ModuleApplyError("share_path_relative", {"path": path})


def picky_runner(lines: list) -> PickyRunner:
    return PickyRunner(platform=None, log=lines.append)


def test_a_refused_validate_logs_its_code_and_params():
    lines: list = []

    outcome = picky_runner(lines).command("validate", {"config": {"path": "srv"}})

    assert (outcome["code"], outcome["params"]) == (
        "share_path_relative",
        {"path": "srv"},
    )
    assert lines == ["samba validate refused: share_path_relative path=srv"]


def test_an_accepted_validate_logs_nothing():
    lines: list = []

    outcome = picky_runner(lines).command("validate", {"config": {"path": "/srv"}})

    assert (outcome["exit_code"], outcome["code"]) == (0, "")
    assert lines == []


class LoggedPlatform(AgentPlatform):
    """A platform whose agent writes its log to one file."""

    def __init__(self, path):
        self._path = path

    def agent_log_path(self):
        return self._path


class FileLogRunner(ModuleRunner):
    """A module whose log is a list it was handed."""

    name = "samba"

    def __init__(self, lines, **kwargs):
        super().__init__(**kwargs)
        self._lines = lines

    def journal_text(self, lines):
        return list(self._lines)


def test_the_journal_verb_sends_the_runner_s_own_log_capped_at_the_newest():
    runner = FileLogRunner([f"line {n}" for n in range(5)], platform=None)
    sent: list = []

    outcome = runner.command("journal", {"lines": 2}, sent.append)

    assert sent == ["line 3", "line 4"]
    assert outcome == {"exit_code": 0, "code": "", "params": {}, "output": ""}


def test_the_journal_verb_masks_every_token_it_would_show():
    runner = FileLogRunner(
        [
            "lab: Web UI available at http://0.0.0.0:8000?tkn=zZ2Z4CWHAnCH_qiBdPeGKRIh",
            "lab: zZ2Z4CWHAnCH_qiBdPeGKRIh_NoaXewv",
        ],
        platform=None,
    )
    sent: list = []

    runner.command("journal", {"lines": 10}, sent.append)

    assert sent == [
        "lab: Web UI available at http://0.0.0.0:8000?tkn=***",
        "lab: ***",
    ]


def test_a_journal_of_200_lines_and_61_kb_goes_up_whole_and_closes_small():
    lines = [f"\x1b[2m{n:03d}\x1b[0m codeg::server " + "x" * 290 for n in range(200)]
    runner = FileLogRunner(lines, platform=None)
    sent: list = []

    outcome = runner.command("journal", {"lines": 200}, sent.append)

    assert sum(len(line) + 1 for line in lines) > 61_000
    assert sent == lines
    assert outcome["output"] == ""


def test_the_default_log_is_the_units_journal(monkeypatch):
    calls = []

    def units_journal(units, lines):
        calls.append((units, lines))
        return ["boot"]

    monkeypatch.setattr(base_module, "units_journal", units_journal)

    assert ModuleRunner(platform=None).journal_text(50) == ["boot"]
    assert calls == [([], 50)]


def test_the_agent_s_own_lines_are_the_ones_naming_the_module(tmp_path):
    log = tmp_path / "agent.log"
    log.write_text(
        "10:00 samba: created share media\n10:01 vscode: unchanged\n",
        encoding="utf-8",
    )
    runner = PickyRunner(platform=LoggedPlatform(str(log)))

    assert runner._agent_log_lines(10) == ["10:00 samba: created share media"]
    assert PickyRunner(platform=LoggedPlatform(""))._agent_log_lines(10) == []


def test_the_agent_s_lines_leave_out_what_the_module_s_task_wrote(tmp_path):
    log = tmp_path / "agent.log"
    log.write_text(
        "10:00 samba task: step 1/2: configure\n"
        "10:01 samba: created share media\n"
        "10:02 samba task: share_name_taken name=media\n"
        "10:03 samba task: step 2/2: start\n",
        encoding="utf-8",
    )
    (tmp_path / "agent.log.1").write_text(
        "09:00 samba task: step 1/1: verify\n", encoding="utf-8"
    )
    runner = PickyRunner(platform=LoggedPlatform(str(log)))

    assert runner._agent_log_lines(10) == ["10:01 samba: created share media"]
    assert runner._with_agent_lines([], 10) == ["10:01 samba: created share media"]


def test_the_agent_s_lines_leave_out_what_every_module_s_task_wrote(tmp_path):
    """Ayakaleaf's task names Containers' module; the line is not Containers'."""
    log = tmp_path / "agent.log"
    log.write_text(
        "2026-10-30 20:07:35,037 ayakaleaf task: step 1/6: wait_module samba\n"
        "10:00 ai_tools task: samba waits\n"
        "10:01 samba: the scheduled task: kept\n",
        encoding="utf-8",
    )
    runner = PickyRunner(platform=LoggedPlatform(str(log)))

    assert runner._agent_log_lines(10) == ["10:01 samba: the scheduled task: kept"]


def test_the_agent_s_lines_read_the_rotated_file_first(tmp_path):
    log = tmp_path / "agent.log"
    (tmp_path / "agent.log.1").write_text("09:00 samba: created\n", encoding="utf-8")
    log.write_text("10:00 samba: unchanged\n10:01 vscode: running\n", encoding="utf-8")
    runner = PickyRunner(platform=LoggedPlatform(str(log)))

    assert runner._agent_log_lines(10) == [
        "09:00 samba: created",
        "10:00 samba: unchanged",
    ]
    assert runner._agent_log_lines(1) == ["10:00 samba: unchanged"]


def test_the_agent_s_lines_take_half_beside_the_module_s_own(tmp_path):
    log = tmp_path / "agent.log"
    log.write_text(
        "".join(f"10:0{n} samba: step {n}\n" for n in range(6)), encoding="utf-8"
    )
    runner = PickyRunner(platform=LoggedPlatform(str(log)))
    own = [f"event {n}" for n in range(6)]

    assert runner._with_agent_lines(own, 4) == [
        "event 4",
        "event 5",
        "10:04 samba: step 4",
        "10:05 samba: step 5",
    ]
    assert runner._with_agent_lines([], 3) == [
        "10:03 samba: step 3",
        "10:04 samba: step 4",
        "10:05 samba: step 5",
    ]


def test_a_source_that_cannot_be_read_is_warned_of_once():
    lines: list = []
    runner = picky_runner(lines)

    def refuse():
        raise OSError("gone")

    assert runner._read_source("C:\\logs\\ann.log", refuse) == []
    assert runner._read_source("C:\\logs\\ann.log", refuse) == []
    assert lines == ["samba: cannot read the log source C:\\logs\\ann.log: gone"]
    assert runner._read_source("C:\\logs\\ann.log", lambda: ["back"]) == ["back"]
    runner._read_source("C:\\logs\\ann.log", refuse)
    assert len(lines) == 2


def test_a_module_with_no_forwarder_has_no_forwarder_port():
    assert picky_runner([]).forwarder_ports() == ()


class ComponentPlatform(AgentPlatform):
    os_name = "linux"

    def __init__(self, root):
        self.root = root

    def agent_var_dir(self):
        return self.root


class PackageRunner(ModuleRunner):
    """A module whose desktop component is an msi beside an archive and a program."""

    runner = "editor"
    name = "editor"

    def __init__(self, root):
        super().__init__(platform=ComponentPlatform(root), log=lambda line: None)
        self.uninstalled: list = []

    def uninstall_package(self, recipe, artifact):
        self.uninstalled.append(artifact["name"])

    def binary_path(self, recipe, artifact):
        return f"{self.module_dir}/editor-ui"


def test_a_component_s_removal_takes_its_files_and_leaves_the_others(tmp_path):
    runner = PackageRunner(str(tmp_path))
    for directory in ("web", "desktop", "installer"):
        (tmp_path / "editor" / directory).mkdir(parents=True)
    (tmp_path / "editor" / "editor-ui").write_bytes(b"\x7fELF")
    recipe = {
        "params": {
            "artifacts": [
                {
                    "name": "web",
                    "kind": "tar_gz",
                    "directory": "web",
                    "component": "web",
                },
                {
                    "name": "app",
                    "kind": "zip",
                    "directory": "desktop",
                    "component": "desktop",
                },
                {
                    "name": "setup",
                    "kind": "msi",
                    "directory": "installer",
                    "component": "desktop",
                },
                {"name": "ui", "kind": "binary", "component": "desktop"},
            ]
        }
    }

    runner.remove_component(recipe, "desktop")

    assert runner.uninstalled == ["setup"]
    assert sorted(os.listdir(tmp_path / "editor")) == ["web"]
