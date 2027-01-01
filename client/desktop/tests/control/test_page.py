"""The page's contract, checked on the frontend files it ships.

The page is plain HTML, CSS and JavaScript under ``client/desktop/frontend/``,
so what can be checked here is the contract's visible surface: the sidebar in
its order with a glyph on every entry and the settings entry below a rule, one
hub row per hub and the join row always there, the Apps page with one row per
app and its local port dialog, one panel per kind listing every hub's entries
in hub order with the line each carries while nothing is offered, every
entry's one provider line, the one AI switch, the staging keyed by service
key, the account picker of the terminals, the settings switch, the redraw
guards, the bridge adapter with no direct network reach, no word from outside
read as markup, and the word catalogs asserted complete: the two languages
carry the same keys, every key the page asks for is in them, and every
``{code}`` and every state token the client can emit is enumerated from the
source and must have a wording, so a new code or state without a word fails
this suite. Nothing of the agent's Modules section is left.
"""

import hashlib
import pathlib
import re

import pytest

import neutrino_client
from neutrino_client import words
from neutrino_client.constants import (
    CLIENT_LANGUAGES,
    CLIENT_THEMES,
    CLIENT_TRAY_FACES,
)
from neutrino_client.control import page
from neutrino_client.services.ai import (
    AI_CLAUDE_SLOTS,
    AI_REASONING_EFFORTS,
    AI_TOOLS_ON_BY_DEFAULT,
)
from neutrino_client.services.switcher import SWITCHER_APPS

PAGE_HTML = page.gui_asset("index.html")
PAGE_CSS = page.gui_asset("style.css")
PAGE_JS = page.gui_asset("app.js")
CATALOGS = words.catalogs()
EN_WORDS = CATALOGS["en"]

# What can raise or return a typed code anywhere in the client.
CODE_PATTERNS = (
    re.compile(r'"code":\s*"([a-z][a-z0-9_]*)"'),
    re.compile(r'ShareAttachError\(\s*\n?\s*"([a-z][a-z0-9_]*)"'),
    re.compile(r'EnrollmentError\(\s*\n?\s*"([a-z][a-z0-9_]*)"'),
    re.compile(r'GuiShellUnavailableError\(\s*\n?\s*"([a-z][a-z0-9_]*)"'),
    re.compile(r'OverlayControlError\(\s*\n?\s*"([a-z][a-z0-9_]*)"'),
    re.compile(r'ClientUpdateError\(\s*\n?\s*"([a-z][a-z0-9_]*)"'),
    re.compile(r'_failure\(\s*"([a-z][a-z0-9_]*)"'),
    re.compile(r'word_code\(\s*"([a-z][a-z0-9_]*)"'),
    re.compile(r'"([a-z][a-z0-9_]*)",\s+# exit code'),
)

# Codes the page words through their params' own detail text.
DETAIL_FALLBACK_CODES = {
    "switch_failed",
    "reconcile_failed",
    "mount_failed",
    "unmount_failed",
    "forward_failed",
}

MOUNT_BUSY_STATES = ("queued", "mounting", "pending")

# The words of client.md, by key, in both catalogs.
CONNECTION_STATES = (
    "connected",
    "connecting",
    "waiting",
    "replaced",
    "disabled",
)
WAIT_REASONS = (
    "hub_silent",
    "hub_off_overlay",
    "no_network",
    "untrusted",
    "admission_paused",
    "unknown_device",
    "too_old",
    "join_refused",
)
OVERLAY_STATES = ("off", "on")
JOB_WORDS = (
    "refreshing",
    "connecting",
    "disconnecting",
    "leaving",
    "joining",
    "mounting",
    "unmounting",
    "forwarding",
    "switching",
    "opening",
)
CLIENT_MD_WORDS = {
    "ui.state.connected": "Connected",
    "ui.state.connecting": "Connecting…",
    "ui.state.hub_silent": "The hub did not answer",
    "ui.state.hub_off_overlay": "The hub is not on the virtual network",
    "ui.state.no_network": "No network",
    "ui.state.untrusted": "Hub key mismatch",
    "ui.state.admission_paused": "The hub pauses new devices",
    "ui.state.unknown_device": "The hub does not know this device",
    "ui.state.too_old": "Version too old",
    "ui.action.update_client": "update the client",
    "ui.state.join_refused": "Join refused",
    "ui.action.retry_in": "retrying in {s} s",
    "ui.state.replaced": "Replaced by another client",
    "ui.state.disabled": "Disabled by the hub",
    "ui.overlay.off": "Not in use",
    "ui.overlay.connecting": "Connecting",
    "ui.overlay.on": "Connected · {address}",
    "ui.job.refreshing": "Refreshing…",
    "ui.job.connecting": "Connecting…",
    "ui.job.disconnecting": "Disconnecting…",
    "ui.job.leaving": "Leaving…",
    "ui.job.joining": "Joining…",
    "ui.job.mounting": "Mounting…",
    "ui.job.unmounting": "Unmounting…",
    "ui.job.forwarding": "Forwarding…",
    "ui.job.switching": "Switching tools…",
    "ui.job.opening": "Opening…",
    "ui.job.testing": "Testing…",
    "ui.job.updating": "Updating…",
}
# The Chinese column of client.md's Hubs table.
CLIENT_MD_CHINESE = {
    "ui.state.connecting": "连接中…",
    "ui.state.hub_silent": "中枢未响应",
    "ui.state.hub_off_overlay": "中枢未上虚拟网",
    "ui.state.no_network": "无网络",
    "ui.state.untrusted": "中枢密钥不符",
    "ui.state.admission_paused": "中枢暂停接纳",
    "ui.state.unknown_device": "中枢没有本机的记录",
    "ui.state.too_old": "版本太旧",
    "ui.action.update_client": "更新客户端",
    "ui.state.join_refused": "加入被拒",
    "ui.action.retry_in": "{s} 秒后重试",
    "ui.state.replaced": "已被替换",
    "ui.state.disabled": "已停用",
}

# The kinds with a page of their own, in the order the sidebar lists them:
# the catalog key stem, the type on the wire, the heading, the function
# drawing one entry, and the line the panel carries while no hub publishes
# the kind.
SERVICE_PANELS = (
    ("ai", "ai", "AI", "drawAiEntry", "No AI service yet"),
    ("files", "file", "Files", "drawFileEntry", "No shares yet"),
    (
        "desktops",
        "rdp",
        "Remote desktops",
        "drawDesktopEntry",
        "No shared remote desktops yet",
    ),
)

# The sidebar's entries, top to bottom, by their title's key.
SIDEBAR_KEYS = (
    "ui.section_hubs",
    "ui.panel_apps",
    "ui.panel_ai",
    "ui.panel_files",
    "ui.panel_terminals",
    "ui.panel_desktops",
)

STATE_PATTERNS = (
    re.compile(r'"state":\s*"([a-z_]+)"'),
    re.compile(r'\bstate = "([a-z_]+)"'),
    re.compile(r'_stages\[record_id\] = "([a-z_]+)"'),
    re.compile(r'else\s+"([a-z_]+)"'),
)

# Strings the else-pattern catches that are not states: the CLI's own
# switch words and the mount's type.
NON_STATES = {"off", "cifs"}

# Mount record states the page words through ``is_attached`` rather than a
# states entry, and the one it words as its job.
ATTACH_RENDERED_STATES = {"mounted", "detached", "unmounting"}


