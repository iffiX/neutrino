"""The tree each Linux package lays down, with the compiled parts faked.

Compiling the client and fetching a viewer need a build container; what they
produce is stood in for here, so what is asserted is the shape around them —
where the compiled client goes, what the desktop gets, the absence of a root
helper and of a polkit action, the overlay daemons' units and what the
maintainer scripts do with them, what the scripts do to a running resident
and to a person's own configuration, and what the package still asks the
machine for.
"""

import os
import subprocess

import pytest

from shared import icons
import build_deb
import build_pkg
import build_rpm
import constants as packaging_constants
import netbird_payload
import payload

from neutrino_client.constants import (
    CLIENT_DAEMON_VERB,
    CLIENT_INSTALL_PREFIX_LINUX,
    CLIENT_TRAY_FACES,
)
from neutrino_client.platforms.linux import CONFIG_DIR_NAME

# The client daemon's unit, as every Linux package installs it.
CLIENT_DAEMON_SERVICE_LINUX = "neutrino_client_daemon.service"
# The first layout in a process draws the icons the rest reuse.
pytestmark = pytest.mark.xdist_group("client_linux_packages")


@pytest.fixture
def carried(monkeypatch, tmp_path):
    """Compiled programs and staged binaries, without compiling or fetching.

    Returns:
        What each build asked to be compiled: ``(build, architecture,
        version)`` per call.
    """
    compiled = []

    def compile_linux(build, architecture, package_version):
        compiled.append((build, architecture, package_version))
        client = tmp_path / "compiled" / "entry.dist"
        (client / "gi").mkdir(parents=True, exist_ok=True)
        (client / "nclient").write_text("")
        (client / "libpython3.13.so.1.0").write_text("")
        package = payload.stage_client_tree(
            tmp_path / "compiled" / "tree", package_version
        )
        return {"client": client, "package": package}

    def stage_binaries(tree, architecture):
        prefix = tree / str(payload.INSTALL_PREFIX).lstrip("/")
        (prefix / "bin").mkdir(parents=True, exist_ok=True)
        (prefix / "bin" / "cc-switch-headless").write_text("")
        (prefix / "rustdesk" / "lib").mkdir(parents=True, exist_ok=True)
        (prefix / "rustdesk" / "rustdesk").write_text("")

    for module in (build_deb, build_rpm, build_pkg):
        monkeypatch.setattr(module.payload, "compile_linux", compile_linux)
        monkeypatch.setattr(module.bundled, "stage_linux_binaries", stage_binaries)
    return compiled


@pytest.fixture
def deb(tmp_path, carried):
    """One laid-out .deb tree."""
    build_deb._lay_out(tmp_path, "9.9.9", "amd64", "somebody")
    return tmp_path


@pytest.fixture
def rpm(tmp_path, carried):
    """One laid-out .rpm tree."""
    build_rpm._lay_out(tmp_path, "9.9.9", "x86_64")
    return tmp_path


@pytest.fixture
def spec():
    """The spec the .rpm build writes, with the staged tree stood in for."""
    return build_rpm.SPEC.format(
        name="neutrino-client",
        version="9.9.9",
        architecture="x86_64",
        requires="",
        packager="somebody",
        staged="/staged",
        prefix=payload.INSTALL_PREFIX,
        desktop="neutrino_client",
        stop=payload.STOP_RESIDENTS,
        retire=payload.RETIRE_EARLIER_CLIENT,
        **build_rpm.overlay_spec_values(),
    )


def test_the_deb_puts_the_compiled_client_under_its_prefix(deb):
    """The binary, what it loads, and the package's own data beside where a
    compiled module's __file__ points."""
    prefix = deb / "opt/neutrino/client"

    assert (prefix / "nclient").is_file()
    assert (prefix / "libpython3.13.so.1.0").is_file()
    assert (prefix / "gi").is_dir()
    assert (prefix / "neutrino_client/data/gui/index.html").is_file()
    assert not (prefix / "python").exists()
    assert not list(prefix.rglob("*.py"))


def test_the_deb_entry_point_is_a_link_to_the_binary(deb):
    """Never the machine's own Python, and no wrapper script to run one."""
    launcher = deb / "usr/bin/nclient"

    assert launcher.is_symlink()
    assert os.readlink(launcher) == "/opt/neutrino/client/nclient"


