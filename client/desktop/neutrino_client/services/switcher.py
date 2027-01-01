"""Pointing this person's AI tools at the hub with cc-switch-headless.

cc-switch is what people already use to keep several AI providers on one
machine and flip between them, so the client adds the hub to it as one more
provider and lets it write each tool's configuration. The client carries
``cc-switch-headless``, the desktop cc-switch's own library built as a
command with no window, which reaches every app the desktop app does.

Each tool the page turns on is switched on its own, and each tool with a
record the page no longer turns on is switched back. Before the hub is ever
made current for Claude Code, Codex or Gemini CLI, cc-switch is handed what
the person already had: listing takes a configuration it has never seen
into its store, the live MCP servers go into its MCP store, and the settings
that belong to no provider go into its common snippet, unless one is set.
Every other tool takes the list alone. The provider that was current
beforehand is remembered. Every file of the tool's that a switch may write
is kept in the record as it was before the first switch, or as absent, and
the switch back puts each back as it was, byte for byte, before and after it
deletes the hub's provider. A tool that fails is put back and named in the
failure; the others stay switched.

A switching tool has one current provider in cc-switch; an additive tool
keeps the hub's provider beside the person's own, and the hub stands for it
while cc-switch lists that provider. OpenCode's and DeepSeek Harness's
providers go in whole as ``--config``. OpenCode's, Copilot CLI's and
CodeBuddy Code's top-level ``model``, and MiniMax Code's ``defaultModel``, is
written after the switch when the file names none, and the record keeps it.
CodeBuddy Code's ``settings.json`` also gets ``CODEBUDDY_API_KEY`` in its
``env``. Codex's reasoning effort, its ``model_context_window`` and its
provider's ``supports_websockets`` are settled into ``config.toml`` after the
switch. Claude Code's ``env`` in ``settings.json`` gets
``CLAUDE_CODE_MAX_CONTEXT_TOKENS`` while a slot names a model whose name
does not start with ``claude-``, and ``ENABLE_PROMPT_CACHING_1H`` while its
choices hold ``has_hour_cache``.

Every cc-switch the client starts runs on a store of the client's own,
named by ``CC_SWITCH_CONFIG_DIR``; a new store first gets English messages
and Qoder CLI's global edition. A tool switched before that store existed
is switched back in the person's ``~/.cc-switch``.

Not pure: runs the binary and edits the person's configuration.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile

from neutrino_client import bundled
from neutrino_client.constants import CLIENT_ORIGINAL_DIR_NAME
from neutrino_client.exceptions import ToolSwitchError
from neutrino_client.platforms.base import run_quietly

SWITCHER_PROVIDER_ID = "neutrino"
SWITCHER_PROVIDER_NAME = "Neutrino Hub"

# The tools cc-switch points at the hub, by the key the page names each
# with, in cc-switch's own order.
SWITCHER_APPS = (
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
# cc-switch's own name of a tool, where it differs from the tool's key.
SWITCHER_CC_SWITCH_APPS = {"claude_desktop": "claude-desktop"}
# The tools with one current provider in cc-switch; every other tool keeps
# the hub's provider beside the person's own, with none current, and is
# given no adoption step beside the list.
SWITCHER_SWITCHING_APPS = (
    "claude",
    "claude_desktop",
    "codex",
    "gemini",
    "grokbuild",
    "agy",
)
# The tools whose live MCP servers and shared settings go into cc-switch's
# stores before the hub is first made current.
SWITCHER_COMMON_APPS = ("claude", "codex", "gemini")
# The tools whose provider is given whole as ``--config``.
SWITCHER_CONFIG_APPS = ("opencode", "dsh")
# The top-level key a tool's file names the model it starts on with, which
# cc-switch writes for none of these tools: each tool's file below its
# directory, and the tools whose value is the hub's entry rather than
# ``<provider>/<model>``.
SWITCHER_MODEL_KEY = "model"
SWITCHER_MODEL_FILES = {
    "opencode": "opencode.json",
    "copilot": "settings.json",
    "codebuddy": "settings.json",
    "mcode": "config.yaml",
}
SWITCHER_MODEL_ENTRY_APPS = ("codebuddy",)
# MiniMax Code's YAML file: the top-level key its model goes under, and the
# prefix of a custom provider's model.
MCODE_MODEL_KEY = "defaultModel"
MCODE_MODEL_PREFIX = "custom_provider:"
# The variable in the ``env`` of CodeBuddy Code's ``settings.json`` that
# gives its page and its terminal a session with no Tencent login, and its
# value, no key of the gateway's.
CODEBUDDY_KEY_VARIABLE = "CODEBUDDY_API_KEY"
CODEBUDDY_KEY_VALUE = "neutrino"
# OpenCode's provider package for an endpoint of the OpenAI API.
OPENCODE_NPM = "@ai-sdk/openai-compatible"
# The key of the hub's model in OpenCode's provider holding its window and
# its longest answer, ``{context, output}``, kept in the record's ``added``
# under the same name; and the most ``output`` a model that states no
# longest answer is given, OpenCode's own without a ``limit``.
OPENCODE_LIMIT_KEY = "limit"
OPENCODE_OUTPUT_MAX = 32000
# OpenCode's copy of its file from before it moves TUI settings into
# ``tui.json``, beside the file.
OPENCODE_MIGRATION_BACKUP = "opencode.json.tui-migration.bak"
# DeepSeek Harness's provider: the API it speaks, what it is told of the
# gateway's chat endpoint, and the key of its choices naming every model the
# gateway serves.
DSH_API = "openai-completions"
DSH_COMPAT = {"supportsDeveloperRole": False, "maxTokensField": "max_tokens"}
DSH_MODELS_KEY = "models"
# Each tool's directory below the person's home, and where a system places
# it elsewhere.
SWITCHER_APP_DIRS = {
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
    "dsh": (".dsh",),
    "agy": (".gemini", "config"),
    "omp": (".omp", "agent"),
    "copilot": (".copilot",),
    "workbuddy": (".workbuddy",),
    "codebuddy": (".codebuddy",),
    "zcode": (".zcode", "v2"),
    "qoder": (".qoder",),
}
SWITCHER_APP_DIRS_BY_OS = {
    "darwin": {"claude_desktop": ("Library", "Application Support")},
    "windows": {
        "claude_desktop": ("AppData", "Local"),
        "hermes": ("AppData", "Local", "hermes"),
    },
}
# Claude Desktop's profile cc-switch writes the hub's provider into.
CLAUDE_DESKTOP_PROFILE = (
    "Claude-3p/configLibrary/00000000-0000-4000-8000-000000157210.json"
)
# Every file a switch may write below a tool's directory, the first the one
# read back naming the hub: what is kept aside before the first switch and
# put back after the switch back.
SWITCHER_APP_KEPT_FILES = {
    "claude": ("settings.json",),
    "claude_desktop": (
        CLAUDE_DESKTOP_PROFILE,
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
    "dsh": (
        "profiles/web/cordis.patch.yml",
        "profiles/desktop/cordis.patch.yml",
        "profiles/headless/cordis.patch.yml",
        "profiles/acp/cordis.patch.yml",
        ".credentials.yaml",
        ".cc-switch-profile-sync.json",
    ),
    "agy": ("config.json",),
    "omp": ("models.yml",),
    "copilot": ("providers.json", "settings.json"),
    "workbuddy": ("models.json",),
    "codebuddy": ("models.json", "settings.json"),
    "zcode": ("provider_config.json",),
    "qoder": ("settings.json",),
}
# The files of a tool that hold the gateway key once it is switched, and
# the mode each is left with outside Windows: the person alone reads and
# writes it. On Windows a profile's files are its owner's by their access
# list.
SWITCHER_APP_KEY_FILES = {
    "claude": ("settings.json",),
    "claude_desktop": (CLAUDE_DESKTOP_PROFILE,),
    "codex": ("config.toml",),
    "gemini": (".env",),
    "grokbuild": ("config.toml",),
    "opencode": ("opencode.json",),
    "openclaw": ("openclaw.json",),
    "hermes": ("config.yaml",),
    "pi": ("models.json",),
    "mcode": ("config.yaml",),
    "kimi": ("config.toml",),
    "dsh": (".credentials.yaml",),
    "agy": ("config.json",),
    "omp": ("models.yml",),
    "copilot": ("providers.json",),
    "workbuddy": ("models.json",),
    "codebuddy": ("models.json",),
    "zcode": ("provider_config.json",),
    "qoder": ("settings.json",),
}
SWITCHER_KEY_FILE_MODE = 0o600
# cc-switch's own store for the client's runs, under the client's own
# directory, named to cc-switch by the variable it reads; the store must be
# the person's alone, mode 700. A new store is given English messages and
# Qoder CLI's global edition before any other run.
SWITCHER_STORE_NAME = "cc_switch"
SWITCHER_STORE_VARIABLE = "CC_SWITCH_CONFIG_DIR"
SWITCHER_STORE_MODE = 0o700
SWITCHER_STORE_SETTINGS_NAME = "settings.json"
SWITCHER_STORE_SETTINGS = (("language", "en"), ("qoder-edition", "global"))
# How a kept file's bytes are held as text in the JSON record and back: any
# byte that is not UTF-8 survives the round trip.
KEPT_ENCODING = "utf-8"
KEPT_ERRORS = "surrogateescape"

# Claude Code's role slots, each a flag of cc-switch's provider add.
CLAUDE_SLOT_FLAGS = {
    "default": "--model",
    "opus": "--opus-model",
    "sonnet": "--sonnet-model",
    "haiku": "--haiku-model",
}

# Codex's one knob cc-switch has no flag for, a top-level key of config.toml.
CODEX_EFFORT_KEY = "model_reasoning_effort"
# Codex's key for a provider it reaches over a WebSocket, which cc-switch has
# no flag for: the top-level key that names the provider in use, and the
# tables that hold each provider.
CODEX_PROVIDER_KEY = "model_provider"
CODEX_PROVIDERS_TABLE = "model_providers"
CODEX_WEBSOCKETS_KEY = "supports_websockets"
# The context length each tool is given where cc-switch has no flag for it:
# Codex's top-level key of config.toml, and Claude Code's variable in the
# ``env`` of settings.json, written only while a slot names a model whose
# name does not start with ``claude-``. Each is kept in the record's
# ``added`` under its key.
CODEX_WINDOW_KEY = "model_context_window"
CLAUDE_WINDOW_VARIABLE = "CLAUDE_CODE_MAX_CONTEXT_TOKENS"
CLAUDE_WINDOW_KEY = "max_context_tokens"
CLAUDE_OWN_PREFIX = "claude-"
# Claude Code's variable for a prompt cache of one hour, in the same ``env``,
# the tool's choice that asks for it, and the variables of a person's own
# that keep it out.
CLAUDE_HOUR_VARIABLE = "ENABLE_PROMPT_CACHING_1H"
CLAUDE_HOUR_VALUE = "1"
CLAUDE_HOUR_KEY = "has_hour_cache"
CLAUDE_CACHE_VARIABLES = (
    CLAUDE_HOUR_VARIABLE,
    "CLAUDE_CODE_PROMPT_CACHE_TTL",
)
# The gateway serves the OpenAI API under ``/v1``; these tools add their
# protocol's own path to the address.
ENDPOINT_SUFFIX = "/v1"
BARE_ENDPOINT_APPS = ("claude", "claude_desktop", "gemini", "agy")
# The API format cc-switch writes a tool's provider in, where its default is
# not the one wanted: Antigravity CLI's ``openai_chat`` is ``wireProtocol``
# ``openai`` in its ``config.json``.
API_FORMAT_FLAG = "--api-format"
API_FORMATS = {"agy": "openai_chat"}

# The keys a tool's own file holds that belong to the provider, not to the
# person: cc-switch's common snippet would carry them onto the hub and back.
COMMON_SNIPPET_OWN_KEYS = {
    "claude": ("model",),
    "codex": ("model",),
    "gemini": ("GEMINI_MODEL",),
}

COMMAND_TIMEOUT_S = 120

# The provider cc-switch itself seeds for each switching tool, there to
# switch to when nothing of the person's own was current before the hub:
# cc-switch refuses to delete whichever provider is current.
OFFICIAL_PROVIDER_IDS = {
    "claude": "claude-official",
    "claude_desktop": "claude-desktop-official",
    "codex": "codex-official",
    "gemini": "gemini-official",
    "grokbuild": "grokbuild-official",
}

# cc-switch's flags: the lists read as JSON, and the delete with no question.
JSON_FLAG = "--json"
DELETE_FLAG = "--yes"
# How much of cc-switch's words a failure carries.
WORDS_LIMIT = 200
FAILURE_LIMIT = 300

# cc-switch prints in UTF-8 whatever the console's own code page is.
COMMAND_ENCODING = "utf-8"

_PLATFORM = None


def _platform():
    """This machine's platform, created once on first use."""
    global _PLATFORM
    if _PLATFORM is None:
        from neutrino_client.platforms.detect import detect_platform

        _PLATFORM = detect_platform()
    return _PLATFORM


