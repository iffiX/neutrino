"""A share's folder on Windows, opened by handle, with the Win32 calls faked.

What these pin: a folder is opened with its reparse point opened and never
followed; a folder that is a reparse point, or whose final path is not the
path asked because a folder above it is a junction, is refused ``ELOOP``
and its handle closed; a grant folds one inherited entry of the right's
mask for the account into the list read on that handle and sets it on the
same handle; the pass-through right folds ``(S,X,RA)``'s mask inherited by
nothing; a revoke folds one revoking entry per account; keeping a
folder's entries copies each inherited entry as its own and sets the list
protected on the handle. A tree goes entry by entry on handles opened with
the reparse point itself, a folder after what it holds, a junction inside
as itself and a read-only file with the attribute cleared first; an entry
whose handle resolves elsewhere is left with what leads to it, a tree that
is a junction or is reached through one is refused, and a kept folder stays
with the way to it. A person's models move file by file, each renamed on
its own checked handle, the target's own file, a junction and a file with a
second name staying; a folder swapped for a junction moves nothing of its
target, and a models folder that is a junction is refused.
"""

import ctypes
import errno
import struct
from types import SimpleNamespace

import pytest

from neutrino_agent.platforms import windows_folder
from neutrino_agent.platforms.windows_folder import (
    WindowsFolderAccess,
    WindowsPlainFiles,
)
from neutrino_agent.platforms import win32

HANDLE = 4242


class Kernel32:
    """CreateFileW, the file's facts and its final path, as a test says."""

    def __init__(self, *, attributes=win32.FILE_ATTRIBUTE_DIRECTORY, final=""):
        self.attributes = attributes
        self.final = final
        self.opened: list = []
        self.closed: list = []
        self.freed: list = []

    def CreateFileW(self, path, access, share, security, disposition, flags, template):
        self.opened.append((path, access, flags))
        return HANDLE

    def GetFileInformationByHandle(self, handle, facts):
        facts._obj.dwFileAttributes = self.attributes
        return 1

    def GetFinalPathNameByHandleW(self, handle, buffer, size, flags):
        buffer.value = "\\\\?\\" + (self.final or self.opened[-1][0])
        return len(buffer.value)

    def CloseHandle(self, handle):
        self.closed.append(handle)

    def LocalFree(self, pointer):
        self.freed.append(pointer)


class Advapi32:
    """The security calls, recording what they were handed."""

    def __init__(self, aces=()):
        self.set: list = []
        self.folded: list = []
        self.added: list = []
        self.sids: dict = {}
        self._sid_buffers: list = []
        self._aces = [ctypes.create_string_buffer(ace, len(ace)) for ace in aces]

    def GetSecurityInfo(self, handle, kind, what, owner, group, dacl, sacl, sd):
        return 0

    def SetEntriesInAclW(self, count, entries, old, new):
        for index in range(count):
            entry = entries[index]
            self.folded.append(
                (
                    entry.grfAccessPermissions,
                    entry.grfAccessMode,
                    entry.grfInheritance,
                    entry.Trustee.TrusteeForm,
                    (
                        ctypes.wstring_at(entry.Trustee.ptstrName)
                        if entry.Trustee.TrusteeForm == win32.TRUSTEE_IS_NAME
                        else self.sids[entry.Trustee.ptstrName]
                    ),
                )
            )
        return 0

    def ConvertStringSidToSidW(self, text, sid):
        buffer = ctypes.create_string_buffer(16)
        self._sid_buffers.append(buffer)
        sid._obj.value = ctypes.addressof(buffer)
        self.sids[sid._obj.value] = text
        return 1

    def SetSecurityInfo(self, handle, kind, what, owner, group, dacl, sacl):
        self.set.append((handle, kind, what))
        return 0

    def GetAclInformation(self, dacl, size, length, kind):
        size._obj.AceCount = len(self._aces)
        size._obj.AclBytesInUse = 8 + sum(len(ace) for ace in self._aces)
        return 1

    def InitializeAcl(self, buffer, length, revision):
        return 1

    def GetAce(self, dacl, index, found):
        found._obj.value = ctypes.addressof(self._aces[index])
        return 1

    def AddAce(self, acl, revision, at, ace, length):
        self.added.append(ctypes.string_at(ace, length))
        return 1


