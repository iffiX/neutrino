from neutrino_hub.utils.constants import UTILS_DATA_DIR, UTILS_STATE_ROOT

# What a reported or scanned MAC has to look like to be stored on a device:
# six hexadecimal pairs, colon or hyphen separated, in any case. The registry
# lowercases and writes colons on the way in.
DEVICE_MAC_PATTERN = r"^[0-9A-Fa-f]{2}([:-][0-9A-Fa-f]{2}){5}$"
# The id a scan row no device claims is shown under, followed by its MAC. A
# person acting on the row gives it an id of its own.
DEVICE_SCAN_ID_PREFIX = "scan:"
# The directory under ``config/devices/`` holding hand-pinned agent builds;
# the only entry there that is not a device's own directory.
DEVICE_PACKAGES_DIR_NAME = "packages"

DEVICE_LAN_SCAN_TIMEOUT_S = 30
# The widest network a LAN scan covers whole, 256 addresses; of a wider one
# it covers the network of this prefix that holds the hub's own address.
DEVICE_LAN_SCAN_PREFIX_MIN = 24
# How long a machine's last report still stands for what it declared: a
# desktop share outlives the report that made it by this much.
DEVICE_AGENT_ONLINE_WINDOW_S = 30

DEVICE_WOL_PORT = 9
# The address recorded for the hub's own machine, whatever path its agent's
# session takes.
DEVICE_HUB_ADDRESS = "127.0.0.1"
# Pure Python over the network; nothing architecture-bound is installed here.
DEVICE_SUPPORTED_ARCHITECTURES = ("*",)

# What a command reports when the device could not be asked at all: it was
# off, the credentials were refused, the host key had changed. The shell's own
# "command not found" is 127 and a refused connection has no status of its
# own, so one is chosen here — and it is not a failure of the command, which
# is what makes it worth telling apart.
SSH_UNREACHABLE_STATUS = 255

# What an install task ends with when the device answered `uname -s` with
# something other than Linux. Distinct from the installer's own failures (1)
# and from SSH_UNREACHABLE_STATUS.
SSH_UNSUPPORTED_OS_STATUS = 95

# The directory an install over SSH uploads the agent's package into: this
# prefix and a random suffix, made for one install and removed when it ends.
SSH_UPLOAD_DIR_PREFIX = "/tmp/neutrino_agent."

# How a module is installed on a machine, by the method its platform entry
# names (design/agent/module_install.md, "Install methods"): the agent's own
# package, software the system holds, the system's package manager, the hub's
# cache, or container images.
DEVICE_METHOD_AGENT = "agent"
DEVICE_METHOD_BUILTIN = "builtin"
DEVICE_METHOD_SYSTEM = "system"
DEVICE_METHOD_HUB = "hub"
DEVICE_METHOD_CONTAINER = "container"
# The version a system entry names: the system's own.
DEVICE_SYSTEM_VERSION = "system"
# The systems a platform key starts with.
DEVICE_PLATFORM_OS = ("linux", "windows", "darwin")
# The artifact kinds the hub's cache fetches, those of them kept under a
# directory of their own, and the two kinds the machine fetches itself.
DEVICE_ARTIFACT_FILE_KINDS = (
    "tar_gz",
    "zip",
    "dmg",
    "nsis",
    "binary",
    "appimage",
    "msi",
    "pkg",
    "inno",
    "tar_zst",
    "raw_zst",
)
DEVICE_ARTIFACT_DIRECTORY_KINDS = ("msi", "pkg", "inno", "tar_zst", "raw_zst")
# The kinds kept as one program where the module's page puts it, with no
# directory: a release binary and an AppImage.
DEVICE_ARTIFACT_PROGRAM_KINDS = ("binary", "appimage")
# The kind that names ``member``, the folder a macOS disk image holds the
# program in.
DEVICE_ARTIFACT_KIND_DMG = "dmg"
# The kind of an npm package's tarball, which a hub artifact on the npm set
# names.
DEVICE_ARTIFACT_KIND_TAR_GZ = "tar_gz"
DEVICE_ARTIFACT_KIND_NPM = "npm"
DEVICE_ARTIFACT_KIND_IMAGE = "image"
# The kind whose ``member`` names the folder of a zip whose files it places
# in another artifact's directory.
DEVICE_ARTIFACT_KIND_ZIP = "zip"
# A lock of Python packages, a file of the hub's own package beside the
# module's manifest, under ``<module>/<version>/``. The machine's uv fetches
# each file the lock names from the sets the artifact names.
DEVICE_ARTIFACT_KIND_UV_LOCK = "uv_lock"
# A source set's name, and a variable its ecosystem's tools read the
# address from (design/agent/module_install.md, "Source sets").
DEVICE_SOURCE_SET_NAME_PATTERN = r"[a-z][a-z0-9_]*"
DEVICE_SOURCE_SET_VARIABLE_PATTERN = r"[A-Za-z_][A-Za-z0-9_]*"
# The state's section of the source sets its recipes name.
DEVICE_SOURCE_SETS_KEY = "source_sets"
# The keys each kind of release feed names beside ``kind`` and ``sources``.
DEVICE_FEED_KEYS = {
    "github": ("repository", "tag"),
    "vscode_update": ("platform",),
    "oci": ("repository", "tag"),
    "npm": ("package",),
    "cursor_download": ("platform",),
    "zcode_cdn": ("platform", "page"),
}
# The keys a feed may name beside them: ``min_release``, the lowest dotted
# number the first feed lists, on every kind; an npm feed's
# ``is_prerelease_listed``, whether it lists versions before a release; and a
# ``vscode_update`` feed's ``artifact``, the name of the one artifact it
# answers for, where its entry names several.
DEVICE_FEED_MIN_RELEASE_KEY = "min_release"
DEVICE_FEED_PRERELEASE_KEY = "is_prerelease_listed"
DEVICE_FEED_ARTIFACT_KEY = "artifact"
DEVICE_FEED_OPTIONAL_KEYS = {
    "github": (DEVICE_FEED_MIN_RELEASE_KEY,),
    "vscode_update": (DEVICE_FEED_MIN_RELEASE_KEY, DEVICE_FEED_ARTIFACT_KEY),
    "oci": (DEVICE_FEED_MIN_RELEASE_KEY,),
    "npm": (DEVICE_FEED_MIN_RELEASE_KEY, DEVICE_FEED_PRERELEASE_KEY),
    "cursor_download": (DEVICE_FEED_MIN_RELEASE_KEY,),
    "zcode_cdn": (DEVICE_FEED_MIN_RELEASE_KEY,),
}

