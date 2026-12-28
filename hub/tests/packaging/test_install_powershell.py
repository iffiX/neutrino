"""The one-command installer for Windows, run where PowerShell is.

``install.ps1`` is dot-sourced without its last line, the administrator
check and ``msiexec`` replaced by functions that record what they were
asked, and its downloads made for real from stand-in release sites on
127.0.0.1, so what is asserted is the package each machine takes, the site
and the release it comes from, the move to the next site on a stall, an
error or other bytes, the checksum that stops a wrong file, the one
sentence each refusal says, and the wait while another install holds the
Windows Installer. Skipped where ``pwsh`` is not on the path.
"""

import hashlib
import json
import os
import re
import shutil
import sys
import subprocess
from pathlib import Path

import pytest

from shared import install_script_stamp
from shared.constants import PACKAGING_RELEASE_SITES

from tests.packaging.conftest import SITE_TEST_RANGES, level_first_bytes

SCRIPT = Path(__file__).resolve().parents[3] / "packaging" / "install" / "install.ps1"
RELATIVE = "packaging/install/install.ps1"
LAST_LINE = "Install-Neutrino @args"
TAG = "v9.9.9"
# The edition of the tree the suite runs in. The mainland tree is written
# from the intl checkout, whose scripts hold the committed lines a build
# stamps, and from nothing else.
TREE_EDITION = (SCRIPT.parents[2] / "EDITION").read_text().strip()
from_intl_tree = pytest.mark.skipif(
    TREE_EDITION != "intl",
    reason="the mainland tree is written from the intl checkout",
)
MSI = "neutrino-hub-9.9.9-windows-amd64.msi"

PACKAGES = (
    MSI,
    "neutrino-agent-9.9.9-windows-amd64.msi",
    "neutrino-hub-9.9.9-windows-amd64-cn.msi",
    "neutrino-hub_9.9.9_amd64.deb",
    "install.ps1",
)

# Stand-ins defined after the script's own functions, so they win.
STAND_INS = """
$global:Asked = @()
$global:Exits = @(($env:FAKE_EXIT -split ',') | ForEach-Object { [int]$_ })
$global:Busy = [int]$env:FAKE_BUSY
function Test-NeutrinoAdministrator { return [bool]$env:FAKE_ADMIN }
function Test-NeutrinoInstallerBusy {
    if ($global:Busy -le 0) { return $false }
    $global:Busy -= 1
    return $true
}
function Get-NeutrinoInstalledProduct {
    $found = @()
    foreach ($product in $NeutrinoProducts) {
        if (($env:FAKE_PRODUCTS -split ',') -contains $product.Component) {
            $found += [pscustomobject]@{ Component = $product.Component; Name = $product.Name
                Text = $product.Text; Code = "{CODE-$($product.Component)}" }
        }
    }
    return $found
}
function Start-Process {
    param(
        [string]$FilePath, [switch]$Wait, [switch]$PassThru, [string]$Verb,
        [string[]]$ArgumentList
    )
    if ($Verb) {
        if ($env:FAKE_UAC_REFUSED) { throw 'The operation was canceled by the user.' }
        $global:Asked += "$Verb $FilePath"
        $global:Asked += $ArgumentList
        return
    }
    $global:Asked += "$FilePath $($ArgumentList -join ' ')"
    $code = $global:Exits[0]
    if ($global:Exits.Count -gt 1) { $global:Exits = $global:Exits[1..($global:Exits.Count - 1)] }
    return [pscustomobject]@{ ExitCode = $code }
}
"""

pwsh = shutil.which("pwsh")
pytestmark = pytest.mark.skipif(pwsh is None, reason="PowerShell is not installed")


def _write_sums(served):
    """SHA256SUMS over every file the release holds."""
    lines = []
    for path in sorted(served.iterdir()):
        if path.name in ("SHA256SUMS", "latest.json"):
            continue
        lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
    (served / "SHA256SUMS").write_text("\n".join(lines) + "\n")


def _publish(served, name, data):
    """One more file in the release, with SHA256SUMS written again."""
    (served / name).write_bytes(data)
    _write_sums(served)


def _sites_text(sites):
    """The release sites as the script spells them."""
    return ", ".join(
        (
            f"@{{ Files = '{site.files}'; Latest = '{site.latest}' }}"
            if hasattr(site, "files")
            else f"@{{ Files = '{site[0]}'; Latest = '{site[1]}' }}"
        )
        for site in sites
    )


