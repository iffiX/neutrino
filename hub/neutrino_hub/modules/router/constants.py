"""Fixed values of the routing layer.

These are wire-level identifiers, not user settings: changing one means changing
the nftables ruleset and the policy routes together. Anything a user tunes lives
in ``config/router/network.json`` instead.
"""

from pathlib import Path

from neutrino_hub import edition
from neutrino_hub.modules.overlay.constants import OVERLAY_ENGINES, OVERLAY_NETBIRD
from neutrino_hub.utils.constants import (
    UTILS_GENERATED_DIR,
    UTILS_RUNTIME_ROOT,
    UTILS_STATE_ROOT,
)

ROUTER_NFT_TABLE = "neutrino"
ROUTER_NFT_FAMILY = "inet"
# The priority of the hub's input chain, a nat chain: the kernel's own for
# source NAT, which nft names no keyword for on the input hook.
ROUTER_NFT_INPUT_PRIORITY = 100
# The DHCP client ports an uplink's lease answers on, IPv4's and IPv6's.
ROUTER_UPLINK_DHCP_CLIENT_PORTS = (68, 546)
# Every Podman bridge, as the chains name it: netavark's ``podmanN`` and
# CNI's ``cni-podmanN``.
ROUTER_PODMAN_BRIDGE_PATTERNS = ("podman*", "cni-podman*")

# What the whole machine is, stored in ``config/router/network.json``.
# Everything downstream of it — which panels the page draws, whether the hub
# addresses anything — is a reading of it rather than a separate answer
# somebody has to keep in step.
#
# Three, and a one-armed router is not a fourth: it is a router whose single
# port is a trunk, which is a wiring the interface panel already describes.
ROUTER_MODE_ROUTER = "router"
ROUTER_MODE_SIDE_GATEWAY = "side_gateway"
ROUTER_MODE_SERVER = "server"
# ``side_gateway`` is the proxy's, and offered where the tree carries it.
ROUTER_MODES_KEYS = (
    ROUTER_MODE_SERVER,
    *(mode["key"] for mode in edition.hooks("router_modes")),
    ROUTER_MODE_ROUTER,
)
# The mode in which this box addresses its own interfaces. The other two
# leave that to the machine: they answer on the address a port already has
# and change nothing about how it got there.
ROUTER_MODES_ADDRESSING_OWNED = (ROUTER_MODE_ROUTER,)

# The layout the wizard offers for a router on one wire. Not a mode: what it
# plans is a router, and what reaches `config/` says so.
ROUTER_LAYOUT_ONE_ARM = "one_arm_router"

# What an interface is for. Every interface carries exactly one of these, and
# the role decides which block of its settings applies. ``split`` turns a wired
# port into a pure 802.1Q trunk: it carries no untagged network of its own, and
# each VLAN on it is a further interface with a role of its own.
ROUTER_ROLE_WAN = "wan"
ROUTER_ROLE_LAN = "lan"
ROUTER_ROLE_SPLIT = "split"
ROUTER_ROLE_DISABLED = "disabled"
ROUTER_ROLES = (
    ROUTER_ROLE_WAN,
    ROUTER_ROLE_LAN,
    ROUTER_ROLE_SPLIT,
    ROUTER_ROLE_DISABLED,
)

# The overlay networks this box can be a member of, named by who runs them.
# Named by provider rather than by device because the device is the provider's
# to name: a configuration that stored `wt0` would render a firewall for an
# interface that no longer exists the day somebody renamed it, and match
# nothing, silently. Which of them the box runs is the overlay module's
# question; what a row means here is what the firewall does about it.
#
# An overlay is not an interface entry. Switching modes rebuilds that list,
# and an overlay riding in it would be dropped by a change that has nothing
# to do with it.
ROUTER_OVERLAY_NETBIRD = OVERLAY_NETBIRD
ROUTER_OVERLAY_KEYS = tuple(OVERLAY_ENGINES)

# The two segments of an interface, one per address family, each with its own
# exposure switch.
ROUTER_FAMILY_IPV4 = "ipv4"
ROUTER_FAMILY_IPV6 = "ipv6"
ROUTER_FAMILIES = (ROUTER_FAMILY_IPV4, ROUTER_FAMILY_IPV6)
# The one network every IPv6 link-local address of an interface is in.
ROUTER_IPV6_LINK_LOCAL_NETWORK = "fe80::/64"

