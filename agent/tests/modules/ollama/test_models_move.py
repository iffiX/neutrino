"""Moving a person's Ollama models into the module's models folder.

What these pin: every file moves into the same place in the target, the
target made when missing; a file the target already holds stays the
target's and the person's copy goes; across filesystems each file is copied
then deleted; a link in the source is skipped and what it points at stays;
the source folder is gone afterwards, and a missing or linked source moves
nothing.
"""

import errno
import os

from neutrino_agent.modules.ollama.models_move import merge_models


def _place(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as stream:
        stream.write(text)


def _person(tmp_path):
    source = tmp_path / "person" / "models"
    _place(str(source / "blobs" / "sha256-a"), "a")
    _place(str(source / "blobs" / "sha256-b"), "person b")
    _place(str(source / "manifests" / "registry" / "library" / "qwen" / "0.5b"), "m")
    return source


def test_every_file_moves_into_a_missing_target(tmp_path):
    source = _person(tmp_path)
    target = tmp_path / "module" / "models"

    moved = merge_models(str(source), str(target))

    assert moved == 3
    assert (target / "blobs" / "sha256-a").read_text() == "a"
    assert (target / "manifests" / "registry" / "library" / "qwen" / "0.5b").exists()
    assert not source.exists()


def test_the_target_s_own_file_wins_a_name_clash(tmp_path):
    source = _person(tmp_path)
    target = tmp_path / "module" / "models"
    _place(str(target / "blobs" / "sha256-b"), "module b")

    moved = merge_models(str(source), str(target))

    assert moved == 2
    assert (target / "blobs" / "sha256-b").read_text() == "module b"
    assert (target / "blobs" / "sha256-a").read_text() == "a"
    assert not source.exists()


def test_across_filesystems_each_file_is_copied_then_deleted(tmp_path):
    source = _person(tmp_path)
    target = tmp_path / "module" / "models"

    def rename(here, there):
        raise OSError(errno.EXDEV, "Invalid cross-device link")

    moved = merge_models(str(source), str(target), rename=rename)

    assert moved == 3
    assert (target / "blobs" / "sha256-b").read_text() == "person b"
    assert not source.exists()


def test_a_link_in_the_source_is_skipped_and_its_target_stays(tmp_path):
    source = _person(tmp_path)
    outside = tmp_path / "outside"
    _place(str(outside / "secret"), "secret")
    os.symlink(str(outside), str(source / "blobs" / "linked"))
    target = tmp_path / "module" / "models"

    merge_models(str(source), str(target))

    assert (outside / "secret").read_text() == "secret"
    assert not os.path.lexists(target / "blobs" / "linked")


def test_a_missing_or_linked_source_moves_nothing(tmp_path):
    target = tmp_path / "module" / "models"
    assert merge_models(str(tmp_path / "none"), str(target)) == 0
    real = _person(tmp_path)
    os.symlink(str(real), str(tmp_path / "linked"))

    assert merge_models(str(tmp_path / "linked"), str(target)) == 0
    assert (real / "blobs" / "sha256-a").exists()
    assert not target.exists()
