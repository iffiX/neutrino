"""Line ends of the files the packages ship as data.

What these pin: no file of the hub's or the agent's package other than
Python holds a carriage return, the locks a manifest names by sha256 among
them, and git checks every one of them out with LF on every system.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
DATA_ROOTS = (
    REPOSITORY_ROOT / "hub" / "neutrino_hub" / "data",
    REPOSITORY_ROOT / "agent" / "neutrino_agent" / "data",
)
BINARY_SUFFIXES = (".bin", ".br", ".png", ".webp", ".woff2", ".ttf", ".jpg")


def shipped_data_files() -> list:
    """Every text file under the packages' data, the built panel aside."""
    found = []
    for root in DATA_ROOTS:
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix in BINARY_SUFFIXES:
                continue
            if "frontend" in path.relative_to(root).parts:
                continue
            if "__pycache__" in path.parts:
                continue
            found.append(path)
    return found


def test_the_scan_finds_the_comfyui_locks():
    names = {path.name for path in shipped_data_files()}

    assert "mcp_linux-amd64.txt" in names
    assert "comfyui.json" in names


@pytest.mark.parametrize(
    "path",
    shipped_data_files(),
    ids=lambda path: str(path.relative_to(REPOSITORY_ROOT)),
)
def test_no_shipped_data_file_holds_a_carriage_return(path):
    assert b"\r" not in path.read_bytes()


def test_git_checks_every_shipped_data_file_out_with_lf():
    if shutil.which("git") is None or not (REPOSITORY_ROOT / ".git").exists():
        pytest.skip("not a git checkout")
    paths = [str(path.relative_to(REPOSITORY_ROOT)) for path in shipped_data_files()]
    answer = subprocess.run(
        ["git", "check-attr", "eol", "--", *paths],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    lines = answer.stdout.splitlines()
    assert len(lines) == len(paths)
    for line in lines:
        assert line.endswith(": eol: lf"), line