# What a served or static address may be masked by. A /0 is not a network,
# it is an on-link route for the whole internet, and `ip_network` accepts it
# happily — which is what makes every containment check after it pass.
ROUTER_PREFIX_LEN_MIN = 1
ROUTER_PREFIX_LEN_MAX = 32

# A MAC as the kernel will accept it. The panel only checks the shape; the
# kernel refuses a multicast or broadcast address, and it does so after the
# value is already in `config/`, where it fails every apply from then on.
ROUTER_MAC_PATTERN = r"^[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}$"
# An access point's country: two capital letters of ISO 3166-1.
ROUTER_COUNTRY_CODE_PATTERN = r"^[A-Z]{2}$"

# One hostname label, as a fixed address may name its device. Written into a
# comma-separated `dhcp-host=` line, so a comma or a newline in it would be a
# second directive.
ROUTER_HOSTNAME_PATTERN = r"^[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?$"

# How long a lease lasts, in dnsmasq's own spelling. Written verbatim into
# `dhcp-range=`, so anything else is a generated file dnsmasq refuses to load
# — and a newline in it is a directive somebody else chose.
ROUTER_LEASE_TIME_PATTERN = r"^(\d+[smhd]|infinite)$"

# 802.1Q tag bounds; 0 and 4095 are reserved by the standard.
ROUTER_VLAN_ID_MIN = 1
ROUTER_VLAN_ID_MAX = 4094

# What the user wants of an uplink, as opposed to what the gateway can work out
# for itself. Ordering is inferred; these three are the parts that cannot be.
#
# ``auto`` lets the gateway place it. ``primary`` pins it first — for when two
# uplinks look alike to the ranking but one is known to be better. And
# ``backup_only`` keeps it dark until nothing else is left, which is the one
# that genuinely cannot be guessed: a metered mobile link may benchmark faster
# than the broadband beside it and must still never carry traffic by choice.
ROUTER_INTENT_AUTO = "auto"
ROUTER_INTENT_PRIMARY = "primary"
ROUTER_INTENT_BACKUP_ONLY = "backup_only"
ROUTER_INTENTS = (
    ROUTER_INTENT_AUTO,
    ROUTER_INTENT_PRIMARY,
    ROUTER_INTENT_BACKUP_ONLY,
)

# What to do when the box has more than one way out. Failover keeps one uplink
# carrying everything; balance spreads across the distinct upstream lines.
# Balance is opt-in rather than inferred, because inferring it would put
# traffic on a metered link whose owner simply forgot to mark it.
ROUTER_POLICY_FAILOVER = "failover"
ROUTER_POLICY_BALANCE = "balance"
ROUTER_POLICIES = (ROUTER_POLICY_FAILOVER, ROUTER_POLICY_BALANCE)

# How a WAN gets its address.
ROUTER_WAN_METHOD_DHCP = "dhcp"
ROUTER_WAN_METHOD_STATIC = "static"
ROUTER_WAN_METHODS = (ROUTER_WAN_METHOD_DHCP, ROUTER_WAN_METHOD_STATIC)

# Route metrics that rank the uplinks. NetworkManager installs each WAN's
# default route at the metric of its connection, and the kernel prefers the
# lowest, so backups only win once no balanced uplink has a route at all.
ROUTER_METRIC_BALANCE = 100
ROUTER_METRIC_BACKUP = 700
# A LAN with an upstream router (side-gateway mode) sits between the two: any
# real uplink beats it, and it beats a backup that is meant to stay dark.
ROUTER_METRIC_SIDE_GATEWAY = 300
# The multipath route that actually splits traffic across balanced uplinks sits
# below both, so it wins whenever it exists.
ROUTER_METRIC_MULTIPATH = 90

# Packets carrying this mark are delivered locally to the TPROXY socket.
ROUTER_FWMARK_TPROXY = 0x1
# xray stamps its own egress sockets with this mark so they escape the proxy.
ROUTER_FWMARK_XRAY_EGRESS = 0xFF
# Routing table holding the "local default" route that TPROXY delivery needs.
ROUTER_ROUTE_TABLE = 100
ROUTER_ROUTE_RULE_PRIORITY = 100

