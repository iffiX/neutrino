"""Installing the tailscaled the package carries, with the hub's own unit.

tailscaled is BSD-3-Clause and travels inside the package beside its CLI,
so installing it is putting a unit in front of a binary already there; a
checkout on Linux, which no package staged, fetches the vendor's static
build of the pinned release. The vendor's own ``tailscaled.service`` takes
the same device and port, so it is stood down first. Joining stays a
separate step: it needs the OAuth client. On macOS and Windows nothing is
downloaded and no unit is written: the carried daemon is a child of the
hub's one service.
"""

import shutil
import tarfile
import tempfile
from pathlib import Path
from typing import Callable

from neutrino_hub.modules.tailscale.constants import (
    TAILSCALE_ASSET_ARCHITECTURES,
    TAILSCALE_CLI_NAME,
    TAILSCALE_CLI_PATH,
    TAILSCALE_DAEMON_NAME,
    TAILSCALE_DAEMON_PATH,
    TAILSCALE_DOWNLOAD_URL,
    TAILSCALE_FETCH_LIMIT_BYTES,
    TAILSCALE_SHA256,
    TAILSCALE_STATE_DIR,
    TAILSCALE_SUPERVISED_NAME,
    TAILSCALE_SUPPORTED_ARCHITECTURES,
    TAILSCALE_UNIT,
    TAILSCALE_VENDOR_UNIT,
    TAILSCALE_VERSION,
)
from neutrino_hub.modules.tailscale.ops import TailscaleSession
from neutrino_hub.platforms.detect import is_linux, process_controller
from neutrino_hub.system.constants import SYSTEM_SYSTEMD_DIR
from neutrino_hub.system.machine import machine_architecture, require_architecture
from neutrino_hub.system.provisioning import ProvisionResult, say
from neutrino_hub.utils.constants import UTILS_DATA_DIR, is_dev_root_set
from neutrino_hub.utils.source_fetch import SourceFetcher
from neutrino_hub.utils.subprocess_run import run


def download_url(architecture: str) -> str:
    """The vendor's static build for one architecture.

    Args:
        architecture: A normalized name from :mod:`neutrino_hub.system.machine`.

    Returns:
        The URL of the release tarball.

    Raises:
        KeyError: On a machine the vendor publishes no build for.
    """
    return TAILSCALE_DOWNLOAD_URL.format(
        version=TAILSCALE_VERSION,
        asset_arch=TAILSCALE_ASSET_ARCHITECTURES[architecture],
    )


