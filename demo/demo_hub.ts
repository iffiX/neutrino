import {
  DEMO_ACCOUNT,
  DEMO_MODULE_CATEGORIES,
  DEMO_MODULES,
  demoModule,
  moduleWebTitle,
} from "./demo_modules";
import type { DemoModuleSpec } from "./demo_modules";
import { demoWord } from "./demo_words";
import type { DemoWordKey } from "./demo_words";
import {
  DEMO_AI_ACCOUNT_MODELS,
  DEMO_MEDIA_MODELS,
  DEMO_AI_ACCOUNTS,
  DEMO_AI_DEVICE_LOGINS,
  DEMO_AI_JOURNAL_LINES,
  DEMO_AI_LOGIN_MODELS,
  DEMO_AI_LOGIN_PROVIDERS,
  DEMO_AI_PROVIDERS,
  DEMO_AI_STATUS,
  DEMO_CONTEXT_DEFAULTS,
  DEMO_CONTEXT_FALLBACK,
  DEMO_CONTEXT_SAVED,
  DEMO_ADDED_KINDS,
  DEMO_DIRECT,
  DEMO_GENERATED_CREDENTIALS,
  DEMO_HTTPS,
  DEMO_HUB_ADDRESS,
  DEMO_HUB_VERSION,
  DEMO_KEYS,
  DEMO_LOGINS,
  DEMO_MODEL_PRICES,
  DEMO_NEW_PODMAN_MACHINE,
  DEMO_OPENCODE_MODEL,
  DEMO_OPENFRP,
  DEMO_OPENFRP_TUNNELS,
  DEMO_OVERLAY_KINDS,
  DEMO_PRICES_SAVED,
  DEMO_RELAY,
  DEMO_RELEASE_SCAN,
  DEMO_SAKURAFRP_TUNNELS,
  DEMO_SETTINGS,
  DEMO_SOURCE_PRICES,
  DEMO_TERMINAL_SESSIONS,
  DEMO_TOKENS,
  demoAbout,
  demoAccounts,
  secondsAgo,
  sample,
} from "./demo_fixtures";
import { DemoAccess } from "./demo_access";
import { DemoAiTests } from "./demo_ai_tests";
import type { DemoTestTarget } from "./demo_ai_tests";
import { demoDataPaths } from "./demo_data_paths";
import {
  DemoEngine,
  demoEngineSpec,
  newEngine,
  sampleEngine,
} from "./demo_engines";
import { DEMO_ENGINES } from "./demo_engine_specs";
import { DemoNetwork, demoDnsLog } from "./demo_network";
import {
  DemoOllama,
  GPU_IDLE_MB,
  sampleModel,
  samplePull,
} from "./demo_ollama";
import type {
  DemoOllamaModel,
  DemoOllamaPull,
  DemoOllamaRow,
} from "./demo_ollama";
import { DemoProxy, DemoRefusal } from "./demo_proxy";
import {
  DEMO_INSTALLING,
  DEMO_UPDATE_TASK,
  demoRelease,
  demoUpdateLines,
  IS_INSTALLING_DEMO,
  stopDemoUpdate,
} from "./demo_update";
import {
  DEMO_STAT_BACKLOG,
  DemoStatsFeed,
  demoAiUsage,
  demoHistory,
  demoMetrics,
} from "./demo_traffic";
import type { DemoFrameReadings } from "./demo_traffic";
import { visibleLevels } from "../hub/frontend/src/ai_source_levels";
import type {
  AccountListView,
  AiCloudModelView,
  AiModelDefaultPrice,
  AiModelPrice,
  AiModelResponse,
  AiModelSourceView,
  AiProviderView,
  AiProvidersResponse,
  AiEngineModelView,
  AiEngineProvidersResponse,
  AiTestKind,
  AiTestSetting,
  AiTestView,
  AiUsageRange,
  AppEntryView,
  ApplyResult,
  CliproxyApiAccountsResponse,
  CliproxyApiLoginStartView,
  CliproxyApiLoginStateView,
  CliproxyApiStatusView,
  AppView,
  AuthState,
  AyakaleafDeviceView,
  BalancerSettings,
  ComfyuiDeviceView,
  ClientListView,
  ClientView,
  DeclaredAppCreate,
  DeviceFileListView,
  DeviceMetricsView,
  DeviceModuleListView,
  DeviceModuleView,
  DeviceView,
  DevicesResponse,
  EnabledAccountsView,
  FolderShareListView,
  GiteaDeviceView,
  InterfaceSettings,
  ModuleCatalogView,
  ModuleConflict,
  ModuleDataPath,
  ModuleDeviceState,
  ModuleTask,
  ModuleVersionView,
  NetworkModeKey,
  NetworkOptions,
  NetworkView,
  NodesResponse,
  EngineDeviceView,
  EngineSettingsUpdate,
  OllamaDeviceView,
  OllamaGpuSetting,
  OverlayChoiceView,
  PermissionRowView,
  PodmanDeviceView,
  PodmanMachine,
  ProxySettings,
  PublishedService,
  RemoteDesktopDeviceView,
  SambaStatus,
  ServiceListView,
  SettingsView,
  StatsFrame,
  TerminalSessionView,
  TrafficHistoryRange,
  WebShareCreatedView,
  WebShareEntryView,
  WebShareView,
} from "../hub/frontend/src/api_types";

/**
 * The fake hub: the state both halves of the page read, the panel's routes
 * over it, and its live sockets.
 */

/** A machine a client may open a terminal on, with what its shell shows. */
export interface DemoTerminalMachine {
  device_id: string;
  name: string;
  is_online: boolean;
  accounts: string[];
  hostname: string;
  platform_os: string;
  address: string;
  metrics_seed: number;
}

/** A response the panel's fetch returns. */
export interface DemoAnswer {
  status: number;
  body: unknown;
}

/** A language, a palette choice, or both, that one side is set to. */
export type DemoDisplayChange = Partial<
  Pick<SettingsView, "language" | "theme">
>;

/** The edition the panel is drawn as. */
export type DemoEdition = "cn" | "intl";

/** A frame of the event socket. */
interface DemoHubEvent {
  type: string;
  key: string;
  at: string;
  data?: unknown;
}

type DemoFrameSender = (frame: unknown) => void;
type DemoRoute = (query: URLSearchParams, body: DemoBody) => unknown;
type DemoBody = Record<string, unknown>;

/** A module on one machine. */
interface DemoModuleState {
  state: string;
  want: string;
  isShown: boolean;
  task: ModuleTask | null;
  isTermsAccepted: boolean;
  /** The version installed; empty for the module's sample version. */
  version: string;
  /** The machine's choice; empty while it follows the tested version. */
  chosen: string;
  /** The switch of the automatic update; null for the default. */
  isAutoUpdate: boolean | null;
  /** The components chosen, by id; null for every component. */
  components: string[] | null;
  /** A copy of the software the person installed beside the module; null
   * when none. */
  conflict: ModuleConflict | null;
  /** The data paths an Uninstall kept; null for the module's sample paths
   * while it is installed. */
  keptPaths: ModuleDataPath[] | null;
}

interface DemoDevice {
  id: string;
  name: string;
  icon: string | null;
  address: string;
  mac: string;
  isOnline: boolean;
  hostname: string;
  platformOs: string;
  platformArch: string;
  lastSeen: string | null;
  metricsSeed: number;
  modules: Record<string, DemoModuleState>;
  /** The available accounts in the order they were added, the first the
   * default; none on a machine that is incomplete. */
  accounts: string[];
  /** Containers' Run settings on Windows and macOS; null while none are
   * held. */
  podmanMachine: PodmanMachine | null;
}

/** A sign-in to an AI account, as a visitor runs it. */
interface DemoAiLogin {
  state: string;
  kind: string;
  endsAt: number;
  isComplete: boolean;
}

/** An app declared on the Services page. */
interface DemoDeclaredApp {
  id: string;
  title: string;
  host: string;
  description: string;
  entries: AppEntryView[];
}

// The states in which a module's software is on the machine.
const PRESENT_STATES = ["installed", "stopped", "running"];
// The modules whose data moves forward only: the Upgrade only chip.
const FORWARD_ONLY_MODULES = new Set([
  "gitea",
  "ayakaleaf",
  "codeg",
  "cloudcli",
  "opencode",
  "astrbot",
  "dsh",
]);
// The modules whose publisher names no digest of their files.
const UNCHECKED_MODULES = new Set(["grok_build_desktop"]);
// The modules of the catalog category `ai_agent`, whose automatic update is
// on by default.
const AUTO_UPDATE_MODULES = new Set([
  "claude_code",
  "codex",
  "opencode",
  "dsh",
  "grok_build",
  "minimax_code",
  "codebuddy_code",
  "qoder_cli",
  "copilot_cli",
  "gemini_cli",
  "pi",
  "agy",
  "kimi_code",
]);
// The modules whose one version is locked beside those of a locked method.
const LOCKED_MODULES = new Set(["comfyui", "dsh", "hermes_webui"]);
const LOCKED_METHODS = new Set(["agent", "builtin", "system"]);
// The newest version the sample feeds list, where it is newer than the
// module's sample version.
const NEWEST_VERSIONS: Record<string, string> = {
  ollama: "0.40.21",
  llama_cpp: "b13852",
  code_server: "4.105.0",
};
// The account-layer modules that enable each demo account, SiYuan while
// installed.
const ACCOUNT_MODULES = ["terminal", "samba", "siyuan"];
const SIYUAN_MODULE = "siyuan";
// The modules the default account lists under Other apps while installed.
const OTHER_APP_MODULES = ["hermes_webui", "ayakaleaf", "astrbot"];
/** The ways in that are virtual networks a client joins. */
const DEMO_VIRTUAL_NETWORKS = ["netbird", "easytier", "tailscale"];
const STEP_MS = 1100;
const MINIMUM_ANSWER_MS = 40;
const APPLY_MS = 600;
const NODE_MEASURE_MS = 700;
const NODE_FIRST_MEASURE_MS = 2500;
const STAT_TICK_MS = 1000;
const METRICS_TICK_MS = 3000;
const METRICS_BACKLOG = 40;
const METRICS_BACKLOG_PAUSE_S = 30;
const JOIN_DELAY_MS = 9000;
const SHARE_PREPARE_MS = 1800;
/** How long a sign-in to a sample AI account waits for the person. */
const AI_LOGIN_MS = 9000;
const AI_LOGIN_CODE_S = 600;
/** The providers whose accounts' quota a **Refresh** reads. */
const AI_QUOTA_PROVIDERS = ["claude", "codex", "antigravity", "kimi", "devin"];
const LINK_LIFE_S = 1800;
const JOURNAL_NOW_LINE = "module is healthy";
const CLIENT_SELF_ID = "client_phone";
const SHARE_SITE = "https://share.example.net";
const PERMISSION_KINDS = [
  "web",
  "port",
  "ssh",
  "ai",
  "file",
  "rdp",
  "overlay",
  "terminal",
  "panel",
];
const DEFAULT_PERMISSION = PERMISSION_KINDS.filter((kind) => kind !== "panel");
const ROW_KINDS = ["web", "port", "ssh", "file", "rdp", "terminal"];
const OLLAMA_MODULE = "ollama";
const OLLAMA_PORT = 11434;
// The port a sample engine of the other three listens on.
const ENGINE_PORT = 18080;
// The laptop's Ollama context length setting, under the default.
const LAPTOP_CONTEXT_LENGTH = 16384;
const ENGINE_RESTART_STEPS: ModuleTask["steps"] = [
  { name: "configure", params: {} },
  { name: "start", params: {} },
];
const COMFYUI_MODULE = "comfyui";
// The PyTorch builds each system's entry has a lock of, in the page's order,
// and the shared models folder on each system.
const COMFYUI_TORCH_BUILDS: Record<string, string[]> = {
  linux: ["nvidia", "amd", "intel", "cpu"],
  windows: ["nvidia", "intel", "cpu"],
  darwin: [],
};
const COMFYUI_MODELS_DIRS: Record<string, string> = {
  linux: "/var/lib/neutrino/agent/comfyui_data/data/models/",
  windows:
    "%ProgramData%\\Neutrino\\agent\\state\\comfyui_data\\data\\models\\",
  darwin:
    "/Library/Application Support/Neutrino/agent/state/comfyui_data/data/models/",
};
// What a new PyTorch build runs on a machine whose ComfyUI runs.
const COMFYUI_BUILD_STEPS: ModuleTask["steps"] = [
  { name: "artifact", params: { name: "venv" } },
  { name: "configure", params: {} },
  { name: "start", params: {} },
];
// Each machine's memory in all, by its metrics seed, for the Ollama tab.
const MEMORY_TOTAL_MB: Record<number, number> = {
  0: 65536,
  1: 16384,
  4: 131072,
  5: 65536,
};
const MEMORY_TOTAL_DEFAULT_MB = 16384;

/** Whether a module's tab shows: a module no longer supported only while
 * the machine has it. */
function isModuleShown(
  held: DemoModuleState | undefined,
  spec: DemoModuleSpec,
): boolean {
  if (held === undefined) {
    return false;
  }
  return held.isShown && !(spec.isObsolete && held.state === "absent");
}

function moduleState(
  state: string,
  isTermsAccepted: boolean = false,
): DemoModuleState {
  return {
    state,
    want: state === "absent" ? "" : "running",
    isShown: state !== "absent",
    task: null,
    isTermsAccepted,
    version: "",
    chosen: "",
    isAutoUpdate: null,
    components: null,
    conflict: null,
    keptPaths: null,
  };
}

/** A module's state with a copy of the person's beside it. */
function withConflict(
  held: DemoModuleState,
  conflict: ModuleConflict,
): DemoModuleState {
  return { ...held, conflict };
}

/** A machine's modules with one of them at a version of its own. */
function withVersion(
  modules: Record<string, DemoModuleState>,
  name: string,
  version: string,
): Record<string, DemoModuleState> {
  const held = modules[name] ?? moduleState("absent");
  return { ...modules, [name]: { ...held, version, chosen: version } };
}

/** The version a module runs on a machine. */
function installedVersion(held: DemoModuleState, spec: DemoModuleSpec): string {
  return held.version !== "" ? held.version : spec.version;
}

/** The newest version the sample feeds list for a module. */
function newestVersion(spec: DemoModuleSpec): string {
  return NEWEST_VERSIONS[spec.name] ?? spec.version;
}

/** Whether a module is on a machine in any state. */
function isInstalled(device: DemoDevice, name: string): boolean {
  return (device.modules[name]?.state ?? "absent") !== "absent";
}

function modulesWith(running: string[]): Record<string, DemoModuleState> {
  const modules: Record<string, DemoModuleState> = {};
  for (const spec of DEMO_MODULES) {
    const isRunning = spec.isCarried || running.includes(spec.name);
    modules[spec.name] = moduleState(
      isRunning ? "running" : "absent",
      isRunning,
    );
  }
  return modules;
}

