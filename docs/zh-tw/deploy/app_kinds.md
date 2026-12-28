---
description: "微子中樞在每個應用程式上標出來源、種類和功能：誰負責安裝和升級，執行幾個執行個體，在命令列、瀏覽器還是桌面上用。"
---

# 應用程式的分類

應用程式的分類是面板在每個模組分頁上顯示的三個小標籤：來源、種類和功能。來源說明由誰負責安裝、升級和解除安裝這份軟體，種類說明它執行幾個執行個體、以誰的身分執行，功能說明你在哪裡用它。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

你在系統頁面的 **模組設定** 裡點選一個模組，分頁的標題後面、執行狀態前面就是這些小標籤。下圖的 **終端機** 顯示 **內建** 和 **帳戶服務**，終端機沒有功能標籤。

![系統頁面的模組設定，終端機分頁的標題後面有兩個小標籤](/guide/zh/deploy_app_kinds_00_page.webp "模組設定")
![終端機分頁的標題，內建以紅框標示，後面是帳戶服務和執行狀態](/guide/zh/deploy_app_kinds_01_chips.webp "來源和種類")

**模組設定** 裡的模組按這個順序排列：終端機、SSH 伺服器、遠端桌面、檔案共用、Gitea、Ollama、ComfyUI、VS Code、VSCodium、code-server、Grok Build 桌面端、ZCode、OpenIDEA、CloudCLI、Codeg、DeepSeek Harness、CodeBuddy Code、Kimi Code、Claude Code、Codex、OpenCode、Grok Build、MiniMax Code、Qoder CLI、Copilot CLI、Gemini CLI、pi、Antigravity CLI、思源筆記、容器、Hermes WebUI、Ayakaleaf、AstrBot。

## 來源

| 來源         | 含義                                                                                   | 模組                                                                                                                                                                                                                                                                                                           |
| ------------ | -------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **內建**     | 隨被控端一起安裝，由被控端負責                                                         | 終端機、SSH 伺服器、遠端桌面                                                                                                                                                                                                                                                                                   |
| **系統**     | 由作業系統負責：透過系統的軟體套件管理器安裝，或者是系統內建的服務。你原來就安裝的也算 | 檔案共用；Linux 上的容器                                                                                                                                                                                                                                                                                       |
| **外部來源** | 中樞從發布方下載，版本由中樞決定                                                       | Gitea、Ollama、ComfyUI、VS Code、VSCodium、code-server、Grok Build 桌面端、ZCode、OpenIDEA、CloudCLI、Codeg、DeepSeek Harness、CodeBuddy Code、Kimi Code、Claude Code、Codex、OpenCode、Grok Build、MiniMax Code、Qoder CLI、Copilot CLI、Gemini CLI、pi、Antigravity CLI、思源筆記；Windows 和 macOS 上的容器 |
| **容器**     | 容器模組的 Podman 拉取的映像檔                                                         | Hermes WebUI、Ayakaleaf、AstrBot                                                                                                                                                                                                                                                                               |

來源是 **系統** 的軟體由系統的軟體套件管理器升級和解除安裝，不管它是不是微子·中樞安裝的。

如果系統上已經有你自己安裝的同名軟體，微子·中樞直接接管它，沒有單獨的來源。系統加入中樞時，被控端只讀取這些軟體，不安裝、不寫檔案、也不改服務。你第一次按這個模組的按鈕時，被控端才開始管理它。種類是 **一般程式** 的應用程式，以及 CodeBuddy Code 和 Kimi Code 例外：模組總是安裝自己的副本，指令排在啟用帳戶的 PATH 最前面，你自己安裝的那一份不受影響，見 [Claude Code](/zh-tw/deploy/claude_code)。Ollama 也不同：在 Windows 和 macOS 上，如果你安裝過 Ollama 官方的 App，安裝 Ollama 模組後，中樞停止這個 App，並關掉它的開機自動啟動，解除安裝模組後恢復，見 [Ollama](/zh-tw/deploy/ollama)。

在 Windows 上，如果你自己給整台電腦安裝過 VSCodium、OpenIDEA 或 Grok Build 桌面端，模組不再安裝自己的那一份，直接使用你的。這時版本鎖定在你安裝的版本，**安裝另一個版本…** 只列出這一個版本，自動更新也跳過它；解除安裝模組時，你安裝的那一份保留。

## 種類

| 種類         | 含義                                                                                           | 模組                                                                                                                                      |
| ------------ | ---------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| **系統服務** | 整個系統執行一個執行個體，以模組自己的服務帳戶、root 或 SYSTEM 執行，或者在容器裡執行          | 遠端桌面、檔案共用、容器、Ollama、ComfyUI、Gitea、Hermes WebUI、Ayakaleaf、AstrBot                                                        |
| **帳戶服務** | 每個啟用的帳戶各執行一個執行個體，以這個帳戶的身分執行                                         | 終端機、SSH 伺服器、VS Code、VSCodium、code-server、OpenIDEA、CloudCLI、Codeg、DeepSeek Harness、CodeBuddy Code、Kimi Code、思源筆記      |
| **一般程式** | 沒有啟動和停止，你執行它時才執行，以你的身分執行。它可以是命令列程式，也可以是帶視窗的桌面程式 | Claude Code、Codex、OpenCode、Grok Build、MiniMax Code、Qoder CLI、Copilot CLI、Gemini CLI、pi、Antigravity CLI、Grok Build 桌面端、ZCode |

