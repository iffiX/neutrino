---
title: "One-click deploy VS Code"
description: "Neutrino Hub installs VS Code in one click on Windows, macOS or Linux, in the browser and on the desktop, to code on your home computer from anywhere."
---

# VS Code

VS Code is Microsoft's code editor, and Neutrino Hub installs two components of it. **Web service** runs Microsoft's VS Code Server, which you use in the browser of a computer, phone or tablet. **Desktop app** is the VS Code program on the system itself, which you open from the system's app menu.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

The web service runs one instance for each account, and every account shares one desktop app. The desktop app is supported from 0.7.8 on, and only on a system with a desktop. If you prefer not to accept Microsoft's terms, use the open source [VSCodium](/en/deploy/vs_codium) instead; you need only one of the two.

## Supported systems

| System  | Architecture         | First Neutrino Hub version           |
| ------- | -------------------- | ------------------------------------ |
| Linux   | amd64, arm64         | Web service 0.5.0, Desktop app 0.7.8 |
| Windows | amd64                | Web service 0.5.0, Desktop app 0.7.8 |
| macOS   | Apple silicon, Intel | Web service 0.5.0, Desktop app 0.7.8 |

## Multiple accounts

VS Code runs as the system's default account, so the install needs no account choice. For another account, select **Configure**, check the account under **Enabled accounts**, and select **Apply VS Code**; see [Add more accounts](/en/deploy/on_a_machine#add-more-accounts).

## Install

