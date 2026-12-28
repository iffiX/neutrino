"""A folder on Windows, opened by handle with no reparse point followed, its access list set on that handle.

SYSTEM sets the access list of a folder an account can change in two
places: the file share grants a share's folder to the SMB users of its
accounts and keeps them off the ``.ssh`` folder under it, and a folder of
SYSTEM's under the state root is left to one account, as the one-shot task
of ``run_as_account`` reads and writes it. An account can put a junction
where such a folder is, or at a folder above it, and turn a change by path
onto any folder of the machine. So each folder is opened by handle with
the reparse point itself opened, never followed: a folder that is a
junction or a link, or whose final path is not the path asked, a folder
above it being a junction, is refused. The access list is read and set on
the open handle, which holds the folder that was checked.

A file SYSTEM takes out of an account's folder, or puts back into it, goes
the same way (:class:`WindowsPlainFiles`): it is read and deleted on one
checked handle, and made anew by name inside the folder's checked handle,
so a junction put in between reaches nothing else. A tree SYSTEM deletes
in such a folder goes entry by entry, each deleted on its own checked
handle, a junction or a link as itself, and a tree it moves out of such a
folder goes file by file, each renamed on its own checked handle.

Not pure: opens folders and sets access lists.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import ctypes
import errno
import ntpath
import os

from neutrino_agent.platforms import win32

# The access a share's folder is opened with, and how.
FOLDER_ACCESS = win32.READ_CONTROL | win32.WRITE_DAC | win32.FILE_READ_ATTRIBUTES
FOLDER_FLAGS = win32.FILE_FLAG_BACKUP_SEMANTICS | win32.FILE_FLAG_OPEN_REPARSE_POINT
# The access mask each folder right names, as icacls spells the right.
FOLDER_RIGHT_MASKS = {"(OI)(CI)M": 0x1301BF, "(OI)(CI)RX": 0x1200A9}
# The mask of each right a folder is left to an account with, and of full
# control. A file or a folder granted one right alone takes the same masks.
# ``(S,X,RA)`` passes through a folder and reads its attributes.
LEFT_RIGHT_MASKS = {"R": 0x120089, "RX": 0x1200A9, "M": 0x1301BF, "(S,X,RA)": 0x1000A0}
FULL_CONTROL_MASK = 0x1F01FF
# SYSTEM and the administrators, by their well-known SIDs.
SYSTEM_SID = "S-1-5-18"
ADMINISTRATORS_SID = "S-1-5-32-544"
# What the final path of an open handle starts with.
FINAL_PATH_PREFIX = "\\\\?\\"
# How many characters a final path holds at most.
FINAL_PATH_CHARS = 32768
# The access an entry of a tree is opened with to delete it.
TREE_ENTRY_ACCESS = (
    win32.DELETE
    | win32.FILE_READ_ATTRIBUTES
    | win32.FILE_WRITE_ATTRIBUTES
    | win32.SYNCHRONIZE
)
# The access an entry is opened with to move it, or to copy and delete it.
MERGE_ENTRY_ACCESS = (
    win32.GENERIC_READ | win32.DELETE | win32.FILE_READ_ATTRIBUTES | win32.SYNCHRONIZE
)
# How many bytes one read of a copy takes.
COPY_CHUNK_BYTES = 1 << 20
# The index AddAce takes to put an entry at the end.
ACE_AT_END = 0xFFFFFFFF
# What an account named by its SID starts with, as icacls spells it.
SID_ACCOUNT_PREFIX = "*"
# The type of an entry that allows, and where its SID starts in it.
ACCESS_ALLOWED_ACE_TYPE = 0
ACE_SID_OFFSET = 8


def same_path(one: str, other: str) -> bool:
    """Whether two Windows paths name one place, without regard to case. Pure."""
    return ntpath.normcase(ntpath.normpath(one)) == ntpath.normcase(
        ntpath.normpath(other)
    )


class WindowsFolderAccess:
    """The access lists of a share's folders, each set on a handle that followed no reparse point."""

    def __init__(self, *, libraries=None):
        """
        Args:
            libraries: The bound :class:`Win32Libraries`; None binds them at
                the first call.
        """
        self._libraries = libraries

    def grant(self, path: str, account: str, right: str) -> None:
        """Replace an account's own entries on a folder with one right, inherited below it.

        Args:
            path: The folder.
            account: The account.
            right: ``(OI)(CI)M`` or ``(OI)(CI)RX``.

        Raises:
            OSError: ``ELOOP`` for a folder that is a reparse point or is
                reached through one; any other when Windows refuses.
        """
        entry = self._entry(account, win32.SET_ACCESS, FOLDER_RIGHT_MASKS[right])
        entry.grfInheritance = win32.SUB_CONTAINERS_AND_OBJECTS_INHERIT
        self._set_entries(path, [entry])

    def grant_rights(
        self, path: str, rights: list, *, is_folder: bool, is_inherited: bool
    ) -> None:
        """Replace each account's own entries on a folder or a file with one right.

        Args:
            path: The folder or the file.
            rights: ``[(account, right)]``, ``right`` one of ``R``, ``RX``,
                ``M`` and ``(S,X,RA)``; an account written ``*<SID>`` is
                named by its SID.
            is_folder: Whether the path is a folder.
            is_inherited: Whether what a folder holds inherits the rights.

        Raises:
            OSError: ``ELOOP`` for a path that is a reparse point or is
                reached through one; ``ENOTDIR`` or ``EISDIR`` for the
                other kind; any other when Windows refuses.
        """
        libraries = self._bound()
        held = []
        try:
            entries = []
            for account, right in rights:
                entry = self._entry(
                    "" if account.startswith(SID_ACCOUNT_PREFIX) else account,
                    win32.SET_ACCESS,
                    LEFT_RIGHT_MASKS[right],
                )
                if account.startswith(SID_ACCOUNT_PREFIX):
                    sid = _sid(account[len(SID_ACCOUNT_PREFIX) :], libraries.advapi32)
                    held.append(sid)
                    entry.Trustee.TrusteeForm = win32.TRUSTEE_IS_SID
                    entry.Trustee.ptstrName = sid.value
                if is_inherited:
                    entry.grfInheritance = win32.SUB_CONTAINERS_AND_OBJECTS_INHERIT
                entries.append(entry)
            self._set_entries(path, entries, is_folder=is_folder)
        finally:
            for sid in held:
                libraries.kernel32.LocalFree(sid)

    def allowed_sids(self, path: str, *, is_folder: bool = True) -> list:
        """The SIDs a folder's or a file's own allow entries name, inherited ones left out.

        Args:
            path: The folder or the file.
            is_folder: Whether the path is a folder.

        Returns:
            The SIDs as text, in the list's order.

        Raises:
            OSError: ``ELOOP`` for a path that is a reparse point or is
                reached through one; any other when Windows refuses.
        """
        libraries = self._bound()
        handle = self.open(path, is_folder=is_folder)
        try:
            dacl, descriptor = self._dacl(handle)
            try:
                return _allowed_sids(dacl, libraries.advapi32, libraries.kernel32)
            finally:
                libraries.kernel32.LocalFree(descriptor)
        finally:
            libraries.kernel32.CloseHandle(handle)

    def revoke(self, path: str, accounts: list) -> None:
        """Take every allow entry of these accounts off a folder.

        Args:
            path: The folder.
            accounts: The accounts.

        Raises:
            OSError: ``ELOOP`` for a folder that is a reparse point or is
                reached through one; any other when Windows refuses.
        """
        if accounts:
            self._set_entries(
                path, [self._entry(name, win32.REVOKE_ACCESS, 0) for name in accounts]
            )

    def revoke_sids(self, path: str, sids: list, *, is_folder: bool = True) -> None:
        """Take every allow entry of these SIDs off a folder or a file, an account that is gone among them.

        Args:
            path: The folder or the file.
            sids: The SIDs, as text.
            is_folder: Whether the path is a folder.

        Raises:
            OSError: ``ELOOP`` for a folder that is a reparse point or is
                reached through one; any other when Windows refuses or a SID
                does not read.
        """
        if not sids:
            return
        libraries = self._bound()
        held = []
        try:
            entries = []
            for text in sids:
                sid = _sid(text, libraries.advapi32)
                held.append(sid)
                entry = self._entry("", win32.REVOKE_ACCESS, 0)
                entry.Trustee.TrusteeForm = win32.TRUSTEE_IS_SID
                entry.Trustee.ptstrName = sid.value
                entries.append(entry)
            self._set_entries(path, entries, is_folder=is_folder)
        finally:
            for sid in held:
                libraries.kernel32.LocalFree(sid)

    def leave_to(self, path: str, account: str, right: str) -> None:
        """Leave a folder to one account, SYSTEM and the administrators, nothing inherited.

        The account takes the right named, SYSTEM and the administrators
        full control, each inherited by what the folder holds; the list is
        set whole and protected on the folder's handle.

        Args:
            path: The folder.
            account: The account.
            right: ``R``, ``RX`` or ``M``.

        Raises:
            OSError: ``ELOOP`` for a folder that is a reparse point or is
                reached through one; any other when Windows refuses.
        """
        libraries = self._bound()
        sids = [_sid(SYSTEM_SID, libraries.advapi32)]
        try:
            sids.append(_sid(ADMINISTRATORS_SID, libraries.advapi32))
            entries = [self._entry(account, win32.SET_ACCESS, LEFT_RIGHT_MASKS[right])]
            for sid in sids:
                entry = self._entry("", win32.SET_ACCESS, FULL_CONTROL_MASK)
                entry.Trustee.TrusteeForm = win32.TRUSTEE_IS_SID
                entry.Trustee.ptstrName = sid.value
                entries.append(entry)
            for entry in entries:
                entry.grfInheritance = win32.SUB_CONTAINERS_AND_OBJECTS_INHERIT
            handle = self.open(path)
            try:
                self._set_whole(handle, path, entries)
            finally:
                libraries.kernel32.CloseHandle(handle)
        finally:
            for sid in sids:
                libraries.kernel32.LocalFree(sid)

    def keep_own(self, path: str) -> None:
        """Stop a folder inheriting, its inherited entries kept as its own.

        Raises:
            OSError: ``ELOOP`` for a folder that is a reparse point or is
                reached through one; any other when Windows refuses.
        """
        libraries = self._bound()
        handle = self.open(path)
        try:
            dacl, descriptor = self._dacl(handle)
            try:
                own = _without_inheritance(dacl, libraries.advapi32)
            finally:
                libraries.kernel32.LocalFree(descriptor)
            code = libraries.advapi32.SetSecurityInfo(
                handle,
                win32.SE_FILE_OBJECT,
                win32.DACL_SECURITY_INFORMATION
                | win32.PROTECTED_DACL_SECURITY_INFORMATION,
                None,
                None,
                own,
                None,
            )
            if code:
                raise OSError(code, f"could not keep the entries of {path}")
        finally:
            libraries.kernel32.CloseHandle(handle)

    def check(self, path: str) -> None:
        """Open a folder by handle and close it again.

        Raises:
            OSError: ``ELOOP`` for a folder that is a reparse point or is
                reached through one; ``ENOTDIR`` for no folder; any other
                when it cannot be opened.
        """
        libraries = self._bound()
        libraries.kernel32.CloseHandle(self.open(path))

    def open(self, path: str, *, is_folder: bool = True, access: int = FOLDER_ACCESS):
        """One folder's or file's handle, its reparse point opened and never followed.

        Args:
            path: The folder, or the file.
            is_folder: Whether the path is a folder.
            access: The rights it is opened with.

        Returns:
            The handle; the caller closes it.

        Raises:
            OSError: ``ELOOP`` for a path that is a reparse point, or
                whose final path is not ``path``; ``ENOTDIR`` for no
                folder and ``EISDIR`` for a folder in place of a file; any
                other when it cannot be opened.
        """
        libraries = self._bound()
        handle = libraries.kernel32.CreateFileW(
            path,
            access,
            win32.FILE_SHARE_ALL,
            None,
            win32.OPEN_EXISTING,
            FOLDER_FLAGS,
            None,
        )
        if handle in (None, win32.INVALID_HANDLE_VALUE):
            raise win32.last_error()
        try:
            facts = win32.ByHandleFileInformation()
            if not libraries.kernel32.GetFileInformationByHandle(
                handle, ctypes.byref(facts)
            ):
                raise win32.last_error()
            if facts.dwFileAttributes & win32.FILE_ATTRIBUTE_REPARSE_POINT:
                raise OSError(errno.ELOOP, f"{path} is a junction or a link")
            is_directory = bool(facts.dwFileAttributes & win32.FILE_ATTRIBUTE_DIRECTORY)
            if is_folder and not is_directory:
                raise OSError(errno.ENOTDIR, f"{path} is no folder")
            if not is_folder and is_directory:
                raise OSError(errno.EISDIR, f"{path} is a folder")
            final = _final_path(handle, libraries.kernel32)
            if not same_path(final, path):
                raise OSError(errno.ELOOP, f"{path} leads to {final}")
        except BaseException:
            libraries.kernel32.CloseHandle(handle)
            raise
        return handle

    def _set_entries(self, path: str, entries: list, *, is_folder: bool = True) -> None:
        """Fold entries into a folder's or a file's access list, read and set on its handle."""
        libraries = self._bound()
        handle = self.open(path, is_folder=is_folder)
        try:
            dacl, descriptor = self._dacl(handle)
            try:
                folded = ctypes.c_void_p()
                array = (win32.ExplicitAccessW * len(entries))(*entries)
                code = libraries.advapi32.SetEntriesInAclW(
                    len(entries), array, dacl, ctypes.byref(folded)
                )
                if code:
                    raise OSError(code, f"could not fold the entries of {path}")
                try:
                    code = libraries.advapi32.SetSecurityInfo(
                        handle,
                        win32.SE_FILE_OBJECT,
                        win32.DACL_SECURITY_INFORMATION,
                        None,
                        None,
                        folded,
                        None,
                    )
                    if code:
                        raise OSError(code, f"could not set the entries of {path}")
                finally:
                    libraries.kernel32.LocalFree(folded)
            finally:
                libraries.kernel32.LocalFree(descriptor)
        finally:
            libraries.kernel32.CloseHandle(handle)

    def _set_whole(self, handle, path: str, entries: list) -> None:
        """Set a new protected access list of these entries alone on an open folder."""
        libraries = self._bound()
        folded = ctypes.c_void_p()
        array = (win32.ExplicitAccessW * len(entries))(*entries)
        code = libraries.advapi32.SetEntriesInAclW(
            len(entries), array, None, ctypes.byref(folded)
        )
        if code:
            raise OSError(code, f"could not fold the entries of {path}")
        try:
            code = libraries.advapi32.SetSecurityInfo(
                handle,
                win32.SE_FILE_OBJECT,
                win32.DACL_SECURITY_INFORMATION
                | win32.PROTECTED_DACL_SECURITY_INFORMATION,
                None,
                None,
                folded,
                None,
            )
            if code:
                raise OSError(code, f"could not set the entries of {path}")
        finally:
            libraries.kernel32.LocalFree(folded)

    def _dacl(self, handle) -> tuple:
        """An open folder's access list and the descriptor that holds it, to be freed.

        Raises:
            OSError: When Windows refuses.
        """
        libraries = self._bound()
        dacl = ctypes.c_void_p()
        descriptor = ctypes.c_void_p()
        code = libraries.advapi32.GetSecurityInfo(
            handle,
            win32.SE_FILE_OBJECT,
            win32.DACL_SECURITY_INFORMATION,
            None,
            None,
            ctypes.byref(dacl),
            None,
            ctypes.byref(descriptor),
        )
        if code:
            raise OSError(code, "could not read an access list")
        return dacl, descriptor

    @staticmethod
    def _entry(account: str, mode: int, mask: int):
        """One entry naming an account."""
        entry = win32.ExplicitAccessW()
        entry.grfAccessPermissions = mask
        entry.grfAccessMode = mode
        entry.grfInheritance = 0
        entry.Trustee.pMultipleTrustee = None
        entry.Trustee.MultipleTrusteeOperation = win32.NO_MULTIPLE_TRUSTEE
        entry.Trustee.TrusteeForm = win32.TRUSTEE_IS_NAME
        entry.Trustee.TrusteeType = win32.TRUSTEE_IS_UNKNOWN
        name = ctypes.create_unicode_buffer(account)
        entry.Trustee.ptstrName = ctypes.cast(name, ctypes.c_void_p)
        entry.name = name
        return entry

    def _bound(self):
        if self._libraries is None:
            self._libraries = win32.libraries()
        return self._libraries