def test_the_deb_compiles_for_the_machine_and_version_it_is_for(deb, carried):
    assert [(architecture, version) for _build, architecture, version in carried] == [
        ("amd64", "9.9.9")
    ]


def test_the_deb_registers_the_daemons_and_no_unit_of_the_clients(deb):
    """The client is a person's application; its overlay daemons are services."""
    units = sorted(path.name for path in (deb / "usr/lib/systemd/system").iterdir())

    assert units == list(payload.OVERLAY_UNITS)
    assert CLIENT_DAEMON_SERVICE_LINUX in units
    assert not (deb / "lib/systemd/system").exists()


def test_the_units_run_the_carried_daemons_where_the_runtime_looks(deb):
    unit_dir = deb / "usr/lib/systemd/system"
    easytier = (unit_dir / CLIENT_DAEMON_SERVICE_LINUX).read_text()
    prefix = CLIENT_INSTALL_PREFIX_LINUX

    assert (f"ExecStart={prefix}/nclient {CLIENT_DAEMON_VERB}\n") in easytier


def test_the_easytier_unit_runs_the_daemon_always_and_never_the_core(deb):
    """The daemon decides when the core runs; the unit only keeps it up."""
    easytier = (
        deb / "usr/lib/systemd/system" / CLIENT_DAEMON_SERVICE_LINUX
    ).read_text()

    assert "Restart=always\n" in easytier
    assert "Condition" not in easytier
    assert "easytier-core" not in easytier
    assert "WantedBy=multi-user.target\n" in easytier


def test_the_deb_enables_the_daemons_and_stops_them_on_remove(deb):
    postinst = (deb / "DEBIAN/postinst").read_text()
    prerm = (deb / "DEBIAN/prerm").read_text()
    on_remove = prerm.split('if [ "$1" = remove ]; then')[1]

    assert "systemctl daemon-reload" in postinst
    assert "systemctl enable neutrino_client_daemon.service " in postinst
    assert "systemctl disable --now neutrino_client_netbird.service " in postinst
    assert "systemctl enable neutrino_client_netbird" not in postinst
    assert 'systemctl restart "$unit"' in postinst
    assert "[ -d /run/systemd/system ]" in postinst
    assert "systemctl disable --now" in on_remove


def run_retire(tmp_path, *, has_systemd=True) -> list:
    """Run the upgrade's retire step under a root of its own.

    Args:
        tmp_path: The directory standing in for the filesystem root, with
            what a 0.7.5 client left laid down in it.
        has_systemd: Whether the machine runs systemd.

    Returns:
        Each ``systemctl`` call, its arguments in one string.
    """
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    calls = tmp_path / "calls"
    (bin_dir / "systemctl").write_text(f'#!/bin/sh\necho "$*" >> "{calls}"\n')
    (bin_dir / "systemctl").chmod(0o755)
    for path in (
        packaging_constants.PACKAGING_EARLIER_SOCKET_LINUX,
        packaging_constants.PACKAGING_EARLIER_POLKIT_ACTION_LINUX,
        packaging_constants.PACKAGING_EARLIER_MOUNT_HELPER_DIR_LINUX + "/mount_helper",
        "/opt/neutrino/client/nclient",
        "/usr/share/polkit-1/actions/other.policy",
        packaging_constants.PACKAGING_EARLIER_NETBIRD_SOCKET_LINUX,
        "/run/neutrino/client/netbird/netbird.sock",
    ):
        (tmp_path / path.lstrip("/")).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path.lstrip("/")).write_text("")
    if has_systemd:
        (tmp_path / "run/systemd/system").mkdir(parents=True)
    script = payload.RETIRE_EARLIER_CLIENT + "retire_earlier_client\n"
    for root in ("/run/", "/usr/share/", "/opt/"):
        script = script.replace(f" {root}", f" {tmp_path}{root}")
    subprocess.run(
        ["sh", "-ec", script], env={"PATH": f"{bin_dir}:/usr/bin:/bin"}, check=True
    )
    return calls.read_text().splitlines() if calls.exists() else []