終端機、SSH 伺服器和遠端桌面由被控端執行，分頁上沒有 **啟動** 按鈕，也照樣顯示種類。

## 功能

功能標籤說明你在哪裡用這個應用程式。一個標籤裡列出它有的幾項，順序固定：**命令列** · **網路應用** · **桌面端**。一項都沒有的應用程式不顯示這個標籤。

| 功能         | 含義                                                                       | 模組                                                                                                                                                                       |
| ------------ | -------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **命令列**   | 模組把指令放進每個啟用帳戶的 PATH，你在終端機裡輸入指令執行                | Claude Code、Codex、OpenCode、Grok Build、MiniMax Code、CodeBuddy Code、Qoder CLI、Copilot CLI、Gemini CLI、pi、Antigravity CLI、Kimi Code                                 |
| **網路應用** | 模組發布一個 HTTP、HTTPS、TCP 或 UDP 入口，用戶端透過微子·中樞開啟或連線它 | Gitea、Ollama、ComfyUI、VS Code、VSCodium、code-server、OpenIDEA、CloudCLI、Codeg、DeepSeek Harness、CodeBuddy Code、Kimi Code、思源筆記、Hermes WebUI、Ayakaleaf、AstrBot |
| **桌面端**   | 模組安裝一個帶視窗的程式，並在系統的應用程式選單裡放一個捷徑               | VS Code、VSCodium、OpenIDEA、Grok Build 桌面端、ZCode                                                                                                                      |

終端機、SSH 伺服器、遠端桌面、檔案共用和容器沒有功能標籤。它們在用戶端裡各有自己的頁面，不算網路應用程式。

桌面端只能裝在有桌面的系統上。在沒有桌面的 Linux 伺服器上，VS Code、VSCodium 和 OpenIDEA 只裝網頁部分，Grok Build 桌面端和 ZCode 不能安裝。

## 元件

VS Code、VSCodium 和 OpenIDEA 各有兩個元件：一個是 **網頁服務**，另一個是桌面版，在 VS Code 和 VSCodium 上叫 **桌面版**，在 OpenIDEA 上叫 **OpenIDEA 桌面版**。模組分頁上，**自動更新** 後面是每個元件的勾選框。第一次安裝時，系統能裝的元件全部勾選。

- 勾選一個元件，被控端補裝它，已經裝好的另一個元件不動。
- 去掉一個元件，被控端解除安裝它，另一個元件照常執行。至少要留一個元件勾著。
- 系統不能裝的元件，勾選框是灰色的。
- 去掉 **網頁服務** 後，**啟用的帳戶** 裡的帳戶都變成灰色，不能勾選，因為沒有網頁可以給帳戶用。

## 無校驗值

分頁上的 **無校驗值** 說明發布方沒有公佈安裝檔案的檢查碼，被控端無法核對下載到的檔案和發布方的是否一致。目前只有 Grok Build 桌面端有這個小標籤。

## 不再支援

**不再支援** 是黃色的標記，說明微子·中樞不再維護這個模組。目前只有 code-server，它從 0.7.8 起由 VSCodium 代替。這個標記出現在三個地方：

- 新增模組的對話框裡，模組卡片的右上角，執行狀態的左邊。
- **模組設定** 的清單裡，執行狀態圓點的左邊，是一個警告符號。
- 模組分頁上，執行狀態的左邊。

已經安裝的副本照常執行，可以啟動、停止和解除安裝，微子·中樞不會自動解除安裝它。新安裝、換版本、自動更新、勾選元件和啟用新帳戶都不能再做。

## 只能升級

有些應用程式的分頁上還有第三個小標籤 **只能升級**：Gitea、Ayakaleaf、AstrBot、Codeg、CloudCLI、OpenCode 和 DeepSeek Harness。這些應用程式的資料升級後不能退回舊版本，所以 **安裝另一個版本…** 的清單裡，比目前版本舊的版本是灰色的，不能選。

## 安裝檔案的類型

被控端按安裝檔案的類型放置軟體，一共有七種。面板上不顯示這些類型。

