import type {
  ModuleTaskStep,
  ModuleUninstallData,
  WebShareGuestLogin,
} from "../hub/frontend/src/api_types";

/**
 * The modules the demo offers, the built modules of the catalog in its order.
 */

/** The account every demo machine runs its modules as. */
export const DEMO_ACCOUNT = "xiaoming";

/** The catalog's activity filters, in their order. */
export const DEMO_MODULE_CATEGORIES = [
  "ai_agent",
  "ai_harness",
  "ai_assistant",
  "ai_chatbot",
  "ai_local_model",
  "ai_image_video",
  "ai_editor",
  "ai_paper",
  "ai_notes",
  "code_hosting",
  "system_access",
  "containers",
];

/** A component of a module of two or more. */
export interface DemoModuleComponent {
  id: string;
  /** The component's name by language. */
  title: Record<string, string>;
  capabilities: string[];
}

/** The page a module publishes. */
export interface DemoModuleWeb {
  /** The published app's title; `{account}` names the account. */
  title: string;
  /** The title in English where it differs. */
  englishTitle?: string;
  port: number;
  isPerAccount: boolean;
  isTokenRequired: boolean;
  guestLogin: WebShareGuestLogin;
  descriptionCode: string;
}

export interface DemoModuleSpec {
  name: string;
  /** The manifest's title. */
  title: string;
  category: string;
  method: string;
  /** The method on a system whose manifest entry names another, by
   * platform os. */
  methodByOs?: Record<string, string>;
  version: string;
  isCarried: boolean;
  /** The kind chip's word: `system_service`, `account_service`, or
   * `program` for a command line program, with no Start or Stop. */
  kind: string;
  /** The capability chip's words, in their order. */
  capabilities: string[];
  /** The module's components; empty for a module of one component. */
  components: DemoModuleComponent[];
  /** Whether the module is no longer supported. */
  isObsolete: boolean;
  requires: string[];
  installSteps: ModuleTaskStep[];
  uninstallData: ModuleUninstallData | null;
  web: DemoModuleWeb | null;
}

function step(
  name: string,
  params: Record<string, unknown> = {},
): ModuleTaskStep {
  return { name, params };
}

function uninstallKept(zh: string, en: string): ModuleUninstallData {
  return { is_deleted: false, text: { "zh-CN": zh, en } };
}

function uninstallDeleted(zh: string, en: string): ModuleUninstallData {
  return { is_deleted: true, text: { "zh-CN": zh, en } };
}

/** An editor's two components: its web service and its desktop app, the
 * latter named `desktopZh` in Chinese. */
function editorComponents(desktopZh: string): DemoModuleComponent[] {
  return [
    {
      id: "web",
      title: { en: "Web service", "zh-CN": "网页服务" },
      capabilities: ["network_app"],
    },
    {
      id: "desktop",
      title: { en: "Desktop app", "zh-CN": desktopZh },
      capabilities: ["desktop"],
    },
  ];
}

