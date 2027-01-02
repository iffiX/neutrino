"""The build of tailscaled with its CLI inside, with nothing compiled.

What is asserted: the build tags, the features left out, the files the
Windows build adds to tailscaled's package through an overlay, and that no
other system takes any.
"""

from pathlib import Path

import pytest

import build_tailscale


def _source(tmp_path, names):
    """A source tree that names some features.

    Args:
        tmp_path: The test's folder.
        names: The features.

    Returns:
        The tree.
    """
    features = tmp_path / "feature" / "buildfeatures"
    features.mkdir(parents=True)
    for name in names:
        (features / f"feature_{name}_disabled.go").write_text("")
    return tmp_path


def test_the_cli_is_in_the_program_and_each_left_out_feature_has_its_tag():
    tags = build_tailscale.build_tags().split(",")

    assert tags[0] == "ts_include_cli"
    assert "ts_omit_ssh" in tags
    assert len(tags) == 1 + len(build_tailscale.TAILSCALE_LEFT_OUT)


@pytest.mark.parametrize(
    "name",
    [
        "advertiseroutes",
        "debug",
        "dns",
        "iptables",
        "listenrawdisco",
        "logtail",
        "nattraversal",
        "netstack",
        "osrouter",
        "portmapper",
        "tailnetlock",
        "udptransport",
        "useroutes",
    ],
)
def test_what_a_tailnet_needs_stays(name):
    assert name not in build_tailscale.TAILSCALE_LEFT_OUT


def test_a_feature_the_source_does_not_name_stops_the_build(tmp_path):
    left_out = build_tailscale.TAILSCALE_LEFT_OUT
    source = _source(tmp_path, left_out[1:])

    with pytest.raises(SystemExit, match=f"has no feature {left_out[0]}"):
        build_tailscale.require_left_out_features(source)


def test_windows_tailscaled_takes_the_adapter_guid_file():
    source = Path("/cache/tailscale-1.104.5")

    added = build_tailscale.overlay_of(source, "windows")

    assert added == {
        str(source / "cmd" / "tailscaled" / "neutrino_tun_guid_windows.go"): str(
            build_tailscale.TAILSCALE_WINDOWS_FILES_DIR / "tun_guid_windows.go"
        )
    }
    assert Path(next(iter(added.values()))).is_file()


@pytest.mark.parametrize("goos", ["linux", "darwin"])
def test_no_other_system_takes_a_file(goos):
    assert build_tailscale.overlay_of(Path("/cache/src"), goos) == {}
