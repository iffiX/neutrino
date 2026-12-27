/**
 * The modules of the account layer, as the machine page draws their tabs:
 * the hub's description table as the panel reads it, keyed by module name.
 *
 * One `instances_panel.tsx` draws each tab's **Enabled accounts**. What
 * differs between them is here: the apply bar's words, the account's own
 * field a row shows beside its name, and whether the module is a command
 * line program.
 */

/** The account's field a module's row shows beside the account's name. */
export type AccountField = "shell_path" | "share_path";

export interface ModuleDescriptor {
  /** The module's manifest name. */
  name: string;
  /** The apply bar's label and hint. */
  apply: string;
  applyHint: string;
  /** The account's field each row shows; none for most modules. */
  field: AccountField | null;
  /** The panel's title and the line under it. **Enabled accounts** and no
   * line where a module names neither. */
  title?: string;
  titleHint?: string;
  /** Whether the module runs no program until a person opens one. */
  isWithoutProgram?: boolean;
  /** Whether the module is a command line program: each row shows the copy
   * its account uses, and its AI tools state where the hub sends one. */
  isProgram?: boolean;
}

export const MODULE_DESCRIPTORS: Record<string, ModuleDescriptor> = {
  samba: {
    name: "samba",
    apply: "ui.samba.apply",
    applyHint: "ui.samba.apply_hint",
    field: "share_path",
    title: "ui.samba.home_shares",
    titleHint: "ui.samba.home_shares_hint",
  },
  terminal: {
    name: "terminal",
    apply: "ui.terminal_module.apply",
    applyHint: "ui.terminal_module.apply_hint",
    field: "shell_path",
    isWithoutProgram: true,
  },
  ssh_server: {
    name: "ssh_server",
    apply: "ui.ssh_server.apply",
    applyHint: "ui.ssh_server.apply_hint",
    field: null,
  },
  vscode: {
    name: "vscode",
    apply: "ui.vscode.apply",
    applyHint: "ui.vscode.apply_hint",
    field: null,
  },
  vs_codium: {
    name: "vs_codium",
    apply: "ui.vs_codium.apply",
    applyHint: "ui.vs_codium.apply_hint",
    field: null,
  },
  code_server: {
    name: "code_server",
    apply: "ui.code_server.apply",
    applyHint: "ui.code_server.apply_hint",
    field: null,
  },
  cloudcli: {
    name: "cloudcli",
    apply: "ui.cloudcli.apply",
    applyHint: "ui.cloudcli.apply_hint",
    field: null,
  },
  codeg: {
    name: "codeg",
    apply: "ui.codeg.apply",
    applyHint: "ui.codeg.apply_hint",
    field: null,
  },
  dsh: {
    name: "dsh",
    apply: "ui.dsh.apply",
    applyHint: "ui.dsh.apply_hint",
    field: null,
  },
  codebuddy_code: {
    name: "codebuddy_code",
    apply: "ui.codebuddy_code.apply",
    applyHint: "ui.codebuddy_code.apply_hint",
    field: null,
  },
  kimi_code: {
    name: "kimi_code",
    apply: "ui.kimi_code.apply",
    applyHint: "ui.kimi_code.apply_hint",
    field: null,
  },
  openidea: {
    name: "openidea",
    apply: "ui.openidea.apply",
    applyHint: "ui.openidea.apply_hint",
    field: null,
  },
  claude_code: {
    name: "claude_code",
    apply: "ui.claude_code.apply",
    applyHint: "ui.program.apply_hint",
    field: null,
    isProgram: true,
  },
  codex: {
    name: "codex",
    apply: "ui.codex.apply",
    applyHint: "ui.program.apply_hint",
    field: null,
    isProgram: true,
  },
  opencode: {
    name: "opencode",
    apply: "ui.opencode.apply",
    applyHint: "ui.program.apply_hint",
    field: null,
    isProgram: true,
  },
  grok_build: {
    name: "grok_build",
    apply: "ui.grok_build.apply",
    applyHint: "ui.program.apply_hint",
    field: null,
    isProgram: true,
  },
  minimax_code: {
    name: "minimax_code",
    apply: "ui.minimax_code.apply",
    applyHint: "ui.program.apply_hint",
    field: null,
    isProgram: true,
  },
  qoder_cli: {
    name: "qoder_cli",
    apply: "ui.qoder_cli.apply",
    applyHint: "ui.program.apply_hint",
    field: null,
    isProgram: true,
  },
  copilot_cli: {
    name: "copilot_cli",
    apply: "ui.copilot_cli.apply",
    applyHint: "ui.program.apply_hint",
    field: null,
    isProgram: true,
  },
  gemini_cli: {
    name: "gemini_cli",
    apply: "ui.gemini_cli.apply",
    applyHint: "ui.program.apply_hint",
    field: null,
    isProgram: true,
  },
  pi: {
    name: "pi",
    apply: "ui.pi.apply",
    applyHint: "ui.program.apply_hint",
    field: null,
    isProgram: true,
  },
  agy: {
    name: "agy",
    apply: "ui.agy.apply",
    applyHint: "ui.program.apply_hint",
    field: null,
    isProgram: true,
  },
  siyuan: {
    name: "siyuan",
    apply: "ui.siyuan.apply",
    applyHint: "ui.siyuan.apply_hint",
    field: null,
  },
};
