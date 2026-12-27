"""The WiX pieces an installer adds to its body, read back as XML.

wix is not run here; what is asserted is the document the helpers write and
the command the build is given. The steps of the script that takes a data
folder are run by PowerShell over a directory, with what they ask of
Windows stood in for.
"""

import os
import shutil
import subprocess
from pathlib import Path
import xml.etree.ElementTree

import pytest

from shared import wix_build

WXS = "{http://wixtoolset.org/schemas/v4/wxs}"
UTIL = "{http://wixtoolset.org/schemas/v4/wxs/util}"


def _document(body: str) -> xml.etree.ElementTree.Element:
    return xml.etree.ElementTree.fromstring(
        wix_build.package_source(
            name="Neutrino Agent",
            manufacturer="Someone <someone@example.com>",
            version="9.9.9",
            upgrade_code="9F4E4A1C-9C0B-4C0E-9E2E-6C5A2C7C1E33",
            body=body,
        )
    )


def test_the_package_wraps_the_body_and_upgrades_over_earlier_versions():
    root = _document(wix_build.element("Property", {"Id": "X", "Value": "1"}))

    package = root.find(WXS + "Package")
    assert package.get("Name") == "Neutrino Agent"
    assert package.get("Manufacturer") == "Someone <someone@example.com>"
    assert package.get("Scope") == "perMachine"
    upgrade = package.find(WXS + "MajorUpgrade")
    assert upgrade.get("DowngradeErrorMessage") == (
        "A newer Neutrino Agent is already installed."
    )
    assert upgrade.get("Schedule") is None
    assert package.find(WXS + "Property").get("Id") == "X"


def test_a_package_can_remove_the_earlier_version_inside_its_transaction():
    source = wix_build.package_source(
        name="Neutrino Client",
        manufacturer="someone",
        version="9.9.9",
        upgrade_code="0221A508-0A7E-4CFE-B517-B901D9318962",
        body="",
        upgrade_schedule="afterInstallInitialize",
    )

    upgrade = xml.etree.ElementTree.fromstring(source).find(
        f"{WXS}Package/{WXS}MajorUpgrade"
    )
    assert upgrade.get("Schedule") == "afterInstallInitialize"
    assert upgrade.get("AllowSameVersionUpgrades") == "yes"


def test_a_service_is_installed_controlled_and_permitted():
    body = wix_build.element(
        "StandardDirectory",
        {"Id": "ProgramFiles64Folder"},
        (
            wix_build.directory(
                "INSTALLFOLDER",
                "agent",
                (
                    wix_build.service_component(
                        component_id="AgentService",
                        source="C:\\build\\nagent.exe",
                        service_name="neutrino_agent",
                        display_name="Neutrino Agent",
                        description="Keeps this machine in step with its hub",
                        arguments="service run",
                        permissions=(wix_build.permission_ex("Administrators"),),
                    ),
                ),
            ),
        ),
    )
    root = _document(body)

    install = next(root.iter(WXS + "ServiceInstall"))
    assert install.get("Name") == "neutrino_agent"
    assert install.get("Account") == "LocalSystem"
    assert install.get("Start") == "auto"
    assert install.get("Arguments") == "service run"
    permission = next(install.iter(UTIL + "PermissionEx"))
    assert permission.get("User") == "Administrators"
    assert permission.get("GenericAll") == "yes"
    control = next(root.iter(WXS + "ServiceControl"))
    assert control.get("Name") == "neutrino_agent"
    assert (control.get("Start"), control.get("Stop"), control.get("Remove")) == (
        "install",
        "both",
        "uninstall",
    )
    assert next(root.iter(WXS + "File")).get("KeyPath") == "yes"
    assert next(root.iter(WXS + "Directory")).get("Name") == "agent"


