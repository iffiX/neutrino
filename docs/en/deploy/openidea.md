---
title: "One-click deploy OpenIDEA"
description: "Neutrino Hub installs the open source OpenIDEA in one click on Windows, macOS or Linux, for the browser and the desktop, with Claude Code inside."
---

# OpenIDEA

OpenIDEA is an open source code editor modelled on IntelliJ IDEA, which l0ng-ai publishes under the Apache-2.0 license. Neutrino Hub installs two components of it. **Web service** runs in the browser of a computer, phone or tablet, and **OpenIDEA desktop** is the program on the system itself, which you open from the system's app menu.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

The web service runs one instance for each account, and every account shares one desktop program. OpenIDEA runs coding agents inside it, such as this account's Claude Code and Codex. Neutrino Hub supports OpenIDEA 0.1.54 and later, the first version with a web service.

## Supported systems

| System  | Architecture         | First Neutrino Hub version |
| ------- | -------------------- | -------------------------- |
| Linux   | amd64, arm64         | 0.7.8                      |
| Windows | amd64, arm64         | 0.7.8                      |
| macOS   | Apple silicon, Intel | 0.7.8                      |

On Windows, the **Install another version…** list starts at 0.1.63, because OpenIDEA published no Windows web server before it. The desktop program installs only on a system with a desktop, and a Linux server without one gets the web service alone.

## Multiple accounts

