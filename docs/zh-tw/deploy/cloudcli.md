---
title: "一鍵部署 CloudCLI"
description: "微子中樞一鍵部署 CloudCLI：給 Claude Code 裝上網頁介面，Windows、macOS、Linux 都支援，手機上也能接著用 AI 程式設計。"
---

# CloudCLI

CloudCLI 是 Claude Code 等 AI 程式設計工具的網頁介面。你可以在手機上透過它讓 AI 工具修改電腦上的程式碼。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

每個帳戶執行一個執行個體。你在哪個帳戶裡使用 CloudCLI，就為哪個帳戶啟用它。如果你要在一個網頁裡使用多種 AI 工具，可以改用 [Codeg](/zh-tw/deploy/codeg)。

## 支援的系統

| 系統    | 架構              | 開始支援的微子·中樞版本 |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64、arm64      | 0.5.0                   |
| Windows | amd64             | 0.5.0                   |
| macOS   | Apple 晶片、Intel | 0.5.0                   |

## 支援多帳戶

CloudCLI 以這個系統的預設帳戶執行，安裝時不用選擇帳戶。如果其他帳戶也要使用，按 **配置**，在 **啟用的帳戶** 裡勾選它，再按 **套用 CloudCLI**，見[新增更多帳戶](/zh-tw/deploy/on_a_machine#新增更多帳戶)。

## 安裝

CloudCLI 內建 Claude Code，你不用另外安裝。開始之前，你要讓它能存取模型。建議的做法是在中樞的 AI 頁新增訂閱或 API 金鑰，再編輯這個帳戶，在 **AI 工具使用中樞閘道** 的 **Coding agent** 下，開啟 **Claude Code**，見 [AI 閘道](/zh-tw/hub/ai_gateway)。CloudCLI 裡的 Codex 跟著 **Codex** 這一行。如果你不用 AI 閘道，要先用你的 Claude 帳號登入一次 Claude Code，比如安裝 [Claude Code](/zh-tw/deploy/claude_code) 模組後在終端機裡執行 `claude`。登入資訊儲存在這個帳戶的 `~/.claude` 裡，CloudCLI 共用它。

CloudCLI 只在下面這些目錄裡尋找 `claude`，官方安裝指令的安裝目錄也在其中。

| 系統    | 目錄                                                           |
| ------- | -------------------------------------------------------------- |
| Linux   | `~/.local/bin`、`~/bin`、`/usr/local/bin`、`/usr/bin`          |
| macOS   | `~/.local/bin`、`~/bin`、`/opt/homebrew/bin`、`/usr/local/bin` |
| Windows | `%APPDATA%\npm`，或這個帳戶 `PATH` 裡的目錄                    |

接下來的步驟都在面板上操作。

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **CloudCLI** 卡片，卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_cloudcli_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，CloudCLI 的卡片以紅框標示](/guide/zh/deploy_cloudcli_02_catalog.webp "勾選 CloudCLI")
   ![CloudCLI 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_cloudcli_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **CloudCLI** 這一行，右邊會顯示它的分頁。按 **安裝**。

   ![模組清單，CloudCLI 這一行以紅框標示](/guide/zh/deploy_cloudcli_04_tab.webp "點選 CloudCLI")
   ![CloudCLI 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_cloudcli_05_install.webp "按 安裝")

1. 分頁會列出每一步。它先安裝內建的 Node.js，這一步很快。分頁變成 **已安裝** 後，按 **啟動**。

   ![分頁顯示安裝中，第一步是安裝 Node.js](/guide/zh/deploy_cloudcli_06_installing.webp "安裝中")
   ![分頁顯示已安裝，啟動按鈕以紅框標示](/guide/zh/deploy_cloudcli_07_installed.webp "按 啟動")

1. 分頁會列出 **為 lab 執行 npm** 這一步，用 npm 為預設帳戶 lab 安裝 CloudCLI。第一次需要幾分鐘到十幾分鐘，取決於網速和這個系統的效能。你可以保持頁面開啟，也可以關閉頁面，這一步會繼續在系統上執行。
1. 步驟都變成綠點後，再等半分鐘左右，分頁變成 **執行中**，這時安裝完成。

   ![分頁顯示執行中，下面列出的步驟都是綠點](/guide/zh/deploy_cloudcli_17_running.webp)

如果 npm 這一步失敗，分頁會顯示原因，比如某個位址無法連線。網路恢復後，再按一次 **啟動** 就會重試。其他情況檢視[疑難排解](/zh-tw/reference/troubleshooting)。

## 使用

開始之前，你要先把手機或電腦加入中樞，見[加入中樞](/zh-tw/access/join)。

開啟用戶端，進入 **應用程式** 頁，找到 **CloudCLI (lab)** 這一行，括號裡是帳戶名稱。按 **使用**，按鈕變成 **配置**、**開啟** 和 **停止**。按 **開啟**。

![用戶端的應用程式頁，使用按鈕以紅框標示](/guide/zh/deploy_cloudcli_40_client_use.webp "按 使用")
![這一行有了本機位址，開啟按鈕以紅框標示](/guide/zh/deploy_cloudcli_41_client_open.webp "按 開啟")

瀏覽器會開啟 CloudCLI，你不用輸入密碼。第一次開啟時顯示英文的設定頁，完成這兩個畫面後就能使用。

1. 第一個畫面是 **Git Configuration**。在 **Git Name** 和 **Git Email** 裡填寫你的名字和電子郵件，它們會寫入這個帳戶的 git 設定。再按 **Next**。

   ![Git Configuration 這個畫面，Git Name 一欄以紅框標示](/guide/zh/deploy_cloudcli_20_git_config.webp "填寫名字和電子郵件")
   ![兩欄都填好了，Next 按鈕以紅框標示](/guide/zh/deploy_cloudcli_21_git_next.webp "按 Next")

1. 第二個畫面是 **Connect Your AI Agents**，列出每個工具是否已登入。這些登入都可以以後再做，直接按 **Complete Setup**。

   ![Connect Your AI Agents 這個畫面，Complete Setup 按鈕以紅框標示](/guide/zh/deploy_cloudcli_22_connect_agents.webp)

進入主頁面後，按下面的步驟把介面換成中文。

1. 按視窗右邊緣的小箭頭，開啟 **Quick Settings**。在 **Language** 裡選擇 **简体中文**。

   ![主頁面，右邊的小箭頭以紅框標示](/guide/zh/deploy_cloudcli_23_home.webp "按小箭頭")
   ![Quick Settings 開啟了，Language 一欄以紅框標示](/guide/zh/deploy_cloudcli_24_language.webp "選擇 简体中文")

1. 介面變成中文，以後開啟也是中文。

   ![主頁面變成了中文](/guide/zh/deploy_cloudcli_25_home_zh.webp)

CloudCLI 裡的專案是系統上的一個資料夾。第一次使用時，你要先建立一個專案。

1. 按左上角的 **+**。在 **工作区路径** 裡填寫資料夾的完整路徑，這裡填寫 `/home/lab/demo`。按 **下一步**。

   ![左上角的加號按鈕以紅框標示](/guide/zh/deploy_cloudcli_26_new_project.webp "按 +")
   ![建立新專案的對話框，工作區路徑一欄以紅框標示](/guide/zh/deploy_cloudcli_27_new_project_path.webp "填寫路徑")

1. 確認路徑沒有寫錯，再按 **创建项目**（建立專案）。專案出現在左邊的清單裡，點選這個專案。

   ![確認這個畫面，建立專案按鈕以紅框標示](/guide/zh/deploy_cloudcli_28_new_project_confirm.webp "按 创建项目")
   ![左邊的清單裡多了 demo，以紅框標示](/guide/zh/deploy_cloudcli_29_project_listed.webp "點選 demo")

1. 右邊會開啟一個新工作階段。在下面的輸入框裡填寫你要 Claude Code 做的事，按 Enter 傳送。右上角還能切換到 **终端**（終端機）、**文件**（檔案）和 **源代码管理**（原始碼管理）。

   ![專案開啟了，下面是輸入框](/guide/zh/deploy_cloudcli_30_project_open.webp)

CloudCLI 1.37.3 會把你發的訊息顯示兩遍，實際只傳送了一次。

使用完後回到用戶端按 **停止**，本機位址隨即關閉。如果瀏覽器提示要登入，回到用戶端再按一次 **開啟**。

手機上的操作相同：在 **應用程式** 頁按 **使用**，再按 **開啟**，應用程式會在手機的瀏覽器裡開啟。

![手機上的 CloudCLI](/guide/zh/access_android_14_browser.webp)

## 分享

CloudCLI 能用[應用程式分享](/zh-tw/share/web_share)產生連結，對方用瀏覽器就能開啟，不用安裝任何軟體。

1. 在面板左側欄點選 **服務**，找到 **CloudCLI (lab)** 這一行，按 **分享**。

   ![服務頁，CloudCLI 這一行的分享按鈕以紅框標示](/guide/zh/deploy_cloudcli_12_services_share.webp)

1. 對話框開啟後，在 **名稱** 裡填寫便於你自己辨識的名稱，對方看不到這個名稱。下面的黃色提示說明，對方會以 lab 的身分使用這個應用程式。**有效期** 預設是 7 天，你可以選擇其他選項。選好後按 **產生連結**。立即按 **複製**，把連結發給對方，再按 **完成** 關閉對話框。對話框關閉後，面板不再顯示這條連結。

   ![分享對話框，名稱一欄以紅框標示，下面有黃色提示](/guide/zh/deploy_cloudcli_13_share_dialog.webp "填寫名稱")
   ![分享對話框填好了，產生連結按鈕以紅框標示](/guide/zh/deploy_cloudcli_14_share_generate.webp "按 產生連結")
   ![分享對話框顯示連結和 QR 碼，連結一行以紅框標示](/guide/zh/deploy_cloudcli_15_share_link.webp "按 複製")

對方開啟連結後不用登入，直接進入 CloudCLI，和你使用同一個帳戶。

![訪客的瀏覽器裡開啟了 CloudCLI](/guide/zh/deploy_cloudcli_16_visitor.webp)

## 注意

對方能看到你的專案和工作階段，使用的也是你的 AI 額度。AI 工具能讀寫這個帳戶的檔案，也能執行指令，對方同樣能做這些操作，所以連結只發給你信任的人。

CloudCLI 左下角可能提示有更新。版本由面板管理，如果要更新，到面板上按 **更新**。

重設或重新安裝微子·中樞後，CloudCLI 會使用新的帳戶資料庫。你的檔案還在電腦上，但新資料庫裡沒有以前的記錄。

## 設定

除了啟用帳戶，下面的設定保持預設即可。

| 設定                          | 位置                    | 作用                                                                  |
| ----------------------------- | ----------------------- | --------------------------------------------------------------------- |
| **啟用的帳戶**                | 分頁的 **配置**         | 每個勾選的帳戶執行一個執行個體，執行個體之間相互獨立                  |
| **更新**、**安裝另一個版本…** | 分頁的狀態下面          | 更換版本，步驟見[換版本](/zh-tw/deploy/on_a_machine#換版本)           |
| **AI 工具使用中樞閘道**       | **可用帳戶** 的帳戶表單 | 開啟的那幾行讓這個帳戶的對應工具使用 [AI 閘道](/zh-tw/hub/ai_gateway) |

## 解除安裝

1. 在 **CloudCLI** 分頁上按 **解除安裝**。

   ![CloudCLI 分頁，解除安裝按鈕以紅框標示](/guide/zh/deploy_cloudcli_50_uninstall.webp)

1. 對話框說明每個帳戶的資料保留在哪個資料夾，解除安裝不會刪除這些資料。確認後按 **解除安裝**。

   ![解除安裝的對話框，說明資料的保留位置，解除安裝按鈕以紅框標示](/guide/zh/deploy_cloudcli_51_uninstall_dialog.webp)

解除安裝後，這個應用程式的分享都會結束。再次安裝時，上次勾選的帳戶仍然保留，按 **啟動** 就會執行。