class WindowsPlainFiles:
    """A file moved out of a folder an account can change, or into one, and a tree deleted there, on handles no reparse point led to."""

    def __init__(self, *, libraries=None, list_names=os.listdir):
        """
        Args:
            libraries: The bound Win32 libraries; None binds them on first use.
            list_names: Lists the names in a folder, as ``os.listdir`` does.
        """
        self._libraries = libraries
        self._list_names = list_names

    def remove_tree(self, path: str, *, kept=(), left=None) -> None:
        """Delete a folder and what it holds, each entry on its own handle that no reparse point led to.

        Each entry is opened with its reparse point opened itself, and
        deleted on that handle only while the path Windows resolves the
        handle to is the path asked. A junction or a link inside goes as
        itself, and a read-only file loses the attribute on its handle
        first. Each folder ``kept`` names stays, with the folders that lead
        to it.

        Args:
            path: The folder; nothing happens when it is not there.
            kept: Folders below it that stay.
            left: A list that takes ``(path, error)`` for each entry Windows
                refuses to delete, the rest deleted all the same; None
                raises at the first.

        Raises:
            OSError: ``ELOOP`` when the folder is a reparse point, reaches
                through one or is no folder; with no ``left``, when an entry
                cannot be deleted.
        """
        kernel32 = self._bound().kernel32
        try:
            handle, facts = self._open_entry(path)
        except FileNotFoundError:
            return
        kernel32.CloseHandle(handle)
        attributes = facts.dwFileAttributes
        if attributes & win32.FILE_ATTRIBUTE_REPARSE_POINT or not (
            attributes & win32.FILE_ATTRIBUTE_DIRECTORY
        ):
            raise OSError(errno.ELOOP, f"{path} is a junction, a link or no folder")
        self._remove_at(path, [_folded(held) for held in kept], left)

    def remove(self, path: str) -> None:
        """Delete one file, junction or link on its own handle that no reparse point led to; quiet when it is not there.

        Args:
            path: The entry.

        Raises:
            OSError: ``ELOOP`` when a folder above it is a reparse point; any
                other when Windows refuses.
        """
        self._remove_at(path, [], None)

    def _remove_at(self, path: str, kept: list, left) -> None:
        """Delete one entry on its checked handle, a folder after what it holds, the way to a kept folder staying."""
        here = _folded(path)
        if here in kept:
            return
        kernel32 = self._bound().kernel32
        try:
            handle, facts = self._open_entry(path)
        except FileNotFoundError:
            return
        except OSError as error:
            _note(left, path, error)
            return
        attributes = facts.dwFileAttributes
        try:
            if attributes & win32.FILE_ATTRIBUTE_DIRECTORY and not (
                attributes & win32.FILE_ATTRIBUTE_REPARSE_POINT
            ):
                for name in self._list_names(path):
                    self._remove_at(ntpath.join(path, name), kept, left)
                if any(held.startswith(here + "\\") for held in kept):
                    return
            _delete_on(handle, attributes, kernel32)
        except FileNotFoundError:
            return
        except OSError as error:
            _note(left, path, error)
        finally:
            kernel32.CloseHandle(handle)

    def merge_into(self, source: str, target: str) -> int:
        """Move every file of a folder into a folder of SYSTEM's, the target's own winning, each on a handle no reparse point led to.

        Each entry of the source is opened with its reparse point opened
        itself and used only while the path Windows resolves its handle to
        is the path asked. A file of one name the target lacks is renamed on
        its handle, or across volumes copied from it and then deleted on it;
        a folder the target lacks is made anew in it. A junction, a link and
        a file with a second name stay where they are.

        Args:
            source: The folder an account can change.
            target: The folder of SYSTEM's, made by the caller.

        Returns:
            How many files moved.

        Raises:
            OSError: ``ELOOP`` when the source is a reparse point, reaches
                through one or is no folder; any other when a file cannot be
                moved.
        """
        kernel32 = self._bound().kernel32
        handle, facts = self._open_entry(source, MERGE_ENTRY_ACCESS)
        kernel32.CloseHandle(handle)
        if facts.dwFileAttributes & win32.FILE_ATTRIBUTE_REPARSE_POINT or not (
            facts.dwFileAttributes & win32.FILE_ATTRIBUTE_DIRECTORY
        ):
            raise OSError(errno.ELOOP, f"{source} is a junction, a link or no folder")
        return self._merge_at(source, target)

    def _merge_at(self, source: str, target: str) -> int:
        """One level of the merge: each entry on its own checked handle."""
        kernel32 = self._bound().kernel32
        moved = 0
        for name in sorted(self._list_names(source)):
            here = ntpath.join(source, name)
            there = ntpath.join(target, name)
            try:
                handle, facts = self._open_entry(here, MERGE_ENTRY_ACCESS)
            except OSError:
                continue
            try:
                attributes = facts.dwFileAttributes
                if attributes & win32.FILE_ATTRIBUTE_REPARSE_POINT:
                    continue
                if attributes & win32.FILE_ATTRIBUTE_DIRECTORY:
                    if not os.path.isdir(there):
                        if os.path.lexists(there):
                            continue
                        os.mkdir(there)
                    moved += self._merge_at(here, there)
                    continue
                if facts.nNumberOfLinks != 1 or os.path.lexists(there):
                    continue
                _move_on(handle, there, kernel32)
                moved += 1
            finally:
                kernel32.CloseHandle(handle)
        return moved

    def _open_entry(self, path: str, access: int = TREE_ENTRY_ACCESS) -> tuple:
        """One entry's handle, its reparse point opened itself, and its facts.

        Raises:
            OSError: ``ELOOP`` when the handle's final path is not ``path``;
                any other when it cannot be opened or read.
        """
        kernel32 = self._bound().kernel32
        handle = kernel32.CreateFileW(
            path,
            access,
            win32.FILE_SHARE_ALL,
            None,
            win32.OPEN_EXISTING,
            FOLDER_FLAGS,
            None,
        )
        if handle in (None, win32.INVALID_HANDLE_VALUE):
            raise win32.last_error()
        try:
            facts = win32.ByHandleFileInformation()
            if not kernel32.GetFileInformationByHandle(handle, ctypes.byref(facts)):
                raise win32.last_error()
            final = _final_path(handle, kernel32)
            if not same_path(final, path):
                raise OSError(errno.ELOOP, f"{path} leads to {final}")
        except BaseException:
            kernel32.CloseHandle(handle)
            raise
        return handle, facts

    def move_out(self, path: str, to: str) -> None:
        """Copy one file to a place of the agent's own, then delete it, on one checked handle.

        Args:
            path: The file, in a folder an account can change.
            to: Where its bytes go.

        Raises:
            OSError: ``ELOOP`` for a file that is a reparse point or is
                reached through one, ``EMLINK`` for a file of more than one
                name; any other when it cannot be read, written or deleted.
        """
        libraries = self._bound()
        kernel32 = libraries.kernel32
        handle = WindowsFolderAccess(libraries=libraries).open(
            path,
            is_folder=False,
            access=win32.GENERIC_READ | win32.DELETE | win32.FILE_READ_ATTRIBUTES,
        )
        try:
            facts = win32.ByHandleFileInformation()
            if not kernel32.GetFileInformationByHandle(handle, ctypes.byref(facts)):
                raise win32.last_error()
            if facts.nNumberOfLinks != 1:
                raise OSError(errno.EMLINK, f"{path} has more than one name")
            data = _read_all(handle, kernel32)
            with open(to, "wb") as stream:
                stream.write(data)
            delete = ctypes.c_ubyte(1)
            if not kernel32.SetFileInformationByHandle(
                handle, win32.FILE_DISPOSITION_INFO_CLASS, ctypes.byref(delete), 1
            ):
                raise win32.last_error()
        finally:
            kernel32.CloseHandle(handle)

    def move_in(self, source: str, folder: str, name: str) -> None:
        """Make a new file in a folder an account can change from a file of the agent's own, then delete that one.

        The new file is made by name inside the folder's checked handle, and
        never where a file of that name stands.

        Args:
            source: The agent's own file.
            folder: The folder.
            name: The new file's name.

        Raises:
            OSError: ``ELOOP`` for a folder that is a reparse point or is
                reached through one; any other when the name is taken or the
                file cannot be made or written.
        """
        libraries = self._bound()
        kernel32 = libraries.kernel32
        with open(source, "rb") as stream:
            data = stream.read()
        folder_handle = WindowsFolderAccess(libraries=libraries).open(
            folder,
            access=win32.FILE_LIST_DIRECTORY
            | win32.SYNCHRONIZE
            | win32.FILE_READ_ATTRIBUTES,
        )
        try:
            handle = _create_in(folder_handle, name, libraries.ntdll)
            try:
                _write_all(handle, data, kernel32)
            finally:
                kernel32.CloseHandle(handle)
        finally:
            kernel32.CloseHandle(folder_handle)
        os.unlink(source)

    def _bound(self):
        if self._libraries is None:
            self._libraries = win32.libraries()
        return self._libraries