@pytest.fixture
def run(tmp_path, release_sites):
    served = release_sites.served
    for name in PACKAGES:
        (served / name).write_bytes(name.encode())
    _write_sums(served)
    (served / "latest.json").write_text(json.dumps({"tag": TAG, "version": "9.9.9"}))
    first = release_sites()
    second = release_sites()

    def invoke(
        *arguments,
        architecture="AMD64",
        is_admin=True,
        exit_code=0,
        env=None,
        edition="intl",
        sites=None,
        client_sites=None,
        script=SCRIPT,
        busy=0,
        lock_wait_s=300,
        settings="",
    ):
        text = re.sub(
            r"^\$script:NeutrinoEdition = '[a-z]+'$",
            f"$script:NeutrinoEdition = '{edition}'" if edition else r"\g<0>",
            script.read_text(),
            count=1,
            flags=re.MULTILINE,
        )
        assert text.rstrip().endswith(LAST_LINE)
        functions = tmp_path / "functions.ps1"
        functions.write_text(text.rstrip()[: -len(LAST_LINE)])
        driver = tmp_path / "driver.ps1"
        given = " ".join(
            argument if argument.startswith("-") else f"'{argument}'"
            for argument in arguments
        )
        given_sites = (first, second) if sites is None else sites
        given_client = (first, second) if client_sites is None else client_sites
        driver.write_text(
            f". '{functions}'\n"
            + STAND_INS
            + f"$script:NeutrinoReleaseSites = @({_sites_text(given_sites)})\n"
            + "$script:NeutrinoClientReleaseSites = "
            + f"@({_sites_text(given_client)})\n"
            + "$script:NeutrinoLatestWaitSeconds = 1\n"
            + "$script:NeutrinoStallSeconds = 2\n"
            + "$script:NeutrinoTestSeconds = 2\n"
            + "$script:NeutrinoConnectSeconds = 2\n"
            + "$script:NeutrinoLinkTrySeconds = 1\n"
            + "$script:NeutrinoLinkWaitSeconds = 2\n"
            + "$script:NeutrinoParallelBelow = 0\n"
            + settings
            + f"$script:NeutrinoLockWaitSeconds = {lock_wait_s}\n"
            + "$outcome = 'ok'\n"
            + "$said = @()\n"
            + "$global:Said = @()\n"
            + f"try {{ Install-Neutrino {given} 6>&1 | ForEach-Object"
            + " { $global:Said += [string]$_ } }"
            + " catch { $outcome = $_.Exception.Message }\n"
            + "$said = $global:Said\n"
            + "@{ outcome = $outcome; asked = @($global:Asked);"
            + " said = @($said | ForEach-Object { [string]$_ }) }"
            + " | ConvertTo-Json -Compress\n"
        )
        environment = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(tmp_path),
            "FAKE_ADMIN": "1" if is_admin else "",
            "FAKE_EXIT": str(exit_code),
            "FAKE_BUSY": str(busy),
            "PROCESSOR_ARCHITECTURE": architecture,
            "ProgramFiles": str(tmp_path / "Program Files"),
            "ProgramData": str(tmp_path / "ProgramData"),
            **(env or {}),
        }
        result = subprocess.run(
            [pwsh, "-NoProfile", "-NonInteractive", "-File", str(driver)],
            capture_output=True,
            text=True,
            env=environment,
            stdin=subprocess.DEVNULL,
            timeout=120,
        )
        assert result.returncode == 0, result.stderr
        answer = json.loads(result.stdout.strip().splitlines()[-1])
        invoke.said = answer["said"]
        return answer["outcome"], answer["asked"]

    invoke.served = served
    invoke.first = first
    invoke.second = second
    invoke.dead = release_sites.dead
    invoke.dead_host = release_sites.dead_host
    return invoke


def _downloaded_from(run):
    """The sites the download step took the package from, in order."""
    return re.findall(
        r"^(?:\[\d+/\d+\] Downloading \S+ \([\d.]+ MB\) from|      Going on from) "
        r"([^,\s]+)",
        "\n".join(run.said),
        flags=re.MULTILINE,
    )


def _paths(run):
    return [path for site in (run.first, run.second) for path, _ in site.requests]


def test_the_hub_msi_comes_from_the_latest_release_and_installs_quietly(run):
    outcome, asked = run()

    assert outcome == "ok"
    assert asked[0].startswith("msiexec.exe /i ")
    assert asked[0].endswith(f'{MSI}" /qn /norestart')
    assert "/latest.json" in _paths(run)
    assert f"/download/{TAG}/SHA256SUMS" in _paths(run)
    assert f"/download/{TAG}/{MSI}" in _paths(run)


def test_a_pinned_version_and_another_component(run):
    outcome, _asked = run("agent", env={"NEUTRINO_VERSION": "v9.9.8"})

    assert outcome == "ok"
    assert "/download/v9.9.8/neutrino-agent-9.9.9-windows-amd64.msi" in _paths(run)
    assert "/latest.json" not in _paths(run)


def test_local_files_install_with_nothing_downloaded(run):
    outcome, asked = run(env={"NEUTRINO_ASSET_DIR": str(run.served)})

    assert outcome == "ok"
    assert len(asked) == 1
    assert str(run.served / MSI) in asked[0]
    assert _paths(run) == []


def test_local_files_need_no_release_site(run):
    outcome, _asked = run(sites=(), env={"NEUTRINO_ASSET_DIR": str(run.served)})

    assert outcome == "ok"


def test_a_download_prints_numbered_steps_and_what_the_test_measured(run):
    outcome, _asked = run(sites=(run.first,))

    assert outcome == "ok"
    host = re.escape(run.first.host)
    expected = [
        rf"\[1/6\] Finding the latest release \.+ v9\.9\.9 \({host}, \d+\.\d s\)",
        rf"\[2/6\] Reading SHA256SUMS \.+ {host}",
        r"\[3/6\] Testing the download sites \(2 s\)",
        rf"      {host} +\d+ KB/s|      {host} +[\d.]+ MB/s",
        rf"      Using {host}( \(fastest connection [\d.]+ [KM]B/s\))?",
        rf"\[4/6\] Downloading {re.escape(MSI)} \(0\.0 MB\) from {host}",
        r"      \[#{24}\] 100%  0\.0/0\.0 MB  .+  \d+ s",
        r"\[5/6\] Checking the file's SHA256 \.+ ok",
        rf"\[6/6\] Installing {re.escape(MSI)}",
        rf"Installed {re.escape(MSI)}",
    ]
    assert len(run.said) >= len(expected), run.said
    for pattern, line in zip(expected, run.said):
        assert re.fullmatch(pattern, line), (pattern, line)