def test_the_retire_step_takes_what_a_0_7_5_client_registered(tmp_path):
    calls = run_retire(tmp_path)

    assert calls == ["disable --now neutrino_client_easytier.service"]
    assert not (tmp_path / "run/neutrino/client/easytier.sock").exists()
    assert not (tmp_path / "opt/neutrino/client/libexec").exists()
    assert sorted(
        path.name for path in (tmp_path / "usr/share/polkit-1/actions").iterdir()
    ) == ["other.policy"]
    assert (tmp_path / "opt/neutrino/client/nclient").is_file()
    assert sorted(
        path.name for path in (tmp_path / "run/neutrino/client").rglob("*.sock")
    ) == ["netbird.sock"]
    assert (tmp_path / "run/neutrino/client/netbird/netbird.sock").is_file()


def test_the_retire_step_asks_systemd_only_where_it_runs(tmp_path):
    assert run_retire(tmp_path, has_systemd=False) == []
    assert not (tmp_path / "opt/neutrino/client/libexec").exists()


def test_the_deb_retires_a_0_7_5_client_before_an_upgrade_unpacks(deb):
    """The unit is disabled while its file is there, so in the preinst."""
    preinst = deb / "DEBIAN/preinst"
    script = preinst.read_text()

    assert preinst.stat().st_mode & 0o777 == 0o755
    assert payload.RETIRE_EARLIER_CLIENT in script
    assert 'if [ "$1" = upgrade ]; then\n    retire_earlier_client\nfi\n' in script
    assert "retire_earlier_client" not in (deb / "DEBIAN/postinst").read_text()


def test_the_rpm_retires_a_0_7_5_client_before_an_upgrade_unpacks(spec):
    before_upgrade = spec.split("%pre\n")[1].split("%post\n")[0]

    assert payload.RETIRE_EARLIER_CLIENT in before_upgrade
    assert (
        'if [ "$1" -ge 2 ]; then\n    stop_residents\n    retire_earlier_client\nfi\n'
        in before_upgrade
    )
    assert "retire_earlier_client" not in spec.split("%post\n")[1]


def test_the_arch_install_script_retires_a_0_7_5_client_before_an_upgrade():
    script = build_pkg.install_script()

    assert payload.RETIRE_EARLIER_CLIENT in script
    before_upgrade = script.split("pre_upgrade() {")[1].split("\n}\n")[0]
    assert before_upgrade == "\n    stop_residents\n    retire_earlier_client"
    assert script.count("    retire_earlier_client\n") == 1


def test_the_new_daemon_is_enabled_and_started_after_the_files_land(deb, spec):
    """The retire step runs before the files change and the start after."""
    unit = CLIENT_DAEMON_SERVICE_LINUX
    for start in (
        (deb / "DEBIAN/postinst").read_text(),
        spec.split("%post\n")[1].split("%preun\n")[0],
        build_pkg.install_script().split("post_upgrade() {")[1].split("\n}\n")[0],
    ):
        assert f"systemctl enable {unit} " in start
        assert f"for unit in {unit}; do" in start
        assert 'systemctl restart "$unit"' in start
        assert "neutrino_client_easytier" not in start


def test_a_purge_takes_the_daemons_configuration(deb):
    postrm = (deb / "DEBIAN/postrm").read_text()
    on_purge = postrm.split('if [ "$1" = purge ]; then')[1]

    assert "rm -rf /var/lib/neutrino/client" in on_purge


def test_the_deb_carries_no_root_helper_and_no_polkit_action(deb):
    """A mount and EasyTier are asked of the client daemon."""
    assert not (deb / "usr/share/polkit-1").exists()
    assert not (deb / "opt/neutrino/client/libexec").exists()


def test_the_deb_lays_down_the_launcher_and_no_autostart(deb):
    launcher = deb / "usr/share/applications/neutrino_client.desktop"
    autostart = deb / "etc/xdg/autostart/neutrino_client.desktop"

    assert "Exec=nclient gui %u\n" in launcher.read_text()
    assert "MimeType=x-scheme-handler/neutrino;\n" in launcher.read_text()
    assert not autostart.exists()
    assert launcher.stat().st_mode & 0o777 == 0o644


def test_the_deb_carries_every_icon_size_under_the_installed_name(deb):
    for edge in (16, 32, 48, 64, 128, 256):
        icon = deb / f"usr/share/icons/hicolor/{edge}x{edge}/apps/neutrino_client.png"
        assert icon.read_bytes() == icons.png(edge)