# The agent module cache: the files a module's installer fetches for managed
# machines, each named by its digest. The ceiling exists so a source serving
# something endless cannot fill the hub's disk; Podman's machine image for
# applehv runs past 1 GB.
AGENT_MODULE_CACHE_DIR = UTILS_STATE_ROOT / "agent_module_cache"
AGENT_MODULE_FETCH_LIMIT_BYTES = 2 * 1024 * 1024 * 1024
# A ``package`` stream's progress line is written every this many percent, or
# after this many seconds when the percent moves slower.
AGENT_MODULE_PROGRESS_PERCENT_STEP = 5
AGENT_MODULE_PROGRESS_INTERVAL_S = 2.0
# A file the hub's cache makes from an upstream file of the same version
# (design/agent/module_install.md, "A file the hub makes"): the recipes, the
# folder each made tarball holds its files under, and the record of each made
# file's digest by its upstream file's digest, in the cache's directory.
DEVICE_RECIPE_OPENIDEA_FRONTEND = "openidea_frontend"
DEVICE_RECIPE_OPENIDEA_SERVER = "openidea_server"
DEVICE_RECIPES = (DEVICE_RECIPE_OPENIDEA_FRONTEND, DEVICE_RECIPE_OPENIDEA_SERVER)
DEVICE_MADE_TOP_DIRECTORY = "dist"
AGENT_MODULE_MADE_RECORD_NAME = "made.json"
# The desktop program in OpenIDEA's deb that holds the front end, and the
# most bytes one of its files decodes to.
DEVICE_OPENIDEA_PROGRAM_MEMBER = "usr/bin/openidea"
DEVICE_OPENIDEA_ASSET_LIMIT_BYTES = 256 * 1024 * 1024
# The program OpenIDEA's server files hold, and what a Windows file's name
# holds.
DEVICE_OPENIDEA_SERVER_NAME = "openidea-server"
DEVICE_OPENIDEA_SERVER_WINDOWS_MARK = "-windows-"

# The hub's own agent packages, which are not third-party modules: the hub's
# package lands the one of its own platform here, and every other platform is
# fetched from the release the manifest names. A file is named the way the
# release publishes it, so one name addresses a package here, in the manifest
# and in the release.
AGENT_PACKAGE_CACHE_DIR = UTILS_STATE_ROOT / "agent_cache"

# The retry marks a press on a failed module puts into a device's state: one
# per module and device, under the state root, and the key each takes in the
# state. A mark is this many random bytes, written in hex.
DEVICE_RETRY_MARKS_PATH = UTILS_STATE_ROOT / "device_retry_marks.json"
DEVICE_RETRY_MARK_KEY = "retry_mark"
DEVICE_RETRY_MARK_BYTES = 8
# The press on a conflict's removal: its mark is kept beside the retry marks
# under the module's name and this suffix, and goes into the module's entry
# under this key (agent.md, "Parallel, never take over").
DEVICE_CONFLICT_MARK_SUFFIX = "/conflict"
DEVICE_CONFLICT_MARK_KEY = "conflict_mark"
# The ids of the data paths an uninstall deletes, kept in the module's entry
# of modules.json beside ``want: absent`` and sent in its entry of the state
# (module_install.md, "What an uninstall removes").
DEVICE_DELETE_KEY = "delete"
# The key of the mark a module the hub took over carries, in ``modules.json``
# and in its entry of the state, until the person's first press on it.
DEVICE_TAKEN_OVER_KEY = "is_taken_over"
# The key of a module's automatic update switch in ``modules.json``, and the
# catalog category whose modules have it on where the key is absent.
DEVICE_AUTO_UPDATE_KEY = "is_auto_update"
DEVICE_AUTO_UPDATE_CATEGORY = "ai_agent"
# The key of a machine's chosen components of a module in ``modules.json``
# and in the module's recipe, and the key of the recipe's shortcuts.
DEVICE_COMPONENTS_KEY = "components"
DEVICE_DESKTOPS_KEY = "desktops"
# What a component's id looks like.
DEVICE_COMPONENT_PATTERN = r"[a-z][a-z0-9_]*"
# The capabilities a module row names, in the order its chip lists them: a
# command on each enabled account's ``PATH``, a published app entry, and a
# program with a window and a shortcut.
DEVICE_CAPABILITY_CLI = "cli"
DEVICE_CAPABILITY_NETWORK_APP = "network_app"
DEVICE_CAPABILITY_DESKTOP = "desktop"
DEVICE_CAPABILITIES = (
    DEVICE_CAPABILITY_CLI,
    DEVICE_CAPABILITY_NETWORK_APP,
    DEVICE_CAPABILITY_DESKTOP,
)
# The key of the platform tuple an agent reports whether the machine has a
# desktop under.
DEVICE_PLATFORM_DESKTOP_KEY = "has_desktop"

# Per platform key, ``{name, url, sha256, size}``. Stamped by the build that
# seeded the cache: a release names every platform it publishes, with the URL
# and the hash of each, and a local build names the one it seeded alone, which
# is what makes another platform refuse rather than reach for a file nobody
# published.
AGENT_PACKAGE_MANIFEST_NAME = "agent_packages.json"
AGENT_PACKAGE_MANIFEST_PATH = UTILS_DATA_DIR / AGENT_PACKAGE_MANIFEST_NAME

# The largest agent package the hub takes from a release site; it exists so a
# source serving something endless cannot fill the hub's disk.
AGENT_PACKAGE_FETCH_LIMIT_BYTES = 256 * 1024 * 1024

# What each artifact kind starts with, so a page served in a file's place is
# never kept: a Windows Installer package, a macOS installer package, a gzip
# stream, a zip, a release binary (ELF, a 64-bit Mach-O or PE), a zstd frame,
# an NSIS and an Inno Setup installer, each a PE program, and an AppImage, an
# ELF program.
AGENT_MODULE_PACKAGE_MAGIC = {
    "msi": (b"\xd0\xcf\x11\xe0",),
    "pkg": (b"xar!",),
    "tar_gz": (b"\x1f\x8b",),
    "zip": (b"PK\x03\x04",),
    "binary": (b"\x7fELF", b"\xcf\xfa\xed\xfe", b"MZ"),
    "tar_zst": (b"\x28\xb5\x2f\xfd",),
    "raw_zst": (b"\x28\xb5\x2f\xfd",),
    "nsis": (b"MZ",),
    "inno": (b"MZ",),
    "appimage": (b"\x7fELF",),
}
# What a kind's head holds past its magic, by offset. An AppImage of type 2
# marks its ELF header with ``AI`` and 2 at byte 8. A plain ELF header holds
# padding there.
AGENT_MODULE_PACKAGE_MARK = {"appimage": (8, b"AI\x02")}
# What a kind's last bytes start with where its head names nothing: a macOS
# disk image ends with its 512-byte trailer, which opens with ``koly``.
AGENT_MODULE_PACKAGE_TAIL_MAGIC = {"dmg": b"koly"}
AGENT_MODULE_PACKAGE_TAIL_BYTES = 512

