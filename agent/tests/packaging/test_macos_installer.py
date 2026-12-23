"""What the agent's macOS installer carries, with every tool stood in for.

Neither the compiler nor Apple's tools run here, so what is asserted is the
package root the build lays out and the scripts it writes: the standalone
agent under Application Support, linked on the path and signed file by
file; RustDesk's app under Applications; the agent's LaunchDaemon running
``nagent run`` into its log; RustDesk's daemon and session agent; the
preinstall unloading and the postinstall loading all three; and the name the
release publishes it under.
"""

import os
import plistlib
import subprocess
from pathlib import Path

import pytest

import build_agent_macos
from neutrino_agent.constants import AGENT_DARWIN_LOG_PATH

MACH_O = b"\xcf\xfa\xed\xfe" + b"\0" * 12


@pytest.fixture
def laid_out(tmp_path, monkeypatch, go_programs):
    """The package root with the compile, the download, otool and codesign
    faked, and the Go programs of the target built as Mach-O files."""
    signed = []
    checked = []
    for program in (go_programs / "darwin-arm64").iterdir():
        program.write_bytes(MACH_O)

    def compile_standalone(python, entry, output_dir, binary_name, **kwargs):
        dist = output_dir / "entry.dist"
        dist.mkdir(parents=True)
        (dist / binary_name).write_bytes(b"\xcf\xfa\xed\xfe" + b"\0" * 12)
        (dist / "libpython3.13.dylib").write_bytes(b"\xcf\xfa\xed\xfe" + b"\0" * 12)
        (dist / "neutrino_agent").mkdir()
        (dist / "neutrino_agent" / "notes.txt").write_text("not code")
        return dist

    def stage_darwin_app(dest_dir, *, machine="aarch64"):
        app = dest_dir / "RustDesk.app" / "Contents" / "MacOS"
        app.mkdir(parents=True)
        (app / "RustDesk").write_bytes(b"\xcf\xfa\xed\xfe" + b"\0" * 12)
        return dest_dir / "RustDesk.app"

    monkeypatch.setattr(build_agent_macos, "_check_build_machine", lambda machine: None)
    monkeypatch.setattr(
        build_agent_macos, "_make_build_environment", lambda venv: Path("python3")
    )
    monkeypatch.setattr(
        build_agent_macos.nuitka_build, "compile_standalone", compile_standalone
    )
    monkeypatch.setattr(
        build_agent_macos.rustdesk_assets, "stage_darwin_app", stage_darwin_app
    )
    monkeypatch.setattr(
        build_agent_macos.pkg_build,
        "sign_ad_hoc",
        lambda path, identifier="": signed.append(path),
    )
    monkeypatch.setattr(
        build_agent_macos.pkg_build,
        "require_system_links",
        lambda directory: checked.append((directory, len(signed))),
    )

    staged = build_agent_macos._lay_out(tmp_path, "9.9.9", "arm64")
    return staged, signed, checked


def read_plist(root: Path, directory: str, label: str) -> dict:
    return plistlib.loads((root / directory / f"{label}.plist").read_bytes())


def test_the_agent_lands_under_application_support_linked_on_the_path(laid_out):
    staged, _signed, _checked = laid_out
    root = staged["root"]

    installed = root / "Library/Application Support/Neutrino/agent/app"
    assert (installed / "nagent").is_file()
    assert (installed / "licenses" / "rustdesk.txt").is_file()
    link = root / "usr/local/bin/nagent"
    assert link.is_symlink()
    assert (
        str(link.readlink()) == "/Library/Application Support/Neutrino/agent/app/nagent"
    )


def test_every_mach_o_file_is_signed_and_nothing_else(laid_out):
    staged, signed, _checked = laid_out
    installed = staged["root"] / "Library/Application Support/Neutrino/agent/app"

    assert sorted(path.name for path in signed) == [
        "libpython3.13.dylib",
        "nagent",
        "neutrino_ssh_server",
        "neutrino_transport",
    ]
    assert all(str(path).startswith(str(installed)) for path in signed)