class TailscaleProvisioner:
    """Installs the carried tailscaled as a unit of the hub's own."""

    def provision(
        self, *, report: Callable[[str], None] | None = None
    ) -> ProvisionResult:
        """Put the daemon in place and run it under the hub's unit.

        Args:
            report: Sink for progress lines, if anyone is watching.

        Returns:
            What was done.

        Raises:
            RuntimeError: On a machine the vendor publishes no binary for.
            ValueError: If what the vendor served is not what is pinned.
            FileNotFoundError: Outside Linux, when the package carries no
                daemon.
            subprocess.CalledProcessError: If the download or any setup step
                fails.
        """
        if not is_linux():
            return self._register(report=report)
        require_architecture(TAILSCALE_SUPPORTED_ARCHITECTURES, "tailscale")
        is_changed = False
        if not (TAILSCALE_DAEMON_PATH.is_file() and TAILSCALE_CLI_PATH.is_file()):
            architecture = machine_architecture()
            say(
                report,
                f"downloading Tailscale {TAILSCALE_VERSION} for "
                f"{architecture} (~30 MB)",
            )
            self._download(architecture)
            is_changed = True
        # A development root runs the panel in the foreground instead of
        # installing the hub as a service; design/general/development.md.
        if not is_dev_root_set():
            self._stand_vendor_down(report=report)
            if self._refresh_unit():
                say(report, "installed the systemd unit")
                is_changed = True
            run(["systemctl", "enable", "--now", TAILSCALE_UNIT])
        return ProvisionResult(
            is_changed=is_changed,
            message=(
                f"tailscale {TAILSCALE_VERSION}"
                if is_changed
                else "already provisioned"
            ),
        )

    def deprovision(
        self,
        *,
        is_data_kept: bool = True,
        report: Callable[[str], None] | None = None,
    ) -> ProvisionResult:
        """Stop the daemon and take the unit away; the binaries stay.

        Args:
            is_data_kept: Keep the daemon's state, the hub's node, so a
                reinstall is the same device. False logs out and deletes it.
            report: Sink for progress lines, if anyone is watching.

        Returns:
            What was done.

        Raises:
            subprocess.CalledProcessError: If systemd refuses to reload.
        """
        if not is_data_kept:
            say(report, "leaving the tailnet")
            try:
                TailscaleSession().leave()
            except OSError:
                pass
        if not is_linux():
            process_controller().disable(TAILSCALE_SUPERVISED_NAME)
        else:
            run(["systemctl", "disable", "--now", TAILSCALE_UNIT], is_checked=False)
            (SYSTEM_SYSTEMD_DIR / TAILSCALE_UNIT).unlink(missing_ok=True)
            run(["systemctl", "daemon-reload"])
        if not is_data_kept:
            shutil.rmtree(TAILSCALE_STATE_DIR, ignore_errors=True)
            return ProvisionResult(is_changed=True, message="removed, node deleted")
        return ProvisionResult(is_changed=True, message="removed; node kept")

    def _register(self, *, report: Callable[[str], None] | None) -> ProvisionResult:
        """Check the carried daemon and have the hub's service run it."""
        if not TAILSCALE_DAEMON_PATH.is_file():
            raise FileNotFoundError(
                f"missing: {TAILSCALE_DAEMON_PATH}; the package carries it"
            )
        TAILSCALE_STATE_DIR.mkdir(parents=True, exist_ok=True)
        TAILSCALE_STATE_DIR.chmod(0o700)
        controller = process_controller()
        if controller.is_enabled(TAILSCALE_SUPERVISED_NAME):
            return ProvisionResult(is_changed=False, message="already provisioned")
        say(report, "starting tailscaled")
        controller.enable(TAILSCALE_SUPERVISED_NAME)
        return ProvisionResult(
            is_changed=True, message=f"tailscale {TAILSCALE_VERSION}"
        )

    def _stand_vendor_down(self, *, report: Callable[[str], None] | None) -> None:
        """Stop and disable a tailscaled the vendor's package runs.

        It takes ``tailscale0`` and port 41641, which the hub's daemon takes,
        and its default firewall rules drop 100.64.0.0/10 from every other
        device. Its unit file and its state stay where they are.

        Args:
            report: Sink for progress lines, if anyone is watching.
        """
        for verb in ("is-active", "is-enabled"):
            result = run(
                ["systemctl", verb, "--quiet", TAILSCALE_VENDOR_UNIT],
                is_checked=False,
            )
            if result.is_success:
                say(report, "stopping the vendor's tailscaled service")
                run(
                    ["systemctl", "disable", "--now", TAILSCALE_VENDOR_UNIT],
                    is_checked=False,
                )
                return

    def _refresh_unit(self) -> bool:
        """Install or update the systemd unit, telling whether it changed.

        Returns:
            Whether anything was written.

        Raises:
            subprocess.CalledProcessError: If systemd refuses to reload.
        """
        unit_text = (UTILS_DATA_DIR / "services" / TAILSCALE_UNIT).read_text(
            encoding="utf-8"
        )
        unit_path = SYSTEM_SYSTEMD_DIR / TAILSCALE_UNIT
        if unit_path.is_file() and unit_path.read_text(encoding="utf-8") == unit_text:
            return False
        unit_path.write_text(unit_text, encoding="utf-8")
        run(["systemctl", "daemon-reload"])
        return True

    def _download(self, architecture: str) -> None:
        """Fetch the pinned static build and install the daemon and its CLI.

        Args:
            architecture: A normalized name from
                :mod:`neutrino_hub.system.machine`.

        Raises:
            DownloadFailedError: If the release did not serve the pinned file.
            KeyError: If the archive lacks one of the two.
        """
        with tempfile.TemporaryDirectory() as workdir:
            archive = (
                SourceFetcher()
                .fetch_file(
                    file=f"tailscale {TAILSCALE_VERSION} for {architecture}",
                    sources=[download_url(architecture)],
                    digest=f"sha256:{TAILSCALE_SHA256[architecture]}",
                    directory=Path(workdir),
                    limit=TAILSCALE_FETCH_LIMIT_BYTES,
                )
                .path
            )
            with tarfile.open(archive) as bundle:
                members = {
                    member.name.rsplit("/", 1)[-1]: member
                    for member in bundle.getmembers()
                    if member.isfile()
                }
                for name, target in (
                    (TAILSCALE_DAEMON_NAME, TAILSCALE_DAEMON_PATH),
                    (TAILSCALE_CLI_NAME, TAILSCALE_CLI_PATH),
                ):
                    source = bundle.extractfile(members[name])
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with open(target, "wb") as handle:
                        shutil.copyfileobj(source, handle)
                    target.chmod(0o755)
