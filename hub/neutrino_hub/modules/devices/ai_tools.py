"""The rows of an account's AI tools, as ``accounts.json`` holds them.

One row per tool or app (agent/accounts.md, "The AI tools and what follows
them"): ``is_enabled``, whether it uses the hub's gateway for the account,
and its choices: Claude Code's four role slots, Codex's model and reasoning
effort, and every other tool's and Ayakaleaf's model. The hub cleans what
the panel sends, and fills the models nobody chose the way the desktop
client does before it hands its tools to cc-switch.
"""

from neutrino_hub.modules.devices.constants import (
    DEVICE_AI_ENABLED_KEY,
    DEVICE_AI_LEGACY_DEFAULT_ROWS,
    DEVICE_AI_LEGACY_ROWS,
    DEVICE_AI_REASONING_EFFORT_KEY,
    DEVICE_AI_REASONING_EFFORTS,
    DEVICE_AI_SWITCHED_TOOLS,
    DEVICE_AI_TOOL_CONFIG_KEYS,
)


def clean_tool_configs(raw: dict) -> dict:
    """The rows with unknown tools and choices dropped.

    Args:
        raw: What the panel sent, or what the file holds.

    Returns:
        ``{row: {is_enabled, <choice>: value}}`` for every row, in the
        table's order: ``is_enabled`` true only where it was sent true, and
        only the choices that exist and have a value; an effort outside its
        scale is dropped.
    """
    raw = raw if isinstance(raw, dict) else {}
    configs = {}
    for row, choices in DEVICE_AI_TOOL_CONFIG_KEYS.items():
        values = raw.get(row)
        values = values if isinstance(values, dict) else {}
        kept = {DEVICE_AI_ENABLED_KEY: values.get(DEVICE_AI_ENABLED_KEY) is True}
        for choice in choices:
            value = str(values.get(choice, "") or "")
            if (
                choice == DEVICE_AI_REASONING_EFFORT_KEY
                and value not in DEVICE_AI_REASONING_EFFORTS
            ):
                value = ""
            if value:
                kept[choice] = value
        configs[row] = kept
    return configs


def is_row_on(tool_configs: dict, row: str) -> bool:
    """Whether one row of an account's AI tools is on.

    Args:
        tool_configs: The account's rows.
        row: The row's key.

    Returns:
        True while the row names ``is_enabled`` true.
    """
    held = tool_configs.get(row) if isinstance(tool_configs, dict) else None
    return isinstance(held, dict) and held.get(DEVICE_AI_ENABLED_KEY) is True


def rows_on(tool_configs: dict) -> list:
    """The keys of an account's rows that are on, in the table's order."""
    return [row for row in DEVICE_AI_TOOL_CONFIG_KEYS if is_row_on(tool_configs, row)]


def switched_tools(tool_configs: dict) -> list:
    """The tools cc-switch switches whose row is on, in the table's order."""
    return [tool for tool in DEVICE_AI_SWITCHED_TOOLS if is_row_on(tool_configs, tool)]


def resolved_tool_configs(tool_configs: dict, default_model: str) -> dict:
    """The tools cc-switch switches that are on, the default model filling the unchosen models.

    Args:
        tool_configs: The cleaned rows.
        default_model: The default model the hub sends its readers.

    Returns:
        ``{tool: {<choice>: value}}`` for exactly the tools that are on:
        Claude Code's ``{default, opus, sonnet, haiku}``, Codex's ``{model,
        model_reasoning_effort}`` and every other tool's ``{model}``, every
        model filled; Codex's effort is the chosen one or empty.
    """
    resolved = {}
    for tool in switched_tools(tool_configs):
        held = tool_configs.get(tool) or {}
        resolved[tool] = {
            choice: (
                str(held.get(choice, "") or "")
                if choice == DEVICE_AI_REASONING_EFFORT_KEY
                else str(held.get(choice, "") or "") or default_model
            )
            for choice in DEVICE_AI_TOOL_CONFIG_KEYS[tool]
        }
    return resolved


def legacy_rows(is_on: bool, choices, *, is_default: bool) -> dict:
    """The rows a 0.6.4 account comes up with.

    Args:
        is_on: The account's 0.6.4 switch.
        choices: Its 0.6.4 ``tool_configs``, the four tools' choices.
        is_default: Whether it is the machine's default account.

    Returns:
        The cleaned rows: with the switch on, Claude Code's, Codex's,
        Gemini CLI's, OpenCode's, DeepSeek Harness's and SiYuan's rows on,
        and on the default account Hermes WebUI's, Ayakaleaf's and
        AstrBot's too; every other row off; the old choices kept.
    """
    held = choices if isinstance(choices, dict) else {}
    on = set(DEVICE_AI_LEGACY_ROWS)
    if is_default:
        on.update(DEVICE_AI_LEGACY_DEFAULT_ROWS)
    raw = {}
    for row in DEVICE_AI_TOOL_CONFIG_KEYS:
        values = held.get(row)
        values = dict(values) if isinstance(values, dict) else {}
        values[DEVICE_AI_ENABLED_KEY] = bool(is_on) and row in on
        raw[row] = values
    return clean_tool_configs(raw)