ROUTER_NFT_PATH = UTILS_GENERATED_DIR / "router.nft"
# The overlay devices found at run time that the last loaded ruleset names,
# by provider.
ROUTER_OVERLAY_DEVICES_PATH = UTILS_GENERATED_DIR / "router_overlay_devices.json"
# What a ruleset says when it diverts into the proxy.
ROUTER_NFT_DIVERT_MARKER = "tproxy ip to"
# The overlay engines' units, whose own packets the output chain never
# diverts, matched by their cgroup under the slice systemd puts a service in.
# nft resolves a cgroup path to its id when it loads the rule and refuses a
# path that does not exist. The ruleset names the cgroups present when it
# loads, and the ids it named are kept beside it.
ROUTER_ENGINE_UNITS = tuple(engine.unit for engine in OVERLAY_ENGINES.values())
ROUTER_CGROUP_ROOT = Path("/sys/fs/cgroup")
ROUTER_SERVICE_SLICE = "system.slice"
ROUTER_ENGINE_CGROUPS_PATH = UTILS_GENERATED_DIR / "router_engine_cgroups.json"

# --- the network's resolvers ---
# What answers when no uplink names a resolver, in this order.
ROUTER_FALLBACK_RESOLVERS = ("223.5.5.5", "119.29.29.29")
ROUTER_RESOLVER_PORT = 53
# The network's resolvers the last render used, read by the hub's own
# lookups between two renders.
ROUTER_NETWORK_RESOLVERS_PATH = UTILS_GENERATED_DIR / "router_network_resolvers.json"
# The variable dhcpcd's lease dump names the lease's resolvers in.
ROUTER_LEASE_DNS_KEY = "domain_name_servers"

# --- the resident reconciler ---
# The one lock every writer of the routing state takes, so the resident unit
# and an apply never interleave.
ROUTER_LOCK_PATH = UTILS_RUNTIME_ROOT / "router.lock"
# How long an apply waits for another to finish, and how often it looks.
ROUTER_LOCK_TIMEOUT_S = 60.0
ROUTER_LOCK_POLL_S = 0.2
# What the resident unit watches: every change the routing state depends on.
ROUTER_MONITOR_COMMAND = ("ip", "-o", "monitor", "link", "address", "route", "rule")
# A burst of events is one pass: it starts after this much quiet, and after
# the cap however busy the kernel is.
ROUTER_DEBOUNCE_QUIET_S = 1.0
ROUTER_DEBOUNCE_MAX_S = 5.0
# How often the resident loop looks for a stop while it waits.
ROUTER_WAIT_POLL_S = 0.5
# Who asked for a pass.
ROUTER_TRIGGER_APPLY = "apply"
ROUTER_TRIGGER_EVENT = "event"
# One step's outcome, and why it waits or failed.
ROUTER_STEP_APPLIED = "applied"
ROUTER_STEP_UNCHANGED = "unchanged"
ROUTER_STEP_PENDING = "pending"
ROUTER_STEP_FAILED = "failed"
ROUTER_CODE_COMMAND_FAILED = "command_failed"
ROUTER_CODE_POLICY_ROUTE_MISSING = "policy_route_missing"
ROUTER_CODE_INTERFACE_DOWN = "interface_down"
ROUTER_CODE_LEASE_PENDING = "lease_pending"
# What a step that changed something reports to the panel, by the first word
# of the step's name; the rest of the name is the code's ``name``.
ROUTER_STEP_CHANGE_CODES = {
    "forwarding": "forwarding_changed",
    "policy_route": "policy_route_changed",
    "ruleset": "firewall_reloaded",
    "firewall": "firewall_reloaded",
    "takeover": "network_taken_over",
    "interface": "interface_applied",
    "default_route": "default_route_changed",
    "resolver": "resolver_changed",
    "served_route": "served_route_changed",
    "tun": "tun_changed",
}
ROUTER_CODE_NETWORK_CHANGED = "network_changed"
# One access point per wireless interface, so both the rendered files and the
# systemd unit are named after the interface they serve.
ROUTER_HOSTAPD_UNIT = "neutrino_hub_hostapd@{interface}.service"


def router_hostapd_config_path(interface: str):
    """Where an interface's rendered hostapd configuration lives.

    Args:
        interface: Wireless interface name.

    Returns:
        The path the systemd unit reads.
    """
    return UTILS_GENERATED_DIR / f"hostapd_{interface}.conf"


