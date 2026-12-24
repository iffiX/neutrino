"""What every client package holds to, whatever format it is built as.

Pins of what the build fetches live beside the download that reads them; what
is here is what the project has decided about the machines a package installs
on.
"""

# The oldest glibc a Linux client package runs on. The client is the one
# package that compiles C in its container, so its binaries take the symbol
# versions of whatever glibc that container has; this is the line the
# container is chosen to stay under, and the build reads every ELF in its own
# tree against it.
PACKAGING_GLIBC_FLOOR = "2.34"

# What a 0.7.5 client registered and an upgrade retires: its daemon's unit
# and socket on Linux with the root helper's directory and the polkit action,
# its daemon's LaunchDaemon, socket and log on macOS, its NetBird's socket on
# both, and its two services on Windows with the files service's log.
PACKAGING_EARLIER_UNIT_LINUX = "neutrino_client_easytier.service"
PACKAGING_EARLIER_SOCKET_LINUX = "/run/neutrino/client/easytier.sock"
PACKAGING_EARLIER_NETBIRD_SOCKET_LINUX = "/run/neutrino/client/netbird.sock"
PACKAGING_EARLIER_MOUNT_HELPER_DIR_LINUX = "/opt/neutrino/client/libexec"
PACKAGING_EARLIER_POLKIT_ACTION_LINUX = (
    "/usr/share/polkit-1/actions/com.neutrino.client.mount.policy"
)
PACKAGING_EARLIER_LAUNCHD_LABEL = "com.neutrino.client.easytier"
PACKAGING_EARLIER_SOCKET_DARWIN = "/var/run/neutrino/client/easytier.sock"
PACKAGING_EARLIER_NETBIRD_SOCKET_DARWIN = "/var/run/neutrino/client/netbird.sock"
PACKAGING_EARLIER_LOG_DARWIN = "/Library/Logs/Neutrino/client/easytier.log"
PACKAGING_EARLIER_SERVICES_WINDOWS = ("NeutrinoClientEasytier", "NeutrinoClientFiles")
PACKAGING_EARLIER_FILES_LOG_WINDOWS = "files.log"