class Libraries:
    def __init__(self, kernel32, advapi32):
        self.kernel32 = kernel32
        self.advapi32 = advapi32


def folders(**facts) -> tuple:
    kernel32 = Kernel32(**facts)
    advapi32 = Advapi32()
    return (
        WindowsFolderAccess(libraries=Libraries(kernel32, advapi32)),
        kernel32,
        advapi32,
    )


def test_a_folder_is_opened_with_its_reparse_point_never_followed():
    access, kernel32, _ = folders()

    access.grant("C:\\Users\\ann", "neutrino_ann", "(OI)(CI)M")

    ((path, rights, flags),) = kernel32.opened
    assert path == "C:\\Users\\ann"
    assert flags & win32.FILE_FLAG_OPEN_REPARSE_POINT
    assert flags & win32.FILE_FLAG_BACKUP_SEMANTICS
    assert rights & win32.WRITE_DAC and rights & win32.READ_CONTROL
    assert kernel32.closed == [HANDLE]


def test_a_folder_that_is_a_junction_is_refused_and_its_handle_closed():
    access, kernel32, advapi32 = folders(
        attributes=win32.FILE_ATTRIBUTE_DIRECTORY | win32.FILE_ATTRIBUTE_REPARSE_POINT
    )

    with pytest.raises(OSError) as refused:
        access.grant("C:\\Users\\ann\\share", "neutrino_ann", "(OI)(CI)M")

    assert refused.value.errno == errno.ELOOP
    assert kernel32.closed == [HANDLE]
    assert advapi32.set == []


def test_a_folder_reached_through_a_junction_above_it_is_refused():
    access, kernel32, advapi32 = folders(final="C:\\Windows\\System32")

    with pytest.raises(OSError) as refused:
        access.revoke("C:\\Users\\ann\\link\\System32", ["neutrino_ann"])

    assert refused.value.errno == errno.ELOOP
    assert "C:\\Windows\\System32" in str(refused.value)
    assert kernel32.closed == [HANDLE]
    assert advapi32.set == []


def test_a_final_path_of_another_case_is_the_same_folder():
    access, _, advapi32 = folders(final="c:\\users\\ANN")

    access.grant("C:\\Users\\ann", "neutrino_ann", "(OI)(CI)RX")

    assert len(advapi32.set) == 1


def test_a_grant_folds_one_inherited_entry_and_sets_it_on_the_same_handle():
    access, _, advapi32 = folders()

    access.grant("D:\\media", "neutrino_ann", "(OI)(CI)M")

    assert advapi32.folded == [
        (
            0x1301BF,
            win32.SET_ACCESS,
            win32.SUB_CONTAINERS_AND_OBJECTS_INHERIT,
            win32.TRUSTEE_IS_NAME,
            "neutrino_ann",
        )
    ]
    assert advapi32.set == [
        (HANDLE, win32.SE_FILE_OBJECT, win32.DACL_SECURITY_INFORMATION)
    ]


def test_a_pass_through_right_folds_one_entry_inherited_by_nothing():
    access, _, advapi32 = folders()

    access.grant_rights(
        "C:\\data", [("anna", "(S,X,RA)")], is_folder=True, is_inherited=False
    )

    assert advapi32.folded == [
        (0x1000A0, win32.SET_ACCESS, 0, win32.TRUSTEE_IS_NAME, "anna")
    ]
    assert advapi32.set == [
        (HANDLE, win32.SE_FILE_OBJECT, win32.DACL_SECURITY_INFORMATION)
    ]


def test_a_revoke_folds_one_entry_per_account():
    access, _, advapi32 = folders()

    access.revoke("D:\\media", ["neutrino_ann", "neutrino_bob"])
    access.revoke("D:\\media", [])

    assert [entry[1:] for entry in advapi32.folded] == [
        (win32.REVOKE_ACCESS, 0, win32.TRUSTEE_IS_NAME, "neutrino_ann"),
        (win32.REVOKE_ACCESS, 0, win32.TRUSTEE_IS_NAME, "neutrino_bob"),
    ]
    assert len(advapi32.set) == 1


