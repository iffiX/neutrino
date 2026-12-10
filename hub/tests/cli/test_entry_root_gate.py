"""Which nhub commands demand root, the refusal, and what the entry hides."""

import io
import os
import sys
import types
import warnings

import neutrino_hub.cli.entry as entry
import neutrino_hub.utils.constants as constants


def test_an_unprivileged_apply_is_refused_with_the_command(monkeypatch, capsys):
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    monkeypatch.setattr(constants, "is_dev_root_set", lambda: False)
    monkeypatch.setattr(entry.sys, "argv", ["nhub", "apply"])

    assert entry.main() == 2
    output = capsys.readouterr().err
    assert "sudo nhub apply" in output


def test_scan_secrets_is_never_gated(monkeypatch):
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    assert "scan-secrets" in entry.COMMANDS


def test_run_is_never_gated(monkeypatch, capsys):
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    monkeypatch.setattr(constants, "is_dev_root_set", lambda: False)
    monkeypatch.setattr(entry.sys, "argv", ["nhub", "run"])
    module = types.ModuleType("fake_run")
    module.main = lambda: 0
    monkeypatch.setitem(sys.modules, "fake_run", module)
    monkeypatch.setitem(entry.COMMANDS, "run", ("fake_run", "run"))

    assert entry.main() == 0
    assert "sudo nhub" not in capsys.readouterr().err


def test_windows_asks_for_an_administrator_powershell(monkeypatch, capsys):
    from neutrino_hub.platforms import windows

    monkeypatch.setattr(entry.sys, "platform", "win32")
    monkeypatch.setattr(windows.WindowsHubPlatform, "is_elevated", lambda self: False)
    monkeypatch.setattr(constants, "is_dev_root_set", lambda: False)
    monkeypatch.setattr(entry.sys, "argv", ["nhub", "setup"])

    assert entry.main() == 2
    output = capsys.readouterr().err
    assert "needs an administrator" in output
    assert "administrator PowerShell" in output
    assert "sudo" not in output


def test_status_is_never_gated(monkeypatch, capsys):
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    monkeypatch.setattr(constants, "is_dev_root_set", lambda: False)
    monkeypatch.setattr(entry.sys, "argv", ["nhub", "status"])
    module = types.ModuleType("fake_status")
    module.main = lambda: 0
    monkeypatch.setitem(sys.modules, "fake_status", module)
    monkeypatch.setitem(entry.COMMANDS, "status", ("fake_status", "status"))

    assert entry.main() == 0


def test_windows_writes_utf8_and_replaces_what_cannot_be(monkeypatch):
    streams = [
        io.TextIOWrapper(io.BytesIO(), encoding="cp1252"),
        io.TextIOWrapper(io.BytesIO(), encoding="cp1252"),
    ]
    monkeypatch.setattr(entry.sys, "platform", "win32")
    monkeypatch.setattr(entry.sys, "stdout", streams[0])
    monkeypatch.setattr(entry.sys, "stderr", streams[1])
    monkeypatch.setattr(entry.sys, "argv", ["nhub"])

    entry.main()

    assert [stream.encoding for stream in streams] == ["utf-8", "utf-8"]
    assert [stream.errors for stream in streams] == ["replace", "replace"]


def test_other_systems_keep_their_streams(monkeypatch):
    stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(entry.sys, "platform", "linux")
    monkeypatch.setattr(entry.sys, "stdout", stream)
    monkeypatch.setattr(entry.sys, "argv", ["nhub"])

    entry.main()

    assert stream.encoding == "cp1252"


def test_the_dsa_warning_of_asyncssh_is_not_shown(monkeypatch):
    monkeypatch.setattr(entry.sys, "argv", ["nhub"])
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        entry.main()
        warnings.warn_explicit(
            "DSA is deprecated and support will be removed in a future release.",
            UserWarning,
            "misc.py",
            32,
            module="asyncssh.crypto.misc",
        )
        warnings.warn_explicit(
            "DSA is deprecated", UserWarning, "other.py", 1, module="other"
        )

    assert [str(warning.message) for warning in caught] == ["DSA is deprecated"]
