"""The parts of ``packaging/ci/check.py`` the hub targets lean on.

The checks themselves install real packages on a runner; what is asserted
here is what they hand the hub and the install scripts: answers ``nhub
setup`` accepts, and a directory the scripts install from.
"""

import hashlib
import io
import importlib.util
import json
import subprocess
import urllib.error
from pathlib import Path

import pytest
from types import SimpleNamespace

from neutrino_hub.cli import wizard
from neutrino_hub.modules.frp.constants import FRP_VERSION
from neutrino_hub.utils.passwords import (
    PASSWORDS_MASTER_RULES,
    PASSWORDS_PANEL_RULES,
    validate,
)

CHECK = Path(__file__).resolve().parents[3] / "packaging" / "ci" / "check.py"


@pytest.fixture(scope="module")
def check():
    spec = importlib.util.spec_from_file_location("ci_check", CHECK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_both_hub_targets_are_offered(check):
    assert {"hub_macos", "hub_windows"} <= set(check.CHECKS)


def test_the_setup_answers_are_a_server_hub_setup_accepts_with_the_runners_account(
    check, monkeypatch
):
    seen = []

    class Finished:
        returncode = 0

    def run(command, **kwargs):
        seen.append(json.loads(Path(command[-1]).read_text()))
        assert command[-3:-1] == ["setup", "--json"]
        return Finished()

    monkeypatch.setattr(check.subprocess, "run", run)

    check._set_up_hub(["nhub"], account="runner")
    check._set_up_hub(["nhub"], account="runneradmin", account_password="pw-1")

    answers, windows = seen
    assert set(answers) <= set(wizard.WIZARD_DOCUMENT_KEYS)
    assert answers["network"] == {"mode": "server"}
    assert answers["default_account"] == {"account": "runner"}
    assert windows["default_account"] == {"account": "runneradmin", "password": "pw-1"}
    validate(answers["password"], PASSWORDS_PANEL_RULES)
    validate(answers["vault_passphrase"], PASSWORDS_MASTER_RULES)


def test_the_install_script_is_handed_the_package_and_its_checksum(
    check, monkeypatch, tmp_path
):
    package = tmp_path / "neutrino-hub-9.9.9-macos-arm64.pkg"
    package.write_bytes(b"package")
    seen = []

    class Finished:
        returncode = 0

    def run(command, **kwargs):
        assets = Path(kwargs["env"]["NEUTRINO_ASSET_DIR"])
        seen.append(
            (
                command,
                (assets / "SHA256SUMS").read_text(),
                (assets / package.name).read_bytes(),
                kwargs["stdin"],
            )
        )
        return Finished()

    monkeypatch.setattr(check.subprocess, "run", run)

    check._run_install_script(package, ["sh", "install.sh", "hub"])

    ((command, sums, copied, stdin),) = seen
    assert command == ["sh", "install.sh", "hub"]
    assert sums == f"{hashlib.sha256(b'package').hexdigest()}  {package.name}\n"
    assert copied == b"package"
    assert stdin == check.subprocess.DEVNULL


def test_a_failing_install_script_fails_the_check(check, monkeypatch, tmp_path):
    package = tmp_path / "neutrino-hub-9.9.9-windows-amd64.msi"
    package.write_bytes(b"msi")

    class Failed:
        returncode = 1

    monkeypatch.setattr(check.subprocess, "run", lambda command, **kwargs: Failed())

    with pytest.raises(SystemExit) as refused:
        check._run_install_script(package, ["powershell.exe", "install.ps1", "hub"])

    assert "install.ps1 exited 1" in str(refused.value)


def test_the_scripts_it_runs_are_the_ones_a_release_publishes(check):
    assert (check.INSTALL_SCRIPTS_DIR / "install.sh").is_file()
    assert (check.INSTALL_SCRIPTS_DIR / "install.ps1").is_file()


class _Page:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *exception):
        return False

    def close(self):
        pass


def _refused(check, url, code):
    return check.urllib.error.HTTPError(url, code, "refused", {}, None)


def test_the_wizard_is_the_page_and_an_api_that_refuses_without_the_token(
    check, monkeypatch
):
    asked = []

    def urlopen(url, timeout):
        asked.append(url)
        if url == check.HUB_WIZARD_API_URL:
            raise _refused(check, url, 403)
        return _Page()

    monkeypatch.setattr(check.urllib.request, "urlopen", urlopen)

    check._wait_for_wizard()

    assert asked == [check.HUB_WIZARD_PAGE_URL, check.HUB_WIZARD_API_URL]


