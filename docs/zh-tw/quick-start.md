---
description: "微子中樞幾分鐘就能裝好：安裝中樞和 CloudCLI，手機掃描 QR 碼加入，就能在手機上開啟電腦上的 AI 程式設計工作階段。"
---

# 快速上手

你將安裝中樞和 CloudCLI，然後用手機開啟電腦上的 AI 工作階段。

下面以 CloudCLI 為例。CloudCLI 是 Claude Code 的網頁介面。安裝後，你可以在手機上讓電腦上的 Claude Code 修改程式碼。其他應用程式的安裝和使用方式相同。

## 開始之前

你要準備一台能連上網際網路的電腦，系統是 Windows、macOS 或 Linux，並且你有它的管理員權限。這台電腦以後要一直開機，手機才能連線。

你還要準備一部 Android 手機，並讓它和這台電腦連上同一個 Wi-Fi 或路由器。手機使用行動網路時暫時無法連線中樞。完成下面的步驟後，再開啟一種外部存取，見[外部存取：選擇一種方式](/zh-tw/access/ways_in)。如果你的手機是 iPhone，先按 [iOS 應用程式](/zh-tw/access/ios)安裝 App，然後跳過下面下載和安裝 App 的步驟。

## 第一步：安裝中樞

中樞是安裝在電腦上的程式，面板是它的網頁，應用程式都從面板安裝。

### 執行安裝指令

1. 在電腦上開啟終端機。在 Linux 上開啟「終端機」程式，在 macOS 上開啟「應用程式」裡「工具程式」下的「終端機」，在 Windows 上從開始選單搜尋並開啟 PowerShell。

1. 複製下面的指令，貼到終端機裡，再按 Enter 鍵。如果你在中國大陸，選擇國內版，下載速度更快。

   ::: code-group

   ```bash [Linux、macOS]
   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh
   ```

   ```powershell [Windows]
   irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1 | iex
   ```

   ```bash [國內版 Linux、macOS]
   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh
   ```

   ```powershell [國內版 Windows]
   irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1 | iex
   ```

   :::

1. 腳本請求一次管理員權限。在 Linux 和 macOS 上，輸入登入這台電腦的密碼，輸入時螢幕上不顯示字元，輸完按 Enter 鍵。在 Windows 上，系統彈出授權框，選「是」，之後檢視新開啟的視窗。

1. 等待腳本執行完成，終端機會顯示一個以 `http://` 開頭、帶 `?token=` 的網址。如果網址下面還有一行 `Press Enter to begin:`，不要按 Enter 鍵。

   ```text
   Installed neutrino-hub_0.6.0_amd64.deb
     The hub's service asks the same questions in a browser at:

       http://192.168.1.20:8080/?token=<wizard-token>

   NEUTRINO ─────────────────────────────────────
   ...
     Press Enter to begin:
   ```

### 完成設定精靈

1. 複製這一整行網址，在瀏覽器裡開啟，然後按 **開始設定這個系統**。精靈在你的螢幕上是深色的，下面的圖是淺色的，按鈕和文字都相同。下一個畫面是 **語言**，選擇 **繁體中文**，再按 **下一步**。

   ![精靈的第一個畫面，開始設定的按鈕以紅框標示](/guide/zh/hub_install_02_wizard_start.webp "按 開始設定這個系統")
   ![語言這個畫面，下一步按鈕以紅框標示](/guide/zh/hub_install_04_language_next.webp "選擇 繁體中文，按 下一步")

1. 設定 **面板密碼** 和 **保險庫通關密語**，每個都輸入兩次，再按 **下一步**。

   - **面板密碼** 至少 8 個字元，你以後用它登入面板。
   - **保險庫通關密語** 至少 16 個字元，要混用小寫字母、大寫字母、數字和符號。還原備份時要用到它，所以你要記下來。

   ![兩個密碼都填好，下一步按鈕以紅框標示](/guide/zh/hub_install_05_passwords.webp "設定兩個密碼，按 下一步")

