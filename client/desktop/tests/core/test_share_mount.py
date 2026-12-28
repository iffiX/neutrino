"""A share's CIFS mount, made by the client daemon for the holder.

``mount.cifs``, the mount table and ``umount2`` are stand-ins; the folders
are real ones under a temporary home. Pinned here: the option string is
fixed words that end with ``nosuid,nodev``; the share is always one of
``127.0.0.1``, and a request with a field its verb does not take, a
``host`` among them, runs nothing; a share name, a port, a user name or a
password of another shape runs nothing; the login reaches ``mount.cifs`` in
a file only root reads, made new in the daemon's run directory and deleted
once the command has ended, however it ended, and stands in no command
line and no log line; a run directory open to other accounts runs nothing;
the location is walked from the holder's home, and one outside it, through
a link, not a directory, not the holder's or not empty is refused;
``mount.cifs`` is given the open folder, not a path; a mount that is not
the share on that folder with the fixed options is unmounted at once and
refused; each errno ``mount.cifs`` prints is its own refusal; an unmount
touches only a CIFS mount of ``127.0.0.1`` at a location of the holder's,
through the open folder and never through a link.
"""

import os
import subprocess
import types

import pytest
from hypothesis import HealthCheck, given, settings, strategies

from neutrino_client.core import share_mount
from neutrino_client.core.share_mount import (
    ShareMountRoot,
    mount_options,
    read_mount_table,
    relative_parts,
)
from tests.conftest import completed

HELPER = "/usr/sbin/mount.cifs"
PASSWORD = "p,ss w0rd=%"  # scan: allow
INVALID = {"code": "mountpoint_invalid", "params": {}}
needs_proc = pytest.mark.skipif(
    not os.path.isdir("/proc/self/fd"), reason="reads open files through /proc"
)
pytestmark = needs_proc


def mount_id_of(path: str) -> str:
    """The id of the mount a path is in, as the kernel names it."""
    descriptor = os.open(path, os.O_RDONLY)
    try:
        with open(f"/proc/self/fdinfo/{descriptor}", encoding="utf-8") as stream:
            for line in stream:
                if line.startswith("mnt_id:"):
                    return line.split(":", 1)[1].strip()
    finally:
        os.close(descriptor)
    raise AssertionError("no mnt_id")


class Machine:
    """Stands in for ``mount.cifs``, the mount table, the kernel log and ``umount2``.

    Attributes:
        runs: Each ``mount.cifs`` run: its argument vector, its keywords,
            the credentials file's text and mode while it ran, and the path
            its open folder named.
        table: The mount table's rows.
        unmounts: Each ``umount2``: the path as given, the path it named,
            and the flags.
        result: What ``mount.cifs`` ends with; an exception is raised.
        mounted: The row a ``mount.cifs`` that ends with 0 adds, changed by
            these fields; None adds no row.
        kernel_log: What the kernel log read holds.
    """

    def __init__(self, run_dir):
        self.credentials_path = os.path.join(run_dir, "share_mount.credentials")
        self.runs = []
        self.table = []
        self.unmounts = []
        self.result = completed()
        self.mounted = {}
        self.kernel_log = ""
        self.unmount_error = None

    def run_command(self, command, **keywords):
        if command[0] == "journalctl":
            return completed(stdout=self.kernel_log)
        with open(self.credentials_path, encoding="utf-8") as stream:
            text = stream.read()
        mode = os.stat(self.credentials_path).st_mode & 0o777
        folder = os.readlink(command[2])
        self.runs.append((list(command), keywords, text, mode, folder))
        if isinstance(self.result, Exception):
            raise self.result
        if self.result.returncode == 0 and self.mounted is not None:
            row = {
                "id": "9001",
                "parent_id": mount_id_of(folder),
                "location": folder,
                "options": ["rw", "nosuid", "nodev", "relatime"],
                "type": "cifs",
                "source": command[1],
            }
            row.update(self.mounted)
            self.table.append(row)
        return self.result

    def read_table(self):
        return list(self.table)

    def unmount_path(self, path, flags):
        folder, name = os.path.split(path)
        if folder == "/proc/self/fd":
            named = os.readlink(path)
        else:
            named = os.path.join(os.readlink(folder), name)
        self.unmounts.append((path, named, flags))
        if self.unmount_error is not None:
            raise self.unmount_error

    def share_at(self, folder, **changes):
        """A row for a CIFS mount of ``127.0.0.1`` whose root is a real folder."""
        row = {
            "id": mount_id_of(folder),
            "parent_id": "1",
            "location": folder,
            "options": ["rw", "nosuid", "nodev"],
            "type": "cifs",
            "source": "//127.0.0.1/lab",
        }
        row.update(changes)
        self.table.append(row)