def find_cli() -> "str | None":
    """The carried cc-switch-headless.

    Returns:
        Its path, or None when the bundle is absent.
    """
    return bundled.cc_switch_path() or None


def is_installed() -> bool:
    """Whether this client carries cc-switch-headless."""
    return find_cli() is not None


def activate(
    *,
    base_url: str,
    api_key: str,
    tool_configs: "dict | None" = None,
    context_lengths: "dict | None" = None,
) -> str:
    """Switch each tool named to the hub and each other tool with a record back.

    Args:
        base_url: The hub's AI endpoint.
        api_key: This person's gateway key.
        tool_configs: The choices of each tool that is on: ``claude`` slot
            names, ``codex`` model and reasoning effort, ``dsh`` the
            ``models`` the gateway serves, every other tool's ``model``.
        context_lengths: Each model's ``{context_length, input_limit,
            output_limit}``, from the ``ai`` entry; None names none.

    Returns:
        The tools switched this time, comma separated; empty when every
        tool already stood as asked.

    Raises:
        ToolSwitchError: Naming each tool that failed; a tool that failed is
            put back, and the others stand as switched.
    """
    switched = _switcher().activate(
        base_url=base_url,
        api_key=api_key,
        tool_configs=tool_configs or {},
        context_lengths=context_lengths,
    )
    return ", ".join(switched)


def deactivate(*, base_url: str = "") -> str:
    """Put every tool with a record back on the provider it had before the hub.

    Args:
        base_url: The hub's endpoint; accepted for the caller's symmetry
            with activation.

    Returns:
        What happened, in the words the page shows.

    Raises:
        ToolSwitchError: When cc-switch cannot run, the hub's provider stays
            in it, or a file cannot be put back; the records of the tools
            not yet put back stay.
    """
    return ", ".join(_switcher().deactivate())


def is_left_over() -> bool:
    """Whether a tool still has a record, or the client's own store is there."""
    return _switcher().has_records() or os.path.isdir(_store_path())