1. 在 **這個系統用來做什麼？** 這個畫面選擇 **伺服器**，再按 **下一步**。筆電和桌機都選擇它，你的網路不會發生變化。

   ![選擇用途這個畫面，伺服器以紅框標示](/guide/zh/hub_install_06_mode_server.webp "選擇 伺服器，按 下一步")

1. **用哪些網路埠？** 這個畫面不用修改，直接按 **下一步**。下一個畫面也不用修改，讓 **在這裡設定** 保持關閉，再按 **下一步**。

   ![用哪些網路埠這個畫面，下一步按鈕以紅框標示](/guide/zh/hub_install_07_network.webp "不用修改，按 下一步")
   ![開關保持關閉，下一步按鈕以紅框標示](/guide/zh/hub_install_08_exit.webp "保持關閉，按 下一步")

1. 在 **你在這個系統上的帳戶** 這個畫面，確認 **帳戶** 是你平時登入這台電腦的帳戶，再按 **下一步**。它就是這個系統的預設帳戶，之後不能更改。在 Windows 上，你還要在 **密碼** 裡填寫這個帳戶的登入密碼。如果你平時用 PIN 開機，這裡也要填寫密碼，不是 PIN。

   ![帳戶這個畫面，下一步按鈕以紅框標示](/guide/zh/hub_install_12_account.webp "確認帳戶，按 下一步")

1. 在 **就緒** 這個畫面按 **開始設定這個系統**。頁面變成 **正在設定** 後，等待設定完成。看到 **這個中樞已設定好** 時，按 **開啟面板**。

   ![就緒這個畫面，開始設定的按鈕以紅框標示](/guide/zh/hub_install_13_ready.webp "按 開始設定這個系統")
   ![這個中樞已設定好，開啟面板按鈕以紅框標示](/guide/zh/hub_install_11_done.webp "設定完成後，按 開啟面板")

1. 用剛才設定的面板密碼登入。登入後會進入 **總覽** 頁，這一步就完成了。

   ![密碼已填好，登入按鈕以紅框標示](/guide/zh/hub_install_13_login_press.webp "填寫密碼，按 登入")
   ![登入後的總覽頁](/guide/zh/hub_install_14_dashboard.webp "進入 總覽 頁")

如果精靈顯示錯誤或者你打不開精靈，檢視[安裝中樞](/zh-tw/hub/install)和[疑難排解](/zh-tw/reference/troubleshooting)。

## 第二步：在 AI 閘道裡新增訂閱或 API 金鑰

CloudCLI 透過中樞的 AI 閘道使用模型，所以你不用在電腦上安裝 Claude Code。你可以用 Claude 訂閱登入，也可以新增一個服務商的 API 金鑰，選一種即可。費用由服務商決定。

### 用 Claude 訂閱登入

1. 在面板左側欄點選 **AI**，在 **帳號** 一欄按 **登入**，再在對話框裡選擇 Claude。

   ![AI 頁，帳號一欄的登入按鈕以紅框標示](/guide/zh/hub_ai_gateway_18_accounts.webp "按 登入")
   ![登入訂閱的對話框，列出可選的服務商](/guide/zh/hub_ai_gateway_08_sign_in.webp "選擇 Claude")

1. 對話框會顯示一個網址。按 **複製**，在瀏覽器裡開啟這個網址，用你的 Claude 帳號登入並同意。

1. 登入後，瀏覽器可能顯示頁面無法開啟，這是正常現象。複製網址列的內容，貼到對話框的 **網址列或驗證碼**，再按 **完成登入**。**帳號** 一欄多出一行時，這一步就完成了。

   ![使用 Claude 登入的對話框，有網址和輸入框](/guide/zh/hub_ai_gateway_17_sign_in_step.webp "貼上後按 完成登入")

### 用 API 金鑰

