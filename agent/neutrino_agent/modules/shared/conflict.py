"""A person's own copy of a module's software, which the module cannot run beside.

A module whose software holds one port, one service name or one program
folder reports a copy the person installed as ``conflict {name, version,
source}`` on its row, ``source`` being ``package`` for a system package,
``script`` for the publisher's install script and ``app`` for the
publisher's app. The person's press removes the copy the way it came: a
package through the system's package manager, an app on Windows by its
own uninstaller with no window, an app on macOS by its bundle. The
helpers here read what a copy is without running anything of it: the
package database, the registry's uninstall list, a file's version resource
and a bundle's ``Info.plist``.

Not pure: reads the package database and the registry, and runs
uninstallers.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import ntpath
import os
import plistlib
import shutil
import stat

from neutrino_agent.modules.shared import installers
from neutrino_agent.modules.shared.subprocess_run import run as run_command

try:
    import winreg
except ImportError:  # Only Windows has the registry.
    winreg = None

CONFLICT_SOURCE_PACKAGE = "package"
CONFLICT_SOURCE_SCRIPT = "script"
CONFLICT_SOURCE_APP = "app"
# The machine's uninstall list, read in the 64-bit and the 32-bit view.
UNINSTALL_LIST_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
# The values an entry of that list is read by.
UNINSTALL_VALUES = (
    "DisplayVersion",
    "InstallLocation",
    "UninstallString",
    "QuietUninstallString",
    "DisplayIcon",
    "WindowsInstaller",
)
# Where Windows lists each profile under its SID, and the value naming its folder.
PROFILE_LIST_KEY = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList"
PROFILE_PATH_VALUE = "ProfileImagePath"
# An account's own environment in its hive, its PATH value, the hive's file
# in a profile, and the name an unloaded hive is loaded under.
USER_ENVIRONMENT_KEY = "Environment"
USER_PATH_VALUE = "Path"
USER_HIVE_FILE = "NTUSER.DAT"
USER_HIVE_LOAD_PREFIX = "neutrino_conflict_"
# How an Inno Setup uninstaller's file name starts.
INNO_UNINSTALLER_PREFIX = "unins"
# How long a package database read may take.
PACKAGE_READ_TIMEOUT_S = 30


def conflict(name: str, version: str, source: str) -> dict:
    """One row's ``conflict``. Pure.

    Args:
        name: The program's name, as ``Ollama``.
        version: Its version; empty when unknown.
        source: ``package``, ``script`` or ``app``.

    Returns:
        ``{name, version, source}``.
    """
    return {"name": name, "version": version, "source": source}


def package_of(path: str, run=run_command) -> tuple:
    """The system package that owns a file, and its version.

    Args:
        path: The file.
        run: Runs one command as :func:`subprocess_run.run` does.

    Returns:
        ``(package, version)``; ``("", "")`` when no package owns it or the
        system has none of dpkg, rpm and pacman.
    """
    try:
        if shutil.which("dpkg-query"):
            owned = run(
                ["dpkg-query", "-S", path],
                is_checked=False,
                timeout_s=PACKAGE_READ_TIMEOUT_S,
            )
            if not owned.is_success:
                return "", ""
            package = owned.stdout.split(":", 1)[0].strip().split(",")[0].strip()
            if not package:
                return "", ""
            version = run(
                ["dpkg-query", "-W", "-f=${Version}", package],
                is_checked=False,
                timeout_s=PACKAGE_READ_TIMEOUT_S,
            )
            return package, version.stdout.strip() if version.is_success else ""
        if shutil.which("rpm"):
            owned = run(
                ["rpm", "-qf", "--qf", "%{NAME} %{VERSION}\\n", path],
                is_checked=False,
                timeout_s=PACKAGE_READ_TIMEOUT_S,
            )
            parts = owned.stdout.split() if owned.is_success else []
            return (parts[0], parts[1]) if len(parts) >= 2 else ("", "")
        if shutil.which("pacman"):
            owned = run(
                ["pacman", "-Qo", path],
                is_checked=False,
                timeout_s=PACKAGE_READ_TIMEOUT_S,
            )
            parts = owned.stdout.split() if owned.is_success else []
            return (parts[-2], parts[-1]) if len(parts) >= 2 else ("", "")
    except OSError:
        return "", ""
    return "", ""


def bundle_version(app: str) -> str:
    """A macOS bundle's version, from its ``Info.plist``.

    Args:
        app: The bundle, as ``/Applications/Ollama.app``.

    Returns:
        ``CFBundleShortVersionString``, else ``CFBundleVersion``; empty when
        neither can be read.
    """
    try:
        with open(os.path.join(app, "Contents", "Info.plist"), "rb") as stream:
            held = plistlib.load(stream)
    except (OSError, ValueError, plistlib.InvalidFileException):
        return ""
    if not isinstance(held, dict):
        return ""
    return str(
        held.get("CFBundleShortVersionString") or held.get("CFBundleVersion") or ""
    )


def file_version(path: str) -> str:
    """A Windows program's version, from its version resource.

    Args:
        path: The program.

    Returns:
        ``major.minor.build.revision``; empty off Windows or when the file
        has no version resource.
    """
    if os.name != "nt":
        return ""
    import ctypes
    from ctypes import wintypes

    version_dll = ctypes.WinDLL("version")
    size = version_dll.GetFileVersionInfoSizeW(path, None)
    if not size:
        return ""
    data = ctypes.create_string_buffer(size)
    if not version_dll.GetFileVersionInfoW(path, 0, size, data):
        return ""
    pointer = ctypes.c_void_p()
    length = wintypes.UINT()
    if not version_dll.VerQueryValueW(
        data, "\\", ctypes.byref(pointer), ctypes.byref(length)
    ):
        return ""
    words = (wintypes.DWORD * 13).from_address(pointer.value)
    major, minor = words[4] >> 16, words[4] & 0xFFFF
    build, revision = words[5] >> 16, words[5] & 0xFFFF
    return f"{major}.{minor}.{build}.{revision}"


def uninstall_entries() -> list:
    """Every entry of the machine's uninstall list, both views.

    Returns:
        ``{key, ...}`` per entry, ``key`` its name and each of
        :data:`UNINSTALL_VALUES` it holds; empty off Windows.
    """
    if winreg is None:
        return []
    found = []
    for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            listed = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                UNINSTALL_LIST_KEY,
                0,
                winreg.KEY_READ | view,
            )
        except OSError:
            continue
        with listed:
            index = 0
            while True:
                try:
                    name = winreg.EnumKey(listed, index)
                except OSError:
                    break
                index += 1
                entry = {"key": name}
                try:
                    with winreg.OpenKey(listed, name) as opened:
                        for value in UNINSTALL_VALUES:
                            try:
                                entry[value] = winreg.QueryValueEx(opened, value)[0]
                            except OSError:
                                continue
                except OSError:
                    continue
                found.append(entry)
    return found


def uninstall_entry(folder: str, entries=None) -> dict:
    """The uninstall list's entry of the program installed in one folder. Pure but for the read.

    Args:
        folder: The program's folder, as ``C:\\Program Files\\VSCodium``.
        entries: The list as :func:`uninstall_entries` reads it; None reads
            it.

    Returns:
        The entry whose ``InstallLocation`` is the folder, or whose
        uninstaller or icon lies in it; empty when none is.
    """
    held = uninstall_entries() if entries is None else entries
    root = ntpath.normcase(folder.rstrip("\\/"))
    for entry in held:
        location = ntpath.normcase(str(entry.get("InstallLocation", "") or ""))
        if location.rstrip("\\/") == root:
            return dict(entry)
    for entry in held:
        for value in ("UninstallString", "DisplayIcon"):
            program = ntpath.normcase(_first_path(str(entry.get(value, "") or "")))
            if program.startswith(root + "\\"):
                return dict(entry)
    return {}


def run_uninstall(entry: dict, *, log_path: str, arguments=()) -> None:
    """Run one entry's uninstaller with no window, and wait for it.

    A Windows Installer product is uninstalled by its code, an Inno Setup
    install by its ``unins*.exe`` with Inno's quiet flags, any other by its
    quiet command, else by its uninstaller with ``arguments``.

    Args:
        entry: The entry, as :func:`uninstall_entry` gives it.
        log_path: Where msiexec or Inno writes its log.
        arguments: What another uninstaller runs with no window with, as
            ``--uninstall``.

    Raises:
        InstallError: When the uninstaller fails or cannot run.
    """
    key = str(entry.get("key", "") or "")
    if entry.get("WindowsInstaller") == 1 and key.startswith("{"):
        installers.uninstall_msi(key, log_path=log_path)
        return
    command = str(entry.get("UninstallString", "") or "")
    program = _first_path(command)
    base = ntpath.basename(program).lower()
    if base.startswith(INNO_UNINSTALLER_PREFIX):
        installers.run_checked(
            [program, *installers.INNO_UNINSTALL_ARGUMENTS, f"/LOG={log_path}"],
            timeout_s=installers.INSTALL_TIMEOUT_S,
        )
        return
    quiet = str(entry.get("QuietUninstallString", "") or "")
    if quiet:
        installers.run_shell(quiet)
        return
    if program:
        installers.run_checked(
            [program, *arguments], timeout_s=installers.INSTALL_TIMEOUT_S
        )


def entries_in(folder: str, entries: list) -> list:
    """The uninstall entries of a program installed in one folder. Pure.

    Args:
        folder: The program's folder.
        entries: ``{key, ...}`` per entry, as :func:`uninstall_entries` gives them.

    Returns:
        Each entry whose ``InstallLocation`` is the folder, or whose
        uninstaller or icon lies in it.
    """
    root = ntpath.normcase(folder.rstrip("\\/"))
    found = []
    for entry in entries:
        location = ntpath.normcase(str(entry.get("InstallLocation", "") or ""))
        programs = [
            ntpath.normcase(_first_path(str(entry.get(value, "") or "")))
            for value in ("UninstallString", "DisplayIcon")
        ]
        if location.rstrip("\\/") == root or any(
            program.startswith(root + "\\") for program in programs
        ):
            found.append(entry)
    return found


def path_without(value: str, folder: str) -> str:
    """A ``PATH`` value with one folder taken out, every other part as it was. Pure.

    Args:
        value: The value, parts joined by ``;``.
        folder: The folder.

    Returns:
        The value without each part that names the folder.
    """
    root = ntpath.normcase(folder.rstrip("\\/"))
    return ";".join(
        part
        for part in value.split(";")
        if ntpath.normcase(part.strip().rstrip("\\/")) != root
    )


def remove_user_traces(
    profile: str, folder: str, *, run=run_command, log=print
) -> None:
    """Delete what a removed per-account install left in its account's hive.

    The account's uninstall entries of the folder go, and the folder leaves
    its user ``PATH``. A hive nobody has loaded is loaded under a name of
    its own for the change and unloaded after.

    Args:
        profile: The account's profile folder.
        folder: The program's folder, already removed.
        run: Runs one command as :func:`subprocess_run.run` does.
        log: Called with a line for each thing done.
    """
    if winreg is None:
        return
    sid = _profile_sid(profile)
    if not sid:
        return
    loaded = ""
    try:
        winreg.OpenKey(winreg.HKEY_USERS, sid).Close()
        base = sid
    except OSError:
        loaded = USER_HIVE_LOAD_PREFIX + sid
        result = run(
            [
                "reg",
                "load",
                "HKU\\" + loaded,
                ntpath.join(profile, USER_HIVE_FILE),
            ],
            is_checked=False,
        )
        if not result.is_success:
            log(f"could not load the hive of {profile}")
            return
        base = loaded
    try:
        _remove_user_entries(base, folder, log)
        _remove_user_path(base, folder, log)
    except OSError as error:
        log(f"could not change the hive of {profile}: {error}")
    finally:
        if loaded:
            run(["reg", "unload", "HKU\\" + loaded], is_checked=False)


def _profile_sid(profile: str) -> str:
    """The SID whose ``ProfileList`` entry names one profile folder; empty for none."""
    root = ntpath.normcase(profile.rstrip("\\/"))
    try:
        listed = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            PROFILE_LIST_KEY,
            0,
            winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
        )
    except OSError:
        return ""
    with listed:
        index = 0
        while True:
            try:
                sid = winreg.EnumKey(listed, index)
            except OSError:
                return ""
            index += 1
            try:
                with winreg.OpenKey(listed, sid) as opened:
                    held = winreg.QueryValueEx(opened, PROFILE_PATH_VALUE)[0]
            except OSError:
                continue
            path = winreg.ExpandEnvironmentStrings(str(held or ""))
            if ntpath.normcase(path.rstrip("\\/")) == root:
                return sid


def _remove_user_entries(base: str, folder: str, log) -> None:
    """Delete the uninstall entries of one folder in a loaded hive."""
    path = base + "\\" + UNINSTALL_LIST_KEY
    try:
        listed = winreg.OpenKey(winreg.HKEY_USERS, path, 0, winreg.KEY_READ)
    except OSError:
        return
    entries = []
    with listed:
        index = 0
        while True:
            try:
                name = winreg.EnumKey(listed, index)
            except OSError:
                break
            index += 1
            entry = {"key": name}
            try:
                with winreg.OpenKey(listed, name) as opened:
                    for value in UNINSTALL_VALUES:
                        try:
                            entry[value] = winreg.QueryValueEx(opened, value)[0]
                        except OSError:
                            continue
            except OSError:
                continue
            entries.append(entry)
    for entry in entries_in(folder, entries):
        try:
            winreg.DeleteKey(winreg.HKEY_USERS, path + "\\" + entry["key"])
        except OSError:
            continue
        log(f"deleted the account's uninstall entry {entry['key']}")


def _remove_user_path(base: str, folder: str, log) -> None:
    """Take one folder out of the user ``PATH`` of a loaded hive."""
    try:
        opened = winreg.OpenKey(
            winreg.HKEY_USERS,
            base + "\\" + USER_ENVIRONMENT_KEY,
            0,
            winreg.KEY_READ | winreg.KEY_SET_VALUE,
        )
    except OSError:
        return
    with opened:
        try:
            value, kind = winreg.QueryValueEx(opened, USER_PATH_VALUE)
        except OSError:
            return
        changed = path_without(str(value or ""), folder)
        if changed != value:
            winreg.SetValueEx(opened, USER_PATH_VALUE, 0, kind, changed)
            log(f"took {folder} out of the account's PATH")


def is_plain_path(path: str) -> bool:
    """Whether a path and every folder above it is no link and no junction.

    Args:
        path: The path.

    Returns:
        True while every level is a plain file or folder.
    """
    path = os.path.abspath(path)
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    while True:
        try:
            held = os.lstat(path)
        except OSError:
            return False
        if stat.S_ISLNK(held.st_mode) or (
            getattr(held, "st_file_attributes", 0) & reparse
        ):
            return False
        parent = os.path.dirname(path)
        if parent == path:
            return True
        path = parent


def _first_path(command: str) -> str:
    """The program a command line starts: its quoted first part, else up to its first ``.exe``. Pure."""
    command = command.strip()
    if command.startswith('"'):
        return command[1:].split('"', 1)[0]
    lowered = command.lower()
    at = lowered.find(".exe")
    if at >= 0:
        return command[: at + len(".exe")]
    return command.split(" ", 1)[0] if command else ""
