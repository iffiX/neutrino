---
title: "One-click deploy Qoder CLI"
description: "Neutrino Hub installs the international edition of Qoder CLI in one click on Windows, macOS or Linux, and connects it to the hub's AI gateway."
---

# Qoder CLI

Qoder CLI is the command-line coding agent from Qoder, and this module installs its international edition. Neutrino Hub installs a copy of Qoder CLI with npm for each enabled account, and you run `qodercli` in a terminal on that system to use it.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Qoder CLI is a plain program: it runs only while you run it, and has no start or stop. Its source is **Upstream**, as [App kinds](/en/deploy/app_kinds) describes.

The version follows the publisher. The hub reads the list of versions on npm every day, and beta versions stay off the list. **Automatic update** on the tab is on by default, so the hub installs each new version. The hub tested 1.1.108, and every newer version is marked **untested**. To turn the automatic update off, select **Automatic update**. Choosing a version with **Install another version…** also turns it off.

## Supported systems

| System              | Architecture         | First Neutrino Hub version |
| ------------------- | -------------------- | -------------------------- |
| Linux               | amd64, arm64         | 0.7.0                      |
| Windows             | amd64, arm64         | 0.7.0                      |
| macOS 13.5 or later | Apple silicon, Intel | 0.7.0                      |

## Multiple accounts

Qoder CLI is installed for the system's default account, so the install needs no account choice. For another account, select **Configure**, check the account under **Enabled accounts**, and select **Apply Qoder CLI**; see [Add more accounts](/en/deploy/on_a_machine#add-more-accounts). Each account gets its own copy of Qoder CLI and its own **Qoder CLI** row, turned on separately.

## Install

For Qoder CLI to use the hub's models, first add an API key or a subscription on the hub's AI page, as [AI gateway](/en/hub/ai_gateway) describes. Then turn on the **Qoder CLI** row of this account. Without the hub's gateway, skip the first procedure.

### Connect to the AI gateway

Qoder CLI uses the hub's models only on two conditions: you are signed in to a Qoder account in Qoder CLI, and that account's plan allows custom models (BYOK). Qoder sets this requirement, and Neutrino Hub cannot change it. While the gateway serves no model, the row's switch cannot be turned on.

1. Open the panel in a browser and sign in. In the lower part of the left sidebar, select the system to install on. Under **Available accounts**, select **Edit** on the row of the account to use; the pictures show the account lab.

   ![Available accounts on the system page, with the Edit button of the lab row marked in red](/guide/en/deploy_qoder_cli_01_account_edit.webp)

1. The account form holds the **AI tools use the hub's gateway** block. If the block shows tabs, select **Coding agent**. **Qoder CLI** is the last row of the list, so scroll down to it and turn on its switch. A model picker appears beside the switch. Its first choice, **Gateway default**, uses the hub's default model, and you can choose a specific model instead.

   ![The Coding agent list with the switch of the Qoder CLI row marked in red](/guide/en/deploy_qoder_cli_02_coding_agent_row.webp "Turn on the Qoder CLI row")
   ![The model picker of the Qoder CLI row open, with a model marked in red](/guide/en/deploy_qoder_cli_03_model.webp "Choose a model")

