---
title: "One-click deploy Grok Build"
description: "Neutrino Hub installs xAI's Grok Build in one click on Windows, macOS or Linux, one copy per account, with models from the hub's AI gateway."
---

# Grok Build

Grok Build is the command-line AI coding tool from xAI. Neutrino Hub installs a copy of it with npm for each enabled account, and you run `grok` in a terminal on that system to use it.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Grok Build is a plain program: it runs only while you run it, and has no start or stop. Its source is **Upstream**, as [App kinds](/en/deploy/app_kinds) describes. The agent first installs the Node.js that the hub provides. It then runs npm as each account, which installs Grok Build into that account's own folder. Grok Build is released under the Apache-2.0 license. xAI's desktop editor is a separate module; see [Grok Build Desktop](/en/deploy/grok_build_desktop).

## Supported systems

| System                   | Architecture         | First Neutrino Hub version |
| ------------------------ | -------------------- | -------------------------- |
| Linux                    | amd64, arm64         | 0.7.0                      |
| Windows 10 1809 or later | amd64, arm64         | 0.7.0                      |
| macOS 13.5 or later      | Apple silicon, Intel | 0.7.0                      |

## Multiple accounts

Grok Build is installed for the system's default account, so the install needs no account choice. For another account, select **Configure**, check the account under **Enabled accounts**, and select **Apply Grok Build**; see [Add more accounts](/en/deploy/on_a_machine#add-more-accounts). npm installs a separate copy for each checked account, about 511 MB of disk each on Linux.

## Install

