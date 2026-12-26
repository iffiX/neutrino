"""The mainland source tree: the left-out paths gone, everything stamped cn.

A cn tree holding a path of ``PACKAGING_CN_LEFT_OUT_PATHS`` is refused by
name, and so is an intl tree lacking one; the repository itself is the
intl tree, so every listed path is one it holds.
"""

from pathlib import Path

import pytest

import build_sources
from shared import install_script_stamp
from shared.constants import (
    PACKAGING_CLIENT_RELEASE_SITES,
    PACKAGING_CN_LEFT_OUT_PATHS,
    PACKAGING_INSTALL_CLIENT_SITES_LINES,
    PACKAGING_INSTALL_EDITION_LINES,
    PACKAGING_INSTALL_SITES_LINES,
    PACKAGING_RELEASE_SITES,
)
from shared.edition_tree import check_tree, make_cn_tree

REPO_ROOT = Path(__file__).resolve().parents[3]
TRANSLATED_README_LANGUAGES = ("zh-TW", "ja", "ko", "tr", "ru", "de")


def intl_tree(root: Path) -> Path:
    """A tree holding every left-out path, the edition file and both scripts,
    each with its three committed lines."""
    for relative in PACKAGING_CN_LEFT_OUT_PATHS:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix:
            path.write_text("left out\n", encoding="utf-8")
        else:
            path.mkdir()
            (path / "__init__.py").write_text("", encoding="utf-8")
    for relative, line in PACKAGING_INSTALL_EDITION_LINES.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"# a script\n{line.format(edition='intl')}\n"
            f"{PACKAGING_INSTALL_SITES_LINES[relative].format(sites='')}\n"
            f"{PACKAGING_INSTALL_CLIENT_SITES_LINES[relative].format(sites='')}\n",
            "utf-8",
        )
    (root / "EDITION").write_text("intl\n", encoding="utf-8")
    (root / "README.md").write_text("# 完整的 README\n", encoding="utf-8")
    (root / "readme").mkdir()
    (root / "readme" / "README.en.md").write_text("# English\n", encoding="utf-8")
    for language in TRANSLATED_README_LANGUAGES:
        (root / "readme" / f"README.{language}.md").write_text(
            "# translated\n", "utf-8"
        )
    (root / "readme" / "README.zh-CN-CNB.md").write_text("# CNB 的 README\n", "utf-8")
    (root / "hub" / "neutrino_hub" / "kept.py").write_text("", encoding="utf-8")
    return root


def test_the_repository_is_the_edition_its_root_file_names():
    """The GitHub repository holds every listed path; the mainland tree
    none of them."""
    edition = (REPO_ROOT / "EDITION").read_text(encoding="utf-8").strip()

    check_tree(REPO_ROOT, edition)


def test_the_mainland_tree_holds_none_of_the_listed_paths(tmp_path):
    root = intl_tree(tmp_path)

    make_cn_tree(root)

    assert [p for p in PACKAGING_CN_LEFT_OUT_PATHS if (root / p).exists()] == []
    assert (root / "hub" / "neutrino_hub" / "kept.py").is_file()
    assert (root / "EDITION").read_text(encoding="utf-8") == "cn\n"
    check_tree(root, "cn")


def test_both_install_scripts_are_stamped_cn_with_the_cnb_site_and_every_client_site(
    tmp_path,
):
    """CNB serves the mainland tree's scripts, so they take a hub or an agent
    from the cn site alone, and a client from every site."""
    root = intl_tree(tmp_path)

    make_cn_tree(root)

    for relative, line in PACKAGING_INSTALL_EDITION_LINES.items():
        text = (root / relative).read_text(encoding="utf-8")
        lines = text.splitlines()
        assert line.format(edition="cn") in lines
        assert line.format(edition="intl") not in lines
        sites = install_script_stamp.sites_text(relative, PACKAGING_RELEASE_SITES["cn"])
        assert PACKAGING_INSTALL_SITES_LINES[relative].format(sites=sites) in lines
        assert "https://cnb.cool/" in sites
        assert "https://github.com/" not in sites
        every = install_script_stamp.sites_text(
            relative, PACKAGING_CLIENT_RELEASE_SITES
        )
        assert PACKAGING_INSTALL_CLIENT_SITES_LINES[relative].format(sites=every) in (
            lines
        )
        assert every.index("https://github.com/") < every.index("https://cnb.cool/")


def test_the_mainland_readme_is_the_cnb_one_and_the_only_one(tmp_path):
    root = intl_tree(tmp_path)

    make_cn_tree(root)

    assert (root / "README.md").read_text(encoding="utf-8") == "# CNB 的 README\n"
    assert not (root / "readme").exists()
    assert sorted(p.name for p in root.glob("README*")) == ["README.md"]