def test_the_deb_carries_each_tray_face_under_the_name_the_tray_shows(deb):
    for face in CLIENT_TRAY_FACES:
        for edge in (16, 22, 24, 32, 48):
            icon = (
                deb
                / f"usr/share/icons/hicolor/{edge}x{edge}/apps/neutrino_client_{face}.png"
            )
            assert icon.read_bytes() == icons.png(edge, face=face)


def test_the_rpm_spec_lists_the_tray_faces(spec):
    assert "/usr/share/icons/hicolor/*/apps/neutrino_client_*.png\n" in spec


def test_the_deb_carries_the_binaries_the_client_drives(deb):
    assert (deb / "opt/neutrino/client/bin/cc-switch-headless").is_file()
    assert (deb / "opt/neutrino/client/rustdesk/rustdesk").is_file()


def test_the_deb_carries_the_licences_of_everything_in_it(deb):
    carried = deb / "usr/share/doc/neutrino-client/licenses"

    assert sorted(path.name for path in carried.iterdir()) == sorted(
        list(netbird_payload.CARRIED_LICENSES)
        + [
            "cc_switch.txt",
            "easytier.txt",
            "go_notices.txt",
            "gobject_introspection.txt",
            "meslolgs_nf.txt",
            "rustdesk.txt",
            "tailscale.txt",
            "xterm.txt",
        ]
    )


def test_the_deb_depends_on_every_features_stack_and_no_python(deb):
    """Everything a feature runs on is a dependency, the mount tool and the
    tray indicator included, so a package that installed is a client whose
    every feature works; nothing is merely recommended."""
    control = (deb / "DEBIAN/control").read_text()
    depends = next(line for line in control.splitlines() if line.startswith("Depends:"))

    assert "Architecture: amd64" in control
    assert "gir1.2-webkit2-4.1 | gir1.2-webkit2-4.0" in depends
    assert "libwebkit2gtk-4.1-0 | libwebkit2gtk-4.0-37" in depends
    assert "pkexec | policykit-1" in depends
    assert "polkitd" not in depends
    assert "libgtk-3-0t64 | libgtk-3-0" in depends
    assert "gir1.2-ayatanaappindicator3-0.1" in depends
    assert "cifs-utils" in depends
    assert "gstreamer1.0-pipewire" in depends
    assert "Recommends:" not in control
    assert "python3" not in control.split("Description:")[0]


def test_the_deb_has_nothing_to_prune(deb):
    """No interpreter writes bytecode under the prefix any more, so what
    dpkg tracks is all there is."""
    postinst = (deb / "DEBIAN/postinst").read_text()

    assert "prune_untracked" not in postinst
    assert not hasattr(payload, "PRUNE_UNTRACKED")


def test_the_deb_asks_every_resident_to_quit_before_it_takes_their_files(deb):
    """A resident releases its services itself; the signal is the ask."""
    prerm = deb / "DEBIAN/prerm"
    script = prerm.read_text()

    assert prerm.stat().st_mode & 0o777 == 0o755
    assert "upgrade|remove|deconfigure" in script
    assert "command -v pkill" in script
    assert "command -v pgrep" in script
    assert 'pkill -TERM -f "$resident"' in script
    # Anchored to the whole command line: a shell running a command that
    # names the binary (an ssh session doing the install) is not a resident,
    # and the binary answers to its bare name, the link and the prefix path.
    assert "resident='(^|/)nclient gui( --hidden)?$'" in script
    assert 'while [ "$waited" -lt 10 ]' in script
    assert 'pgrep -f "$resident"' in script
    assert 'echo "a Neutrino Client did not quit in 10 s; ending it" >&2' in script
    assert 'pkill -KILL -f "$resident"' in script


def test_the_deb_keeps_every_persons_own_directory_on_remove_and_takes_it_on_purge(
    deb,
):
    """A remove keeps the binding and the preferences; only a purge wipes them."""
    postrm = (deb / "DEBIAN/postrm").read_text()
    kept, wiped = postrm.split('if [ "$1" = purge ]; then', 1)

    assert '[ "$1" = remove ] || [ "$1" = purge ]' in kept
    assert (
        "wipe_personal_state\n"
        not in kept.split("wipe_personal_state() {", 1)[1].split("\n}\n", 1)[1]
    )
    assert "wipe_personal_state" in wiped
    assert "getent passwd" in postrm
    assert '[ "$uid" -ge 1000 ]' in postrm
    assert f"rm -rf .config/{CONFIG_DIR_NAME}\n" in postrm