def router_hostapd_address_path(interface: str):
    """Where an interface's access-point address is recorded for its unit.

    Args:
        interface: Wireless interface name.

    Returns:
        The environment file path the systemd unit reads.
    """
    return UTILS_GENERATED_DIR / f"hostapd_{interface}.env"


ROUTER_DNSMASQ_PATH = UTILS_GENERATED_DIR / "dnsmasq_neutrino.conf"

# The resolver cache of every served network. dnsmasq caps `min-cache-ttl` at
# 3600 seconds.
ROUTER_DNS_CACHE_SIZE = 5000
ROUTER_DNS_MIN_CACHE_TTL_S = 300
ROUTER_DNS_NEG_TTL_S = 300

# The machine's own resolver file as it was before the hub first replaced it,
# put back on hand-back.
ROUTER_RESOLVER_ORIGINAL_PATH = UTILS_STATE_ROOT / "resolv.conf.original"
# What handing name resolution back did.
ROUTER_RESOLVER_TO_RESOLVED = "resolved"
ROUTER_RESOLVER_TO_ORIGINAL = "original"
ROUTER_RESOLVER_TO_FALLBACK = "fallback"
# Where a router that serves no network resolves: its dnsmasq on loopback.
ROUTER_LOOPBACK_RESOLVER = "127.0.0.1"

# The name this box answers to on every served network, resolving to its
# address on the network the query arrived from. `.internal` is the top-level
# domain reserved for private networks.
ROUTER_HUB_NAME = "hub.neutrino.internal"

# --- the networks this box knows how to join ---
# What `wpa_supplicant` calls each way of authenticating. Only these three are
# stored: an enterprise network needs a certificate and an identity, which is
# not something the wizard asks for and not something to half-hold.
ROUTER_KEY_MGMT_PSK = "WPA-PSK"
ROUTER_KEY_MGMT_SAE = "SAE"
ROUTER_KEY_MGMT_NONE = "NONE"
ROUTER_KEY_MGMTS = (ROUTER_KEY_MGMT_PSK, ROUTER_KEY_MGMT_SAE, ROUTER_KEY_MGMT_NONE)

# Where an entry came from. A network somebody typed into the panel and one
# read out of what this machine already held are both decisions; which is
# which is what lets the panel say where a passphrase it never asked for came
# from.
ROUTER_SOURCE_PANEL = "panel"
# What binds a network's sealed passphrase to that network, before its SSID.
ROUTER_PSK_AAD_PREFIX = b"router:psk:"
ROUTER_SOURCE_INHERITED = "inherited:{manager}"

# A derived key is 64 hexadecimal characters. wpa_supplicant takes either that
# or the passphrase in quotes, and the two are told apart by looking.
ROUTER_PSK_HEX_LENGTH = 64
# WPA2 permits 8 to 63 characters, which is also what a derived key is made
# from. Shorter is not a passphrase any network would have accepted.
ROUTER_PASSPHRASE_MIN_LENGTH = 8
ROUTER_PASSPHRASE_MAX_LENGTH = 63

# One supplicant per radio, so the rendered file and the unit are named after
# the interface they drive, exactly as the access point already is.
ROUTER_SUPPLICANT_UNIT = "neutrino_hub_supplicant@{interface}.service"
# Our own control socket directory, not `/run/wpa_supplicant`: the machine's
# own supplicant may be running, and two of them in one directory is a
# collision that shows up as whichever started second failing to bind.
ROUTER_SUPPLICANT_CONTROL_DIR = UTILS_RUNTIME_ROOT / "wpa_supplicant"


def router_supplicant_config_path(interface: str):
    """Where a radio's rendered supplicant configuration lives.

    Args:
        interface: Wireless interface name.

    Returns:
        The path the systemd unit reads.
    """
    return UTILS_GENERATED_DIR / f"wpa_supplicant_{interface}.conf"