# The six kinds of device module the description table sorts every module
# into: carried by the agent's own package, installed from the system's own
# sources, a service with a system account of its own, a program run as a
# person's account, container images run on the Containers module, and a
# command line program per account.
DEVICE_MODULE_KIND_AGENT = "agent"
DEVICE_MODULE_KIND_SYSTEM_PACKAGE = "system_package"
DEVICE_MODULE_KIND_SERVICE_ACCOUNT = "service_account"
DEVICE_MODULE_KIND_ACCOUNT_PROGRAM = "account_program"
DEVICE_MODULE_KIND_CONTAINER = "container"
DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM = "command_line_program"
DEVICE_MODULE_KINDS = (
    DEVICE_MODULE_KIND_AGENT,
    DEVICE_MODULE_KIND_SYSTEM_PACKAGE,
    DEVICE_MODULE_KIND_SERVICE_ACCOUNT,
    DEVICE_MODULE_KIND_ACCOUNT_PROGRAM,
    DEVICE_MODULE_KIND_CONTAINER,
    DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
)
# The words a module row's two chips read (module_install.md, "The source
# chip and the kind chip"): who installs, updates and removes the software,
# by the install method of the machine's entry, and whether the module runs
# once for the whole system, once for each enabled account, or only when a
# person runs it.
DEVICE_SOURCE_AGENT = "agent"
DEVICE_SOURCE_SYSTEM = "system"
DEVICE_SOURCE_UPSTREAM = "upstream"
DEVICE_SOURCE_CONTAINER = "container"
DEVICE_KIND_SYSTEM_SERVICE = "system_service"
DEVICE_KIND_ACCOUNT_SERVICE = "account_service"
DEVICE_KIND_PROGRAM = "program"
# The accounts a module serves (agent/accounts.md, "Which modules serve
# which accounts"): one instance or record per enabled account, a tie to the
# machine's default account, or nothing that runs as a person's account.
DEVICE_SERVES_SEVERAL = "several"
DEVICE_SERVES_ONE = "one"
DEVICE_SERVES_NONE = "none"
# The panel the Modules page draws every program run as an account with;
# every other module is drawn by a panel named after it.
DEVICE_MODULE_PANEL_INSTANCES = "instances"
# The key an instance of a program run as an account holds its vault login
# under, the login a Windows machine runs the instance as.
DEVICE_INSTANCE_LOGIN_KEY = "login_id"

# The modules a device hosts from the hub's desired state, in the order the
# agent applies them, the SSH server the agent carries among them. One file
# per module under the device's directory.
DEVICE_MODULE_NAMES = (
    "samba",
    "ssh_server",
    "gitea",
    "ollama",
    "comfyui",
    "podman",
    "hermes_webui",
    "ayakaleaf",
    "astrbot",
    "vscode",
    "vs_codium",
    "code_server",
    "cloudcli",
    "codeg",
    "dsh",
    "codebuddy_code",
    "kimi_code",
    "claude_code",
    "codex",
    "opencode",
    "grok_build",
    "minimax_code",
    "qoder_cli",
    "copilot_cli",
    "gemini_cli",
    "pi",
    "agy",
    "grok_build_desktop",
    "zcode",
    "openidea",
    "siyuan",
)
# The directory under ``config/`` that holds one directory per device.
DEVICE_CONFIG_DIR_NAME = "devices"
# What ``config/devices/<id>/modules.json`` is called, and the per-module
# files beside it. A device directory is named by the device's id.
DEVICE_MODULES_FILE = "modules.json"
DEVICE_RDP_FILE = "rdp.json"
DEVICE_GITEA_SECRETS_FILE = "gitea_secrets.json"  # scan: allow
# The machine's available accounts, the account layer's one form per account
# (agent/accounts.md, "Available accounts"): the name the file takes beside
# the modules' own, the key naming the machine's default account, and each
# row's fields.
DEVICE_ACCOUNTS_NAME = "accounts"
DEVICE_ACCOUNTS_FILE = f"{DEVICE_ACCOUNTS_NAME}.json"
DEVICE_DEFAULT_ACCOUNT_KEY = "default_account"
# The default account setup asked for the hub's own machine, kept under the
# state root until that machine's first report that lists it (files.md).
DEVICE_SETUP_DEFAULT_ACCOUNT_PATH = UTILS_STATE_ROOT / "setup_default_account.json"
DEVICE_SETUP_DEFAULT_ACCOUNT_MODE = 0o600
# A Windows account's password, stored as a vault login of this kind under
# this field, and named after the machine and the account.
DEVICE_LOGIN_KIND = "login"
DEVICE_LOGIN_PASSWORD_FIELD = "password"
DEVICE_LOGIN_NAME = "{device} / {account}"
DEVICE_ACCOUNT_FIELDS = (
    "account",
    "login_id",
    "share_path",
    "shell_path",
    "tool_configs",
)
# The key the machine's AI tools setting takes in the state and in the
# retry marks; the setting itself is each account's rows.
DEVICE_AI_TOOLS_NAME = "ai_tools"
# The 0.5 file of the machine-wide AI tools setting, read once at the first
# start to move its switch onto each account.
DEVICE_AI_TOOLS_FILE = f"{DEVICE_AI_TOOLS_NAME}.json"
# The files a device directory may hold that are not a module's own.
DEVICE_DIR_FILES = (
    DEVICE_MODULES_FILE,
    DEVICE_RDP_FILE,
    DEVICE_GITEA_SECRETS_FILE,
    DEVICE_ACCOUNTS_FILE,
)
# The key an account-layer module's file holds its enabled accounts under,
# and the one its records of accounts disabled since keep their secrets
# under, so a toggle keeps a login a browser or a client holds.
DEVICE_ENABLED_ACCOUNTS_KEY = "accounts"
DEVICE_DISABLED_ACCOUNTS_KEY = "disabled"

