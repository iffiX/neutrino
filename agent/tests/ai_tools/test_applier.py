"""The state's ``ai_tools`` section, made true account by account.

What these pin: every account the section names is switched as itself,
with the section's endpoint and key and its own models, and reported
switched; nothing
runs when the records already carry the settings, and a state applied once
is not applied again; an account the section no longer names, and every
account when it is off, is switched back and its records removed; an
account the machine lacks is ``account_unknown``, one it has with no profile
``account_no_profile``; on Windows an account with
no login is ``credential_missing`` and the login it was switched with is
kept, root's own, for the switch back; a refusing account does not stop the
next; the report while the section's steps run keeps the last result of
each account whose step has not run; the report before any state is the
accounts whose records stand, and after a start an account whose first
switch runs has no line until its step ends; and
the switch back before the agent goes takes every account. cc-switch is
fetched from the hub by the artifact the section names when no copy is
there or its version is not the section's, and a copy of that version is
not fetched again; a fetch the hub refuses fails every account with the
hub's ``download_failed`` and nothing run, and the same state is tried
again; bytes that are not the artifact's are ``package_digest_mismatch``,
an archive that does not unpack ``download_failed``, and a section naming
no artifact ``no_platform_build``; an unreachable hub is
``hub_unreachable``; once the binding is gone no switch is made. Once a
switch back puts Qoder CLI's file back, by its row turned off or the
account's whole switch back, the module writes its settings into it again,
and a write that fails leaves the switch back as it is.
"""

import io
import json
import os
import stat
import tarfile

import pytest

from neutrino_agent.ai_tools.applier import AiToolsApplier
from neutrino_agent.exceptions import ModuleApplyError
from tests.ai_tools.fake_platform import FakeAccountPlatform

HUB = "http://192.168.10.1:8317"
KEY = "device-key"  # scan: allow
CONFIGS = {"claude": {"default": "m1"}, "codex": {"model": "m2"}, "gemini": {}}


def section(*accounts, **extra):
    return {
        "is_enabled": True,
        "base_url": HUB,
        "api_key": KEY,
        "accounts": [
            {
                "account": name,
                "password": extra.get("password", ""),
                "tool_configs": extra.get("configs", {}).get(name, CONFIGS),
            }
            for name in accounts
        ],
    }


@pytest.fixture
def binary(tmp_path):
    """A copy of cc-switch already fetched, under each system's name."""
    directory = tmp_path / "state" / "ai_tools" / "bin"
    directory.mkdir(parents=True)
    for name in ("cc-switch-headless", "cc-switch-headless.exe"):
        (directory / name).write_text("")
    return str(directory / "cc-switch-headless")


def make(tmp_path, binary=None, **platform_extra):
    platform = FakeAccountPlatform(root=str(tmp_path / "state"), **platform_extra)
    applier = AiToolsApplier(platform=platform, log=lambda line: None)
    return applier, platform


def states(applier):
    return {
        entry["account"]: (entry["state"], entry["code"])
        for entry in applier.report()["accounts"]
    }


def test_each_named_account_is_switched_as_itself(tmp_path, binary):
    applier, platform = make(
        tmp_path, binary, homes={"ann": "/home/ann", "bob": "/home/bob"}
    )

    applier.apply(section("ann", "bob"), "h1")

    assert states(applier) == {"ann": ("switched", ""), "bob": ("switched", "")}
    assert {account for account, _password, _argv in platform.runs} == {"ann", "bob"}
    assert all(
        argv[0] == binary
        or argv[0] in ("cat", "test", "sh", "rm", "mkdir", "rmdir", "ls", "chmod")
        for _a, _p, argv in platform.runs
    )
    added = platform.store("ann").added["claude"]
    assert "--base-url=" + HUB in added and "--api-key=" + KEY in added
    record_dir = tmp_path / "state" / "ai_tools" / "ann"
    assert sorted(os.listdir(record_dir)) == [
        "claude.json",
        "codex.json",
        "gemini.json",
    ]
    assert stat.S_IMODE(os.stat(record_dir).st_mode) == 0o700
    assert not [path for path in platform.files if path.endswith("/payload")]


