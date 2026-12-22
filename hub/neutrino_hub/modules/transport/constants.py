"""Fixed values of the hub's transport: its program, account, files and sockets."""

from neutrino_hub.modules.cloudflare.constants import (
    CLOUDFLARE,
    CLOUDFLARE_LOOPBACK_PORT,
)
from neutrino_hub.modules.frp.constants import FRP_LOOPBACK_PORTS
from neutrino_hub.utils.constants import (
    UTILS_CONFIG_DIR,
    UTILS_RUNTIME_ROOT,
    UTILS_STATE_ROOT,
    carried_program,
)

# The Go program that holds the agent port, carried in the hub's package.
TRANSPORT_PROGRAM_NAME = "neutrino_transport"
TRANSPORT_BINARY_PATH = carried_program(TRANSPORT_PROGRAM_NAME)
# The subcommand that serves a hub's agent port, and the one that checks
# whether an address reaches a hub holding a key.
TRANSPORT_COMMAND_HUB = "hub"
TRANSPORT_COMMAND_PROBE = "probe"
# The system account the unit runs as on Linux; root or SYSTEM elsewhere.
TRANSPORT_ACCOUNT = "neutrino_transport"
TRANSPORT_UNIT = "neutrino_hub_transport.service"
TRANSPORT_UNIT_TEMPLATE = "neutrino_hub_transport.service"
# The name the process controller and the panel know the daemon by.
TRANSPORT_SERVICE_NAME = "transport"

# The static key: the one directory of the configuration the hub's Python
# does not write, the private half readable by the transport's account alone,
# the public half beside it (transport.md, "The hub's static key").
TRANSPORT_KEY_DIR = UTILS_CONFIG_DIR / "transport"
TRANSPORT_KEY_DIR_MODE = 0o700
# The configuration root above it lets the transport's account pass and read
# nothing else (privilege.md, "The transport holds the agent port").
TRANSPORT_CONFIG_ROOT_MODE = 0o711
TRANSPORT_PRIVATE_KEY_NAME = "static_key"
TRANSPORT_PUBLIC_KEY_NAME = "public_key"
# The private half as a backup carries it, sealed under the vault's data key.
TRANSPORT_SEALED_KEY_NAME = "static_key.sealed"
TRANSPORT_KEY_AAD = b"transport:static_key"
TRANSPORT_KEY_HEX_CHARS = 64
TRANSPORT_PRIVATE_KEY_MODE = 0o600
# The guest path's DTLS certificate beside the static key: its private key,
# which a backup carries sealed, and its fingerprint, which a share link
# carries (transport.md, "The DTLS certificate").
TRANSPORT_DTLS_CERTIFICATE_NAME = "dtls_certificate.pem"
TRANSPORT_DTLS_KEY_NAME = "dtls_key.pem"
TRANSPORT_DTLS_SEALED_KEY_NAME = "dtls_key.pem.sealed"
TRANSPORT_DTLS_KEY_AAD = b"transport:dtls_key"
TRANSPORT_DTLS_FINGERPRINT_NAME = "dtls_fingerprint"
TRANSPORT_DTLS_PUBLIC_MODE = 0o644

# The transport's state directory and the local channel's secret in it: 32
# random bytes in hex, root's with the transport's group, mode 0640.
TRANSPORT_STATE_DIR = UTILS_STATE_ROOT / "transport"
TRANSPORT_SECRET_NAME = "control_secret"
TRANSPORT_SECRET_BYTES = 32
TRANSPORT_SECRET_MODE = 0o640
TRANSPORT_STATE_DIR_MODE = 0o750

# The transport's run directory and its listener in it, 0700 and 0600, its
# own; the named pipe on Windows.
TRANSPORT_RUN_DIR = UTILS_RUNTIME_ROOT / "transport"
TRANSPORT_RUN_DIR_MODE = 0o700
TRANSPORT_SOCKET_NAME = "transport.sock"
TRANSPORT_WINDOWS_PIPE = r"\\.\pipe\neutrino_hub_transport"

# What the transport opens, rendered by the hub's Python under the state
# root, read by the transport at its start.
TRANSPORT_GENERATED_NAME = "transport.json"
TRANSPORT_GENERATED_MODE = 0o644
# The listener names the transport reports a session on.
TRANSPORT_LISTENER_MAIN = "main"
# Each way in whose server reaches the hub over loopback, with its listener's
# port: the transport names a session on it by the way in's key.
TRANSPORT_LOOPBACK_PORTS = {
    **FRP_LOOPBACK_PORTS,
    CLOUDFLARE: CLOUDFLARE_LOOPBACK_PORT,
}

# How long a probe may take to complete a handshake.
TRANSPORT_PROBE_TIMEOUT_S = 10.0

# What an apply of the transport reports.
TRANSPORT_CHANGE_STARTED = "transport_started"
TRANSPORT_CHANGE_RESTARTED = "transport_restarted"
