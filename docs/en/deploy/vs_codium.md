---
title: "One-click deploy VSCodium"
description: "Neutrino Hub installs the open source VSCodium in one click on Windows, macOS or Linux, in the browser and on the desktop, and shares it by link."
---

# VSCodium

VSCodium is the open source build of VS Code that the VSCodium project publishes under the MIT license, without Microsoft's branding and telemetry. Neutrino Hub installs two components of it. **Web service** runs in the browser of a computer, phone or tablet, and **Desktop app** is the program on the system itself, which you open from the system's app menu.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

The web service runs one instance for each account, and every account shares one desktop app. Its extensions come from Open VSX, and it asks you to accept no Microsoft terms. From 0.7.8 on, VSCodium replaces code-server. If you prefer Microsoft's own build, install [VS Code](/en/deploy/vscode) instead.

## Supported systems

| System  | Architecture         | First Neutrino Hub version |
| ------- | -------------------- | -------------------------- |
| Linux   | amd64, arm64         | 0.7.8                      |
| Windows | amd64                | 0.7.8                      |
| macOS   | Apple silicon, Intel | 0.7.8                      |

The desktop app installs only on a system with a desktop. A Linux server without one gets the web service alone.

## Multiple accounts

VSCodium's web service runs as the system's default account, so the install needs no account choice. For another account, select **Configure**, check the account under **Enabled accounts**, and select **Apply VSCodium**; see [Add more accounts](/en/deploy/on_a_machine#add-more-accounts). The desktop app has no accounts: every account that signs in to the system can open it.

## Install

1. Open the panel in a browser, sign in, and select the system to install on in the lower half of the sidebar.
1. In the **Module configuration** area, select **+ Add module**. In the dialog, select the **VSCodium** card, then select **Close** after the card is highlighted.

   ![The module list with the Add module button boxed in red](/guide/en/deploy_vs_codium_01_add_module.webp "Select + Add module")
   ![The Add module dialog with the VSCodium card boxed in red](/guide/en/deploy_vs_codium_02_catalog.webp "Select VSCodium")
   ![The VSCodium card highlighted, with the Close button boxed in red](/guide/en/deploy_vs_codium_03_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **VSCodium** row in the list on the left, and its tab opens on the right. Select **Install**.

   ![The module list with the VSCodium row boxed in red](/guide/en/deploy_vs_codium_04_tab.webp "Select VSCodium")
   ![The VSCodium tab showing not installed, with the Install button boxed in red](/guide/en/deploy_vs_codium_05_install.webp "Select Install")

1. The tab lists every step. The agent downloads two archives, one for the web service and one for the desktop app; on Windows the desktop app is an installer package, which the system's installer runs without a window. This usually takes a few minutes. When the tab shows **installed**, select **Start**.

   ![The tab showing installing, with every step listed](/guide/en/deploy_vs_codium_06_installing.webp "Installing")
   ![The tab showing installed, with the Start button boxed in red](/guide/en/deploy_vs_codium_07_installed.webp "Select Start")

1. The tab shows **running**, and the install is complete. After **Automatic update** come two checkboxes, **Web service** and **Desktop app**, with every component the system can install ticked. On a system without a desktop, **Desktop app** is grey.

   ![The tab showing running](/guide/en/deploy_vs_codium_17_running.webp)
   ![The two component checkboxes after Automatic update, both ticked](/guide/en/deploy_vs_codium_18_components.webp "Two components")

To keep only one of the two, clear the other: the agent uninstalls it, and the one you keep runs on; see [App sources and kinds](/en/deploy/app_kinds#components).

On a Windows computer where you already installed VSCodium for the whole computer, the module installs no desktop app of its own and uses yours. Its version is then locked to the one you installed, and uninstalling the module leaves your copy installed.

## Use

### Web service

Before you start, add your phone or computer to the hub, as [Join the hub](/en/access/join) describes.

Open the client, go to the **Apps** page and find the **VSCodium (lab)** row, where the name in parentheses is the account. Select **Use**, and the buttons change to **Configure**, **Open** and **Stop**. Select **Open**.

![The client's Apps page with the Use button boxed in red](/guide/en/deploy_vs_codium_40_client_use.webp "Select Use")
![The row with its local address, and the Open button boxed in red](/guide/en/deploy_vs_codium_41_client_open.webp "Select Open")

The browser opens the editor without asking for a password. The first open shows the welcome page. In the menu at the top left, choose **File**, then **Open Folder…**, and pick your project folder to start writing code. The same menu has **Terminal**, which opens this account's terminal.

![VSCodium in the browser, showing the welcome page](/guide/en/deploy_vs_codium_16_visitor.webp)

When you finish, go back to the client and select **Stop**, which closes the local address. After the sign-in expires, select **Open** in the client again.

On a phone, the steps are the same: on the **Apps** page, select **Use**, then **Open**.

### Desktop app

The desktop app is installed on the agent's system itself. Open it at that computer, or through [Remote desktop](/en/deploy/remote_desktop) when you are away from it. On Linux, open the system's app menu and find **VSCodium**; on Windows, open the Start menu and find **VSCodium**; on macOS, open the Applications folder and open **VSCodium**.

![The Linux app menu with VSCodium boxed in red](/guide/en/deploy_vs_codium_45_desktop_menu.webp "Find VSCodium in the app menu")
![The window of the VSCodium desktop app](/guide/en/deploy_vs_codium_46_desktop_window.webp "VSCodium desktop app")

Each account that opens the desktop app has its own settings and extensions. The desktop app does not appear on the client's **Apps** page.

## Share

VSCodium's web service can generate a link with [App share](/en/share/web_share), and the other person opens it in a browser without installing anything.

1. In the panel sidebar, select **Services**, find the **VSCodium (lab)** row, and select **Share**.

   ![The Services page with the Share button of the VSCodium (lab) row boxed in red](/guide/en/deploy_vs_codium_12_services_share.webp)

1. In the dialog, enter a **Name** that helps you identify the share; the other person does not see it. The yellow notice under it says that the other person uses this app as this account. **Expires** defaults to 7 days, and you can choose another option before you select **Generate link**. Select **Copy** right away, send the link, then select **Done**; after the dialog closes, the panel no longer shows the link.

   ![The share dialog with the Name field boxed in red](/guide/en/deploy_vs_codium_13_share_dialog.webp "Enter a name")
   ![The completed share dialog with the Generate link button boxed in red](/guide/en/deploy_vs_codium_14_share_generate.webp "Select Generate link")
   ![The share dialog showing the link and a QR code, with the link row boxed in red](/guide/en/deploy_vs_codium_15_share_link.webp "Select Copy")

The other person opens the link without signing in, lands in the same editor, and uses the same account as you.

## Risks and limits

With the editor's terminal, the other person reads and writes this account's files and runs commands. Send the link only to people you trust.

A development server you start in VSCodium does not appear in the client. To use one, declare it as [Add an existing service](/en/deploy/services) describes.

Open VSX has no GitHub Copilot. AI extensions such as Claude Code, Codex, Cline, Gemini Code Assist and Tongyi Lingma are all on Open VSX.

## Settings

Apart from enabling accounts, the following settings can stay at their defaults:

| Setting                                  | Where                                    | Purpose                                                                                                                           |
| ---------------------------------------- | ---------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| **Enabled accounts**                     | **Configure** on the tab                 | Each selected account runs one instance of the web service                                                                        |
| Component checkboxes                     | After **Automatic update**               | Tick or clear **Web service** and **Desktop app**, and the agent installs or uninstalls that component                            |
| **Update**, **Install another version…** | Under the tab's state                    | Change the version; for the steps, see [Change the version](/en/deploy/on_a_machine#change-the-version)                           |
| **AI tools use the hub's gateway**       | Account form in **Available accounts**   | Each row turned on makes that tool of this account use the [AI gateway](/en/hub/ai_gateway), also when you run it in the terminal |
| Extensions                               | **Extensions** on the left of the editor | Search, then select **Install**                                                                                                   |

## Uninstall

On the **VSCodium** tab, select **Uninstall**. The dialog states that each account's VSCodium settings and extensions stay in its home folder. Select **Uninstall** to confirm.

![The VSCodium tab with the Uninstall button boxed in red](/guide/en/deploy_vs_codium_50_uninstall.webp "Select Uninstall")
![The uninstall dialog with the Uninstall button boxed in red](/guide/en/deploy_vs_codium_51_uninstall_dialog.webp "Confirm")

If an error appears, see [Troubleshooting](/en/reference/troubleshooting).