def emitted_codes() -> set:
    """Every code the client's own source can emit, by static enumeration."""
    root = pathlib.Path(neutrino_client.__file__).parent
    codes = set()
    for path in sorted(root.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for pattern in CODE_PATTERNS:
            codes.update(pattern.findall(text))
    return codes


def emitted_states() -> set:
    """Every state token the client's own source can emit."""
    root = pathlib.Path(neutrino_client.__file__).parent
    states = set()
    for path in sorted(root.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for pattern in STATE_PATTERNS:
            states.update(pattern.findall(text))
    return states - NON_STATES


def catalog_keys(prefix: str) -> set:
    """The English catalog's keys under one prefix, the prefix cut off."""
    cut = len(prefix)
    return {key[cut:] for key in EN_WORDS if key.startswith(prefix)}


def asked_keys() -> set:
    """Every catalog key the page asks for as a whole literal."""
    return set(re.findall(r"(?<![A-Za-z0-9_])t\('([a-z][a-z0-9_.]*)'\s*[,)]", PAGE_JS))


# --- the shipped files and the assembled document ---


def test_the_page_is_four_files_the_loader_assembles():
    assert '<link rel="stylesheet" href="style.css">' in PAGE_HTML
    assert page.GUI_WORDS_TAG in PAGE_HTML
    assert '<script src="app.js"></script>' in PAGE_HTML
    assert "parts" not in PAGE_HTML

    document = page.control_page_html()

    assert "href=" not in document.split("<body>")[0].split("<title>")[1]
    assert "NEUTRINO_PARTS" not in PAGE_JS
    assert ".card" in document
    assert "const CATALOGS" in document
    assert "const WORDS" not in document


def test_the_document_carries_both_catalogs_so_the_page_fetches_nothing():
    document = page.control_page_html()

    for language in CLIENT_LANGUAGES:
        assert f'"{language}"' in document
    assert EN_WORDS["ui.section_hubs"] in document
    assert CATALOGS["zh-CN"]["ui.section_hubs"] in document
    assert "fetch(" not in document


def test_the_page_loads_from_the_checkout_when_nothing_is_built():
    assert page.gui_dir() == page.GUI_SOURCE_DIR
    assert page.GUI_SOURCE_DIR.name == "frontend"
    assert page.GUI_SOURCE_DIR.parent.name == "desktop"
    assert words.locales_dir() == words.LOCALES_SOURCE_DIR


# --- the catalogs are complete, and the page asks for nothing else ---


def test_both_languages_carry_the_same_keys():
    assert set(CATALOGS) == set(CLIENT_LANGUAGES)
    assert set(CATALOGS["zh-CN"]) == set(EN_WORDS)


def test_every_key_the_page_asks_for_is_in_the_catalog():
    # What the page builds from a token, which no whole literal carries.
    built = {f"ui.job.{job}" for job in JOB_WORDS}
    built |= {f"ui.state.{state}" for state in CONNECTION_STATES if state != "waiting"}
    built |= {f"ui.state.{reason}" for reason in WAIT_REASONS}
    built |= {f"ui.overlay.{state}" for state in OVERLAY_STATES}
    built |= {f"ui.language_name.{language}" for language in CLIENT_LANGUAGES}
    built |= {f"ui.theme_name.{theme}" for theme in CLIENT_THEMES}
    built |= {f"ui.app_source.{source}" for source in ("module", "declared", "manual")}
    built |= {f"ui.entry_kind.{kind}" for kind in ("web", "port")}
    built |= {f"ui.ai_tools.tool_{tool}" for tool in SWITCHER_APPS}

    missing = (asked_keys() | built) - set(EN_WORDS)

    assert missing == set(), f"keys the catalog has no wording for: {sorted(missing)}"


def test_nothing_of_the_old_words_table_is_left():
    assert "WORDS" not in PAGE_JS
    assert "const CATALOGS = JSON.parse(" in PAGE_JS


def test_a_key_no_catalog_carries_reads_as_itself():
    assert "return word === undefined ? key : fill(word, params);" in PAGE_JS


def test_the_language_falls_back_to_english_and_never_past_it():
    assert "CATALOGS[DEFAULT_LANGUAGE]" in PAGE_JS
    assert (
        "const LANGUAGES = ['en', 'zh-CN', 'zh-TW', 'ja', 'ko', 'tr', 'ru', 'de'];"
        in PAGE_JS
    )
    assert list(CLIENT_LANGUAGES) == [
        "en",
        "zh-CN",
        "zh-TW",
        "ja",
        "ko",
        "tr",
        "ru",
        "de",
    ]


def test_every_code_the_client_emits_has_a_word():
    worded = catalog_keys("code.") | DETAIL_FALLBACK_CODES

    missing = emitted_codes() - worded

    assert missing == set(), f"codes with no wording on the page: {sorted(missing)}"


def test_every_state_token_the_client_emits_has_a_word():
    assert "record.is_attached" in PAGE_JS
    assert EN_WORDS["ui.not_attached"] == "Not mounted"
    worded = catalog_keys("state.") | set(MOUNT_BUSY_STATES) | ATTACH_RENDERED_STATES

    missing = emitted_states() - worded

    assert missing == set(), f"states with no wording on the page: {sorted(missing)}"


def test_the_detail_fallback_names_each_of_its_codes():
    listed = PAGE_JS.split("const DETAIL_CODES = [")[1].split("];")[0]
    for code in DETAIL_FALLBACK_CODES:
        assert f"'{code}'" in listed
    assert "DETAIL_CODES.indexOf(code) >= 0" in PAGE_JS


def test_nothing_of_the_unbind_causes_is_left():
    assert catalog_keys("cause.") == set()
    assert "self_unbound" not in PAGE_JS
    assert "self_unbound" not in catalog_keys("code.")


def test_the_one_refusal_that_unbinds_and_the_pin_mismatch_are_worded():
    assert EN_WORDS["code.binding_unknown"] == (
        "This hub no longer knows this client; join it again with a new link"
    )
    assert EN_WORDS["code.hub_untrusted"] == (
        "The hub's key does not match; if it was reset, join it again."
    )


def test_every_line_a_code_or_a_row_word_draws_starts_with_a_capital():
    row_words = (
        "ui.ai_on",
        "ui.healthy",
        "ui.hub_is_exit",
        "ui.not_attached",
        "ui.rdp_open",
        "ui.unhealthy",
    )
    for key, wording in EN_WORDS.items():
        if key.startswith("code.") or key in row_words:
            assert wording[:1] == wording[:1].upper(), key


def test_a_desktop_row_says_its_health_or_that_its_viewer_is_open():
    desktop = body_of("drawDesktopEntry")
    assert "isOpen ? t('ui.rdp_open') : t('ui.healthy')" in desktop
    assert EN_WORDS["ui.healthy"] == "Reachable"
    assert EN_WORDS["ui.rdp_open"] == "Viewer open"


# --- the two sections and the five panels ---


def test_a_sidebar_lists_the_hubs_and_every_kind_and_nothing_of_modules_is_left():
    side = PAGE_HTML.split('<aside class="side">')[1].split("</aside>")[0]
    head = PAGE_HTML.split('<div class="head">')[1].split('<div id="content">')[0]

    assert '<nav id="tabs"></nav>' in side
    assert "<h1>" in side
    assert 'id="refresh"' in head
    assert 'id="settings"' not in PAGE_HTML
    assert head.index('id="page_title"') < head.index('id="refresh"')
    assert '<div id="content"></div>' in PAGE_HTML
    assert "const TABS = ['hubs', 'apps', 'ai', 'file', 'terminals', 'rdp'];" in (
        PAGE_JS
    )
    assert [EN_WORDS[key] for key in SIDEBAR_KEYS] == [
        "Hubs",
        "Apps",
        "AI",
        "Files",
        "Terminals",
        "Remote desktops",
    ]
    assert [CATALOGS["zh-CN"][key] for key in SIDEBAR_KEYS] == [
        "中枢",
        "应用",
        "AI",
        "文件",
        "终端",
        "远程桌面",
    ]
    for gone in (
        "function section(",
        "function drawServices(",
        "function hubGroup(",
        "ui.section_services",
        "section_status",
        "section_modules",
        "drawModules",
        "drawOperation",
        "missingModules",
        "accountChipRow",
        "drawRdpSharePanel",
        "shareUser",
        "rdpPasswordForm",
        "revealedSecret",
        "/api/module",
        "is_privileged",
        "state.accounts",
        "Modules",
        "drawWebEntry",
        "drawPortEntry",
        "ui.panel_web",
        "ui.panel_ports",
        "/api/forward/configure",
        "/api/services/web",
        "/api/services/port",
    ):
        assert gone not in PAGE_JS, gone
    assert "ui.section_services" not in EN_WORDS
    for gone in ("ui.panel_web", "ui.panel_ports", "ui.empty_web", "ui.empty_ports"):
        assert gone not in EN_WORDS and gone not in CATALOGS["zh-CN"], gone


def test_every_sidebar_entry_carries_its_glyph_before_its_name():
    tab = PAGE_JS.split("function tabButton(tab)")[1].split("\n}")[0]
    glyphs = PAGE_JS.split("const TAB_ICONS = {")[1].split("};")[0]
    shapes = PAGE_JS.split("const ICON_SHAPES = {")[1].split("};")[0]
    drawing = PAGE_JS.split("function icon(name, size)")[1].split("\n}")[0]

    attributes = PAGE_JS.split("const ICON_ATTRIBUTES = {")[1].split("};")[0]

    assert tab.index("icon(TAB_ICONS[tab], 17)") < tab.index("tabTitle(tab)")
    assert "button.appendChild(icon(TAB_ICONS[tab], 17));" in tab
    assert dict(re.findall(r"([a-z]+): '([a-z]+)'", glyphs)) == {
        "hubs": "server",
        "apps": "grid",
        "ai": "sparkles",
        "file": "folder",
        "terminals": "terminal",
        "rdp": "desktop",
        "ssh": "key",
        "settings": "settings",
    }
    for name in ("server", "grid", "sparkles", "folder", "terminal", "desktop", "key"):
        assert f"  {name}: [" in shapes, name
    assert "  settings: [" in shapes
    assert "stroke: 'currentColor', 'stroke-width': '1.6'," in attributes
    assert "viewBox: '0 0 24 24'" in attributes
    assert "document.createElementNS(SVG_NAMESPACE, 'svg')" in drawing
    assert "document.createElementNS(SVG_NAMESPACE, tag)" in drawing
    assert "button.tab { position: relative; display: flex; gap: 12px;" in PAGE_CSS


def test_the_settings_entry_stands_below_a_rule_after_the_kinds():
    tabs = PAGE_JS.split("function drawTabs()")[1].split("\n}")[0]

    assert "for (const tab of TABS) nav.appendChild(tabButton(tab));" in tabs
    assert tabs.index("rule.className = 'tab_rule';") < tabs.index(
        "nav.appendChild(tabButton('settings'));"
    )
    assert "if (tab === 'settings') return t('ui.settings');" in PAGE_JS
    rule = PAGE_CSS.split(".tab_rule {")[1].split("}")[0]
    assert "border-top: 1px solid var(--color-border)" in rule
    assert (EN_WORDS["ui.settings"], CATALOGS["zh-CN"]["ui.settings"]) == (
        "Settings",
        "设置",
    )


def test_the_open_sidebar_entry_is_washed_in_the_accent_without_a_glow():
    assert "button.tab {" in PAGE_CSS
    tab_on = PAGE_CSS.split("button.tab.on {")[1].split("}")[0]
    bar = PAGE_CSS.split("button.tab.on::before {")[1].split("}")[0]
    assert "color: var(--color-accent)" in tab_on
    assert "var(--color-accent)" in bar
    assert "box-shadow" not in tab_on and "box-shadow" not in bar


def test_a_row_whose_actions_do_not_fit_puts_them_on_a_line_of_their_own():
    """The narrow window of a small screen: Leave and Join stay in reach."""
    row = PAGE_CSS.split(".feat {")[1].split("}")[0]
    body = PAGE_CSS.split(".feat .body {")[1].split("}")[0]
    actions = PAGE_CSS.split(".row_actions {")[1].split("}")[0]

    assert "flex-wrap: wrap" in row
    assert "flex: 1 1 200px" in body and "min-width: 0" in body
    assert "flex: 0 1 auto" in actions and "flex-wrap: wrap" in actions
    assert "margin-left: auto" in actions


def test_the_window_is_a_sidebar_beside_a_content_that_fills_the_width():
    wrap = PAGE_CSS.split(".wrap {")[1].split("}")[0]
    main = PAGE_CSS.split(".main {")[1].split("}")[0]
    content = PAGE_CSS.split("#content {")[1].split("}")[0]
    body = PAGE_CSS.split("body {")[1].split("}")[0]

    assert "grid-template-columns: 196px 1fr" in wrap
    assert "grid-template-rows: auto 1fr" in main
    assert "overflow-y: auto" in content
    assert "padding: 0" in body
    assert "max-width" not in PAGE_CSS.split(".modal {")[0]
    assert "kind_grid" not in PAGE_CSS and "kind_grid" not in PAGE_JS
    from neutrino_client.constants import (
        CLIENT_GUI_WINDOW_HEIGHT,
        CLIENT_GUI_WINDOW_WIDTH,
    )

    assert (CLIENT_GUI_WINDOW_WIDTH, CLIENT_GUI_WINDOW_HEIGHT) == (1080, 640)


def test_a_hub_row_carries_no_target_radio_and_names_the_hub_the_tools_use():
    body = body_of("hubRow")

    assert "radio" not in PAGE_JS
    assert "ui.hub_exit" not in EN_WORDS
    assert "t('ui.hub_is_exit')" in body
    assert EN_WORDS["ui.hub_is_exit"] == "The AI tools point at this hub"


def test_a_connected_hub_row_shows_its_way_in_and_its_round_trip_as_tags():
    tags = PAGE_JS.split("function hubTags(hub)")[1].split("\n}")[0]
    row = body_of("hubRow")

    assert "hub.connection !== 'connected'" in tags
    assert "t('ui.state.rtt', { ms: Math.round(hub.rtt_ms) })" in tags
    assert "tags: tags," in row
    assert CATALOGS["en"]["ui.state.rtt"] == CATALOGS["zh-CN"]["ui.state.rtt"]
    assert EN_WORDS["ui.state.rtt"] == "{ms} ms"


def test_a_client_too_old_for_its_hub_says_to_update_the_client():
    wait = PAGE_JS.split("function waitWord(hub)")[1].split("\n}")[0]

    assert "hub.wait_code.code === 'protocol_too_old'" in wait
    assert "return word + ' · ' + t('ui.action.update_client');" in wait


def test_a_hub_is_keyed_by_its_id_and_by_its_binding_before_a_welcome():
    assert "function hubKey(hub) {\n  return hub.hub_id || hub.binding_id;" in PAGE_JS
    assert "function serviceKey(entry) {\n  return entry.hub_id + '/' + entry.id;" in (
        PAGE_JS
    )


# --- one panel per kind, in hub order ---


def test_every_action_names_the_entrys_hub():
    for sent in (
        "{ action: 'connect', hub_id: entry.hub_id, id: entry.id }",
        "{ action: 'mount', hub_id: entry.hub_id, id: entry.id, path: '' }",
        "{ action: 'mount', hub_id: entry.hub_id, id: entry.id, path: staged.path }",
        "{ action: 'mount', hub_id: entry.hub_id, record_id: record.record_id }",
        "{ action: 'unmount', hub_id: entry.hub_id, record_id: record.record_id }",
        "action: 'set', hub_id: entry.hub_id, record_id: record.record_id,",
        "hub_id: entry.hub_id,\n    is_enabled: isOn,",
        "{ hub_id: app.hub_id, app_id: app.id }",
        "{ hub_id: app.hub_id, app_id: app.id, ports: changes() }",
    ):
        assert sent in PAGE_JS, sent


def test_leaving_a_text_field_lets_a_held_state_draw():
    # The join link; the login pair and the mount path stand in a dialog,
    # which holds every redraw until it closes.
    assert PAGE_JS.count("onblur = settle;") == 1


def test_one_tab_per_service_type():
    for stem, kind, heading, builder, empty in SERVICE_PANELS:
        assert EN_WORDS[f"ui.panel_{stem}"] == heading
        assert EN_WORDS[f"ui.empty_{stem}"] == empty
        assert f"['{kind}', 'ui.panel_{stem}', {builder}, 'ui.empty_{stem}']" in (
            PAGE_JS
        )


def test_the_kinds_stand_in_their_fixed_order():
    kinds = PAGE_JS.split("const KINDS = [")[1].split("];")[0]
    drawn = re.findall(r"\['([a-z]+)', 'ui\.panel_", kinds)

    assert drawn == [kind for _, kind, _, _, _ in SERVICE_PANELS]
    assert drawn == ["ai", "file", "rdp"]


def test_a_panel_with_no_entry_of_its_kind_draws_its_empty_line_once():
    body = PAGE_JS.split("function kindTab(state, kind)")[1].split("\n}")[0]

    assert "if (count === 0) card.appendChild(emptyRow(t(emptyKey)));" in body
    assert "function emptyRow(line)" in PAGE_JS
    assert "emptyPanel" not in PAGE_JS
    assert "services_empty" not in PAGE_JS


# --- the virtual network chip and the colour tiers ---


def code_tones() -> dict:
    """The page's code-to-colour table."""
    listed = PAGE_JS.split("const CODE_TONES = {")[1].split("};")[0]
    return dict(re.findall(r"([a-z_]+): '([a-z]+)'", listed))


# The codes a hub row or a chip can carry, and the colour each must be.
AMBER_CODES = {
    "hub_unreachable",
    "client_disabled",
    "overlay_other_network",
    "overlay_not_authorized",
}
RED_CODES = {
    "hub_untrusted",
    "binding_unknown",
    "protocol_too_old",
    "protocol_too_new",
    "hub_refused",
    "hub_reply_unreadable",
    "bundle_missing",
    "overlay_daemon_down",
    "overlay_join_failed",
}


def test_the_ai_switch_sends_the_toggle_and_the_tool_configs_together():
    assert "tool_configs: ensureAiStaged(lastState).tool_configs," in PAGE_JS
    assert "targets" not in PAGE_JS


def test_the_ai_knobs_mirror_the_clients_own():
    assert (
        "const CLAUDE_SLOTS = %s;" % str(list(AI_CLAUDE_SLOTS)).replace('"', "'")
        in PAGE_JS
    )
    assert (
        "const REASONING_EFFORTS = %s;"
        % str(list(AI_REASONING_EFFORTS)).replace('"', "'")
        in PAGE_JS
    )


def test_the_ai_tools_block_lists_the_switchers_tools_in_its_order():
    """One row per tool of agent/ai_tools.md, "The tools", in cc-switch's order."""
    listed = re.search(r"const AI_TOOLS = \[(.*?)\];\n", PAGE_JS, re.S).group(1)
    assert re.findall(r"\['([a-z_]+)', '[a-z_]+'\]", listed) == list(SWITCHER_APPS)
    assert (
        "const AI_TOOLS_ON_BY_DEFAULT = %s;"
        % str(list(AI_TOOLS_ON_BY_DEFAULT)).replace('"', "'")
        in PAGE_JS
    )
    assert "const AI_TOOLS_ROWS_SHOWN = 8;" in PAGE_JS


def test_every_tool_s_glyph_is_a_module_glyph_the_page_carries():
    glyphs = page.tool_icons()
    listed = re.search(r"const AI_TOOLS = \[(.*?)\];\n", PAGE_JS, re.S).group(1)
    names = set(re.findall(r"\['[a-z_]+', '([a-z_]+)'\]", listed))
    assert names - set(glyphs) == {"hermes_webui"}
    assert "generic" in glyphs
    assert '<script id="tool_icons" type="application/json">{}</script>' in PAGE_HTML
    assert '"claude_code": "<svg' in page.control_page_html()


def test_the_configure_dialog_is_the_ai_tools_block_with_cancel_and_save():
    dialog = body_of("openConfigDialog")
    assert "modal.appendChild(dialogTitle(t('ui.config_title'), address));" in dialog
    assert "panel_title" not in dialog
    assert "heading.className = 'panel_title';" in body_of("dialogTitle")
    assert "modal.appendChild(aiToolsBlock(draft, models," in dialog
    assert dialog.index("actions.appendChild(cancel);") < dialog.index(
        "actions.appendChild(save);"
    )
    block = body_of("aiToolsBlock")
    assert "t('ui.ai_tools.coding_agent')" in block
    assert "['ui.ai_tools.all_on', true]" in block
    assert "['ui.ai_tools.all_off', false]" in block
    row = body_of("aiToolRow")
    assert "if (isOn) {" in row
    assert "t('ui.ai_tools.tool_' + tool)" in row
    pickers = body_of("aiToolPickers")
    assert "if (tool === 'dsh') return [];" in pickers
    assert "(value) => { config[knob] = value; onChange(); }" in pickers
    assert (
        "() => modal.classList.toggle('dirty', JSON.stringify(draft) !== opened)"
        in dialog
    )
    assert "    onChange();\n  }" in block


def test_the_desktops_panel_only_connects():
    body = PAGE_JS.split("function drawDesktopEntry")[1].split("\n}")[0]
    assert "{ action: 'connect', hub_id: entry.hub_id, id: entry.id }" in body
    assert "password" not in body
    assert "share" not in body


# --- the language and the theme on the settings page ---


def test_the_page_words_itself_in_the_language_the_state_names():
    assert "setLanguage(state.language);" in PAGE_JS
    assert "document.documentElement.lang = language;" in PAGE_JS


def test_the_page_draws_itself_in_the_theme_the_state_names():
    assert "setTheme(state.theme);" in PAGE_JS
    assert "const THEMES = ['system', 'dark', 'light'];" in PAGE_JS
    assert list(CLIENT_THEMES) == ["system", "dark", "light"]
    assert "document.documentElement.dataset.theme" in PAGE_JS
    assert "window.matchMedia('(prefers-color-scheme: dark)')" in PAGE_JS


def test_the_window_carries_both_palettes_and_starts_dark():
    assert 'data-theme="dark"' in PAGE_HTML
    assert '[data-theme="dark"] {' in PAGE_CSS
    assert '[data-theme="light"] {' in PAGE_CSS
    assert "html { color-scheme: var(--color-scheme); }" in PAGE_CSS


# --- greyed, never hidden ---


def test_every_choice_the_page_offers_goes_through_the_one_picker():
    """One dropdown, five rows and a scroll, like the hub's own."""
    assert "function picker(id, options, chosen, onPick, isDisabled)" in PAGE_JS
    assert "createElement('select')" not in PAGE_JS
    for used in (
        "'mount_drive'",
        "'ai_codex_effort'",
        "'ai_' + tool + '_' + knob",
        "'language'",
        "'terminal_account'",
    ):
        assert used in PAGE_JS
    # An open list must outlive the poll that would redraw it away.
    assert "if (openPicker) return false;" in PAGE_JS
    # The list opens inside the field's own element, so a picker in a dialog
    # works without the page redraw a dialog holds back.
    assert "wrap.appendChild(list);" in PAGE_JS
    assert "function closeEveryPicker()" in PAGE_JS
    picker_body = PAGE_JS[
        PAGE_JS.index("function picker(") : PAGE_JS.index("function closeEveryPicker()")
    ]
    assert "redraw()" not in picker_body


def test_the_pickers_list_stops_at_five_rows_and_scrolls():
    assert ".picker_list" in PAGE_CSS
    assert "overflow-y: auto" in PAGE_CSS
    assert "max-height: 163px" in PAGE_CSS


def test_a_pickers_list_opens_above_its_field_when_there_is_no_room_under_it():
    """The theme picker at the foot of Settings: every choice stays in the window."""
    picker_body = PAGE_JS[
        PAGE_JS.index("function picker(") : PAGE_JS.index("function placeList(")
    ]
    place = PAGE_JS.split("function placeList(wrap, list) {")[1].split("\n}\n")[0]
    above = PAGE_CSS.split(".picker_list.above {")[1].split("}")[0]

    assert "placeList(wrap, list)" in picker_body
    assert "window.innerHeight" in place
    assert "overflowY === 'visible'" in place
    assert "below < height && above > below" in place
    assert "list.classList.toggle('above', isAbove);" in place
    assert "Math.max(PICKER_LIST_LEAST_PX, room)" in place
    assert "top: auto" in above and "bottom: calc(100% + 4px)" in above


# --- busy states spin ---


# --- the dialogs ---


def test_every_dialog_is_the_top_layer():
    rule = re.search(r"\.overlay \{.*?\}", PAGE_CSS, re.DOTALL).group(0)
    top = int(re.search(r"z-index: (\d+)", rule).group(1))
    assert "backdrop-filter: blur" in rule
    others = re.findall(r"z-index: (\d+)", PAGE_CSS.replace(rule, ""))
    assert all(int(other) < top for other in others)
    assert "document.querySelector('.wrap').inert = layers.length > 0;" in PAGE_JS
    assert "layer.inert = index < layers.length - 1;" in PAGE_JS
    assert "layers[layers.length - 1].click();" in PAGE_JS


def test_the_launcher_names_the_client_as_the_window_does():
    launcher = pathlib.Path(neutrino_client.__file__).parent.joinpath(
        "data", "desktop", "neutrino_client.desktop"
    )
    assert f"Name={EN_WORDS['ui.window.title']}\n" in launcher.read_text("utf-8")


# --- the redraw guards ---


def test_the_redraw_guards_are_all_present():
    assert "if (serialized === lastSerialized) return false;" in PAGE_JS
    assert "getSelection" in PAGE_JS
    assert "activeElement" in PAGE_JS
    assert "openDialogs > 0" in PAGE_JS


def test_a_deferred_payload_is_replayed_when_the_guard_lifts():
    assert "pendingState = state; return false;" in PAGE_JS
    assert "if (pendingState !== null && canRedraw())" in PAGE_JS


def test_no_draw_runs_between_a_mouse_down_and_its_click():
    """A draw replaces the button under the pointer, and its click never fires."""
    assert (
        "window.addEventListener('mousedown', () => {\n"
        "  clearTimeout(pressEndTimer);\n"
        "  isPressHeld = true;\n"
        "}, true);"
    ) in PAGE_JS
    # Every way to the page goes through draw, which waits for the press.
    draw = body_of("draw")
    held = "if (isPressHeld) { isDrawOwed = true; return; }"
    assert draw.index("lastState = state;") < draw.index(held)
    assert draw.index(held) < draw.index("clearChildren(content);")
    assert "if (isPressHeld) return false;" in body_of("canRedraw")
    assert PAGE_JS.count("clearChildren(content);") == 2
    assert "function renderHint(text) {\n  const content" in PAGE_JS


def test_a_press_listens_before_the_handlers_that_draw_at_its_mouse_down():
    # The press takes the window's capture phase, the armed button the document's.
    assert PAGE_JS.index("window.addEventListener('mousedown'") < PAGE_JS.index(
        "document.addEventListener('mousedown', (event) => {\n  if (!armedKey) return;"
    )


def test_the_click_of_a_press_draws_at_once():
    """Opening a terminal fits its pane in the draw its click asks for."""
    assert (
        "window.addEventListener('click', () => { isPressHeld = false; }, true);"
    ) in PAGE_JS
    opened = body_of("openShell")
    assert opened.index("redraw();") < opened.index("startShell(tab);")


def test_a_terminal_with_the_keyboard_holds_no_state_back():
    """A form field holds a state back. A terminal's helper textarea does not."""
    guard = body_of("canRedraw")
    assert "['INPUT', 'SELECT'].indexOf(active.tagName) >= 0" in guard
    assert "TEXTAREA" not in PAGE_JS
    assert "addEventListener('focusout'" not in PAGE_JS


def test_a_draw_leaves_a_terminal_with_the_keyboard_in_the_page():
    """A key pressed during a draw reaches the terminal, and the tabs follow the state."""
    draw = body_of("draw")
    around = "drawAroundSurface(state);"
    assert draw.index("mergeSessions(state);") < draw.index(around)
    assert draw.index("shellSurface.contains(document.activeElement)") < (
        draw.index(around)
    )
    assert draw.index(around) < draw.index("clearChildren(content);")
    assert "openTab === 'terminals' && (state.hubs || []).length > 0" in draw
    around_body = body_of("drawAroundSurface")
    for replaced in (
        "page.replaceChild(machineStrip(state), page.firstChild);",
        "panel.replaceChild(shellHead(state), panel.firstChild);",
        "panel.querySelector(':scope > .term_status').replaceWith(statusLine(activeTab()));",
    ):
        assert replaced in around_body
    assert "shellPanel" not in around_body
    assert "clearChildren" not in around_body


def test_both_draws_of_the_terminals_page_settle_the_terminals():
    """A font chord typed in a terminal reaches every terminal."""
    assert "settleShells();" in body_of("drawTerminals")
    assert "settleShells();" in body_of("drawAroundSurface")
    settled = body_of("settleShells")
    assert "tab.term.options.fontSize = terminalFontSize();" in settled
    assert "window.requestAnimationFrame(fitActiveShell);" in settled
    assert "attachShell(active)" in settled


def test_a_session_listed_before_its_open_answers_gets_no_second_tab():
    merge = body_of("mergeSessions")
    assert "!tab.session_id && tab.state === 'connecting'" in merge
    assert merge.index(
        "if (opening.has(row.hub_id + '/' + row.device_id)) continue;"
    ) < (merge.index("newTab(row.hub_id, machine, row.session_id)"))
    # The open's answer draws, and the merge then adds what no tab shows.
    assert "redraw();" in body_of("startShell")


def test_what_a_press_held_back_draws_once_it_ends():
    end = body_of("endPress")
    assert "setTimeout(() => {" in end
    assert end.index("isPressHeld = false;") < end.index("settle();")
    assert "window.addEventListener('mouseup', endPress, true);" in PAGE_JS
    settle = body_of("settle")
    assert settle.index("if (isDrawOwed && !isFieldFocused()) draw(lastState);") < (
        settle.index("if (pendingState !== null && canRedraw())")
    )
    assert "active.tagName === 'INPUT'" in body_of("isFieldFocused")


def test_a_closed_session_stays_closed_past_a_draw_of_an_older_state():
    """The first press on a tab's x runs while a state that lists it is held."""
    merge = body_of("mergeSessions")
    guard = merge.index("if (pendingState === null) {")
    assert guard < merge.index("closedSessions.delete(key);")
    closed = body_of("closeShell")
    assert closed.index("closedSessions.add") < closed.index("dropShell(tab);")


def test_a_press_with_no_mouse_up_ends_at_the_next_move_with_no_button_down():
    assert "if (isPressHeld && event.buttons === 0) endPress();" in PAGE_JS


# --- the bridge adapter, staging, hygiene ---


def test_the_page_reaches_the_client_only_through_the_bridge():
    assert "window.pywebview.api.request(request)" in PAGE_JS
    assert "window.webkit.messageHandlers.neutrino.postMessage" in PAGE_JS
    assert "window.neutrinoReply" in PAGE_JS
    assert "fetch(" not in PAGE_JS
    assert "window.open(" not in PAGE_JS


def test_the_bridge_request_carries_only_id_method_path_and_body():
    adapter = PAGE_JS.split("function api(path, body)")[1].split("\n}")[0]
    for field in ("id:", "method:", "path:", "body:"):
        assert field in adapter
    assert "account" not in adapter
    assert "token" not in adapter


def test_a_refused_state_poll_renders_its_wording():
    assert "if (state.code) { renderHint(wordCode(state.code, state.params));" in (
        PAGE_JS
    )


def test_the_page_draws_from_pushed_state_and_never_polls():
    """The resident pushes every change; the page asks once, for the first frame."""
    assert "window.neutrinoState = (state) =>" in PAGE_JS
    assert "bridgeReady().then(firstFrame);" in PAGE_JS
    assert "setInterval" not in PAGE_JS
    assert "POLL_INTERVAL" not in PAGE_JS


def test_a_redraw_the_person_caused_always_happens():
    assert "function redraw() {\n  if (lastState !== null) draw(lastState);" in PAGE_JS
    # What arrived while a dialog or a picker was open is drawn once it closes.
    assert "function settle() {" in PAGE_JS
    assert PAGE_JS.count("settle();") >= 2


def test_a_sent_mount_keeps_its_stage_until_the_share_is_mounted():
    button = body_of("mountButton")
    assert "staged.password = '';" not in PAGE_JS
    assert "delete fileStaged[serviceKey(entry)];" not in button
    assert "button.onclick = () => sendFileMount(entry, staged);" in button
    assert "staged.is_sent = true;" in body_of("sendFileMount")
    files = body_of("drawFileEntry")
    assert (
        "if (record && record.is_attached && !entry.job && fileStaged[key]\n"
        "    && fileStaged[key].is_sent) {\n"
        "    delete fileStaged[key];" in files
    )


def test_the_files_dialog_has_save_and_cancel_and_the_button_says_configure():
    dialog = body_of("openFileDialog")
    assert dialog.index("save.textContent = t('ui.save');") < dialog.index(
        "cancel.textContent = t('ui.cancel');"
    )
    assert "cancel.onclick = close;" in dialog
    assert "fileStaged[key] = stage;" in dialog
    assert "modal.classList.toggle('dirty', JSON.stringify(draft) !== opened);" in (
        dialog
    )
    files = body_of("drawFileEntry")
    assert "config.onclick = () => openFileDialog(entry, record);" in files
    for gone in ("drawFileForm", "openFileForm", "cancelFileForm", "setReasonLine"):
        assert gone not in PAGE_JS, gone
    assert "t('ui.configure')" in files
    assert "t('ui.configure')" in body_of("drawAiEntry")
    assert "ui.config'" not in PAGE_JS
    assert "ui.config" not in EN_WORDS
    for wording in EN_WORDS.values():
        assert "Config " not in wording and not wording.endswith("Config")


def test_the_reason_line_follows_the_mount_button():
    reason = body_of("mountReason")
    assert "if (!mount.disabled || entryWork(hub, entry)) return '';" in reason
    assert "mountReason(hub, entry, record, mount), extras," in body_of("drawFileEntry")


def test_the_page_offers_no_reassurance_prose():
    assert "the hub is never told it" not in PAGE_JS


def test_windows_is_given_the_icon_it_can_actually_load(tmp_path, monkeypatch):
    """Win32 loads an icon from an .ico and from nothing else."""
    gui_dir = tmp_path / "gui"
    gui_dir.mkdir()
    (gui_dir / "neutrino_client.png").write_bytes(b"png")
    (gui_dir / "neutrino_client.ico").write_bytes(b"ico")
    monkeypatch.setattr(page, "GUI_DATA_DIR", gui_dir)

    monkeypatch.setattr(page.os, "name", "nt")
    assert page.window_icon_path().endswith("neutrino_client.ico")

    monkeypatch.setattr(page.os, "name", "posix")
    assert page.window_icon_path().endswith("neutrino_client.png")


@pytest.mark.parametrize(
    "os_name, expected",
    [
        ("linux", "neutrino_client_error"),
        ("windows", "tray_error.ico"),
        ("darwin", "tray_error.png"),
    ],
)
def test_a_package_gives_the_tray_each_faces_icon(
    tmp_path, monkeypatch, os_name, expected
):
    (tmp_path / "neutrino_client.png").write_bytes(b"png")
    monkeypatch.setattr(page, "GUI_DATA_DIR", tmp_path)

    icons = page.tray_icons(os_name)

    assert set(icons) == set(CLIENT_TRAY_FACES)
    assert icons["error"].endswith(expected)


def test_a_checkout_gives_the_tray_the_source_files(tmp_path, monkeypatch):
    monkeypatch.setattr(page, "GUI_DATA_DIR", tmp_path)

    icons = page.tray_icons("linux")

    for face, icon in icons.items():
        assert icon.endswith(f"neutrino_client/wolf_{face}_1024.png")
        assert pathlib.Path(icon).is_file()


def test_an_entrys_module_is_named_from_its_origin_code_and_its_title_behind():
    """The hub sends an origin code; a declared record and an older hub name
    the entry by its own title."""
    body = PAGE_JS.split("function entryModule(entry)")[1].split("\n}")[0]
    modules = PAGE_JS.split("const ENTRY_MODULES = {")[1].split("};")[0]
    keys = PAGE_JS.split("const ENTRY_MODULE_KEYS = {")[1].split("};")[0]

    assert dict(re.findall(r"([a-z_]+): '([A-Za-z -]+)'", modules)) == {
        "gitea_module": "Gitea",
        "vscode_module": "VS Code",
        "code_server_module": "code-server",
        "cloudcli_module": "CloudCLI",
        "codeg_module": "Codeg",
        "dsh_module": "DeepSeek Harness",
        "codebuddy_code_module": "CodeBuddy Code",
        "kimi_code_module": "Kimi Code",
        "openidea_module": "OpenIDEA",
    }
    assert dict(re.findall(r"([a-z_]+): '([a-z_.]+)'", keys)) == {
        "ai_gateway": "ui.module_ai_gateway",
        "samba_module": "ui.module_title.samba",
        "siyuan_module": "ui.module_title.siyuan",
        "device_share": "ui.module_title.remote_desktop",
    }
    assert "if (ENTRY_MODULE_KEYS[code]) return t(ENTRY_MODULE_KEYS[code]);" in body
    assert "(entry.description_params || {}).image" in body
    assert "return ENTRY_MODULES[code] || entry.title;" in body
    assert [
        (EN_WORDS[key], CATALOGS["zh-CN"][key])
        for key in (
            "ui.module_ai_gateway",
            "ui.module_title.samba",
            "ui.module_title.siyuan",
            "ui.module_title.remote_desktop",
        )
    ] == [
        ("AI gateway", "AI 网关"),
        ("File share", "文件共享"),
        ("SiYuan", "思源笔记"),
        ("Remote desktop", "远程桌面"),
    ]
    assert catalog_keys("ui.description.") == set()


# --- the terminals page ---


def function_body(signature: str) -> str:
    """One top-level function's body, up to its closing brace."""
    return PAGE_JS.split(signature)[1].split("\n}")[0]


def test_keys_go_one_request_at_a_time_and_output_comes_as_pushed_pieces():
    flush = function_body("function flushShellKeys(tab)")
    push = PAGE_JS.split("window.neutrinoState = (state) => {")[1].split("\n};")[0]
    piece = function_body("function takeShellPiece(piece)")

    assert "api('/api/terminal/input', { terminal_id: tab.terminal_id, data: " in flush
    assert ".then(() => flushShellKeys(tab));" in flush
    assert "if (state.terminal) { takeShellPiece(state.terminal); return; }" in push
    assert push.index("state.terminal") < push.index("present(state)")
    assert "tab.term.write(base64Bytes(piece.data));" in piece
    assert "earlyOutput[piece.id]" in piece


def test_the_menus_clear_sends_ctrl_c_before_it_clears_the_screen():
    menu = function_body("function openTerminalMenu(tab, x, y)")
    clear = function_body("function clearTerminal(tab)")

    assert "[t('ui.menu.clear'), false, () => clearTerminal(tab)]," in menu
    assert "showClearing(tab, true);" in clear
    assert "tab.isClearAsked = true;" in clear
    flush = function_body("function flushShellKeys(tab)")
    # What was typed before the Clear goes first; the resident sends Ctrl+C.
    assert flush.index("if (!tab.typed && tab.isClearAsked) {") < flush.index(
        "const text = tab.typed;"
    )
    assert "api('/api/terminal/clear', { terminal_id: tab.terminal_id })" in flush


def test_the_clearing_word_covers_the_terminal_while_the_resident_drops():
    piece = function_body("function takeShellPiece(piece)")
    assert "if (piece.clearing !== undefined) {" in piece
    assert "showClearing(tab, piece.clearing === true);" in piece
    # Output read before the drop began reaches the page after it began, and
    # is not drawn.
    assert "if (!tab.isClearing) tab.term.write(base64Bytes(piece.data));" in piece
    assert "if (tab.isClearing) showClearing(tab, false);" in piece
    shown = function_body("function showClearing(tab, isClearing)")
    assert "t('ui.job.clearing')" in shown
    assert "tab.isClearing = isClearing;" in shown
    assert "tab.term.write(TERMINAL_ERASE);" in shown
    assert "const TERMINAL_ERASE = '\\x1b[2J\\x1b[3J\\x1b[H';" in PAGE_JS
    flush = function_body("function flushShellKeys(tab)")
    assert "if (!reply || reply.code) showClearing(tab, false);" in flush
    assert EN_WORDS["ui.job.clearing"] == "Clearing…"
    assert CATALOGS["zh-CN"]["ui.job.clearing"] == "清屏中…"
    assert ".term_clearing {" in PAGE_CSS


def test_the_shells_panes_outlive_a_redraw():
    surface = function_body("function shellSurfaceElement()")

    assert "if (!shellSurface) {" in surface
    assert "const shellTabs = [];" in PAGE_JS


def test_nothing_launches_a_system_terminal_any_more():
    assert "/api/terminal/launch" not in PAGE_JS
    assert "ui.terminal_open" not in EN_WORDS
    assert "code.terminal_app_missing" not in EN_WORDS
    assert "askTerminal" not in PAGE_JS


def test_xterm_and_its_fit_addon_are_vendored_and_inlined():
    assert '<link rel="stylesheet" href="vendor/xterm.css">' in PAGE_HTML
    assert PAGE_HTML.index('src="vendor/xterm.js"') < PAGE_HTML.index(
        'src="vendor/addon-fit.js"'
    )
    assert PAGE_HTML.index('src="vendor/addon-fit.js"') < PAGE_HTML.index(
        'src="app.js"'
    )
    assert page.gui_asset("vendor/xterm.js").startswith("/* @xterm/xterm 5.5.0")
    assert page.gui_asset("vendor/addon-fit.js").startswith(
        "/* @xterm/addon-fit 0.10.0"
    )

    document = page.control_page_html()

    assert "<script src=" not in document
    assert "sourceMappingURL" not in document
    assert ".xterm-viewport" in document


# The 16 ANSI colours of client.md's terminal colours table, by xterm.js's key.
TERMINAL_PALETTE = {
    "black": "#2e3436",
    "red": "#cc0000",
    "green": "#4e9a06",
    "yellow": "#c4a000",
    "blue": "#3465a4",
    "magenta": "#75507b",
    "cyan": "#06989a",
    "white": "#d3d7cf",
    "brightBlack": "#555753",
    "brightRed": "#ef2929",
    "brightGreen": "#8ae234",
    "brightYellow": "#fce94f",
    "brightBlue": "#729fcf",
    "brightMagenta": "#ad7fa8",
    "brightCyan": "#34e2e2",
    "brightWhite": "#eeeeec",
}


def test_the_shells_draw_the_16_colours_fixed_and_the_rest_from_the_theme():
    palette = PAGE_JS.split("const TERMINAL_PALETTE = {")[1].split("};")[0]
    theme = function_body("function terminalTheme()")

    assert dict(re.findall(r"(\w+): '(#[0-9a-f]{6})'", palette)) == TERMINAL_PALETTE
    assert "}, TERMINAL_PALETTE);" in theme
    for token in ("--color-bg", "--color-text", "--color-terminal-selection"):
        assert f"token('{token}')" in theme
    assert theme.count("token('--color-accent')") == 1
    for token in ("--color-error", "--color-ok", "--color-warn"):
        assert token not in theme


def test_bold_text_keeps_its_own_colour():
    tab = function_body("function newTab(hubId, machine, sessionId)")

    assert "drawBoldTextInBrightColors: false," in tab


def test_every_open_shell_takes_a_new_theme_at_once():
    paint = function_body("function paintShells()")

    assert "paintShells();" in function_body("function setTheme(chosen)")
    assert "DARK_SCHEME.addEventListener('change', () => setTheme(theme));" in PAGE_JS
    assert (
        "for (const tab of shellTabs) tab.term.options.theme = terminalTheme();"
        in paint
    )


# --- the terminal's font and the paste ---

# The two faces as romkatv/powerlevel10k-media v2.3.3 publishes them.
MESLO_SHA256 = {
    "regular": "d97946186e97f8d7c0139e8983abf40a1d2d086924f2c5dbf1c29bd8f2c6e57d",  # scan: allow
    "bold": "b6c0199cf7c7483c8343ea020658925e6de0aeb318b89908152fcb4d19226003",  # scan: allow
}


@pytest.mark.parametrize("face", sorted(MESLO_SHA256))
def test_meslolgs_nf_is_vendored_byte_for_byte(face):
    data = (page.gui_dir() / page.GUI_TERMINAL_FONTS[face]).read_bytes()

    assert hashlib.sha256(data).hexdigest() == MESLO_SHA256[face]


def test_the_font_is_not_inlined_into_the_document():
    assert len(page.control_page_html().encode("utf-8")) < 2 * 1024 * 1024


# --- the persistent sessions ---


def body_of(name: str) -> str:
    """One function of the page's script, from its line to the next one's."""
    start = PAGE_JS.index(f"function {name}(")
    following = PAGE_JS.find("\nfunction ", start + 1)
    following_async = PAGE_JS.find("\nasync function ", start + 1)
    ends = [end for end in (following, following_async) if end > 0]
    return PAGE_JS[start : min(ends) if ends else len(PAGE_JS)]


# --- the words and the colours of client.md ---


def test_every_word_of_client_md_is_in_both_catalogs_as_written():
    for key, english in CLIENT_MD_WORDS.items():
        assert EN_WORDS[key] == english
        assert CATALOGS["zh-CN"][key]
    for key, chinese in CLIENT_MD_CHINESE.items():
        assert CATALOGS["zh-CN"][key] == chinese
    assert CATALOGS["zh-CN"]["ui.overlay.on"] == "已连接 · {address}"
    for words in CATALOGS.values():
        assert "ui.state.down" not in words and "ui.state.pending" not in words


def test_the_page_names_the_five_connections_the_reasons_and_the_network_states():
    listed = PAGE_JS.split("const CONNECTION_STATES = [")[1].split("];")[0]
    assert re.findall(r"'([a-z]+)'", listed) == list(CONNECTION_STATES)
    listed = PAGE_JS.split("const WAIT_REASONS = [")[1].split("];")[0]
    assert re.findall(r"'([a-z_]+)'", listed) == list(WAIT_REASONS)
    listed = PAGE_JS.split("const OVERLAY_STATES = [")[1].split("];")[0]
    assert re.findall(r"'([a-z]+)'", listed) == list(OVERLAY_STATES)
    from neutrino_client.core.overlay import OVERLAY_STATES as CORE_OVERLAY
    from neutrino_client.core.session import CONNECTION_STATES as CORE_CONNECTION
    from neutrino_client.core.session import WAIT_REASONS as CORE_REASONS

    assert tuple(CORE_OVERLAY) == OVERLAY_STATES
    assert tuple(CORE_CONNECTION) == CONNECTION_STATES
    assert tuple(CORE_REASONS) == WAIT_REASONS


def test_the_hub_dot_follows_the_colour_table():
    tone = body_of("hubTone")
    assert (
        "if (jobs.is_refreshing || jobs.is_leaving || jobs.overlay_job\n"
        "    || jobs.is_opening_panel || jobs.is_testing) return 'pulse';" in tone
    )
    assert "if (hub.connection === 'connecting') return 'pulse';" in tone
    assert "if (hub.connection === 'connected') return 'ok';" in tone
    assert "if (PERSON_REASONS.indexOf(hub.wait_reason) >= 0) return 'bad';" in tone
    assert "hub.software" not in tone
    assert "  }\n  return 'wait';\n}" in tone
    listed = PAGE_JS.split("const PERSON_REASONS = [")[1].split("];")[0]
    assert set(re.findall(r"'([a-z_]+)'", listed)) == {
        "untrusted",
        "unknown_device",
        "too_old",
        "join_refused",
    }


def test_a_pulsing_dot_is_the_amber_one_animated():
    assert "(tone === 'pulse' ? 'wait pulse' : tone)" in PAGE_JS
    assert ".dot.pulse { animation: pulse" in PAGE_CSS


def test_the_busy_code_reaches_no_word_on_the_page():
    assert "busy" not in PAGE_JS


# --- one state, pushed ---


def test_the_page_keeps_no_refresh_timer_and_no_remembered_outcome():
    for gone in (
        "REFRESH_SPIN_MS",
        "refreshTimer",
        "leaveAsked",
        "overlayNotes",
        "serviceNotes",
        "fileAsked",
        "isHeld",
    ):
        assert gone not in PAGE_JS


def test_the_refresh_button_spins_while_any_hub_refreshes():
    refresh = body_of("drawRefresh")
    assert "if (isAnyRefreshing(state)) {" in refresh
    assert "button.disabled = true;" in refresh
    assert "button.onclick = () => send('/api/refresh', {});" in refresh


def test_every_entry_of_a_refreshing_hub_pulses_with_its_actions_off():
    assert "return isRefreshing(hub) ? 'refreshing' : '';" in body_of("entryWork")
    assert "return !entryWork(hub, entry) && hub.connection !== 'disabled';" in (
        body_of("isEntryFree")
    )
    assert "if (entryWork(hub, entry)) return 'pulse';" in body_of("entryTone")


def test_a_button_that_starts_a_job_is_its_indicator():
    button = body_of("jobButton")
    assert "button.appendChild(spinner());" in button
    assert "t('ui.job.' + job)" in button
    assert "button.disabled = true;" in button


def test_a_failed_job_is_worded_on_its_rows_error_line():
    assert "error: wordError(entry.last_error)," in body_of("entryRow")


# --- the Hubs page ---


def test_a_hub_row_draws_its_word_its_network_line_and_its_controls_in_order():
    row = body_of("hubRow")
    controls = [
        row.index(control)
        for control in (
            "detailsButton(hub)",
            "configButton(hub)",
            "panelButton(hub)",
            "t('ui.reconnect')",
            "actions.push(leaveButton(hub));",
        )
    ]
    assert controls == sorted(controls)
    assert "if (hub.connection === 'replaced') {" in row
    assert "if (hub.is_exit) extras.push(noteLine(t('ui.hub_is_exit')));" in row
    assert "extras.push(overlayLine(hub));" in row
    for gone in ("overlayButton", "overlayPicker"):
        assert gone not in PAGE_JS, gone
    word = body_of("hubWord")
    assert "if (jobs.is_leaving) return t('ui.job.leaving');" in word
    assert "if (jobs.is_refreshing) return t('ui.job.refreshing');" in word
    assert "if (connection === 'waiting') return waitWord(hub);" in word
    assert "return t('ui.state.' + connection);" in word


def test_a_join_refused_and_an_unknown_device_offer_only_leave():
    assert "LEAVE_ONLY_REASONS.indexOf(hub.wait_reason) >= 0" in body_of("isLeaveOnly")
    listed = PAGE_JS.split("const LEAVE_ONLY_REASONS = [")[1].split("];")[0]
    assert re.findall(r"'([a-z_]+)'", listed) == ["unknown_device", "join_refused"]
    row = body_of("hubRow")
    refused = row[row.index("if (isLeaveOnly(hub)) {") :]
    refused = refused[: refused.index("\n  }\n")]
    assert "actions: [leaveButton(hub)]," in refused


def test_leave_arms_on_the_first_press_and_shows_its_job():
    leave = body_of("leaveButton")
    assert (
        "if ((hub.jobs || {}).is_leaving) return jobButton('', 'leaving', 'danger');"
        in (leave)
    )
    assert "armedButton(key, t('ui.leave'), t('ui.leave_armed')," in leave
    armed = body_of("armedButton")
    assert "if (!isArmed(key)) { arm(key); return; }" in armed
    assert "const ARM_MS = 5000;" in PAGE_JS
    assert "button.danger.armed {" in PAGE_CSS
    assert "confirm(" not in PAGE_JS


def run_hub_save(hub: dict, changes: dict) -> list:
    """The page's own savedHubConfig and saveHubConfig, run in node on a
    hub's dialog with the changes made, returning every request Save sends."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    script = "\n".join(
        [
            "const sent = [];",
            "const send = async (path, body) => { sent.push([path, body]); };",
            "const hubKey = (hub) => hub.hub_id;",
            body_of("chosenEngine"),
            body_of("savedHubConfig"),
            "async " + body_of("saveHubConfig"),
            "const hub = " + json.dumps(hub) + ";",
            "const saved = savedHubConfig(hub);",
            "const draft = Object.assign(JSON.parse(JSON.stringify(saved)), "
            + json.dumps(changes)
            + ");",
            "saveHubConfig(hub, saved, draft).then(() => "
            "console.log(JSON.stringify(sent)));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


SAVE_HUB = {
    "hub_id": "h1",
    "jobs": {},
    "paths": [
        {"path": "lan", "is_enabled": True},
        {"path": "direct", "is_enabled": True},
    ],
    "overlay": {
        "network": "netbird",
        "networks": [{"provider": "netbird"}, {"provider": "easytier"}],
        "state": "off",
        "is_auto_connect": False,
    },
}


@pytest.mark.parametrize(
    "state, job, is_connected, route",
    [
        ("off", "", True, "/api/overlay/connect"),
        ("off", "connecting", False, "/api/overlay/cancel"),
        ("on", "", False, "/api/overlay/disconnect"),
    ],
)
def test_save_sends_connect_cancel_or_disconnect_as_the_step_it_asks_for(
    state, job, is_connected, route
):
    hub = dict(
        SAVE_HUB,
        jobs={"overlay_job": job} if job else {},
        overlay=dict(SAVE_HUB["overlay"], state=state),
    )

    assert run_hub_save(hub, {"is_connected": is_connected}) == [
        [route, {"hub_id": "h1"}]
    ]
    assert "/api/overlay/join" not in PAGE_JS and "/api/overlay/leave" not in PAGE_JS


def test_save_sends_the_switches_then_the_engine_then_connect():
    sent = run_hub_save(
        SAVE_HUB,
        {
            "paths": {"lan": True, "direct": False},
            "is_auto_connect": True,
            "network": "easytier",
            "is_connected": True,
        },
    )

    assert sent == [
        [
            "/api/hub/config",
            {
                "hub_id": "h1",
                "paths": {"lan": True, "direct": False},
                "is_auto_connect": True,
            },
        ],
        ["/api/overlay/pick", {"hub_id": "h1", "provider": "easytier"}],
        ["/api/overlay/connect", {"hub_id": "h1"}],
    ]
    assert run_hub_save(SAVE_HUB, {}) == []


def test_the_picker_shows_with_two_networks_and_picks_only_while_off():
    chooser = body_of("enginePicker")
    assert "if (networks.length < 2) return engineTitle(chosenEngine(hub));" in chooser
    assert "const isLocked = overlay.state !== 'off' || !!jobs.overlay_job" in chooser


def test_the_network_line_names_the_engine_it_runs_on():
    line = body_of("overlayLine")
    assert "const name = t('ui.overlay') + ' ' + engineTitle(chosenEngine(hub));" in (
        line
    )
    assert "t('ui.overlay.' + state, { address: overlay.address || '' })" in line
    assert (
        "return overlay.network || ((overlay.networks || [])[0] || {}).provider || '';"
        in body_of("chosenEngine")
    )


def test_a_disabled_network_button_says_why():
    reason = body_of("overlayReason")
    assert "t('ui.reason.disabled')" in reason
    assert "ui.reason.no_network" not in PAGE_JS
    for words in CATALOGS.values():
        assert "ui.reason.no_network" not in words


def css_rule(selector: str) -> str:
    """The body of the stylesheet's first rule for one selector."""
    return PAGE_CSS.split(selector + " {")[1].split("}")[0]


def test_every_button_wears_one_of_the_four_looks():
    """design/client.md, "The button rule": accent, bordered, borderless, red."""
    accent = css_rule("\nbutton")
    assert "border: 1px solid var(--color-accent);" in accent
    assert "color: var(--color-accent);" in accent
    bordered = css_rule("button.bordered")
    assert "border-color: var(--color-border-strong);" in bordered
    assert "background: var(--color-elevated);" in bordered
    assert "color: var(--color-text);" in bordered
    ghost = css_rule("button.ghost")
    assert "border-color: transparent;" in ghost
    assert "color: var(--color-text-muted);" in ghost
    assert "border-color: var(--color-error);" in css_rule("button.danger")
    disabled = css_rule("button:disabled")
    assert "opacity: .4;" in disabled and "border" not in disabled
    assert "--color-text-faint" not in css_rule(".ai_head button.ghost")
    for name, line in (
        ("detailsButton", "button.className = 'bordered';"),
        ("configButton", "button.className = 'bordered';"),
        ("appRow", "configure.className = 'bordered';"),
        ("drawAiEntry", "config.className = 'bordered';"),
        ("drawFileEntry", "config.className = 'bordered';"),
        ("testResults", "exportButton.className = 'bordered';"),
        ("testResults", "htmlButton.className = 'bordered';"),
        ("mountPathLine", "browse.className = 'bordered';"),
        ("updateCard", "button.className = 'bordered';"),
        ("openBrowser", "create.className = 'bordered';"),
    ):
        assert line in body_of(name), name
    assert '<button type="button" class="bordered refresh" id="refresh">' in PAGE_HTML
    for name in (
        "openHubConfigDialog",
        "openAppPortDialog",
        "openFileDialog",
        "drawSettings",
        "openConfigDialog",
        "openBrowser",
        "openJumpDialog",
        "openForwardDialog",
    ):
        assert "cancel.className = 'ghost';" in body_of(name), name
    assert "bulk.className = 'ghost';" in body_of("aiToolsBlock")
    assert PAGE_JS.count("'ghost'") == 9


def test_every_save_that_commits_a_dialog_or_the_settings_card_glows():
    for name in (
        "openHubConfigDialog",
        "openAppPortDialog",
        "openFileDialog",
        "drawSettings",
        "openConfigDialog",
        "openJumpDialog",
        "openForwardDialog",
    ):
        assert "save.className = 'commit';" in body_of(name), name
    assert PAGE_JS.count("'commit'") == 7
    assert "box-shadow: var(--shadow-commit);" in css_rule(
        "button.commit:not(:disabled)"
    )
    assert PAGE_CSS.count("--shadow-commit:") == 2
    assert "--shadow-commit: 0 0 20px -8px var(--color-accent);" in PAGE_CSS


def test_a_picked_chip_and_a_chip_that_is_on_wear_the_accent():
    on = css_rule(".chip.on")
    assert "border-color: var(--color-accent);" in on
    assert "color: var(--color-accent);" in on
    assert "--color-ok" not in on
    assert "opacity: .4;" in css_rule(".chip:disabled")
    assert "chip.className = isPicked ? 'chip on' : 'chip';" in body_of("machineStrip")
    assert "toggle.className = isInUse ? 'chip on' : 'chip';" in body_of("drawAiEntry")


def test_an_armed_tab_close_fills_red_as_an_armed_leave():
    for selector in ("button.danger.armed", "button.term_tab_close.armed"):
        armed = css_rule(selector)
        assert "background: var(--color-error);" in armed, selector
        assert "color: var(--color-bg);" in armed, selector


def test_export_html_follows_export_json_and_sends_what_the_page_shows():
    body = body_of("testResults")

    assert body.index("actions.appendChild(exportButton)") < body.index(
        "actions.appendChild(htmlButton)"
    )
    assert "t('ui.test.export_html')" in body
    assert "api('/api/test/export_html'," in body
    assert "page: reportPage(hub, Date.now() / 1000)" in body


def run_report_page(hub: dict) -> dict:
    """The page's own reportPage, run in node with the state line stubbed."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    script = "\n".join(
        [
            "const language = 'zh-CN';",
            "const hubTags = (hub) => (hub.connection === 'connected'",
            "  ? ['connected', '3 ms'] : null);",
            "const hubWord = () => 'Join refused · refused by Zebrahub';",
            "const hubTone = () => 'ok';",
            body_of("reportPage"),
            "console.log(JSON.stringify(reportPage(" + json.dumps(hub) + ", 1000)));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_the_html_reports_page_is_the_details_page_at_the_moment_of_export():
    hub = {
        "hub_name": "home",
        "connection": "connected",
        "reached_through": "lan",
        "rtt_ms": 3.2,
        "connected_at": 900,
        "session_up_bytes": 10,
        "session_down_bytes": 20,
        "rtt_history": [{"at": 1, "rtt_ms": 3}, {"at": 2, "rtt_ms": None}],
        "usage_today": {
            "features": {"apps": 5},
            "apps": [{"name": "Gitea", "machine": "nas", "bytes": 5}],
            "paths": {"lan": 5},
        },
        "paths": [
            {
                "path": "lan",
                "address": "10.0.0.2:8443",
                "ip_version": 4,
                "is_enabled": True,
                "result": "won",
                "handshake_ms": 2,
            }
        ],
        "last_round_at": 950,
        "test": {"started_at": 960, "finished_at": 990},
    }

    page = run_report_page(hub)

    assert page["language"] == "zh-CN" and "hub" not in page
    assert page["made_at"] == 1000 and page["state"] == "connected · 3 ms"
    assert page["is_connected"] is True and page["tone"] == "ok"
    assert page["rtt"] == [3, None]
    assert page["usage"] == {
        "features": {"apps": 5},
        "apps": [{"name": "Gitea", "bytes": 5}],
        "paths": {"lan": 5},
    }
    assert page["paths"] == [
        {
            "path": "lan",
            "node": "",
            "link": "",
            "ip_version": 4,
            "result": "won",
            "handshake_ms": 2,
        }
    ]
    assert (page["test_started_at"], page["test_finished_at"]) == (960, 990)
    away = run_report_page({"hub_name": "home", "connection": "waiting"})
    assert away["usage"] is None and away["state"] == "Join refused"
    assert away["last_connected_at"] is None and away["paths"] == []


def test_the_filled_html_report_names_no_hub_address_port_or_machine():
    from neutrino_client.core.performance import report_html, report_of, report_text

    paths = [
        {"path": "lan", "address": "10.9.8.7:18443", "ip_version": 4},
        {"path": "direct", "address": "zebra.example:18443", "ip_version": 6},
    ]
    hub = {
        "hub_id": "zebra-id",
        "hub_name": "Zebrahub",
        "gateway_url": "tcp://zebra.example:18443",
        "connection": "connected",
        "reached_through": "lan",
        "usage_today": {
            "features": {"apps": 5},
            "apps": [{"name": "Gitea", "machine": "Quokkabox", "bytes": 5}],
            "paths": {"lan": 5},
        },
        "paths": [dict(path, result="won", handshake_ms=2) for path in paths],
        "test": {"started_at": 960, "finished_at": 990},
    }
    test = {
        "finished_at": 990,
        "traffic_mb": 10,
        "round_trip_timeout_ms": 3000,
        "paths": [{"path": "lan", "result": "closed", "handshake_ms": 2}],
    }
    report = report_of(
        test,
        client={"version": "0.7.2", "os": "linux", "arch": "x86_64"},
        hub={"version": "0.7.2", "os": "linux"},
        paths=paths,
    )

    for shown in (hub, dict(hub, connection="waiting", wait_reason="join_refused")):
        html = report_html(
            page.gui_asset("report.html"),
            report_text(report),
            run_report_page(shown),
            words.words("en"),
        )

        for named in ("Zebrahub", "zebra", "10.9.8.7", "18443", "Quokkabox"):
            assert named not in html, named


def run_hub_row(hub: dict) -> dict:
    """The page's own hubRow and hubTags, run in node with the row's pieces
    stubbed, returning what the row is drawn with."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    script = "\n".join(
        [
            "const t = (key) => key;",
            "const noteLine = (text) => 'note:' + text;",
            "const reasonLine = (text) => ({classList: {add: () => {}},",
            "  dataset: {}, text: 'reason:' + text});",
            "const errorLine = (text) => 'error:' + text;",
            "const wordError = (error) => error.code;",
            "const overlayLine = () => 'network line';",
            "const overlayStage = () => '';",
            body_of("chosenEngine"),
            body_of("isRunningHere"),
            "const panelButton = () => ({name: 'panel'});",
            "const detailsButton = () => ({name: 'details'});",
            "const configButton = () => ({name: 'configure'});",
            "const leaveButton = () => ({name: 'leave'});",
            "const isLeaveOnly = () => false;",
            "const hubKey = (hub) => hub.hub_id || hub.binding_id;",
            "const hubTone = () => 'ok';",
            "const hubName = (hub) => hub.hub_name;",
            "const hubWord = () => 'connected';",
            "const rowElement = (options) => options;",
            "const send = () => {};",
            "const document = {createElement: () => ({name: 'reconnect'})};",
            body_of("hubTags"),
            body_of("hubRow"),
            "const row = hubRow(" + json.dumps(hub) + ");",
            "console.log(JSON.stringify({extras: row.extras, reason: row.reason,",
            "  actions: row.actions.map((action) => action.name),",
            "  tags: row.tags, word: row.word}));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


HUB_ROW = {
    "hub_name": "home",
    "gateway_url": "https://hub:8443",
    "connection": "connected",
    "jobs": {},
}


def run_state_line(hub: dict, now: float) -> dict:
    """The page's own hubWord and hubTone, run in node at one moment with the
    English catalog, returning the line and the dot drawn."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    constants = "\n".join(
        f"const {name} = " + PAGE_JS.split(f"const {name} = ")[1].split(";\n")[0] + ";"
        for name in (
            "CONNECTION_STATES",
            "WAIT_REASONS",
            "PERSON_REASONS",
            "THROUGH_WAYS",
        )
    )
    script = "\n".join(
        [
            "const CATALOG = " + json.dumps(EN_WORDS) + ";",
            "function fill(template, params)"
            + function_body("function fill(template, params)")
            + "\n}",
            "const t = (key, params) => fill(CATALOG[key] || key, params);",
            "const wordError = (e) => t('code.' + e.code, e.params);",
            f"Date.now = () => {now} * 1000;",
            constants,
            "function secondsLeft(hub)"
            + function_body("function secondsLeft(hub)")
            + "\n}",
            "function hubWord(hub)" + function_body("function hubWord(hub)") + "\n}",
            "function waitWord(hub)" + function_body("function waitWord(hub)") + "\n}",
            "function hubTone(hub)" + function_body("function hubTone(hub)") + "\n}",
            "const hub = " + json.dumps(hub) + ";",
            "console.log(JSON.stringify({line: hubWord(hub), tone: hubTone(hub)}));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


@pytest.mark.parametrize(
    "reason, next_round_at, line, tone",
    [
        ("hub_silent", 1005.0, "The hub did not answer · retrying in 5 s", "wait"),
        (
            "hub_off_overlay",
            1004.2,
            "The hub is not on the virtual network · retrying in 5 s",
            "wait",
        ),
        ("no_network", None, "No network", "wait"),
        ("untrusted", 1060.0, "Hub key mismatch · retrying in 60 s", "bad"),
        (
            "admission_paused",
            1042.0,
            "The hub pauses new devices · retrying in 42 s",
            "wait",
        ),
        ("unknown_device", None, "The hub does not know this device", "bad"),
        ("too_old", None, "Version too old", "bad"),
    ],
)
def test_a_waiting_hub_says_its_reason_and_counts_down(
    reason, next_round_at, line, tone
):
    hub = {
        "connection": "waiting",
        "wait_reason": reason,
        "next_round_at": next_round_at,
        "jobs": {},
    }

    assert run_state_line(hub, 1000.0) == {"line": line, "tone": tone}


def test_a_countdown_at_0_reads_connecting_with_a_pulsing_dot():
    hub = {
        "connection": "waiting",
        "wait_reason": "hub_silent",
        "next_round_at": 1005.0,
        "jobs": {},
    }

    assert run_state_line(hub, 1004.5)["line"].endswith("retrying in 1 s")
    assert run_state_line(hub, 1005.0) == {"line": "Connecting…", "tone": "pulse"}


def test_a_refused_join_says_the_codes_wording():
    hub = {
        "connection": "waiting",
        "wait_reason": "join_refused",
        "wait_code": {"code": "ticket_spent", "params": {}},
        "next_round_at": None,
        "jobs": {},
    }

    assert run_state_line(hub, 1000.0) == {
        "line": "Join refused · " + EN_WORDS["code.ticket_spent"],
        "tone": "bad",
    }


@pytest.mark.parametrize(
    "connection, line, tone",
    [
        ("connecting", "Connecting…", "pulse"),
        ("replaced", "Replaced by another client · Reconnect", "wait"),
        ("disabled", "Disabled by the hub", "wait"),
        ("connected", "Connected · LAN", "ok"),
    ],
)
def test_the_other_state_lines(connection, line, tone):
    hub = {"connection": connection, "reached_through": "lan", "jobs": {}}

    assert run_state_line(hub, 1000.0) == {"line": line, "tone": tone}


def test_a_hub_never_reached_waits_with_a_grey_dot():
    hub = {
        "connection": "waiting",
        "wait_reason": "hub_silent",
        "next_round_at": 1005.0,
        "is_pending": True,
        "jobs": {},
    }

    assert run_state_line(hub, 1000.0) == {
        "line": "The hub did not answer · retrying in 5 s",
        "tone": "off",
    }
    hub["wait_reason"] = "join_refused"
    hub["next_round_at"] = None
    assert run_state_line(hub, 1000.0)["tone"] == "bad"


def test_the_countdown_redraws_the_state_lines_once_a_second_in_place():
    tick = body_of("tickCountdowns")
    assert "document.querySelectorAll('[data-state-line]')" in tick
    assert "line.textContent = hubWord(hub);" in tick
    assert "dot.className = dotClass(hubTone(hub));" in tick
    schedule = body_of("scheduleCountdowns")
    assert "if (!(lastState.hubs || []).some(isCountingDown)) return;" in schedule
    assert "countdownTimer = setTimeout(tickCountdowns, 1000);" in schedule
    assert "scheduleCountdowns();\n}" in body_of("draw")
    assert "api(" not in tick and "send(" not in tick
    assert "if (parts.stateKey) row.dataset.stateLine = parts.stateKey;" in (
        body_of("rowElement")
    )
    assert "stateKey: hubKey(hub)," in body_of("hubRow")


def test_a_hub_that_publishes_no_network_draws_no_network_line():
    row = run_hub_row(
        dict(HUB_ROW, overlay={"networks": [], "state": "off", "error": None})
    )

    assert (row["extras"], row["reason"], row["actions"]) == (
        [],
        "",
        ["details", "configure", "leave"],
    )


@pytest.mark.parametrize(
    "changes, tags, word",
    [
        ({"rtt_ms": 12}, ["connected", "ui.state.rtt"], ""),
        ({"rtt_ms": None}, ["connected"], ""),
        ({"connection": "connecting", "rtt_ms": 12}, None, "connected"),
        ({"jobs": {"is_refreshing": True}, "rtt_ms": 12}, None, "connected"),
    ],
)
def test_only_a_connected_hub_row_carries_its_tags(changes, tags, word):
    row = run_hub_row(dict(HUB_ROW, overlay={"networks": []}, **changes))

    assert (row["tags"], row["word"]) == (tags, word)


def test_a_hub_that_publishes_a_network_draws_its_line_and_no_button():
    row = run_hub_row(
        dict(HUB_ROW, overlay={"networks": [{"provider": "netbird"}], "state": "off"})
    )

    assert row["extras"] == ["network line"]
    assert row["actions"] == ["details", "configure", "leave"]


def test_a_hub_whose_chosen_engine_runs_here_draws_no_network_line():
    networks = [
        {"provider": "netbird", "is_running_here": True},
        {"provider": "easytier", "is_running_here": False},
    ]

    hidden = run_hub_row(dict(HUB_ROW, overlay={"networks": networks, "state": "off"}))
    shown = run_hub_row(
        dict(
            HUB_ROW,
            overlay={"network": "easytier", "networks": networks, "state": "off"},
        )
    )

    assert hidden["extras"] == []
    assert shown["extras"] == ["network line"]


def test_a_hub_that_allows_the_panel_offers_it_after_configure():
    row = run_hub_row(dict(HUB_ROW, is_panel_allowed=True, overlay={"networks": []}))

    assert row["actions"] == ["details", "configure", "panel", "leave"]


def test_a_replaced_hub_offers_reconnect_before_leave():
    replaced = dict(
        HUB_ROW, connection="replaced", is_panel_allowed=True, overlay={"networks": []}
    )

    row = run_hub_row(replaced)

    assert row["actions"] == ["details", "configure", "panel", "reconnect", "leave"]


def test_a_disabled_hub_with_no_network_still_says_it_is_switched_off():
    row = run_hub_row(dict(HUB_ROW, connection="disabled", overlay={"networks": []}))

    assert row["reason"] == "ui.reason.disabled"
    assert row["actions"] == ["details", "configure", "leave"]


def run_hub_dialog(hubs: list, index: int) -> list:
    """The page's own openHubConfigDialog, savedHubConfig, isNetworkInUse and
    overlayReason, run in node with the English catalog on one hub of the
    list, returning each line of the dialog: its switch's label, whether it
    is on, whether it is disabled, and its reason."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    script = "\n".join(
        [
            "const CATALOG = " + json.dumps(EN_WORDS) + ";",
            body_of("fill"),
            "const t = (key, params) => fill(CATALOG[key] || key, params);",
            "const hasWord = (key) => CATALOG[key] !== undefined;",
            "const DETAIL_CODES = [];",
            "const OVERLAY_TITLES = {};",
            body_of("wordCode"),
            "const element = () => ({children: [], classList: {toggle() {}},",
            "  appendChild(child) { this.children.push(child); }});",
            "const document = {createElement: element,",
            "  createTextNode: (text) => text};",
            "const clearChildren = (node) => { node.children = []; };",
            "const sectionLabel = (text) => ({label: text});",
            "const dialogTitle = (title) => ({label: title});",
            "const modalBodyScroll = () => 0;",
            "const modalBody = (modal) => { const body = element();",
            "  modal.appendChild(body); return body; };",
            "const flagSwitch = (label, isOn, isEnabled) =>",
            "  ({label: label, is_on: isOn, is_disabled: !isEnabled});",
            "const configLine = (control, beside, reason) =>",
            "  ({control: control, reason: reason});",
            "const enginePicker = () => 'picker';",
            "const closeDialog = () => {};",
            "const redraw = () => {};",
            "let opened = null;",
            "const openDialog = (overlay) => { opened = overlay; };",
            "const hubKey = (hub) => hub.hub_id;",
            "const hubName = (hub) => hub.hub_name;",
            body_of("chosenEngine"),
            body_of("isRunningHere"),
            "const engineTitle = (provider) => provider;",
            body_of("savedHubConfig"),
            body_of("isNetworkInUse"),
            body_of("overlayReason"),
            body_of("openHubConfigDialog"),
            "const hubs = " + json.dumps(hubs) + ";",
            f"openHubConfigDialog(hubs[{index}], hubs);",
            "console.log(JSON.stringify(opened.children[0].children",
            "  .flatMap((part) => part.children || [part])",
            "  .filter((line) => line.control).map((line) => [line.control.label,",
            "    line.control.is_on, line.control.is_disabled, line.reason])));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def network_hub(hub_id: str, state: str, job: str = "", **overlay) -> dict:
    """A connected hub that publishes one EasyTier network, reached on LAN."""
    return dict(
        HUB_ROW,
        hub_id=hub_id,
        hub_name=hub_id,
        jobs={"overlay_job": job} if job else {},
        paths=[{"path": "lan", "address": "192.168.1.10:8443", "is_enabled": True}],
        overlay=dict(
            {
                "network": "easytier",
                "networks": [{"provider": "easytier", "network": hub_id + "-net"}],
                "state": state,
                "error": None,
            },
            **overlay,
        ),
    )


@pytest.mark.parametrize("state, job", [("on", ""), ("off", "connecting")])
def test_connect_on_another_hub_is_disabled_while_one_network_is_not_off(state, job):
    hubs = [network_hub("h1", state, job), network_hub("h2", "off")]

    assert run_hub_dialog(hubs, 0)[1] == ["Use", True, False, ""]
    assert run_hub_dialog(hubs, 1)[1] == [
        "Use",
        False,
        True,
        EN_WORDS["code.overlay_other_network"].replace("{network}", "h2-net"),
    ]


def test_connect_is_enabled_on_every_hub_while_every_network_is_off():
    hubs = [network_hub("h1", "off"), network_hub("h2", "off")]

    assert [run_hub_dialog(hubs, index)[1] for index in (0, 1)] == [
        ["Use", False, False, ""],
        ["Use", False, False, ""],
    ]


def test_the_last_path_on_and_connect_at_start_held_elsewhere_say_why():
    hubs = [
        network_hub("h1", "off", is_auto_connect=True),
        network_hub("h2", "off"),
    ]

    lines = run_hub_dialog(hubs, 1)

    assert lines[0] == ["LAN", True, True, EN_WORDS["ui.reason.last_path"]]
    assert lines[2] == [
        "Use at start",
        False,
        True,
        EN_WORDS["ui.reason.auto_connect_other"].replace("{hub}", "h1"),
    ]
    assert run_hub_dialog(hubs, 0)[2] == ["Use at start", True, False, ""]
    assert EN_WORDS["code.overlay_auto_connect_other"]


def test_an_engine_running_here_disables_use_with_its_reason():
    hubs = [
        network_hub(
            "h1",
            "off",
            networks=[
                {"provider": "easytier", "network": "h1-net", "is_running_here": True},
                {"provider": "netbird", "network": "nb", "is_running_here": False},
            ],
        )
    ]

    assert run_hub_dialog(hubs, 0)[1] == [
        "Use",
        False,
        True,
        EN_WORDS["ui.reason.overlay_running_here"].replace("{engine}", "easytier"),
    ]


def test_every_engine_running_here_leaves_configure_no_network_part():
    hubs = [
        network_hub(
            "h1",
            "off",
            networks=[
                {"provider": "easytier", "network": "h1-net", "is_running_here": True}
            ],
        )
    ]

    assert [line[0] for line in run_hub_dialog(hubs, 0)] == ["LAN"]


def test_an_engine_running_here_is_greyed_in_the_picker():
    chooser = body_of("enginePicker")
    assert "is_disabled: !!network.is_running_here," in chooser
    assert "row.disabled = !!option.is_disabled;" in body_of("picker")


def test_the_join_button_shows_joining_and_a_refusal_under_the_input():
    row = body_of("joinRow")
    assert "jobButton(t('ui.join'), isJoining ? 'joining' : '')" in row
    assert "joinError = reply && reply.error ? reply.error : null;" in row
    assert "error: joinError ? wordCode(joinError.code, joinError.params) : ''," in row


def test_a_notice_stands_above_the_hubs_with_a_close_button():
    hubs = body_of("drawHubs")
    assert (
        "for (const notice of state.notices || []) card.appendChild(noticeLine(notice));"
        in hubs
    )
    line = body_of("noticeLine")
    assert "errorLine(wordCode(notice.code, notice.params))" in line
    assert "close.title = t('ui.notice_close');" in line
    assert "close.onclick = () => send('/api/notice/close', { id: notice.id });" in line


def test_the_network_line_reads_on_or_off_and_a_step_is_its_job():
    line = body_of("overlayLine")
    assert (
        "const word = jobs.overlay_job === 'connecting' ? t('ui.overlay.connecting')"
        in line
    )
    assert ": jobs.overlay_job ? t('ui.job.' + jobs.overlay_job)" in line
    assert "t('ui.overlay.' + state, { address: overlay.address || '' })" in line
    stage = body_of("overlayStage")
    assert "if (overlay.stage !== 'login') return '';" in stage
    assert "t('ui.reason.console_waiting')" in stage
    for gone in ("stage_clock", "stage_since", "ui.stage.hub"):
        assert gone not in PAGE_JS
    for language in CLIENT_LANGUAGES:
        assert "ui.stage.hub" not in CATALOGS[language]
    assert [
        CATALOGS[language]["ui.overlay.connecting"] for language in ("en", "zh-CN")
    ] == [
        "Connecting",
        "正在连接",
    ]
    assert [CATALOGS[language]["ui.overlay.off"] for language in ("en", "zh-CN")] == [
        "Not in use",
        "未使用",
    ]
    assert [
        CATALOGS[language]["ui.network_connect"] for language in ("en", "zh-CN")
    ] == [
        "Use",
        "使用",
    ]
    assert [
        CATALOGS[language]["ui.config.auto_connect"] for language in ("en", "zh-CN")
    ] == ["Use at start", "启动时自动使用"]


def test_every_entry_is_one_row_with_its_provider_line():
    row = body_of("entryRow")
    assert "provider: providerLine(hub, entry)," in row
    for build in ("drawAiEntry", "drawFileEntry", "drawDesktopEntry"):
        assert "entryRow(hub, entry," in body_of(build)


def test_a_folder_share_entry_s_row_names_its_account():
    assert "fileTitle(entry)));" in body_of("drawFileEntry")
    title = body_of("fileTitle")
    assert "const account = (entry.payload || {}).account || '';" in title
    assert "account ? entry.title + ' (' + account + ')' : entry.title" in title
    assert "title: title || entry.title," in body_of("entryRow")


def test_the_hub_row_says_the_way_in_and_offers_the_panel():
    word = body_of("hubWord")
    assert "t('ui.state.connected_through'," in word
    assert "{ way: t('ui.through.' + hub.reached_through) }" in word
    # Every way the hub names has its word; a way the list lacks reads as
    # the plain connected word.
    assert (
        "const THROUGH_WAYS = ['lan', 'netbird', 'easytier', 'tailscale', 'ssh_relay', "
        "'frps',\n  'direct', 'ddns', 'sakurafrp', 'openfrp', 'chmlfrp', 'cloudflare'];"
        in PAGE_JS
    )
    assert (
        "if (connection === 'connected' && "
        "THROUGH_WAYS.indexOf(hub.reached_through) >= 0) {" in word
    )
    assert "  return t('ui.state.' + connection);\n}" in word
    row = body_of("hubRow")
    assert "if (hub.is_panel_allowed) actions.push(panelButton(hub));" in row
    assert row.index("panelButton(hub)") < row.index("actions.push(leaveButton(hub));")
    panel = body_of("panelButton")
    assert "jobs.is_opening_panel ? 'opening' : ''" in panel
    assert "send('/api/panel/open', { hub_id: hubKey(hub) })" in panel
    assert "hub.connection !== 'connected'" in panel
    for way, english, chinese in (
        ("lan", "LAN", "局域网"),
        ("netbird", "NetBird", "NetBird"),
        ("easytier", "EasyTier", "EasyTier"),
        ("ssh_relay", "SSH relay", "SSH 中继"),
        ("direct", "Direct", "直连"),
        ("sakurafrp", "SakuraFrp", "SakuraFrp"),
        ("openfrp", "OpenFrp", "OpenFrp"),
        ("tailscale", "Tailscale", "Tailscale"),
        ("chmlfrp", "ChmlFrp", "ChmlFrp"),
        ("ddns", "DDNS", "DDNS"),
        ("frps", "Own frp server", "自己的 frp"),
        ("cloudflare", "Cloudflare", "Cloudflare"),
    ):
        assert EN_WORDS["ui.through." + way] == english
        assert CATALOGS["zh-CN"]["ui.through." + way] == chinese
    assert "ui.through.relay" not in EN_WORDS
    assert EN_WORDS["ui.state.connected_through"] == "Connected · {way}"
    assert EN_WORDS["ui.hub_panel"] == "Panel"
    assert CATALOGS["zh-CN"]["ui.hub_panel"] == "面板"


def test_the_ai_row_shows_its_forward_and_that_the_tools_need_the_client():
    ai = body_of("drawAiEntry")
    assert "(payload.endpoint || '') + forwardedTo(entry)" in ai
    assert "const extras = [noteLine(t('ui.ai_needs_client'))];" in ai
    assert EN_WORDS["ui.ai_needs_client"] == (
        "The tools reach the gateway only while this client runs."
    )


def test_after_a_refused_login_save_mounts_at_once():
    dialog = body_of("openFileDialog")
    assert "if (!isMountFormFilled(draft, entry)) return;" in dialog
    assert (
        "if (isLoginRefused(entry, record) && !entry.job) "
        "sendFileLogin(entry, record, stage);" in dialog
    )
    assert "button.onclick = () => openFileDialog(entry, record);" in body_of(
        "mountButton"
    )
    refused = body_of("isLoginRefused")
    assert "!!entry.is_declared && !!record" in refused
    login = body_of("sendFileLogin")
    assert "username: staged.username, password: staged.password," in login


def test_only_a_false_health_is_unhealthy_on_every_page():
    """Empty health, a record no probe has reached, keeps every action
    enabled and carries no health word."""
    assert "return entry.is_healthy === false;" in body_of("isUnhealthy")
    assert PAGE_JS.count("is_healthy") == 1
    assert "return isUnhealthy(entry) ? 'wait' : 'ok';" in body_of("entryTone")
    assert "if (isUnhealthy(entry)) return t('ui.unhealthy');" in body_of("entryWord")


def test_empty_health_leaves_connect_enabled_when_the_page_runs_it():
    """The page's own functions, run: Connect on a port entry with empty
    health is enabled and its dot is green; only false disables it."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    script = "\n".join(
        [
            "function isUnhealthy(entry)"
            + function_body("function isUnhealthy(entry)")
            + "\n}",
            "function isRefreshing(hub)"
            + function_body("function isRefreshing(hub)")
            + "\n}",
            "function entryWork(hub, entry)"
            + function_body("function entryWork(hub, entry)")
            + "\n}",
            "function isEntryFree(hub, entry)"
            + function_body("function isEntryFree(hub, entry)")
            + "\n}",
            "function entryTone(hub, entry)"
            + function_body("function entryTone(hub, entry)")
            + "\n}",
            "const hub = {connection: 'connected', jobs: {}};",
            "const out = [true, false, null, undefined].map((health) => {",
            "  const entry = {is_healthy: health, job: ''};",
            "  const isConnectDisabled = !isEntryFree(hub, entry)",
            "    || (isUnhealthy(entry) && true);",
            "  return [isConnectDisabled, entryTone(hub, entry)];",
            "});",
            "console.log(JSON.stringify(out));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )

    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [
        [False, "ok"],
        [True, "wait"],
        [False, "ok"],
        [False, "ok"],
    ]


def test_the_ai_row_names_its_forward_after_the_gateway():
    assert "return (entry.payload || {}).protocol === 'udp' ? '/udp' : '';" in (
        body_of("protocolSuffix")
    )
    assert (
        "t('ui.forwarding_to', { port: entry.forward }) + protocolSuffix(entry)"
        in body_of("forwardedTo")
    )


def test_the_ai_switch_and_configure_wait_for_any_switch_running():
    ai = body_of("drawAiEntry")
    assert "&& !isAiSwitching(state);" in ai
    assert "t('ui.job.switching')" in ai


def test_a_machines_share_mounts_at_the_first_press_and_a_declared_one_waits():
    button = body_of("mountButton")
    assert (
        "button.disabled = !isFree || isUnhealthy(entry) || !!entry.is_declared;"
        in (button)
    )
    assert "{ action: 'mount', hub_id: entry.hub_id, id: entry.id, path: '' }" in button
    assert "!isMountFormFilled(staged, entry)" in button
    assert "save.disabled = !isMountFormFilled(draft, entry);" in body_of(
        "openFileDialog"
    )
    assert "return !entry.is_declared || !!staged.username;" in body_of(
        "isMountFormFilled"
    )
    reason = body_of("mountReason")
    assert "(entry.is_declared ? t('ui.reason.mount_user') : '')" in reason
    assert EN_WORDS["ui.reason.mount_user"] == "Enter a user name in Configure first."
    for gone in (
        "asksMountPlace",
        "mountDefaultPath",
        "MOUNT_FORM_REASONS",
        "'volume'",
    ):
        assert gone not in PAGE_JS, gone
    for gone in (
        "ui.reason.mount_form",
        "ui.reason.mount_form_drive",
        "ui.reason.mount_form_volume",
        "ui.mount_volume_caption",
    ):
        assert gone not in EN_WORDS, gone


def test_the_dialog_holds_the_place_and_a_declared_shares_login():
    dialog = body_of("openFileDialog")
    assert dialog.index("if (entry.is_declared) {") < dialog.index("['username',")
    assert "body.appendChild(driveLetterLine(draft, state, refresh));" in dialog
    assert "body.appendChild(mountPathLine(draft, refresh, render));" in dialog
    assert "line.appendChild(userList(input, users, 'users_' + key));" in dialog
    users = body_of("userList")
    assert "document.createElement('datalist')" in users
    assert "option.value = user;" in users
    assert (
        "path: record && record.path ? record.path : (entry.mount_default || ''),"
        in dialog
    )
    assert (
        "if (isDriveLetter && !draft.path) "
        "draft.path = (state.mount_location_choices || [])[0] || '';" in dialog
    )
    assert "t('ui.mount_drive_caption')" in body_of("driveLetterLine")


def test_a_mounted_share_on_a_mac_names_the_server_the_finder_lists_it_under():
    files = body_of("drawFileEntry")
    assert "if (isMac() && each.is_attached && each.path) {" in files
    assert (
        "noteLine(t('ui.mount_finder', { server: each.server || LOOPBACK_SERVER }))"
        in files
    )
    assert EN_WORDS["ui.mount_finder"] == "In the Finder it is under {server}."


def test_an_unmounting_record_is_its_job_on_the_button_and_the_line():
    button = body_of("mountButton")
    assert "if (record && record.state === 'unmounting') {" in button
    assert "return jobButton('', 'unmounting', 'danger');" in button
    assert "isUnmounting ? t('ui.job.unmounting')" in body_of("drawMountRecord")


def test_a_desktop_connects_once_while_no_viewer_runs():
    desktop = body_of("drawDesktopEntry")
    assert "|| isOpen;" in desktop
    assert "jobButton(t('ui.rdp_connect'), entry.job)" in desktop


def test_a_mac_desktop_carries_a_standing_hint_under_the_provider_line():
    """No Mac reports whether RustDesk was granted its permissions, so the
    hint stands on every Mac entry, healthy or not."""
    desktop = body_of("drawDesktopEntry")
    assert "payload.platform_os === 'darwin'" in desktop
    assert "noteLine(t('ui.rdp_mac_hint'))" in desktop
    assert "[connect], reason, extras)" in desktop


# --- the terminals ---


def test_the_listed_sessions_become_tabs_and_a_gone_one_ends():
    merge = body_of("mergeSessions")
    assert "if (tab.isListed && !isListedNow" in merge
    assert "endTab(tab, t('ui.terminal_ended'));" in merge
    assert "const tab = newTab(row.hub_id, machine, row.session_id);" in merge
    assert "tab.state = 'idle';" in merge
    assert "activeShell = shellTabs[0].key;" in merge


def test_a_tab_whose_stream_closed_with_a_code_ends_once_its_session_is_gone():
    merge = body_of("mergeSessions")
    assert "if (tab.isListed && !isListedNow && tab.state !== 'ended') {" in merge
    ended = body_of("endTab")
    assert "tab.state = 'ended';" in ended
    assert "tab.isRefused = false;" in ended


def test_the_active_listed_tab_attaches_when_the_page_opens():
    assert "if (active && active.state === 'idle') {" in body_of("settleShells")
    assert "if (tab.state === 'idle') attachShell(tab);" in body_of("selectTab")


def test_a_dropped_channel_keeps_the_tab_and_its_session():
    piece = body_of("takeShellPiece")
    assert "if (end.code === 'hub_unreachable' && tab.session_id) {" in piece
    assert "loseShell(tab, !tab.isKept);" in piece
    lose = body_of("loseShell")
    assert "tab.state = 'idle';" in lose
    assert "tab.isDropped = true;" in lose
    assert "tab.droppedAt = stateSerial;" in lose
    assert "session_id" not in lose
    start = body_of("startShell")
    assert "if (reply && reply.code === 'hub_unreachable' && tab.session_id) {" in start
    assert "loseShell(tab, false);" in start


def run_terminal_end(is_kept: bool, steps: list) -> list:
    """The page's own loseShell and mergeSessions, run in node with the English
    catalog on one tab of hub h1: each step either ends the tab's stream with
    no close (``"lose"``), as takeShellPiece does, or draws a state's
    ``hubs``, ``machines`` and ``sessions``. Returns the tab after each step,
    with the lines its terminal was written."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    functions = (
        "fill",
        "isReachable",
        "hubEndWord",
        "machineOf",
        "mergeSessions",
        "loseShell",
        "endLostShell",
        "endTab",
    )
    script = "\n".join(
        [
            "const CATALOG = " + json.dumps(EN_WORDS) + ";",
            "const t = (key, params) => fill(CATALOG[key] || key, params);",
            "let stateSerial = 0;",
            "let lastState = null;",
            "let pendingState = null;",
            "let activeShell = 'shell1';",
            "const closedSessions = new Set();",
            "const written = [];",
            "const tab = {key: 'shell1', hub_id: 'h1', device_id: 'd1',",
            "  session_id: 's1', terminal_id: 'x1', state: 'open', note: '',",
            "  isRefused: false, isListed: true, isKept: " + json.dumps(is_kept) + ",",
            "  isDropped: false, droppedAt: 0, isDropEnded: false,",
            "  term: {write: (text) => written.push(text.trim())}};",
            "const shellTabs = [tab];",
            "const redraw = () => {};",
            "const reattachShell = (each) => { each.state = 'reattached'; };",
            *[body_of(name) for name in functions],
            "const steps = " + json.dumps(steps) + ";",
            "const seen = [];",
            "for (const step of steps) {",
            "  if (step === 'lose') {",
            "    loseShell(tab, !tab.isKept);",
            "  } else {",
            "    stateSerial += 1;",
            "    lastState = {hubs: step.hubs, terminals: {",
            "      machines: step.machines || [], sessions: step.sessions || []}};",
            "    mergeSessions(lastState);",
            "  }",
            "  seen.push({state: tab.state, note: tab.note, isDropped: tab.isDropped,",
            "    isDropEnded: tab.isDropEnded, written: written.slice()});",
            "}",
            "console.log(JSON.stringify(seen));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


TERMINAL_HUB_CONNECTED = {"hub_id": "h1", "connection": "connected", "wait_reason": ""}
TERMINAL_HUB_DISABLED = {"hub_id": "h1", "connection": "disabled", "wait_reason": ""}
TERMINAL_HUB_UNKNOWN = {
    "hub_id": "h1",
    "connection": "waiting",
    "wait_reason": "unknown_device",
}
TERMINAL_HUB_SILENT = {
    "hub_id": "h1",
    "connection": "waiting",
    "wait_reason": "hub_silent",
}
TERMINAL_SESSION = {"hub_id": "h1", "session_id": "s1", "device_id": "d1"}
TERMINAL_MACHINE_ONLINE = {"hub_id": "h1", "device_id": "d1", "is_online": True}
TERMINAL_MACHINE_OFFLINE = {"hub_id": "h1", "device_id": "d1", "is_online": False}
ENDED_WORDS = "Ended"
DISABLED_WORDS = "The hub has switched this client off, and this terminal has ended."
UNKNOWN_WORDS = "The hub has no record of this client, and this terminal has ended."
UNKNOWN_RUNNING_WORDS = (
    "The hub has no record of this client; this terminal still runs on its machine."
)
DETACHED_WORDS = "Detached; waiting for the hub"
DETACHED_ENDED_WORDS = "Detached, and this terminal has ended."


@pytest.mark.parametrize(
    "row, words",
    [(TERMINAL_HUB_DISABLED, DISABLED_WORDS), (TERMINAL_HUB_UNKNOWN, UNKNOWN_WORDS)],
)
def test_a_plain_tab_ends_with_the_hubs_refusal_whichever_comes_first(row, words):
    stream_first = run_terminal_end(
        False, ["lose", {"hubs": [row]}, {"hubs": [TERMINAL_HUB_CONNECTED]}]
    )
    assert stream_first[0]["state"] == "ended"
    assert stream_first[0]["note"] == DETACHED_ENDED_WORDS
    assert stream_first[1]["state"] == "ended"
    assert stream_first[1]["note"] == words
    assert stream_first[1]["isDropped"] is False
    assert stream_first[1]["isDropEnded"] is False
    assert stream_first[2]["note"] == words
    assert stream_first[2]["written"] == [DETACHED_ENDED_WORDS, words]

    row_first = run_terminal_end(
        False, [{"hubs": [row]}, "lose", {"hubs": [TERMINAL_HUB_CONNECTED]}]
    )
    assert row_first[1]["state"] == "ended"
    assert row_first[1]["note"] == words
    assert row_first[2]["note"] == words
    assert row_first[2]["written"] == [words]


def test_a_plain_tab_ends_at_once_when_its_channel_drops():
    seen = run_terminal_end(
        False,
        [
            "lose",
            {"hubs": [TERMINAL_HUB_SILENT]},
            {"hubs": [TERMINAL_HUB_CONNECTED]},
        ],
    )
    assert [step["state"] for step in seen] == ["ended", "ended", "ended"]
    assert [step["note"] for step in seen] == [DETACHED_ENDED_WORDS] * 3
    assert seen[0]["isDropped"] is False
    assert seen[2]["written"] == [DETACHED_ENDED_WORDS]


def test_a_kept_tabs_dropped_channel_waits_and_attaches_again_when_the_hub_lists_it():
    seen = run_terminal_end(
        True,
        [
            "lose",
            {"hubs": [TERMINAL_HUB_SILENT]},
            {"hubs": [TERMINAL_HUB_CONNECTED], "sessions": [TERMINAL_SESSION]},
        ],
    )
    assert [step["note"] for step in seen[:2]] == [DETACHED_WORDS, DETACHED_WORDS]
    assert seen[1]["isDropped"] is True
    assert seen[2]["state"] == "reattached"


def test_a_kept_tab_ends_saying_its_shell_runs_when_the_hub_forgets_this_client():
    stream_first = run_terminal_end(True, ["lose", {"hubs": [TERMINAL_HUB_UNKNOWN]}])
    assert stream_first[0]["state"] == "idle"
    assert stream_first[0]["note"] == DETACHED_WORDS
    assert stream_first[1]["state"] == "ended"
    assert stream_first[1]["note"] == UNKNOWN_RUNNING_WORDS
    assert stream_first[1]["isDropped"] is False
    assert stream_first[1]["written"] == [DETACHED_WORDS, UNKNOWN_RUNNING_WORDS]

    row_first = run_terminal_end(True, [{"hubs": [TERMINAL_HUB_UNKNOWN]}, "lose"])
    assert row_first[0]["state"] == "open"
    assert row_first[1]["state"] == "ended"
    assert row_first[1]["note"] == UNKNOWN_RUNNING_WORDS
    assert row_first[1]["written"] == [UNKNOWN_RUNNING_WORDS]


def test_a_kept_tab_waits_while_its_hub_has_this_client_switched_off():
    back = {"hubs": [TERMINAL_HUB_CONNECTED], "sessions": [TERMINAL_SESSION]}
    disabled = {"hubs": [TERMINAL_HUB_DISABLED]}
    stream_first = run_terminal_end(True, ["lose", disabled, disabled, back])
    for step in stream_first[:3]:
        assert step["state"] == "idle"
        assert step["note"] == DETACHED_WORDS
        assert step["isDropped"] is True
    assert stream_first[3]["state"] == "reattached"

    row_first = run_terminal_end(True, [disabled, "lose", disabled, back])
    assert row_first[0]["state"] == "open"
    assert row_first[2]["state"] == "idle"
    assert row_first[2]["note"] == DETACHED_WORDS
    assert row_first[3]["state"] == "reattached"


def test_a_kept_tab_waits_while_its_machine_is_offline():
    offline = {
        "hubs": [TERMINAL_HUB_CONNECTED],
        "machines": [TERMINAL_MACHINE_OFFLINE],
    }
    back = {
        "hubs": [TERMINAL_HUB_CONNECTED],
        "machines": [TERMINAL_MACHINE_ONLINE],
        "sessions": [TERMINAL_SESSION],
    }
    seen = run_terminal_end(True, ["lose", offline, offline, back])
    for step in seen[:3]:
        assert step["state"] == "idle"
        assert step["note"] == DETACHED_WORDS
        assert step["isDropped"] is True
    assert seen[3]["state"] == "reattached"
    assert seen[3]["written"] == [DETACHED_WORDS]


def test_a_kept_tab_whose_session_ended_while_its_machine_was_offline_ends_once_back():
    offline = {
        "hubs": [TERMINAL_HUB_CONNECTED],
        "machines": [TERMINAL_MACHINE_OFFLINE],
    }
    back = {"hubs": [TERMINAL_HUB_CONNECTED], "machines": [TERMINAL_MACHINE_ONLINE]}
    seen = run_terminal_end(True, ["lose", offline, back])
    assert seen[1]["state"] == "idle"
    assert seen[1]["isDropped"] is True
    assert seen[2]["state"] == "ended"
    assert seen[2]["note"] == ENDED_WORDS
    assert seen[2]["isDropped"] is False


def test_a_listed_tab_is_not_ended_while_its_machine_is_offline():
    offline = {
        "hubs": [TERMINAL_HUB_CONNECTED],
        "machines": [TERMINAL_MACHINE_OFFLINE],
    }
    back = {"hubs": [TERMINAL_HUB_CONNECTED], "machines": [TERMINAL_MACHINE_ONLINE]}
    seen = run_terminal_end(True, [offline, back])
    assert seen[0]["state"] == "open"
    assert seen[1]["state"] == "ended"
    assert seen[1]["note"] == ENDED_WORDS


def test_a_dropped_tab_attaches_again_by_session_id_when_its_hub_lists_it():
    merge = body_of("mergeSessions")
    dropped = merge[merge.index("if (tab.isDropped) {") :]
    dropped = dropped[: dropped.index("      continue;\n    }")]
    assert "if (stateSerial <= tab.droppedAt) continue;" in dropped
    assert dropped.index("isListedNow") < dropped.index("reattachShell(tab);")
    assert "endTab(tab, t('ui.terminal_ended'));" in dropped
    assert "if (state !== lastState) stateSerial += 1;" in body_of("draw")
    reattach = body_of("reattachShell")
    assert "tab.isReplaying = true;" in reattach
    assert "attachShell(tab)" in reattach


def run_terminal_reattach(reply: dict, pieces: list) -> list:
    """The page's own reattachShell, startShell and takeShellPiece, run in node
    on a kept tab of hub h1 whose terminal shows ``before``: the attach's open
    returns ``reply``, then each piece reaches the tab. Returns, after the
    reattach, after the open and after each piece, the tab's state and what
    its terminal was given, ``reset`` for a reset."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    functions = (
        "fill",
        "hubEndWord",
        "reattachShell",
        "attachShell",
        "startShell",
        "takeShellPiece",
        "endShell",
        "loseShell",
        "endLostShell",
        "endTab",
    )
    script = "\n".join(
        [
            "const CATALOG = " + json.dumps(EN_WORDS) + ";",
            "const t = (key, params) => fill(CATALOG[key] || key, params);",
            "const stateSerial = 1;",
            "const lastState = {hubs: [], terminals: {machines: [], sessions: []}};",
            "const earlyOutput = {};",
            "const given = ['before'];",
            "const tab = {key: 'shell1', hub_id: 'h1', device_id: 'd1',",
            "  session_id: 's1', terminal_id: '', state: 'idle', note: '',",
            "  isRefused: false, isListed: true, isKept: true, isDropped: false,",
            "  droppedAt: 0, isDropEnded: false, isClearing: false,",
            "  isReplaying: false, account: '', term: {cols: 80, rows: 24,",
            "    reset: () => given.push('reset'),",
            "    write: (data) => given.push(Buffer.from(data).toString().trim())}};",
            "const shellTabs = [tab];",
            "const redraw = () => {};",
            "const fitShell = () => {};",
            "const isGuarded = () => true;",
            "const dropShell = () => {};",
            "const showClearing = () => {};",
            "const wordCode = (code) => code;",
            "const base64Bytes = (encoded) => Buffer.from(encoded, 'base64');",
            "const later = [];",
            "const window = {setTimeout: (run) => later.push(run)};",
            "const api = () => Promise.resolve(" + json.dumps(reply) + ");",
            *[body_of(name) for name in functions],
            "const pieces = " + json.dumps(pieces) + ";",
            "const seen = [];",
            "const look = () => seen.push({state: tab.state, given: given.slice()});",
            "(async () => {",
            "  reattachShell(tab);",
            "  look();",
            "  for (const run of later.splice(0)) run();",
            "  await new Promise((done) => setImmediate(done));",
            "  look();",
            "  for (const piece of pieces) {",
            "    takeShellPiece(piece);",
            "    look();",
            "  }",
            "  console.log(JSON.stringify(seen));",
            "})();",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


TERMINAL_OPENED = {"terminal_id": "x2", "session_id": "s1"}


def test_a_reattached_tab_keeps_its_output_until_the_replays_first_bytes():
    replay = [
        {"id": "x2", "data": "YWdhaW4="},
        {"id": "x2", "data": "IGFuZCBvbg=="},
    ]
    seen = run_terminal_reattach(TERMINAL_OPENED, replay)
    assert seen[0]["given"] == ["before"]
    assert seen[1]["state"] == "open"
    assert seen[1]["given"] == ["before"]
    assert seen[2]["given"] == ["before", "reset", "again"]
    assert seen[3]["given"] == ["before", "reset", "again", "and on"]


def test_a_reattach_to_a_session_the_machine_ended_keeps_the_output():
    gone = [{"id": "x2", "end": {"code": "session_unknown", "params": {}}}]
    seen = run_terminal_reattach(TERMINAL_OPENED, gone)
    assert seen[2]["state"] == "ended"
    assert seen[2]["given"] == ["before"]


def test_a_refused_reattach_keeps_the_output():
    seen = run_terminal_reattach({"code": "session_unknown", "params": {}}, [])
    assert seen[1]["state"] == "closed"
    assert seen[1]["given"] == ["before", "session_unknown"]


def test_a_dropped_tab_never_attaches_while_its_hub_is_away():
    assert "if (tab.state !== 'idle' || tab.isDropped) return;" in body_of(
        "attachShell"
    )
    assert "if (tab.isDropped) return 'wait';" in body_of("shellTone")
    assert ": tab.isDropped ? tab.note" in body_of("statusLine")


def test_a_session_the_machine_no_longer_keeps_reads_ended():
    piece = body_of("takeShellPiece")
    gone = piece[piece.index("if (end.code === 'session_unknown') {") :]
    assert gone.index("endTab(tab, t('ui.terminal_ended'));") < gone.index("return;")


def test_the_active_tab_is_marked_with_the_accent_on_the_elevated_surface():
    assert "tab.key === activeShell ? 'term_tab on' : 'term_tab'" in body_of(
        "shellTabButton"
    )
    rule = PAGE_CSS[PAGE_CSS.index(".term_tab.on {") :]
    rule = rule[: rule.index("}")]
    assert "border-color: var(--color-accent);" in rule
    assert "background: var(--color-elevated);" in rule
    plain = PAGE_CSS[PAGE_CSS.index(".term_tab {") :]
    assert "border: 1px solid var(--color-border);" in plain[: plain.index("}")]
    assert PAGE_CSS.count("--color-elevated: #") == 2


def test_a_tab_shows_its_badges():
    tab = body_of("shellTabButton")
    assert (
        "if (flags.is_persistent) label.appendChild(badge(t('ui.badge.kept')));" in tab
    )
    assert "if (flags.is_shared) label.appendChild(badge(t('ui.badge.shared')));" in tab
    assert "if ((flags.attached_count || 0) > 1)" in tab


def test_the_two_switches_act_only_for_the_owner_of_an_open_tab():
    status = body_of("statusLine")
    assert "const isEnabled = isOpen && flags.is_owned;" in status
    assert "t('ui.reason.not_owned', { owner: flags.owner_name || flags.owner })" in (
        status
    )
    assert (
        "t('ui.terminal_persistent')" in status and "t('ui.terminal_shared')" in status
    )
    persist = body_of("askPersist")
    assert (
        "terminal_id: tab.terminal_id, is_persistent: isPersistent, is_shared: isShared,"
        in (persist)
    )


def test_a_switch_that_cannot_act_draws_no_accent():
    assert "button.switch:disabled { opacity: 1; color: var(--color-text-muted); }" in (
        PAGE_CSS
    )
    disabled_track = PAGE_CSS.split("button.switch:disabled .switch_track {")[1]
    assert disabled_track.split("}")[0].count("var(--color-text-faint)") == 1
    disabled_thumb = PAGE_CSS.split("button.switch:disabled .switch_thumb {")[1]
    assert "var(--color-text-faint)" in disabled_thumb.split("}")[0]
    assert PAGE_CSS.index("button.switch:disabled .switch_thumb") > PAGE_CSS.index(
        "button.switch.on .switch_thumb"
    )
    assert "button.switch:disabled .switch_thumb { background" in PAGE_CSS
    assert "transform" not in disabled_thumb.split("}")[0]


def test_a_plain_session_closes_and_a_kept_or_shared_one_arms():
    guarded = body_of("isGuarded")
    assert "(flags.is_persistent || flags.is_shared)" in guarded
    close = body_of("pressClose")
    assert "if (!isGuarded(tab)) { closeShell(tab); return; }" in close
    assert (
        "api('/api/terminal/stop', { hub_id: tab.hub_id, session_id: tab.session_id })"
        in (close)
    )


def test_new_terminal_stands_in_the_machines_card_alone():
    assert "newShellButton(picked)" in body_of("machineStrip")
    assert "newShellButton" not in body_of("shellPanel")
    assert PAGE_JS.count("newShellButton(") == 2


def test_a_middle_click_closes_a_tab_and_a_double_click_opens_one():
    assert "if (event.button !== 1) return;" in body_of("shellTabButton")
    assert "head.ondblclick = (event) => {" in body_of("shellHead")


def test_the_right_click_opens_the_menu_at_the_pointer():
    assert "openTerminalMenu(tab, event.clientX, event.clientY);" in body_of(
        "wireShell"
    )
    menu = body_of("openTerminalMenu")
    for key in ("ui.menu.copy", "ui.menu.paste", "ui.menu.select_all", "ui.menu.clear"):
        assert f"t('{key}')" in menu
    assert "!tab.term.hasSelection()" in menu
    assert "if (event.key === 'Escape') closeTerminalMenu();" in PAGE_JS


def test_the_copy_and_paste_chords_follow_each_system():
    chord = body_of("terminalChord")
    assert (
        "(event.ctrlKey && event.shiftKey && key === 'c') || (isCommand && key === 'c')"
        in (chord)
    )
    assert (
        "(event.ctrlKey && event.shiftKey && key === 'v') || (isCommand && key === 'v')"
        in (chord)
    )
    assert "const isCommand = isMac() && event.metaKey && !event.ctrlKey;" in chord
    assert "api('/api/clipboard', { text: text })" in body_of("copySelection")
    assert "api('/api/clipboard').then(" in body_of("pasteClipboard")
    assert "if (event.button !== 1 || !isLinux()) return;" in body_of("wireShell")


def test_shift_page_keys_page_and_ctrl_plus_minus_keep_the_font_size():
    chord = body_of("terminalChord")
    assert "key === 'pageup') return 'page_up';" in chord
    assert "key === 'pagedown') return 'page_down';" in chord
    run = body_of("runTerminalChord")
    assert "tab.term.scrollPages(-1)" in run
    assert "send('/api/terminal/font', { size: terminalFontSize() + 1 })" in run


def test_the_terminal_draws_in_meslolgs_nf_loaded_through_the_resident():
    assert "const TERMINAL_FONT_FAMILY = 'MesloLGS NF';" in PAGE_JS
    assert "const TERMINAL_FONT = '\"' + TERMINAL_FONT_FAMILY + '\", ui-monospace" in (
        PAGE_JS
    )
    assert "loadTerminalFont();" in body_of("newTab")
    assert "api('/api/font?name=' + name + '&offset=' + offset)" in body_of("fontBytes")


def test_no_session_taken_handling_is_left():
    assert "session_taken" not in PAGE_JS
    assert "code.session_taken" not in EN_WORDS
    assert EN_WORDS["code.session_not_owned"]


# --- the settings page ---


# The words of client.md's table of round results: English, Chinese.
PATH_RESULT_WORDS = {
    "closed": ("Handshake completed", "握手完成"),
    "no_answer": ("No answer in 10 s", "10 秒没有回应"),
    "refused": ("Refused", "拒绝连接"),
    "switched_off": ("Switched off in Configure", "已在配置里关闭"),
}


def test_every_round_result_has_the_words_of_client_md():
    listed = PAGE_JS.split("const PATH_RESULTS = [")[1].split("];")[0]
    assert re.findall(r"'([a-z_]+)'", listed) == ["won"] + list(PATH_RESULT_WORDS)
    for result, (english, chinese) in PATH_RESULT_WORDS.items():
        assert EN_WORDS["ui.path_result." + result] == english
        assert CATALOGS["zh-CN"]["ui.path_result." + result] == chinese
    won = [
        (
            CATALOGS[language]["ui.path_result.won"],
            CATALOGS[language]["ui.path_result.won_tag"],
        )
        for language in ("en", "zh-CN")
    ]
    assert won == [("Handshake completed", "won"), ("握手完成", "胜出")]
    assert (
        "if (result === 'won') mark.appendChild(badge(t('ui.path_result.won_tag')));"
        in (body_of("resultMark"))
    )


def run_grades(cases: list) -> list:
    """The page's own grade and worseFit, run in node on [value, bounds name,
    is higher better] cases and on pairs of fits, returning each answer."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    constants = "\n".join(
        f"const {name} = " + PAGE_JS.split(f"const {name} = ")[1].split(";\n")[0] + ";"
        for name in (
            "FIT_TERMINAL_P95_MS",
            "FIT_WEB_P95_MS",
            "FIT_WEB_DOWN_MBPS",
            "FIT_DESKTOP_DOWN_MBPS",
            "FIT_DESKTOP_LOADED_MS",
            "FIT_FILES_DOWN_MBPS",
            "FIT_GRADES",
        )
    )
    script = "\n".join(
        [
            constants,
            body_of("grade"),
            body_of("worseFit"),
            "const cases = " + json.dumps(cases) + ";",
            "console.log(JSON.stringify(cases.map((each) => each.length === 3",
            "  ? grade(each[0], eval(each[1]), each[2]) : worseFit(each[0], each[1]))));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_each_use_is_graded_by_the_bounds_of_client_md():
    cases = [
        [100, "FIT_TERMINAL_P95_MS", False],
        [101, "FIT_TERMINAL_P95_MS", False],
        [250, "FIT_TERMINAL_P95_MS", False],
        [251, "FIT_TERMINAL_P95_MS", False],
        [80, "FIT_WEB_P95_MS", False],
        [200, "FIT_WEB_P95_MS", False],
        [10, "FIT_WEB_DOWN_MBPS", True],
        [3, "FIT_WEB_DOWN_MBPS", True],
        [2.9, "FIT_WEB_DOWN_MBPS", True],
        [20, "FIT_DESKTOP_DOWN_MBPS", True],
        [8, "FIT_DESKTOP_DOWN_MBPS", True],
        [120, "FIT_DESKTOP_LOADED_MS", False],
        [300, "FIT_DESKTOP_LOADED_MS", False],
        [50, "FIT_FILES_DOWN_MBPS", True],
        [10, "FIT_FILES_DOWN_MBPS", True],
        [9, "FIT_FILES_DOWN_MBPS", True],
        [None, "FIT_FILES_DOWN_MBPS", True],
        [["good", "a"], ["usable", "b"]],
        [["poor", "a"], ["usable", "b"]],
        [["usable", "a"], ["usable", "b"]],
    ]

    assert run_grades(cases) == [
        "good",
        "usable",
        "usable",
        "poor",
        "good",
        "usable",
        "good",
        "usable",
        "poor",
        "good",
        "usable",
        "good",
        "usable",
        "good",
        "usable",
        "poor",
        "poor",
        ["usable", "b"],
        ["poor", "a"],
        ["usable", "b"],
    ]


def test_the_test_offers_1_10_or_100_mb_per_path_and_10_at_first():
    assert "const TEST_TRAFFIC_MB = [1, 10, 100];" in PAGE_JS
    assert "const TEST_TRAFFIC_DEFAULT_MB = 10;" in PAGE_JS


def test_the_loaded_round_trips_sit_on_the_paths_one_line_each_dot_ringed():
    loaded = body_of("loadedChart")
    assert loaded.count("{ kind: 'dot', at: loaded.") == 3
    assert "dy" not in loaded and "marginTop" not in body_of("plotChart")
    dot = PAGE_CSS.split(".plot_dot {")[1].split("}")[0]
    assert "border: 2px solid var(--color-surface);" in dot


def test_the_summary_table_carries_the_loss_of_each_direction_in_percent():
    table = body_of("summaryTable")
    for column in (
        "[t('ui.test.col_down_loss'), 'num', '%']",
        "[t('ui.test.col_up_loss'), 'num', '%']",
        "[fmtNumber(path.down_loss_pct), 'num'], [fmtNumber(path.up_loss_pct), 'num'],",
    ):
        assert column in table, column
    assert [
        (
            CATALOGS[language]["ui.test.col_down_loss"],
            CATALOGS[language]["ui.test.col_up_loss"],
        )
        for language in ("en", "zh-CN")
    ] == [("Down loss", "Up loss"), ("下行丢包", "上行丢包")]
    assert "loss" not in body_of("fitTable")


def run_round_trip_figures(cases: list) -> list:
    """The page's own rttFigure, rttText, isAllTimedOut and grade, run in node
    on [function, argument...] cases, returning each answer."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    script = "\n".join(
        [
            "const EMPTY_VALUE = '-';",
            body_of("fmtNumber"),
            body_of("msText"),
            body_of("unitText"),
            body_of("rttFigure"),
            body_of("rttText"),
            body_of("isAllTimedOut"),
            body_of("grade"),
            "const cases = " + json.dumps(cases) + ";",
            "console.log(JSON.stringify(cases.map(([name, ...args]) =>",
            "  ({rttFigure, rttText, isAllTimedOut, grade})[name](...args))));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_a_round_trip_past_the_timeout_reads_beyond_it_and_grades_poor():
    assert run_round_trip_figures(
        [
            ["rttFigure", None, 3000],
            ["rttFigure", 340, 3000],
            ["rttText", None, 3000],
            ["rttText", 2.6, 3000],
            ["isAllTimedOut", {"timeout_pct": 100}],
            ["isAllTimedOut", {"timeout_pct": 3}],
            ["grade", None, [100, 250], False],
        ]
    ) == ["> 3000", "340", "> 3000 ms", "2.6 ms", True, False, "poor"]


def test_a_path_whose_round_trips_all_timed_out_says_so_and_leaves_the_charts():
    table = body_of("summaryTable")
    assert (
        "[fmtNumber(path.handshake_ms), 'num'], [t('ui.test.all_timed_out'), '']]);"
        in (table)
    )
    assert "line.lastChild.colSpan = 11;" in table
    assert "line.lastChild.colSpan = 12;" in table
    assert "&& !isAllTimedOut(path));" in body_of("testResults")
    assert (
        EN_WORDS["ui.test.all_timed_out"],
        CATALOGS["zh-CN"]["ui.test.all_timed_out"],
    ) == (
        "All timed out",
        "全部超时",
    )
    assert "const limit = test.round_trip_timeout_ms;" in table


def test_a_chart_draws_a_figure_past_the_timeout_at_its_right_edge():
    plot = body_of("plotChart")
    assert "if (isBeyond) values.push(limit);" in plot
    assert "const place = (value) => (value === null ? 100 : scale.at(value));" in plot
    assert "track.appendChild(beyondMark(mark.color));" in plot
    beyond = PAGE_CSS.split(".plot_beyond {")[1].split("}")[0]
    assert "right: 0;" in beyond
    hollow = PAGE_CSS.split(".plot_beyond::before {")[1].split("}")[0]
    assert "border: 2px solid currentColor;" in hollow
    assert "background: var(--color-surface);" in hollow
    assert "border-left: 5px solid currentColor;" in (
        PAGE_CSS.split(".plot_beyond::after {")[1].split("}")[0]
    )
    for chart in ("spreadChart", "loadedChart"):
        assert "rttText(" in body_of(chart) and "msText(" not in body_of(chart)


def run_usage_rows(usage: dict, view: str) -> list:
    """The page's own usageRows, run in node with the English catalog."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    constants = "\n".join(
        f"const {name} = " + PAGE_JS.split(f"const {name} = ")[1].split(";\n")[0] + ";"
        for name in ("USAGE_FEATURES", "PATH_ORDER")
    )
    script = "\n".join(
        [
            "const CATALOG = " + json.dumps(EN_WORDS) + ";",
            "const t = (key) => CATALOG[key] || key;",
            "const pathWord = (path) => t('ui.through.' + path);",
            constants,
            body_of("usageRows"),
            "console.log(JSON.stringify(usageRows("
            + json.dumps(usage)
            + ", "
            + json.dumps(view)
            + ")));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_todays_usage_is_three_tabs_by_feature_first():
    assert "const USAGE_VIEWS = ['feature', 'app', 'path'];" in PAGE_JS
    assert "usageView = USAGE_VIEWS[0];" in body_of("detailsButton")
    card = body_of("usageCard")
    assert (
        "viewTabs(USAGE_VIEWS.map((view) => [view, t('ui.details.by_' + view)]),"
        in card
    )
    assert "barChart(usageRows(usage, usageView), usageView === 'app')" in card
    assert [
        (CATALOGS[language]["ui.details.by_" + view])
        for language in ("en", "zh-CN")
        for view in ("feature", "app", "path")
    ] == ["By feature", "By app", "By path", "按功能", "按应用", "按通路"]
    usage = {
        "features": {"apps": 5},
        "apps": [{"name": "Gitea", "machine": "mini", "bytes": 5}],
        "paths": {"lan": 4, "direct": 0, "sakurafrp": 1},
    }
    assert run_usage_rows(usage, "app") == [{"label": "Gitea · mini", "value": 5}]
    nameless = dict(usage, apps=[{"name": "Wiki", "machine": "", "bytes": 3}])
    assert run_usage_rows(nameless, "app") == [{"label": "Wiki", "value": 3}]
    assert run_usage_rows(usage, "path") == [
        {"label": "LAN", "value": 4},
        {"label": "SakuraFrp", "value": 1},
    ]
    assert [row["label"] for row in run_usage_rows(usage, "feature")][0] == (
        EN_WORDS["ui.feature.apps"]
    )


def test_the_tabs_are_the_panels_ai_tools_tabs_under_plain_names():
    tabs = body_of("viewTabs")
    assert "bar.className = 'view_tabs';" in tabs
    assert "tab.className = key === chosen ? 'view_tab on' : 'view_tab';" in tabs
    assert "tab.setAttribute('aria-selected', String(key === chosen));" in tabs
    chosen = PAGE_CSS.split("button.view_tab.on {")[1].split("}")[0]
    assert "border-bottom-color: var(--color-accent);" in chosen
    assert "border-bottom: 1px solid var(--color-border);" in (
        PAGE_CSS.split(".view_tabs {")[1].split("}")[0]
    )
    long_list = PAGE_CSS.split(".bars.long_list {")[1].split("}")[0]
    assert (
        "max-height: calc(8 * 32px);" in long_list and "overflow-y: auto;" in long_list
    )


def test_the_hub_and_share_dialogs_wear_the_ai_dialogs_title_and_buttons():
    for name, subject in (
        ("openHubConfigDialog", "hubName(hub)"),
        ("openFileDialog", "fileTitle(entry)"),
    ):
        dialog = body_of(name)
        assert (
            f"modal.appendChild(dialogTitle(t('ui.configure'), {subject}));" in dialog
        )
        assert "panel_title" not in dialog
        assert dialog.index("actions.appendChild(cancel);") < dialog.index(
            "actions.appendChild(save);"
        )
    assert "ai_dialog_title" not in PAGE_JS and "ai_dialog_title" not in PAGE_CSS
    ports = body_of("openAppPortDialog")
    assert "modal.appendChild(dialogTitle(t('ui.app.port_dialog_title'" in ports
    assert ports.index("actions.appendChild(cancel);") < ports.index(
        "actions.appendChild(save);"
    )
    assert "modal.classList.toggle('dirty', isDirty);" in ports
    assert PAGE_JS.count("heading.className = 'panel_title';") == 2
    assert "heading.className = 'panel_title';" in body_of("panelCard")
    assert "heading.className = 'panel_title';" in body_of("dialogTitle")
    assert "dialog_title" not in PAGE_CSS


def test_a_dialog_never_scrolls_as_a_whole_and_its_long_part_does():
    modal = PAGE_CSS.split(".modal { ")[1].split("}")[0]
    assert "max-height: calc(100vh - 40px);" in modal and "overflow: hidden;" in modal
    body = PAGE_CSS.split(".modal > .modal_body {")[1].split("}")[0]
    assert "overflow-y: auto;" in body and "min-height: 0;" in body
    assert ".modal > * { flex: none; }" in PAGE_CSS
    for name in ("openHubConfigDialog", "openFileDialog", "openAppPortDialog"):
        assert "const body = modalBody(modal);" in body_of(name), name
    fit = body_of("fitAiRows")
    assert (
        "last.getBoundingClientRect().bottom - list.getBoundingClientRect().top" in fit
    )
    assert "const AI_TOOLS_ROWS_SHOWN = 8;" in PAGE_JS


def test_details_is_reached_from_hubs_and_its_back_arrow_returns_there():
    assert "return openTab === HUB_PAGE ? 'hubs' : '';" in body_of("backPage")
    back = body_of("drawBack")
    assert "back.hidden = !target;" in back
    assert "label.textContent = tabTitle(target);" in back
    assert "back.onclick = () => { openTab = target; redraw(); };" in back
    assert 'id="back"' in PAGE_HTML
    details = body_of("detailsButton")
    assert "detailHub = hubKey(hub);" in details and "openTab = HUB_PAGE;" in details
    assert "if (tab === HUB_PAGE) return hubName(detailHubOf(lastState) || {});" in (
        body_of("tabTitle")
    )


def test_update_is_its_own_card_under_about_and_checks_before_it_updates():
    settings = body_of("drawSettings")
    cards = [
        settings.index(line)
        for line in (
            "page.appendChild(aboutSection(state));",
            "page.appendChild(updateCard(state));",
            "page.appendChild(card);",
        )
    ]
    assert cards == sorted(cards)
    assert "card.appendChild(cardHeader(t('ui.settings_title')));" in settings
    update = body_of("updateCard")
    assert "card.appendChild(cardHeader(t('ui.update.title')));" in update
    assert update.index("if (update.version) {") < update.index(
        "send('/api/client/check', {})"
    )
    assert "button.onclick = () => send('/api/client/update', {});" in update
    assert "send('/api/client/update/stop', {})" in update
    assert update.index("if (update.download) {") < update.index(
        "if (update.version) {"
    )
    assert "button.appendChild(icon('refresh', 14));" in update
    assert [
        (EN_WORDS[key], CATALOGS["zh-CN"][key])
        for key in ("ui.update.title", "ui.update.check", "ui.settings_title")
    ] == [("Update", "更新"), ("Check for updates", "检查更新"), ("Settings", "设置")]


def test_the_settings_card_carries_the_language_and_the_theme_alone():
    settings = body_of("drawSettings")
    assert settings.index("t('ui.language')") < settings.index("t('ui.theme')")
    assert (
        "send('/api/settings/set', { language: draft.language, theme: draft.theme });"
        in settings
    )
    assert "ssh_include" not in settings
    assert "save.disabled = !isDirty;" in settings
    assert "/api/language" not in PAGE_JS and "/api/theme'" not in PAGE_JS
    assert settings.index("page.appendChild(aboutSection(state));") < settings.index(
        "page.appendChild(card);"
    )


def test_the_ssh_page_stands_above_settings_with_the_jump_hosts_then_the_machines():
    tabs = body_of("drawTabs")
    assert tabs.index("rule.className = 'tab_rule';") < tabs.index(
        "nav.appendChild(tabButton('ssh'));"
    )
    assert tabs.index("nav.appendChild(tabButton('ssh'));") < tabs.index(
        "nav.appendChild(tabButton('settings'));"
    )
    page = body_of("drawSsh")
    assert page.index("jumpHostsCard(state)") < page.index("sshMachinesCard(state)")
    machines = body_of("sshMachinesCard")
    assert "send('/api/settings/set', { is_ssh_include_enabled: !isOn })" in machines
    assert "t('ui.settings.ssh_include_hint')" in machines
    jumps = body_of("jumpHostsCard")
    assert "card.appendChild(cardHeader(t('ui.ssh.jump_hosts'), add));" in jumps
    assert "emptyRow" not in jumps
    row = body_of("jumpRow")
    assert "edit.className = 'bordered';" in row
    assert "actions: [edit, remove]," in row
    assert "armedButton('jump:' + jump.name" in row
    dialog = body_of("openJumpDialog")
    fields = [
        dialog.index(f"['{name}'")
        for name in ("name", "host", "port", "via", "account", "key_file")
    ]
    assert fields == sorted(fields)
    filled = dialog.split("function isFilled()")[1].split("\n  }")[0]
    assert "account" not in filled and "key_file" not in filled
    assert dialog.index("actions.appendChild(cancel);") < dialog.index(
        "actions.appendChild(save);"
    )
    assert "save.disabled = !!wrong || !isFilled() || !isDirty;" in dialog
    assert "modal.classList.toggle('dirty', isDirty);" in dialog
    assert [
        (EN_WORDS[key], CATALOGS["zh-CN"][key])
        for key in ("ui.panel_ssh", "ui.ssh.jump_hosts")
    ] == [("SSH", "SSH"), ("Jump hosts", "跳转主机")]


def test_the_port_forwards_card_stands_between_the_jump_hosts_and_the_machines():
    page = body_of("drawSsh")
    assert (
        page.index("jumpHostsCard(state)")
        < page.index("forwardsCard(state)")
        < page.index("sshMachinesCard(state)")
    )
    card = body_of("forwardsCard")
    assert "card.appendChild(cardHeader(t('ui.ssh.forwards'), add));" in card
    assert "add.disabled = sshMachines(state).length === 0;" in card
    assert "emptyRow" not in card
    row = body_of("forwardRow")
    assert (
        "far: forwardFar(forward, way), local: LOOPBACK_SERVER + ':' + forward.local_port,"
        in row
    )
    assert "actions: [edit, toggle, remove]," in row
    assert "armedButton('forward:' + forward.name" in row
    assert "if (isOn) toggle.className = 'danger';" in row
    assert "toggle.disabled = !isOn && !!gone;" in row
    assert "reason: toggle.disabled ? t('ui.reason.forward_gone') : ''," in row
    dialog = body_of("openForwardDialog")
    fields = [
        dialog.index(f"['{name}'")
        for name in ("via", "target_host", "target_port", "local_port", "name")
    ]
    assert fields == sorted(fields)
    assert dialog.index("['name'") < dialog.index("t('ui.ssh.forward_autostart')")
    assert "target_host: draft.target_host.trim() || LOOPBACK_SERVER," in dialog
    far = body_of("forwardFar")
    assert "forward.target_host === LOOPBACK_SERVER && name" in far
    assert "isPortField(localPort)" in dialog
    assert "save.disabled = !!wrong || !isFilled() || !isDirty;" in dialog
    assert [
        (EN_WORDS[key], CATALOGS["zh-CN"][key])
        for key in (
            "ui.ssh.forwards",
            "ui.ssh.forward_autostart",
            "ui.ssh.forward_line",
        )
    ] == [
        ("Port forwards", "端口转发"),
        ("Start when the client starts", "随客户端启动"),
        ("{far} → this computer {local}", "{far} → 本机 {local}"),
    ]


def test_about_is_the_panels_card_of_two_groups_with_no_page_of_its_own():
    about = body_of("aboutSection")
    assert "card.appendChild(cardHeader(t('ui.about')));" in about
    header = body_of("cardHeader")
    assert "header.className = 'card_header';" in header
    assert "document.createElement('h2')" in header
    groups = [
        about.index(f"t('{key}')")
        for key in ("ui.about_this_machine", "ui.about_carried")
    ]
    assert groups == sorted(groups)
    assert "ui.about_sources" not in about
    for key in ("ui.about", "ui.about_machine", "ui.about_platform"):
        assert f"t('{key}')" in about
    assert "state.hostname" in about
    assert "platform.os + '/' + platform.arch" in about
    assert "state.carried_versions" in about
    group = body_of("aboutGroup")
    assert "heading.className = 'section_label';" in group
    assert "about_key" in group and "about_value" in group
    assert "api('/api/open_link', { url: url });" in body_of("aboutLink")


def test_the_monospace_stack_names_each_systems_own_font_before_the_generic_one():
    root = PAGE_CSS[PAGE_CSS.index("--font-mono:") :]
    stack = root[: root.index(";")]

    for font in ('"Cascadia Mono"', "Consolas", '"Courier New"', "Menlo"):
        assert stack.index(font) < stack.index(" monospace")
    assert "ui-monospace, monospace" not in PAGE_CSS


def test_about_carries_the_client_and_each_core_as_credits_rows_with_a_source_word():
    about = body_of("aboutSection")
    assert "['Neutrino Client ' + state.version, CLIENT_LICENCE," in about
    assert "[[source, CLIENT_SOURCE]]]" in about
    assert "version ? core.name + ' ' + version : core.name" in about
    assert "const source = t('ui.about_source_link');" in about
    assert "text.textContent = (value || '') + (links.length ? ' — ' : '');" in (
        body_of("aboutGroup")
    )
    assert "link.textContent = word;" in body_of("aboutLink")
    for language in CLIENT_LANGUAGES:
        assert CATALOGS[language]["ui.about_source_link"]
        assert CATALOGS[language]["ui.about_patch_link"]
    assert EN_WORDS["ui.about_source_link"] == "Source"
    assert EN_WORDS["ui.about_patch_link"] == "Patch"
    value_rule = PAGE_CSS[PAGE_CSS.index(".about_value {") :]
    assert "var(--font-mono)" in value_rule[: value_rule.index("}")]
    row_rule = PAGE_CSS[PAGE_CSS.index(".about_row {") :]
    assert "var(--color-border) 60%" in row_rule[: row_rule.index("}")]
    label_rule = PAGE_CSS[PAGE_CSS.index(".section_label {") :]
    assert "text-transform: uppercase" in label_rule[: label_rule.index("}")]
    assert "const CLIENT_LICENCE = 'MIT';" in PAGE_JS
    assert "const CLIENT_SOURCE = 'https://github.com/iffiX/neutrino';" in PAGE_JS
    assert "cnb.cool" not in PAGE_JS
    assert "const CARRIED = [" in PAGE_JS
    for name, licence in (
        ("NetBird", "BSD-3-Clause"),
        ("EasyTier", "LGPL-3.0"),
        ("RustDesk", "AGPL-3.0"),
        ("cc-switch", "MIT"),
    ):
        assert f"name: '{name}'" in PAGE_JS and f"licence: '{licence}'" in PAGE_JS
    assert "{ name: 'tun2socks', key: 'tun2socks', licence: 'MIT'," in PAGE_JS
    assert "os: 'windows' }" in PAGE_JS
    assert "CARRIED.filter((core) => !core.os || core.os === platform.os)" in (
        body_of("aboutSection")
    )
    carried = body_of("carriedSource")
    assert "core.repository + '/tree/' + fill(core.tag, { version: version })" in (
        carried
    )
    assert "carriedSource(core, version)" in body_of("aboutSection")
    assert "state.edition" not in PAGE_JS
    assert (
        "repository: 'https://github.com/EasyTier/EasyTier', tag: 'v{version}' }"
    ) in PAGE_JS
    assert "repository: 'https://github.com/rustdesk/rustdesk', tag: '{version}' }" in (
        PAGE_JS
    )
    assert "repository: CLIENT_SOURCE, tag: 'v{version}' }" in PAGE_JS
    assert "mainland: " not in PAGE_JS


def test_the_sidebar_carries_only_the_pages_and_no_foot():
    assert 'id="ident"' not in PAGE_HTML
    assert ".ident" not in PAGE_CSS
    assert "getElementById('ident')" not in PAGE_JS


def run_ai_row(*, is_managed: bool) -> dict:
    """The page's own drawAiEntry, run in node on a healthy entry of the exit
    hub with the chip on, returning the row it draws."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    signature = "function drawAiEntry(card, state, hub, entry)"
    script = "\n".join(
        [
            "const document = {createElement: () => ({appendChild: () => {}}),",
            "  createTextNode: () => ({})};",
            "const t = (key) => key;",
            "const ensureAiStaged = () => ({});",
            "const isAiSwitching = () => false;",
            "const isEntryFree = () => true;",
            "const isUnhealthy = () => false;",
            "const entryWork = () => '';",
            "const entryReason = () => 'other';",
            "const marker = () => '';",
            "const noteLine = (text) => text;",
            "const errorLine = (text) => text;",
            "const wordCode = (code) => code;",
            "const forwardedTo = () => ' -> 21001';",
            "let row = null;",
            "function entryRow(hub, entry, address, word, actions, reason, extras) {",
            "  row = {address, disabled: actions.map((a) => a.disabled), reason};",
            "  return row;",
            "}",
            signature + function_body(signature) + "\n}",
            "const state = {ai: {is_enabled: false, is_active: false,",
            "  is_managed: " + json.dumps(is_managed) + "}};",
            "drawAiEntry({appendChild: () => {}}, state, {is_exit: true},",
            "  {payload: {endpoint: 'http://hub:8080'}, job: ''});",
            "console.log(JSON.stringify(row));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_with_the_agent_installed_the_ai_row_shows_but_holds_still():
    row = run_ai_row(is_managed=True)

    assert row == {
        "address": "http://hub:8080 -> 21001",
        "disabled": [True, True],
        "reason": "ui.reason.ai_managed",
    }


def test_without_the_agent_the_ai_row_is_usable_again():
    row = run_ai_row(is_managed=False)

    assert row["disabled"] == [False, False]
    assert row["reason"] == ""


def test_the_managed_reason_is_one_text_with_its_code_in_both_languages():
    for words in CATALOGS.values():
        assert words["ui.reason.ai_managed"] == words["code.ai_tools_managed"]
    assert EN_WORDS["ui.reason.ai_managed"] == (
        "This is an agent's machine: set its AI tools on the hub's panel, "
        "in the account's form on its machine page."
    )
    assert CATALOGS["zh-CN"]["ui.reason.ai_managed"] == (
        "这是被控端所在的系统，请到中枢面板上它的系统页，在账户的表单里设置它的 AI 工具。"
    )


# The keys whose Chinese keeps 电脑, by the computer each names.
KEYS_KEEPING_COMPUTER_WORD = {
    "code.client_held": "the computer the client runs on",
    "code.mount_not_authorized": "the computer the client runs on",
    "code.mount_tooling_missing": "the computer the client runs on",
    "code.crashed": "the computer the client runs on",
    "code.unsupported_platform": "the computer the client runs on",
    "code.update_pkexec_missing": "the computer the client runs on",
}


def test_chinese_words_name_a_computer_joined_to_the_hub_only_as_a_system():
    """Chinese writes 系统 and never 机器, 设备 or 电脑 (ui_text.md, "Names that are
    fixed"). A kept key names the computer the client runs on."""
    held = [
        key
        for key, words in CATALOGS["zh-CN"].items()
        if "机器" in words
        or "设备" in words
        or ("电脑" in words and key not in KEYS_KEEPING_COMPUTER_WORD)
    ]

    assert held == []


def test_chinese_words_name_the_client_s_own_computer_a_computer():
    """The computer a client runs on is 电脑 in its words about it (ui_text.md,
    "Names that are fixed")."""
    words = CATALOGS["zh-CN"]

    assert [
        key
        for key in KEYS_KEEPING_COMPUTER_WORD
        if "这台电脑" not in words[key] or "系统" in words[key]
    ] == []


def page_constant(name: str) -> str:
    """One top-level constant of the page's script, as written there."""
    body = PAGE_JS.split(f"const {name} = {{")[1].split("\n};")[0]
    return f"const {name} = {{{body}\n}};"


def provider_lines(entries: list, language: str = "en") -> list:
    """The page's own providerLine, run in node for each entry of hub nmxhub."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    words = {
        key: CATALOGS[language][key]
        for key in (
            "ui.provided_by",
            "ui.module_ai_gateway",
            "ui.module_title.samba",
            "ui.module_title.siyuan",
            "ui.module_title.remote_desktop",
        )
    }
    script = "\n".join(
        [
            "const WORDS = " + json.dumps(words) + ";",
            "const t = (key, values) => WORDS[key].replace(/\\{(\\w+)\\}/g,",
            "  (_m, name) => String((values || {})[name]));",
            "function hubName(hub)" + function_body("function hubName(hub)") + "\n}",
            "function entryHost(entry) { return (entry.payload || {}).host || ''; }",
            page_constant("ENTRY_MODULES"),
            page_constant("ENTRY_MODULE_KEYS"),
            "function entryModule(entry)"
            + function_body("function entryModule(entry)")
            + "\n}",
            "function providerLine(hub, entry)"
            + function_body("function providerLine(hub, entry)")
            + "\n}",
            "const hub = {hub_name: 'nmxhub'};",
            "console.log(JSON.stringify(" + json.dumps(entries) + ".map(",
            "  (entry) => providerLine(hub, entry))));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_every_entry_names_its_hub_its_machine_and_its_modules_title():
    lines = provider_lines(
        [
            {"device_name": "nmxhub", "description_code": "ai_gateway"},
            {"device_name": "nmxhub", "description_code": "samba_module"},
            {"device_name": "nmxdev", "description_code": "samba_module"},
            {"device_name": "studio", "description_code": "device_share"},
            {
                "device_name": "nmxdev",
                "description_code": "vscode_module",
                "title": "VS Code (alice)",
            },
            {"device_name": "", "payload": {"host": "10.0.0.5"}, "title": "dns"},
            {
                "device_name": "nmxhub",
                "description_code": "container",
                "description_params": {"image": "docker.io/traefik/whoami:latest"},
            },
        ]
    )

    assert lines == [
        "from nmxhub:nmxhub:AI gateway",
        "from nmxhub:nmxhub:File share",
        "from nmxhub:nmxdev:File share",
        "from nmxhub:studio:Remote desktop",
        "from nmxhub:nmxdev:VS Code",
        "from nmxhub:10.0.0.5:dns",
        "from nmxhub:nmxhub:whoami:latest",
    ]


def test_the_modules_title_is_worded_in_the_pages_language():
    lines = provider_lines(
        [{"device_name": "nas", "description_code": "samba_module"}], "zh-CN"
    )

    assert lines == ["由 nmxhub:nas:文件共享 提供"]


def test_every_forms_button_row_is_one_row_at_the_bottom_right():
    """N54: Save and Cancel, Choose this folder: one style on every page."""
    actions = PAGE_CSS.split(".form_actions {")[1].split("}")[0]
    assert "justify-content: flex-end" in actions
    assert PAGE_JS.count("actions.className = 'form_actions';") == 10
    assert "actions.className = 'row';" not in PAGE_JS
    assert "actions.style.marginTop" not in PAGE_JS


def test_every_form_field_spans_its_row():
    """N54: no select or input is held narrower than its row."""
    settings_picker = PAGE_CSS.split(".settings .picker {")[1].split("}")[0]
    assert "max-width" not in settings_picker
    assert ".modal select { width: 100%; }" in PAGE_CSS
    assert ".form .row input { flex: 1; }" in PAGE_CSS


# --- the Apps page ---


def run_app_row(app: dict, entries: list, os_name: str = "linux", hub=None) -> dict:
    """The page's own appRow and what it draws with, run in node with the
    English catalog, returning the row's words, lines and controls."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    functions = "\n".join(
        body_of(name)
        for name in (
            "fill",
            "isUnhealthy",
            "isRefreshing",
            "hubName",
            "entryHost",
            "protocolSuffix",
            "appWork",
            "isAppUnhealthy",
            "appTone",
            "appProviderLine",
            "appMachine",
            "localHost",
            "localAddress",
            "entryLine",
            "appRow",
            "stopButton",
            "isPageEntry",
            "appReason",
            "isMac",
        )
    )
    constants = "\n".join(
        f"const {name} = " + PAGE_JS.split(f"const {name} = ")[1].split(";\n")[0] + ";"
        for name in ("APP_SOURCES", "LOOPBACK_SERVER", "LOOPBACK_SERVER_IPV6")
    )
    script = "\n".join(
        [
            "const CATALOG = " + json.dumps(EN_WORDS) + ";",
            "const t = (key, params) => fill(CATALOG[key] || key, params);",
            "const wordError = (e) => e ? t('code.' + e.code, e.params) : '';",
            "const lastState = {platform: {os: " + json.dumps(os_name) + "}};",
            "const element = () => ({children: [], disabled: false, textContent: '',",
            "  className: '', appendChild(child) { this.children.push(child); }});",
            "const document = {createElement: element,",
            "  createTextNode: (text) => text};",
            "const send = () => {};",
            "const openAppPortDialog = () => {};",
            "function jobButton(label, job, className) {",
            "  const button = element();",
            "  button.textContent = job ? t('ui.job.' + job) : label;",
            "  button.disabled = !!job;",
            "  button.className = className || '';",
            "  return button;",
            "}",
            "const rowElement = (options) => options;",
            "function appEntries(state, app) { return state.services; }",
            constants,
            functions,
            "const state = {services: " + json.dumps(entries) + "};",
            "const row = appRow(state, "
            + json.dumps(hub or HUB_ROW)
            + ", "
            + json.dumps(app)
            + ");",
            "console.log(JSON.stringify({word: row.word, tone: row.tone,",
            "  provider: row.provider, error: row.error, reason: row.reason,",
            "  lines: row.extras.map((line) => line.textContent),",
            "  actions: row.actions.map((action) => [action.textContent,",
            "    action.disabled, action.className])}));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


GITEA = {
    "hub_id": "h1",
    "id": "gitea_d1",
    "title": "Gitea",
    "source": "module",
    "device_id": "d1",
    "device_name": "lab-gpu",
    "local_name": "gitea.lab-gpu.localhost",
    "job": "",
    "last_error": None,
    "is_in_use": False,
}
GITEA_WEB = {
    "hub_id": "h1",
    "id": "gitea_d1_web",
    "app_id": "gitea_d1",
    "name": "web",
    "type": "web",
    "payload": {
        "url": "http://10.0.0.5:3000/explore?tab=repos",
        "is_token_required": False,
    },
    "is_healthy": True,
    "local_port": 24123,
    "forward": None,
}
GITEA_SSH = {
    "hub_id": "h1",
    "id": "gitea_d1_ssh",
    "app_id": "gitea_d1",
    "name": "ssh",
    "type": "port",
    "payload": {"host": "10.0.0.5", "port": 2222, "protocol": "tcp"},
    "is_healthy": True,
    "local_port": 27001,
    "forward": None,
}


def test_an_app_row_names_its_machine_its_source_and_every_local_address():
    dns = dict(
        GITEA_SSH,
        name="53_udp",
        type="port",
        payload={"host": "10.0.0.5", "port": 53, "protocol": "udp"},
        local_port=25053,
    )

    row = run_app_row(GITEA, [GITEA_WEB, GITEA_SSH, dns])

    assert row["provider"] == "from home:lab-gpu · module"
    assert row["lines"] == [
        "http://gitea.lab-gpu.localhost:24123/explore?tab=repos",
        "127.0.0.1:27001",
        "127.0.0.1:25053/udp",
    ]
    assert row["actions"] == [["Configure", False, "bordered"], ["Use", False, ""]]
    assert (row["tone"], row["word"], row["reason"]) == ("ok", "", "")


def test_an_app_shows_its_web_and_port_entries_and_the_ssh_server_has_no_row():
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    shell = dict(
        GITEA_SSH,
        id="ssh_server_d1_lab",
        app_id="ssh_server_d1",
        name="lab",
        type="ssh",
        payload={"host": "10.0.0.5", "port": 22001, "account": "lab"},
        local_port=26001,
    )
    share = dict(GITEA_SSH, id="gitea_d1_file_media", name="file_media", type="file")
    ssh_server = dict(GITEA, id="ssh_server_d1", title="SSH")
    script = "\n".join(
        [
            body_of("appEntries"),
            "const state = {services: "
            + json.dumps([GITEA_WEB, GITEA_SSH, shell, share])
            + "};",
            "console.log(JSON.stringify([",
            "  appEntries(state, " + json.dumps(GITEA) + ").map((e) => e.id),",
            "  appEntries(state, " + json.dumps(ssh_server) + ").map((e) => e.id)]));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr

    assert json.loads(result.stdout) == [["gitea_d1_web", "gitea_d1_ssh"], []]
    assert "if (appEntries(state, app).length === 0) continue;" in body_of("drawApps")


def test_an_app_in_use_with_no_page_has_no_open():
    row = run_app_row(dict(GITEA, is_in_use=True), [GITEA_SSH])

    assert row["actions"] == [
        ["Configure", True, "bordered"],
        ["Stop", False, "danger"],
    ]


def test_an_entry_with_no_number_shows_its_kind_and_no_port():
    row = run_app_row(GITEA, [GITEA_WEB, dict(GITEA_SSH, local_port=None)])

    assert row["lines"] == [
        "http://gitea.lab-gpu.localhost:24123/explore?tab=repos",
        "Port",
    ]


def test_on_a_mac_a_forwarders_page_is_at_the_loopback_and_any_other_at_ipv6():
    token_web = dict(
        GITEA_WEB, payload=dict(GITEA_WEB["payload"], is_token_required=True)
    )

    row = run_app_row(GITEA, [GITEA_WEB, GITEA_SSH], os_name="darwin")
    token_row = run_app_row(GITEA, [token_web], os_name="darwin")

    assert row["lines"][0] == "http://[::1]:24123/explore?tab=repos"
    assert row["lines"][1].startswith("127.0.0.1:")
    assert token_row["lines"] == ["http://127.0.0.1:24123/explore?tab=repos"]


def test_an_app_in_use_offers_stop_in_uses_place_open_and_holds_its_ports():
    row = run_app_row(dict(GITEA, is_in_use=True), [GITEA_WEB, GITEA_SSH])

    assert row["actions"] == [
        ["Configure", True, "bordered"],
        ["Open", False, ""],
        ["Stop", False, "danger"],
    ]
    assert row["reason"] == ""


def test_an_app_job_is_its_buttons_indicator():
    row = run_app_row(dict(GITEA, job="opening"), [GITEA_WEB])

    assert row["word"] == "Opening…"
    assert row["tone"] == "pulse"
    assert row["actions"][1] == ["Opening…", True, ""]
    assert row["actions"][0][1] is True
    assert len(row["actions"]) == 2

    opening = run_app_row(dict(GITEA, job="opening", is_in_use=True), [GITEA_WEB])
    assert opening["actions"][2] == ["Stop", False, "danger"]
    assert opening["actions"][1] == ["Opening…", True, ""]

    stopping = run_app_row(
        dict(GITEA, job="disconnecting", is_in_use=True), [GITEA_WEB]
    )
    assert stopping["actions"][2] == ["Disconnecting…", True, "danger"]


def test_an_unhealthy_entry_says_so_on_its_line_and_use_waits_for_one_healthy():
    sick = dict(GITEA_SSH, is_healthy=False)

    row = run_app_row(GITEA, [GITEA_WEB, sick])
    assert row["lines"][1] == "127.0.0.1:27001 · Not reachable now"
    assert row["actions"][-1][:2] == ["Use", False]

    row = run_app_row(GITEA, [dict(GITEA_WEB, is_healthy=False), sick])
    assert row["actions"][-1][:2] == ["Use", True]
    assert row["reason"] == EN_WORDS["ui.reason.unhealthy"]
    assert row["tone"] == "wait"


def test_empty_health_leaves_use_enabled():
    row = run_app_row(GITEA, [dict(GITEA_WEB, is_healthy=None)])

    assert row["actions"][-1][:2] == ["Use", False]
    assert row["tone"] == "ok"


def test_a_failed_use_is_worded_on_the_apps_error_line():
    failed = dict(GITEA, last_error={"code": "port_taken", "params": {"port": 24123}})

    row = run_app_row(failed, [GITEA_WEB])

    assert row["error"] == (
        "Local port 24123 is in use; give this entry another in Configure."
    )


def test_a_disabled_hub_holds_every_app_still():
    row = run_app_row(GITEA, [GITEA_WEB], hub=dict(HUB_ROW, connection="disabled"))

    assert [action[1] for action in row["actions"]] == [True, True]
    assert row["reason"] == EN_WORDS["ui.reason.disabled"]


def test_the_apps_page_lists_every_hubs_apps_and_their_web_and_port_entries():
    page_body = body_of("drawApps")
    assert "if (hubs.length === 0) return waitCard();" in page_body
    assert "if (!isReachable(hub)) continue;" in page_body
    assert "if (count === 0) card.appendChild(emptyRow(t('ui.empty_apps')));" in (
        page_body
    )
    entries = body_of("appEntries")
    assert "(entry.type === 'web' || entry.type === 'port')" in entries
    assert "} else if (openTab === 'apps') {" in body_of("draw")
    assert "if (tab === 'apps') return t('ui.panel_apps');" in body_of("tabTitle")


def test_a_hubs_connection_is_drawn_on_the_hubs_page_and_its_details_alone():
    drawers = [
        name
        for name in re.findall(r"\nfunction ([A-Za-z]+)\(", PAGE_JS)
        if re.search(r"(?<!function )(hubWord|hubTone)\(hub\)", body_of(name))
    ]

    assert sorted(drawers) == [
        "hubRow",
        "hubTags",
        "reportPage",
        "stateMark",
        "tickCountdowns",
    ]
    assert "detailCard(t('ui.details.connection'), stateMark(hub))" in body_of(
        "connectionCard"
    )
    assert "if (!isReachable(hub)) continue;" in body_of("kindTab")
    assert "if (!isReachable(hub)) continue;" in body_of("drawApps")
    assert "downRow" not in PAGE_JS


def test_the_port_dialog_sends_the_changed_fields_and_says_a_taken_port():
    dialog = body_of("openAppPortDialog")
    assert "t('ui.app.port_dialog_title', { app: app.title })" in dialog
    assert "ports[field.name] = value === '' ? null : Number(value);" in dialog
    assert "api('/api/app/set'," in dialog
    assert "t('ui.reason.port_taken', { port: (reply.params || {}).port })" in dialog
    assert "t('ui.reason.port_range')" in dialog
    assert "modal.classList.toggle('dirty', isDirty);" in dialog
    assert dialog.index("save.textContent = t('ui.save');") < dialog.index(
        "cancel.textContent = t('ui.cancel');"
    )
    field = body_of("isPortField")
    assert "number >= PORT_FIRST && number <= PORT_LAST" in field
    assert "const PORT_FIRST = 1024;" in PAGE_JS
    assert "const PORT_LAST = 65535;" in PAGE_JS


# --- the Files page's buttons ---


def run_file_row(entry: dict, records: list, hub=None, staged=None) -> dict:
    """The page's own drawFileEntry and the buttons it draws, run in node
    with the English catalog, returning the row's controls and, for each,
    what its press sends."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    functions = "\n".join(
        body_of(name)
        for name in (
            "fill",
            "isUnhealthy",
            "isRefreshing",
            "serviceKey",
            "entryWork",
            "isEntryFree",
            "entryReason",
            "isMountFormFilled",
            "isLoginRefused",
            "mountReason",
            "mountButton",
            "openFolderButton",
            "sendFileMount",
            "drawFileEntry",
            "isMac",
        )
    )
    constants = "\n".join(
        f"const {name} = " + PAGE_JS.split(f"const {name} = ")[1].split(";\n")[0] + ";"
        for name in ("MOUNT_BUSY_STATES", "LOGIN_CODES", "LOOPBACK_SERVER")
    )
    script = "\n".join(
        [
            "const CATALOG = " + json.dumps(EN_WORDS) + ";",
            "const t = (key, params) => fill(CATALOG[key] || key, params);",
            "const lastState = {platform: {os: 'linux'}};",
            "const element = () => ({children: [], disabled: false, textContent: '',",
            "  className: '', appendChild(child) { this.children.push(child); }});",
            "const document = {createElement: element,",
            "  createTextNode: (text) => text};",
            "const sent = [];",
            "const serviceAction = (type, body) => { sent.push([type, body]); };",
            "const redraw = () => {};",
            "const sendFileLogin = () => {};",
            "const openFileDialog = () => {};",
            "const drawMountRecord = (record) => ({textContent: record.path});",
            "const noteLine = (text) => ({textContent: text});",
            "const fileTitle = (entry) => entry.title;",
            "function jobButton(label, job, className) {",
            "  const button = element();",
            "  button.textContent = job ? t('ui.job.' + job) : label;",
            "  button.disabled = !!job;",
            "  button.className = className || '';",
            "  return button;",
            "}",
            "function entryRow(hub, entry, mono, standing, actions, reason, extras) {",
            "  return {actions: actions, reason: reason};",
            "}",
            "const fileStaged = " + json.dumps(staged or {}) + ";",
            constants,
            functions,
            "const card = {classList: {add() {}}, appendChild(row) { this.row = row; }};",
            "drawFileEntry(card, {mounts: "
            + json.dumps(records)
            + "}, "
            + json.dumps(hub or HUB_ROW)
            + ", "
            + json.dumps(entry)
            + ");",
            "const actions = card.row.actions.map((action) => {",
            "  sent.length = 0;",
            "  if (action.onclick && !action.disabled) action.onclick();",
            "  return [action.textContent, action.disabled, action.className,",
            "    sent.length ? sent[0] : null];",
            "});",
            "console.log(JSON.stringify({actions: actions, reason: card.row.reason}));",
        ]
    )
    result = subprocess.run(
        [node, "-e", script], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


MEDIA = {
    "hub_id": "h1",
    "id": "share_media",
    "title": "media",
    "type": "file",
    "payload": {"host": "lab-gpu", "share": "media"},
    "is_healthy": True,
    "is_declared": False,
    "mount_default": "/home/lab/remote/lab-gpu-media",
    "job": "",
    "last_error": None,
}
MEDIA_MOUNTED = {
    "record_id": "r1",
    "hub_id": "h1",
    "entry_id": "share_media",
    "path": "/home/lab/remote/lab-gpu-media",
    "is_attached": True,
    "state": "mounted",
    "code": "",
    "params": {},
}
OPEN_MEDIA = ["file", {"action": "open", "hub_id": "h1", "record_id": "r1"}]


def test_an_unmounted_share_offers_configure_then_mount_and_no_open():
    row = run_file_row(MEDIA, [])

    assert [action[:3] for action in row["actions"]] == [
        ["Configure", False, "bordered"],
        ["Mount", False, ""],
    ]

    detached = dict(MEDIA_MOUNTED, is_attached=False, state="detached")
    row = run_file_row(MEDIA, [detached])
    assert [action[0] for action in row["actions"]] == ["Configure", "Mount"]


def test_a_mounted_share_offers_configure_open_then_unmount():
    row = run_file_row(MEDIA, [MEDIA_MOUNTED])

    assert [action[:3] for action in row["actions"]] == [
        ["Configure", False, "bordered"],
        ["Open", False, ""],
        ["Unmount", False, "danger"],
    ]
    assert row["actions"][1][3] == OPEN_MEDIA
    assert row["reason"] == ""


def test_open_waits_for_the_mount_and_is_held_while_the_row_works():
    mounting = dict(MEDIA_MOUNTED, is_attached=False, state="mounting")
    row = run_file_row(MEDIA, [mounting])
    assert [action[:2] for action in row["actions"]] == [
        ["Configure", False],
        ["Mounting…", True],
    ]

    row = run_file_row(dict(MEDIA, job="unmounting"), [MEDIA_MOUNTED])
    assert [action[:3] for action in row["actions"]] == [
        ["Configure", True, "bordered"],
        ["Open", True, ""],
        ["Unmounting…", True, "danger"],
    ]

    refreshing = dict(HUB_ROW, jobs={"is_refreshing": True})
    row = run_file_row(MEDIA, [MEDIA_MOUNTED], hub=refreshing)
    assert [action[1] for action in row["actions"]] == [True, True, True]


UNMOUNT_MEDIA = ["file", {"action": "unmount", "hub_id": "h1", "record_id": "r1"}]


@pytest.mark.parametrize("is_sent", [False, True])
def test_a_mounted_row_keeps_its_buttons_whatever_configure_holds(is_sent):
    staged = {"h1/share_media": {"is_sent": is_sent, "path": "/home/lab/elsewhere"}}

    row = run_file_row(MEDIA, [MEDIA_MOUNTED], staged=staged)

    assert [action[:3] for action in row["actions"]] == [
        ["Configure", False, "bordered"],
        ["Open", False, ""],
        ["Unmount", False, "danger"],
    ]
    assert row["actions"][2][3] == UNMOUNT_MEDIA


def test_a_declared_shares_saved_stage_never_holds_its_unmount():
    declared = dict(MEDIA, is_declared=True)
    staged = {"h1/share_media": {"username": "", "path": "/x"}}

    row = run_file_row(declared, [MEDIA_MOUNTED], staged=staged)

    assert row["actions"][-1][:3] == ["Unmount", False, "danger"]


def test_the_next_mount_takes_the_place_configure_saved():
    staged = {"h1/share_media": {"path": "/home/lab/elsewhere"}}
    detached = dict(MEDIA_MOUNTED, is_attached=False, state="detached")

    row = run_file_row(MEDIA, [detached], staged=staged)

    assert [action[0] for action in row["actions"]] == ["Configure", "Mount"]
    assert row["actions"][1][3] == [
        "file",
        {
            "action": "mount",
            "hub_id": "h1",
            "id": "share_media",
            "path": "/home/lab/elsewhere",
        },
    ]


def test_open_reuses_the_apps_open_word():
    assert "t('ui.app.open')" in body_of("openFolderButton")
    assert EN_WORDS["ui.app.open"] == "Open"
    assert CATALOGS["zh-CN"]["ui.app.open"] == "打开"


# --- the terminals' account picker ---


def test_the_account_picker_follows_the_chips_with_two_accounts_or_more():
    strip = body_of("machineStrip")
    assert strip.index("line.appendChild(chips);") < strip.index(
        "accountPicker(picked)"
    )
    assert strip.index("accountPicker(picked)") < strip.index("newShellButton(picked)")
    chooser = body_of("accountPicker")
    assert "if (accounts.length < 2) return null;" in chooser
    assert "wrap.title = t('ui.terminal.account');" in chooser
    account = body_of("pickedAccount")
    assert "return accounts.indexOf(chosen) >= 0 ? chosen : (accounts[0] || '');" in (
        account
    )
    assert "&& machineAccounts(picked.machine).length > 0;" in body_of("canOpenShell")
    assert "return t('ui.reason.terminal_no_account');" in body_of("newShellReason")
    assert "openShell(picked.hub, picked.machine, pickedAccount(picked))" in body_of(
        "newShellButton"
    )
    assert "account: tab.account," in body_of("startShell")
    assert "tab.account = account || '';" in body_of("openShell")


def test_a_redraw_keeps_the_keyboard_on_the_terminal_that_holds_it():
    """A new terminal takes the keyboard in the frame after its first redraw.
    The redraw at its open answer leaves the surface in the page. A draw that
    takes the surface out has the terminal take the keyboard back in the frame
    after it."""
    draw = body_of("draw")
    holds = "if (shellSurface && shellSurface.contains(document.activeElement)) {"
    kept = "shouldFocusShell = true;"

    assert kept in body_of("openShell")
    assert "redraw();" in body_of("startShell")
    assert draw.index(holds) < draw.index(kept)
    assert draw.index(kept) < draw.index("clearChildren(content);")
    assert "window.requestAnimationFrame(fitActiveShell);" in body_of("settleShells")
    fit = body_of("fitActiveShell")
    assert fit.index("if (shouldFocusShell) {") < fit.index("tab.term.focus();")


# --- no word from outside is read as markup ---


def test_no_word_from_outside_is_ever_read_as_markup():
    """Names, titles, hosts, paths and codes reach the page from the hub and
    its machines; one compromised machine must not run script in the window.
    No assignment of markup may build on anything but a constant literal."""
    for sink in ("outerHTML", "insertAdjacentHTML", "document.write", "DOMParser"):
        assert sink not in PAGE_JS, sink
    for match in re.finditer(r"\.innerHTML\s*\+?=\s*([^;]*);", PAGE_JS):
        assert re.fullmatch(r"'[^'+]*'", match.group(1).strip()), match.group(0)
    assert "innerHTML" not in PAGE_JS


# --- the words of ui_text.md's 0.6.0 table ---

# Key, English, Chinese, as ui_text.md writes them for the clients.
UI_TEXT_060 = (
    (
        "code.control_unavailable",
        "The hub is busy and did not answer; try again.",
        "中枢正忙，没有应答，稍后再试。",
    ),
    (
        "code.terminal_account_missing",
        "No account is enabled for this machine's terminal; enable one on its "
        "machine page.",
        "这个系统的终端没有启用的账户，到它的系统页上启用一个。",
    ),
    (
        "code.account_not_enabled",
        "{account} is not enabled for this machine's terminal.",
        "这个系统的终端没有启用 {account}。",
    ),
    (
        "code.key_missing",
        "The SSH server of {account} has no key from the hub; apply the module again.",
        "{account} 的 SSH 服务器没有中枢发的密钥，重新应用这个模块。",
    ),
    (
        "code.op_unknown",
        "This agent cannot do {op} on files.",
        "这个被控端不能对文件做 {op}。",
    ),
    (
        "code.hub_untrusted",
        "The hub's key does not match; if it was reset, join it again.",
        "中枢的密钥对不上；中枢重置过的话就重新加入。",
    ),
    ("ui.state.untrusted", "Hub key mismatch", "中枢密钥不符"),
    (
        "code.hub_key_missing",
        "This binding is from 0.5 and the hub no longer moves it; join the hub "
        "again with a new link.",
        "这份绑定来自 0.5，中枢已不再迁移；用新链接重新加入中枢。",
    ),
    (
        "code.port_taken",
        "Local port {port} is in use; give this entry another in Configure.",
        "本机端口 {port} 已被占用，在“配置”里给这个入口换一个。",
    ),
    (
        "code.client_not_running",
        "The client is not running; start it with nclient gui.",
        "客户端没有运行，先 nclient gui。",
    ),
    ("ui.panel_apps", "Apps", "应用"),
    ("ui.app_source.module", "module", "模块"),
    ("ui.app_source.declared", "declared", "声明"),
    ("ui.app_source.manual", "manual", "手动"),
    ("ui.app.use", "Use", "使用"),
    ("ui.app.configure", "Configure", "配置"),
    ("ui.app.stop", "Stop", "停止"),
    ("ui.app.open", "Open", "打开"),
    (
        "code.folder_open_failed",
        "The file manager could not open {path}.",
        "文件管理器打不开 {path}。",
    ),
    ("code.share_not_mounted", "Mount the share first.", "先挂载这个共享。"),
    ("ui.app.port_dialog_title", "Local ports of {app}", "{app} 的本机端口"),
    (
        "ui.reason.terminal_no_account",
        "No account is enabled for this machine's terminal.",
        "这个系统的终端没有启用的账户。",
    ),
    ("ui.terminal.account", "Account", "账户"),
    (
        "ui.terminal.disabled",
        "The hub has switched this client off, and this terminal has ended.",
        "中枢已把本机停用，这个终端已结束。",
    ),
    (
        "ui.terminal.unknown_device",
        "The hub has no record of this client, and this terminal has ended.",
        "中枢没有本机的记录，这个终端已结束。",
    ),
    (
        "ui.terminal.detached_ended",
        "Detached, and this terminal has ended.",
        "已断开，这个终端已结束。",
    ),
    (
        "ui.terminal.unknown_device_running",
        "The hub has no record of this client; this terminal still runs on its machine.",
        "中枢没有本机的记录，这个终端仍在它所在的系统上运行。",
    ),
    ("ui.terminal.detached", "Detached; waiting for the hub", "已断开，正在等待中枢"),
    (
        "ui.settings.ssh_include",
        "SSH programs reach the machines",
        "让 SSH 程序直接连被控端",
    ),
    (
        "ui.settings.ssh_include_hint",
        "Whether ssh, scp, git and VS Code reach each machine as <machine>.nt.",
        "是否让 ssh、scp、git 和 VS Code 用 <系统>.nt 直接连到每个系统。",
    ),
)


@pytest.mark.parametrize("key, english, chinese", UI_TEXT_060)
def test_the_words_of_ui_text_are_in_both_catalogs_as_written(key, english, chinese):
    assert EN_WORDS[key] == english
    assert CATALOGS["zh-CN"][key] == chinese


def test_a_disabled_client_reads_in_chinese_as_its_disabled_reason():
    chinese = CATALOGS["zh-CN"]
    assert chinese["code.client_disabled"] == "中枢已把本机停用"
    assert chinese["ui.reason.disabled"] == chinese["code.client_disabled"] + "。"


def test_a_chinese_invalid_code_opens_with_its_noun():
    for key, wording in CATALOGS["zh-CN"].items():
        if key.startswith("code.") and key.endswith("_invalid"):
            assert wording.startswith("非法"), key
