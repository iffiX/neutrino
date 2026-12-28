"""A desktop program's shortcut, and whether a machine has a desktop for one.

A module whose component installs a program with a window names its
shortcut in the recipe's ``desktops``: the shortcut's name, the program and
its icon under the module's directory, and the variables a Linux shortcut
sets. One shortcut stands per module on each system:

* Linux: ``/usr/share/applications/neutrino-<module>.desktop``, its icon
  copied to ``/usr/share/pixmaps/neutrino-<module>.<ext>``; an AppImage
  the recipe names no icon for gives the icon its image carries.
* Windows: ``<name>.lnk`` in the Start menu every account sees, under
  ``%ProgramData%``, written through the agent's PowerShell host.
* macOS: ``/Applications/<name>.app``, a link to the program's bundle.

A Windows or a macOS shortcut of that name the module did not make is a
person's, and it is neither replaced nor removed. An Electron program's
sandbox helper on Linux is made setuid root.

Not pure: writes and removes files, and asks the PowerShell host on Windows.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import glob
import ntpath
import os
import re
import shutil
import tempfile

from neutrino_agent.constants import (
    AGENT_DESKTOP_APPIMAGE_SUFFIX,
    AGENT_DESKTOP_DARWIN_APPLICATIONS_DIR,
    AGENT_DESKTOP_LINUX_CATEGORIES,
    AGENT_DESKTOP_LINUX_ENTRY_DIR,
    AGENT_DESKTOP_LINUX_ICON_DIR,
    AGENT_DESKTOP_LINUX_PREFIX,
    AGENT_DESKTOP_LINUX_SANDBOX_HELPER,
    AGENT_DESKTOP_LINUX_SANDBOX_MODE,
    AGENT_DESKTOP_LINUX_SESSION_DIRS,
    AGENT_DESKTOP_WINDOWS_SHELL,
    AGENT_DESKTOP_WINDOWS_START_MENU_PARTS,
    AGENT_WINDOWS_PROGRAM_DATA_DEFAULT,
)
from neutrino_agent.modules.shared.appimage_icon import read_appimage_icon

# A word a Linux desktop file's ``Exec`` takes as it is.
PLAIN_WORD = re.compile(r"[A-Za-z0-9_./+=:,@-]+")
# The characters a quoted ``Exec`` word escapes.
EXEC_ESCAPED = re.compile(r'([`"$\\])')


def has_desktop(os_name: str) -> bool:
    """Whether this machine has a desktop a program with a window can open on.

    Args:
        os_name: ``linux``, ``windows`` or ``darwin``.

    Returns:
        True on macOS; on Windows while the system's shell program is there,
        which Server Core lacks; on Linux while a desktop session is
        installed, a ``.desktop`` file under ``/usr/share/xsessions`` or
        ``/usr/share/wayland-sessions``.
    """
    if os_name == "darwin":
        return True
    if os_name == "windows":
        root = os.environ.get("SystemRoot") or os.environ.get("windir") or ""
        return bool(root) and os.path.isfile(
            ntpath.join(root, AGENT_DESKTOP_WINDOWS_SHELL)
        )
    if os_name == "linux":
        return any(
            glob.glob(os.path.join(folder, "*.desktop"))
            for folder in AGENT_DESKTOP_LINUX_SESSION_DIRS
        )
    return False


def allow_sandbox_helper(directory: str) -> bool:
    """Make an Electron program's sandbox helper setuid root.

    Args:
        directory: The program's directory, which holds ``chrome-sandbox``.

    Returns:
        Whether the helper is there.

    Raises:
        OSError: When its owner or its mode cannot be changed.
    """
    path = os.path.join(directory, AGENT_DESKTOP_LINUX_SANDBOX_HELPER)
    if os.path.islink(path) or not os.path.isfile(path):
        return False
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        os.chown(path, 0, 0)
    os.chmod(path, AGENT_DESKTOP_LINUX_SANDBOX_MODE)
    return True


def make_shortcut(platform, module: str, module_dir: str, desktop: dict) -> str:
    """Make one module's shortcut to its desktop program, replacing the module's own.

    Args:
        platform: The machine's platform; on Windows its ``powershell_host``
            writes the shortcut.
        module: The module's name.
        module_dir: The module's directory under the state root.
        desktop: ``{name, program, icon, environment}`` as the recipe's
            ``desktops`` names it, ``program`` and ``icon`` under
            ``module_dir`` with ``/`` between their parts.

    Returns:
        The shortcut's path; empty where a shortcut of that name is a
        person's, which stays.

    Raises:
        ValueError: For a system that takes no shortcut, or a desktop with
            no name or no program.
        OSError: When the shortcut cannot be written.
        ModuleApplyError: When the PowerShell host refuses it.
    """
    name = str(desktop.get("name", "") or "")
    program = str(desktop.get("program", "") or "")
    if not name or not program:
        raise ValueError(f"{module}: a shortcut names a name and a program")
    os_name = platform.os_name
    if os_name == "linux":
        return _make_linux(module, module_dir, desktop)
    if os_name == "darwin":
        return _make_darwin(module_dir, name, program)
    if os_name == "windows":
        return _make_windows(platform, module_dir, name, program)
    raise ValueError(f"{module}: no shortcut on {os_name!r}")


def remove_shortcut(platform, module: str, module_dir: str, desktop: dict) -> None:
    """Remove one module's shortcut; a person's shortcut of the same name stays.

    Args:
        platform: The machine's platform.
        module: The module's name.
        module_dir: The module's directory under the state root.
        desktop: The shortcut as the recipe's ``desktops`` names it.

    Raises:
        OSError: When the shortcut cannot be removed.
        ModuleApplyError: When the PowerShell host refuses to read it.
    """
    os_name = platform.os_name
    name = str(desktop.get("name", "") or "")
    if os_name == "linux":
        _remove_file(linux_entry_path(module))
        for icon in glob.glob(
            os.path.join(AGENT_DESKTOP_LINUX_ICON_DIR, linux_file_stem(module) + ".*")
        ):
            _remove_file(icon)
    elif os_name == "darwin" and name:
        path = darwin_entry_path(name)
        if _is_link_into(path, module_dir):
            _remove_file(path)
    elif os_name == "windows" and name:
        path = windows_entry_path(name)
        if os.path.isfile(path) and _is_under(
            _windows_target(platform, path), module_dir, is_windows=True
        ):
            _remove_file(path)


def linux_file_stem(module: str) -> str:
    """The name a module's Linux desktop file and icon take, less the extension."""
    return AGENT_DESKTOP_LINUX_PREFIX + module