def test_each_mach_o_file_is_signed_under_its_own_name(monkeypatch, tmp_path):
    (tmp_path / "bin").mkdir()
    for name in ("nagent", "bin/neutrino_ssh_server", "_blake2.so"):
        (tmp_path / name).write_bytes(MACH_O)
    (tmp_path / "notes.txt").write_text("not code")
    signed = {}
    monkeypatch.setattr(
        build_agent_macos.pkg_build,
        "sign_ad_hoc",
        lambda path, identifier="": signed.update({path.name: identifier}),
    )

    build_agent_macos._sign_tree(tmp_path)

    assert signed == {
        "_blake2.so": "com.neutrino.agent._blake2.so",
        "nagent": "com.neutrino.agent.nagent",
        "neutrino_ssh_server": "com.neutrino.agent.neutrino_ssh_server",
    }


def test_the_go_programs_lie_in_the_agents_bin_executable(laid_out):
    staged, _signed, _checked = laid_out
    bin_dir = staged["root"] / "Library/Application Support/Neutrino/agent/app/bin"

    for name in ("neutrino_transport", "neutrino_ssh_server"):
        assert (bin_dir / name).read_bytes() == MACH_O
        assert os.access(bin_dir / name, os.X_OK)


def test_a_mac_package_without_its_go_programs_stops_before_compiling(
    tmp_path, monkeypatch, go_programs
):
    (go_programs / "darwin-amd64" / "neutrino_ssh_server").unlink()
    monkeypatch.setattr(build_agent_macos, "_check_build_machine", lambda machine: None)
    monkeypatch.setattr(
        build_agent_macos,
        "_make_build_environment",
        lambda venv: pytest.fail("compiled with a Go program missing"),
    )

    with pytest.raises(SystemExit, match="darwin-amd64/neutrino_ssh_server"):
        build_agent_macos._lay_out(tmp_path, "9.9.9", "amd64")


def test_the_installed_tree_is_read_back_for_its_links_before_signing(laid_out):
    staged, _signed, checked = laid_out
    installed = staged["root"] / "Library/Application Support/Neutrino/agent/app"

    assert checked == [(installed, 0)]


def test_rustdesk_is_the_app_in_the_agents_own_folder_with_upstreams_signature(
    laid_out,
):
    """It is copied in after the ad hoc signing, which never touches it."""
    staged, signed, _checked = laid_out
    app = (
        staged["root"]
        / "Library/Application Support/Neutrino/agent/app/rustdesk/RustDesk.app"
    )

    assert (app / "Contents/MacOS/RustDesk").is_file()
    assert not any("RustDesk.app" in str(path) for path in signed)
    assert not (staged["root"] / "Applications").exists()


def test_the_agents_daemon_runs_nagent_run_into_its_log(laid_out):
    staged, _signed, _checked = laid_out

    job = read_plist(staged["root"], "Library/LaunchDaemons", "com.neutrino.agent")

    assert job["ProgramArguments"] == [
        "/Library/Application Support/Neutrino/agent/app/nagent",
        "run",
    ]
    assert job["StandardOutPath"] == "/Library/Logs/Neutrino/agent/agent.log"
    assert job["StandardErrorPath"] == "/Library/Logs/Neutrino/agent/agent.log"
    assert job["StandardOutPath"] == AGENT_DARWIN_LOG_PATH
    assert job["RunAtLoad"] is True
    assert job["KeepAlive"] is True
    assert job["EnvironmentVariables"] == {"LANG": "en_US.UTF-8"}


def test_the_package_installs_the_agents_job_and_no_job_of_rustdesks(laid_out):
    """The agent registers RustDesk's jobs when the hub's switch is on."""
    staged, _signed, _checked = laid_out
    root = staged["root"]

    assert sorted(path.name for path in (root / "Library/LaunchDaemons").iterdir()) == [
        "com.neutrino.agent.plist"
    ]
    assert not (root / "Library/LaunchAgents").exists()


def test_the_scripts_unload_the_agent_before_and_start_it_alone_after(laid_out):
    staged, _signed, _checked = laid_out
    scripts = staged["scripts"]

    preinstall = (scripts / "preinstall").read_text()
    postinstall = (scripts / "postinstall").read_text()

    assert "launchctl bootout system/com.neutrino.agent" in preinstall
    assert postinstall.startswith("#!/bin/sh\nstart_daemon() {")
    assert (
        "start_daemon com.neutrino.agent "
        "/Library/LaunchDaemons/com.neutrino.agent.plist || {\n" in postinstall
    )
    agent_start = postinstall.split("start_daemon com.neutrino.agent ")[1]
    assert agent_start.split("}")[0].rstrip().endswith("exit 1")
    assert "RustDesk" not in postinstall
    assert postinstall.index('mkdir -p "/Library/Logs/Neutrino/agent"') < (
        postinstall.index("start_daemon com.")
    )
    support = "/Library/Application Support/Neutrino/agent"
    assert f'chmod 700 "{support}/config"' in postinstall
    assert f'chmod 755 "{support}/state"' in postinstall
    for script in ("preinstall", "postinstall"):
        assert (scripts / script).stat().st_mode & 0o111