def test_local_files_name_the_directory_they_came_from(run):
    outcome, _asked = run(env={"NEUTRINO_ASSET_DIR": str(run.served)})

    assert outcome == "ok"
    assert re.fullmatch(
        rf"\[1/3\] Finding the package in {re.escape(str(run.served))} \.+ "
        f"{re.escape(MSI)}",
        run.said[0],
    )
    assert re.fullmatch(r"\[2/3\] Checking the file's SHA256 \.+ ok", run.said[1])
    assert run.said[2] == f"[3/3] Installing {MSI}"


def test_a_local_package_that_does_not_match_its_checksum_is_never_installed(run):
    (run.served / MSI).write_bytes(b"tampered")

    outcome, asked = run(env={"NEUTRINO_ASSET_DIR": str(run.served)})

    assert outcome == (
        f"{MSI} does not match its SHA256SUMS line; nothing was installed."
    )
    assert not any(line.startswith("msiexec") for line in asked)


@pytest.mark.parametrize(
    "arguments, options, said",
    [
        (
            (),
            {"architecture": "ARM64"},
            "No Neutrino package is published for Windows on ARM64.",
        ),
        (("router",), {}, "Name hub, agent or client to install, not router."),
        (
            ("client",),
            {},
            "The release publishes no Neutrino client package for Windows on amd64.",
        ),
        ((), {"exit_code": 1603}, "msiexec exited 1603 installing "),
    ],
)
def test_a_refusal_is_one_sentence(run, arguments, options, said):
    outcome, asked = run(*arguments, **options)

    assert outcome.startswith(said)


def test_a_reboot_owed_is_still_an_install_and_is_said_in_one_line(run):
    outcome, _asked = run(exit_code=3010)

    assert outcome == "ok"
    assert f"Windows needs a restart to finish installing {MSI}." in run.said


def test_an_install_that_owes_no_restart_says_nothing_of_one(run):
    run()

    assert not any("restart" in line for line in run.said)


# --- the release sites ---


def test_a_checkout_names_no_site_and_stops_with_one_sentence(run):
    outcome, asked = run(sites=())

    assert outcome == (
        "This script names no release site; take it from a release, or set "
        "NEUTRINO_ASSET_DIR."
    )
    assert asked == []


def test_the_tree_s_script_names_the_sites_of_its_edition():
    """The GitHub checkout's script names none; the mainland tree's, which
    CNB serves, names the cn release site."""
    sites = (
        install_script_stamp.sites_text(RELATIVE, PACKAGING_RELEASE_SITES["cn"])
        if TREE_EDITION == "cn"
        else ""
    )

    assert f"\n$script:NeutrinoReleaseSites = @({sites})\n" in SCRIPT.read_text()


def test_the_fastest_site_serves_the_package(run):
    _publish(run.served, MSI, os.urandom(1536 * 1024))
    level_first_bytes(run.first, run.second)
    run.first.chunk_delay_s = 0.05

    outcome, _asked = run()

    assert outcome == "ok"
    assert run.first.downloads(MSI) == []
    assert run.second.downloads(MSI) == [""]
    assert _downloaded_from(run) == [run.second.host]


def test_a_site_s_speed_counts_its_wait_for_the_first_byte(run):
    """The test measures bytes over the whole time of each connection: the
    faster site's first byte comes 1 s late, the slower one's at once."""
    _publish(run.served, MSI, os.urandom(1536 * 1024))
    run.first.first_byte_delay_s = 1.0
    run.second.chunk_delay_s = 0.01

    outcome, _asked = run()

    assert outcome == "ok"
    assert run.first.downloads(MSI) == []
    assert run.second.downloads(MSI) == [""]
    assert _downloaded_from(run) == [run.second.host]


def test_the_test_takes_its_seconds_in_all_and_asks_no_probe(run):
    run.first.is_hanging = True

    outcome, _asked = run(env={"NEUTRINO_VERSION": TAG})

    assert outcome == "ok"
    tested = [asked for path, asked in run.first.requests if path.endswith("/" + MSI)]
    assert sorted(tested) == ["bytes=0-4194303", "bytes=4194304-8388607"]
    assert max(run.first.held) < 2 + 1.5
    assert not any(
        asked.startswith("bytes=0-1048575")
        for site in (run.first, run.second)
        for _path, asked in site.requests
    )
    assert f"      {run.first.host} no answer" in run.said


def test_a_site_whose_redirect_times_out_is_late_and_tried_after_the_others(run):
    """A 302 followed by a target that sends nothing is curl's exit 28, which
    the test reads as late whatever status came before it."""
    run.first.is_redirecting_to_hold = True

    outcome, _asked = run(env={"NEUTRINO_VERSION": TAG})

    assert outcome == "ok"
    assert f"      {run.first.host} no answer" in run.said
    assert "http_302" not in run.said
    assert _downloaded_from(run) == [run.second.host]


def test_a_stalled_download_resumes_on_the_next_site_where_it_stopped(run):
    _publish(run.served, MSI, os.urandom(3 * 1024 * 1024))
    run.first.stall_at = 2 * 1024 * 1024
    level_first_bytes(run.first, run.second)
    run.second.chunk_delay_s = 0.05

    outcome, asked = run(env={"NEUTRINO_VERSION": TAG})

    assert outcome == "ok"
    assert run.first.downloads(MSI) == [""]
    (resumed,) = run.second.downloads(MSI)
    assert int(re.fullmatch(r"bytes=(\d+)-", resumed).group(1)) >= 2 * 1024 * 1024
    assert _downloaded_from(run) == [run.first.host, run.second.host]
    assert asked[0].startswith("msiexec.exe /i ")


