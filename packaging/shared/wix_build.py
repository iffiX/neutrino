"""Writing a WiX source and building an ``.msi`` from it.

A caller writes the body of its package as WiX XML, with ``@NAME@`` holes
for the values it knows only at build time, and :func:`package_source`
wraps it in the one ``Package`` every installer here shares: per machine,
compressed into itself, upgrading over any earlier version. The element
helpers write the pieces an installer adds to that body, a Windows service
with its control and its permissions, a custom action, a directory, with
every value escaped, and :func:`secure_data_command` writes the command
every installer runs to take its data folder under ProgramData and the
``Neutrino`` folder above it: a folder another account made is set aside
and a new one made in its place.

Needs WiX 6: ``dotnet tool install --global wix --version 6.0.2``, and its
Util and UI extensions: ``wix extension add -g WixToolset.Util.wixext/6.0.2``
and the same for ``WixToolset.UI.wixext``. WiX 7 refuses to build until a
maintenance-fee EULA is accepted, and the extension's own 7 does not load in
6.

Not pure: :func:`build` runs wix.
"""

import re
import shutil
import subprocess
import xml.sax.saxutils
from pathlib import Path

# The toolset, and the extensions a source may load at the version this WiX
# loads: Util for CloseApplication, the quiet exec and PermissionEx, UI for
# the wizard's dialogs.
WIX_VERSION = "6.0.2"
WIX_UTIL_EXTENSION = f"WixToolset.Util.wixext/{WIX_VERSION}"
WIX_UI_EXTENSION = f"WixToolset.UI.wixext/{WIX_VERSION}"

# The platform an msi declares for each machine.
MSI_PLATFORMS = {"amd64": "x64", "arm64": "arm64"}

# The library the Util extension keeps its custom actions in, one per
# machine.
UTIL_LIBRARY = {"amd64": "Wix4UtilCA_X64", "arm64": "Wix4UtilCA_A64"}

# The folder every package's data folder stands in, ``Neutrino`` under
# ProgramData, by the Id each installer declares it with.
DATA_PARENT_DIRECTORY = "NeutrinoDataFolder"
# Each folder's whole access list: a data folder's is SYSTEM and the
# administrators, inherited by everything under it, and the Neutrino
# folder's adds the Users group reading that folder alone.
DATA_FOLDER_SDDL = "D:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"
DATA_PARENT_SDDL = DATA_FOLDER_SDDL + "(A;;0x1200a9;;;BU)"
# The owners of a folder an install keeps, the administrators or SYSTEM, as
# a descriptor names them, and what the name of an entry set aside carries.
DATA_OWNERS_PATTERN = "^O:(BA|SY)"
DATA_ASIDE_MARK = ".set_aside_"
# SYSTEM and the administrators as an access list names them, and the rights
# a kept folder's list gives any other account: reading on a data folder,
# and on the Neutrino folder also what ProgramData gives the Users group on
# a folder made under it, adding entries and writing attributes.
DATA_KEEPERS_PATTERN = "^S-1-5-(18|32-544)$"
DATA_READ_RIGHTS = "0x1200A9"
DATA_ADD_RIGHTS = "0x1201BF"
# How many times a folder is set aside and made again before the install
# fails.
DATA_TAKE_TURNS = 5
# The install, upgrade and repair, which take the folders; a removal does
# not.
SECURE_DATA_CONDITION = 'NOT REMOVE~="ALL"'