def linux_entry_path(module: str) -> str:
    """Where a module's Linux desktop file is."""
    return os.path.join(
        AGENT_DESKTOP_LINUX_ENTRY_DIR, linux_file_stem(module) + ".desktop"
    )


def darwin_entry_path(name: str) -> str:
    """Where a shortcut of one name is in macOS's Applications folder."""
    return os.path.join(AGENT_DESKTOP_DARWIN_APPLICATIONS_DIR, name + ".app")


def windows_entry_path(name: str) -> str:
    """Where a shortcut of one name is in the Start menu every account sees."""
    program_data = os.environ.get("ProgramData") or AGENT_WINDOWS_PROGRAM_DATA_DEFAULT
    return ntpath.join(
        program_data, *AGENT_DESKTOP_WINDOWS_START_MENU_PARTS, name + ".lnk"
    )


def linux_entry_text(name: str, program: str, icon: str, environment: dict) -> str:
    """A Linux desktop file that starts a program. Pure.

    Args:
        name: The shortcut's name.
        program: The program's absolute path.
        icon: The icon's absolute path; empty for none.
        environment: The variables the program starts with.

    Returns:
        The file's text: ``Exec`` runs ``env`` with the variables before
        the program where there are any, each word quoted as the Desktop
        Entry specification quotes it.
    """
    words = []
    if environment:
        words.append("env")
        words += [f"{key}={value}" for key, value in sorted(environment.items())]
    words.append(program)
    line = " ".join(_exec_word(word) for word in words) + " %F"
    lines = [
        "[Desktop Entry]",
        "Type=Application",
        f"Name={name}",
        f"Exec={line}",
    ]
    if icon:
        lines.append(f"Icon={icon}")
    lines += ["Terminal=false", f"Categories={AGENT_DESKTOP_LINUX_CATEGORIES}"]
    return "\n".join(lines) + "\n"


def _exec_word(word: str) -> str:
    """One word of a desktop file's ``Exec``, quoted and escaped as its string value needs."""
    if PLAIN_WORD.fullmatch(word):
        quoted = word
    else:
        quoted = '"' + EXEC_ESCAPED.sub(r"\\\1", word) + '"'
    return quoted.replace("\\", "\\\\").replace("%", "%%")