def test_a_site_serving_other_bytes_is_dropped_and_the_next_serves(run):
    _publish(run.served, MSI, os.urandom(1536 * 1024))
    run.first.is_wrong = True
    level_first_bytes(run.first, run.second)
    run.second.chunk_delay_s = 0.05

    outcome, _asked = run(env={"NEUTRINO_VERSION": TAG})

    assert outcome == "ok"
    assert run.first.downloads(MSI) == [""]
    assert run.second.downloads(MSI) == [""]
    assert _downloaded_from(run) == [run.first.host, run.second.host]


def test_no_site_serving_the_package_stops_naming_each_site_and_why(run):
    (run.served / MSI).unlink()

    outcome, asked = run(sites=(run.first, run.dead), env={"NEUTRINO_VERSION": TAG})

    assert outcome == (
        f"No release site served {MSI}: {run.first.host} (http_404), "
        f"{run.dead_host} (unreachable)."
    )
    assert asked == []


@pytest.mark.parametrize("fast_tag", ["v9.9.9", "v9.9.8"])
def test_the_latest_release_is_the_fastest_answer_that_names_a_tag(run, fast_tag):
    slow_tag = "v9.9.8" if fast_tag == "v9.9.9" else "v9.9.9"
    run.first.latest_text = json.dumps({"tag": slow_tag})
    run.first.latest_delay_s = 0.5
    run.second.latest_text = json.dumps({"tag": fast_tag})

    outcome, _asked = run()

    assert outcome == "ok"
    assert f"/download/{fast_tag}/SHA256SUMS" in _paths(run)
    assert not any(path.startswith(f"/download/{slow_tag}/") for path in _paths(run))


def test_no_site_naming_the_latest_release_stops_naming_each_site(run):
    (run.served / "latest.json").write_text('{"version": "9.9.9"}')

    outcome, asked = run(sites=(run.first, run.dead))

    assert outcome == (
        "No release site named the latest release: "
        f"{run.first.host} (no_tag), {run.dead_host} (unreachable)."
    )
    assert asked == []


# --- the edition ---


def test_the_script_names_the_edition_of_its_tree():
    edition = (SCRIPT.parents[2] / "EDITION").read_text().strip()

    assert f"\n$script:NeutrinoEdition = '{edition}'\n" in SCRIPT.read_text()


def test_a_cn_script_takes_the_cn_msi_of_the_same_release(run):
    outcome, asked = run(edition="cn")

    assert outcome == "ok"
    assert asked[0].endswith('neutrino-hub-9.9.9-windows-amd64-cn.msi" /qn /norestart')


@pytest.mark.parametrize("edition", ["intl", "cn"])
def test_a_script_of_either_edition_takes_the_one_client_msi(run, edition):
    _publish_client(run.served)

    outcome, asked = run("client", edition=edition)

    assert outcome == "ok"
    assert asked[0].endswith('neutrino-client-9.9.9-windows-amd64.msi" /qn /norestart')


def test_a_client_comes_from_the_client_s_sites_and_a_hub_from_its_edition_s(run):
    _publish_client(run.served)

    outcome, asked = run(
        "client", edition="cn", sites=(run.dead,), client_sites=(run.first,)
    )

    assert outcome == "ok"
    assert asked[0].endswith('neutrino-client-9.9.9-windows-amd64.msi" /qn /norestart')

    outcome, asked = run(edition="cn", sites=(run.dead,), client_sites=(run.first,))

    assert outcome == (
        f"No release site named the latest release: {run.dead_host} (unreachable)."
    )
    assert asked == []


def test_an_intl_script_never_takes_a_cn_msi(run):
    (run.served / MSI).unlink()
    _write_sums(run.served)

    outcome, asked = run()

    assert outcome == (
        "The release publishes no Neutrino hub package for Windows on amd64."
    )
    assert asked == []


@from_intl_tree
@pytest.mark.parametrize("edition", ["intl", "cn"])
def test_a_release_build_stamps_its_own_site_the_script_reads(tmp_path, edition):
    text = install_script_stamp.stamped_text(
        SCRIPT.read_text(),
        RELATIVE,
        edition=edition,
        sites=PACKAGING_RELEASE_SITES[edition],
    )
    functions = tmp_path / "functions.ps1"
    functions.write_text(text.rstrip()[: -len(LAST_LINE)])
    driver = tmp_path / "driver.ps1"
    driver.write_text(
        f". '{functions}'\n"
        "@{ edition = $script:NeutrinoEdition;"
        " sites = @($script:NeutrinoReleaseSites | ForEach-Object"
        " { @{ files = $_.Files; latest = $_.Latest } }) }"
        " | ConvertTo-Json -Compress -Depth 4\n"
    )

    result = subprocess.run(
        [pwsh, "-NoProfile", "-NonInteractive", "-File", str(driver)],
        capture_output=True,
        text=True,
        env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)},
        stdin=subprocess.DEVNULL,
    )

    assert result.returncode == 0, result.stderr
    stamped = json.loads(result.stdout.strip().splitlines()[-1])
    assert stamped["edition"] == edition
    assert stamped["sites"] == [dict(site) for site in PACKAGING_RELEASE_SITES[edition]]


@from_intl_tree
def test_the_mainland_script_installs_the_cn_msi(run, tmp_path):
    target = tmp_path / "mainland"
    subprocess.run(
        [
            sys.executable,
            str(SCRIPT.parents[1] / "build" / "build_sources.py"),
            "--edition",
            "cn",
            "--tree",
            str(target),
        ],
        check=True,
        capture_output=True,
    )

    outcome, asked = run(
        edition=None, script=target / "packaging" / "install" / "install.ps1"
    )

    assert outcome == "ok"
    assert asked[0].endswith('neutrino-hub-9.9.9-windows-amd64-cn.msi" /qn /norestart')


