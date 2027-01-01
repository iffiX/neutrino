// Every word this surface says comes from the two catalogs the loader
// inlines above; the wire carries only codes.
const CATALOGS = JSON.parse(document.getElementById('words').textContent);
const LANGUAGES = ['en', 'zh-CN', 'zh-TW', 'ja', 'ko', 'tr', 'ru', 'de'];
const DEFAULT_LANGUAGE = 'en';
const THEMES = ['system', 'dark', 'light'];
const DEFAULT_THEME = 'dark';
// What the page words itself in, until a pushed state names another.
let language = DEFAULT_LANGUAGE;
// What the page draws itself in, likewise.
let theme = DEFAULT_THEME;
// The desktop's own scheme, which 'system' resolves through.
const DARK_SCHEME = window.matchMedia('(prefers-color-scheme: dark)');
DARK_SCHEME.addEventListener('change', () => setTheme(theme));

// Codes worded through their params' own detail text when they carry one.
const DETAIL_CODES = [
  'switch_failed', 'reconcile_failed', 'mount_failed', 'unmount_failed',
  'forward_failed',
];
// The mount states that are a step on the way.
const MOUNT_BUSY_STATES = ['queued', 'mounting', 'pending'];

// Claude Code's four role slots and Codex's reasoning scale, as the client
// stores them.
const CLAUDE_SLOTS = ['default', 'opus', 'sonnet', 'haiku'];
const REASONING_EFFORTS = ['minimal', 'low', 'medium', 'high'];
// The tools of the AI tools block in cc-switch's own order, each with the
// module glyph it is drawn with; the tools on while the state holds no row
// for them; and how many rows show before the list scrolls.
const AI_TOOLS = [
  ['claude', 'claude_code'], ['claude_desktop', 'claude_desktop'],
  ['codex', 'codex'], ['gemini', 'gemini_cli'], ['grokbuild', 'grok_build'],
  ['opencode', 'opencode'], ['openclaw', 'openclaw'], ['hermes', 'hermes_webui'],
  ['pi', 'pi'], ['mcode', 'minimax_code'], ['kimi', 'kimi_code'],
  ['dsh', 'dsh'], ['agy', 'agy'], ['omp', 'oh_my_pi'], ['copilot', 'copilot_cli'],
  ['workbuddy', 'workbuddy'], ['codebuddy', 'codebuddy_code'], ['zcode', 'zcode'],
  ['qoder', 'qoder_cli'],
];
const AI_TOOLS_ON_BY_DEFAULT = ['claude', 'codex', 'gemini', 'opencode'];
const AI_TOOLS_ROWS_SHOWN = 8;
// Every module glyph's markup by name, inlined by the loader like the words.
const TOOL_ICONS = JSON.parse(document.getElementById('tool_icons').textContent);

// The licence the client ships under and where its source is; the programs
// the package carries, each with the key its version is stamped under, its
// licence, its repository, the tag a version is released under and, for one
// only a system's package carries, that system.
const CLIENT_LICENCE = 'MIT';
const CLIENT_SOURCE = 'https://github.com/iffiX/neutrino';
const CARRIED = [
  { name: 'NetBird', key: 'netbird', licence: 'BSD-3-Clause',
    repository: 'https://github.com/netbirdio/netbird', tag: 'v{version}' },
  { name: 'EasyTier', key: 'easytier', licence: 'LGPL-3.0',
    repository: 'https://github.com/EasyTier/EasyTier', tag: 'v{version}' },
  { name: 'Tailscale', key: 'tailscale', licence: 'BSD-3-Clause',
    repository: 'https://github.com/tailscale/tailscale', tag: 'v{version}' },
  { name: 'RustDesk', key: 'rustdesk', licence: 'AGPL-3.0',
    repository: 'https://github.com/rustdesk/rustdesk', tag: '{version}' },
  { name: 'cc-switch', key: 'cc-switch', licence: 'MIT',
    repository: 'https://github.com/farion1231/cc-switch', tag: 'v{version}' },
  { name: 'tun2socks', key: 'tun2socks', licence: 'MIT',
    repository: 'https://github.com/xjasonlyu/tun2socks', tag: 'v{version}',
    os: 'windows' },
  { name: 'neutrino_transport', key: 'neutrino_transport', licence: 'MIT',
    repository: CLIENT_SOURCE, tag: 'v{version}' },
];

function fill(template, params) {
  return template.replace(/\{(\w+)\}/g, (whole, key) =>
    params && params[key] !== undefined ? params[key] : '');
}

// One key's word: the language in hand, English behind it, the key itself
// when neither carries it.
function catalogWord(key) {
  const chosen = CATALOGS[language] || {};
  const english = CATALOGS[DEFAULT_LANGUAGE] || {};
  return chosen[key] !== undefined ? chosen[key] : english[key];
}

function hasWord(key) {
  return catalogWord(key) !== undefined;
}

function t(key, params) {
  const word = catalogWord(key);
  return word === undefined ? key : fill(word, params);
}

// The language every word is taken in; anything not offered reads as English.
function setLanguage(chosen) {
  language = LANGUAGES.indexOf(chosen) >= 0 ? chosen : DEFAULT_LANGUAGE;
  document.documentElement.lang = language;
}

// The palette every rule is drawn in; anything but the three reads as dark.
function setTheme(chosen) {
  theme = THEMES.indexOf(chosen) >= 0 ? chosen : DEFAULT_THEME;
  document.documentElement.dataset.theme = theme === 'system'
    ? (DARK_SCHEME.matches ? 'dark' : 'light') : theme;
  paintShells();
}

function wordCode(code, params) {
  if (!code) return '';
  const p = params || {};
  if (DETAIL_CODES.indexOf(code) >= 0) return p.detail || t('state.failed');
  return hasWord('code.' + code) ? t('code.' + code, p) : code;
}

function wordError(e) {
  if (!e || !e.code) return '';
  return wordCode(e.code, e.params);
}

let lastState = null;
let lastSerialized = '';
// How many states the page has drawn, counted on each new one; a redraw of
// the same state does not count.
let stateSerial = 0;
let pendingState = null;
// What each AI tool points with, as the Configure dialog left it; sent with
// the next switch, and null rebuilds it from the next server state.
let aiStaged = null;
// The file configs Configure saved, one per service key: {username,
// password, path, is_sent}, sent by Mount and kept until the share it sent
// is mounted. The password lives only here and in the requests that send it.
let fileStaged = {};
// The join row while its link is checked, and the code a refused link left
// under the input until the next press.
let isJoining = false;
let joinError = null;
// The join row's text, kept across redraws: what the person typed, or the
// link the system opened the client with. The serial is the state's
// `join_link_serial` this page last took a link for.
let joinDraft = '';
let joinLinkSerial = 0;

// What one hub is keyed by on this page: its id once its welcome named
// it, its binding's id before that.
function hubKey(hub) {
  return hub.hub_id || hub.binding_id;
}

// What one entry is keyed by: its hub and its id, as the resident keys it.
function serviceKey(entry) {
  return entry.hub_id + '/' + entry.id;
}
// Dialogs are built outside draw() and counted here, so a push never
// redraws under one.
let openDialogs = 0;

function renderHint(text) {
  const content = document.getElementById('content');
  clearChildren(content);
  content.appendChild(mutedCard(text));
}

// A card holding one muted line of words.
function mutedCard(text) {
  const card = document.createElement('div');
  card.className = 'card';
  const words = document.createElement('span');
  words.className = 'muted';
  words.textContent = text;
  card.appendChild(words);
  return card;
}

// Every child of a node taken away; nothing on this page is built from
// markup, so no word that came from outside is ever read as markup.
function clearChildren(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

// --- the bridge: the shell carries every request over the channel ---

let requestCounter = 0;
const pendingReplies = {};

// A WebKitGTK shell answers a posted request by calling this with the reply.
function neutrinoReply(reply) {
  const resolve = pendingReplies[reply.id];
  if (!resolve) return;
  delete pendingReplies[reply.id];
  resolve(reply.body);
}
window.neutrinoReply = neutrinoReply;

function api(path, body) {
  const request = {
    id: ++requestCounter,
    method: body === undefined ? 'GET' : 'POST',
    path: path,
    body: body === undefined ? null : body,
  };
  if (window.pywebview)
    return window.pywebview.api.request(request).then((reply) => reply.body);
  return new Promise((resolve) => {
    pendingReplies[request.id] = resolve;
    window.webkit.messageHandlers.neutrino.postMessage(JSON.stringify(request));
  });
}

// pywebview announces its api after the page loads; WebKitGTK registers its
// handler before it.
function bridgeReady() {
  if (window.webkit || window.pywebview) return Promise.resolve();
  return new Promise((resolve) =>
    window.addEventListener('pywebviewready', resolve, { once: true }));
}

// --- redraw discipline ---

// Whether a mouse press runs, from its mouse down to its click. A draw in
// between replaces the button under the pointer, and the click never fires.
let isPressHeld = false;
// Whether a draw waits for the press to end.
let isDrawOwed = false;
let pressEndTimer = null;

window.addEventListener('mousedown', () => {
  clearTimeout(pressEndTimer);
  isPressHeld = true;
}, true);

// A click's handlers draw at once.
window.addEventListener('click', () => { isPressHeld = false; }, true);

// The click follows its mouse up in the same task, before this timer.
function endPress() {
  clearTimeout(pressEndTimer);
  pressEndTimer = setTimeout(() => {
    isPressHeld = false;
    settle();
  }, 0);
}
window.addEventListener('mouseup', endPress, true);

// A press on a scrollbar or a native drag may send no mouse up.
window.addEventListener('mousemove', (event) => {
  if (isPressHeld && event.buttons === 0) endPress();
}, true);

function canRedraw() {
  if (isPressHeld) return false;
  if (openDialogs > 0) return false;
  if (openPicker) return false;
  if (openMenu) return false;
  const selection = window.getSelection ? window.getSelection() : null;
  if (selection && selection.type === 'Range') return false;
  const active = document.activeElement;
  if (active && ['INPUT', 'SELECT'].indexOf(active.tagName) >= 0)
    return false;
  return true;
}

// Draws a state that is news; says whether it drew.
function present(state) {
  const serialized = JSON.stringify(state);
  if (serialized === lastSerialized) return false;
  if (!canRedraw()) { pendingState = state; return false; }
  lastSerialized = serialized;
  pendingState = null;
  draw(state);
  return true;
}

// A redraw the person caused: it always happens, whatever is open.
function redraw() {
  if (lastState !== null) draw(lastState);
}

// The resident pushes every change of state here; nothing polls for it. A
// shell's output comes the same way, as a piece naming its terminal.
window.neutrinoState = (state) => {
  if (!state) return;
  if (state.terminal) { takeShellPiece(state.terminal); return; }
  if (state.code) { renderHint(wordCode(state.code, state.params)); return; }
  takeJoinLink(state);
  present(state);
};

// A join link the system opened the client with: the Hubs page, the link in
// the join row, and Join left for the person to press.
async function takeJoinLink(state) {
  const serial = Number(state.join_link_serial) || 0;
  if (serial === joinLinkSerial) return;
  joinLinkSerial = serial;
  const reply = await api('/api/join_link/take', {});
  if (!reply || !reply.link) return;
  joinDraft = reply.link;
  joinError = null;
  openTab = 'hubs';
  redraw();
}

async function firstFrame() {
  const state = await api('/api/state');
  window.neutrinoState(state);
}

// A request whose answer is the whole state draws it at once.
async function send(path, body) {
  const reply = await api(path, body || {});
  if (reply && !reply.code) { lastSerialized = JSON.stringify(reply); draw(reply); }
  return reply;
}

// --- the destructive press: the first arms, the second within 5 s acts ---

const ARM_MS = 5000;
let armedKey = '';
let armTimer = null;

function isArmed(key) {
  return armedKey === key;
}

function arm(key) {
  clearTimeout(armTimer);
  armedKey = key;
  armTimer = setTimeout(disarm, ARM_MS);
  redraw();
}

function disarm() {
  clearTimeout(armTimer);
  armTimer = null;
  if (!armedKey) return;
  armedKey = '';
  redraw();
}

// A press anywhere but on the armed button disarms it.
document.addEventListener('mousedown', (event) => {
  if (!armedKey) return;
  const target = event.target.closest ? event.target.closest('[data-arm]') : null;
  if (!target || target.dataset.arm !== armedKey) disarm();
}, true);

// A red-outlined button that arms on the first press and acts on the second.
function armedButton(key, label, armedLabel, onAct) {
  const button = document.createElement('button');
  button.type = 'button';
  button.dataset.arm = key;
  button.className = isArmed(key) ? 'danger armed' : 'danger';
  button.textContent = isArmed(key) ? armedLabel : label;
  button.onclick = () => {
    if (!isArmed(key)) { arm(key); return; }
    disarm();
    onAct();
  };
  return button;
}

// A button that is its job's indicator while the job runs: a spinner, the
// in-progress word, and no press.
function jobButton(label, job, className) {
  const button = document.createElement('button');
  button.type = 'button';
  if (className) button.className = className;
  if (job) {
    button.appendChild(spinner());
    button.appendChild(document.createTextNode(t('ui.job.' + job)));
    button.disabled = true;
  } else {
    button.textContent = label;
  }
  return button;
}

// --- the sidebar and its entries ---

// The sidebar's pages, in order: the hubs, the apps, then each kind of
// service with the terminals among them. The one open is kept across redraws.
const TABS = ['hubs', 'apps', 'ai', 'file', 'terminals', 'rdp'];
let openTab = 'hubs';
// The page a hub row's Details opens, reached from the Hubs page, and the
// hub it shows, by its key.
const HUB_PAGE = 'hub';
let detailHub = '';

// Every kind of service a page of its own lists, in the order the sidebar
// lists it: the type on the wire, its title's key, the function that draws
// one entry into the kind's panel, and the key of the line the panel
// carries while nothing is there.
const KINDS = [
  ['ai', 'ui.panel_ai', drawAiEntry, 'ui.empty_ai'],
  ['file', 'ui.panel_files', drawFileEntry, 'ui.empty_files'],
  ['rdp', 'ui.panel_desktops', drawDesktopEntry, 'ui.empty_desktops'],
];

// The five states of a hub's connection, as the resident names them.
const CONNECTION_STATES = [
  'connected', 'connecting', 'waiting', 'replaced', 'disabled',
];
// Why a waiting hub waits, as the resident names it.
const WAIT_REASONS = [
  'hub_silent', 'hub_off_overlay', 'no_network', 'untrusted',
  'admission_paused', 'unknown_device', 'too_old', 'join_refused',
];
// The reasons a person has to act on: the dot is red. Any other leaves it
// amber.
const PERSON_REASONS = ['untrusted', 'unknown_device', 'too_old', 'join_refused'];
// The reasons whose row offers Leave alone.
const LEAVE_ONLY_REASONS = ['unknown_device', 'join_refused'];
// The three states of a hub's virtual network.
const OVERLAY_STATES = ['off', 'on'];
// The name each virtual network's engine goes by.
const OVERLAY_TITLES = { netbird: 'NetBird', easytier: 'EasyTier', tailscale: 'Tailscale' };

// A status mark: a dot in its tone; 'pulse' is the amber dot of work running.
function marker(tone) {
  const dot = document.createElement('span');
  dot.className = dotClass(tone);
  return dot;
}

function dotClass(tone) {
  return 'dot ' + (tone === 'pulse' ? 'wait pulse' : tone);
}

// The spinner a button that is its job's indicator carries before its word.
function spinner() {
  const spin = document.createElement('span');
  spin.className = 'spin';
  return spin;
}

function draw(state) {
  if (state !== lastState) stateSerial += 1;
  lastState = state;
  if (isPressHeld) { isDrawOwed = true; return; }
  isDrawOwed = false;
  setLanguage(state.language);
  setTheme(state.theme);
  hideChartTip();
  if (openTab === HUB_PAGE && !detailHubOf(state)) openTab = 'hubs';
  document.title = t('ui.window.title');
  document.querySelector('h1').textContent = t('ui.window.title');
  drawRefresh(state);
  drawTabs();
  drawBack();
  document.getElementById('page_title').textContent = tabTitle(openTab);
  dropStaleFileStages(state);
  mergeSessions(state);

  const content = document.getElementById('content');
  // Taking the surface out of the page takes the keyboard from its terminal,
  // and a key pressed until the terminal takes it back is lost.
  if (shellSurface && shellSurface.contains(document.activeElement)) {
    if (openTab === 'terminals' && (state.hubs || []).length > 0) {
      drawAroundSurface(state);
      scheduleCountdowns();
      return;
    }
    shouldFocusShell = true;
  }
  clearChildren(content);
  if (openTab === 'hubs') {
    content.appendChild(drawHubs(state));
  } else if (openTab === HUB_PAGE) {
    content.appendChild(drawHubDetails(state, detailHubOf(state)));
  } else if (openTab === 'apps') {
    content.appendChild(drawApps(state));
  } else if (openTab === 'terminals') {
    content.appendChild(drawTerminals(state));
  } else if (openTab === 'ssh') {
    content.appendChild(drawSsh(state));
  } else if (openTab === 'settings') {
    content.appendChild(drawSettings(state));
  } else {
    content.appendChild(kindTab(state, KINDS.filter((kind) => kind[0] === openTab)[0]));
  }
  scheduleCountdowns();
}

// The countdowns on the hubs' state lines: once a second, while any hub's
// next round is ahead, each state line and its dot are drawn again in place.
let countdownTimer = null;

function scheduleCountdowns() {
  if (countdownTimer !== null || lastState === null) return;
  if (!(lastState.hubs || []).some(isCountingDown)) return;
  countdownTimer = setTimeout(tickCountdowns, 1000);
}

function tickCountdowns() {
  countdownTimer = null;
  const hubs = lastState === null ? [] : lastState.hubs || [];
  for (const row of document.querySelectorAll('[data-state-line]')) {
    const hub = hubs.find((each) => hubKey(each) === row.dataset.stateLine);
    if (!hub) continue;
    const line = row.querySelector('.state_line');
    if (line) line.textContent = hubWord(hub);
    const dot = row.querySelector('.dot');
    if (dot) dot.className = dotClass(hubTone(hub));
  }
  scheduleCountdowns();
}

// Whether a hub waits with its next round still ahead.
function isCountingDown(hub) {
  return hub.connection === 'waiting' && typeof hub.next_round_at === 'number'
    && secondsLeft(hub) > 0;
}

// The whole seconds until a waiting hub's next round.
function secondsLeft(hub) {
  return Math.ceil(hub.next_round_at - Date.now() / 1000);
}

// One entry per tab down the sidebar, then a rule, the SSH entry and the
// settings entry; the open one is washed in the accent.
function drawTabs() {
  const nav = document.getElementById('tabs');
  clearChildren(nav);
  for (const tab of TABS) nav.appendChild(tabButton(tab));
  const rule = document.createElement('div');
  rule.className = 'tab_rule';
  nav.appendChild(rule);
  nav.appendChild(tabButton('ssh'));
  nav.appendChild(tabButton('settings'));
}

function tabButton(tab) {
  const button = document.createElement('button');
  button.type = 'button';
  const isOn = tab === openTab || (tab === 'hubs' && openTab === HUB_PAGE);
  button.className = isOn ? 'tab on' : 'tab';
  button.appendChild(icon(TAB_ICONS[tab], 17));
  const label = document.createElement('span');
  label.textContent = tabTitle(tab);
  button.appendChild(label);
  button.onclick = () => { openTab = tab; redraw(); };
  return button;
}

function tabTitle(tab) {
  if (tab === 'hubs') return t('ui.section_hubs');
  if (tab === HUB_PAGE) return hubName(detailHubOf(lastState) || {});
  if (tab === 'apps') return t('ui.panel_apps');
  if (tab === 'terminals') return t('ui.panel_terminals');
  if (tab === 'ssh') return t('ui.panel_ssh');
  if (tab === 'settings') return t('ui.settings');
  return t(KINDS.filter((kind) => kind[0] === tab)[0][1]);
}

// The page the back arrow returns to; empty on a page of the bar.
function backPage() {
  return openTab === HUB_PAGE ? 'hubs' : '';
}

// The back arrow before the title, with the name of the page it returns to,
// on a page reached from another page alone.
function drawBack() {
  const back = document.getElementById('back');
  const target = backPage();
  back.hidden = !target;
  clearChildren(back);
  if (!target) return;
  back.title = t('ui.back');
  back.setAttribute('aria-label', t('ui.back'));
  back.appendChild(icon('chevron_left', 18));
  const label = document.createElement('span');
  label.textContent = tabTitle(target);
  back.appendChild(label);
  back.onclick = () => { openTab = target; redraw(); };
}

// The sidebar's glyph for each entry, drawn from the hub panel's icon set.
const TAB_ICONS = {
  hubs: 'server', apps: 'grid', ai: 'sparkles', file: 'folder',
  terminals: 'terminal', rdp: 'desktop', ssh: 'key', settings: 'settings',
};

// The hub panel's glyphs, each a 24x24 stroke drawing in currentColor: one
// [element, attributes] pair per stroke.
const ICON_SHAPES = {
  server: [
    ['rect', { x: '3', y: '3', width: '18', height: '7', rx: '2' }],
    ['rect', { x: '3', y: '14', width: '18', height: '7', rx: '2' }],
    ['path', { d: 'M7 6.5h.01M7 17.5h.01' }],
  ],
  grid: [
    ['rect', { x: '3', y: '3', width: '7', height: '7', rx: '1.5' }],
    ['rect', { x: '14', y: '3', width: '7', height: '7', rx: '1.5' }],
    ['rect', { x: '3', y: '14', width: '7', height: '7', rx: '1.5' }],
    ['rect', { x: '14', y: '14', width: '7', height: '7', rx: '1.5' }],
  ],
  sparkles: [
    ['path', { d: 'm10 4 1.7 4.3L16 10l-4.3 1.7L10 16l-1.7-4.3L4 10l4.3-1.7z' }],
    ['path', { d: 'm18 13 .9 2.1 2.1.9-2.1.9L18 19l-.9-2.1-2.1-.9 2.1-.9z' }],
  ],
  folder: [
    ['path', { d: 'M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z' }],
  ],
  terminal: [['path', { d: 'm4 17 6-5-6-5' }], ['path', { d: 'M12 19h8' }]],
  chevron_left: [['path', { d: 'm15 6-6 6 6 6' }]],
  desktop: [
    ['rect', { x: '3', y: '4', width: '18', height: '12', rx: '2' }],
    ['path', { d: 'M9 20h6' }],
    ['path', { d: 'M12 16v4' }],
  ],
  refresh: [['path', { d: 'M21 12a9 9 0 1 1-2.6-6.4' }], ['path', { d: 'M21 3v6h-6' }]],
  key: [
    ['circle', { cx: '8', cy: '15', r: '4' }],
    ['path', { d: 'm11 12 9-9' }],
    ['path', { d: 'm17 6 2 2' }],
    ['path', { d: 'm14 9 2 2' }],
  ],
  settings: [
    ['path', { d: 'M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3' }],
    ['path', { d: 'M1 14h6M9 8h6M17 16h6' }],
  ],
};

// What every glyph is drawn with.
const SVG_NAMESPACE = 'http://www.w3.org/2000/svg';
const ICON_ATTRIBUTES = {
  viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': '1.6',
  'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true',
  focusable: 'false',
};

function icon(name, size) {
  const svg = document.createElementNS(SVG_NAMESPACE, 'svg');
  svg.setAttribute('class', 'icon');
  svg.setAttribute('width', String(size));
  svg.setAttribute('height', String(size));
  for (const [key, value] of Object.entries(ICON_ATTRIBUTES)) svg.setAttribute(key, value);
  for (const [tag, attributes] of ICON_SHAPES[name]) {
    const shape = document.createElementNS(SVG_NAMESPACE, tag);
    for (const [key, value] of Object.entries(attributes)) shape.setAttribute(key, value);
    svg.appendChild(shape);
  }
  return svg;
}

// Whether any hub waits for the answer to a refresh.
function isAnyRefreshing(state) {
  return (state.hubs || []).some((hub) => isRefreshing(hub));
}

function isRefreshing(hub) {
  return !!(hub.jobs && hub.jobs.is_refreshing);
}

// The refresh button in the top bar: a spinner while any hub refreshes,
// pressed only when none does.
function drawRefresh(state) {
  const button = document.getElementById('refresh');
  button.title = t('ui.refresh');
  button.setAttribute('aria-label', t('ui.refresh'));
  if (isAnyRefreshing(state)) {
    clearChildren(button);
    button.appendChild(spinner());
    button.disabled = true;
  } else {
    button.textContent = '↻';
    button.disabled = false;
  }
  button.onclick = () => send('/api/refresh', {});
}

// --- the row every page is made of ---

// A row: the dot, then the body's lines (title, state word, mono line,
// error line, reason line), then the actions, the red-outlined one last.
function rowElement(parts) {
  const row = document.createElement('div');
  row.className = 'feat';
  row.appendChild(marker(parts.tone));
  if (parts.stateKey) row.dataset.stateLine = parts.stateKey;
  const body = document.createElement('div');
  body.className = 'body';
  const lines = [
    ['title', parts.title], [parts.stateKey ? 'note state_line' : 'note', parts.word],
    ['sub', parts.mono], ['note muted', parts.provider],
  ];
  for (const [className, text] of lines) {
    if (!text) continue;
    const line = document.createElement('div');
    line.className = className;
    line.textContent = text;
    if (className === 'title') {
      for (const tag of parts.tags || []) line.appendChild(badge(tag));
    }
    body.appendChild(line);
  }
  for (const extra of parts.extras || []) body.appendChild(extra);
  if (parts.error) body.appendChild(errorLine(parts.error));
  if (parts.reason) body.appendChild(reasonLine(parts.reason));
  row.appendChild(body);
  if (parts.actions && parts.actions.length) {
    const actions = document.createElement('div');
    actions.className = 'row_actions';
    for (const action of parts.actions) actions.appendChild(action);
    row.appendChild(actions);
  }
  return row;
}

function errorLine(text) {
  const line = document.createElement('div');
  line.className = 'err';
  line.textContent = text;
  return line;
}

function noteLine(text) {
  const line = document.createElement('div');
  line.className = 'note muted';
  line.textContent = text;
  return line;
}

function reasonLine(text) {
  const line = document.createElement('div');
  line.className = 'reason';
  line.textContent = text;
  return line;
}

// --- one kind's panel: every hub's entries of that kind, in hub order ---

function kindTab(state, kind) {
  const [type, titleKey, build, emptyKey] = kind;
  const hubs = state.hubs || [];
  if (hubs.length === 0) return waitCard();
  const card = panelCard(t(titleKey), false);
  let count = 0;
  for (const hub of hubs) {
    if (!isReachable(hub)) continue;
    for (const entry of entriesOf(state, hub, type)) {
      build(card, state, hub, entry);
      count += 1;
    }
  }
  if (count === 0) card.appendChild(emptyRow(t(emptyKey)));
  return card;
}

// Whether a hub's socket is up, so its entries stand. The Hubs page alone
// shows a hub whose socket is down.
function isReachable(hub) {
  return hub.connection === 'connected' || hub.connection === 'disabled';
}

function hubName(hub) {
  return hub.hub_name || hub.gateway_url;
}

function waitCard() {
  return mutedCard(t('ui.services_wait_join'));
}

// --- the Hubs page: one row per hub, the join row under them ---

function drawHubs(state) {
  const card = document.createElement('div');
  card.className = 'card';
  for (const notice of state.notices || []) card.appendChild(noticeLine(notice));
  const hubs = state.hubs || [];
  for (const hub of hubs) card.appendChild(hubRow(hub));
  if (hubs.length === 0) {
    card.appendChild(rowElement({ tone: 'off', title: t('ui.no_hubs') }));
  }
  card.appendChild(joinRow());
  return card;
}

// One page-wide notice: its code's wording and the button that closes it.
function noticeLine(notice) {
  const line = document.createElement('div');
  line.className = 'notice';
  line.appendChild(errorLine(wordCode(notice.code, notice.params)));
  const close = document.createElement('button');
  close.type = 'button';
  close.className = 'notice_close';
  close.textContent = '×';
  close.title = t('ui.notice_close');
  close.setAttribute('aria-label', close.title);
  close.onclick = () => send('/api/notice/close', { id: notice.id });
  line.appendChild(close);
  return line;
}

// Where one hub stands, as a colour: amber pulsing while anything runs on
// the row, the socket is connecting or a countdown reached 0, green
// connected, red waiting on a reason a person has to act on, amber
// otherwise.
function hubTone(hub) {
  const jobs = hub.jobs || {};
  if (jobs.is_refreshing || jobs.is_leaving || jobs.overlay_job
    || jobs.is_opening_panel || jobs.is_testing) return 'pulse';
  if (hub.connection === 'connecting') return 'pulse';
  if (hub.connection === 'connected') return 'ok';
  if (hub.connection === 'waiting') {
    if (PERSON_REASONS.indexOf(hub.wait_reason) >= 0) return 'bad';
    if (typeof hub.next_round_at === 'number' && secondsLeft(hub) <= 0) return 'pulse';
    if (hub.is_pending) return 'off';
  }
  return 'wait';
}

// The ways the channel reaches a hub, as the hub's state names them. A
// way not in the list reads as the plain connected word.
const THROUGH_WAYS = ['lan', 'netbird', 'easytier', 'tailscale', 'ssh_relay', 'frps',
  'direct', 'ddns', 'sakurafrp', 'openfrp', 'chmlfrp', 'cloudflare'];

// The hub's state line: the job running on it, else its connection's word
// with the way in once the hub has named it, a waiting hub's reason with
// what ends the wait, or Reconnect after the word of a replaced hub.
function hubWord(hub) {
  const jobs = hub.jobs || {};
  if (jobs.is_leaving) return t('ui.job.leaving');
  if (jobs.is_refreshing) return t('ui.job.refreshing');
  const connection = CONNECTION_STATES.indexOf(hub.connection) >= 0
    ? hub.connection : 'connecting';
  if (connection === 'connected' && THROUGH_WAYS.indexOf(hub.reached_through) >= 0) {
    return t('ui.state.connected_through',
      { way: t('ui.through.' + hub.reached_through) });
  }
  if (connection === 'waiting') return waitWord(hub);
  if (connection === 'replaced') return t('ui.state.replaced') + ' · ' + t('ui.reconnect');
  return t('ui.state.' + connection);
}

// A waiting hub's state line: its reason, then the seconds until its next
// round, the reason a refused join gives, or the update a client too old
// for the hub needs; at 0 the line is connecting.
function waitWord(hub) {
  const reason = WAIT_REASONS.indexOf(hub.wait_reason) >= 0
    ? hub.wait_reason : 'hub_silent';
  const word = t('ui.state.' + reason);
  if (reason === 'join_refused' && hub.wait_code) {
    return word + ' · ' + wordError(hub.wait_code);
  }
  if (reason === 'too_old' && hub.wait_code
    && hub.wait_code.code === 'protocol_too_old') {
    return word + ' · ' + t('ui.action.update_client');
  }
  if (typeof hub.next_round_at !== 'number') return word;
  const left = secondsLeft(hub);
  if (left <= 0) return t('ui.state.connecting');
  return word + ' · ' + t('ui.action.retry_in', { s: left });
}

// A connected hub's tags: the state word with the way in, and the round
// trip once a pong has measured it; null while the hub is not connected or
// a job runs on its row.
function hubTags(hub) {
  const jobs = hub.jobs || {};
  if (hub.connection !== 'connected' || jobs.is_leaving || jobs.is_refreshing) return null;
  const tags = [hubWord(hub)];
  if (typeof hub.rtt_ms === 'number') {
    tags.push(t('ui.state.rtt', { ms: Math.round(hub.rtt_ms) }));
  }
  return tags;
}

// One hub: its name, its state word or its tags, its address, the AI
// marker, its virtual network's line, the error line; and Details,
// Configure, Panel, Reconnect while replaced, and Leave. A hub that
// publishes no virtual network has no network line, nor one whose chosen
// engine already runs on this machine.
function hubRow(hub) {
  const jobs = hub.jobs || {};
  const software = hub.software ? ' · ' + t('ui.hub_software', { software: hub.software }) : '';
  const extras = [];
  if (hub.is_exit) extras.push(noteLine(t('ui.hub_is_exit')));
  const overlay = hub.overlay || {};
  const hasNetwork = (overlay.networks || []).length > 0
    && !isRunningHere(hub, chosenEngine(hub));
  if (hasNetwork) {
    extras.push(overlayLine(hub));
    const stage = overlayStage(overlay);
    if (stage) extras.push(reasonLine(stage));
    if (overlay.state === 'off' && overlay.error) {
      extras.push(errorLine(wordError(overlay.error)));
    }
  }
  if (hub.last_error) extras.push(errorLine(wordError(hub.last_error)));
  if (isLeaveOnly(hub)) {
    return rowElement({
      tone: hubTone(hub),
      title: hubName(hub),
      word: hubWord(hub),
      stateKey: hubKey(hub),
      mono: hub.gateway_url,
      extras: extras,
      actions: [leaveButton(hub)],
    });
  }
  const actions = [detailsButton(hub), configButton(hub)];
  if (hub.is_panel_allowed) actions.push(panelButton(hub));
  if (hub.connection === 'replaced') {
    const reconnect = document.createElement('button');
    reconnect.type = 'button';
    reconnect.textContent = t('ui.reconnect');
    reconnect.onclick = () => send('/api/session/start', { hub_id: hubKey(hub) });
    actions.push(reconnect);
  }
  actions.push(leaveButton(hub));
  const tags = hubTags(hub);
  return rowElement({
    tone: hubTone(hub),
    title: hubName(hub),
    tags: tags,
    word: tags ? '' : hubWord(hub),
    stateKey: hubKey(hub),
    mono: hub.gateway_url + software,
    extras: extras,
    reason: hub.connection === 'disabled' && !jobs.is_leaving
      ? t('ui.reason.disabled') : '',
    actions: actions,
  });
}

// Panel: opens the hub's panel in the browser through its forward, and is
// the row's indicator while it does; it acts on a connected hub only.
function panelButton(hub) {
  const jobs = hub.jobs || {};
  const button = jobButton(t('ui.hub_panel'), jobs.is_opening_panel ? 'opening' : '');
  if (!jobs.is_opening_panel) {
    button.disabled = hub.connection !== 'connected' || !!jobs.is_leaving
      || !!jobs.is_refreshing;
    button.onclick = () => send('/api/panel/open', { hub_id: hubKey(hub) });
  }
  return button;
}

// A hub that waits on a refused join, or on a hub that no longer knows this
// device: Leave is all it offers.
function isLeaveOnly(hub) {
  return hub.connection === 'waiting' && LEAVE_ONLY_REASONS.indexOf(hub.wait_reason) >= 0;
}

// Leave: arms on the first press, leaves on the second, and is the row's
// indicator while the hub is being left.
function leaveButton(hub) {
  if ((hub.jobs || {}).is_leaving) return jobButton('', 'leaving', 'danger');
  const key = 'leave:' + hubKey(hub);
  return armedButton(key, t('ui.leave'), t('ui.leave_armed'),
    () => send('/api/leave', { hub_id: hubKey(hub) }));
}

// The line for the hub's virtual network: the word for it and the chosen
// engine, then the job's word while one runs, else the state word with the
// address while on.
function overlayLine(hub) {
  const overlay = hub.overlay || {};
  const jobs = hub.jobs || {};
  const state = OVERLAY_STATES.indexOf(overlay.state) >= 0 ? overlay.state : 'off';
  const line = document.createElement('div');
  line.className = 'overlay_line';
  const tone = jobs.overlay_job ? 'pulse' : state === 'on' ? 'ok' : 'off';
  line.appendChild(marker(tone));
  const name = t('ui.overlay') + ' ' + engineTitle(chosenEngine(hub));
  const word = jobs.overlay_job === 'connecting' ? t('ui.overlay.connecting')
    : jobs.overlay_job ? t('ui.job.' + jobs.overlay_job)
      : t('ui.overlay.' + state, { address: overlay.address || '' });
  line.appendChild(document.createTextNode(name + ' · ' + word));
  return line;
}

// The engine a hub's network runs on: the one chosen, else the first the
// hub publishes.
function chosenEngine(hub) {
  const overlay = hub.overlay || {};
  return overlay.network || ((overlay.networks || [])[0] || {}).provider || '';
}

// Whether an engine the client did not start already holds the hub's
// network on this machine.
function isRunningHere(hub, provider) {
  const networks = (hub.overlay || {}).networks || [];
  return networks.some((item) => item.provider === provider && !!item.is_running_here);
}

function engineTitle(provider) {
  return OVERLAY_TITLES[provider] || provider;
}

// The stage a connect is in, as the line's reason: the engine logging in,
// or the console not yet assigning a network.
function overlayStage(overlay) {
  if (overlay.stage !== 'login') return '';
  if (overlay.is_waiting) return t('ui.reason.console_waiting');
  return t('ui.stage.login', { engine: OVERLAY_TITLES[overlay.network] || overlay.network });
}

// Whether a hub's virtual network is not off: on, or a step running on it.
function isNetworkInUse(hub) {
  return (hub.overlay || {}).state === 'on' || !!(hub.jobs || {}).overlay_job;
}

// Why Use cannot act on the engine picked: the hub switched this client
// off, the engine already runs on this machine, or another hub's network
// holds the machine.
function overlayReason(hub, isOtherNetworkInUse, provider) {
  if (hub.connection === 'disabled') return t('ui.reason.disabled');
  if (!isNetworkInUse(hub) && isRunningHere(hub, provider)) {
    return t('ui.reason.overlay_running_here', { engine: engineTitle(provider) });
  }
  const networks = (hub.overlay || {}).networks || [];
  if (isOtherNetworkInUse && networks.length > 0 && !isNetworkInUse(hub)) {
    const chosen = networks.find((item) => item.provider === hub.overlay.network)
      || networks[0];
    return wordCode('overlay_other_network', {
      network: chosen.network || OVERLAY_TITLES[chosen.provider] || chosen.provider,
    });
  }
  return '';
}

// --- Configure: a hub's paths and its virtual network, in a dialog ---

// What a hub's dialog holds when nothing is changed: its paths' switches,
// the chosen engine, whether its network is on or connecting, and whether
// it connects at start.
function savedHubConfig(hub) {
  const overlay = hub.overlay || {};
  const job = (hub.jobs || {}).overlay_job;
  const paths = {};
  for (const path of hub.paths || []) paths[path.path] = path.is_enabled !== false;
  return {
    paths: paths,
    network: chosenEngine(hub),
    is_connected: job === 'connecting' || (overlay.state === 'on' && job !== 'disconnecting'),
    is_auto_connect: !!overlay.is_auto_connect,
  };
}

// Configure: opens the hub's dialog.
function configButton(hub) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'bordered';
  button.textContent = t('ui.configure');
  button.disabled = !!(hub.jobs || {}).is_leaving;
  button.onclick = () => openHubConfigDialog(hub, lastState.hubs || []);
  return button;
}

