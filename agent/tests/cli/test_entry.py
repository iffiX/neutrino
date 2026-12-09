"""``nagent`` entry: the verb set, and the root gate over all of it.

Everything the agent does is root's to do, and the control socket every
verb asks through is root's to open, so the gate covers every command but
``--version``.
"""

import io

import pytest

import neutrino_agent.cli.entry as entry
from neutrino_agent import AGENT_VERSION


def test_the_gate_covers_every_verb():
    assert sorted(entry.ROOT_COMMANDS) == [
        "join",
        "leave",
        "run",
        "service",
        "start",
        "status",
        "stop",
        "sync",
    ]


@pytest.mark.parametrize(
    "argv, reason",
    [
        (["nagent", "status"], "it asks the agent over its root-only control socket"),
        (["nagent", "join", "neutrino://enroll/x"], "it writes the binding"),
        (["nagent", "leave"], "it removes the binding"),
        (["nagent", "run"], "the agent manages this machine"),
        (["nagent", "sync"], "it asks the agent over its root-only control socket"),
    ],
)
def test_an_unprivileged_caller_is_refused_with_the_command(
    monkeypatch, capsys, argv, reason
):
    monkeypatch.setattr(entry.os, "geteuid", lambda: 1000)
    monkeypatch.setattr(entry.sys, "argv", argv)

    assert entry.main() == 2

    err = capsys.readouterr().err
    assert f"nagent {argv[1]} needs root" in err
    assert reason in err
    assert f"sudo nagent {' '.join(argv[1:])}" in err


def test_on_windows_an_unelevated_caller_is_told_to_open_an_administrator_terminal(
    monkeypatch, capsys
):
    from neutrino_agent.platforms.windows import WindowsPlatform

    monkeypatch.delattr(entry.os, "geteuid")
    monkeypatch.setattr(WindowsPlatform, "is_elevated", lambda self: False)
    monkeypatch.setattr(entry.sys, "argv", ["nagent", "join", "neutrino://enroll/x"])

    assert entry.main() == 2

    err = capsys.readouterr().err
    assert "nagent join needs an administrator" in err
    assert "terminal opened as administrator" in err
    assert "sudo" not in err


def test_service_run_reaches_the_service_command(monkeypatch):
    called = []
    monkeypatch.setattr(entry.os, "geteuid", lambda: 0)
    monkeypatch.setattr(entry.sys, "argv", ["nagent", "service", "run"])
    monkeypatch.setattr(entry.service, "main_run", lambda: called.append("run") or 0)

    assert entry.main() == 0
    assert called == ["run"]


@pytest.mark.parametrize("argv, is_forced", [(["--yes"], True), ([], False)])
def test_service_uninstall_reaches_the_service_command(monkeypatch, argv, is_forced):
    called = []
    monkeypatch.setattr(entry.os, "geteuid", lambda: 0)
    monkeypatch.setattr(entry.sys, "argv", ["nagent", "service", "uninstall", *argv])
    monkeypatch.setattr(
        entry.service,
        "main_uninstall",
        lambda *, is_forced: called.append(is_forced) or 0,
    )

    assert entry.main() == 0
    assert called == [is_forced]


def test_service_uninstall_is_roots_alone(monkeypatch, capsys):
    monkeypatch.setattr(entry.os, "geteuid", lambda: 1000)
    monkeypatch.setattr(entry.sys, "argv", ["nagent", "service", "uninstall"])

    assert entry.main() == 2
    assert "sudo nagent service uninstall" in capsys.readouterr().err


def test_the_version_answers_any_account(monkeypatch, capsys):
    monkeypatch.setattr(entry.os, "geteuid", lambda: 1000)
    monkeypatch.setattr(entry.sys, "argv", ["nagent", "--version"])

    with pytest.raises(SystemExit) as done:
        entry.main()

    assert done.value.code == 0
    assert capsys.readouterr().out.strip() == AGENT_VERSION


def test_no_command_prints_the_help(monkeypatch, capsys):
    monkeypatch.setattr(entry.sys, "argv", ["nagent"])

    assert entry.main() == 2
    assert "usage: nagent" in capsys.readouterr().out


def test_sync_reaches_its_own_command(monkeypatch):
    monkeypatch.setattr(entry.os, "geteuid", lambda: 0)
    monkeypatch.setattr(entry.sys, "argv", ["nagent", "sync"])
    monkeypatch.setattr(entry.sync, "main", lambda: 0)

    assert entry.main() == 0


def test_the_verbs_that_were_pruned_are_gone(monkeypatch, capsys):
    for verb in ("gui", "module", "operation", "connect", "disconnect", "rdp"):
        monkeypatch.setattr(entry.sys, "argv", ["nagent", verb])

        with pytest.raises(SystemExit) as refused:
            entry.main()

        assert refused.value.code == 2
        assert "invalid choice" in capsys.readouterr().err


def test_output_to_a_file_is_utf8_whatever_the_code_page(monkeypatch):
    written = {name: io.BytesIO() for name in ("stdout", "stderr")}
    for name, raw in written.items():
        stream = io.TextIOWrapper(raw, encoding="cp1252", write_through=True)
        monkeypatch.setattr(entry.sys, name, stream)

    entry.write_utf8()
    entry.sys.stdout.write("ai_tools: lab switched back: codex → default\n")
    entry.sys.stderr.write("bad \udc80 half\n")

    assert written["stdout"].getvalue() == (
        "ai_tools: lab switched back: codex → default\n".encode("utf-8")
    )
    assert written["stderr"].getvalue() == b"bad ? half\n"


def test_no_output_stream_is_left_as_it_is(monkeypatch):
    monkeypatch.setattr(entry.sys, "stdout", None)
    monkeypatch.setattr(entry.sys, "stderr", None)

    entry.write_utf8()
