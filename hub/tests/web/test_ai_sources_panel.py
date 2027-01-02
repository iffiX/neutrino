"""The AI page's Sources panel: its list, its levels and its one apply bar.

What these pin: the panel's words say what ui_text.md writes in both
languages; the accounts come first and the providers and engines after them,
each dragged and merged among its own kind alone; every kind draws the one
row template; the table's fixed widths are the ones the measure reads, and a
narrower box draws cards; a level of several rows stands behind a bracket
whose button takes it apart, and a level of one row has neither; a merge
needs two ticked rows and disables the other buttons and every drag; the
levels and the switches are written by the apply bar, and the gateway
restarts for a provider's change alone; the providers' rows follow a write of
their file from another browser; a window not started, or past
its reset, at 0 percent and worded as not started; Pause and Resume keep one
width; and the sign-in dialog draws the shared dialog frame.
"""

import json
import re
from pathlib import Path

import pytest

HUB_DIR = Path(__file__).resolve().parents[2]
FRONTEND_SRC_DIR = HUB_DIR / "frontend/src"
LOCALES_DIR = FRONTEND_SRC_DIR / "locales"
PANEL_PATH = FRONTEND_SRC_DIR / "components/ai_sources_panel.tsx"
LEVEL_PATH = FRONTEND_SRC_DIR / "components/ai_source_level_card.tsx"
ROW_PATH = FRONTEND_SRC_DIR / "components/ai_source_row.tsx"
ACCOUNT_PATH = FRONTEND_SRC_DIR / "components/ai_source_account_row.tsx"
PROVIDER_PATH = FRONTEND_SRC_DIR / "components/ai_source_provider_row.tsx"
ENGINE_PATH = FRONTEND_SRC_DIR / "components/ai_source_engine_row.tsx"
LOGIN_PATH = FRONTEND_SRC_DIR / "components/ai_account_login_dialog.tsx"
LEVELS_PATH = FRONTEND_SRC_DIR / "ai_source_levels.ts"
DRAG_PATH = FRONTEND_SRC_DIR / "use_row_drag.ts"
STYLE_PATH = FRONTEND_SRC_DIR / "components/ai_sources_panel.css"
DESIGN_DIR = HUB_DIR.parent / "skills/core-code-author/design"
UI_TEXT = DESIGN_DIR / "ui/ui_text.md"
# The panel's words in ui_text.md.
PANEL_KEY_PATTERN = re.compile(
    r"^(state\.paused|ui\.ai\.(limited_until|plan|plan_until|quota_[a-z0-9_]+"
    r"|thread_turns[a-z_]*|refresh|pause|resume|sources_[a-z_]+|source_level|level_split"
    r"|merge_[a-z]+|add_account|add_provider)"
    r"|code\.(quota_read_[a-z]+|(account|provider)_level_mismatch))$"
)


