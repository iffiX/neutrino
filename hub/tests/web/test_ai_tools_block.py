"""An account's AI tools block in the panel, held against the standard.

What these pin: the rows of ``ai_tool_rows.ts`` mirroring the hub's tables,
in cc-switch's order with each row's icon file; the block's two tabs with
their ``on/total`` chips, no tab bar with one tab, **All on** and **All off**
for the open tab, a row's switch, icon and name with its pickers only while
on, an off row and **All on** held off while the gateway serves no model,
and the list eight rows high; the account form's block, its Other apps rows,
its **Cancel** and **Save** at its bottom right and its request with no switch of its
own; the account row's dot while a switched tool is on; the Ayakaleaf model
panel gone; and the words in both languages as ui_text.md writes them.
"""

import json
import re
from pathlib import Path

import pytest

from neutrino_hub.modules.devices.constants import (
    DEVICE_AI_CODING_TOOLS,
    DEVICE_AI_OTHER_APPS,
    DEVICE_AI_SWITCHED_TOOLS,
    DEVICE_AI_TOOL_CONFIG_KEYS,
)

HUB_DIR = Path(__file__).resolve().parents[2]
FRONTEND_SRC_DIR = HUB_DIR / "frontend/src"
COMPONENTS_DIR = FRONTEND_SRC_DIR / "components"
LOCALES_DIR = FRONTEND_SRC_DIR / "locales"
ICONS_DIR = HUB_DIR.parent / "images/icons/modules"
UI_TEXT = HUB_DIR.parent / "skills/core-code-author/design/ui/ui_text.md"
LANGUAGES = ("en", "zh-CN")
# The tool names ui_text.md writes for ``ui.ai_tools.tool_<key>``, in its order.
TOOL_NAMES = (
    "Claude Code",
    "Claude Desktop",
    "Codex",
    "Gemini CLI",
    "Grok Build",
    "OpenCode",
    "OpenClaw",
    "Hermes Agent",
    "pi",
    "MiniMax Code",
    "Kimi Code",
    "DeepSeek Harness",
    "Antigravity CLI",
    "Oh My Pi",
    "Copilot CLI",
    "WorkBuddy",
    "CodeBuddy Code",
    "ZCode",
    "Qoder CLI",
    "SiYuan",
    "Hermes WebUI",
    "Ayakaleaf",
    "AstrBot",
)
# The rows whose icon file ui_behavior.md leaves to the generic glyph.
GENERIC_ICONS = ("hermes_webui",)


def flat(text: str) -> str:
    return " ".join(text.split())


def source(path: Path) -> str:
    return flat(path.read_text(encoding="utf-8"))


def rows_source() -> str:
    return source(FRONTEND_SRC_DIR / "ai_tool_rows.ts")


def string_list(text: str, name: str) -> list:
    body = text[text.index(f"export const {name} = [") :]
    body = body[: body.index("]")]
    return re.findall(r'"(\w+)"', body)


def icon_table(text: str) -> dict:
    body = text[text.index("export const TOOL_ICONS") :]
    body = body[: body.index("};")]
    return dict(re.findall(r'(\w+): "(\w+)"', body))


def words(language: str) -> dict:
    path = LOCALES_DIR / language / "modules.json"
    return json.loads(path.read_text(encoding="utf-8"))


def ui_text_row(key: str) -> tuple:
    for line in UI_TEXT.read_text(encoding="utf-8").splitlines():
        if line.startswith(f"| `{key}`"):
            cells = [cell.strip() for cell in line.strip("|").split(" | ")]
            return cells[1], cells[2]
    raise AssertionError(key)


def test_the_rows_mirror_the_hub_s_tables_in_cc_switch_s_order():
    rows = rows_source()

    assert tuple(string_list(rows, "CODING_AGENT_TOOLS")) == DEVICE_AI_CODING_TOOLS
    assert 'export const ACCOUNT_APP = "siyuan";' in rows
    assert DEVICE_AI_OTHER_APPS[0] == "siyuan"
    assert (
        "export const SWITCHED_TOOLS = CODING_AGENT_TOOLS.filter( "
        "(tool) => !MODULE_ROWS.includes(tool), );"
    ) in rows
    assert "dsh" not in DEVICE_AI_SWITCHED_TOOLS
    assert set(icon_table(rows)) == set(DEVICE_AI_TOOL_CONFIG_KEYS)


def test_every_row_s_icon_is_a_file_or_the_generic_glyph():
    for tool, icon in icon_table(rows_source()).items():
        path = ICONS_DIR / f"{icon}.svg"
        assert path.exists() or icon in GENERIC_ICONS, tool