# Where every package removes the earlier version: inside its own
# transaction, so an install that fails puts the earlier version back.
UPGRADE_SCHEDULE = "afterInstallInitialize"
# What the script asks of Windows: whether an entry's owner is one an
# install keeps, the rights its access list gives every other account on
# the entry itself, a folder made with its access list on it from its first
# moment, a folder's whole access list set, and an entry's access list
# reset to what it inherits.
SECURE_DATA_SYSTEM_FUNCTIONS = (
    "function Test-Owned($path) { "
    "try { return ((Get-Acl -LiteralPath $path -ErrorAction Stop).Sddl "
    f"-match '{DATA_OWNERS_PATTERN}') }} catch {{ return $false }} }}; "
    "function Get-OtherRights($path) { "
    "$list = Get-Acl -LiteralPath $path -ErrorAction Stop; "
    "if ($list.Sddl -match 'NO_ACCESS_CONTROL') { return 0x1F01FF }; "
    "$list.GetAccessRules($true, $true, "
    "[System.Security.Principal.SecurityIdentifier]) | Where-Object { "
    "$_.AccessControlType -eq 'Allow' -and "
    "$_.PropagationFlags -notmatch 'InheritOnly' -and "
    f"$_.IdentityReference.Value -notmatch '{DATA_KEEPERS_PATTERN}' }} | "
    "ForEach-Object { [int]$_.FileSystemRights } }; "
    "function New-List($sddl) { "
    "$list = New-Object System.Security.AccessControl.DirectorySecurity; "
    "$list.SetSecurityDescriptorSddlForm($sddl, 'Access'); return $list }; "
    "function New-Closed($path, $sddl) { "
    "[System.IO.Directory]::CreateDirectory($path, (New-List $sddl)) | Out-Null }; "
    "function Set-List($path, $sddl) { "
    "Set-Acl -LiteralPath $path -AclObject (New-List $sddl) -ErrorAction Stop }; "
    "function Reset-List($path) { icacls $path /reset /L /C /Q | Out-Null }; "
)
# The script's steps. An entry is the install's when it is no link and its
# owner is one an install keeps; any other is renamed where it stands, never
# entered and never changed. A data folder is kept when it is the install's
# and its list gives other accounts reading alone; the Neutrino folder also
# when its list lets them add entries and it holds a folder kept that way.
# A folder is taken by setting aside what is not kept and making it anew. A
# tree is listed one folder at a time.
SECURE_DATA_STEP_FUNCTIONS = (
    "function Test-Ours($path) { "
    "try { $entry = Get-Item -LiteralPath $path -Force -ErrorAction Stop } "
    "catch { return $false }; "
    "if ($entry.Attributes -match 'ReparsePoint') { return $false }; "
    "return (Test-Owned $path) }; "
    "function Move-Aside($path) { "
    "try { Rename-Item -LiteralPath $path -NewName ((Split-Path -Leaf $path) + "
    f"'{DATA_ASIDE_MARK}' + [guid]::NewGuid().ToString('N')) -ErrorAction Stop }} "
    "catch { } }; "
    "function Test-Closed($path, $allowed) { "
    "if (-not (Test-Ours $path)) { return $false }; "
    "try { foreach ($rights in @(Get-OtherRights $path)) { "
    "if (($rights -band (-bnot $allowed)) -ne 0) { return $false } } } "
    "catch { return $false }; return $true }; "
    f"function Test-Folder($path) {{ return (Test-Closed $path {DATA_READ_RIGHTS}) }}; "
    "function Test-Parent($path) { "
    f"if (Test-Closed $path {DATA_READ_RIGHTS}) {{ return $true }}; "
    f"if (-not (Test-Closed $path {DATA_ADD_RIGHTS})) {{ return $false }}; "
    "foreach ($entry in @(Get-ChildItem -LiteralPath $path -Force "
    "-ErrorAction SilentlyContinue)) { if ($entry.PSIsContainer -and "
    "(Test-Folder $entry.FullName)) { return $true } }; return $false }; "
    "function Take-Folder($path, $sddl, $test) { "
    f"foreach ($turn in 1..{DATA_TAKE_TURNS}) {{ "
    "if (& $test $path) { return $true }; Move-Aside $path; "
    "try { New-Closed $path $sddl } catch { } }; "
    "return (& $test $path) }; "
    "function Close-Tree($folder) { "
    "Get-ChildItem -LiteralPath $folder -Force -ErrorAction SilentlyContinue | "
    f"ForEach-Object {{ if ($_.Name -like '*{DATA_ASIDE_MARK}*') {{ return }}; "
    "if (Test-Ours $_.FullName) { Reset-List $_.FullName; "
    "if ($_.PSIsContainer) { Close-Tree $_.FullName } } "
    "else { Move-Aside $_.FullName } } }; "
)

# The package every installer shares. @NAME@ rather than str.format: the
# body is XML with braces of its own in the property expressions.
PACKAGE_SOURCE = """<?xml version="1.0" encoding="utf-8"?>
<Wix xmlns="http://wixtoolset.org/schemas/v4/wxs"
     xmlns:ui="http://wixtoolset.org/schemas/v4/wxs/ui"
     xmlns:util="http://wixtoolset.org/schemas/v4/wxs/util">
  <Package Name="@NAME@"
           Manufacturer="@MANUFACTURER@"
           Version="@VERSION@"
           UpgradeCode="@UPGRADE_CODE@"
           Scope="perMachine"
           Compressed="yes">
    <MajorUpgrade AllowSameVersionUpgrades="yes"@SCHEDULE@
                  DowngradeErrorMessage="A newer @NAME@ is already installed." />
    <MediaTemplate EmbedCab="yes" CompressionLevel="high" />
@BODY@
  </Package>
</Wix>
"""


