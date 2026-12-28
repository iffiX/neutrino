---
description: "微子中樞在這張表裡列出面板的每個選單和對應的手冊頁。"
---

# 面板選單對照表

面板選單對照表是面板上每個選單名和手冊頁的對應關係。

面板左邊的側欄分兩欄，**中樞** 這一欄是固定的頁面，**被控端** 這一欄是加入中樞的每個系統。

## 中樞一欄

下面的圖用紅框標出每個選單在側欄上的位置。

| 選單         | 英文介面    | 內容                                                                                     | 手冊頁                                                               | 圖                                                                                          |
| ------------ | ----------- | ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| **總覽**     | Dashboard   | 即時傳輸量和被控端計數                                                                   | [總覽](/zh-tw/hub/dashboard)                                         | ![總覽頁，側欄的總覽以紅框標示](/guide/zh/reference_panel_menu_01_dashboard.webp)           |
| **網路**     | Network     | 模式、開放範圍、面板連接埠和連線連接埠                                                   | [網路形態：伺服器、路由器、旁路閘道](/zh-tw/hub/network)             | ![網路頁，側欄的網路以紅框標示](/guide/zh/reference_panel_menu_02_network.webp)             |
| **外部存取** | Access      | 11 種方式，從 **新增外部存取** 加入，每種一張卡片                                        | [外部存取：選擇一種方式](/zh-tw/access/ways_in)                      | ![外部存取頁，側欄的外部存取以紅框標示](/guide/zh/reference_panel_menu_03_overlay.webp)     |
| **代理**     | Proxy       | 出口、分流和 DNS                                                                         | [代理](/zh-tw/hub/proxy)                                             | ![代理頁，側欄的代理以紅框標示](/guide/zh/reference_panel_menu_04_proxy.webp)               |
| **AI**       | AI          | 所有 AI 工具共用的端點、提供者和用量                                                     | [AI 閘道](/zh-tw/hub/ai_gateway)                                     | ![AI 頁，側欄的 AI 以紅框標示](/guide/zh/reference_panel_menu_05_ai.webp)                   |
| **被控端**   | Agents      | 每行一個系統，右上角有 **用連結新增** 和 **用 SSH 新增**                                 | [被控端](/zh-tw/hub/agents)                                          | ![被控端頁，側欄的被控端以紅框標示](/guide/zh/reference_panel_menu_06_agents.webp)          |
| **用戶端**   | Clients     | 上面是 **用戶端** 面板，下面是 **應用程式分享** 面板                                     | [用戶端](/zh-tw/hub/clients)、[應用程式分享](/zh-tw/share/web_share) | ![用戶端頁，側欄的用戶端以紅框標示](/guide/zh/reference_panel_menu_07_clients.webp)         |
| **服務**     | Services    | **應用程式**、**AI**、**檔案**、**終端機**、**遠端桌面** 五節，右上角有 **宣告應用程式** | [加入已有的服務](/zh-tw/deploy/services)                             | ![服務頁，側欄的服務以紅框標示](/guide/zh/reference_panel_menu_08_services.webp)            |
| **認證資訊** | Credentials | **SSH 金鑰**、**登入資訊**、**權杖** 和 **中樞產生的**                                   | [資料和對外連線](/zh-tw/hub/what_it_holds)                           | ![認證資訊頁，側欄的認證資訊以紅框標示](/guide/zh/reference_panel_menu_09_credentials.webp) |
| **設定**     | Settings    | 密碼、備份和版本                                                                         | [設定：備份、更新、密碼](/zh-tw/hub/settings)                        | ![設定頁，側欄的設定以紅框標示](/guide/zh/reference_panel_menu_10_settings.webp)            |

## 被控端一欄

每個加入中樞的系統佔一項，顯示它的名字。點開就是這個系統的頁面，你在這個頁面上安裝應用程式，步驟見[在一個系統上安裝應用程式](/zh-tw/deploy/on_a_machine)。

![一個系統的頁面，側欄的 my-computer 以紅框標示](/guide/zh/reference_panel_menu_11_machine.webp)

這個頁面從上到下分為三部分：**監控**、**模組** 和 **被控端本身**。

| 部分           | 內容                                                     |
| -------------- | -------------------------------------------------------- |
| **監控**       | 執行時間、負載、磁碟、溫度、CPU 和記憶體曲線、處理程序表 |
| **模組**       | **可用帳戶**、**模組設定**                               |
| **被控端本身** | 版本、**更新被控端**、**重新安裝**                       |

## 模組設定裡的分頁

**模組設定** 左邊的每一行是一個應用程式，點開就是它的分頁。分頁標題後面的兩個小標籤是來源和種類，含義見[應用程式的分類](/zh-tw/deploy/app_kinds)。各分頁按下表的順序排列，對應的手冊頁如下。

