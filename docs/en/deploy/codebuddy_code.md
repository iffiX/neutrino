---
title: "One-click deploy CodeBuddy Code"
description: "Neutrino Hub deploys CodeBuddy Code in one click on Windows, macOS or Linux: Tencent's coding agent in the browser, on the hub's AI gateway."
---

# CodeBuddy Code

CodeBuddy Code is Tencent's coding agent: you talk to it in a browser or a terminal, and it reads and writes code and runs commands on the system. Neutrino Hub installs and runs a CodeBuddy Code page for each enabled account, which you open from a client, and puts `codebuddy` in that account's terminal.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Its source is **Upstream** and its kind is **Account service**, as [App kinds](/en/deploy/app_kinds) describes. CodeBuddy Code comes under Tencent's own license, which its README names.

The version follows the publisher. The hub reads the list of versions on npm every day. **Automatic update** on the tab is on by default, so the hub installs each new version. The hub tested 2.190.0, and every newer version is marked **untested**. To turn the automatic update off, select **Automatic update**. Choosing a version with **Install another version…** also turns it off.

## Supported systems

| System              | Architecture         | First Neutrino Hub version |
| ------------------- | -------------------- | -------------------------- |
| Linux               | amd64, arm64         | 0.7.0                      |
| Windows             | amd64, arm64         | 0.7.0                      |
| macOS 13.5 or later | Apple silicon, Intel | 0.7.0                      |

## Multiple accounts

CodeBuddy Code runs as the system's default account, so the install asks for no account. For another account, select **Configure**, check the account under **Enabled accounts**, then select **Apply CodeBuddy Code**, as [Add more accounts](/en/deploy/on_a_machine#add-more-accounts) describes. Each account gets its own copy of CodeBuddy Code and its own **CodeBuddy Code** row, turned on separately.

## Install

CodeBuddy Code needs a model to work with. First add an API key or a subscription on the hub's AI page, as [AI gateway](/en/hub/ai_gateway) describes. Then turn on the **CodeBuddy Code** row of this account. Without the hub's gateway, skip the first procedure and later sign in to your CodeBuddy account on its page.

### Connect to the AI gateway

While the gateway serves no model, the row's switch cannot be turned on. Turning the row on or off restarts this account's CodeBuddy Code service, which cuts off a conversation in progress on its page.

1. Open the panel in a browser and sign in. In the lower part of the left sidebar, select the system to install on. Under **Available accounts**, select **Edit** on the row of the account to use; the pictures show the account lab.

   ![Available accounts on the system page, with the Edit button of the lab row marked in red](/guide/en/deploy_codebuddy_code_01_account_edit.webp)

1. The account form holds the **AI tools use the hub's gateway** block. If the block shows tabs, select **Coding agent**. The list shows eight rows at a time, so scroll to the **CodeBuddy Code** row and turn on its switch. A model picker appears beside the switch. Its first choice, **Gateway default**, uses the hub's default model, and you can choose a specific model instead.

   ![The Coding agent list with the switch of the CodeBuddy Code row marked in red](/guide/en/deploy_codebuddy_code_02_coding_agent_row.webp "Turn on the CodeBuddy Code row")
   ![The model picker of the CodeBuddy Code row open, with a model marked in red](/guide/en/deploy_codebuddy_code_03_model.webp "Choose a model")