@pytest.fixture
def home(tmp_path):
    """The holder's home, a real folder with an empty ``remote/share`` in it."""
    path = os.path.realpath(tmp_path / "home" / "lab")
    os.makedirs(os.path.join(path, "remote", "share"))
    return path


@pytest.fixture
def holder():
    return {"account": "lab", "pid": 4100, "uid": os.getuid()}


@pytest.fixture
def made(tmp_path, home, monkeypatch):
    """The mount over a stand-in machine: ``(root, machine, lines)``."""
    run_dir = tmp_path / "daemon_run"
    run_dir.mkdir(mode=0o755)
    machine = Machine(str(run_dir))
    lines = []
    account = types.SimpleNamespace(
        pw_name="lab", pw_uid=os.getuid(), pw_gid=os.getgid(), pw_dir=home
    )
    monkeypatch.setattr(share_mount.shutil, "which", lambda name, path=None: HELPER)
    root = ShareMountRoot(
        run_dir=str(run_dir),
        log=lines.append,
        run_command=machine.run_command,
        account_of=lambda uid: account if uid == account.pw_uid else None,
        read_table=machine.read_table,
        unmount_path=machine.unmount_path,
    )
    return root, machine, lines


def request_for(home, **changes):
    request = {
        "verb": "mount",
        "share": "lab",
        "port": 1445,
        "location": os.path.join(home, "remote", "share"),
        "user": "neutrino_lab",
        "password": PASSWORD,
    }
    request.update(changes)
    return request


# --- the pure parts ---


def test_the_options_are_fixed_words_that_end_with_nosuid_and_nodev():
    options = mount_options(
        credentials_path="/run/neutrino/client/share_mount.credentials",
        uid=1000,
        gid=1001,
        port=1445,
    )

    assert options == (
        "credentials=/run/neutrino/client/share_mount.credentials,"
        "uid=1000,gid=1001,port=1445,nosuid,nodev"
    )


@pytest.mark.parametrize(
    "location, parts",
    [
        ("/home/lab/remote/share", ["remote", "share"]),
        ("/home/lab/remote//share/", ["remote", "share"]),
        ("/home/lab/x", ["x"]),
        ("/home/lab", None),
        ("/home/lab/", None),
        ("/home/labx/share", None),
        ("/home/other/share", None),
        ("/etc", None),
        ("/", None),
        ("remote/share", None),
        ("", None),
        ("/home/lab/../other/share", None),
        ("/home/lab/remote/../../../etc", None),
        ("/home/lab/./share", None),
        ("/home/lab/sha\x00re", None),
        (7, None),
        (None, None),
    ],
)
def test_a_location_is_the_names_from_the_home_down(location, parts):
    assert relative_parts("/home/lab", location) == parts


