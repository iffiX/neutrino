"""Fixed values of the cliproxyapi module."""

from neutrino_hub.utils.constants import (
    UTILS_PROGRAM_DIR,
    UTILS_STATE_ROOT,
    carried_program,
)

# What the hub's package carries, what the panel reports and what the
# provisioner would fetch on a machine running from a checkout. The
# packaging reads CLIPROXYAPI_ASSETS below.
CLIPROXYAPI_VERSION = "8.1.43"
# Carried by the hub's package, under the hub's own prefix rather than
# /usr/local, which belongs to whoever administers the machine.
CLIPROXYAPI_BINARY_PATH = carried_program("cli-proxy-api")
# The name the process controller knows the gateway by.
CLIPROXYAPI_SUPERVISED_NAME = "cliproxyapi"
CLIPROXYAPI_DIR = UTILS_STATE_ROOT / "cliproxyapi"
# Where the gateway keeps the accounts somebody signed in. State, not
# configuration: a backup carries ``config/`` and none of this, so a restored
# box signs in again.
CLIPROXYAPI_AUTH_RELATIVE = "cliproxyapi/auth"
CLIPROXYAPI_AUTH_DIR = CLIPROXYAPI_DIR / "auth"

# The gateway's temporary files, in a folder root alone writes. The gateway
# loads a plugin from a copy here when it can write none beside the library.
# Windows gives a program of SYSTEM its own folder for them, SystemTemp, and
# reads none of these variables.
CLIPROXYAPI_TEMPORARY_DIR = CLIPROXYAPI_DIR / "tmp"
CLIPROXYAPI_TEMPORARY_ENV = {
    name: str(CLIPROXYAPI_TEMPORARY_DIR) for name in ("TMPDIR", "TMP", "TEMP")
}

# The plugins' libraries, alone in a folder beside the programs. The gateway
# looks at every library of the folder. Each system's suffix follows the name.
CLIPROXYAPI_PLUGIN_DIR_NAME = "plugins"
CLIPROXYAPI_PLUGIN_DIR = UTILS_PROGRAM_DIR / CLIPROXYAPI_PLUGIN_DIR_NAME
# An empty file under the name of the folder the gateway would make there for
# its copies of the libraries. With it, the copies go into its temporary folder.
CLIPROXYAPI_PLUGIN_COPIES_NAME = ".shadow"
CLIPROXYAPI_PLUGIN_SUFFIXES = {"linux": ".so", "darwin": ".dylib", "windows": ".dll"}

CLIPROXYAPI_UNIT = "neutrino_hub_cliproxyapi.service"
CLIPROXYAPI_DEFAULT_PORT = 8317
# The one address the gateway listens on: the hub's own loopback. Clients and
# managed machines reach it through ``connect`` streams the hub relays.
CLIPROXYAPI_LISTEN_HOST = "127.0.0.1"
CLIPROXYAPI_GENERATED_NAME = "cliproxyapi.yaml"
# How long a conversation keeps its source after its last request.
CLIPROXYAPI_CONVERSATION_TTL = "1h"

CLIPROXYAPI_CLIENT_KEY_BYTES = 24
CLIPROXYAPI_ID_BYTES = 8
# What the hub's own gateway key is named.
CLIPROXYAPI_HUB_KEY_NAME = "hub"
# Client keys are sealed under the vault's data key where they are stored, so
# config/cliproxyapi/cliproxyapi.json carries no key material.
CLIPROXYAPI_CLIENT_KEY_AAD = b"cliproxyapi:client_key"

# The management API: served by the gateway on its own port, loopback callers
# only, unlocked by a key of the hub's own. The sealed key travels with a
# config backup like the agent channel's; the working copy is state. Both
# paths are resolved per call in management_key.py, against the roots as
# they are right now.
CLIPROXYAPI_MANAGEMENT_SEALED_KEY_RELATIVE = "cliproxyapi/management_key.sealed"
CLIPROXYAPI_MANAGEMENT_KEY_RELATIVE = "cliproxyapi/management.key"
CLIPROXYAPI_MANAGEMENT_KEY_AAD = b"cliproxyapi:management_key"