def _folded(path: str) -> str:
    """A Windows path as two names of one place compare. Pure."""
    return ntpath.normcase(ntpath.normpath(path))


def _note(left, path: str, error: OSError) -> None:
    """Add an entry Windows refused to ``left``; with no list, raise."""
    if left is None:
        raise error
    left.append((path, str(error)))


def _delete_on(handle, attributes: int, kernel32) -> None:
    """Delete the entry an open handle holds, its read-only attribute cleared first where it has one.

    Raises:
        OSError: When Windows refuses.
    """
    delete = ctypes.c_ubyte(1)
    if kernel32.SetFileInformationByHandle(
        handle, win32.FILE_DISPOSITION_INFO_CLASS, ctypes.byref(delete), 1
    ):
        return
    error = win32.last_error()
    if not attributes & win32.FILE_ATTRIBUTE_READONLY:
        raise error
    basic = win32.FileBasicInfo()
    basic.FileAttributes = (
        attributes & ~win32.FILE_ATTRIBUTE_READONLY
    ) or win32.FILE_ATTRIBUTE_NORMAL
    if not kernel32.SetFileInformationByHandle(
        handle, win32.FILE_BASIC_INFO_CLASS, ctypes.byref(basic), ctypes.sizeof(basic)
    ):
        raise win32.last_error()
    if not kernel32.SetFileInformationByHandle(
        handle, win32.FILE_DISPOSITION_INFO_CLASS, ctypes.byref(delete), 1
    ):
        raise win32.last_error()


