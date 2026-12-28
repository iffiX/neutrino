"""The CLI's word tables, held to the codes the agent's own source emits.

Every typed code the agent can answer with must have a wording on the
terminal surface, so a new code cannot go silent. The source is scanned for
the shape codes are emitted in, and the codes that travel some other way are
named here.
"""

import re
from pathlib import Path

import pytest

from neutrino_agent.cli import status as status_cli
from neutrino_agent.cli import wording
from neutrino_agent.modules.remote_desktop.rdp.constants import (
    RDP_ATTENTION_NOBODY_SEATED,
    RDP_ATTENTION_SCREEN_NOT_ALLOWED,
    RDP_STATE_NOT_SHARED,
    RDP_STATE_SHARING,
    RDP_STATE_STARTING,
)

SOURCE_DIR = Path(wording.__file__).resolve().parent.parent
CODE_PATTERN = re.compile(r'"code": "([a-z0-9_]+)"')

# The codes that reach a surface without riding a ``{"code": ...}`` literal:
# the engine names a package operation's failure by its transient, the
# commands build their refusals by name, the package stream names its own,
# enrollment refuses a link made for another role, a stream's channel sends a
# close too large for a record by name, and the share says what a peer would
# wait on as a bare token.
UNSTRUCTURED_CODES = (
    "result_too_large",
    "link_not_for_agent",
    "no_platform_build",
    "unsupported_platform",
    "install_failed",
    "uninstall_failed",
    "verify_failed",
    "session_unknown",
    "state_not_settled",
    "agent_internal",
    "kill_failed",
    "process_missing",
    "product_unknown",
    "account_logon_refused",
    "package_digest_mismatch",
    "write_failed",
    "hub_unreachable",
    RDP_ATTENTION_NOBODY_SEATED,
    RDP_ATTENTION_SCREEN_NOT_ALLOWED,
)

# What a module runner refuses with, raised by name rather than emitted as
# a literal, what the engine records against a built-in row, and what a
# task's wait names.
MODULE_CODES = (
    "download_failed",
    "module_not_orderable",
    "install_unconfirmed",
    "uninstall_unconfirmed",
    "runner_unknown",
    "method_unknown",
    "waiting_for_lock",
    "waiting_for_package_manager",
    "waiting_for_module",
    "waiting_for_check",
    "module_needed",
    "package_manager_busy",
    "rdp_takeover_failed",
    "rdp_restore_failed",
    "verb_unknown",
    "samba_missing",
    "samba_config_rejected",
    "share_name_invalid",
    "share_name_reserved",
    "share_name_duplicate",
    "share_path_relative",
    "share_user_unknown",
    "user_name_invalid",
    "user_name_duplicate",
    "user_unknown",
    "share_name_taken",
    "user_name_taken",
    "user_create_failed",
    "gitea_git_missing",
    "user_record_unusable",
    "account_invalid",
    "account_duplicate",
    "account_unknown",
    "account_no_login",
    "account_no_profile",
    "terminal_account_missing",
    "account_not_enabled",
    "shell_program_unusable",
    "config_invalid",
    "op_unknown",
    "token_missing",
    "credential_missing",
    "credential_invalid",
    "command_failed",
    "port_reserved",
    "root_url_invalid",
    "secrets_missing",
    "username_invalid",
    "admin_exists",
    "admin_unknown",
    "container_name_invalid",
    "container_name_duplicate",
    "container_unknown",
    "image_invalid",
    "port_mapping_invalid",
    "service_invalid",
    "service_protocol_none",
    "volume_invalid",
    "environment_invalid",
    "command_invalid",
    "mirror_invalid",
    "volume_not_shared",
    "udp_not_forwarded",
    "reboot_required",
    "windows_feature_failed",
    "podman_install_failed",
    "machine_account_missing",
    "machine_cpus_invalid",
    "machine_memory_invalid",
    "machine_disk_shrink",
    "machine_disk_invalid",
    "machine_image_missing",
    "machine_init_failed",
    "machine_set_failed",
    "machine_unreachable",
    "containers_not_applied",
    "image_pull_failed",
    "container_start_failed",
)

# What the self-update raises, worded by the surface that shows last_error.
UPDATE_CODES = (
    "agent_package_digest_mismatch",
    "agent_update_launch_failed",
)