下面以 DeepSeek 為例。其他服務商的填法見 [AI 閘道](/zh-tw/hub/ai_gateway#新增-api-金鑰)。

1. 在面板左側欄點選 **認證資訊**，在 **權杖** 一欄按 **新增權杖**。在 **名稱** 裡填寫 `deepseek`，在 **值** 裡貼上 DeepSeek 給你的 API 金鑰，再按 **儲存權杖**。儲存後，金鑰不再顯示。

   ![認證資訊頁，新增權杖按鈕以紅框標示](/guide/zh/hub_ai_gateway_01_credentials.webp "按 新增權杖")
   ![新增權杖的表單，儲存權杖按鈕以紅框標示](/guide/zh/hub_ai_gateway_02_token_form.webp "填好後按 儲存權杖")

1. 在左側欄點選 **AI**，在 **提供者** 一欄按 **新增提供者**。

   ![AI 頁，新增提供者按鈕以紅框標示](/guide/zh/hub_ai_gateway_03_page.webp)

1. 在 **服務商** 裡選擇 **DeepSeek**，表單會自動填好 **名稱**、**Base URL** 和兩個模型名。

   ![服務商的清單展開，DeepSeek 這一行以紅框標示](/guide/zh/hub_ai_gateway_20_provider_vendor.webp)

1. 在 **API 權杖** 裡選擇剛才儲存的 `deepseek`，再按 **儲存提供者**。

   ![API 權杖的選擇框展開，剛儲存的權杖以紅框標示](/guide/zh/hub_ai_gateway_04_provider_token.webp "選擇剛儲存的權杖")
   ![填好的提供者表單，儲存提供者按鈕以紅框標示](/guide/zh/hub_ai_gateway_05_provider_form.webp "按 儲存提供者")

1. 清單會多出一行。按 **套用提供者**，改動這時才生效。幾秒後重新整理頁面，頁面最上面的 **活動** 下面有一行以模型總數開頭，比如 **正在服務 11 個模型**。這一行出現 **deepseek 2** 時，這一步就完成了。

   ![提供者清單和黃色提示，套用提供者按鈕以紅框標示](/guide/zh/hub_ai_gateway_06_provider_list.webp "按 套用提供者")
   ![活動一欄顯示正在服務的模型，其中 deepseek 2 個](/guide/zh/hub_ai_gateway_09_page_serving.webp "模型總數後面有 deepseek 2")

## 第三步：在面板上安裝 CloudCLI

1. 面板左側欄的下半部分列出了每個加入中樞的系統。按這台電腦的名字，開啟它的頁面。**可用帳戶** 裡已經有你在精靈裡選的帳戶，帶 **預設** 標籤。按這一行的 **編輯**。

   ![左側欄下半部分，這台電腦的名字以紅框標示](/guide/zh/deploy_on_a_machine_01_sidebar.webp "按這台電腦的名字")
   ![系統頁面，帳戶那一行的編輯按鈕以紅框標示](/guide/zh/hub_ai_gateway_19_account_edit.webp "按 編輯")

1. 在 **AI 工具使用中樞閘道** 的 **Coding agent** 分頁裡，開啟 **Claude Code** 這一行的開關，然後按 **儲存**。CloudCLI 裡的 Claude Code 跟隨這一行。

   ![帳戶表單，AI 工具使用中樞閘道開關以紅框標示](/guide/zh/hub_ai_gateway_13_account_switch.webp "開啟開關，按 儲存")

1. 在 **模組設定** 一欄按 **+ 新增模組**。在對話框裡點選 **CloudCLI** 的卡片，卡片亮起表示已選取，再按右下角的 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_cloudcli_01_add_module.webp "按 + 新增模組")
   ![CloudCLI 的卡片亮起，關閉按鈕以紅框標示](/guide/zh/deploy_cloudcli_03_catalog_ticked.webp "點選 CloudCLI，按 關閉")

1. 清單裡會多出 **CloudCLI**，選取它，再按 **安裝**。這一步要下載檔案，頁面上會顯示步驟清單。分頁顯示 **已安裝** 後，按 **啟動**。

   ![CloudCLI 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_cloudcli_05_install.webp "按 安裝")
   ![分頁顯示已安裝，啟動按鈕以紅框標示](/guide/zh/deploy_cloudcli_07_installed.webp "按 啟動")

