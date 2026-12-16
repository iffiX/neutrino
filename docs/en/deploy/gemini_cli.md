---
title: "One-click deploy Gemini CLI"
description: "Neutrino Hub installs Gemini CLI in one click on Windows, macOS or Linux, connects it to the hub's AI gateway, and lets you keep coding from your phone."
---

# Gemini CLI

Gemini CLI is the open source command-line AI coding tool from Google. Neutrino Hub installs it for the enabled accounts, and you run `gemini` in a terminal on that system to use it.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Gemini CLI is a plain program: it runs only while you run it, and has no start or stop. Its source is **Upstream**, which means the hub downloads it from the publisher, as [App kinds](/en/deploy/app_kinds) describes. Gemini CLI is released under the Apache-2.0 license.

## Supported systems

| System                   | Architecture         | First Neutrino Hub version |
| ------------------------ | -------------------- | -------------------------- |
| Linux                    | amd64, arm64         | 0.7.0                      |
| Windows 10 1809 or later | amd64, arm64         | 0.7.0                      |
| macOS 13.5 or later      | Apple silicon, Intel | 0.7.0                      |

## Multiple accounts

Gemini CLI is installed for the system's default account, so the install needs no account choice. For another account, select **Configure**, check the account under **Enabled accounts**, and select **Apply Gemini CLI**; see [Add more accounts](/en/deploy/on_a_machine#add-more-accounts).

## Install

