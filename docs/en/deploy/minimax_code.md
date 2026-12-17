---
title: "One-click deploy MiniMax Code"
description: "Neutrino Hub installs MiniMax Code in one click on Windows, macOS or Linux, one copy per account, and points it at the hub's AI gateway with one switch."
---

# MiniMax Code

MiniMax Code is an open source AI coding tool for the command line, published by MiniMax, and its command is `mcode`. Neutrino Hub installs a copy of it with npm for each enabled account, and you run `mcode` in a terminal on that system to use it.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

MiniMax Code is a plain program: it runs only while you run it, and has no start or stop. Its source is **Upstream**, as [App kinds](/en/deploy/app_kinds) describes. The agent first installs the Node.js that the hub provides. It then runs npm as each account, which installs MiniMax Code into that account's own folder. MiniMax Code is released under the MIT license.

## Supported systems

| System                   | Architecture         | First Neutrino Hub version |
| ------------------------ | -------------------- | -------------------------- |
| Linux                    | amd64, arm64         | 0.7.0                      |
| Windows 10 1809 or later | amd64, arm64         | 0.7.0                      |
| macOS 13.5 or later      | Apple silicon, Intel | 0.7.0                      |

## Multiple accounts

MiniMax Code is installed for the system's default account, so the install needs no account choice. For another account, select **Configure**, check the account under **Enabled accounts**, and select **Apply MiniMax Code**; see [Add more accounts](/en/deploy/on_a_machine#add-more-accounts). npm installs a separate copy for each checked account, about 430 MB of disk each on Linux.

## Install