def test_each_account_is_switched_with_its_own_models(tmp_path, binary):
    applier, platform = make(
        tmp_path, binary, homes={"ann": "/home/ann", "bob": "/home/bob"}
    )
    bobs = {"claude": {"default": "m9"}, "codex": {}, "gemini": {}}

    applier.apply(section("ann", "bob", configs={"bob": bobs}), "h1")

    assert "--model=m1" in platform.store("ann").added["claude"]
    assert "--model=m9" in platform.store("bob").added["claude"]


def test_each_account_s_tools_get_the_section_s_lengths(tmp_path, binary):
    applier, platform = make(tmp_path, binary)
    lengths = {"m1": {"context_length": 16384}, "m2": {"context_length": 272000}}
    configs = {"claude": {"default": "m1"}, "codex": {"model": "m2"}, "gemini": {}}

    applier.apply(
        {**section("ann", configs={"ann": configs}), "context_lengths": lengths}, "h1"
    )

    assert states(applier) == {"ann": ("switched", "")}
    toml = platform.files["/home/ann/.codex/config.toml"]
    assert "model_context_window = 272000\n" in toml
    settings = json.loads(platform.files["/home/ann/.claude/settings.json"])
    assert settings["env"]["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] == "16384"


def test_nothing_runs_when_nothing_changed_and_a_state_is_applied_once(
    tmp_path, binary
):
    applier, platform = make(tmp_path, binary)
    applier.apply(section("ann"), "h1")
    platform.runs.clear()

    applier.apply(section("ann"), "h1")
    applier.apply(section("ann"), "h2")

    assert platform.runs == []
    assert states(applier) == {"ann": ("switched", "")}


def test_an_account_whose_step_has_not_run_keeps_its_last_result(tmp_path, binary):
    applier, platform = make(
        tmp_path, binary, homes={"ann": "/home/ann", "bob": "/home/bob"}
    )
    applier.apply(section("ann", "bob"), "h1")
    retried = section("ann", "bob")
    retried["retry_mark"] = "a1b2"
    first, second = applier.steps(retried)

    first.run(None)
    between = states(applier)
    second.run(None)

    assert [step.params for step in (first, second)] == [
        {"account": "ann"},
        {"account": "bob"},
    ]
    assert between == {"ann": ("switched", ""), "bob": ("switched", "")}
    assert states(applier) == between


def test_an_account_no_longer_named_is_switched_back(tmp_path, binary):
    applier, platform = make(
        tmp_path, binary, homes={"ann": "/home/ann", "bob": "/home/bob"}
    )
    applier.apply(section("ann", "bob"), "h1")
    platform.runs.clear()

    applier.apply(section("ann"), "h2")

    assert states(applier) == {"ann": ("switched", ""), "bob": ("switched_back", "")}
    assert not (tmp_path / "state" / "ai_tools" / "bob").exists()
    deleted = [
        (account, argv[2])
        for account, _password, argv in platform.runs
        if argv[3:] == ["provider", "delete", "neutrino", "--yes"]
    ]
    assert deleted == [("bob", "claude"), ("bob", "codex"), ("bob", "gemini")]


def test_the_section_off_switches_every_account_back(tmp_path, binary):
    applier, platform = make(tmp_path, binary)
    applier.apply(section("ann"), "h1")

    applier.apply({"is_enabled": False}, "h2")

    assert states(applier) == {"ann": ("switched_back", "")}
    assert platform.store("ann").current["claude"] == "default"
    assert "neutrino" not in platform.store("ann").providers["claude"]
    assert applier.switched_accounts() == []


def test_no_section_leaves_everything_as_it_is(tmp_path, binary):
    applier, platform = make(tmp_path, binary)
    applier.apply(section("ann"), "h1")
    platform.runs.clear()

    applier.apply(None, "h2")

    assert platform.runs == []


def test_an_account_the_machine_lacks_is_account_unknown_and_the_next_still_switches(
    tmp_path, binary
):
    applier, _platform = make(tmp_path, binary)

    applier.apply(section("ghost", "ann"), "h1")

    assert states(applier) == {
        "ghost": ("failed", "account_unknown"),
        "ann": ("switched", ""),
    }


def test_an_account_with_no_profile_is_account_no_profile_and_the_next_still_switches(
    tmp_path, binary
):
    applier, _platform = make(tmp_path, binary, no_profile=("fresh",))

    applier.apply(section("fresh", "ann"), "h1")

    assert states(applier) == {
        "fresh": ("failed", "account_no_profile"),
        "ann": ("switched", ""),
    }
    assert applier.report()["accounts"][0]["params"] == {"account": "fresh"}


def test_an_account_lookup_that_cannot_run_is_switch_failed_and_the_next_still_switches(
    tmp_path, binary
):
    applier, _platform = make(tmp_path, binary, no_profile=OSError("no registry"))

    applier.apply(section("fresh", "ann"), "h1")

    assert states(applier) == {
        "fresh": ("failed", "switch_failed"),
        "ann": ("switched", ""),
    }


def test_a_refusing_account_keeps_its_tools_and_the_next_is_switched(tmp_path, binary):
    applier, platform = make(
        tmp_path, binary, homes={"ann": "/home/ann", "bob": "/home/bob"}
    )
    store = platform.store("ann")
    original = store.answer

    def refuse(session, arguments, app):
        if tuple(arguments)[:2] == ("provider", "add"):
            return 1, "", "store is locked"
        return original(session, arguments, app)

    store.answer = refuse

    applier.apply(section("ann", "bob"), "h1")

    report = {entry["account"]: entry for entry in applier.report()["accounts"]}
    assert report["ann"]["state"] == "failed"
    assert report["ann"]["has_records"] is False
    assert report["bob"]["has_records"] is True
    assert report["ann"]["code"] == "switch_failed"
    assert report["ann"]["params"] == {
        "account": "ann",
        "detail": (
            "claude: store is locked; codex: store is locked; gemini: store is locked"
        ),
    }
    assert report["bob"]["state"] == "switched"
    assert {app: store.current[app] for app in ("claude", "codex", "gemini")} == {
        "claude": "default",
        "codex": "default",
        "gemini": "default",
    }


def test_a_retry_mark_tries_a_failed_account_again_and_leaves_the_others(
    tmp_path, binary
):
    """The hub's press on the chip adds ``retry_mark`` to the section; the
    state's hash moves, the failed account runs again, a switched one not."""
    applier, platform = make(
        tmp_path, binary, homes={"ann": "/home/ann", "bob": "/home/bob"}
    )
    store = platform.store("ann")
    original = store.answer

    def refuse(session, arguments, app):
        if tuple(arguments)[:2] == ("provider", "add"):
            return 1, "", "store is locked"
        return original(session, arguments, app)

    store.answer = refuse
    applier.apply(section("ann", "bob"), "h1")
    store.answer = original
    platform.runs.clear()

    retried = section("ann", "bob")
    retried["retry_mark"] = "a1b2"
    applier.apply(retried, "h1-retry")

    assert states(applier) == {"ann": ("switched", ""), "bob": ("switched", "")}
    assert {run[0] for run in platform.runs} == {"ann"}


def test_windows_needs_the_account_s_login_and_keeps_it_for_the_switch_back(
    tmp_path, binary
):
    applier, platform = make(
        tmp_path,
        binary,
        os_name="windows",
        homes={"ann": "C:\\Users\\ann", "bob": "C:\\Users\\bob"},
    )

    applier.apply(
        {
            **section("ann"),
            "accounts": [
                {
                    "account": "ann",
                    "password": "pw-ann",  # scan: allow
                    "tool_configs": CONFIGS,
                },
                {"account": "bob", "password": "", "tool_configs": CONFIGS},
            ],
        },
        "h1",
    )

    assert states(applier) == {
        "ann": ("switched", ""),
        "bob": ("failed", "credential_missing"),
    }
    assert {password for _account, password, _argv in platform.runs} == {"pw-ann"}
    assert {argv[0] for _a, _p, argv in platform.runs} == {binary + ".exe"}
    assert platform.steps
    assert {(account, password) for account, password, *_ in platform.steps} == {
        ("ann", "pw-ann")
    }
    login = tmp_path / "state" / "ai_tools" / "ann" / "login.json"
    assert stat.S_IMODE(os.stat(login).st_mode) == 0o600

    platform.runs.clear()
    applier.apply({"is_enabled": False}, "h2")

    assert states(applier) == {"ann": ("switched_back", "")}
    assert {password for _account, password, _argv in platform.runs} == {"pw-ann"}
    assert not login.exists()


def test_each_account_s_switch_and_switch_back_run_in_one_session_with_its_login(
    tmp_path, binary
):
    applier, platform = make(
        tmp_path,
        binary,
        os_name="windows",
        homes={"ann": "C:\\Users\\ann", "bob": "C:\\Users\\bob"},
    )

    applier.apply(section("ann", "bob", password="pw"), "h1")  # scan: allow

    assert platform.sessions == [("ann", "pw"), ("bob", "pw")]  # scan: allow
    assert platform.runs and platform.runs_outside_session == []

    platform.sessions.clear()
    applier.apply({"is_enabled": False}, "h2")

    assert states(applier) == {
        "ann": ("switched_back", ""),
        "bob": ("switched_back", ""),
    }
    assert platform.sessions == [("ann", "pw"), ("bob", "pw")]  # scan: allow
    assert platform.runs_outside_session == []


def test_a_login_windows_refuses_is_credential_invalid(tmp_path, binary):
    applier, platform = make(tmp_path, binary, os_name="windows")
    platform.refusal = ModuleApplyError("credential_invalid", {"account": "ann"})

    applier.apply(section("ann", password="old"), "h1")

    (entry,) = applier.report()["accounts"]
    assert (entry["state"], entry["code"], entry["params"]) == (
        "failed",
        "credential_invalid",
        {"account": "ann"},
    )


def test_the_report_before_any_state_is_the_accounts_whose_records_stand(
    tmp_path, binary
):
    applier, platform = make(tmp_path, binary)
    applier.apply(section("ann"), "h1")

    restarted = AiToolsApplier(platform=platform, log=lambda line: None)

    assert restarted.report() == {
        "accounts": [
            {
                "account": "ann",
                "state": "switched",
                "code": "",
                "params": {},
                "has_records": True,
            }
        ]
    }


def test_after_a_start_an_account_whose_first_switch_runs_is_not_reported_switched(
    tmp_path, binary
):
    """ai_tools.md: the accounts whose records stand when a state arrives read
    switched, and an account whose step runs has no line until it ends."""
    applier, platform = make(
        tmp_path, binary, homes={"ann": "/home/ann", "bob": "/home/bob"}
    )
    applier.apply(section("ann"), "h1")
    restarted = AiToolsApplier(platform=platform, log=lambda line: None)
    seen = []
    run = platform.run_as_account

    def run_and_look(account, argv, **kwargs):
        if account == "bob":
            seen.append(states(restarted))
        return run(account, argv, **kwargs)

    platform.run_as_account = run_and_look

    restarted.apply(section("bob", "ann"), "h2")

    assert seen
    assert all(view == {"ann": ("switched", "")} for view in seen)
    assert states(restarted) == {"ann": ("switched", ""), "bob": ("switched", "")}


def test_the_switch_back_before_the_agent_goes_takes_every_account(tmp_path, binary):
    applier, platform = make(
        tmp_path, binary, homes={"ann": "/home/ann", "bob": "/home/bob"}
    )
    applier.apply(section("ann", "bob"), "h1")

    leaving = AiToolsApplier(platform=platform, log=lambda line: None)
    results = leaving.switch_back_all()

    assert [(entry["account"], entry["state"]) for entry in results] == [
        ("ann", "switched_back"),
        ("bob", "switched_back"),
    ]
    assert leaving.switched_accounts() == []


QODER_CONFIGS = {**CONFIGS, "qoder": {"model": "m1"}}


def with_module_settings(tmp_path, *, error=None):
    platform = FakeAccountPlatform(root=str(tmp_path / "state"))
    written: list = []

    def module_settings(module, account):
        written.append((module, account))
        if error is not None:
            raise error
        return ["turned the updater off"]

    lines: list = []
    applier = AiToolsApplier(
        platform=platform, log=lines.append, module_settings=module_settings
    )
    return applier, written, lines


def test_a_row_turned_off_has_qoder_cli_write_its_settings_again(tmp_path, binary):
    applier, written, lines = with_module_settings(tmp_path)
    applier.apply(section("ann", configs={"ann": QODER_CONFIGS}), "h1")
    applier.apply(
        section(
            "ann",
            configs={
                "ann": {
                    "claude": CONFIGS["claude"],
                    "gemini": {},
                    "qoder": {"model": "m1"},
                }
            },
        ),
        "h2",
    )
    assert written == []

    applier.apply(section("ann", configs={"ann": CONFIGS}), "h3")

    assert written == [("qoder_cli", "ann")]
    assert "qoder_cli: turned the updater off" in lines


def test_the_account_s_switch_back_has_qoder_cli_and_gemini_cli_write_their_settings_again(
    tmp_path, binary
):
    applier, written, _lines = with_module_settings(tmp_path)
    applier.apply(section("ann", configs={"ann": QODER_CONFIGS}), "h1")

    applier.apply({"is_enabled": False}, "h2")

    assert written == [("qoder_cli", "ann"), ("gemini_cli", "ann")]
    assert states(applier) == {"ann": ("switched_back", "")}


def test_a_settings_write_that_fails_leaves_the_switch_back_as_it_is(tmp_path, binary):
    applier, written, lines = with_module_settings(tmp_path, error=OSError("read-only"))
    applier.apply(section("ann", configs={"ann": QODER_CONFIGS}), "h1")

    applier.apply({"is_enabled": False}, "h2")

    assert written == [("qoder_cli", "ann"), ("gemini_cli", "ann")]
    assert states(applier) == {"ann": ("switched_back", "")}
    assert "ai_tools: ann: qoder_cli settings not written: read-only" in lines


CODEBUDDY_CONFIGS = {**CONFIGS, "codebuddy": {"model": "m1"}}


def with_restarts(tmp_path, *, error=None):
    platform = FakeAccountPlatform(
        root=str(tmp_path / "state"), homes={"ann": "/home/ann", "bob": "/home/bob"}
    )
    restarted: list = []

    def restart_instance(module, account):
        restarted.append((module, account))
        if error is not None:
            raise error
        return [f"the instance of {account} restarts"]

    lines: list = []
    applier = AiToolsApplier(
        platform=platform, log=lines.append, restart_instance=restart_instance
    )
    return applier, restarted, lines


def test_a_codebuddy_row_switched_on_and_off_restarts_that_account_s_instance(
    tmp_path, binary
):
    applier, restarted, lines = with_restarts(tmp_path)

    applier.apply(section("ann", "bob", configs={"ann": CODEBUDDY_CONFIGS}), "h1")

    assert restarted == [("codebuddy_code", "ann")]
    assert "codebuddy_code: the instance of ann restarts" in lines

    applier.apply(section("ann", "bob", configs={"ann": CODEBUDDY_CONFIGS}), "h2")

    assert restarted == [("codebuddy_code", "ann")]

    applier.apply(section("ann", "bob"), "h3")

    assert restarted == [("codebuddy_code", "ann"), ("codebuddy_code", "ann")]


def test_the_account_s_switch_back_restarts_its_codebuddy_instance(tmp_path, binary):
    applier, restarted, _lines = with_restarts(tmp_path)
    applier.apply(section("ann", configs={"ann": CODEBUDDY_CONFIGS}), "h1")

    applier.apply({"is_enabled": False}, "h2")

    assert restarted == [("codebuddy_code", "ann"), ("codebuddy_code", "ann")]
    assert states(applier) == {"ann": ("switched_back", "")}


def test_a_restart_that_fails_leaves_the_switch_as_it_is(tmp_path, binary):
    applier, restarted, lines = with_restarts(tmp_path, error=OSError("no systemd"))

    applier.apply(section("ann", configs={"ann": CODEBUDDY_CONFIGS}), "h1")

    assert restarted == [("codebuddy_code", "ann")]
    assert states(applier) == {"ann": ("switched", "")}
    assert "ai_tools: ann: codebuddy_code not restarted: no systemd" in lines


def archive(tmp_path, *, name="cc-switch-headless") -> str:
    """cc-switch's release archive as upstream lays it out: the program at the top."""
    path = tmp_path / "cc.tar.gz"
    with tarfile.open(path, "w:gz") as bundle:
        info = tarfile.TarInfo(name)
        info.size = len(b"#!cc-switch")
        info.mode = 0o755
        bundle.addfile(info, io.BytesIO(b"#!cc-switch"))
    return str(path)


DIGEST = "ab" * 32
ARTIFACT = {"name": "cc_switch", "kind": "tar_gz", "digest": "sha256:" + DIGEST}
REFUSAL = {
    "code": "download_failed",
    "params": {
        "file": "cc-switch-cli-v5.10.4-linux-x64-musl.tar.gz",
        "sources": [{"source": "https://x", "reason": "http_404", "detail": ""}],
    },
}


class Hub:
    """The package stream, answering each ask with a checked file or a refusal."""

    def __init__(
        self, tmp_path, *, refusal=None, name="cc-switch-headless", sha256=DIGEST
    ):
        self.asked: list = []
        self._tmp_path = tmp_path
        self._refusal = refusal
        self._name = name
        self._sha256 = sha256

    def receive(self, module, artifact):
        self.asked.append((module, artifact["name"], artifact["digest"]))
        if self._refusal is not None:
            return dict(self._refusal)
        return {
            "path": archive(self._tmp_path, name=self._name),
            "sha256": self._sha256,
        }


def versioned(**extra):
    return {
        **section("ann"),
        "cc_switch_version": "5.10.4",
        "cc_switch_artifact": dict(ARTIFACT),
        **extra,
    }


ASKED = ("cc_switch", "cc_switch", "sha256:" + DIGEST)


def test_cc_switch_is_fetched_from_the_hub_and_run_from_the_state_root(tmp_path):
    applier, platform = make(tmp_path)
    hub = Hub(tmp_path)

    applier.apply(versioned(), "h1", receive=hub.receive)

    copy = tmp_path / "state" / "ai_tools" / "bin"
    assert hub.asked == [ASKED]
    assert (copy / "cc-switch-headless").read_bytes() == b"#!cc-switch"
    assert (copy / "version").read_text() == "5.10.4"
    assert platform.opened == [str(copy)]
    assert stat.S_IMODE(os.stat(copy / "cc-switch-headless").st_mode) & 0o222 == 0
    assert not (tmp_path / "cc.tar.gz").exists()
    assert states(applier) == {"ann": ("switched", "")}
    assert {argv[0] for _a, _p, argv in platform.runs if "--app" in argv} == {
        str(copy / "cc-switch-headless")
    }


def test_a_copy_of_the_version_named_is_not_fetched_again(tmp_path):
    applier, _platform = make(tmp_path)
    hub = Hub(tmp_path)
    applier.apply(versioned(), "h1", receive=hub.receive)

    applier.apply(versioned(base_url=HUB + "/other"), "h2", receive=hub.receive)

    assert hub.asked == [ASKED]


def test_a_copy_of_another_version_is_replaced(tmp_path, binary):
    applier, _platform = make(tmp_path)
    hub = Hub(tmp_path)

    applier.apply(versioned(), "h1", receive=hub.receive)

    copy = tmp_path / "state" / "ai_tools" / "bin"
    assert hub.asked == [ASKED]
    assert sorted(os.listdir(copy)) == ["cc-switch-headless", "version"]
    assert (copy / "version").read_text() == "5.10.4"


def test_a_fetch_the_hub_refuses_fails_every_account_and_is_tried_again(tmp_path):
    applier, platform = make(tmp_path, homes={"ann": "/home/ann", "bob": "/home/bob"})
    hub = Hub(tmp_path, refusal=REFUSAL)
    state = {**versioned(), **section("ann", "bob")}

    applier.apply(state, "h1", receive=hub.receive)
    applier.apply(state, "h1", receive=hub.receive)

    assert hub.asked == [ASKED, ASKED]
    assert platform.runs == []
    assert [entry for entry in applier.report()["accounts"]] == [
        {
            "account": name,
            "state": "failed",
            "code": "download_failed",
            "params": {"account": name, **REFUSAL["params"]},
            "has_records": False,
        }
        for name in ("ann", "bob")
    ]


def test_an_archive_without_the_program_is_a_failed_download(tmp_path):
    applier, platform = make(tmp_path)

    applier.apply(versioned(), "h1", receive=Hub(tmp_path, name="other").receive)

    (entry,) = applier.report()["accounts"]
    assert entry["code"] == "download_failed"
    assert entry["params"] == {"account": "ann", "file": "cc_switch", "sources": []}
    assert not (tmp_path / "state" / "ai_tools" / "bin").exists()
    assert platform.runs == []


def test_bytes_that_are_not_the_artifacts_are_refused(tmp_path):
    applier, platform = make(tmp_path)

    applier.apply(versioned(), "h1", receive=Hub(tmp_path, sha256="cd" * 32).receive)

    (entry,) = applier.report()["accounts"]
    assert (entry["code"], entry["params"]) == (
        "package_digest_mismatch",
        {"account": "ann", "artifact": "cc_switch"},
    )
    assert not (tmp_path / "state" / "ai_tools" / "bin").exists()
    assert platform.runs == []


def test_a_section_naming_no_artifact_is_no_platform_build(tmp_path):
    applier, platform = make(tmp_path)
    hub = Hub(tmp_path)
    state = versioned()
    del state["cc_switch_artifact"]

    applier.apply(state, "h1", receive=hub.receive)

    (entry,) = applier.report()["accounts"]
    assert (entry["code"], entry["params"]) == (
        "no_platform_build",
        {"account": "ann", "module": "cc_switch"},
    )
    assert hub.asked == []
    assert platform.runs == []


def test_an_unreachable_hub_is_said_as_it_is(tmp_path):
    applier, _platform = make(tmp_path)

    applier.apply(
        versioned(),
        "h1",
        receive=Hub(
            tmp_path, refusal={"code": "hub_unreachable", "params": {}}
        ).receive,
    )

    assert states(applier) == {"ann": ("failed", "hub_unreachable")}


def test_no_switch_is_made_once_the_binding_is_gone(tmp_path, binary):
    platform = FakeAccountPlatform(root=str(tmp_path / "state"))
    applier = AiToolsApplier(
        platform=platform, log=lambda line: None, is_bound=lambda: False
    )

    applier.apply(section("ann"), "h1")

    assert platform.runs == []
    assert applier.report() == {"accounts": []}
    assert applier.switched_accounts() == []


def test_a_switch_back_with_no_copy_and_no_hub_says_the_hub_is_unreachable(
    tmp_path, binary
):
    applier, platform = make(tmp_path)
    applier.apply(section("ann"), "h1")
    applier.remove_copy()
    platform.runs.clear()

    results = applier.switch_back_all()

    assert [(entry["account"], entry["code"]) for entry in results] == [
        ("ann", "hub_unreachable")
    ]
    assert platform.runs == []
    assert applier.switched_accounts() == ["ann"]


def test_a_switch_back_that_cannot_run_reports_the_records_it_keeps(tmp_path, binary):
    """The hub reads the chip on only while a tool still points at it."""
    applier, platform = make(tmp_path)
    applier.apply(section("ann"), "h1")
    applier.remove_copy()

    applier.apply({"is_enabled": False}, "h2")

    (entry,) = applier.report()["accounts"]
    assert (entry["state"], entry["has_records"]) == ("failed", True)


def test_the_copy_is_removed_on_its_own(tmp_path, binary):
    applier, _platform = make(tmp_path)

    removed = applier.remove_copy()

    assert removed == [str(tmp_path / "state" / "ai_tools" / "bin")]
    assert applier.remove_copy() == []


def test_a_copy_fetched_for_a_switch_back_is_the_one_the_next_switch_runs(tmp_path):
    applier, _platform = make(tmp_path)
    hub = Hub(tmp_path)
    applier.apply(versioned(), "h1", receive=hub.receive)
    applier.remove_copy()
    lines = []
    applier._log = lines.append

    applier.apply(
        {
            "is_enabled": False,
            "cc_switch_version": "5.10.4",
            "cc_switch_artifact": dict(ARTIFACT),
        },
        "h2",
        receive=hub.receive,
    )
    applier.apply(versioned(), "h3", receive=hub.receive)

    assert hub.asked == [ASKED, ASKED]
    assert "ai_tools: cc-switch 5.10.4 fetched from the hub" in lines


def test_a_switch_back_runs_any_copy_there_without_a_fetch(tmp_path, binary):
    applier, _platform = make(tmp_path)
    applier.apply(section("ann"), "h1")
    hub = Hub(tmp_path)

    applier.apply(
        {"is_enabled": False, "cc_switch_version": "5.10.4"}, "h2", receive=hub.receive
    )

    assert hub.asked == []
    assert states(applier) == {"ann": ("switched_back", "")}