def test_a_service_can_be_registered_and_left_stopped():
    """The hub's service is started by its setup, never by the install."""
    root = _document(
        wix_build.element(
            "StandardDirectory",
            {"Id": "ProgramFiles64Folder"},
            (
                wix_build.directory(
                    "INSTALLFOLDER",
                    "hub",
                    (
                        wix_build.service_component(
                            component_id="HubService",
                            source="C:\\build\\nhub.exe",
                            service_name="neutrino_hub",
                            display_name="Neutrino Hub",
                            description="The hub",
                            arguments="service run",
                            is_started_on_install=False,
                        ),
                    ),
                ),
            ),
        )
    )

    control = next(root.iter(WXS + "ServiceControl"))
    assert control.get("Start") is None
    assert (control.get("Stop"), control.get("Remove")) == ("both", "uninstall")
    assert next(root.iter(WXS + "ServiceInstall")).get("Start") == "auto"


def test_a_deferred_custom_action_runs_as_the_system_unless_asked():
    root = _document(
        wix_build.custom_action(
            "InstallRustDesk",
            FileRef="RustDeskExe",
            ExeCommand='--silent-install "quoted"',
        )
    )

    action = next(root.iter(WXS + "CustomAction"))
    assert action.get("Execute") == "deferred"
    assert action.get("Impersonate") == "no"
    assert action.get("Return") == "check"
    assert action.get("ExeCommand") == '--silent-install "quoted"'


def test_an_immediate_custom_action_carries_no_impersonation():
    action = wix_build.custom_action(
        "Quit", execute="immediate", is_failure_ignored=True, Directory="X"
    )

    assert "Impersonate" not in action
    assert 'Return="ignore"' in action


def test_fill_escapes_every_value():
    assert wix_build.fill('<A B="@V@" />', {"V": 'a "b" <c>'}) == (
        '<A B="a &quot;b&quot; &lt;c&gt;" />'
    )


def test_a_formatted_literal_escapes_every_bracket_and_brace_but_its_properties():
    written = wix_build.formatted_literal(
        "if ($a) { run '[FOLDER]' [x] } [OTHER]", ("FOLDER",)
    )

    assert written == ("if ($a) [\\{] run '[FOLDER]' [\\[]x[\\]] [\\}] [\\[]OTHER[\\]]")
    assert wix_build.formatted_literal("plain text") == "plain text"


POWERSHELL = (
    '"[System64Folder]WindowsPowerShell\\v1.0\\powershell.exe" -NoProfile '
    '-NonInteractive -Command "'
)

# What stands in for Windows in the script's own steps: an entry another
# account owns is one others may write, the rights a list gives other
# accounts are read from a table of ``<path>|<rights>`` lines, a folder is
# made plainly and leaves that table, each access list set or reset is
# written down, and the list of one named path cannot be set.
SYSTEM_STAND_INS = (
    "function Test-Owned($path) { return -not "
    "((Get-Item -LiteralPath $path -Force).UnixMode -match 'w.$') }; "
    "function Get-OtherRights($path) { "
    "Get-Content -LiteralPath $env:GRANTS | "
    "Where-Object { $_.StartsWith($path + '|') } | "
    "ForEach-Object { [int]($_.Substring($path.Length + 1)) } }; "
    "function New-Closed($path, $sddl) { "
    "New-Item -ItemType Directory -Path $path -ErrorAction Stop | Out-Null; "
    "[System.IO.File]::WriteAllLines($env:GRANTS, [string[]]@("
    "Get-Content -LiteralPath $env:GRANTS | "
    "Where-Object { -not $_.StartsWith($path + '|') })); "
    "Add-Content -LiteralPath $env:CALLS ('new ' + $path + ' ' + $sddl) }; "
    "function Set-List($path, $sddl) { "
    "if ($path -eq $env:REFUSED) { throw 'refused' }; "
    "Add-Content -LiteralPath $env:CALLS ('set ' + $path + ' ' + $sddl) }; "
    "function Reset-List($path) { "
    "Add-Content -LiteralPath $env:CALLS ('reset ' + $path) }; "
)
PARENT_SDDL = "D:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;;0x1200a9;;;BU)"
FOLDER_SDDL = "D:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"
# What an access list gives the Users group, as Windows numbers the rights:
# reading; passing through and reading attributes, the agent's grant on its
# own folder; what ProgramData adds on a folder made under it, adding
# entries and writing attributes; and everything.
READS = 0x1200A9
PASSES = 0x1000A0
ADDS = 0x116
ALL = 0x1F01FF


