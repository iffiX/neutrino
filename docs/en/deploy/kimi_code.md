---
title: "One-click deploy Kimi Code"
description: "Neutrino Hub deploys Kimi Code in one click on Windows, macOS or Linux: one page per account, opened from any phone or laptop, on the hub's AI gateway."
---

# Kimi Code

Kimi Code is the open source coding agent from Moonshot AI: you give it tasks in a browser or a terminal, and it reads and writes code and runs commands on the system. Neutrino Hub runs a Kimi Code page for each enabled account, which you open from a client, and puts `kimi` in that account's terminal.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Its source is **Upstream** and its kind is **Account service**, as [App kinds](/en/deploy/app_kinds) describes. Kimi Code is released under the MIT license.

The version follows the publisher. The hub reads the publisher's list of versions every day. **Automatic update** on the tab is on by default, so the hub installs each new version. The hub tested 2.9.1, and every newer version is marked **untested**. To turn the automatic update off, select **Automatic update**. Choosing a version with **Install another version…** also turns it off.

## Supported systems

| System  | Architecture         | First Neutrino Hub version |
| ------- | -------------------- | -------------------------- |
| Linux   | amd64, arm64         | 0.7.0                      |
| Windows | amd64, arm64         | 0.7.0                      |
| macOS   | Apple silicon, Intel | 0.7.0                      |

## Multiple accounts

Kimi Code runs as the system's default account, so the install asks for no account. For another account, select **Configure**, check the account under **Enabled accounts**, then select **Apply Kimi Code**, as [Add more accounts](/en/deploy/on_a_machine#add-more-accounts) describes. Each account has its own **Kimi Code** row for the hub's AI gateway, turned on separately.

## Install

Kimi Code needs a model to work with. First add an API key or a subscription on the hub's AI page, as [AI gateway](/en/hub/ai_gateway) describes. Then turn on the **Kimi Code** row of this account. Without the hub's gateway, skip the first procedure and later sign in to a Kimi account or enter a key in Kimi Code itself.

### Connect to the AI gateway

While the gateway serves no model, the row's switch cannot be turned on.

1. Open the panel in a browser and sign in. In the lower part of the left sidebar, select the system to install on. Under **Available accounts**, select **Edit** on the row of the account to use; the pictures show the account lab.

   ![Available accounts on the system page, with the Edit button of the lab row marked in red](/guide/en/deploy_kimi_code_01_account_edit.webp)

1. The account form holds the **AI tools use the hub's gateway** block. If the block shows tabs, select **Coding agent**. The list shows eight rows at a time, so scroll to the **Kimi Code** row and turn on its switch. A model picker appears beside the switch. Its first choice, **Gateway default**, uses the hub's default model, and you can choose a specific model instead.

   ![The Coding agent list with the switch of the Kimi Code row marked in red](/guide/en/deploy_kimi_code_02_coding_agent_row.webp "Turn on the Kimi Code row")
   ![The model picker of the Kimi Code row open, with a model marked in red](/guide/en/deploy_kimi_code_03_model.webp "Choose a model")