def flat(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def ui_text_words() -> dict:
    """The panel's words as ui_text.md writes them."""
    words = {"en": {}, "zh-CN": {}}
    for line in UI_TEXT.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        keys = re.findall(r"`([a-z_.0-9]+)`", cells[0])
        if not keys or not all(PANEL_KEY_PATTERN.match(key) for key in keys):
            continue
        english = cells[1].split(", ") if len(keys) > 1 else [cells[1]]
        chinese = cells[2].split("、") if len(keys) > 1 else [cells[2]]
        for key, en, zh in zip(keys, english, chinese):
            words["en"][key] = en
            words["zh-CN"][key] = zh
    return words


@pytest.mark.parametrize("language", ["en", "zh-CN"])
def test_the_panel_s_words_say_what_ui_text_writes(language):
    catalog = {}
    for name in ("modules.json", "codes.json"):
        catalog.update(json.loads((LOCALES_DIR / language / name).read_text("utf-8")))
    words = ui_text_words()[language]

    assert len(words) == 34
    for key, sentence in words.items():
        assert catalog[key] == sentence


def rule(style: str, selector: str) -> str:
    """One rule's body in the flattened style sheet."""
    body = style[style.index(f"{selector} {{") :]
    return body[: body.index("}")]


def test_every_kind_draws_the_one_row_template():
    for path in (ACCOUNT_PATH, PROVIDER_PATH, ENGINE_PATH):
        source = flat(path)
        assert "<AiSourceRow" in source, path.name
        assert "error={" in source, path.name
    row = flat(ROW_PATH)
    cells = ["lead", "middle", "status", "actions"]
    places = [row.index(f'className="ai_source_{cell}"') for cell in cells]
    assert places == sorted(places)


def test_the_accounts_come_first_and_no_drag_crosses_to_the_providers():
    source = flat(PANEL_PATH)

    accounts = source.index('{renderLevels( "account", accountLevels, accountDrag, 1,')
    providers = source.index('{renderLevels( "provider", shownProviders, providerDrag,')
    assert accounts < providers
    assert "accountLevels.length + 1," in source[providers:]
    assert "useRowDrag(levelKeys(accountLevels)," in source
    assert "useRowDrag(levelKeys(shownProviders)," in source


def test_a_tick_of_one_kind_disables_the_other_kind():
    source = flat(PANEL_PATH)

    assert "isDisabled: tickedKind !== null && tickedKind !== kind," in source
    assert "disabled={ticks.isDisabled}" in flat(LEVEL_PATH)


def test_a_merge_needs_two_rows_and_disables_the_rest():
    source = flat(PANEL_PATH)

    assert "disabled={tickedIds.length < 2}" in source
    assert "disabled={isMerging || loginKinds.length === 0}" in source
    assert "disabled={isMerging || providers.data === null}" in source
    assert "const isEditable = !isMerging && !isBusy;" in source
    assert "isReorderable={isEditable && levels.length > 1}" in source
    for key in ("merge_levels", "merge_cancel", "merge_done"):
        assert f't("ui.ai.{key}")' in source


def test_a_level_of_several_rows_has_a_bracket_that_takes_it_apart():
    source = flat(LEVEL_PATH)

    assert "const isMerged = ids.length > 1;" in source
    bracket = source[source.index("{isMerged && (") :]
    assert bracket.index("ai_source_bracket") < bracket.index("ai_source_split")
    assert "disabled={!isEditable} onClick={onSplit}" in bracket
    assert 't("ui.ai.level_split")' in bracket
    assert source.count("<RowGrip") == 1


def test_the_merged_level_stands_at_its_topmost_row():
    source = flat(LEVELS_PATH)

    assert "const topmost = merged[0];" in source
    assert (
        "return level[0] === topmost ? [merged, ...kept] : [...kept, merged];" in source
    )


def test_a_tall_row_passes_a_short_one_by_its_edge():
    source = flat(DRAG_PATH)

    assert "index < drag.fromIndex && top < centerY" in source
    assert "index > drag.fromIndex && bottom > centerY" in source


def test_one_apply_bar_writes_the_levels_and_the_switches():
    source = flat(PANEL_PATH)
    apply = source[source.index("const handleApply = async") :]
    apply = apply[: apply.index("const handleReset")]

    assert source.count("<ApplyBar") == 1
    for route in ("gateway/account/level/set", "provider/level/set"):
        assert source.count(f'"/hub/ai/{route}"') == 1
    assert apply.index("await applyAccounts();") < apply.index("applyProviders()")
    assert "if (isProvidersDirty || isServingStale) {" in apply
    assert (
        "warning={ isReloadPending ? t("
        '"ui.ai.sources_apply_warning") : undefined }' in source
        or 'warning={isReloadPending ? t("ui.ai.sources_apply_warning") : undefined}'
        in source
    )


def test_the_providers_follow_a_write_from_another_browser():
    text = flat(PANEL_PATH)
    assert (
        "const PROVIDER_INVALIDATE_ON = [ { type: HUB_EVENT_AI_USAGE }, "
        '{ type: HUB_EVENT_CONFIG, key: "ai/providers.json" }, ];' in text
    )
    assert (
        "useApiResource<AiProvidersResponse>(PROVIDERS_PATH, "
        "{ invalidateOn: PROVIDER_INVALIDATE_ON, })" in text
    )


def test_a_row_s_own_actions_write_at_once():
    account = flat(ACCOUNT_PATH)
    provider = flat(PROVIDER_PATH)

    for route in ("quota/scan", "enable", "disable", "remove"):
        assert f'"/hub/ai/gateway/account/{route}"' in account
    assert 'apiPost("/hub/ai/provider/remove"' in provider
    assert "onChange={onToggle}" in provider


def test_the_table_s_fixed_widths_are_the_ones_the_measure_reads():
    source = flat(PANEL_PATH)
    columns = rule(flat(STYLE_PATH), ".ai_sources_list")

    assert (
        "grid-template-columns: 32px 26px minmax(250px, 1fr) 328px max-content "
        "max-content;" in columns
    )
    # The name's column at 312 px, 12 px beside the status and the borders.
    assert f"fixedPx: {32 + 26 + 312 + 328 + 12 + 2}," in source
    assert 'linesSelector: ".ai_source_status",' in source
    assert 'useTableCards(boxRef, ".ai_source_actions", TABLE_COLUMNS)' in source
    assert "grid-template-columns: subgrid;" in rule(
        flat(STYLE_PATH), ".ai_source_level"
    )


def test_pause_and_resume_keep_one_width():
    assert (
        '<span aria-hidden={value.is_disabled}>{t("ui.ai.pause")}</span> '
        '<span aria-hidden={!value.is_disabled}>{t("ui.ai.resume")}</span>'
    ) in flat(ACCOUNT_PATH)
    assert (
        '.ai_source_pause_words > [aria-hidden="true"] { visibility: hidden; }'
        in flat(STYLE_PATH)
    )


def test_a_window_shows_its_short_reset_time_and_the_whole_time_as_its_title():
    source = flat(ACCOUNT_PATH)

    assert "time: formatShortMoment(window.resets_at)," in source
    assert "time: formatMoment(window.resets_at)," in source
    assert "? formatHourMinute(date) : formatDay(isoTimestamp);" in source


def test_a_window_not_started_reads_0_and_a_models_week_its_model():
    source = flat(ACCOUNT_PATH)

    assert "reading={isStarted ? window.used_share * 100 : 0}" in source
    assert 't("ui.ai.quota_not_started")' in source
    assert (
        "if (window.resets_at.length === 0) { return window.used_share > 0; }" in source
    )
    assert "return Number.isNaN(resetsAt) || resetsAt > Date.now();" in source
    assert 'const MODEL_WEEK_PREFIX = "7d_";' in source
    assert 'const MODEL_SCOPE_PREFIX = "7d_scope_";' in source
    assert 'return t("ui.ai.quota_7d_scope");' in source
    assert 'return t("ui.ai.quota_7d_model", {' in source


def test_the_sign_in_dialog_draws_the_shared_frame():
    source = flat(LOGIN_PATH)

    assert "<DialogFrame title={" in source
    assert "confirm_" not in source
    foot = source[source.index("foot={") : source.index("</DialogFrame>")]
    assert foot.index('className="button" onClick={dismiss}') < foot.index(
        "button button--primary button--commit"
    )