# The gateway's management API, on the gateway's port. An account is a token
# file the gateway writes into the auth directory and reloads without a
# restart, so nothing here goes through an apply.
CLIPROXYAPI_MANAGEMENT_PREFIX = "/v8/management"
CLIPROXYAPI_AUTH_FILES_PATH = f"{CLIPROXYAPI_MANAGEMENT_PREFIX}/credentials"
CLIPROXYAPI_ACCOUNT_REFRESH_PATH = f"{CLIPROXYAPI_AUTH_FILES_PATH}/refresh"
CLIPROXYAPI_AUTH_URL_PATH = f"{CLIPROXYAPI_MANAGEMENT_PREFIX}/oauth/auth-url"
CLIPROXYAPI_AUTH_STATUS_PATH = f"{CLIPROXYAPI_MANAGEMENT_PREFIX}/oauth/status"
CLIPROXYAPI_OAUTH_CALLBACK_PATH = f"{CLIPROXYAPI_MANAGEMENT_PREFIX}/oauth/callback"
CLIPROXYAPI_OAUTH_SESSION_PATH = f"{CLIPROXYAPI_MANAGEMENT_PREFIX}/oauth/session"
# The queue of the requests' usage records; reading it empties it.
CLIPROXYAPI_USAGE_QUEUE_PATH = (
    f"{CLIPROXYAPI_MANAGEMENT_PREFIX}/observability/usage/queue"
)
# The catalog: each channel's model definitions, and the names the gateway
# registers for one account's token file.
CLIPROXYAPI_MODEL_DEFINITIONS_PATH = (
    CLIPROXYAPI_MANAGEMENT_PREFIX + "/routing/model-definitions/{channel}"
)
CLIPROXYAPI_AUTH_FILE_MODELS_PATH = f"{CLIPROXYAPI_AUTH_FILES_PATH}/models"
CLIPROXYAPI_ACCOUNT_TIMEOUT_S = 15
# Fields of an account's token file, its ``priority`` and its ``websockets``
# among them, and the provider whose accounts the hub gives ``websockets``.
CLIPROXYAPI_AUTH_FILE_FIELDS_PATH = f"{CLIPROXYAPI_AUTH_FILES_PATH}/fields"
CLIPROXYAPI_WEBSOCKET_PROVIDER = "codex"
# Pausing and resuming an account, and a request the gateway sends for the
# hub with an account's token and through the account's proxy.
CLIPROXYAPI_AUTH_FILE_STATUS_PATH = f"{CLIPROXYAPI_AUTH_FILES_PATH}/status"
CLIPROXYAPI_API_CALL_PATH = f"{CLIPROXYAPI_MANAGEMENT_PREFIX}/requests/api-call"
# The gateway's list of the plugins it loaded.
CLIPROXYAPI_LOADED_PLUGINS_PATH = f"{CLIPROXYAPI_MANAGEMENT_PREFIX}/plugins"
# What the address of each plugin's own route starts with. The gateway keeps
# the routes its plugins add, and no other, under its first prefix.
CLIPROXYAPI_PLUGINS_PATH = "/v0/management/plugins"
# The incremental plugin's list of the requests it continued.
CLIPROXYAPI_CONTINUED_REQUESTS_ROUTE = "continued-requests"
# How long a quota read through the gateway may take; the gateway's own
# limit on the vendor's answer is 60 seconds.
CLIPROXYAPI_API_CALL_TIMEOUT_S = 75
# The token the gateway puts in place of this word in a request's headers.
CLIPROXYAPI_TOKEN_WORD = "$TOKEN$"
# Each login's quota read: the method, the vendor's usage endpoint, the
# headers and the body (hub_components/ai.md, "Quota on an account row").
CLIPROXYAPI_QUOTA_READS = {
    "claude": (
        "GET",
        "https://api.anthropic.com/api/oauth/usage",
        {"anthropic-beta": "oauth-2025-04-20"},
        "",
    ),
    "codex": ("GET", "https://chatgpt.com/backend-api/wham/usage", {}, ""),
    "kimi": ("GET", "https://api.kimi.com/coding/v1/usages", {}, ""),
    "antigravity": (
        "POST",
        "https://daily-cloudcode-pa.googleapis.com/v1internal:fetchAvailableModels",
        {"Content-Type": "application/json"},
        "{}",
    ),
}
# The header a Codex read names the account by.
CLIPROXYAPI_CODEX_ACCOUNT_HEADER = "ChatGPT-Account-Id"
# A window's name by its length in minutes; any other length is named by
# its minutes.
CLIPROXYAPI_WINDOW_NAMES = {300: "5h", 10080: "7d"}
# The login whose windows the gateway reads from the vendor itself, at a
# refresh of the account.
CLIPROXYAPI_QUOTA_REFRESHED = "devin"
# Where a window's number came from.
CLIPROXYAPI_WINDOW_SIGNAL = "signal"
CLIPROXYAPI_WINDOW_READ = "read"
# The sign-ins the hub starts. Gemini is absent because the binary carries no
# Gemini OAuth flow: a Google model is reached with an API key provider
# instead.
CLIPROXYAPI_LOGIN_KINDS = (
    "anthropic",
    "codex",
    "antigravity",
    "kimi",
    "kimi-ai",
    "xai",
    "meta",
    "copilot",
    "devin",
)
# The gateway's own name of a sign-in, where it is another one.
CLIPROXYAPI_LOGIN_PROVIDERS = {"anthropic": "claude"}