def test_the_mount_table_reads_each_mount_with_its_escapes_turned_back(tmp_path):
    table = tmp_path / "mountinfo"
    table.write_text(
        "29 1 8:2 / / rw,relatime shared:1 - ext4 /dev/sda2 rw\n"
        "612 29 0:55 / /home/lab/my\\040share rw,nosuid,nodev,relatime shared:330 "
        "- cifs //127.0.0.1/my\\040share rw,vers=3.1.1\n"
        "not a row\n"
    )

    assert read_mount_table(str(table)) == [
        {
            "id": "29",
            "parent_id": "1",
            "location": "/",
            "options": ["rw", "relatime"],
            "type": "ext4",
            "source": "/dev/sda2",
        },
        {
            "id": "612",
            "parent_id": "29",
            "location": "/home/lab/my share",
            "options": ["rw", "nosuid", "nodev", "relatime"],
            "type": "cifs",
            "source": "//127.0.0.1/my share",
        },
    ]
    assert read_mount_table(str(tmp_path / "missing")) == []


def test_every_folder_below_the_home_is_opened_as_a_directory_and_never_through_a_link():
    assert share_mount.HOME_FLAGS & os.O_DIRECTORY
    assert share_mount.PART_FLAGS & os.O_DIRECTORY
    assert share_mount.PART_FLAGS & os.O_NOFOLLOW
    assert share_mount.SHARE_ROOT_FLAGS & os.O_NOFOLLOW
    assert share_mount.SHARE_ROOT_FLAGS & os.O_PATH


# --- a mount ---


def test_a_mount_runs_mount_cifs_on_the_open_folder_with_the_fixed_options(
    made, home, holder
):
    root, machine, lines = made

    assert root.mount(request_for(home), holder) is None

    ((command, keywords, text, mode, folder),) = machine.runs
    assert command[:2] == [HELPER, "//127.0.0.1/lab"]
    assert command[2].startswith("/proc/self/fd/")
    assert folder == os.path.join(home, "remote", "share")
    assert command[3:] == [
        "-o",
        f"credentials={machine.credentials_path},uid={os.getuid()},"
        f"gid={os.getgid()},port=1445,nosuid,nodev",
    ]
    assert keywords["pass_fds"] == (int(command[2].rsplit("/", 1)[1]),)
    assert keywords["env"] == {"PATH": "/sbin:/usr/sbin:/bin:/usr/bin", "LC_ALL": "C"}
    assert keywords["timeout"] == 90
    assert machine.unmounts == []
    assert "mounted //127.0.0.1/lab for lab" in lines


def test_the_login_reaches_mount_cifs_in_a_file_only_root_reads_deleted_after(
    made, home, holder
):
    root, machine, lines = made

    root.mount(request_for(home), holder)

    ((command, _keywords, text, mode, _folder),) = machine.runs
    assert text == f"username=neutrino_lab\npassword={PASSWORD}\n"
    assert mode == 0o600
    assert not os.path.exists(machine.credentials_path)
    assert not any(PASSWORD in word for word in command)
    assert not any(PASSWORD in line or "neutrino_lab" in line for line in lines)


@pytest.mark.parametrize(
    "result",
    [
        completed(returncode=32, stderr="mount error(13): Permission denied"),
        subprocess.TimeoutExpired(["mount.cifs"], 90),
        OSError(8, "Exec format error"),
    ],
)
def test_the_credentials_file_is_deleted_however_the_mount_ended(
    made, home, holder, result
):
    root, machine, _lines = made
    machine.result = result

    assert root.mount(request_for(home), holder)["code"]
    assert len(machine.runs) == 1
    assert not os.path.exists(machine.credentials_path)


def test_a_file_planted_where_the_credentials_go_is_replaced_not_written_through(
    made, home, holder, tmp_path
):
    root, machine, _lines = made
    victim = tmp_path / "victim"
    victim.write_text("kept")
    os.symlink(victim, machine.credentials_path)

    assert root.mount(request_for(home), holder) is None

    assert victim.read_text() == "kept"
    assert machine.runs[0][3] == 0o600


def test_a_start_sweeps_the_credentials_file_a_killed_daemon_left(made):
    root, machine, _lines = made
    with open(machine.credentials_path, "w", encoding="utf-8") as stream:
        stream.write("username=u\npassword=p\n")

    root.sweep()
    root.sweep()

    assert not os.path.exists(machine.credentials_path)