| 分頁                  | 手冊頁                                                |
| --------------------- | ----------------------------------------------------- |
| **終端機**            | [終端機](/zh-tw/deploy/terminal)                      |
| **SSH 伺服器**        | [SSH](/zh-tw/deploy/ssh)                              |
| **遠端桌面**          | [遠端桌面](/zh-tw/deploy/remote_desktop)              |
| **檔案共用**          | [檔案共用](/zh-tw/deploy/file_share)                  |
| **Gitea**             | [Gitea](/zh-tw/deploy/gitea)                          |
| **Ollama**            | [Ollama](/zh-tw/deploy/ollama)                        |
| **ComfyUI**           | [ComfyUI](/zh-tw/deploy/comfyui)                      |
| **VS Code**           | [VS Code](/zh-tw/deploy/vscode)                       |
| **VSCodium**          | [VSCodium](/zh-tw/deploy/vs_codium)                   |
| **Grok Build 桌面端** | [Grok Build 桌面端](/zh-tw/deploy/grok_build_desktop) |
| **ZCode**             | [ZCode](/zh-tw/deploy/zcode)                          |
| **OpenIDEA**          | [OpenIDEA](/zh-tw/deploy/openidea)                    |
| **CloudCLI**          | [CloudCLI](/zh-tw/deploy/cloudcli)                    |
| **Codeg**             | [Codeg](/zh-tw/deploy/codeg)                          |
| **DeepSeek Harness**  | [DeepSeek Harness](/zh-tw/deploy/dsh)                 |
| **CodeBuddy Code**    | [CodeBuddy Code](/zh-tw/deploy/codebuddy_code)        |
| **Kimi Code**         | [Kimi Code](/zh-tw/deploy/kimi_code)                  |
| **Claude Code**       | [Claude Code](/zh-tw/deploy/claude_code)              |
| **Codex**             | [Codex](/zh-tw/deploy/codex)                          |
| **OpenCode**          | [OpenCode](/zh-tw/deploy/opencode)                    |
| **Grok Build**        | [Grok Build](/zh-tw/deploy/grok_build)                |
| **MiniMax Code**      | [MiniMax Code](/zh-tw/deploy/minimax_code)            |
| **Qoder CLI**         | [Qoder CLI](/zh-tw/deploy/qoder_cli)                  |
| **Copilot CLI**       | [Copilot CLI](/zh-tw/deploy/copilot_cli)              |
| **Gemini CLI**        | [Gemini CLI](/zh-tw/deploy/gemini_cli)                |
| **pi**                | [pi](/zh-tw/deploy/pi)                                |
| **Antigravity CLI**   | [Antigravity CLI](/zh-tw/deploy/agy)                  |
| **思源筆記**          | [思源筆記](/zh-tw/deploy/siyuan)                      |
| **容器**              | [容器](/zh-tw/deploy/containers)                      |
| **Hermes WebUI**      | [Hermes WebUI](/zh-tw/deploy/hermes_webui)            |
| **Ayakaleaf**         | [Ayakaleaf](/zh-tw/deploy/ayakaleaf)                  |
| **AstrBot**           | [AstrBot](/zh-tw/deploy/astrbot)                      |

## 外部存取的卡片

**外部存取** 頁的各張卡片對應的手冊頁如下。

| 卡片                  | 手冊頁                                        |
| --------------------- | --------------------------------------------- |
| **NetBird**           | [NetBird](/zh-tw/access/netbird)              |
| **EasyTier**          | [EasyTier](/zh-tw/access/easytier)            |
| **Tailscale**         | [Tailscale](/zh-tw/access/tailscale)          |
| **自己的 frp 伺服器** | [自己的 frp 伺服器](/zh-tw/access/frps)       |
| **SakuraFrp**         | [SakuraFrp](/zh-tw/access/sakurafrp)          |
| **OpenFrp**           | [OpenFrp](/zh-tw/access/openfrp)              |
| **ChmlFrp**           | [ChmlFrp](/zh-tw/access/chmlfrp)              |
| **SSH 中繼**          | [SSH 中繼](/zh-tw/access/vps)                 |
| **直連**              | [直連](/zh-tw/access/direct)                  |
| **DDNS**              | [DDNS](/zh-tw/access/ddns)                    |
| **Cloudflare Tunnel** | [Cloudflare Tunnel](/zh-tw/access/cloudflare) |

## 窄螢幕和舊名字

在窄螢幕和直向螢幕上，比如手機的瀏覽器，側欄會變成底部一排圖示，只有 **中樞** 這一欄的頁面。要進入一個系統的頁面，先點選 **被控端** 圖示。

![手機寬度的面板，底部一排圖示以紅框標示](/guide/zh/reference_panel_menu_12_phone.webp)

如果你用過 0.5，**裝置** 頁現在叫 **被控端**。**終端機**、**檔案**、**模組** 三頁已刪除，它們都在系統的頁面上。

側欄底部的 **登出** 是一個按鈕，不是頁面。