def test_the_package_is_named_the_way_the_release_publishes_it():
    assert build_agent_macos.pkg_name("0.4.0", "arm64") == (
        "neutrino-agent-0.4.0-macos-arm64.pkg"
    )
    assert build_agent_macos.pkg_name("0.4.0", "amd64") == (
        "neutrino-agent-0.4.0-macos-amd64.pkg"
    )
    assert build_agent_macos.macos_machine("arm64") == "arm64"
    assert build_agent_macos.macos_machine("x86_64") == "amd64"
    with pytest.raises(SystemExit):
        build_agent_macos.macos_machine("armhf")


def test_the_compiled_agent_carries_any_argument_vector(tmp_path, monkeypatch):
    """nagent step-down and nagent answer run another program's argument
    vector, `sh -c` included; the compiled program refuses -c and -m unless
    built without its self-execution guard."""
    compiled = []

    def compile_standalone(python, entry, output_dir, binary_name, **kwargs):
        compiled.append(kwargs["options"])
        return output_dir

    monkeypatch.setattr(
        build_agent_macos.nuitka_build, "compile_standalone", compile_standalone
    )

    build_agent_macos._compile(Path("python3"), tmp_path, tmp_path, "9.9.9")

    assert "--no-deployment-flag=self-execution" in compiled[0]
    assert "--include-package=neutrino_agent" in compiled[0]


def test_an_intel_package_carries_the_intel_rustdesk(tmp_path, monkeypatch):
    asked = []

    def compile_standalone(python, entry, output_dir, binary_name, **kwargs):
        dist = output_dir / "entry.dist"
        dist.mkdir(parents=True)
        (dist / binary_name).write_bytes(b"")
        return dist

    def stage_darwin_app(dest_dir, *, machine="aarch64"):
        asked.append(machine)
        return dest_dir / "RustDesk.app"

    monkeypatch.setattr(build_agent_macos, "_check_build_machine", lambda machine: None)
    monkeypatch.setattr(
        build_agent_macos, "_make_build_environment", lambda venv: Path("python3")
    )
    monkeypatch.setattr(
        build_agent_macos.nuitka_build, "compile_standalone", compile_standalone
    )
    monkeypatch.setattr(
        build_agent_macos.rustdesk_assets, "stage_darwin_app", stage_darwin_app
    )
    monkeypatch.setattr(
        build_agent_macos.pkg_build, "sign_ad_hoc", lambda path, identifier="": None
    )

    build_agent_macos._lay_out(tmp_path, "9.9.9", "amd64")

    assert asked == ["x86_64"]


def test_the_build_refuses_anything_but_a_mac(monkeypatch):
    monkeypatch.setattr(build_agent_macos.sys, "platform", "linux")

    with pytest.raises(SystemExit) as refused:
        build_agent_macos._check_build_machine("arm64")

    assert "Mac" in str(refused.value)


# --- an upgrade from the layout that installed RustDesk under /Applications ---

OLD_RECEIPT = """Applications/RustDesk.app
Applications/RustDesk.app/Contents
Applications/RustDesk.app/Contents/MacOS/RustDesk
Applications/RustDesk.app/Contents/MacOS/service
Library/Application Support/Neutrino/agent/app/nagent
Library/LaunchAgents/com.carriez.RustDesk_server.plist
Library/LaunchDaemons/com.carriez.RustDesk_service.plist
Library/LaunchDaemons/com.neutrino.agent.plist
"""

PROCESSES = """  101 /Applications/RustDesk.app/Contents/MacOS/RustDesk --server
  102 /bin/sh -c /Applications/RustDesk.app/Contents/MacOS/service
  103 /Applications/RustDesk.app/Contents/MacOS/RustDesk --connect 123456789
  104 /Library/Application Support/Neutrino/agent/app/rustdesk/RustDesk.app/Contents/MacOS/RustDesk --server
"""


