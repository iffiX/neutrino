"""The Add module dialog's cards, held against ui_behavior.md.

What these pin: every card the machine can run draws its check, and the
panel reads no ``is_available`` from the catalog; the filters are the docs
site's twelve categories in its order, each module in its category in the
README's order, and each category's words in both languages with no word
left for an old id.
"""

import json
from pathlib import Path

import pytest

from neutrino_hub.modules.devices.constants import DEVICE_MODULE_CATALOG_PATH

HUB_DIR = Path(__file__).resolve().parents[2]
FRONTEND_SRC_DIR = HUB_DIR / "frontend/src"
CATEGORY_PREFIX = "ui.module_catalog.category_"
# The docs site's categories, in its order, with the words of each language.
CATEGORY_WORDS = {
    "ai_agent": ("AI agents", "AI agent"),
    "ai_harness": ("AI harnesses", "AI harness"),
    "ai_assistant": ("AI assistants", "AI 助手"),
    "ai_chatbot": ("AI chat bots", "AI 聊天机器人"),
    "ai_local_model": ("AI local models", "AI 本地模型"),
    "ai_image_video": ("AI images and video", "AI 生图和视频"),
    "ai_editor": ("AI editors", "AI 编辑器"),
    "ai_paper": ("AI paper writing", "AI 写论文"),
    "ai_notes": ("AI notes", "AI 笔记"),
    "code_hosting": ("Hosting code", "放代码"),
    "system_access": ("System access", "系统访问"),
    "containers": ("Containers", "跑容器"),
}
# Each module and its category, in the README's order.
CATALOG_MODULES = [
    ("claude_code", "ai_agent"),
    ("codex", "ai_agent"),
    ("opencode", "ai_agent"),
    ("dsh", "ai_agent"),
    ("grok_build", "ai_agent"),
    ("minimax_code", "ai_agent"),
    ("codebuddy_code", "ai_agent"),
    ("qoder_cli", "ai_agent"),
    ("copilot_cli", "ai_agent"),
    ("gemini_cli", "ai_agent"),
    ("pi", "ai_agent"),
    ("agy", "ai_agent"),
    ("kimi_code", "ai_agent"),
    ("cloudcli", "ai_harness"),
    ("codeg", "ai_harness"),
    ("hermes_webui", "ai_assistant"),
    ("astrbot", "ai_chatbot"),
    ("ollama", "ai_local_model"),
    ("comfyui", "ai_image_video"),
    ("vscode", "ai_editor"),
    ("vs_codium", "ai_editor"),
    ("code_server", "ai_editor"),
    ("grok_build_desktop", "ai_editor"),
    ("zcode", "ai_editor"),
    ("openidea", "ai_editor"),
    ("ayakaleaf", "ai_paper"),
    ("siyuan", "ai_notes"),
    ("gitea", "code_hosting"),
    ("remote_desktop", "system_access"),
    ("samba", "system_access"),
    ("terminal", "system_access"),
    ("ssh_server", "system_access"),
    ("podman", "containers"),
]


def flat(name: str) -> str:
    """One frontend file with its whitespace folded to single spaces."""
    return " ".join((FRONTEND_SRC_DIR / name).read_text(encoding="utf-8").split())


def catalog() -> dict:
    return json.loads(DEVICE_MODULE_CATALOG_PATH.read_text(encoding="utf-8"))


def test_a_card_draws_its_check_whenever_the_machine_can_run_its_module():
    modal = flat("components/module_catalog_modal.tsx")

    assert "const isCheckable = entry.is_supported;" in modal
    assert "{isCheckable && ( <input" in modal


def test_the_panel_reads_no_is_available_from_the_catalog():
    modal = flat("components/module_catalog_modal.tsx")
    types = flat("api_types.ts")
    entry = types[types.index("export interface ModuleCatalogEntry {") :]
    entry = entry[: entry.index("}")]

    assert "is_available" not in modal
    assert "is_available" not in entry


def test_the_filters_are_the_docs_sites_twelve_categories_in_its_order():
    assert catalog()["categories"] == list(CATEGORY_WORDS)


def test_each_module_sits_in_its_category_in_the_readmes_order():
    modules = [(item["name"], item["category"]) for item in catalog()["modules"]]

    assert modules == CATALOG_MODULES


@pytest.mark.parametrize("language, column", [("en", 0), ("zh-CN", 1)])
def test_each_category_has_its_words_and_no_other_id_has_any(language, column):
    path = FRONTEND_SRC_DIR / "locales" / language / "modules.json"
    held = json.loads(path.read_text(encoding="utf-8"))
    words = {
        key[len(CATEGORY_PREFIX) :]: value
        for key, value in held.items()
        if key.startswith(CATEGORY_PREFIX) and key != CATEGORY_PREFIX + "all"
    }

    assert words == {name: pair[column] for name, pair in CATEGORY_WORDS.items()}