def test_a_run_directory_open_to_other_accounts_runs_nothing(made, home, holder):
    root, machine, _lines = made
    os.chmod(os.path.dirname(machine.credentials_path), 0o777)

    assert root.mount(request_for(home), holder) == {
        "code": "mount_failed",
        "params": {"detail": "no credentials file"},
    }
    assert machine.runs == []


@pytest.mark.parametrize(
    "field, value",
    [
        ("share", ""),
        ("share", 7),
        ("share", None),
        ("share", "a/b"),
        ("share", "a\\b"),
        ("share", "../etc"),
        ("share", "lab\nx"),
        ("share", "x,ip=10.0.0.9,vers=1.0"),
        ("share", "lab,"),
        ("share", ","),
        ("share", "s" * 256),
        ("port", 0),
        ("port", 65536),
        ("port", -1),
        ("port", "1445"),
        ("port", True),
        ("port", 1445.0),
        ("port", None),
        ("user", ""),
        ("user", None),
        ("user", 7),
        ("user", "lab,uid=0"),
        ("user", "lab%secret"),
        ("user", "lab=x"),
        ("user", "lab\npassword=x"),
        ("user", "u" * 256),
        ("password", None),
        ("password", 7),
        ("password", "one\ntwo"),
        ("password", "one\rtwo"),
        ("password", "nul\x00"),
        ("password", "p" * 1025),
    ],
)
def test_a_field_of_another_shape_runs_nothing(made, home, holder, field, value):
    root, machine, _lines = made

    assert root.mount(request_for(home, **{field: value}), holder) == {
        "code": "mount_request_invalid",
        "params": {"field": field},
    }
    assert machine.runs == []


@pytest.mark.parametrize(
    "field, value",
    [
        ("host", "10.0.0.9"),
        ("host", "127.0.0.1"),
        ("options", "suid,dev"),
        ("credentials", "/etc/shadow"),
        ("domain", "WORKGROUP"),
    ],
)
def test_a_field_the_verb_does_not_take_runs_nothing(made, home, holder, field, value):
    root, machine, _lines = made

    assert root.mount(request_for(home, **{field: value}), holder) == {
        "code": "mount_request_invalid",
        "params": {"field": field},
    }
    assert root.unmount(
        {"verb": "unmount", "location": request_for(home)["location"], field: value},
        holder,
    ) == {"code": "mount_request_invalid", "params": {"field": field}}
    assert machine.runs == [] and machine.unmounts == []


def test_a_password_may_be_empty_or_hold_any_printed_character(made, home, holder):
    root, machine, _lines = made

    assert root.mount(request_for(home, password=""), holder) is None
    assert machine.runs[0][2] == "username=neutrino_lab\npassword=\n"


def test_a_share_and_a_user_may_hold_a_space_and_a_domain(made, home, holder):
    root, machine, _lines = made
    request = request_for(home, share="my share", user="WORKGROUP\\ann lee")

    assert root.mount(request, holder) is None
    assert machine.runs[0][0][1] == "//127.0.0.1/my share"
    assert machine.runs[0][2].startswith("username=WORKGROUP\\ann lee\n")


def test_a_machine_without_mount_cifs_is_tooling_missing(
    made, home, holder, monkeypatch
):
    root, machine, _lines = made
    monkeypatch.setattr(share_mount.shutil, "which", lambda name, path=None: None)

    assert root.mount(request_for(home), holder) == {
        "code": "mount_tooling_missing",
        "params": {},
    }
    assert machine.runs == []


# --- whose location ---