1. Select **Save** at the form's bottom right. The setting is in effect when the account's row shows **Uses the hub's AI gateway**.

   ![The lab row showing Uses the hub's AI gateway](/guide/en/deploy_kimi_code_04_saved.webp)

### Deploy the module

1. On the same system page, in **Module configuration**, select **+ Add module**. In the dialog, select the **Kimi Code** card in the **AI agents** category. When the card is highlighted, select **Close**.

   ![The module list with the Add module button marked in red](/guide/en/deploy_kimi_code_10_add_module.webp "Select + Add module")
   ![The Add module dialog with the Kimi Code card marked in red](/guide/en/deploy_kimi_code_11_catalog.webp "Select Kimi Code")
   ![The Kimi Code card highlighted, with the Close button marked in red](/guide/en/deploy_kimi_code_12_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **Kimi Code** row in the list on the left, and its tab opens on the right. Select **Install**.

   ![The module list with the Kimi Code row marked in red](/guide/en/deploy_kimi_code_13_tab.webp "Select Kimi Code")
   ![The Kimi Code tab showing not installed, with the Install button marked in red](/guide/en/deploy_kimi_code_14_install.webp "Select Install")

1. The tab lists each step. The agent downloads the Kimi Code archive, about 62 MiB for linux-x64, and unpacks it to about 196 MB, one copy per system. When the tab shows **installed**, select **Start**.

   ![The tab showing installing, with each step listed](/guide/en/deploy_kimi_code_15_installing.webp "Installing")
   ![The tab showing installed, with the Start button marked in red](/guide/en/deploy_kimi_code_16_installed.webp "Select Start")

1. The agent sets up each enabled account and starts its instance. At the first start of a version, Kimi Code unpacks about 34 MB of page files into the account's `~/.cache/kimi-code`. On Linux this takes about 11 seconds. The install is complete when the tab shows **running**. The version line shows the installed version, the publisher's newest while **Automatic update** is on.

   ![The tab showing running](/guide/en/deploy_kimi_code_17_running.webp)

If the download fails, the tab shows why, for example an address that cannot be reached. When the network is back, select **Install** again to retry. For anything else, see [Troubleshooting](/en/reference/troubleshooting).

## Use

Before you start, join your phone or computer to the hub, as [Join the hub](/en/access/join) describes.

In the client, open the **Apps** page and find the **Kimi Code (lab)** row, where the name in parentheses is the account. Select **Use**, and the row shows the buttons **Configure**, **Open** and **Stop**. Select **Open**.

![The client's Apps page with the Use button marked in red](/guide/en/deploy_kimi_code_20_client_use.webp "Select Use")
![The row with a local address, and the Open button marked in red](/guide/en/deploy_kimi_code_21_client_open.webp "Select Open")

The browser opens the Kimi Code page with no password to type. On the first open, Kimi Code takes you through these steps:

1. In the welcome step, choose the language and the appearance, then continue. You can also skip the step.
1. In the model step, skip if the account's **Kimi Code** row is on. The hub's models are already in Kimi Code. If the row is off, sign in with a kimi.com or kimi.ai account, or add a custom provider.
1. Before the first message, Kimi Code asks you to choose a folder as the workspace. Create a new project on this host, and enter the project's name and folder.
1. When Kimi Code asks whether you trust the project, trust it.

After these steps, the page shows the project and the input box, with the current model under the box. Type what you want done in the input box and send it. The agent runs as this account and reads and writes this account's files. The browser keeps the sign-in for 7 days; after that, select **Open** in the client again.

![The Kimi Code page with the input box marked in red](/guide/en/deploy_kimi_code_22_page.webp "The Kimi Code page")
![Kimi Code answering a first question](/guide/en/deploy_kimi_code_23_answer.webp "Start a session")

Kimi Code also works in a terminal. Open a new terminal for this account and run `kimi`. A terminal opened before the install keeps its old PATH and cannot find the module's `kimi`. You can open the terminal on the system itself or from the client, as [Terminal](/en/deploy/terminal) describes.

The first time you run it in a folder, Kimi Code asks **Trust this project?**. Choose **Trust and continue** and press Enter, or choose **Exit** to leave.

![A terminal running kimi, asking Trust this project](/guide/zh/deploy_kimi_code_25_terminal.webp)

The page and the `kimi` command share the account's `~/.kimi-code` folder, so settings and sessions are the same.

When you finish, return to the client and select **Stop**. A phone works the same way: select **Use** on the **Apps** page, then **Open**.

## Share

Kimi Code can generate a link with [App share](/en/share/web_share), and the visitor opens it in a browser.

1. In the panel's left sidebar, select **Services**. Find the **Kimi Code (lab)** row and select **Share**.

   ![The Services page with the Share button of the Kimi Code (lab) row marked in red](/guide/en/deploy_kimi_code_30_services_share.webp)

1. In the dialog, enter a **Name** that helps you recognize the link; the name is visible only to you. The yellow notice under it states that the visitor uses this app as this account. **Expires** defaults to 7 days, and you can choose another option. Select **Generate link**.

   ![The share dialog with the Name field marked in red](/guide/en/deploy_kimi_code_31_share_dialog.webp "Enter a name")
   ![The share dialog filled in, with the Generate link button marked in red](/guide/en/deploy_kimi_code_32_share_generate.webp "Select Generate link")

1. Select **Copy** right away and send the link to the visitor. Then select **Done** to close the dialog. After the dialog closes, the panel no longer shows the link.

   ![The share dialog showing the link and a QR code, with the link row marked in red](/guide/en/deploy_kimi_code_33_share_link.webp "Select Copy")

The visitor signs in to nothing and shares your account, your sessions and your model quota.

## Risks and limits

The agent in a session runs as this account, so it can read and write the account's files and run commands. The visitor can do the same, so send the link only to people you trust.

Before each start of an instance, the agent writes the page's token to `~/.kimi-code/server.token` in this account's home. A `kimi web` that you start yourself in this account uses the same token.

The module's copy has the automatic update of Kimi Code turned off, and the hub manages the version.

On Windows, Windows searches the system PATH before the user PATH. So if another copy of Kimi Code is on the system PATH, this account's terminal runs that copy. To use the module's `kimi`, uninstall the other copy, or remove its folder from the system PATH.

## Settings

Apart from enabling accounts and the **Kimi Code** row, these settings can stay at their defaults.

| Setting               | Where                                                        | What it does                                                                                                                                                                      |
| --------------------- | ------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Enabled accounts**  | The tab's **Configure**                                      | Each checked account runs one instance, and `kimi` comes first on its PATH                                                                                                        |
| The **Kimi Code** row | **AI tools use the hub's gateway** in the account form       | While on, the hub adds its provider to the account's `~/.kimi-code/config.toml`, and the providers you added stay. Turned off, the file returns to what it held before the switch |
| **Automatic update**  | After **Install another version…** on the tab's version line | On by default; the hub installs each new version the publisher lists                                                                                                              |

The way the agent puts `kimi` first on the PATH is in the Settings section of [Claude Code](/en/deploy/claude_code#settings).

## Uninstall

On the **Kimi Code** tab, select **Uninstall**. The dialog states that each account's settings and sessions in `~/.kimi-code` stay, and so does any Kimi Code installed outside this module. Select **Uninstall** to confirm.

![The Kimi Code tab with the Uninstall button marked in red](/guide/en/deploy_kimi_code_40_uninstall.webp "Select Uninstall")
![The uninstall dialog with the Uninstall button marked in red](/guide/en/deploy_kimi_code_41_uninstall_dialog.webp "Confirm")

The uninstall removes each instance and the module's program, and takes `kimi` off the PATH of each enabled account. It leaves the **Kimi Code** row in the account form as it is. If you no longer need the hub's gateway, turn the row off, and `~/.kimi-code/config.toml` returns to what it held before.