def _move_on(handle, there: str, kernel32) -> None:
    """Rename the file an open handle holds to a new path; across volumes copy it there and delete it on the handle.

    Raises:
        OSError: When the new path is taken, or Windows refuses.
    """
    name = (win32.NT_PATH_PREFIX + there).encode("utf-16-le")
    offset = win32.FileRenameInfo.FileName.offset
    size = offset + len(name) + 2
    buffer = ctypes.create_string_buffer(size)
    info = ctypes.cast(buffer, ctypes.POINTER(win32.FileRenameInfo)).contents
    info.ReplaceIfExists = 0
    info.RootDirectory = None
    info.FileNameLength = len(name)
    ctypes.memmove(ctypes.addressof(buffer) + offset, name, len(name))
    if kernel32.SetFileInformationByHandle(
        handle, win32.FILE_RENAME_INFO_CLASS, ctypes.byref(buffer), size
    ):
        return
    error = win32.last_error()
    if getattr(error, "winerror", None) != win32.ERROR_NOT_SAME_DEVICE:
        raise error
    with open(there, "xb") as stream:
        buffer = ctypes.create_string_buffer(COPY_CHUNK_BYTES)
        while True:
            count = win32.DWORD(0)
            if not kernel32.ReadFile(
                handle, buffer, len(buffer), ctypes.byref(count), None
            ):
                raise win32.last_error()
            if not count.value:
                break
            stream.write(buffer.raw[: count.value])
    delete = ctypes.c_ubyte(1)
    if not kernel32.SetFileInformationByHandle(
        handle, win32.FILE_DISPOSITION_INFO_CLASS, ctypes.byref(delete), 1
    ):
        raise win32.last_error()


