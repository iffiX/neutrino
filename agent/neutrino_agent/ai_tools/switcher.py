"""Pointing one account's AI tools at the hub with cc-switch, the desktop client's steps.

These are the client's steps (``client/desktop/neutrino_client/services/
switcher.py``), run for an account on a managed machine: the same cc-switch,
the same commands in the same order, the same record per tool, the same
switch back. What differs is only where things are done: cc-switch and every
file of the account's are reached as the account, and the records are kept
under the agent's state root, root's own, never in the account's home.

Each tool of the state's ``tool_configs`` is switched on its own, and each
tool with a record that the state no longer names is switched back. Before
the hub is ever made current for Claude Code, Codex or Gemini CLI,
cc-switch is handed what the account already had: listing takes a
configuration it has never seen into its store, the live MCP servers go
into its MCP store, and the settings that belong to no provider go into its
common snippet, unless one is set. Every other tool takes the list alone.
The provider that was current beforehand is remembered. Every file of the
tool's that a switch may write is kept in the record as it was before the
first switch, or as absent, and the switch back puts each back as it was,
byte for byte, before and after it deletes the hub's provider.

A switching tool has one current provider in cc-switch; an additive tool
keeps the hub's provider beside the account's own, and the hub stands for
it while cc-switch lists that provider. OpenCode's provider goes in whole
as ``--config``. OpenCode's, Copilot CLI's and CodeBuddy Code's top-level
``model``, and MiniMax Code's ``defaultModel``, is written after the switch
when the file names none, and the record keeps it. CodeBuddy Code's
``settings.json`` also gets ``CODEBUDDY_API_KEY`` in its ``env``. Codex's
reasoning effort, its ``model_context_window`` and its provider's
``supports_websockets`` are settled into ``config.toml`` after the switch.
Claude Code's ``env`` in ``settings.json`` gets
``CLAUDE_CODE_MAX_CONTEXT_TOKENS`` while a slot names a model whose name does
not start with ``claude-``, and ``ENABLE_PROMPT_CACHING_1H`` while its choices
hold ``has_hour_cache``.

Not pure: runs cc-switch as the account and writes the records.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import subprocess
import tempfile

from neutrino_agent.ai_tools.constants import (
    AI_TOOLS_API_FORMAT_FLAG,
    AI_TOOLS_API_FORMATS,
    AI_TOOLS_APP_DIRS,
    AI_TOOLS_APP_DIRS_BY_OS,
    AI_TOOLS_APP_KEPT_FILES,
    AI_TOOLS_APP_KEY_FILES,
    AI_TOOLS_APPS,
    AI_TOOLS_BARE_ENDPOINT_APPS,
    AI_TOOLS_CLAUDE_CACHE_VARIABLES,
    AI_TOOLS_CLAUDE_HOUR_KEY,
    AI_TOOLS_CLAUDE_HOUR_VALUE,
    AI_TOOLS_CLAUDE_HOUR_VARIABLE,
    AI_TOOLS_CLAUDE_OWN_PREFIX,
    AI_TOOLS_CLAUDE_SLOT_FLAGS,
    AI_TOOLS_CLAUDE_WINDOW_KEY,
    AI_TOOLS_CLAUDE_WINDOW_VARIABLE,
    AI_TOOLS_CODE_SWITCH_FAILED,
    AI_TOOLS_CODEBUDDY_KEY_VALUE,
    AI_TOOLS_CODEBUDDY_KEY_VARIABLE,
    AI_TOOLS_CODEX_EFFORT_KEY,
    AI_TOOLS_CODEX_PROVIDER_KEY,
    AI_TOOLS_CODEX_PROVIDERS_TABLE,
    AI_TOOLS_CODEX_WEBSOCKETS_KEY,
    AI_TOOLS_CODEX_WINDOW_KEY,
    AI_TOOLS_COMMON_APPS,
    AI_TOOLS_COMMON_OWN_KEYS,
    AI_TOOLS_CONFIG_APPS,
    AI_TOOLS_DELETE_FLAG,
    AI_TOOLS_ENDPOINT_SUFFIX,
    AI_TOOLS_JSON_FLAG,
    AI_TOOLS_KEY_DIGEST_CHARS,
    AI_TOOLS_KEY_FILE_MODE,
    AI_TOOLS_MCODE_MODEL_KEY,
    AI_TOOLS_MCODE_MODEL_PREFIX,
    AI_TOOLS_MODEL_ENTRY_APPS,
    AI_TOOLS_MODEL_FILES,
    AI_TOOLS_MODEL_KEY,
    AI_TOOLS_OFFICIAL_PROVIDERS,
    AI_TOOLS_OPENCODE_LIMIT_KEY,
    AI_TOOLS_OPENCODE_MIGRATION_BACKUP,
    AI_TOOLS_OPENCODE_NPM,
    AI_TOOLS_OPENCODE_OUTPUT_MAX,
    AI_TOOLS_PROVIDER_ID,
    AI_TOOLS_PROVIDER_NAME,
    AI_TOOLS_RECORD_SUFFIX,
    AI_TOOLS_STORE_SETTINGS,
    AI_TOOLS_STORE_SETTINGS_NAME,
    AI_TOOLS_SWITCHING_APPS,
    AI_TOOLS_WORDS_LIMIT,
)
from neutrino_agent.exceptions import ToolSwitchError
from neutrino_agent.modules.comfyui.constants import COMFYUI_TOOL_FILES
from neutrino_agent.modules.comfyui.mcp_entries import (
    command_programs,
    entry_in,
    without_entry,
)


def endpoint_for(app: str, base_url: str) -> str:
    """The hub's endpoint as one tool's provider must carry it."""
    suffix = "" if app in AI_TOOLS_BARE_ENDPOINT_APPS else AI_TOOLS_ENDPOINT_SUFFIX
    return base_url.rstrip("/") + suffix


def app_dir(app: str, os_name: str) -> tuple:
    """One tool's directory below the account's home, as the system places it."""
    return AI_TOOLS_APP_DIRS_BY_OS.get(os_name, {}).get(app) or AI_TOOLS_APP_DIRS[app]


def model_flags(app: str, config: dict) -> list:
    """The provider-add flags carrying the chosen models.

    Args:
        app: Which tool.
        config: The tool's choices.

    Returns:
        Flag and value joined with ``=``, one item each.
    """
    flags = []
    if app == "claude":
        for slot, flag in AI_TOOLS_CLAUDE_SLOT_FLAGS.items():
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
    if app in AI_TOOLS_API_FORMATS:
        flags.append(AI_TOOLS_API_FORMAT_FLAG + "=" + AI_TOOLS_API_FORMATS[app])
    return flags


def provider_config(
    app: str,
    base_url: str,
    api_key: str,
    config: dict,
    lengths: "dict | None" = None,
) -> str:
    """OpenCode's provider whole, as ``provider add --config`` takes it.

    Args:
        app: Which tool.
        base_url: The gateway's endpoint.
        api_key: The device's gateway key.
        config: The tool's choices.
        lengths: Each model's ``{context_length, input_limit,
            output_limit}``; None names none.

    Returns:
        JSON of ``{npm, name, options: {baseURL, apiKey}, models}``, the
        models naming the tool's one model with its ``limit`` where it has
        a length.
    """
    model = str(config.get("model", "") or "")
    entry = {"name": model}
    limit = opencode_limit(config, lengths)
    if limit:
        entry[AI_TOOLS_OPENCODE_LIMIT_KEY] = limit
    return json.dumps(
        {
            "npm": AI_TOOLS_OPENCODE_NPM,
            "name": AI_TOOLS_PROVIDER_NAME,
            "options": {"baseURL": endpoint_for(app, base_url), "apiKey": api_key},
            "models": {model: entry} if model else {},
        }
    )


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
    output = _count(length.get("output_limit")) or AI_TOOLS_OPENCODE_OUTPUT_MAX
    return {"context": context, "output": min(output, context // 2)}


def opencode_limit_of(text: str, model: str) -> dict:
    """The ``limit`` an OpenCode file gives the hub's model.

    Args:
        text: The file as it stands.
        model: The hub's model.

    Returns:
        The model's ``limit`` in the hub's provider; empty when the file
        does not read or holds none.
    """
    try:
        document = json.loads(text or "{}")
    except ValueError:
        return {}
    providers = document.get("provider") if isinstance(document, dict) else None
    provider = (
        providers.get(AI_TOOLS_PROVIDER_ID) if isinstance(providers, dict) else None
    )
    models = provider.get("models") if isinstance(provider, dict) else None
    entry = models.get(model) if isinstance(models, dict) else None
    limit = entry.get(AI_TOOLS_OPENCODE_LIMIT_KEY) if isinstance(entry, dict) else None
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
    if app not in AI_TOOLS_MODEL_FILES or not model:
        return ""
    if app in AI_TOOLS_MODEL_ENTRY_APPS:
        return model
    if app == "mcode":
        return f"{AI_TOOLS_MCODE_MODEL_PREFIX}{AI_TOOLS_PROVIDER_ID}/{model}"
    return f"{AI_TOOLS_PROVIDER_ID}/{model}"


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
    if app in AI_TOOLS_MODEL_ENTRY_APPS and model:
        return model
    return AI_TOOLS_PROVIDER_ID


def with_default_model(text: str, model: str, written: str) -> "tuple[str, str]":
    """A tool's JSON file with its top-level ``model`` set to the hub's model.

    A ``model`` the file names other than ``written`` is the account's own and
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
    current = document.get(AI_TOOLS_MODEL_KEY)
    if AI_TOOLS_MODEL_KEY in document and (not written or current != written):
        return text, ""
    if current == model or (current is None and not model):
        return text, model
    if model:
        document[AI_TOOLS_MODEL_KEY] = model
    else:
        document.pop(AI_TOOLS_MODEL_KEY, None)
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

    A value the file names other than ``written`` is the account's own and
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
    if not isinstance(env, dict) or AI_TOOLS_CODEBUDDY_KEY_VARIABLE in env:
        return text
    document["env"] = {
        **env,
        AI_TOOLS_CODEBUDDY_KEY_VARIABLE: AI_TOOLS_CODEBUDDY_KEY_VALUE,
    }
    ending = "\n" if text.endswith("\n") or not text else ""
    return json.dumps(document, indent=2, ensure_ascii=False) + ending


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
    for slot in AI_TOOLS_CLAUDE_SLOT_FLAGS:
        model = str(config.get(slot, "") or "")
        if model and not model.startswith(AI_TOOLS_CLAUDE_OWN_PREFIX):
            number = one_number(held.get(model))
            if number:
                numbers.append(number)
    return min(numbers) if numbers else 0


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
        env[AI_TOOLS_CLAUDE_WINDOW_VARIABLE] = str(window)
    if has_hour_cache and not any(
        name in env for name in AI_TOOLS_CLAUDE_CACHE_VARIABLES
    ):
        env[AI_TOOLS_CLAUDE_HOUR_VARIABLE] = AI_TOOLS_CLAUDE_HOUR_VALUE
    if env == held:
        return text
    document["env"] = env
    ending = "\n" if text.endswith("\n") else ""
    return json.dumps(document, indent=2, ensure_ascii=False) + ending