1. Open the panel in a browser and sign in. In the lower part of the left sidebar, select the system to install on.
1. In **Module configuration**, select **+ Add module**. In the dialog, select the **Gemini CLI** card. When the card is highlighted, select **Close**.

   ![The module list with the Add module button marked in red](/guide/en/deploy_gemini_cli_01_add_module.webp "Select + Add module")
   ![The Add module dialog with the Gemini CLI card marked in red](/guide/en/deploy_gemini_cli_02_catalog.webp "Select Gemini CLI")
   ![The Gemini CLI card highlighted, with the Close button marked in red](/guide/en/deploy_gemini_cli_03_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **Gemini CLI** row in the list on the left, and its tab opens on the right. Select **Install**, and the tab lists each step, **Install Node.js** and **Install Gemini CLI** among them.

   ![The module list with the Gemini CLI row marked in red](/guide/en/deploy_gemini_cli_04_tab.webp "Select Gemini CLI")
   ![The Gemini CLI tab showing not installed, with the Install button marked in red](/guide/en/deploy_gemini_cli_05_install.webp "Select Install")
   ![The tab showing installing, with each step listed](/guide/en/deploy_gemini_cli_06_installing.webp "Installing")

1. When the installation finishes, the tab shows **ready**, and the install is complete. The agent has already put the module's copy first on the default account's PATH. As a plain program, Gemini CLI has only **Install**, **Uninstall** and **Configure** on its tab, without **Start** or **Stop**.

   ![The tab showing ready, with the Configure button marked in red](/guide/en/deploy_gemini_cli_07_installed.webp)

## Use

### Use the hub's AI gateway

To make Gemini CLI use the hub's AI gateway, turn on the account's **Gemini CLI** row before the first run. While the AI gateway serves no model, the switch is grey. Add a key or a subscription on the **AI** page first, as [AI gateway](/en/hub/ai_gateway) describes.

1. On the system's page, under **Available accounts**, select **Edit** on the account's row.

   ![Available accounts, with the Edit button of the account row marked in red](/guide/en/deploy_gemini_cli_08_account_edit.webp)

1. Under **AI tools use the hub's gateway**, on the **Coding agent** tab, turn on the switch of the **Gemini CLI** row.

   ![The Coding agent tab, with the switch of the Gemini CLI row marked in red](/guide/en/deploy_gemini_cli_09_tool_row.webp)

1. Optional: Pick a model under **Model** in the same row. With **Gateway default**, Gemini CLI uses the AI gateway's default model.

   ![The model picker of the Gemini CLI row open, with one model marked in red](/guide/en/deploy_gemini_cli_10_tool_model.webp)

1. Select **Save**.

   ![The bottom of the account form, with the Save button marked in red](/guide/en/deploy_gemini_cli_11_save.webp)

1. Go back to the **Gemini CLI** tab. The setting is in effect when the account row shows **Uses the hub's AI gateway**. With the switch off, the row shows **Uses its own settings**. The switch is outside the Gemini CLI tab, and a change to it takes effect without **Apply Gemini CLI**.

   ![The Gemini CLI tab, with the account row showing Uses the hub's AI gateway](/guide/en/deploy_gemini_cli_12_switched.webp)

With the switch on, the agent edits `.env` and `settings.json` in the account's `~/.gemini` folder, and makes the hub the current provider of Gemini CLI. Turning the switch off puts both files back byte for byte as they were before. The agent then writes the two settings that turn the automatic update off again, as [Risks and limits](#risks-and-limits) describes.

### Run it in a terminal

Before you start, you need a terminal for this account on this system. You can open it on the system itself or from the client, as [Terminal](/en/deploy/terminal) describes.

1. Open a new terminal. A terminal opened before the install keeps its old PATH and cannot find the module's copy.
1. Run `gemini`. If the account's **Gemini CLI** switch is off, follow the prompts on the first run to choose how to sign in. Google sets the fees.

   ![A terminal running gemini, showing the first-run screen](/guide/zh/deploy_gemini_cli_13_terminal.webp)

SSH connections through Neutrino work the same way, such as `nclient ssh` and Remote-SSH in VS Code. A new SSH session puts the selected programs first on the PATH. Selecting or clearing an account leaves open SSH sessions connected, and those sessions keep their old PATH.

## Share

Gemini CLI has no web page, so [App share](/en/share/web_share) cannot generate a link for it.

## Risks and limits

Gemini CLI running in a terminal can do anything this account can do, including reading and writing every file of this account.

The hub manages the version. The hub reads the publisher's list of versions every day. **Automatic update** on the Gemini CLI tab is on by default. The hub then moves the system to each new version without a press on **Update**.

As each enabled account, the agent writes these two settings into the account's `~/.gemini/settings.json` to turn off the automatic update of Gemini CLI. The other settings in the file stay as they were.

```json
{
  "general": {
    "enableAutoUpdate": false,
    "enableAutoUpdateNotification": false
  }
}
```

If the file is not a JSON object or holds a comment, the agent leaves it unchanged and names the file in its log. The automatic update of Gemini CLI then stays on, and it installs a second copy of Gemini CLI with npm in the global location.

The module brings its own Node.js 24.22.3 and leaves any Node.js on the system alone. The unpacked program takes 96 MB, and Node.js about 190 MB. Each system holds one copy of both, shared by every enabled account.

On Windows, Windows searches the system PATH before the user PATH. So if another copy of Gemini CLI is on the system PATH, this account runs that copy. To make this account use the module's copy, uninstall the other copy, or remove its folder from the system PATH.

## Settings

The following settings can stay at their defaults:

| Setting                          | Where                                                                        | What it does                                                                                                          |
| -------------------------------- | ---------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| **Enabled accounts**             | **Configure** on the Gemini CLI tab                                          | The selected accounts use the Gemini CLI the module installed                                                         |
| The **Gemini CLI** row and model | **AI tools use the hub's gateway** in the account form, **Coding agent** tab | Makes this account's Gemini CLI use the AI gateway's models; the account row on the Gemini CLI tab shows the result   |
| **Automatic update**             | The version line on the Gemini CLI tab                                       | On by default: the hub installs each newest version. Picking a version with **Install another version…** turns it off |

![The version line of the Gemini CLI tab, with the Automatic update button marked in red](/guide/en/deploy_gemini_cli_14_auto_update.webp)

After an account is enabled, the agent makes its shell find the module's copy first, with these changes on each system:

| System  | What the agent sets up                                                                                                                                                             |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Linux   | Writes `~/.local/share/neutrino/agent/env.sh` and adds a line that loads it at the end of this account's startup file. The file puts the module's program folder first on the PATH |
| macOS   | The same as Linux, with the file at `~/Library/Application Support/Neutrino/agent/env.sh`                                                                                          |
| Windows | Puts the module's program folder first on the user PATH of this account                                                                                                            |

The startup file that gets the line depends on the login shell of this account:

| Login shell  | Startup file                                                                                               |
| ------------ | ---------------------------------------------------------------------------------------------------------- |
| bash         | `~/.bashrc`, plus a login file: `~/.bash_profile`; without it, `~/.bash_login`; without that, `~/.profile` |
| zsh          | `~/.zshrc`                                                                                                 |
| fish         | `~/.config/fish/config.fish`, where the line loads `env.fish` next to `env.sh`                             |
| Other shells | `~/.profile`                                                                                               |

When you clear this account, the agent removes the program folder of Gemini CLI from `env.sh`, and on Windows, from the user PATH. [Claude Code](/en/deploy/claude_code), [Codex](/en/deploy/codex) and the other command-line programs use the same `env.sh` and the same line. When none of these modules has this account selected, the agent deletes the line and `env.sh`. The startup files of the account then return to their original state.

## Uninstall

On the **Gemini CLI** tab, select **Uninstall**, then confirm in the dialog. The dialog states that each account's settings in `~/.gemini` stay, and so does any Gemini CLI installed outside this module.

![The uninstall dialog of Gemini CLI, with the Uninstall button marked in red](/guide/en/deploy_gemini_cli_15_uninstall_dialog.webp)

The agent deletes the program the module installed and its own Node.js. It deletes only the folders whose names clearly belong to Neutrino Hub. Shared folders such as `~/.local/share`, `~/.local` and `~/.config/fish` stay.
