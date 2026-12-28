"""A person's copy on Windows: what a removed per-account install leaves in the account's hive.

What these pin: the uninstall entries of a folder found by their location,
uninstaller or icon; the folder taken out of a ``PATH`` value with every
other part kept; and the cleanup of an account's hive, loaded or not: the
entries of the removed folder deleted, the folder out of the user ``PATH``,
every other entry and part kept, and a hive nobody had loaded loaded and
unloaded again.
"""

from types import SimpleNamespace

from neutrino_agent.modules.shared import conflict

APP = "C:\\Users\\anna\\AppData\\Local\\Programs\\Ollama"
SID = "S-1-5-21-1-2-3-1001"
UNINSTALL = conflict.UNINSTALL_LIST_KEY


class FakeKey:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def Close(self):
        pass


class FakeWinreg:
    """A registry of ``{(root, path): {value: (data, kind)}}`` with the calls the cleanup makes."""

    HKEY_LOCAL_MACHINE = "HKLM"
    HKEY_USERS = "HKU"
    KEY_READ = 1
    KEY_SET_VALUE = 2
    KEY_WOW64_64KEY = 4

    def __init__(self, keys):
        self.keys = {key: dict(values) for key, values in keys.items()}

    def _path(self, root, path):
        if isinstance(root, FakeKey):
            return root.path[0], root.path[1] + "\\" + path
        return root, path

    def OpenKey(self, root, path, reserved=0, access=0):
        key = self._path(root, path)
        if key not in self.keys:
            raise OSError("no key")
        return FakeKey(key)

    def EnumKey(self, key, index):
        root, path = key.path
        children = sorted(
            {
                held[len(path) + 1 :].split("\\")[0]
                for top, held in self.keys
                if top == root and held.startswith(path + "\\")
            }
        )
        if index >= len(children):
            raise OSError("no more")
        return children[index]

    def QueryValueEx(self, key, value):
        values = self.keys[key.path]
        if value not in values:
            raise OSError("no value")
        return values[value]

    def SetValueEx(self, key, value, reserved, kind, data):
        self.keys[key.path][value] = (data, kind)

    def DeleteKey(self, root, path):
        del self.keys[(root, path)]

    def ExpandEnvironmentStrings(self, text):
        return text.replace("%SystemDrive%", "C:")


def hive(base):
    return {
        ("HKU", base): {},
        ("HKU", base + "\\" + UNINSTALL): {},
        ("HKU", base + "\\" + UNINSTALL + "\\{44E8}_is1"): {
            "UninstallString": ('"' + APP + '\\unins000.exe"', 1),
        },
        ("HKU", base + "\\" + UNINSTALL + "\\Other"): {
            "InstallLocation": ("C:\\Users\\anna\\Other", 1),
        },
        ("HKU", base + "\\Environment"): {
            "Path": ("C:\\Users\\anna\\bin;" + APP + "\\;%USERPROFILE%\\x", 2),
        },
    }


def registry(base, *, is_loaded):
    keys = {
        ("HKLM", conflict.PROFILE_LIST_KEY): {},
        ("HKLM", conflict.PROFILE_LIST_KEY + "\\" + SID): {
            "ProfileImagePath": ("%SystemDrive%\\Users\\anna", 2),
        },
    }
    if is_loaded:
        keys.update(hive(base))
    return FakeWinreg(keys)


def test_the_entries_of_a_folder_are_found_by_location_uninstaller_or_icon():
    entries = [
        {"key": "a", "InstallLocation": APP + "\\"},
        {"key": "b", "UninstallString": '"' + APP + '\\unins000.exe" /SILENT'},
        {"key": "c", "DisplayIcon": APP + "\\ollama app.exe,0"},
        {"key": "d", "UninstallString": "C:\\Users\\anna\\Other\\unins000.exe"},
    ]

    assert [entry["key"] for entry in conflict.entries_in(APP, entries)] == [
        "a",
        "b",
        "c",
    ]


def test_a_folder_leaves_a_path_value_with_every_other_part_kept():
    value = "C:\\Windows;" + APP.lower() + "\\;;%USERPROFILE%\\x"

    assert conflict.path_without(value, APP) == "C:\\Windows;;%USERPROFILE%\\x"
    assert conflict.path_without("C:\\Windows", APP) == "C:\\Windows"


def test_a_loaded_hive_loses_the_folder_s_entry_and_path_part(monkeypatch):
    fake = registry(SID, is_loaded=True)
    monkeypatch.setattr(conflict, "winreg", fake)
    ran: list = []

    conflict.remove_user_traces(
        "C:\\Users\\anna",
        APP,
        run=lambda command, **kwargs: ran.append(command),
        log=lambda line: None,
    )

    assert ("HKU", SID + "\\" + UNINSTALL + "\\{44E8}_is1") not in fake.keys
    assert ("HKU", SID + "\\" + UNINSTALL + "\\Other") in fake.keys
    assert fake.keys[("HKU", SID + "\\Environment")]["Path"] == (
        "C:\\Users\\anna\\bin;%USERPROFILE%\\x",
        2,
    )
    assert ran == []


def test_a_hive_nobody_loaded_is_loaded_cleaned_and_unloaded(monkeypatch):
    loaded = conflict.USER_HIVE_LOAD_PREFIX + SID
    fake = registry(SID, is_loaded=False)
    monkeypatch.setattr(conflict, "winreg", fake)
    ran: list = []

    def run(command, **kwargs):
        ran.append(command)
        if command[1] == "load":
            fake.keys.update(hive(loaded))
        return SimpleNamespace(is_success=True)

    conflict.remove_user_traces("C:\\Users\\anna", APP, run=run, log=lambda line: None)

    assert ran == [
        ["reg", "load", "HKU\\" + loaded, "C:\\Users\\anna\\NTUSER.DAT"],
        ["reg", "unload", "HKU\\" + loaded],
    ]
    assert ("HKU", loaded + "\\" + UNINSTALL + "\\{44E8}_is1") not in fake.keys
    assert (
        "Programs\\Ollama"
        not in fake.keys[("HKU", loaded + "\\Environment")]["Path"][0]
    )


def test_a_profile_windows_does_not_list_is_left(monkeypatch):
    fake = registry(SID, is_loaded=True)
    monkeypatch.setattr(conflict, "winreg", fake)

    conflict.remove_user_traces(
        "C:\\Users\\bob", APP, run=lambda command, **kwargs: None, log=print
    )

    assert ("HKU", SID + "\\" + UNINSTALL + "\\{44E8}_is1") in fake.keys