| 類型         | 檔案格式                                      | 被控端的處理                                                                                 | 使用的模組                                                                                                                                                                                                                          |
| ------------ | --------------------------------------------- | -------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 壓縮檔       | `tar_gz`、`zip`；Linux 上 Ollama 的 `tar_zst` | 解壓縮到模組的程式目錄，設為唯讀。Linux 上 Ollama 的 `tar_zst` 由系統的 zstd 解壓縮          | VS Code、VSCodium、code-server、OpenIDEA 的網頁服務、Codeg 的伺服器端、Linux 上的思源筆記、Ollama、Claude Code、Codex、OpenCode、Kimi Code、Copilot CLI、Gemini CLI、pi、Antigravity CLI，以及要用 Node.js 的應用程式內建的 Node.js |
| 安裝套件     | Windows 的 `msi` 和 `inno`、macOS 的 `pkg`    | 放進模組的程式目錄，再交給系統的安裝程式靜默安裝；解除安裝時執行它內建的解除安裝程式         | Windows 上的 VSCodium 桌面版、OpenIDEA 桌面版和 Grok Build 桌面端；Windows 和 macOS 上的容器                                                                                                                                        |
| 磁碟映像     | macOS 的 `dmg`、Windows 的 `nsis`             | 從裡面取出程式，複製到模組的程式目錄，設為唯讀，映像裡的程式不執行                           | macOS 上的 OpenIDEA 桌面版、Grok Build 桌面端和 ZCode；Windows 上的 ZCode；Windows 和 macOS 上的思源筆記                                                                                                                            |
| 虛擬機器映像 | `tar_zst`、`raw_zst`                          | 中樞下載後原樣放進模組的程式目錄，交給 Podman 建立虛擬機器                                   | Windows 和 macOS 上的容器                                                                                                                                                                                                           |
| 容器映像檔   | `image`                                       | 由系統上的 Podman 從映像檔儲存庫拉取                                                         | Hermes WebUI、Ayakaleaf、AstrBot                                                                                                                                                                                                    |
| 單一程式檔案 | `binary`、Linux 的 `appimage`                 | 保持發布方的原始檔案，加上執行權限。AppImage 啟動時自己解壓縮到暫存目錄，不需要系統支援 FUSE | Gitea；Linux 上的 OpenIDEA 桌面版、Grok Build 桌面端和 ZCode                                                                                                                                                                        |
| npm 套件     | `npm`                                         | 以帳戶的身分用 npm 安裝到帳戶的資料目錄                                                      | CloudCLI、DeepSeek Harness、CodeBuddy Code、Grok Build、MiniMax Code、Qoder CLI                                                                                                                                                     |

OpenIDEA 的網頁服務由中樞準備：中樞從發布檔案裡取出伺服器端和網頁前端，打成壓縮檔發給被控端。中樞對每個版本只做一次，第一次安裝時要多等十幾秒。

## 安裝位置

模組的程式目錄和帳戶的資料目錄在每個系統上的位置如下，`<module>` 是模組的名稱。

| 目錄           | Linux                                     | macOS                                                         | Windows                                        |
| -------------- | ----------------------------------------- | ------------------------------------------------------------- | ---------------------------------------------- |
| 程式目錄       | `/var/lib/neutrino/agent/<module>/`       | `/Library/Application Support/Neutrino/agent/state/<module>/` | `%ProgramData%\Neutrino\agent\state\<module>\` |
| 帳戶的資料目錄 | `~/.local/share/neutrino/agent/<module>/` | `~/Library/Application Support/Neutrino/agent/<module>/`      | `%LOCALAPPDATA%\Neutrino\agent\<module>\`      |

有幾種情況的位置不同：

- **單一程式檔案：** Gitea 在 Linux 上放在 `/usr/local/bin/`，在 macOS 和 Windows 上放在模組的程式目錄。AppImage 放在模組的程式目錄。新版本整個替換舊檔案。
- **容器映像檔：** 放在 Podman 自己的儲存裡，不放進模組的程式目錄。Linux 上是 root 的儲存，Windows 和 macOS 上是 Podman 虛擬機器裡的儲存。
- **一般程式：** 程式放在模組的程式目錄。Grok Build、MiniMax Code、Qoder CLI 例外，npm 把它們安裝到每個帳戶的資料目錄。被控端把程式所在的目錄排到啟用帳戶的 PATH 最前面，見 [Claude Code](/zh-tw/deploy/claude_code) 的「設定」一節。
- **安裝套件：** 系統的安裝程式把程式裝到它自己的位置。Podman 的位置是：Windows 上 `C:\Program Files\Podman\`；macOS 上 `/opt/podman/`。Windows 上其他幾個的位置是：VSCodium `C:\Program Files\VSCodium\`；OpenIDEA `C:\Program Files\OpenIDEA\`；Grok Build 桌面端 `C:\Program Files\cursor\`。
- **桌面端的捷徑：** Linux 上放進系統的應用程式選單，macOS 上放在「應用程式」資料夾，Windows 上放在每個帳戶都能看到的開始選單。捷徑指向模組程式目錄裡的程式。

在一個系統上安裝應用程式的步驟見[在一個系統上安裝應用程式](/zh-tw/deploy/on_a_machine)。