// Details: opens the hub's page, for a hub out of reach as well.
function detailsButton(hub) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'bordered';
  button.textContent = t('ui.hub_details');
  button.disabled = !!(hub.jobs || {}).is_leaving;
  button.onclick = () => {
    detailHub = hubKey(hub);
    usageView = USAGE_VIEWS[0];
    openTab = HUB_PAGE;
    redraw();
    document.getElementById('content').scrollTop = 0;
  };
  return button;
}

// The hub's dialog: a switch per path with its address, the last one on
// held on; the network's Use, its picker with two engines or more, and Use
// at start, which one hub at a time may have on, none of them while every
// engine already runs on this machine; then Save and Cancel. Its frame is
// lit while it differs from what the client holds.
function openHubConfigDialog(hub, hubs) {
  const saved = savedHubConfig(hub);
  const draft = JSON.parse(JSON.stringify(saved));
  const inUse = hubs.find(isNetworkInUse);
  const isOtherNetworkInUse = !!inUse && hubKey(inUse) !== hubKey(hub);
  const holder = hubs.find((other) => hubKey(other) !== hubKey(hub)
    && !!(other.overlay || {}).is_auto_connect);
  const overlay = document.createElement('div');
  overlay.className = 'overlay';
  const modal = document.createElement('div');
  modal.className = 'card modal hub_config';
  const close = () => { closeDialog(overlay); redraw(); };

  function render() {
    const scrolled = modalBodyScroll(modal);
    clearChildren(modal);
    const isChanged = JSON.stringify(saved) !== JSON.stringify(draft);
    modal.classList.toggle('dirty', isChanged);
    modal.appendChild(dialogTitle(t('ui.configure'), hubName(hub)));
    const body = modalBody(modal);
    body.appendChild(sectionLabel(t('ui.config.paths')));
    const paths = hub.paths || [];
    const onCount = paths.filter((path) => draft.paths[path.path]).length;
    for (const path of paths) {
      const isOn = !!draft.paths[path.path];
      const isLast = isOn && onCount === 1;
      body.appendChild(configLine(flagSwitch(t('ui.through.' + path.path), isOn, !isLast,
        () => { draft.paths[path.path] = !isOn; render(); }),
      path.address || '', isLast ? t('ui.reason.last_path') : ''));
    }
    const networks = (hub.overlay || {}).networks || [];
    const isAllRunningHere = networks.every((item) => !!item.is_running_here);
    if (networks.length > 0 && !isAllRunningHere) {
      body.appendChild(sectionLabel(t('ui.overlay')));
      const reason = overlayReason(hub, isOtherNetworkInUse, draft.network);
      const connect = flagSwitch(t('ui.network_connect'), draft.is_connected,
        !reason && !(hub.jobs || {}).is_leaving,
        () => { draft.is_connected = !draft.is_connected; render(); });
      body.appendChild(configLine(connect, enginePicker(hub, draft, render), reason));
      body.appendChild(configLine(flagSwitch(t('ui.config.auto_connect'),
        draft.is_auto_connect, !holder,
        () => { draft.is_auto_connect = !draft.is_auto_connect; render(); }),
      '', holder ? t('ui.reason.auto_connect_other', { hub: hubName(holder) }) : ''));
    }
    const actions = document.createElement('div');
    actions.className = 'form_actions';
    const save = document.createElement('button');
    save.type = 'button';
    save.className = 'commit';
    save.textContent = t('ui.save');
    save.disabled = !isChanged;
    save.onclick = () => { close(); saveHubConfig(hub, saved, draft); };
    const cancel = document.createElement('button');
    cancel.type = 'button';
    cancel.className = 'ghost';
    cancel.textContent = t('ui.cancel');
    cancel.onclick = close;
    actions.appendChild(cancel);
    actions.appendChild(save);
    modal.appendChild(actions);
    body.scrollTop = scrolled;
  }

  render();
  overlay.appendChild(modal);
  overlay.onclick = (event) => { if (event.target === overlay) close(); };
  openDialog(overlay);
}

// One line of the dialog: its switch, then what stands beside it (an
// address, a picker or an engine's name), then the reason it cannot act.
function configLine(control, beside, reason) {
  const line = document.createElement('div');
  line.className = 'config_line';
  line.appendChild(control);
  if (typeof beside !== 'string') {
    line.appendChild(beside);
  } else if (beside) {
    const text = document.createElement('span');
    text.className = 'sub';
    text.textContent = beside;
    line.appendChild(text);
  }
  if (reason) line.appendChild(reasonLine(reason));
  return line;
}

// The engine picker with two engines or more, which picks only while the
// network is off with no step running, an engine already running on this
// machine greyed; with one engine, its name.
function enginePicker(hub, draft, onPick) {
  const overlay = hub.overlay || {};
  const networks = overlay.networks || [];
  if (networks.length < 2) return engineTitle(chosenEngine(hub));
  const jobs = hub.jobs || {};
  const isLocked = overlay.state !== 'off' || !!jobs.overlay_job
    || hub.connection === 'disabled' || !!jobs.is_leaving;
  const options = networks.map((network) => ({
    value: network.provider,
    label: engineTitle(network.provider),
    is_disabled: !!network.is_running_here,
    title: network.is_running_here
      ? t('ui.reason.overlay_running_here', { engine: engineTitle(network.provider) }) : '',
  }));
  const wrap = picker('overlay_' + hubKey(hub), options, draft.network, (provider) => {
    draft.network = provider;
    onPick();
  }, isLocked);
  wrap.classList.add('overlay_pick');
  wrap.title = t('ui.overlay_pick');
  return wrap;
}

// Save: the switches of the paths and of Connect at start in one request,
// then the engine, then Connect as the step it asks for; the row's network
// line shows the step.
async function saveHubConfig(hub, saved, draft) {
  const key = hubKey(hub);
  const job = (hub.jobs || {}).overlay_job;
  if (JSON.stringify(saved.paths) !== JSON.stringify(draft.paths)
    || saved.is_auto_connect !== draft.is_auto_connect) {
    await send('/api/hub/config',
      { hub_id: key, paths: draft.paths, is_auto_connect: draft.is_auto_connect });
  }
  if (saved.network !== draft.network) {
    await send('/api/overlay/pick', { hub_id: key, provider: draft.network });
  }
  if (saved.is_connected !== draft.is_connected) {
    const route = draft.is_connected ? '/api/overlay/connect'
      : job === 'connecting' ? '/api/overlay/cancel' : '/api/overlay/disconnect';
    await send(route, { hub_id: key });
  }
}

// A dialog's one scrolling part, between its title and its buttons, which
// stay in view: the dialog itself never scrolls.
function modalBody(modal) {
  const body = document.createElement('div');
  body.className = 'modal_body';
  modal.appendChild(body);
  return body;
}

// How far a dialog's scrolling part is scrolled, kept across a redraw.
function modalBodyScroll(modal) {
  const body = modal.querySelector('.modal_body');
  return body ? body.scrollTop : 0;
}

// A dialog's title, the grey label of a panel over its rule, and what the
// dialog acts on beside it in mono: the AI page's gateway address, a hub's
// name, a share's name, an app's machine.
function dialogTitle(title, subject) {
  const heading = document.createElement('div');
  heading.className = 'panel_title';
  heading.textContent = title;
  const beside = document.createElement('small');
  beside.textContent = subject;
  heading.appendChild(beside);
  return heading;
}

// A section's small uppercase label, as About's groups wear it.
function sectionLabel(text) {
  const label = document.createElement('div');
  label.className = 'section_label';
  label.textContent = text;
  return label;
}

// The row that is always there: paste a link, join one more hub.
function joinRow() {
  const body = document.createElement('div');
  const line = document.createElement('div');
  line.className = 'row';
  const input = document.createElement('input');
  input.placeholder = 'neutrino://enroll/...';
  input.value = joinDraft;
  input.oninput = () => { joinDraft = input.value; };
  input.onkeydown = (e) => { if (e.key === 'Enter') join(); };
  input.onblur = settle;
  const button = jobButton(t('ui.join'), isJoining ? 'joining' : '');
  button.onclick = join;
  function join() {
    if (isJoining) return;
    isJoining = true;
    joinError = null;
    redraw();
    api('/api/join', { link: input.value }).then((reply) => {
      isJoining = false;
      joinError = reply && reply.error ? reply.error : null;
      if (!joinError) joinDraft = '';
      if (reply && !reply.code) { lastSerialized = JSON.stringify(reply); draw(reply); }
    });
  }
  line.appendChild(input);
  line.appendChild(button);
  body.appendChild(line);
  return rowElement({
    tone: 'off',
    title: t('ui.add_hub'),
    word: t('ui.paste_hint'),
    extras: [body],
    error: joinError ? wordCode(joinError.code, joinError.params) : '',
  });
}

function entriesOf(state, hub, type) {
  return (state.services || []).filter(
    (entry) => entry.hub_id === hub.hub_id && entry.type === type);
}

// The line a panel carries while no hub has anything of its kind.
function emptyRow(line) {
  const row = document.createElement('div');
  row.className = 'feat';
  const body = document.createElement('div');
  body.className = 'body';
  body.appendChild(noteLine(line));
  row.appendChild(body);
  return row;
}

function panelCard(title, isDirty) {
  const card = document.createElement('div');
  card.className = isDirty ? 'card dirty' : 'card';
  const heading = document.createElement('div');
  heading.className = 'panel_title';
  heading.textContent = title;
  card.appendChild(heading);
  return card;
}

// --- a hub's Details: its connection, today's usage, its paths, the test ---

// The paths in the order a round ranks them, best first.
const PATH_ORDER = ['lan', 'direct', 'ddns', 'netbird', 'easytier', 'tailscale', 'frps',
  'sakurafrp', 'openfrp', 'chmlfrp', 'cloudflare', 'ssh_relay'];
// What a path did in a round or a test, as the core names it.
const PATH_RESULTS = ['won', 'closed', 'no_answer', 'refused', 'switched_off'];
// The steps a path of a running test goes through.
const TEST_STAGES = ['waiting', 'handshake', 'idle', 'download', 'upload', 'done'];
// The traffic a test may spend per path, in MB, and the first choice.
const TEST_TRAFFIC_MB = [1, 10, 100];
const TEST_TRAFFIC_DEFAULT_MB = 10;
// The features today's usage counts, in the order the core names them.
const USAGE_FEATURES = ['apps', 'desktops', 'files', 'ai', 'terminals', 'panel'];
// The views of Today's usage, one tab each.
const USAGE_VIEWS = ['feature', 'app', 'path'];
// The bounds of What it suits, good then usable, per measure.
const FIT_TERMINAL_P95_MS = [100, 250];
const FIT_WEB_P95_MS = [80, 200];
const FIT_WEB_DOWN_MBPS = [10, 3];
const FIT_DESKTOP_DOWN_MBPS = [20, 8];
const FIT_DESKTOP_LOADED_MS = [120, 300];
const FIT_FILES_DOWN_MBPS = [50, 10];
// The grades, best first, and the dot each wears.
const FIT_GRADES = ['good', 'usable', 'poor'];
const FIT_TONES = { good: 'ok', usable: 'wait', poor: 'bad' };
// The three colours of the charts' series, from the stylesheet.
const SERIES = ['var(--color-series-1)', 'var(--color-series-2)', 'var(--color-series-3)'];
const SERIES_QUIET = 'var(--color-text-muted)';
// The room a bar leaves at its track's end for its bytes.
const BAR_VALUE_ROOM_PX = 76;
const BYTE_UNITS = ['B', 'KB', 'MB', 'GB', 'TB'];
const EMPTY_VALUE = '—';

// The view of Today's usage chosen; By feature as Details opens.
let usageView = USAGE_VIEWS[0];
// The traffic picked for each hub's next test, by hub key.
const testTraffic = {};

function detailHubOf(state) {
  if (!state) return null;
  return (state.hubs || []).find((hub) => hubKey(hub) === detailHub) || null;
}

// The page: the connection, today's usage while connected, the paths of the
// last round and the performance test.
function drawHubDetails(state, hub) {
  const page = document.createElement('div');
  page.className = 'details_page';
  const isConnected = hub.connection === 'connected';
  page.appendChild(connectionCard(hub, isConnected));
  if (isConnected) page.appendChild(usageCard(hub));
  page.appendChild(pathsCard(hub));
  page.appendChild(testCard(hub, isConnected));
  return page;
}

// A card of the page: its title, then what stands beside the title.
function detailCard(title, aside) {
  const card = document.createElement('div');
  card.className = 'card detail_card';
  const head = document.createElement('div');
  head.className = 'detail_head';
  const name = document.createElement('span');
  name.className = 'detail_title';
  name.textContent = title;
  head.appendChild(name);
  if (aside) head.appendChild(aside);
  card.appendChild(head);
  return card;
}