OpenIDEA's web service runs as the system's default account, so the install needs no account choice. For another account, select **Configure**, check the account under **Enabled accounts**, and select **Apply OpenIDEA**; see [Add more accounts](/en/deploy/on_a_machine#add-more-accounts). The desktop program has no accounts: every account that signs in to the system can open it.

## Install

1. Open the panel in a browser, sign in, and select the system to install on in the lower half of the sidebar.
1. In the **Module configuration** area, select **+ Add module**. In the dialog, select the **OpenIDEA** card, then select **Close** after the card is highlighted.

   ![The module list with the Add module button boxed in red](/guide/en/deploy_openidea_01_add_module.webp "Select + Add module")
   ![The Add module dialog with the OpenIDEA card boxed in red](/guide/en/deploy_openidea_02_catalog.webp "Select OpenIDEA")
   ![The OpenIDEA card highlighted, with the Close button boxed in red](/guide/en/deploy_openidea_03_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **OpenIDEA** row in the list on the left, and its tab opens on the right. Select **Install**.

   ![The module list with the OpenIDEA row boxed in red](/guide/en/deploy_openidea_04_tab.webp "Select OpenIDEA")
   ![The OpenIDEA tab showing not installed, with the Install button boxed in red](/guide/en/deploy_openidea_05_install.webp "Select Install")

1. The tab lists every step. The hub first takes the web server and the web pages out of OpenIDEA's release files. This takes 10 to 20 seconds, one time for each version. The agent then downloads these files and the desktop program, usually within a few minutes. When the tab shows **installed**, select **Start**.

   ![The tab showing installing, with every step listed](/guide/en/deploy_openidea_06_installing.webp "Installing")
   ![The tab showing installed, with the Start button boxed in red](/guide/en/deploy_openidea_07_installed.webp "Select Start")

1. The tab shows **running**, and the install is complete. After **Automatic update** come two checkboxes, **Web service** and **OpenIDEA desktop**, with every component the system can install ticked. On a system without a desktop, **OpenIDEA desktop** is grey.

   ![The tab showing running](/guide/en/deploy_openidea_17_running.webp)
   ![The two component checkboxes after Automatic update, both ticked](/guide/en/deploy_openidea_18_components.webp "Two components")

To keep only one of the two, clear the other: the agent uninstalls it, and the one you keep runs on; see [App sources and kinds](/en/deploy/app_kinds#components).

On a Windows computer where you already installed OpenIDEA for the whole computer, the module installs no desktop program of its own and uses yours. Its version is then locked to the one you installed, and uninstalling the module leaves your copy installed.

## Use

### Web service

Before you start, add your phone or computer to the hub, as [Join the hub](/en/access/join) describes.

Open the client, go to the **Apps** page and find the **OpenIDEA (lab)** row, where the name in parentheses is the account. Select **Use**, and the buttons change to **Configure**, **Open** and **Stop**. Select **Open**.

![The client's Apps page with the Use button boxed in red](/guide/en/deploy_openidea_40_client_use.webp "Select Use")
![The row with its local address, and the Open button boxed in red](/guide/en/deploy_openidea_41_client_open.webp "Select Open")

The browser opens OpenIDEA without asking for a password. The first open shows the welcome page. Select **Open**, pick one of this account's project folders, then select **Trust Project**, and the project opens. **Terminal** at the bottom is this account's terminal.

![OpenIDEA in the browser, showing the welcome page](/guide/en/deploy_openidea_16_visitor.webp "Welcome page")
![OpenIDEA with a project open](/guide/en/deploy_openidea_19_project.webp "An open project")

When you finish, go back to the client and select **Stop**, which closes the local address. A restart of the web service ends the browser's sign-in, so select **Open** in the client again.

On a phone, the steps are the same: on the **Apps** page, select **Use**, then **Open**.

### Coding agents

OpenIDEA finds the coding agents this account can run by their command names, such as `claude` for Claude Code and `codex` for Codex. Install the [Claude Code](/en/deploy/claude_code) or [Codex](/en/deploy/codex) module on the same system and enable it for this account. OpenIDEA then lists it when you create a task.

These agents read this account's Claude Code and Codex settings. In the account form under **Available accounts**, turn on **AI tools use the hub's gateway** for the two tools. The tasks in OpenIDEA then use the [AI gateway](/en/hub/ai_gateway) too. OpenIDEA can also set a provider of its own, under **Settings › Agents › Providers**, and new tasks then use that provider.

### Desktop program

The desktop program is installed on the agent's system itself. Open it at that computer, or through [Remote desktop](/en/deploy/remote_desktop) when you are away from it. On Linux, open the system's app menu and find **OpenIDEA**; on Windows, open the Start menu or use the **OpenIDEA** shortcut on the desktop; on macOS, open the Applications folder and open **OpenIDEA**.

![The Linux app menu with OpenIDEA boxed in red](/guide/en/deploy_openidea_45_desktop_menu.webp "Find OpenIDEA in the app menu")
![The window of the OpenIDEA desktop program](/guide/en/deploy_openidea_46_desktop_window.webp "OpenIDEA desktop")

Each account that opens the desktop program keeps its own settings in its `~/.openidea`. The desktop program does not appear on the client's **Apps** page.

## Share

OpenIDEA's web service can generate a link with [App share](/en/share/web_share), and the other person opens it in a browser without installing anything.

1. In the panel sidebar, select **Services**, find the **OpenIDEA (lab)** row, and select **Share**.

   ![The Services page with the Share button of the OpenIDEA (lab) row boxed in red](/guide/en/deploy_openidea_12_services_share.webp)

1. In the dialog, enter a **Name** that helps you identify the share; the other person does not see it. The yellow notice under it says that the other person uses this app as this account. **Expires** defaults to 7 days, and you can choose another option before you select **Generate link**. Select **Copy** right away, send the link, then select **Done**; after the dialog closes, the panel no longer shows the link.

   ![The share dialog with the Name field boxed in red](/guide/en/deploy_openidea_13_share_dialog.webp "Enter a name")
   ![The completed share dialog with the Generate link button boxed in red](/guide/en/deploy_openidea_14_share_generate.webp "Select Generate link")
   ![The share dialog showing the link and a QR code, with the link row boxed in red](/guide/en/deploy_openidea_15_share_link.webp "Select Copy")

The other person opens the link without signing in, lands in OpenIDEA, and uses the same account as you.

## Risks and limits

The other person can open the terminal and have the coding agents run commands, which read and write this account's files. Send the link only to people you trust.

A development server you start in OpenIDEA does not appear in the client. To use one, declare it as [Add an existing service](/en/deploy/services) describes.

## Settings

Apart from enabling accounts, the following settings can stay at their defaults:

| Setting                                  | Where                                  | Purpose                                                                                                          |
| ---------------------------------------- | -------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| **Enabled accounts**                     | **Configure** on the tab               | Each selected account runs one instance of the web service                                                       |
| Component checkboxes                     | After **Automatic update**             | Tick or clear **Web service** and **OpenIDEA desktop**, and the agent installs or uninstalls that component      |
| **Update**, **Install another version…** | Under the tab's state                  | Change the version; for the steps, see [Change the version](/en/deploy/on_a_machine#change-the-version)          |
| **AI tools use the hub's gateway**       | Account form in **Available accounts** | The Claude Code or Codex row turned on makes that agent use the [AI gateway](/en/hub/ai_gateway) inside OpenIDEA |
| Providers                                | OpenIDEA's **Settings**                | A provider set under **Agents › Providers** serves the tasks you create after it                                 |

## Uninstall

On the **OpenIDEA** tab, select **Uninstall**. The dialog states that each account's settings and project data in `~/.openidea` stay, and so do the projects themselves. Select **Uninstall** to confirm.

![The OpenIDEA tab with the Uninstall button boxed in red](/guide/en/deploy_openidea_50_uninstall.webp "Select Uninstall")
![The uninstall dialog with the Uninstall button boxed in red](/guide/en/deploy_openidea_51_uninstall_dialog.webp "Confirm")

If an error appears, see [Troubleshooting](/en/reference/troubleshooting).