def emitted_codes() -> set:
    """Every code the agent's own source emits in the structured shape."""
    found = set()
    for path in sorted(SOURCE_DIR.rglob("*.py")):
        found |= set(CODE_PATTERN.findall(path.read_text(encoding="utf-8")))
    return found


def is_worded(code: str) -> bool:
    """Whether either terminal surface has words for one code."""
    if wording.word_code(code, {}) not in ("", code):
        return True
    return status_cli.word_error({"code": code, "params": {}}) not in ("", code)


def test_the_scan_finds_the_codes_it_is_meant_to():
    # A scan that matched nothing would pass the completeness test silently.
    found = emitted_codes()

    assert "apply_failed" in found
    assert "hub_unreachable" in found
    assert len(found) > 10


@pytest.mark.parametrize("code", sorted(emitted_codes()))
def test_every_code_the_agent_emits_is_worded(code):
    assert is_worded(code), f"code {code} has no CLI wording"


@pytest.mark.parametrize("code", UNSTRUCTURED_CODES + UPDATE_CODES + MODULE_CODES)
def test_every_code_that_travels_another_way_is_worded(code):
    assert is_worded(code), f"code {code} has no CLI wording"


def test_the_state_table_is_the_shares_own_tokens():
    assert set(wording.CLI_STATE_WORDS) == {
        RDP_STATE_NOT_SHARED,
        RDP_STATE_SHARING,
        RDP_STATE_STARTING,
        "unknown",
    }


# What the hub can answer at the door, or close a stream with, and what the
# channel itself reports; none rides a literal in the agent's own source.
CHANNEL_CODES = (
    "protocol_too_old",
    "protocol_too_new",
    "channel_refused",
    "binding_unknown",
    "replaced",
    "ticket_spent",
    "role_mismatch",
    "kind_unknown",
    "verb_unknown",
    "hub_untrusted",
    "hub_unreachable",
)


@pytest.mark.parametrize("code", CHANNEL_CODES)
def test_every_channel_code_is_worded(code):
    assert is_worded(code), f"code {code} has no CLI wording"


def test_the_protocol_words_name_both_numbers():
    assert wording.word_code("protocol_too_new", {"peer": 2, "hub": 1, "min": 1}) == (
        "this agent speaks protocol 2; the hub speaks 1, so update the hub first"
    )
    assert wording.word_code("protocol_too_old", {"peer": 1, "hub": 3, "min": 2}) == (
        "this agent speaks protocol 1; the hub accepts 2 and up, "
        "so update this agent"
    )


def test_the_codes_that_left_with_the_old_wire_are_gone():
    for code in (
        "self_unbound",
        "agent_wire_stale",
        "agent_newer_than_hub",
        "unknown_action",
        "unsupported_action",
        "order_failed",
        "no_download_named",
        "module_digest_mismatch",
        "agent_update_fetch_failed",
        "unknown_kind",
        "cc_switch_download_failed",
        "cloudcli_node_download_failed",
        "code_server_download_failed",
        "codeg_download_failed",
    ):
        assert not is_worded(code)


def removed_codes() -> list:
    """The codes protocol.md's version tables mark removed."""
    page = SOURCE_DIR.parents[1] / "skills/core-code-author/design/protocol.md"
    codes = []
    for line in page.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[-1] == "removed":
            codes += re.findall(r"`([a-z0-9_]+)`", cells[0])
    return codes


def test_the_scan_finds_the_removed_codes():
    assert "port_invalid" in removed_codes()


@pytest.mark.parametrize("code", removed_codes())
def test_no_code_protocol_md_removes_is_raised_or_worded(code):
    for path in sorted(SOURCE_DIR.rglob("*.py")):
        assert f'"{code}"' not in path.read_text(encoding="utf-8"), path


def test_a_failed_download_names_each_source_and_why():
    params = {
        "file": "code-server-4.140.0-linux-amd64.tar.gz",
        "sources": [
            {"source": "https://github.com", "reason": "timeout", "detail": ""},
            {"source": "https://mirrors.example", "reason": "http_404", "detail": ""},
        ],
    }

    assert wording.word_code("download_failed", params) == (
        "no source served code-server-4.140.0-linux-amd64.tar.gz: "
        "https://github.com (timeout), https://mirrors.example (http_404)"
    )
    assert wording.word_code("download_failed", {"file": "x", "sources": []}) == (
        "no source served x: none"
    )