def toml_top_level(text: str, key: str) -> str:
    """One top-level key's value in a TOML text, as written.

    Args:
        text: The file as it stands.
        key: The key.

    Returns:
        What follows ``=`` on the key's line before any section, stripped;
        empty when the key is not there.
    """
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            return ""
        name, separator, value = stripped.partition("=")
        if separator and name.strip() == key:
            return value.strip()
    return ""


def codex_table(text: str) -> "tuple[int, int]":
    """Where a Codex file holds the provider it names.

    Args:
        text: The file as it stands.

    Returns:
        The index of the line after the table's header and the index of the
        line after the table, both 0 when there is no such table.
    """
    provider = toml_top_level(text, AI_TOOLS_CODEX_PROVIDER_KEY).strip("\"'")
    lines = text.splitlines()
    heads = [index for index, line in enumerate(lines) if line.lstrip().startswith("[")]
    for head, end in zip(heads, heads[1:] + [len(lines)]):
        name = lines[head].strip().strip("[]").replace('"', "").replace("'", "")
        if provider and name == f"{AI_TOOLS_CODEX_PROVIDERS_TABLE}.{provider}":
            return head + 1, end
    return 0, 0


def codex_websockets(text: str) -> str:
    """The ``supports_websockets`` of the provider a Codex file names, as written; empty for none."""
    start, end = codex_table(text)
    for line in text.splitlines()[start:end]:
        name, separator, value = line.partition("=")
        if separator and name.strip() == AI_TOOLS_CODEX_WEBSOCKETS_KEY:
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
    lines.insert(start, f"{AI_TOOLS_CODEX_WEBSOCKETS_KEY} = {value}\n")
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
        base_url: The gateway's endpoint.
        api_key: The device's gateway key.
        config: The tool's choices.
        lengths: Each model's ``{context_length, input_limit,
            output_limit}``; None names none.

    Returns:
        The endpoint, a digest of the key, the flags, Codex's effort and
        ``model_context_window`` with its ``supports_websockets``, Claude
        Code's ``max_context_tokens``, 0 for none, and its
        ``has_hour_cache``, the top-level ``model`` of a tool that gets one,
        CodeBuddy Code's ``CODEBUDDY_API_KEY`` and OpenCode's ``limit``,
        empty for none; the key itself is never written down.
    """
    settings = {
        "base_url": endpoint_for(app, base_url),
        "key_digest": hashlib.sha256(api_key.encode("utf-8")).hexdigest()[
            :AI_TOOLS_KEY_DIGEST_CHARS
        ],
        "flags": provider_flags(app, config),
        "effort": (
            str(config.get(AI_TOOLS_CODEX_EFFORT_KEY, "") or "")
            if app == "codex"
            else ""
        ),
    }
    if app == "codex":
        settings[AI_TOOLS_CODEX_WINDOW_KEY] = tool_window(app, config, lengths)
        settings[AI_TOOLS_CODEX_WEBSOCKETS_KEY] = True
    if app == "claude":
        settings[AI_TOOLS_CLAUDE_WINDOW_KEY] = tool_window(app, config, lengths)
        settings[AI_TOOLS_CLAUDE_HOUR_KEY] = (
            config.get(AI_TOOLS_CLAUDE_HOUR_KEY) is True
        )
    if app in AI_TOOLS_MODEL_FILES:
        settings[AI_TOOLS_MODEL_KEY] = default_model(app, config)
    if app == "codebuddy":
        settings[AI_TOOLS_CODEBUDDY_KEY_VARIABLE] = AI_TOOLS_CODEBUDDY_KEY_VALUE
    if app == "opencode":
        settings[AI_TOOLS_OPENCODE_LIMIT_KEY] = opencode_limit(config, lengths)
    return settings


def has_hub_provider(text: str) -> bool:
    """Whether an OpenCode file's text names the hub's provider."""
    try:
        document = json.loads(text)
    except ValueError:
        return False
    providers = document.get("provider") if isinstance(document, dict) else None
    return isinstance(providers, dict) and AI_TOOLS_PROVIDER_ID in providers


def without_own_keys(app: str, snippet: str) -> str:
    """A common snippet with the provider's own keys taken out.

    Args:
        app: Which tool.
        snippet: What cc-switch extracted, in the tool's snippet format.

    Returns:
        The snippet to keep, empty when nothing is left of it.
    """
    own = AI_TOOLS_COMMON_OWN_KEYS.get(app, ())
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


def refusal_words(error: "subprocess.CalledProcessError") -> str:
    """What cc-switch said when it exited non-zero, trimmed."""
    output = (error.stderr or error.output or "").strip()
    return output[-AI_TOOLS_WORDS_LIMIT:] or "cc-switch refused"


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


class AiToolsAccountSwitcher:
    """Points one account's tools at the hub and back, keeping a record per tool."""

    def __init__(self, *, session, record_dir: str):
        """
        Args:
            session: The :class:`AiToolsAccountSession` that reaches the
                account.
            record_dir: Where this account's records are kept, root's own.
        """
        self._session = session
        self._record_dir = record_dir
        self._os_name = session.os_name

    def is_current(
        self,
        *,
        base_url: str,
        api_key: str,
        tool_configs: dict,
        context_lengths: "dict | None" = None,
    ) -> bool:
        """Whether every tool named carries the wanted settings and no other tool has a record.

        Args:
            base_url: The gateway's endpoint.
            api_key: The device's gateway key.
            tool_configs: The choices of each tool that is on.
            context_lengths: Each model's length; None names none.

        Returns:
            True when nothing would change; nothing is run to answer.
        """
        for app in AI_TOOLS_APPS:
            record = self.read_record(app)
            if app not in tool_configs:
                if record is not None:
                    return False
                continue
            config = tool_configs.get(app) or {}
            if record is None or record.get("added") != wanted(
                app, base_url, api_key, config, context_lengths
            ):
                return False
        return True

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
            base_url: The gateway's endpoint.
            api_key: The device's gateway key.
            tool_configs: The choices of each tool that is on.
            context_lengths: Each model's length; None names none.

        Returns:
            The tools switched this time; empty when every tool already
            stood as asked.

        Raises:
            ToolSwitchError: ``switch_failed`` naming each tool that failed;
                a tool that failed is put back, and the others stand as
                switched.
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
        for app in AI_TOOLS_APPS:
            if app not in tool_configs:
                if self.read_record(app) is None:
                    continue
                try:
                    self._point_away(app)
                except ToolSwitchError as error:
                    problems.append(f"{app}: {error.params.get('detail', error.code)}")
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
                if error.code != AI_TOOLS_CODE_SWITCH_FAILED:
                    raise
                problem = f"{app}: {error.params.get('detail', '')}"
                if self.read_record(app) is not None:
                    try:
                        self._point_away(app)
                    except ToolSwitchError as failure:
                        problem += "; not put back: " + str(
                            failure.params.get("detail", failure.code)
                        )
                problems.append(problem)
        self._drop_gone_comfyui()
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
        for app in AI_TOOLS_APPS:
            if self.read_record(app) is None:
                continue
            previous = self._point_away(app)
            notes.append(f"{app} → {previous or 'unset'}")
        self._drop_gone_comfyui()
        self._session.is_own_store = True
        self._session.remove_store()
        return notes

    def has_records(self) -> bool:
        """Whether any tool of this account has a record."""
        return any(self.read_record(app) is not None for app in AI_TOOLS_APPS)

    def read_record(self, app: str) -> "dict | None":
        """The record kept for one tool, or None when there is none."""
        try:
            with open(self._record_path(app), "r", encoding="utf-8") as stream:
                record = json.load(stream)
        except (OSError, ValueError):
            return None
        return record if isinstance(record, dict) and record else None

    def _settle_store(self) -> None:
        """Make the store as the account, and give a new one its settings.

        Raises:
            ToolSwitchError: When it cannot be made or set.
        """
        self._session.prepare_store()
        if self._session.is_file(
            self._session.store_file(AI_TOOLS_STORE_SETTINGS_NAME)
        ):
            return
        for name, value in AI_TOOLS_STORE_SETTINGS:
            try:
                self._session.cc(["settings", "set", name, value], AI_TOOLS_APPS[0])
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
        """Make the hub one tool's provider, the account's own settings kept.

        Returns:
            True when the tool was switched; False when it already stood on
            the hub as asked.

        Raises:
            ToolSwitchError: If cc-switch refuses, or if the tool's file did
                not end up naming the hub.
        """
        record = self.read_record(app)
        self._session.is_own_store = record is None or bool(record.get("is_own_store"))
        if record is None:
            record = self._adopt_once(app)
        settings = wanted(app, base_url, api_key, config, lengths)
        window = tool_window(app, config, lengths)
        limit = opencode_limit(config, lengths) if app == "opencode" else {}
        if record.get("added") == settings and self._is_active_for(
            app, str(record.get("provider_id", "") or AI_TOOLS_PROVIDER_ID)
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
            AI_TOOLS_PROVIDER_NAME,
        ]
        if app in AI_TOOLS_CONFIG_APPS:
            arguments.append(
                "--config=" + provider_config(app, base_url, api_key, config, lengths)
            )
        else:
            arguments += [
                "--base-url=" + endpoint_for(app, base_url),
                "--api-key=" + api_key,
            ]
            arguments += provider_flags(app, config)
            if app in AI_TOOLS_COMMON_APPS and self._common_snippet(app):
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
            effort = str(config.get(AI_TOOLS_CODEX_EFFORT_KEY, "") or "")
            values = {}
            if effort:
                values[AI_TOOLS_CODEX_EFFORT_KEY] = effort
            if window:
                values[AI_TOOLS_CODEX_WINDOW_KEY] = window
            path = self._main_file(app)
            text = with_codex_websockets(
                self._session.read_text(path), websockets or "true"
            )
            self._session.write_text(path, merge_toml_top_level(text, values))
        if app == "claude":
            path = self._main_file(app)
            text = self._session.read_text(path)
            merged = with_claude_variables(
                text, window, settings[AI_TOOLS_CLAUDE_HOUR_KEY]
            )
            if merged != text:
                self._session.write_text(path, merged)
        if app in AI_TOOLS_MODEL_FILES:
            path = self._kept_path(app, AI_TOOLS_MODEL_FILES[app])
            text = self._session.read_text(path)
            model = default_model(app, config)
            before = str(record.get("written_model", "") or "")
            if app == "mcode":
                merged, written = with_yaml_default_model(
                    text, AI_TOOLS_MCODE_MODEL_KEY, model, before
                )
            else:
                merged, written = with_default_model(text, model, before)
            if app == "codebuddy":
                merged = with_codebuddy_key(merged)
            if merged != text:
                self._session.write_text(path, merged)
            record["written_model"] = written
        for name in AI_TOOLS_APP_KEY_FILES[app]:
            path = self._kept_path(app, name)
            if self._session.is_file(path):
                self._session.set_mode(path, AI_TOOLS_KEY_FILE_MODE)
        self._verify(app, base_url, api_key, config, window, limit)
        record["added"] = settings
        self._write_record(app, record)
        return True

    def _adopt_once(self, app: str) -> dict:
        """Take the tool as it stands into cc-switch, and start its record.

        The record keeps whether the tool's directory was there, and its
        parent below the home where it has one, and each file a switch may
        write as it was, None for one that was absent.
        """
        is_present = self._session.is_file(self._main_file(app))
        dirs = app_dir(app, self._os_name)
        is_dir_present = self._session.is_dir(self._session.path(*dirs))
        kept = {}
        kept_modes = {}
        for name in AI_TOOLS_APP_KEPT_FILES[app]:
            path = self._kept_path(app, name)
            is_there = self._session.is_file(path)
            kept[name] = self._session.read_kept(path) if is_there else None
            mode = self._session.mode_of(path) if is_there else None
            if mode is not None:
                kept_modes[name] = mode
        listed = self._providers(app)
        if is_present and app in AI_TOOLS_COMMON_APPS:
            self._adopt(app)
        current = ""
        if app in AI_TOOLS_SWITCHING_APPS:
            current = next((key for key, is_on in listed.items() if is_on), "")
        record = {
            "is_present": is_present,
            "is_dir_present": is_dir_present,
            "kept": kept,
            "kept_modes": kept_modes,
            "is_own_store": True,
            "previous": "" if current == AI_TOOLS_PROVIDER_ID else current,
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
                and toml_top_level(text, AI_TOOLS_CODEX_WINDOW_KEY) != str(window)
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
        if window and env.get(AI_TOOLS_CLAUDE_WINDOW_VARIABLE) != str(window):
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
        provider = str(record.get("provider_id", "") or AI_TOOLS_PROVIDER_ID)
        listed = self._providers(app, is_checked=True)
        if provider not in listed:
            if is_putting_back:
                self._put_back(app, kept, modes)
            return ""
        returned_to = ""
        if app in AI_TOOLS_SWITCHING_APPS and listed[provider]:
            target = str(record.get("previous", "") or "")
            target = target or AI_TOOLS_OFFICIAL_PROVIDERS.get(app, "")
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
                ["provider", "forget", provider, AI_TOOLS_DELETE_FLAG],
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
                ["provider", "delete", provider, AI_TOOLS_DELETE_FLAG], app
            )
        except subprocess.CalledProcessError as error:
            return refusal_words(error)
        return printed.strip()[-AI_TOOLS_WORDS_LIMIT:]

    def _put_back(self, app: str, kept: dict, modes: dict) -> None:
        """Put each file a switch may write back as it was before the first switch.

        A file that was there gets its own text again, byte for byte, and
        its own mode where one was kept; one that was absent is taken away.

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
            if not is_there or self._session.read_kept(path) != original:
                self._session.write_text(path, original)
            mode = modes.get(name)
            if isinstance(mode, int) and self._session.mode_of(path) != mode:
                self._session.set_mode(path, mode)

    def _remove_made_dirs(self, app: str, kept: dict) -> None:
        """Take away each directory below the tool's own that held only a file absent before, once empty."""
        made = set()
        for name, original in kept.items():
            parts = name.split("/")[:-1]
            if original is not None:
                continue
            for depth in range(len(parts), 0, -1):
                made.add(tuple(parts[:depth]))
        for parts in sorted(made, key=len, reverse=True):
            self._session.remove_empty_dir(
                self._session.path(*self._dir_parts(app), *parts)
            )

    def _drop_gone_comfyui(self) -> None:
        """Take a ``comfyui`` MCP server whose program is gone out of Claude Code's, Codex's and OpenCode's files.

        cc-switch writes its own store's MCP servers into a tool's file at
        each run, the ``comfyui`` entry of a ComfyUI uninstalled since among
        them, so this runs after the last run of a switch or a switch back.

        Raises:
            ToolSwitchError: When a file cannot be written.
        """
        for tool, parts in COMFYUI_TOOL_FILES.items():
            path = self._session.path(*parts)
            if not self._session.is_file(path):
                continue
            text = self._session.read_text(path)
            try:
                entry = entry_in(tool, text)
            except ValueError:
                continue
            programs = command_programs(entry) if entry is not None else []
            if not programs or os.path.isfile(programs[0]):
                continue
            changed = without_entry(tool, text)
            if changed is not None:
                self._session.write_text(path, changed)

    def _remove_migration_backup(self, app: str) -> None:
        """Take away OpenCode's migration backup when it holds the hub's provider."""
        path = self._kept_path(app, AI_TOOLS_OPENCODE_MIGRATION_BACKUP)
        if self._session.is_file(path) and has_hub_provider(
            self._session.read_text(path)
        ):
            self._session.remove(path)

    def _dir_parts(self, app: str) -> tuple:
        """One tool's directory below the account's home, as parts."""
        return app_dir(app, self._os_name)

    def _dir(self, app: str) -> str:
        """One tool's directory below the account's home."""
        return self._session.path(*self._dir_parts(app))

    def _kept_path(self, app: str, name: str) -> str:
        """One file a switch may write, below the account's home."""
        return self._session.path(*self._dir_parts(app), *name.split("/"))

    def _main_file(self, app: str) -> str:
        """The file of a tool read back naming the hub."""
        return self._kept_path(app, AI_TOOLS_APP_KEPT_FILES[app][0])

    def _providers(self, app: str, *, is_checked: bool = False) -> dict:
        """cc-switch's providers for a tool, each id to whether it is current.

        Raises:
            ToolSwitchError: While checked, when cc-switch cannot list, so
                nothing can be said of the hub's provider.
        """
        try:
            printed = self._session.cc(
                [AI_TOOLS_JSON_FLAG, "provider", "list"], app, is_checked=is_checked
            )
        except subprocess.CalledProcessError as error:
            raise self._session.failure(refusal_words(error)) from error
        return providers_of(printed)

    def _is_active_for(self, app: str, provider: str) -> bool:
        """Whether cc-switch points one tool at the hub: its provider current, or listed for an additive tool."""
        listed = self._providers(app)
        if app in AI_TOOLS_SWITCHING_APPS:
            return listed.get(provider) is True
        return provider in listed

    def _adopt(self, app: str) -> None:
        """Hand cc-switch what the account already had, through its own stores."""
        self._session.cc(["mcp", "import"], app, is_checked=False)
        if self._common_snippet(app):
            return
        extracted = self._with_payload(
            self._live_payload(app), ["config", "common", "extract", "--file"], app
        )
        snippet = without_own_keys(app, extracted.strip())
        if not snippet:
            return
        self._with_payload(snippet, ["config", "common", "set", "--file"], app)

    def _with_payload(self, text: str, arguments: list, app: str) -> str:
        """Run one cc-switch call that reads a file, the file the account's own and gone afterwards."""
        path = self._session.payload_path()
        self._session.write_text(path, text)
        try:
            return self._session.cc(arguments + [path], app, is_checked=False)
        finally:
            self._session.remove_payload()

    def _live_payload(self, app: str) -> str:
        """A tool's live configuration in the shape cc-switch's extract reads."""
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
        return os.path.join(self._record_dir, app + AI_TOOLS_RECORD_SUFFIX)

    def _write_record(self, app: str, record: dict) -> None:
        """Keep one tool's record, root's own, whole or not at all."""
        os.makedirs(self._record_dir, mode=0o700, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=self._record_dir, prefix=".record_")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(record, stream, indent=2)
            os.chmod(temporary, 0o600)
            os.replace(temporary, self._record_path(app))
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temporary)
            raise