# --- one request for administrator rights ---


def test_without_administrator_rights_the_script_asks_windows_once_and_goes_on(
    run, tmp_path
):
    outcome, asked = run(
        "agent", is_admin=False, env={"NEUTRINO_ASSET_DIR": str(run.served)}
    )

    assert outcome == "ok"
    verb, *arguments = asked
    assert verb == f"RunAs {os.path.realpath(pwsh)}"
    assert arguments[:5] == [
        "-NoProfile",
        "-NoExit",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
    ]
    command = arguments[5]
    assert command.startswith(f"$env:NEUTRINO_ASSET_DIR = '{run.served}'; & '")
    assert command.endswith("' agent")
    copy = Path(command.split("& '")[1].split("'")[0])
    assert "function Install-Neutrino" in copy.read_text(encoding="utf-8-sig")
    assert _paths(run) == []
    assert run.said == [
        "Neutrino asks Windows for administrator rights once, and goes on in the "
        "window it opens."
    ]


def test_a_refused_elevation_installs_nothing(run):
    outcome, asked = run(is_admin=False, env={"FAKE_UAC_REFUSED": "1"})

    assert (
        outcome == "Windows did not grant administrator rights; nothing was installed."
    )
    assert asked == []


def test_a_script_run_from_invoke_expression_copies_itself_whole(tmp_path):
    """irm | iex has no file: the copy is the text the functions came from,
    the release sites the build stamped among it."""
    driver = tmp_path / "driver.ps1"
    released = SCRIPT.read_text()
    if TREE_EDITION == "intl":
        released = install_script_stamp.stamped_text(
            released, RELATIVE, edition="intl", sites=PACKAGING_RELEASE_SITES["intl"]
        )
    text = released.rstrip()[: -len(LAST_LINE)]
    whole = text + STAND_INS + LAST_LINE + "\n"
    (tmp_path / "whole.ps1").write_text(whole)
    driver.write_text(
        f"Get-Content -Raw -LiteralPath '{tmp_path / 'whole.ps1'}' | Invoke-Expression\n"
        "$global:Asked | ConvertTo-Json -Compress\n"
    )
    result = subprocess.run(
        [pwsh, "-NoProfile", "-NonInteractive", "-File", str(driver)],
        capture_output=True,
        text=True,
        env={
            "PATH": "/usr/bin:/bin",
            "HOME": str(tmp_path),
            "FAKE_ADMIN": "",
            "PROCESSOR_ARCHITECTURE": "AMD64",
        },
        stdin=subprocess.DEVNULL,
    )

    assert result.returncode == 0, result.stderr
    asked = json.loads(result.stdout.strip().splitlines()[-1])
    command = asked[-1]
    copy = Path(command.split("& '")[1].split("'")[0])
    copied = copy.read_text(encoding="utf-8-sig")
    assert copied.rstrip().endswith(LAST_LINE)
    assert "function Get-NeutrinoScriptText" in copied
    first = PACKAGING_RELEASE_SITES[TREE_EDITION][0]["files"]
    assert f"\n$script:NeutrinoReleaseSites = @(@{{ Files = '{first}'" in copied
    assert command.endswith("' hub")


def test_an_administrator_s_run_asks_windows_for_nothing(run):
    outcome, asked = run("agent")

    assert outcome == "ok"
    assert not any(line.startswith("RunAs") for line in asked)
    assert any(line.startswith("msiexec.exe /i ") for line in asked)


def test_the_agent_names_its_next_command_in_this_window(run):
    run("agent")

    assert run.said[-1] == (
        "Next, in this window: nagent join '<enrollment link from the hub's "
        "Agents page>'"
    )


def test_the_hub_without_a_terminal_names_its_next_step(run):
    run()

    assert run.said[-1].startswith("Next, in this window: & '")
    assert run.said[-1].endswith("nhub.exe' open")


def test_a_joined_machine_is_given_no_join_line(run, tmp_path):
    config = tmp_path / "ProgramData" / "Neutrino" / "agent" / "config"
    config.mkdir(parents=True)
    (config / "agent.json").write_text(
        '{\n  "id": "d1",\n  "token": "t0k",\n  "hub_key": "k3y"\n}\n'
    )

    outcome, _asked = run("agent")

    assert outcome == "ok"
    assert not any("nagent join" in line for line in run.said)
    assert run.said[-1] == "Installed neutrino-agent-9.9.9-windows-amd64.msi"


def test_a_machine_with_a_binding_of_0_5_is_told_to_join(run, tmp_path):
    config = tmp_path / "ProgramData" / "Neutrino" / "agent" / "config"
    config.mkdir(parents=True)
    (config / "agent.json").write_text(
        '{\n  "id": "d1",\n  "token": "t0k",\n  "fingerprint": "AB:CD"\n}\n'
    )

    outcome, _asked = run("agent")

    assert outcome == "ok"
    assert run.said[-1].startswith("Next, in this window: nagent join ")


# What a set-up hub's panel settings hold, and what a fresh one's do.
SET_UP_SETTINGS = (
    '{\n  "admin_password_hash": "scrypt$73616c74$6b6579"\n}\n'  # scan: allow
)
FRESH_SETTINGS = (
    '{\n  "admin_password_hash": "PLACEHOLDER_ARGON2ID_HASH"\n}\n'  # scan: allow
)


def _hub_settings(tmp_path, text):
    web = tmp_path / "ProgramData" / "Neutrino" / "hub" / "config" / "web"
    web.mkdir(parents=True)
    (web / "settings.json").write_text(text)


