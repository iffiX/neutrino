---
title: "One-click deploy pi"
description: "Neutrino Hub installs pi in one click on Windows, macOS or Linux, one copy for every account on the system, with models from the hub's AI gateway."
---

# pi

pi is a minimal open source AI coding tool for the command line, published by Earendil. Neutrino Hub installs one copy of pi on the system for all enabled accounts, and you run `pi` in a terminal to open it.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

pi is a plain program: it runs only while you run it, and has no start or stop. Its source is **Upstream**, as [App kinds](/en/deploy/app_kinds) describes. The hub downloads the archive from pi's release page on GitHub. The program in the archive includes its own runtime, so it runs without Node.js. pi is released under the MIT license.

## Supported systems

| System                   | Architecture         | First Neutrino Hub version |
| ------------------------ | -------------------- | -------------------------- |
| Linux                    | amd64, arm64         | 0.7.0                      |
| Windows 10 1809 or later | amd64, arm64         | 0.7.0                      |
| macOS 13 or later        | Apple silicon, Intel | 0.7.0                      |

## Multiple accounts

pi is installed for the system's default account, so the install needs no account choice. For another account, select **Configure**, check the account under **Enabled accounts**, and select **Apply pi**; see [Add more accounts](/en/deploy/on_a_machine#add-more-accounts). All checked accounts share the one copy of pi, so another account takes no extra disk.

## Install

1. Open the panel in a browser and sign in. In the lower part of the left sidebar, select the system to install on.
1. In **Module configuration**, select **+ Add module**. In the dialog, select the **pi** card, listed under **AI agents**. When the card is highlighted, select **Close**.

   ![The module list with the Add module button marked in red](/guide/en/deploy_pi_01_add_module.webp "Select + Add module")
   ![The Add module dialog with the pi card marked in red](/guide/en/deploy_pi_02_catalog.webp "Select pi")
   ![The pi card highlighted, with the Close button marked in red](/guide/en/deploy_pi_03_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **pi** row in the list on the left, and its tab opens on the right. Select **Install**, and the tab lists each step.

   ![The module list with the pi row marked in red](/guide/en/deploy_pi_04_tab.webp "Select pi")
   ![The pi tab showing not installed, with the Install button marked in red](/guide/en/deploy_pi_05_install.webp "Select Install")
   ![The tab showing installing, with each step listed](/guide/en/deploy_pi_06_installing.webp "Installing")

1. When the installation finishes, the tab shows **ready**, and the install is complete. On Linux amd64 the archive is about 56 MiB and takes about 126 MB of disk unpacked. The agent has already put `pi` first on the default account's PATH. The tab has only **Install**, **Uninstall** and **Configure**, without **Start** or **Stop**.

   ![The tab showing ready, with the Configure button marked in red](/guide/en/deploy_pi_07_installed.webp)

If the download fails, the tab shows why. GitHub is the only source of pi's archive, with no mirror, so the hub must be able to reach GitHub. After you fix the cause, select **Install** again to retry. For anything else, see [Troubleshooting](/en/reference/troubleshooting).

## Use

Before you start, you need a terminal for this account on this system. You can open it on the system itself or from the client, as [Terminal](/en/deploy/terminal) describes.

1. Open a new terminal. A terminal opened before the install keeps its old PATH and cannot find `pi`.
1. Run `pi`. pi opens its interface in the terminal, with the current model in the lower right. If this account's pi switch is on, as the following steps describe, pi starts on a model of the hub's gateway, such as `deepseek-flash`. While the switch is off, add a provider and its key in pi itself, and the provider you choose sets the fees.

   ![A terminal running pi, showing the first-run screen](/guide/zh/deploy_pi_12_terminal.webp)

SSH connections through Neutrino work the same way, such as `nclient ssh` and Remote-SSH in VS Code. A new SSH session puts the selected programs first on the PATH, and an SSH session that is already open keeps its old PATH.

To make pi use the hub's AI gateway, turn on this account's pi row:

1. On the system page, under **Available accounts**, select **Edit** on this account's row.

   ![The system page with Edit marked on an account row](/guide/en/hub_ai_gateway_19_account_edit.webp)

1. Under **AI tools use the hub's gateway**, on the **Coding agent** tab, turn on the switch of the **pi** row. With the switch on, the row shows a **Model** box, where you can pick another model the gateway serves.

   ![The Coding agent tab of the account form, with the switch of the pi row marked in red](/guide/en/deploy_pi_13_gateway_row.webp)

1. Select **Save**. The setting is in effect when this account's row on the pi tab shows **Uses the hub's AI gateway**.

   ![The pi tab, with the account row showing Uses the hub's AI gateway](/guide/en/deploy_pi_14_gateway_on.webp)

With the switch on, the agent runs cc-switch to add the hub's provider, `neutrino`, to pi's model file, `~/.pi/agent/models.json`. The providers already in the file stay, and pi starts on the hub's model. When you turn the switch off, the file returns to what it was before, and the tab shows **Uses its own settings**. A change to the switch takes effect without **Apply pi**. While the gateway serves no model, the switch stays off.

## Share

This module installs only the command-line program, and the panel has no pi web page, so [App share](/en/share/web_share) cannot generate a link for it.

## Risks and limits

pi running in a terminal can do anything this account can do, including reading and writing every file of this account.

The hub manages the version, as [Change the version](/en/deploy/on_a_machine#change-the-version) describes. The module's copy of pi checks for no new version at start, and pi replaces only copies it installed itself. **Automatic update** on the tab is on by default: the hub reads pi's versions on GitHub every day and moves to the newest one. Choosing a version in **Install another version…** turns **Automatic update** off.

When an enabled account runs `pi`, its shell finds the module's copy first. A pi you installed yourself stays on the system, later on the PATH. Both copies read this account's settings in `~/.pi/agent`.

pi reaches the hub's AI gateway through the agent on this system. While the agent is stopped or disconnected from the hub, the gateway's models are out of reach.

On Windows, Windows searches the system PATH before the user PATH. So if another copy of pi is on the system PATH, this account runs that copy. To make this account use the module's copy, uninstall the other copy, or remove its folder from the system PATH.

## Settings

The following settings can stay at their defaults:

| Setting                       | Where                                                  | What it does                                                                                                     |
| ----------------------------- | ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------- |
| **Enabled accounts**          | **Configure** on the pi tab                            | The selected accounts use the pi the module installed                                                            |
| **Automatic update**          | The version line on the pi tab                         | While it is on, the hub moves pi to the newest version                                                           |
| **pi** under **Coding agent** | **AI tools use the hub's gateway** in the account form | Makes this account's pi use the [AI gateway](/en/hub/ai_gateway); the account row on the pi tab shows the result |

After an account is enabled, the agent makes its shell find `pi` first, with these changes on each system:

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

When you clear this account, the agent removes the program folder of pi from `env.sh`, and on Windows, from the user PATH. [Claude Code](/en/deploy/claude_code) and the other command-line program modules use the same `env.sh` and the same line. When none of these modules has this account selected, the agent deletes the line and `env.sh`. The account's startup files then return to their original state.

## Uninstall

On the **pi** tab, select **Uninstall**, then confirm in the dialog. The dialog states that each account's settings in `~/.pi` stay, and so does any pi installed outside this module.

![The uninstall dialog of pi, with the Uninstall button marked in red](/guide/en/deploy_pi_15_uninstall_dialog.webp)

The uninstall deletes the module's copy of pi. The agent deletes only the folders whose names clearly belong to Neutrino Hub. Shared folders such as `~/.local/share`, `~/.local` and `~/.config/fish` stay.
