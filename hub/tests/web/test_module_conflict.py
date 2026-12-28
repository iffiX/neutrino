"""A person's conflicting copy on a module's tab, held against ui_behavior.md.

What these pin: the words in both languages and a key of each in all eight;
the row's ``conflict`` in the hub's model and the panel's type; the line under
the title and the marks of the module list; the red button as the one
action, armed on the first press, posting the conflict's route on the
second; the version block's buttons hidden and the panel's apply bars
disabled with one reason; the arm kept per machine, module and button;
Ollama's and ComfyUI's Uninstall armed with the label of what goes, every
other module's asking in its dialog.
"""

import json
from pathlib import Path

import pytest

from neutrino_hub.web.models import DeviceModuleView, ModuleConflictView

FRONTEND_SRC_DIR = Path(__file__).resolve().parents[2] / "frontend/src"
COMPONENTS_DIR = FRONTEND_SRC_DIR / "components"
LANGUAGES = ["en", "zh-CN", "zh-TW", "ja", "ko", "tr", "ru", "de"]
WORDS = {
    "en": {
        "ui.modules.conflict_found": (
            "Found {name} {version} already installed on this machine ({source})"
        ),
        "ui.modules.conflict_source_package": "system package",
        "ui.modules.conflict_source_script": "publisher's install script",
        "ui.modules.conflict_source_app": "publisher's app",
        "ui.modules.conflict_remove": "Remove the conflicting install",
        "ui.modules.conflict_remove_armed": "Click again to remove",
        "ui.modules.conflict_first": "Remove the conflicting install first.",
        "ui.modules.conflict_mark": "Conflicting install",
        "ui.modules.uninstall_armed_ollama": "Uninstall and delete models",
        "ui.modules.uninstall_armed_comfyui": (
            "Uninstall and delete models and outputs"
        ),
    },
    "zh-CN": {
        "ui.modules.conflict_found": "发现本机已安装的 {name} {version}（{source}）",
        "ui.modules.conflict_source_package": "系统软件包",
        "ui.modules.conflict_source_script": "官方安装脚本",
        "ui.modules.conflict_source_app": "官方应用",
        "ui.modules.conflict_remove": "卸载已存在的冲突版本",
        "ui.modules.conflict_remove_armed": "再点一次以卸载",
        "ui.modules.conflict_first": "先卸载已存在的冲突版本。",
        "ui.modules.conflict_mark": "存在冲突版本",
        "ui.modules.uninstall_armed_ollama": "卸载并删除模型",
        "ui.modules.uninstall_armed_comfyui": "卸载并删除模型和输出",
    },
}


