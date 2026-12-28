---
title: "One-click deploy ZCode"
description: "Neutrino Hub installs Z.ai's desktop coding agent ZCode in one click on Windows, macOS or Linux, with its models from the hub's AI gateway."
---

# ZCode

ZCode is Z.ai's desktop coding agent: in its window you talk with the AI, and it reads and writes code and runs commands. Neutrino Hub installs one copy for the whole system, and every account of the system opens it from the app menu.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

ZCode is a plain program: it runs only while you have it open, and has no start or stop. Its source is **Upstream**, with its install files from Z.ai's download servers; see [App sources and kinds](/en/deploy/app_kinds). It is Z.ai's proprietary software, and Z.ai's terms govern its use.

## Supported systems

| System            | Architecture         | First Neutrino Hub version |
| ----------------- | -------------------- | -------------------------- |
| Linux             | amd64, arm64         | 0.7.8                      |
| Windows           | amd64, arm64         | 0.7.8                      |
| macOS 13 or later | Apple silicon, Intel | 0.7.8                      |

ZCode installs only on a system with a desktop. On a Linux server without one, its card is grey.

## Install

1. Open the panel in a browser, sign in, and select the system to install on in the lower half of the sidebar.
1. In the **Module configuration** area, select **+ Add module**. In the dialog, select the **ZCode** card, then select **Close** after the card is highlighted.

   ![The module list with the Add module button boxed in red](/guide/en/deploy_zcode_01_add_module.webp "Select + Add module")
   ![The Add module dialog with the ZCode card boxed in red](/guide/en/deploy_zcode_02_catalog.webp "Select ZCode")
   ![The ZCode card highlighted, with the Close button boxed in red](/guide/en/deploy_zcode_03_catalog_ticked.webp "Select Close")

1. After the dialog closes, select the **ZCode** row in the list on the left, and its tab opens on the right. Select **Install**, and the tab lists every step.

   ![The module list with the ZCode row boxed in red](/guide/en/deploy_zcode_04_tab.webp "Select ZCode")
   ![The ZCode tab showing not installed, with the Install button boxed in red](/guide/en/deploy_zcode_05_install.webp "Select Install")
   ![The tab showing installing, with every step listed](/guide/en/deploy_zcode_06_installing.webp "Installing")

1. The agent downloads the install file from Z.ai: an AppImage on Linux, a disk image on macOS, and an installer on Windows. It takes only the program out and copies it into the module's program folder, and the installer itself never runs. When the tab shows **ready**, the install is complete. As a plain program, ZCode has no **Start** or **Stop** on its tab.

   ![The tab showing ready](/guide/en/deploy_zcode_07_installed.webp)

## Use

ZCode is installed on the agent's system itself. Open it at that computer, or through [Remote desktop](/en/deploy/remote_desktop) when you are away from it. On Linux, open the system's app menu and find **ZCode**; on Windows, open the Start menu and find **ZCode**; on macOS, open the Applications folder and open **ZCode**.

![The Linux app menu with ZCode boxed in red](/guide/en/deploy_zcode_45_desktop_menu.webp "Find ZCode in the app menu")
![The window of ZCode](/guide/en/deploy_zcode_46_desktop_window.webp "ZCode")

To have ZCode use the hub's models, open this account's form under **Available accounts** in the panel. Under **AI tools use the hub's gateway**, turn on the **ZCode** row and select **Save**. The ZCode this account opens then uses the models of the [AI gateway](/en/hub/ai_gateway), with no key to enter in ZCode.

![The account form with the ZCode row under AI tools use the hub's gateway boxed in red](/guide/en/deploy_zcode_47_gateway.webp "Turn on the ZCode row")

Each account keeps its settings and sessions in its own `~/.zcode`.

## Share

ZCode has no web page, so [App share](/en/share/web_share) cannot generate a link for it. To use a coding agent in a browser and share it, install [OpenIDEA](/en/deploy/openidea), [CloudCLI](/en/deploy/cloudcli) or [Codeg](/en/deploy/codeg).

## Risks and limits

ZCode runs commands and reads and writes files as this account, as you do yourself in a terminal.

ZCode has an updater of its own, and Neutrino Hub leaves it on. To move to a version the panel lists, use **Install another version…**.

## Settings

The ZCode tab has no accounts and no options to configure; these two settings live elsewhere.

| Setting                                  | Where                                  | Purpose                                                                                                 |
| ---------------------------------------- | -------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| **Update**, **Install another version…** | Under the tab's state                  | Change the version; for the steps, see [Change the version](/en/deploy/on_a_machine#change-the-version) |
| **AI tools use the hub's gateway**       | Account form in **Available accounts** | The **ZCode** row turned on makes this account's ZCode use the [AI gateway](/en/hub/ai_gateway)         |

## Uninstall

On the **ZCode** tab, select **Uninstall**, then confirm in the dialog. The dialog states that each account's settings and sessions in `~/.zcode` stay.

![The uninstall dialog of ZCode, with the Uninstall button boxed in red](/guide/en/deploy_zcode_14_uninstall_dialog.webp)

The uninstall removes the shortcut and the module's program folder.

If an error appears, see [Troubleshooting](/en/reference/troubleshooting).