function noteText(text) {
  const note = document.createElement('span');
  note.className = 'detail_note';
  note.textContent = text;
  return note;
}

// The hub's dot and state line as its row on the Hubs page draws them; a
// waiting hub's countdown ticks here as there.
function stateMark(hub) {
  const mark = document.createElement('span');
  mark.className = 'detail_state';
  mark.dataset.stateLine = hubKey(hub);
  mark.appendChild(marker(hubTone(hub)));
  const tags = hubTags(hub);
  const line = document.createElement('span');
  if (tags) {
    line.textContent = tags.join(' · ');
  } else {
    line.className = 'state_line';
    line.textContent = hubWord(hub);
  }
  mark.appendChild(line);
  return mark;
}

// Connection: the path, the round trip, how long, and the session's bytes,
// over the last 10 minutes of heartbeats; for a hub out of reach, when it
// was last connected and how. The hub's error line is its row's.
function connectionCard(hub, isConnected) {
  const card = detailCard(t('ui.details.connection'), stateMark(hub));
  const stats = document.createElement('div');
  stats.className = 'stats';
  const now = Date.now() / 1000;
  if (isConnected) {
    stats.appendChild(stat(t('ui.details.path'), pathTitle(hub, hub.reached_through)));
    const isMeasured = typeof hub.rtt_ms === 'number';
    stats.appendChild(stat(t('ui.details.rtt'),
      isMeasured ? fmtNumber(hub.rtt_ms) : EMPTY_VALUE, isMeasured ? 'ms' : ''));
    stats.appendChild(stat(t('ui.details.connected_for'), typeof hub.connected_at === 'number'
      ? durationWords(now - hub.connected_at) : EMPTY_VALUE));
    stats.appendChild(byteStat(t('ui.details.session_up'), hub.session_up_bytes));
    stats.appendChild(byteStat(t('ui.details.session_down'), hub.session_down_bytes));
  } else {
    stats.appendChild(stat(t('ui.details.last_connected'), typeof hub.last_connected_at === 'number'
      ? agoWords(now - hub.last_connected_at) : t('ui.details.never')));
    stats.appendChild(stat(t('ui.details.last_path'),
      hub.reached_through ? pathTitle(hub, hub.reached_through) : EMPTY_VALUE));
  }
  card.appendChild(stats);
  if (hub.last_error) card.appendChild(errorLine(wordError(hub.last_error)));
  const history = hub.rtt_history || [];
  if (isConnected && history.length > 1) card.appendChild(rttChart(history, now));
  return card;
}

// One figure: its label, its value, and the unit after it.
function stat(label, value, unit) {
  const box = document.createElement('div');
  box.className = 'stat';
  const name = document.createElement('span');
  name.textContent = label;
  const figure = document.createElement('b');
  figure.textContent = value;
  if (unit) {
    const small = document.createElement('small');
    small.textContent = unit;
    figure.appendChild(small);
  }
  box.appendChild(name);
  box.appendChild(figure);
  return box;
}

function byteStat(label, bytes) {
  const [value, unit] = byteParts(bytes);
  return stat(label, value, unit);
}

// A path's word, with its node, its link or its IP version after it.
function pathTitle(hub, path) {
  const word = THROUGH_WAYS.indexOf(path) >= 0 ? t('ui.through.' + path) : path;
  const entry = (hub.paths || []).find((each) => each.path === path);
  const detail = entry ? pathDetail(entry) : '';
  return detail ? word + ' · ' + detail : word;
}

function pathDetail(entry) {
  if (entry.node) return entry.node;
  if (entry.link === 'p2p' || entry.link === 'relayed') return t('ui.link.' + entry.link);
  if (entry.path === 'direct' && (entry.ip_version === 4 || entry.ip_version === 6)) {
    return t('ui.ip.' + entry.ip_version);
  }
  return '';
}

function pathWord(path) {
  return THROUGH_WAYS.indexOf(path) >= 0 ? t('ui.through.' + path) : path;
}

// Today's usage: the bytes by feature, by app or by path under three tabs,
// the largest first.
function usageCard(hub) {
  const card = detailCard(t('ui.details.usage'), noteText(t('ui.details.usage_note')));
  const usage = hub.usage_today || {};
  card.appendChild(viewTabs(USAGE_VIEWS.map((view) => [view, t('ui.details.by_' + view)]),
    usageView, (view) => { usageView = view; redraw(); }));
  card.appendChild(barChart(usageRows(usage, usageView), usageView === 'app'));
  return card;
}

// The bars of one view of Today's usage: each app as `<app> · <machine>`,
// or the app alone where the hub names no machine, each path that carried
// any, or every feature.
function usageRows(usage, view) {
  if (view === 'app') {
    return (usage.apps || []).map((app) => ({
      label: app.machine ? app.name + ' · ' + app.machine : app.name,
      value: Number(app.bytes) || 0,
    }));
  }
  if (view === 'path') {
    const paths = usage.paths || {};
    return PATH_ORDER.filter((path) => Number(paths[path]) > 0)
      .map((path) => ({ label: pathWord(path), value: Number(paths[path]) }));
  }
  const features = usage.features || {};
  return USAGE_FEATURES.map((feature) => (
    { label: t('ui.feature.' + feature), value: Number(features[feature]) || 0 }));
}

// A row of tabs over one view of several, as the panel's AI tools tabs: the
// chosen tab in the text colour over the accent line.
function viewTabs(tabs, chosen, onPick) {
  const bar = document.createElement('div');
  bar.className = 'view_tabs';
  bar.setAttribute('role', 'tablist');
  for (const [key, label] of tabs) {
    const tab = document.createElement('button');
    tab.type = 'button';
    tab.className = key === chosen ? 'view_tab on' : 'view_tab';
    tab.setAttribute('role', 'tab');
    tab.setAttribute('aria-selected', String(key === chosen));
    tab.textContent = label;
    tab.onclick = () => onPick(key);
    bar.appendChild(tab);
  }
  return bar;
}

// Paths: every path the hub has, with what it did in the last round.
function pathsCard(hub) {
  const note = typeof hub.last_round_at === 'number'
    ? noteText(t('ui.details.last_round', { time: clockTime(hub.last_round_at) })) : null;
  const card = detailCard(t('ui.details.paths'), note);
  card.appendChild(resultTable(hub, hub.paths || []));
  return card;
}

// A table of paths and what each did: its word with its address under it,
// the result with its dot, and the handshake's time.
function resultTable(hub, rows) {
  const table = dataTable([
    [t('ui.details.col_path'), ''], [t('ui.details.col_result'), ''],
    [t('ui.details.col_handshake'), 'num'],
  ]);
  for (const row of rows) {
    const entry = (hub.paths || []).find((each) => each.path === row.path) || {};
    const path = document.createElement('div');
    path.textContent = pathTitle(hub, row.path);
    const address = document.createElement('div');
    address.className = 'sub';
    address.textContent = entry.address || '';
    path.appendChild(address);
    tableRow(table.body, [
      [path, ''], [resultMark(row.result), ''], [msText(row.handshake_ms), 'num'],
    ]);
  }
  return table.wrap;
}

// What a path did, as its dot and its word; the round's winner carries its tag.
function resultMark(result) {
  const mark = document.createElement('span');
  mark.className = 'result';
  if (PATH_RESULTS.indexOf(result) < 0) {
    mark.textContent = EMPTY_VALUE;
    return mark;
  }
  mark.appendChild(marker(resultTone(result)));
  mark.appendChild(document.createTextNode(t('ui.path_result.' + result)));
  if (result === 'won') mark.appendChild(badge(t('ui.path_result.won_tag')));
  return mark;
}

function resultTone(result) {
  if (result === 'won' || result === 'closed') return 'ok';
  if (result === 'no_answer' || result === 'refused') return 'bad';
  return 'off';
}

// A table in a box of its own, which scrolls sideways where the card is too
// narrow; the columns as [header, class, unit], the unit under the header.
function dataTable(columns) {
  const wrap = document.createElement('div');
  wrap.className = 'table_wrap';
  const table = document.createElement('table');
  table.className = 'data_table';
  const head = document.createElement('thead');
  const line = document.createElement('tr');
  for (const [title, className, unit] of columns) {
    const cell = document.createElement('th');
    if (className) cell.className = className;
    cell.textContent = title;
    if (unit) {
      const small = document.createElement('small');
      small.textContent = unit;
      cell.appendChild(small);
    }
    line.appendChild(cell);
  }
  head.appendChild(line);
  table.appendChild(head);
  const body = document.createElement('tbody');
  table.appendChild(body);
  wrap.appendChild(table);
  return { wrap: wrap, body: body };
}

// One row of a table: each cell a text or an element, with its class.
function tableRow(body, cells) {
  const line = document.createElement('tr');
  for (const [content, className] of cells) {
    const cell = document.createElement('td');
    if (className) cell.className = className;
    if (typeof content === 'string') cell.textContent = content;
    else cell.appendChild(content);
    line.appendChild(cell);
  }
  body.appendChild(line);
  return line;
}

// The performance test: what it measures, the traffic picker and Start test,
// the bars of a test that runs, then the last test's results.
function testCard(hub, isConnected) {
  const test = hub.test || null;
  const run = hub.test_run || null;
  const jobs = hub.jobs || {};
  const key = hubKey(hub);
  const note = test && typeof test.finished_at === 'number' ? noteText(t('ui.test.last', {
    date: dateTime(test.finished_at),
    count: (test.paths || []).length,
    duration: durationWords(test.finished_at - test.started_at),
  })) : null;
  const card = detailCard(t('ui.test.title'), note);
  const bar = document.createElement('div');
  bar.className = 'test_bar';
  const steps = document.createElement('span');
  steps.className = 'sub';
  steps.textContent = isConnected ? t('ui.test.steps') : t('ui.test.reach_only');
  bar.appendChild(steps);
  const controls = document.createElement('div');
  controls.className = 'test_controls';
  const traffic = () => testTraffic[key] || (test && test.traffic_mb) || TEST_TRAFFIC_DEFAULT_MB;
  if (isConnected) {
    const options = TEST_TRAFFIC_MB.map((mb) => ({
      value: String(mb), label: t('ui.test.traffic', { mb: mb }),
    }));
    const pick = picker('test_traffic_' + key, options, String(traffic()),
      (value) => { testTraffic[key] = Number(value); }, !!jobs.is_testing);
    pick.classList.add('test_traffic');
    controls.appendChild(pick);
  }
  const start = jobButton(t('ui.test.start'), jobs.is_testing ? 'testing' : '');
  if (!jobs.is_testing) {
    start.disabled = !!jobs.is_leaving;
    start.onclick = () => send('/api/test/start',
      { hub_id: key, traffic_mb: isConnected ? traffic() : 0 });
  }
  controls.appendChild(start);
  bar.appendChild(controls);
  card.appendChild(bar);
  if (run) card.appendChild(testProgress(hub, run));
  if (test && test.is_reach_only) card.appendChild(resultTable(hub, test.paths || []));
  else if (test) card.appendChild(testResults(hub, test));
  return card;
}

// A test that runs: one bar per path, with the step it is in.
function testProgress(hub, run) {
  const list = document.createElement('div');
  list.className = 'test_progress';
  for (const path of run.paths || []) {
    const row = document.createElement('div');
    row.className = 'progress_row';
    const label = document.createElement('span');
    label.textContent = pathWord(path.path);
    const track = document.createElement('div');
    track.className = 'progress_track';
    const fill = document.createElement('i');
    fill.style.width = Math.round(Math.max(0, Math.min(1, Number(path.progress) || 0)) * 100) + '%';
    track.appendChild(fill);
    const stage = document.createElement('span');
    stage.className = 'sub';
    stage.textContent = TEST_STAGES.indexOf(path.stage) >= 0 ? t('ui.test.stage.' + path.stage) : '';
    row.appendChild(label);
    row.appendChild(track);
    row.appendChild(stage);
    list.appendChild(row);
  }
  return list;
}

// A full test's results: the summary table, the three charts of the paths
// whose handshake completed and whose round trips did not all time out, What
// it suits, and Export JSON and Export HTML.
function testResults(hub, test) {
  const box = document.createElement('div');
  box.className = 'test_results';
  const limit = test.round_trip_timeout_ms;
  box.appendChild(summaryTable(hub, test));
  const measured = (test.paths || []).filter((path) => path.result === 'closed'
    && !isAllTimedOut(path));
  if (measured.length > 0) {
    const charts = document.createElement('div');
    charts.className = 'charts';
    charts.appendChild(speedChart(measured));
    charts.appendChild(spreadChart(measured, limit));
    charts.appendChild(loadedChart(measured, limit));
    box.appendChild(charts);
    box.appendChild(fitTable(measured, limit));
  }
  const actions = document.createElement('div');
  actions.className = 'form_actions';
  const exportButton = document.createElement('button');
  exportButton.type = 'button';
  exportButton.className = 'bordered';
  exportButton.textContent = t('ui.test.export');
  exportButton.onclick = () => api('/api/test/export', { hub_id: hubKey(hub) });
  actions.appendChild(exportButton);
  const htmlButton = document.createElement('button');
  htmlButton.type = 'button';
  htmlButton.className = 'bordered';
  htmlButton.textContent = t('ui.test.export_html');
  htmlButton.onclick = () => api('/api/test/export_html',
    { hub_id: hubKey(hub), page: reportPage(hub, Date.now() / 1000) });
  actions.appendChild(htmlButton);
  box.appendChild(actions);
  return box;
}

// What the HTML report draws beside the test's report: the hub's Details as
// this page shows them at the moment given, with no hub name, address, port
// or machine name. A hub that is not connected has its state word alone,
// without a refusal's wording or the countdown.
function reportPage(hub, now) {
  const isConnected = hub.connection === 'connected';
  const tags = hubTags(hub);
  const test = hub.test || {};
  const usage = hub.usage_today || {};
  const time = (value) => (typeof value === 'number' ? value : null);
  return {
    language: language,
    made_at: now,
    state: tags ? tags.join(' · ') : hubWord(hub).split(' · ')[0],
    tone: hubTone(hub),
    is_connected: isConnected,
    reached_through: hub.reached_through || '',
    rtt_ms: time(hub.rtt_ms),
    connected_at: time(hub.connected_at),
    session_up_bytes: Number(hub.session_up_bytes) || 0,
    session_down_bytes: Number(hub.session_down_bytes) || 0,
    last_connected_at: time(hub.last_connected_at),
    rtt: (hub.rtt_history || []).map((beat) => time(beat.rtt_ms)),
    usage: isConnected ? {
      features: usage.features || {},
      apps: (usage.apps || []).map((app) => ({ name: app.name, bytes: app.bytes })),
      paths: usage.paths || {},
    } : null,
    paths: (hub.paths || []).map((entry) => ({
      path: entry.path, node: entry.node || '', link: entry.link || '',
      ip_version: entry.ip_version || 0, result: entry.result || '',
      handshake_ms: time(entry.handshake_ms),
    })),
    last_round_at: time(hub.last_round_at),
    test_started_at: time(test.started_at),
    test_finished_at: time(test.finished_at),
  };
}

// Every number the charts draw, one row per path; a path whose handshake
// failed shows its result across the numbers, and one whose every round
// trip timed out says so across the numbers after the handshake.
function summaryTable(hub, test) {
  const limit = test.round_trip_timeout_ms;
  const table = dataTable([
    [t('ui.details.col_path'), ''], [t('ui.details.col_handshake'), 'num', 'ms'],
    ['p50', 'num', 'ms'], ['p95', 'num', 'ms'], ['p99', 'num', 'ms'],
    [t('ui.test.col_jitter'), 'num', 'ms'], [t('ui.test.col_timeouts'), 'num', '%'],
    [t('ui.test.col_down'), 'num', 'Mbit/s'], [t('ui.test.col_up'), 'num', 'Mbit/s'],
    [t('ui.test.col_down_loss'), 'num', '%'], [t('ui.test.col_up_loss'), 'num', '%'],
    [t('ui.test.col_loaded_down'), 'num', 'ms'], [t('ui.test.col_loaded_up'), 'num', 'ms'],
  ]);
  for (const path of test.paths || []) {
    if (path.result !== 'closed') {
      const line = tableRow(table.body, [[pathTitle(hub, path.path), ''], [resultMark(path.result), '']]);
      line.lastChild.colSpan = 12;
      continue;
    }
    if (isAllTimedOut(path)) {
      const line = tableRow(table.body, [[pathTitle(hub, path.path), ''],
        [fmtNumber(path.handshake_ms), 'num'], [t('ui.test.all_timed_out'), '']]);
      line.lastChild.colSpan = 11;
      continue;
    }
    const loaded = path.loaded_rtt_p95_ms || {};
    tableRow(table.body, [
      [pathTitle(hub, path.path), ''],
      [fmtNumber(path.handshake_ms), 'num'],
      [rttFigure(path.rtt_p50_ms, limit), 'num'], [rttFigure(path.rtt_p95_ms, limit), 'num'],
      [rttFigure(path.rtt_p99_ms, limit), 'num'], [fmtNumber(path.jitter_ms), 'num'],
      [fmtNumber(path.timeout_pct), 'num'],
      [fmtNumber(path.down_mbps), 'num'], [fmtNumber(path.up_mbps), 'num'],
      [fmtNumber(path.down_loss_pct), 'num'], [fmtNumber(path.up_loss_pct), 'num'],
      [rttFigure(loaded.download, limit), 'num'], [rttFigure(loaded.upload, limit), 'num'],
    ]);
  }
  return table.wrap;
}

// Whether every round trip of a tested path timed out.
function isAllTimedOut(path) {
  return path.timeout_pct >= 100;
}

// A round-trip figure of a test: its number, or "> <timeout>" for one past
// the test's timeout, which `test` holds as null.
function rttFigure(value, limit) {
  return value === null ? '> ' + limit : fmtNumber(value);
}

// A round-trip figure with its unit, as the tooltips and What it suits say it.
function rttText(value, limit) {
  return value === null ? '> ' + limit + ' ms' : msText(value);
}

// Speed: down and up on one log scale, joined by a line.
function speedChart(paths) {
  return plotChart(t('ui.test.speed'), t('ui.test.speed_note'), [
    { label: t('ui.test.col_down'), color: SERIES[0], shape: 'dot' },
    { label: t('ui.test.col_up'), color: SERIES[1], shape: 'dot' },
  ], paths.map((path) => ({
    label: pathWord(path.path),
    marks: [
      { kind: 'span', from: path.down_mbps, to: path.up_mbps },
      { kind: 'dot', at: path.up_mbps, color: SERIES[1] },
      { kind: 'dot', at: path.down_mbps, color: SERIES[0] },
    ],
    tip: [
      [SERIES[0], unitText(path.down_mbps, 'Mbit/s'), t('ui.test.col_down')],
      [SERIES[1], unitText(path.up_mbps, 'Mbit/s'), t('ui.test.col_up')],
    ],
  })));
}

// Round-trip spread: a bar from p50 to p99, p95 a tick on it.
function spreadChart(paths, limit) {
  return plotChart(t('ui.test.spread'), t('ui.test.spread_note'), [
    { label: 'p50', color: SERIES[0], shape: 'dot' },
    { label: 'p95', color: SERIES[0], shape: 'tick' },
    { label: 'p99', color: SERIES_QUIET, shape: 'dot' },
  ], paths.map((path) => ({
    label: pathWord(path.path),
    marks: [
      { kind: 'span', from: path.rtt_p50_ms, to: path.rtt_p99_ms, isWash: true },
      { kind: 'tick', at: path.rtt_p95_ms, color: SERIES[0] },
      { kind: 'dot', at: path.rtt_p50_ms, color: SERIES[0] },
      { kind: 'dot', at: path.rtt_p99_ms, color: SERIES_QUIET },
    ],
    tip: [
      [SERIES[0], rttText(path.rtt_p50_ms, limit), 'p50'],
      [SERIES[0], rttText(path.rtt_p95_ms, limit), 'p95'],
      [SERIES_QUIET, rttText(path.rtt_p99_ms, limit), 'p99'],
    ],
  })), limit);
}

// Round trip under load: the idle p95 and the p95 under download and upload,
// the line between them reaching the edge when one is past the timeout.
function loadedChart(paths, limit) {
  return plotChart(t('ui.test.loaded'), t('ui.test.loaded_note'), [
    { label: t('ui.test.idle'), color: SERIES[0], shape: 'dot' },
    { label: t('ui.test.downloading'), color: SERIES[1], shape: 'dot' },
    { label: t('ui.test.uploading'), color: SERIES[2], shape: 'dot' },
  ], paths.map((path) => {
    const loaded = path.loaded_rtt_p95_ms || {};
    const values = [loaded.idle, loaded.download, loaded.upload];
    const measured = values.filter((value) => typeof value === 'number');
    return {
      label: pathWord(path.path),
      marks: [
        { kind: 'span', from: measured.length ? Math.min(...measured) : null,
          to: values.indexOf(null) >= 0 ? null : Math.max(...measured) },
        { kind: 'dot', at: loaded.idle, color: SERIES[0] },
        { kind: 'dot', at: loaded.download, color: SERIES[1] },
        { kind: 'dot', at: loaded.upload, color: SERIES[2] },
      ],
      tip: [
        [SERIES[0], rttText(loaded.idle, limit), t('ui.test.idle')],
        [SERIES[1], rttText(loaded.download, limit), t('ui.test.downloading')],
        [SERIES[2], rttText(loaded.upload, limit), t('ui.test.uploading')],
      ],
    };
  }), limit);
}

// What it suits: a grade per use, from the bounds client.md fixes.
function fitTable(paths, limit) {
  const table = dataTable([
    [t('ui.details.col_path'), ''], [t('ui.test.fit_terminal'), ''],
    [t('ui.test.fit_web'), ''], [t('ui.test.fit_desktop'), ''], [t('ui.test.fit_files'), ''],
  ]);
  for (const path of paths) {
    const loaded = path.loaded_rtt_p95_ms || {};
    const p95 = [grade(path.rtt_p95_ms, FIT_TERMINAL_P95_MS, false),
      'p95 ' + rttText(path.rtt_p95_ms, limit)];
    const webP95 = [grade(path.rtt_p95_ms, FIT_WEB_P95_MS, false),
      'p95 ' + rttText(path.rtt_p95_ms, limit)];
    const webDown = [grade(path.down_mbps, FIT_WEB_DOWN_MBPS, true), unitText(path.down_mbps, 'Mbit/s')];
    const desktopDown = [grade(path.down_mbps, FIT_DESKTOP_DOWN_MBPS, true), unitText(path.down_mbps, 'Mbit/s')];
    const desktopLoaded = [grade(loaded.download, FIT_DESKTOP_LOADED_MS, false),
      t('ui.test.fit_loaded', { ms: rttFigure(loaded.download, limit) })];
    const files = [grade(path.down_mbps, FIT_FILES_DOWN_MBPS, true), unitText(path.down_mbps, 'Mbit/s')];
    tableRow(table.body, [
      [pathWord(path.path), ''],
      [fitMark(p95), ''],
      [fitMark(worseFit(webP95, webDown)), ''],
      [fitMark(worseFit(desktopDown, desktopLoaded)), ''],
      [fitMark(files), ''],
    ]);
  }
  const chart = document.createElement('div');
  chart.className = 'chart';
  chart.appendChild(chartTitle(t('ui.test.fit'), ''));
  chart.appendChild(table.wrap);
  return chart;
}

// A measure's grade: good within the first bound, usable within the second;
// a figure past the timeout, null, is worse than any bound.
function grade(value, bounds, isHigherBetter) {
  if (typeof value !== 'number') return 'poor';
  const within = (bound) => (isHigherBetter ? value >= bound : value <= bound);
  if (within(bounds[0])) return 'good';
  if (within(bounds[1])) return 'usable';
  return 'poor';
}

// Of a use's two measures, the worse grade with its number, the second on
// a tie.
function worseFit(first, second) {
  return FIT_GRADES.indexOf(first[0]) > FIT_GRADES.indexOf(second[0]) ? first : second;
}

function fitMark(fit) {
  const mark = document.createElement('span');
  mark.className = 'fit';
  mark.appendChild(marker(FIT_TONES[fit[0]]));
  mark.appendChild(document.createTextNode(t('ui.test.grade.' + fit[0])));
  const number = document.createElement('small');
  number.textContent = fit[1];
  mark.appendChild(number);
  return mark;
}

// --- the charts: marks of HTML over a log or linear scale ---

// A chart's title, and the faint line under it.
function chartTitle(title, note) {
  const head = document.createElement('div');
  head.className = 'chart_head';
  const name = document.createElement('div');
  name.className = 'chart_title';
  name.textContent = title;
  head.appendChild(name);
  if (note) head.appendChild(chartNote(note));
  return head;
}

function chartNote(note) {
  const line = document.createElement('div');
  line.className = 'chart_note';
  line.textContent = note;
  return line;
}

// The legend of a chart with two series or more: each series' mark and word.
function legend(series) {
  const keys = document.createElement('div');
  keys.className = 'legend';
  for (const each of series) {
    const item = document.createElement('span');
    const key = document.createElement('i');
    key.className = 'legend_' + each.shape;
    key.style.background = each.color;
    item.appendChild(key);
    item.appendChild(document.createTextNode(each.label));
    keys.appendChild(item);
  }
  return keys;
}

// A log scale over the values given, from the power of ten under the least
// to the one over the most, with a tick at each power.
function logScale(values) {
  const positive = values.filter((value) => typeof value === 'number' && value > 0);
  const least = positive.length ? Math.min(...positive) : 1;
  const most = positive.length ? Math.max(...positive) : 10;
  const low = Math.floor(Math.log10(least));
  let high = Math.ceil(Math.log10(most));
  if (high <= low) high = low + 1;
  const ticks = [];
  for (let power = low; power <= high; power += 1) ticks.push(Math.pow(10, power));
  return {
    ticks: ticks,
    at: (value) => {
      const place = (Math.log10(Math.max(value, ticks[0])) - low) / (high - low);
      return Math.max(0, Math.min(1, place)) * 100;
    },
  };
}