@pytest.mark.parametrize(
    "holder_",
    [
        None,
        {},
        {"account": "lab", "pid": 4100},
        {"account": "lab", "pid": 4100, "uid": -1},
        {"account": "lab", "pid": 4100, "uid": True},
        {"account": "lab", "pid": 4100, "uid": "1000"},
        {"account": "ghost", "pid": 4100, "uid": 2**31 - 7},
    ],
)
def test_a_holder_with_no_account_here_mounts_and_unmounts_nothing(made, home, holder_):
    root, machine, _lines = made
    location = request_for(home)["location"]
    machine.share_at(location)

    assert root.mount(request_for(home), holder_) == INVALID
    assert root.unmount({"verb": "unmount", "location": location}, holder_) == INVALID
    assert machine.runs == [] and machine.unmounts == []


def location_cases(home, tmp_path):
    """Locations a mount and an unmount both refuse, by what is wrong with each."""
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "share").mkdir()
    os.symlink(outside, os.path.join(home, "link"))
    os.symlink(os.path.join(home, "remote", "share"), os.path.join(home, "last_link"))
    os.symlink("/etc", os.path.join(home, "remote", "etc"))
    with open(os.path.join(home, "file"), "w", encoding="utf-8") as stream:
        stream.write("x")
    return {
        "outside_the_home": str(outside / "share"),
        "the_home_itself": home,
        "through_a_link": os.path.join(home, "link", "share"),
        "a_link_itself": os.path.join(home, "last_link"),
        "a_link_to_a_system_folder": os.path.join(home, "remote", "etc"),
        "a_system_folder": "/etc",
        "up_and_out": os.path.join(home, "remote", "..", "..", "..", "etc"),
        "missing": os.path.join(home, "remote", "missing"),
        "below_a_file": os.path.join(home, "file", "share"),
        "a_file": os.path.join(home, "file"),
        "relative": "remote/share",
        "not_text": 7,
        "none": None,
    }


LOCATION_CASES = [
    "outside_the_home",
    "the_home_itself",
    "through_a_link",
    "a_link_itself",
    "a_link_to_a_system_folder",
    "a_system_folder",
    "up_and_out",
    "missing",
    "below_a_file",
    "a_file",
    "relative",
    "not_text",
    "none",
]


@pytest.mark.parametrize("case", LOCATION_CASES)
def test_a_location_that_is_not_a_folder_of_the_holders_is_refused(
    made, home, holder, tmp_path, case
):
    root, machine, _lines = made
    location = location_cases(home, tmp_path)[case]

    assert root.mount(request_for(home, location=location), holder) == INVALID
    assert root.unmount({"verb": "unmount", "location": location}, holder) == INVALID
    assert machine.runs == [] and machine.unmounts == []


def test_a_home_that_is_not_the_holders_own_is_refused(made, home, holder, tmp_path):
    _root, machine, _lines = made
    other = types.SimpleNamespace(
        pw_name="lab", pw_uid=os.getuid() + 1, pw_gid=os.getgid(), pw_dir=home
    )
    root = ShareMountRoot(
        run_dir=str(tmp_path / "daemon_run"),
        log=lambda _line: None,
        run_command=machine.run_command,
        account_of=lambda uid: other,
        read_table=machine.read_table,
        unmount_path=machine.unmount_path,
    )

    assert root.mount(request_for(home), holder) == INVALID
    assert machine.runs == []


def test_a_folder_that_is_not_empty_is_refused(made, home, holder):
    root, machine, _lines = made
    location = request_for(home)["location"]
    with open(os.path.join(location, "kept"), "w", encoding="utf-8") as stream:
        stream.write("x")

    assert root.mount(request_for(home), holder) == {
        "code": "mountpoint_not_empty",
        "params": {},
    }
    assert machine.runs == []


def test_a_location_spelled_by_the_homes_real_path_is_the_holders(
    made, home, holder, tmp_path
):
    _root, machine, _lines = made
    linked = str(tmp_path / "linked_home")
    os.symlink(home, linked)
    account = types.SimpleNamespace(
        pw_name="lab", pw_uid=os.getuid(), pw_gid=os.getgid(), pw_dir=linked
    )
    root = ShareMountRoot(
        run_dir=str(tmp_path / "daemon_run"),
        log=lambda _line: None,
        run_command=machine.run_command,
        account_of=lambda uid: account,
        read_table=machine.read_table,
        unmount_path=machine.unmount_path,
    )

    assert root.mount(request_for(home), holder) is None
    assert machine.runs[0][4] == os.path.join(home, "remote", "share")