def run_wipe(tmp_path, accounts, *, has_runuser=True) -> list:
    """Run the purge's wipe with ``getent`` and ``runuser`` faked.

    Args:
        tmp_path: Where the fakes go.
        accounts: ``(name, uid, home)`` for each line ``getent passwd`` prints.
        has_runuser: Whether the machine has ``runuser``.

    Returns:
        The account of each ``runuser`` call, in order.
    """
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    asked = tmp_path / "asked"
    lines = "".join(
        f"{name}:x:{uid}:{uid}::{home}:/bin/sh\n" for name, uid, home in accounts
    )
    fakes = {"getent": f"cat <<'END'\n{lines}END\n"}
    if has_runuser:
        fakes["runuser"] = f'echo "$2" >> "{asked}"\nshift 3\nexec "$@"\n'
    for name, body in fakes.items():
        (bin_dir / name).write_text(f"#!/bin/sh\n{body}")
        (bin_dir / name).chmod(0o755)
    script = payload.WIPE_PERSONAL_STATE.replace(
        '"/run/user/', f'"{tmp_path}/run/user/'
    )
    assert "/run/user/" not in script.replace(f"{tmp_path}/run/user/", "")
    subprocess.run(
        ["sh", "-ec", script + "wipe_personal_state\n"],
        env={"PATH": f"{bin_dir}:/usr/bin:/bin"},
        check=True,
    )
    return asked.read_text().split() if asked.exists() else []


def client_directory(home):
    """A person's client directory with a binding in it, under a home."""
    directory = home / ".config" / CONFIG_DIR_NAME
    directory.mkdir(parents=True)
    (directory / "bindings.json").write_text("{}")
    return directory


def test_the_wipe_removes_each_persons_directory_as_that_person(tmp_path):
    ann, root, daemon = tmp_path / "ann", tmp_path / "root", tmp_path / "daemon"
    for home in (ann, root, daemon):
        client_directory(home)
    (ann / ".config" / "other").write_text("kept")
    (root / ".config" / "neutrino" / "hub").mkdir()
    socket_file = tmp_path / "run/user/1000/neutrino/client.sock"
    socket_file.parent.mkdir(parents=True)
    socket_file.write_text("")

    asked = run_wipe(
        tmp_path, [("daemon", 1, daemon), ("ann", 1000, ann), ("root", 0, root)]
    )

    assert not socket_file.exists()

    assert asked == ["ann", "root"]
    assert sorted(path.name for path in (ann / ".config").iterdir()) == ["other"]
    assert not (root / ".config" / CONFIG_DIR_NAME).exists()
    assert (root / ".config" / "neutrino" / "hub").is_dir()
    assert (daemon / ".config" / CONFIG_DIR_NAME / "bindings.json").is_file()


def test_the_wipe_removes_nothing_as_root():
    """Every removal is inside the command ``runuser`` runs as the person."""
    before, as_the_person = payload.WIPE_PERSONAL_STATE.split("runuser", 1)

    assert "rm" not in before
    assert "rm" not in as_the_person.split("' sh ", 1)[1]


@pytest.mark.parametrize("linked", [".config", ".config/neutrino"])
def test_the_wipe_follows_no_link_out_of_a_home(tmp_path, linked):
    home = tmp_path / "ann"
    elsewhere = tmp_path / "elsewhere"
    kept = client_directory(elsewhere) / "bindings.json"
    home.mkdir()
    if linked == ".config":
        (home / ".config").symlink_to(elsewhere / ".config")
    else:
        (home / ".config").mkdir()
        (home / ".config" / "neutrino").symlink_to(elsewhere / ".config" / "neutrino")

    run_wipe(tmp_path, [("ann", 1000, home)])

    assert kept.is_file()
    assert (home / linked).is_symlink()


def test_the_wipe_removes_a_linked_client_directory_and_keeps_its_target(tmp_path):
    home = tmp_path / "ann"
    target = tmp_path / "elsewhere"
    target.mkdir()
    (target / "kept").write_text("")
    (home / ".config" / "neutrino").mkdir(parents=True)
    (home / ".config" / CONFIG_DIR_NAME).symlink_to(target)

    run_wipe(tmp_path, [("ann", 1000, home)])

    assert not (home / ".config" / "neutrino").exists()
    assert (target / "kept").is_file()


