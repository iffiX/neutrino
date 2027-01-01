"""Fixed values of the machine's AI tools: cc-switch's vocabulary, the records, the codes."""

# The provider the hub is in cc-switch's store, as the desktop client names
# it.
AI_TOOLS_PROVIDER_ID = "neutrino"
AI_TOOLS_PROVIDER_NAME = "Neutrino Hub"

# The tools cc-switch points at the hub for an account, by the key the
# state names each with, in cc-switch's own order. DeepSeek Harness is the
# module's own (modules/dsh.md, "The gateway").
AI_TOOLS_APPS = (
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
    "agy",
    "omp",
    "copilot",
    "workbuddy",
    "codebuddy",
    "zcode",
    "qoder",
)
# cc-switch's own name of a tool, where it differs from the tool's key.
AI_TOOLS_CC_SWITCH_APPS = {"claude_desktop": "claude-desktop"}
# The tools with one current provider in cc-switch; every other tool keeps
# the hub's provider beside the account's own, with none current, and is
# given no adoption step beside the list.
AI_TOOLS_SWITCHING_APPS = (
    "claude",
    "claude_desktop",
    "codex",
    "gemini",
    "grokbuild",
    "agy",
)
# The tools whose live MCP servers and shared settings go into cc-switch's
# stores before the hub is first made current.
AI_TOOLS_COMMON_APPS = ("claude", "codex", "gemini")
# The tools whose provider is given whole as ``--config``.
AI_TOOLS_CONFIG_APPS = ("opencode",)
# OpenCode's provider package for an endpoint of the OpenAI API.
AI_TOOLS_OPENCODE_NPM = "@ai-sdk/openai-compatible"
# The top-level key a tool's file names the model it starts on with, which
# cc-switch writes for none of the tools here: each tool's file below its
# directory, and the tools whose value is the hub's entry rather than
# ``<provider>/<model>``.
AI_TOOLS_MODEL_KEY = "model"
AI_TOOLS_MODEL_FILES = {
    "opencode": "opencode.json",
    "copilot": "settings.json",
    "codebuddy": "settings.json",
    "mcode": "config.yaml",
}
AI_TOOLS_MODEL_ENTRY_APPS = ("codebuddy",)
# MiniMax Code's YAML file: the top-level key its model goes under, and the
# prefix of a custom provider's model.
AI_TOOLS_MCODE_MODEL_KEY = "defaultModel"
AI_TOOLS_MCODE_MODEL_PREFIX = "custom_provider:"
# The variable in the ``env`` of CodeBuddy Code's ``settings.json`` that
# gives its page and its terminal a session with no Tencent login, and its
# value, no key of the gateway's.
AI_TOOLS_CODEBUDDY_KEY_VARIABLE = "CODEBUDDY_API_KEY"
AI_TOOLS_CODEBUDDY_KEY_VALUE = "neutrino"
# The key of the hub's model in OpenCode's provider holding its window and
# its longest answer, ``{context, output}``, kept in the record's ``added``
# under the same name; and the most ``output`` a model that states no
# longest answer is given, OpenCode's own without a ``limit``.
AI_TOOLS_OPENCODE_LIMIT_KEY = "limit"
AI_TOOLS_OPENCODE_OUTPUT_MAX = 32000
# OpenCode's copy of its file from before it moves TUI settings into
# ``tui.json``, beside the file.
AI_TOOLS_OPENCODE_MIGRATION_BACKUP = "opencode.json.tui-migration.bak"
# Each tool's directory below the account's home, where a system's own
# place differs, and every file a switch may write below it: what is kept
# aside before the first switch and put back after the switch back. The
# first file is the one read back naming the hub.
AI_TOOLS_APP_DIRS = {
    "claude": (".claude",),
    "claude_desktop": (".config",),
    "codex": (".codex",),
    "gemini": (".gemini",),
    "grokbuild": (".grok",),
    "opencode": (".config", "opencode"),
    "openclaw": (".openclaw",),
    "hermes": (".hermes",),
    "pi": (".pi", "agent"),
    "mcode": (".minimax",),
    "kimi": (".kimi-code",),
    "agy": (".gemini", "config"),
    "omp": (".omp", "agent"),
    "copilot": (".copilot",),
    "workbuddy": (".workbuddy",),
    "codebuddy": (".codebuddy",),
    "zcode": (".zcode", "v2"),
    "qoder": (".qoder",),
}
AI_TOOLS_APP_DIRS_BY_OS = {
    "darwin": {"claude_desktop": ("Library", "Application Support")},
    "windows": {
        "claude_desktop": ("AppData", "Local"),
        "hermes": ("AppData", "Local", "hermes"),
    },
}
AI_TOOLS_CLAUDE_DESKTOP_PROFILE = (
    "Claude-3p/configLibrary/00000000-0000-4000-8000-000000157210.json"
)
AI_TOOLS_APP_KEPT_FILES = {
    "claude": ("settings.json",),
    "claude_desktop": (
        AI_TOOLS_CLAUDE_DESKTOP_PROFILE,
        "Claude-3p/configLibrary/_meta.json",  # scan: allow
        "Claude-3p/claude_desktop_config.json",
        "Claude/claude_desktop_config.json",
    ),
    "codex": ("config.toml", "auth.json"),
    "gemini": (".env", "settings.json"),
    "grokbuild": ("config.toml",),
    "opencode": ("opencode.json",),
    "openclaw": ("openclaw.json",),
    "hermes": ("config.yaml",),
    "pi": ("models.json",),
    "mcode": ("config.yaml",),
    "kimi": ("config.toml",),
    "agy": ("config.json",),
    "omp": ("models.yml",),
    "copilot": ("providers.json", "settings.json"),
    "workbuddy": ("models.json",),
    "codebuddy": ("models.json", "settings.json"),
    "zcode": ("provider_config.json",),
    "qoder": ("settings.json",),
}
# The files of a tool that hold the gateway key once it is switched, and
# the mode each is left with: the account alone reads and writes it.
AI_TOOLS_APP_KEY_FILES = {
    "claude": ("settings.json",),
    "claude_desktop": (AI_TOOLS_CLAUDE_DESKTOP_PROFILE,),
    "codex": ("config.toml",),
    "gemini": (".env",),
    "grokbuild": ("config.toml",),
    "opencode": ("opencode.json",),
    "openclaw": ("openclaw.json",),
    "hermes": ("config.yaml",),
    "pi": ("models.json",),
    "mcode": ("config.yaml",),
    "kimi": ("config.toml",),
    "agy": ("config.json",),
    "omp": ("models.yml",),
    "copilot": ("providers.json",),
    "workbuddy": ("models.json",),
    "codebuddy": ("models.json",),
    "zcode": ("provider_config.json",),
    "qoder": ("settings.json",),
}
AI_TOOLS_KEY_FILE_MODE = 0o600

