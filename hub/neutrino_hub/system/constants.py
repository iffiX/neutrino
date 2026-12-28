"""Unit names, package lists, and paths the deployment depends on."""

from pathlib import Path

from neutrino_hub import edition
from neutrino_hub.utils.constants import (
    UTILS_LOG_ROOT,
    UTILS_RUNTIME_ROOT,
    UTILS_STATE_ROOT,
)

# Units the panel shows and controls. The key is what the panel displays; the
# value is the systemd unit behind it.
# The units without which this is not a gateway. Traffic does not move if any
# of them is down, so the panel shows their state and their logs but offers no
# way to stop them: a gateway with dnsmasq disabled is not a gateway with a
# feature turned off, it is a broken gateway.
# The proxy core's unit is the proxy's, present where the tree carries it.
SYSTEM_CORE_UNITS = {
    **dict(edition.hooks("core_units")),
    "router": "neutrino_hub_router.service",
    # The agent port: the transport holds it as its own account, and no
    # peer reaches the hub while it is down (privilege.md).
    "transport": "neutrino_hub_transport.service",
    "dnsmasq": "neutrino_hub_dnsmasq.service",
    "web": "neutrino_hub_web.service",
    # The AI gateway: every machine's tools point at it, so taking it down
    # takes their AI away. It ships in the package and starts with the box,
    # which is what puts it here rather than beside the optional modules.
    "cliproxyapi": "neutrino_hub_cliproxyapi.service",
}

# What the box also happens to host because it is already there and always on.
# Each is off until asked for, and enabling one is what makes its page appear
# in the sidebar — so the panel stays as small as the appliance actually is.
SYSTEM_OPTIONAL_UNITS = {
    # Remote access: a LAN-shaped network over the wide one. A gateway routes,
    # resolves and serves without it, so it is a capability rather than a
    # premise. The client is BSD-3-Clause and travels in these packages, so
    # this is the hub's own unit in front of the carried binary rather than
    # the one the vendor's package generates. The name is spelled out because
    # system/ names units and never imports a module to be told one.
    "netbird": "neutrino_hub_netbird.service",
    # The other overlay: a network of your own machines with no management
    # plane at all, LGPL-3.0 and carried the same way.
    "easytier": "neutrino_hub_easytier.service",
    # The third overlay: a tailnet on Tailscale's coordination server,
    # tailscaled BSD-3-Clause and carried the same way.
    "tailscale": "neutrino_hub_tailscale.service",
    # The third way in: the system's OpenSSH client holding a reverse forward
    # to a server the person owns, started from a drop-in the panel renders.
    "relay": "neutrino_hub_relay.service",
    # The frp ways in: the carried frpc holding a connection to a SakuraFrp,
    # an OpenFrp or a ChmlFrp node, or to the person's own frp server, from
    # a file the panel writes.
    "frps": "neutrino_hub_frps.service",
    "sakurafrp": "neutrino_hub_sakurafrp.service",
    "openfrp": "neutrino_hub_openfrp.service",
    "chmlfrp": "neutrino_hub_chmlfrp.service",
    # Cloudflare Tunnel: the carried cloudflared holding a tunnel to
    # Cloudflare's edge, with the token the panel writes.
    "cloudflared": "neutrino_hub_cloudflared.service",
}

SYSTEM_MANAGED_UNITS = {**SYSTEM_CORE_UNITS, **SYSTEM_OPTIONAL_UNITS}

# What the one service runs as its own children on macOS and Windows, by the
# names the panel uses. The panel itself runs inside the service.
SYSTEM_SUPERVISED_WEB = "web"
SYSTEM_SUPERVISED_NAMES = (
    "web",
    "transport",
    *(name for names in edition.hooks("supervised_names") for name in names),
    "netbird",
    "cliproxyapi",
    "easytier",
    "tailscale",
    "relay",
    "frps",
    "sakurafrp",
    "openfrp",
    "chmlfrp",
    "cloudflared",
)
# A child that runs only while another one runs: it starts once that one
# runs and is stopped before that one stops, restarts or is found ended.
SYSTEM_CHILD_REQUIREMENTS = {
    child: parent
    for requirements in edition.hooks("child_requirements")
    for child, parent in requirements.items()
}
# The daemons the service runs whether or not a module enabled them.
SYSTEM_SUPERVISED_CORE = ("transport", *edition.hooks("services"), "cliproxyapi")
# Which children the service runs and the start lines it was handed.
SYSTEM_SERVICES_STATE_PATH = UTILS_STATE_ROOT / "services.json"
SYSTEM_CHILD_LOG_DIR = UTILS_LOG_ROOT
SYSTEM_CHILD_LOG_SUFFIX = ".log"
SYSTEM_CHILD_LOG_MAX_BYTES = 8 * 1024 * 1024
SYSTEM_CHILD_LOG_BACKUP_COUNT = 3
# A child that ends is started again after a wait that doubles from the
# least to the most; one that ran the stable time first waits the least.
SYSTEM_CHILD_RESTART_MIN_S = 1.0
SYSTEM_CHILD_RESTART_MAX_S = 60.0
SYSTEM_CHILD_STABLE_S = 60.0
SYSTEM_CHILD_STOP_TIMEOUT_S = 10
SYSTEM_CHILD_TICK_S = 0.5
# How often the service reads services.json again, so a child another process
# enabled or disabled is started or stopped without a restart of the service.
SYSTEM_SERVICES_RECONCILE_S = 3.0
# Restarting the panel there is the service exiting with this status after
# the delay, and the service manager starting it again.
SYSTEM_RESTART_EXIT_STATUS = 75
SYSTEM_RESTART_DELAY_S = 2.0
# How many log lines a journal answers by default.
SYSTEM_JOURNAL_LINES = 100