def _read_all(handle, kernel32) -> bytes:
    """Every byte left in an open file.

    Raises:
        OSError: When a read fails.
    """
    chunks = []
    buffer = ctypes.create_string_buffer(64 * 1024)
    while True:
        count = win32.DWORD(0)
        if not kernel32.ReadFile(
            handle, buffer, len(buffer), ctypes.byref(count), None
        ):
            raise win32.last_error()
        if not count.value:
            return b"".join(chunks)
        chunks.append(buffer.raw[: count.value])


def _write_all(handle, data: bytes, kernel32) -> None:
    """Write every byte to an open file.

    Raises:
        OSError: When a write fails.
    """
    view = memoryview(data)
    while view:
        count = win32.DWORD(0)
        if not kernel32.WriteFile(
            handle, bytes(view), len(view), ctypes.byref(count), None
        ):
            raise win32.last_error()
        view = view[count.value :]


def _create_in(folder_handle, name: str, ntdll):
    """A new file of one name made inside an open folder, its handle open to write.

    Raises:
        OSError: When the name is taken or the file cannot be made.
    """
    units = len(name.encode("utf-16-le")) // 2
    characters = ctypes.create_unicode_buffer(name)
    text = win32.UnicodeString(units * 2, units * 2 + 2, ctypes.addressof(characters))
    attributes = win32.ObjectAttributes(
        ctypes.sizeof(win32.ObjectAttributes),
        folder_handle,
        ctypes.pointer(text),
        win32.OBJ_CASE_INSENSITIVE,
        None,
        None,
    )
    status_block = win32.IoStatusBlock()
    handle = ctypes.c_void_p()
    status = ntdll.NtCreateFile(
        ctypes.byref(handle),
        win32.GENERIC_WRITE | win32.SYNCHRONIZE,
        ctypes.byref(attributes),
        ctypes.byref(status_block),
        None,
        win32.FILE_ATTRIBUTE_NORMAL,
        0,
        win32.FILE_CREATE,
        win32.FILE_NON_DIRECTORY_FILE
        | win32.FILE_SYNCHRONOUS_IO_NONALERT
        | win32.FILE_OPEN_REPARSE_POINT,
        None,
        0,
    )
    if status < 0:
        raise ctypes.WinError(ntdll.RtlNtStatusToDosError(status))
    return handle.value