def test_a_machine_with_no_runuser_keeps_every_directory(tmp_path):
    home = tmp_path / "ann"
    kept = client_directory(home) / "bindings.json"

    assert run_wipe(tmp_path, [("ann", 1000, home)], has_runuser=False) == []
    assert kept.is_file()


def test_the_rpm_lays_the_same_payload_under_the_same_prefix(rpm):
    prefix = rpm / "opt/neutrino/client"

    assert (prefix / "nclient").is_file()
    assert (prefix / "neutrino_client/data/gui/index.html").is_file()
    assert os.readlink(rpm / "usr/bin/nclient") == "/opt/neutrino/client/nclient"
    assert not (rpm / "opt/neutrino/client/libexec").exists()
    assert not (rpm / "usr/share/polkit-1").exists()
    assert not (rpm / "etc/xdg/autostart/neutrino_client.desktop").exists()


def test_the_rpm_registers_the_daemons_too(rpm, spec):
    files = spec.split("%files")[1].split("%pre")[0]
    after_install = spec.split("%post\n")[1].split("%preun\n")[0]
    before_erase = spec.split("%preun\n")[1].split("%postun\n")[0]

    assert (rpm / "usr/lib/systemd/system" / CLIENT_DAEMON_SERVICE_LINUX).is_file()
    assert f"/usr/lib/systemd/system/{CLIENT_DAEMON_SERVICE_LINUX}" in files
    assert "polkit-1" not in files
    assert "systemctl enable" in after_install
    assert "    systemctl disable --now" in before_erase
    for name in payload.CONFLICTS:
        assert f"Conflicts:      {name}" in spec


def test_the_rpm_names_the_rhel_family_libraries(rpm):
    """Either WebKit2 ABI, as one rich dependency: Fedora has the 4.1
    package, RHEL 9 the 4.0 one."""
    assert "(webkit2gtk4.1 or webkit2gtk3)" in build_rpm.RUNTIME_REQUIRES
    assert "polkit" in build_rpm.RUNTIME_REQUIRES
    assert "libayatana-appindicator-gtk3" in build_rpm.RUNTIME_REQUIRES
    assert "cifs-utils" in build_rpm.RUNTIME_REQUIRES
    assert "pipewire-gstreamer" in build_rpm.RUNTIME_REQUIRES
    assert not [name for name in build_rpm.RUNTIME_REQUIRES if "python" in name]
    assert "Recommends:" not in build_rpm.SPEC


def test_the_rpm_asks_every_resident_to_quit_before_it_takes_their_files(spec):
    """The upgrade side is %pre, before the new files land; erasing is %preun."""
    before_upgrade = spec.split("%pre\n")[1].split("%post\n")[0]
    before_erase = spec.split("%preun\n")[1].split("%postun\n")[0]

    assert "stop_residents() {" in before_upgrade
    assert '[ "$1" -ge 2 ]' in before_upgrade
    assert "pkill -TERM -f" in before_upgrade
    assert "stop_residents() {" in before_erase
    assert '[ "$1" = 0 ]' in before_erase
    assert "    stop_residents\n" in before_erase


def test_the_rpm_keeps_every_persons_own_directory_on_erase(spec):
    """An rpm erase is a remove; the person's own directory stays."""
    after_erase = spec.split("%postun\n")[1]

    assert "wipe_personal_state" not in after_erase
    assert "rm -rf" in after_erase


def test_the_rpm_files_list_names_everything_the_package_lays_down(spec):
    files = spec.split("%files")[1].split("%pre")[0]

    assert "/opt/neutrino/client" in files
    assert "/usr/bin/nclient" in files
    assert "libexec" not in files
    assert "/usr/share/applications/neutrino_client.desktop" in files
    assert "/etc/xdg/autostart/neutrino_client.desktop" not in files
    assert "polkit-1" not in files
    assert "/usr/share/doc/neutrino-client" in files


def test_the_rpm_asks_the_machine_for_nothing_the_package_carries_itself(spec):
    """rpm's scan reads the compiled binary's NEEDED, and the interpreter's
    library it finds there travels in the package."""
    assert "%global __requires_exclude ^libpython3\\.13\\.so" in spec