def attribute_text(value: str) -> str:
    """Text safe inside a double-quoted XML attribute.

    Args:
        value: The plain text.

    Returns:
        The text with markup characters and double quotes escaped.
    """
    return xml.sax.saxutils.escape(value, {'"': "&quot;"})


def fill(template: str, values: dict) -> str:
    """Put each value into its ``@NAME@`` hole, escaped for an attribute.

    Args:
        template: WiX XML with ``@NAME@`` holes.
        values: ``{NAME: text}``.

    Returns:
        The XML with every named hole filled.
    """
    for name, value in values.items():
        template = template.replace(f"@{name}@", attribute_text(str(value)))
    return template


def formatted_literal(text: str, properties: tuple = ()) -> str:
    """Text a formatted installer value reads as written, with its named
    property references left for the installer to expand.

    Args:
        text: The text, with ``[NAME]`` for each property it refers to.
        properties: The names of those properties.

    Returns:
        The text with every other bracket and brace escaped as ``[\\x]``.
    """
    escaped = re.sub(r"[\[\]{}]", _escaped_character, text)
    for name in properties:
        escaped = escaped.replace(f"[\\[]{name}[\\]]", f"[{name}]")
    return escaped


def _escaped_character(match: re.Match) -> str:
    """One bracket or brace as a formatted value's literal character."""
    return f"[\\{match.group(0)}]"


def secure_data_script(parent: str, folder: str, *, is_tree_closed: bool) -> str:
    """What an install runs once its functions are defined, to take the
    Neutrino folder and its own data folder.

    Each folder that is not kept, a link, another account's, or one whose
    access list lets another account change it, is set aside and made anew
    with its access list; one that cannot be taken ends the script with 1,
    and so does an access list that cannot be set. The Neutrino folder then
    gets its whole access list, and so does a data folder whose tree is
    closed: every entry under it that is the install's has its access list
    reset, and every other is set aside.

    Args:
        parent: The Neutrino folder's path.
        folder: The data folder's path.
        is_tree_closed: Whether the data folder's tree is closed.

    Returns:
        The PowerShell statements, holding no double quote.
    """
    script = (
        f"$parent = '{parent}'.TrimEnd('\\'); $folder = '{folder}'.TrimEnd('\\'); "
        f"if (-not (Take-Folder $parent '{DATA_PARENT_SDDL}' 'Test-Parent')) "
        "{ exit 1 }; "
        f"try {{ Set-List $parent '{DATA_PARENT_SDDL}' }} catch {{ exit 1 }}; "
        f"if (-not (Take-Folder $folder '{DATA_FOLDER_SDDL}' 'Test-Folder')) "
        "{ exit 1 }"
    )
    if is_tree_closed:
        script += (
            f"; try {{ Set-List $folder '{DATA_FOLDER_SDDL}' }} catch {{ exit 1 }}; "
            "Close-Tree $folder"
        )
    return script


def secure_data_command(directory: str, *, is_tree_closed: bool) -> str:
    """The command an install runs as SYSTEM to take its data folder and
    the Neutrino folder above it.

    Args:
        directory: The Id of the data folder's ``Directory``.
        is_tree_closed: Whether the data folder's tree is closed at every
            run.

    Returns:
        The command, a formatted value with both folders left to expand.
    """
    script = (
        SECURE_DATA_SYSTEM_FUNCTIONS
        + SECURE_DATA_STEP_FUNCTIONS
        + secure_data_script(
            f"[{DATA_PARENT_DIRECTORY}]",
            f"[{directory}]",
            is_tree_closed=is_tree_closed,
        )
    )
    return (
        '"[System64Folder]WindowsPowerShell\\v1.0\\powershell.exe" -NoProfile '
        '-NonInteractive -Command "'
        + formatted_literal(script, (DATA_PARENT_DIRECTORY, directory))
        + '"'
    )