# Usage metering: the collector pops the gateway's per-request queue and
# accumulates under the state root. Days are kept forever; hours carry the
# day series and the health bars; minutes carry the rpm/tpm window.
CLIPROXYAPI_USAGE_RELATIVE = "cliproxyapi/usage.json"
# The sha256 of the YAML the last apply handed the gateway, beside the usage
# store. What the panel compares a fresh render against to know whether the
# running gateway is behind the stored configuration.
CLIPROXYAPI_SERVED_FINGERPRINT_RELATIVE = "cliproxyapi/served_fingerprint.txt"
CLIPROXYAPI_USAGE_POLL_INTERVAL_S = 10
CLIPROXYAPI_USAGE_QUEUE_COUNT = 1000
CLIPROXYAPI_USAGE_HOURS_KEPT = 48
CLIPROXYAPI_USAGE_MINUTES_KEPT = 90

# How long a probed model list answers heartbeats before it is re-asked.
CLIPROXYAPI_SERVED_MODELS_TTL_S = 10.0
# The served model list, beside the usage store. The panel reads it at its
# start.
CLIPROXYAPI_SERVED_MODELS_RELATIVE = "cliproxyapi/served_models.json"
# The machines' engines with their models, beside the usage store. Every
# render of the gateway and every context length computation reads it. The
# two files an earlier version kept them in are removed.
CLIPROXYAPI_ENGINES_RELATIVE = "cliproxyapi/engine_providers.json"
CLIPROXYAPI_ENGINES_RETIRED_RELATIVES = (
    "cliproxyapi/ollama_providers.json",
    "cliproxyapi/ollama_lengths.json",
)
# The last catalog read, beside the usage store. Every context length
# computation reads it.
CLIPROXYAPI_MODEL_CATALOG_RELATIVE = "cliproxyapi/model_catalog.json"
# Each account's last quota read from its vendor, and the last price list
# and exchange rate that passed the hub's checks, beside the usage store.
CLIPROXYAPI_ACCOUNT_QUOTA_RELATIVE = "cliproxyapi/account_quota.json"
CLIPROXYAPI_MODEL_PRICES_RELATIVE = "cliproxyapi/model_prices.json"
CLIPROXYAPI_EXCHANGE_RATE_RELATIVE = "cliproxyapi/exchange_rate.json"
# Each Claude account's Claude Code turns by the hour, beside the usage store,
# and how many days of them are kept.
CLIPROXYAPI_THREAD_TURNS_RELATIVE = "cliproxyapi/thread_turns.json"
CLIPROXYAPI_THREAD_TURNS_DAYS_KEPT = 7
# The prefix a tested source has while its test runs, and the record of that
# source, beside the usage store.
CLIPROXYAPI_TEST_PREFIX = "neutrino_test"
CLIPROXYAPI_TESTED_SOURCE_RELATIVE = "cliproxyapi/tested_source.json"
# How often the catalog is read again, as the gateway downloads a new one.
CLIPROXYAPI_CATALOG_INTERVAL_S = 3 * 3600
# How soon a catalog read that failed at the panel's start is tried again.
CLIPROXYAPI_CATALOG_RETRY_S = 10
# The path of an engine's OpenAI-compatible API after its forward's address.
CLIPROXYAPI_ENGINE_API_PATH = "/v1"
# What the gateway names an OpenAI-compatible entry in its usage records:
# this before the entry's name.
CLIPROXYAPI_COMPATIBLE_PROVIDER_PREFIX = "openai-compatible-"

