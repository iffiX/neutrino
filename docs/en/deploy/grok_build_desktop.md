---
title: "One-click deploy Grok Build Desktop"
description: "Neutrino Hub installs xAI's Grok Build desktop editor, formerly Cursor, in one click on Windows, macOS or Linux, for every account of the system."
---

# Grok Build Desktop

Formerly called Cursor, Grok Build Desktop is xAI's desktop code editor. Neutrino Hub installs one copy for the whole system, and every account of the system opens it from the app menu.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

Grok Build Desktop is a plain program: it runs only while you have it open, and has no start or stop. Its source is **Upstream**, and its tab shows the **No digest** chip, because xAI publishes no checksum for its install files; see [App sources and kinds](/en/deploy/app_kinds#no-digest). It is xAI's proprietary software, and xAI's terms govern its use. The command-line Grok Build is a separate module; see [Grok Build](/en/deploy/grok_build).

## Supported systems

| System            | Architecture         | First Neutrino Hub version |
| ----------------- | -------------------- | -------------------------- |
| Linux             | amd64, arm64         | 0.7.8                      |
| Windows           | amd64, arm64         | 0.7.8                      |
| macOS 12 or later | Apple silicon, Intel | 0.7.8                      |

Grok Build Desktop installs only on a system with a desktop. On a Linux server without one, its card is grey.

## Install

1. Open the panel in a browser, sign in, and select the system to install on in the lower half of the sidebar.
1. In the **Module configuration** area, select **+ Add module**. In the dialog, select the **Grok Build Desktop** card, then select **Close** after the card is highlighted.

   ![The module list with the Add module button boxed in red](/guide/en/deploy_grok_build_desktop_01_add_module.webp "Select + Add module")
   ![The Add module dialog with the Grok Build Desktop card boxed in red](/guide/en/deploy_grok_build_desktop_02_catalog.webp "Select Grok Build Desktop")
   ![The Grok Build Desktop card highlighted, with the Close button boxed in red](/guide/en/deploy_grok_build_desktop_03_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **Grok Build Desktop** row in the list on the left, and its tab opens on the right. Select **Install**, and the tab lists every step.

   ![The module list with the Grok Build Desktop row boxed in red](/guide/en/deploy_grok_build_desktop_04_tab.webp "Select Grok Build Desktop")
   ![The Grok Build Desktop tab showing not installed, with the Install button boxed in red](/guide/en/deploy_grok_build_desktop_05_install.webp "Select Install")
   ![The tab showing installing, with every step listed](/guide/en/deploy_grok_build_desktop_06_installing.webp "Installing")

1. The agent downloads the install file from xAI: an AppImage on Linux, a disk image on macOS, and an installer on Windows. On Windows the system runs the installer without a window, into `C:\Program Files\cursor\`. The file is a few hundred MB, so this usually takes a few minutes. When the tab shows **ready**, the install is complete. As a plain program, Grok Build Desktop has no **Start** or **Stop** on its tab.

   ![The tab showing ready](/guide/en/deploy_grok_build_desktop_07_installed.webp)

On a Windows computer where you already installed Grok Build for the whole computer, the module installs no copy of its own and uses yours. Its version is then locked to the one you installed, the automatic update skips it, and uninstalling the module leaves your copy installed. A Grok Build installed for one account alone is left as it is, and the module installs its own copy beside it.

## Use

Grok Build Desktop is installed on the agent's system itself. Open it at that computer, or through [Remote desktop](/en/deploy/remote_desktop) when you are away from it. On Linux, open the system's app menu and find **Grok Build**; on Windows, open the Start menu and find **Grok Build**; on macOS, open the Applications folder and open **Grok Build**.

![The Linux app menu with Grok Build boxed in red](/guide/en/deploy_grok_build_desktop_45_desktop_menu.webp "Find Grok Build in the app menu")
![The window of Grok Build Desktop](/guide/en/deploy_grok_build_desktop_46_desktop_window.webp "Grok Build Desktop")

On the first open, sign in to your xAI account as the window shows. Grok Build Desktop does not use the hub's AI gateway; it uses the account you sign in with inside it. Each account keeps its settings and extensions in its own `~/.cursor`.

## Share

Grok Build Desktop has no web page, so [App share](/en/share/web_share) cannot generate a link for it. To write code in a browser and share it, install [VSCodium](/en/deploy/vs_codium) or [OpenIDEA](/en/deploy/openidea).

## Risks and limits

Grok Build Desktop has an updater of its own, and Neutrino Hub leaves it on. To move to a version the panel lists, use **Install another version…**.

## Settings

Grok Build Desktop has no accounts and no options to configure.

| Setting                                  | Where                 | Purpose                                                                                                 |
| ---------------------------------------- | --------------------- | ------------------------------------------------------------------------------------------------------- |
| **Update**, **Install another version…** | Under the tab's state | Change the version; for the steps, see [Change the version](/en/deploy/on_a_machine#change-the-version) |

## Uninstall

On the **Grok Build Desktop** tab, select **Uninstall**, then confirm in the dialog. The dialog states that each account's settings and extensions in `~/.cursor` stay, and so do its projects.

![The uninstall dialog of Grok Build Desktop, with the Uninstall button boxed in red](/guide/en/deploy_grok_build_desktop_14_uninstall_dialog.webp)

The uninstall removes the shortcut and the module's program folder. On Windows, the agent also runs the uninstaller that Grok Build brings.

If an error appears, see [Troubleshooting](/en/reference/troubleshooting).