1. Open the panel in a browser, sign in, and select the system to install on in the lower half of the sidebar.
1. In the **Module configuration** area, select **+ Add module**. In the dialog, select the **VS Code** card, then select **Close** after the card is highlighted.

   ![The module list with the Add module button boxed in red](/guide/en/deploy_vscode_01_add_module.webp "Select + Add module")
   ![The Add module dialog with the VS Code card boxed in red](/guide/en/deploy_vscode_02_catalog.webp "Select VS Code")
   ![The VS Code card highlighted, with the Close button boxed in red](/guide/en/deploy_vscode_03_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **VS Code** row in the list on the left, and the top of its tab shows Microsoft's license terms. Select **Open and accept the terms**, and the browser opens the terms page. Selecting this button accepts the terms, and each system needs it only one time.

   ![The module list with the VS Code row boxed in red](/guide/en/deploy_vscode_04_tab.webp "Select VS Code")
   ![The VS Code tab with the Open and accept the terms button boxed in red](/guide/en/deploy_vscode_21_terms.webp "Select Open and accept the terms")

1. The install button appears only after the button changes to **Terms accepted**. Select **Install**.

   ![The VS Code tab showing not installed, with the Install button boxed in red](/guide/en/deploy_vscode_05_install.webp)

1. The tab lists every step while it downloads Microsoft's command-line program, which usually takes less than a minute. When the tab shows **installed**, select **Start**.

   ![The tab showing installing, with every step listed](/guide/en/deploy_vscode_06_installing.webp "Installing")
   ![The tab showing installed, with the Start button boxed in red](/guide/en/deploy_vscode_07_installed.webp "Select Start")

1. The tab shows **running**, and the install is complete. After **Automatic update** come two checkboxes, **Web service** and **Desktop app**, with every component the system can install ticked. On a system without a desktop, **Desktop app** is grey and only the web service is installed.

   ![The tab showing running](/guide/en/deploy_vscode_17_running.webp)
   ![The two component checkboxes after Automatic update, both ticked](/guide/en/deploy_vscode_18_components.webp "Two components")

To keep only one of the two, clear the other: the agent uninstalls it, and the one you keep runs on; see [App sources and kinds](/en/deploy/app_kinds#components).

## Use

### Web service

Before you start, add your phone or computer to the hub, as [Join the hub](/en/access/join) describes.

Open the client, go to the **Apps** page, and find the **VS Code (lab)** row, with the account name in parentheses. Select **Use**. The row gains a local address, and its buttons become **Configure**, **Open** and **Stop**. Select **Open**.

![The client's Apps page with the Use button boxed in red](/guide/en/deploy_vscode_40_client_use.webp "Select Use")
![The row with a local address, and the Open button boxed in red](/guide/en/deploy_vscode_41_client_open.webp "Select Open")

The browser opens the editor, with no password to enter. On the first open, this system downloads the VS Code server, and the page shows a single line of English text. The editor opens automatically when the download finishes.

![VS Code in a browser](/guide/en/deploy_vscode_16_visitor.webp)

Open your project folder in the editor to start writing code. The menu in the top-left corner also opens this account's terminal. When you finish, return to the client and select **Stop**.

On a phone, the steps are the same: on the **Apps** page, select **Use**, then **Open**.

### Desktop app

The desktop app is installed on the agent's system itself. Open it at that computer, or through [Remote desktop](/en/deploy/remote_desktop) when you are away from it. On Linux, open the system's app menu and find **VS Code**; on Windows, open the Start menu and find **VS Code**; on macOS, open the Applications folder and open **VS Code**.

![The Linux app menu with VS Code boxed in red](/guide/en/deploy_vscode_45_desktop_menu.webp "Find VS Code in the app menu")
![The window of the VS Code desktop app](/guide/en/deploy_vscode_46_desktop_window.webp "VS Code desktop app")

Each account that opens the desktop app has its own settings and extensions. The desktop app does not appear on the client's **Apps** page.

## Share

VS Code can generate a link with [App share](/en/share/web_share), and the other person opens it in a browser.

On the first open, this system downloads the server. If the other person opens the link during the download, the page shows a loading screen, then the editor when the download finishes. To spare them the wait, open VS Code from the client first and wait for the editor to load before you send the link.

1. In the panel sidebar, select **Services**, find the **VS Code (lab)** row, and select **Share**.

   ![The Services page with the Share button of the VS Code (lab) row boxed in red](/guide/en/deploy_vscode_12_services_share.webp)

1. In the dialog, enter a **Name** that helps you identify the share; the other person does not see it. The yellow notice under it says that the other person uses this app as this account. **Expires** defaults to 7 days, and you can choose another option before you select **Generate link**. Select **Copy** right away, send the link, then select **Done**; after the dialog closes, the panel no longer shows the link.

   ![The share dialog with the Name field boxed in red](/guide/en/deploy_vscode_13_share_dialog.webp "Enter a name")
   ![The completed share dialog with the Generate link button boxed in red](/guide/en/deploy_vscode_14_share_generate.webp "Select Generate link")
   ![The share dialog showing the link and a QR code, with the link row boxed in red](/guide/en/deploy_vscode_15_share_link.webp "Select Copy")

The other person opens the link without signing in and uses the same account as you.

## Risks and limits

The terminal in VS Code is this account's shell: it reads and writes the account's files and runs commands, and the other person can do the same. Send the link only to people you trust.

A development server you start in VS Code does not appear in the client. To use one, declare it as [Add an existing service](/en/deploy/services) describes.

## Settings

Apart from enabling accounts, the following settings can stay at their defaults:

| Setting                                  | Where                                  | Purpose                                                                                                                           |
| ---------------------------------------- | -------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| **Enabled accounts**                     | **Configure** on the tab               | Each selected account runs one instance                                                                                           |
| Component checkboxes                     | After **Automatic update**             | Tick or clear **Web service** and **Desktop app**, and the agent installs or uninstalls that component                            |
| **Update**, **Install another version…** | Under the tab's state                  | Change the version; for the steps, see [Change the version](/en/deploy/on_a_machine#change-the-version)                           |
| **AI tools use the hub's gateway**       | Account form in **Available accounts** | Each row turned on makes that tool of this account use the [AI gateway](/en/hub/ai_gateway), also when you run it in the terminal |

## Uninstall

On the **VS Code** tab, select **Uninstall**. The dialog states that each account's settings and extensions stay in its home folder. Select **Uninstall** to confirm.

![The VS Code tab with the Uninstall button boxed in red](/guide/en/deploy_vscode_50_uninstall.webp "Select Uninstall")
![The uninstall dialog with the Uninstall button boxed in red](/guide/en/deploy_vscode_51_uninstall_dialog.webp "Confirm")

If an error appears, see [Troubleshooting](/en/reference/troubleshooting).