def test_each_row_s_choices_are_the_hub_s():
    rows = rows_source()
    choices = rows[rows.index("export function choicesOf") :]
    choices = choices[: choices.index("export function isRowOn")]

    assert 'if (tool === "claude") { return CLAUDE_SLOTS; }' in choices
    assert 'if (tool === "codex") { return [MODEL_KEY, EFFORT_KEY]; }' in choices
    assert "return PLAIN_ROWS.includes(tool) ? [] : [MODEL_KEY];" in choices
    plain = string_list(
        rows.replace("const PLAIN_ROWS", "export const PLAIN_ROWS"), "PLAIN_ROWS"
    )
    assert plain == [
        row for row, keys in DEVICE_AI_TOOL_CONFIG_KEYS.items() if keys == ()
    ]
    assert DEVICE_AI_TOOL_CONFIG_KEYS["claude"] == tuple(
        string_list(rows.replace(": AiToolChoice[]", ""), "CLAUDE_SLOTS")
    )


def test_the_block_draws_two_tabs_with_their_counts_and_none_with_one():
    block = source(COMPONENTS_DIR / "ai_tools_block.tsx")

    assert (
        "{ key: CODING_TAB, tools: CODING_AGENT_TOOLS }, "
        "{ key: OTHER_TAB, tools: otherApps }, ].filter((tab) => tab.tools.length > 0);"
    ) in block
    assert "{tabs.length > 1 && (" in block
    assert "{t(`ui.ai_tools.${tab.key}`)}" in block
    assert "{onCount(tab.tools)}/{tab.tools.length}" in block


def test_the_title_is_a_card_title_with_the_bar_on_its_line_under_one_tab():
    block = source(COMPONENTS_DIR / "ai_tools_block.tsx")
    form = source(COMPONENTS_DIR / "account_form.tsx")

    assert (
        '<div className="ai_tools_head"> <h3>{title}</h3> '
        "{tabs.length === 1 && bulk} </div>"
    ) in block
    assert 'title={t("ui.accounts.ai_tools")}' in form
    assert "panel_title" not in block


def test_a_narrow_list_puts_the_pickers_under_the_name():
    style = (COMPONENTS_DIR / "ai_tools_block.css").read_text(encoding="utf-8")

    assert "container: ai_tools / inline-size;" in style
    assert "@container ai_tools (max-width: 760px)" in style
    assert re.search(r"\.ai_tools_cells:empty \{\s*display: none;", style)


def test_all_on_and_all_off_turn_the_open_tab_s_rows():
    block = source(COMPONENTS_DIR / "ai_tools_block.tsx")
    set_all = block[block.index("const setAll = ") :]
    set_all = set_all[: set_all.index("onChange(next); };")]

    assert "for (const tool of tools) {" in set_all
    assert "next[tool] = { ...rowOf(tool), is_enabled: isOn };" in set_all
    assert (
        "disabled={ isDisabled || !isGatewayServing || openOnCount === tools.length }"
    ) in block
    assert "disabled={isDisabled || openOnCount === 0}" in block
    assert block.index('t("ui.ai_tools.all_on")') < block.index(
        't("ui.ai_tools.all_off")'
    )


def test_a_row_is_its_switch_icon_and_name_with_pickers_while_on():
    block = source(COMPONENTS_DIR / "ai_tools_block.tsx")

    assert "<ModuleIcon name={TOOL_ICONS[tool] ?? tool} size={ICON_PX} />" in block
    assert "const name = t(`ui.ai_tools.tool_${tool}`);" in block
    assert "{row.is_enabled && choicesOf(tool).map((choice) => (" in block
    assert (
        "isDisabled={ isDisabled || (!row.is_enabled && !isGatewayServing) }" in block
    )
    assert '{ id: GATEWAY_DEFAULT, name: t("ui.ai_tools.gateway_default") },' in block
    assert (
        '{!isGatewayServing && ( <span className="field_hint">'
        '{t("code.gateway_not_serving")}</span> )}'
    ) in block


def test_a_choice_set_back_to_the_default_leaves_the_row():
    block = source(COMPONENTS_DIR / "ai_tools_block.tsx")
    pick = block[block.index("const pick = ") :]
    pick = pick[: pick.index("setRow(tool, row); };")]

    assert "if (value === GATEWAY_DEFAULT) { delete row[choice]; }" in pick