1. Select **Save** at the form's bottom right. The setting is in effect when the account's row shows **Uses the hub's AI gateway**.

   ![The lab row showing Uses the hub's AI gateway](/guide/en/deploy_qoder_cli_04_saved.webp)

### Deploy the module

1. On the same system page, in **Module configuration**, select **+ Add module**. In the dialog, select the **Qoder CLI** card in the **AI agents** category. When the card is highlighted, select **Close**.

   ![The module list with the Add module button marked in red](/guide/en/deploy_qoder_cli_10_add_module.webp "Select + Add module")
   ![The Add module dialog with the Qoder CLI card marked in red](/guide/en/deploy_qoder_cli_11_catalog.webp "Select Qoder CLI")
   ![The Qoder CLI card highlighted, with the Close button marked in red](/guide/en/deploy_qoder_cli_12_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **Qoder CLI** row in the list on the left, and its tab opens on the right. Select **Install**. The tab lists each step: its own Node.js, an npm install of Qoder CLI for each enabled account, then the account setup.

   ![The module list with the Qoder CLI row marked in red](/guide/en/deploy_qoder_cli_13_tab.webp "Select Qoder CLI")
   ![The Qoder CLI tab showing not installed, with the Install button marked in red](/guide/en/deploy_qoder_cli_14_install.webp "Select Install")
   ![The tab showing installing, with each step listed](/guide/en/deploy_qoder_cli_15_installing.webp "Installing")

1. The install is complete when the tab shows **ready**. It takes about 28 seconds on Linux, and up to about 5 minutes on Windows with Microsoft Defender on. The agent has already put the module's `qodercli` first on the default account's PATH. As a plain program, Qoder CLI has no **Start** or **Stop** on its tab.

   ![The tab showing ready, with the Configure button marked in red](/guide/en/deploy_qoder_cli_16_ready.webp)

If the npm step fails, the tab shows why, for example an address that cannot be reached. When the network is back, select **Install** again to retry. For anything else, see [Troubleshooting](/en/reference/troubleshooting).

## Use

Before you start, you need a terminal for this account on this system. You can open it on the system itself or from the client, as [Terminal](/en/deploy/terminal) describes.

1. Open a new terminal. A terminal opened before the install keeps its old PATH and cannot find the module's copy.
1. Run `qodercli`. On the first run, Qoder CLI shows **Not Login Please Auth** and asks you to sign in to a Qoder account. Choose **Sign in to continue** and follow the prompts. After the sign-in, Qoder CLI starts on the model chosen in the account's **Qoder CLI** row. This holds while the row is on and the plan allows custom models.

   ![A terminal running qodercli, showing Not Login Please Auth and Sign in to continue](/guide/zh/deploy_qoder_cli_20_terminal.webp)

Type what you want done and press Enter. The agent runs as this account and reads and writes this account's files.

SSH connections through Neutrino work the same way, such as `nclient ssh` and Remote-SSH in VS Code. A new SSH session puts the selected programs first on the PATH. Selecting or clearing an account leaves open SSH sessions connected, and those sessions keep their old PATH.

## Share

Qoder CLI has no web page, so [App share](/en/share/web_share) cannot generate a link for it. To let a visitor use it in a browser, share [code-server](/en/deploy/code_server), which holds a terminal of this account.

## Risks and limits

Qoder CLI running in a terminal can do anything this account can do, including reading and writing every file of this account.

Qoder CLI works only after you sign in to a Qoder account. The hub's models also need a plan that allows custom models (BYOK). On another plan, turning on the **Qoder CLI** row gives no access to the hub's models.

The module manages the international edition of Qoder CLI, whose settings and sessions are in the account's `~/.qoder`. The mainland edition of Qoder signs in to another service and is outside this module.

The module turns off the automatic update of Qoder CLI, and the hub manages the version. Acting as the account, the agent sets `general.enableAutoUpdate` to `false` in `~/.qoder/settings.json` and leaves the rest of the file as it was. If you change it to `true`, the module's next task sets it back to `false`.

On Windows, Windows searches the system PATH before the user PATH. So if another copy of Qoder CLI is on the system PATH, this account runs that copy. To make this account use the module's copy, uninstall the other copy, or remove its folder from the system PATH.

Each account's install takes about 171 MB of disk.

## Settings

Apart from enabling accounts and the **Qoder CLI** row, these settings can stay at their defaults.

| Setting               | Where                                                        | What it does                                                                                                                                                                                       |
| --------------------- | ------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Enabled accounts**  | **Configure** on the Qoder CLI tab                           | Each checked account gets its own copy from npm, and `qodercli` comes first on its PATH                                                                                                            |
| The **Qoder CLI** row | **AI tools use the hub's gateway** in the account form       | While on, the hub adds its provider to the account's `~/.qoder/settings.json`. Turned off, the file returns to what it held before the switch, and the agent sets `general.enableAutoUpdate` again |
| **Automatic update**  | After **Install another version…** on the tab's version line | On by default; the hub installs each new version the publisher lists                                                                                                                               |

The way the agent puts `qodercli` first on the PATH is in the Settings section of [Claude Code](/en/deploy/claude_code#settings).

## Uninstall

On the **Qoder CLI** tab, select **Uninstall**, then confirm in the dialog. The dialog states that each account's settings and sessions in `~/.qoder` stay, and so does its copy of Qoder CLI in `~/.local/share/neutrino/agent/qoder_cli/`.

![The Qoder CLI tab with the Uninstall button marked in red](/guide/en/deploy_qoder_cli_30_uninstall.webp "Select Uninstall")
![The uninstall dialog of Qoder CLI, with the Uninstall button marked in red](/guide/en/deploy_qoder_cli_31_uninstall_dialog.webp "Confirm")

The uninstall takes `qodercli` off the PATH of each enabled account. It leaves `~/.qoder/settings.json` as it is, with `general.enableAutoUpdate: false` in it. It also leaves the **Qoder CLI** row in the account form as it is; if you no longer need the hub's gateway, turn the row off.