def take(tmp_path, *, is_tree_closed: bool = False, grants=None, refused: str = ""):
    """Run the script's steps over ``Neutrino/client`` under a directory.

    Args:
        tmp_path: The directory standing in for ProgramData.
        is_tree_closed: Whether the data folder's tree is closed.
        grants: ``{path under tmp_path: [rights]}``, what each folder's
            access list gives accounts other than SYSTEM and the
            administrators; a folder not named gives them nothing.
        refused: The path under ``tmp_path`` whose access list cannot be
            set.

    Returns:
        The exit status, and each folder made and each access list set or
        reset, as ``<verb> <path under tmp_path> [descriptor]``.
    """
    pwsh = shutil.which("pwsh")
    if pwsh is None:
        pytest.skip("PowerShell is not installed")
    calls = tmp_path.parent / f"{tmp_path.name}_calls"
    calls.write_text("")
    table = tmp_path.parent / f"{tmp_path.name}_grants"
    table.write_text(
        "".join(
            f"{tmp_path}/{path}|{rights}\n"
            for path, listed in (grants or {}).items()
            for rights in listed
        )
    )
    written = tmp_path.parent / f"{tmp_path.name}_take.ps1"
    script = (
        SYSTEM_STAND_INS
        + wix_build.SECURE_DATA_STEP_FUNCTIONS
        + wix_build.secure_data_script(
            f"{tmp_path}/Neutrino/",
            f"{tmp_path}/Neutrino/client/",
            is_tree_closed=is_tree_closed,
        ).replace("TrimEnd('\\')", "TrimEnd('/')")
    )
    written.write_text(script)
    result = subprocess.run(
        [pwsh, "-NoProfile", "-NonInteractive", "-File", str(written)],
        env={
            **os.environ,
            "CALLS": str(calls),
            "GRANTS": str(table),
            "REFUSED": f"{tmp_path}/{refused}" if refused else "",
        },
        capture_output=True,
        text=True,
    )
    lines = calls.read_text().replace(f"{tmp_path}/", "").splitlines()
    return result.returncode, lines


def set_aside(folder: Path) -> list:
    """The entries of a folder that were set aside, by the name each had."""
    return sorted(
        path.name.split(wix_build.DATA_ASIDE_MARK)[0]
        for path in folder.iterdir()
        if wix_build.DATA_ASIDE_MARK in path.name
    )


def aside(folder: Path, name: str) -> Path:
    """Where one entry of a folder was set aside."""
    (found,) = folder.glob(f"{name}{wix_build.DATA_ASIDE_MARK}*")
    return found


def test_a_data_command_reaches_the_installer_with_its_braces_as_written():
    """A formatted value reads a brace or a bracket as its own; each is
    escaped but the two folders' references, the script holds no double
    quote to end the command's, and what PowerShell reads is the functions
    and the steps over the two folders."""
    command = wix_build.secure_data_command("OWNDATAFOLDER", is_tree_closed=True)

    assert command.startswith(POWERSHELL) and command.endswith('"')
    written = command[len(POWERSHELL) : -1]
    assert '"' not in written
    bare = written.replace("'[NeutrinoDataFolder]'", "").replace(
        "'[OWNDATAFOLDER]'", ""
    )
    for escaped in ("[\\[]", "[\\]]", "[\\{]", "[\\}]"):
        bare = bare.replace(escaped, "")
    assert not set(bare) & set("[]{}")
    read = written.replace("'[NeutrinoDataFolder]'", "'<parent>'").replace(
        "'[OWNDATAFOLDER]'", "'<folder>'"
    )
    for escaped, character in (("[\\[]", "["), ("[\\]]", "]")):
        read = read.replace(escaped, character)
    for escaped, character in (("[\\{]", "{"), ("[\\}]", "}")):
        read = read.replace(escaped, character)
    assert read == (
        wix_build.SECURE_DATA_SYSTEM_FUNCTIONS
        + wix_build.SECURE_DATA_STEP_FUNCTIONS
        + wix_build.secure_data_script("<parent>", "<folder>", is_tree_closed=True)
    )


