---
title: "One-click deploy Copilot CLI"
description: "Neutrino Hub installs Copilot CLI in one click on Windows, macOS or Linux, points it at the hub's AI gateway with one switch, and opens it from your phone."
---

# Copilot CLI

Copilot CLI is the command-line AI coding tool from GitHub. Neutrino Hub installs it for the enabled accounts, and you run `copilot` in a terminal on that system to use it.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Copilot CLI is a plain program: it runs only while you run it, and has no start or stop. Its source is **Upstream**, which means the hub downloads it from the publisher, as [App kinds](/en/deploy/app_kinds) describes. Copilot CLI is closed source, and you use it under GitHub's terms, which are in the `LICENSE.md` of its package.

## Supported systems

| System                   | Architecture         | First Neutrino Hub version |
| ------------------------ | -------------------- | -------------------------- |
| Linux                    | amd64, arm64         | 0.7.0                      |
| Windows 10 1809 or later | amd64, arm64         | 0.7.0                      |
| macOS 13 or later        | Apple silicon, Intel | 0.7.0                      |

## Multiple accounts

Copilot CLI is installed for the system's default account, so the install needs no account choice. For another account, select **Configure**, check the account under **Enabled accounts**, and select **Apply Copilot CLI**; see [Add more accounts](/en/deploy/on_a_machine#add-more-accounts).

## Install