/** A machine's modules with a copy of the person's beside one of them. */
function withConflicts(
  modules: Record<string, DemoModuleState>,
  name: string,
  conflict: ModuleConflict,
): Record<string, DemoModuleState> {
  const held = modules[name] ?? moduleState("absent");
  return { ...modules, [name]: withConflict(held, conflict) };
}

function initialDevices(): DemoDevice[] {
  return [
    {
      id: "dev_desktop",
      name: sample("我的台式机", "My desktop"),
      icon: "desktop",
      address: "192.168.1.20",
      mac: "52:54:00:12:34:20",
      isOnline: true,
      hostname: "desktop",
      platformOs: "linux",
      platformArch: "amd64",
      lastSeen: null,
      metricsSeed: 0,
      modules: withConflicts(
        modulesWith([
          "samba",
          "vscode",
          "vs_codium",
          "code_server",
          "gitea",
          "ollama",
          "comfyui",
          "opencode",
          "siyuan",
          "podman",
        ]),
        "remote_desktop",
        { name: "RustDesk", version: "1.4.2", source: "package" },
      ),
      accounts: [DEMO_ACCOUNT],
      podmanMachine: null,
    },
    {
      id: "dev_laptop",
      name: sample("笔记本", "Laptop"),
      icon: "laptop",
      address: "192.168.1.31",
      mac: "52:54:00:12:34:31",
      isOnline: true,
      hostname: "laptop",
      platformOs: "windows",
      platformArch: "amd64",
      lastSeen: null,
      metricsSeed: 1,
      modules: withConflicts(
        withVersion(
          modulesWith(["vs_codium", "cloudcli", "ollama", "llama_cpp"]),
          "llama_cpp",
          demoEngineSpec("llama_cpp")?.sample.version ?? "",
        ),
        OLLAMA_MODULE,
        { name: "Ollama", version: "0.3.14", source: "script" },
      ),
      accounts: [DEMO_ACCOUNT],
      podmanMachine: null,
    },
    {
      id: "dev_mini",
      name: sample("书房小主机", "Study mini PC"),
      icon: "server",
      address: "192.168.1.42",
      mac: "52:54:00:12:34:42",
      isOnline: false,
      hostname: "mini",
      platformOs: "linux",
      platformArch: "arm64",
      lastSeen: secondsAgo(3600 * 7),
      metricsSeed: 2,
      modules: modulesWith(["samba"]),
      accounts: [DEMO_ACCOUNT],
      podmanMachine: null,
    },
    {
      id: "dev_living_room",
      name: sample("客厅电脑", "Living room PC"),
      icon: "desktop",
      address: "192.168.1.57",
      mac: "52:54:00:12:34:57",
      isOnline: true,
      hostname: "living-room",
      platformOs: "linux",
      platformArch: "amd64",
      lastSeen: null,
      metricsSeed: 3,
      modules: { ...modulesWith([]), ssh_server: moduleState("stopped", true) },
      accounts: [],
      podmanMachine: null,
    },
    {
      id: "dev_workstation",
      name: sample("工作站", "Workstation"),
      icon: "desktop",
      address: "192.168.1.64",
      mac: "52:54:00:12:34:64",
      isOnline: true,
      hostname: "workstation",
      platformOs: "linux",
      platformArch: "amd64",
      lastSeen: null,
      metricsSeed: 4,
      modules: modulesWith(["strata"]),
      accounts: [DEMO_ACCOUNT],
      podmanMachine: null,
    },
    {
      id: "dev_ai_server",
      name: sample("AI 主机", "AI server"),
      icon: "server",
      address: "192.168.1.65",
      mac: "52:54:00:12:34:65",
      isOnline: true,
      hostname: "ai-server",
      platformOs: "linux",
      platformArch: "amd64",
      lastSeen: null,
      metricsSeed: 5,
      modules: modulesWith(["seppia"]),
      accounts: [DEMO_ACCOUNT],
      podmanMachine: null,
    },
  ];
}

function initialClients(): ClientView[] {
  return [
    {
      id: CLIENT_SELF_ID,
      name: sample("我的手机", "My phone"),
      hostname: "phone",
      platform_os: "android",
      version: DEMO_HUB_VERSION,
      is_online: true,
      last_seen: null,
      is_disabled: false,
      permission: null,
      permission_devices: {},
      permission_entries: {},
      link_expires_in_s: null,
    },
    {
      id: "client_office",
      name: sample("公司电脑", "Work computer"),
      hostname: "office-pc",
      platform_os: "windows",
      version: DEMO_HUB_VERSION,
      is_online: false,
      last_seen: secondsAgo(3600 * 16),
      is_disabled: false,
      permission: null,
      permission_devices: {},
      permission_entries: {},
      link_expires_in_s: null,
    },
  ];
}

function initialDeclaredApps(): DemoDeclaredApp[] {
  const id = "declared_router";
  return [
    {
      id,
      title: sample("路由器后台", "Router admin"),
      host: "192.168.1.1",
      description: sample(
        "家里路由器的管理页面",
        "The home router's admin page",
      ),
      entries: [
        {
          id: `${id}_web`,
          name: "web",
          type: "web",
          payload: { url: "http://192.168.1.1/" },
          is_healthy: true,
          local_port: localPort(`${id}_web`),
          detail_code: null,
          guest_login: "app",
        },
      ],
    },
  ];
}

/** The port every client forwards an entry on, from its id alone. */
function localPort(entryId: string): number {
  let hash = 0;
  for (const letter of entryId) {
    hash = (hash * 31 + letter.charCodeAt(0)) % 8000;
  }
  return 24000 + hash;
}