function tickText(value) {
  if (value >= 1000) return (value / 1000) + 'k';
  return String(value);
}

// A chart of one row per path: the path's word, then its marks on one log
// scale, with a grid line at each tick and the ticks under the rows. A
// figure past the timeout, null, stands at the right edge, and the scale
// then reaches the timeout. Each row's tooltip lists every series of the row.
function plotChart(title, note, series, rows, limit) {
  const chart = document.createElement('div');
  chart.className = 'chart';
  chart.appendChild(chartTitle(title, ''));
  chart.appendChild(legend(series));
  const values = [];
  let isBeyond = false;
  for (const row of rows) {
    for (const mark of row.marks) {
      for (const value of [mark.at, mark.from, mark.to]) {
        if (typeof value === 'number') values.push(value);
        if (value === null) isBeyond = true;
      }
    }
  }
  if (isBeyond) values.push(limit);
  const scale = logScale(values);
  const place = (value) => (value === null ? 100 : scale.at(value));
  const isPlaced = (value) => value === null || typeof value === 'number';
  const plot = document.createElement('div');
  plot.className = 'plot';
  for (const row of rows) {
    const line = document.createElement('div');
    line.className = 'plot_row';
    const label = document.createElement('span');
    label.className = 'plot_label';
    label.textContent = row.label;
    line.appendChild(label);
    const track = document.createElement('div');
    track.className = 'plot_track';
    for (const tick of scale.ticks) track.appendChild(gridLine(scale.at(tick)));
    for (const mark of row.marks) {
      if (mark.kind === 'span') {
        if (!isPlaced(mark.from) || !isPlaced(mark.to)) continue;
        const from = place(mark.from);
        const to = place(mark.to);
        const span = document.createElement('i');
        span.className = mark.isWash ? 'plot_span wash' : 'plot_span';
        span.style.left = Math.min(from, to) + '%';
        span.style.width = Math.abs(to - from) + '%';
        track.appendChild(span);
      } else if (mark.at === null) {
        track.appendChild(beyondMark(mark.color));
      } else if (typeof mark.at === 'number') {
        const point = document.createElement('i');
        point.className = mark.kind === 'tick' ? 'plot_tick' : 'plot_dot';
        point.style.left = scale.at(mark.at) + '%';
        point.style.background = mark.color;
        track.appendChild(point);
      }
    }
    line.appendChild(track);
    attachTip(line, row.label, row.tip);
    plot.appendChild(line);
  }
  const axis = document.createElement('div');
  axis.className = 'plot_axis';
  axis.appendChild(document.createElement('span'));
  const ticks = document.createElement('div');
  ticks.className = 'plot_ticks';
  for (const tick of scale.ticks) {
    const text = document.createElement('span');
    text.style.left = scale.at(tick) + '%';
    text.textContent = tickText(tick);
    ticks.appendChild(text);
  }
  axis.appendChild(ticks);
  plot.appendChild(axis);
  chart.appendChild(plot);
  if (note) chart.appendChild(chartNote(note));
  return chart;
}

// A figure past the timeout: a hollow dot and a small arrow pointing right,
// the arrow's tip on the plot's right edge.
function beyondMark(color) {
  const mark = document.createElement('i');
  mark.className = 'plot_beyond';
  mark.style.color = color;
  return mark;
}

function gridLine(left) {
  const line = document.createElement('i');
  line.className = 'plot_grid';
  line.style.left = left + '%';
  return line;
}

// Bars of one series from one baseline, each row's bytes at its bar's end;
// a long list has wider labels and eight rows in view, the rest scrolling.
function barChart(rows, isLongList) {
  const chart = document.createElement('div');
  chart.className = 'chart';
  const list = document.createElement('div');
  list.className = isLongList ? 'bars long_list' : 'bars';
  const most = Math.max(1, ...rows.map((row) => row.value));
  for (const row of rows.slice().sort((a, b) => b.value - a.value)) {
    const line = document.createElement('div');
    line.className = 'bar_row';
    const label = document.createElement('span');
    label.className = 'plot_label';
    label.textContent = row.label;
    const track = document.createElement('div');
    track.className = 'bar_track';
    if (row.value > 0) {
      const bar = document.createElement('i');
      bar.className = 'bar';
      bar.style.width = 'max(2px, calc((100% - ' + BAR_VALUE_ROOM_PX + 'px) * '
        + (row.value / most).toFixed(4) + '))';
      track.appendChild(bar);
    }
    const value = document.createElement('span');
    value.className = 'bar_value';
    value.textContent = fmtBytes(row.value);
    track.appendChild(value);
    line.appendChild(label);
    line.appendChild(track);
    attachTip(line, row.label, [[SERIES[0], fmtBytes(row.value), '']]);
    list.appendChild(line);
  }
  chart.appendChild(list);
  return chart;
}

// The round trip of the last heartbeats as one line on a linear scale from
// 0, a lost heartbeat a gap; the pointer finds the nearest heartbeat.
function rttChart(history, now) {
  const chart = document.createElement('div');
  chart.className = 'chart';
  chart.appendChild(chartTitle(t('ui.details.rtt_chart'), t('ui.details.rtt_chart_note')));
  const values = history.map((beat) => (typeof beat.rtt_ms === 'number' ? beat.rtt_ms : null));
  const measured = values.filter((value) => value !== null);
  const top = niceCeiling(Math.max(1, ...measured));
  const place = (index) => (values.length > 1 ? index / (values.length - 1) * 100 : 0);
  const height = (value) => (1 - value / top) * 100;
  const box = document.createElement('div');
  box.className = 'line_chart';
  const axis = document.createElement('div');
  axis.className = 'line_axis';
  const plot = document.createElement('div');
  plot.className = 'line_plot';
  for (const tick of [top, top / 2, 0]) {
    const text = document.createElement('span');
    text.style.top = height(tick) + '%';
    text.textContent = fmtNumber(tick) + ' ms';
    axis.appendChild(text);
    const grid = document.createElement('i');
    grid.className = 'line_grid';
    grid.style.top = height(tick) + '%';
    plot.appendChild(grid);
  }
  const svg = document.createElementNS(SVG_NAMESPACE, 'svg');
  svg.setAttribute('viewBox', '0 0 1000 1000');
  svg.setAttribute('preserveAspectRatio', 'none');
  let path = '';
  let isOpen = false;
  values.forEach((value, index) => {
    if (value === null) { isOpen = false; return; }
    path += (isOpen ? 'L' : 'M') + (place(index) * 10).toFixed(1) + ' '
      + (height(value) * 10).toFixed(1);
    isOpen = true;
  });
  const line = document.createElementNS(SVG_NAMESPACE, 'path');
  line.setAttribute('d', path);
  line.setAttribute('class', 'line_path');
  svg.appendChild(line);
  plot.appendChild(svg);
  const last = values.length - 1;
  if (values[last] !== null) {
    const dot = document.createElement('i');
    dot.className = 'plot_dot';
    dot.style.left = place(last) + '%';
    dot.style.top = height(values[last]) + '%';
    dot.style.background = SERIES[0];
    plot.appendChild(dot);
  }
  const hair = document.createElement('i');
  hair.className = 'line_hair';
  hair.hidden = true;
  plot.appendChild(hair);
  const nearest = (event) => {
    const rect = plot.getBoundingClientRect();
    const share = rect.width > 0 ? (event.clientX - rect.left) / rect.width : 0;
    return Math.max(0, Math.min(last, Math.round(share * last)));
  };
  const show = (event) => {
    const index = nearest(event);
    hair.hidden = false;
    hair.style.left = place(index) + '%';
    const value = values[index];
    showChartTip(event, agoWords(now - history[index].at),
      [[SERIES[0], value === null ? t('ui.details.lost') : msText(value), '']]);
  };
  plot.dataset.tip = '1';
  plot.addEventListener('pointermove', show);
  plot.addEventListener('pointerdown', show);
  plot.addEventListener('pointerleave', () => { hair.hidden = true; hideChartTip(); });
  box.appendChild(axis);
  box.appendChild(plot);
  chart.appendChild(box);
  return chart;
}

// The least of 1, 2 and 5 times a power of ten that holds the value.
function niceCeiling(value) {
  const power = Math.pow(10, Math.floor(Math.log10(value)));
  for (const step of [1, 2, 5, 10]) {
    if (step * power >= value) return step * power;
  }
  return 10 * power;
}

// --- the charts' one tooltip: the values first, each with its line key ---

let chartTip = null;

function hideChartTip() {
  if (chartTip) chartTip.hidden = true;
}

// The tooltip at the pointer, kept inside the window: a title, then one
// line per series, its value strong.
function showChartTip(event, title, lines) {
  if (!chartTip) {
    chartTip = document.createElement('div');
    chartTip.className = 'chart_tip';
    document.body.appendChild(chartTip);
  }
  clearChildren(chartTip);
  if (title) {
    const head = document.createElement('div');
    head.className = 'tip_title';
    head.textContent = title;
    chartTip.appendChild(head);
  }
  for (const [color, value, label] of lines) {
    const line = document.createElement('div');
    line.className = 'tip_line';
    const key = document.createElement('i');
    key.style.background = color;
    const strong = document.createElement('b');
    strong.textContent = value;
    line.appendChild(key);
    line.appendChild(strong);
    if (label) line.appendChild(document.createTextNode(label));
    chartTip.appendChild(line);
  }
  chartTip.hidden = false;
  const margin = 8;
  const width = chartTip.offsetWidth;
  const height = chartTip.offsetHeight;
  const left = Math.min(event.clientX + 12, window.innerWidth - width - margin);
  const top = event.clientY + 14 + height > window.innerHeight - margin
    ? event.clientY - height - 10 : event.clientY + 14;
  chartTip.style.left = Math.max(margin, left) + 'px';
  chartTip.style.top = Math.max(margin, top) + 'px';
}

// A mark's tooltip: on the pointer's move, on a touch, and on the keyboard's
// focus at the mark.
function attachTip(element, title, lines) {
  element.dataset.tip = '1';
  element.tabIndex = 0;
  element.addEventListener('pointermove', (event) => showChartTip(event, title, lines));
  element.addEventListener('pointerdown', (event) => showChartTip(event, title, lines));
  element.addEventListener('pointerleave', hideChartTip);
  element.addEventListener('focus', () => {
    const rect = element.getBoundingClientRect();
    showChartTip({ clientX: rect.left + rect.width / 2, clientY: rect.bottom }, title, lines);
  });
  element.addEventListener('blur', hideChartTip);
}

// A touch outside every mark, or a scroll, takes the tooltip away.
document.addEventListener('pointerdown', (event) => {
  const target = event.target;
  if (!target || !target.closest || !target.closest('[data-tip]')) hideChartTip();
}, true);
document.addEventListener('scroll', hideChartTip, true);

// --- the numbers, the bytes and the times of the Details page ---

// A number as the page writes it: one decimal under 10, whole above.
function fmtNumber(value) {
  if (typeof value !== 'number' || !isFinite(value)) return EMPTY_VALUE;
  if (Math.abs(value) >= 10) return String(Math.round(value));
  return value.toFixed(1).replace(/\.0$/, '');
}

function msText(value) {
  return unitText(value, 'ms');
}

function unitText(value, unit) {
  return typeof value === 'number' ? fmtNumber(value) + ' ' + unit : EMPTY_VALUE;
}

// Bytes in decimal units, as [number, unit].
function byteParts(bytes) {
  let value = Math.max(0, Number(bytes) || 0);
  let unit = 0;
  while (value >= 1000 && unit < BYTE_UNITS.length - 1) {
    value /= 1000;
    unit += 1;
  }
  return [unit === 0 ? String(Math.round(value)) : fmtNumber(value), BYTE_UNITS[unit]];
}

function fmtBytes(bytes) {
  return byteParts(bytes).join(' ');
}

// A length of time: hours and minutes, minutes and seconds, or seconds.
function durationWords(seconds) {
  const total = Math.max(0, Math.round(seconds));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const rest = total % 60;
  if (hours > 0) return t('ui.time.h_min', { h: hours, min: minutes });
  if (minutes > 0 && rest > 0) return t('ui.time.min_s', { min: minutes, s: rest });
  if (minutes > 0) return t('ui.time.min', { min: minutes });
  return t('ui.time.s', { s: rest });
}

// How long ago a moment was, in its largest whole unit.
function agoWords(seconds) {
  if (seconds < 60) return t('ui.time.just_now');
  if (seconds < 3600) return t('ui.time.minutes_ago', { n: Math.floor(seconds / 60) });
  if (seconds < 86400) return t('ui.time.hours_ago', { n: Math.floor(seconds / 3600) });
  return t('ui.time.days_ago', { n: Math.floor(seconds / 86400) });
}

function clockTime(at) {
  return new Date(at * 1000).toLocaleTimeString(language,
    { hour: '2-digit', minute: '2-digit' });
}