def test_keeping_a_folders_entries_makes_each_inherited_one_its_own_and_protects_it():
    kernel32 = Kernel32()
    inherited = struct.pack("<BBHI", 0, win32.INHERITED_ACE | 0x03, 8, 0x1F01FF)
    own = struct.pack("<BBHI", 0, 0x03, 8, 0x1200A9)
    advapi32 = Advapi32(aces=[own, inherited])
    access = WindowsFolderAccess(libraries=Libraries(kernel32, advapi32))

    access.keep_own("C:\\Users\\ann\\.ssh")

    assert advapi32.added == [own, struct.pack("<BBHI", 0, 0x03, 8, 0x1F01FF)]
    assert advapi32.set == [
        (
            HANDLE,
            win32.SE_FILE_OBJECT,
            win32.DACL_SECURITY_INFORMATION | win32.PROTECTED_DACL_SECURITY_INFORMATION,
        )
    ]
    assert kernel32.closed == [HANDLE]


def test_a_folder_left_to_an_account_gets_a_whole_protected_list_on_its_handle():
    access, kernel32, advapi32 = folders()

    access.leave_to("C:\\ProgramData\\Neutrino\\agent\\state\\run_as\\ann", "ann", "R")

    inherited = win32.SUB_CONTAINERS_AND_OBJECTS_INHERIT
    assert advapi32.folded == [
        (0x120089, win32.SET_ACCESS, inherited, win32.TRUSTEE_IS_NAME, "ann"),
        (0x1F01FF, win32.SET_ACCESS, inherited, win32.TRUSTEE_IS_SID, "S-1-5-18"),
        (0x1F01FF, win32.SET_ACCESS, inherited, win32.TRUSTEE_IS_SID, "S-1-5-32-544"),
    ]
    assert advapi32.set == [
        (
            HANDLE,
            win32.SE_FILE_OBJECT,
            win32.DACL_SECURITY_INFORMATION | win32.PROTECTED_DACL_SECURITY_INFORMATION,
        )
    ]
    assert kernel32.closed == [HANDLE]
    assert len(kernel32.freed) == 3


def test_a_junction_where_a_folder_is_left_to_an_account_is_refused():
    access, kernel32, advapi32 = folders(
        attributes=win32.FILE_ATTRIBUTE_DIRECTORY | win32.FILE_ATTRIBUTE_REPARSE_POINT
    )

    with pytest.raises(OSError) as refused:
        access.leave_to(
            "C:\\ProgramData\\Neutrino\\agent\\state\\run_as\\ann", "ann", "M"
        )

    assert refused.value.errno == errno.ELOOP
    assert advapi32.set == []
    assert len(kernel32.freed) == 2


# --- a file moved out of an account's folder and back ---


class FileKernel32(Kernel32):
    """A file's handle: its bytes, its names, a deletion marked on it."""

    def __init__(self, *, data=b"lnk", links=1, **facts):
        super().__init__(**facts)
        self.data = data
        self.links = links
        self.deleted: list = []
        self.written = bytearray()

    def GetFileInformationByHandle(self, handle, facts):
        facts._obj.dwFileAttributes = self.attributes
        facts._obj.nNumberOfLinks = self.links
        return 1

    def ReadFile(self, handle, buffer, size, count, overlapped):
        chunk, self.data = self.data[:size], self.data[size:]
        ctypes.memmove(buffer, chunk, len(chunk))
        count._obj.value = len(chunk)
        return 1

    def WriteFile(self, handle, data, size, count, overlapped):
        self.written.extend(data[:size])
        count._obj.value = size
        return 1

    def SetFileInformationByHandle(self, handle, kind, info, size):
        self.deleted.append((handle, kind))
        return 1


class Ntdll:
    """NtCreateFile, recording the folder's handle and the name it took."""

    def __init__(self):
        self.made: list = []

    def NtCreateFile(self, handle, access, attributes, block, size, *rest):
        held = attributes._obj
        name = ctypes.wstring_at(held.ObjectName.contents.Buffer)
        self.made.append((held.RootDirectory, name, rest))
        handle._obj.value = 99
        return 0

    def RtlNtStatusToDosError(self, status):
        return 80


def plain_files(**facts):
    kernel32 = FileKernel32(**facts)
    libraries = Libraries(kernel32, Advapi32())
    libraries.ntdll = Ntdll()
    return WindowsPlainFiles(libraries=libraries), kernel32, libraries.ntdll


