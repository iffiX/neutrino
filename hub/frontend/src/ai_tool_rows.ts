import type { AiToolChoice, AiToolConfigs } from "./api_types";

/**
 * The rows of an account's AI tools, as the hub keeps them: the coding agent
 * tools in cc-switch's order, the other apps, each row's icon and its
 * choices.
 */

/** The Coding agent tab, in cc-switch's order. */
export const CODING_AGENT_TOOLS = [
  "claude",
  "claude_desktop",
  "codex",
  "gemini",
  "grokbuild",
  "opencode",
  "openclaw",
  "hermes",
  "pi",
  "mcode",
  "kimi",
  "dsh",
  "agy",
  "omp",
  "copilot",
  "workbuddy",
  "codebuddy",
  "zcode",
  "qoder",
];

/** SiYuan, an app of any account that has it. */
export const ACCOUNT_APP = "siyuan";

/** The rows a module of the hub's own follows, not cc-switch. */
const MODULE_ROWS = ["dsh", "siyuan", "hermes_webui", "ayakaleaf", "astrbot"];

/** The tools cc-switch switches, the ones an account's result covers. */
export const SWITCHED_TOOLS = CODING_AGENT_TOOLS.filter(
  (tool) => !MODULE_ROWS.includes(tool),
);

/** Each row's icon file, `images/icons/modules/<icon>.svg`. */
export const TOOL_ICONS: Record<string, string> = {
  claude: "claude_code",
  claude_desktop: "claude_desktop",
  codex: "codex",
  gemini: "gemini_cli",
  grokbuild: "grok_build",
  opencode: "opencode",
  openclaw: "openclaw",
  hermes: "hermes_webui",
  pi: "pi",
  mcode: "minimax_code",
  kimi: "kimi_code",
  dsh: "dsh",
  agy: "agy",
  omp: "oh_my_pi",
  copilot: "copilot_cli",
  workbuddy: "workbuddy",
  codebuddy: "codebuddy_code",
  zcode: "zcode",
  qoder: "qoder_cli",
  siyuan: "siyuan",
  hermes_webui: "hermes_webui",
  ayakaleaf: "ayakaleaf",
  astrbot: "astrbot",
};

export const CLAUDE_SLOTS: AiToolChoice[] = [
  "default",
  "opus",
  "sonnet",
  "haiku",
];
export const MODEL_KEY: AiToolChoice = "model";
export const EFFORT_KEY: AiToolChoice = "model_reasoning_effort";
export const REASONING_EFFORTS = ["minimal", "low", "medium", "high"];

/** The rows with no choice of their own. */
const PLAIN_ROWS = ["dsh", "siyuan", "hermes_webui", "astrbot"];

/** A row's choices, in the order its pickers stand. */
export function choicesOf(tool: string): AiToolChoice[] {
  if (tool === "claude") {
    return CLAUDE_SLOTS;
  }
  if (tool === "codex") {
    return [MODEL_KEY, EFFORT_KEY];
  }
  return PLAIN_ROWS.includes(tool) ? [] : [MODEL_KEY];
}

/** Whether a row of the configs is on. */
export function isRowOn(configs: AiToolConfigs, tool: string): boolean {
  return configs[tool]?.is_enabled === true;
}

/** Whether any tool cc-switch switches is on, so the account has a result. */
export function hasSwitchedToolOn(configs: AiToolConfigs): boolean {
  return SWITCHED_TOOLS.some((tool) => isRowOn(configs, tool));
}
