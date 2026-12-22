"""Fixed values of the Cloudflare Tunnel way in."""

from neutrino_hub import HUB_VERSION
from neutrino_hub.utils.constants import carried_program

# The upstream cloudflared (cloudflare/cloudflared, Apache-2.0) every hub
# package carries. packaging/shared/hub_assets.py reads the asset each system
# and machine takes from this release, and its hash, from the table below; a
# Linux and a Windows asset is the program itself.
CLOUDFLARED_VERSION = "2026.12.2"
CLOUDFLARED_RELEASE_URL = (
    "https://github.com/cloudflare/cloudflared/releases/download/{version}/{asset}"
)
CLOUDFLARED_ASSETS = {
    ("linux", "amd64"): (
        "cloudflared-linux-amd64",
        "758796d8fdea3c095a6899865e50a7a80b99d12d63a6e0e881ac14dcb1da51c2",  # scan: allow
    ),
    ("linux", "arm64"): (
        "cloudflared-linux-arm64",
        "4dcab96c353485a9b7f3919c2762f2875560553469460c821a696b6f16e2d947",  # scan: allow
    ),
    ("darwin", "amd64"): (
        "cloudflared-darwin-amd64.tgz",
        "f64432dc7b116f78f70853900cc2bb2fd8bc2d9b38acd704b23dcdce2cacfa97",  # scan: allow
    ),
    ("darwin", "arm64"): (
        "cloudflared-darwin-arm64.tgz",
        "9a01239dc2fbdb1af4b7ea7230db612069ae2e6a2ca4466ee70e18b04b7156e3",  # scan: allow
    ),
    ("windows", "amd64"): (
        "cloudflared-windows-amd64.exe",
        "6957105acaf646bd45a85f651057bde93738a7124dc41d6324f8abfe530a7264",  # scan: allow
    ),
}
CLOUDFLARED_BINARY_NAME = "cloudflared"
CLOUDFLARED_BINARY_PATH = carried_program(CLOUDFLARED_BINARY_NAME)

# The way in's key, and its own spelling.
CLOUDFLARE = "cloudflare"
CLOUDFLARE_TITLE = "Cloudflare Tunnel"

# The channel's listener cloudflared forwards each connection to, on IPv4
# loopback alone, and cloudflared's metrics listener beside it.
CLOUDFLARE_LOOPBACK_PORT = 18447
CLOUDFLARE_METRICS_PORT = 18448
CLOUDFLARE_LOOPBACK_HOST = "127.0.0.1"

# config/overlay/cloudflare.json, and the binding each secret is sealed under.
CLOUDFLARE_CONFIG_NAME = "overlay/cloudflare.json"
CLOUDFLARE_TOKEN_AAD = b"cloudflare:token"
CLOUDFLARE_TUNNEL_TOKEN_AAD = b"cloudflare:tunnel_token"

# Under the state root: the directory holding the file cloudflared reads the
# tunnel's token from.
CLOUDFLARE_DIR_NAME = "cloudflare"
CLOUDFLARE_TOKEN_FILE_NAME = "tunnel_token"
CLOUDFLARE_DIR_MODE = 0o700
CLOUDFLARE_FILE_MODE = 0o600

# The name the process controller knows cloudflared by: a unit of its own on
# Linux, a child of the hub's service on macOS and Windows.
CLOUDFLARED_CONTROLLER_NAME = "cloudflared"
CLOUDFLARED_UNIT = "neutrino_hub_cloudflared.service"

# Cloudflare's API, what every request carries, and the pages the hub reads:
# the tunnel and DDNS both call it through ``api.CloudflareApi``.
CLOUDFLARE_API = "https://api.cloudflare.com/client/v4"
CLOUDFLARE_USER_AGENT = f"Neutrino/{HUB_VERSION}"
CLOUDFLARE_ZONES_PER_PAGE = 50
CLOUDFLARE_ZONE_PAGES_MAX = 50
CLOUDFLARE_RECORDS_PER_PAGE = 100
# The tunnel the hub creates, its DNS record's target and comment, and the
# ingress rule after the hub's.
CLOUDFLARE_TUNNEL_NAME = "neutrino-{name}"
CLOUDFLARE_TUNNEL_TARGET = "{tunnel_id}.cfargotunnel.com"
CLOUDFLARE_RECORD_COMMENT = "Neutrino hub"
CLOUDFLARE_INGRESS_FALLBACK = "http_status:404"
# The HTTP statuses a refused token answers with, and the error codes of a
# token Cloudflare cannot read whatever the status: an invalid token (1000),
# invalid request headers (6003), an Authorization header of another shape
# (6111), a missing or invalid token (9106, 9109), an authentication error
# (10000, 10001).
CLOUDFLARE_HTTP_REFUSED = (401, 403)
CLOUDFLARE_REFUSED_CODES = (1000, 6003, 6111, 9106, 9109, 10000, 10001)

# The scheme of the address the way in adds to ``urls``.
CLOUDFLARE_URL_SCHEME = "cf://"

# What cloudflared's metrics name: its connections, and each one's edge
# location with the value 1 for the current one.
CLOUDFLARE_METRIC_CONNECTIONS = "cloudflared_tunnel_ha_connections"
CLOUDFLARE_METRIC_LOCATIONS = "cloudflared_tunnel_server_locations"
CLOUDFLARE_METRICS_TIMEOUT_S = 1.0
CLOUDFLARE_LOG_LINES = 20

# The states, network.md "The Cloudflare Tunnel states".
CLOUDFLARE_STATE_DISABLED = "disabled"
CLOUDFLARE_STATE_NOT_CONFIGURED = "not_configured"
CLOUDFLARE_STATE_VAULT_LOCKED = "vault_locked"
CLOUDFLARE_STATE_CONNECTING = "connecting"
CLOUDFLARE_STATE_CONNECTED = "connected"
CLOUDFLARE_STATE_TOKEN_REFUSED = "token_refused"
CLOUDFLARE_STATE_HOSTNAME_TAKEN = "hostname_taken"
CLOUDFLARE_STATE_FAILED = "failed"

# What an apply changed, as the panel words it.
CLOUDFLARE_CHANGE_STARTED = "cloudflared_started"
CLOUDFLARE_CHANGE_STOPPED = "cloudflared_stopped"

# The coded refusals.
CLOUDFLARE_CODE_TOKEN_REFUSED = "cloudflare_token_refused"
CLOUDFLARE_CODE_HOSTNAME_TAKEN = "cloudflare_hostname_taken"
CLOUDFLARE_CODE_ZONE_UNKNOWN = "cloudflare_zone_unknown"
CLOUDFLARE_CODE_SUBDOMAIN_INVALID = "cloudflare_subdomain_invalid"
CLOUDFLARE_CODE_NO_TOKEN = "cloudflare_no_token"
CLOUDFLARE_CODE_API_FAILED = "cloudflare_api_failed"
CLOUDFLARE_CODE_UNREACHABLE = "cloudflare_unreachable"
CLOUDFLARE_CODE_CLOUDFLARED_MISSING = "cloudflared_missing"
