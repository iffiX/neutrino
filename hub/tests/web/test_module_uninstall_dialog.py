"""A module's Uninstall dialog, held against ui_behavior.md.

What these pin: the words in both languages and a key of each in all eight;
the row's ``data_paths`` in the hub's model and the panel's type; every
module's Uninstall opening the dialog, no module arming it; the three groups
in their order, every box checked when the dialog opens; the red button's
label following the choice; the verb sending the checked ids as ``delete``.
"""

import json
from pathlib import Path

import pytest

from neutrino_hub.web.models import DeviceModuleView, ModuleDataPathView

FRONTEND_SRC_DIR = Path(__file__).resolve().parents[2] / "frontend/src"
COMPONENTS_DIR = FRONTEND_SRC_DIR / "components"
LANGUAGES = ["en", "zh-CN", "zh-TW", "ja", "ko", "tr", "ru", "de"]
WORDS = {
    "en": {
        "ui.modules.uninstall_always": (
            "The module's programs and services are always removed. Checked "
            "data is deleted with them, and unchecked data stays."
        ),
        "ui.modules.uninstall_no_data": "This module has no data.",
        "ui.modules.uninstall_group_data": "The module's data",
        "ui.modules.uninstall_group_account_data": "Each account's folder",
        "ui.modules.uninstall_group_service_account": "Accounts the module made",
        "ui.modules.uninstall_delete_one": "Uninstall and delete 1 item",
        "ui.modules.uninstall_delete": "Uninstall and delete {count} items",
        "ui.modules.uninstall_keep": "Uninstall and keep data",
        "ui.modules.uninstall_rest": "everything else",
    },
    "zh-CN": {
        "ui.modules.uninstall_always": (
            "模块的程序和服务总会移除。勾选的数据会一起删除，没勾选的保留。"
        ),
        "ui.modules.uninstall_no_data": "这个模块没有数据。",
        "ui.modules.uninstall_group_data": "模块的数据",
        "ui.modules.uninstall_group_account_data": "各账户的文件夹",
        "ui.modules.uninstall_group_service_account": "模块创建的账户",
        "ui.modules.uninstall_delete_one": "卸载并删除 1 项",
        "ui.modules.uninstall_delete": "卸载并删除 {count} 项",
        "ui.modules.uninstall_keep": "卸载并保留数据",
        "ui.modules.uninstall_rest": "其余数据",
    },
}


def source(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def catalog(language: str) -> dict[str, str]:
    path = FRONTEND_SRC_DIR / "locales" / language / "modules.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("language", sorted(WORDS))
def test_the_words_are_the_tables(language):
    words = catalog(language)

    for key, text in WORDS[language].items():
        assert words[key] == text


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_language_has_the_words_and_no_armed_uninstall(language):
    words = catalog(language)

    for key in WORDS["en"]:
        assert words.get(key, "") != ""
    assert "ui.modules.uninstall_armed_ollama" not in words
    assert "ui.modules.uninstall_armed_comfyui" not in words


def test_the_row_carries_the_data_paths():
    row = DeviceModuleView(name="ollama", title="Ollama")
    path = ModuleDataPathView(id="models", kind="data", path="/srv/models")

    assert row.data_paths == []
    assert path.size_bytes is None
    types = source(FRONTEND_SRC_DIR / "api_types.ts")
    assert "data_paths: ModuleDataPath[];" in types
    assert "size_bytes?: number | null;" in types
    assert (
        "export interface DeviceModuleUninstallRequest extends "
        "DeviceModuleRequest { /** The `id` of each data path to delete; the "
        "rest stay. */ delete: string[]; }"
    ) in types


def test_every_uninstall_opens_the_dialog():
    page = source(COMPONENTS_DIR / "machine_modules.tsx")

    assert "ARMED_UNINSTALL_KEYS" not in page
    assert (
        "const askUninstall = () => { if (activeRow === undefined) { return; } "
        "setActionError(null); setIsUninstallAsked(true); };"
    ) in page
    assert "dataPaths={activeRow.data_paths}" in page
    assert 'void act("uninstall", "uninstall", deleted);' in page
    assert "deleted === undefined ? named : { ...named, delete: deleted };" in page


def test_the_dialog_lists_three_groups_all_checked():
    dialog = source(COMPONENTS_DIR / "module_uninstall_modal.tsx")

    data = dialog.index('kind: "data"')
    accounts = dialog.index('kind: "account_data"')
    made = dialog.index('kind: "service_account"')
    assert data < accounts < made
    assert "useState<string[]>(() => dataPaths.map((entry) => entry.id), );" in dialog
    assert 'type="checkbox" checked={checked.includes(entry.id)}' in dialog
    assert 't("ui.modules.uninstall_no_data")' in dialog
    assert 'className="button button--danger"' in dialog


def test_the_red_button_says_what_goes():
    dialog = source(COMPONENTS_DIR / "module_uninstall_modal.tsx")

    assert (
        'dataPaths.length === 0 ? t("ui.modules.uninstall") : '
        'checked.length === 1 ? t("ui.modules.uninstall_delete_one") : '
        'checked.length > 1 ? t("ui.modules.uninstall_delete", { count: '
        'checked.length }) : t("ui.modules.uninstall_keep");'
    ) in dialog


def test_a_directory_beside_its_parts_reads_as_the_rest():
    dialog = source(COMPONENTS_DIR / "module_uninstall_modal.tsx")

    assert "if (!hasPartsListed(entry, dataPaths)) { return size; }" in dialog
    assert 'const rest = t("ui.modules.uninstall_rest");' in dialog
    assert "other.path.startsWith(`${entry.path}/`)" in dialog