function dateTime(at) {
  return new Date(at * 1000).toLocaleString(language,
    { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

// --- the entries of the service pages ---

// Which hub, which of its machines and which module an entry comes from; a
// hub that names no machine leaves the address the entry points at.
function providerLine(hub, entry) {
  const device = entry.device_name || entryHost(entry);
  return t('ui.provided_by', { hub: hubName(hub), device: device, module: entryModule(entry) });
}

// The module titles an origin code stands for, as the hub's panel titles its
// modules; the titles it translates are worded in the page's language.
const ENTRY_MODULES = {
  gitea_module: 'Gitea', vscode_module: 'VS Code', code_server_module: 'code-server',
  cloudcli_module: 'CloudCLI', codeg_module: 'Codeg', dsh_module: 'DeepSeek Harness',
  codebuddy_code_module: 'CodeBuddy Code',
  kimi_code_module: 'Kimi Code',
  openidea_module: 'OpenIDEA',
};
const ENTRY_MODULE_KEYS = {
  ai_gateway: 'ui.module_ai_gateway',
  samba_module: 'ui.module_title.samba',
  siyuan_module: 'ui.module_title.siyuan',
  device_share: 'ui.module_title.remote_desktop',
};

// The module an entry comes from, by its origin code: a container by its
// image, without the registry or the path in front; a hand-declared record,
// and an entry from a hub that sends no code, by its own title.
function entryModule(entry) {
  const code = entry.description_code;
  if (ENTRY_MODULE_KEYS[code]) return t(ENTRY_MODULE_KEYS[code]);
  if (code === 'container') {
    const image = (entry.description_params || {}).image || '';
    return image.split('/').pop() || entry.title;
  }
  return ENTRY_MODULES[code] || entry.title;
}

// The host an entry's payload points at, wherever its type keeps it.
function entryHost(entry) {
  const payload = entry.payload || {};
  const url = payload.url || payload.endpoint;
  if (url) {
    const match = /^[a-z][a-z0-9+.-]*:\/\/(\[[^\]]+\]|[^/:?#]+)/i.exec(url);
    return match ? match[1] : url;
  }
  return payload.host || '';
}

// The work on an entry: its own job, else its hub's refresh.
function entryWork(hub, entry) {
  if (entry.job) return entry.job;
  return isRefreshing(hub) ? 'refreshing' : '';
}

// Whether an entry is unhealthy: only a health of false is. An entry with
// empty health, a record no probe has reached, is not.
function isUnhealthy(entry) {
  return entry.is_healthy === false;
}

// An entry's dot: amber pulsing while work runs on it, amber unhealthy,
// green otherwise.
function entryTone(hub, entry) {
  if (entryWork(hub, entry)) return 'pulse';
  return isUnhealthy(entry) ? 'wait' : 'ok';
}

// An entry's state word: the work running on it, else unhealthy, else what
// the caller says it stands at.
function entryWord(hub, entry, standing) {
  const work = entryWork(hub, entry);
  if (work) return t('ui.job.' + work);
  if (isUnhealthy(entry)) return t('ui.unhealthy');
  return standing || '';
}

// Why an entry's action cannot run, empty when it can.
function entryReason(hub, entry, isHealthNeeded) {
  if (hub.connection === 'disabled') return t('ui.reason.disabled');
  if (isHealthNeeded && isUnhealthy(entry)) return t('ui.reason.unhealthy');
  return '';
}

// Whether an entry's actions may run: nothing at work on it, its hub not
// refreshing and not switched off.
function isEntryFree(hub, entry) {
  return !entryWork(hub, entry) && hub.connection !== 'disabled';
}

// A row of one entry. `title` replaces the entry's own where a page names
// the entry otherwise.
function entryRow(hub, entry, mono, standing, actions, reason, extras, title) {
  return rowElement({
    tone: entryTone(hub, entry),
    title: title || entry.title,
    word: entryWord(hub, entry, standing),
    mono: mono,
    provider: providerLine(hub, entry),
    error: wordError(entry.last_error),
    reason: reason,
    actions: actions,
    extras: extras,
  });
}

function serviceAction(type, body) {
  return send('/api/services/' + type, body);
}

// What a port entry's addresses carry after them: `/udp` for a UDP entry,
// nothing for a TCP one.
function protocolSuffix(entry) {
  return (entry.payload || {}).protocol === 'udp' ? '/udp' : '';
}

// The mono line's tail of a forwarded entry: where its forward listens.
function forwardedTo(entry) {
  if (!entry.forward) return '';
  return ' → ' + t('ui.forwarding_to', { port: entry.forward }) + protocolSuffix(entry);
}

// --- the Apps page: one row per app, every hub's in hub order ---

// The words an app's source takes, as the hub names it.
const APP_SOURCES = ['module', 'declared', 'manual'];
// The numbers a local port may take.
const PORT_FIRST = 1024;
const PORT_LAST = 65535;
// The loopback every forward listens on, which every port entry's address,
// macOS's browser and a share mounted there name.
const LOOPBACK_SERVER = '127.0.0.1';
// The IPv6 loopback macOS's browser opens a page no forwarder serves on.
const LOOPBACK_SERVER_IPV6 = '[::1]';

function drawApps(state) {
  const hubs = state.hubs || [];
  if (hubs.length === 0) return waitCard();
  const card = panelCard(t('ui.panel_apps'), false);
  let count = 0;
  for (const hub of hubs) {
    if (!isReachable(hub)) continue;
    for (const app of appsOf(state, hub)) {
      if (appEntries(state, app).length === 0) continue;
      card.appendChild(appRow(state, hub, app));
      count += 1;
    }
  }
  if (count === 0) card.appendChild(emptyRow(t('ui.empty_apps')));
  return card;
}

function appsOf(state, hub) {
  return (state.apps || []).filter((app) => app.hub_id === hub.hub_id);
}

// An app's web and port entries in the order the hub lists them: its shares
// are the Files page's, and an ssh entry is on no Apps page, so the
// machine's SSH server has no row.
function appEntries(state, app) {
  return (state.services || []).filter((entry) => entry.hub_id === app.hub_id
    && entry.app_id === app.id && (entry.type === 'web' || entry.type === 'port'));
}

// The work on an app: its own job, else its hub's refresh.
function appWork(hub, app) {
  if (app.job) return app.job;
  return isRefreshing(hub) ? 'refreshing' : '';
}

// Whether every entry of an app is unhealthy, so none of it can be used.
function isAppUnhealthy(entries) {
  return entries.length > 0 && entries.every(isUnhealthy);
}

// An app's dot: amber pulsing while work runs on it, amber while every entry
// is unhealthy, green otherwise.
function appTone(hub, app, entries) {
  if (appWork(hub, app)) return 'pulse';
  return isAppUnhealthy(entries) ? 'wait' : 'ok';
}

// Which hub and which machine an app is on, and who answers for it; an app
// at no machine the hub knows names the address its entries point at.
function appProviderLine(hub, app, entries) {
  const source = APP_SOURCES.indexOf(app.source) >= 0 ? t('ui.app_source.' + app.source) : '';
  return t('ui.app_provided_by',
    { hub: hubName(hub), machine: appMachine(app, entries), source: source });
}

// The machine an app is on, else the address its entries point at.
function appMachine(app, entries) {
  return app.device_name || (entries.length ? entryHost(entries[0]) : '');
}

// The host a web entry's address names: its app's local name, or on macOS,
// whose browser resolves no .localhost name, the loopback for a forwarder's
// page and the IPv6 loopback for any other.
function localHost(app, entry) {
  if (!isMac()) return app.local_name;
  return (entry.payload || {}).is_token_required === true ? LOOPBACK_SERVER : LOOPBACK_SERVER_IPV6;
}

// One entry's local address: the page's own url at the local name for a
// web entry, the loopback and the port for a port entry; the entry's kind
// alone while it has no number.
function localAddress(app, entry) {
  const port = typeof entry.local_port === 'number' ? entry.local_port : entry.forward;
  if (typeof port !== 'number' || port <= 0) return t('ui.entry_kind.' + entry.type);
  if (entry.type === 'web') {
    const url = /^([a-z][a-z0-9+.-]*):\/\/[^/?#]*([^#]*)/i.exec((entry.payload || {}).url || '');
    const scheme = url ? url[1].toLowerCase() : 'http';
    const path = url && url[2] ? url[2] : '/';
    return scheme + '://' + localHost(app, entry) + ':' + port + path;
  }
  return LOOPBACK_SERVER + ':' + port + protocolSuffix(entry);
}

// One entry's mono line under its app: its local address, and the health
// word when the hub reports it unhealthy.
function entryLine(app, entry) {
  const line = document.createElement('div');
  line.className = 'sub';
  line.textContent = localAddress(app, entry)
    + (isUnhealthy(entry) ? ' · ' + t('ui.unhealthy') : '');
  return line;
}

// An app: its title, the machine and its source, one mono line per entry;
// Configure and Use, or while it is in use Configure, Open for an app with a
// page, and Stop in Use's place.
function appRow(state, hub, app) {
  const entries = appEntries(state, app);
  const work = appWork(hub, app);
  const isFree = !work && hub.connection !== 'disabled';
  const isInUse = !!app.is_in_use || app.job === 'disconnecting';
  let use;
  if (isInUse) {
    use = stopButton(app);
  } else {
    use = jobButton(t('ui.app.use'), app.job === 'opening' ? 'opening' : '');
    if (app.job !== 'opening') {
      use.disabled = !isFree || entries.length === 0 || isAppUnhealthy(entries);
      use.onclick = () => send('/api/app/use', { hub_id: app.hub_id, app_id: app.id });
    }
  }
  const configure = document.createElement('button');
  configure.type = 'button';
  configure.className = 'bordered';
  configure.textContent = t('ui.app.configure');
  configure.disabled = !isFree || !!app.is_in_use || entries.length === 0;
  configure.onclick = () => openAppPortDialog(app, entries);
  const actions = [configure];
  if (isInUse && entries.some(isPageEntry)) {
    const isOpening = app.job === 'opening';
    const open = jobButton(t('ui.app.open'), isOpening ? 'opening' : '');
    if (!isOpening) {
      open.disabled = app.job === 'disconnecting';
      open.onclick = () => send('/api/app/open', { hub_id: app.hub_id, app_id: app.id });
    }
    actions.push(open);
  }
  actions.push(use);
  return rowElement({
    tone: appTone(hub, app, entries),
    title: app.title,
    word: work ? t('ui.job.' + work) : '',
    provider: appProviderLine(hub, app, entries),
    extras: entries.map((entry) => entryLine(app, entry)),
    error: wordError(app.last_error),
    reason: appReason(hub, app, entries, use),
    actions: actions,
  });
}

// Whether an entry is a page a browser opens: a web entry at http or https.
function isPageEntry(entry) {
  return entry.type === 'web' && /^https?:\/\//i.test((entry.payload || {}).url || '');
}

// Stop: ends every forward of an app, and is its indicator while it does.
function stopButton(app) {
  const isStopping = app.job === 'disconnecting';
  const stop = jobButton(t('ui.app.stop'), isStopping ? app.job : '', 'danger');
  if (!isStopping) {
    stop.onclick = () => send('/api/app/stop', { hub_id: app.hub_id, app_id: app.id });
  }
  return stop;
}

// Why Use cannot act, empty while it can, while the app is in use or while
// work runs; Configure is disabled while the app is in use with no line.
function appReason(hub, app, entries, use) {
  if (appWork(hub, app)) return '';
  if (hub.connection === 'disabled') return t('ui.reason.disabled');
  if (!app.is_in_use && use.disabled && isAppUnhealthy(entries)) return t('ui.reason.unhealthy');
  return '';
}

// Whether a field holds no number or one a local port may take.
function isPortField(value) {
  if (value === '') return true;
  const number = Number(value);
  return Number.isInteger(number) && number >= PORT_FIRST && number <= PORT_LAST;
}

// The local ports of one app: a number per entry, starting at the one it
// forwards on; an empty field goes back to the hub's number. Save sends the
// fields that changed.
function openAppPortDialog(app, entries) {
  const overlay = document.createElement('div');
  overlay.className = 'overlay';
  const modal = document.createElement('div');
  modal.className = 'card modal';
  modal.appendChild(dialogTitle(t('ui.app.port_dialog_title', { app: app.title }),
    appMachine(app, entries)));
  const body = modalBody(modal);
  const fields = [];
  for (const entry of entries) {
    const label = document.createElement('label');
    label.textContent = entry.name + ' · ' + t('ui.entry_kind.' + entry.type)
      + protocolSuffix(entry);
    body.appendChild(label);
    const number = document.createElement('input');
    number.type = 'number';
    number.min = String(PORT_FIRST);
    number.max = String(PORT_LAST);
    const saved = typeof entry.local_port === 'number' ? String(entry.local_port) : '';
    number.value = saved;
    number.oninput = check;
    body.appendChild(number);
    fields.push({ name: entry.name, input: number, saved: saved });
  }
  const why = reasonLine('');
  modal.appendChild(why);
  const actions = document.createElement('div');
  actions.className = 'form_actions';
  const save = document.createElement('button');
  save.type = 'button';
  save.className = 'commit';
  save.textContent = t('ui.save');
  const cancel = document.createElement('button');
  cancel.type = 'button';
  cancel.className = 'ghost';
  cancel.textContent = t('ui.cancel');
  actions.appendChild(cancel);
  actions.appendChild(save);
  modal.appendChild(actions);

  function changes() {
    const ports = {};
    for (const field of fields) {
      const value = field.input.value.trim();
      if (value === field.saved) continue;
      ports[field.name] = value === '' ? null : Number(value);
    }
    return ports;
  }
  function check() {
    const isValid = fields.every((field) => isPortField(field.input.value.trim()));
    const isDirty = Object.keys(changes()).length > 0;
    why.textContent = isValid ? '' : t('ui.reason.port_range');
    save.disabled = !isValid || !isDirty;
    modal.classList.toggle('dirty', isDirty);
  }
  save.onclick = async () => {
    save.disabled = true;
    const reply = await api('/api/app/set',
      { hub_id: app.hub_id, app_id: app.id, ports: changes() });
    if (reply && reply.code) {
      why.textContent = reply.code === 'port_taken'
        ? t('ui.reason.port_taken', { port: (reply.params || {}).port })
        : wordError(reply);
      save.disabled = false;
      return;
    }
    closeDialog(overlay);
    if (reply) { lastSerialized = JSON.stringify(reply); draw(reply); }
  };
  cancel.onclick = () => { closeDialog(overlay); redraw(); };
  overlay.appendChild(modal);
  overlay.onclick = (event) => {
    if (event.target === overlay) { closeDialog(overlay); redraw(); }
  };
  check();
  openDialog(overlay);
}

// --- the remote desktops panel: connect there ---

function drawDesktopEntry(card, state, hub, entry) {
  const payload = entry.payload || {};
  const viewer = (state.viewers || {})[serviceKey(entry)] || {};
  const isOpen = !!viewer.is_running;
  const connect = jobButton(t('ui.rdp_connect'), entry.job);
  if (!entry.job) {
    connect.disabled = isUnhealthy(entry) || !isEntryFree(hub, entry) || isOpen;
    connect.onclick = () => serviceAction('rdp',
      { action: 'connect', hub_id: entry.hub_id, id: entry.id });
  }
  const reason = connect.disabled && !entryWork(hub, entry) && !isOpen
    ? entryReason(hub, entry, true) : '';
  const extras = payload.platform_os === 'darwin' ? [noteLine(t('ui.rdp_mac_hint'))] : [];
  card.appendChild(entryRow(hub, entry,
    (payload.host || '') + ':' + (payload.port || ''),
    isOpen ? t('ui.rdp_open') : t('ui.healthy'), [connect], reason, extras));
}

// --- the AI panel: one gateway per hub, one of them the tools' ---

// What each tool points with, staged by the Config dialog and sent with
// the next switch; rebuilt from the server state once a switch lands.
function ensureAiStaged(state) {
  if (aiStaged) return aiStaged;
  aiStaged = {
    tool_configs: JSON.parse(JSON.stringify(state.ai_tool_configs || {})),
  };
  return aiStaged;
}

// Whether a switch of the tools runs anywhere.
function isAiSwitching(state) {
  if (((state.ai || {}).work || {}).state === 'working') return true;
  return (state.services || []).some((entry) => entry.type === 'ai' && entry.job);
}

// A gateway is in use while its hub is the exit and the tools are pointed;
// switching one on points the tools at it and leaves every other off.
function drawAiEntry(card, state, hub, entry) {
  const staged = ensureAiStaged(state);
  const ai = state.ai || {};
  const isExit = !!hub.is_exit;
  const isInUse = isExit && !!ai.is_enabled;
  const payload = entry.payload || {};
  // With the agent installed, its tools are set from the hub's panel.
  const isManaged = !!ai.is_managed;
  const isFree = !isManaged && !isUnhealthy(entry) && isEntryFree(hub, entry)
    && !isAiSwitching(state);
  const config = document.createElement('button');
  config.type = 'button';
  config.className = 'bordered';
  config.textContent = t('ui.configure');
  config.disabled = !isFree;
  config.onclick = () => openConfigDialog(staged, payload.models || [],
    payload.endpoint || '', () => { if (isInUse) askAiUse(hub, entry, true); });
  const toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.className = isInUse ? 'chip on' : 'chip';
  toggle.disabled = !isFree;
  if (entry.job) {
    toggle.appendChild(spinner());
    toggle.appendChild(document.createTextNode(t('ui.job.switching')));
  } else {
    toggle.appendChild(marker(isInUse && ai.is_active ? 'ok' : 'off'));
    toggle.appendChild(document.createTextNode(t('ui.ai_use')));
  }
  toggle.onclick = () => askAiUse(hub, entry, !isInUse);
  const extras = [noteLine(t('ui.ai_needs_client'))];
  if (isExit && ai.code) extras.push(errorLine(wordCode(ai.code, ai.params)));
  let reason = '';
  if (isManaged) reason = t('ui.reason.ai_managed');
  else if (!isFree && !entryWork(hub, entry) && !isAiSwitching(state)) {
    reason = entryReason(hub, entry, true);
  }
  card.appendChild(entryRow(hub, entry, (payload.endpoint || '') + forwardedTo(entry),
    isInUse && ai.is_active ? t('ui.ai_on') : '', [config, toggle], reason, extras,
    t('ui.module_ai_gateway')));
}

// Switching a gateway on makes its hub the exit first, then points the
// tools; switching the one in use off puts the tools back.
async function askAiUse(hub, entry, isOn) {
  const isEnabled = !!(lastState && (lastState.ai || {}).is_enabled);
  if (isOn && !hub.is_exit) {
    const reply = await send('/api/exit/set', { hub_id: hubKey(hub) });
    if (!reply || reply.code || isEnabled) return;
  }
  const reply = await serviceAction('ai', {
    hub_id: entry.hub_id,
    is_enabled: isOn,
    tool_configs: ensureAiStaged(lastState).tool_configs,
  });
  if (reply && !reply.code) { aiStaged = null; redraw(); }
}

// --- the terminals page: the machine chips, the tab strip, the terminal ---

// Every tab, in the order it appeared: {key, hub_id, device_id, name,
// session_id, terminal_id, term, fit, pane, state, note, isRefused, typed,
// isSending, isListed, isKept, isDropped, droppedAt, isDropEnded, flags,
// account}; ``isKept`` is whether the session was persistent or shared when
// last listed or set, ``isDropEnded`` whether a plain session's tab ended at
// a dropped channel and still takes its hub's row's words, and ``account``
// the one a new shell runs as, empty for a listed session. ``state`` is
// 'idle' for a listed session no window of this page attached to yet, or one
// whose hub's channel dropped (``isDropped``, at the state count
// ``droppedAt``), 'connecting', 'open', 'ended' once the hub stopped
// listing the session, or 'closed' once the shell ended. The panes live in
// one surface that outlives every redraw, so a redraw moves them rather than
// rebuilding them and the shells keep running.
const shellTabs = [];
let activeShell = '';
let shellCounter = 0;
// The machine the chips have picked, by hub and device.
let shellPick = null;
// The account each machine's new terminal runs as, as the picker left it,
// by hub and device.
const shellAccounts = {};
// The surface the panes live in, made once.
let shellSurface = null;
// Whether the next fit also puts the keyboard on the active shell.
let shouldFocusShell = false;
// The palette the shells were last drawn in.
let shellThemeKey = '';
// The 16 ANSI colours, the Tango palette, the same in both themes.
const TERMINAL_PALETTE = {
  black: '#2e3436', red: '#cc0000', green: '#4e9a06', yellow: '#c4a000',
  blue: '#3465a4', magenta: '#75507b', cyan: '#06989a', white: '#d3d7cf',
  brightBlack: '#555753', brightRed: '#ef2929', brightGreen: '#8ae234',
  brightYellow: '#fce94f', brightBlue: '#729fcf', brightMagenta: '#ad7fa8',
  brightCyan: '#34e2e2', brightWhite: '#eeeeec',
};
// Output that arrived for a terminal before its open answered, by its id.
const earlyOutput = {};
// Lines a shell keeps above its window.
const TERMINAL_SCROLLBACK_LINES = 5000;
// The client carries MesloLGS NF, so a powerlevel10k prompt draws its icons.
const TERMINAL_FONT_FAMILY = 'MesloLGS NF';
const TERMINAL_FONT = '"' + TERMINAL_FONT_FAMILY + '", ui-monospace, "Cascadia Mono", ' +
  'Consolas, Menlo, monospace';
// Its two faces, by the name the resident serves each under and the weight.
const TERMINAL_FONT_FACES = [['regular', '400'], ['bold', '700']];
// The faces' load, begun by the first shell; every shell redraws once done.
let terminalFontLoad = null;
// The font size every shell draws in until the state names the kept one.
const TERMINAL_FONT_SIZE = 13;
// The context menu open over a terminal, or null.
let openMenu = null;
// The sessions whose tab this page closed, by hub and session id, until the
// hub stops listing them.
const closedSessions = new Set();

function terminalFontSize() {
  return (lastState && lastState.terminal_font_size) || TERMINAL_FONT_SIZE;
}

function isMac() {
  return !!lastState && (lastState.platform || {}).os === 'darwin';
}

function isLinux() {
  return !!lastState && (lastState.platform || {}).os === 'linux';
}

// The sessions the hubs list, merged into the strip by session id: a listed
// session no tab shows gets a tab, a tab whose hub's channel dropped attaches
// again while its session is listed, and a tab whose listed session is gone
// is ended. Only a connected hub says anything about its sessions: a
// switched-off one lists none, and neither does a machine offline. A tab that
// waits, or ended at a dropped channel, takes the words of its hub's row once
// that reads switched off or unknown.
function mergeSessions(state) {
  const sessions = ((state.terminals || {}).sessions) || [];
  const listing = (state.hubs || []).filter((hub) => hub.connection === 'connected')
    .map((hub) => hub.hub_id);
  const listed = new Map(sessions.map((row) => [row.hub_id + '/' + row.session_id, row]));
  for (const tab of shellTabs) {
    const ending = tab.isDropped || tab.isDropEnded ? hubEndWord(state, tab) : '';
    if (ending) {
      endLostShell(tab, ending, false);
      continue;
    }
    if (!tab.session_id || listing.indexOf(tab.hub_id) < 0) continue;
    const machine = machineOf(state, tab.hub_id, tab.device_id);
    if (machine && !machine.is_online) continue;
    const row = listed.get(tab.hub_id + '/' + tab.session_id);
    const isListedNow = !!row;
    if (isListedNow) {
      tab.isListed = true;
      tab.isKept = !!(row.is_persistent || row.is_shared);
    }
    if (tab.isDropped) {
      if (stateSerial <= tab.droppedAt) continue;
      tab.isDropped = false;
      if (isListedNow) {
        reattachShell(tab);
      } else {
        endTab(tab, t('ui.terminal_ended'));
      }
      continue;
    }
    if (tab.isListed && !isListedNow && tab.state !== 'ended') {
      endTab(tab, t('ui.terminal_ended'));
    }
  }
  // A state held back may still list a session this window closed.
  if (pendingState === null) {
    for (const key of Array.from(closedSessions)) {
      if (!listed.has(key)) closedSessions.delete(key);
    }
  }
  const shown = new Set(shellTabs.map((tab) => tab.hub_id + '/' + tab.session_id));
  // A state can list a new session before its open answers its tab.
  const opening = new Set(shellTabs.filter((tab) => !tab.session_id && tab.state === 'connecting')
    .map((tab) => tab.hub_id + '/' + tab.device_id));
  const isFirst = shellTabs.length === 0;
  for (const row of sessions) {
    const key = row.hub_id + '/' + row.session_id;
    if (shown.has(key) || closedSessions.has(key)) continue;
    if (opening.has(row.hub_id + '/' + row.device_id)) continue;
    const machine = machineOf(state, row.hub_id, row.device_id);
    if (!machine) continue;
    const tab = newTab(row.hub_id, machine, row.session_id);
    tab.state = 'idle';
    tab.isListed = true;
  }
  if (isFirst && shellTabs.length && !activeShell) {
    activeShell = shellTabs[0].key;
  }
}

// The words a tab ends with once its hub's row reads that the hub switched
// this client off or keeps no record of it. A persistent or shared session
// runs on: its tab waits while the hub has this client switched off. Empty
// for any other row.
function hubEndWord(state, tab) {
  const hub = ((state && state.hubs) || []).filter((row) => row.hub_id === tab.hub_id)[0];
  if (!hub) return '';
  if (hub.connection === 'disabled') return tab.isKept ? '' : t('ui.terminal.disabled');
  if (hub.connection === 'waiting' && hub.wait_reason === 'unknown_device') {
    return t(tab.isKept ? 'ui.terminal.unknown_device_running' : 'ui.terminal.unknown_device');
  }
  return '';
}

function machineOf(state, hubId, deviceId) {
  return (((state.terminals || {}).machines) || []).filter((machine) =>
    machine.hub_id === hubId && machine.device_id === deviceId)[0] || null;
}

// The session row the hub last listed for a tab, or null.
function sessionRow(tab) {
  const sessions = ((lastState && lastState.terminals) || {}).sessions || [];
  return sessions.filter((row) =>
    row.hub_id === tab.hub_id && row.session_id === tab.session_id)[0] || null;
}

// A tab's two flags and its owner: the hub's last word, else what this
// window set on a session the hub has not listed yet, which this client
// opened.
function tabFlags(tab) {
  const row = sessionRow(tab);
  if (row) return row;
  return Object.assign(
    { is_owned: true, owner: '', owner_name: '', attached_count: 1 }, tab.flags);
}

function drawTerminals(state) {
  const hubs = state.hubs || [];
  if (hubs.length === 0) return waitCard();
  const page = document.createElement('div');
  page.className = 'term_page';
  page.appendChild(machineStrip(state));
  page.appendChild(shellPanel(state));
  settleShells();
  return page;
}

// The Terminals page drawn with its surface left in the page: its machines, its
// tabs and its status line.
function drawAroundSurface(state) {
  const panel = shellSurface.parentNode;
  const page = panel.parentNode;
  page.replaceChild(machineStrip(state), page.firstChild);
  panel.replaceChild(shellHead(state), panel.firstChild);
  panel.querySelector(':scope > .term_status').replaceWith(statusLine(activeTab()));
  shellSurfaceElement();
  settleShells();
}

// Every terminal takes the kept font size, and the next frame fits the active
// one and attaches its listed session.
function settleShells() {
  for (const tab of shellTabs) {
    if (tab.term.options.fontSize !== terminalFontSize()) {
      tab.term.options.fontSize = terminalFontSize();
    }
  }
  window.requestAnimationFrame(fitActiveShell);
  const active = activeTab();
  if (active && active.state === 'idle') {
    window.requestAnimationFrame(() => attachShell(active));
  }
}

// Every machine a connected hub offers a terminal on, one chip each with its
// presence dot, then the account picker of the picked machine and the button
// that opens a new terminal there.
function machineStrip(state) {
  const card = document.createElement('div');
  card.className = 'card term_pick';
  const chips = document.createElement('div');
  chips.className = 'term_chips';
  const picked = pickedMachine(state);
  let count = 0;
  for (const hub of state.hubs || []) {
    if (!isReachable(hub)) continue;
    const machines = (((state.terminals || {}).machines) || []).filter(
      (machine) => machine.hub_id === hub.hub_id);
    for (const machine of machines) {
      count += 1;
      const isPicked = !!picked && picked.machine === machine;
      const chip = document.createElement('button');
      chip.type = 'button';
      chip.className = isPicked ? 'chip on' : 'chip';
      chip.title = t('ui.machine_provided_by', { hub: hubName(hub), device: machine.name });
      chip.appendChild(marker(machine.is_online ? 'ok' : 'off'));
      chip.appendChild(document.createTextNode(machine.name));
      chip.onclick = () => {
        shellPick = { hub_id: hub.hub_id, device_id: machine.device_id };
        redraw();
      };
      chips.appendChild(chip);
    }
  }
  if (count === 0) {
    card.appendChild(emptyRow(t('ui.empty_terminals')));
    return card;
  }
  const line = document.createElement('div');
  line.className = 'term_pick_line';
  line.appendChild(chips);
  const after = document.createElement('div');
  after.className = 'term_pick_actions';
  const accounts = picked ? accountPicker(picked) : null;
  if (accounts) after.appendChild(accounts);
  const open = newShellButton(picked);
  after.appendChild(open);
  line.appendChild(after);
  card.appendChild(line);
  if (picked) {
    card.appendChild(noteLine(t('ui.machine_provided_by',
      { hub: hubName(picked.hub), device: picked.machine.name })));
  }
  if (open.disabled) card.appendChild(reasonLine(newShellReason(picked)));
  return card;
}

// The machine the chips have picked, while a connected hub still offers it.
function pickedMachine(state) {
  if (!shellPick) return null;
  for (const hub of state.hubs || []) {
    if (!isReachable(hub) || hub.hub_id !== shellPick.hub_id) continue;
    const machine = machineOf(state, hub.hub_id, shellPick.device_id);
    if (machine) return { hub: hub, machine: machine };
  }
  return null;
}

// The accounts a machine's terminal is enabled for, the first the default.
function machineAccounts(machine) {
  return (machine.accounts || []).filter((account) => typeof account === 'string' && account);
}

// The account a new terminal on the picked machine runs as: the one the
// picker left, while the machine still enables it, else the first.
function pickedAccount(picked) {
  if (!picked) return '';
  const accounts = machineAccounts(picked.machine);
  const chosen = shellAccounts[picked.hub.hub_id + '/' + picked.machine.device_id];
  return accounts.indexOf(chosen) >= 0 ? chosen : (accounts[0] || '');
}

// The account picker, drawn only when the picked machine enables two
// accounts or more.
function accountPicker(picked) {
  const accounts = machineAccounts(picked.machine);
  if (accounts.length < 2) return null;
  const key = picked.hub.hub_id + '/' + picked.machine.device_id;
  const options = accounts.map((account) => ({ value: account, label: account }));
  const wrap = picker('terminal_account', options, pickedAccount(picked),
    (account) => { shellAccounts[key] = account; }, false);
  wrap.classList.add('term_account');
  wrap.title = t('ui.terminal.account');
  wrap.setAttribute('aria-label', wrap.title);
  return wrap;
}

function canOpenShell(picked) {
  return !!picked && picked.machine.is_online && picked.hub.connection === 'connected'
    && machineAccounts(picked.machine).length > 0;
}

function newShellReason(picked) {
  if (!picked) return t('ui.reason.no_machine');
  if (picked.hub.connection === 'disabled') return t('ui.reason.disabled');
  if (!picked.machine.is_online) return t('ui.reason.offline');
  return t('ui.reason.terminal_no_account');
}

// The button that opens a new terminal on the picked machine, as the
// account the picker shows.
function newShellButton(picked) {
  const open = document.createElement('button');
  open.type = 'button';
  open.textContent = t('ui.terminal_new');
  open.disabled = !canOpenShell(picked);
  open.onclick = () => openShell(picked.hub, picked.machine, pickedAccount(picked));
  return open;
}

// The tab strip, the active terminal, and the status line with the hint and
// the two switches. With no tab, a dashed frame with a hint.
function shellPanel(state) {
  if (shellTabs.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'term_empty';
    const none = document.createElement('span');
    none.textContent = t('ui.terminal_none');
    const hint = document.createElement('span');
    hint.className = 'faint';
    hint.textContent = t('ui.terminal_pick_hint');
    empty.appendChild(none);
    empty.appendChild(hint);
    return empty;
  }
  const panel = document.createElement('section');
  panel.className = 'term_panel';
  panel.appendChild(shellHead(state));
  panel.appendChild(shellSurfaceElement());
  panel.appendChild(statusLine(activeTab()));
  return panel;
}

// The tab strip. A double click on its empty space opens a new terminal.
function shellHead(state) {
  const head = document.createElement('div');
  head.className = 'term_head';
  for (const tab of shellTabs) head.appendChild(shellTabButton(tab));
  head.ondblclick = (event) => {
    if (event.target !== head) return;
    const picked = pickedMachine(state);
    if (canOpenShell(picked)) openShell(picked.hub, picked.machine, pickedAccount(picked));
  };
  return head;
}

// The line under the terminal: where the keys go, or why the shell ended,
// then the two switches.
function statusLine(tab) {
  const status = document.createElement('div');
  status.className = 'term_status';
  const hint = document.createElement('span');
  hint.className = 'term_hint';
  hint.textContent = !tab ? ''
    : tab.state === 'closed' || tab.state === 'ended' ? (tab.note || t('ui.terminal_ended'))
    : tab.isDropped ? tab.note
    : tab.hint || '';
  if (hint.textContent) status.appendChild(hint);
  if (!tab) return status;
  const flags = tabFlags(tab);
  const isOpen = tab.state === 'open';
  const isEnabled = isOpen && flags.is_owned;
  const switches = document.createElement('div');
  switches.className = 'term_switches';
  if (!flags.is_owned) {
    switches.appendChild(reasonLine(t('ui.reason.not_owned', { owner: flags.owner_name || flags.owner })));
  }
  switches.appendChild(flagSwitch(t('ui.terminal_persistent'), !!flags.is_persistent,
    isEnabled, () => askPersist(tab, !flags.is_persistent, !!flags.is_shared)));
  switches.appendChild(flagSwitch(t('ui.terminal_shared'), !!flags.is_shared,
    isEnabled, () => askPersist(tab, !!flags.is_persistent, !flags.is_shared)));
  status.appendChild(switches);
  return status;
}

function flagSwitch(label, isOn, isEnabled, onFlip) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = isOn ? 'switch on' : 'switch';
  button.setAttribute('role', 'switch');
  button.setAttribute('aria-checked', String(isOn));
  button.disabled = !isEnabled;
  const track = document.createElement('span');
  track.className = 'switch_track';
  const thumb = document.createElement('span');
  thumb.className = 'switch_thumb';
  track.appendChild(thumb);
  button.appendChild(track);
  button.appendChild(document.createTextNode(label));
  button.onclick = onFlip;
  return button;
}

// Both flags go in one persist; the resident shows them at once and the
// hub's next state confirms them.
function askPersist(tab, isPersistent, isShared) {
  api('/api/terminal/persist', {
    terminal_id: tab.terminal_id, is_persistent: isPersistent, is_shared: isShared,
  }).then((reply) => {
    if (!reply) return;
    tab.hint = reply.code ? wordCode(reply.code, reply.params) : '';
    if (!reply.code) {
      tab.flags = { is_persistent: isPersistent, is_shared: isShared };
      tab.isKept = isPersistent || isShared;
    }
    redraw();
  });
}

// What a tab is called: its machine and its place in the strip, as every
// client names it.
function shellTabName(tab) {
  return tab.name + ' · ' + (shellTabs.indexOf(tab) + 1);
}

// One tab: its dot, its label, its badges and its ×; a middle click closes
// it as × does.
function shellTabButton(tab) {
  const wrap = document.createElement('div');
  wrap.className = tab.key === activeShell ? 'term_tab on' : 'term_tab';
  const label = document.createElement('button');
  label.type = 'button';
  label.className = 'term_tab_label';
  label.appendChild(marker(shellTone(tab)));
  label.title = shellTabName(tab);
  label.appendChild(document.createTextNode(
    tab.state === 'ended' ? t('ui.terminal_ended') : shellTabName(tab)));
  const flags = tabFlags(tab);
  if (flags.is_persistent) label.appendChild(badge(t('ui.badge.kept')));
  if (flags.is_shared) label.appendChild(badge(t('ui.badge.shared')));
  if ((flags.attached_count || 0) > 1) label.appendChild(badge(String(flags.attached_count)));
  label.onclick = () => selectTab(tab);
  wrap.onmousedown = (event) => { if (event.button === 1) event.preventDefault(); };
  wrap.onauxclick = (event) => {
    if (event.button !== 1) return;
    event.preventDefault();
    pressClose(tab);
  };
  wrap.appendChild(label);
  wrap.appendChild(closeButton(tab));
  return wrap;
}

function badge(text) {
  const mark = document.createElement('span');
  mark.className = 'badge';
  mark.textContent = text;
  return mark;
}

// Whether closing a tab ends a session others can see or that outlives it.
function isGuarded(tab) {
  const flags = tabFlags(tab);
  return ['idle', 'connecting', 'open'].indexOf(tab.state) >= 0
    && (flags.is_persistent || flags.is_shared);
}

// The ×: a plain session ends with its tab; a kept or shared one arms, and
// the second press ends the session.
function closeButton(tab) {
  const key = 'end:' + tab.key;
  const close = document.createElement('button');
  close.type = 'button';
  close.dataset.arm = key;
  close.className = isArmed(key) ? 'term_tab_close armed' : 'term_tab_close';
  close.textContent = isArmed(key) ? t('ui.terminal_end_armed') : '×';
  close.title = t('ui.terminal_close', { name: shellTabName(tab) });
  close.setAttribute('aria-label', close.title);
  close.onclick = () => pressClose(tab);
  return close;
}

function pressClose(tab) {
  const key = 'end:' + tab.key;
  if (!isGuarded(tab)) { closeShell(tab); return; }
  if (!isArmed(key)) { arm(key); return; }
  disarm();
  api('/api/terminal/stop', { hub_id: tab.hub_id, session_id: tab.session_id })
    .then((reply) => {
      if (reply && reply.code) {
        tab.hint = wordCode(reply.code, reply.params);
        redraw();
        return;
      }
      closeShell(tab);
    });
}

// Selecting a tab shows it, and attaches a listed session on first sight.
function selectTab(tab) {
  activeShell = tab.key;
  shouldFocusShell = true;
  redraw();
  if (tab.state === 'idle') attachShell(tab);
}

// A shell's dot: amber pulsing while it opens or waits to attach, amber
// while its hub is away, green while open, red for a refusal, grey once it
// ended.
function shellTone(tab) {
  if (tab.isDropped) return 'wait';
  if (tab.state === 'connecting') return 'pulse';
  if (tab.state === 'idle') return 'off';
  if (tab.state === 'open') return 'ok';
  return tab.isRefused ? 'bad' : 'off';
}

function activeTab() {
  return shellTabs.filter((tab) => tab.key === activeShell)[0] || null;
}

// The surface every pane lives in; only the active pane shows.
function shellSurfaceElement() {
  if (!shellSurface) {
    shellSurface = document.createElement('div');
    shellSurface.className = 'term_surface';
    new ResizeObserver(fitActiveShell).observe(shellSurface);
  }
  for (const tab of shellTabs) {
    tab.pane.className = tab.key === activeShell ? 'term_pane' : 'term_pane hidden';
  }
  return shellSurface;
}

// A tab and its pane, its terminal made and wired, attached to nothing yet.
function newTab(hubId, machine, sessionId) {
  shellCounter += 1;
  const pane = document.createElement('div');
  pane.className = 'term_pane hidden';
  shellSurfaceElement().appendChild(pane);
  const term = new Terminal({
    fontFamily: TERMINAL_FONT,
    fontSize: terminalFontSize(),
    lineHeight: 1.2,
    cursorBlink: true,
    theme: terminalTheme(),
    drawBoldTextInBrightColors: false,
    scrollback: TERMINAL_SCROLLBACK_LINES,
  });
  const fit = new FitAddon.FitAddon();
  term.loadAddon(fit);
  const tab = {
    key: 'shell' + shellCounter, terminal_id: '', hub_id: hubId,
    device_id: machine.device_id, name: machine.name, term: term, fit: fit,
    pane: pane, state: 'connecting', note: '', isRefused: false, typed: '',
    isSending: false, hint: '', session_id: sessionId || '', isListed: false,
    isKept: false, isDropped: false, droppedAt: 0, isDropEnded: false, flags: {},
    isClearAsked: false, isClearing: false, isReplaying: false, account: '',
    clearMark: document.createElement('div'),
  };
  tab.clearMark.className = 'term_clearing hidden';
  tab.clearMark.textContent = t('ui.job.clearing');
  pane.appendChild(tab.clearMark);
  shellTabs.push(tab);
  term.open(pane);
  loadTerminalFont();
  wireShell(tab);
  return tab;
}

// The keys, the menu, the mouse and the size of one terminal.
function wireShell(tab) {
  const term = tab.term;
  term.onData((data) => sendShellKeys(tab, data));
  tab.pane.addEventListener('contextmenu', (event) => {
    event.preventDefault();
    openTerminalMenu(tab, event.clientX, event.clientY);
  });
  tab.pane.addEventListener('mouseup', (event) => {
    if (event.button !== 1 || !isLinux()) return;
    event.preventDefault();
    const selection = term.getSelection();
    if (selection && tab.state === 'open') term.paste(selection);
  });
  term.attachCustomKeyEventHandler((event) => {
    if (event.type !== 'keydown') return true;
    const chord = terminalChord(event);
    if (!chord) return true;
    event.preventDefault();
    runTerminalChord(tab, chord);
    return false;
  });
  term.onResize((size) => {
    if (tab.state !== 'open') return;
    api('/api/terminal/resize',
      { terminal_id: tab.terminal_id, cols: size.cols, rows: size.rows });
  });
}

// What a key press asks of the terminal itself: copy, paste, page, or the
// font size; empty for a key the shell takes.
function terminalChord(event) {
  const key = (event.key || '').toLowerCase();
  if (event.altKey) return '';
  const isCommand = isMac() && event.metaKey && !event.ctrlKey;
  if ((event.ctrlKey && event.shiftKey && key === 'c') || (isCommand && key === 'c')) {
    return 'copy';
  }
  if ((event.ctrlKey && event.shiftKey && key === 'v') || (isCommand && key === 'v')) {
    return 'paste';
  }
  if (event.shiftKey && !event.ctrlKey && key === 'pageup') return 'page_up';
  if (event.shiftKey && !event.ctrlKey && key === 'pagedown') return 'page_down';
  if (event.ctrlKey && !event.shiftKey && (key === '=' || key === '+')) return 'larger';
  if (event.ctrlKey && event.shiftKey && key === '+') return 'larger';
  if (event.ctrlKey && key === '-') return 'smaller';
  return '';
}

function runTerminalChord(tab, chord) {
  if (chord === 'copy') copySelection(tab);
  else if (chord === 'paste') pasteClipboard(tab);
  else if (chord === 'page_up') tab.term.scrollPages(-1);
  else if (chord === 'page_down') tab.term.scrollPages(1);
  else if (chord === 'larger') send('/api/terminal/font', { size: terminalFontSize() + 1 });
  else if (chord === 'smaller') send('/api/terminal/font', { size: terminalFontSize() - 1 });
}

// The selection goes to the system clipboard through the resident.
function copySelection(tab) {
  const text = tab.term.getSelection();
  if (!text) return;
  api('/api/clipboard', { text: text }).then((reply) => {
    const note = reply && reply.code ? wordCode(reply.code, reply.params) : '';
    if (note !== tab.hint) { tab.hint = note; redraw(); }
  });
}

// Pastes the clipboard as the resident reads it; a refusal shows in the line
// under the terminal until the next paste.
function pasteClipboard(tab) {
  if (tab.state !== 'open') return;
  api('/api/clipboard').then((reply) => {
    if (!reply) return;
    const note = reply.code ? wordCode(reply.code, reply.params) : '';
    if (note !== tab.hint) { tab.hint = note; redraw(); }
    if (!reply.code && reply.text) tab.term.paste(reply.text);
    tab.term.focus();
  });
}

// The menu a right click opens at the pointer: Copy with a selection,
// Paste, Select all, Clear. Escape or a press elsewhere closes it.
function openTerminalMenu(tab, x, y) {
  closeTerminalMenu();
  const menu = document.createElement('div');
  menu.className = 'menu';
  const items = [
    [t('ui.menu.copy'), !tab.term.hasSelection(), () => copySelection(tab)],
    [t('ui.menu.paste'), tab.state !== 'open', () => pasteClipboard(tab)],
    [t('ui.menu.select_all'), false, () => tab.term.selectAll()],
    [t('ui.menu.clear'), false, () => clearTerminal(tab)],
  ];
  for (const [label, isDisabled, onPick] of items) {
    const item = document.createElement('button');
    item.type = 'button';
    item.className = 'menu_row';
    item.textContent = label;
    item.disabled = isDisabled;
    item.onmousedown = (event) => event.stopPropagation();
    item.onclick = () => { closeTerminalMenu(); onPick(); tab.term.focus(); };
    menu.appendChild(item);
  }
  document.body.appendChild(menu);
  const width = menu.offsetWidth;
  const height = menu.offsetHeight;
  menu.style.left = Math.min(x, window.innerWidth - width - 4) + 'px';
  menu.style.top = Math.min(y, window.innerHeight - height - 4) + 'px';
  openMenu = menu;
}

// Clear: the screen is cleared at once, and the resident sends Ctrl+C after
// what was typed before it and drops the output until the stream is quiet,
// telling the page when the dropping starts and ends.
function clearTerminal(tab) {
  if (tab.state !== 'open') return;
  showClearing(tab, true);
  tab.isClearAsked = true;
  if (!tab.isSending) flushShellKeys(tab);
}

// Erases the screen and the scrollback and puts the cursor home, the
// terminal's modes kept.
const TERMINAL_ERASE = '\x1b[2J\x1b[3J\x1b[H';

// The Clearing word over a terminal's box: shown while the output is
// dropped. Output that reaches the page meanwhile was read before the drop
// began and is not drawn; the box is erased when the drop begins, after
// what the terminal still had to draw, and again when it ends.
function showClearing(tab, isClearing) {
  tab.isClearing = isClearing;
  tab.clearMark.textContent = t('ui.job.clearing');
  tab.clearMark.className = isClearing ? 'term_clearing' : 'term_clearing hidden';
  tab.term.write(TERMINAL_ERASE);
}

function closeTerminalMenu() {
  if (!openMenu) return;
  openMenu.remove();
  openMenu = null;
  settle();
}
document.addEventListener('mousedown', closeTerminalMenu);
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape') closeTerminalMenu();
});

// A new terminal on one machine: its tab at once, the shell once the
// resident has opened it at the pane's size.
function openShell(hub, machine, account) {
  const tab = newTab(hub.hub_id, machine, '');
  tab.account = account || '';
  activeShell = tab.key;
  shouldFocusShell = true;
  redraw();
  startShell(tab);
}

// A listed session's tab attaches when first shown, its kept output first.
// A tab whose hub is away waits for the hub to list its session again.
function attachShell(tab) {
  if (tab.state !== 'idle' || tab.isDropped) return;
  tab.state = 'connecting';
  redraw();
  startShell(tab);
}

// A tab whose hub came back attaches again by itself. The terminal keeps its
// output until the replay's first bytes reset it.
function reattachShell(tab) {
  tab.note = '';
  tab.isRefused = false;
  tab.isReplaying = true;
  window.setTimeout(() => attachShell(tab), 0);
}

function startShell(tab) {
  fitShell(tab);
  api('/api/terminal/open', {
    hub_id: tab.hub_id, device_id: tab.device_id,
    cols: tab.term.cols, rows: tab.term.rows, session_id: tab.session_id,
    account: tab.account,
  }).then((reply) => {
    if (reply && reply.code === 'hub_unreachable' && tab.session_id) {
      loseShell(tab, false);
      return;
    }
    if (!reply || reply.code || !reply.terminal_id) {
      endShell(tab, reply && reply.code ? wordCode(reply.code, reply.params) : '', true);
      return;
    }
    tab.terminal_id = reply.terminal_id;
    tab.session_id = reply.session_id || tab.session_id;
    tab.state = 'open';
    const early = earlyOutput[reply.terminal_id] || [];
    delete earlyOutput[reply.terminal_id];
    for (const piece of early) takeShellPiece(piece);
    redraw();
  });
}

// Loads both faces once, through the resident in pieces, then has every shell
// measure its cells again in the loaded face.
function loadTerminalFont() {
  if (terminalFontLoad) return terminalFontLoad;
  terminalFontLoad = Promise.all(TERMINAL_FONT_FACES.map((entry) =>
    fontBytes(entry[0]).then((bytes) => {
      const face = new FontFace(TERMINAL_FONT_FAMILY, bytes, { weight: entry[1] });
      document.fonts.add(face);
      return face.load();
    }))).then(() => {
    for (const tab of shellTabs) {
      tab.term.options.fontFamily = 'monospace';
      tab.term.options.fontFamily = TERMINAL_FONT;
      fitShell(tab);
    }
  }).catch(() => {});
  return terminalFontLoad;
}

// One face's file, asked for piece by piece until its size is reached.
async function fontBytes(name) {
  const pieces = [];
  let offset = 0;
  let size = 1;
  while (offset < size) {
    const reply = await api('/api/font?name=' + name + '&offset=' + offset);
    if (!reply || reply.code) throw new Error('font ' + name);
    const piece = base64Bytes(reply.data);
    if (piece.length === 0) break;
    pieces.push(piece);
    offset += piece.length;
    size = reply.size;
  }
  const bytes = new Uint8Array(offset);
  let at = 0;
  for (const piece of pieces) { bytes.set(piece, at); at += piece.length; }
  return bytes.buffer;
}

// One piece the resident pushed: output for a shell, or how it ended.
function takeShellPiece(piece) {
  const tab = shellTabs.filter((each) => each.terminal_id === piece.id)[0];
  if (!tab) {
    if (shellTabs.some((each) => each.state === 'connecting')) {
      (earlyOutput[piece.id] = earlyOutput[piece.id] || []).push(piece);
    }
    return;
  }
  if (piece.data !== undefined) {
    if (tab.isReplaying) {
      tab.isReplaying = false;
      tab.term.reset();
    }
    if (!tab.isClearing) tab.term.write(base64Bytes(piece.data));
    return;
  }
  if (piece.clearing !== undefined) {
    if (piece.clearing === true || tab.isClearing) {
      showClearing(tab, piece.clearing === true);
    }
    return;
  }
  if (tab.isClearing) showClearing(tab, false);
  const end = piece.end || {};
  if (!end.code && !tab.isListed && !isGuarded(tab)) { dropShell(tab); return; }
  if (end.code === 'hub_unreachable' && tab.session_id) {
    loseShell(tab, !tab.isKept);
    return;
  }
  if (end.code === 'session_unknown') {
    endTab(tab, t('ui.terminal_ended'));
    redraw();
    return;
  }
  endShell(tab, end.code ? wordCode(end.code, end.params) : t('ui.terminal_ended'),
    !!end.code);
}

// A shell that ended or was refused keeps its tab and its output, saying why.
function endShell(tab, note, isRefused) {
  tab.state = 'closed';
  tab.note = note;
  tab.isRefused = isRefused;
  if (note) tab.term.write('\r\n' + note + '\r\n');
  redraw();
}

// A shell whose hub's session ended, ``isEnded`` when the machine ended the
// shell with its stream. The tab ends with the words of its hub's row when
// that reads switched off or unknown, else with the detached words when the
// shell ended. Any other tab keeps its session id and its output, and waits
// for a later state in which the hub is back.
function loseShell(tab, isEnded) {
  const ending = hubEndWord(lastState, tab);
  if (ending || isEnded) {
    endLostShell(tab, ending || t('ui.terminal.detached_ended'), !ending);
    redraw();
    return;
  }
  tab.state = 'idle';
  tab.isDropped = true;
  tab.droppedAt = stateSerial;
  tab.terminal_id = '';
  tab.note = t('ui.terminal.detached');
  tab.isRefused = false;
  tab.term.write('\r\n' + tab.note + '\r\n');
  redraw();
}

// A tab whose hub's session ended for good: it keeps its output and the words
// of why, on the line under the words it wrote first when it waited or ended
// before. ``isDropEnded`` is whether it ended at a dropped channel.
function endLostShell(tab, note, isDropEnded) {
  tab.term.write((tab.isDropped || tab.isDropEnded ? '' : '\r\n') + note + '\r\n');
  tab.isDropped = false;
  tab.isDropEnded = isDropEnded;
  tab.terminal_id = '';
  endTab(tab, note);
}

// A session the hub stopped listing: its tab stays with its last output.
function endTab(tab, note) {
  tab.state = 'ended';
  tab.note = note;
  tab.isRefused = false;
}

// Keys go in the order typed: one request at a time, whatever was typed
// meanwhile riding the next.
function sendShellKeys(tab, data) {
  if (tab.state !== 'open') return;
  tab.typed += data;
  if (!tab.isSending) flushShellKeys(tab);
}

function flushShellKeys(tab) {
  if (tab.state !== 'open') { tab.isSending = false; return; }
  if (!tab.typed && tab.isClearAsked) {
    tab.isClearAsked = false;
    tab.isSending = true;
    api('/api/terminal/clear', { terminal_id: tab.terminal_id })
      .then((reply) => {
        if (!reply || reply.code) showClearing(tab, false);
        flushShellKeys(tab);
      });
    return;
  }
  if (!tab.typed) { tab.isSending = false; return; }
  const text = tab.typed;
  tab.typed = '';
  tab.isSending = true;
  api('/api/terminal/input', { terminal_id: tab.terminal_id, data: textBase64(text) })
    .then(() => flushShellKeys(tab));
}

// Closing a tab ends its window's stream, and with it a plain session.
function closeShell(tab) {
  if (tab.state === 'open') api('/api/terminal/close', { terminal_id: tab.terminal_id });
  if (tab.session_id) closedSessions.add(tab.hub_id + '/' + tab.session_id);
  dropShell(tab);
}

// A tab goes; the one that took its place, else the one before it, shows.
function dropShell(tab) {
  const index = shellTabs.indexOf(tab);
  if (index < 0) return;
  shellTabs.splice(index, 1);
  tab.state = 'closed';
  tab.term.dispose();
  tab.pane.remove();
  if (activeShell === tab.key) {
    const next = shellTabs[index] || shellTabs[index - 1];
    activeShell = next ? next.key : '';
  }
  redraw();
}

// A pane fits its surface only when the answer changed: fitting redraws the
// terminal, and the observer that noticed would bring it straight back.
function fitShell(tab) {
  if (!tab || tab.pane.className !== 'term_pane' || tab.pane.clientWidth === 0) return;
  const proposed = tab.fit.proposeDimensions();
  if (!proposed || (proposed.cols === tab.term.cols && proposed.rows === tab.term.rows)) return;
  tab.fit.fit();
}

function fitActiveShell() {
  const tab = activeTab();
  if (!tab) return;
  fitShell(tab);
  if (shouldFocusShell) {
    shouldFocusShell = false;
    tab.term.focus();
  }
}

// The palette the shells draw in: the default colours, the cursor and the
// selection from the page's own tokens, the 16 ANSI colours fixed.
function terminalTheme() {
  const style = window.getComputedStyle(document.documentElement);
  const token = (name) => style.getPropertyValue(name).trim();
  return Object.assign({
    background: token('--color-bg'),
    foreground: token('--color-text'),
    cursor: token('--color-accent'),
    cursorAccent: token('--color-bg'),
    selectionBackground: token('--color-terminal-selection'),
  }, TERMINAL_PALETTE);
}

// Every open shell takes the page's palette at once when the theme changes.
function paintShells() {
  const themeKey = document.documentElement.dataset.theme;
  if (themeKey === shellThemeKey) return;
  shellThemeKey = themeKey;
  for (const tab of shellTabs) tab.term.options.theme = terminalTheme();
}

function textBase64(text) {
  let binary = '';
  for (const byte of new TextEncoder().encode(text)) binary += String.fromCharCode(byte);
  return btoa(binary);
}

function base64Bytes(encoded) {
  const binary = atob(encoded);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }
  return bytes;
}

// --- the Files page: Configure, Open once mounted, and Mount or Unmount ---

// A form staged for an entry no hub carries any more is gone.
function dropStaleFileStages(state) {
  const present = new Set((state.services || []).map(serviceKey));
  for (const key of Object.keys(fileStaged)) {
    if (!present.has(key)) delete fileStaged[key];
  }
}

// The codes a declared share's record leaves only with a new login: mounting
// it again with the kept one would be refused again, so Mount opens Configure.
const LOGIN_CODES = ['share_login_rejected', 'share_access_denied', 'credentials_missing'];

// Whether a staged form holds everything a mount needs: every place has its
// default, and a declared share needs a user name.
function isMountFormFilled(staged, entry) {
  return !entry.is_declared || !!staged.username;
}

// Whether a record failed for its login, which only a declared share's form
// can mend; a machine's share reads its login from the hub at every mount.
function isLoginRefused(entry, record) {
  return !!entry.is_declared && !!record && LOGIN_CODES.indexOf(record.code) >= 0;
}

// A stage stays through a failed mount and goes once the share is mounted.
function drawFileEntry(card, state, hub, entry) {
  const key = serviceKey(entry);
  const payload = entry.payload || {};
  const records = (state.mounts || []).filter(
    (record) => record.hub_id === entry.hub_id && record.entry_id === entry.id);
  const record = records[0];
  if (record && record.is_attached && !entry.job && fileStaged[key]
    && fileStaged[key].is_sent) {
    delete fileStaged[key];
  }
  const staged = fileStaged[key];
  const config = document.createElement('button');
  config.type = 'button';
  config.className = 'bordered';
  config.textContent = t('ui.configure');
  config.disabled = !isEntryFree(hub, entry);
  config.onclick = () => openFileDialog(entry, record);
  const mount = mountButton(state, hub, entry, record, staged);
  const extras = [];
  for (const each of records) {
    extras.push(drawMountRecord(each));
    // On macOS the volume is listed in the Finder under the server it came
    // from.
    if (isMac() && each.is_attached && each.path) {
      extras.push(noteLine(t('ui.mount_finder', { server: each.server || LOOPBACK_SERVER })));
    }
  }
  const actions = [config];
  if (record && record.is_attached) actions.push(openFolderButton(hub, entry, record));
  actions.push(mount);
  card.appendChild(entryRow(hub, entry,
    '//' + (payload.host || '') + '/' + (payload.share || ''),
    '', actions, mountReason(hub, entry, record, mount), extras,
    fileTitle(entry)));
}

// Open: a mounted record's place in the system's file manager, at once and
// with no job.
function openFolderButton(hub, entry, record) {
  const open = document.createElement('button');
  open.type = 'button';
  open.textContent = t('ui.app.open');
  open.disabled = !isEntryFree(hub, entry);
  open.onclick = () => serviceAction('file',
    { action: 'open', hub_id: entry.hub_id, record_id: record.record_id });
  return open;
}

// A share's row title: the share's name, and `<share> (<account>)` for a
// folder share's entry. Its payload names the account it logs in as.
function fileTitle(entry) {
  const account = (entry.payload || {}).account || '';
  return account ? entry.title + ' (' + account + ')' : entry.title;
}

// Why Mount cannot run, empty while it can: the hub, the share's health, or
// a declared share's stage with no user name.
function mountReason(hub, entry, record, mount) {
  if (!mount.disabled || entryWork(hub, entry)) return '';
  return entryReason(hub, entry, !(record && record.is_attached))
    || (entry.is_declared ? t('ui.reason.mount_user') : '');
}

// The record's button, after Configure: Mount, its job while it mounts,
// Unmount once mounted whatever the stage holds, its job while it unmounts.
// A machine's share mounts at the first press at its default place; a stage
// wins over a record not mounted: what it holds is sent as a fresh mount,
// and it is kept until the share is mounted. After a refused login on a
// declared share the press opens Configure instead.
function mountButton(state, hub, entry, record, staged) {
  if (entry.job) {
    return jobButton('', entry.job, entry.job === 'unmounting' ? 'danger' : '');
  }
  if (record && record.state === 'unmounting') {
    return jobButton('', 'unmounting', 'danger');
  }
  if (record && MOUNT_BUSY_STATES.indexOf(record.state) >= 0) {
    return jobButton('', 'mounting');
  }
  const button = document.createElement('button');
  button.type = 'button';
  const isFree = isEntryFree(hub, entry);
  if (record && record.is_attached) {
    button.className = 'danger';
    button.textContent = t('ui.unmount');
    button.disabled = !isFree;
    button.onclick = () => serviceAction('file',
      { action: 'unmount', hub_id: entry.hub_id, record_id: record.record_id });
    return button;
  }
  if (isLoginRefused(entry, record)) {
    // Nothing to retry with: the press opens Configure, the login prefilled.
    button.textContent = t('ui.mount');
    button.disabled = !isFree;
    button.onclick = () => openFileDialog(entry, record);
    return button;
  }
  if (staged) {
    button.textContent = t('ui.mount');
    button.disabled = !isFree || isUnhealthy(entry) || !isMountFormFilled(staged, entry);
    button.onclick = () => sendFileMount(entry, staged);
    return button;
  }
  if (record === undefined) {
    button.textContent = t('ui.mount');
    button.disabled = !isFree || isUnhealthy(entry) || !!entry.is_declared;
    button.onclick = () => serviceAction('file',
      { action: 'mount', hub_id: entry.hub_id, id: entry.id, path: '' });
    return button;
  }
  button.textContent = t('ui.mount');
  button.disabled = !isFree || isUnhealthy(entry);
  button.onclick = () => serviceAction('file',
    { action: 'mount', hub_id: entry.hub_id, record_id: record.record_id });
  return button;
}

// A stage sent as a fresh mount, kept until the share is mounted. A
// declared share sends the stage's login; a machine's share takes its login
// from the hub.
function sendFileMount(entry, staged) {
  staged.is_sent = true;
  const body = { action: 'mount', hub_id: entry.hub_id, id: entry.id, path: staged.path };
  if (entry.is_declared) {
    body.username = staged.username;
    body.password = staged.password;
  }
  serviceAction('file', body);
}

// A declared share's new login, saved on its record and mounted at once.
function sendFileLogin(entry, record, staged) {
  staged.is_sent = true;
  serviceAction('file', {
    action: 'set', hub_id: entry.hub_id, record_id: record.record_id,
    username: staged.username, password: staged.password,
  });
}

// A record's own line carries only where it stands: the words, never a
// button.
function drawMountRecord(record) {
  const line = document.createElement('div');
  line.className = 'rec';
  const isBusy = MOUNT_BUSY_STATES.indexOf(record.state) >= 0;
  const isUnmounting = record.state === 'unmounting';
  const status = isBusy ? t('ui.job.mounting')
    : isUnmounting ? t('ui.job.unmounting')
    : record.code ? wordCode(record.code, record.params)
    : record.is_attached ? '' : t('ui.not_attached');
  const tone = isBusy || isUnmounting ? 'pulse'
    : record.is_attached ? 'ok' : record.code ? 'bad' : 'off';
  line.appendChild(marker(tone));
  const path = document.createElement('span');
  path.className = 'path';
  path.textContent = record.path
    ? record.path + (status ? ' — ' + status : '') : status;
  line.appendChild(path);
  return line;
}

// Configure: the share's dialog, on its saved stage, else on the record's
// place and login, else on the defaults: a declared share's user name and
// password, then the place. Save keeps the stage for the next Mount, and
// after a refused login mounts with the new login at once; Cancel keeps
// nothing. The frame is lit while the dialog differs from what it opened on.
function openFileDialog(entry, record) {
  const key = serviceKey(entry);
  const state = lastState;
  const held = fileStaged[key];
  const draft = held
    ? { username: held.username, password: held.password, path: held.path }
    : {
      username: record ? (record.username || '') : '',
      password: '',
      path: record && record.path ? record.path : (entry.mount_default || ''),
    };
  const isDriveLetter = (state.mount_location_shape || 'path') === 'drive_letter';
  if (isDriveLetter && !draft.path) draft.path = (state.mount_location_choices || [])[0] || '';
  const opened = JSON.stringify(draft);
  const overlay = document.createElement('div');
  overlay.className = 'overlay';
  const modal = document.createElement('div');
  modal.className = 'card modal';
  const save = document.createElement('button');
  save.type = 'button';
  save.className = 'commit';
  save.textContent = t('ui.save');
  const close = () => { closeDialog(overlay); redraw(); };
  save.onclick = () => {
    if (!isMountFormFilled(draft, entry)) return;
    const stage = Object.assign({}, draft);
    fileStaged[key] = stage;
    if (isLoginRefused(entry, record) && !entry.job) sendFileLogin(entry, record, stage);
    close();
  };

  function refresh() {
    modal.classList.toggle('dirty', JSON.stringify(draft) !== opened);
    save.disabled = !isMountFormFilled(draft, entry);
  }

  function render() {
    const scrolled = modalBodyScroll(modal);
    clearChildren(modal);
    modal.appendChild(dialogTitle(t('ui.configure'), fileTitle(entry)));
    const body = modalBody(modal);
    if (entry.is_declared) {
      const users = ((entry.payload || {}).users || []).filter(
        (user) => typeof user === 'string' && user);
      const fields = [
        ['username', t('ui.username_hint'), 'text'],
        ['password', t('ui.password_hint'), 'password'],
      ];
      for (const [name, hint, type] of fields) {
        const line = document.createElement('div');
        line.className = 'row';
        const input = document.createElement('input');
        input.type = type;
        input.placeholder = hint;
        input.value = draft[name];
        input.oninput = () => { draft[name] = input.value; refresh(); };
        if (name === 'username' && users.length) {
          line.appendChild(userList(input, users, 'users_' + key));
        }
        line.appendChild(input);
        body.appendChild(line);
      }
    }
    if (isDriveLetter) {
      body.appendChild(driveLetterLine(draft, state, refresh));
    } else {
      body.appendChild(mountPathLine(draft, refresh, render));
    }
    const actions = document.createElement('div');
    actions.className = 'form_actions';
    const cancel = document.createElement('button');
    cancel.type = 'button';
    cancel.className = 'ghost';
    cancel.textContent = t('ui.cancel');
    cancel.onclick = close;
    actions.appendChild(cancel);
    actions.appendChild(save);
    modal.appendChild(actions);
    body.scrollTop = scrolled;
    refresh();
  }

  render();
  overlay.appendChild(modal);
  overlay.onclick = (event) => { if (event.target === overlay) close(); };
  openDialog(overlay);
}

// The share's own users offered under the user name field, typed text
// accepted beside them.
function userList(input, users, id) {
  const list = document.createElement('datalist');
  list.id = id;
  for (const user of users) {
    const option = document.createElement('option');
    option.value = user;
    list.appendChild(option);
  }
  input.setAttribute('list', id);
  return list;
}

// A directory under the home, with a Browse button that lists it as this
// person. The default is ~/remote/<machine>-<share>, and
// ~/remote/<machine>-<share>-<account> for a folder share's entry.
function mountPathLine(draft, onChange, onBrowsed) {
  const pathLine = document.createElement('div');
  pathLine.className = 'row';
  const path = document.createElement('input');
  path.placeholder = t('ui.path_hint');
  path.value = draft.path;
  path.oninput = () => { draft.path = path.value; onChange(); };
  const browse = document.createElement('button');
  browse.type = 'button';
  browse.className = 'bordered';
  browse.textContent = t('ui.browse');
  browse.onclick = () => openBrowser(draft.path, (chosen) => {
    draft.path = chosen;
    onBrowsed();
  });
  pathLine.appendChild(path);
  pathLine.appendChild(browse);
  return pathLine;
}

// A drive letter picked from the ones still free, the first free one by
// default, with a caption naming where the share turns up.
function driveLetterLine(draft, state, onChange) {
  const wrap = document.createElement('div');
  const letters = (state.mount_location_choices || []).slice();
  if (draft.path && letters.indexOf(draft.path) < 0) letters.unshift(draft.path);
  const options = letters.map((letter) => (
    { value: letter, label: t('ui.mount_drive_label') + ' ' + letter }));
  const select = picker('mount_drive', options, draft.path,
    (value) => { draft.path = value; onChange(); }, false);
  const caption = document.createElement('div');
  caption.className = 'feat';
  const note = document.createElement('div');
  note.className = 'note';
  note.textContent = t('ui.mount_drive_caption');
  caption.appendChild(note);
  wrap.appendChild(select);
  wrap.appendChild(caption);
  return wrap;
}

// --- the SSH page: the jump hosts, the port forwards, then the machines SSH
// programs reach ---

// The code the last press on the SSH switch failed with, null after a
// press that was kept.
let sshIncludeError = null;
// A jump host's name: what an SSH program's Host line takes, never a
// machine's own name.
const JUMP_NAME_SHAPE = /^[A-Za-z0-9._-]+$/;
const JUMP_HOST_SHAPE = /^[^\s@"]+$/;
const JUMP_ACCOUNT_SHAPE = /^[^\s"@]*$/;
const SSH_HOST_SUFFIX = '.nt';
const SSH_PORT_DEFAULT = 22;
const SSH_PORT_FIRST = 1;

// The jump hosts card, the port forwards card, then the machines card.
function drawSsh(state) {
  const page = document.createElement('div');
  page.className = 'settings_page';
  page.appendChild(jumpHostsCard(state));
  page.appendChild(forwardsCard(state));
  page.appendChild(sshMachinesCard(state));
  return page;
}

// The switch that puts the Include line in ~/.ssh/config, acted on at once,
// and its hint; then one row per machine with SSH, as `nclient ssh list`
// prints it.
function sshMachinesCard(state) {
  const card = document.createElement('div');
  card.className = 'card settings';
  card.appendChild(cardHeader(t('ui.ssh.machines')));
  const isOn = !!state.is_ssh_include_enabled;
  card.appendChild(flagSwitch(t('ui.settings.ssh_include'), isOn, true, async () => {
    const reply = await send('/api/settings/set', { is_ssh_include_enabled: !isOn });
    sshIncludeError = reply && reply.code ? reply : null;
    redraw();
  }));
  const hint = document.createElement('div');
  hint.className = 'hint';
  hint.textContent = t('ui.settings.ssh_include_hint');
  card.appendChild(hint);
  if (sshIncludeError) card.appendChild(errorLine(wordError(sshIncludeError)));
  const list = document.createElement('div');
  const machines = sshMachines(state);
  for (const machine of machines) list.appendChild(sshMachineRow(state, machine));
  if (machines.length === 0) list.appendChild(emptyRow(t('ui.empty_ssh')));
  card.appendChild(list);
  return card;
}

// The machines with SSH of every connected hub, in the hubs' order.
function sshMachines(state) {
  const hubs = (state.hubs || []).filter(isReachable);
  return (state.ssh_machines || []).filter(
    (machine) => hubs.some((hub) => hub.hub_id === machine.hub_id));
}

function hubOf(state, hubId) {
  return (state.hubs || []).find((hub) => hub.hub_id === hubId) || {};
}

// One machine: its name, the hub it is on, and a mono line per account, the
// default first: the name SSH programs use, the fixed local address and the
// key file.
function sshMachineRow(state, machine) {
  const extras = (machine.accounts || []).map((entry) => {
    const line = document.createElement('div');
    line.className = 'sub';
    const port = typeof entry.local_port === 'number' && entry.local_port > 0
      ? ' · ' + LOOPBACK_SERVER + ':' + entry.local_port : '';
    const keyFile = entry.key_file ? ' · ' + entry.key_file : '';
    line.textContent = entry.account + '@' + machine.host + SSH_HOST_SUFFIX + port + keyFile;
    return line;
  });
  return rowElement({
    tone: isUnhealthy(machine) ? 'wait' : 'ok',
    title: machine.name,
    word: isUnhealthy(machine) ? t('ui.unhealthy') : '',
    provider: t('ui.machine_provided_by',
      { hub: hubName(hubOf(state, machine.hub_id)), device: machine.name }),
    extras: extras,
  });
}

// The machine a jump host goes through, while a connected hub offers it.
function jumpVia(state, jump) {
  return sshMachines(state).find((machine) => machine.hub_id === jump.via_hub_id
    && machine.device_id === jump.via_device_id) || null;
}

// Add in the header; one row per jump host, nothing else while there is
// none.
function jumpHostsCard(state) {
  const card = document.createElement('div');
  card.className = 'card';
  const add = document.createElement('button');
  add.type = 'button';
  add.textContent = t('ui.ssh.add');
  add.disabled = sshMachines(state).length === 0;
  add.onclick = () => openJumpDialog(state, null);
  card.appendChild(cardHeader(t('ui.ssh.jump_hosts'), add));
  if (add.disabled) card.appendChild(reasonLine(t('ui.reason.jump_no_machine')));
  for (const jump of state.ssh_jump_hosts || []) card.appendChild(jumpRow(state, jump));
  return card;
}

// One jump host: the name SSH programs use, the account when it has one,
// the host and the port it reaches, and the machine it goes through with
// that machine's hub; Edit, then Delete, armed on the first press.
function jumpRow(state, jump) {
  const via = jumpVia(state, jump);
  const edit = document.createElement('button');
  edit.type = 'button';
  edit.className = 'bordered';
  edit.textContent = t('ui.ssh.edit');
  edit.onclick = () => openJumpDialog(state, jump);
  const remove = armedButton('jump:' + jump.name, t('ui.ssh.delete'),
    t('ui.ssh.delete_armed'), () => send('/api/ssh/jump/remove', { name: jump.name }));
  const viaWord = via ? t('ui.ssh.via', {
    machine: via.host + SSH_HOST_SUFFIX, hub: hubName(hubOf(state, via.hub_id)),
  }) : '';
  return rowElement({
    tone: !via || isUnhealthy(via) ? 'wait' : 'ok',
    title: jump.name,
    word: via ? '' : t('ui.ssh.via_gone'),
    mono: (jump.account ? jump.account + '@' : '') + jump.host + ':' + jump.port
      + (jump.key_file ? ' · ' + jump.key_file : ''),
    provider: viaWord,
    actions: [edit, remove],
  });
}

// Whether a field holds a port an SSH server may listen on.
function isSshPort(value) {
  const number = Number(value);
  return value !== '' && Number.isInteger(number) && number >= SSH_PORT_FIRST
    && number <= PORT_LAST;
}

// Add or Edit: the name, the host, the port, the machine it goes through,
// then an optional account and an optional key file. Save is lit once
// anything differs, and acts once the name, the host, the port and the
// machine hold values it takes; the first value it does not take is named
// under the fields.
function openJumpDialog(state, jump) {
  const machines = sshMachines(state);
  const viaKey = (machine) => machine.hub_id + '/' + machine.device_id;
  const opened = jump ? {
    name: jump.name, host: jump.host, port: String(jump.port), account: jump.account,
    via: jump.via_hub_id + '/' + jump.via_device_id, key_file: jump.key_file || '',
  } : {
    name: '', host: '', port: String(SSH_PORT_DEFAULT), account: '',
    via: machines.length ? viaKey(machines[0]) : '', key_file: '',
  };
  const draft = Object.assign({}, opened);
  const others = (state.ssh_jump_hosts || []).filter(
    (other) => !jump || other.name !== jump.name).map((other) => other.name);
  const viaOptions = machines.map((machine) => ({
    value: viaKey(machine),
    label: machine.host + SSH_HOST_SUFFIX + ' · ' + hubName(hubOf(state, machine.hub_id)),
  }));
  if (!viaOptions.some((option) => option.value === draft.via)) {
    viaOptions.unshift({ value: draft.via, label: t('ui.ssh.via_gone') });
  }
  const overlay = document.createElement('div');
  overlay.className = 'overlay';
  const modal = document.createElement('div');
  modal.className = 'card modal';
  modal.appendChild(dialogTitle(
    t(jump ? 'ui.ssh.jump_edit_title' : 'ui.ssh.jump_add_title'), jump ? jump.name : ''));
  const body = modalBody(modal);
  const fields = [
    ['name', 'server1', 'text'],
    ['host', 'server1.example.org', 'text'],
    ['port', String(SSH_PORT_DEFAULT), 'number'],
    ['via'],
    ['account', '', 'text'],
    ['key_file', '~/.ssh/id_ed25519', 'text'],
  ];
  for (const [name, hint, type] of fields) {
    const label = document.createElement('label');
    label.textContent = t('ui.ssh.field.' + name);
    body.appendChild(label);
    if (name === 'via') {
      body.appendChild(picker('jump_via', viaOptions, draft.via,
        (value) => { draft.via = value; check(); }, false));
      continue;
    }
    const input = document.createElement('input');
    input.type = type;
    input.placeholder = hint;
    input.value = draft[name];
    input.oninput = () => { draft[name] = input.value; check(); };
    body.appendChild(input);
  }
  const why = reasonLine('');
  modal.appendChild(why);
  const actions = document.createElement('div');
  actions.className = 'form_actions';
  const cancel = document.createElement('button');
  cancel.type = 'button';
  cancel.className = 'ghost';
  cancel.textContent = t('ui.cancel');
  const save = document.createElement('button');
  save.type = 'button';
  save.className = 'commit';
  save.textContent = t('ui.save');
  actions.appendChild(cancel);
  actions.appendChild(save);
  modal.appendChild(actions);

  // The first value the form does not take, empty while each it holds is
  // taken; a field left empty is not named.
  function wrongWord() {
    const name = draft.name.trim();
    if (name && (!JUMP_NAME_SHAPE.test(name) || name.toLowerCase().endsWith(SSH_HOST_SUFFIX))) {
      return t('ui.reason.jump_name_shape');
    }
    if (others.indexOf(name) >= 0) return t('ui.reason.jump_name_taken', { name: name });
    const host = draft.host.trim();
    if (host && !JUMP_HOST_SHAPE.test(host)) return t('ui.reason.jump_host_shape');
    if (draft.port.trim() && !isSshPort(draft.port.trim())) {
      return t('ui.reason.jump_port_range');
    }
    if (!JUMP_ACCOUNT_SHAPE.test(draft.account.trim())) {
      return t('ui.reason.jump_account_shape');
    }
    return '';
  }
  function isFilled() {
    return !!(draft.name.trim() && draft.host.trim() && draft.port.trim())
      && machines.some((machine) => viaKey(machine) === draft.via);
  }
  function check() {
    const wrong = wrongWord();
    const isDirty = JSON.stringify(draft) !== JSON.stringify(opened);
    why.textContent = wrong;
    save.disabled = !!wrong || !isFilled() || !isDirty;
    modal.classList.toggle('dirty', isDirty);
  }
  const close = () => { closeDialog(overlay); redraw(); };
  save.onclick = async () => {
    save.disabled = true;
    const [viaHubId, viaDeviceId] = draft.via.split('/');
    const reply = await api('/api/ssh/jump/set', {
      original: jump ? jump.name : '',
      name: draft.name.trim(),
      host: draft.host.trim(),
      port: Number(draft.port.trim()),
      account: draft.account.trim(),
      via_hub_id: viaHubId,
      via_device_id: viaDeviceId,
      key_file: draft.key_file.trim(),
    });
    if (reply && reply.code) {
      why.textContent = wordError(reply);
      save.disabled = false;
      return;
    }
    closeDialog(overlay);
    if (reply) { lastSerialized = JSON.stringify(reply); draw(reply); }
  };
  cancel.onclick = close;
  overlay.appendChild(modal);
  overlay.onclick = (event) => { if (event.target === overlay) close(); };
  check();
  openDialog(overlay);
}

// The forward the last press on Start, Stop or Delete was refused for, and
// the refusal: {name, reply}, null after a press that was kept.
let forwardError = null;

// The key of the way a forward goes through, as forwardWays lists it.
function forwardWayKey(forward) {
  return forward.via_kind === 'jump' ? 'jump/' + forward.via_jump
    : ['machine', forward.via_hub_id, forward.via_device_id, forward.via_account].join('/');
}

// Every way a forward can go through: each account of each machine with SSH,
// the account named when the machine has several, then each jump host.
function forwardWays(state) {
  const ways = [];
  for (const machine of sshMachines(state)) {
    const accounts = machine.accounts || [];
    for (const entry of accounts) {
      const host = (accounts.length > 1 ? entry.account + '@' : '') + machine.host
        + SSH_HOST_SUFFIX;
      const hub = hubName(hubOf(state, machine.hub_id));
      const way = {
        via_kind: 'machine', via_hub_id: machine.hub_id, via_device_id: machine.device_id,
        via_account: entry.account, via_jump: '', host: machine.host + SSH_HOST_SUFFIX,
        label: host + ' · ' + hub, line: t('ui.ssh.via', { machine: host, hub: hub }),
      };
      way.value = forwardWayKey(way);
      ways.push(way);
    }
  }
  for (const jump of state.ssh_jump_hosts || []) {
    const way = {
      via_kind: 'jump', via_hub_id: '', via_device_id: '', via_account: '',
      via_jump: jump.name, host: jump.name, label: jump.name, line: t('ui.ssh.via_jump', { jump: jump.name }),
    };
    way.value = forwardWayKey(way);
    ways.push(way);
  }
  return ways;
}

// What a forward's way lacks: its jump host, or the machine it or its jump
// host goes through; empty while the way is there.
function forwardGone(state, forward) {
  if (forward.via_kind === 'jump') {
    const jump = (state.ssh_jump_hosts || []).find((held) => held.name === forward.via_jump);
    if (!jump) return t('ui.ssh.jump_gone');
    return jumpVia(state, jump) ? '' : t('ui.ssh.via_gone');
  }
  const isThere = forwardWays(state).some((way) => way.value === forwardWayKey(forward));
  return isThere ? '' : t('ui.ssh.via_gone');
}

// A host and a port as one address, an IPv6 host in brackets.
function hostPort(host, port) {
  return (host.indexOf(':') >= 0 ? '[' + host + ']' : host) + ':' + port;
}

// The address a forward reaches: the machine or the jump host by its name
// when the target is its own loopback, else the target host.
function forwardFar(forward, way) {
  const name = way ? way.host : forward.via_jump;
  const host = forward.target_host === LOOPBACK_SERVER && name ? name : forward.target_host;
  return hostPort(host, forward.target_port);
}

// Add in the header; one row per forward, nothing else while there is none.
function forwardsCard(state) {
  const card = document.createElement('div');
  card.className = 'card';
  const add = document.createElement('button');
  add.type = 'button';
  add.textContent = t('ui.ssh.add');
  add.disabled = sshMachines(state).length === 0;
  add.onclick = () => openForwardDialog(state, null);
  card.appendChild(cardHeader(t('ui.ssh.forwards'), add));
  if (add.disabled) card.appendChild(reasonLine(t('ui.reason.jump_no_machine')));
  for (const forward of state.ssh_forwards || []) card.appendChild(forwardRow(state, forward));
  return card;
}

// One press on a forward's row; its refusal stays on the row's error line
// until the next press.
async function forwardPress(name, path) {
  const reply = await send(path, { name: name });
  forwardError = reply && reply.code ? { name: name, reply: reply } : null;
  redraw();
}

// One forward: its name, the address it reaches, then the local address,
// and the way it goes through; while that way is gone, its line says so and
// Start is disabled; Edit, Start or Stop, then Delete, armed on the
// first press.
function forwardRow(state, forward) {
  const way = forwardWays(state).find((held) => held.value === forwardWayKey(forward));
  const gone = forwardGone(state, forward);
  const isOn = forward.state === 'running' || forward.state === 'failing';
  const edit = document.createElement('button');
  edit.type = 'button';
  edit.className = 'bordered';
  edit.textContent = t('ui.ssh.edit');
  edit.onclick = () => openForwardDialog(state, forward);
  const toggle = document.createElement('button');
  toggle.type = 'button';
  if (isOn) toggle.className = 'danger';
  toggle.textContent = t(isOn ? 'ui.ssh.stop' : 'ui.ssh.start');
  toggle.disabled = !isOn && !!gone;
  toggle.onclick = () => forwardPress(forward.name,
    isOn ? '/api/ssh/forward/stop' : '/api/ssh/forward/start');
  const remove = armedButton('forward:' + forward.name, t('ui.ssh.delete'),
    t('ui.ssh.delete_armed'), () => forwardPress(forward.name, '/api/ssh/forward/remove'));
  const isFailing = forward.state === 'failing';
  const refusal = forwardError && forwardError.name === forward.name
    ? wordError(forwardError.reply) : '';
  return rowElement({
    tone: gone || isFailing ? 'wait' : forward.state === 'running' ? 'ok' : 'off',
    title: forward.name,
    word: gone || (isFailing
      ? wordCode(forward.code, Object.assign({ port: forward.local_port }, forward.params))
      : ''),
    mono: t('ui.ssh.forward_line', {
      far: forwardFar(forward, way), local: LOOPBACK_SERVER + ':' + forward.local_port,
    }),
    provider: way ? way.line : '',
    error: refusal,
    reason: toggle.disabled ? t('ui.reason.forward_gone') : '',
    actions: [edit, toggle, remove],
  });
}

// Add or Edit: the way it goes through, the host and the port it reaches,
// an empty host the machine or the jump host itself, then the local port,
// the name and whether it starts with the client. Save is lit once anything
// differs, and acts once every field but the host holds a value it takes;
// the first value it does not take is named under the fields.
function openForwardDialog(state, forward) {
  const ways = forwardWays(state);
  const opened = forward ? {
    via: forwardWayKey(forward),
    target_host: forward.target_host === LOOPBACK_SERVER ? '' : forward.target_host,
    target_port: String(forward.target_port), local_port: String(forward.local_port),
    name: forward.name, is_autostart: !!forward.is_autostart,
  } : {
    via: ways.length ? ways[0].value : '', target_host: '', target_port: '', local_port: '',
    name: '', is_autostart: false,
  };
  const draft = Object.assign({}, opened);
  const others = (state.ssh_forwards || []).filter(
    (other) => !forward || other.name !== forward.name);
  const viaOptions = ways.map((way) => ({ value: way.value, label: way.label }));
  if (forward && !viaOptions.some((option) => option.value === draft.via)) {
    viaOptions.unshift({ value: draft.via, label: forwardGone(state, forward) });
  }
  const overlay = document.createElement('div');
  overlay.className = 'overlay';
  const modal = document.createElement('div');
  modal.className = 'card modal';
  modal.appendChild(dialogTitle(
    t(forward ? 'ui.ssh.forward_edit_title' : 'ui.ssh.forward_add_title'),
    forward ? forward.name : ''));
  const body = modalBody(modal);
  // The target host's hint: the machine or the jump host the forward goes
  // through, which an empty field reaches.
  const wayHost = () => {
    const way = ways.find((held) => held.value === draft.via);
    return way ? way.host : LOOPBACK_SERVER;
  };
  const fields = [
    ['via'],
    ['target_host', '', 'text'],
    ['target_port', '8888', 'number'],
    ['local_port', '8888', 'number'],
    ['name', 'jupyter', 'text'],
  ];
  let targetHost = null;
  for (const [name, hint, type] of fields) {
    const label = document.createElement('label');
    label.textContent = t('ui.ssh.field.' + name);
    body.appendChild(label);
    if (name === 'via') {
      body.appendChild(picker('forward_via', viaOptions, draft.via, (value) => {
        draft.via = value;
        if (targetHost) targetHost.placeholder = wayHost();
        check();
      }, false));
      continue;
    }
    const input = document.createElement('input');
    input.type = type;
    input.placeholder = name === 'target_host' ? wayHost() : hint;
    input.value = draft[name];
    input.oninput = () => { draft[name] = input.value; check(); };
    if (name === 'target_host') targetHost = input;
    body.appendChild(input);
  }
  let autostart = null;
  function placeAutostart() {
    const next = flagSwitch(t('ui.ssh.forward_autostart'), draft.is_autostart, true,
      () => { draft.is_autostart = !draft.is_autostart; placeAutostart(); check(); });
    if (autostart) autostart.replaceWith(next); else body.appendChild(next);
    autostart = next;
  }
  placeAutostart();
  const why = reasonLine('');
  modal.appendChild(why);
  const actions = document.createElement('div');
  actions.className = 'form_actions';
  const cancel = document.createElement('button');
  cancel.type = 'button';
  cancel.className = 'ghost';
  cancel.textContent = t('ui.cancel');
  const save = document.createElement('button');
  save.type = 'button';
  save.className = 'commit';
  save.textContent = t('ui.save');
  actions.appendChild(cancel);
  actions.appendChild(save);
  modal.appendChild(actions);

  // The first value the form does not take, empty while each it holds is
  // taken; a field left empty is not named.
  function wrongWord() {
    const host = draft.target_host.trim();
    if (host && !JUMP_HOST_SHAPE.test(host)) return t('ui.reason.jump_host_shape');
    if (draft.target_port.trim() && !isSshPort(draft.target_port.trim())) {
      return t('ui.reason.jump_port_range');
    }
    const localPort = draft.local_port.trim();
    if (!isPortField(localPort)) return t('ui.reason.port_range');
    if (localPort && others.some((other) => String(other.local_port) === localPort)) {
      return t('ui.reason.port_taken', { port: localPort });
    }
    const name = draft.name.trim();
    if (name && !JUMP_NAME_SHAPE.test(name)) return t('ui.reason.forward_name_shape');
    if (others.some((other) => other.name === name)) {
      return t('ui.reason.forward_name_taken', { name: name });
    }
    return '';
  }
  function isFilled() {
    return !!(draft.name.trim() && draft.local_port.trim() && draft.target_port.trim())
      && ways.some((way) => way.value === draft.via);
  }
  function check() {
    const wrong = wrongWord();
    const isDirty = JSON.stringify(draft) !== JSON.stringify(opened);
    why.textContent = wrong;
    save.disabled = !!wrong || !isFilled() || !isDirty;
    modal.classList.toggle('dirty', isDirty);
  }
  const close = () => { closeDialog(overlay); redraw(); };
  save.onclick = async () => {
    save.disabled = true;
    const way = ways.find((held) => held.value === draft.via);
    const reply = await api('/api/ssh/forward/set', {
      original: forward ? forward.name : '',
      name: draft.name.trim(),
      local_port: Number(draft.local_port.trim()),
      target_host: draft.target_host.trim() || LOOPBACK_SERVER,
      target_port: Number(draft.target_port.trim()),
      via_kind: way.via_kind,
      via_hub_id: way.via_hub_id,
      via_device_id: way.via_device_id,
      via_account: way.via_account,
      via_jump: way.via_jump,
      is_autostart: draft.is_autostart,
    });
    if (reply && reply.code) {
      why.textContent = wordError(reply);
      save.disabled = false;
      return;
    }
    closeDialog(overlay);
    if (reply) { lastSerialized = JSON.stringify(reply); draw(reply); }
  };
  cancel.onclick = close;
  overlay.appendChild(modal);
  overlay.onclick = (event) => { if (event.target === overlay) close(); };
  check();
  openDialog(overlay);
}

// --- the Settings page: About, then the window's own choices ---

// What the settings page holds before Save: {language, theme}, or null
// while it holds what the client uses.
let settingsDraft = null;

// The About card, the Update card, the Network card, then the settings
// card: the language and the palette, nothing sent until Save, the frame lit
// while the page holds a change.
function drawSettings(state) {
  const page = document.createElement('div');
  page.className = 'settings_page';
  page.appendChild(aboutSection(state));
  page.appendChild(updateCard(state));
  page.appendChild(networkCard(state));
  const saved = { language: language, theme: theme };
  const draft = settingsDraft || saved;
  const isDirty = draft.language !== saved.language || draft.theme !== saved.theme;
  const card = document.createElement('div');
  card.className = isDirty ? 'card settings dirty' : 'card settings';
  card.appendChild(cardHeader(t('ui.settings_title')));
  function stage(key, value) {
    settingsDraft = Object.assign({}, draft, { [key]: value });
    redraw();
  }
  const languageLabel = document.createElement('label');
  languageLabel.textContent = t('ui.language');
  card.appendChild(languageLabel);
  const languageOptions = LANGUAGES.map(
    (code) => ({ value: code, label: t('ui.language_name.' + code) }));
  card.appendChild(picker('language', languageOptions, draft.language,
    (value) => stage('language', value), false));
  const themeLabel = document.createElement('label');
  themeLabel.textContent = t('ui.theme');
  card.appendChild(themeLabel);
  const themeOptions = THEMES.map(
    (code) => ({ value: code, label: t('ui.theme_name.' + code) }));
  card.appendChild(picker('theme', themeOptions, draft.theme,
    (value) => stage('theme', value), false));
  const actions = document.createElement('div');
  actions.className = 'form_actions';
  const save = document.createElement('button');
  save.type = 'button';
  save.className = 'commit';
  save.textContent = t('ui.save');
  save.disabled = !isDirty;
  save.onclick = () => {
    settingsDraft = null;
    send('/api/settings/set', { language: draft.language, theme: draft.theme });
    redraw();
  };
  const cancel = document.createElement('button');
  cancel.type = 'button';
  cancel.className = 'ghost';
  cancel.textContent = t('ui.cancel');
  cancel.disabled = !isDirty;
  cancel.onclick = () => { settingsDraft = null; redraw(); };
  actions.appendChild(save);
  actions.appendChild(cancel);
  card.appendChild(actions);
  page.appendChild(card);
  return page;
}

// Network: the switch that tries to accept the routes of the virtual network
// in use, acted on at once, then the routes taken, or each route that holds
// them all back.
function networkCard(state) {
  const card = document.createElement('div');
  card.className = 'card settings';
  card.appendChild(cardHeader(t('ui.network_title')));
  const isOn = state.is_overlay_routes_wanted === true;
  card.appendChild(flagSwitch(t('ui.settings.overlay_routes'), isOn, true, () => {
    send('/api/settings/set', { is_overlay_routes_wanted: !isOn });
  }));
  const routes = state.overlay_routes;
  if (!isOn || !routes) return card;
  if (routes.state === 'held') {
    card.appendChild(errorLine(t('ui.settings.overlay_routes_held')));
    for (const overlap of routes.overlaps || []) {
      card.appendChild(errorLine(t('ui.settings.overlay_route_overlap', overlap)));
    }
    card.appendChild(noteLine(t('ui.settings.overlay_routes_return')));
  } else if ((routes.accepted || []).length > 0) {
    card.appendChild(noteLine(t('ui.settings.overlay_routes_accepted',
      { routes: routes.accepted.join(', ') })));
  } else {
    card.appendChild(noteLine(t('ui.settings.overlay_routes_none')));
  }
  return card;
}

// About, as the panel's About card: a header with the title, then two
// groups under their section labels, this machine and what the package
// carries; one row per fact, the label at the left and the value in mono at
// the right, a carried program's row ending in its Source link.
function aboutSection(state) {
  const card = document.createElement('div');
  card.className = 'card';
  card.appendChild(cardHeader(t('ui.about')));
  const about = document.createElement('div');
  about.className = 'about';
  const platform = state.platform || {};
  const versions = state.carried_versions || {};
  aboutGroup(about, t('ui.about_this_machine'), [
    [t('ui.about_machine'), state.hostname, []],
    [t('ui.about_platform'), platform.os + '/' + platform.arch, []],
  ]);
  const source = t('ui.about_source_link');
  aboutGroup(about, t('ui.about_carried'), [
    ['Neutrino Client ' + state.version, CLIENT_LICENCE,
      [[source, CLIENT_SOURCE]]],
  ].concat(CARRIED.filter((core) => !core.os || core.os === platform.os)
    .map((core) => {
    const version = versions[core.key];
    return [version ? core.name + ' ' + version : core.name, core.licence,
      [[source, carriedSource(core, version)]]];
  })));
  card.appendChild(about);
  return card;
}

// A card's header: its title, as About, Update, Settings and the SSH page's
// cards wear it, and the card's own action at its right.
function cardHeader(title, action) {
  const header = document.createElement('div');
  header.className = 'card_header';
  const heading = document.createElement('h2');
  heading.textContent = title;
  header.appendChild(heading);
  if (action) header.appendChild(action);
  return header;
}

// Update, under About: this client's version and the newer one once known,
// then Check for updates, which becomes the update itself once a newer
// client exists; each press is its job's indicator, a failure's code under
// the line. While the package downloads, its bar stands under the line and
// the button is Cancel.
function updateCard(state) {
  const update = state.client_update || {};
  const card = document.createElement('div');
  card.className = 'card';
  card.appendChild(cardHeader(t('ui.update.title')));
  const line = document.createElement('div');
  line.className = 'about_row';
  const key = document.createElement('span');
  key.className = 'about_key';
  key.textContent = t('ui.update.current');
  const value = document.createElement('span');
  value.className = 'about_value';
  value.textContent = state.version + (update.version
    ? ' · ' + t('ui.update.newer', { version: update.version }) : '');
  line.appendChild(key);
  line.appendChild(value);
  card.appendChild(line);
  if (!update.version && !update.job && !update.last_error
    && typeof update.checked_at === 'number') {
    card.appendChild(noteLine(t('ui.update.on_newest')));
  }
  if (update.last_error) card.appendChild(errorLine(wordError(update.last_error)));
  if (update.download) card.appendChild(downloadBar(update.download));
  const actions = document.createElement('div');
  actions.className = 'form_actions';
  let button;
  if (update.download) {
    const step = document.createElement('span');
    step.className = 'update_step';
    step.appendChild(spinner());
    step.appendChild(document.createTextNode(t('ui.job.downloading')));
    actions.appendChild(step);
    button = document.createElement('button');
    button.type = 'button';
    button.className = 'bordered';
    button.textContent = t('ui.cancel');
    button.onclick = () => send('/api/client/update/stop', {});
  } else if (update.version) {
    button = jobButton(t('ui.update.to', { version: update.version }),
      update.job === 'updating' ? 'updating' : '');
    if (!update.job) button.onclick = () => send('/api/client/update', {});
  } else if (update.job === 'checking') {
    button = jobButton('', 'checking', 'bordered');
  } else {
    button = document.createElement('button');
    button.type = 'button';
    button.className = 'bordered';
    button.appendChild(icon('refresh', 14));
    button.appendChild(document.createTextNode(t('ui.update.check')));
    button.onclick = () => send('/api/client/check', {});
  }
  actions.appendChild(button);
  card.appendChild(actions);
  return card;
}

// A package's download: its bar, how much is here with the speed and the time
// left at the right, then the site it comes from.
function downloadBar(download) {
  const total = download.total_bytes;
  const percent = total > 0 ? Math.floor(100 * download.received_bytes / total) : 0;
  const box = document.createElement('div');
  box.className = 'download';
  const track = document.createElement('div');
  track.className = 'progress_track';
  const fill = document.createElement('i');
  fill.style.width = percent + '%';
  track.appendChild(fill);
  box.appendChild(track);
  const line = document.createElement('div');
  line.className = 'download_line';
  const done = document.createElement('span');
  done.textContent = total > 0
    ? t('ui.update.progress', { percent: percent,
      done: fmtBytes(download.received_bytes), total: fmtBytes(total) })
    : fmtBytes(download.received_bytes);
  const speed = document.createElement('span');
  speed.textContent = download.speed_bytes > 0 && total > 0
    ? t('ui.update.speed', { speed: fmtBytes(download.speed_bytes),
      left: durationWords((total - download.received_bytes) / download.speed_bytes) })
    : fmtBytes(download.speed_bytes) + '/s';
  line.appendChild(done);
  line.appendChild(speed);
  box.appendChild(line);
  if (download.site) box.appendChild(noteLine(t('ui.update.site', { site: download.site })));
  return box;
}

// One group of About: its section label, then a row per [label, value,
// links], each link a short word after the value that opens the browser,
// as the panel's credits rows draw them.
function aboutGroup(about, title, rows) {
  const heading = document.createElement('div');
  heading.className = 'section_label';
  heading.textContent = title;
  about.appendChild(heading);
  for (const [name, value, links] of rows) {
    const row = document.createElement('div');
    row.className = 'about_row';
    const label = document.createElement('span');
    label.className = 'about_key';
    label.textContent = name;
    const text = document.createElement('span');
    text.className = 'about_value';
    text.textContent = (value || '') + (links.length ? ' — ' : '');
    links.forEach(([word, url], index) => {
      if (index) text.appendChild(document.createTextNode(' · '));
      text.appendChild(aboutLink(word, url));
    });
    row.appendChild(label);
    row.appendChild(text);
    about.appendChild(row);
  }
}

// One short link word of About, opened in the browser by the resident.
function aboutLink(word, url) {
  const link = document.createElement('a');
  link.className = 'about_link';
  link.href = url;
  link.textContent = word;
  link.onclick = (event) => {
    event.preventDefault();
    api('/api/open_link', { url: url });
  };
  return link;
}

// A carried program's source: at the tag of the version the package
// carries, its repository when no version is stamped.
function carriedSource(core, version) {
  if (!version) return core.repository;
  return core.repository + '/tree/' + fill(core.tag, { version: version });
}

// --- the one picker, and the dialogs ---

// Which picker is open, by the id the caller gave it. Kept outside the
// element so a redraw finds it again.
let openPicker = '';
// The gap between the field and its list, the margin the list keeps from
// the edge of the room it opens in, and the least height it takes: two rows.
const PICKER_GAP_PX = 4;
const PICKER_EDGE_PX = 12;
const PICKER_LIST_LEAST_PX = 72;

// The page's one dropdown: a field that opens a list of at most five rows
// and scrolls past that, after the hub's own credential picker. The list
// opens and closes inside the field's own element, so it works the same on
// the page and inside a dialog, and no redraw is needed to show it.
function picker(id, options, chosen, onPick, isDisabled) {
  const wrap = document.createElement('div');
  wrap.className = 'picker';
  let current = options.filter((option) => option.value === chosen)[0]
    || options[0];
  const field = document.createElement('button');
  field.type = 'button';
  field.className = 'picker_field';
  field.disabled = !!isDisabled;
  const label = document.createElement('span');
  label.textContent = current ? current.label : '';
  const caret = document.createElement('span');
  caret.className = 'caret';
  caret.textContent = '▾';
  field.appendChild(label);
  field.appendChild(caret);
  wrap.appendChild(field);

  function close() {
    const open = wrap.querySelector('.picker_list');
    if (open) open.remove();
    if (openPicker === id) openPicker = '';
  }
  function open() {
    closeEveryPicker();
    openPicker = id;
    const list = document.createElement('div');
    list.className = 'picker_list';
    for (const option of options) {
      const row = document.createElement('button');
      row.type = 'button';
      row.className = 'picker_row' +
        (current && option.value === current.value ? ' on' : '');
      row.textContent = option.label;
      row.disabled = !!option.is_disabled;
      if (option.title) row.title = option.title;
      row.onclick = (event) => {
        event.stopPropagation();
        current = option;
        label.textContent = option.label;
        close();
        onPick(option.value);
        settle();
      };
      list.appendChild(row);
    }
    wrap.appendChild(list);
    if (wrap.isConnected) placeList(wrap, list);
    else requestAnimationFrame(() => placeList(wrap, list));
  }
  field.onclick = (event) => {
    event.stopPropagation();
    if (wrap.querySelector('.picker_list')) { close(); settle(); } else open();
  };
  if (openPicker === id && !isDisabled) open();
  return wrap;
}

// The list opens under its field, and above it when less room is free under
// the field than the list needs and more is free above; the room is the
// window's and every scrolling box's around the field. The list is no
// taller than the room on its side, and two rows at least.
function placeList(wrap, list) {
  if (!wrap.isConnected) return;
  let top = 0;
  let bottom = window.innerHeight;
  for (let box = wrap.parentElement; box; box = box.parentElement) {
    if (getComputedStyle(box).overflowY === 'visible') continue;
    const rect = box.getBoundingClientRect();
    top = Math.max(top, rect.top);
    bottom = Math.min(bottom, rect.bottom);
  }
  const field = wrap.getBoundingClientRect();
  const below = bottom - field.bottom - PICKER_GAP_PX - PICKER_EDGE_PX;
  const above = field.top - top - PICKER_GAP_PX - PICKER_EDGE_PX;
  const height = list.offsetHeight;
  const isAbove = below < height && above > below;
  const room = isAbove ? above : below;
  list.classList.toggle('above', isAbove);
  if (room < height) {
    list.style.maxHeight = Math.max(PICKER_LIST_LEAST_PX, room) + 'px';
  }
}

// A click anywhere else closes whichever list is open.
function closeEveryPicker() {
  for (const list of document.querySelectorAll('.picker_list')) list.remove();
  openPicker = '';
}
document.addEventListener('click', () => {
  if (openPicker) { closeEveryPicker(); settle(); }
});

function modelSelect(id, models, chosen, onPick) {
  const options = [{ value: '', label: '(' + t('ui.gateway_default') + ')' }];
  for (const model of models) options.push({ value: model, label: model });
  const value = models.indexOf(chosen) >= 0 ? chosen : '';
  return picker(id, options, value, onPick, false);
}

// Save keeps every tool's row, on or off with its models, and hands on to
// onSave, which sends them at once when the gateway is in use. A row off
// keeps its models for the next time it is on.
function openConfigDialog(staged, models, address, onSave) {
  const draft = JSON.parse(JSON.stringify(staged.tool_configs || {}));
  for (const [tool] of AI_TOOLS) {
    const row = draft[tool] || (draft[tool] = {});
    if (typeof row.is_enabled !== 'boolean') {
      row.is_enabled = AI_TOOLS_ON_BY_DEFAULT.indexOf(tool) >= 0;
    }
  }
  const opened = JSON.stringify(draft);
  const overlay = document.createElement('div');
  overlay.className = 'overlay';
  const modal = document.createElement('div');
  modal.className = 'card modal ai_modal';
  modal.appendChild(dialogTitle(t('ui.config_title'), address));
  modal.appendChild(aiToolsBlock(draft, models,
    () => modal.classList.toggle('dirty', JSON.stringify(draft) !== opened)));

  const actions = document.createElement('div');
  actions.className = 'form_actions';
  const cancel = document.createElement('button');
  cancel.className = 'ghost';
  cancel.textContent = t('ui.cancel');
  cancel.onclick = () => { closeDialog(overlay); redraw(); };
  const save = document.createElement('button');
  save.className = 'commit';
  save.textContent = t('ui.save');
  save.onclick = () => {
    staged.tool_configs = draft;
    closeDialog(overlay);
    redraw();
    onSave();
  };
  actions.appendChild(cancel);
  actions.appendChild(save);
  modal.appendChild(actions);

  overlay.appendChild(modal);
  overlay.onclick = (event) => {
    if (event.target === overlay) { closeDialog(overlay); redraw(); }
  };
  openDialog(overlay);
  fitAiRows(modal.querySelector('.ai_list'));
}

// The AI tools block, the panel's account form block with one tab: its
// title with All on and All off, then one row per tool, a switch, the
// tool's glyph, its name and, while it is on, its pickers in two columns.
// Every change calls onChange.
function aiToolsBlock(draft, models, onChange) {
  const block = document.createElement('div');
  block.className = 'ai_block';
  const head = document.createElement('div');
  head.className = 'ai_head';
  const title = document.createElement('div');
  title.className = 'ai_title';
  title.textContent = t('ui.ai_tools.coding_agent');
  head.appendChild(title);
  const list = document.createElement('div');
  list.className = 'ai_list';
  function fill() {
    const scrolled = list.scrollTop;
    list.replaceChildren(...AI_TOOLS.map(([tool, icon]) =>
      aiToolRow(tool, icon, draft[tool], models, fill, onChange)));
    fitAiRows(list);
    list.scrollTop = scrolled;
    onChange();
  }
  for (const [word, isOn] of [['ui.ai_tools.all_on', true],
    ['ui.ai_tools.all_off', false]]) {
    const bulk = document.createElement('button');
    bulk.type = 'button';
    bulk.className = 'ghost';
    bulk.textContent = t(word);
    bulk.onclick = () => {
      for (const [tool] of AI_TOOLS) draft[tool].is_enabled = isOn;
      fill();
    };
    head.appendChild(bulk);
  }
  block.appendChild(head);
  block.appendChild(list);
  fill();
  return block;
}

function aiToolRow(tool, icon, config, models, refill, onChange) {
  const isOn = !!config.is_enabled;
  const row = document.createElement('div');
  row.className = isOn ? 'ai_row' : 'ai_row ai_off';
  const flip = flagSwitch('', isOn, true, () => {
    config.is_enabled = !isOn;
    refill();
  });
  const name = document.createElement('div');
  name.className = 'ai_name';
  // The glyph is the mask of a box in the text's colour, so the row tints
  // it and no markup is parsed into the page.
  const glyph = document.createElement('span');
  glyph.className = 'tool_icon';
  const mask = 'url("data:image/svg+xml,'
    + encodeURIComponent(TOOL_ICONS[icon] || TOOL_ICONS.generic || '') + '")';
  glyph.style.setProperty('-webkit-mask-image', mask);
  glyph.style.setProperty('mask-image', mask);
  name.appendChild(glyph);
  name.appendChild(document.createTextNode(t('ui.ai_tools.tool_' + tool)));
  const cells = document.createElement('div');
  cells.className = 'ai_cells';
  if (isOn) {
    for (const [label, control] of aiToolPickers(tool, config, models, onChange, refill)) {
      const cell = document.createElement('div');
      cell.className = control.classList.contains('switch')
        ? 'ai_cell ai_cell--switch' : 'ai_cell';
      const word = document.createElement('span');
      word.textContent = label;
      cell.appendChild(word);
      cell.appendChild(control);
      cells.appendChild(cell);
    }
  }
  row.appendChild(flip);
  row.appendChild(name);
  row.appendChild(cells);
  return row;
}

// One tool's pickers: Claude Code's four slots and its cache time's switch,
// Codex's model and effort,
// DeepSeek Harness none, every other tool's model.
function aiToolPickers(tool, config, models, onChange, refill) {
  const pick = (knob) => modelSelect('ai_' + tool + '_' + knob, models,
    config[knob] || '', (value) => { config[knob] = value; onChange(); });
  if (tool === 'dsh') return [];
  if (tool === 'claude') {
    const slotLabels = {
      default: t('ui.slot_default'), opus: t('ui.slot_opus'),
      sonnet: t('ui.slot_sonnet'), haiku: t('ui.slot_haiku'),
    };
    const pickers = CLAUDE_SLOTS.map((slot) => [slotLabels[slot], pick(slot)]);
    const isAutomatic = config.is_cache_time_automatic !== false;
    const flip = flagSwitch('', isAutomatic, true, () => {
      if (isAutomatic) config.is_cache_time_automatic = false;
      else delete config.is_cache_time_automatic;
      refill();
    });
    flip.setAttribute('aria-label', t('ui.ai_tools.cache_time'));
    pickers.push([t('ui.ai_tools.cache_time'), flip]);
    return pickers;
  }
  const pickers = [[t('ui.ai_tools.model'), pick('model')]];
  if (tool === 'codex') {
    const effortOptions = [
      { value: '', label: '(' + t('ui.gateway_default') + ')' }];
    for (const level of REASONING_EFFORTS)
      effortOptions.push({ value: level, label: level });
    const effortValue = REASONING_EFFORTS.indexOf(
      config.model_reasoning_effort) >= 0 ? config.model_reasoning_effort : '';
    pickers.push([t('ui.codex_effort'), picker(
      'ai_codex_effort', effortOptions, effortValue,
      (value) => { config.model_reasoning_effort = value; onChange(); }, false)]);
  }
  return pickers;
}

// The list shows its first rows whole and scrolls past them.
function fitAiRows(list) {
  if (!list || !list.isConnected) return;
  const rows = list.querySelectorAll('.ai_row');
  list.style.maxHeight = '';
  if (rows.length <= AI_TOOLS_ROWS_SHOWN) return;
  const last = rows[AI_TOOLS_ROWS_SHOWN - 1];
  const bottom = last.getBoundingClientRect().bottom - list.getBoundingClientRect().top;
  list.style.maxHeight = (bottom + list.scrollTop + 1) + 'px';
}

function openDialog(overlay) {
  openDialogs += 1;
  document.body.appendChild(overlay);
  settleInert();
}

// A draw replaces a focused form field, so a draw owed to a press waits for it.
function settle() {
  if (isDrawOwed && !isFieldFocused()) draw(lastState);
  if (pendingState !== null && canRedraw()) present(pendingState);
}

function isFieldFocused() {
  const active = document.activeElement;
  return !!active && active.tagName === 'INPUT';
}

function closeDialog(overlay) {
  openDialogs -= 1;
  overlay.remove();
  settleInert();
  settle();
}

// Marks the page and every dialog under the top one inert.
function settleInert() {
  const layers = document.querySelectorAll('.overlay');
  document.querySelector('.wrap').inert = layers.length > 0;
  layers.forEach((layer, index) => { layer.inert = index < layers.length - 1; });
}

// Escape closes an open list, else the top dialog, as a press on its backdrop.
document.addEventListener('keydown', (event) => {
  if (event.key !== 'Escape') return;
  const layers = document.querySelectorAll('.overlay');
  if (layers.length === 0) return;
  if (openPicker) { closeEveryPicker(); return; }
  layers[layers.length - 1].click();
});

// --- the browse dialog, fed by the client as this person ---

function parentPath(path) {
  const trimmed = path.replace(/\/+$/, '');
  const cut = trimmed.slice(0, trimmed.lastIndexOf('/'));
  return cut || '/';
}

function joinPath(path, name) {
  return (path === '/' ? '' : path) + '/' + name;
}

function openBrowser(startPath, onChoose) {
  const overlay = document.createElement('div');
  overlay.className = 'overlay';
  const modal = document.createElement('div');
  modal.className = 'card modal';
  const where = document.createElement('div');
  where.className = 'sub';
  const list = document.createElement('div');
  list.className = 'dirlist';
  const note = document.createElement('div');
  note.className = 'err';
  modal.appendChild(where);
  modal.appendChild(list);
  modal.appendChild(note);
  let current = '/';

  async function browseTo(path) {
    const reply = await api('/api/fs?path=' + encodeURIComponent(path));
    if (!reply) return;
    if (reply.code) {
      note.textContent = wordCode(reply.code, reply.params);
      return;
    }
    current = reply.path;
    where.textContent = current;
    note.textContent = '';
    clearChildren(list);
    if (current !== '/') {
      const up = document.createElement('button');
      up.textContent = t('ui.up');
      up.onclick = () => browseTo(parentPath(current));
      list.appendChild(up);
    }
    for (const name of reply.dirs) {
      const item = document.createElement('button');
      item.textContent = name + '/';
      item.onclick = () => browseTo(joinPath(current, name));
      list.appendChild(item);
    }
  }

  const actions = document.createElement('div');
  actions.className = 'form_actions';
  const create = document.createElement('button');
  create.className = 'bordered';
  create.textContent = t('ui.new_folder');
  create.onclick = async () => {
    const name = prompt(t('ui.new_folder_name'));
    if (!name) return;
    const reply = await api('/api/fs', { path: joinPath(current, name) });
    if (!reply) return;
    if (reply.code) {
      note.textContent = wordCode(reply.code, reply.params);
      return;
    }
    browseTo(current);
  };
  const choose = document.createElement('button');
  choose.textContent = t('ui.choose');
  choose.onclick = () => { closeDialog(overlay); onChoose(current); };
  const cancel = document.createElement('button');
  cancel.className = 'ghost';
  cancel.textContent = t('ui.cancel');
  cancel.onclick = () => { closeDialog(overlay); };
  actions.appendChild(create);
  actions.appendChild(choose);
  actions.appendChild(cancel);
  modal.appendChild(actions);

  overlay.appendChild(modal);
  overlay.onclick = (event) => {
    if (event.target === overlay) closeDialog(overlay);
  };
  openDialog(overlay);
  browseTo(parentPath(startPath || '/'));
}

bridgeReady().then(firstFrame);