def source(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def page() -> str:
    return source(COMPONENTS_DIR / "machine_modules.tsx")


def catalog(language: str) -> dict[str, str]:
    path = FRONTEND_SRC_DIR / "locales" / language / "modules.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("language", sorted(WORDS))
def test_the_words_are_the_tables(language):
    words = catalog(language)

    for key, text in WORDS[language].items():
        assert words[key] == text


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_language_has_the_words(language):
    words = catalog(language)

    for key in WORDS["en"]:
        assert words.get(key, "") != ""


def test_the_row_carries_the_conflict():
    row = DeviceModuleView(name="ollama", title="Ollama")
    held = ModuleConflictView(name="Ollama", version="0.3.14", source="script")

    assert row.conflict is None
    assert DeviceModuleView(name="ollama", title="Ollama", conflict=held).conflict
    types = source(FRONTEND_SRC_DIR / "api_types.ts")
    assert "conflict: ModuleConflict | null;" in types
    assert (
        "export interface ModuleConflict { /** The program's name, as `Ollama` or "
        "`RustDesk`. */ name: string;"
    ) in types


def test_the_line_names_the_copy_under_the_title():
    assert (
        '{conflict !== null && ( <p className="modules_conflict"> '
        '<Icon name="alert" size={14} /> {t("ui.modules.conflict_found", { '
        "name: conflict.name, version: conflict.version, source: "
        "conflictSourceWord(conflict), })} </p> )}"
    ) in page()
    for source_word in ["package", "script", "app"]:
        assert f'{source_word}: "ui.modules.conflict_source_{source_word}",' in (page())


def test_the_red_button_is_the_one_action():
    text = page()

    assert "{(!isCarriedRow || conflict !== null) && (" in text
    assert "{!isCarriedRow && conflict === null && (" in text
    assert text.index("{conflict !== null && ( <button") < text.index(
        "{!isCarriedRow && conflict === null && ("
    )
    assert (
        'className={`button button--danger ${isConflictArmed ? "button--armed" '
        ': ""}`}'
    ) in text
    assert (
        "if (!isConflictArmed) { setArmed(armedMark(CONFLICT_BUSY)); "
        "setActionError(null); return; }"
    ) in text
    assert "await apiPost<DeviceModuleListView>(CONFLICT_REMOVE_PATH, request)" in text
    assert 'const CONFLICT_REMOVE_PATH = "/agent/module/conflict/remove";' in text


def test_the_version_buttons_hide_and_the_panel_waits():
    text = page()

    assert (
        "const conflictReason = conflict === null ? null : "
        't("ui.modules.conflict_first");'
    ) in text
    assert "isPressHidden={conflict !== null}" in text
    assert "disabled={!isLive || conflict !== null}" in text
    assert "blockedHint: conflictReason ?? blockedHint," in text
    block = source(COMPONENTS_DIR / "module_version_block.tsx")
    assert '{!isPressHidden && ( <span className="module_version_buttons">' in block


def test_the_list_marks_a_conflict_and_an_obsolete_module():
    text = page()

    assert (
        "{row.conflict !== null && ( <span "
        'className="modules_list_row_conflict" '
        'title={t("ui.modules.conflict_mark")} '
        'aria-label={t("ui.modules.conflict_mark")} > '
        '<Icon name="alert" size={13} />'
    ) in text
    assert text.count('<Icon name="alert_circle"') == 2
    css = source(COMPONENTS_DIR / "machine_modules.css")
    assert (
        ".modules_list_row_conflict { display: inline-flex; flex: none; "
        "color: var(--color-error); }"
    ) in css
    assert "margin: 0; color: var(--color-error); font-size: 13px; }" in css


def test_an_arm_belongs_to_one_machine_module_and_button():
    text = page()

    assert (
        "const armedMark = (button: string) => "
        '`${deviceId}/${activeModule ?? ""}/${button}`;'
    ) in text
    assert "}, ARMED_HOLD_MS);" in text


def test_ollama_and_comfyui_uninstall_arm_with_what_goes():
    text = page()

    assert (
        "const ARMED_UNINSTALL_KEYS: Record<string, string> = { "
        'ollama: "ui.modules.uninstall_armed_ollama", '
        'comfyui: "ui.modules.uninstall_armed_comfyui", };'
    ) in text
    assert (
        "if (ARMED_UNINSTALL_KEYS[activeRow.name] !== undefined) { "
        "if (!isUninstallArmed) { setArmed(armedMark(UNINSTALL_ARMED)); "
        "setActionError(null); return; } setArmed(null); "
        'void act("uninstall"); return; } confirm.ask({'
    ) in text
    assert (
        "armedLabel={ isUninstallArmed && armedUninstallKey !== undefined "
        "? t(armedUninstallKey) : null }"
    ) in text


def test_the_armed_button_is_filled_red():
    css = source(COMPONENTS_DIR / "machine_modules.css")

    assert (
        ".button--armed, .button--armed:hover:not(:disabled) { "
        "border-color: var(--color-error); background: var(--color-error); "
        "color: var(--color-bg); }"
    ) in css


def test_the_seat_password_waits_for_the_conflict():
    panel = source(COMPONENTS_DIR / "remote_desktop_panel.tsx")

    assert "disabled={!isShared || conflictReason !== null}" in panel
    assert "title={conflictReason ?? undefined}" in panel
    assert "conflictReason={target.conflictReason}" in page()
    assert "blockedHint: conflictReason ?? blockedHint, conflictReason," in page()


def test_the_switch_says_one_sentence():
    words = catalog("en")

    assert words["ui.remote_desktop_module.switch_hint"] == (
        "Whether this machine runs the agent's RustDesk for this hub's clients."
    )
    assert catalog("zh-CN")["ui.remote_desktop_module.switch_hint"] == (
        "是否让这个系统运行被控端自带的 RustDesk，供这台中枢的客户端连接。"
    )