# --- the Arch package ---


@pytest.fixture
def arch_tree(tmp_path, carried):
    """One laid-out Arch package tree."""
    build_pkg._lay_out(tmp_path, "9.9.9", "x86_64")
    return tmp_path


def test_the_arch_package_lays_the_same_payload_under_the_same_prefix(arch_tree):
    prefix = arch_tree / "opt/neutrino/client"

    assert (prefix / "nclient").is_file()
    assert (arch_tree / "usr/bin/nclient").is_symlink()
    assert not (arch_tree / "opt/neutrino/client/libexec").exists()
    assert not (arch_tree / "usr/share/polkit-1").exists()
    assert (arch_tree / "usr/share/applications").is_dir()
    assert (
        arch_tree / "usr/lib/systemd/system" / CLIENT_DAEMON_SERVICE_LINUX
    ).is_file()
    assert not (arch_tree / "lib").exists()


def test_the_pkgbuild_names_the_arch_family_libraries(tmp_path):
    text = build_pkg.pkgbuild(tmp_path, "9.9.9", architecture="x86_64")

    for name in (
        "webkit2gtk-4.1",
        "gtk3",
        "polkit",
        "libayatana-appindicator",
        "cifs-utils",
        "xdotool",
        "gst-plugin-pipewire",
    ):
        assert f"'{name}'" in text
    assert "python" not in text.split("depends=")[1].split("\n")[0]


def test_the_pkgbuild_conflicts_with_the_packages_of_the_same_daemons(tmp_path):
    text = build_pkg.pkgbuild(tmp_path, "9.9.9", architecture="x86_64")

    assert "conflicts=('netbird')\n" in text


@pytest.mark.parametrize("machine", ["arm64", "aarch64"])
def test_no_client_arch_package_is_published_for_arm(machine):
    with pytest.raises(SystemExit, match="no Arch package"):
        build_pkg._architecture(machine)


def test_the_arch_install_script_asks_every_resident_to_quit_first():
    script = build_pkg.install_script()

    assert payload.STOP_RESIDENTS in script
    for hook in ("pre_upgrade", "pre_remove"):
        assert "stop_residents" in script.split(f"{hook}() {{")[1].split("}")[0]


def test_the_arch_install_script_registers_the_daemons_and_stops_them_on_removal():
    script = build_pkg.install_script()
    unit = CLIENT_DAEMON_SERVICE_LINUX

    for hook in ("post_install", "post_upgrade"):
        start = script.split(f"{hook}() {{")[1].split("\n}\n")[0]
        assert "systemctl enable" in start
        assert unit in start
    removal = script.split("pre_remove() {")[1].split("\n}\n")[0]
    assert "systemctl disable --now" in removal
    assert "down" in removal


def test_the_arch_removal_keeps_every_persons_own_directory():
    script = build_pkg.install_script()

    assert "rm -rf /opt/neutrino/client\n" in script
    assert ".config/neutrino" not in script
    assert "rm -rf /opt/neutrino\n" not in script


def test_the_arch_install_script_runs_in_a_plain_shell(tmp_path):
    script = tmp_path / "hook"
    script.write_text(build_pkg.install_script())

    subprocess.run(["sh", "-n", str(script)], check=True)


def test_every_deb_script_and_rpm_scriptlet_runs_in_a_plain_shell(deb, spec, tmp_path):
    scripts = {
        name: (deb / "DEBIAN" / name).read_text()
        for name in ("preinst", "postinst", "prerm", "postrm")
    }
    sections = ("%pre\n", "%post\n", "%preun\n", "%postun\n")
    for section, following in zip(sections, sections[1:] + ("",)):
        body = spec.split(section, 1)[1]
        scripts[section.strip()] = body.split(following, 1)[0] if following else body

    for name, text in scripts.items():
        script = tmp_path / "script"
        script.write_text(text.replace("%%", "%"))
        checked = subprocess.run(["sh", "-n", str(script)], capture_output=True)
        assert checked.returncode == 0, (name, checked.stderr)


def test_the_rpm_build_allows_the_viewers_upstream_runpath_and_nothing_else():
    assert build_rpm.RPMBUILD_ENVIRONMENT == {"QA_RPATHS": "0x0002"}