def test_a_panel_answering_before_setup_is_not_the_wizard(check, monkeypatch):
    def urlopen(url, timeout):
        if url == check.HUB_WIZARD_API_URL:
            raise _refused(check, url, 404)
        return _Page()

    monkeypatch.setattr(check.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(check, "HUB_PANEL_WAIT_S", 0.01)
    monkeypatch.setattr(check.time, "sleep", lambda seconds: None)

    with pytest.raises(SystemExit, match="answered 404"):
        check._wait_for_wizard()


def _fake_container_run(stdout: str, calls: list, stderr: str = ""):
    def run(argv, **kwargs):
        calls.append(argv)
        return SimpleNamespace(returncode=0, stdout=stdout, stderr=stderr)

    return run


def test_the_linux_hub_check_reads_the_address_from_nhub_open(
    check, monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setattr(
        check.shutil,
        "which",
        lambda name: "/usr/bin/docker" if name == "docker" else None,
    )
    monkeypatch.setattr(
        check.subprocess,
        "run",
        _fake_container_run(
            "\n  Neutrino Hub installed. Set it up in a browser at:\n\n"
            "agent cache: neutrino-agent-0.5.0-1.x86_64.rpm\n"
            f"frpc: {FRP_VERSION}\n"
            "the gateway runs neutrino-incremental 0.5.0\n"
            "go program: /opt/neutrino/hub/bin/neutrino_transport 0.5.0\n"
            "nhub 0.5.0\nhttp://10.0.0.2:8080/?token=abc\n",
            calls,
        ),
    )
    package = tmp_path / "neutrino-hub-0.5.0-1.x86_64.rpm"
    package.write_bytes(b"rpm")
    check.check_linux(package)
    script = calls[0][-1]
    assert script.startswith("dnf -y install ")
    assert check.HUB_AGENT_CACHE_DIR in script
    assert (
        ' && frpc_version=$(/opt/neutrino/hub/bin/frpc --version) && echo "frpc: '
        '$frpc_version" && /opt/neutrino/hub/python/bin/python '
        "/package_checks/check_gateway_plugins.py installed"
        " --program /opt/neutrino/hub/bin/cli-proxy-api"
        " --plugin-dir /opt/neutrino/hub/bin/plugins"
        " --version $(nhub --version | awk '{print $NF}')"
        " --id neutrino-incremental"
        ' && echo "go program: /opt/neutrino/hub/bin/neutrino_transport '
        '$(/opt/neutrino/hub/bin/neutrino_transport --version)" && nhub --version'
        " && nhub open --print"
    ) in script


def test_the_linux_hub_check_fails_when_its_frpc_is_not_the_pinned_one(
    check, monkeypatch, tmp_path
):
    monkeypatch.setattr(
        check.shutil,
        "which",
        lambda name: "/usr/bin/docker" if name == "docker" else None,
    )
    monkeypatch.setattr(
        check.subprocess,
        "run",
        _fake_container_run(
            "  Neutrino Hub installed.\n"
            "agent cache: neutrino-agent_0.5.0_amd64.deb\n"
            "frpc: 0.52.0\n"
            "nhub 0.5.0\nhttp://10.0.0.2:8080/?token=abc\n",
            [],
        ),
    )
    package = tmp_path / "neutrino-hub_0.5.0_amd64.deb"
    package.write_bytes(b"deb")

    with pytest.raises(SystemExit, match=f"frpc answers 0.52.0, not {FRP_VERSION}"):
        check.check_linux(package)


def test_the_carried_frpc_is_where_each_system_s_package_puts_it(check):
    """The paths the packages stage frpc at, under each system's static root."""
    from neutrino_hub.platforms.constants import PLATFORM_ROOT_STATIC, PLATFORM_ROOTS

    for system, path in check.HUB_FRPC_PATHS.items():
        root = PLATFORM_ROOTS[system][PLATFORM_ROOT_STATIC].replace("\\", "/")
        name = "frpc.exe" if system == "windows" else "frpc"
        assert path.replace("\\", "/").endswith(f"{root.split(':')[-1]}/bin/{name}")


def test_the_carried_go_programs_are_where_each_system_s_package_puts_them(check):
    """Each package's Go programs under its ``bin``, the hub's under its static root."""
    from neutrino_hub.platforms.constants import PLATFORM_ROOT_STATIC, PLATFORM_ROOTS

    for system, paths in check.GO_PROGRAM_PATHS["neutrino-hub"].items():
        root = PLATFORM_ROOTS[system][PLATFORM_ROOT_STATIC].replace("\\", "/")
        name = "neutrino_transport.exe" if system == "windows" else "neutrino_transport"
        assert [path.replace("\\", "/") for path in paths] == [
            (
                f"{root.split(':')[-1]}/bin/{name}"
                if system != "windows"
                else paths[0].replace("\\", "/")
            )
        ]
        assert paths[0].replace("\\", "/").endswith(f"/bin/{name}")
    for package, programs in (
        ("neutrino-agent", ("neutrino_transport", "neutrino_ssh_server")),
        ("neutrino-client", ("neutrino_transport",)),
    ):
        for system, paths in check.GO_PROGRAM_PATHS[package].items():
            suffix = ".exe" if system == "windows" else ""
            assert [
                path.replace("\\", "/").rsplit("/bin/", 1)[-1] for path in paths
            ] == [f"{program}{suffix}" for program in programs]


@pytest.mark.parametrize("answer", ["", "0.5.2", "dev"])
def test_a_go_program_that_answers_another_version_fails_the_check(check, answer):
    with pytest.raises(SystemExit, match="not the package's 0.6.0"):
        check.check_go_program(
            "/opt/neutrino/hub/bin/neutrino_transport", answer, "0.6.0"
        )


def test_a_go_program_answering_the_package_s_version_passes(check, capsys):
    check.check_go_program(
        "/opt/neutrino/hub/bin/neutrino_transport", "0.6.0\n", "0.6.0"
    )

    assert capsys.readouterr().out == "neutrino_transport 0.6.0\n"


def test_the_container_s_lines_name_every_go_program_of_the_package(check):
    output = (
        "go program: /opt/neutrino/agent/bin/neutrino_transport 0.6.0\n"
        "go program: /opt/neutrino/agent/bin/neutrino_ssh_server 0.6.0\n"
        "0.6.0\n"
    )

    check.check_go_program_lines("neutrino-agent", output, "0.6.0")
    with pytest.raises(SystemExit, match="neutrino_ssh_server answers nothing"):
        check.check_go_program_lines("neutrino-agent", output.splitlines()[0], "0.6.0")


@pytest.mark.parametrize("answer", ["", "0.52.0", "frpc version 0.71.1"])
def test_an_frpc_that_does_not_answer_the_pin_fails_the_check(check, answer):
    with pytest.raises(SystemExit, match="the hub's frpc answers"):
        check.check_frpc(answer)


def test_an_frpc_answering_the_pin_passes(check, capsys):
    check.check_frpc(f"{FRP_VERSION}\n")

    assert capsys.readouterr().out == f"frpc {FRP_VERSION}\n"


@pytest.mark.parametrize(
    ("hub", "agent"),
    [
        ("neutrino-hub_0.5.0_arm64.deb", ["neutrino-agent_0.5.0_arm64.deb"]),
        ("neutrino-hub-0.5.0-1.aarch64.rpm", ["neutrino-agent-0.5.0-1.aarch64.rpm"]),
        (
            "neutrino-hub-0.5.0-1-x86_64.pkg.tar.zst",
            ["neutrino-agent-0.5.0-1-x86_64.pkg.tar.zst"],
        ),
        ("neutrino-hub_0.5.0_amd64-cn.deb", ["neutrino-agent_0.5.0_amd64-cn.deb"]),
        (
            "neutrino-hub-0.5.0-1.x86_64-cn.rpm",
            ["neutrino-agent-0.5.0-1.x86_64-cn.rpm"],
        ),
        (
            "neutrino-hub-0.5.0-1-x86_64-cn.pkg.tar.zst",
            ["neutrino-agent-0.5.0-1-x86_64-cn.pkg.tar.zst"],
        ),
    ],
)
def test_a_linux_hub_carries_the_agent_package_of_its_own_platform(check, hub, agent):
    assert check.hub_agent_cache(hub) == agent


@pytest.mark.parametrize(
    ("name", "machine"),
    [
        ("neutrino-client_0.6.0_arm64.deb", "arm64"),
        ("neutrino-client_0.6.0_arm64-cn.deb", "arm64"),
        ("neutrino-agent-0.6.0-1.x86_64-cn.rpm", "x86_64"),
        ("neutrino-hub-0.6.0-1-x86_64-cn.pkg.tar.zst", "x86_64"),
    ],
)
def test_a_linux_package_of_either_edition_is_read_by_its_name(check, name, machine):
    assert check.LINUX_PACKAGE_NAME.match(name).group(2) == machine


def test_the_linux_hub_check_fails_when_the_cache_holds_another_platform(
    check, monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setattr(
        check.shutil,
        "which",
        lambda name: "/usr/bin/docker" if name == "docker" else None,
    )
    monkeypatch.setattr(
        check.subprocess,
        "run",
        _fake_container_run(
            "  Neutrino Hub installed.\n"
            "agent cache: neutrino-agent_0.5.0_amd64.deb\n"
            "agent cache: neutrino-agent-0.5.0-1.x86_64.rpm\n"
            f"frpc: {FRP_VERSION}\n"
            "the gateway runs neutrino-incremental 0.5.0\n"
            "go program: /opt/neutrino/hub/bin/neutrino_transport 0.5.0\n"
            "nhub 0.5.0\nhttp://10.0.0.2:8080/?token=abc\n",
            calls,
        ),
    )
    package = tmp_path / "neutrino-hub_0.5.0_amd64.deb"
    package.write_bytes(b"deb")
    with pytest.raises(SystemExit, match="agent cache holds"):
        check.check_linux(package)


class _Panel:
    """The panel of a hub that was set up: a sign-in, then its gateway answers."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.asked = []

    def open(self, request, timeout):
        del timeout
        self.asked.append(request)
        body = self.answers.pop(0) if isinstance(request, str) else {}
        return io.BytesIO(json.dumps(body).encode())


def _gateway_answer(*, is_active=True, is_enabled=True, fault=None) -> dict:
    row = {"key": "incremental", "is_enabled": is_enabled, "fault": fault}
    return {"is_active": is_active, "plugins": [row]}


@pytest.fixture()
def plugin_folder(check, monkeypatch, tmp_path):
    """The plugins' folder of a hub on a Mac, as its package left it."""
    monkeypatch.setitem(check.HUB_FRPC_PATHS, "darwin", str(tmp_path / "bin/frpc"))
    folder = tmp_path / "bin" / "plugins"
    folder.mkdir(parents=True)
    for name in (".shadow", "neutrino-incremental.dylib"):
        (folder / name).write_bytes(b"")
    return folder


def test_the_hub_check_waits_until_the_gateway_runs_every_plugin(
    check, monkeypatch, capsys, plugin_folder
):
    panel = _Panel(_gateway_answer(is_active=False), _gateway_answer())
    monkeypatch.setattr(check.urllib.request, "build_opener", lambda *handlers: panel)
    monkeypatch.setattr(check.time, "sleep", lambda seconds: None)

    check.check_hub_plugins("pw-panel", "darwin")

    sign_in, *reads = panel.asked
    assert sign_in.full_url == "http://127.0.0.1:8080/api/hub/auth/login"
    assert json.loads(sign_in.data) == {"password": "pw-panel"}
    assert reads == ["http://127.0.0.1:8080/api/hub/ai/gateway"] * 2
    said = capsys.readouterr().out
    assert said == "the gateway runs incremental\n"


@pytest.mark.parametrize(
    "answer",
    [
        _gateway_answer(fault={"code": "plugin_not_loaded", "params": {}}),
        _gateway_answer(is_enabled=False),
        {"is_active": True, "plugins": []},
        {"is_active": True},
    ],
)
def test_the_hub_check_fails_on_a_plugin_that_does_not_run(check, monkeypatch, answer):
    monkeypatch.setattr(
        check.urllib.request, "build_opener", lambda *handlers: _Panel(answer)
    )
    monkeypatch.setattr(check, "HUB_PANEL_WAIT_S", 0)

    with pytest.raises(SystemExit) as failed:
        check.check_hub_plugins("pw-panel", "darwin")
    assert "pw-panel" not in str(failed.value)


def test_a_failed_plugin_check_prints_the_gateway_s_reason(
    check, monkeypatch, capsys, tmp_path
):
    log = tmp_path / "cliproxyapi.log"
    log.write_text(
        "pluginhost: failed to load plugin neutrino-incremental: fatal error\n"
        "GET /v1/models\n"
    )
    answer = _gateway_answer(fault={"code": "plugin_not_loaded", "params": {}})
    monkeypatch.setitem(check.HUB_GATEWAY_LOGS, "darwin", log)
    monkeypatch.setattr(
        check.urllib.request, "build_opener", lambda *handlers: _Panel(answer)
    )
    monkeypatch.setattr(check, "HUB_PANEL_WAIT_S", 0)

    with pytest.raises(SystemExit, match="plugin_not_loaded"):
        check.check_hub_plugins("pw-panel", "darwin")
    assert capsys.readouterr().out == (
        "pluginhost: failed to load plugin neutrino-incremental: fatal error\n"
    )


@pytest.mark.parametrize("change", ["copies", "other", "gone"])
def test_the_hub_check_fails_on_a_plugin_folder_that_changed(
    check, monkeypatch, plugin_folder, change
):
    """The gateway's folder of copies in place of the empty file, a file more
    and a file less."""
    if change == "other":
        (plugin_folder / "x").write_bytes(b"")
    else:
        (plugin_folder / ".shadow").unlink()
    if change == "copies":
        (plugin_folder / ".shadow").mkdir()
    monkeypatch.setattr(
        check.urllib.request,
        "build_opener",
        lambda *handlers: _Panel(_gateway_answer()),
    )

    with pytest.raises(SystemExit, match="alone"):
        check.check_hub_plugins("pw-panel", "darwin")


def test_the_linux_hub_check_fails_when_the_install_hid_its_address(
    check, monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setattr(
        check.shutil,
        "which",
        lambda name: "/usr/bin/docker" if name == "docker" else None,
    )
    monkeypatch.setattr(
        check.subprocess,
        "run",
        _fake_container_run("nhub 0.5.0\nhttp://10.0.0.2:8080/?token=abc\n", calls),
    )
    package = tmp_path / "neutrino-hub_0.5.0_amd64.deb"
    package.write_bytes(b"deb")
    with pytest.raises(SystemExit, match="printed no setup wizard address"):
        check.check_linux(package)


def test_the_linux_hub_check_reads_dnf_scriptlet_words_from_its_error_stream(
    check, monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setattr(
        check.shutil,
        "which",
        lambda name: "/usr/bin/docker" if name == "docker" else None,
    )
    monkeypatch.setattr(
        check.subprocess,
        "run",
        _fake_container_run(
            "agent cache: neutrino-agent-0.5.0-1.x86_64.rpm\n"
            f"frpc: {FRP_VERSION}\n"
            "the gateway runs neutrino-incremental 0.5.0\n"
            "go program: /opt/neutrino/hub/bin/neutrino_transport 0.5.0\n"
            "nhub 0.5.0\nhttp://10.0.0.2:8080/?token=abc\n",
            calls,
            stderr=">>> Scriptlet output:\n>>>   Neutrino Hub installed. Set it up in a browser at:\n",
        ),
    )
    package = tmp_path / "neutrino-hub-0.5.0-1.x86_64.rpm"
    package.write_bytes(b"rpm")
    check.check_linux(package)
    assert calls[0][-1].startswith("dnf -y install ")


def _macos_agent_check(check, monkeypatch, tmp_path, *, is_foreign_taken):
    """Run the macOS agent check with the Mac stood in for.

    ``nagent service uninstall`` is faked to delete the module's plist, the
    command and, when asked, the hub's plist too.
    """
    added = tmp_path / "com.neutrino.check.plist"
    foreign = tmp_path / "com.neutrino.hub_check.plist"
    command = tmp_path / "nagent"
    command.write_text("")
    ran = []

    def sudo(arguments):
        ran.append(arguments)
        if arguments[0] == "cp":
            Path(arguments[2]).write_text(Path(arguments[1]).read_text())
        if arguments[1:] == ["service", "uninstall", "--yes"]:
            added.unlink()
            command.unlink()
            if is_foreign_taken:
                foreign.unlink()

    monkeypatch.setattr(check, "AGENT_MACOS_ADDED_PLIST", added)
    monkeypatch.setattr(check, "AGENT_MACOS_FOREIGN_PLIST", foreign)
    monkeypatch.setattr(check, "AGENT_MACOS_COMMAND", str(command))
    monkeypatch.setattr(check, "_macos_rustdesk_problem", lambda: "")
    monkeypatch.setattr(check, "AGENT_MACOS_ROOT_MODES", {})
    monkeypatch.setattr(check, "_require_host", lambda platform, name: None)
    monkeypatch.setattr(check, "_sudo", sudo)
    monkeypatch.setattr(check, "_answer", lambda command: "state = running")
    monkeypatch.setattr(
        check,
        "check_go_programs",
        lambda package, os_name, version: ran.append(["go", package, os_name]),
    )
    monkeypatch.setattr(check, "_wait_for_job_gone", lambda job: True)
    monkeypatch.setattr(
        check.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(returncode=1)
    )
    check.check_agent_macos(tmp_path / "agent.pkg")
    return ran


def test_the_macos_agent_is_removed_by_its_own_command(check, monkeypatch, tmp_path):
    ran = _macos_agent_check(check, monkeypatch, tmp_path, is_foreign_taken=False)

    assert [str(tmp_path / "nagent"), "service", "uninstall", "--yes"] in ran
    assert ["go", "neutrino-agent", "darwin"] in ran
    assert not any(arguments[:2] == ["launchctl", "bootout"] for arguments in ran)


def test_the_macos_agent_check_fails_when_the_hubs_job_was_taken(
    check, monkeypatch, tmp_path
):
    with pytest.raises(SystemExit) as failed:
        _macos_agent_check(check, monkeypatch, tmp_path, is_foreign_taken=True)

    assert "wrong LaunchDaemons" in str(failed.value)


def test_the_windows_agent_check_plants_a_task_and_rules_named_both_ways(check):
    names = {
        "task": check.AGENT_WINDOWS_ADDED_TASK,
        "rule": check.AGENT_WINDOWS_ADDED_RULE,
        "foreign": check.AGENT_WINDOWS_FOREIGN_RULE,
    }
    planted = check.AGENT_WINDOWS_PLANT_SCRIPT.format(**names)

    assert "Register-ScheduledTask -TaskName neutrino_check_task" in planted
    assert "'neutrino_check_rule', 'neutrino_hub_check_rule'" in planted
    assert check.AGENT_WINDOWS_FOREIGN_RULE.startswith("neutrino_hub_")


@pytest.fixture
def windows_box(check, monkeypatch, tmp_path):
    """Program Files and ProgramData of this test's own, the vault written."""
    program_files = tmp_path / "Program Files"
    (program_files / "Neutrino" / "hub").mkdir(parents=True)
    vault = tmp_path / "ProgramData" / "Neutrino" / "hub" / "config" / "vault.json"
    vault.parent.mkdir(parents=True)
    vault.write_text("{}")
    access = {
        "text": "vault.json NT AUTHORITY\\SYSTEM:(I)(F)\n BUILTIN\\Administrators:(I)(F)"
    }
    monkeypatch.setattr(check, "PROGRAM_FILES", program_files)
    monkeypatch.setattr(check, "HUB_WINDOWS_VAULT", vault)
    monkeypatch.setattr(check, "_answer", lambda command: access["text"])
    return program_files, access


def test_a_vault_under_programdata_closed_to_people_passes(check, windows_box):
    check._check_hub_windows_config()


def test_a_configuration_under_program_files_fails_the_check(check, windows_box):
    program_files, _ = windows_box
    (program_files / "Neutrino" / "config").mkdir()

    with pytest.raises(SystemExit, match="under Program Files"):
        check._check_hub_windows_config()


def test_a_vault_every_person_can_read_fails_the_check(check, windows_box):
    _, access = windows_box
    access["text"] += "\n BUILTIN\\Users:(I)(RX)"

    with pytest.raises(SystemExit, match="BUILTIN"):
        check._check_hub_windows_config()


def test_no_vault_under_programdata_fails_the_check(
    check, windows_box, monkeypatch, tmp_path
):
    monkeypatch.setattr(check, "HUB_WINDOWS_VAULT", tmp_path / "nowhere" / "vault.json")

    with pytest.raises(SystemExit, match="no vault"):
        check._check_hub_windows_config()


@pytest.fixture
def windows_rules(check, monkeypatch):
    """The hub's rules Windows Firewall lists, as the test sets them."""
    held = {"names": ""}
    monkeypatch.setattr(check, "_answer", lambda command: held["names"])
    return held


def test_the_wizards_rule_before_setup_passes(check, windows_rules):
    windows_rules["names"] = "neutrino_hub_setup"

    check._check_hub_windows_rules(
        "before setup", present=("neutrino_hub_setup",), wait_s=0
    )


def test_the_wizards_rule_left_after_setup_fails_the_check(check, windows_rules):
    windows_rules["names"] = "neutrino_hub_panel_http,neutrino_hub_setup"

    with pytest.raises(SystemExit, match="neutrino_hub_setup is still there"):
        check._check_hub_windows_rules(
            "after setup",
            present=("neutrino_hub_panel_http",),
            absent=("neutrino_hub_setup",),
            wait_s=0,
        )


def test_a_rule_left_after_the_removal_fails_the_check(check, windows_rules):
    windows_rules["names"] = "neutrino_hub_agent"

    with pytest.raises(SystemExit, match="neutrino_hub_agent is still there"):
        check._check_hub_windows_rules(
            "after the removal", absent=("neutrino_hub_",), wait_s=0
        )

    windows_rules["names"] = ""
    check._check_hub_windows_rules(
        "after the removal", absent=("neutrino_hub_",), wait_s=0
    )


def test_a_rule_the_wizard_writes_after_it_serves_is_waited_for(
    check, windows_rules, monkeypatch
):
    answers = iter(["", "", "neutrino_hub_setup"])
    monkeypatch.setattr(check, "_answer", lambda command: next(answers))
    monkeypatch.setattr(check.time, "sleep", lambda seconds: None)

    check._check_hub_windows_rules("before setup", present=("neutrino_hub_setup",))


def test_a_missing_rule_fails_the_check(check, windows_rules):
    with pytest.raises(SystemExit, match="no rule neutrino_hub_setup before setup"):
        check._check_hub_windows_rules(
            "before setup", present=("neutrino_hub_setup",), wait_s=0
        )


@pytest.fixture
def client_data(check, monkeypatch, tmp_path):
    """The client's data folder of this test's own, and icacls answered per path."""
    data = tmp_path / "ProgramData" / "Neutrino" / "client"
    for relative in check.CLIENT_WINDOWS_DATA_FOLDERS:
        (data / relative).mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(check, "CLIENT_WINDOWS_DATA", data)
    closed = (
        "NT AUTHORITY\\SYSTEM:(I)(OI)(CI)(F)\n BUILTIN\\Administrators:(I)(OI)(CI)(F)"
    )
    access = {}
    asked = []

    def answer(command):
        asked.append(command[1])
        return command[1] + " " + access.get(command[1], closed)

    monkeypatch.setattr(check, "_answer", lambda command: None)
    check._plant_client_windows_leftovers()
    monkeypatch.setattr(check, "_answer", answer)
    return data, access, asked


def test_a_client_data_tree_closed_to_people_passes(check, client_data):
    data, _, asked = client_data

    check._check_client_windows_data()

    assert asked == [
        str(data / ""),
        str(data / "state"),
        str(data / "state" / "netbird"),
        str(data / "log"),
        str(data / "log" / "earlier_build.log"),
        str(data / "state" / "earlier_build.txt"),
    ]


@pytest.mark.parametrize(
    "relative, grant",
    [
        ("state", "\n BUILTIN\\Users:(I)(OI)(CI)(RX)"),
        ("state/netbird", "\n NT AUTHORITY\\Authenticated Users:(I)(M)"),
        ("log/earlier_build.log", "\n Everyone:(I)(R)"),
    ],
)
def test_a_folder_or_leftover_every_person_can_read_fails_the_check(
    check, client_data, relative, grant
):
    data, access, _ = client_data
    access[str(data / relative)] = "NT AUTHORITY\\SYSTEM:(I)(F)" + grant

    with pytest.raises(SystemExit, match="is open to"):
        check._check_client_windows_data()


def test_a_client_data_tree_with_no_log_folder_fails_the_check(check, client_data):
    data, _, _ = client_data
    for item in (data / "log").iterdir():
        item.unlink()
    (data / "log").rmdir()

    with pytest.raises(SystemExit, match="no .*log"):
        check._check_client_windows_data()


class FakeMac:
    """The runner as the client's upgrade check sees it: the app's pids move
    as the steps say."""

    def __init__(self, *, is_at_screen=True, is_reopened=True, is_opened_unasked=False):
        self.is_at_screen = is_at_screen
        self.is_reopened = is_reopened
        self.is_opened_unasked = is_opened_unasked
        self.pids: set = set()
        self.next_pid = 100
        self.steps: list = []

    def run(self, command, **kwargs):
        self.steps.append(list(command))
        if command[:2] == ["open", "-a"]:
            self._start()
        if command[-1] == "quit":
            self.pids = set()
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    def sudo(self, command):
        self.steps.append(["sudo", *command])
        if self.pids:
            self.pids = set()
            if self.is_reopened:
                self._start()
        elif self.is_opened_unasked:
            self._start()

    def _start(self):
        self.next_pid += 1
        self.pids = {self.next_pid}


def _upgrade_check(check, monkeypatch, mac):
    monkeypatch.setattr(check.subprocess, "run", mac.run)
    monkeypatch.setattr(check, "_sudo", mac.sudo)
    monkeypatch.setattr(check, "_client_app_pids", lambda: set(mac.pids))
    monkeypatch.setattr(check.time, "sleep", lambda seconds: None)
    uid = check.os.getuid()
    monkeypatch.setattr(
        check, "_console_uid", lambda: uid if mac.is_at_screen else uid + 1
    )
    check._check_client_macos_upgrade(Path("client.pkg"))


def test_an_upgrade_over_the_running_client_app_leaves_a_new_one(check, monkeypatch):
    mac = FakeMac()

    _upgrade_check(check, monkeypatch, mac)

    assert [step[0] for step in mac.steps] == [
        "open",
        "sudo",
        check.CLIENT_MACOS_PROGRAM,
        "sudo",
    ]
    assert mac.pids == set()


def test_an_upgrade_that_leaves_no_client_app_fails_the_check(check, monkeypatch):
    monkeypatch.setattr(check, "CLIENT_MACOS_APP_WAIT_S", 0)

    with pytest.raises(SystemExit) as failed:
        _upgrade_check(check, monkeypatch, FakeMac(is_reopened=False))

    assert "no new client app" in str(failed.value)


def test_an_install_that_opens_an_app_nobody_had_open_fails_the_check(
    check, monkeypatch
):
    with pytest.raises(SystemExit) as failed:
        _upgrade_check(check, monkeypatch, FakeMac(is_opened_unasked=True))

    assert "opened one" in str(failed.value)


def test_a_runner_whose_account_is_not_at_the_screen_checks_no_reopen(
    check, monkeypatch, capsys
):
    mac = FakeMac(is_at_screen=False)

    _upgrade_check(check, monkeypatch, mac)

    assert mac.steps == []
    assert "not checked" in capsys.readouterr().out


@pytest.fixture
def relaunch_box(check, monkeypatch, tmp_path):
    """The runner's tasks, processes and msiexec, scripted."""
    marker = tmp_path / "relaunch_marker.txt"
    box = {"tasks": [], "windows": "", "commands": [], "repairs": [], "starts": True}
    monkeypatch.setattr(check, "CLIENT_WINDOWS_RELAUNCH_MARKER", marker)
    monkeypatch.setattr(check, "CLIENT_WINDOWS_RELAUNCH_WAIT_S", 0)
    monkeypatch.setattr(check, "_relaunch_tasks", lambda: list(box["tasks"]))

    def answer(command):
        box["commands"].append(command)
        if command[0] == "tasklist":
            return box["windows"]
        return ""

    def msiexec(action, msi, log, properties=()):
        box["repairs"].append((action, properties))
        if box["starts"]:
            marker.write_text("started")
        return 0

    monkeypatch.setattr(check, "_answer", answer)
    monkeypatch.setattr(check, "_msiexec", msiexec)
    monkeypatch.setattr(check, "_pending_renames", list)
    return box, marker


def test_a_repair_that_starts_the_planted_relaunch_task_passes(check, relaunch_box):
    box, marker = relaunch_box

    check._client_windows_repair(Path("client.msi"))
    check._client_windows_marker(Path("client.msi"))

    (planted,) = [c for c in box["commands"] if c[:2] == ["schtasks", "/create"]]
    assert planted[3] == "NeutrinoClientRelaunch_cicheck"
    assert planted[planted.index("/ru") + 1] == "SYSTEM"
    assert box["repairs"] == [("/i", ("REINSTALL=ALL", "REINSTALLMODE=vomus"))]
    assert not marker.exists()


def test_an_install_that_left_a_relaunch_task_fails_the_check(check, relaunch_box):
    box, _ = relaunch_box
    box["tasks"] = ["NeutrinoClientRelaunch_runner"]

    with pytest.raises(SystemExit, match="left relaunch tasks"):
        check._check_client_windows_nothing_started()


def test_an_install_that_started_a_window_fails_the_check(check, relaunch_box):
    box, _ = relaunch_box
    box["windows"] = '"nclientw.exe","4100","Console","1","40,000 K"'

    with pytest.raises(SystemExit, match="started one"):
        check._check_client_windows_nothing_started()


def test_a_repair_that_starts_no_relaunch_task_fails_the_check(check, relaunch_box):
    box, _ = relaunch_box
    box["starts"] = False

    check._client_windows_repair(Path("client.msi"))
    with pytest.raises(SystemExit, match="did not start the relaunch task"):
        check._client_windows_marker(Path("client.msi"))


@pytest.fixture
def phases(check, monkeypatch, tmp_path):
    """The client check's phases with their work recorded, evidence in tmp_path."""
    ran = []
    failing = set()

    def run_of(phase):
        def run(msi):
            ran.append(phase)
            if phase in failing:
                raise SystemExit(f"{phase} failed")

        return run

    monkeypatch.setattr(
        check,
        "CLIENT_WINDOWS_PHASE_RUNS",
        {phase: run_of(phase) for phase in check.CLIENT_WINDOWS_PHASES},
    )
    monkeypatch.setattr(check, "CHECK_EVIDENCE", tmp_path)
    monkeypatch.setattr(check, "CHECK_RESCUES", [])
    monkeypatch.setattr(check, "_require_host", lambda *args: None)
    monkeypatch.setattr(check, "_snapshot", lambda: "the machine\n")
    monkeypatch.setattr(check, "_push_status", lambda text: None)
    return ran, failing, tmp_path


def test_each_phase_runs_after_the_one_before_and_leaves_its_evidence(check, phases):
    ran, _, evidence = phases

    for phase in check.CLIENT_WINDOWS_PHASES:
        check.run_client_windows_phase(Path("client.msi"), phase)

    assert ran == list(check.CLIENT_WINDOWS_PHASES)
    state = json.loads((evidence / "state.json").read_text())
    assert state["passed"] == list(check.CLIENT_WINDOWS_PHASES)
    for phase in check.CLIENT_WINDOWS_PHASES:
        assert (evidence / f"{phase}.snapshot.txt").read_text() == "the machine\n"
    progress = (evidence / "progress.txt").read_text()
    assert "repair: starting" in progress and "repair: passed" in progress


def test_a_phase_whose_phase_before_did_not_pass_is_refused(check, phases):
    ran, failing, evidence = phases
    failing.add("installed")
    check.run_client_windows_phase(Path("client.msi"), "upgrade")
    check.run_client_windows_phase(Path("client.msi"), "install")
    with pytest.raises(SystemExit, match="installed failed"):
        check.run_client_windows_phase(Path("client.msi"), "installed")

    with pytest.raises(SystemExit, match="needs installed to have passed"):
        check.run_client_windows_phase(Path("client.msi"), "repair")

    assert ran == ["upgrade", "install", "installed"]
    assert (evidence / "installed.snapshot.txt").is_file()


def test_a_phase_after_the_install_can_take_the_client_away(check, phases):
    check.run_client_windows_phase(Path("client.msi"), "upgrade")
    check.run_client_windows_phase(Path("client.msi"), "install")
    check.CHECK_RESCUES.clear()

    check.run_client_windows_phase(Path("client.msi"), "installed")

    assert len(check.CHECK_RESCUES) == 1


def test_a_status_line_goes_to_this_runs_commit(check, monkeypatch):
    sent = []

    class Answer:
        def close(self):
            pass

    def urlopen(request, timeout):
        sent.append((request.full_url, json.loads(request.data), timeout))
        return Answer()

    monkeypatch.setenv("GITHUB_TOKEN", "t0ken")
    monkeypatch.setenv("GITHUB_REPOSITORY", "iffiX/neutrino")
    monkeypatch.setenv("GITHUB_SHA", "abc123")
    monkeypatch.setattr(check.urllib.request, "urlopen", urlopen)

    check._push_status("repair: msiexec /fa starting")

    ((url, body, timeout),) = sent
    assert url == "https://api.github.com/repos/iffiX/neutrino/statuses/abc123"
    assert body == {
        "state": "pending",
        "context": "client_windows check",
        "description": "repair: msiexec /fa starting",
    }
    assert timeout == check.CHECK_STATUS_TIMEOUT_S


def test_a_status_that_cannot_be_sent_never_fails_the_step(check, monkeypatch):
    def refuse(request, timeout):
        raise OSError("network is down")

    monkeypatch.setenv("GITHUB_TOKEN", "t0ken")
    monkeypatch.setenv("GITHUB_REPOSITORY", "iffiX/neutrino")
    monkeypatch.setenv("GITHUB_SHA", "abc123")
    monkeypatch.setattr(check.urllib.request, "urlopen", refuse)

    check._push_status("repair: planting the relaunch task")


def test_no_token_sends_no_status(check, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)

    def unexpected(request, timeout):
        raise AssertionError("nothing is sent")

    monkeypatch.setattr(check.urllib.request, "urlopen", unexpected)

    check._push_status("install: starting")


@pytest.mark.parametrize(
    "machine, declared, is_passing",
    [
        ("arm64", ["arm64", "x86_64"], True),
        ("x86_64", ["x86_64"], True),
        ("arm64", ["x86_64"], False),
        ("arm64", None, False),
    ],
)
def test_the_hub_entry_must_declare_the_runners_architecture_first(
    check, monkeypatch, tmp_path, machine, declared, is_passing
):
    import plistlib

    information = {"CFBundleExecutable": "Neutrino Hub"}
    if declared is not None:
        information["LSArchitecturePriority"] = declared
    plist = tmp_path / "Info.plist"
    plist.write_bytes(plistlib.dumps(information))
    monkeypatch.setattr(check, "HUB_MACOS_APP_INFO", plist)
    monkeypatch.setattr(check.platform, "machine", lambda: machine)

    if is_passing:
        check._check_hub_macos_entry()
    else:
        with pytest.raises(SystemExit):
            check._check_hub_macos_entry()


def _macos_hub_check(check, monkeypatch, tmp_path, rm_codes):
    """Run the macOS hub check with every system call faked. ``rm`` exits
    each of ``rm_codes`` in turn and 1 after them."""
    ran = []
    codes = list(rm_codes)

    def run(command, **kwargs):
        ran.append(list(command))
        if command[:3] == ["sudo", "rm", "-rf"]:
            return SimpleNamespace(returncode=codes.pop(0) if codes else 1)
        if command[:2] == ["sudo", "find"]:
            return SimpleNamespace(returncode=0, stdout=f"{command[2]}/state/x\n")
        return SimpleNamespace(returncode=0, stdout="")

    plist = tmp_path / "com.neutrino.hub.plist"
    plist.write_text("")
    monkeypatch.setattr(check, "HUB_MACOS_PLIST", plist)
    monkeypatch.setattr(check, "_require_host", lambda platform, name: None)
    monkeypatch.setattr(check, "_answer", lambda command: "state = running")
    monkeypatch.setattr(check, "check_frpc", lambda answer: None)
    monkeypatch.setattr(check, "check_go_programs", lambda *arguments: None)
    monkeypatch.setattr(check, "_is_job_loaded", lambda job: True)
    monkeypatch.setattr(check, "_check_hub_macos_entry", lambda: None)
    monkeypatch.setattr(check, "_wait_for_wizard", lambda: None)
    monkeypatch.setattr(check, "_set_up_hub", lambda nhub, **account: "pw-panel")
    monkeypatch.setattr(check, "_wait_for_panel", lambda: None)
    monkeypatch.setattr(
        check,
        "check_hub_plugins",
        lambda password, system: ran.append(["plugins", password, system]),
    )
    monkeypatch.setattr(check, "_wait_for_job_gone", lambda job: True)
    monkeypatch.setattr(
        check, "_run_install_script", lambda package, command: ran.append(command)
    )
    monkeypatch.setattr(check.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(check.subprocess, "run", run)
    check.check_hub_macos(tmp_path / "hub.pkg")
    return ran


def test_a_macos_hub_removal_that_meets_a_new_file_is_tried_again(
    check, monkeypatch, tmp_path
):
    ran = _macos_hub_check(check, monkeypatch, tmp_path, rm_codes=[1, 0])

    removals = [command for command in ran if command[:3] == ["sudo", "rm", "-rf"]]
    assert len(removals) == 2
    assert ran[-1][-2:] == [str(check.INSTALL_SCRIPTS_DIR / "install.sh"), "hub"]


def test_a_macos_hub_leftover_that_outlives_every_removal_fails_naming_it(
    check, monkeypatch, tmp_path
):
    with pytest.raises(SystemExit) as failed:
        _macos_hub_check(check, monkeypatch, tmp_path, rm_codes=[])

    assert "/Library/Application Support/Neutrino/hub/state/x" in str(failed.value)


def test_an_msiexec_that_hangs_ends_the_check_with_a_snapshot(
    check, monkeypatch, tmp_path
):
    snapshots = []

    def hang(command, **kwargs):
        assert kwargs["timeout"] == check.CHECK_MSIEXEC_TIMEOUT_S
        raise check.subprocess.TimeoutExpired(command, kwargs["timeout"])

    monkeypatch.setattr(check.subprocess, "run", hang)
    monkeypatch.setattr(check, "_snapshot", lambda: snapshots.append(1))

    with pytest.raises(SystemExit, match="msiexec /fa ran past"):
        check._msiexec("/fa", tmp_path / "client.msi", tmp_path / "repair.log")

    assert snapshots == [1]


@pytest.mark.parametrize("helper", ["_answer", "_powershell"])
def test_a_command_that_hangs_ends_the_check_with_a_snapshot(
    check, monkeypatch, helper
):
    snapshots = []

    def hang(command, **kwargs):
        assert kwargs["timeout"] == check.CHECK_COMMAND_TIMEOUT_S
        raise check.subprocess.TimeoutExpired(command, kwargs["timeout"])

    monkeypatch.setattr(check.subprocess, "run", hang)
    monkeypatch.setattr(check, "_snapshot", lambda: snapshots.append(1))

    with pytest.raises(SystemExit, match="ran past"):
        getattr(check, helper)(["schtasks", "/query"] if helper == "_answer" else "x")

    assert snapshots == [1]


def test_a_snapshot_that_cannot_run_does_not_fail_the_check(check, monkeypatch, capsys):
    def refuse(command, **kwargs):
        raise OSError("no such program")

    monkeypatch.setattr(check.subprocess, "run", refuse)

    check._snapshot()

    assert "no snapshot: no such program" in capsys.readouterr().out


@pytest.fixture
def watched(check, monkeypatch):
    """The watchdog with time, the network, snapshots and the exit scripted."""
    events = []
    monkeypatch.setattr(check, "CHECK_NETWORK_EVERY_S", 0)
    monkeypatch.setattr(check, "_snapshot", lambda: events.append("snapshot"))
    monkeypatch.setattr(check.os, "_exit", lambda status: events.append(status))
    monkeypatch.setattr(check, "CHECK_RESCUES", [lambda: events.append("rescue")])
    return events


def test_the_watchdog_ends_a_check_past_its_limit_after_its_rescues(
    check, monkeypatch, watched
):
    monkeypatch.setattr(check, "CHECK_LIMIT_S", 0)
    monkeypatch.setattr(check, "_is_network_up", lambda: True)

    check._watchdog()

    assert watched == ["snapshot", "rescue", "snapshot", 1]


def test_a_network_gone_three_probes_in_a_row_ends_the_check(
    check, monkeypatch, watched, capsys
):
    answers = iter([True, False, True, False, False, False, True])
    monkeypatch.setattr(check, "CHECK_LIMIT_S", 3600)
    monkeypatch.setattr(check, "_is_network_up", lambda: next(answers))

    check._watchdog()

    assert watched == ["snapshot", "rescue", "snapshot", 1]
    out = capsys.readouterr().out
    assert "did not answer (3 in a row)" in out
    assert "the network is gone" in out
    assert "network after the rescues: up" in out


def test_a_rescue_stops_the_clients_services_before_it_removes_the_package(
    check, monkeypatch, tmp_path
):
    commands = []

    def run(command, **kwargs):
        commands.append(command[:3])
        assert kwargs["timeout"]
        return check.subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(check.subprocess, "run", run)

    check._remove_windows_package(
        tmp_path / "client.msi", services=check.CLIENT_WINDOWS_SERVICES
    )

    assert commands == [
        ["sc.exe", "stop", "NeutrinoClientNetbird"],
        ["sc.exe", "stop", "NeutrinoClientDaemon"],
        ["sc.exe", "stop", "NeutrinoClientEasytier"],
        ["sc.exe", "stop", "NeutrinoClientFiles"],
        ["msiexec", "/x", str(tmp_path / "client.msi")],
    ]


@pytest.mark.parametrize("owner", ["S-1-5-32-544", "S-1-5-18", "S-1-5-21-1-2-3-1001"])
def test_a_data_tree_owned_by_another_account_fails_the_check(
    check, monkeypatch, tmp_path, owner
):
    asked = []

    def powershell(script):
        asked.append(script)
        return owner

    monkeypatch.setattr(check, "CLIENT_WINDOWS_DATA", tmp_path)
    monkeypatch.setattr(check, "_powershell", powershell)

    if owner in check.WINDOWS_DATA_OWNERS:
        check._check_client_windows_owners()
        assert len(asked) == len(check.CLIENT_WINDOWS_DATA_FOLDERS) + len(
            check.CLIENT_WINDOWS_DATA_LEFTOVERS
        )
        assert f"-LiteralPath '{tmp_path / 'state'}'" in asked[1]
    else:
        with pytest.raises(SystemExit, match="is owned by S-1-5-21-1-2-3-1001"):
            check._check_client_windows_owners()


def test_the_check_leaves_a_folder_as_this_accounts(check, monkeypatch, tmp_path):
    commands = []
    folder = tmp_path / "Neutrino" / "hub"
    monkeypatch.setattr(check, "_answer", commands.append)
    monkeypatch.setenv("USERNAME", "runner")

    check._plant_windows_folder(folder)

    assert (folder / "planted.txt").is_file()
    assert commands == [
        ["icacls", str(folder / "planted.txt"), "/setowner", "runner"],
        ["icacls", str(folder), "/setowner", "runner"],
    ]


def test_the_check_leaves_what_an_earlier_build_would_have(
    check, monkeypatch, tmp_path
):
    """Both folders closed before anything is made under the data folder,
    each leftover file with its own grant, and the whole tree the
    administrators' own."""
    commands = []
    data = tmp_path / "ProgramData" / "Neutrino" / "client"
    monkeypatch.setattr(check, "CLIENT_WINDOWS_DATA", data)
    monkeypatch.setattr(
        check,
        "_answer",
        lambda command: commands.append(
            command + [sorted(path.name for path in data.rglob("*"))]
        ),
    )

    check._plant_client_windows_leftovers()

    owner, closed = ["/setowner", "*S-1-5-32-544"], ["/inheritance:r", "/grant:r"]
    grants = ["*S-1-5-18:(OI)(CI)F", "*S-1-5-32-544:(OI)(CI)F"]
    files = ["earlier_build.log", "earlier_build.txt", "log", "state"]
    assert commands == [
        ["icacls", str(data.parent), *owner, []],
        ["icacls", str(data.parent), *closed, *grants, "*S-1-5-32-545:RX", []],
        ["icacls", str(data), *owner, []],
        ["icacls", str(data), *closed, *grants, []],
        [
            "icacls",
            str(data / "log" / "earlier_build.log"),
            "/grant",
            "*S-1-5-32-545:R",
            ["earlier_build.log", "log"],
        ],
        [
            "icacls",
            str(data / "state" / "earlier_build.txt"),
            "/grant",
            "*S-1-5-32-545:R",
            files,
        ],
        ["icacls", str(data), *owner, "/T", files],
    ]


def test_the_check_leaves_a_folder_as_the_administrators_open_to_every_person(
    check, monkeypatch, tmp_path
):
    commands = []
    folder = tmp_path / "Neutrino"
    monkeypatch.setattr(check, "_answer", commands.append)

    check._plant_windows_open_folder(folder)

    assert (folder / "planted.txt").is_file()
    assert commands == [
        ["icacls", str(folder), "/setowner", "*S-1-5-32-544"],
        ["icacls", str(folder), "/grant", "*S-1-5-32-545:(OI)(CI)M"],
    ]


def test_the_check_leaves_a_folder_as_an_install_does(check, monkeypatch, tmp_path):
    commands = []
    folder = tmp_path / "Neutrino"
    monkeypatch.setattr(check, "_answer", commands.append)

    check._leave_windows_folder(folder, check.WINDOWS_DATA_PARENT_GRANTS)

    assert folder.is_dir()
    assert commands == [
        ["icacls", str(folder), "/setowner", "*S-1-5-32-544"],
        [
            "icacls",
            str(folder),
            "/inheritance:r",
            "/grant:r",
            "*S-1-5-18:(OI)(CI)F",
            "*S-1-5-32-544:(OI)(CI)F",
            "*S-1-5-32-545:RX",
        ],
    ]


def test_a_data_folder_set_aside_is_found_alone_or_with_the_folder_above_it(
    check, tmp_path
):
    """A Neutrino folder set aside without the data folder in it, and
    another package's folder set aside, are not the data folder's."""
    parent = tmp_path / "Neutrino"
    (parent / "agent").mkdir(parents=True)
    (parent / "client.set_aside_89ab").mkdir()
    (tmp_path / "Neutrino.set_aside_0000").mkdir()

    assert check._windows_asides(parent / "agent") == []

    (parent / "agent.set_aside_0123").mkdir()
    (tmp_path / "Neutrino.set_aside_4567" / "agent").mkdir(parents=True)

    assert check._windows_asides(parent / "agent") == [
        str(tmp_path / "Neutrino.set_aside_4567" / "agent"),
        str(parent / "agent.set_aside_0123"),
    ]


DESCRIPTOR = "O:BAG:SYD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;;0x1200a9;;;BU)"


@pytest.mark.parametrize(
    "descriptor, said",
    [
        (DESCRIPTOR, ""),
        (DESCRIPTOR.replace("O:BA", "O:SY"), ""),
        ("O:BAG:DUD:P(A;;0x1200a9;;;BU)(A;OICI;FA;;;BA)(A;OICI;FA;;;SY)", ""),
        (DESCRIPTOR.replace("O:BA", "O:S-1-5-21-1-2-3-1001"), "is owned by S-1-5-21"),
        (DESCRIPTOR.replace("D:PAI", "D:AI"), "takes its access list from ProgramData"),
        (DESCRIPTOR + "(A;OICI;FA;;;S-1-5-21-1-2-3-1001)", "grants (A;OICI;FA;;;SY)"),
        (DESCRIPTOR.replace("(A;;0x1200a9;;;BU)", "(A;CI;0x1201bf;;;BU)"), "grants "),
        (DESCRIPTOR.replace("(A;OICI;FA;;;SY)", ""), "grants (A;OICI;FA;;;BA)"),
        ("", "has the descriptor "),
    ],
)
def test_the_neutrino_folder_is_the_installs_with_its_whole_access_list(
    check, descriptor, said
):
    problem = check.windows_data_parent_problem(descriptor)

    assert (said in problem) if said else problem == ""


def test_the_neutrino_folder_with_another_descriptor_fails_the_check(
    check, monkeypatch, tmp_path
):
    monkeypatch.setattr(check, "WINDOWS_DATA_PARENT", tmp_path / "Neutrino")
    monkeypatch.setattr(
        check, "_powershell", lambda script: DESCRIPTOR.replace("D:PAI", "D:AI")
    )

    with pytest.raises(SystemExit, match="Neutrino takes its access list from"):
        check._check_windows_data_parent()


@pytest.mark.parametrize(
    "left, is_made_anew, said",
    [
        ("set aside, a new one made", True, ""),
        ("set aside", False, ""),
        ("kept", True, "kept"),
        ("nothing", False, "did not set"),
        ("set aside twice", False, "did not set"),
        ("set aside without its file", False, "did not set"),
        ("set aside as the administrators'", False, "for S-1-5-32-544"),
        ("set aside as the administrators', planted as theirs", False, ""),
        ("set aside", True, "no "),
        ("set aside, a new one made", False, "is there again"),
        ("set aside, another account's made", True, "is owned by S-1-5-21-1-2-3-1001"),
    ],
)
def test_a_planted_folder_is_set_aside_whole_and_not_adopted(
    check, monkeypatch, tmp_path, left, is_made_anew, said
):
    folder = tmp_path / "Neutrino" / "hub"
    folder.parent.mkdir()
    theirs, administrators = "S-1-5-21-1-2-3-1001", "S-1-5-32-544"
    owners = {}
    if left == "kept":
        folder.mkdir()
        (folder / "planted.txt").write_text("x")
    if left.startswith("set aside"):
        aside = folder.parent / "hub.set_aside_0123"
        aside.mkdir()
        if "without its file" not in left:
            (aside / "planted.txt").write_text("x")
        owners[aside] = administrators if "administrators'" in left else theirs
    if left == "set aside twice":
        (folder.parent / "hub.set_aside_4567").mkdir()
    if "made" in left:
        folder.mkdir()
        owners[folder] = theirs if "another account's made" in left else "S-1-5-18"
    monkeypatch.setattr(
        check, "_powershell", lambda script: owners[Path(script.split("'")[1])]
    )

    is_another_accounts = "planted as theirs" not in left
    if said:
        with pytest.raises(SystemExit) as raised:
            check._check_windows_folder_set_aside(
                folder,
                is_made_anew=is_made_anew,
                is_another_accounts=is_another_accounts,
            )
        assert said in str(raised.value)
    else:
        check._check_windows_folder_set_aside(
            folder, is_made_anew=is_made_anew, is_another_accounts=is_another_accounts
        )


def test_the_hub_installs_over_a_planted_neutrino_folder(check, monkeypatch, tmp_path):
    done = []
    monkeypatch.setattr(check, "_require_host", lambda *_: None)
    monkeypatch.setattr(check, "_set_runner_password", lambda account: "x")
    monkeypatch.setattr(check, "_plant_windows_open_folder", done.append)
    monkeypatch.setattr(check, "_print_log", lambda *_: None)
    monkeypatch.setattr(
        check, "_msiexec", lambda action, msi, log: done.append(action) or 1603
    )

    with pytest.raises(SystemExit, match="the hub did not install"):
        check.check_hub_windows(tmp_path / "hub.msi")

    assert done == [check.WINDOWS_DATA_PARENT, "/i"]


def test_the_client_installs_over_what_the_check_planted(check, monkeypatch, tmp_path):
    done = []
    monkeypatch.setattr(check, "_note", lambda text: None)
    monkeypatch.setattr(check, "CHECK_RESCUES", [])
    monkeypatch.setattr(check, "CLIENT_WINDOWS_FOLDER", tmp_path)
    monkeypatch.setattr(check, "_phase_log", lambda phase: tmp_path / "install.log")
    monkeypatch.setattr(check, "_print_log", lambda *_: None)
    monkeypatch.setattr(
        check, "_plant_client_windows_leftovers", lambda: done.append("leftovers")
    )
    monkeypatch.setattr(check, "_plant_windows_folder", done.append)
    monkeypatch.setattr(
        check, "_plant_client_windows_link", lambda: done.append("link")
    )
    monkeypatch.setattr(
        check, "_plant_client_windows_earlier_services", lambda: done.append("services")
    )
    monkeypatch.setattr(
        check, "_msiexec", lambda action, msi, log: done.append(action) or 1603
    )

    with pytest.raises(SystemExit, match="the client did not install"):
        check._client_windows_install(tmp_path / "client.msi")

    assert done == [
        "leftovers",
        check.CLIENT_WINDOWS_DATA_PLANTED,
        "link",
        "services",
        "/i",
    ]


def test_the_check_plants_a_junction_and_fails_one_the_install_left_or_followed(
    check, monkeypatch, tmp_path
):
    commands = []
    data, target = tmp_path / "data", tmp_path / "target"
    (data / "state").mkdir(parents=True)
    monkeypatch.setattr(check, "CLIENT_WINDOWS_DATA", data)
    monkeypatch.setattr(check, "CLIENT_WINDOWS_DATA_LINK_TARGET", target)
    monkeypatch.setattr(check, "_answer", commands.append)
    link = data / "state" / "earlier_link"

    check._plant_client_windows_link()

    assert commands == [["cmd", "/c", "mklink", "/J", str(link), str(target)]]
    assert (target / "kept.txt").is_file()
    check._check_client_windows_link()
    link.symlink_to(target)
    with pytest.raises(SystemExit, match="is still there after the install"):
        check._check_client_windows_link()
    link.unlink()
    (target / "kept.txt").unlink()
    with pytest.raises(SystemExit, match="through the link"):
        check._check_client_windows_link()


def test_the_check_plants_a_stopped_service_under_each_earlier_name(check, monkeypatch):
    commands = []
    monkeypatch.setattr(check, "_answer", commands.append)

    check._plant_client_windows_earlier_services()

    program = check.CLIENT_WINDOWS_EARLIER_SERVICE_PROGRAM
    assert commands == [
        ["sc.exe", "create", name, "binPath=", program, "start=", "demand"]
        for name in ("NeutrinoClientEasytier", "NeutrinoClientFiles")
    ]
    assert program.replace("\\", "/").endswith("System32/svchost.exe")


def test_an_earlier_service_left_after_the_install_fails_the_check(
    check, monkeypatch, tmp_path
):
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "packet.dll").write_bytes(b"")
    listed = check.os.listdir

    def listdir(path):
        if str(path) == "\\\\.\\pipe\\":
            return [check.CLIENT_WINDOWS_DAEMON_PIPE]
        return listed(path)

    monkeypatch.setattr(check, "CLIENT_WINDOWS_FOLDER", tmp_path)
    monkeypatch.setattr(check, "_answer", lambda command: "0.7.6")
    monkeypatch.setattr(check, "check_go_programs", lambda *_: None)
    monkeypatch.setattr(check, "_note", lambda text: None)
    monkeypatch.setattr(
        check.subprocess, "run", lambda *_, **__: SimpleNamespace(returncode=1)
    )
    monkeypatch.setattr(check, "_machine_path", lambda: "C:\\x;C:\\Neutrino\\client")
    monkeypatch.setattr(check, "_wait_for_service", lambda name, is_running: True)
    monkeypatch.setattr(check.os, "listdir", listdir)
    monkeypatch.setattr(
        check, "_service_exists", lambda name: name == "NeutrinoClientFiles"
    )

    with pytest.raises(SystemExit, match="NeutrinoClientFiles outlived the install"):
        check._client_windows_installed(tmp_path / "client.msi")


def test_a_check_with_no_rescue_is_not_ended_by_the_network(
    check, monkeypatch, watched
):
    monkeypatch.setattr(check, "CHECK_RESCUES", [])
    monkeypatch.setattr(check, "CHECK_LIMIT_S", 0.05)
    monkeypatch.setattr(check, "CHECK_NETWORK_EVERY_S", 0.01)
    probes = []
    monkeypatch.setattr(check, "_is_network_up", lambda: probes.append(1) or False)
    monkeypatch.setattr(check, "CHECK_STARTED", check.time.monotonic())

    check._watchdog()

    assert probes == [1]
    assert watched[-1] == 1


# --- RustDesk in the agent's own folder, registered by nothing ---


def test_the_linux_agent_check_looks_for_the_copy_and_no_registration(
    check, monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setattr(
        check.shutil,
        "which",
        lambda name: "/usr/bin/docker" if name == "docker" else None,
    )
    monkeypatch.setattr(
        check.subprocess,
        "run",
        _fake_container_run(
            "go program: /opt/neutrino/agent/bin/neutrino_transport 0.5.0\n"
            "go program: /opt/neutrino/agent/bin/neutrino_ssh_server 0.5.0\n"
            "nagent 0.5.0\n",
            calls,
        ),
    )
    package = tmp_path / "neutrino-agent_0.5.0_amd64.deb"
    package.write_bytes(b"deb")

    check.check_linux(package)

    script = calls[0][-1]
    assert check.AGENT_LINUX_RUSTDESK_CHECK in script
    assert script.index(check.AGENT_LINUX_RUSTDESK_CHECK) < script.index(
        "nagent --version"
    )
    assert (
        ' && echo "go program: /opt/neutrino/agent/bin/neutrino_ssh_server '
        '$(/opt/neutrino/agent/bin/neutrino_ssh_server --version)"'
    ) in script


@pytest.mark.parametrize(
    "present, said",
    [
        (("copy",), ""),
        ((), "the agent's package laid down no "),
        (("copy", "unit"), "the agent's package installed "),
        (("copy", "link"), "the agent's package installed "),
    ],
)
def test_the_linux_rustdesk_check_says_what_is_wrong(check, tmp_path, present, said):
    copy = tmp_path / "usr/lib/neutrino/agent/rustdesk/rustdesk"
    unit = tmp_path / "lib/systemd/system/rustdesk.service"
    link = tmp_path / "usr/bin/rustdesk"
    if "copy" in present:
        copy.parent.mkdir(parents=True)
        copy.write_text("")
        copy.chmod(0o755)
    for name, path in (("unit", unit), ("link", link)):
        if name in present:
            path.parent.mkdir(parents=True)
            path.write_text("")
    snippet = check.AGENT_LINUX_RUSTDESK_CHECK
    for absolute in (check.AGENT_LINUX_RUSTDESK, *check.AGENT_LINUX_RUSTDESK_ABSENT):
        snippet = snippet.replace(absolute, str(tmp_path) + absolute)

    result = subprocess.run(["sh", "-c", snippet], capture_output=True, text=True)

    assert (result.returncode == 0) is (not said)
    assert result.stderr.startswith(said)


def test_the_linux_check_asks_the_client_package_for_its_unit_and_no_earlier_file(
    check, monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setattr(check.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(
        check.subprocess,
        "run",
        _fake_container_run(
            "go program: /opt/neutrino/client/bin/neutrino_transport 0.7.6\n"
            "nclient 0.7.6\n",
            calls,
        ),
    )
    package = tmp_path / "neutrino-client_0.7.6_amd64.deb"
    package.write_bytes(b"deb")

    check.check_linux(package)

    script = calls[0][-1]
    assert check.CLIENT_LINUX_CHECK in script
    assert script.index(check.CLIENT_LINUX_CHECK) < script.index("nclient --version")
    assert check.AGENT_LINUX_RUSTDESK_CHECK not in script


@pytest.mark.parametrize(
    "present, said",
    [
        (("unit",), ""),
        ((), "the client's package laid down no "),
        (("unit", "earlier_unit"), "the client's package installed "),
        (("unit", "helper"), "the client's package installed "),
        (("unit", "action"), "the client's package installed "),
    ],
)
def test_the_linux_client_check_says_what_is_wrong(check, tmp_path, present, said):
    paths = dict(
        zip(
            ("unit", "earlier_unit", "helper", "action"),
            (check.CLIENT_LINUX_UNIT, *check.CLIENT_LINUX_ABSENT),
        )
    )
    snippet = check.CLIENT_LINUX_CHECK
    for name, absolute in paths.items():
        snippet = snippet.replace(absolute, str(tmp_path) + absolute)
        if name in present:
            path = tmp_path / absolute.lstrip("/")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.mkdir() if name == "helper" else path.write_text("")

    result = subprocess.run(["sh", "-c", snippet], capture_output=True, text=True)

    assert (result.returncode == 0) is (not said)
    assert result.stderr.startswith(said)


@pytest.mark.parametrize(
    "options, said",
    [
        ({}, ""),
        ({"is_copy_there": False}, "the agent's .msi laid down no "),
        ({"answer": "NotSigned False False"}, "signature is NotSigned"),
        ({"is_service_there": True}, "registered RustDesk's service"),
        ({"answer": "Valid True False"}, "left RustDesk's uninstall entry"),
        ({"is_standard_folder_there": True}, "installed "),
        ({"answer": "Valid False True"}, "a RustDesk process runs"),
    ],
)
def test_the_windows_rustdesk_check_says_what_is_wrong(check, options, said):
    given = {
        "is_copy_there": True,
        "answer": "Valid False False",
        "is_service_there": False,
        "is_standard_folder_there": False,
        **options,
    }

    problem = check.windows_rustdesk_problem(**given)

    assert (said in problem) if said else problem == ""
    assert bool(problem) == bool(said)


def test_the_windows_agent_has_one_service_of_its_own(check):
    assert check.AGENT_WINDOWS_SERVICES == ("neutrino_agent",)
    assert str(check.AGENT_WINDOWS_RUSTDESK).endswith("agent/rustdesk/rustdesk.exe")


def test_the_macos_check_finds_no_copy_where_none_was_laid(
    check, monkeypatch, tmp_path
):
    monkeypatch.setattr(
        check, "AGENT_MACOS_RUSTDESK_APP", str(tmp_path / "RustDesk.app")
    )

    assert check._macos_rustdesk_problem().startswith("the agent's .pkg laid down no ")


def test_every_msiexec_of_a_check_suppresses_the_restart_by_its_property_too(
    check, monkeypatch, tmp_path
):
    """``/norestart`` is not applied to every form of the command; the
    property is, and a restart takes the runner away."""
    commands = []

    def run(command, **kwargs):
        commands.append(command)
        return check.subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(check.subprocess, "run", run)

    check._msiexec(
        "/i",
        tmp_path / "client.msi",
        tmp_path / "repair.log",
        properties=check.CLIENT_WINDOWS_REPAIR_PROPERTIES,
    )
    check._remove_windows_package(tmp_path / "client.msi")

    repair, removal = commands
    assert repair[:5] == [
        "msiexec",
        "/i",
        str(tmp_path / "client.msi"),
        "REINSTALL=ALL",
        "REINSTALLMODE=vomus",
    ]
    for command in (repair, removal):
        assert "REBOOT=ReallySuppress" in command and "/norestart" in command
        assert not any(word.startswith("/f") for word in command)


@pytest.mark.parametrize("code", [3010, 1641])
def test_an_msiexec_that_wants_a_restart_fails_with_what_held_a_file(
    check, monkeypatch, tmp_path, capsys, code
):
    log = tmp_path / "repair.log"
    log.write_text(
        "Info 1603. The file C:\\Program Files\\Neutrino\\client\\bin\\netbird.exe "
        "is being held in use.  Close that application and retry.\n"
        "an unrelated line\n"
    )
    monkeypatch.setattr(
        check.subprocess,
        "run",
        lambda command, **kwargs: check.subprocess.CompletedProcess(command, code),
    )

    with pytest.raises(SystemExit, match=f"wants a restart \\(exit {code}\\)"):
        check._msiexec("/i", tmp_path / "client.msi", log)

    out = capsys.readouterr().out
    assert "netbird.exe is being held in use" in out
    assert "an unrelated line" not in out


def test_a_file_of_ours_left_for_the_next_restart_fails_the_check(check, monkeypatch):
    monkeypatch.setattr(
        check,
        "_pending_renames",
        lambda: [
            "\\??\\C:\\Windows\\Temp\\other.tmp",
            "",
            "\\??\\C:\\Program Files\\Neutrino\\client\\bin\\netbird.exe",
        ],
    )

    with pytest.raises(SystemExit, match="netbird.exe"):
        check._check_no_pending_rename()


def test_someone_elses_pending_rename_does_not_fail_the_check(check, monkeypatch):
    monkeypatch.setattr(
        check, "_pending_renames", lambda: ["\\??\\C:\\Windows\\Temp\\other.tmp"]
    )

    check._check_no_pending_rename()


def test_each_earlier_package_is_a_released_msi_of_a_windows_target(check):
    """The hub has no Windows package before 0.5.0, so it has no earlier one."""
    assert set(check.PACKAGING_EARLIER_PACKAGES) == {"agent_windows", "client_windows"}
    for asset, digest in check.PACKAGING_EARLIER_PACKAGES.values():
        assert asset.endswith(f"-{check.PACKAGING_EARLIER_VERSION}-windows-amd64.msi")
        assert len(digest) == 64


def test_an_earlier_package_is_fetched_from_its_release_and_its_hash_checked(
    check, monkeypatch, tmp_path
):
    body = b"the earlier msi"
    asked = []

    def urlopen(url, timeout):
        asked.append(url)
        return io.BytesIO(body)

    monkeypatch.setattr(check.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(
        check,
        "PACKAGING_EARLIER_PACKAGES",
        {"agent_windows": ("old.msi", hashlib.sha256(body).hexdigest())},
    )

    found = check.fetch_earlier("agent_windows", tmp_path)

    assert found.read_bytes() == body
    assert asked == [
        "https://github.com/iffiX/neutrino/releases/download/"
        f"v{check.PACKAGING_EARLIER_VERSION}/old.msi"
    ]


def test_an_earlier_package_is_fetched_again_after_a_504(check, monkeypatch, tmp_path):
    body = b"the earlier msi"
    asked = []

    def urlopen(url, timeout):
        asked.append(url)
        if len(asked) == 1:
            raise urllib.error.HTTPError(url, 504, "Gateway Time-out", {}, None)
        return io.BytesIO(body)

    monkeypatch.setattr(check.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(check.download.time, "sleep", lambda s: None)
    monkeypatch.setattr(
        check,
        "PACKAGING_EARLIER_PACKAGES",
        {"agent_windows": ("old.msi", hashlib.sha256(body).hexdigest())},
    )

    assert check.fetch_earlier("agent_windows", tmp_path).read_bytes() == body
    assert len(asked) == 2


def test_an_earlier_package_whose_hash_differs_is_refused_and_deleted(
    check, monkeypatch, tmp_path
):
    monkeypatch.setattr(
        check.urllib.request, "urlopen", lambda url, timeout: io.BytesIO(b"other")
    )
    monkeypatch.setattr(
        check, "PACKAGING_EARLIER_PACKAGES", {"agent_windows": ("old.msi", "0" * 64)}
    )

    with pytest.raises(SystemExit, match="not the pinned"):
        check.fetch_earlier("agent_windows", tmp_path)

    assert not (tmp_path / "old.msi").exists()


def test_an_agent_that_cannot_install_over_the_earlier_one_fails_the_check(
    check, monkeypatch, tmp_path
):
    """A fault in the upgrade's sequence ends msiexec with 1603, and the
    check ends before its fresh install."""
    done = []
    monkeypatch.setattr(check, "_require_host", lambda *_: None)
    monkeypatch.setattr(check, "_install_earlier", done.append)
    monkeypatch.setattr(check, "RUSTDESK_WINDOWS_FOLDER", tmp_path)
    monkeypatch.setattr(check, "_service_exists", lambda name: True)
    monkeypatch.setattr(check, "_print_log", lambda *_: None)

    def msiexec(action, msi, log, is_restart_accepted=False):
        done.append((action, msi.name))
        return 1603

    monkeypatch.setattr(check, "_msiexec", msiexec)

    with pytest.raises(SystemExit, match="did not install over its 0.4.0"):
        check.check_agent_windows(tmp_path / "agent.msi")

    assert done == ["agent_windows", ("/i", "agent.msi")]


def test_an_earlier_agent_that_left_no_rustdesk_fails_the_check(
    check, monkeypatch, tmp_path
):
    monkeypatch.setattr(check, "_require_host", lambda *_: None)
    monkeypatch.setattr(check, "_install_earlier", lambda target: None)
    monkeypatch.setattr(check, "RUSTDESK_WINDOWS_FOLDER", tmp_path / "RustDesk")
    monkeypatch.setattr(check, "_service_exists", lambda name: False)
    monkeypatch.setattr(check, "SERVICE_WAIT_S", 0.2)
    monkeypatch.setattr(check, "SERVICE_POLL_S", 0.05)

    with pytest.raises(SystemExit, match="left no"):
        check.check_agent_windows(tmp_path / "agent.msi")


def test_the_upgrade_waits_for_the_earlier_agents_rustdesk_to_appear(
    check, monkeypatch, tmp_path
):
    """Upstream's installer lays RustDesk down after the earlier agent's own
    msiexec has returned."""
    folder = tmp_path / "RustDesk"
    looks = []
    monkeypatch.setattr(check, "RUSTDESK_WINDOWS_FOLDER", folder)
    monkeypatch.setattr(check, "SERVICE_WAIT_S", 5)
    monkeypatch.setattr(check, "SERVICE_POLL_S", 0.01)

    def service_exists(name):
        looks.append(name)
        if len(looks) == 3:
            folder.mkdir()
        return len(looks) >= 3

    monkeypatch.setattr(check, "_service_exists", service_exists)

    assert check._wait_for_earlier_rustdesk() is True
    assert len(looks) == 3


def test_an_install_over_an_earlier_package_may_want_a_restart_and_says_why(
    check, monkeypatch, tmp_path, capsys
):
    monkeypatch.setattr(
        check.subprocess,
        "run",
        lambda command, **kwargs: check.subprocess.CompletedProcess(command, 3010),
    )

    code = check._msiexec(
        "/i", tmp_path / "client.msi", tmp_path / "log", is_restart_accepted=True
    )

    assert code == 3010
    assert (
        "the earlier package's removal does not wait for its services"
        in capsys.readouterr().out
    )


def test_an_install_over_an_earlier_package_still_fails_a_forced_restart(
    check, monkeypatch, tmp_path
):
    monkeypatch.setattr(
        check.subprocess,
        "run",
        lambda command, **kwargs: check.subprocess.CompletedProcess(command, 1641),
    )

    with pytest.raises(SystemExit, match="wants a restart \\(exit 1641\\)"):
        check._msiexec(
            "/i", tmp_path / "client.msi", tmp_path / "log", is_restart_accepted=True
        )


def test_only_our_pending_renames_are_dropped_pair_by_pair(check):
    entries = [
        "\\??\\C:\\Windows\\Temp\\a.tmp",
        "",
        "\\??\\C:\\Program Files\\Neutrino\\client\\bin\\~netbird.tmp",
        "!\\??\\C:\\Program Files\\Neutrino\\client\\bin\\netbird.exe",
        "\\??\\C:\\Program Files\\Neutrino\\agent\\old.dll",
        "",
        "\\??\\C:\\Other\\b.tmp",
        "\\??\\C:\\Other\\b.dll",
        "",
    ]

    kept, dropped = check.without_ours(entries)

    assert kept == [
        "\\??\\C:\\Windows\\Temp\\a.tmp",
        "",
        "\\??\\C:\\Other\\b.tmp",
        "\\??\\C:\\Other\\b.dll",
    ]
    assert dropped == [
        "!\\??\\C:\\Program Files\\Neutrino\\client\\bin\\netbird.exe",
        "\\??\\C:\\Program Files\\Neutrino\\agent\\old.dll",
    ]


@pytest.fixture
def upgrade_box(check, monkeypatch, tmp_path):
    """msiexec recorded, 3010 for the install over the earlier package, the
    removal taking the folder; then the fresh install fails, ending the check."""
    done = []
    folder = tmp_path / "Neutrino" / "agent"
    monkeypatch.setattr(check, "_require_host", lambda *_: None)
    monkeypatch.setattr(check, "_install_earlier", done.append)
    monkeypatch.setattr(check, "RUSTDESK_WINDOWS_FOLDER", tmp_path)
    monkeypatch.setattr(check, "AGENT_WINDOWS_EARLIER_FOLDER", tmp_path / "none")
    monkeypatch.setattr(check, "AGENT_WINDOWS_FOLDER", folder)
    monkeypatch.setattr(check, "_wait_for_earlier_rustdesk", lambda: True)
    monkeypatch.setattr(check, "_wait_for_earlier_rustdesk_gone", lambda: True)
    monkeypatch.setattr(check, "WINDOWS_DATA_PARENT", tmp_path / "data" / "Neutrino")
    monkeypatch.setattr(
        check, "AGENT_WINDOWS_DATA", tmp_path / "data" / "Neutrino" / "agent"
    )
    monkeypatch.setattr(
        check,
        "_leave_windows_folder",
        lambda folder, grants: done.append([folder.name, *grants]),
    )
    monkeypatch.setattr(check, "_plant_windows_folder", done.append)
    monkeypatch.setattr(check, "_print_log", lambda *_: None)
    monkeypatch.setattr(
        check, "_drop_pending_renames_of_ours", lambda: done.append("drop") or []
    )
    codes = {(1, "/i"): 3010, (2, "/x"): 0, (3, "/i"): 1603}

    def msiexec(action, msi, log, is_restart_accepted=False):
        done.append((action, is_restart_accepted))
        if action == "/i":
            folder.mkdir(parents=True, exist_ok=True)
        else:
            folder.rmdir()
        return codes[(sum(isinstance(item, tuple) for item in done), action)]

    monkeypatch.setattr(check, "_msiexec", msiexec)
    return done


def test_the_agent_upgrade_may_owe_a_restart_and_the_fresh_install_starts_clean(
    check, upgrade_box, tmp_path
):
    with pytest.raises(SystemExit, match="the agent did not install \\(exit 1603\\)"):
        check.check_agent_windows(tmp_path / "agent.msi")

    assert upgrade_box == [
        "agent_windows",
        ("/i", True),
        ("/x", True),
        "drop",
        ["Neutrino", *check.WINDOWS_DATA_PARENT_GRANTS],
        check.AGENT_WINDOWS_DATA,
        ("/i", False),
    ]


def test_an_agent_upgrade_that_sets_the_earlier_tree_aside_fails_the_check(
    check, upgrade_box, tmp_path
):
    (check.WINDOWS_DATA_PARENT / "agent.set_aside_0123").mkdir(parents=True)

    with pytest.raises(
        SystemExit, match="the upgrade set aside .*agent.set_aside_0123"
    ):
        check.check_agent_windows(tmp_path / "agent.msi")

    assert upgrade_box == ["agent_windows", ("/i", True)]


def test_the_runners_windows_password_reaches_powershell_by_its_environment(
    check, monkeypatch, capsys
):
    ran = []

    class Finished:
        returncode = 0

    def run(command, **kwargs):
        ran.append((command, kwargs["env"]))
        return Finished()

    monkeypatch.setattr(check.subprocess, "run", run)

    password = check._set_runner_password("runneradmin")

    ((command, environment),) = ran
    assert password not in " ".join(command)
    assert environment["CHECK_ACCOUNT"] == "runneradmin"
    assert environment["CHECK_ACCOUNT_PASSWORD"] == password
    assert password not in capsys.readouterr().out
