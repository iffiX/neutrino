---
description: "Neutrino Hub marks each app with its source, kind and capabilities: who installs and updates it, how many copies run, and where you use it."
---

# App sources and kinds

The source, the kind and the capabilities of an app are the chips the panel shows on every module tab. The source says who installs, upgrades and uninstalls the software. The kind says how many copies run and as whom, and the capabilities say where you use the app.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

On a system's page, select a module in **Module configuration**. The chips follow the tab's title, before the running state. In the following picture, **Terminal** shows **Built-in** and **Account service**; Terminal has no capabilities chip.

![The Module configuration area of a system's page, with two chips after the Terminal tab's title](/guide/en/deploy_app_kinds_00_page.webp "Module configuration")
![The Terminal tab's title, with Built-in boxed in red, then Account service and the running state](/guide/en/deploy_app_kinds_01_chips.webp "Source and kind")

The modules in **Module configuration** appear in this order. First come Terminal, SSH server, Remote desktop, File share, Gitea, Ollama and ComfyUI. The editors come next: VS Code, VSCodium, code-server, Grok Build Desktop, ZCode and OpenIDEA. CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code and Kimi Code follow them. The command-line programs follow: Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi and Antigravity CLI. Last are SiYuan, Containers, Hermes WebUI, Ayakaleaf and AstrBot.

## Source

| Source        | Meaning                                                                                                                                             | Modules                                                                                                                                                                                                                                                                                                             |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Built-in**  | Installed with the agent, which manages it                                                                                                          | Terminal, SSH server, Remote desktop                                                                                                                                                                                                                                                                                |
| **System**    | Managed by the operating system: installed through its package manager, or a service the system includes. Software you installed earlier counts too | File share; Containers on Linux                                                                                                                                                                                                                                                                                     |
| **Upstream**  | The hub downloads it from the publisher and decides the version                                                                                     | Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, Grok Build Desktop, ZCode, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, SiYuan; Containers on Windows and macOS |
| **Container** | An image that Podman in the Containers module pulls                                                                                                 | Hermes WebUI, Ayakaleaf, AstrBot                                                                                                                                                                                                                                                                                    |

The system's package manager upgrades and uninstalls software whose source is **System**, whether or not Neutrino Hub installed it.

If the system already has software of the same name that you installed yourself, Neutrino Hub takes it over, and it has no separate source. When the system joins the hub, the agent only reads this software and leaves its files and services unchanged. The agent starts managing it the first time you select a button of this module. The apps of the **Program** kind, CodeBuddy Code and Kimi Code are exceptions: the module always installs its own copy and puts its command first on the enabled accounts' PATH, and your own copy stays as it is; see [Claude Code](/en/deploy/claude_code). Ollama's official app that you installed yourself on Windows or macOS is handled differently too: after you install the Ollama module, the hub stops the app and turns off its start at sign-in, until you uninstall the module; see [Ollama](/en/deploy/ollama).

On Windows, a VSCodium, OpenIDEA or Grok Build Desktop you installed yourself for the whole computer stays yours. The module installs no copy of its own and uses yours, and its version is locked to the one you installed: **Install another version…** lists only that version, and the automatic update skips it. Uninstalling the module leaves your copy installed.

## Kind

| Kind                | Meaning                                                                                                                             | Modules                                                                                                                                    |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| **System service**  | One copy runs for the whole system, as the module's own service account, as root or SYSTEM, or in containers                        | Remote desktop, File share, Containers, Ollama, ComfyUI, Gitea, Hermes WebUI, Ayakaleaf, AstrBot                                           |
| **Account service** | One copy runs for each enabled account, as that account                                                                             | Terminal, SSH server, VS Code, VSCodium, code-server, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, SiYuan       |
| **Program**         | Has no Start or Stop, and runs only when you run it, as you. It is a command-line program, a desktop program with a window, or both | Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Grok Build Desktop, ZCode |

The agent runs Terminal, SSH server and Remote desktop, so their tabs have no **Start** button, and they still show their kind.

## Capabilities

The capabilities chip says where you use an app. One chip lists every capability the app has, always in this order: **Command line** · **Network app** · **Desktop**. An app with none of them shows no capabilities chip.

| Capability       | Meaning                                                                                                             | Modules                                                                                                                                                                  |
| ---------------- | ------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Command line** | The module puts its command on the PATH of each enabled account, and you run it by typing the command in a terminal | Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, CodeBuddy Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Kimi Code                               |
| **Network app**  | The module publishes an HTTP, HTTPS, TCP or UDP entry, which a client opens or connects to through Neutrino Hub     | Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, SiYuan, Hermes WebUI, Ayakaleaf, AstrBot |
| **Desktop**      | The module installs a program with a window and puts a shortcut to it in the system's app menu                      | VS Code, VSCodium, OpenIDEA, Grok Build Desktop, ZCode                                                                                                                   |

Terminal, SSH server, Remote desktop, File share and Containers have no capabilities chip. Each of them has its own page in the client, and none counts as a network app.

A desktop program installs only on a system with a desktop. On a Linux server without one, VS Code, VSCodium and OpenIDEA install their web part alone, and Grok Build Desktop and ZCode cannot be installed.

## Components

VS Code, VSCodium and OpenIDEA each have two components. One is **Web service**. The other is the desktop program, called **Desktop app** in VS Code and VSCodium and **OpenIDEA desktop** in OpenIDEA. On the module's tab, a checkbox for each component follows **Automatic update**, and the first install ticks every component the system can install.

- When you tick a component, the agent installs it and leaves the other component as it is.
- When you clear a component, the agent uninstalls it, and the other component keeps running. At least one component stays ticked.
- A component the system cannot install has a grey checkbox.
- With **Web service** cleared, every account under **Enabled accounts** turns grey and cannot be ticked, because no web page is left to give the accounts.

## No digest

The **No digest** chip on a tab means the publisher gives no checksum for the install file. The agent therefore cannot check that the downloaded file is the publisher's. Grok Build Desktop is the one module with this chip.

## Obsolete

**Obsolete** is a yellow mark on a module that Neutrino Hub no longer maintains. code-server is the one such module: VSCodium replaces it from 0.7.8 on. The mark appears in three places:

- In the Add module dialog, at the top right of the module's card, left of its running state.
- In the **Module configuration** list, as a warning sign left of the running-state dot.
- On the module's tab, left of the running state.

A copy installed earlier keeps running, and you can still start, stop and uninstall it; Neutrino Hub never uninstalls it on its own. A new install, a version change, the automatic update, a component change and a newly enabled account are all refused.

## Upgrade only

The tabs of Gitea, Ayakaleaf, AstrBot, Codeg, CloudCLI, OpenCode and DeepSeek Harness show a third chip, **Upgrade only**. After an upgrade, the data of these apps cannot go back to an older version. In the **Install another version…** list, versions older than the installed one are therefore grey and cannot be selected.

## Install file types

The agent places software according to the type of its install file, and the panel does not show these types.

| Type                  | File format                                    | What the agent does                                                                                                                                                 | Modules                                                                                                                                                                                                                                         |
| --------------------- | ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Archive               | `tar_gz`, `zip`; `tar_zst` for Ollama on Linux | Unpacks it into the module's program folder and makes it read-only; the system's zstd unpacks Ollama's `tar_zst` on Linux                                           | VS Code, VSCodium, code-server, OpenIDEA's web service, the Codeg server, SiYuan on Linux, Ollama, Claude Code, Codex, OpenCode, Kimi Code, Copilot CLI, Gemini CLI, pi, Antigravity CLI, and the Node.js that each app built on Node.js brings |
| Installer package     | `msi` and `inno` on Windows, `pkg` on macOS    | Puts it in the module's program folder, then passes it to the system's installer, which runs without a window; an uninstall runs the uninstaller the package brings | the desktop programs of VSCodium, OpenIDEA and Grok Build Desktop on Windows; Containers on Windows and macOS                                                                                                                                   |
| Disk image            | `dmg` on macOS, `nsis` on Windows              | Takes the program out, copies it into the module's program folder and makes it read-only; the program inside the image does not run                                 | OpenIDEA's desktop program, Grok Build Desktop and ZCode on macOS; ZCode on Windows; SiYuan on Windows and macOS                                                                                                                                |
| Virtual machine image | `tar_zst`, `raw_zst`                           | Downloaded by the hub and placed unchanged in the module's program folder, where Podman creates the virtual machine from it                                         | Containers on Windows and macOS                                                                                                                                                                                                                 |
| Container image       | `image`                                        | Pulled from a registry by Podman on the system                                                                                                                      | Hermes WebUI, Ayakaleaf, AstrBot                                                                                                                                                                                                                |
| Single program file   | `binary`; `appimage` on Linux                  | Keeps the publisher's original file and adds execute permission. An AppImage unpacks itself to a temporary folder when it starts, so the system needs no FUSE       | Gitea; OpenIDEA's desktop program, Grok Build Desktop and ZCode on Linux                                                                                                                                                                        |
| npm package           | `npm`                                          | Installed with npm, as the account, into the account's data folder                                                                                                  | CloudCLI, DeepSeek Harness, CodeBuddy Code, Grok Build, MiniMax Code, Qoder CLI                                                                                                                                                                 |

The hub prepares OpenIDEA's web service itself. It takes the server and the web front end out of OpenIDEA's release files and packs them into an archive for the agent. The hub does this one time for each version, so the first install takes some ten seconds longer.

## Install locations

The module's program folder and the account's data folder are in these places on each system, where `<module>` is the module's name:

| Folder                | Linux                                     | macOS                                                         | Windows                                        |
| --------------------- | ----------------------------------------- | ------------------------------------------------------------- | ---------------------------------------------- |
| Program folder        | `/var/lib/neutrino/agent/<module>/`       | `/Library/Application Support/Neutrino/agent/state/<module>/` | `%ProgramData%\Neutrino\agent\state\<module>\` |
| Account's data folder | `~/.local/share/neutrino/agent/<module>/` | `~/Library/Application Support/Neutrino/agent/<module>/`      | `%LOCALAPPDATA%\Neutrino\agent\<module>\`      |

Some types use other locations:

- **Single program file:** Gitea is in `/usr/local/bin/` on Linux, and in the module's program folder on macOS and Windows. An AppImage is in the module's program folder. A new version replaces the old file as a whole.
- **Container image:** in Podman's own storage, outside the module's program folder. On Linux this is root's storage, and on Windows and macOS the storage inside the Podman virtual machine.
- **Program:** in the module's program folder; npm installs Grok Build, MiniMax Code and Qoder CLI into each account's data folder instead. The agent puts the program's folder first in the PATH of each enabled account; see the Settings section of [Claude Code](/en/deploy/claude_code).
- **Installer package:** the system's installer puts the program in a location of its own. Podman is in `C:\Program Files\Podman\` on Windows and in `/opt/podman/` on macOS. On Windows, VSCodium is in `C:\Program Files\VSCodium\`, OpenIDEA in `C:\Program Files\OpenIDEA\` and Grok Build Desktop in `C:\Program Files\cursor\`.
- **A desktop program's shortcut:** in the system's app menu on Linux, in the Applications folder on macOS, and in the Start menu every account sees on Windows. The shortcut opens the program in the module's program folder.

For the steps to install an app on a system, see [Install an app on a system](/en/deploy/on_a_machine).