# A local engine's key, sealed in its module's file, which the gateway sends
# it; and how long after a new control connection to the transport a machine
# that has not reported has its engines taken out of the gateway.
DEVICE_ENGINE_KEY_KEY = "engine_key_sealed"  # scan: allow
DEVICE_ENGINE_KEY_AAD = b"device_engine:key"
DEVICE_ENGINE_KEY_BYTES = 32
DEVICE_ENGINE_OFFLINE_AFTER_S = 30.0
# The module whose configuration is the hub's own secrets and nothing the
# machine can be read for.
DEVICE_GITEA_MODULE = "gitea"
# Ollama: its configuration is its settings, and the hub reads and changes
# its models through Ollama's own API at the port its machine reports, reached
# by a forward of the hub's transport on the hub's loopback.
DEVICE_OLLAMA_MODULE = "ollama"
# The settings: how long a model a request loaded stays in memory, as
# ``OLLAMA_KEEP_ALIVE`` spells it with ``-1`` for never, and its default;
# the most tokens each request to a loaded model holds, its least and most
# value and its default; how many requests a loaded model answers at once and
# its default; and the key of the GPUs the server uses. ``kept_models``, the
# models a person loaded, stays in the file and never reaches the machine.
DEVICE_OLLAMA_KEEP_ALIVE_CHOICES = ("5m", "30m", "1h", "4h", "-1")
DEVICE_OLLAMA_KEEP_ALIVE_DEFAULT = "30m"
DEVICE_OLLAMA_KEEP_ALIVE_KEY = "keep_alive"
DEVICE_OLLAMA_CONTEXT_LENGTH_MIN = 4096
DEVICE_OLLAMA_CONTEXT_LENGTH_MAX = 262144
DEVICE_OLLAMA_CONTEXT_LENGTH_DEFAULT = 65536
DEVICE_OLLAMA_CONTEXT_LENGTH_KEY = "context_length"
DEVICE_OLLAMA_ANSWERS_CHOICES = (1, 2, 4)
DEVICE_OLLAMA_ANSWERS_DEFAULT = 1
DEVICE_OLLAMA_ANSWERS_KEY = "answers"
DEVICE_OLLAMA_GPUS_KEY = "gpus"
DEVICE_OLLAMA_KEPT_MODELS_KEY = "kept_models"
# How often a machine that keeps a model has its ``/api/ps`` read for one
# its Ollama lost, how long a failed load waits before it is tried again,
# and how long a load may take.
DEVICE_OLLAMA_KEPT_READ_INTERVAL_S = 10.0
DEVICE_OLLAMA_KEPT_RETRY_S = 300.0
DEVICE_OLLAMA_LOAD_TIMEOUT_S = 600.0
# A model's name as the pull form takes it: a letter or a digit first, then
# letters, digits and ``._-:/``, 200 characters at most.
DEVICE_OLLAMA_MODEL_NAME_PATTERN = r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}"
# How long a call to Ollama's API waits for an answer, and how long a pull
# waits for its next line before it fails.
DEVICE_OLLAMA_CALL_TIMEOUT_S = 10.0
DEVICE_OLLAMA_PULL_READ_TIMEOUT_S = 300.0
# The seconds a pull's speed is measured over.
DEVICE_OLLAMA_SPEED_WINDOW_S = 5.0
# The states of a pull in the queue.
DEVICE_OLLAMA_PULL_QUEUED = "queued"
DEVICE_OLLAMA_PULL_RUNNING = "running"
DEVICE_OLLAMA_PULL_FAILED = "failed"
# ComfyUI: one service per machine. Its file under the device's directory
# holds the forwarder's token secret, which the hub generates once and keeps
# sealed, and the settings: the PyTorch build the venv's lock holds and how
# long a loaded model stays in memory with no job.
DEVICE_COMFYUI_MODULE = "comfyui"
DEVICE_COMFYUI_SECRET_KEY = "secret_sealed"  # scan: allow
DEVICE_COMFYUI_SECRET_AAD = b"device_comfyui:secret"
DEVICE_COMFYUI_SECRET_BYTES = 32
DEVICE_COMFYUI_TORCH_BUILD_KEY = "torch_build"
DEVICE_COMFYUI_IDLE_UNLOAD_KEY = "idle_unload"
# The PyTorch builds in the order of the module's page. Install picks the
# first of the first three whose vendor has a card in the machine's last
# report and whose lock the machine's entry holds, else ``cpu``. An Intel
# card counts only when its name holds the word ``Arc``.
DEVICE_COMFYUI_TORCH_BUILDS = ("nvidia", "amd", "intel", "cpu")
DEVICE_COMFYUI_TORCH_BUILD_CPU = "cpu"
DEVICE_COMFYUI_INTEL_BUILD = "intel"
DEVICE_COMFYUI_INTEL_CARD_PATTERN = r"\barc\b"
# The idle unload times, ``-1`` for never, and the default.
DEVICE_COMFYUI_IDLE_UNLOAD_CHOICES = ("5m", "30m", "1h", "4h", "-1")
DEVICE_COMFYUI_IDLE_UNLOAD_DEFAULT = "30m"
# The command line programs whose MCP server lists name comfy-mcp, in the
# description table's order.
DEVICE_COMFYUI_TOOL_MODULES = ("claude_code", "codex", "opencode")
# The account ComfyUI's service runs as on each system, the one an App
# share's visitor uses the page as.
DEVICE_COMFYUI_USERS = {
    "linux": "neutrino_comfyui",
    "darwin": "neutrino_comfyui",
    "windows": "neutrino_comfyui",
}
# The shared models folder on each system, under the agent's state root
# (agent/modules/comfyui.md, "The shared folders"), written as an uninstall
# line's ``{data_dir}`` is.
DEVICE_COMFYUI_MODELS_DIRS = {
    "linux": "/var/lib/neutrino/agent/comfyui_data/data/models/",
    "darwin": (
        "/Library/Application Support/Neutrino/agent/state/comfyui_data/data/models/"
    ),
    "windows": ("%ProgramData%\\Neutrino\\agent\\state\\comfyui_data\\data\\models\\"),
}
# The system a machine that has not reported one takes the account and the
# folder of.
DEVICE_COMFYUI_DEFAULT_OS = "linux"
# VS Code in the browser. Each instance in its file under the device's
# directory holds, beside its account and port, two keys the hub keeps there:
# its connection token sealed under the vault's data key, and the vault login
# a Windows machine runs it as. A token's seal is bound to what it opens, and
# a fresh token is this many random bytes.
DEVICE_VSCODE_MODULE = "vscode"
DEVICE_VSCODE_TOKEN_KEY = "token_sealed"  # scan: allow
DEVICE_VSCODE_TOKEN_AAD = b"device_vscode:token"
DEVICE_VSCODE_TOKEN_BYTES = 24
# When the person accepted Microsoft's VS Code Server license terms for the
# machine, an ISO 8601 time in the same file; absent until they do. The
# address of those terms, as the VS Code CLI names it.
DEVICE_VSCODE_TERMS_KEY = "terms_accepted_at"
DEVICE_VSCODE_TERMS_URL = "https://aka.ms/vscode-server-license"
# CloudCLI, once per account. Each instance in its file holds, beside its
# account and port, the vault login a Windows machine runs it as and two
# secrets the hub generates once and keeps sealed: the password CloudCLI's
# administrator signs in with, and the secret the instance's tokens are
# signed with.
DEVICE_CLOUDCLI_MODULE = "cloudcli"
DEVICE_CLOUDCLI_PASSWORD_KEY = "web_password_sealed"  # scan: allow
DEVICE_CLOUDCLI_SECRET_KEY = "token_secret_sealed"  # scan: allow
DEVICE_CLOUDCLI_PASSWORD_AAD = b"device_cloudcli:web_password"
DEVICE_CLOUDCLI_SECRET_AAD = b"device_cloudcli:token_secret"
DEVICE_CLOUDCLI_SECRET_BYTES = 32
# The rows of an account's AI tools by the key each takes in its
# ``tool_configs`` (agent/accounts.md, "Available accounts"): the Coding
# agent tab's tools in cc-switch's own order, then the Other apps tab's.
DEVICE_AI_CODING_TOOLS = (
    "claude",
    "claude_desktop",
    "codex",
    "gemini",
    "grokbuild",
    "opencode",
    "openclaw",
    "hermes",
    "pi",
    "mcode",
    "kimi",
    "dsh",
    "agy",
    "omp",
    "copilot",
    "workbuddy",
    "codebuddy",
    "zcode",
    "qoder",
)
DEVICE_AI_OTHER_APPS = ("siyuan", "hermes_webui", "ayakaleaf", "astrbot")
# The rows a module's own configuration carries to the agent: never in the
# state's ai_tools section, which names the tools cc-switch switches.
DEVICE_AI_MODULE_ROWS = ("dsh", "siyuan", "hermes_webui", "ayakaleaf", "astrbot")
DEVICE_AI_SWITCHED_TOOLS = tuple(
    tool for tool in DEVICE_AI_CODING_TOOLS if tool not in DEVICE_AI_MODULE_ROWS
)
# The choices of each row: Claude Code's four role slots, Codex's model and
# reasoning effort, none for DeepSeek Harness, SiYuan, Hermes WebUI and
# AstrBot, and every other row's model.
DEVICE_AI_CLAUDE_SLOTS = ("default", "opus", "sonnet", "haiku")
DEVICE_AI_ENABLED_KEY = "is_enabled"
DEVICE_AI_MODEL_KEY = "model"
DEVICE_AI_REASONING_EFFORT_KEY = "model_reasoning_effort"
DEVICE_AI_REASONING_EFFORTS = ("minimal", "low", "medium", "high")
# Claude Code's switch: whether it keeps its prompt cache one hour where a
# signed-in Claude account serves it. A row holds it only while it is off.
DEVICE_AI_CACHE_AUTOMATIC_KEY = "is_cache_time_automatic"
# What the agent is sent of it: whether Claude Code asks for one hour.
DEVICE_AI_HOUR_CACHE_KEY = "has_hour_cache"
DEVICE_AI_OWN_CHOICES = {
    "claude": DEVICE_AI_CLAUDE_SLOTS,
    "codex": (DEVICE_AI_MODEL_KEY, DEVICE_AI_REASONING_EFFORT_KEY),
    "dsh": (),
    "siyuan": (),
    "hermes_webui": (),
    "astrbot": (),
}
DEVICE_AI_TOOL_CONFIG_KEYS = {
    row: DEVICE_AI_OWN_CHOICES.get(row, (DEVICE_AI_MODEL_KEY,))
    for row in DEVICE_AI_CODING_TOOLS + DEVICE_AI_OTHER_APPS
}
# The tool row each command line program's tab reads as the account's AI tools.
DEVICE_AI_PROGRAM_TOOLS = {
    "claude_code": "claude",
    "codex": "codex",
    "opencode": "opencode",
    "grok_build": "grokbuild",
    "minimax_code": "mcode",
    "qoder_cli": "qoder",
    "copilot_cli": "copilot",
    "gemini_cli": "gemini",
    "pi": "pi",
    "agy": "agy",
}
# The account switch of 0.6.4, and the rows a row with it on comes up with
# on: on every account, and on the default account beside them.
DEVICE_AI_LEGACY_SWITCH_KEY = "is_ai_tools_enabled"
DEVICE_AI_LEGACY_ROWS = ("claude", "codex", "gemini", "opencode", "dsh", "siyuan")
DEVICE_AI_LEGACY_DEFAULT_ROWS = ("hermes_webui", "ayakaleaf", "astrbot")
# The program the agent runs as each account to switch its AI tools, which
# the hub pins in data/manifests/cc_switch.json and serves on the package
# stream.
DEVICE_AI_SWITCHER_NAME = "cc_switch"
# code-server, once per account. Each instance in its file holds, beside its
# account and port, the secret its tokens are signed with, which the hub
# generates once and keeps sealed.
DEVICE_CODE_SERVER_MODULE = "code_server"
# The three modules the agent's package carries, each composed from its own
# file under the device's directory and sent to every managed device. The
# Terminal module's file holds its enabled accounts, and so does the SSH
# server's, whose ``want`` is running while it enables one; the Remote
# desktop module's switch is its ``want``: running while on, stopped while
# off.
DEVICE_TERMINAL_MODULE = "terminal"
DEVICE_REMOTE_DESKTOP_MODULE = "remote_desktop"
DEVICE_SSH_SERVER_MODULE = "ssh_server"
# The code of an instance run in its account's desktop session while the
# account is not signed in at the machine's desktop: its entry stays listed,
# unhealthy.
DEVICE_ACCOUNT_SIGNED_OUT_CODE = "account_not_signed_in"
DEVICE_AGENT_MODULES = (
    DEVICE_TERMINAL_MODULE,
    DEVICE_REMOTE_DESKTOP_MODULE,
    DEVICE_SSH_SERVER_MODULE,
)
# The system whose accounts start a process only with their password, so
# every feature of an account there is sent the account's login.
DEVICE_PASSWORD_OS = "windows"
# The shape of an account name a machine reports: at most 256 characters,
# none of them a control character, and no ``-`` first. On Linux and macOS
# no white space but a space and none of the characters that end a
# configuration word, open a shell expansion or separate a path; on Windows
# any printable name with none of the characters Windows refuses in one.
DEVICE_ACCOUNT_CHARS_MAX = 256
DEVICE_ACCOUNT_REFUSED_PATTERN = r"[^\S ]|[#\"'`$\\%/]"
DEVICE_WINDOWS_ACCOUNT_REFUSED_CHARS = '"/\\[]:;|=,+*?<>'
# A module's per-account data directory on each system (module_template.md,
# "Disk layout"). An uninstall line's ``{data_dir}`` names it. A machine that
# has not reported its system takes the Linux one.
DEVICE_ACCOUNT_DATA_DIRS = {
    "linux": "~/.local/share/neutrino/agent/{module}/",
    "darwin": "~/Library/Application Support/Neutrino/agent/{module}/",
    "windows": "%LOCALAPPDATA%\\Neutrino\\agent\\{module}\\",
}
DEVICE_ACCOUNT_DATA_DIR_DEFAULT_OS = "linux"
# The file share's SMB user of an enabled account (agent.md, "The file
# share's accounts"): ``neutrino_<account>`` on every system, cut to 20
# characters on Windows; its generated password, 24 random bytes in
# base64url, sealed in samba.json under this key.
DEVICE_SAMBA_MODULE = "samba"
DEVICE_SAMBA_USER_PREFIX = "neutrino_"
DEVICE_SAMBA_USER_CHARS_MAX = 20
DEVICE_SAMBA_USER_CUT_OS = ("windows",)
# The folder shares in samba.json, each ``{name, path, accounts}``, the
# accounts among the enabled ones (file_share.md). A name is 1 to 64
# letters, digits, ``-``, ``_`` and ``.``, none of smb.conf's own sections,
# compared without case.
DEVICE_SAMBA_SHARES_KEY = "shares"
DEVICE_FOLDER_SHARE_NAME_PATTERN = r"[A-Za-z0-9._-]{1,64}"
DEVICE_FOLDER_SHARE_RESERVED_NAMES = ("global", "homes", "printers")
DEVICE_SAMBA_PASSWORD_KEY = "password_sealed"  # scan: allow
DEVICE_SAMBA_PASSWORD_AAD = b"device_samba:password"
DEVICE_SAMBA_PASSWORD_BYTES = 24
# The SSH server's key for an enabled account, one Ed25519 pair per account
# and machine: the private half sealed in ssh_server.json under this key,
# the public half the instance's one authorized key.
DEVICE_SSH_SERVER_KEY_KEY = "private_key_sealed"  # scan: allow
DEVICE_SSH_SERVER_KEY_AAD = b"device_ssh_server:private_key"
DEVICE_SSH_SERVER_KEY_COMMENT = "neutrino"
# Where the module versions feature keeps the publishers' feeds as last read
# (module_install.md, "Module versions"), how often it reads them, how soon
# it reads again while a module with a feed holds no list and the most that
# wait doubles to, how long a feed's read waits for data at each wait, and
# what a feed answer may weigh.
DEVICE_MODULE_RELEASES_PATH = UTILS_STATE_ROOT / "module_releases.json"
DEVICE_MODULE_RELEASES_INTERVAL_S = 24 * 60 * 60
DEVICE_MODULE_RELEASES_RETRY_S = 60
DEVICE_MODULE_RELEASES_RETRY_MAX_S = 60 * 60
DEVICE_MODULE_RELEASES_WAIT_S = 30.0
DEVICE_MODULE_RELEASES_VERSIONS_MAX = 50
# A GitHub feed's listing names every asset of 100 releases: 15 MB for Gitea.
DEVICE_MODULE_RELEASES_LISTING_LIMIT_BYTES = 32 * 1024 * 1024
# The systems whose containers run in an account's Podman machine; only these
# are sent the Run settings, ``machine`` in ``podman.json``.
DEVICE_PODMAN_MACHINE_OS = ("windows", "darwin")
DEVICE_PODMAN_MACHINE_KEY = "machine"
# A manifest's ``memory_mib`` against the Run settings' whole GiB.
DEVICE_MIB_PER_GIB = 1024
# The key a guest_account module's state holds its guests under, and the
# fields of each guest.
DEVICE_GUESTS_KEY = "guests"
DEVICE_GUEST_FIELDS = ("account", "email", "password", "secret")
# The Containers module, which runs every container module's containers; the
# key its state holds them under, the start of every name the hub keeps for
# them, and the declared containers' key in ``podman.json``.
DEVICE_PODMAN_MODULE = "podman"
DEVICE_HUB_CONTAINERS_KEY = "hub_containers"
DEVICE_HUB_CONTAINER_PREFIX = "neutrino_"
# The longest stop timeout a hub container may name, as the agent takes it,
# and the highest exit code there is.
DEVICE_HUB_CONTAINER_STOP_MAX_S = 3600
DEVICE_HUB_CONTAINER_EXIT_CODE_MAX = 255
DEVICE_PODMAN_CONTAINERS_KEY = "containers"
# The key a container module that uses the AI gateway keeps its own gateway
# key under, in its file under the device's directory: the key's record,
# sealed as the gateway's own keys are, and labelled
# ``device/<device>/<module>``.
DEVICE_MODULE_GATEWAY_KEY = "gateway_key"
DEVICE_MODULE_GATEWAY_LABEL = "device/{device}/{module}"
# Where a container reaches the AI gateway: the agent's forward on a managed
# machine, the gateway's own port on the hub's machine, relayed to the
# container.
DEVICE_CONTAINER_GATEWAY_URL = "http://host.containers.internal:{port}"
DEVICE_CONTAINER_GATEWAY_FORWARD_PORT = 8317
# Hermes WebUI: two hub containers, the agent's gateway and the webui. Its
# file under the device's directory holds two secrets the hub generates once
# and keeps sealed, the token secret and the webui's password, and the
# module's gateway key; the forwarder's port is the agent's.
DEVICE_HERMES_WEBUI_MODULE = "hermes_webui"
DEVICE_HERMES_WEBUI_SECRET_KEY = "secret_sealed"  # scan: allow
DEVICE_HERMES_WEBUI_PASSWORD_KEY = "password_sealed"  # scan: allow
DEVICE_HERMES_WEBUI_SECRET_AAD = b"device_hermes_webui:secret"
DEVICE_HERMES_WEBUI_PASSWORD_AAD = b"device_hermes_webui:password"
DEVICE_HERMES_WEBUI_SECRET_BYTES = 32
# Its two containers, the images they run by artifact name, and what each
# mounts and is given. Both images rename their user to uid and gid 1024,
# and the webui's 8787 is the port its forwarder serves.
DEVICE_HERMES_WEBUI_AGENT_CONTAINER = "neutrino_hermes_webui_agent"
DEVICE_HERMES_WEBUI_WEBUI_CONTAINER = "neutrino_hermes_webui"
DEVICE_HERMES_WEBUI_AGENT_IMAGE = "agent"
DEVICE_HERMES_WEBUI_WEBUI_IMAGE = "webui"
DEVICE_HERMES_WEBUI_AGENT_COMMAND = "gateway run"
DEVICE_HERMES_WEBUI_PAGE_PORT = 8787
DEVICE_HERMES_WEBUI_UID = 1024
DEVICE_HERMES_WEBUI_AGENT_VOLUMES = (
    "neutrino_hermes_webui_home:/opt/data",
    "neutrino_hermes_webui_agent:/opt/hermes",
)
DEVICE_HERMES_WEBUI_WEBUI_VOLUMES = (
    "neutrino_hermes_webui_home:/home/hermeswebui/.hermes",
    "neutrino_hermes_webui_workspace:/workspace",
    "neutrino_hermes_webui_agent:/home/hermeswebui/.hermes/hermes-agent:ro",
    "neutrino_hermes_webui_app:/app",
)
DEVICE_HERMES_WEBUI_STATE_DIR = "/home/hermeswebui/.hermes/webui"
# The user Hermes WebUI's webui runs as inside its container.
DEVICE_HERMES_WEBUI_USER = "hermeswebui"
# The webui's login cookie: its name on each device is this prefix and the
# first characters of the device id, so the pages of two devices open in one
# browser keep their own logins.
DEVICE_HERMES_WEBUI_COOKIE_PREFIX = "hermes_session_"
DEVICE_HERMES_WEBUI_COOKIE_ID_CHARS = 12
# Ayakaleaf: three hub containers, the app, MongoDB and Redis. Its file under
# the device's directory holds four secrets the hub generates once and keeps
# sealed, the token secret, the administrator's password and the app's
# session and invitation secrets, the module's gateway key and the tab's AI
# model; the forwarder's port is the agent's.
DEVICE_AYAKALEAF_MODULE = "ayakaleaf"
DEVICE_AYAKALEAF_SECRET_KEY = "secret_sealed"  # scan: allow
DEVICE_AYAKALEAF_PASSWORD_KEY = "password_sealed"  # scan: allow
DEVICE_AYAKALEAF_SESSION_SECRET_KEY = "session_secret_sealed"  # scan: allow
DEVICE_AYAKALEAF_INVITE_SECRET_KEY = "invite_secret_sealed"  # scan: allow
DEVICE_AYAKALEAF_SECRET_AAD = b"device_ayakaleaf:secret"
DEVICE_AYAKALEAF_PASSWORD_AAD = b"device_ayakaleaf:password"
DEVICE_AYAKALEAF_SESSION_SECRET_AAD = b"device_ayakaleaf:session_secret"
DEVICE_AYAKALEAF_INVITE_SECRET_AAD = b"device_ayakaleaf:invite_secret"
DEVICE_AYAKALEAF_SECRET_BYTES = 32
# The key of the model ``ayakaleaf.json`` held in 0.6.4, which moves onto
# the default account's Ayakaleaf row once.
DEVICE_AYAKALEAF_MODEL_KEY = "model"
# Its three containers, the images they run by artifact name, and what each
# mounts, runs and is given. The app's 80 is the port its forwarder serves,
# and its stop flushes the open edits for about 19 seconds.
DEVICE_AYAKALEAF_APP_CONTAINER = "neutrino_ayakaleaf"
DEVICE_AYAKALEAF_MONGO_CONTAINER = "neutrino_ayakaleaf_mongo"
DEVICE_AYAKALEAF_REDIS_CONTAINER = "neutrino_ayakaleaf_redis"
DEVICE_AYAKALEAF_APP_IMAGE = "app"
DEVICE_AYAKALEAF_MONGO_IMAGE = "mongo"
DEVICE_AYAKALEAF_REDIS_IMAGE = "redis"
DEVICE_AYAKALEAF_MONGO_COMMAND = "--replSet overleaf"
DEVICE_AYAKALEAF_REDIS_COMMAND = "redis-server --appendonly yes"
DEVICE_AYAKALEAF_PAGE_PORT = 80
DEVICE_AYAKALEAF_APP_STOP_TIMEOUT_S = 60
# The app exits 2 on the stop's SIGTERM once its flush has ended.
DEVICE_AYAKALEAF_APP_SUCCESS_EXIT_CODES = (2,)
DEVICE_AYAKALEAF_APP_VOLUMES = (
    "neutrino_ayakaleaf_data:/var/lib/overleaf",
    "neutrino_ayakaleaf_texlive:/usr/local/texlive",
)
DEVICE_AYAKALEAF_MONGO_VOLUMES = ("neutrino_ayakaleaf_mongo:/data/db",)
DEVICE_AYAKALEAF_REDIS_VOLUMES = ("neutrino_ayakaleaf_redis:/data",)
# The app's fixed environment; the secrets, the cookie's name and the
# gateway's variables are composed per device.
DEVICE_AYAKALEAF_APP_ENVIRONMENT = (
    "OVERLEAF_MONGO_URL=mongodb://neutrino_ayakaleaf_mongo/sharelatex",
    "OVERLEAF_REDIS_HOST=neutrino_ayakaleaf_redis",  # scan: allow
    "REDIS_HOST=neutrino_ayakaleaf_redis",
    "REDIS_PORT=6379",
    "V1_HISTORY_URL=http://127.0.0.1:3100/api",
    "GIT_BRIDGE_ENABLED=false",
    "EMAIL_CONFIRMATION_DISABLED=true",
    "DOCS_MCP_URL=",
)
# The app's session cookie: its name on each device is this prefix and the
# first characters of the device id, so the pages of two devices open in one
# browser keep their own logins.
DEVICE_AYAKALEAF_COOKIE_PREFIX = "ayakaleaf_sid_"
DEVICE_AYAKALEAF_COOKIE_ID_CHARS = 12
# The suffix the gateway's address takes in the app's ``AI_BASE_URL``.
DEVICE_AYAKALEAF_AI_PATH = "/v1"
# AstrBot: one hub container. Its file under the device's directory holds
# two secrets the hub generates once and keeps sealed, the token secret and
# the password of AstrBot's dashboard user, and the module's gateway key; the
# forwarder's port is the agent's.
DEVICE_ASTRBOT_MODULE = "astrbot"
DEVICE_ASTRBOT_SECRET_KEY = "secret_sealed"  # scan: allow
DEVICE_ASTRBOT_PASSWORD_KEY = "password_sealed"  # scan: allow
DEVICE_ASTRBOT_SECRET_AAD = b"device_astrbot:secret"
DEVICE_ASTRBOT_PASSWORD_AAD = b"device_astrbot:password"
DEVICE_ASTRBOT_SECRET_BYTES = 32
# AstrBot's rule for a dashboard password: at least 8 characters with an
# upper-case letter, a lower-case letter and a digit.
DEVICE_ASTRBOT_PASSWORD_MIN_CHARS = 8
# Its container, the image it runs by artifact name, and what it mounts and
# is given. Its 6185 is the port its forwarder serves, 6199 the OneBot port
# a NapCat on the machine dials, and its stop sends SIGINT, the one signal
# AstrBot handles.
DEVICE_ASTRBOT_CONTAINER = "neutrino_astrbot"
DEVICE_ASTRBOT_IMAGE = "astrbot"
DEVICE_ASTRBOT_PAGE_PORT = 6185
DEVICE_ASTRBOT_LOCAL_PORTS = (6199,)
DEVICE_ASTRBOT_STOP_SIGNAL = "SIGINT"
DEVICE_ASTRBOT_VOLUMES = ("neutrino_astrbot_data:/AstrBot/data",)
# The container's fixed environment: the plugins' requirements go into the
# volume. The gateway's variables are composed per device.
DEVICE_ASTRBOT_ENVIRONMENT = (
    "PIP_USER=1",
    "PYTHONUSERBASE=/AstrBot/data/python_user",  # scan: allow
)
# The user of AstrBot's dashboard, the one a visitor of an App share is
# signed in as.
DEVICE_ASTRBOT_USER = "astrbot"
# Where a container comes from, by the owner rule: the label, the declared
# names, else a person's own.
DEVICE_CONTAINER_SOURCE_HUB = "hub"
DEVICE_CONTAINER_SOURCE_DECLARED = "declared"
DEVICE_CONTAINER_SOURCE_MANUAL = "manual"
DEVICE_CODE_SERVER_SECRET_KEY = "secret_sealed"  # scan: allow
DEVICE_CODE_SERVER_SECRET_AAD = b"device_code_server:secret"
DEVICE_CODE_SERVER_SECRET_BYTES = 32
# VSCodium's web server, once per account. Each instance in its file holds,
# beside its account and port, the vault login a Windows machine runs it as
# and the secret its tokens, its login cookie and its connection token come
# from, which the hub generates once and keeps sealed.
DEVICE_VS_CODIUM_MODULE = "vs_codium"
DEVICE_VS_CODIUM_SECRET_KEY = "secret_sealed"  # scan: allow
DEVICE_VS_CODIUM_SECRET_AAD = b"device_vs_codium:secret"
DEVICE_VS_CODIUM_SECRET_BYTES = 32
# Codeg, once per account. Each instance in its file holds, beside its
# account and port, the vault login a Windows machine runs it as and the
# secret its tokens are signed with, which the hub generates once and keeps
# sealed.
DEVICE_CODEG_MODULE = "codeg"
DEVICE_CODEG_SECRET_KEY = "secret_sealed"  # scan: allow
DEVICE_CODEG_SECRET_AAD = b"device_codeg:secret"
DEVICE_CODEG_SECRET_BYTES = 32
# Claude Code, Codex, OpenCode, Copilot CLI, Gemini CLI, pi and Antigravity
# CLI, the command line programs: each enabled account's record holds the
# account alone, and on Windows the state sends its login.
DEVICE_CLAUDE_CODE_MODULE = "claude_code"
DEVICE_CODEX_MODULE = "codex"
DEVICE_OPENCODE_MODULE = "opencode"
# Grok Build, MiniMax Code and Qoder CLI, the command line programs npm
# installs into each enabled account, hold what the programs above hold.
DEVICE_GROK_BUILD_MODULE = "grok_build"
DEVICE_GROK_BUILD_DESKTOP_MODULE = "grok_build_desktop"
DEVICE_MINIMAX_CODE_MODULE = "minimax_code"
DEVICE_QODER_CLI_MODULE = "qoder_cli"
DEVICE_COPILOT_CLI_MODULE = "copilot_cli"
DEVICE_GEMINI_CLI_MODULE = "gemini_cli"
DEVICE_PI_MODULE = "pi"
DEVICE_AGY_MODULE = "agy"
DEVICE_ZCODE_MODULE = "zcode"
# SiYuan, once per account. Each enabled account's record holds, beside the
# account, the secret its tokens are signed with and the kernel's access
# code, which the hub generates once and keeps sealed, and while the account
# is enabled its own key to the AI gateway, the key's record sealed as the
# gateway's own keys are and labelled ``device/<device>/siyuan/<account>``.
DEVICE_SIYUAN_MODULE = "siyuan"
DEVICE_SIYUAN_SECRET_KEY = "secret_sealed"  # scan: allow
DEVICE_SIYUAN_SECRET_AAD = b"device_siyuan:secret"
DEVICE_SIYUAN_ACCESS_CODE_KEY = "access_code_sealed"  # scan: allow
DEVICE_SIYUAN_ACCESS_CODE_AAD = b"device_siyuan:access_code"
DEVICE_SIYUAN_SECRET_BYTES = 32
DEVICE_INSTANCE_GATEWAY_KEY = "gateway_key_sealed"  # scan: allow
DEVICE_INSTANCE_GATEWAY_LABEL = "device/{device}/{module}/{account}"
# DeepSeek Harness, once per account. Each enabled account's record holds,
# beside the account, the secret its tokens are signed with, which the hub
# generates once and keeps sealed, and its own key to the AI gateway as
# SiYuan's record does.
DEVICE_DSH_MODULE = "dsh"
DEVICE_DSH_SECRET_KEY = "secret_sealed"  # scan: allow
DEVICE_DSH_SECRET_AAD = b"device_dsh:secret"
DEVICE_DSH_SECRET_BYTES = 32
# CodeBuddy Code, once per account. Each enabled account's record holds,
# beside the account, the secret its tokens are signed with and its page's
# password is derived from, which the hub generates once and keeps sealed.
DEVICE_CODEBUDDY_CODE_MODULE = "codebuddy_code"
DEVICE_CODEBUDDY_CODE_SECRET_KEY = "secret_sealed"  # scan: allow
DEVICE_CODEBUDDY_CODE_SECRET_AAD = b"device_codebuddy_code:secret"
DEVICE_CODEBUDDY_CODE_SECRET_BYTES = 32
# Kimi Code, once per account. Each enabled account's record holds, beside
# the account, the secret its tokens are signed with and its page's bearer
# token is derived from, which the hub generates once and keeps sealed.
DEVICE_KIMI_CODE_MODULE = "kimi_code"
DEVICE_KIMI_CODE_SECRET_KEY = "secret_sealed"  # scan: allow
DEVICE_KIMI_CODE_SECRET_AAD = b"device_kimi_code:secret"
DEVICE_KIMI_CODE_SECRET_BYTES = 32
# OpenIDEA's web service, once per account. Each enabled account's record
# holds, beside the account, the secret its tokens are signed with and its
# page's token is derived from, which the hub generates once and keeps sealed.
DEVICE_OPENIDEA_MODULE = "openidea"
DEVICE_OPENIDEA_SECRET_KEY = "secret_sealed"  # scan: allow
DEVICE_OPENIDEA_SECRET_AAD = b"device_openidea:secret"
DEVICE_OPENIDEA_SECRET_BYTES = 32
# The modules whose instances carry the account's command line programs for
# the launcher folders at the front of their ``PATH``.
DEVICE_PROGRAMS_PATH_MODULES = ("ssh_server", "openidea")
# Where a program run as an account reaches the AI gateway on a managed
# machine: the agent's forward on its loopback.
DEVICE_INSTANCE_GATEWAY_FORWARD_URL = "http://127.0.0.1:8317"
# A token a CloudCLI, code-server, Codeg, DeepSeek Harness, CodeBuddy Code,
# Kimi Code or SiYuan instance's forwarder takes once:
# ``base64url(expiry || nonce || HMAC-SHA256(secret, expiry || nonce))``,
# the expiry eight bytes big-endian in seconds since the epoch, minted for
# one ``service`` answer; the agent's forwarder checks the same layout.
DEVICE_FORWARDER_TOKEN_LIFETIME_S = 60
DEVICE_FORWARDER_TOKEN_EXPIRY_BYTES = 8
DEVICE_FORWARDER_TOKEN_NONCE_BYTES = 16
# How an App share's visitor is signed in to a module's page, as its
# manifest's ``web_share`` names it: the app's own login page, one account of
# the app per share, or the account the app runs as.
DEVICE_GUEST_LOGIN_APP = "app"
DEVICE_GUEST_LOGIN_GUEST_ACCOUNT = "guest_account"
DEVICE_GUEST_LOGIN_RUN_ACCOUNT = "run_account"
DEVICE_GUEST_LOGINS = (
    DEVICE_GUEST_LOGIN_APP,
    DEVICE_GUEST_LOGIN_GUEST_ACCOUNT,
    DEVICE_GUEST_LOGIN_RUN_ACCOUNT,
)
# The remote desktop host every agent package carries, as the module report
# names it, and the two states its row can take.
DEVICE_RDP_MODULE = "rustdesk"
DEVICE_MODULE_STATE_INSTALLED = "installed"
DEVICE_MODULE_STATE_ABSENT = "absent"
# The seat password the hub generates for a device, sealed under the vault's
# data key and bound to the one thing it opens. As long as
# ``secrets.token_urlsafe(16)`` is, and letters and digits alone, so it
# survives being copied by hand into a client.
DEVICE_RDP_SEAT_PASSWORD_AAD = b"device_rdp:seat_password"
DEVICE_RDP_SEAT_PASSWORD_CHARS = 22