def test_the_first_install_makes_both_folders_with_their_access_lists(tmp_path):
    status, calls = take(tmp_path)

    assert status == 0
    assert calls == [
        f"new Neutrino {PARENT_SDDL}",
        f"set Neutrino {PARENT_SDDL}",
        f"new Neutrino/client {FOLDER_SDDL}",
    ]
    assert (tmp_path / "Neutrino" / "client").is_dir()


def test_folders_the_install_owns_are_kept_and_not_entered(tmp_path):
    """The Neutrino folder gets its access list again; nothing under the
    data folder is read, a link and another account's file among it."""
    state = tmp_path / "Neutrino" / "client" / "state"
    state.mkdir(parents=True)
    (state / "models").symlink_to(tmp_path)
    (state / "theirs.txt").write_text("x")
    (state / "theirs.txt").chmod(0o666)

    status, calls = take(tmp_path)

    assert status == 0
    assert calls == [f"set Neutrino {PARENT_SDDL}"]
    assert (state / "models").is_symlink()
    assert sorted(path.name for path in state.iterdir()) == ["models", "theirs.txt"]
    assert set_aside(tmp_path) == set_aside(tmp_path / "Neutrino") == []


def test_a_neutrino_folder_another_account_made_is_set_aside_whole(tmp_path):
    client = tmp_path / "Neutrino" / "client"
    client.mkdir(parents=True)
    (client / "planted.txt").write_text("x")
    (tmp_path / "Neutrino").chmod(0o777)

    status, calls = take(tmp_path)

    assert status == 0
    assert calls == [
        f"new Neutrino {PARENT_SDDL}",
        f"set Neutrino {PARENT_SDDL}",
        f"new Neutrino/client {FOLDER_SDDL}",
    ]
    assert set_aside(tmp_path) == ["Neutrino"]
    assert (aside(tmp_path, "Neutrino") / "client" / "planted.txt").is_file()
    assert list(client.iterdir()) == []


def test_the_tree_an_earlier_version_left_is_kept(tmp_path):
    """A Neutrino folder with ProgramData's grants on it holds a data folder
    whose list gives other accounts reading alone, as the agent's does."""
    client = tmp_path / "Neutrino" / "client"
    (client / "state").mkdir(parents=True)

    status, calls = take(
        tmp_path,
        grants={"Neutrino": [READS, ADDS], "Neutrino/client": [PASSES]},
    )

    assert status == 0
    assert calls == [f"set Neutrino {PARENT_SDDL}"]
    assert (client / "state").is_dir()
    assert set_aside(tmp_path) == set_aside(tmp_path / "Neutrino") == []


@pytest.mark.parametrize(
    "held, grants",
    [
        ([], {"Neutrino": [READS, ADDS]}),
        (["client"], {"Neutrino": [READS, ADDS], "Neutrino/client": [READS, ADDS]}),
        (["client.txt"], {"Neutrino": [READS, ADDS]}),
        (["client"], {"Neutrino": [ALL]}),
    ],
    ids=["empty", "holding an open folder", "holding a file", "open to removal"],
)
def test_an_open_neutrino_folder_holding_no_kept_data_folder_is_set_aside(
    tmp_path, held, grants
):
    """The administrators' own, with a list that lets other accounts
    change it: kept only when they may add entries at most and it holds a
    data folder that is kept."""
    parent = tmp_path / "Neutrino"
    parent.mkdir()
    for name in held:
        if name.endswith(".txt"):
            (parent / name).write_text("x")
        else:
            (parent / name).mkdir()
            (parent / name / "planted.txt").write_text("x")

    status, calls = take(tmp_path, grants=grants)

    assert status == 0
    assert calls == [
        f"new Neutrino {PARENT_SDDL}",
        f"set Neutrino {PARENT_SDDL}",
        f"new Neutrino/client {FOLDER_SDDL}",
    ]
    assert set_aside(tmp_path) == ["Neutrino"]
    assert sorted(path.name for path in aside(tmp_path, "Neutrino").iterdir()) == held
    assert [path.name for path in parent.iterdir()] == ["client"]
    assert list((parent / "client").iterdir()) == []