def test_a_hub_already_set_up_is_upgraded_and_names_its_panel(run, tmp_path):
    _hub_settings(tmp_path, SET_UP_SETTINGS)
    nhub = tmp_path / "Program Files" / "Neutrino" / "hub" / "nhub.exe"
    nhub.parent.mkdir(parents=True)
    nhub.write_text("#!/bin/sh\necho http://192.0.2.1:8080/\n")
    nhub.chmod(0o755)

    outcome, _asked = run()

    assert outcome == "ok"
    assert (
        run.said[-1] == "The hub was upgraded; its panel is at: http://192.0.2.1:8080/"
    )


def test_a_hub_already_set_up_with_no_address_says_how_to_open_it(run, tmp_path):
    _hub_settings(tmp_path, SET_UP_SETTINGS)

    outcome, _asked = run()

    assert outcome == "ok"
    assert run.said[-1].startswith("The hub was upgraded; in this window, & '")
    assert run.said[-1].endswith("nhub.exe' open opens its panel.")


def test_a_hub_with_the_example_settings_is_not_set_up(run, tmp_path):
    _hub_settings(tmp_path, FRESH_SETTINGS)

    run()

    assert run.said[-1].startswith("Next, in this window: & '")


def test_the_script_reads_the_hubs_settings_where_the_hub_keeps_them():
    from neutrino_hub.cli.password import PASSWORD_SETTINGS_FILE
    from neutrino_hub.platforms.constants import (
        PLATFORM_OS_WINDOWS,
        PLATFORM_ROOT_CONFIG,
        PLATFORM_ROOTS,
    )

    root = PLATFORM_ROOTS[PLATFORM_OS_WINDOWS][PLATFORM_ROOT_CONFIG]
    relative = (
        root.removeprefix("C:\\ProgramData\\")
        + "\\"
        + PASSWORD_SETTINGS_FILE.replace("/", "\\")
    )
    assert f"'{relative}'" in SCRIPT.read_text()


# --- a person who has joined is not told to join ---

CLIENT_JOIN_LINE = (
    "Next, in a PowerShell of your own: nclient hub join "
    "'<client link from the hub's Clients page>'"
)
CLIENT_BINDINGS = (
    '{\n  "bindings": [{"id": "c1", "token": "t0k", "hub_key": "k3y"}]\n}\n'
)


def _publish_client(served):
    name = "neutrino-client-9.9.9-windows-amd64.msi"
    (served / name).write_bytes(name.encode())
    with (served / "SHA256SUMS").open("a") as sums:
        sums.write(f"{hashlib.sha256(name.encode()).hexdigest()}  {name}\n")


def _roaming(root, text=None):
    roaming = root / "AppData" / "Roaming"
    if text is not None:
        (roaming / "Neutrino" / "client").mkdir(parents=True)
        (roaming / "Neutrino" / "client" / "client.json").write_text(text)
    return roaming


def test_a_person_with_no_client_binding_is_told_to_join(run, tmp_path):
    _publish_client(run.served)

    outcome, _asked = run("client", env={"APPDATA": str(_roaming(tmp_path))})

    assert outcome == "ok"
    assert run.said[-1] == CLIENT_JOIN_LINE


def test_a_person_who_has_joined_is_given_no_join_line(run, tmp_path):
    _publish_client(run.served)

    outcome, _asked = run(
        "client", env={"APPDATA": str(_roaming(tmp_path, CLIENT_BINDINGS))}
    )

    assert outcome == "ok"
    assert not any("nclient hub join" in line for line in run.said)


def test_a_person_with_a_client_binding_of_0_5_is_told_to_join(run, tmp_path):
    _publish_client(run.served)
    old = '{\n  "bindings": [{"id": "c1", "token": "t0k", "fingerprint": "AB:CD"}]\n}\n'

    outcome, _asked = run("client", env={"APPDATA": str(_roaming(tmp_path, old))})

    assert outcome == "ok"
    assert run.said[-1] == CLIENT_JOIN_LINE


def test_the_elevated_window_reads_the_bindings_of_the_account_that_ran_it(
    run, tmp_path
):
    """Another administrator's window has its own roaming folder; the one
    carried in is the person's."""
    _publish_client(run.served)
    person = _roaming(tmp_path / "person", CLIENT_BINDINGS)

    outcome, _asked = run(
        "client",
        env={
            "APPDATA": str(_roaming(tmp_path / "admin")),
            "NEUTRINO_PERSON_APPDATA": str(person),
        },
    )

    assert outcome == "ok"
    assert not any("nclient hub join" in line for line in run.said)


def test_the_elevation_carries_the_persons_roaming_folder(run, tmp_path):
    roaming = _roaming(tmp_path)

    outcome, asked = run("client", is_admin=False, env={"APPDATA": str(roaming)})

    assert outcome == "ok"
    command = asked[6]
    assert f"$env:NEUTRINO_PERSON_APPDATA = '{roaming}'; " in command


# --- another install holding the Windows Installer ---

WAITING = "Waiting up to 300 seconds for another Windows Installer install to finish"


def test_an_install_waits_for_another_windows_installer_install(run):
    outcome, asked = run(busy=1)

    assert outcome == "ok"
    assert run.said.count(WAITING) == 1
    assert run.said.index(WAITING) > run.said.index(f"[6/6] Installing {MSI}")
    assert len([line for line in asked if line.startswith("msiexec.exe")]) == 1


def test_msiexec_answering_busy_runs_once_more(run):
    outcome, asked = run(exit_code="1618,0")

    assert outcome == "ok"
    assert len([line for line in asked if line.startswith("msiexec.exe")]) == 2