def _sid(text: str, advapi32):
    """A SID from its text, to be freed with ``LocalFree``.

    Raises:
        OSError: When Windows cannot read it.
    """
    sid = ctypes.c_void_p()
    if not advapi32.ConvertStringSidToSidW(text, ctypes.byref(sid)):
        raise win32.last_error()
    return sid


def _final_path(handle, kernel32) -> str:
    """The path Windows resolves an open handle to, without its ``\\\\?\\``.

    Raises:
        OSError: When Windows cannot name it.
    """
    buffer = ctypes.create_unicode_buffer(FINAL_PATH_CHARS)
    length = kernel32.GetFinalPathNameByHandleW(handle, buffer, FINAL_PATH_CHARS, 0)
    if not length or length >= FINAL_PATH_CHARS:
        raise win32.last_error()
    final = buffer.value
    return (
        final[len(FINAL_PATH_PREFIX) :]
        if final.startswith(FINAL_PATH_PREFIX)
        else final
    )


def _allowed_sids(dacl, advapi32, kernel32) -> list:
    """The SIDs of an access list's own allow entries, as text.

    Raises:
        OSError: When the list cannot be read.
    """
    size = win32.AclSizeInformation()
    if not advapi32.GetAclInformation(
        dacl,
        ctypes.byref(size),
        ctypes.sizeof(size),
        win32.ACL_SIZE_INFORMATION_CLASS,
    ):
        raise win32.last_error()
    found_sids = []
    for index in range(int(size.AceCount)):
        found = ctypes.c_void_p()
        if not advapi32.GetAce(dacl, index, ctypes.byref(found)):
            raise win32.last_error()
        header = ctypes.string_at(found.value, 4)
        if header[0] != ACCESS_ALLOWED_ACE_TYPE or header[1] & win32.INHERITED_ACE:
            continue
        text = ctypes.c_void_p()
        if not advapi32.ConvertSidToStringSidW(
            ctypes.c_void_p(found.value + ACE_SID_OFFSET), ctypes.byref(text)
        ):
            raise win32.last_error()
        try:
            found_sids.append(ctypes.wstring_at(text.value))
        finally:
            kernel32.LocalFree(text)
    return found_sids


