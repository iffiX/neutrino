---
title: "One-click deploy DeepSeek Harness"
description: "Neutrino Hub deploys DeepSeek Harness in one click on Windows, macOS or Linux: DeepSeek's coding agent in the browser, on the hub's AI gateway."
---

# DeepSeek Harness

DeepSeek Harness is DeepSeek's coding agent: you talk to it in a browser, and it reads and writes code and runs commands on the system. Neutrino Hub installs it for an account, and you open its page from a client.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.4" />

Each enabled account runs one instance. Its source is **Upstream** and its kind is **Account service**, as [App kinds](/en/deploy/app_kinds) describes. The **Install another version…** list holds 0.3.0 and later, preview releases included, and the hub tested 0.3.0-rc.4. [Automatic update](/en/deploy/on_a_machine#automatic-update) is on by default. After 0.3.0 the account cannot go back to 0.2.x. DeepSeek Harness is released under the MIT license.

## Supported systems

| System              | Architecture         | First Neutrino Hub version |
| ------------------- | -------------------- | -------------------------- |
| Linux               | amd64, arm64         | 0.6.4                      |
| Windows             | amd64, arm64         | 0.6.4                      |
| macOS 13.5 or later | Apple silicon, Intel | 0.6.4                      |

## Multiple accounts

DeepSeek Harness runs as the system's default account, so the install asks for no account. For another account, select **Configure**, check the account under **Enabled accounts**, then select **Apply DeepSeek Harness**, as [Add more accounts](/en/deploy/on_a_machine#add-more-accounts) describes.

## Install

DeepSeek Harness needs a model to work with. Add an API key or a subscription on the hub's AI page. Then edit this account. Under **AI tools use the hub's gateway**, turn on the **DeepSeek Harness** row on the **Coding agent** tab, as [AI gateway](/en/hub/ai_gateway) describes. You can also add a provider later in its own models page.

1. Open the panel in a browser and sign in. In the lower part of the left sidebar, select the system to install on.
1. In **Module configuration**, select **+ Add module**. In the dialog, select the **DeepSeek Harness** card. When the card is highlighted, select **Close**.

   ![The module list with the Add module button marked in red](/guide/en/deploy_dsh_01_add_module.webp "Select + Add module")
   ![The Add module dialog with the DeepSeek Harness card marked in red](/guide/en/deploy_dsh_02_catalog.webp "Select DeepSeek Harness")
   ![The DeepSeek Harness card highlighted, with the Close button marked in red](/guide/en/deploy_dsh_03_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **DeepSeek Harness** row in the list on the left, and its tab opens on the right. Select **Install**.

   ![The module list with the DeepSeek Harness row marked in red](/guide/en/deploy_dsh_04_tab.webp "Select DeepSeek Harness")
   ![The DeepSeek Harness tab showing not installed, with the Install button marked in red](/guide/en/deploy_dsh_05_install.webp "Select Install")

1. The tab lists each step: its own Node.js, then a check of the install, done in seconds. When the tab shows **installed**, select **Start**.

   ![The tab showing installing, with each step listed](/guide/en/deploy_dsh_06_installing.webp "Installing")
   ![The tab showing installed, with the Start button marked in red](/guide/en/deploy_dsh_07_installed.webp "Select Start")

1. At the first start, the agent installs DeepSeek Harness with npm for each enabled account, then sets up the account and starts it. The tab shows **starting** and **installing**, can briefly show **stopped**, and the install is complete at **running**. The npm step takes about a minute, and seven to eight minutes on Windows with Microsoft Defender on.

   ![The tab showing running](/guide/en/deploy_dsh_17_running.webp)

If the npm step fails, the tab shows why, for example an address that cannot be reached. When the network is back, select **Start** again to retry. For anything else, see [Troubleshooting](/en/reference/troubleshooting).

## Use

Before you start, join your phone or computer to the hub, as [Join the hub](/en/access/join) describes.

In the client, open the **Apps** page and find the **DeepSeek Harness (lab)** row, where the name in parentheses is the account. Select **Use**, and the row shows the buttons **Configure**, **Open** and **Stop**. Select **Open**.

![The client's Apps page with the Use button marked in red](/guide/en/deploy_dsh_40_client_use.webp "Select Use")
![The row with a local address, and the Open button marked in red](/guide/en/deploy_dsh_41_client_open.webp "Select Open")

The browser opens DeepSeek Harness with no password to type. On the first open, a notice about the preview release appears; close it to go on. The first time, choose one of the hub's models in the model list beside the input box, where they sit under **Neutrino**. The model you choose becomes the default for new sessions.

![The model list open, with a model under Neutrino marked in red](/guide/en/deploy_dsh_20_model.webp "Choose a hub model")
![DeepSeek Harness answering a first question](/guide/en/deploy_dsh_21_answer.webp "Start a session")

Type what you want done in the input box and send it. The agent runs as this account and reads and writes this account's files.

If you installed `dsh` in this account yourself, both share the folder `~/.dsh`, so settings and sessions are the same.

When you finish, return to the client and select **Stop**. A phone works the same way: select **Use** on the **Apps** page, then **Open**.

## Share

DeepSeek Harness can generate a link with [App share](/en/share/web_share), and the visitor opens it in a browser.

1. In the panel's left sidebar, select **Services**. Find the **DeepSeek Harness (lab)** row and select **Share**.

   ![The Services page with the Share button of the DeepSeek Harness (lab) row marked in red](/guide/en/deploy_dsh_12_services_share.webp)

1. In the dialog, enter a **Name** that helps you recognize the link; the name is visible only to you. The yellow notice under it states that the visitor uses this app as this account. **Expires** defaults to 7 days, and you can choose another option. Select **Generate link**.

   ![The share dialog with the Name field marked in red](/guide/en/deploy_dsh_13_share_dialog.webp "Enter a name")
   ![The share dialog filled in, with the Generate link button marked in red](/guide/en/deploy_dsh_14_share_generate.webp "Select Generate link")

1. Select **Copy** right away and send the link to the visitor. Then select **Done** to close the dialog. After the dialog closes, the panel no longer shows the link.

   ![The share dialog showing the link and a QR code, with the link row marked in red](/guide/en/deploy_dsh_15_share_link.webp "Select Copy")

The visitor signs in to nothing and shares your account, your sessions and your model quota.

## Risks and limits

The agent in a session runs as this account, so it can read and write the account's files and run commands. The visitor can do the same, so send the link only to people you trust.

On Linux, each start of DeepSeek Harness writes its sign-in token to the system journal. An account in the `adm`, `systemd-journal` or `wheel` group can read that journal, and so can sign in to another account's running instance. On macOS and Windows the log is readable by its own account alone.

A `.env` file in the account's home that sets a variable for how programs start or reach the network stops DeepSeek Harness from starting. Remove those variables, then select **Start**.

On Windows each instance runs in the account's own desktop session, so computer use works. The instance runs only while the account is signed in at this system's desktop. With no desktop sign-in, the panel shows **lab is not signed in at this machine's desktop.**, and the row cannot be used in the client. The instance starts at the account's next desktop sign-in.

On macOS computer use needs **Accessibility** and **Screen Recording** allowed in System Settings, by the person at the computer. Follow DeepSeek Harness's own guide. After you allow Screen Recording, macOS asks you to quit and reopen its helper.

On Linux DeepSeek Harness has no computer use. Its Office previews use the system's fonts, and with no Chinese font the Chinese text shows blank. On Ubuntu and Debian, run this command to install a Chinese font:

```bash
sudo apt install fonts-noto-cjk
```

Each account's install takes about 850 MB of disk, and each running instance holds about 460 MB of memory while idle.

## Settings

Apart from enabling accounts, these settings can stay at their defaults.

| Setting                                                    | Where                                         | What it does                                                                                                                                                                                                            |
| ---------------------------------------------------------- | --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Enabled accounts**                                       | The tab's **Configure**                       | Each checked account runs one instance                                                                                                                                                                                  |
| **DeepSeek Harness** in **AI tools use the hub's gateway** | The account form under **Available accounts** | While on, the hub adds the provider **Neutrino** to this account's DeepSeek Harness, holding the [AI gateway](/en/hub/ai_gateway)'s models. Turned off, only that provider is removed, and the providers you added stay |

## Uninstall

On the **DeepSeek Harness** tab, select **Uninstall**. The dialog states that each account's `~/.dsh` and its install folder stay, with the sessions and settings in `~/.dsh`. Select **Uninstall** to confirm.

![The DeepSeek Harness tab with the Uninstall button marked in red](/guide/en/deploy_dsh_50_uninstall.webp "Select Uninstall")
![The uninstall dialog with the Uninstall button marked in red](/guide/en/deploy_dsh_51_uninstall_dialog.webp "Confirm")

The uninstall first deletes the provider and the key the hub added to each account's `~/.dsh`. The rest of that folder stays as it was.