def test_an_installer_held_past_the_wait_installs_nothing(run):
    outcome, asked = run(busy=10, lock_wait_s=2)

    assert outcome == (
        "Another Windows Installer install still runs after 2 seconds; nothing "
        "was installed. Run this script again once it has finished."
    )
    assert not any(line.startswith("msiexec.exe") for line in asked)


# --- GitHub: the hosts file, the API, the ranges ---

# Every test of the sites measures under this, so the download takes ranges.
EVERY_SPEED = "$script:NeutrinoParallelBelow = 1000000000000\n"


def _github(github, addresses=("127.0.0.1", "127.0.0.2")):
    """The script's GitHub settings pointed at a stand-in."""
    listed = ", ".join(f"'{address}'" for address in addresses)
    return (
        f"$script:NeutrinoGitHubHost = '{github.host}'\n"
        f"$script:NeutrinoGitHubApi = '{github.api}'\n"
        f"$script:NeutrinoGitHubFileHosts = @('{github.file_name}')\n"
        f"$script:NeutrinoHostsFileName = '{github.file_name}'\n"
        f"$script:NeutrinoHostsUrl = '{github.hosts_url}'\n"
        f"$script:NeutrinoGitHubFileAddresses = @({listed})\n"
    )


def _starts(ranges):
    """The first byte of each range asked."""
    return [int(re.fullmatch(r"bytes=(\d+)-\d*", asked).group(1)) for asked in ranges]


def test_github_is_reached_through_the_hosts_file_s_addresses(run, github_site):
    github = github_site()

    outcome, asked = run(sites=(github,), settings=_github(github))

    assert outcome == "ok"
    assert re.fullmatch(
        rf"\[1/7\] Reading GitHub's addresses \.+ 127\.0\.0\.1 \(\d+\.\d s\)",
        run.said[0],
    )
    assert re.fullmatch(
        r"\[2/7\] Finding the latest release \.+ v9\.9\.9 "
        r"\((github|api)\.invalid, \d+\.\d s\)",
        run.said[1],
    )
    assert re.fullmatch(
        r"      GitHub   \S+ [KM]B/s  \(link from (github|api)\.invalid, "
        r"1 of 3 addresses answered\)",
        run.said[4],
    )
    assert {"github.invalid", "files.invalid"} <= {
        host.split(":")[0] for host, *_rest in github.requests
    }
    assert asked[0].endswith(f'{MSI}" /qn /norestart')


def test_without_the_hosts_file_github_is_reached_through_dns(run, github_site):
    github = github_site(is_resolvable=True)
    github.is_hosts_missing = True

    outcome, asked = run(sites=(github,), settings=_github(github))

    assert outcome == "ok"
    assert re.fullmatch(
        r"\[1/7\] Reading GitHub's addresses \.+ not reached, DNS is used",
        run.said[0],
    )
    assert asked[0].endswith(f'{MSI}" /qn /norestart')


def test_the_api_gives_the_signed_address_when_the_page_gives_none(run, github_site):
    github = github_site()
    github.is_page_broken = True

    outcome, asked = run(sites=(github,), settings=_github(github))

    assert outcome == "ok"
    assert "v9.9.9 (api.invalid, " in run.said[1]
    assert any("(link from api.invalid, " in line for line in run.said)
    assert any(
        path.startswith(f"/repos/{github.REPOSITORY}/releases/assets/")
        and accept == "application/octet-stream"
        for _host, path, _range, accept, _address in github.requests
    )
    assert asked[0].endswith(f'{MSI}" /qn /norestart')


def test_a_slow_test_takes_the_file_over_ranges_spread_over_the_addresses(
    run, github_site
):
    github = github_site(extra_addresses=("127.0.0.2", "127.0.0.3"))
    _publish(run.served, MSI, os.urandom(3 * 1024 * 1024))

    outcome, asked = run(
        sites=(github,),
        settings=_github(github, ("127.0.0.2", "127.0.0.3")) + EVERY_SPEED,
    )

    assert outcome == "ok"
    assert any(
        line.startswith("      Using GitHub, 16 connections (fastest connection ")
        for line in run.said
    )
    assert f"Downloading {MSI} (3.1 MB) from GitHub, 16 connections" in "\n".join(
        run.said
    )
    ranges = [asked for asked in github.ranges(MSI) if asked not in SITE_TEST_RANGES]
    assert sorted(set(_starts(ranges))) == [index * 262144 for index in range(12)]
    used = {
        address
        for _host, path, asked, _accept, address in github.requests
        if path.startswith(f"/signed/{TAG}/{MSI}") and asked not in SITE_TEST_RANGES
    }
    assert len(used) >= 2
    assert asked[0].endswith(f'{MSI}" /qn /norestart')


def test_a_slow_connection_is_closed_and_its_range_goes_on_where_it_stopped(
    run, github_site
):
    github = github_site()
    _publish(run.served, MSI, os.urandom(3 * 1024 * 1024))
    github.slow_starts = {2 * 262144}

    outcome, asked = run(
        sites=(github,),
        settings=_github(github) + EVERY_SPEED + "$script:NeutrinoLookSeconds = 1\n",
    )

    assert outcome == "ok"
    starts = _starts(
        asked for asked in github.ranges(MSI) if asked not in SITE_TEST_RANGES
    )
    assert 2 * 262144 in starts
    assert 2 * 262144 + 131072 in starts
    assert asked[0].endswith(f'{MSI}" /qn /norestart')