def endpoint_for(app: str, base_url: str) -> str:
    """The hub's endpoint as one tool's provider must carry it."""
    suffix = "" if app in BARE_ENDPOINT_APPS else ENDPOINT_SUFFIX
    return base_url.rstrip("/") + suffix


def app_dir(app: str, os_name: str) -> tuple:
    """One tool's directory below the person's home, as the system places it."""
    return SWITCHER_APP_DIRS_BY_OS.get(os_name, {}).get(app) or SWITCHER_APP_DIRS[app]


def model_flags(app: str, config: dict) -> list:
    """The provider-add flags carrying the chosen models.

    Args:
        app: Which tool.
        config: The tool's choices.

    Returns:
        Flag and value joined with ``=``, one item each: a key or a model
        name may begin with a hyphen, which cc-switch would otherwise read
        as an option.
    """
    flags = []
    if app == "claude":
        for slot, flag in CLAUDE_SLOT_FLAGS.items():
            model = str(config.get(slot, "") or "")
            if model:
                flags.append(flag + "=" + model)
        return flags
    model = str(config.get("model", "") or "")
    if model:
        flags.append("--model=" + model)
    return flags


def provider_flags(app: str, config: dict) -> list:
    """The provider-add flags after the endpoint and the key.

    Args:
        app: Which tool.
        config: The tool's choices.

    Returns:
        The model flags, then ``--api-format`` for a tool whose provider
        cc-switch writes in another format than its default.
    """
    flags = model_flags(app, config)
    if app in API_FORMATS:
        flags.append(API_FORMAT_FLAG + "=" + API_FORMATS[app])
    return flags


def served_models(config: dict) -> list:
    """The names DeepSeek Harness's choices carry, the gateway's served models."""
    models = config.get(DSH_MODELS_KEY)
    if not isinstance(models, list):
        return []
    return [str(name) for name in models if isinstance(name, str) and name]


def provider_config(
    app: str,
    base_url: str,
    api_key: str,
    config: dict,
    lengths: "dict | None" = None,
) -> str:
    """OpenCode's or DeepSeek Harness's provider whole, as ``provider add --config`` takes it.

    Args:
        app: Which tool.
        base_url: The hub's AI endpoint.
        api_key: This person's gateway key.
        config: The tool's choices.
        lengths: Each model's ``{context_length, input_limit,
            output_limit}``; None names none.

    Returns:
        For OpenCode JSON of ``{npm, name, options: {baseURL, apiKey},
        models}``, the models naming the tool's one model; for DeepSeek
        Harness ``{name, api, options, compat, models}``, the models every
        name the gateway serves; each model with its ``limit`` where it has
        a length.
    """
    options = {"baseURL": endpoint_for(app, base_url), "apiKey": api_key}
    if app == "dsh":
        models = {}
        for name in served_models(config):
            entry = {"name": name}
            limit = opencode_limit({"model": name}, lengths)
            if limit:
                entry[OPENCODE_LIMIT_KEY] = limit
            models[name] = entry
        return json.dumps(
            {
                "name": SWITCHER_PROVIDER_NAME,
                "api": DSH_API,
                "options": options,
                "compat": DSH_COMPAT,
                "models": models,
            }
        )
    model = str(config.get("model", "") or "")
    entry = {"name": model}
    limit = opencode_limit(config, lengths)
    if limit:
        entry[OPENCODE_LIMIT_KEY] = limit
    return json.dumps(
        {
            "npm": OPENCODE_NPM,
            "name": SWITCHER_PROVIDER_NAME,
            "options": options,
            "models": {model: entry} if model else {},
        }
    )


def one_number(length) -> int:
    """A model's one number: its window, or its longest prompt where that is smaller.

    Args:
        length: ``{context_length, input_limit, output_limit}``.

    Returns:
        ``context_length``, or ``input_limit`` when it is smaller and not 0;
        0 for anything that names neither.
    """
    if not isinstance(length, dict):
        return 0
    window = _count(length.get("context_length"))
    prompt = _count(length.get("input_limit"))
    if prompt and (not window or prompt < window):
        return prompt
    return window


def tool_window(app: str, config: dict, lengths: "dict | None") -> int:
    """The context length a tool with one number is given.

    Args:
        app: Which tool.
        config: The tool's choices.
        lengths: Each model's ``{context_length, input_limit,
            output_limit}``; None names none.

    Returns:
        Codex's model's one number; for Claude Code the smallest one number
        of its slots' models whose names do not start with ``claude-``;
        0 for none and for every other tool.
    """
    held = lengths if isinstance(lengths, dict) else {}
    if app == "codex":
        return one_number(held.get(str(config.get("model", "") or "")))
    if app != "claude":
        return 0
    numbers = []
    for slot in CLAUDE_SLOT_FLAGS:
        model = str(config.get(slot, "") or "")
        if model and not model.startswith(CLAUDE_OWN_PREFIX):
            number = one_number(held.get(model))
            if number:
                numbers.append(number)
    return min(numbers) if numbers else 0