def _preinstall_in(staged: dict, agent_dir: Path) -> str:
    """The preinstall the build wrote, with the agent's directory of the tree
    moved to ``agent_dir``, so nothing outside it is touched."""
    text = (
        (staged["scripts"] / "preinstall")
        .read_text()
        .replace(str(build_agent_macos.INSTALL_ROOT_DIR), str(agent_dir))
    )
    assert "/Library/Application Support" not in text
    return text


def _run_preinstall(tmp_path, laid_out, receipt):
    """Run the preinstall script with every command it touches the Mac with
    replaced by one that records what it was asked, over an agent whose
    program directory is there."""
    staged, _signed, _checked = laid_out
    (tmp_path / "agent" / "app").mkdir(parents=True)
    fakes = tmp_path / "fakes"
    fakes.mkdir()
    record = tmp_path / "calls"
    (tmp_path / "receipt").write_text(receipt)
    (tmp_path / "processes").write_text(PROCESSES)
    scripts = {
        "pkgutil": f'[ -s "{tmp_path}/receipt" ] || exit 1\ncat "{tmp_path}/receipt"',
        "ps": f'case "$*" in *comm=*) echo "  501 /System/Library/CoreServices/'
        f'loginwindow.app/Contents/MacOS/loginwindow";; *) cat "{tmp_path}/processes";; esac',
        "launchctl": f'echo "launchctl $*" >>"{record}"',
        "kill": f'echo "kill $*" >>"{record}"',
        "rm": f'echo "rm $*" >>"{record}"',
    }
    for name, body in scripts.items():
        fake = fakes / name
        fake.write_text(f"#!/bin/sh\n{body}\n")
        fake.chmod(0o755)
    text = _preinstall_in(staged, tmp_path / "agent").replace(
        'kill "$pid"', '"$KILL" "$pid"'
    )
    script = tmp_path / "preinstall"
    script.write_text(text)
    subprocess.run(
        ["sh", str(script)],
        env=dict(os.environ, PATH=f"{fakes}:/usr/bin:/bin", KILL=str(fakes / "kill")),
        check=True,
    )
    return record.read_text().splitlines() if record.exists() else []


def test_an_upgrade_takes_away_what_the_old_package_put_under_applications(
    tmp_path, laid_out
):
    calls = _run_preinstall(tmp_path, laid_out, OLD_RECEIPT)

    assert calls[:2] == [
        "launchctl bootout system/com.neutrino.agent",
        f"rm -rf {tmp_path}/agent/app",
    ]
    assert "launchctl bootout system/com.carriez.RustDesk_service" in calls
    assert "launchctl bootout gui/501/com.carriez.RustDesk_server" in calls
    assert "rm -f /Library/LaunchDaemons/com.carriez.RustDesk_service.plist" in calls
    assert "rm -f /Library/LaunchAgents/com.carriez.RustDesk_server.plist" in calls
    assert "rm -rf /Applications/RustDesk.app" in calls
    assert "kill 101" in calls
    assert "kill 102" in calls
    assert "kill 103" not in calls
    assert "kill 104" not in calls


@pytest.mark.parametrize(
    "receipt",
    [
        "",
        "Library/Application Support/Neutrino/agent/app/nagent\n"
        "Library/Application Support/Neutrino/agent/app/rustdesk/RustDesk.app/"
        "Contents/MacOS/RustDesk\n",
    ],
    ids=["fresh", "already_new"],
)
def test_a_rustdesk_the_receipt_does_not_list_is_left_alone(
    tmp_path, laid_out, receipt
):
    """A person's own RustDesk, and the jobs the agent registered itself
    under RustDesk's names, are no package's files."""
    calls = _run_preinstall(tmp_path, laid_out, receipt)

    assert calls == [
        "launchctl bootout system/com.neutrino.agent",
        f"rm -rf {tmp_path}/agent/app",
    ]


