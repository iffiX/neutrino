"""What the agent's Windows installer declares, read off its generated source.

wix is not run here, and neither is the compiler, so what is asserted is the
document the build writes and the payload it lays out with the compile and
the download stood in for: the agent registered as a LocalSystem service
started at boot with ``service run`` and recovered when it ends, RustDesk's
files in the agent's folder with nothing of RustDesk's run or registered,
an install over a package that ran upstream's installer running
upstream's uninstall once the old version is gone, the
data folder closed to everyone but SYSTEM and the administrators, the agent
on PATH, the hub's application icon on its entry in Installed apps, and the
name the release publishes it under.
"""

import xml.etree.ElementTree
from pathlib import Path

import pytest

import build_agent_windows
import payload
from shared import wix_build

# The client's own upgrade code, which this one must not be.
CLIENT_UPGRADE_CODE = "0221A508-0A7E-4CFE-B517-B901D9318962"

WXS = "{http://wixtoolset.org/schemas/v4/wxs}"
UTIL = "{http://wixtoolset.org/schemas/v4/wxs/util}"


@pytest.fixture
def document():
    """The .wxs the build writes, parsed, with the staged paths stood in for."""
    staged = {
        "payload": "C:\\build\\payload",
        "binary": "C:\\build\\nagent.exe",
        "icon": "C:\\build\\neutrino_agent.ico",
    }
    source = build_agent_windows.wix_source(
        staged, "9.9.9", "iffiX <someone@example.com>"
    )
    return source, xml.etree.ElementTree.fromstring(source)


def by_id(root, tag, identifier):
    found = [node for node in root.iter(tag) if node.get("Id") == identifier]
    assert len(found) == 1, f"{identifier}: {found}"
    return found[0]


def test_the_installer_has_a_product_identity_of_its_own(document):
    source, root = document

    package = root.find(WXS + "Package")
    assert package.get("UpgradeCode") == build_agent_windows.UPGRADE_CODE
    assert build_agent_windows.UPGRADE_CODE != CLIENT_UPGRADE_CODE
    assert package.get("Name") == "Neutrino Agent"
    assert package.get("Version") == "9.9.9"
    assert package.get("Manufacturer") == "iffiX <someone@example.com>"


def test_the_entry_in_installed_apps_has_the_hubs_application_icon(document):
    _source, root = document

    assert by_id(root, WXS + "Icon", "AgentIcon").get("SourceFile") == (
        "C:\\build\\neutrino_agent.ico"
    )
    assert by_id(root, WXS + "Property", "ARPPRODUCTICON").get("Value") == "AgentIcon"
    assert build_agent_windows.AGENT_ICON_NAME == "neutrino_hub"
    assert build_agent_windows.AGENT_ICON_FACE == "open"


def test_the_agent_is_a_localsystem_service_started_at_boot(document):
    _source, root = document

    install = by_id(root, WXS + "ServiceInstall", "AgentServiceInstall")
    assert install.get("Name") == "neutrino_agent"
    assert install.get("Account") == "LocalSystem"
    assert install.get("Start") == "auto"
    assert install.get("Arguments") == "service run"
    assert install.get("Type") == "ownProcess"

    control = by_id(root, WXS + "ServiceControl", "AgentServiceControl")
    assert control.get("Name") == "neutrino_agent"
    assert (control.get("Start"), control.get("Stop"), control.get("Remove")) == (
        "install",
        "both",
        "uninstall",
    )

    binary = by_id(root, WXS + "File", "AgentServiceFile")
    assert binary.get("Source") == "C:\\build\\nagent.exe"


def test_an_agent_that_ends_by_itself_is_started_again(document):
    _source, root = document

    install = by_id(root, WXS + "ServiceInstall", "AgentServiceInstall")
    recovery = install.find(UTIL + "ServiceConfig")
    assert recovery is not None
    for action in ("First", "Second", "Third"):
        assert recovery.get(f"{action}FailureActionType") == "restart"


def test_the_installer_runs_and_registers_nothing_of_rustdesks(document):
    """No upstream installer, no RustDesk service, no uninstall entry: the
    agent registers its copy when the hub's switch is on."""
    source, root = document

    assert "--silent-install" not in source
    assert "RustDeskInstaller" not in source
    services = [node.get("Name") for node in root.iter(WXS + "ServiceInstall")]
    assert services == ["neutrino_agent"]
    actions = [node.get("Id") for node in root.iter(WXS + "CustomAction")]
    assert sorted(actions) == [
        "RemoveOldRustDesk",
        "SecureAgentData",
        "SetSecureAgentData",
        "UninstallAdded",
    ]