# --- the lease client ---
# Driven the way dnsmasq already is: our binary invocation, our configuration,
# our state directory, and every hook the distribution ships turned off. Left
# on, dhcpcd is not an engine that fetches a lease, it is a second manager
# with opinions about the resolver, the hostname and the clock.
ROUTER_DHCP_UNIT = "neutrino_hub_dhcpcd@{interface}.service"
# Where dhcpcd is, in the order the families put it: PATH under a unit is not
# reliable, and the families disagree about sbin.
ROUTER_DHCP_BINARIES = ("/usr/sbin/dhcpcd", "/usr/bin/dhcpcd")
# How long reading one uplink's lease may take.
ROUTER_LEASE_READ_TIMEOUT_S = 5.0
# The lease clients' unit names around the interface, as systemd lists them.
ROUTER_DHCP_UNIT_PREFIX = "neutrino_hub_dhcpcd@"
ROUTER_DHCP_UNIT_SUFFIX = ".service"
# Where dhcpcd keeps each interface's lease, `<interface>.lease`: the DHCP
# message it was given, whose option 6 lists the resolvers.
ROUTER_DHCP_LEASE_DIR = Path("/var/lib/dhcpcd")
ROUTER_DHCP_LEASE_SUFFIX = ".lease"
ROUTER_DHCP_MAGIC_COOKIE = bytes.fromhex("63825363")
ROUTER_DHCP_OPTIONS_OFFSET = 240
ROUTER_DHCP_OPTION_DNS = 6
ROUTER_DHCP_OPTION_PAD = 0
ROUTER_DHCP_OPTION_END = 255

# --- what the hub stood down ---
# Which units the hub stopped so it could drive the interfaces itself. State
# rather than configuration: it is a note of what was done, not a copy of
# anybody's files, and losing it costs one `systemctl unmask` by hand.
ROUTER_STACK_RECORD_PATH = UTILS_STATE_ROOT / "stood_down.json"

# --- the traffic history ---
# The Dashboard's history: every interface's bytes but loopback's, by hour,
# day and month, counted by the hub itself on every system.
ROUTER_TRAFFIC_HISTORY_PATH = UTILS_STATE_ROOT / "traffic_history.json"
ROUTER_TRAFFIC_READ_INTERVAL_S = 1
ROUTER_TRAFFIC_WRITE_INTERVAL_S = 300
# How long each period's totals are kept; older ones are dropped at a write.
# An interface the counters have not shown for as long as the hours are kept
# is dropped with all its totals, unless the card draws it.
ROUTER_TRAFFIC_HOURS_KEPT_DAYS = 8
ROUTER_TRAFFIC_DAYS_KEPT_MONTHS = 13
ROUTER_TRAFFIC_MONTHS_KEPT_YEARS = 10
# Two readings of the boot time this close are one boot: Windows works it out
# from the uptime, and it moves by a second between two processes.
ROUTER_TRAFFIC_BOOT_TIME_TOLERANCE_S = 5
# Loopback, as Linux, macOS and Windows name it.
ROUTER_TRAFFIC_LOOPBACK_NAMES = ("lo", "lo0", "Loopback Pseudo-Interface 1")

# What the two files under `config/router/` are called, for the code that
# reads them by name rather than through the panel's runtime.
ROUTER_NETWORK_FILE = "router/network.json"
ROUTER_CONNECTIONS_FILE = "router/connections.json"
ROUTER_DHCP_STATE_DIR = UTILS_STATE_ROOT / "dhcpcd"


def router_dhcp_config_path(interface: str):
    """Where an uplink's rendered dhcpcd configuration lives.

    Args:
        interface: Interface name.

    Returns:
        The path the systemd unit reads.
    """
    return UTILS_GENERATED_DIR / f"dhcpcd_{interface}.conf"


# Destinations that never go through the proxy: loopback, link-local, LAN, and
# multicast ranges.
ROUTER_RESERVED_NETWORKS = (
    "0.0.0.0/8",
    "10.0.0.0/8",
    "100.64.0.0/10",
    "127.0.0.0/8",
    "169.254.0.0/16",
    "172.16.0.0/12",
    "192.168.0.0/16",
    "224.0.0.0/4",
    "240.0.0.0/4",
)
# Everything here arrives through apt, which picks the machine's build.
ROUTER_SUPPORTED_ARCHITECTURES = ("*",)

# The adapter the desktop client makes to mount shares on Windows, named as
# the client's own constants name it. It is the client's and never one of
# the hub's interfaces, on any system.
ROUTER_CLIENT_FILES_ADAPTER_NAME = "neutrino_files"