STARTUP = "C:\\Users\\ann\\AppData\\Roaming\\Microsoft\\Windows\\Start Menu\\Programs\\Startup"


def test_a_shortcut_is_read_and_deleted_on_one_checked_handle(tmp_path):
    files, kernel32, _ = plain_files(attributes=0, data=b"lnk of ann")
    kept = tmp_path / "Ollama.lnk"

    files.move_out(STARTUP + "\\Ollama.lnk", str(kept))

    ((path, rights, flags),) = kernel32.opened
    assert flags & win32.FILE_FLAG_OPEN_REPARSE_POINT
    assert rights & win32.DELETE and rights & win32.GENERIC_READ
    assert kept.read_bytes() == b"lnk of ann"
    assert kernel32.deleted == [(HANDLE, win32.FILE_DISPOSITION_INFO_CLASS)]
    assert kernel32.closed == [HANDLE]


def test_a_shortcut_reached_through_a_junction_is_neither_read_nor_deleted(tmp_path):
    """The Startup folder swapped for a junction to a folder of SYSTEM's."""
    files, kernel32, _ = plain_files(
        attributes=0, final="C:\\ProgramData\\Microsoft\\Windows\\Ollama.lnk"
    )
    kept = tmp_path / "Ollama.lnk"

    with pytest.raises(OSError) as refused:
        files.move_out(STARTUP + "\\Ollama.lnk", str(kept))

    assert refused.value.errno == errno.ELOOP
    assert not kept.exists()
    assert kernel32.deleted == []
    assert kernel32.closed == [HANDLE]


def test_a_shortcut_with_a_second_name_is_left(tmp_path):
    files, kernel32, _ = plain_files(attributes=0, links=2)

    with pytest.raises(OSError) as refused:
        files.move_out(STARTUP + "\\Ollama.lnk", str(tmp_path / "Ollama.lnk"))

    assert refused.value.errno == errno.EMLINK
    assert kernel32.deleted == []


def test_a_shortcut_is_made_by_name_inside_the_checked_folder(tmp_path):
    files, kernel32, ntdll = plain_files()
    kept = tmp_path / "Ollama.lnk"
    kept.write_bytes(b"lnk of ann")

    files.move_in(str(kept), STARTUP, "Ollama.lnk")

    ((root, name, rest),) = ntdll.made
    assert (root, name) == (HANDLE, "Ollama.lnk")
    assert rest[2] == win32.FILE_CREATE
    assert rest[3] & win32.FILE_OPEN_REPARSE_POINT
    assert bytes(kernel32.written) == b"lnk of ann"
    assert not kept.exists()
    assert kernel32.closed == [99, HANDLE]


def test_a_startup_folder_that_became_a_junction_gets_nothing(tmp_path):
    files, kernel32, ntdll = plain_files(final="C:\\ProgramData\\Startup")
    kept = tmp_path / "Ollama.lnk"
    kept.write_bytes(b"lnk of ann")

    with pytest.raises(OSError) as refused:
        files.move_in(str(kept), STARTUP, "Ollama.lnk")

    assert refused.value.errno == errno.ELOOP
    assert ntdll.made == []
    assert kept.exists()


# --- a tree deleted in an account's folder ---