def _make_linux(module: str, module_dir: str, desktop: dict) -> str:
    """Write a module's desktop file, and copy its icon beside the system's."""
    program = _under(module_dir, str(desktop["program"]), os.path.join)
    icon = ""
    if desktop.get("icon"):
        source = _under(module_dir, str(desktop["icon"]), os.path.join)
        extension = os.path.splitext(source)[1] or ".png"
        icon = os.path.join(
            AGENT_DESKTOP_LINUX_ICON_DIR, linux_file_stem(module) + extension
        )
        os.makedirs(AGENT_DESKTOP_LINUX_ICON_DIR, exist_ok=True)
        _write_copy(source, icon)
    elif program.lower().endswith(AGENT_DESKTOP_APPIMAGE_SUFFIX):
        icon = _write_appimage_icon(module, program)
    path = linux_entry_path(module)
    os.makedirs(AGENT_DESKTOP_LINUX_ENTRY_DIR, exist_ok=True)
    _write_text(
        path,
        linux_entry_text(
            str(desktop["name"]),
            program,
            icon,
            dict(desktop.get("environment") or {}),
        ),
    )
    return path


def _write_appimage_icon(module: str, program: str) -> str:
    """Write the icon an AppImage carries beside the system's, replacing the module's own; empty where the image gives none."""
    try:
        data, extension = read_appimage_icon(program)
    except (ValueError, OSError):
        return ""
    for held in glob.glob(
        os.path.join(AGENT_DESKTOP_LINUX_ICON_DIR, linux_file_stem(module) + ".*")
    ):
        _remove_file(held)
    icon = os.path.join(
        AGENT_DESKTOP_LINUX_ICON_DIR, linux_file_stem(module) + extension
    )
    os.makedirs(AGENT_DESKTOP_LINUX_ICON_DIR, exist_ok=True)
    _write_bytes(icon, data)
    return icon


def _make_darwin(module_dir: str, name: str, program: str) -> str:
    """Link a module's bundle into the Applications folder, unless a person's entry of that name is there."""
    path = darwin_entry_path(name)
    if os.path.lexists(path) and not _is_link_into(path, module_dir):
        return ""
    target = _under(module_dir, program, os.path.join)
    temporary = path + ".neutrino"
    _remove_file(temporary)
    os.symlink(target, temporary)
    os.replace(temporary, path)
    return path


def _make_windows(platform, module_dir: str, name: str, program: str) -> str:
    """Write a module's Start menu shortcut, unless a person's shortcut of that name is there."""
    path = windows_entry_path(name)
    if os.path.isfile(path) and not _is_under(
        _windows_target(platform, path), module_dir, is_windows=True
    ):
        return ""
    target = _under(module_dir, program, ntpath.join)
    platform.powershell_host.call(
        "shortcut_write",
        {"path": path, "target": target, "directory": ntpath.dirname(target)},
    )
    return path


def _windows_target(platform, path: str) -> str:
    """The program a Windows shortcut starts, empty where it names none."""
    answer = platform.powershell_host.call("shortcut_read", {"path": path})
    return str((answer or {}).get("target", "") or "")


def _under(module_dir: str, relative: str, join) -> str:
    """A path the recipe names under the module's directory, its parts joined by the system's separator."""
    return join(module_dir, *[part for part in relative.split("/") if part])


def _is_under(path: str, folder: str, *, is_windows: bool = False) -> bool:
    """Whether a path is inside a folder, without case on Windows. Pure."""
    if not path or not folder:
        return False
    if is_windows:
        path = path.lower().replace("/", "\\").rstrip("\\")
        folder = folder.lower().replace("/", "\\").rstrip("\\")
        return path.startswith(folder + "\\")
    return path.startswith(folder.rstrip("/") + "/")


def _is_link_into(path: str, folder: str) -> bool:
    """Whether a path is a link whose target is inside a folder."""
    if not os.path.islink(path):
        return False
    try:
        target = os.readlink(path)
    except OSError:
        return False
    return _is_under(target, folder)


def _write_text(path: str, text: str) -> None:
    """Write a file readable by every account in one rename."""
    handle, temporary = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".neutrino_")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    except BaseException:
        _remove_file(temporary)
        raise


def _write_bytes(path: str, data: bytes) -> None:
    """Write bytes to a file readable by every account in one rename."""
    handle, temporary = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".neutrino_")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    except BaseException:
        _remove_file(temporary)
        raise


def _write_copy(source: str, path: str) -> None:
    """Copy a file readable by every account in one rename."""
    handle, temporary = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".neutrino_")
    os.close(handle)
    try:
        shutil.copyfile(source, temporary)
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    except BaseException:
        _remove_file(temporary)
        raise


def _remove_file(path: str) -> None:
    """Delete a file or a link; nothing happens when it is not there."""
    try:
        os.unlink(path)
    except FileNotFoundError:
        return