def opencode_limit(config: dict, lengths: "dict | None") -> dict:
    """OpenCode's ``limit`` for the tool's model: its window and its longest answer.

    Args:
        config: The tool's choices.
        lengths: Each model's ``{context_length, input_limit,
            output_limit}``; None names none.

    Returns:
        ``{context, output}``: ``context`` the model's one number,
        ``output`` the smaller of its ``output_limit`` and half of
        ``context``, or of 32000 and half of ``context`` where
        ``output_limit`` is 0; empty for a model with no length.
    """
    held = lengths if isinstance(lengths, dict) else {}
    length = held.get(str(config.get("model", "") or ""))
    context = one_number(length)
    if not context:
        return {}
    output = _count(length.get("output_limit")) or OPENCODE_OUTPUT_MAX
    return {"context": context, "output": min(output, context // 2)}


def opencode_limit_of(text: str, model: str) -> dict:
    """The ``limit`` an OpenCode file gives the hub's model; empty when it holds none."""
    try:
        document = json.loads(text or "{}")
    except ValueError:
        return {}
    providers = document.get("provider") if isinstance(document, dict) else None
    provider = (
        providers.get(SWITCHER_PROVIDER_ID) if isinstance(providers, dict) else None
    )
    models = provider.get("models") if isinstance(provider, dict) else None
    entry = models.get(model) if isinstance(models, dict) else None
    limit = entry.get(OPENCODE_LIMIT_KEY) if isinstance(entry, dict) else None
    return limit if isinstance(limit, dict) else {}


def default_model(app: str, config: dict) -> str:
    """The top-level ``model`` a tool is to start on.

    Args:
        app: Which tool.
        config: The tool's choices.

    Returns:
        ``neutrino/<model>``, ``<model>`` for CodeBuddy Code, whose
        ``models.json`` entry is the hub's and named by the model, or
        ``custom_provider:neutrino/<model>`` for MiniMax Code; empty for a
        tool that gets none and for no model.
    """
    model = str(config.get("model", "") or "")
    if app not in SWITCHER_MODEL_FILES or not model:
        return ""
    if app in SWITCHER_MODEL_ENTRY_APPS:
        return model
    if app == "mcode":
        return f"{MCODE_MODEL_PREFIX}{SWITCHER_PROVIDER_ID}/{model}"
    return f"{SWITCHER_PROVIDER_ID}/{model}"


def hub_provider_id(app: str, config: dict) -> str:
    """The id of the hub's provider in cc-switch for one tool.

    Args:
        app: Which tool.
        config: The tool's choices.

    Returns:
        ``neutrino``; for CodeBuddy Code the tool's model, which cc-switch
        makes the id of its entry in ``models.json`` and CodeBuddy Code
        sends as the model.
    """
    model = str(config.get("model", "") or "")
    if app in SWITCHER_MODEL_ENTRY_APPS and model:
        return model
    return SWITCHER_PROVIDER_ID


def with_default_model(text: str, model: str, written: str) -> "tuple[str, str]":
    """A tool's JSON file with its top-level ``model`` set to the hub's model.

    A ``model`` the file names other than ``written`` is the person's own and
    stays. The one written before follows ``model``, and goes when it is empty.

    Args:
        text: The file as cc-switch left it.
        model: The ``model`` to write, empty for none.
        written: The ``model`` written before, empty for none.

    Returns:
        The file's text, the same text when nothing changes, and the
        ``model`` now written, empty for none.
    """
    try:
        document = json.loads(text or "{}")
    except ValueError:
        return text, ""
    if not isinstance(document, dict):
        return text, ""
    current = document.get(SWITCHER_MODEL_KEY)
    if SWITCHER_MODEL_KEY in document and (not written or current != written):
        return text, ""
    if current == model or (current is None and not model):
        return text, model
    if model:
        document[SWITCHER_MODEL_KEY] = model
    else:
        document.pop(SWITCHER_MODEL_KEY, None)
    ending = "\n" if text.endswith("\n") or not text else ""
    return json.dumps(document, indent=2, ensure_ascii=False) + ending, model


def yaml_scalar(raw: str) -> str:
    """The value of a one-line YAML scalar, quoted or plain."""
    value = raw.strip()
    if value.startswith('"'):
        try:
            return str(json.loads(value))
        except ValueError:
            return value
    if value.startswith("'") and value.endswith("'") and len(value) > 1:
        return value[1:-1].replace("''", "'")
    return value.split(" #", 1)[0].strip()


def with_yaml_default_model(
    text: str, key: str, model: str, written: str
) -> "tuple[str, str]":
    """A tool's YAML file with one top-level key set to the hub's model.

    A value the file names other than ``written`` is the person's own and
    stays. The one written before follows ``model``, and goes when it is
    empty. A new key goes on the first line as a double-quoted string.

    Args:
        text: The file as cc-switch left it.
        key: The top-level key.
        model: The value to write, empty for none.
        written: The value written before, empty for none.

    Returns:
        The file's text, the same text when nothing changes, and the value
        now written, empty for none.
    """
    lines = text.splitlines(keepends=True)
    prefix = key + ":"
    found = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if not found:
        if not model:
            return text, ""
        return f"{prefix} {json.dumps(model)}\n" + text, model
    index = found[0]
    current = yaml_scalar(lines[index][len(prefix) :])
    if not written or current != written:
        return text, ""
    if current == model:
        return text, model
    if model:
        lines[index] = f"{prefix} {json.dumps(model)}\n"
    else:
        del lines[index]
    return "".join(lines), model


def with_codebuddy_key(text: str) -> str:
    """CodeBuddy Code's settings with ``CODEBUDDY_API_KEY`` in their ``env``.

    A value the file already names stays.

    Args:
        text: The file as the model step left it.

    Returns:
        The file's text, the same text when nothing changes.
    """
    try:
        document = json.loads(text or "{}")
    except ValueError:
        return text
    if not isinstance(document, dict):
        return text
    env = document.get("env", {})
    if not isinstance(env, dict) or CODEBUDDY_KEY_VARIABLE in env:
        return text
    document["env"] = {**env, CODEBUDDY_KEY_VARIABLE: CODEBUDDY_KEY_VALUE}
    ending = "\n" if text.endswith("\n") or not text else ""
    return json.dumps(document, indent=2, ensure_ascii=False) + ending


def with_claude_variables(text: str, window: int, has_hour_cache: bool) -> str:
    """Claude Code's settings with the variables of the hub's models in their ``env``.

    Args:
        text: The file as cc-switch left it.
        window: ``CLAUDE_CODE_MAX_CONTEXT_TOKENS``; 0 writes none.
        has_hour_cache: Whether ``ENABLE_PROMPT_CACHING_1H`` is written; a
            cache time the person set in the ``env`` stays instead.

    Returns:
        The file's text, written as JSON with two-space indentation; the
        same text when nothing changes or it does not read as an object.
    """
    try:
        document = json.loads(text or "{}")
    except ValueError:
        return text
    if not isinstance(document, dict):
        return text
    held = document.get("env")
    held = held if isinstance(held, dict) else {}
    env = dict(held)
    if window:
        env[CLAUDE_WINDOW_VARIABLE] = str(window)
    if has_hour_cache and not any(name in env for name in CLAUDE_CACHE_VARIABLES):
        env[CLAUDE_HOUR_VARIABLE] = CLAUDE_HOUR_VALUE
    if env == held:
        return text
    document["env"] = env
    ending = "\n" if text.endswith("\n") else ""
    return json.dumps(document, indent=2, ensure_ascii=False) + ending


def toml_top_level(text: str, key: str) -> str:
    """One top-level key's value in a TOML text, as written; empty when it is not there."""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            return ""
        name, separator, value = stripped.partition("=")
        if separator and name.strip() == key:
            return value.strip()
    return ""


def merge_toml_top_level(text: str, values: dict) -> str:
    """A TOML text with the given top-level keys set, the rest untouched.

    Args:
        text: The file as it stands.
        values: Key to a string value, written quoted, or a whole number.

    Returns:
        The merged text.
    """
    kept = []
    is_in_section = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            is_in_section = True
        if not is_in_section and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in values:
                continue
        kept.append(line)
    head = [
        f"{key} = {value}" if isinstance(value, int) else f'{key} = "{value}"'
        for key, value in values.items()
    ]
    merged = "\n".join(head + kept)
    return merged.rstrip("\n") + "\n"


def codex_table(text: str) -> "tuple[int, int]":
    """Where a Codex file holds the provider it names.

    Args:
        text: The file as it stands.

    Returns:
        The index of the line after the table's header and the index of the
        line after the table, both 0 when there is no such table.
    """
    provider = toml_top_level(text, CODEX_PROVIDER_KEY).strip("\"'")
    lines = text.splitlines()
    heads = [index for index, line in enumerate(lines) if line.lstrip().startswith("[")]
    for head, end in zip(heads, heads[1:] + [len(lines)]):
        name = lines[head].strip().strip("[]").replace('"', "").replace("'", "")
        if provider and name == f"{CODEX_PROVIDERS_TABLE}.{provider}":
            return head + 1, end
    return 0, 0


def codex_websockets(text: str) -> str:
    """The ``supports_websockets`` of the provider a Codex file names, as written; empty for none."""
    start, end = codex_table(text)
    for line in text.splitlines()[start:end]:
        name, separator, value = line.partition("=")
        if separator and name.strip() == CODEX_WEBSOCKETS_KEY:
            return value.strip()
    return ""


def with_codex_websockets(text: str, value: str) -> str:
    """Codex's settings with ``supports_websockets`` in the table of the provider they name.

    Args:
        text: The file as cc-switch left it.
        value: The value as written, such as ``true``.

    Returns:
        The file's text with the key first in the table; the same text when
        the table holds the key already or is not there.
    """
    start, _ = codex_table(text)
    if not start or codex_websockets(text):
        return text
    lines = text.splitlines(keepends=True)
    lines.insert(start, f"{CODEX_WEBSOCKETS_KEY} = {value}\n")
    return "".join(lines)


def wanted(
    app: str,
    base_url: str,
    api_key: str,
    config: dict,
    lengths: "dict | None" = None,
) -> dict:
    """What the hub's provider should carry, as the record remembers it.

    Args:
        app: Which tool.
        base_url: The hub's AI endpoint.
        api_key: This person's gateway key.
        config: The tool's choices.
        lengths: Each model's length; None names none.

    Returns:
        The endpoint, a digest of the key, the flags, Codex's effort and
        ``model_context_window`` with its ``supports_websockets``, Claude
        Code's ``max_context_tokens``, 0 for none, and its
        ``has_hour_cache``, the top-level ``model`` of a tool that gets one,
        CodeBuddy Code's ``CODEBUDDY_API_KEY``, OpenCode's ``limit``, and
        DeepSeek Harness's provider less its key; the key itself is never
        written down.
    """
    settings = {
        "base_url": endpoint_for(app, base_url),
        "key_digest": hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16],
        "flags": provider_flags(app, config),
        "effort": str(config.get(CODEX_EFFORT_KEY, "") or "") if app == "codex" else "",
    }
    if app == "codex":
        settings[CODEX_WINDOW_KEY] = tool_window(app, config, lengths)
        settings[CODEX_WEBSOCKETS_KEY] = True
    if app == "claude":
        settings[CLAUDE_WINDOW_KEY] = tool_window(app, config, lengths)
        settings[CLAUDE_HOUR_KEY] = config.get(CLAUDE_HOUR_KEY) is True
    if app in SWITCHER_MODEL_FILES:
        settings[SWITCHER_MODEL_KEY] = default_model(app, config)
    if app == "codebuddy":
        settings[CODEBUDDY_KEY_VARIABLE] = CODEBUDDY_KEY_VALUE
    if app == "opencode":
        settings[OPENCODE_LIMIT_KEY] = opencode_limit(config, lengths)
    if app == "dsh":
        provider = json.loads(provider_config(app, base_url, "", config, lengths))
        settings[DSH_MODELS_KEY] = provider["models"]
    return settings


def has_hub_provider(text: str) -> bool:
    """Whether an OpenCode file's text names the hub's provider."""
    try:
        document = json.loads(text)
    except ValueError:
        return False
    providers = document.get("provider") if isinstance(document, dict) else None
    return isinstance(providers, dict) and SWITCHER_PROVIDER_ID in providers


def without_own_keys(app: str, snippet: str) -> str:
    """A common snippet with the provider's own keys taken out.

    Args:
        app: Which tool.
        snippet: What cc-switch extracted, in the tool's snippet format.

    Returns:
        The snippet to keep, empty when nothing is left of it.
    """
    own = COMMON_SNIPPET_OWN_KEYS.get(app, ())
    if not snippet:
        return ""
    if app == "codex":
        kept = []
        is_in_section = False
        for line in snippet.splitlines():
            stripped = line.strip()
            if stripped.startswith("["):
                is_in_section = True
            if not is_in_section and "=" in stripped:
                if stripped.split("=", 1)[0].strip() in own:
                    continue
            kept.append(line)
        return "\n".join(kept).strip()
    try:
        data = json.loads(snippet)
    except ValueError:
        return ""
    if not isinstance(data, dict):
        return ""
    for key in own:
        data.pop(key, None)
    return json.dumps(data, indent=2) if data else ""


def refusal_words(error: "subprocess.CalledProcessError") -> str:
    """What cc-switch said when it exited non-zero, trimmed for the page."""
    output = (error.stderr or error.output or "").strip()
    return output[-WORDS_LIMIT:] or "cc-switch refused"


def providers_of(printed: str) -> dict:
    """cc-switch's provider list, read from its JSON.

    Args:
        printed: What ``--json provider list`` printed.

    Returns:
        Each provider's id to whether it is current; empty for anything
        that is not a JSON object with a ``providers`` list.
    """
    try:
        listing = json.loads(printed or "{}")
    except ValueError:
        return {}
    rows = listing.get("providers") if isinstance(listing, dict) else None
    if not isinstance(rows, list):
        return {}
    return {
        str(row.get("id", "")): row.get("is_current") is True
        for row in rows
        if isinstance(row, dict) and row.get("id")
    }


def _count(value) -> int:
    """A token count as an int, 0 for anything that is not a positive whole number."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if value > 0 else 0


def _store_path() -> str:
    """cc-switch's store for the client's runs, under the client's own directory."""
    return os.path.join(_platform().config_dir(), SWITCHER_STORE_NAME)


def _switcher() -> "ClientToolSwitcher":
    """The switcher for this person, its records under the client's configuration."""
    return ClientToolSwitcher(
        session=ClientSwitchSession(),
        record_dir=os.path.join(_platform().config_dir(), CLIENT_ORIGINAL_DIR_NAME),
    )


class ClientSwitchSession:
    """This person's home and cc-switch, as the switcher reaches them."""

    def __init__(self, *, home: str = "", os_name: str = ""):
        """
        Args:
            home: The home the tools' files are under; empty for this
                person's own.
            os_name: The system the tables are read for, as the platform
                names it; empty for this one.
        """
        self.home = home or os.path.expanduser("~")
        self.os_name = os_name or _platform().os_name
        # Whether cc-switch runs on the client's own store, or on the
        # person's ``~/.cc-switch`` where an older switch was made.
        self.is_own_store = True

    def path(self, *parts: str) -> str:
        """One path below the home."""
        return os.path.join(self.home, *parts)

    def store_file(self, name: str) -> str:
        """One file of the client's own store."""
        return os.path.join(_store_path(), name)

    def prepare_store(self) -> None:
        """Make the client's own store, this person's alone.

        Raises:
            ToolSwitchError: When it cannot be made.
        """
        path = _store_path()
        try:
            os.makedirs(path, exist_ok=True)
            if os.name != "nt":
                os.chmod(path, SWITCHER_STORE_MODE)
        except OSError as error:
            raise ToolSwitchError(f"could not make {path}: {error}") from error

    def remove_store(self) -> None:
        """Delete the client's own store."""
        shutil.rmtree(_store_path(), ignore_errors=True)

    def failure(self, detail: str) -> ToolSwitchError:
        """The refusal one step ends with."""
        return ToolSwitchError(detail[:FAILURE_LIMIT])

    def cc(self, arguments: list, app: str, *, is_checked: bool = True) -> str:
        """Run cc-switch-headless for one tool.

        Args:
            arguments: Arguments after the app selector.
            app: Which tool's configuration to act on.
            is_checked: Whether a non-zero exit is an error.

        Returns:
            Standard output.

        Raises:
            ToolSwitchError: If cc-switch is not carried or cannot be run.
            subprocess.CalledProcessError: On a non-zero exit while checked.
        """
        binary = find_cli()
        if binary is None:
            raise ToolSwitchError("cc-switch-headless is not in this client's bundle")
        command = [binary, "--app", SWITCHER_CC_SWITCH_APPS.get(app, app)]
        command += list(arguments)
        environment = dict(os.environ)
        environment.pop(SWITCHER_STORE_VARIABLE, None)
        if self.is_own_store:
            environment[SWITCHER_STORE_VARIABLE] = _store_path()
        try:
            result = run_quietly(
                command,
                timeout_s=COMMAND_TIMEOUT_S,
                encoding=COMMAND_ENCODING,
                environment=environment,
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise ToolSwitchError(f"cc-switch could not run: {error}") from error
        if is_checked and result.returncode != 0:
            raise subprocess.CalledProcessError(
                result.returncode, command, output=result.stdout, stderr=result.stderr
            )
        return result.stdout or ""

    def is_file(self, path: str) -> bool:
        """Whether a file is there."""
        return os.path.isfile(path)

    def is_dir(self, path: str) -> bool:
        """Whether a directory is there."""
        return os.path.isdir(path)

    def read_text(self, path: str) -> str:
        """A file's bytes as text that keeps every byte; empty when absent.

        Raises:
            ToolSwitchError: When a file that is there cannot be read.
        """
        try:
            with open(path, "rb") as stream:
                return stream.read().decode(KEPT_ENCODING, KEPT_ERRORS)
        except FileNotFoundError:
            return ""
        except OSError as error:
            raise ToolSwitchError(f"could not read {path}: {error}") from error

    def write_text(self, path: str, text: str) -> None:
        """Write a file, its directory made first.

        Raises:
            ToolSwitchError: When it cannot be written.
        """
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as stream:
                stream.write(text.encode(KEPT_ENCODING, KEPT_ERRORS))
        except OSError as error:
            raise ToolSwitchError(f"could not write {path}: {error}") from error

    def remove(self, path: str) -> None:
        """Delete one file, quietly when it is not there."""
        try:
            os.remove(path)
        except OSError:
            pass

    def make_dir(self, path: str) -> None:
        """Make a directory and its parents.

        Raises:
            ToolSwitchError: When it cannot be made.
        """
        try:
            os.makedirs(path, exist_ok=True)
        except OSError as error:
            raise ToolSwitchError(f"could not make {path}: {error}") from error

    def remove_empty_dir(self, path: str) -> None:
        """Delete one directory when it holds nothing."""
        try:
            os.rmdir(path)
        except OSError:
            pass

    def mode_of(self, path: str) -> "int | None":
        """A file's permission bits; None on Windows and for a file not there."""
        if os.name == "nt":
            return None
        try:
            return stat.S_IMODE(os.stat(path).st_mode)
        except OSError:
            return None

    def set_mode(self, path: str, mode: int) -> None:
        """Set a file's permission bits; nothing on Windows.

        Raises:
            ToolSwitchError: When they cannot be set.
        """
        if os.name == "nt":
            return
        try:
            os.chmod(path, mode)
        except OSError as error:
            raise ToolSwitchError(
                f"could not set the mode of {path}: {error}"
            ) from error

    def with_payload(self, text: str, arguments: list, app: str) -> str:
        """Run one cc-switch call that reads a file, the file gone afterwards."""
        handle, path = tempfile.mkstemp(prefix="neutrino_switch_", suffix=".txt")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(text)
            return self.cc(arguments + [path], app, is_checked=False)
        finally:
            self.remove(path)


class ClientToolSwitcher:
    """Points this person's tools at the hub and back, keeping a record per tool."""

    def __init__(self, *, session, record_dir: str):
        """
        Args:
            session: The :class:`ClientSwitchSession` that reaches the home
                and cc-switch.
            record_dir: Where the records are kept.
        """
        self._session = session
        self._record_dir = record_dir
        self._os_name = session.os_name

    def activate(
        self,
        *,
        base_url: str,
        api_key: str,
        tool_configs: dict,
        context_lengths: "dict | None" = None,
    ) -> list:
        """Switch each tool named to the hub and each other tool with a record back.

        Args:
            base_url: The hub's AI endpoint.
            api_key: This person's gateway key.
            tool_configs: The choices of each tool that is on.
            context_lengths: Each model's length; None names none.

        Returns:
            The tools switched this time; empty when every tool already
            stood as asked.

        Raises:
            ToolSwitchError: Naming each tool that failed; a tool that
                failed is put back, and the others stand as switched.
        """
        switched = []
        problems = []
        self._session.is_own_store = True
        try:
            self._settle_store()
        except ToolSwitchError:
            if not self.has_records():
                self._session.remove_store()
            raise
        for app in SWITCHER_APPS:
            if app not in tool_configs:
                if self.read_record(app) is None:
                    continue
                try:
                    self._point_away(app)
                except ToolSwitchError as error:
                    problems.append(f"{app}: {error}")
                continue
            try:
                if self._point_at_hub(
                    app,
                    base_url,
                    api_key,
                    tool_configs.get(app) or {},
                    context_lengths,
                ):
                    switched.append(app)
            except ToolSwitchError as error:
                problem = f"{app}: {error}"
                if self.read_record(app) is not None:
                    try:
                        self._point_away(app)
                    except ToolSwitchError as failure:
                        problem += f"; not put back: {failure}"
                problems.append(problem)
        if not self.has_records():
            self._session.is_own_store = True
            self._session.remove_store()
        if problems:
            raise self._session.failure("; ".join(problems))
        return switched

    def deactivate(self) -> list:
        """Put every tool with a record back on the provider it had before the hub.

        Returns:
            ``<tool> → <provider>`` for each tool, ``unset`` where none was
            made current.

        Raises:
            ToolSwitchError: When cc-switch cannot run, the hub's provider
                stays in it, or a file cannot be put back; the records of
                the tools not yet put back stay.
        """
        notes = []
        for app in SWITCHER_APPS:
            if self.read_record(app) is None:
                continue
            previous = self._point_away(app)
            notes.append(f"{app} → {previous or 'unset'}")
        self._session.is_own_store = True
        self._session.remove_store()
        return notes

    def has_records(self) -> bool:
        """Whether any tool has a record."""
        return any(self.read_record(app) is not None for app in SWITCHER_APPS)

    def read_record(self, app: str) -> "dict | None":
        """The record kept for one tool, or None when there is none."""
        try:
            with open(self._record_path(app), "r", encoding="utf-8") as stream:
                record = json.load(stream)
        except (OSError, ValueError):
            return None
        return record if isinstance(record, dict) and record else None

    def _settle_store(self) -> None:
        """Make the store, and give a new one its settings.

        Raises:
            ToolSwitchError: When it cannot be made or set.
        """
        self._session.prepare_store()
        if self._session.is_file(
            self._session.store_file(SWITCHER_STORE_SETTINGS_NAME)
        ):
            return
        for name, value in SWITCHER_STORE_SETTINGS:
            try:
                self._session.cc(["settings", "set", name, value], SWITCHER_APPS[0])
            except subprocess.CalledProcessError as error:
                raise self._session.failure(refusal_words(error)) from error

    def _point_at_hub(
        self,
        app: str,
        base_url: str,
        api_key: str,
        config: dict,
        lengths: "dict | None" = None,
    ) -> bool:
        """Make the hub one tool's provider, the person's own settings kept.

        Returns:
            True when the tool was switched; False when it already stood on
            the hub as asked.

        Raises:
            ToolSwitchError: If cc-switch refuses, the tool's directory
                cannot be made, or the tool's file did not end up naming
                the hub.
        """
        record = self.read_record(app)
        self._session.is_own_store = record is None or bool(record.get("is_own_store"))
        if record is None:
            record = self._adopt_once(app)
        settings = wanted(app, base_url, api_key, config, lengths)
        window = tool_window(app, config, lengths)
        limit = opencode_limit(config, lengths) if app == "opencode" else {}
        if record.get("added") == settings and self._is_active_for(
            app, str(record.get("provider_id", "") or SWITCHER_PROVIDER_ID)
        ):
            self._verify(app, base_url, api_key, config, window, limit)
            return False

        websockets = ""
        if app == "codex" and record.get("added"):
            # A value the person gave the hub's provider stays.
            held = self._session.read_text(self._main_file(app))
            if str(record["added"].get("base_url", "")) in held:
                websockets = codex_websockets(held)
        self._remove_hub(app, record, is_switch_back=False)
        provider = hub_provider_id(app, config)
        record["provider_id"] = provider
        self._write_record(app, record)
        arguments = [
            "provider",
            "add",
            "--id",
            provider,
            "--name",
            SWITCHER_PROVIDER_NAME,
        ]
        if app in SWITCHER_CONFIG_APPS:
            arguments.append(
                "--config=" + provider_config(app, base_url, api_key, config, lengths)
            )
        else:
            arguments += [
                "--base-url=" + endpoint_for(app, base_url),
                "--api-key=" + api_key,
            ]
            arguments += provider_flags(app, config)
            if app in SWITCHER_COMMON_APPS and self._common_snippet(app):
                arguments.append("--common-config")
        directory = self._dir(app)
        if not self._session.is_dir(directory):
            self._session.make_dir(directory)
        try:
            self._session.cc(arguments, app)
            self._session.cc(["use", provider], app)
        except subprocess.CalledProcessError as error:
            raise self._session.failure(refusal_words(error)) from error

        if app == "codex":
            effort = str(config.get(CODEX_EFFORT_KEY, "") or "")
            values = {}
            if effort:
                values[CODEX_EFFORT_KEY] = effort
            if window:
                values[CODEX_WINDOW_KEY] = window
            path = self._main_file(app)
            text = with_codex_websockets(
                self._session.read_text(path), websockets or "true"
            )
            self._session.write_text(path, merge_toml_top_level(text, values))
        if app == "claude":
            path = self._main_file(app)
            text = self._session.read_text(path)
            merged = with_claude_variables(text, window, settings[CLAUDE_HOUR_KEY])
            if merged != text:
                self._session.write_text(path, merged)
        if app in SWITCHER_MODEL_FILES:
            path = self._kept_path(app, SWITCHER_MODEL_FILES[app])
            text = self._session.read_text(path)
            model = default_model(app, config)
            before = str(record.get("written_model", "") or "")
            if app == "mcode":
                merged, written = with_yaml_default_model(
                    text, MCODE_MODEL_KEY, model, before
                )
            else:
                merged, written = with_default_model(text, model, before)
            if app == "codebuddy":
                merged = with_codebuddy_key(merged)
            if merged != text:
                self._session.write_text(path, merged)
            record["written_model"] = written
        for name in SWITCHER_APP_KEY_FILES[app]:
            path = self._kept_path(app, name)
            if self._session.is_file(path):
                self._session.set_mode(path, SWITCHER_KEY_FILE_MODE)
        self._verify(app, base_url, api_key, config, window, limit)
        record["added"] = settings
        self._write_record(app, record)
        return True

    def _adopt_once(self, app: str) -> dict:
        """Take the tool as it stands into cc-switch, and start its record.

        Listing is what makes cc-switch take a configuration it has never
        seen into its store, as the provider switching back returns to; the
        MCP servers and the shared settings follow for Claude Code, Codex
        and Gemini CLI. The record keeps whether the tool's directory was
        there, and its parent below the home where it has one, and each
        file a switch may write as it was, None for one that was absent.
        """
        is_present = self._session.is_file(self._main_file(app))
        dirs = app_dir(app, self._os_name)
        is_dir_present = self._session.is_dir(self._session.path(*dirs))
        kept = {}
        kept_modes = {}
        for name in SWITCHER_APP_KEPT_FILES[app]:
            path = self._kept_path(app, name)
            is_there = self._session.is_file(path)
            kept[name] = self._session.read_text(path) if is_there else None
            mode = self._session.mode_of(path) if is_there else None
            if mode is not None:
                kept_modes[name] = mode
        listed = self._providers(app)
        if is_present and app in SWITCHER_COMMON_APPS:
            self._adopt(app)
        current = ""
        if app in SWITCHER_SWITCHING_APPS:
            current = next((key for key, is_on in listed.items() if is_on), "")
        record = {
            "is_present": is_present,
            "is_dir_present": is_dir_present,
            "kept": kept,
            "kept_modes": kept_modes,
            "is_own_store": True,
            "previous": "" if current == SWITCHER_PROVIDER_ID else current,
            "added": None,
        }
        if len(dirs) > 1:
            record["is_parent_present"] = is_dir_present or self._session.is_dir(
                self._session.path(*dirs[:-1])
            )
        self._write_record(app, record)
        return record

    def _verify(
        self,
        app: str,
        base_url: str,
        api_key: str,
        config: dict,
        window: int = 0,
        limit: "dict | None" = None,
    ) -> None:
        """Read a tool's first file back and refuse when it does not name the hub.

        Raises:
            ToolSwitchError: When Claude Code's settings do not carry the
                hub's endpoint, key and model, or another tool's file does
                not name the hub's endpoint, or Codex's or Claude Code's
                does not hold the context length given, or OpenCode's the
                ``context`` and ``output`` of its ``limit``.
        """
        text = self._session.read_text(self._main_file(app))
        if app != "claude":
            if endpoint_for(app, base_url) not in text:
                raise self._session.failure(
                    "the settings file did not take the hub's endpoint"
                )
            if (
                app == "codex"
                and window
                and toml_top_level(text, CODEX_WINDOW_KEY) != str(window)
            ):
                raise self._session.failure(
                    "the settings file did not take the context length"
                )
            if app == "opencode" and limit:
                held = opencode_limit_of(text, str(config.get("model", "") or ""))
                if any(held.get(key) != limit[key] for key in ("context", "output")):
                    raise self._session.failure(
                        "the settings file did not take the context length"
                    )
            return
        try:
            settings = json.loads(text or "{}")
        except ValueError:
            settings = {}
        env = settings.get("env", {}) if isinstance(settings, dict) else {}
        env = env if isinstance(env, dict) else {}
        model = str(config.get("default", "") or "")
        if (
            env.get("ANTHROPIC_BASE_URL") != base_url
            or env.get("ANTHROPIC_AUTH_TOKEN") != api_key
            or (model and env.get("ANTHROPIC_MODEL") != model)
        ):
            raise self._session.failure(
                "the settings file did not take the hub's endpoint"
            )
        if window and env.get(CLAUDE_WINDOW_VARIABLE) != str(window):
            raise self._session.failure(
                "the settings file did not take the context length"
            )

    def _point_away(self, app: str) -> str:
        """Return one tool to the provider it had, take the hub's out, and put its files back.

        Returns:
            The provider switched back to, empty when there was none.

        Raises:
            ToolSwitchError: When cc-switch cannot run, the hub's provider
                stays in it, or a file cannot be put back; the record stays.
        """
        record = self.read_record(app) or {}
        self._session.is_own_store = not record or bool(record.get("is_own_store"))
        if self._session.is_own_store:
            self._settle_store()
        returned_to = self._remove_hub(app, record, is_switch_back=True)
        if app == "opencode":
            self._remove_migration_backup(app)
        kept = record.get("kept")
        dirs = app_dir(app, self._os_name)
        if isinstance(kept, dict):
            self._remove_made_dirs(app, kept)
            if record.get("is_dir_present") is False:
                self._session.remove_empty_dir(self._session.path(*dirs))
            if record.get("is_parent_present") is False:
                self._session.remove_empty_dir(self._session.path(*dirs[:-1]))
        else:
            path = self._main_file(app)
            if record and not record.get("is_present") and self._session.is_file(path):
                self._session.remove(path)
        with contextlib.suppress(OSError):
            os.remove(self._record_path(app))
        return returned_to

    def _remove_hub(self, app: str, record: dict, *, is_switch_back: bool) -> str:
        """Take the hub's provider out of cc-switch.

        The provider is the one the record names, ``neutrino`` where it
        names none. A switching tool on the hub goes to the provider before
        it, or the one cc-switch seeds. On a switch back the kept files go
        back before the delete and again after it; before a new add they go
        back only when the tool refuses to delete the provider its file
        names as the default. A provider still current afterwards is
        forgotten.

        Args:
            app: Which tool.
            record: Its record.
            is_switch_back: Whether the tool is being switched back, or is
                to be added again with new settings.

        Returns:
            The provider switched to, empty when no switch was made.

        Raises:
            ToolSwitchError: When cc-switch cannot list, the provider is
                still there afterwards, or a file cannot be put back.
        """
        kept = record.get("kept")
        kept = kept if isinstance(kept, dict) else None
        modes = record.get("kept_modes") or {}
        is_putting_back = is_switch_back and kept is not None
        provider = str(record.get("provider_id", "") or SWITCHER_PROVIDER_ID)
        listed = self._providers(app, is_checked=True)
        if provider not in listed:
            if is_putting_back:
                self._put_back(app, kept, modes)
            return ""
        returned_to = ""
        if app in SWITCHER_SWITCHING_APPS and listed[provider]:
            target = str(record.get("previous", "") or "")
            target = target or OFFICIAL_PROVIDER_IDS.get(app, "")
            if target and target in listed:
                self._session.cc(["use", target], app, is_checked=False)
                returned_to = target
        if is_putting_back:
            self._put_back(app, kept, modes)
        words = self._delete_hub(app, provider)
        listed = self._providers(app, is_checked=True)
        if (
            provider in listed
            and not listed[provider]
            and not is_switch_back
            and kept is not None
        ):
            self._put_back(app, kept, modes)
            words = self._delete_hub(app, provider)
            listed = self._providers(app, is_checked=True)
        if listed.get(provider):
            self._session.cc(
                ["provider", "forget", provider, DELETE_FLAG],
                app,
                is_checked=False,
            )
            listed = self._providers(app, is_checked=True)
        if provider in listed:
            raise self._session.failure(
                f"cc-switch kept the hub's provider: {words or 'it printed nothing'}"
            )
        if is_putting_back:
            self._put_back(app, kept, modes)
        return returned_to

    def _delete_hub(self, app: str, provider: str) -> str:
        """Delete the hub's provider with no question; what cc-switch printed."""
        try:
            printed = self._session.cc(
                ["provider", "delete", provider, DELETE_FLAG], app
            )
        except subprocess.CalledProcessError as error:
            return refusal_words(error)
        return printed.strip()[-WORDS_LIMIT:]

    def _put_back(self, app: str, kept: dict, modes: dict) -> None:
        """Put each file a switch may write back as it was before the first switch.

        A file that was there gets its own bytes again, and its own mode
        where one was kept; one that was absent is taken away.

        Raises:
            ToolSwitchError: When a file cannot be written.
        """
        for name, original in kept.items():
            path = self._kept_path(app, name)
            is_there = self._session.is_file(path)
            if original is None:
                if is_there:
                    self._session.remove(path)
                continue
            if not is_there or self._session.read_text(path) != original:
                self._session.write_text(path, str(original))
            mode = modes.get(name)
            if isinstance(mode, int) and self._session.mode_of(path) != mode:
                self._session.set_mode(path, mode)

    def _remove_made_dirs(self, app: str, kept: dict) -> None:
        """Take away each directory below the tool's own that held only a file absent before, once empty."""
        made = set()
        for name, original in kept.items():
            if original is not None:
                continue
            parts = name.split("/")[:-1]
            for depth in range(len(parts), 0, -1):
                made.add(tuple(parts[:depth]))
        for parts in sorted(made, key=len, reverse=True):
            self._session.remove_empty_dir(
                self._session.path(*self._dir_parts(app), *parts)
            )

    def _remove_migration_backup(self, app: str) -> None:
        """Take away OpenCode's migration backup when it holds the hub's provider."""
        path = self._kept_path(app, OPENCODE_MIGRATION_BACKUP)
        if self._session.is_file(path) and has_hub_provider(
            self._session.read_text(path)
        ):
            self._session.remove(path)

    def _dir_parts(self, app: str) -> tuple:
        """One tool's directory below the home, as parts."""
        return app_dir(app, self._os_name)

    def _dir(self, app: str) -> str:
        """One tool's directory below the home."""
        return self._session.path(*self._dir_parts(app))

    def _kept_path(self, app: str, name: str) -> str:
        """One file a switch may write, below the home."""
        return self._session.path(*self._dir_parts(app), *name.split("/"))

    def _main_file(self, app: str) -> str:
        """The file of a tool read back naming the hub."""
        return self._kept_path(app, SWITCHER_APP_KEPT_FILES[app][0])

    def _providers(self, app: str, *, is_checked: bool = False) -> dict:
        """cc-switch's providers for a tool, each id to whether it is current.

        Raises:
            ToolSwitchError: While checked, when cc-switch cannot list, so
                nothing can be said of the hub's provider.
        """
        try:
            printed = self._session.cc(
                [JSON_FLAG, "provider", "list"], app, is_checked=is_checked
            )
        except subprocess.CalledProcessError as error:
            raise self._session.failure(refusal_words(error)) from error
        return providers_of(printed)

    def _is_active_for(self, app: str, provider: str) -> bool:
        """Whether cc-switch points one tool at the hub: its provider current, or listed for an additive tool."""
        listed = self._providers(app)
        if app in SWITCHER_SWITCHING_APPS:
            return listed.get(provider) is True
        return provider in listed

    def _adopt(self, app: str) -> None:
        """Hand cc-switch what the person already had, through its own stores.

        The live MCP servers go into its MCP store, which it writes into
        every configuration it makes. The settings that belong to no
        provider go into its common snippet for the tool, unless the person
        set one already.
        """
        self._session.cc(["mcp", "import"], app, is_checked=False)
        if self._common_snippet(app):
            return
        extracted = self._session.with_payload(
            self._live_payload(app), ["config", "common", "extract", "--file"], app
        )
        snippet = without_own_keys(app, extracted.strip())
        if not snippet:
            return
        self._session.with_payload(snippet, ["config", "common", "set", "--file"], app)

    def _live_payload(self, app: str) -> str:
        """A tool's live configuration in the shape cc-switch's extract reads.

        Returns:
            JSON text: Claude's settings as they are, Codex's TOML wrapped
            as ``config``, Gemini's env lines as an object.
        """
        text = self._session.read_text(self._main_file(app))
        if app == "claude":
            return text or "{}"
        if app == "codex":
            return json.dumps({"config": text, "auth": {}})
        env = {}
        for line in text.splitlines():
            key, separator, value = line.partition("=")
            if separator and key.strip():
                env[key.strip()] = value.strip()
        return json.dumps({"env": env})

    def _common_snippet(self, app: str) -> str:
        """The common snippet cc-switch holds for a tool, empty when none."""
        output = self._session.cc(["config", "common", "show"], app, is_checked=False)
        lines = output.splitlines()
        for at, line in enumerate(lines):
            if line.strip().startswith("App:"):
                return "\n".join(lines[at + 1 :]).strip()
        return ""

    def _record_path(self, app: str) -> str:
        """Where one tool's record lives."""
        return os.path.join(self._record_dir, f"{app}.json")

    def _write_record(self, app: str, record: dict) -> None:
        """Keep one tool's record, the person's alone, whole or not at all."""
        os.makedirs(self._record_dir, mode=0o700, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=self._record_dir, prefix=".record_")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(record, stream, indent=2)
            if os.name != "nt":
                os.chmod(temporary, 0o600)
            os.replace(temporary, self._record_path(app))
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temporary)
            raise