def test_an_earlier_package_is_known_by_the_installer_it_left(document):
    """The search looks in both folders an earlier package installed into,
    for the one installer name any of them carried, and its property reaches
    the deferred sequence."""
    _source, root = document

    found = by_id(root, WXS + "Property", "OLDRUSTDESKINSTALLER")
    assert found.get("Secure") == "yes"
    searches = found.findall(WXS + "DirectorySearch")
    assert [search.get("Path") for search in searches] == [
        "[ProgramFiles64Folder]Neutrino Agent",
        "[ProgramFiles64Folder]Neutrino\\agent",
    ]
    for search in searches:
        assert search.get("Depth") == "0"
        (file_search,) = search.findall(WXS + "FileSearch")
        assert file_search.get("Name") == "rustdesk-1.4.9-x86_64.exe"


def test_an_upgrade_runs_upstreams_uninstall_once_the_earlier_version_is_gone(
    document,
):
    """Upstream's install is uninstalled the way its own uninstall entry
    does it, as the system, after InstallInitialize: no action of this
    package's runs before the earlier version's removal, which stays at
    WiX's default place before the transaction."""
    _source, root = document

    action = by_id(root, WXS + "CustomAction", "RemoveOldRustDesk")
    assert action.get("Directory") == "ProgramFiles64Folder"
    assert action.get("ExeCommand") == (
        '"[ProgramFiles64Folder]RustDesk\\rustdesk.exe" --uninstall'
    )
    assert action.get("Execute") == "deferred"
    assert action.get("Impersonate") == "no"
    assert action.get("Return") == "ignore"

    (scheduled,) = [
        node
        for node in root.iter(WXS + "Custom")
        if node.get("Action") == "RemoveOldRustDesk"
    ]
    assert scheduled.get("After") == "InstallInitialize"
    assert scheduled.get("Before") is None
    assert scheduled.get("Condition") == "OLDRUSTDESKINSTALLER AND NOT REMOVE"
    for node in root.iter(WXS + "Custom"):
        assert "RemoveExistingProducts" not in (node.get("Before"), node.get("After"))
    upgrade = root.find(f"{WXS}Package/{WXS}MajorUpgrade")
    assert upgrade.get("Schedule") is None


def test_a_removal_runs_the_agent_to_take_away_what_its_modules_added(document):
    """The agent's own binary runs while it is still on disk, as the system,
    on a removal alone: an upgrade keeps the tasks and the firewall rules."""
    _source, root = document

    action = by_id(root, WXS + "CustomAction", "UninstallAdded")
    assert action.get("FileRef") == "AgentServiceFile"
    assert action.get("ExeCommand") == "service uninstall --yes"
    assert action.get("Execute") == "deferred"
    assert action.get("Impersonate") == "no"
    assert action.get("Return") == "ignore"

    scheduled = [
        node
        for node in root.iter(WXS + "Custom")
        if node.get("Action") == "UninstallAdded"
    ]
    assert len(scheduled) == 1
    assert scheduled[0].get("Before") == "RemoveFiles"
    assert scheduled[0].get("Condition") == (
        'REMOVE~="ALL" AND NOT UPGRADINGPRODUCTCODE'
    )


def test_the_data_folder_admits_system_and_the_administrators_alone(document):
    _source, root = document

    folder = by_id(root, WXS + "Directory", "AGENTDATAFOLDER")
    assert folder.get("Name") == "agent"
    permission = root.find(f".//{WXS}CreateFolder/{WXS}PermissionEx")
    sddl = permission.get("Sddl")
    assert sddl == "D:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"
    # Protected, so nothing ProgramData grants every account is inherited.
    assert sddl.startswith("D:P")
    for everyone_else in ("BU", "AU", "WD", "IU"):
        assert everyone_else not in sddl


def test_the_data_folder_and_the_one_above_it_are_taken_before_they_are_made(
    document,
):
    """As SYSTEM at every install, upgrade and repair, before the installer
    creates its folders; the tree is closed only when the folder was a link
    or another account's."""
    _source, root = document

    command = wix_build.secure_data_command("AGENTDATAFOLDER", is_always_walked=False)
    assert "$isWalked = (Test-Foreign $entry); " in command
    assert by_id(root, WXS + "Directory", "AGENTDATAFOLDER") in list(
        by_id(root, WXS + "Directory", wix_build.DATA_PARENT_DIRECTORY)
    )
    hand = by_id(root, WXS + "CustomAction", "SetSecureAgentData")
    assert (hand.get("Property"), hand.get("Value")) == ("SecureAgentData", command)
    action = by_id(root, WXS + "CustomAction", "SecureAgentData")
    assert action.get("DllEntry") == "WixQuietExec"
    assert action.get("Impersonate") == "no"
    assert action.get("Return") == "ignore"
    scheduled = {custom.get("Action"): custom for custom in root.iter(WXS + "Custom")}
    assert scheduled["SetSecureAgentData"].get("Before") == "SecureAgentData"
    assert scheduled["SecureAgentData"].get("Before") == "CreateFolders"
    for name in ("SetSecureAgentData", "SecureAgentData"):
        assert scheduled[name].get("Condition") == 'NOT REMOVE~="ALL"'