# A change of keys alone is written into the served file, which the gateway
# watches and reloads without a restart: how long the hub waits for it to
# accept a new key, how often it asks, and, when it never does, how long
# the restart that follows may take to listen again.
CLIPROXYAPI_RELOAD_WAIT_S = 5.0
CLIPROXYAPI_RELOAD_POLL_S = 0.2
CLIPROXYAPI_RESTART_WAIT_S = 10.0
# The answers a gateway gives a key it does not hold.
CLIPROXYAPI_KEY_REFUSED_STATUSES = (401, 403)

CLIPROXYAPI_SUPPORTED_ARCHITECTURES = ("amd64", "arm64")
# The largest release archive a development fetch takes.
CLIPROXYAPI_FETCH_LIMIT_BYTES = 256 * 1024 * 1024
# The vendor's release assets name arm64 the kernel way.
CLIPROXYAPI_ASSET_ARCHITECTURES = {"amd64": "amd64", "arm64": "aarch64"}

CLIPROXYAPI_DOWNLOAD_URL = (
    "https://github.com/router-for-me/CLIProxyAPI/releases/download/"
    "v{version}/CLIProxyAPI_{version}_linux_{asset_arch}.tar.gz"
)
# The asset each system and machine takes from that release, and its hash,
# for every system a hub package is built for.
CLIPROXYAPI_RELEASE_URL = (
    "https://github.com/router-for-me/CLIProxyAPI/releases/download/"
    "v{version}/{asset}"
)
CLIPROXYAPI_ASSETS = {
    ("linux", "amd64"): (
        "CLIProxyAPI_8.1.43_linux_amd64.tar.gz",
        "52d1f57d8ba8d295ca5464180a4f867969d9ea3b4de4d6839d65370ee32f1e3a",  # scan: allow
    ),
    ("linux", "arm64"): (
        "CLIProxyAPI_8.1.43_linux_aarch64.tar.gz",
        "390dee855771640fc4f9e54e80d25d197b8e5a3b3563c4e9294e3f49597a7408",  # scan: allow
    ),
    ("darwin", "amd64"): (
        "CLIProxyAPI_8.1.43_darwin_amd64.tar.gz",
        "9fbfe1ea60a7486a1ea0d6dbb580e6457de02d4031ee81b5555e15669aaec78f",  # scan: allow
    ),
    ("darwin", "arm64"): (
        "CLIProxyAPI_8.1.43_darwin_aarch64.tar.gz",
        "80a650fde854bfc77697a1d97c0cb4341f2f5eb694b2c54b726929f903557e97",  # scan: allow
    ),
    ("windows", "amd64"): (
        "CLIProxyAPI_8.1.43_windows_amd64.zip",
        "eb11a4fe5e6a969ba1ba62172f479fbb18eb77ecdbc5d05b9c1508f9abf03484",  # scan: allow
    ),
}