# Machine secrets Gitea's app.ini needs, generated once per device by the
# hub and handed down in the desired configuration.
DEVICE_GITEA_SECRET_NAMES = (
    "SECRET_KEY",
    "INTERNAL_TOKEN",
    "JWT_SECRET",
    "LFS_JWT_SECRET",
)

# How long a panel route waits on an agent to check a configuration or run
# a command before answering that the machine never reported.
DEVICE_MODULE_VALIDATE_TIMEOUT_S = 30.0
DEVICE_MODULE_COMMAND_TIMEOUT_S = 120.0
# How long a route waits, after a command took, for the report the agent
# sends at once behind it. The agent's heartbeat is five seconds, so a
# report arrives inside this even when the command changed nothing.
DEVICE_MODULE_REPORT_WAIT_S = 6.0
# How long a file listing or one small file operation may take on the
# agent before the route answers that the machine never reported.
DEVICE_FILE_OP_TIMEOUT_S = 30.0

# The remote desktops a person installs themselves, which the Remote desktop
# module detects and the ``status`` command reads.
DEVICE_REMOTE_DESKTOP_PRODUCTS = ("anydesk", "teamviewer")

# What the panel answers with when pasted key material cannot be used; the
# wording is the panel's.
DEVICE_KEY_ERROR_NOTHING_PASTED = "key_nothing_pasted"
DEVICE_KEY_ERROR_IS_PUBLIC = "key_is_public"
DEVICE_KEY_ERROR_NOT_A_PRIVATE_KEY = "key_not_a_private_key"
DEVICE_KEY_ERROR_NO_BCRYPT = "key_encryption_unsupported"
DEVICE_KEY_ERROR_PASSPHRASE_WRONG = "key_passphrase_wrong"
DEVICE_KEY_ERROR_PASSPHRASE_NEEDED = "key_passphrase_needed"
DEVICE_KEY_ERROR_UNREADABLE = "key_unreadable"
# The SSH install's refusal of an encrypted key stored with no passphrase.
DEVICE_KEY_ERROR_PASSPHRASE_NOT_STORED = "key_passphrase_not_stored"

# The module catalog the machine page's Add module dialog draws, shipped in
# the package: every module by the activity it serves, in the dialog's order.
DEVICE_MODULE_CATALOG_PATH = UTILS_DATA_DIR / "module_catalog.json"