/** Every module, by manifest name, in the catalog's order. */
export const DEMO_MODULES: DemoModuleSpec[] = [
  {
    name: "terminal",
    title: "Terminal",
    category: "system_access",
    method: "agent",
    version: "",
    isCarried: true,
    kind: "account_service",
    capabilities: [],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [],
    uninstallData: null,
    web: null,
  },
  {
    name: "ssh_server",
    title: "SSH server",
    category: "system_access",
    method: "agent",
    version: "",
    isCarried: true,
    kind: "account_service",
    capabilities: [],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [],
    uninstallData: null,
    web: null,
  },
  {
    name: "remote_desktop",
    title: "Remote desktop",
    category: "system_access",
    method: "agent",
    version: "",
    isCarried: true,
    kind: "system_service",
    capabilities: [],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [],
    uninstallData: null,
    web: null,
  },
  {
    name: "samba",
    title: "File share",
    category: "system_access",
    method: "system",
    methodByOs: { windows: "builtin", darwin: "builtin" },
    version: "4.19.5",
    isCarried: false,
    kind: "system_service",
    capabilities: [],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [step("packages"), step("configure"), step("start")],
    uninstallData: uninstallKept(
      "共享的文件夹和里面的文件都原样保留。",
      "The shared folders and the files in them stay where they are.",
    ),
    web: null,
  },
  {
    name: "gitea",
    title: "Gitea",
    category: "code_hosting",
    method: "hub",
    version: "1.24.6",
    isCarried: false,
    kind: "system_service",
    capabilities: ["network_app"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "gitea" }),
      step("configure"),
      step("start"),
      step("admin"),
    ],
    uninstallData: uninstallKept(
      "仓库、Gitea 的账户和数据库都留在它的数据目录里。",
      "The repositories, Gitea's accounts and its database stay in its data directory.",
    ),
    web: {
      title: "Gitea",
      port: 3000,
      isPerAccount: false,
      isTokenRequired: false,
      guestLogin: "app",
      descriptionCode: "gitea_module",
    },
  },
  {
    name: "ollama",
    title: "Ollama",
    category: "ai_local_model",
    method: "hub",
    version: "0.40.16",
    isCarried: false,
    kind: "system_service",
    capabilities: ["network_app"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("packages"),
      step("artifact", { name: "ollama" }),
      step("verify"),
    ],
    uninstallData: uninstallDeleted(
      "拉取的模型都会删除，无法恢复。",
      "The pulled models are deleted and cannot be recovered.",
    ),
    web: null,
  },
  {
    name: "comfyui",
    title: "ComfyUI",
    category: "ai_image_video",
    method: "hub",
    version: "0.46.0",
    isCarried: false,
    kind: "system_service",
    capabilities: ["network_app"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "python" }),
      step("artifact", { name: "uv" }),
      step("artifact", { name: "source" }),
      step("artifact", { name: "mcp" }),
      step("verify"),
      step("account", { account: "neutrino_comfyui" }),
      step("artifact", { name: "venv" }),
    ],
    uninstallData: uninstallDeleted(
      "模型、输入、输出和自定义节点都会删除，无法恢复。",
      "The models, inputs, outputs and custom nodes are deleted and cannot be recovered.",
    ),
    web: {
      title: "ComfyUI",
      port: 8108,
      isPerAccount: false,
      isTokenRequired: true,
      guestLogin: "run_account",
      descriptionCode: "comfyui_module",
    },
  },
  {
    name: "vscode",
    title: "VS Code",
    category: "ai_editor",
    method: "hub",
    version: "1.105.1",
    isCarried: false,
    kind: "account_service",
    capabilities: ["network_app", "desktop"],
    components: editorComponents("VS Code 桌面版"),
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "vscode" }),
      step("configure"),
      step("start"),
      step("verify"),
    ],
    uninstallData: uninstallKept(
      "每个账户的设置和扩展都留在它的主目录里。",
      "Each account's settings and extensions stay in its home folder.",
    ),
    web: {
      title: "VS Code ({account})",
      port: 8101,
      isPerAccount: true,
      isTokenRequired: true,
      guestLogin: "run_account",
      descriptionCode: "vscode_module",
    },
  },
  {
    name: "vs_codium",
    title: "VSCodium",
    category: "ai_editor",
    method: "hub",
    version: "1.105.17075",
    isCarried: false,
    kind: "account_service",
    capabilities: ["network_app", "desktop"],
    components: editorComponents("桌面版"),
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "vscodium" }),
      step("desktop", { component: "desktop" }),
      step("configure"),
      step("start"),
      step("verify"),
    ],
    uninstallData: uninstallKept(
      "每个账户的设置和扩展都留在它的主目录里。",
      "Each account's settings and extensions stay in its home folder.",
    ),
    web: {
      title: "VSCodium ({account})",
      port: 8111,
      isPerAccount: true,
      isTokenRequired: true,
      guestLogin: "run_account",
      descriptionCode: "vs_codium_module",
    },
  },
  {
    name: "code_server",
    title: "code-server",
    category: "ai_editor",
    method: "hub",
    version: "4.104.3",
    isCarried: false,
    kind: "account_service",
    capabilities: ["network_app"],
    components: [],
    isObsolete: true,
    requires: [],
    installSteps: [
      step("artifact", { name: "code_server" }),
      step("configure"),
      step("start"),
      step("verify"),
    ],
    uninstallData: uninstallKept(
      "每个账户的 code-server 设置和扩展都留在它的主目录里。",
      "Each account's code-server settings and extensions stay in its home folder.",
    ),
    web: {
      title: "code-server ({account})",
      port: 8102,
      isPerAccount: true,
      isTokenRequired: true,
      guestLogin: "run_account",
      descriptionCode: "code_server_module",
    },
  },
  {
    name: "grok_build_desktop",
    title: "Grok Build Desktop",
    category: "ai_editor",
    method: "hub",
    version: "3.36.4",
    isCarried: false,
    kind: "program",
    capabilities: ["desktop"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "app" }),
      step("verify"),
      step("desktop", { component: "desktop" }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.cursor 里的设置和扩展都保留，项目也保留。",
      "Each account's settings and extensions in ~/.cursor and its projects stay.",
    ),
    web: null,
  },
  {
    name: "zcode",
    title: "ZCode",
    category: "ai_editor",
    method: "hub",
    version: "4.2.1",
    isCarried: false,
    kind: "program",
    capabilities: ["desktop"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "app" }),
      step("verify"),
      step("desktop", { component: "desktop" }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.zcode 里的设置和会话都保留。",
      "Each account's settings and sessions in ~/.zcode stay.",
    ),
    web: null,
  },
  {
    name: "openidea",
    title: "OpenIDEA",
    category: "ai_editor",
    method: "hub",
    version: "0.1.63",
    isCarried: false,
    kind: "account_service",
    capabilities: ["network_app", "desktop"],
    components: [
      {
        id: "web",
        title: { en: "Web service", "zh-CN": "网页服务" },
        capabilities: ["network_app"],
      },
      {
        id: "desktop",
        title: { en: "OpenIDEA desktop", "zh-CN": "OpenIDEA 桌面版" },
        capabilities: ["desktop"],
      },
    ],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "server" }),
      step("artifact", { name: "frontend" }),
      step("artifact", { name: "desktop" }),
      step("verify"),
      step("desktop", { component: "desktop" }),
      step("configure"),
      step("account", { account: DEMO_ACCOUNT }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.openidea 里的设置和项目数据都保留，项目本身也保留。",
      "Each account's settings and project data in ~/.openidea stay, and so do the projects themselves.",
    ),
    web: {
      title: "OpenIDEA ({account})",
      port: 8121,
      isPerAccount: true,
      isTokenRequired: true,
      guestLogin: "run_account",
      descriptionCode: "openidea_module",
    },
  },
  {
    name: "cloudcli",
    title: "CloudCLI",
    category: "ai_harness",
    method: "hub",
    version: "1.8.4",
    isCarried: false,
    kind: "account_service",
    capabilities: ["network_app"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "node" }),
      step("npm", { account: DEMO_ACCOUNT }),
      step("configure"),
      step("start"),
    ],
    uninstallData: uninstallKept(
      "每个账户的 CloudCLI 数据留在 ~/.cloudcli。",
      "Each account's CloudCLI data stays in ~/.cloudcli.",
    ),
    web: {
      title: "CloudCLI ({account})",
      port: 8104,
      isPerAccount: true,
      isTokenRequired: true,
      guestLogin: "run_account",
      descriptionCode: "cloudcli_module",
    },
  },
  {
    name: "codeg",
    title: "Codeg",
    category: "ai_harness",
    method: "hub",
    version: "0.49.0",
    isCarried: false,
    kind: "account_service",
    capabilities: ["network_app"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "node" }),
      step("artifact", { name: "server" }),
      step("configure"),
      step("start"),
    ],
    uninstallData: uninstallKept(
      "每个账户的 Codeg 数据留在 ~/.codeg。",
      "Each account's Codeg data stays in ~/.codeg.",
    ),
    web: {
      title: "Codeg ({account})",
      port: 8103,
      isPerAccount: true,
      isTokenRequired: true,
      guestLogin: "run_account",
      descriptionCode: "codeg_module",
    },
  },
  {
    name: "dsh",
    title: "DeepSeek Harness",
    category: "ai_agent",
    method: "hub",
    version: "0.3.0-rc.4",
    isCarried: false,
    kind: "account_service",
    capabilities: ["network_app"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "node" }),
      step("verify"),
      step("configure"),
      step("npm", { account: DEMO_ACCOUNT }),
      step("account", { account: DEMO_ACCOUNT }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.dsh 里的设置和会话都保留，~/.local/share/neutrino/agent/dsh 里的 DeepSeek Harness 文件也保留。",
      "Each account's settings and sessions in ~/.dsh stay, and so do its DeepSeek Harness files in ~/.local/share/neutrino/agent/dsh.",
    ),
    web: {
      title: "DeepSeek Harness ({account})",
      port: 8109,
      isPerAccount: true,
      isTokenRequired: true,
      guestLogin: "run_account",
      descriptionCode: "dsh_module",
    },
  },
  {
    name: "opencode",
    title: "OpenCode",
    category: "ai_agent",
    method: "hub",
    version: "2.4.2",
    isCarried: false,
    kind: "program",
    capabilities: ["cli"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "opencode" }),
      step("verify"),
      step("configure"),
      step("account", { account: DEMO_ACCOUNT }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.config/opencode 里的设置都保留，在本模块之外安装的 OpenCode 也保留。",
      "Each account's settings in ~/.config/opencode stay, and so does a copy of OpenCode installed outside this module.",
    ),
    web: null,
  },
  {
    name: "grok_build",
    title: "Grok Build",
    category: "ai_agent",
    method: "hub",
    version: "1.0.106",
    isCarried: false,
    kind: "program",
    capabilities: ["cli"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "node" }),
      step("verify"),
      step("configure"),
      step("npm", { account: DEMO_ACCOUNT }),
      step("account", { account: DEMO_ACCOUNT }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.grok 里的设置和会话都保留，~/.local/share/neutrino/agent/grok_build 里它的 Grok Build 也保留。",
      "Each account's settings and sessions in ~/.grok stay, and so does its copy of Grok Build in ~/.local/share/neutrino/agent/grok_build.",
    ),
    web: null,
  },
  {
    name: "minimax_code",
    title: "MiniMax Code",
    category: "ai_agent",
    method: "hub",
    version: "0.8.5",
    isCarried: false,
    kind: "program",
    capabilities: ["cli"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "node" }),
      step("verify"),
      step("configure"),
      step("npm", { account: DEMO_ACCOUNT }),
      step("account", { account: DEMO_ACCOUNT }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.minimax 里的设置和会话都保留，~/.local/share/neutrino/agent/minimax_code 里它的 MiniMax Code 也保留。",
      "Each account's settings and sessions in ~/.minimax stay, and so does its copy of MiniMax Code in ~/.local/share/neutrino/agent/minimax_code.",
    ),
    web: null,
  },
  {
    name: "codebuddy_code",
    title: "CodeBuddy Code",
    category: "ai_agent",
    method: "hub",
    version: "2.190.0",
    isCarried: false,
    kind: "account_service",
    capabilities: ["cli", "network_app"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "node" }),
      step("verify"),
      step("configure"),
      step("npm", { account: DEMO_ACCOUNT }),
      step("account", { account: DEMO_ACCOUNT }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.codebuddy 里的设置和会话都保留，~/.local/share/neutrino/agent/codebuddy_code 里它的 CodeBuddy Code 也保留。",
      "Each account's settings and sessions in ~/.codebuddy stay, and so does its copy of CodeBuddy Code in ~/.local/share/neutrino/agent/codebuddy_code.",
    ),
    web: {
      title: "CodeBuddy Code ({account})",
      port: 8110,
      isPerAccount: true,
      isTokenRequired: true,
      guestLogin: "run_account",
      descriptionCode: "codebuddy_code_module",
    },
  },
  {
    name: "qoder_cli",
    title: "Qoder CLI",
    category: "ai_agent",
    method: "hub",
    version: "1.1.108",
    isCarried: false,
    kind: "program",
    capabilities: ["cli"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "node" }),
      step("verify"),
      step("configure"),
      step("npm", { account: DEMO_ACCOUNT }),
      step("account", { account: DEMO_ACCOUNT }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.qoder 里的设置和会话都保留，~/.local/share/neutrino/agent/qoder_cli 里它的 Qoder CLI 也保留。",
      "Each account's settings and sessions in ~/.qoder stay, and so does its copy of Qoder CLI in ~/.local/share/neutrino/agent/qoder_cli.",
    ),
    web: null,
  },
  {
    name: "copilot_cli",
    title: "Copilot CLI",
    category: "ai_agent",
    method: "hub",
    version: "1.0.123",
    isCarried: false,
    kind: "program",
    capabilities: ["cli"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "copilot" }),
      step("verify"),
      step("configure"),
      step("account", { account: DEMO_ACCOUNT }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.copilot 里的设置都保留，在本模块之外安装的 Copilot CLI 也保留。",
      "Each account's settings in ~/.copilot stay, and so does a copy of Copilot CLI installed outside this module.",
    ),
    web: null,
  },
  {
    name: "gemini_cli",
    title: "Gemini CLI",
    category: "ai_agent",
    method: "hub",
    version: "0.73.0",
    isCarried: false,
    kind: "program",
    capabilities: ["cli"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "node" }),
      step("artifact", { name: "gemini" }),
      step("verify"),
      step("configure"),
      step("account", { account: DEMO_ACCOUNT }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.gemini 里的设置都保留，在本模块之外安装的 Gemini CLI 也保留。",
      "Each account's settings in ~/.gemini stay, and so does a copy of Gemini CLI installed outside this module.",
    ),
    web: null,
  },
  {
    name: "pi",
    title: "pi",
    category: "ai_agent",
    method: "hub",
    version: "1.8.0",
    isCarried: false,
    kind: "program",
    capabilities: ["cli"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "pi" }),
      step("verify"),
      step("configure"),
      step("account", { account: DEMO_ACCOUNT }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.pi 里的设置都保留，在本模块之外安装的 pi 也保留。",
      "Each account's settings in ~/.pi stay, and so does a copy of pi installed outside this module.",
    ),
    web: null,
  },
  {
    name: "agy",
    title: "Antigravity CLI",
    category: "ai_agent",
    method: "hub",
    version: "1.5.27",
    isCarried: false,
    kind: "program",
    capabilities: ["cli"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "agy" }),
      step("verify"),
      step("configure"),
      step("account", { account: DEMO_ACCOUNT }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.gemini/antigravity-cli 里的设置都保留，在本模块之外安装的 Antigravity CLI 也保留。",
      "Each account's settings in ~/.gemini/antigravity-cli stay, and so does a copy of Antigravity CLI installed outside this module.",
    ),
    web: null,
  },
  {
    name: "kimi_code",
    title: "Kimi Code",
    category: "ai_agent",
    method: "hub",
    version: "2.9.1",
    isCarried: false,
    kind: "account_service",
    capabilities: ["cli", "network_app"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "kimi" }),
      step("verify"),
      step("configure"),
      step("account", { account: DEMO_ACCOUNT }),
    ],
    uninstallData: uninstallKept(
      "每个账户在 ~/.kimi-code 里的设置和会话都保留，在本模块之外安装的 Kimi Code 也保留。",
      "Each account's settings and sessions in ~/.kimi-code stay, and so does a copy of Kimi Code installed outside this module.",
    ),
    web: {
      title: "Kimi Code ({account})",
      port: 8110,
      isPerAccount: true,
      isTokenRequired: true,
      guestLogin: "run_account",
      descriptionCode: "kimi_code_module",
    },
  },
  {
    name: "siyuan",
    title: "SiYuan",
    category: "ai_notes",
    method: "hub",
    version: "3.3.5",
    isCarried: false,
    kind: "account_service",
    capabilities: ["network_app"],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [
      step("artifact", { name: "siyuan" }),
      step("configure"),
      step("start"),
    ],
    uninstallData: uninstallKept(
      "每个账户的笔记留在 ~/SiYuan。",
      "Each account's notes stay in ~/SiYuan.",
    ),
    web: {
      title: "思源笔记 ({account})",
      englishTitle: "SiYuan ({account})",
      port: 6806,
      isPerAccount: true,
      isTokenRequired: true,
      guestLogin: "run_account",
      descriptionCode: "siyuan_module",
    },
  },
  {
    name: "podman",
    title: "Containers",
    category: "containers",
    method: "system",
    methodByOs: { windows: "hub", darwin: "hub" },
    version: "5.6.2",
    isCarried: false,
    kind: "system_service",
    capabilities: [],
    components: [],
    isObsolete: false,
    requires: [],
    installSteps: [step("packages"), step("configure"), step("start")],
    uninstallData: uninstallKept(
      "声明的容器的卷都保留。",
      "The declared containers' volumes stay.",
    ),
    web: null,
  },
  {
    name: "hermes_webui",
    title: "Hermes WebUI",
    category: "ai_assistant",
    method: "container",
    version: "0.4.1",
    isCarried: false,
    kind: "system_service",
    capabilities: ["network_app"],
    components: [],
    isObsolete: false,
    requires: ["podman"],
    installSteps: [
      step("wait_module", { module: "podman" }),
      step("pull", { image: "webui" }),
      step("pull", { image: "agent" }),
      step("render"),
      step("start"),
      step("wait_app"),
    ],
    uninstallData: uninstallDeleted(
      "对话、设置和工作区里的文件都会删除，无法恢复。",
      "The conversations, settings and workspace files are deleted and cannot be recovered.",
    ),
    web: {
      title: "Hermes WebUI",
      port: 8105,
      isPerAccount: false,
      isTokenRequired: true,
      guestLogin: "guest_account",
      descriptionCode: "hermes_webui_module",
    },
  },
  {
    name: "ayakaleaf",
    title: "Ayakaleaf",
    category: "ai_paper",
    method: "container",
    version: "2.1.0",
    isCarried: false,
    kind: "system_service",
    capabilities: ["network_app"],
    components: [],
    isObsolete: false,
    requires: ["podman"],
    installSteps: [
      step("wait_module", { module: "podman" }),
      step("pull", { image: "app" }),
      step("pull", { image: "mongo" }),
      step("pull", { image: "redis" }),
      step("render"),
      step("replica_set"),
      step("guests"),
      step("start"),
      step("wait_app"),
    ],
    uninstallData: uninstallDeleted(
      "论文和项目都会删除，无法恢复。",
      "The papers and projects are deleted and cannot be recovered.",
    ),
    web: {
      title: "Ayakaleaf",
      port: 8106,
      isPerAccount: false,
      isTokenRequired: true,
      guestLogin: "guest_account",
      descriptionCode: "ayakaleaf_module",
    },
  },
  {
    name: "astrbot",
    title: "AstrBot",
    category: "ai_chatbot",
    method: "container",
    version: "4.29.4",
    isCarried: false,
    kind: "system_service",
    capabilities: ["network_app"],
    components: [],
    isObsolete: false,
    requires: ["podman"],
    installSteps: [
      step("wait_module", { module: "podman" }),
      step("pull", { image: "astrbot" }),
      step("verify"),
      step("settings"),
      step("render"),
      step("start"),
      step("first_start"),
    ],
    uninstallData: uninstallDeleted(
      "机器人、对话、插件和设置都会删除，无法恢复。",
      "The bots, conversations, plugins and settings are deleted and cannot be recovered.",
    ),
    web: {
      title: "AstrBot",
      port: 8107,
      isPerAccount: false,
      isTokenRequired: true,
      guestLogin: "run_account",
      descriptionCode: "astrbot_module",
    },
  },
];

/** The module of a name, or null for one the demo does not offer. */
export function demoModule(name: string): DemoModuleSpec | null {
  return DEMO_MODULES.find((spec) => spec.name === name) ?? null;
}

/** A module's published title in a language: Chinese in Chinese, English in any other. */
export function moduleWebTitle(web: DemoModuleWeb, language: string): string {
  return language === "zh-CN" ? web.title : (web.englishTitle ?? web.title);
}