def package_source(
    *,
    name: str,
    manufacturer: str,
    version: str,
    upgrade_code: str,
    body: str,
    upgrade_schedule: str = "",
) -> str:
    """The whole ``.wxs`` document around a package's body.

    Args:
        name: The product name.
        manufacturer: The Manufacturer field.
        version: The version being packaged.
        upgrade_code: The product's identity across every version it ships
            as.
        body: The XML inside ``Package``, holes already filled.
        upgrade_schedule: When the earlier version is removed, as
            ``MajorUpgrade``'s ``Schedule`` names it; WiX's own default,
            before the install's transaction, when empty.

    Returns:
        The .wxs document.
    """
    schedule = (
        f'\n                  Schedule="{attribute_text(upgrade_schedule)}"'
        if upgrade_schedule
        else ""
    )
    return (
        fill(
            PACKAGE_SOURCE,
            {
                "NAME": name,
                "MANUFACTURER": manufacturer,
                "VERSION": version,
                "UPGRADE_CODE": upgrade_code,
            },
        )
        .replace("@SCHEDULE@", schedule)
        .replace("@BODY@", body.rstrip("\n"))
    )


def element(tag: str, attributes: dict, children: tuple = ()) -> str:
    """One XML element with its attributes escaped.

    Args:
        tag: The element's name, with its namespace prefix when it has one.
        attributes: ``{name: value}``, written in order.
        children: Child elements already written.

    Returns:
        The element; self-closing when it has no children.
    """
    written = "".join(
        f' {key}="{attribute_text(str(value))}"' for key, value in attributes.items()
    )
    if not children:
        return f"<{tag}{written} />"
    return f"<{tag}{written}>{''.join(children)}</{tag}>"


def permission_ex(user: str, rights: tuple = ("GenericAll",)) -> str:
    """A ``util:PermissionEx`` granting rights to one account.

    Args:
        user: The account, such as ``Administrators`` or ``LocalSystem``.
        rights: The rights granted, as WiX names them.

    Returns:
        The element.
    """
    return element("util:PermissionEx", {"User": user, **dict.fromkeys(rights, "yes")})


def service_component(
    *,
    component_id: str,
    source: Path,
    service_name: str,
    display_name: str,
    description: str,
    arguments: str = "",
    account: str = "LocalSystem",
    start: str = "auto",
    permissions: tuple = (),
    is_started_on_install: bool = True,
    also: tuple = (),
) -> str:
    """A component holding a service's binary, its registration and its
    control: stopped on install and removal, removed on removal, and
    started on install when asked.

    Args:
        component_id: The component's Id; the file's is derived from it.
        source: The binary on the build machine.
        service_name: The name the service control manager knows.
        display_name: The name the Services console shows.
        description: The description the Services console shows.
        arguments: The command line the service is started with.
        account: The account it runs as.
        start: ``auto``, ``demand`` or ``disabled``.
        permissions: :func:`permission_ex` elements set on the service.
        is_started_on_install: Whether the install starts it; False leaves
            it registered and stopped.
        also: More elements of the component, such as the control of
            another service.

    Returns:
        The component element.
    """
    return element(
        "Component",
        {"Id": component_id, "Guid": "*"},
        (
            element(
                "File",
                {"Id": f"{component_id}File", "Source": str(source), "KeyPath": "yes"},
            ),
        )
        + service_entries(
            entry_id=component_id,
            service_name=service_name,
            display_name=display_name,
            description=description,
            arguments=arguments,
            account=account,
            start=start,
            permissions=permissions,
            is_started_on_install=is_started_on_install,
        )
        + tuple(also),
    )


def service_entries(
    *,
    entry_id: str,
    service_name: str,
    display_name: str,
    description: str,
    arguments: str = "",
    account: str = "LocalSystem",
    start: str = "auto",
    permissions: tuple = (),
    is_started_on_install: bool = True,
) -> tuple:
    """One service's registration and control, for the component holding its binary.

    Args:
        entry_id: The prefix of the two elements' Ids.
        service_name: The name the service control manager knows.
        display_name: The name the Services console shows.
        description: The description the Services console shows.
        arguments: The command line the service is started with.
        account: The account it runs as.
        start: ``auto``, ``demand`` or ``disabled``.
        permissions: :func:`permission_ex` elements set on the service.
        is_started_on_install: Whether the install starts it.

    Returns:
        The ``ServiceInstall`` and the ``ServiceControl`` elements.
    """
    install = {
        "Id": f"{entry_id}Install",
        "Name": service_name,
        "DisplayName": display_name,
        "Description": description,
        "Type": "ownProcess",
        "Start": start,
        "ErrorControl": "normal",
        "Account": account,
    }
    if arguments:
        install["Arguments"] = arguments
    control = {"Id": f"{entry_id}Control", "Name": service_name}
    if is_started_on_install:
        control["Start"] = "install"
    control.update({"Stop": "both", "Remove": "uninstall", "Wait": "yes"})
    return (
        element("ServiceInstall", install, permissions),
        element("ServiceControl", control),
    )