def test_a_refused_signed_address_is_asked_for_again(run, github_site):
    github = github_site()
    _publish(run.served, MSI, os.urandom(3 * 1024 * 1024))
    github.is_expiring = True

    outcome, asked = run(sites=(github,), settings=_github(github) + EVERY_SPEED)

    assert outcome == "ok"
    assert github.expired_below > 0
    assert github.signatures >= github.expired_below
    assert asked[0].endswith(f'{MSI}" /qn /norestart')


def test_a_site_sending_other_bytes_over_ranges_hands_the_file_to_the_next(run):
    _publish(run.served, MSI, os.urandom(1536 * 1024))
    run.first.is_wrong = True
    level_first_bytes(run.first, run.second)
    run.second.chunk_delay_s = 0.05

    outcome, asked = run(env={"NEUTRINO_VERSION": TAG}, settings=EVERY_SPEED)

    assert outcome == "ok"
    assert f"      {run.first.host} sent other bytes" in run.said
    assert _downloaded_from(run) == [run.first.host, run.second.host]
    assert len(run.second.downloads(MSI)) == 6
    assert asked[0].endswith(f'{MSI}" /qn /norestart')


def test_a_site_answering_a_range_with_the_whole_file_stops_the_ranges(run):
    _publish(run.served, MSI, os.urandom(1536 * 1024))
    run.first.is_rangeless = True
    level_first_bytes(run.first, run.second)
    run.second.chunk_delay_s = 0.05

    outcome, asked = run(env={"NEUTRINO_VERSION": TAG}, settings=EVERY_SPEED)

    assert outcome == "ok"
    assert f"      {run.first.host} stopped: http_200" in run.said
    assert _downloaded_from(run) == [run.first.host, run.second.host]
    assert asked[0].endswith(f'{MSI}" /qn /norestart')


# --- -Uninstall ---


def test_uninstall_lists_every_program_and_removes_client_agent_hub_in_order(run):
    outcome, asked = run(
        "-Uninstall", "-Yes", env={"FAKE_PRODUCTS": "hub,client,agent"}
    )

    assert outcome == "ok"
    assert run.said[0] == "Neutrino programs on this machine:"
    assert [line.split("  ")[1] for line in run.said[1:4]] == [
        "Neutrino Client",
        "Neutrino Agent",
        "Neutrino Hub",
    ]
    assert asked == [
        "msiexec.exe /x {CODE-client} /qn /norestart ISCONFIGKEPT=1",
        "msiexec.exe /x {CODE-agent} /qn /norestart",
        "msiexec.exe /x {CODE-hub} /qn /norestart",
    ]
    assert [line for line in run.said if line.startswith("[")] == [
        "[1/3] Removing Neutrino Client",
        "[2/3] Removing Neutrino Agent",
        "[3/3] Removing Neutrino Hub",
    ]
    assert run.said[-1] == "Removed Neutrino Hub"
    assert _paths(run) == []


def test_a_named_component_is_the_one_removed(run):
    outcome, asked = run(
        "-Uninstall", "agent", "-Yes", env={"FAKE_PRODUCTS": "hub,client,agent"}
    )

    assert outcome == "ok"
    assert asked == ["msiexec.exe /x {CODE-agent} /qn /norestart"]


@pytest.mark.parametrize(
    "arguments, installed, said",
    [
        (
            ("-Uninstall",),
            "hub",
            "There is no console to answer on; nothing was removed. "
            "Run the script again with -Yes.",
        ),
        (("-Uninstall", "-Yes"), "", "No Neutrino program is installed here."),
        (
            ("-Uninstall", "agent", "-Yes"),
            "hub",
            "The Neutrino agent is not installed here.",
        ),
        (
            ("-Uninstall", "router"),
            "hub",
            "Name hub, agent or client to remove, not router.",
        ),
        (("-Yes",), "hub", "-Yes is an option of -Uninstall."),
    ],
)
def test_an_uninstall_that_removes_nothing_says_why_in_one_sentence(
    run, arguments, installed, said
):
    outcome, asked = run(*arguments, env={"FAKE_PRODUCTS": installed})

    assert outcome == said
    assert asked == []


def test_an_uninstall_without_administrator_rights_asks_windows_once(run):
    outcome, asked = run(
        "-Uninstall", "agent", "-Yes", is_admin=False, env={"FAKE_PRODUCTS": "agent"}
    )

    assert outcome == "ok"
    verb, *arguments = asked
    assert verb == f"RunAs {os.path.realpath(pwsh)}"
    assert arguments[5].endswith("' agent -Uninstall -Yes")
    assert run.said[-1] == (
        "Neutrino asks Windows for administrator rights once, and goes on in the "
        "window it opens."
    )


def test_the_parallel_speed_is_compared_with_the_fastest_connection(run, github_site):
    """Three addresses at about 1.3 MB/s each: the site's line sums them,
    and the fastest one alone, under 2 MB/s, chooses 16 connections."""
    github = github_site(extra_addresses=("127.0.0.2", "127.0.0.3"))
    github.chunk_delay_s = 0.05
    _publish(run.served, MSI, os.urandom(3 * 1024 * 1024))

    outcome, asked = run(
        sites=(github,),
        settings=_github(github, ("127.0.0.2", "127.0.0.3"))
        + "$script:NeutrinoParallelBelow = 2000000\n",
    )

    assert outcome == "ok"
    said = "\n".join(run.said)
    site = re.search(r"^      GitHub   ([\d.]+) MB/s", said, re.MULTILINE)
    fastest = re.search(
        r"^      Using GitHub, 16 connections \(fastest connection ([\d.]+) MB/s\)$",
        said,
        re.MULTILINE,
    )
    assert site and fastest, said
    assert float(site.group(1)) >= 2.0 > float(fastest.group(1))
    assert asked[0].endswith(f'{MSI}" /qn /norestart')