def test_a_tree_without_the_cnb_readme_stops_the_mainland_tree(tmp_path):
    root = intl_tree(tmp_path)
    (root / "readme" / "README.zh-CN-CNB.md").unlink()

    with pytest.raises(SystemExit, match="holds no readme/README.zh-CN-CNB.md"):
        make_cn_tree(root)


def test_the_cnb_readme_tells_a_mainland_tree_from_a_full_one(tmp_path):
    root = intl_tree(tmp_path)
    make_cn_tree(root)
    (root / "readme").mkdir()
    (root / "readme" / "README.zh-CN-CNB.md").write_text("# back\n", "utf-8")

    with pytest.raises(SystemExit, match="a cn tree holds readme/README.zh-CN-CNB.md"):
        check_tree(root, "cn")


def test_an_intl_tree_lacking_the_cnb_readme_is_refused(tmp_path):
    root = intl_tree(tmp_path)
    (root / "readme" / "README.zh-CN-CNB.md").unlink()

    with pytest.raises(
        SystemExit, match="an intl tree lacks readme/README.zh-CN-CNB.md"
    ):
        check_tree(root, "intl")


def test_a_cn_tree_holding_a_left_out_path_is_refused_by_name(tmp_path):
    root = intl_tree(tmp_path)
    make_cn_tree(root)
    (root / "hub/neutrino_hub/modules/xray").mkdir()

    with pytest.raises(SystemExit, match="hub/neutrino_hub/modules/xray"):
        check_tree(root, "cn")


def test_an_intl_tree_lacking_a_left_out_path_is_refused_by_name(tmp_path):
    root = intl_tree(tmp_path)
    (root / "hub/neutrino_hub/web/routers/hub/proxy_node.py").unlink()

    with pytest.raises(SystemExit, match="proxy_node.py"):
        check_tree(root, "intl")


def test_a_tree_whose_edition_file_says_otherwise_is_refused(tmp_path):
    root = intl_tree(tmp_path)

    with pytest.raises(SystemExit, match="EDITION names intl, not cn"):
        check_tree(root, "cn")


def test_a_script_with_no_line_to_stamp_stops_the_tree(tmp_path):
    root = intl_tree(tmp_path)
    (root / "packaging/install/install.sh").write_text("# no edition\n", "utf-8")

    with pytest.raises(SystemExit, match="install.sh holds no line"):
        make_cn_tree(root)


def test_the_cn_archive_carries_no_upstream_source_of_a_left_out_feature():
    kept = [
        name
        for name, _, _ in build_sources.SOURCE_ARCHIVES
        if not name.startswith(build_sources.CN_LEFT_OUT_SOURCES)
    ]

    assert not any("xray" in name for name in kept)
    assert any(name.startswith("netbird-") for name in kept)
    assert any(name.startswith("easytier-") for name in kept)
    assert any(name.startswith("rustdesk-") for name in kept)


def test_both_archives_carry_the_source_of_the_pinned_cc_switch():
    """The client's packages carry cc-switch-headless, and both sites hold
    them."""
    from shared.constants import (
        PACKAGING_CC_SWITCH_SOURCE_SHA256,
        PACKAGING_CC_SWITCH_UPSTREAM_VERSION,
    )

    name = f"cc-switch-{PACKAGING_CC_SWITCH_UPSTREAM_VERSION}-source.tar.gz"
    ((url, digest),) = [
        (url, digest)
        for found, url, digest in build_sources.SOURCE_ARCHIVES
        if found == name
    ]

    assert not name.startswith(build_sources.CN_LEFT_OUT_SOURCES)
    assert url.startswith("https://github.com/farion1231/cc-switch/")
    assert url.endswith(f"/v{PACKAGING_CC_SWITCH_UPSTREAM_VERSION}.tar.gz")
    assert digest == PACKAGING_CC_SWITCH_SOURCE_SHA256


def test_both_archives_carry_the_source_of_the_pinned_frp():
    """Every hub package carries frpc in both editions."""
    from neutrino_hub.modules.frp.constants import FRP_VERSION

    name = f"frp-{FRP_VERSION}-source.tar.gz"
    (url,) = [url for found, url, _ in build_sources.SOURCE_ARCHIVES if found == name]

    assert not name.startswith(build_sources.CN_LEFT_OUT_SOURCES)
    assert url == (
        f"https://github.com/fatedier/frp/archive/refs/tags/v{FRP_VERSION}.tar.gz"
    )


def test_the_removal_scripts_stop_only_units_this_tree_carries():
    """The removal scripts' list comes from the code, so in the mainland
    tree it names no unit of the proxy."""
    import re

    import venv_tree
    from neutrino_hub.utils.constants import UTILS_DATA_DIR

    lines = venv_tree.stop_hub_lines()
    named = re.search(r"for unit in ([^;]+); do", lines).group(1).split()
    templates = {path.name for path in (UTILS_DATA_DIR / "services").iterdir()}

    assert named and all(f"{unit}.service" in templates for unit in named), named