# The transient unit a command outside the panel's sandbox runs in. With
# `--wait` systemd-run exits with the command's exit code. `--collect` drops
# the unit's record afterwards, so finished transient units do not pile up.
SYSTEM_SANDBOX_SYSTEMD_RUN = ("systemd-run", "--quiet", "--wait", "--collect")
# Set by systemd in the environment of every unit's process.
SYSTEM_SANDBOX_UNIT_MARKER = "INVOCATION_ID"
# The output files of each command run outside the sandbox, deleted when the
# command ends.
SYSTEM_SANDBOX_OUTPUT_DIR = UTILS_RUNTIME_ROOT / "outside_sandbox"
SYSTEM_SANDBOX_OUTPUT_DIR_MODE = 0o700
# How often a streamed command's output file is read.
SYSTEM_SANDBOX_POLL_S = 0.25

# What `systemctl is-active` prints for the states a caller acts on. A unit
# systemd is restarting after a failure reads as activating.
SYSTEM_UNIT_STATE_ACTIVE = "active"
SYSTEM_UNIT_STATE_ACTIVATING = "activating"
SYSTEM_UNIT_STATE_INACTIVE = "inactive"
SYSTEM_UNIT_STATE_FAILED = "failed"
# Where systemd names the socket a `Type=notify` unit reports readiness on.
SYSTEM_NOTIFY_SOCKET_ENV = "NOTIFY_SOCKET"
SYSTEM_NOTIFY_READY = b"READY=1"

# What a provisioner can ask agreement for. The panel words each of these;
# nothing here or below it writes a sentence, so they can be translated and
# these stay facts.
SYSTEM_CONSENT_KERNEL_MODULE_BUILD = "kernel_module_build"
SYSTEM_CONSENT_THIRD_PARTY_REPOSITORY = "third_party_repository"

# What the hub itself cannot run without, installed by the package manager.
# The dependency field of every package is generated from this list, so the
# two cannot say different things; a checkout, which has no package to do it,
# installs the same list from `nhub setup`.
#
# Nothing an optional module needs belongs here. Each declares its own
# `<PREFIX>_PACKAGES` and installs it when the panel provisions it, and
# everything vendored (xray, the AI gateway, NetBird) comes from its vendor
# because the distribution versions lag badly.
#
# Nothing here may manage a network. A dependency is installed before any of
# the hub's own code runs, and on Debian installing a service starts it: a
# NetworkManager pulled in this way took the interface on a pristine Debian 12,
# fetched a second lease and installed a second default route, four seconds
# after dpkg configured it and long before the wizard asked anything. What the
# hub drives, it drives itself. See
# design/hub_components/network.md.
SYSTEM_RUNTIME_PACKAGES = (
    "nftables",
    # The binary, not the distribution's service: the hub runs its own
    # `neutrino_hub_dnsmasq` against its own config, and the packaged unit
    # only competes for port 53. Debian splits the two, which is what the
    # family table below spends its `dnsmasq-base` entry on.
    "dnsmasq",
    "iproute2",
    # The two engines the hub drives for what `ip` cannot do: association is
    # layer 2, and a lease comes off the wire. Neither ships a unit that
    # installing it starts — `dhcpcd-base` is the binary alone, the same split
    # `dnsmasq-base` is taken for, and wpa_supplicant's units are templated by
    # interface and enabled by nobody.
    "wpasupplicant",
    "dhcpcd",
    # Bans SSH brute-force sources at the firewall, on the same escalating
    # ladder the panel login uses. Configured by the installer's jail file.
    "fail2ban",
    # Reports what a radio can actually do. The panel asks it whether a Wi-Fi
    # card supports access-point mode before offering to serve a network on it.
    "iw",
    # The Devices page sweeps the LAN with it.
    "arp-scan",
    # Provisioners that install from a vendor's own script fetch it with this.
    "curl",
    # Asks a file server what it exports, which is how a declared file
    # service is judged healthy. It is the client tool: a hub that publishes
    # no shares of its own still points devices at somebody else's NAS.
    "smbclient",
    # The relay's reverse forward runs the system's own OpenSSH client.
    "openssh-client",
    # The application entry runs `nhub open`, which asks for administrator
    # rights through pkexec.
    "pkexec",
)