class TreeKernel32:
    """A folder tree by path: each entry's attributes, where its handle resolves, deletions."""

    def __init__(self, entries: dict, *, finals=None):
        self.entries = dict(entries)
        self.finals = dict(finals or {})
        self.handles: dict = {}
        self.deleted: list = []
        self.cleared: list = []
        self.closed: list = []

    def CreateFileW(self, path, access, share, security, disposition, flags, template):
        assert flags & win32.FILE_FLAG_OPEN_REPARSE_POINT
        assert access & win32.DELETE
        handle = 100 + len(self.handles)
        self.handles[handle] = path
        return handle

    def GetFileInformationByHandle(self, handle, facts):
        facts._obj.dwFileAttributes = self.entries[self.handles[handle]]
        return 1

    def GetFinalPathNameByHandleW(self, handle, buffer, size, flags):
        path = self.handles[handle]
        buffer.value = "\\\\?\\" + self.finals.get(path, path)
        return len(buffer.value)

    def SetFileInformationByHandle(self, handle, kind, info, size):
        path = self.handles[handle]
        if kind == win32.FILE_BASIC_INFO_CLASS:
            self.entries[path] = ctypes.cast(
                info, ctypes.POINTER(win32.FileBasicInfo)
            ).contents.FileAttributes
            self.cleared.append(path)
            return 1
        if self.entries[path] & win32.FILE_ATTRIBUTE_READONLY:
            return 0
        if any(other.startswith(path + "\\") for other in self.entries):
            return 0
        del self.entries[path]
        self.deleted.append(path)
        return 1

    def CloseHandle(self, handle):
        self.closed.append(handle)

    def names(self, path):
        return [
            other[len(path) + 1 :]
            for other in self.entries
            if other.startswith(path + "\\") and "\\" not in other[len(path) + 1 :]
        ]


FOLDER = win32.FILE_ATTRIBUTE_DIRECTORY
JUNCTION = win32.FILE_ATTRIBUTE_DIRECTORY | win32.FILE_ATTRIBUTE_REPARSE_POINT
DATA = "C:\\Users\\ann\\AppData\\Local\\Neutrino\\agent\\vscode"


def tree_files(entries: dict, **kwargs):
    kernel32 = TreeKernel32(entries, **kwargs)
    files = WindowsPlainFiles(
        libraries=Libraries(kernel32, Advapi32()), list_names=kernel32.names
    )
    return files, kernel32


def test_a_tree_goes_entry_by_entry_a_junction_inside_as_itself():
    files, kernel32 = tree_files(
        {
            DATA: FOLDER,
            DATA + "\\cache": FOLDER,
            DATA + "\\cache\\a.bin": 0,
            DATA + "\\linked": JUNCTION,
            DATA + "\\pack.idx": win32.FILE_ATTRIBUTE_READONLY,
        }
    )

    files.remove_tree(DATA)

    assert kernel32.entries == {}
    assert kernel32.deleted.index(DATA + "\\cache\\a.bin") < kernel32.deleted.index(
        DATA + "\\cache"
    )
    assert kernel32.deleted[-1] == DATA
    assert kernel32.cleared == [DATA + "\\pack.idx"]
    assert sorted(kernel32.closed) == sorted(kernel32.handles)


def test_a_folder_swapped_for_a_junction_mid_walk_deletes_nothing_beyond_it():
    """The account turns a folder it owns into a junction to a folder of SYSTEM's."""
    files, kernel32 = tree_files(
        {
            DATA: FOLDER,
            DATA + "\\cache": FOLDER,
            DATA + "\\cache\\config": 0,
        },
        finals={DATA + "\\cache\\config": "C:\\Windows\\System32\\config"},
    )
    left = []

    files.remove_tree(DATA, left=left)

    assert DATA + "\\cache\\config" in kernel32.entries
    assert [path for path, _error in left] == [
        DATA + "\\cache\\config",
        DATA + "\\cache",
        DATA,
    ]
    assert sorted(kernel32.closed) == sorted(kernel32.handles)


def test_a_tree_that_is_a_junction_or_reached_through_one_is_refused():
    files, kernel32 = tree_files({DATA: JUNCTION})
    with pytest.raises(OSError) as refused:
        files.remove_tree(DATA)
    assert refused.value.errno == errno.ELOOP

    files, kernel32 = tree_files(
        {DATA: FOLDER, DATA + "\\a": 0}, finals={DATA: "C:\\Windows\\Temp"}
    )
    with pytest.raises(OSError) as refused:
        files.remove_tree(DATA)
    assert refused.value.errno == errno.ELOOP
    assert kernel32.deleted == []


def test_a_kept_folder_stays_with_the_way_to_it():
    kept = DATA + "\\data\\repositories"
    files, kernel32 = tree_files(
        {
            DATA: FOLDER,
            DATA + "\\data": FOLDER,
            DATA + "\\data\\app.db": 0,
            kept: FOLDER,
            kept + "\\repo.git": 0,
            DATA + "\\log": 0,
        }
    )

    files.remove_tree(DATA, kept=[kept.upper()])

    assert sorted(kernel32.entries) == [
        DATA,
        DATA + "\\data",
        kept,
        kept + "\\repo.git",
    ]