1. Select **Save** at the form's bottom right. The setting is in effect when the account's row shows **Uses the hub's AI gateway**.

   ![The lab row showing Uses the hub's AI gateway](/guide/en/deploy_codebuddy_code_04_saved.webp)

### Deploy the module

1. On the same system page, in **Module configuration**, select **+ Add module**. In the dialog, select the **CodeBuddy Code** card in the **AI agents** category. When the card is highlighted, select **Close**.

   ![The module list with the Add module button marked in red](/guide/en/deploy_codebuddy_code_10_add_module.webp "Select + Add module")
   ![The Add module dialog with the CodeBuddy Code card marked in red](/guide/en/deploy_codebuddy_code_11_catalog.webp "Select CodeBuddy Code")
   ![The CodeBuddy Code card highlighted, with the Close button marked in red](/guide/en/deploy_codebuddy_code_12_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **CodeBuddy Code** row in the list on the left, and its tab opens on the right. Select **Install**.

   ![The module list with the CodeBuddy Code row marked in red](/guide/en/deploy_codebuddy_code_13_tab.webp "Select CodeBuddy Code")
   ![The CodeBuddy Code tab showing not installed, with the Install button marked in red](/guide/en/deploy_codebuddy_code_14_install.webp "Select Install")

1. The tab lists each step: its own Node.js, then a check of the install. When the tab shows **installed**, select **Start**.

   ![The tab showing installing, with each step listed](/guide/en/deploy_codebuddy_code_15_installing.webp "Installing")
   ![The tab showing installed, with the Start button marked in red](/guide/en/deploy_codebuddy_code_16_installed.webp "Select Start")

1. At the first start, the agent installs CodeBuddy Code with npm for each enabled account, then sets up the account and starts it. The tab shows **starting** and **installing**, and the install is complete at **running**. The npm step takes about 43 seconds on Linux, and about 7 minutes on Windows with Microsoft Defender on.

   ![The tab showing running](/guide/en/deploy_codebuddy_code_17_running.webp)

If the npm step fails, the tab shows why, for example an address that cannot be reached. When the network is back, select **Start** again to retry. For anything else, see [Troubleshooting](/en/reference/troubleshooting).

## Use

Before you start, join your phone or computer to the hub, as [Join the hub](/en/access/join) describes.

In the client, open the **Apps** page and find the **CodeBuddy Code (lab)** row, where the name in parentheses is the account. Select **Use**, and the row shows the buttons **Configure**, **Open** and **Stop**. Select **Open**.

![The client's Apps page with the Use button marked in red](/guide/en/deploy_codebuddy_code_20_client_use.webp "Select Use")
![The row with a local address, and the Open button marked in red](/guide/en/deploy_codebuddy_code_21_client_open.webp "Select Open")

The browser opens the CodeBuddy Code page with no page password to type. While the account's **CodeBuddy Code** row is on, the page opens straight on the chat with the hub's models and asks for no CodeBuddy sign-in. Its default model is the one chosen in that row. While the row is off, the page first shows the CodeBuddy Code sign-in. If you set a model yourself in `~/.codebuddy/settings.json`, CodeBuddy Code uses your model.

![The CodeBuddy Code chat page with the input box marked in red](/guide/en/deploy_codebuddy_code_22_page.webp "Type what you want done")

Type what you want done in the input box and send it. The agent runs as this account and reads and writes this account's files.

![CodeBuddy Code answering a first question](/guide/en/deploy_codebuddy_code_23_answer.webp "Start a conversation")

CodeBuddy Code also works in a terminal. Open a new terminal for this account and run `codebuddy`. A terminal opened before the install keeps its old PATH and cannot find the module's `codebuddy`. You can open the terminal on the system itself or from the client, as [Terminal](/en/deploy/terminal) describes.

The first time you run it in a folder, CodeBuddy Code asks **Do you trust the files in this folder?**. Choose **Trust folder only** and press Enter, or press Esc to leave.

![A terminal running codebuddy, asking Do you trust the files in this folder](/guide/zh/deploy_codebuddy_code_25_terminal.webp)

The page and the `codebuddy` command share the account's `~/.codebuddy` folder, so settings and sessions are the same.

When you finish, return to the client and select **Stop**. A phone works the same way: select **Use** on the **Apps** page, then **Open**.

## Share

CodeBuddy Code can generate a link with [App share](/en/share/web_share), and the visitor opens it in a browser.

1. In the panel's left sidebar, select **Services**. Find the **CodeBuddy Code (lab)** row and select **Share**.

   ![The Services page with the Share button of the CodeBuddy Code (lab) row marked in red](/guide/en/deploy_codebuddy_code_30_services_share.webp)

1. In the dialog, enter a **Name** that helps you recognize the link; the name is visible only to you. The yellow notice under it states that the visitor uses this app as this account. **Expires** defaults to 7 days, and you can choose another option. Select **Generate link**.

   ![The share dialog with the Name field marked in red](/guide/en/deploy_codebuddy_code_31_share_dialog.webp "Enter a name")
   ![The share dialog filled in, with the Generate link button marked in red](/guide/en/deploy_codebuddy_code_32_share_generate.webp "Select Generate link")

1. Select **Copy** right away and send the link to the visitor. Then select **Done** to close the dialog. After the dialog closes, the panel no longer shows the link.

   ![The share dialog showing the link and a QR code, with the link row marked in red](/guide/en/deploy_codebuddy_code_33_share_link.webp "Select Copy")

The visitor signs in to nothing and shares your account, your sessions and your model quota.

## Risks and limits

The agent in a session runs as this account, so it can read and write the account's files and run commands. The visitor can do the same, so send the link only to people you trust.

Turning the account's **CodeBuddy Code** row on or off restarts this account's CodeBuddy Code service. A conversation in progress on its page is cut off. Wait for the conversation to finish before you change the row.

The module's copy has the automatic update of CodeBuddy Code turned off, and the hub manages the version.

Each account's install takes about 542 MB of disk.

On Windows, Windows searches the system PATH before the user PATH. So if another copy of CodeBuddy Code is on the system PATH, this account's terminal runs that copy. To use the module's `codebuddy`, uninstall the other copy, or remove its folder from the system PATH.

## Settings

Apart from enabling accounts and the **CodeBuddy Code** row, these settings can stay at their defaults.

| Setting                    | Where                                                        | What it does                                                                                                                                                                                          |
| -------------------------- | ------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Enabled accounts**       | The tab's **Configure**                                      | Each checked account gets its own copy and one instance, and `codebuddy` comes first on its PATH                                                                                                      |
| The **CodeBuddy Code** row | **AI tools use the hub's gateway** in the account form       | While on, the hub adds its model to the account's `~/.codebuddy/models.json`, and the models you added stay. Turned off, `models.json` and `settings.json` return to what they held before the switch |
| **Automatic update**       | After **Install another version…** on the tab's version line | On by default; the hub installs each new version the publisher lists                                                                                                                                  |

The way the agent puts `codebuddy` first on the PATH is in the Settings section of [Claude Code](/en/deploy/claude_code#settings).

## Uninstall

On the **CodeBuddy Code** tab, select **Uninstall**. The dialog states that each account's settings and sessions in `~/.codebuddy` stay, and so does its copy of CodeBuddy Code in `~/.local/share/neutrino/agent/codebuddy_code/`. Select **Uninstall** to confirm.

![The CodeBuddy Code tab with the Uninstall button marked in red](/guide/en/deploy_codebuddy_code_40_uninstall.webp "Select Uninstall")
![The uninstall dialog with the Uninstall button marked in red](/guide/en/deploy_codebuddy_code_41_uninstall_dialog.webp "Confirm")

The uninstall removes each instance and the module's Node.js, and takes `codebuddy` off the PATH of each enabled account. It leaves the **CodeBuddy Code** row in the account form as it is. If you no longer need the hub's gateway, turn the row off, and the two files in `~/.codebuddy` return to what they held before.