def test_the_agent_is_on_the_machines_path(document):
    _source, root = document

    entry = by_id(root, WXS + "Environment", "AgentPath")
    assert (entry.get("Name"), entry.get("Value"), entry.get("System")) == (
        "PATH",
        "[INSTALLFOLDER]",
        "yes",
    )


def test_the_installer_is_named_the_way_the_release_publishes_it():
    assert build_agent_windows.msi_name("0.4.0", "amd64") == (
        "neutrino-agent-0.4.0-windows-amd64.msi"
    )
    assert build_agent_windows.windows_machine("x64") == "amd64"
    with pytest.raises(SystemExit):
        build_agent_windows.windows_machine("arm64")


def test_the_payload_keeps_the_agents_binary_for_the_service_component(
    tmp_path, monkeypatch
):
    compiled = []

    def compile_standalone(python, entry, output_dir, binary_name, **kwargs):
        compiled.append((entry, binary_name, kwargs["options"]))
        dist = output_dir / "entry.dist"
        dist.mkdir(parents=True)
        (dist / binary_name).write_bytes(b"MZ")
        (dist / "python313.dll").write_bytes(b"MZ")
        return dist

    def stage_windows_files(dest_dir, *, machine="x86_64"):
        (dest_dir / "data").mkdir(parents=True)
        (dest_dir / "rustdesk.exe").write_bytes(b"MZ")
        (dest_dir / "data" / "app.so").write_bytes(b"so")
        return [dest_dir / "rustdesk.exe", dest_dir / "data" / "app.so"]

    monkeypatch.setattr(
        build_agent_windows, "_check_build_machine", lambda machine: None
    )
    monkeypatch.setattr(
        build_agent_windows, "_make_build_environment", lambda venv: Path("python")
    )
    monkeypatch.setattr(
        build_agent_windows.nuitka_build, "compile_standalone", compile_standalone
    )
    monkeypatch.setattr(
        build_agent_windows.rustdesk_assets, "stage_windows_files", stage_windows_files
    )

    staged = build_agent_windows._lay_out(tmp_path, "9.9.9", "amd64")

    assert (staged["payload"] / "python313.dll").is_file()
    assert not (staged["payload"] / "nagent.exe").exists()
    assert staged["binary"].name == "nagent.exe"
    assert staged["icon"].read_bytes()[:4] == b"\x00\x00\x01\x00"
    assert (staged["payload"] / "rustdesk" / "rustdesk.exe").is_file()
    assert (staged["payload"] / "rustdesk" / "data" / "app.so").is_file()
    assert "rustdesk" not in staged
    assert (staged["payload"] / "licenses" / "rustdesk.txt").is_file()
    for name in ("neutrino_transport.exe", "neutrino_ssh_server.exe"):
        carried = staged["payload"] / "bin" / name
        assert carried.read_bytes() == f"{name[:-4]} for windows-amd64".encode()
    entry, binary_name, options = compiled[0]
    assert entry.parts[-3:] == ("neutrino_agent", "cli", "entry.py")
    assert binary_name == "nagent.exe"
    assert "--windows-console-mode=force" in options
    assert "--include-package=neutrino_agent" in options
    # step-down and answer carry any program's argument vector, -c and -m
    # included, which the compiled program refuses by default.
    assert "--no-deployment-flag=self-execution" in options
    stamped = tmp_path / "tree" / "neutrino_agent" / "_version.py"
    assert 'AGENT_VERSION = "9.9.9"' in stamped.read_text()


def test_only_the_util_extension_is_loaded():
    source = Path(build_agent_windows.__file__).read_text(encoding="utf-8")

    assert "extensions=(wix_build.WIX_UTIL_EXTENSION,)" in source
    assert wix_build.WIX_UTIL_EXTENSION.startswith("WixToolset.Util.wixext/")
    assert payload.PACKAGE_NAME == "neutrino-agent"


def test_the_program_folder_is_the_agents_own_in_the_one_neutrino_tree(document):
    """C:\\Program Files\\Neutrino\\agent, beside the hub and the client."""
    _source, root = document

    install = by_id(root, WXS + "Directory", "INSTALLFOLDER")
    parent = by_id(root, WXS + "Directory", "NeutrinoProgramFolder")
    assert install.get("Name") == "agent"
    assert parent.get("Name") == "Neutrino"
    assert install in list(parent)


def test_a_windows_package_without_its_go_programs_stops_before_compiling(
    tmp_path, monkeypatch, go_programs
):
    (go_programs / "windows-amd64" / "neutrino_transport.exe").unlink()
    monkeypatch.setattr(
        build_agent_windows, "_check_build_machine", lambda machine: None
    )
    monkeypatch.setattr(
        build_agent_windows,
        "_make_build_environment",
        lambda venv: pytest.fail("compiled with a Go program missing"),
    )

    with pytest.raises(SystemExit, match="neutrino_transport.exe"):
        build_agent_windows._lay_out(tmp_path, "9.9.9", "amd64")