# Claude Code's role slots, each a flag of cc-switch's provider add.
AI_TOOLS_CLAUDE_SLOT_FLAGS = {
    "default": "--model",
    "opus": "--opus-model",
    "sonnet": "--sonnet-model",
    "haiku": "--haiku-model",
}
# Codex's one knob cc-switch has no flag for, a top-level key of config.toml.
AI_TOOLS_CODEX_EFFORT_KEY = "model_reasoning_effort"
# Codex's key for a provider it reaches over a WebSocket, which cc-switch has
# no flag for: the top-level key that names the provider in use, and the
# tables that hold each provider.
AI_TOOLS_CODEX_PROVIDER_KEY = "model_provider"
AI_TOOLS_CODEX_PROVIDERS_TABLE = "model_providers"
AI_TOOLS_CODEX_WEBSOCKETS_KEY = "supports_websockets"
# The context length each tool is given where cc-switch has no flag for it:
# Codex's top-level key of config.toml, and Claude Code's variable in the
# ``env`` of settings.json, written only while a slot names a model whose
# name does not start with ``claude-``. Each is kept in the record's
# ``added`` under its key.
AI_TOOLS_CODEX_WINDOW_KEY = "model_context_window"
AI_TOOLS_CLAUDE_WINDOW_VARIABLE = "CLAUDE_CODE_MAX_CONTEXT_TOKENS"
AI_TOOLS_CLAUDE_WINDOW_KEY = "max_context_tokens"
AI_TOOLS_CLAUDE_OWN_PREFIX = "claude-"
# Claude Code's variable for a prompt cache of one hour, in the same ``env``,
# the tool's choice that asks for it, and the variables of a person's own
# that keep it out.
AI_TOOLS_CLAUDE_HOUR_VARIABLE = "ENABLE_PROMPT_CACHING_1H"
AI_TOOLS_CLAUDE_HOUR_VALUE = "1"
AI_TOOLS_CLAUDE_HOUR_KEY = "has_hour_cache"
AI_TOOLS_CLAUDE_CACHE_VARIABLES = (
    AI_TOOLS_CLAUDE_HOUR_VARIABLE,
    "CLAUDE_CODE_PROMPT_CACHE_TTL",
)
# The gateway serves the OpenAI API under ``/v1``; these tools add their
# protocol's own path to the address.
AI_TOOLS_ENDPOINT_SUFFIX = "/v1"
AI_TOOLS_BARE_ENDPOINT_APPS = ("claude", "claude_desktop", "gemini", "agy")
# The API format cc-switch writes a tool's provider in, where its default is
# not the one wanted: Antigravity CLI's ``openai_chat`` is ``wireProtocol``
# ``openai`` in its ``config.json``.
AI_TOOLS_API_FORMAT_FLAG = "--api-format"
AI_TOOLS_API_FORMATS = {"agy": "openai_chat"}
# The keys cc-switch's common snippet would carry from a tool's own file
# that belong to the provider, not to the person.
AI_TOOLS_COMMON_OWN_KEYS = {
    "claude": ("model",),
    "codex": ("model",),
    "gemini": ("GEMINI_MODEL",),
}
# The provider cc-switch itself seeds for each switching tool, there to
# switch to when nothing of the account's own was current before the hub.
AI_TOOLS_OFFICIAL_PROVIDERS = {
    "claude": "claude-official",
    "claude_desktop": "claude-desktop-official",
    "codex": "codex-official",
    "gemini": "gemini-official",
    "grokbuild": "grokbuild-official",
}
# cc-switch's flags: the lists read as JSON, and the delete with no question.
AI_TOOLS_JSON_FLAG = "--json"
AI_TOOLS_DELETE_FLAG = "--yes"
# The settings a store of the agent's own is given before any other run,
# once, while it holds no settings file: English messages, and Qoder
# CLI's global edition, which the desktop leaves for the China one
# without a language.
AI_TOOLS_STORE_SETTINGS_NAME = "settings.json"
AI_TOOLS_STORE_SETTINGS = (("language", "en"), ("qoder-edition", "global"))
# How long one cc-switch call may take, and how much of a refusal's words a
# code's detail carries.
AI_TOOLS_COMMAND_TIMEOUT_S = 120
AI_TOOLS_WORDS_LIMIT = 200
AI_TOOLS_DETAIL_LIMIT = 300
# How much of a hub key the record keeps: a digest, never the key.
AI_TOOLS_KEY_DIGEST_CHARS = 16