def test_the_list_stands_eight_rows_high():
    block = source(COMPONENTS_DIR / "ai_tools_block.tsx")
    style = (COMPONENTS_DIR / "ai_tools_block.css").read_text(encoding="utf-8")

    assert "const VISIBLE_ROWS = 8;" in block
    assert "list.children.length > VISIBLE_ROWS" in block
    assert re.search(r"\.ai_tools_list \{[^}]*overflow-y: auto;", style)
    assert re.search(
        r"\.ai_tools_cells \{[^}]*grid-template-columns: repeat\(2, minmax\(0, \d+px\)\);",
        style,
    )


def test_the_form_holds_the_block_and_sends_the_rows_alone():
    form = source(COMPONENTS_DIR / "account_form.tsx")
    request = form[form.index("const request: AccountSetRequest = {") :]
    request = request[: request.index("};")]

    assert "tool_configs: form.tool_configs," in request
    assert "is_ai_tools_enabled" not in form
    assert "<AiToolsBlock" in form
    assert "isGatewayServing={view.is_gateway_serving}" in form
    assert (
        "...(account?.modules.includes(ACCOUNT_APP) === true ? [ACCOUNT_APP] : []), "
        "...(isDefault ? view.other_apps : []),"
    ) in form
    assert (
        '? view.default_account === "" : account.account === view.default_account;'
        in form
    )


def test_the_form_ends_in_cancel_and_save_at_its_bottom_right():
    form = source(COMPONENTS_DIR / "account_form.tsx")
    foot = form[form.index('<div className="inline_form_actions">') :]
    foot = foot[: foot.index("</div>")]

    assert (
        '<button type="button" className="button button--ghost" '
        'onClick={onCancel} > {t("ui.accounts.cancel")} </button>'
    ) in foot
    assert foot.index('{t("ui.accounts.cancel")}') < foot.index(
        '{t("ui.accounts.save")}'
    )
    assert "disabled={!isReady} onClick={askSave}" in foot
    assert "ApplyBar" not in form
    assert "ui.accounts.apply" not in form
    assert "inline_form account_form" in form


def test_the_account_row_shows_its_result_while_a_switched_tool_is_on():
    rows = rows_source()
    panel = source(COMPONENTS_DIR / "accounts_panel.tsx")

    assert ("return SWITCHED_TOOLS.some((tool) => isRowOn(configs, tool));") in rows
    assert "{hasSwitchedToolOn(account.tool_configs) && (" in panel
    assert "is_ai_tools_enabled" not in panel


def test_the_old_model_rows_and_the_ayakaleaf_panel_are_gone():
    types = source(FRONTEND_SRC_DIR / "api_types.ts")

    assert not (COMPONENTS_DIR / "ai_tool_models.tsx").exists()
    assert not (COMPONENTS_DIR / "ayakaleaf_panels.tsx").exists()
    assert "AyakaleafModelUpdate" not in types
    view = types[types.index("export interface AyakaleafDeviceView") :]
    view = view[: view.index("}")]
    assert "model" not in view
    account = types[types.index("export interface AvailableAccountView") :]
    account = account[: account.index("}")]
    assert "is_ai_tools_enabled" not in account
    assert "other_apps: string[];" in types


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_words_are_ui_text_s(language):
    held = words(language)
    column = 0 if language == "en" else 1

    foot = ui_text_row("ui.accounts.cancel")[column]
    assert [held["ui.accounts.cancel"], held["ui.accounts.save"]] == (
        re.split(r", |、", foot)
    )
    assert "ui.accounts.apply" not in held
    assert "ui.accounts.apply_hint" not in held
    tabs = ui_text_row("ui.ai_tools.coding_agent")[column]
    assert [held["ui.ai_tools.coding_agent"], held["ui.ai_tools.other_apps"]] == (
        re.split(r", |、", tabs)
    )
    bulk = ui_text_row("ui.ai_tools.all_on")[column]
    assert [held["ui.ai_tools.all_on"], held["ui.ai_tools.all_off"]] == (
        re.split(r", |、", bulk)
    )
    names = list(TOOL_NAMES)
    if language == "zh-CN":
        names[names.index("SiYuan")] = "思源笔记"
    keys = list(DEVICE_AI_TOOL_CONFIG_KEYS)
    assert [held[f"ui.ai_tools.tool_{key}"] for key in keys] == names
    assert ", ".join(TOOL_NAMES) == ui_text_row("ui.ai_tools.tool_<key>")[0]
    for key in ("model", "model_hint", "apply", "apply_warning"):
        assert f"ui.ayakaleaf.{key}" not in held