@pytest.mark.parametrize("rights", [ADDS, ALL])
def test_a_data_folder_whose_list_lets_another_account_change_it_is_set_aside(
    tmp_path, rights
):
    client = tmp_path / "Neutrino" / "client"
    client.mkdir(parents=True)
    (client / "planted.txt").write_text("x")

    status, calls = take(tmp_path, grants={"Neutrino/client": [READS, rights]})

    assert status == 0
    assert calls == [
        f"set Neutrino {PARENT_SDDL}",
        f"new Neutrino/client {FOLDER_SDDL}",
    ]
    assert set_aside(tmp_path / "Neutrino") == ["client"]
    assert (aside(tmp_path / "Neutrino", "client") / "planted.txt").is_file()
    assert list(client.iterdir()) == []


@pytest.mark.parametrize("refused", ["Neutrino", "Neutrino/client"])
def test_an_access_list_that_cannot_be_set_ends_the_script_with_1(tmp_path, refused):
    client = tmp_path / "Neutrino" / "client"
    (client / "log").mkdir(parents=True)

    status, calls = take(tmp_path, is_tree_closed=True, refused=refused)

    assert status == 1
    assert calls == ([f"set Neutrino {PARENT_SDDL}"] if refused != "Neutrino" else [])


@pytest.mark.parametrize("planted", ["another account's", "a link", "a file"])
def test_a_data_folder_that_is_not_the_installs_is_set_aside(tmp_path, planted):
    """Renamed where it stands and never entered: what a link points at is
    as it was, and a new folder stands in its place."""
    parent, target = tmp_path / "Neutrino", tmp_path / "target"
    parent.mkdir()
    target.mkdir()
    (target / "kept.txt").write_text("kept")
    client = parent / "client"
    if planted == "a link":
        client.symlink_to(target)
    elif planted == "a file":
        client.write_text("x")
        client.chmod(0o666)
    else:
        client.mkdir()
        (client / "planted.txt").write_text("x")
        client.chmod(0o777)

    status, calls = take(tmp_path, is_tree_closed=True)

    assert status == 0
    assert calls == [
        f"set Neutrino {PARENT_SDDL}",
        f"new Neutrino/client {FOLDER_SDDL}",
        f"set Neutrino/client {FOLDER_SDDL}",
    ]
    assert set_aside(parent) == ["client"]
    assert client.is_dir() and not client.is_symlink()
    assert list(client.iterdir()) == []
    assert [path.name for path in target.iterdir()] == ["kept.txt"]
    assert aside(parent, "client").is_symlink() == (planted == "a link")


def test_a_closed_tree_resets_what_is_the_installs_and_sets_the_rest_aside(tmp_path):
    """Listed one folder at a time: a link, another account's folder and
    another account's file are renamed where they stand, nothing under
    them is reset, and an entry set aside before is left as it is."""
    client, target = tmp_path / "Neutrino" / "client", tmp_path / "target"
    (client / "state" / "netbird").mkdir(parents=True)
    (client / "log").mkdir()
    (client / "log" / "daemon.log").write_text("x")
    (client / "state" / "netbird" / "theirs.json").write_text("x")
    (client / "state" / "netbird" / "theirs.json").chmod(0o666)
    (client / "state" / "theirs").mkdir()
    (client / "state" / "theirs" / "inside.txt").write_text("x")
    (client / "state" / "theirs").chmod(0o777)
    (target / "inner").mkdir(parents=True)
    (client / "state" / "link").symlink_to(target)
    earlier = client / f"old{wix_build.DATA_ASIDE_MARK}0123"
    earlier.mkdir()
    earlier.chmod(0o777)

    status, calls = take(tmp_path, is_tree_closed=True)

    assert status == 0
    assert sorted(calls) == sorted(
        [
            f"set Neutrino {PARENT_SDDL}",
            f"set Neutrino/client {FOLDER_SDDL}",
            "reset Neutrino/client/log",
            "reset Neutrino/client/log/daemon.log",
            "reset Neutrino/client/state",
            "reset Neutrino/client/state/netbird",
        ]
    )
    assert set_aside(client / "state") == ["link", "theirs"]
    assert set_aside(client / "state" / "netbird") == ["theirs.json"]
    assert (aside(client / "state", "theirs") / "inside.txt").is_file()
    assert aside(client / "state", "link").is_symlink()
    assert [path.name for path in target.iterdir()] == ["inner"]
    assert sorted(path.name for path in client.iterdir()) == [
        "log",
        earlier.name,
        "state",
    ]