1. 分頁會列出為你的帳戶執行 npm 的那一步，第一次要幾分鐘到十幾分鐘。步驟都變成綠點後，再等半分鐘左右，分頁顯示 **執行中**，這一步就完成了。CloudCLI 以你在精靈裡選的預設帳戶執行，不用勾選帳戶。

   ![分頁顯示執行中，下面列出的步驟都是綠點](/guide/zh/deploy_cloudcli_17_running.webp)

## 第四步：把手機加入中樞

1. 用手機的相機或微信掃描 QR 碼，下載並安裝 App。

   ![Android 用戶端下載頁的 QR 碼](/home/qr_app.svg)

1. 回到電腦上的面板，在左側欄點選 **用戶端**，再按 **新增用戶端連結**。在 **名稱** 裡填寫「我的手機」，再按 **產生連結**。

   ![用戶端頁，新增用戶端連結按鈕以紅框標示](/guide/zh/access_join_01_clients.webp "按 新增用戶端連結")
   ![填好名稱的對話框，產生連結按鈕以紅框標示](/guide/zh/access_join_02_name.webp "填寫名稱，按 產生連結")

1. 對話框會顯示一個 QR 碼，讓對話框保持開啟。剛才安裝的 App 名字叫 **微子**。在手機上開啟這個 App，在 **中樞** 頁按 **加入中樞**，再按 **允許使用相機**，然後把相機對準面板上的 QR 碼。

   ![對話框裡的連結和 QR 碼](/guide/zh/access_join_03_link.webp "面板上顯示 QR 碼")
   ![手機加入頁，相機對準 QR 碼](/guide/zh/access_android_05_camera_on.webp "用手機相機對準 QR 碼")

1. 手機的 **中樞** 頁上出現你的中樞這一行，並顯示 **已連線 · 區域網路**，這一步就完成了。回到面板，按 **完成** 關閉對話框。

   ![手機中樞頁，已連線](/guide/zh/access_android_07_joined.webp)

## 第五步：在手機上開啟 CloudCLI

1. 在手機底欄按 **應用程式**，找到 **CloudCLI** 加你帳戶名的那一行，按 **使用**。系統請求通知權限時選「允許」，這個通知用來保持背景連線。這一行會多出一個 **開啟** 按鈕。按下這個按鈕，手機瀏覽器就會開啟 CloudCLI。這時已經登入，你不用輸入密碼。

   ![手機應用程式頁，使用按鈕](/guide/zh/access_android_11_use.webp "按 使用")
   ![通知權限的系統對話框](/guide/zh/access_android_12_notify_prompt.webp "選擇 允許")
   ![手機應用程式頁，開啟按鈕](/guide/zh/access_android_13_open.webp "按 開啟")

1. 第一次開啟時顯示英文設定頁。填寫 **Git Name** 和 **Git Email**，再按 **Next**。在 **Connect Your AI Agents** 這個畫面，按 **Complete Setup**。下面的圖拍自電腦瀏覽器，手機上內容相同，排版更窄。

   ![Git Configuration 這個畫面，Git Name 一欄以紅框標示](/guide/zh/deploy_cloudcli_20_git_config.webp "填寫後按 Next")
   ![Connect Your AI Agents 這個畫面，Complete Setup 按鈕以紅框標示](/guide/zh/deploy_cloudcli_22_connect_agents.webp "按 Complete Setup")

1. 進入 CloudCLI 的主頁面後，如果你能開啟電腦上的專案，並能和 Claude Code 對話，就全部完成了。如果你要換成中文，開啟右邊的 **Quick Settings**，在 **Language** 裡選擇 **简体中文**。

   ![CloudCLI 的主頁面，右邊的小箭頭以紅框標示](/guide/zh/deploy_cloudcli_23_home.webp "電腦瀏覽器裡的主頁面")
   ![手機上的 CloudCLI](/guide/zh/access_android_14_browser.webp "手機上的同一頁")

如果你要在外部網路使用，見[外部存取：選擇一種方式](/zh-tw/access/ways_in)。如果你要把應用程式分享給別人，見[應用程式分享](/zh-tw/share/web_share)。