def test_a_folder_swapped_for_a_link_after_it_was_opened_is_not_followed(
    made, home, holder, tmp_path
):
    """The mount lands on the folder that was opened and checked, wherever
    its name points by the time ``mount.cifs`` runs."""
    root, machine, _lines = made
    location = request_for(home)["location"]
    moved = os.path.join(home, "remote", "moved")
    target = tmp_path / "target"
    target.mkdir()
    run_command = machine.run_command

    def swap_then_run(command, **keywords):
        if command[0] != "journalctl":
            os.rename(location, moved)
            os.symlink(target, location)
        return run_command(command, **keywords)

    root._run_command = swap_then_run

    assert root.mount(request_for(home), holder) is None
    assert machine.runs[0][4] == moved


# --- after the mount ---


@pytest.mark.parametrize(
    "changes",
    [
        {"type": "ext4"},
        {"source": "//10.0.0.9/lab"},
        {"source": "//127.0.0.1/other"},
        {"options": ["rw", "nodev"]},
        {"options": ["rw", "nosuid"]},
    ],
)
def test_a_mount_that_is_not_the_share_with_the_fixed_options_is_unmounted_at_once(
    made, home, holder, changes
):
    root, machine, lines = made
    machine.mounted = changes

    assert root.mount(request_for(home), holder) == {
        "code": "mount_failed",
        "params": {"detail": "the mount is not on the folder"},
    }
    ((path, named, flags),) = machine.unmounts
    assert path == machine.runs[0][0][2] and flags == 0
    assert named == os.path.join(home, "remote", "share")
    assert "mounted //127.0.0.1/lab for lab" not in lines


def test_a_mount_that_landed_on_another_folder_is_refused(made, home, holder):
    root, machine, _lines = made
    machine.mounted = {"location": "/mnt/elsewhere"}

    assert root.mount(request_for(home), holder)["code"] == "mount_failed"
    assert machine.unmounts == []


def test_a_mount_cifs_that_mounted_nothing_is_refused(made, home, holder):
    root, machine, _lines = made
    machine.mounted = None

    assert root.mount(request_for(home), holder)["code"] == "mount_failed"
    assert machine.unmounts == []


@pytest.mark.parametrize(
    "words, kernel_log, refusal",
    [
        (
            "mount error(13): Permission denied",
            "CIFS: VFS: \\\\127.0.0.1 Send error in SessSetup = -13",
            {"code": "share_login_rejected", "params": {}},
        ),
        (
            "mount error(13): Permission denied",
            "CIFS: VFS: cifs_mount failed w/return code = -13",
            {"code": "share_access_denied", "params": {}},
        ),
        ("mount error(6): No such device or address", "", {"code": "share_not_found"}),
        (
            "mount error(2): No such file or directory",
            "",
            {"code": "share_unreachable"},
        ),
        ("mount error(110): Connection timed out", "", {"code": "share_unreachable"}),
        ("mount error(111): Connection refused", "", {"code": "share_unreachable"}),
        ("mount error(113): No route to host", "", {"code": "share_unreachable"}),
        (
            "mount error(95): Operation not supported",
            "",
            {
                "code": "mount_failed",
                "params": {"detail": "mount error(95): Operation not supported"},
            },
        ),
        (
            "mount.cifs: bad option",
            "",
            {"code": "mount_failed", "params": {"detail": "mount.cifs: bad option"}},
        ),
    ],
)
def test_each_errno_mount_cifs_prints_is_its_own_refusal(
    made, home, holder, words, kernel_log, refusal
):
    root, machine, _lines = made
    machine.result = completed(returncode=32, stderr=words + "\n")
    machine.kernel_log = kernel_log
    refusal.setdefault("params", {})

    assert root.mount(request_for(home), holder) == refusal
    assert machine.unmounts == []


