"""The data a module holds, and how an uninstall deletes the paths it names.

What these pin: an entry names its id, kind, path and account, and its size
only where known; an account's Neutrino folder lies under its home on each
system; the people's accounts are those from the first uid with a login
shell, and on Windows the profiles that are no shared folder; a data folder
is deleted following no link out of it, a link inside it going as itself
and its target staying; a folder that is a link or stands below one is
refused and its target stays; a folder kept below the deleted one stays
with the way to it, a link inside it too; a folder swapped for a link while
the walk lists it, or before it opens, leaves the link's target whole, and
without a list the first refusal raises.
"""

import os
from types import SimpleNamespace

import pytest

from neutrino_agent.modules.shared import data_paths, handle_walk
from neutrino_agent.modules.shared.data_paths import (
    account_data_dir,
    data_path,
    people_homes,
    remove_data_tree,
)


def _place(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as stream:
        stream.write(text)


def _outside(tmp_path):
    outside = tmp_path / "outside"
    _place(str(outside / "keep.txt"), "the person's")
    return outside


def test_an_entry_names_its_size_only_where_known():
    assert data_path("data", "data", "/d") == {
        "id": "data",
        "kind": "data",
        "path": "/d",
        "account": "",
    }
    assert data_path("models", "data", "/d/m", size_bytes=7)["size_bytes"] == 7


@pytest.mark.parametrize(
    "os_name, expected",
    [
        ("linux", "/h/.local/share/neutrino/agent/ollama"),
        ("darwin", "/h/Library/Application Support/Neutrino/agent/ollama"),
        ("windows", "/h/AppData/Local/Neutrino/agent/ollama"),
    ],
)
def test_an_account_s_folder_lies_in_its_neutrino_tree(os_name, expected):
    assert account_data_dir("/h", os_name, "ollama") == expected


def test_the_people_are_the_accounts_with_a_login_from_the_first_uid(monkeypatch):
    entries = [
        SimpleNamespace(pw_name="root", pw_uid=0, pw_shell="/bin/bash", pw_dir="/root"),
        SimpleNamespace(pw_name="anna", pw_uid=1000, pw_shell="/bin/zsh", pw_dir="/a"),
        SimpleNamespace(
            pw_name="nobody", pw_uid=65534, pw_shell="/bin/sh", pw_dir="/nonexistent"
        ),
        SimpleNamespace(
            pw_name="svc", pw_uid=1001, pw_shell="/usr/sbin/nologin", pw_dir="/s"
        ),
    ]
    monkeypatch.setattr(data_paths, "pwd", SimpleNamespace(getpwall=lambda: entries))

    assert people_homes("linux") == [("anna", "/a")]


def test_the_windows_profiles_leave_the_shared_folders_out(tmp_path):
    for name in ("anna", "Public", "Default", "All Users"):
        (tmp_path / name).mkdir()

    assert people_homes("windows", str(tmp_path)) == [("anna", str(tmp_path / "anna"))]


def test_a_link_inside_the_data_goes_as_itself_and_its_target_stays(tmp_path):
    outside = _outside(tmp_path)
    data = tmp_path / "ollama_data"
    _place(str(data / "models" / "blobs" / "sha256-a"))
    os.symlink(str(outside), str(data / "models" / "linked_folder"))
    os.symlink(str(outside / "keep.txt"), str(data / "linked_file"))

    remove_data_tree(str(data))

    assert not data.exists()
    assert (outside / "keep.txt").read_text() == "the person's"


def test_a_data_folder_that_is_a_link_or_below_one_is_refused(tmp_path):
    outside = _outside(tmp_path)
    (outside / "inner").mkdir()
    linked = tmp_path / "ollama_data"
    os.symlink(str(outside), str(linked))

    with pytest.raises(OSError):
        remove_data_tree(str(linked))
    with pytest.raises(OSError):
        remove_data_tree(str(linked / "inner"))

    assert (outside / "keep.txt").read_text() == "the person's"
    assert (outside / "inner").is_dir()


def test_a_kept_part_stays_with_the_way_to_it_and_the_rest_goes(tmp_path):
    outside = _outside(tmp_path)
    data = tmp_path / "gitea_data"
    repositories = data / "data" / "gitea_repositories"
    _place(str(repositories / "anna" / "repo.git" / "HEAD"))
    _place(str(data / "data" / "gitea.db"))
    _place(str(data / "custom" / "conf" / "app.ini"))
    os.symlink(str(outside), str(data / "data" / "linked"))

    remove_data_tree(str(data), keep=[str(repositories)])

    assert (repositories / "anna" / "repo.git" / "HEAD").exists()
    assert not (data / "data" / "gitea.db").exists()
    assert not (data / "custom").exists()
    assert not os.path.lexists(data / "data" / "linked")
    assert (outside / "keep.txt").read_text() == "the person's"


def test_a_missing_folder_is_nothing_to_delete(tmp_path):
    remove_data_tree(str(tmp_path / "none"))


def test_what_stays_is_named_by_its_innermost_entries():
    left = [
        ("/d/Library/Mail/x", "denied"),
        ("/d/Library/Mail", "not empty"),
        ("/d", "not empty"),
        ("/e", "busy"),
    ]

    assert data_paths.innermost_left(left) == [
        ("/d/Library/Mail/x", "denied"),
        ("/e", "busy"),
    ]


def _swap_on_listing(monkeypatch, folder, moved, outside):
    """Swap ``folder`` for a link to ``outside`` the moment the walk lists it."""
    real_listdir = os.listdir
    swapped = []

    def listing(target):
        where = handle_walk.opened_path(target) if isinstance(target, int) else target
        if str(where) == str(folder) and not swapped:
            os.rename(folder, moved)
            os.symlink(str(outside), str(folder))
            swapped.append(True)
        return real_listdir(target)

    monkeypatch.setattr(os, "listdir", listing)
    return swapped


def test_a_folder_swapped_for_a_link_mid_walk_leaves_the_link_s_target(
    tmp_path, monkeypatch
):
    """A service account renames its folder away and puts a link in its place."""
    outside = _outside(tmp_path)
    data = tmp_path / "gitea_data"
    repositories = data / "data" / "gitea_repositories"
    _place(str(repositories / "anna" / "repo.git" / "HEAD"))
    _place(str(data / "data" / "gitea.db"))
    swapped = _swap_on_listing(monkeypatch, data / "data", tmp_path / "moved", outside)

    remove_data_tree(str(data), keep=[str(repositories)], left=[])
    monkeypatch.undo()

    assert swapped
    assert (outside / "keep.txt").read_text() == "the person's"
    assert not (tmp_path / "moved" / "gitea.db").exists()


def test_a_folder_that_turns_into_a_link_before_it_opens_is_left(tmp_path, monkeypatch):
    outside = _outside(tmp_path)
    data = tmp_path / "comfyui_data"
    _place(str(data / "output" / "image.png"))
    real_stat = os.stat
    swapped = []

    def stat_then_swap(name, *args, **kwargs):
        status = real_stat(name, *args, **kwargs)
        if name == "output" and kwargs.get("dir_fd") is not None and not swapped:
            os.rename(data / "output", tmp_path / "moved")
            os.symlink(str(outside), str(data / "output"))
            swapped.append(True)
        return status

    monkeypatch.setattr(os, "stat", stat_then_swap)
    left = []
    remove_data_tree(str(data), left=left)
    monkeypatch.undo()

    assert swapped
    assert (outside / "keep.txt").read_text() == "the person's"
    assert [path for path, _error in left] == [
        str(data / "output"),
        str(data),
    ]


def test_without_a_list_the_first_refusal_raises(tmp_path, monkeypatch):
    data = tmp_path / "ollama_data"
    _place(str(data / "models" / "a"))

    def refuse(name, *args, **kwargs):
        raise PermissionError(13, "denied")

    monkeypatch.setattr(os, "unlink", refuse)
    with pytest.raises(PermissionError):
        remove_data_tree(str(data))
    monkeypatch.undo()

    assert (data / "models" / "a").exists()