def custom_action(
    action_id: str,
    *,
    execute: str = "deferred",
    is_impersonated: bool = False,
    is_failure_ignored: bool = False,
    **attributes: str,
) -> str:
    """A ``CustomAction``.

    Args:
        action_id: Its Id.
        execute: ``immediate`` or ``deferred``.
        is_impersonated: Whether a deferred action runs as the person
            installing rather than as the system.
        is_failure_ignored: Whether its exit code is ignored.
        **attributes: What it runs: ``FileRef`` and ``ExeCommand``,
            ``Directory`` and ``ExeCommand``, or ``BinaryRef`` and
            ``DllEntry``.

    Returns:
        The element.
    """
    written = {"Id": action_id, **attributes, "Execute": execute}
    if execute == "deferred":
        written["Impersonate"] = "yes" if is_impersonated else "no"
    written["Return"] = "ignore" if is_failure_ignored else "check"
    return element("CustomAction", written)


def quiet_command(action_id: str, command: str, machine: str = "amd64") -> str:
    """The two custom actions that run one command as SYSTEM with no window.

    Args:
        action_id: The Id of the deferred action, which runs the command and
            fails the install when it exits with anything but 0.
            ``Set<action_id>`` is the immediate one that hands it the
            command.
        command: The command, a formatted value.
        machine: ``amd64`` or ``arm64``, whose Util library runs it.

    Returns:
        Both elements.
    """
    return element(
        "CustomAction",
        {
            "Id": f"Set{action_id}",
            "Property": action_id,
            "Value": command,
            "Execute": "immediate",
        },
    ) + custom_action(
        action_id,
        BinaryRef=UTIL_LIBRARY[machine],
        DllEntry="WixQuietExec",
    )


def directory(directory_id: str, name: str, children: tuple = ()) -> str:
    """A ``Directory`` under whatever it is written in.

    Args:
        directory_id: Its Id.
        name: The folder's name on disk.
        children: Directories under it.

    Returns:
        The element.
    """
    return element("Directory", {"Id": directory_id, "Name": name}, children)


def write_license_rtf(source: Path, target: Path) -> Path:
    """Write a plain-text licence as the rich text the wizard's first page
    reads.

    Args:
        source: The licence.
        target: Where to write the RTF.

    Returns:
        The path written.

    Raises:
        SystemExit: When there is no licence at ``source``.
    """
    if not source.is_file():
        raise SystemExit(f"the installer shows a licence and there is none at {source}")
    body = source.read_text(encoding="utf-8")
    for character, escaped in (("\\", "\\\\"), ("{", "\\{"), ("}", "\\}")):
        body = body.replace(character, escaped)
    paragraphs = "\\par\n".join(body.splitlines())
    target.write_text(
        "{\\rtf1\\ansi\\deff0{\\fonttbl{\\f0\\fnil\\fcharset0 Segoe UI;}}\n"
        "\\fs18\n" + paragraphs + "\n}\n",
        encoding="ascii",
        errors="replace",
    )
    return target


def build(
    source: Path,
    target: Path,
    machine: str,
    extensions: tuple = (WIX_UTIL_EXTENSION, WIX_UI_EXTENSION),
) -> None:
    """Run wix over a written source.

    Args:
        source: The .wxs to compile.
        target: Where the .msi should land.
        machine: ``amd64`` or ``arm64``, which the msi declares as its
            platform.
        extensions: The extensions the source's elements come from.

    Raises:
        SystemExit: If WiX is not installed, or refuses the source.
    """
    wix = shutil.which("wix")
    if wix is None:
        added = "".join(f" && wix extension add -g {name}" for name in extensions)
        raise SystemExit(
            "WiX is needed to build a Windows installer: "
            f"dotnet tool install --global wix --version {WIX_VERSION}{added}"
        )
    command = [wix, "build", "-arch", MSI_PLATFORMS[machine]]
    for name in extensions:
        command += ["-ext", name]
    command += ["-out", str(target), str(source)]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit((result.stdout or result.stderr).strip())