# Wanted only by a machine that serves Wi-Fi, which is why it is a
# recommendation rather than a dependency. The gateway runs hostapd itself
# rather than asking a manager for an access point: NetworkManager's AP mode
# forces shared addressing, which starts a second dnsmasq that both holds
# port 53 and answers clients outside the proxy.
SYSTEM_WIFI_PACKAGES = ("hostapd",)

# Wanted by a checkout, which builds a virtual environment. A package carries
# its own interpreter and must never depend on the system's.
SYSTEM_CHECKOUT_PACKAGES = ("python3-venv",)

# Where a family spells one of the names above differently. A name absent from
# a family's entry keeps the name above; a name mapped to None is one that
# family has no separate package for, because it is already installed; a name
# mapped to a tuple is one the family's releases spell two ways, preferred
# first, and the machine installs the first of them its repositories offer.
# Measured in containers on 2026-08-31, not inferred: every other name above
# is spelled the same on Debian, Fedora and Arch.
SYSTEM_PACKAGE_NAMES = {
    "debian": {
        # Debian is the one family that ships a dnsmasq unit enabled by
        # installing it. `dnsmasq-base` is the same binary with no unit and
        # no /etc/dnsmasq.conf, which is all the hub's own unit needs.
        "dnsmasq": "dnsmasq-base",
        # The same split again: `dhcpcd` pulls in a unit that runs the client
        # on every interface, `dhcpcd-base` is the binary and nothing else.
        # Debian has carried that name since 12 and Ubuntu since 24.04; before
        # it Ubuntu has the same daemon in `dhcpcd5`, whose unit the hub's
        # `.deb` disables.
        "dhcpcd": ("dhcpcd-base", "dhcpcd5"),
        # Its own package since Debian 12 and Ubuntu 22.04, whose `polkitd`
        # carries none; `policykit-1` carries it on older releases.
        "pkexec": ("pkexec", "policykit-1"),
    },
    "rhel": {
        "iproute2": "iproute",
        "openssh-client": "openssh-clients",
        "smbclient": "samba-client",
        "wpasupplicant": "wpa_supplicant",
        "pkexec": "polkit",
        # RHEL builds venv into the interpreter rather than splitting it out.
        "python3-venv": None,
    },
    "arch": {
        "openssh-client": "openssh",
        "wpasupplicant": "wpa_supplicant",
        "pkexec": "polkit",
        "python3-venv": None,
    },
}

# The panel runs from a virtual environment inside the repo rather than from
# system packages: Ubuntu marks its Python externally managed, and an appliance
# should not have its dependencies changed out from under it by an apt upgrade.
SYSTEM_VENV_DIR_NAME = ".venv"


SYSTEM_SYSTEMD_DIR = Path("/etc/systemd/system")
# The drop-in a start line set through the controller is written to.
SYSTEM_START_LINE_DROPIN_NAME = "arguments.conf"

# Where the installer writes fail2ban's policy, and the policy itself: five
# free failures, then bans that stretch from 30 seconds to a day — the same
# ladder as the panel login, but per source address, because one shared
# lockout would let anyone shut the owner out of their own box. The overlay
# range stays exempt: NetBird is the way back in and must never self-ban.
SYSTEM_FAIL2BAN_JAIL_PATH = Path("/etc/fail2ban/jail.d/neutrino.conf")
SYSTEM_FAIL2BAN_JAIL = """\
# Generated by neutrino. Do not edit; the installer owns it.
[sshd]
enabled = true
backend = systemd
maxretry = 5
findtime = 10m
banaction = nftables-multiport
banaction_allports = nftables-allports
bantime = 30
bantime.increment = true
bantime.multipliers = 1 2 10 120 2880
ignoreip = 127.0.0.1/8 ::1 100.88.0.0/16
"""

# The shell a Windows hub runs its system scripts in, and how long one may take.
SYSTEM_POWERSHELL_PROGRAM = "powershell.exe"
SYSTEM_POWERSHELL_TIMEOUT_S = 60

# The buffer GetAdaptersAddresses is first handed, and how many times it is
# asked again with the size it names when it answers that one is too small.
SYSTEM_WINDOWS_ADAPTERS_BUFFER_BYTES = 16 * 1024
SYSTEM_WINDOWS_ADAPTERS_TRIES = 4