def test_a_code_outside_the_table_prints_as_itself():
    assert wording.word_code("some_future_code", {}) == "some_future_code"


def test_a_state_outside_the_table_reads_as_unknown():
    assert wording.word_state("some_future_state") == wording.CLI_STATE_WORDS["unknown"]


def test_a_codes_params_fill_its_wording():
    assert wording.word_code(
        "rdp_takeover_failed", {"step": "stop", "detail": "busy"}
    ) == ("RustDesk could not be taken over (stop): busy")
    assert wording.word_code("module_missing", {}) == "install the  module first"


# --- a password the person gives, never the command line ---


class _Piped:
    """A stdin that is a pipe: one line, no terminal."""

    def __init__(self, text: str):
        self.text = text

    def isatty(self) -> bool:
        return False

    def readline(self) -> str:
        return self.text


class _Terminal:
    def isatty(self) -> bool:
        return True

    def readline(self) -> str:
        raise AssertionError("a terminal is asked without echo, never read")


def test_a_piped_secret_is_one_line_of_stdin(monkeypatch):
    """A script has a pipe and nothing else."""
    monkeypatch.setattr(wording.sys, "stdin", _Piped("hunter2\r\n"))
    monkeypatch.setattr(wording.getpass, "getpass", lambda prompt: "never")

    assert wording.ask_secret("Access password: ") == "hunter2"


def test_a_terminal_is_asked_without_echo(monkeypatch):
    prompts = []
    monkeypatch.setattr(wording.sys, "stdin", _Terminal())
    monkeypatch.setattr(
        wording.getpass, "getpass", lambda prompt: prompts.append(prompt) or "typed"
    )

    assert wording.ask_secret("Access password: ") == "typed"
    assert prompts == ["Access password: "]


def test_an_action_waits_longer_than_a_read(monkeypatch):
    """Sharing the desktop takes longer than the five seconds a read gets;
    the CLI would otherwise drop the socket and call a working share
    'not running'."""
    from neutrino_agent.constants import (
        AGENT_CONTROL_ACTION_TIMEOUT_S,
        AGENT_CONTROL_REQUEST_TIMEOUT_S,
    )

    seen = []

    def fake_request(*, socket_path, method, path, body=None, timeout_s):
        seen.append((method, path, timeout_s))
        return 200, {}

    monkeypatch.setattr(wording.client, "request", fake_request)
    monkeypatch.setattr(
        wording,
        "detect_platform",
        lambda: type("P", (), {"control_socket_path": lambda self: "/s"})(),
    )

    wording.act("/api/rdp/start", {"user": "a"})
    wording.request("GET", "/api/state")

    assert seen[0] == ("POST", "/api/rdp/start", AGENT_CONTROL_ACTION_TIMEOUT_S)
    assert seen[1] == ("GET", "/api/state", AGENT_CONTROL_REQUEST_TIMEOUT_S)
    assert AGENT_CONTROL_ACTION_TIMEOUT_S > AGENT_CONTROL_REQUEST_TIMEOUT_S


@pytest.mark.parametrize(
    "hint",
    ["sudo systemctl enable --now a", "sc start a", "sudo launchctl bootstrap a"],
)
def test_an_agent_not_answering_names_this_systems_start_command(
    monkeypatch, capsys, hint
):
    class Platform:
        def control_socket_path(self):
            return "/gone"

        def agent_service_start_hint(self):
            return hint

    def refused(**kwargs):
        raise OSError("nothing answers")

    monkeypatch.setattr(wording, "detect_platform", lambda: Platform())
    monkeypatch.setattr(wording.client, "request", refused)

    assert wording.request("GET", "/x") is None
    assert hint in capsys.readouterr().err


def test_module_needed_names_both_presses_since_nagent_holds_no_row():
    words = wording.word_code(
        "module_needed", {"module": "Containers", "state": "failed"}
    )

    assert words == (
        "this module needs Containers running, and Containers is failed; press "
        "Install on a module not yet installed, or Start on an installed one, "
        "to try both again"
    )