def _without_inheritance(dacl, advapi32):
    """A copy of an access list with every inherited entry made the list's own.

    Returns:
        The copy, a ctypes buffer the caller keeps alive.

    Raises:
        OSError: When the list cannot be read or written.
    """
    size = win32.AclSizeInformation()
    if not advapi32.GetAclInformation(
        dacl,
        ctypes.byref(size),
        ctypes.sizeof(size),
        win32.ACL_SIZE_INFORMATION_CLASS,
    ):
        raise win32.last_error()
    copy = ctypes.create_string_buffer(int(size.AclBytesInUse) + 64)
    if not advapi32.InitializeAcl(copy, len(copy), win32.ACL_REVISION):
        raise win32.last_error()
    for index in range(int(size.AceCount)):
        found = ctypes.c_void_p()
        if not advapi32.GetAce(dacl, index, ctypes.byref(found)):
            raise win32.last_error()
        header = ctypes.string_at(found.value, 4)
        length = header[2] | (header[3] << 8)
        entry = bytearray(ctypes.string_at(found.value, length))
        entry[1] &= ~win32.INHERITED_ACE & 0xFF
        held = ctypes.create_string_buffer(bytes(entry), length)
        if not advapi32.AddAce(copy, win32.ACL_REVISION, ACE_AT_END, held, length):
            raise win32.last_error()
    return copy