@pytest.mark.parametrize("held", ["Neutrino", "client"])
def test_a_folder_that_cannot_be_taken_ends_the_script_with_1(tmp_path, held):
    """Another account's folder that will not be renamed is left, nothing
    is made in it, and the install is told."""
    client = tmp_path / "Neutrino" / "client"
    client.mkdir(parents=True)
    folder = tmp_path / "Neutrino" if held == "Neutrino" else client
    folder.chmod(0o777)
    folder.parent.chmod(0o555)
    try:
        status, calls = take(tmp_path, is_tree_closed=True)
    finally:
        folder.parent.chmod(0o755)

    assert status == 1
    assert not any(line.startswith("new ") for line in calls)
    assert not any(line.startswith("reset ") for line in calls)
    assert set_aside(folder.parent) == []


def test_a_quiet_command_is_handed_to_a_deferred_action_run_as_system():
    written = wix_build.quiet_command("CloseIt", "run [FOLDER]", "arm64")
    command, action = xml.etree.ElementTree.fromstring(f"<a>{written}</a>")

    assert command.attrib == {
        "Id": "SetCloseIt",
        "Property": "CloseIt",
        "Value": "run [FOLDER]",
        "Execute": "immediate",
    }
    assert action.attrib == {
        "Id": "CloseIt",
        "BinaryRef": "Wix4UtilCA_A64",
        "DllEntry": "WixQuietExec",
        "Execute": "deferred",
        "Impersonate": "no",
        "Return": "check",
    }
    assert 'BinaryRef="Wix4UtilCA_X64"' in wix_build.quiet_command("CloseIt", "run")


def test_a_component_takes_more_elements_beside_its_service():
    control = wix_build.element("ServiceControl", {"Id": "Other", "Name": "other"})
    component = xml.etree.ElementTree.fromstring(
        wix_build.service_component(
            component_id="Daemon",
            source=Path("C:/build/daemon.exe"),
            service_name="daemon",
            display_name="Daemon",
            description="A daemon",
            also=(control,),
        )
    )

    assert [child.get("Id") for child in component] == [
        "DaemonFile",
        "DaemonInstall",
        "DaemonControl",
        "Other",
    ]


def test_the_licence_becomes_rich_text(tmp_path):
    source = tmp_path / "LICENSE"
    source.write_text("one {braces}\ntwo \\ back\n")

    written = wix_build.write_license_rtf(source, tmp_path / "license.rtf")

    text = written.read_text(encoding="ascii")
    assert text.startswith("{\\rtf1")
    assert "one \\{braces\\}\\par\ntwo \\\\ back" in text


def test_a_missing_licence_is_refused(tmp_path):
    with pytest.raises(SystemExit):
        wix_build.write_license_rtf(tmp_path / "LICENSE", tmp_path / "license.rtf")


def test_the_build_names_the_platform_and_each_extension(monkeypatch, tmp_path):
    commands = []

    def run(command, capture_output, text):
        commands.append(command)
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(wix_build.shutil, "which", lambda name: "wix")
    monkeypatch.setattr(wix_build.subprocess, "run", run)

    wix_build.build(tmp_path / "a.wxs", tmp_path / "a.msi", "amd64")

    assert commands == [
        [
            "wix",
            "build",
            "-arch",
            "x64",
            "-ext",
            wix_build.WIX_UTIL_EXTENSION,
            "-ext",
            wix_build.WIX_UI_EXTENSION,
            "-out",
            str(tmp_path / "a.msi"),
            str(tmp_path / "a.wxs"),
        ]
    ]


def test_a_machine_without_wix_is_told_what_to_install(monkeypatch, tmp_path):
    monkeypatch.setattr(wix_build.shutil, "which", lambda name: None)

    with pytest.raises(SystemExit) as refused:
        wix_build.build(tmp_path / "a.wxs", tmp_path / "a.msi", "amd64")

    assert "dotnet tool install --global wix --version 6.0.2" in str(refused.value)
    assert f"wix extension add -g {wix_build.WIX_UI_EXTENSION}" in str(refused.value)