function delay(ms: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

/** The levels without one source. */
function withoutSource(levels: string[][], id: string): string[][] {
  return visibleLevels(
    levels,
    levels.flat().filter((other) => other !== id),
  );
}

/** The text of a body's field, empty when it holds none. */
export function textField(body: DemoBody, name: string): string {
  const value = body[name];
  return typeof value === "string" ? value : "";
}

/** The texts of a body's list field, empty when it holds none. */
function listField(body: DemoBody, name: string): string[] {
  const value = body[name];
  return Array.isArray(value)
    ? value.filter((entry): entry is string => typeof entry === "string")
    : [];
}

/** The number of a body's field, 0 when it holds none. */
function numberField(body: DemoBody, name: string): number {
  const value = body[name];
  return typeof value === "number" ? value : 0;
}

/** The source chip's word for each install method the demo's modules name. */
const DEMO_SOURCE: Record<string, string> = {
  agent: "agent",
  builtin: "system",
  system: "system",
  hub: "upstream",
  container: "container",
};

export class DemoHub {
  private readonly stats = new DemoStatsFeed();
  private readonly network = new DemoNetwork();
  private readonly proxy = new DemoProxy();
  private readonly statFrames: StatsFrame[] = [];
  private readonly devices = initialDevices();
  private readonly declaredApps = initialDeclaredApps();
  private readonly clients = initialClients();
  private readonly shares: WebShareView[] = [];
  /** Each machine's ComfyUI settings, by device id, and whether the last
   * set changed its build. */
  private readonly comfyuiSettings = new Map<
    string,
    { torch_build: string; idle_unload: string; isBuildChanged: boolean }
  >();
  /** Each machine's Ollama, by device id. */
  private readonly ollamas = new Map<string, DemoOllama>();
  /** Each machine's llama.cpp, Strata and Seppia, by `<module>:<device
   * id>`. */
  private readonly engines = new Map<string, DemoEngine>();
  private readonly aiTests: DemoAiTests;
  /** Every client's join link, to its client id. */
  private readonly clientLinks = new Map<string, string>();
  private readonly statSenders = new Set<DemoFrameSender>();
  private readonly eventSenders = new Set<DemoFrameSender>();
  private readonly changeListeners = new Set<() => void>();
  private readonly noticeListeners = new Set<(text: string) => void>();
  private readonly displayListeners = new Set<() => void>();
  private readonly overlayKinds = DEMO_OVERLAY_KINDS.map((kind) => ({
    ...kind,
  }));
  /** The ways in the person added, in the order added. */
  private readonly addedKinds = [...DEMO_ADDED_KINDS];
  private readonly access = new DemoAccess(
    (file) => {
      this.publish("config", file);
    },
    (key) => this.isWayOn(key),
  );
  private readonly reads: Record<string, DemoRoute>;
  private readonly writes: Record<string, DemoRoute>;
  private settings: SettingsView = { ...DEMO_SETTINGS };
  private defaultModel = DEMO_AI_STATUS.default_model ?? "";
  private gatewayPort = DEMO_AI_STATUS.listen_port;
  private gatewayPlugins = DEMO_AI_STATUS.plugins ?? [];
  /** The context lengths a visitor set, by cloud name. */
  private contextLengths: Record<string, number> = { ...DEMO_CONTEXT_SAVED };
  /** The prices a visitor set, by cloud name. */
  private modelPrices: Record<string, AiModelPrice> = { ...DEMO_PRICES_SAVED };
  /** The signed-in accounts, paused and resumed by a visitor. */
  private readonly aiAccounts: CliproxyApiAccountsResponse =
    structuredClone(DEMO_AI_ACCOUNTS);
  /** The names each account serves, by its token file. */
  private readonly aiAccountModels = structuredClone(DEMO_AI_ACCOUNT_MODELS);
  /** The stored providers and the levels of them and the engines. */
  private readonly aiProviders: AiProvidersResponse =
    structuredClone(DEMO_AI_PROVIDERS);
  /** The sign-in a visitor started, null while none runs. */
  private aiLogin: DemoAiLogin | null = null;
  /** How many accounts and providers a visitor added. */
  private aiAddCount = 0;
  private currentEdition: DemoEdition = "cn";
  private defaultPermission = [...DEFAULT_PERMISSION];
  private defaultPermissionDevices: Record<string, string[]> = {};
  private defaultPermissionEntries: Record<string, boolean> = {};
  private appsInUse = 0;
  private isSignedIn = true;
  private serial = 0;
  private readonly metricsSentAt = new Map<string, number>();

  constructor() {
    this.reads = this.readRoutes();
    this.writes = this.writeRoutes();
    this.addFirstShare();
    this.addSampleOllamas();
    this.addSampleEngines();
    this.aiTests = new DemoAiTests({
      laptop: this.device("dev_laptop").name,
      workstation: this.device("dev_workstation").name,
      aiServer: this.device("dev_ai_server").name,
      desktop: this.device("dev_desktop").name,
    });
    for (let age = DEMO_STAT_BACKLOG; age > 0; age -= 1) {
      this.statFrames.push(
        this.stats.frame(age, 0, this.onlineCount(), this.frameReadings()),
      );
    }
    window.setInterval(() => this.tickStats(), STAT_TICK_MS);
    window.setInterval(() => this.tickMetrics(), METRICS_TICK_MS);
  }

  /**
   * Returns the response to a panel call.
   *
   * Args:
   *   method: `GET` or `POST`.
   *   path: The route with its query, under `/api`.
   *   body: The parsed JSON body, or an empty object.
   *
   * Returns:
   *   The status and the body, after a short delay.
   */
  async answer(
    method: string,
    path: string,
    body: DemoBody,
  ): Promise<DemoAnswer> {
    await delay(MINIMUM_ANSWER_MS);
    const [pathname = "", queryText = ""] = path.split("?");
    const query = new URLSearchParams(queryText);
    const routes = method === "GET" ? this.reads : this.writes;
    const route = routes[pathname];
    if (route !== undefined) {
      return this.routeAnswer(route, query, body);
    }
    if (method === "GET") {
      const moduleName = /^\/agent\/module\/([a-z_]+)$/.exec(pathname)?.[1];
      if (moduleName !== undefined && demoModule(moduleName) !== null) {
        return {
          status: 200,
          body: this.moduleView(query.get("device_id") ?? "", moduleName),
        };
      }
    }
    return { status: 409, body: { detail: this.word("refusal") } };
  }

  /**
   * Opens a live feed of the panel.
   *
   * Args:
   *   path: The socket's path, with its query.
   *   send: Called with each frame.
   *
   * Returns:
   *   The function that closes the feed.
   */
  openSocket(path: string, send: DemoFrameSender): () => void {
    const pathname = path.split("?")[0];
    if (pathname === "/ws/hub/dashboard/stat") {
      for (const frame of this.statFrames) {
        send(frame);
      }
      this.statSenders.add(send);
      return () => this.statSenders.delete(send);
    }
    if (pathname === "/ws/hub/event") {
      send(this.event("hello", ""));
      this.eventSenders.add(send);
      return () => this.eventSenders.delete(send);
    }
    if (pathname === "/ws/hub/dashboard/dns_log") {
      send({ entries: demoDnsLog() });
      return () => undefined;
    }
    if (path.endsWith(`task_id=${DEMO_UPDATE_TASK}`)) {
      send({ type: "output", data: demoUpdateLines(this.isProxyCarried()) });
      if (IS_INSTALLING_DEMO) {
        send({ type: "done", exit_code: 0 });
      }
      return () => undefined;
    }
    send({ type: "output", data: `${this.word("refusal")}\r\n` });
    send({ type: "exit", code: 0 });
    send({ type: "done", exit_code: 0 });
    return () => undefined;
  }

  /** The edition the panel is drawn as. */
  edition(): DemoEdition {
    return this.currentEdition;
  }

  /** Whether the edition has the proxy and the side gateway mode. */
  isProxyCarried(): boolean {
    return this.currentEdition === "intl";
  }

  /** Sets the edition, leaving the mode the mainland edition does not have. */
  setEdition(edition: DemoEdition): void {
    this.currentEdition = edition;
    if (!this.isProxyCarried()) {
      this.network.leaveSideGateway();
    }
    this.tickStats();
  }

  /** Calls a listener after every change a client's state may draw. */
  onChange(listener: () => void): void {
    this.changeListeners.add(listener);
  }

  /**
   * Calls a listener after each `overwriteDisplay`.
   *
   * Args:
   *   listener: What runs after the overwrite.
   *
   * Returns:
   *   The function that removes the listener.
   */
  onDisplayOverwrite(listener: () => void): () => void {
    this.displayListeners.add(listener);
    return () => this.displayListeners.delete(listener);
  }

  /** Calls a listener with each short message for the visitor. */
  onNotice(listener: (text: string) => void): void {
    this.noticeListeners.add(listener);
  }

  /** Shows a short message to the visitor. */
  notify(text: string): void {
    for (const listener of this.noticeListeners) {
      listener(text);
    }
  }

  /** Records how many apps the client forwards. The traffic follows the count. */
  setAppsInUse(count: number): void {
    this.appsInUse = count;
  }

  /** The hub's name, as a client shows it. */
  hubName(): string {
    return this.settings.hub_name;
  }

  /** The client row of an id, or null once the panel deleted it. */
  clientRow(clientId: string): ClientView | null {
    return this.clients.find((row) => row.id === clientId) ?? null;
  }

  /** The id of the client the phone in the page joined as first. */
  firstClientId(): string {
    return CLIENT_SELF_ID;
  }

  /**
   * Whether a client's permission allows a thing.
   *
   * Args:
   *   clientId: The client's id.
   *   kind: The permission's kind.
   *   deviceId: The machine providing the thing, empty for none.
   *   rowId: The thing's row, empty for none.
   *
   * Returns:
   *   True when the permission allows it.
   */
  isAllowed(
    clientId: string,
    kind: string,
    deviceId: string,
    rowId: string,
  ): boolean {
    const client = this.clientRow(clientId);
    if (client === null) {
      return false;
    }
    const kinds = client.permission ?? this.defaultPermission;
    const devices =
      client.permission === null
        ? this.defaultPermissionDevices
        : client.permission_devices;
    const entries =
      client.permission === null
        ? this.defaultPermissionEntries
        : client.permission_entries;
    const entry = entries[rowId];
    if (entry !== undefined) {
      return entry;
    }
    if (!kinds.includes(kind)) {
      return false;
    }
    const narrowed = devices[kind];
    return narrowed === undefined || narrowed.includes(deviceId);
  }

  /**
   * The Services page's apps and entries.
   *
   * Args:
   *   language: The language of their titles, the panel's by default.
   *
   * Returns:
   *   The apps and the entries.
   */
  serviceList(language: string = this.settings.language): ServiceListView {
    return {
      apps: this.composeApps(language),
      services: this.composeServices(language),
      terminals: this.composeTerminals(),
    };
  }

  /** The panel's language. */
  language(): string {
    return this.settings.language;
  }

  /** The panel's palette choice. */
  theme(): string {
    return this.settings.theme;
  }

  /** Sets the panel's language or palette from outside the panel. */
  overwriteDisplay(change: DemoDisplayChange): void {
    this.setSettings(change);
    for (const listener of this.displayListeners) {
      listener();
    }
  }

  private word(key: DemoWordKey, params: Record<string, string> = {}): string {
    return demoWord(this.settings.language, key, params);
  }

  /** The machines a client may open a terminal on. */
  terminalMachines(clientId: string): DemoTerminalMachine[] {
    return this.devices
      .filter((device) =>
        this.isAllowed(clientId, "terminal", device.id, device.id),
      )
      .map((device) => ({
        device_id: device.id,
        name: device.name,
        is_online: device.isOnline,
        accounts: device.accounts,
        hostname: device.hostname,
        platform_os: device.platformOs,
        address: device.address,
        metrics_seed: device.metricsSeed,
      }));
  }

  /** The virtual networks the hub publishes to clients. */
  publishedOverlays(): string[] {
    return this.overlayKinds
      .filter(
        (kind) => kind.is_enabled && DEMO_VIRTUAL_NETWORKS.includes(kind.key),
      )
      .map((kind) => kind.key);
  }

  /** Lets a client open the hub's panel, as the Clients page's switch does. */
  allowPanel(clientId: string): void {
    const client = this.clientRow(clientId);
    if (client === null || client.permission?.includes("panel") === true) {
      return;
    }
    if (client.permission === null) {
      client.permission = [...this.defaultPermission];
      client.permission_devices = { ...this.defaultPermissionDevices };
      client.permission_entries = { ...this.defaultPermissionEntries };
    }
    client.permission.push("panel");
    this.publish("clients", "");
  }

  /** Whether the hub has one of its ways in switched on, by its kind's key. */
  isWayOn(key: string): boolean {
    return this.overlayKinds.some(
      (kind) => kind.key === key && kind.is_enabled,
    );
  }

  /** Records a client on or off a virtual network. */
  noteOverlayClient(provider: string, change: number): void {
    const kind = this.overlayKinds.find((row) => row.key === provider);
    if (kind !== undefined) {
      kind.client_count = Math.max(0, kind.client_count + change);
    }
    this.publish("config", "overlay");
  }

  /** Marks a client online or offline, from the client's own side. */
  setClientOnline(clientId: string, isOnline: boolean): void {
    const client = this.clientRow(clientId);
    if (client === null) {
      return;
    }
    client.is_online = isOnline;
    client.last_seen = isOnline ? null : secondsAgo(0);
    this.publish("clients", clientId);
  }

  /**
   * Spends a join link.
   *
   * Args:
   *   link: The link a client pasted.
   *
   * Returns:
   *   The joined client's id, or null for a link the hub never made.
   */
  joinByLink(link: string): string | null {
    const clientId = this.clientLinks.get(link.trim());
    if (clientId === undefined) {
      return null;
    }
    this.finishJoin(clientId, "phone");
    return clientId;
  }

  private readRoutes(): Record<string, DemoRoute> {
    return {
      "/hub/display": () => ({
        language: this.settings.language,
        theme: this.settings.theme,
        update: IS_INSTALLING_DEMO ? DEMO_INSTALLING : null,
      }),
      "/hub/auth/session": () => this.authState(),
      "/hub/device": () => this.deviceList(),
      "/hub/device/remote_desktop": () => {
        const absent = {
          is_installed: false,
          is_running: false,
          unreachable: "",
          session_id: null,
          can_set_password: false,
        };
        return {
          anydesk: { product: "anydesk", ...absent },
          teamviewer: { product: "teamviewer", ...absent },
        };
      },
      "/hub/network": () => this.networkView(),
      "/hub/network/wifi_network": () => this.network.savedWifiList(),
      "/hub/network/interface/wifi/scan": (query) =>
        this.network.wifiScan(query.get("name") ?? ""),
      "/hub/proxy": () => this.proxy.view(),
      "/hub/proxy/node": () => this.proxy.nodesView(),
      "/hub/dashboard/summary": () => ({
        stats: this.statFrames[this.statFrames.length - 1],
        active_exit_tags: this.proxy.activeExitTags(),
        dns_query_count: demoDnsLog().length,
        lan_device_count: 5,
      }),
      "/hub/dashboard/history": (query) =>
        demoHistory((query.get("range") ?? "month") as TrafficHistoryRange),
      "/hub/ai": () => this.providerList(),
      "/hub/ai/gateway": () => this.aiStatus(),
      "/hub/ai/gateway/usage": (query) =>
        demoAiUsage(
          (query.get("range") ?? "month") as AiUsageRange,
          query.get("key_id") ?? "",
        ),
      "/hub/ai/gateway/account": () => this.shownAccounts(),
      "/hub/ai/gateway/account_login": () => this.aiLoginState(),
      "/hub/ai/gateway/journal": () => ({ lines: DEMO_AI_JOURNAL_LINES }),
      "/hub/ai/engine": () => this.engineProviders(),
      "/hub/ai/model": () => this.aiModel(),
      "/hub/ai/test": () => this.aiTests.view(),
      "/hub/overlay": () => this.overlayChoice(),
      "/hub/overlay/direct": () => DEMO_DIRECT,
      "/hub/overlay/relay": () => DEMO_RELAY,
      "/hub/overlay/sakurafrp/tunnel": () => DEMO_SAKURAFRP_TUNNELS,
      "/hub/overlay/openfrp": () => DEMO_OPENFRP,
      "/hub/overlay/openfrp/tunnel": () => DEMO_OPENFRP_TUNNELS,
      ...this.access.reads(),
      "/hub/client": () => this.clientList(),
      "/hub/service": () => this.serviceList(),
      "/hub/credential/ssh_key": () => DEMO_KEYS,
      "/hub/credential/login": () => DEMO_LOGINS,
      "/hub/credential/token": () => DEMO_TOKENS,
      "/hub/credential/generated": () => DEMO_GENERATED_CREDENTIALS,
      "/hub/setting": () => this.settings,
      "/hub/setting/about": () =>
        demoAbout(
          this.statFrames[this.statFrames.length - 1]?.uptime_s ?? 0,
          this.isProxyCarried(),
        ),
      "/hub/setting/https": () => DEMO_HTTPS,
      "/hub/setting/release": () => demoRelease(this.isProxyCarried()),
      "/agent/module": (query) => {
        const deviceId = query.get("device_id") ?? "";
        this.sendMetricsBacklog(deviceId);
        return this.moduleList(deviceId);
      },
      "/agent/module/catalog": (query) =>
        this.moduleCatalog(query.get("device_id") ?? ""),
      "/agent/module/account": (query) =>
        this.accountList(this.device(query.get("device_id") ?? "")),
      "/agent/module/version": (query) =>
        this.moduleVersion(
          query.get("device_id") ?? "",
          query.get("module") ?? "",
        ),
      "/agent/module/journal": (query) => ({
        text: this.moduleJournal(
          query.get("device_id") ?? "",
          query.get("module") ?? "",
        ),
      }),
      "/agent/module/samba/status": (query) =>
        this.sambaStatus(query.get("device_id") ?? ""),
      "/agent/module/samba/folder_share": () => this.folderShares(),
      "/agent/file": (query) => this.fileList(query.get("path") ?? "/"),
      "/agent/module/podman/container/journal": () => ({ text: "" }),
      "/agent/module/podman/new_machine": () => DEMO_NEW_PODMAN_MACHINE,
    };
  }

  private writeRoutes(): Record<string, DemoRoute> {
    return {
      "/hub/auth/logout": () => {
        this.isSignedIn = false;
        return this.authState();
      },
      "/hub/auth/login": () => {
        this.isSignedIn = true;
        return this.authState();
      },
      "/hub/device/set": (_query, body) => this.setDevice(body),
      "/hub/device/enrollment/create": (_query, body) =>
        this.createDeviceLink(body),
      "/agent/module/account/add": (_query, body) => this.addAccount(body),
      "/agent/module/podman/machine/set": (_query, body) =>
        this.setPodmanMachine(body),
      "/agent/module/install": (_query, body) =>
        this.pressModule(body, "install"),
      "/agent/module/version/set": (_query, body) =>
        this.setModuleVersion(body),
      "/agent/module/version/auto_update/set": (_query, body) =>
        this.setAutoUpdate(body),
      "/agent/module/component/set": (_query, body) => this.setComponents(body),
      "/agent/module/start": (_query, body) => this.pressModule(body, "start"),
      "/agent/module/stop": (_query, body) => this.pressModule(body, "stop"),
      "/agent/module/uninstall": (_query, body) =>
        this.pressModule(body, "uninstall"),
      "/agent/module/conflict/remove": (_query, body) =>
        this.removeConflict(body),
      "/agent/module/vscode/terms/set": (_query, body) =>
        this.setVscodeTerms(body),
      "/agent/module/comfyui/set": (_query, body) =>
        this.setComfyuiSettings(body),
      "/agent/module/comfyui/apply": (_query, body) =>
        this.applyComfyuiSettings(body),
      "/agent/module/ollama/set": (_query, body) =>
        this.setOllamaSettings(body),
      "/agent/module/ollama/apply": (_query, body) =>
        this.applyOllamaSettings(body),
      "/agent/module/ollama/model/add": (_query, body) =>
        this.pressOllama(body, (ollama, name) => ollama.pull(name)),
      "/agent/module/ollama/pull/remove": (_query, body) =>
        this.pressOllama(body, (ollama, name) => ollama.cancel(name), false),
      "/agent/module/ollama/model/remove": (_query, body) =>
        this.pressOllama(body, (ollama, name) => {
          ollama.remove(name);
          this.publish("ai_usage", "");
        }),
      "/agent/module/ollama/loaded/add": (_query, body) =>
        this.pressOllama(body, (ollama, name) => ollama.load(name)),
      "/agent/module/ollama/loaded/remove": (_query, body) =>
        this.pressOllama(body, (ollama, name) => ollama.unload(name)),
      ...Object.assign(
        {},
        ...DEMO_ENGINES.map((spec) => this.engineWrites(spec.module)),
      ),
      "/hub/client/enrollment/create": (_query, body) =>
        this.createClientLink(body),
      "/hub/client/web_share/create": (_query, body) => this.createShare(body),
      "/hub/client/web_share/destroy": (_query, body) =>
        this.destroyShare(body),
      "/hub/client/enable": (_query, body) => this.setClientOff(body, false),
      "/hub/client/disable": (_query, body) => this.setClientOff(body, true),
      "/hub/client/set": (_query, body) => this.renameClient(body),
      "/hub/client/remove": (_query, body) => this.removeClient(body),
      "/hub/client/permission/set": (_query, body) =>
        this.setClientPermission(body),
      "/hub/client/default_permission/set": (_query, body) =>
        this.setDefaultPermission(body),
      "/hub/service/declaration/add": (_query, body) =>
        this.declareApp(body as unknown as DeclaredAppCreate),
      "/hub/service/declaration/remove": (_query, body) =>
        this.removeDeclaredApp(body),
      "/hub/setting/release/scan": () => DEMO_RELEASE_SCAN,
      "/hub/setting/release/staging/stop": () => {
        stopDemoUpdate();
        return demoRelease(this.isProxyCarried());
      },
      "/hub/setting/set": (_query, body) => this.setSettings(body),
      "/hub/ai/model/set": (_query, body) => this.setAiModel(body),
      "/hub/ai/test/start": (_query, body) => this.startAiTest(body),
      "/hub/ai/test/stop": () => {
        this.aiTests.stop();
        return this.aiTests.view();
      },
      "/hub/ai/test/result/remove": (_query, body) => {
        this.aiTests.remove(listField(body, "result_ids"));
        return this.aiTests.view();
      },
      "/hub/ai/gateway/account/quota/scan": (_query, body) =>
        this.scanAccountQuota(textField(body, "name")),
      "/hub/ai/provider/add": (_query, body) => this.addAiProvider(body),
      "/hub/ai/provider/set": (_query, body) => this.setAiProvider(body),
      "/hub/ai/provider/remove": (_query, body) =>
        this.removeAiProvider(textField(body, "provider_id")),
      "/hub/ai/provider/level/set": (_query, body) => {
        this.aiProviders.levels = body.levels as string[][];
        return this.providerList();
      },
      "/hub/ai/gateway/apply": async () => {
        await delay(APPLY_MS);
        return { is_applied: true, changes: [], failures: [] };
      },
      "/hub/ai/gateway/account_login/start": (_query, body) =>
        this.startAiLogin(textField(body, "kind")),
      "/hub/ai/gateway/account_login/code/set": () => {
        this.finishAiLogin();
        return this.aiLoginState();
      },
      "/hub/ai/gateway/account_login/stop": () => {
        this.aiLogin = null;
        return {};
      },
      "/hub/ai/gateway/account/remove": (_query, body) =>
        this.removeAiAccount(textField(body, "name")),
      "/hub/ai/gateway/account/level/set": (_query, body) => {
        this.aiAccounts.levels = body.levels as string[][];
        return this.aiAccounts;
      },
      "/hub/ai/gateway/account/disable": (_query, body) =>
        this.pauseAccount(textField(body, "name"), true),
      "/hub/ai/gateway/account/enable": (_query, body) =>
        this.pauseAccount(textField(body, "name"), false),
      "/hub/ai/gateway/set": (_query, body) => {
        const update = body as Partial<CliproxyApiStatusView>;
        this.defaultModel = update.default_model ?? this.defaultModel;
        this.gatewayPort = update.listen_port ?? this.gatewayPort;
        this.gatewayPlugins = (update.plugins ?? this.gatewayPlugins).map(
          (plugin) => ({ ...plugin, fault: null }),
        );
        return this.aiStatus();
      },
      "/hub/overlay/set": (_query, body) => this.setOverlays(body),
      "/hub/overlay/kind/add": (_query, body) =>
        this.addKind(textField(body, "key")),
      "/hub/overlay/kind/remove": (_query, body) =>
        this.removeKind(textField(body, "key")),
      ...this.access.writes(),
      "/hub/network/mode/set": (_query, body) => this.setNetworkMode(body),
      "/hub/network/set": (_query, body) =>
        this.writeNetwork(() =>
          this.network.setOptions(
            structuredClone(body) as unknown as NetworkOptions,
          ),
        ),
      "/hub/network/interface/set": (_query, body) =>
        this.writeNetwork(() =>
          this.network.setInterface(
            structuredClone(body) as unknown as InterfaceSettings,
          ),
        ),
      "/hub/network/interface/remove": (_query, body) =>
        this.writeNetwork(() =>
          this.network.removeInterface(textField(body, "name")),
        ),
      "/hub/network/interface/wifi/join": (_query, body) =>
        this.writeNetwork(() =>
          this.network.joinWifi(
            textField(body, "name"),
            textField(body, "ssid"),
          ),
        ),
      "/hub/network/wifi_network/leave": (_query, body) => {
        this.network.forgetWifi(textField(body, "ssid"));
        return this.network.savedWifiList();
      },
      "/hub/proxy/set": (_query, body) =>
        this.proxy.setSettings(body as unknown as ProxySettings),
      "/hub/proxy/apply": () => this.applyProxy(),
      "/hub/proxy/balancer/set": (_query, body) =>
        this.proxy.setBalancer(body as unknown as BalancerSettings),
      "/hub/proxy/geodata/scan": () => this.proxy.scanGeodata(),
      "/hub/proxy/node/add": (_query, body) => this.addProxyNode(body),
      "/hub/proxy/node/set": (_query, body) =>
        this.proxy.setNode(
          textField(body, "node_id"),
          body.is_enabled === true,
          textField(body, "name"),
        ),
      "/hub/proxy/node/remove": (_query, body) =>
        this.removeProxyNode(textField(body, "node_id")),
      "/hub/proxy/node/test": (_query, body) =>
        this.testProxyNodes(textField(body, "node_id")),
    };
  }

  /** A route's answer, a refusal it raised worded as the hub words one. */
  private async routeAnswer(
    route: DemoRoute,
    query: URLSearchParams,
    body: DemoBody,
  ): Promise<DemoAnswer> {
    try {
      return { status: 200, body: await route(query, body) };
    } catch (cause: unknown) {
      if (cause instanceof DemoRefusal) {
        const detail = { code: cause.code, params: cause.params };
        return { status: 400, body: { detail } };
      }
      throw cause;
    }
  }

  private networkView(): NetworkView {
    return this.network.view(this.isProxyCarried());
  }

  private writeNetwork(write: () => void): NetworkView {
    write();
    this.publish("config", "network");
    return this.networkView();
  }

  private async setNetworkMode(body: DemoBody): Promise<NetworkView> {
    const mode = textField(body, "mode") as NetworkModeKey;
    if (!this.networkView().modes.some((offered) => offered.key === mode)) {
      throw new DemoRefusal("network_mode_unknown", { mode });
    }
    await delay(APPLY_MS);
    const view = this.writeNetwork(() => this.network.setMode(mode));
    this.tickStats();
    return view;
  }

  private async applyProxy(): Promise<unknown> {
    await delay(APPLY_MS);
    const result = this.proxy.apply();
    this.tickStats();
    this.publish("config", "proxy");
    return result;
  }

  private addProxyNode(body: DemoBody): unknown {
    const node = this.proxy.addNode(
      textField(body, "link").trim(),
      this.word("new_exit"),
    );
    window.setTimeout(() => {
      this.proxy.measure(node.id);
      this.publish("nodes", node.id);
    }, NODE_FIRST_MEASURE_MS);
    return node;
  }

  private removeProxyNode(nodeId: string): NodesResponse {
    const nodes = this.proxy.removeNode(nodeId);
    this.tickStats();
    return nodes;
  }

  private async testProxyNodes(nodeId: string): Promise<NodesResponse> {
    await delay(NODE_MEASURE_MS);
    this.proxy.measure(nodeId);
    this.tickStats();
    return this.proxy.nodesView();
  }

  private frameReadings(): DemoFrameReadings {
    const mode = this.network.currentMode();
    return {
      ...this.proxy.readings(mode),
      network_mode: mode,
      interface_name: this.network.uplinkName(),
    };
  }

  private authState(): AuthState {
    return {
      lockout_remaining_s: 0,
      is_authenticated: this.isSignedIn,
      panel_started_at: "demo",
      https_listen_port: DEMO_HTTPS.https_listen_port,
      is_opened_by_client: false,
    };
  }

  private device(deviceId: string): DemoDevice {
    return (
      this.devices.find((device) => device.id === deviceId) ?? {
        id: deviceId,
        name: "",
        icon: null,
        address: "",
        mac: "",
        isOnline: false,
        hostname: "",
        platformOs: "linux",
        platformArch: "amd64",
        lastSeen: null,
        metricsSeed: 0,
        modules: modulesWith([]),
        accounts: [],
        podmanMachine: null,
      }
    );
  }

  private onlineCount(): number {
    return this.devices.filter((device) => device.isOnline).length;
  }

  private deviceView(device: DemoDevice): DeviceView {
    return {
      id: device.id,
      name: device.name,
      icon: device.icon,
      ipv4_address: device.address,
      link_mac: device.mac,
      is_agent_online: device.isOnline,
      default_account: device.accounts[0] ?? "",
      ssh: null,
      client: {
        version: DEMO_HUB_VERSION,
        platform_os: device.platformOs,
        platform_arch: device.platformArch,
        hostname: device.hostname,
        last_report_at: device.isOnline ? secondsAgo(2) : device.lastSeen,
        last_seen: device.lastSeen,
        is_version_mismatched: false,
        metrics: this.machineMetrics(device),
        last_error: null,
      },
    };
  }

  /** The accounts, with no count of incremental turns while the
   * incremental plugin is off. */
  private shownAccounts(): CliproxyApiAccountsResponse {
    if (
      this.gatewayPlugins.some(
        (plugin) => plugin.key === "incremental" && plugin.is_enabled,
      )
    ) {
      return this.aiAccounts;
    }
    return {
      ...this.aiAccounts,
      accounts: this.aiAccounts.accounts.map((account) => ({
        ...account,
        thread_turns: null,
      })),
    };
  }

  /** The AI gateway's state, with the default model a visitor picked and
   * today's cost. */
  private aiStatus(): CliproxyApiStatusView {
    const today = demoAiUsage("day", "").totals;
    return {
      ...DEMO_AI_STATUS,
      listen_port: this.gatewayPort,
      plugins: this.gatewayPlugins,
      served_models: this.servedModels(),
      default_model: this.defaultModel,
      cost_today: today.cost,
      api_value_today: today.api_value,
    };
  }

  /** The names the gateway serves: the providers' and every running
   * Ollama's, each once. */
  private servedModels(): string[] {
    const local = new Set(
      this.engineProviders().providers.flatMap((provider) => provider.models),
    );
    return [...this.cloudModels(), ...[...local].sort()];
  }

  /** The names the accounts and the stored providers serve now, by name. */
  private cloudModels(): string[] {
    const names = [
      ...this.aiAccounts.accounts
        .filter((account) => !account.is_disabled)
        .flatMap((account) => this.aiAccountModels[account.name] ?? []),
      ...this.aiProviders.providers
        .filter((provider) => provider.is_enabled && provider.secret_id)
        .flatMap((provider) =>
          provider.models.map((entry) => entry.alias || entry.name),
        ),
    ];
    return [...new Set(names)].sort((a, b) => a.localeCompare(b));
  }

  /** Every served name's context length and each cloud name's price: each
   * cloud name with the length and the price a visitor set or its default,
   * and each engine name with the smallest of each machine's setting and the
   * model's trained length. */
  private aiModel(): AiModelResponse {
    const cloud: AiCloudModelView[] = this.cloudModels().map((model) => ({
      model,
      sources: this.modelSources(model),
      context_length: this.contextLengths[model] ?? null,
      default_context_length:
        DEMO_CONTEXT_DEFAULTS[model] ?? DEMO_CONTEXT_FALLBACK,
      price: this.modelPrices[model] ?? null,
      default_price: DEMO_MODEL_PRICES[model] ?? null,
    }));
    const names = new Set(
      this.engineProviders().providers.flatMap((provider) => provider.models),
    );
    const engine: AiEngineModelView[] = [...names]
      .sort((a, b) => a.localeCompare(b))
      .map((model) => {
        const machines = this.localEngines()
          .filter(({ engine }) => engine.trainedContextOf(model) > 0)
          .map(({ module, device, engine }) => ({
            module,
            device_id: device.id,
            name: device.name,
            setting_context_length: engine.contextLength,
            trained_context_length: engine.trainedContextOf(model),
          }))
          .sort((a, b) => a.name.localeCompare(b.name));
        return {
          model,
          machines,
          sources: [],
          cloud_context_length: 0,
          context_length: Math.min(
            ...machines.map((machine) =>
              Math.min(
                machine.setting_context_length,
                machine.trained_context_length,
              ),
            ),
          ),
        };
      });
    return { cloud, engine };
  }

  /** The sample accounts and providers that serve a cloud name. */
  private modelSources(model: string): AiModelSourceView[] {
    const accounts = this.aiAccounts.accounts
      .filter((account) =>
        (this.aiAccountModels[account.name] ?? []).includes(model),
      )
      .map((account) => ({
        origin: "account" as const,
        id: account.name,
        name: account.provider,
        account_label: account.label || account.email || account.name,
        price: this.sourcePrice(account.name, model),
        is_media_model: DEMO_MEDIA_MODELS.includes(model),
      }));
    const providers = this.aiProviders.providers
      .filter((provider) =>
        provider.models.some((entry) => (entry.alias || entry.name) === model),
      )
      .map((provider) => ({
        origin: "provider" as const,
        id: provider.id,
        name: provider.name,
        account_label: "",
        price: this.sourcePrice(provider.id, model),
        is_media_model: DEMO_MEDIA_MODELS.includes(model),
      }));
    return [...accounts, ...providers];
  }

  /** The price a sample source's records of a name are priced at: the
   * price a visitor set in place of the input and output, else the
   * source's own. */
  private sourcePrice(
    sourceId: string,
    model: string,
  ): AiModelDefaultPrice | null {
    const held = this.modelPrices[model];
    if (held !== undefined) {
      return {
        input: held.input,
        output: held.output,
        currency: held.currency,
      };
    }
    return DEMO_SOURCE_PRICES[`${sourceId}|${model}`] ?? null;
  }

  /** Keeps the lengths and the prices a visitor applied; a null takes a
   * name back to its default. */
  private setAiModel(body: DemoBody): AiModelResponse {
    const update = body as {
      lengths?: Record<string, unknown>;
      prices?: Record<string, unknown>;
    };
    for (const [model, length] of Object.entries(update.lengths ?? {})) {
      if (typeof length === "number") {
        this.contextLengths[model] = length;
      } else {
        delete this.contextLengths[model];
      }
    }
    for (const [model, price] of Object.entries(update.prices ?? {})) {
      if (typeof price === "object" && price !== null) {
        this.modelPrices[model] = structuredClone(price) as AiModelPrice;
      } else {
        delete this.modelPrices[model];
      }
    }
    this.publish("config", "ai");
    return this.aiModel();
  }

  /** Reads an account's quota again: each window seen now. */
  private scanAccountQuota(name: string): CliproxyApiAccountsResponse {
    const account = this.aiAccountOf(name);
    if (!account.has_quota_read) {
      throw new DemoRefusal("quota_read_unsupported", {
        provider: account.provider,
      });
    }
    const now = secondsAgo(0);
    account.windows = account.windows.map((window) => ({
      ...window,
      seen_at: now,
      origin: "read",
    }));
    return this.aiAccounts;
  }

  /** Pauses an account, or resumes it. */
  private pauseAccount(
    name: string,
    isPaused: boolean,
  ): CliproxyApiAccountsResponse {
    const account = this.aiAccountOf(name);
    account.is_disabled = isPaused;
    account.status = isPaused ? "disabled" : "active";
    this.publish("ai_usage", "");
    return this.aiAccounts;
  }

  private removeAiAccount(name: string): CliproxyApiAccountsResponse {
    this.aiAccountOf(name);
    this.aiAccounts.accounts = this.aiAccounts.accounts.filter(
      (account) => account.name !== name,
    );
    this.aiAccounts.levels = withoutSource(this.aiAccounts.levels, name);
    this.publish("ai_usage", "");
    return this.aiAccounts;
  }

  /** Starts a sign-in, which ends by itself after a few seconds. */
  private startAiLogin(kind: string): CliproxyApiLoginStartView {
    const isDevice = DEMO_AI_DEVICE_LOGINS.includes(kind);
    const state = `demo_login_${Date.now()}`;
    this.aiLogin = {
      state,
      kind,
      endsAt: Date.now() + AI_LOGIN_MS,
      isComplete: false,
    };
    return {
      state,
      kind,
      url: `https://login.example.com/${kind}${isDevice ? "/device" : "?state=demo"}`,
      flow: isDevice ? "device" : "redirect",
      user_code: isDevice ? "DEMO-CODE" : "",
      expires_in: isDevice ? AI_LOGIN_CODE_S : 0,
    };
  }

  private aiLoginState(): CliproxyApiLoginStateView {
    const login = this.aiLogin;
    if (login === null) {
      throw new DemoRefusal("login_expired");
    }
    if (!login.isComplete && Date.now() >= login.endsAt) {
      this.finishAiLogin();
    }
    return {
      state: login.state,
      status: login.isComplete ? "complete" : "pending",
      message: "",
    };
  }

  /** Ends the sign-in with a sample account at the end of the list. */
  private finishAiLogin(): void {
    const login = this.aiLogin;
    if (login === null || login.isComplete) {
      return;
    }
    login.isComplete = true;
    this.aiAddCount += 1;
    const provider = DEMO_AI_LOGIN_PROVIDERS[login.kind] ?? login.kind;
    const email = `demo${this.aiAddCount}@example.com`;
    const identity = (0xc2d70000 + this.aiAddCount).toString(16);
    const name = `${provider}-${identity}-${email}.json`;
    const now = secondsAgo(0);
    const hasQuotaRead = AI_QUOTA_PROVIDERS.includes(provider);
    this.aiAccounts.levels.push([name]);
    this.aiAccounts.accounts.push({
      name,
      provider,
      label: "",
      email,
      account_type: "oauth",
      status: "active",
      status_message: "",
      is_disabled: false,
      is_unavailable: false,
      next_retry_after: "",
      plan: "",
      subscription_ends_at: "",
      has_quota_read: hasQuotaRead,
      windows: (hasQuotaRead ? ["5h", "7d"] : []).map((window) => ({
        name: window,
        used_share: 0,
        resets_at: "",
        seen_at: now,
        origin: "read",
      })),
      thread_turns: null,
      failed_count: 0,
      success_count: 0,
      created_at: now,
      updated_at: now,
    });
    const model = DEMO_AI_LOGIN_MODELS[login.kind];
    this.aiAccountModels[name] = model === undefined ? [] : [model];
    this.publish("ai_usage", "");
  }

  /** The stored providers, with each engine the levels lack a level of its
   * own before them. */
  private providerList(): AiProvidersResponse {
    const held = this.aiProviders.levels.flat();
    const added = this.engineProviders()
      .providers.map((engine) => `${engine.module}:${engine.device_id}`)
      .filter((id) => !held.includes(id));
    return {
      ...this.aiProviders,
      levels: [...added.map((id) => [id]), ...this.aiProviders.levels],
    };
  }

  private addAiProvider(body: DemoBody): AiProviderView {
    this.aiAddCount += 1;
    const provider: AiProviderView = {
      id: `provider_demo${this.aiAddCount}`,
      name: "",
      kind: "anthropic",
      base_url: "",
      secret_id: null,
      is_enabled: true,
      models: [],
      created_at: secondsAgo(0),
      vendor: "",
      endpoint: "",
    };
    this.aiProviders.providers.push(provider);
    this.aiProviders.levels.push([provider.id]);
    return this.writeAiProvider(provider, body);
  }

  private setAiProvider(body: DemoBody): AiProviderView {
    const provider = this.aiProviders.providers.find(
      (entry) => entry.id === textField(body, "provider_id"),
    );
    if (provider === undefined) {
      throw new DemoRefusal("unknown_provider");
    }
    return this.writeAiProvider(provider, body);
  }

  /** Writes the fields a body names, and the vendor its base URL names. */
  private writeAiProvider(
    provider: AiProviderView,
    body: DemoBody,
  ): AiProviderView {
    const { provider_id: _id, ...fields } = body;
    Object.assign(provider, fields);
    provider.vendor = "";
    provider.endpoint = "";
    for (const vendor of this.aiProviders.vendors) {
      const endpoint = vendor.endpoints.find(
        (entry) => entry.base_url === provider.base_url,
      );
      if (endpoint !== undefined) {
        provider.vendor = vendor.id;
        provider.endpoint = endpoint.id;
      }
    }
    this.publish("ai_usage", "");
    return provider;
  }

  private removeAiProvider(providerId: string): AiProvidersResponse {
    this.aiProviders.providers = this.aiProviders.providers.filter(
      (provider) => provider.id !== providerId,
    );
    this.aiProviders.levels = withoutSource(
      this.aiProviders.levels,
      providerId,
    );
    this.publish("ai_usage", "");
    return this.providerList();
  }

  private aiAccountOf(name: string) {
    const account = this.aiAccounts.accounts.find(
      (entry) => entry.name === name,
    );
    if (account === undefined) {
      throw new DemoRefusal("unknown_account");
    }
    return account;
  }

  /** One provider per online machine's engine that runs and holds a model,
   * by the machine's name. */
  private engineProviders(): AiEngineProvidersResponse {
    const providers = this.localEngines()
      .filter(({ module, device }) => this.isEngineRunning(device, module))
      .map(({ module, device, engine }) => ({
        module,
        device_id: device.id,
        name: device.name,
        models: engine.modelNames(),
      }))
      .filter((provider) => provider.models.length > 0)
      .sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
    return { providers };
  }

  private deviceList(): DevicesResponse {
    return {
      devices: this.devices.map((device) => this.deviceView(device)),
      count: { total: this.devices.length, online: this.onlineCount() },
    };
  }

  private moduleRow(
    device: DemoDevice,
    spec: DemoModuleSpec,
  ): DeviceModuleView {
    const held = device.modules[spec.name] ?? moduleState("absent");
    const method = spec.methodByOs?.[device.platformOs] ?? spec.method;
    return {
      name: spec.name,
      title: spec.title,
      method,
      source: DEMO_SOURCE[method] ?? "upstream",
      kind: spec.kind,
      capabilities: spec.capabilities,
      components: spec.components.map((component) => ({
        ...component,
        is_supported: true,
        is_chosen:
          held.components === null || held.components.includes(component.id),
      })),
      is_obsolete: spec.isObsolete,
      want: held.want,
      state: held.state,
      is_active: held.state === "running",
      is_data_forward_only: FORWARD_ONLY_MODULES.has(spec.name),
      is_digest_checked: !UNCHECKED_MODULES.has(spec.name),
      version: held.state === "absent" ? "" : installedVersion(held, spec),
      code: "",
      params: {},
      details: this.moduleDetails(device, spec),
      conflict: held.conflict,
      data_paths: this.dataPathsOf(device, spec.name),
      is_supported: true,
      is_carried: spec.isCarried,
      is_shown: isModuleShown(held, spec),
      uninstall_data: spec.uninstallData,
      requires: spec.requires,
      is_configured: held.state !== "absent",
      is_without_accounts:
        spec.kind === "account_service" && device.accounts.length === 0,
      task: held.task,
      step: null,
      task_id: "",
    };
  }

  /** What the machine last reported of a module: an engine's server, and the
   * copy of a command line program. */
  private moduleDetails(
    device: DemoDevice,
    spec: DemoModuleSpec,
  ): Record<string, unknown> {
    const held = device.modules[spec.name];
    const isPresent = held !== undefined && held.state !== "absent";
    const version = isPresent ? installedVersion(held, spec) : "";
    const engine = this.engineOf(device, spec.name);
    if (engine !== null) {
      return {
        version,
        ...(this.isEngineRunning(device, spec.name) && {
          engine: {
            port: spec.name === OLLAMA_MODULE ? OLLAMA_PORT : ENGINE_PORT,
            models: engine.modelNames().map((name) => ({
              name,
              setting_context_length: engine.contextLength,
              trained_context_length: engine.trainedContextOf(name),
            })),
          },
        }),
      };
    }
    if (spec.kind === "program") {
      return { has_module_copy: isPresent, version };
    }
    if (spec.name === COMFYUI_MODULE) {
      return {
        is_running: device.isOnline && held?.state === "running",
        port: spec.web?.port ?? 0,
        version,
      };
    }
    return {};
  }

  private moduleList(deviceId: string): DeviceModuleListView {
    const device = this.device(deviceId);
    return {
      modules: DEMO_MODULES.map((spec) => this.moduleRow(device, spec)),
      is_agent_online: device.isOnline,
      memory_need: null,
    };
  }

  private moduleCatalog(deviceId: string): ModuleCatalogView {
    const device = this.device(deviceId);
    return {
      categories: DEMO_MODULE_CATEGORIES,
      modules: DEMO_MODULES.filter(
        (spec) =>
          !spec.isObsolete || isModuleShown(device.modules[spec.name], spec),
      )
        .sort(
          (one, other) =>
            DEMO_MODULE_CATEGORIES.indexOf(one.category) -
            DEMO_MODULE_CATEGORIES.indexOf(other.category),
        )
        .map((spec) => ({
          name: spec.name,
          title: spec.title,
          category: spec.category,
          is_supported: true,
          is_carried: spec.isCarried,
          is_shown: isModuleShown(device.modules[spec.name], spec),
          state: device.modules[spec.name]?.state ?? "absent",
          requires: spec.requires,
          capabilities: spec.capabilities,
          is_obsolete: spec.isObsolete,
        })),
    };
  }

  private moduleDeviceState(
    device: DemoDevice,
    name: string,
  ): ModuleDeviceState {
    const held = device.modules[name] ?? moduleState("absent");
    return {
      is_online: device.isOnline,
      state: held.state,
      code: "",
      params: {},
      task: held.task,
    };
  }

  private moduleView(deviceId: string, name: string): unknown {
    const device = this.device(deviceId);
    if (name === "gitea") {
      return this.giteaView(device);
    }
    if (name === "podman") {
      return this.podmanView(device);
    }
    if (name === "remote_desktop") {
      return this.remoteDesktopView(device);
    }
    if (name === "ayakaleaf") {
      return this.ayakaleafView(device);
    }
    if (name === OLLAMA_MODULE) {
      return this.ollamaView(device);
    }
    if (demoEngineSpec(name) !== undefined) {
      return this.engineView(device, name);
    }
    if (name === COMFYUI_MODULE) {
      return this.comfyuiView(device);
    }
    return this.accountsView(device, name);
  }

  private accountsView(device: DemoDevice, name: string): EnabledAccountsView {
    const state = this.moduleDeviceState(device, name);
    const spec = demoModule(name);
    const chosen = device.modules[name]?.components ?? null;
    return {
      ...state,
      device_id: device.id,
      is_network_app_chosen:
        spec === null ||
        spec.components.length === 0 ||
        spec.components.some(
          (component) =>
            (chosen === null || chosen.includes(component.id)) &&
            component.capabilities.includes("network_app"),
        ),
      default_account: device.accounts[0] ?? "",
      accounts: device.accounts.map((account) => ({
        account,
        is_enabled: true,
        port: spec?.web?.port ?? 0,
        is_running: state.state === "running",
        code: "",
        params: {},
        shell_path: "",
        share_path: "",
        user: account,
        host_key_fingerprint: "SHA256:demo-host-key-of-a-made-up-system",
        ai_tools:
          spec?.kind === "program"
            ? { state: "switched", code: "", params: {} }
            : null,
        is_ai_tools_enabled: spec?.kind === "program" ? true : null,
      })),
      is_terms_accepted: device.modules[name]?.isTermsAccepted ?? false,
      terms_url: "https://code.visualstudio.com/license",
      version: spec?.version ?? "",
    };
  }

  private giteaView(device: DemoDevice): GiteaDeviceView {
    const state = this.moduleDeviceState(device, "gitea");
    const isPresent = state.state !== "absent";
    return {
      ...state,
      listen_port: 3000,
      root_url: "",
      is_registration_enabled: false,
      is_installed: isPresent,
      is_active: state.state === "running",
      version: demoModule("gitea")?.version ?? "",
      has_admin: isPresent,
      admin_usernames: isPresent ? [DEMO_ACCOUNT] : [],
    };
  }

  private podmanView(device: DemoDevice): PodmanDeviceView {
    const state = this.moduleDeviceState(device, "podman");
    const isOnMachine = device.platformOs !== "linux";
    const isRunning = state.state === "running";
    const machine = device.podmanMachine;
    return {
      ...state,
      containers: [
        {
          name: "blog",
          image: "docker.io/library/nginx:1.27",
          ports: ["8088:80"],
          volumes: ["blog_data:/usr/share/nginx/html"],
          environment: [],
          command: "",
          is_autostart: true,
          services: [
            { port: 8088, kind: "auto", scheme: "http", protocols: ["tcp"] },
          ],
        },
      ],
      hub_containers: [],
      mirrors: [],
      running: isRunning
        ? [
            {
              name: "blog",
              image: "docker.io/library/nginx:1.27",
              status: "running",
              is_running: true,
              code: "",
              params: {},
              source: "declared",
              module: "",
              host_bindings: [
                { address: "", port: 8088, protocol: "tcp", detected: "http" },
              ],
            },
          ]
        : [],
      is_installed: state.state !== "absent",
      is_active: isRunning,
      version: demoModule("podman")?.version ?? "",
      machine: isOnMachine ? machine : null,
      machine_state:
        isOnMachine && machine !== null
          ? {
              account: device.accounts[0] ?? "",
              is_running: isRunning,
              cpus: machine.cpus,
              memory_gib: machine.memory_gib,
              disk_gib: machine.disk_gib,
              default_memory_gib: DEMO_NEW_PODMAN_MACHINE.memory_gib,
            }
          : null,
      memory_need: null,
    };
  }

  private remoteDesktopView(device: DemoDevice): RemoteDesktopDeviceView {
    return {
      ...this.moduleDeviceState(device, "remote_desktop"),
      device_id: device.id,
      host: device.address,
      is_enabled: true,
      platform_os: device.platformOs,
      rdp: {
        is_shared: device.isOnline,
        account: DEMO_ACCOUNT,
        port: 21118,
        attention: "",
        connected_count: 0,
        is_available: true,
      },
    };
  }

  private ayakaleafView(device: DemoDevice): AyakaleafDeviceView {
    return {
      ...this.moduleDeviceState(device, "ayakaleaf"),
      device_id: device.id,
      host: device.address,
      port: demoModule("ayakaleaf")?.web?.port ?? 0,
      version: demoModule("ayakaleaf")?.version ?? "",
      details: {},
    };
  }

  /** Whether a machine's engine answers: online, and asked to run. A
   * restart keeps it answering. */
  private isEngineRunning(device: DemoDevice, module: string): boolean {
    const held = device.modules[module];
    return (
      device.isOnline &&
      held !== undefined &&
      held.want === "running" &&
      (held.state === "running" || held.state === "queued")
    );
  }

  /** A machine's Ollama, with no model until a pull. */
  private ollamaOf(device: DemoDevice): DemoOllama {
    return this.ollamas.get(device.id) ?? this.addOllama(device, [], []);
  }

  /** A machine's engine of a module; null for a module that is none. */
  private engineOf(device: DemoDevice, module: string): DemoOllama | null {
    return module === OLLAMA_MODULE
      ? this.ollamaOf(device)
      : this.modelEngineOf(device, module);
  }

  /** A machine's llama.cpp, Strata or Seppia, with no model until a pull;
   * null for any other module. */
  private modelEngineOf(device: DemoDevice, module: string): DemoEngine | null {
    const id = `${module}:${device.id}`;
    const held = this.engines.get(id);
    const spec = demoEngineSpec(module);
    if (held !== undefined || spec === undefined) {
      return held ?? null;
    }
    const engine = newEngine(spec, this.engineOptions(device));
    this.engines.set(id, engine);
    return engine;
  }

  private engineOptions(device: DemoDevice) {
    return {
      gpus: demoMetrics(device.metricsSeed).gpus,
      memoryTotalMb:
        MEMORY_TOTAL_MB[device.metricsSeed] ?? MEMORY_TOTAL_DEFAULT_MB,
      onModelsChange: () => this.publish("ai_usage", device.id),
    };
  }

  /** The engine of each sample machine that runs one. */
  private addSampleEngines(): void {
    for (const device of this.devices) {
      for (const spec of DEMO_ENGINES) {
        if (isInstalled(device, spec.module)) {
          this.engines.set(
            `${spec.module}:${device.id}`,
            sampleEngine(spec, this.engineOptions(device)),
          );
        }
      }
    }
  }

  /** Every engine of every machine, on or off. */
  private localEngines(): {
    module: string;
    device: DemoDevice;
    engine: DemoOllama;
  }[] {
    return this.devices.flatMap((device) =>
      [OLLAMA_MODULE, ...DEMO_ENGINES.map((spec) => spec.module)].flatMap(
        (module) => {
          const engine = isInstalled(device, module)
            ? this.engineOf(device, module)
            : null;
          return engine === null ? [] : [{ module, device, engine }];
        },
      ),
    );
  }

  private addOllama(
    device: DemoDevice,
    models: DemoOllamaModel[],
    pulls: DemoOllamaPull[],
  ): DemoOllama {
    const ollama = new DemoOllama({
      ...this.engineOptions(device),
      models,
      pulls,
    });
    this.ollamas.set(device.id, ollama);
    return ollama;
  }

  /** The desktop's Ollama: one model in memory, two on disk, one with a
   * source in front, and a pull; the laptop's: two models on disk, one of
   * them the desktop's too, under a shorter context length setting. */
  private addSampleOllamas(): void {
    this.addOllama(
      this.device("dev_desktop"),
      [
        sampleModel(
          DEMO_OPENCODE_MODEL,
          "27B",
          "Q4_K_M",
          17_900_000_000,
          12,
          true,
          262144,
        ),
        sampleModel(
          "qwen4:35b-a3b",
          "35B",
          "Q4_K_M",
          37_000_000_000,
          20,
          false,
          1048576,
        ),
        sampleModel(
          "modelscope.cn/unsloth/gemma-4-E2B-it-GGUF:Q4_K_M",
          "5.1B",
          "Q4_K_M",
          3_106_738_272,
          3,
          false,
          131072,
        ),
      ],
      [samplePull("gemma4:12b", 0.38)],
    );
    const laptop = this.addOllama(
      this.device("dev_laptop"),
      [
        sampleModel(
          DEMO_OPENCODE_MODEL,
          "27B",
          "Q4_K_M",
          17_900_000_000,
          9,
          false,
          262144,
        ),
        sampleModel(
          "gemma4:e4b",
          "8B",
          "Q4_K_M",
          9_600_000_000,
          6,
          false,
          131072,
        ),
      ],
      [],
    );
    laptop.contextLength = LAPTOP_CONTEXT_LENGTH;
  }

  /** A machine's sample report, its GPUs holding its engines' models. */
  private machineMetrics(
    device: DemoDevice,
    ageS: number = 0,
  ): DeviceMetricsView {
    const metrics = demoMetrics(device.metricsSeed, ageS);
    const readings = this.localEngines()
      .filter((entry) => entry.device === device)
      .map(({ module, engine }) =>
        engine.gpuReadings(metrics.gpus, this.isEngineRunning(device, module)),
      );
    if (readings.length === 0) {
      return metrics;
    }
    return {
      ...metrics,
      gpus: metrics.gpus.map((gpu, place) => ({
        ...gpu,
        memory_used_mb: Math.min(
          gpu.memory_total_mb ?? 0,
          readings.reduce(
            (sum, reading) =>
              sum + (reading[place]?.memory_used_mb ?? 0) - GPU_IDLE_MB,
            GPU_IDLE_MB,
          ),
        ),
      })),
    };
  }

  private ollamaView(device: DemoDevice): OllamaDeviceView {
    return this.ollamaOf(device).view(this.engineRow(device, OLLAMA_MODULE));
  }

  private engineView(device: DemoDevice, module: string): EngineDeviceView {
    const engine = this.modelEngineOf(device, module);
    if (engine === null) {
      throw new DemoRefusal("unknown_module");
    }
    return engine.engineView(this.engineRow(device, module));
  }

  private engineRow(device: DemoDevice, module: string): DemoOllamaRow {
    const spec = demoModule(module);
    const details = spec === null ? {} : this.moduleDetails(device, spec);
    return {
      state: this.moduleDeviceState(device, module),
      deviceId: device.id,
      host: device.address,
      version: String(details.version ?? ""),
      details,
      isRunning: this.isEngineRunning(device, module),
      metrics: device.isOnline ? this.machineMetrics(device) : null,
    };
  }

  /** A machine's ComfyUI settings: the build Install picks from its GPUs,
   * NVIDIA's first, and 30 minutes. */
  private comfyuiSettingsOf(device: DemoDevice): {
    torch_build: string;
    idle_unload: string;
    isBuildChanged: boolean;
  } {
    const held = this.comfyuiSettings.get(device.id);
    if (held !== undefined) {
      return held;
    }
    const builds = COMFYUI_TORCH_BUILDS[device.platformOs] ?? [];
    const vendors = demoMetrics(device.metricsSeed, 0).gpus.map(
      (gpu) => gpu.vendor,
    );
    const picked =
      builds.find((build) => build === "cpu" || vendors.includes(build)) ?? "";
    const settings = {
      torch_build: picked,
      idle_unload: "30m",
      isBuildChanged: false,
    };
    this.comfyuiSettings.set(device.id, settings);
    return settings;
  }

  private comfyuiView(device: DemoDevice): ComfyuiDeviceView {
    const spec = demoModule(COMFYUI_MODULE);
    const details = spec === null ? {} : this.moduleDetails(device, spec);
    const settings = this.comfyuiSettingsOf(device);
    return {
      ...this.moduleDeviceState(device, COMFYUI_MODULE),
      device_id: device.id,
      host: device.address,
      version: String(details.version ?? ""),
      details,
      port: spec?.web?.port ?? 0,
      torch_build: settings.torch_build,
      torch_builds: COMFYUI_TORCH_BUILDS[device.platformOs] ?? [],
      idle_unload: settings.idle_unload,
      resources: {
        gpus: device.isOnline ? this.machineMetrics(device).gpus : [],
      },
      models_dir:
        COMFYUI_MODELS_DIRS[device.platformOs] ??
        COMFYUI_MODELS_DIRS.linux ??
        "",
    };
  }

  private setComfyuiSettings(body: DemoBody): ComfyuiDeviceView {
    const device = this.device(textField(body, "device_id"));
    const settings = this.comfyuiSettingsOf(device);
    const build = textField(body, "torch_build");
    settings.isBuildChanged = build !== settings.torch_build;
    settings.torch_build = build;
    settings.idle_unload =
      textField(body, "idle_unload") || settings.idle_unload;
    this.publish("config", COMFYUI_MODULE);
    return this.comfyuiView(device);
  }

  /** Installs a new build's PyTorch on a running ComfyUI; a new idle unload
   * time restarts nothing. */
  private applyComfyuiSettings(body: DemoBody): ApplyResult {
    const device = this.device(textField(body, "device_id"));
    const spec = demoModule(COMFYUI_MODULE);
    const settings = this.comfyuiSettingsOf(device);
    if (
      spec !== null &&
      settings.isBuildChanged &&
      device.modules[COMFYUI_MODULE]?.state === "running"
    ) {
      this.runTask(device, spec, "queued", COMFYUI_BUILD_STEPS, "running");
    }
    settings.isBuildChanged = false;
    return { is_applied: true, changes: [], failures: [] };
  }

  private setOllamaSettings(body: DemoBody): OllamaDeviceView {
    const device = this.device(textField(body, "device_id"));
    const ollama = this.ollamaOf(device);
    ollama.keepAlive = textField(body, "keep_alive") || ollama.keepAlive;
    if (typeof body.context_length === "number") {
      ollama.contextLength = body.context_length;
    }
    if (typeof body.answers === "number") {
      ollama.answers = body.answers;
    }
    ollama.gpus = Array.isArray(body.gpus)
      ? (structuredClone(body.gpus) as OllamaGpuSetting[])
      : null;
    this.publish("config", OLLAMA_MODULE);
    return this.ollamaView(device);
  }

  /** Restarts a running Ollama with its stored settings. */
  private applyOllamaSettings(body: DemoBody): ApplyResult {
    const device = this.device(textField(body, "device_id"));
    const spec = demoModule(OLLAMA_MODULE);
    if (spec !== null && device.modules[OLLAMA_MODULE]?.state === "running") {
      this.runTask(device, spec, "queued", ENGINE_RESTART_STEPS, "running");
      this.ollamaOf(device).restart(STEP_MS * ENGINE_RESTART_STEPS.length);
    }
    return { is_applied: true, changes: [], failures: [] };
  }

  /**
   * One press of the Ollama tab's Models panel.
   *
   * Args:
   *   body: The request, naming the machine and the model.
   *   act: What the press does to the machine's Ollama.
   *   isRunNeeded: Whether the press needs the server to answer.
   *
   * Returns:
   *   The machine's Ollama after the press.
   */
  private pressOllama(
    body: DemoBody,
    act: (ollama: DemoOllama, name: string) => void,
    isRunNeeded: boolean = true,
  ): OllamaDeviceView {
    const device = this.device(textField(body, "device_id"));
    if (isRunNeeded && !this.isEngineRunning(device, OLLAMA_MODULE)) {
      throw new DemoRefusal("ollama_not_running");
    }
    act(this.ollamaOf(device), textField(body, "name"));
    return this.ollamaView(device);
  }

  /** The writes of llama.cpp, Strata or Seppia, by route. */
  private engineWrites(module: string): Record<string, DemoRoute> {
    const press =
      (act: (engine: DemoEngine, name: string) => void): DemoRoute =>
      (_query, body) => {
        const device = this.device(textField(body, "device_id"));
        const engine = this.modelEngineOf(device, module);
        if (engine === null || !this.isEngineRunning(device, module)) {
          throw new DemoRefusal("engine_not_running", { module });
        }
        act(engine, textField(body, "name"));
        return this.engineView(device, module);
      };
    const base = `/agent/module/${module}`;
    return {
      [`${base}/set`]: (_query, body) => {
        const device = this.device(textField(body, "device_id"));
        this.modelEngineOf(device, module)?.set(
          structuredClone(body) as unknown as EngineSettingsUpdate,
        );
        this.publish("config", module);
        return this.engineView(device, module);
      },
      [`${base}/apply`]: (_query, body) => this.applyEngine(body, module),
      [`${base}/model/add`]: press((engine, name) => engine.pull(name)),
      [`${base}/pull/remove`]: press((engine, name) => engine.cancel(name)),
      [`${base}/model/remove`]: press((engine, name) => {
        engine.remove(name);
        this.publish("ai_usage", "");
      }),
      [`${base}/loaded/add`]: press((engine, name) => engine.load(name)),
      [`${base}/loaded/remove`]: press((engine, name) => engine.unload(name)),
    };
  }

  /** Restarts a running engine with its stored settings, or with the
   * earlier ones when it does not start with them. */
  private applyEngine(body: DemoBody, module: string): ApplyResult {
    const device = this.device(textField(body, "device_id"));
    const spec = demoModule(module);
    const engine = this.modelEngineOf(device, module);
    if (spec !== null && engine !== null) {
      if (device.modules[module]?.state === "running") {
        this.runTask(
          device,
          spec,
          "queued",
          ENGINE_RESTART_STEPS,
          "running",
          () => engine.finishStart(),
        );
        engine.restart(STEP_MS * ENGINE_RESTART_STEPS.length);
      } else {
        engine.finishStart();
      }
    }
    return { is_applied: true, changes: [], failures: [] };
  }

  private startAiTest(body: DemoBody): AiTestView {
    const model = textField(body, "model");
    const target = this.testTarget(model, textField(body, "source_id"));
    this.aiTests.start(model, target, listField(body, "kinds") as AiTestKind[]);
    return this.aiTests.view();
  }

  /** The source a test runs on, and why it refuses a request. */
  private testTarget(model: string, sourceId: string): DemoTestTarget {
    const local = this.localEngines().find(
      ({ module, device }) => `${module}:${device.id}` === sourceId,
    );
    if (local !== undefined) {
      const { module, device, engine } = local;
      return {
        source: {
          origin: "engine",
          id: sourceId,
          name: device.name,
          account_label: "",
          module,
        },
        settings: this.engineTestSettings(device, module, engine),
        refusal: this.isEngineRunning(device, module)
          ? null
          : "503 connection refused",
      };
    }
    const source = this.modelSources(model).find(
      (entry) => entry.id === sourceId,
    );
    if (source === undefined) {
      throw new DemoRefusal("unknown_account");
    }
    const account = this.aiAccounts.accounts.find(
      (entry) => entry.name === sourceId,
    );
    return {
      source: {
        origin: source.origin,
        id: source.id,
        name: source.name,
        account_label: source.account_label,
        module: "",
      },
      settings: [],
      refusal:
        account !== undefined && account.status !== "active"
          ? `429 rate_limit_error: ${account.status_message || account.status}`
          : null,
    };
  }

  private engineTestSettings(
    device: DemoDevice,
    module: string,
    engine: DemoOllama,
  ): AiTestSetting[] {
    const held = device.modules[module];
    const spec = demoModule(module);
    const version =
      held === undefined || spec === null ? "" : installedVersion(held, spec);
    return engine.testSettings(version);
  }

  private sambaStatus(deviceId: string): SambaStatus {
    const device = this.device(deviceId);
    return {
      is_active: device.modules.samba?.state === "running",
      sessions: [],
      disks: [
        {
          share: DEMO_ACCOUNT,
          total_bytes: 1_000_000_000_000,
          free_bytes: 412_000_000_000,
        },
      ],
    };
  }

  private folderShares(): FolderShareListView {
    return {
      shares: [
        {
          name: sample("照片", "Photos"),
          path: "/data/photos",
          accounts: [DEMO_ACCOUNT],
        },
      ],
      accounts: [DEMO_ACCOUNT],
    };
  }

  private fileList(path: string): DeviceFileListView {
    const names = ["data", "home", "projects"];
    return {
      path,
      separator: "/",
      entries: names.map((name) => ({
        name,
        path: `${path.replace(/\/$/, "")}/${name}`,
        is_dir: true,
        is_link: false,
        size_bytes: 4096,
        modified_at: Date.now() / 1000 - 86400,
      })),
    };
  }

  private moduleVersion(deviceId: string, name: string): ModuleVersionView {
    const device = this.device(deviceId);
    const spec = demoModule(name);
    const held = device.modules[name] ?? moduleState("absent");
    const tested = spec?.version ?? "";
    const isLocked = spec === null || this.isVersionLocked(device, spec);
    const newest = spec === null || isLocked ? tested : newestVersion(spec);
    const installed =
      spec !== null && held.state !== "absent"
        ? installedVersion(held, spec)
        : "";
    const listed = [newest, tested].filter(
      (version, place, all) => version !== "" && all.indexOf(version) === place,
    );
    return {
      installed,
      chosen: held.chosen,
      tested,
      newest,
      is_locked: isLocked,
      versions: listed.map((version) => ({
        version,
        is_tested: version === tested,
        is_untested: version !== tested,
        is_older_than_run: false,
      })),
      is_data_forward_only: FORWARD_ONLY_MODULES.has(name),
      newest_run: installed,
      is_auto_update: held.isAutoUpdate ?? AUTO_UPDATE_MODULES.has(name),
      read_at: secondsAgo(3600),
    };
  }

  /** Whether a module's one version is locked on a machine. */
  private isVersionLocked(device: DemoDevice, spec: DemoModuleSpec): boolean {
    const method = spec.methodByOs?.[device.platformOs] ?? spec.method;
    return (
      LOCKED_METHODS.has(method) ||
      LOCKED_MODULES.has(spec.name) ||
      spec.isObsolete
    );
  }

  /** A version chosen; the machine switches to it. A version other than the
   * newest turns the automatic update off. */
  private setModuleVersion(body: DemoBody): ModuleVersionView {
    const device = this.device(textField(body, "device_id"));
    const name = textField(body, "module");
    const spec = demoModule(name);
    const held = device.modules[name];
    if (spec !== null && held !== undefined) {
      const version = textField(body, "version");
      const target = version !== "" ? version : spec.version;
      held.chosen = version;
      if (target !== newestVersion(spec)) {
        held.isAutoUpdate = false;
      }
      this.switchVersion(device, spec, target);
    }
    return this.moduleVersion(device.id, name);
  }

  /** The automatic update turned on or off. Turned on, it moves the module
   * to the newest version. */
  private setAutoUpdate(body: DemoBody): ModuleVersionView {
    const device = this.device(textField(body, "device_id"));
    const name = textField(body, "module");
    const spec = demoModule(name);
    const held = device.modules[name];
    if (spec !== null && held !== undefined) {
      held.isAutoUpdate = body.is_auto_update === true;
      if (held.isAutoUpdate) {
        const newest = newestVersion(spec);
        if (newest !== installedVersion(held, spec)) {
          held.chosen = newest;
        }
        this.switchVersion(device, spec, newest);
      }
    }
    this.publish("config", name);
    return this.moduleVersion(device.id, name);
  }

  /** A module's components chosen: the machine installs each one checked
   * and removes each one unchecked, its desktop app with its shortcut. */
  private setComponents(body: DemoBody): DeviceModuleListView {
    const device = this.device(textField(body, "device_id"));
    const name = textField(body, "module");
    const spec = demoModule(name);
    const held = device.modules[name];
    const chosen = Array.isArray(body.components)
      ? (body.components as string[])
      : [];
    if (spec === null || held === undefined) {
      return this.moduleList(device.id);
    }
    if (spec.isObsolete) {
      throw new DemoRefusal("module_obsolete", { module: name });
    }
    if (chosen.length === 0) {
      throw new DemoRefusal("components_empty");
    }
    const before =
      held.components ?? spec.components.map((component) => component.id);
    const steps: ModuleTask["steps"] = [];
    for (const component of spec.components) {
      const isChosen = chosen.includes(component.id);
      if (isChosen && !before.includes(component.id)) {
        steps.push({ name: "artifact", params: { name: component.id } });
        if (component.capabilities.includes("desktop")) {
          steps.push({ name: "desktop", params: { component: component.id } });
        }
      } else if (!isChosen && before.includes(component.id)) {
        steps.push({
          name: "remove_component",
          params: { component: component.id },
        });
      }
    }
    held.components = spec.components
      .map((component) => component.id)
      .filter((id) => chosen.includes(id));
    if (steps.length > 0 && held.state !== "absent") {
      this.runTask(device, spec, held.state, steps, held.state);
    }
    this.publish("config", name);
    return this.moduleList(device.id);
  }

  /** A version switch's task, which leaves the module at the version. */
  private switchVersion(
    device: DemoDevice,
    spec: DemoModuleSpec,
    version: string,
  ): void {
    const held = device.modules[spec.name];
    if (
      held === undefined ||
      held.state === "absent" ||
      version === installedVersion(held, spec)
    ) {
      return;
    }
    const steps: ModuleTask["steps"] = [
      { name: "switch", params: { version } },
      { name: "configure", params: {} },
    ];
    if (held.state === "running" && spec.kind !== "program") {
      steps.push({ name: "start", params: {} });
    }
    this.runTask(device, spec, held.state, steps, held.state, () => {
      held.version = version;
    });
  }

  private moduleJournal(deviceId: string, name: string): string {
    const held = this.device(deviceId).modules[name];
    if (held === undefined || held.state === "absent") {
      return "";
    }
    const stamp = new Date().toISOString().slice(0, 19).replace("T", " ");
    return [
      `${stamp} ${name}: started by neutrino_agent`,
      `${stamp} ${name}: ${JOURNAL_NOW_LINE}`,
    ].join("\n");
  }

  /** The machine's available accounts, the first its default. */
  private accountList(device: DemoDevice): AccountListView {
    return demoAccounts(
      device.platformOs,
      this.servedModels(),
      device.accounts,
      ACCOUNT_MODULES.filter(
        (name) => name !== SIYUAN_MODULE || isInstalled(device, name),
      ),
      OTHER_APP_MODULES.filter((name) => isInstalled(device, name)),
    );
  }

  /** Adds an available account; the first on a machine becomes its
   * default. */
  private addAccount(body: DemoBody): AccountListView {
    const device = this.device(textField(body, "device_id"));
    const account = textField(body, "account");
    if (device.accounts.includes(account)) {
      throw new DemoRefusal("account_duplicate", { account });
    }
    device.accounts.push(account);
    this.publish("config", `devices/${device.id}/accounts.json`);
    this.publish("devices", device.id);
    return this.accountList(device);
  }

  /** Stores Containers' Run settings. */
  private setPodmanMachine(body: DemoBody): PodmanDeviceView {
    const device = this.device(textField(body, "device_id"));
    device.podmanMachine = {
      cpus: numberField(body, "cpus"),
      memory_gib: numberField(body, "memory_gib"),
      disk_gib: numberField(body, "disk_gib"),
    };
    this.publish("config", `devices/${device.id}/podman.json`);
    return this.podmanView(device);
  }

  private setDevice(body: DemoBody): DevicesResponse {
    const device = this.device(textField(body, "device_id"));
    if (typeof body.name === "string" && body.name !== "") {
      device.name = body.name;
    }
    if (typeof body.icon === "string") {
      device.icon = body.icon;
    }
    if (Array.isArray(body.shown_module)) {
      const shown = body.shown_module as string[];
      for (const spec of DEMO_MODULES) {
        const held = device.modules[spec.name];
        if (held !== undefined && !spec.isCarried && held.state === "absent") {
          held.isShown = shown.includes(spec.name);
        }
      }
    }
    this.publish("devices", device.id);
    this.publish("device_report", device.id);
    return this.deviceList();
  }

  private createDeviceLink(body: DemoBody): unknown {
    const name = textField(body, "name");
    this.serial += 1;
    const link = `neutrino://enroll/demo-agent-${this.serial}`;
    window.setTimeout(() => this.addDevice(name), JOIN_DELAY_MS);
    return { link, token: `demo-${this.serial}`, expires_in_s: LINK_LIFE_S };
  }

  private addDevice(name: string): void {
    const number = this.devices.length + 1;
    this.devices.push({
      id: `dev_new_${number}`,
      name: name === "" ? `${this.word("new_machine")} ${number}` : name,
      icon: "desktop",
      address: `192.168.1.${50 + number}`,
      mac: `52:54:00:12:34:${50 + number}`,
      isOnline: true,
      hostname: `machine-${number}`,
      platformOs: "linux",
      platformArch: "amd64",
      lastSeen: null,
      metricsSeed: number,
      modules: modulesWith([]),
      accounts: [],
      podmanMachine: null,
    });
    this.publish("devices", "");
    this.notify(
      this.word("device_joined", {
        name: name === "" ? this.word("new_machine") : name,
      }),
    );
  }

  /** The data paths a machine reports for a module: what an Uninstall
   * kept, else the sample paths while the module is installed. */
  private dataPathsOf(device: DemoDevice, name: string): ModuleDataPath[] {
    const held = device.modules[name];
    if (held === undefined) {
      return [];
    }
    if (held.keptPaths !== null) {
      return held.keptPaths;
    }
    return held.state === "absent"
      ? []
      : demoDataPaths(name, device.platformOs);
  }

  /** Removes the person's copy beside a module. */
  private removeConflict(body: DemoBody): DeviceModuleListView {
    const device = this.device(textField(body, "device_id"));
    const held = device.modules[textField(body, "module")];
    if (held !== undefined) {
      held.conflict = null;
      this.publish("device_report", device.id);
    }
    return this.moduleList(device.id);
  }

  private pressModule(
    body: DemoBody,
    action: "install" | "start" | "stop" | "uninstall",
  ): DeviceModuleListView {
    const device = this.device(textField(body, "device_id"));
    const name = textField(body, "module");
    const spec = demoModule(name);
    const held = device.modules[name];
    if (spec === null || held === undefined) {
      return this.moduleList(device.id);
    }
    const isPresent = PRESENT_STATES.includes(held.state);
    if (
      spec.isObsolete &&
      (action === "install" || (action === "start" && !isPresent))
    ) {
      throw new DemoRefusal("module_obsolete", { module: name });
    }
    if (action === "install") {
      held.keptPaths = null;
      this.installRequired(device, spec);
      held.isShown = true;
      this.runTask(
        device,
        spec,
        "installing",
        spec.installSteps,
        spec.kind === "program" ? "running" : "installed",
      );
    } else if (action === "start" && held.state === "running") {
      held.want = "running";
    } else if (action === "start") {
      this.runTask(
        device,
        spec,
        held.state,
        [{ name: "start", params: {} }],
        "running",
      );
      this.engineOf(device, spec.name)?.restart(STEP_MS);
    } else if (action === "stop") {
      this.runTask(
        device,
        spec,
        held.state,
        [{ name: "stop", params: {} }],
        "stopped",
      );
    } else {
      const deleted = listField(body, "delete");
      held.keptPaths = this.dataPathsOf(device, name).filter(
        (entry) => !deleted.includes(entry.id),
      );
      this.runTask(
        device,
        spec,
        "uninstalling",
        [{ name: "uninstall", params: {} }],
        "absent",
      );
    }
    return this.moduleList(device.id);
  }

  private installRequired(device: DemoDevice, spec: DemoModuleSpec): void {
    for (const name of spec.requires) {
      const required = demoModule(name);
      const held = device.modules[name];
      if (required !== null && held !== undefined && held.state === "absent") {
        held.isShown = true;
        this.runTask(
          device,
          required,
          "installing",
          required.installSteps,
          "running",
        );
      }
    }
  }

  private runTask(
    device: DemoDevice,
    spec: DemoModuleSpec,
    busyState: string,
    steps: ModuleTask["steps"],
    endState: string,
    onEnd?: () => void,
  ): void {
    const held = device.modules[spec.name];
    if (held === undefined) {
      return;
    }
    held.state = busyState;
    held.want = endState === "absent" ? "" : endState;
    held.task = {
      steps,
      index: 1,
      wait: { code: "", params: {} },
      is_running: true,
    };
    this.publish("device_report", device.id);
    this.publishEngineChange(spec, device);
    const timer = window.setInterval(() => {
      const task = held.task;
      if (task === null) {
        window.clearInterval(timer);
        return;
      }
      if (task.index < steps.length) {
        held.task = { ...task, index: task.index + 1 };
        this.publish("device_report", device.id);
        return;
      }
      window.clearInterval(timer);
      held.task = { ...task, is_running: false };
      held.state = endState;
      onEnd?.();
      this.publish("device_report", device.id);
      this.publish("task", spec.name);
      this.publish("services", "");
      this.publish("clients", "");
      this.publishEngineChange(spec, device);
      if (endState === "running") {
        this.noteRunning(spec);
      }
    }, STEP_MS);
  }

  /** Tells the AI page that a machine's engine may have come or gone. */
  private publishEngineChange(spec: DemoModuleSpec, device: DemoDevice): void {
    if (
      spec.name === OLLAMA_MODULE ||
      demoEngineSpec(spec.name) !== undefined
    ) {
      this.publish("ai_usage", device.id);
    }
  }

  private noteRunning(spec: DemoModuleSpec): void {
    if (spec.web === null) {
      return;
    }
    const title = moduleWebTitle(spec.web, this.settings.language).replace(
      " ({account})",
      "",
    );
    this.notify(this.word("module_running", { title }));
  }

  private setVscodeTerms(body: DemoBody): EnabledAccountsView {
    const device = this.device(textField(body, "device_id"));
    const held = device.modules.vscode;
    if (held !== undefined) {
      held.isTermsAccepted = body.is_accepted === true;
    }
    this.publish("config", "vscode");
    return this.accountsView(device, "vscode");
  }

  private appId(device: DemoDevice, spec: DemoModuleSpec): string {
    return spec.web?.isPerAccount === true
      ? `${spec.name}_${device.id}_${DEMO_ACCOUNT}`
      : `${spec.name}_${device.id}`;
  }

  /** The sample terminal sessions of the machines online now. */
  private composeTerminals(): TerminalSessionView[] {
    const nowS = Math.floor(Date.now() / 1000);
    return DEMO_TERMINAL_SESSIONS.flatMap((session) => {
      const device = this.devices.find((row) => row.id === session.device_id);
      if (device === undefined || !device.isOnline) {
        return [];
      }
      return [
        {
          device_id: session.device_id,
          device_name: device.name,
          session_id: session.session_id,
          account: session.account,
          title: session.title,
          started_at: nowS - session.age_minutes * 60,
          owner_name:
            this.clientRow(session.owner_client_id)?.name ??
            this.settings.hub_name,
          attached_count: session.attached_count,
          is_persistent: session.is_persistent,
          is_shared: session.is_shared,
        },
      ];
    });
  }

  private composeApps(language: string): AppView[] {
    const apps: AppView[] = [];
    for (const device of this.devices) {
      for (const spec of DEMO_MODULES) {
        const held = device.modules[spec.name];
        const isPublished =
          held !== undefined &&
          (held.state === "running" || held.state === "stopped");
        if (spec.web !== null && isPublished) {
          apps.push(
            this.moduleApp(device, spec, held.state === "running", language),
          );
        }
      }
      apps.push(this.sshApp(device));
    }
    for (const declared of this.declaredApps) {
      apps.push({
        id: declared.id,
        title: declared.title,
        source: "declared",
        device_id: "",
        device_name: "",
        local_name: `${declared.id.replace("declared_", "")}.hub.localhost`,
        description: declared.description,
        entries: declared.entries,
      });
    }
    return apps;
  }

  private moduleApp(
    device: DemoDevice,
    spec: DemoModuleSpec,
    isHealthy: boolean,
    language: string,
  ): AppView {
    const id = this.appId(device, spec);
    const title = (
      spec.web === null ? spec.title : moduleWebTitle(spec.web, language)
    ).replace("{account}", DEMO_ACCOUNT);
    const slug = spec.name.replace(/_/g, "-");
    const entryId = `${id}_web`;
    return {
      id,
      title,
      source: "module",
      device_id: device.id,
      device_name: device.name,
      local_name: `${slug}.${device.hostname}.localhost`,
      description: "",
      entries: [
        {
          id: entryId,
          name: "web",
          type: "web",
          payload: {
            url: `http://${device.address}:${spec.web?.port ?? 0}/`,
            is_token_required: spec.web?.isTokenRequired ?? false,
          },
          is_healthy: device.isOnline && isHealthy,
          local_port: localPort(entryId),
          detail_code: null,
          guest_login: spec.web?.guestLogin ?? "",
        },
      ],
    };
  }

  private sshApp(device: DemoDevice): AppView {
    const id = `ssh_server_${device.id}`;
    const entryId = `${id}_${DEMO_ACCOUNT}`;
    return {
      id,
      title: `SSH (${DEMO_ACCOUNT})`,
      source: "module",
      device_id: device.id,
      device_name: device.name,
      local_name: `ssh.${device.hostname}.localhost`,
      description: "",
      entries: [
        {
          id: entryId,
          name: DEMO_ACCOUNT,
          type: "ssh",
          payload: {
            host: device.address,
            port: 22,
            account: DEMO_ACCOUNT,
            host_key_fingerprint: "SHA256:demo-host-key-of-a-made-up-machine",
          },
          is_healthy: device.isOnline,
          local_port: localPort(entryId),
          detail_code: null,
          guest_login: "",
        },
      ],
    };
  }

  private composeServices(language: string): PublishedService[] {
    const services: PublishedService[] = [
      {
        id: "ai_gateway",
        type: "ai",
        title: demoWord(language, "ai_gateway"),
        payload: {
          endpoint: `http://${DEMO_HUB_ADDRESS}:${DEMO_AI_STATUS.listen_port}`,
          models: DEMO_AI_STATUS.served_models,
        },
        is_healthy: true,
        source: "module",
        description: "",
        description_code: "ai_gateway",
        description_params: {},
        device_id: "",
        device_name: "",
      },
    ];
    for (const device of this.devices) {
      services.push({
        id: `rdp_${device.id}`,
        type: "rdp",
        title: demoWord(language, "device_desktop", { device: device.name }),
        payload: {
          host: device.address,
          port: 21118,
          platform_os: device.platformOs,
          attention: "",
        },
        is_healthy: device.isOnline,
        source: "device",
        description: "",
        description_code: "device_share",
        description_params: { device: device.name },
        device_id: device.id,
        device_name: device.name,
      });
      if (device.modules.samba?.state === "running") {
        services.push({
          id: `samba_${device.id}_${DEMO_ACCOUNT}`,
          type: "file",
          title: DEMO_ACCOUNT,
          payload: {
            host: device.address,
            port: 445,
            protocol: "smb",
            share: DEMO_ACCOUNT,
            users: [DEMO_ACCOUNT],
          },
          is_healthy: device.isOnline,
          source: "module",
          description: "",
          description_code: "samba_module",
          description_params: { host: device.name },
          device_id: device.id,
          device_name: device.name,
        });
      }
    }
    return services;
  }

  private clientList(): ClientListView {
    return {
      clients: this.clients,
      default_permission: this.defaultPermission,
      default_permission_devices: this.defaultPermissionDevices,
      default_permission_entries: this.defaultPermissionEntries,
      permission_kinds: PERMISSION_KINDS,
      permission_rows: this.permissionRows(),
      web_shares: this.shares,
      web_share_entries: this.webShareEntries(),
      web_share_sites: [{ url: SHARE_SITE, title: "Neutrino" }],
    };
  }

  private permissionRows(): Record<string, PermissionRowView[]> {
    const rows: Record<string, PermissionRowView[]> = {};
    for (const kind of ROW_KINDS) {
      rows[kind] = [];
    }
    const add = (
      kind: string,
      id: string,
      title: string,
      deviceId: string,
      deviceName: string,
    ) => {
      rows[kind]?.push({
        id,
        title,
        device_id: deviceId,
        device_name: deviceName,
      });
    };
    for (const app of this.composeApps(this.settings.language)) {
      for (const entry of app.entries) {
        add(entry.type, app.id, app.title, app.device_id, app.device_name);
      }
    }
    for (const service of this.composeServices(this.settings.language)) {
      if (service.type !== "ai") {
        add(
          service.type,
          service.id,
          service.title,
          service.device_id,
          service.device_name,
        );
      }
    }
    for (const device of this.devices) {
      add("terminal", device.id, device.name, device.id, device.name);
    }
    return rows;
  }

  private webShareEntries(): WebShareEntryView[] {
    const entries: WebShareEntryView[] = [];
    for (const app of this.composeApps(this.settings.language)) {
      for (const entry of app.entries) {
        if (entry.type === "web" && entry.is_healthy === true) {
          entries.push({
            entry_id: entry.id,
            app_id: app.id,
            title: app.title,
            device_name: app.device_name,
            guest_login: entry.guest_login === "" ? "app" : entry.guest_login,
            visitor_account:
              entry.guest_login === "run_account" ? DEMO_ACCOUNT : "",
          });
        }
      }
    }
    return entries;
  }

  private addFirstShare(): void {
    const entry = this.webShareEntries().find(
      (row) => row.app_id === "gitea_dev_desktop",
    );
    if (entry !== undefined) {
      this.shares.push(
        this.shareRow(
          "share_first",
          sample("给同事看的仓库", "Repository for a colleague"),
          entry,
          5,
          "active",
        ),
      );
    }
  }

  private shareRow(
    id: string,
    name: string,
    entry: WebShareEntryView,
    days: number | null,
    state: WebShareView["state"],
  ): WebShareView {
    const lifeS = days === null ? null : days * 86400;
    return {
      id,
      name,
      app_id: entry.app_id,
      entry_id: entry.entry_id,
      app_title: entry.title,
      device_name: entry.device_name,
      expires_at: lifeS === null ? null : secondsAgo(-lifeS),
      expires_in_s: lifeS,
      state,
      code: "",
      params: {},
      online_count: 0,
      guest_email:
        entry.guest_login === "guest_account" ? "guest@example.com" : "",
    };
  }

  private createShare(body: DemoBody): WebShareCreatedView {
    const entryId = textField(body, "entry_id");
    const entry = this.webShareEntries().find(
      (row) => row.entry_id === entryId,
    );
    if (entry === undefined) {
      throw new Error(`no entry ${entryId}`);
    }
    this.serial += 1;
    const id = `share_${this.serial}`;
    const days = typeof body.days === "number" ? body.days : null;
    const share = this.shareRow(
      id,
      textField(body, "name"),
      entry,
      days,
      "preparing",
    );
    this.shares.unshift(share);
    this.publish("clients", id);
    window.setTimeout(() => {
      share.state = "active";
      this.publish("clients", id);
    }, SHARE_PREPARE_MS);
    const site = textField(body, "site") || SHARE_SITE;
    return { link: `${site}/#demo-share-${this.serial}`, share };
  }

  private destroyShare(body: DemoBody): ClientListView {
    const at = this.shares.findIndex(
      (share) => share.id === textField(body, "share_id"),
    );
    if (at >= 0) {
      this.shares.splice(at, 1);
    }
    this.publish("clients", "");
    return this.clientList();
  }

  private createClientLink(body: DemoBody): unknown {
    const name = textField(body, "name");
    this.serial += 1;
    const id = `client_${this.serial}`;
    const link = `neutrino://enroll/demo-client-${this.serial}`;
    this.clients.push({
      id,
      name,
      hostname: "",
      platform_os: "",
      version: "",
      is_online: false,
      last_seen: null,
      is_disabled: false,
      permission: null,
      permission_devices: {},
      permission_entries: {},
      link_expires_in_s: LINK_LIFE_S,
    });
    this.clientLinks.set(link, id);
    this.publish("clients", id);
    window.setTimeout(() => this.finishJoin(id, "my-tablet"), JOIN_DELAY_MS);
    return {
      link,
      client_id: id,
      expires_at: secondsAgo(-LINK_LIFE_S),
      expires_in_s: LINK_LIFE_S,
    };
  }

  private finishJoin(clientId: string, hostname: string): void {
    const client = this.clientRow(clientId);
    if (client === null || client.link_expires_in_s === null) {
      return;
    }
    client.hostname = hostname;
    client.platform_os = "android";
    client.version = DEMO_HUB_VERSION;
    client.is_online = true;
    client.link_expires_in_s = null;
    this.publish("clients", clientId);
    this.notify(this.word("client_joined", { name: client.name }));
  }

  private setClientOff(body: DemoBody, isDisabled: boolean): ClientListView {
    const client = this.clientRow(textField(body, "client_id"));
    if (client !== null) {
      client.is_disabled = isDisabled;
    }
    this.publish("clients", "");
    return this.clientList();
  }

  private renameClient(body: DemoBody): ClientListView {
    const client = this.clientRow(textField(body, "client_id"));
    if (client !== null) {
      client.name = textField(body, "name");
    }
    this.publish("clients", "");
    return this.clientList();
  }

  private removeClient(body: DemoBody): ClientListView {
    const at = this.clients.findIndex(
      (client) => client.id === textField(body, "client_id"),
    );
    if (at >= 0) {
      this.clients.splice(at, 1);
    }
    this.publish("clients", "");
    return this.clientList();
  }

  private setClientPermission(body: DemoBody): ClientListView {
    const client = this.clientRow(textField(body, "client_id"));
    if (client !== null) {
      client.permission = Array.isArray(body.kinds)
        ? (body.kinds as string[])
        : null;
      client.permission_devices =
        (body.devices as Record<string, string[]> | null) ?? {};
      client.permission_entries =
        (body.entries as Record<string, boolean> | null) ?? {};
    }
    this.publish("clients", "");
    return this.clientList();
  }

  private setDefaultPermission(body: DemoBody): ClientListView {
    this.defaultPermission = Array.isArray(body.kinds)
      ? (body.kinds as string[])
      : [];
    this.defaultPermissionDevices =
      (body.devices as Record<string, string[]> | null) ?? {};
    this.defaultPermissionEntries =
      (body.entries as Record<string, boolean> | null) ?? {};
    this.publish("clients", "");
    return this.clientList();
  }

  private declareApp(request: DeclaredAppCreate): ServiceListView {
    this.serial += 1;
    const id = `declared_${this.serial}`;
    this.declaredApps.push({
      id,
      title: request.name,
      host: request.host,
      description: request.description,
      entries: request.entries.map((entry, at) => {
        const entryId = `${id}_${at}`;
        return {
          id: entryId,
          name: entry.type === "web" ? "web" : `port_${at}`,
          type: entry.type,
          payload:
            entry.type === "web"
              ? {
                  url: `${entry.scheme ?? "http"}://${request.host}:${entry.port ?? 80}${entry.path ?? "/"}`,
                }
              : entry.type === "file"
                ? {
                    host: request.host,
                    port: 445,
                    protocol: "smb",
                    share: entry.share ?? "",
                  }
                : {
                    host: request.host,
                    port: entry.port ?? 0,
                    protocol: entry.protocol ?? "tcp",
                  },
          is_healthy: true,
          local_port: entry.type === "file" ? 0 : localPort(entryId),
          detail_code: null,
          guest_login: entry.type === "web" ? "app" : "",
        };
      }),
    });
    this.publish("services", "");
    return this.serviceList();
  }

  private removeDeclaredApp(body: DemoBody): ServiceListView {
    const at = this.declaredApps.findIndex(
      (app) => app.id === textField(body, "app_id"),
    );
    if (at >= 0) {
      this.declaredApps.splice(at, 1);
    }
    this.publish("services", "");
    return this.serviceList();
  }

  private setSettings(body: DemoBody): SettingsView {
    this.settings = {
      ...this.settings,
      hub_name: textField(body, "hub_name") || this.settings.hub_name,
      language: textField(body, "language") || this.settings.language,
      theme: textField(body, "theme") || this.settings.theme,
    };
    this.publish("config", "web/settings.json");
    return this.settings;
  }

  private overlayChoice(): OverlayChoiceView {
    return {
      kinds: this.overlayKinds.map((kind) => ({
        ...kind,
        is_active: kind.is_active && (this.access.isActive(kind.key) ?? true),
      })),
      added: [...this.addedKinds],
      route_conflicts: [],
      ranges: this.access.ranges(),
    };
  }

  /** Adds a way in at the end of the list, switched off. */
  private addKind(key: string): OverlayChoiceView {
    const isKnown = this.overlayKinds.some((kind) => kind.key === key);
    if (isKnown && !this.addedKinds.includes(key)) {
      this.addedKinds.push(key);
      this.publish("config", "overlay");
    }
    return this.overlayChoice();
  }

  /** Takes a way in off the list, unless it runs. */
  private removeKind(key: string): OverlayChoiceView {
    const index = this.addedKinds.indexOf(key);
    if (index >= 0 && !this.isWayOn(key)) {
      this.addedKinds.splice(index, 1);
      this.publish("config", "overlay");
    }
    return this.overlayChoice();
  }

  private setOverlays(body: DemoBody): OverlayChoiceView {
    for (const kind of this.overlayKinds) {
      const change = body[kind.key] as { is_enabled?: boolean } | undefined;
      if (change?.is_enabled !== undefined) {
        kind.is_enabled = change.is_enabled;
        kind.is_active = change.is_enabled;
      }
    }
    this.publish("config", "overlay");
    return this.overlayChoice();
  }

  private event(type: string, key: string, data?: unknown): DemoHubEvent {
    return { type, key, at: new Date().toISOString(), data };
  }

  private publish(type: string, key: string): void {
    const frame = this.event(type, key);
    for (const send of this.eventSenders) {
      send(frame);
    }
    for (const listener of this.changeListeners) {
      listener();
    }
  }

  private tickStats(): void {
    const frame = this.stats.frame(
      0,
      this.appsInUse,
      this.onlineCount(),
      this.frameReadings(),
    );
    this.statFrames.push(frame);
    this.statFrames.shift();
    for (const send of this.statSenders) {
      send(frame);
    }
  }

  /** Sends a machine page that just opened its monitor's recent readings. */
  private sendMetricsBacklog(deviceId: string): void {
    const device = this.device(deviceId);
    const now = Date.now() / 1000;
    const sentAt = this.metricsSentAt.get(deviceId) ?? 0;
    if (!device.isOnline || now - sentAt < METRICS_BACKLOG_PAUSE_S) {
      return;
    }
    this.metricsSentAt.set(deviceId, now);
    for (let at = METRICS_BACKLOG; at > 0; at -= 1) {
      const frame = this.event(
        "metrics",
        deviceId,
        this.machineMetrics(device, at * 3),
      );
      for (const send of this.eventSenders) {
        send(frame);
      }
    }
  }

  private tickMetrics(): void {
    const nodesMoved = this.event("nodes", "");
    for (const send of this.eventSenders) {
      send(nodesMoved);
    }
    for (const device of this.devices) {
      if (!device.isOnline) {
        continue;
      }
      const frame = this.event(
        "metrics",
        device.id,
        this.machineMetrics(device),
      );
      for (const send of this.eventSenders) {
        send(frame);
      }
    }
  }
}