1. Open the panel in a browser and sign in. In the lower part of the left sidebar, select the system to install on.
1. In **Module configuration**, select **+ Add module**. In the dialog, select the **Copilot CLI** card. When the card is highlighted, select **Close**.

   ![The module list with the Add module button marked in red](/guide/en/deploy_copilot_cli_01_add_module.webp "Select + Add module")
   ![The Add module dialog with the Copilot CLI card marked in red](/guide/en/deploy_copilot_cli_02_catalog.webp "Select Copilot CLI")
   ![The Copilot CLI card highlighted, with the Close button marked in red](/guide/en/deploy_copilot_cli_03_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **Copilot CLI** row in the list on the left, and its tab opens on the right. Select **Install**, and the tab lists each step.

   ![The module list with the Copilot CLI row marked in red](/guide/en/deploy_copilot_cli_04_tab.webp "Select Copilot CLI")
   ![The Copilot CLI tab showing not installed, with the Install button marked in red](/guide/en/deploy_copilot_cli_05_install.webp "Select Install")
   ![The tab showing installing, with each step listed](/guide/en/deploy_copilot_cli_06_installing.webp "Installing")

1. When the installation finishes, the tab shows **ready**, and the install is complete. The agent has already put the module's copy first on the default account's PATH. As a plain program, Copilot CLI has only **Install**, **Uninstall** and **Configure** on its tab, without **Start** or **Stop**.

   ![The tab showing ready, with the Configure button marked in red](/guide/en/deploy_copilot_cli_07_installed.webp)

## Use

### Use the hub's AI gateway

To make Copilot CLI use the hub's AI gateway, turn on the account's **Copilot CLI** row before the first run. While the AI gateway serves no model, the switch is grey. Add a key or a subscription on the **AI** page first, as [AI gateway](/en/hub/ai_gateway) describes.

1. On the system's page, under **Available accounts**, select **Edit** on the account's row.

   ![Available accounts, with the Edit button of the account row marked in red](/guide/en/deploy_copilot_cli_08_account_edit.webp)

1. Under **AI tools use the hub's gateway**, on the **Coding agent** tab, turn on the switch of the **Copilot CLI** row.

   ![The Coding agent tab, with the switch of the Copilot CLI row marked in red](/guide/en/deploy_copilot_cli_09_tool_row.webp)

1. Optional: Pick a model under **Model** in the same row. With **Gateway default**, Copilot CLI uses the AI gateway's default model.

   ![The model picker of the Copilot CLI row open, with one model marked in red](/guide/en/deploy_copilot_cli_10_tool_model.webp)

1. Select **Save**.

   ![The bottom of the account form, with the Save button marked in red](/guide/en/deploy_copilot_cli_11_save.webp)

1. Go back to the **Copilot CLI** tab. The setting is in effect when the account row shows **Uses the hub's AI gateway**. With the switch off, the row shows **Uses its own settings**. The switch is outside the Copilot CLI tab, and a change to it takes effect without **Apply Copilot CLI**.

   ![The Copilot CLI tab, with the account row showing Uses the hub's AI gateway](/guide/en/deploy_copilot_cli_12_switched.webp)

With the switch on, the agent edits the account's `~/.copilot` folder. It adds the hub as the provider `neutrino` to `providers.json`, and the providers already there stay. If `settings.json` names no `model`, the agent writes `neutrino/<model>`, where `<model>` is the model picked in the row. If the file already names a model, the agent leaves it, and Copilot CLI starts on that model. Turning the switch off puts both files back as they were before.

### Run it in a terminal

Before you start, you need a terminal for this account on this system. You can open it on the system itself or from the client, as [Terminal](/en/deploy/terminal) describes.

1. Open a new terminal. A terminal opened before the install keeps its old PATH and cannot find the module's copy.
1. Run `copilot`. If the account's **Copilot CLI** switch is off, follow the prompts on the first run to sign in with your own GitHub account. GitHub sets the fees.

   ![A terminal running copilot, showing the first-run screen](/guide/zh/deploy_copilot_cli_13_terminal.webp)

SSH connections through Neutrino work the same way, such as `nclient ssh` and Remote-SSH in VS Code. A new SSH session puts the selected programs first on the PATH. Selecting or clearing an account leaves open SSH sessions connected, and those sessions keep their old PATH.

## Share

Copilot CLI has no web page, so [App share](/en/share/web_share) cannot generate a link for it.

## Risks and limits

Copilot CLI running in a terminal can do anything this account can do, including reading and writing every file of this account.

The module's copy has the automatic update of Copilot CLI turned off, and the hub manages the version. The hub reads the publisher's list of versions every day. **Automatic update** on the Copilot CLI tab is on by default. The hub then moves the system to each new version without a press on **Update**.

On Linux amd64, the unpacked program takes 247 MB. During the install, the agent runs the program one time, and it unpacks another 357 MB of files it runs from. Each system holds one copy of both, shared by every enabled account.

On Windows, Windows searches the system PATH before the user PATH. So if another copy of Copilot CLI is on the system PATH, this account runs that copy. To make this account use the module's copy, uninstall the other copy, or remove its folder from the system PATH.

## Settings

The following settings can stay at their defaults:

| Setting                           | Where                                                                        | What it does                                                                                                          |
| --------------------------------- | ---------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| **Enabled accounts**              | **Configure** on the Copilot CLI tab                                         | The selected accounts use the Copilot CLI the module installed                                                        |
| The **Copilot CLI** row and model | **AI tools use the hub's gateway** in the account form, **Coding agent** tab | Makes this account's Copilot CLI use the AI gateway's models; the account row on the Copilot CLI tab shows the result |
| **Automatic update**              | The version line on the Copilot CLI tab                                      | On by default: the hub installs each newest version. Picking a version with **Install another version…** turns it off |

![The version line of the Copilot CLI tab, with the Automatic update button marked in red](/guide/en/deploy_copilot_cli_14_auto_update.webp)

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

When you clear this account, the agent removes the program folder of Copilot CLI from `env.sh`, and on Windows, from the user PATH. [Claude Code](/en/deploy/claude_code), [Codex](/en/deploy/codex) and the other command-line programs use the same `env.sh` and the same line. When none of these modules has this account selected, the agent deletes the line and `env.sh`. The startup files of the account then return to their original state.

## Uninstall

On the **Copilot CLI** tab, select **Uninstall**, then confirm in the dialog. The dialog states that each account's settings in `~/.copilot` stay, and so does any Copilot CLI installed outside this module.

![The uninstall dialog of Copilot CLI, with the Uninstall button marked in red](/guide/en/deploy_copilot_cli_15_uninstall_dialog.webp)

The agent deletes the program the module installed and the files unpacked during the install. It deletes only the folders whose names clearly belong to Neutrino Hub. Shared folders such as `~/.local/share`, `~/.local` and `~/.config/fish` stay.