def test_a_mount_cifs_that_runs_out_its_time_is_mount_failed(made, home, holder):
    root, machine, _lines = made
    machine.result = subprocess.TimeoutExpired(["mount.cifs"], 90)

    assert root.mount(request_for(home), holder)["code"] == "mount_failed"


# --- an unmount ---


def test_an_unmount_is_umount2_through_the_open_folder_and_never_through_a_link(
    made, home, holder
):
    root, machine, lines = made
    location = request_for(home)["location"]
    machine.share_at(location)

    assert root.unmount({"verb": "unmount", "location": location}, holder) is None

    ((path, named, flags),) = machine.unmounts
    assert path.startswith("/proc/self/fd/") and path.endswith("/share")
    assert named == location
    assert flags == share_mount.UMOUNT_NOFOLLOW == 8
    assert "unmounted a share for lab" in lines


@pytest.mark.parametrize(
    "changes",
    [
        {"type": "ext4", "source": "/dev/sda2"},
        {"type": "nfs", "source": "127.0.0.1:/lab"},
        {"source": "//10.0.0.9/lab"},
        {"source": "//127.0.0.10/lab"},
        {"location": "/mnt/elsewhere"},
        {"id": "0"},
    ],
)
def test_an_unmount_touches_only_a_cifs_mount_of_this_machine_at_the_location(
    made, home, holder, changes
):
    root, machine, _lines = made
    location = request_for(home)["location"]
    machine.share_at(location, **changes)

    assert root.unmount({"verb": "unmount", "location": location}, holder) == INVALID
    assert machine.unmounts == []


def test_a_folder_with_nothing_mounted_on_it_is_not_unmounted(made, home, holder):
    root, machine, _lines = made
    location = request_for(home)["location"]

    assert root.unmount({"verb": "unmount", "location": location}, holder) == INVALID
    assert machine.unmounts == []


def test_an_unmount_the_kernel_refuses_is_unmount_failed_with_its_words(
    made, home, holder
):
    root, machine, _lines = made
    location = request_for(home)["location"]
    machine.share_at(location)
    machine.unmount_error = OSError(16, "Device or resource busy")

    assert root.unmount({"verb": "unmount", "location": location}, holder) == {
        "code": "unmount_failed",
        "params": {"detail": "Device or resource busy"},
    }


# A value of any shape a request's field may hold.
MOUNT_VALUES = (
    strategies.none()
    | strategies.booleans()
    | strategies.integers(min_value=-10, max_value=70000)
    | strategies.text(max_size=12)
    | strategies.lists(strategies.text(max_size=4), max_size=2)
)


@settings(
    database=None,
    deadline=None,
    max_examples=200,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    changes=strategies.dictionaries(
        strategies.sampled_from(("share", "port", "user", "password", "host"))
        | strategies.text(max_size=6),
        MOUNT_VALUES,
        max_size=3,
    )
)
def test_a_mount_of_any_values_is_refused_or_runs_the_fixed_options(
    made, home, holder, changes
):
    root, machine, _lines = made
    machine.runs.clear()
    machine.table.clear()
    request = request_for(home, **changes)

    refusal = root.mount(request, holder)

    if refusal is not None:
        assert machine.runs == [] or refusal["code"] != "mount_request_invalid"
        return
    command, _keywords, text, mode, _folder = machine.runs[-1]
    assert command[1] == f"//127.0.0.1/{request['share']}"
    assert command[3:] == [
        "-o",
        mount_options(
            credentials_path=machine.credentials_path,
            uid=os.getuid(),
            gid=os.getgid(),
            port=request["port"],
        ),
    ]
    assert text.count("\n") == 2 and mode == 0o600
    root.unmount({"verb": "unmount", "location": request["location"]}, holder)
