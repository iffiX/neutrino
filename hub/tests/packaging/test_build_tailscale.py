"""The build of tailscaled and tailscale, with nothing compiled.

What is asserted: the files the Windows build adds to tailscaled's package
through an overlay, and that no other program or system takes any.
"""

from pathlib import Path

import pytest

import build_tailscale


def test_windows_tailscaled_takes_the_adapter_guid_file():
    source = Path("/cache/tailscale-1.104.5")

    added = build_tailscale.overlay_of(source, "windows", "tailscaled")

    assert added == {
        str(source / "cmd" / "tailscaled" / "neutrino_tun_guid_windows.go"): str(
            build_tailscale.TAILSCALE_WINDOWS_FILES_DIR / "tun_guid_windows.go"
        )
    }
    assert Path(next(iter(added.values()))).is_file()


@pytest.mark.parametrize(
    ("goos", "name"),
    [
        ("windows", "tailscale"),
        ("linux", "tailscaled"),
        ("darwin", "tailscaled"),
    ],
)
def test_no_other_program_or_system_takes_a_file(goos, name):
    assert build_tailscale.overlay_of(Path("/cache/src"), goos, name) == {}