# The file a payload for cc-switch is handed in, in the account's own
# Neutrino tree, written and removed as the account: below the home, the
# system's place for an account's data, then the tree's own directories.
AI_TOOLS_PAYLOAD_BASE = {
    "linux": (".local", "share"),
    "darwin": ("Library", "Application Support"),
    "windows": ("AppData", "Local"),
}
AI_TOOLS_PAYLOAD_TREE = {
    "linux": ("neutrino", "agent", "ai_tools"),
    "darwin": ("Neutrino", "agent", "ai_tools"),
    "windows": ("Neutrino", "agent", "ai_tools"),
}
AI_TOOLS_PAYLOAD_NAME = "payload"
# cc-switch's own store for the agent's runs, beside the payload in the
# account's Neutrino tree, named to cc-switch by the variable it reads; the
# store must be the account's alone, mode 700.
AI_TOOLS_STORE_NAME = "cc_switch"
AI_TOOLS_STORE_VARIABLE = "CC_SWITCH_CONFIG_DIR"
AI_TOOLS_STORE_MODE = "700"

# The records: one directory per account under the state root, one file per
# tool, and on Windows the login the account was switched with, kept until
# it is switched back.
AI_TOOLS_DIR_NAME = "ai_tools"
AI_TOOLS_RECORD_SUFFIX = ".json"
AI_TOOLS_LOGIN_NAME = "login.json"
# The tools whose file a module of the machine also writes into, by the
# module: once a switch back has put the file back, the module, while
# installed for the account, writes its settings into it again.
AI_TOOLS_MODULE_SETTINGS = {"qoder": "qoder_cli", "gemini": "gemini_cli"}
# The tools whose files a module's running page reads only at its start, by
# the module: a switch or a switch back that changes the tool's record
# restarts the account's instance while it runs.
AI_TOOLS_RESTARTED_MODULES = {"codebuddy": "codebuddy_code"}
# One lock file per account, in a directory of its own beside the records
# so a switch back that removes an account's records leaves its lock; how
# long a run waits for another that holds the account, how often it looks,
# and what its refusal says.
AI_TOOLS_LOCK_DIR_NAME = ".locks"
AI_TOOLS_LOCK_WAIT_S = 300
AI_TOOLS_LOCK_POLL_S = 0.2
AI_TOOLS_LOCK_HELD_DETAIL = "another run holds the account"

# cc-switch-headless as the hub serves it: the module the agent names on the
# package stream, the section's key for the artifact of this machine's
# platform, the program's name in the archive on each system, and the
# directory under the records' directory that holds the copy with the version
# it was fetched for beside it.
AI_TOOLS_CC_SWITCH_MODULE = "cc_switch"
AI_TOOLS_CC_SWITCH_ARTIFACT_KEY = "cc_switch_artifact"
AI_TOOLS_CC_SWITCH_NAMES = {"windows": "cc-switch-headless.exe"}
AI_TOOLS_CC_SWITCH_NAME = "cc-switch-headless"
AI_TOOLS_BIN_DIR_NAME = "bin"
AI_TOOLS_VERSION_NAME = "version"

# An account's result in the report.
AI_TOOLS_STATE_SWITCHED = "switched"
AI_TOOLS_STATE_SWITCHED_BACK = "switched_back"
AI_TOOLS_STATE_FAILED = "failed"
# The codes a failure carries.
AI_TOOLS_CODE_SWITCH_FAILED = "switch_failed"
AI_TOOLS_CODE_DOWNLOAD_FAILED = "download_failed"
AI_TOOLS_CODE_NO_PLATFORM_BUILD = "no_platform_build"
AI_TOOLS_CODE_ACCOUNT_UNKNOWN = "account_unknown"
AI_TOOLS_CODE_ACCOUNT_NO_PROFILE = "account_no_profile"
AI_TOOLS_CODE_CREDENTIAL_MISSING = "credential_missing"
AI_TOOLS_CODE_CREDENTIAL_INVALID = "credential_invalid"