1. Open the panel in a browser and sign in. In the lower part of the left sidebar, select the system to install on.
1. In **Module configuration**, select **+ Add module**. In the dialog, select the **Grok Build** card, listed under **AI agents**. When the card is highlighted, select **Close**.

   ![The module list with the Add module button marked in red](/guide/en/deploy_grok_build_01_add_module.webp "Select + Add module")
   ![The Add module dialog with the Grok Build card marked in red](/guide/en/deploy_grok_build_02_catalog.webp "Select Grok Build")
   ![The Grok Build card highlighted, with the Close button marked in red](/guide/en/deploy_grok_build_03_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **Grok Build** row in the list on the left, and its tab opens on the right. Select **Install**, and the tab lists each step. The step **Run npm for lab** installs Grok Build for the default account, lab.

   ![The module list with the Grok Build row marked in red](/guide/en/deploy_grok_build_04_tab.webp "Select Grok Build")
   ![The Grok Build tab showing not installed, with the Install button marked in red](/guide/en/deploy_grok_build_05_install.webp "Select Install")
   ![The tab showing installing, with each step listed](/guide/en/deploy_grok_build_06_installing.webp "Installing")

1. When the installation finishes, the tab shows **ready**. The whole install takes about 46 seconds on Linux amd64. On Windows 11, with Microsoft Defender on and two other modules installing at the same time, it takes about 3 minutes. The agent has already put `grok` first on the default account's PATH. The tab has only **Install**, **Uninstall** and **Configure**, without **Start** or **Stop**.

   ![The tab showing ready, with the Configure button marked in red](/guide/en/deploy_grok_build_07_installed.webp)

If the npm step fails, the tab shows why, for example an address that cannot be reached or a system out of memory. After you fix the cause, select **Install** again to retry. For anything else, see [Troubleshooting](/en/reference/troubleshooting).

## Use

Before you start, you need a terminal for this account on this system. You can open it on the system itself or from the client, as [Terminal](/en/deploy/terminal) describes.

1. Open a new terminal. A terminal opened before the install keeps its old PATH and cannot find `grok`.
1. Run `grok`. Grok Build opens its interface in the terminal. If you turned on this account's Grok Build switch with the following steps, **Neutrino Hub** appears under the input box. **Signed in with API key** appears in the lower right. You can then type a request. While the switch is off, follow the prompts on the screen to set it up, and the provider you choose sets the fees.

   ![A terminal running grok, showing the first-run screen](/guide/zh/deploy_grok_build_12_terminal.webp)

SSH connections through Neutrino work the same way, such as `nclient ssh` and Remote-SSH in VS Code. A new SSH session puts the selected programs first on the PATH, and an SSH session that is already open keeps its old PATH.

To make Grok Build use the hub's AI gateway, turn on this account's Grok Build row:

1. On the system page, under **Available accounts**, select **Edit** on this account's row.

   ![The system page with Edit marked on an account row](/guide/en/hub_ai_gateway_19_account_edit.webp)

1. Under **AI tools use the hub's gateway**, on the **Coding agent** tab, turn on the switch of the **Grok Build** row. With the switch on, the row shows a **Model** box, where you can pick another model the gateway serves.

   ![The Coding agent tab of the account form, with the switch of the Grok Build row marked in red](/guide/en/deploy_grok_build_13_gateway_row.webp)

1. Select **Save**. The setting is in effect when this account's row on the Grok Build tab shows **Uses the hub's AI gateway**.

   ![The Grok Build tab, with the account row showing Uses the hub's AI gateway](/guide/en/deploy_grok_build_14_gateway_on.webp)

With the switch on, the agent runs cc-switch to edit `~/.grok/config.toml` and make the hub the current provider of this account's Grok Build. When you turn the switch off, Grok Build returns to its earlier provider, and the file returns to what it was before. The tab then shows **Uses its own settings**. A change to the switch takes effect without **Apply Grok Build**. While the gateway serves no model, the switch stays off.

## Share

This module installs only the command-line program, and the panel has no Grok Build web page, so [App share](/en/share/web_share) cannot generate a link for it.

## Risks and limits

Grok Build running in a terminal can do anything this account can do, including reading and writing every file of this account.

The hub manages the version, as [Change the version](/en/deploy/on_a_machine#change-the-version) describes. The module's copy has the automatic updater of Grok Build turned off. **Automatic update** on the tab is on by default: the hub reads the versions on npm every day and moves to the newest one. The version list holds the versions xAI releases, without its alpha builds. Choosing a version in **Install another version…** turns **Automatic update** off.

Grok Build keeps its settings and sessions in this account's `~/.grok`. A `grok` you install yourself reads the same folder, so both copies share those settings and sessions.

Grok Build reaches the hub's AI gateway through the agent on this system. While the agent is stopped or disconnected from the hub, the gateway's models are out of reach.

On Windows, Windows searches the system PATH before the user PATH. So if another copy of Grok Build is on the system PATH, this account runs that copy. To make this account use the module's copy, uninstall the other copy, or remove its folder from the system PATH.

## Settings

The following settings can stay at their defaults:

| Setting                               | Where                                                  | What it does                                                                                                                     |
| ------------------------------------- | ------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------- |
| **Enabled accounts**                  | **Configure** on the Grok Build tab                    | Each selected account gets its own copy of Grok Build                                                                            |
| **Automatic update**                  | The version line on the Grok Build tab                 | While it is on, the hub moves Grok Build to the newest version                                                                   |
| **Grok Build** under **Coding agent** | **AI tools use the hub's gateway** in the account form | Makes this account's Grok Build use the [AI gateway](/en/hub/ai_gateway); the account row on the Grok Build tab shows the result |

After an account is enabled, the agent makes its shell find `grok` first, with these changes on each system:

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

When you clear this account, the agent removes the program folder of Grok Build from `env.sh`, and on Windows, from the user PATH. [Claude Code](/en/deploy/claude_code) and the other command-line program modules use the same `env.sh` and the same line. When none of these modules has this account selected, the agent deletes the line and `env.sh`. The account's startup files then return to their original state.

## Uninstall

On the **Grok Build** tab, select **Uninstall**, then confirm in the dialog. The dialog states that each account's settings and sessions in `~/.grok` stay, and so does its copy of Grok Build in `~/.local/share/neutrino/agent/grok_build/`. That is the path on Linux, and the following table gives the path on each system.

![The uninstall dialog of Grok Build, with the Uninstall button marked in red](/guide/en/deploy_grok_build_15_uninstall_dialog.webp)

Each account's Grok Build folder is at the following path, about 511 MB on Linux. If you no longer need it, delete the folder yourself.

| System  | Folder                                                    |
| ------- | --------------------------------------------------------- |
| Linux   | `~/.local/share/neutrino/agent/grok_build`                |
| macOS   | `~/Library/Application Support/Neutrino/agent/grok_build` |
| Windows | `%LOCALAPPDATA%\Neutrino\agent\grok_build`                |

The agent deletes only the folders whose names clearly belong to Neutrino Hub. Shared folders such as `~/.local/share`, `~/.local` and `~/.config/fish` stay.