# --- a person's models moved into a folder of SYSTEM's ---


class MergeKernel32(TreeKernel32):
    """The tree, each entry's names counted, and a rename on a handle moving it."""

    def __init__(self, entries: dict, *, links=None, **kwargs):
        super().__init__(entries, **kwargs)
        self.links = dict(links or {})
        self.renamed: list = []

    def GetFileInformationByHandle(self, handle, facts):
        path = self.handles[handle]
        facts._obj.dwFileAttributes = self.entries[path]
        facts._obj.nNumberOfLinks = self.links.get(path, 1)
        return 1

    def SetFileInformationByHandle(self, handle, kind, info, size):
        if kind != win32.FILE_RENAME_INFO_CLASS:
            return super().SetFileInformationByHandle(handle, kind, info, size)
        buffer = info._obj
        named = ctypes.cast(buffer, ctypes.POINTER(win32.FileRenameInfo)).contents
        offset = win32.FileRenameInfo.FileName.offset
        there = ctypes.string_at(
            ctypes.addressof(buffer) + offset, named.FileNameLength
        ).decode("utf-16-le")
        here = self.handles[handle]
        self.renamed.append((here, there))
        self.entries[there[len(win32.NT_PATH_PREFIX) :]] = self.entries.pop(here)
        return 1


MODELS = "C:\\Users\\ann\\.ollama\\models"


def merging(entries: dict, **kwargs):
    kernel32 = MergeKernel32(entries, **kwargs)
    files = WindowsPlainFiles(
        libraries=Libraries(kernel32, Advapi32()), list_names=kernel32.names
    )
    return files, kernel32


TARGET = "C:\\ProgramData\\Neutrino\\agent\\state\\ollama_data\\models"


def test_each_file_moves_on_its_own_handle_and_the_targets_own_stays(monkeypatch):
    target = TARGET
    held = {TARGET: "folder", TARGET + "\\blobs": "folder"}
    held[TARGET + "\\blobs\\sha256-b"] = "file"
    made = []
    monkeypatch.setattr(
        windows_folder,
        "os",
        SimpleNamespace(
            path=SimpleNamespace(
                isdir=lambda path: held.get(path) == "folder",
                lexists=lambda path: path in held,
            ),
            mkdir=made.append,
        ),
    )
    files, kernel32 = merging(
        {
            MODELS: FOLDER,
            MODELS + "\\blobs": FOLDER,
            MODELS + "\\blobs\\sha256-a": 0,
            MODELS + "\\blobs\\sha256-b": 0,
            MODELS + "\\blobs\\linked": JUNCTION,
            MODELS + "\\blobs\\twice": 0,
            MODELS + "\\manifests": FOLDER,
        },
        links={MODELS + "\\blobs\\twice": 2},
    )

    moved = files.merge_into(MODELS, target)

    assert moved == 1
    assert kernel32.renamed == [
        (
            MODELS + "\\blobs\\sha256-a",
            win32.NT_PATH_PREFIX + target + "\\blobs\\sha256-a",
        )
    ]
    assert made == [TARGET + "\\manifests"]
    assert sorted(kernel32.closed) == sorted(kernel32.handles)


def test_a_folder_swapped_for_a_junction_moves_nothing_of_its_target(tmp_path):
    """The person swaps blobs for a junction to a folder of SYSTEM's."""
    files, kernel32 = merging(
        {
            MODELS: FOLDER,
            MODELS + "\\blobs": FOLDER,
            MODELS + "\\blobs\\SAM": 0,
        },
        finals={MODELS + "\\blobs\\SAM": "C:\\Windows\\System32\\config\\SAM"},
    )

    moved = files.merge_into(MODELS, str(tmp_path / "models"))

    assert moved == 0
    assert kernel32.renamed == []
    assert MODELS + "\\blobs\\SAM" in kernel32.entries


def test_a_models_folder_that_is_a_junction_is_refused(tmp_path):
    files, kernel32 = merging({MODELS: JUNCTION})

    with pytest.raises(OSError) as refused:
        files.merge_into(MODELS, str(tmp_path / "models"))

    assert refused.value.errno == errno.ELOOP