1. Open the panel in a browser and sign in. In the lower part of the left sidebar, select the system to install on.
1. In **Module configuration**, select **+ Add module**. In the dialog, select the **MiniMax Code** card, listed under **AI agents**. When the card is highlighted, select **Close**.

   ![The module list with the Add module button marked in red](/guide/en/deploy_minimax_code_01_add_module.webp "Select + Add module")
   ![The Add module dialog with the MiniMax Code card marked in red](/guide/en/deploy_minimax_code_02_catalog.webp "Select MiniMax Code")
   ![The MiniMax Code card highlighted, with the Close button marked in red](/guide/en/deploy_minimax_code_03_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **MiniMax Code** row in the list on the left, and its tab opens on the right. Select **Install**, and the tab lists each step. The step **Run npm for lab** installs MiniMax Code for the default account, lab.

   ![The module list with the MiniMax Code row marked in red](/guide/en/deploy_minimax_code_04_tab.webp "Select MiniMax Code")
   ![The MiniMax Code tab showing not installed, with the Install button marked in red](/guide/en/deploy_minimax_code_05_install.webp "Select Install")
   ![The tab showing installing, with each step listed](/guide/en/deploy_minimax_code_06_installing.webp "Installing")

1. When the installation finishes, the tab shows **ready**. The whole install takes about 40 seconds on Linux amd64. On Windows 11, with Microsoft Defender on and two other modules installing at the same time, it takes about 5 minutes. The agent has already put `mcode` first on the default account's PATH. The tab has only **Install**, **Uninstall** and **Configure**, without **Start** or **Stop**.

   ![The tab showing ready, with the Configure button marked in red](/guide/en/deploy_minimax_code_07_installed.webp)

Besides MiniMax Code itself, the npm step downloads a prebuilt better-sqlite3 file that MiniMax Code uses, from GitHub first and from npmmirror when GitHub fails. If the step fails, the tab shows why, for example an address that cannot be reached or a system out of memory. After you fix the cause, select **Install** again to retry. For anything else, see [Troubleshooting](/en/reference/troubleshooting).

## Use

Before you start, you need a terminal for this account on this system. You can open it on the system itself or from the client, as [Terminal](/en/deploy/terminal) describes.

1. Open a new terminal. A terminal opened before the install keeps its old PATH and cannot find `mcode`.
1. Run `mcode`. MiniMax Code opens its interface in the terminal. While the **MiniMax Code** row is on, it opens on **Ready** and uses the hub's model, named on the bottom line. While the row is off, follow the prompts on the first run to set it up. The provider you choose sets the fees.

   ![A terminal running mcode, showing Ready and the hub's model](/guide/zh/deploy_minimax_code_12_terminal.webp)

SSH connections through Neutrino work the same way, such as `nclient ssh` and Remote-SSH in VS Code. A new SSH session puts the selected programs first on the PATH, and an SSH session that is already open keeps its old PATH.

To make MiniMax Code use the hub's AI gateway, turn on this account's MiniMax Code row:

1. On the system page, under **Available accounts**, select **Edit** on this account's row.

   ![The system page with Edit marked on an account row](/guide/en/hub_ai_gateway_19_account_edit.webp)

1. Under **AI tools use the hub's gateway**, on the **Coding agent** tab, turn on the switch of the **MiniMax Code** row. With the switch on, the row shows a **Model** box, where you can pick another model the gateway serves.

   ![The Coding agent tab of the account form, with the switch of the MiniMax Code row marked in red](/guide/en/deploy_minimax_code_13_gateway_row.webp)

1. Select **Save**. The setting is in effect when this account's row on the MiniMax Code tab shows **Uses the hub's AI gateway**.

   ![The MiniMax Code tab, with the account row showing Uses the hub's AI gateway](/guide/en/deploy_minimax_code_14_gateway_on.webp)

With the switch on, the agent runs cc-switch to add the hub's provider, `neutrino`, to `~/.minimax/config.yaml`. The providers and settings already in the file stay. When you turn the switch off, the file returns to what it was before, and the tab shows **Uses its own settings**. A change to the switch takes effect without **Apply MiniMax Code**. While the gateway serves no model, the switch stays off.

## Share

This module installs only the command-line program, and the panel has no MiniMax Code web page, so [App share](/en/share/web_share) cannot generate a link for it.

## Risks and limits

MiniMax Code running in a terminal can do anything this account can do, including reading and writing every file of this account.

The hub manages the version, as [Change the version](/en/deploy/on_a_machine#change-the-version) describes. **Automatic update** on the tab is on by default: the hub reads the versions on npm every day and moves to the newest one. Choosing a version in **Install another version…** turns **Automatic update** off.

MiniMax Code has no automatic update of its own, and updates only when you run `mcode update`. That command replaces this account's copy. The next apply of the module installs the hub's version again.

MiniMax Code keeps its settings and sessions in this account's `~/.minimax`.

MiniMax Code reaches the hub's AI gateway through the agent on this system. While the agent is stopped or disconnected from the hub, the gateway's models are out of reach.

On Windows, Windows searches the system PATH before the user PATH. So if another copy of MiniMax Code is on the system PATH, this account runs that copy. To make this account use the module's copy, uninstall the other copy, or remove its folder from the system PATH.

## Settings

The following settings can stay at their defaults:

| Setting                                 | Where                                                  | What it does                                                                                                                         |
| --------------------------------------- | ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ |
| **Enabled accounts**                    | **Configure** on the MiniMax Code tab                  | Each selected account gets its own copy of MiniMax Code                                                                              |
| **Automatic update**                    | The version line on the MiniMax Code tab               | While it is on, the hub moves MiniMax Code to the newest version                                                                     |
| **MiniMax Code** under **Coding agent** | **AI tools use the hub's gateway** in the account form | Makes this account's MiniMax Code use the [AI gateway](/en/hub/ai_gateway); the account row on the MiniMax Code tab shows the result |

After an account is enabled, the agent makes its shell find `mcode` first, with these changes on each system:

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

When you clear this account, the agent removes the program folder of MiniMax Code from `env.sh`, and on Windows, from the user PATH. [Claude Code](/en/deploy/claude_code) and the other command-line program modules use the same `env.sh` and the same line. When none of these modules has this account selected, the agent deletes the line and `env.sh`. The account's startup files then return to their original state.

## Uninstall

On the **MiniMax Code** tab, select **Uninstall**, then confirm in the dialog. The dialog states that each account's settings and sessions in `~/.minimax` stay, and so does its copy of MiniMax Code in `~/.local/share/neutrino/agent/minimax_code/`. That is the path on Linux, and the following table gives the path on each system.

![The uninstall dialog of MiniMax Code, with the Uninstall button marked in red](/guide/en/deploy_minimax_code_15_uninstall_dialog.webp)

Each account's MiniMax Code folder is at the following path, about 430 MB on Linux. If you no longer need it, delete the folder yourself.

| System  | Folder                                                      |
| ------- | ----------------------------------------------------------- |
| Linux   | `~/.local/share/neutrino/agent/minimax_code`                |
| macOS   | `~/Library/Application Support/Neutrino/agent/minimax_code` |
| Windows | `%LOCALAPPDATA%\Neutrino\agent\minimax_code`                |

The agent deletes only the folders whose names clearly belong to Neutrino Hub. Shared folders such as `~/.local/share`, `~/.local` and `~/.config/fish` stay.