def _run_preinstall_on_files(tmp_path, staged, agent_dir):
    """Run the preinstall over ``agent_dir`` with its own ``rm``, launchd and
    the package receipt stood in for by commands that fail."""
    fakes = tmp_path / "fakes"
    fakes.mkdir(exist_ok=True)
    for name in ("launchctl", "pkgutil"):
        (fakes / name).write_text("#!/bin/sh\nexit 1\n")
        (fakes / name).chmod(0o755)
    script = tmp_path / "preinstall"
    script.write_text(_preinstall_in(staged, agent_dir))
    subprocess.run(
        ["sh", str(script)],
        env=dict(os.environ, PATH=f"{fakes}:/usr/bin:/bin"),
        check=True,
    )


def test_the_preinstall_deletes_the_earlier_program_and_keeps_config_and_state(
    tmp_path, laid_out
):
    """The installer keeps a file the earlier package had and the new one
    lacks; the program directory goes whole, its copy of RustDesk with it."""
    staged, _signed, _checked = laid_out
    agent_dir = tmp_path / "agent"
    kept = {
        agent_dir / "config" / "agent.json": b'{"hub": "h"}',
        agent_dir / "state" / "codeg" / "server" / "index.js": b"js",
        agent_dir / "state" / "remote_desktop" / "registered.json": b"{}",
    }
    for path, content in kept.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    rustdesk = agent_dir / "app" / "rustdesk" / "RustDesk.app" / "Contents" / "MacOS"
    rustdesk.mkdir(parents=True)
    (rustdesk / "RustDesk").write_bytes(b"old")
    (agent_dir / "app" / "nagent").write_bytes(b"old")
    (agent_dir / "app" / "retired.txt").write_text("only the old package had it")

    _run_preinstall_on_files(tmp_path, staged, agent_dir)

    assert not (agent_dir / "app").exists()
    assert {path: path.read_bytes() for path in kept} == kept


def test_the_preinstall_deletes_no_program_it_does_not_find_as_a_directory(
    tmp_path, laid_out
):
    staged, _signed, _checked = laid_out
    agent_dir = tmp_path / "agent"
    agent_dir.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "nagent").write_bytes(b"kept")

    _run_preinstall_on_files(tmp_path, staged, agent_dir)
    assert list(agent_dir.iterdir()) == []

    (agent_dir / "app").symlink_to(elsewhere)
    _run_preinstall_on_files(tmp_path, staged, agent_dir)
    assert (agent_dir / "app").is_symlink()
    assert (elsewhere / "nagent").read_bytes() == b"kept"


def test_the_preinstall_removes_the_program_and_no_config_or_state(laid_out):
    staged, _signed, _checked = laid_out
    script = (staged["scripts"] / "preinstall").read_text()
    removals = [
        line.strip() for line in script.splitlines() if line.strip().startswith("rm ")
    ]
    program = build_agent_macos.INSTALL_AGENT_DIR

    assert program == build_agent_macos.INSTALL_ROOT_DIR / "app"
    assert f'program="{program}"\n' in script
    assert '[ -n "$program" ] && [ -d "$program" ] && [ ! -L "$program" ]' in script
    assert removals == [
        'rm -rf "$program"',
        f'rm -f "/{build_agent_macos.OLD_RUSTDESK_SERVICE_PLIST}"',
        f'rm -f "/{build_agent_macos.OLD_RUSTDESK_SERVER_PLIST}"',
        f'rm -rf "{build_agent_macos.OLD_RUSTDESK_APP_DIR}"',
    ]
    for root in (
        build_agent_macos.INSTALL_CONFIG_DIR,
        build_agent_macos.INSTALL_STATE_DIR,
    ):
        assert str(root) not in script
    assert script.index("launchctl bootout system/com.neutrino.agent") < (
        script.index('rm -rf "$program"')
    )


def test_the_postinstall_tells_only_a_machine_that_has_not_joined_to_join(laid_out):
    import os

    from neutrino_agent.constants import AGENT_CONFIG_NAME, AGENT_DATA_DIR_DARWIN

    staged, _signed, _checked = laid_out
    postinstall = (staged["scripts"] / "postinstall").read_text()
    binding = os.path.join(AGENT_DATA_DIR_DARWIN, AGENT_CONFIG_NAME)

    assert str(build_agent_macos.INSTALL_BINDING_PATH) == binding
    test = postinstall.split("if ! ")[1].split("; then")[0]
    assert test.startswith("grep -Eq ")
    assert f'"{binding}"' in test
    assert postinstall.index(test) < postinstall.index("sudo nagent join")
