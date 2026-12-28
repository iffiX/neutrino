---
description: "微子中樞一條指令就能裝在 Linux、Windows 或 macOS 上，按網頁精靈設定好，就能一鍵部署應用程式，手機掃描 QR 碼隨時連回來。"
---

# 安裝中樞

中樞是安裝在電腦上的程式，面板是它的網頁。

你要執行一條指令，再完成設定精靈，這台電腦上就有了面板。以後安裝應用程式、把手機加入中樞，都在面板上操作。

你要選擇一台能一直開機的電腦，因為這台電腦關機後，手機和其他裝置都無法使用上面的應用程式。你要確保這台電腦能連上網際網路，並且你有它的管理員權限。安裝過程不需要註冊帳號。

## 支援的系統

| 系統                                                    | 架構              | 開始支援的微子·中樞版本 |
| ------------------------------------------------------- | ----------------- | ----------------------- |
| Debian 12、Ubuntu 22.04、64 位元樹莓派 OS，或更新的版本 | amd64、arm64      | 0.1.0                   |
| Fedora、RHEL 9、AlmaLinux 9、Rocky 9，或更新的版本      | amd64、arm64      | 0.1.0                   |
| Arch、EndeavourOS、Manjaro                              | amd64             | 0.1.0                   |
| Windows 10 1809 或更新的版本                            | amd64             | 0.5.0                   |
| macOS 13 或更新的版本                                   | Apple 晶片、Intel | 0.5.0                   |

## 執行安裝指令

1. 在這台電腦上開啟終端機。在 Linux 上開啟「終端機」程式，在 macOS 上開啟「應用程式」裡「工具程式」下的「終端機」，在 Windows 上從開始選單搜尋並開啟 PowerShell，不用選擇「以系統管理員身分執行」。

1. 複製下面的指令，貼到終端機裡，再按 Enter 鍵。如果你在中國大陸，選擇國內版，下載速度更快。國內版不具備代理和旁路閘道。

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

1. 腳本請求管理員權限時，授權一次。在 Linux 和 macOS 上，終端機提示你輸入登入這台電腦的密碼，輸入時螢幕上不顯示字元，輸完按 Enter 鍵。在 Windows 上，系統彈出授權框。選「是」後，腳本在新開啟的視窗裡繼續執行，後面的操作都看這個新視窗。

1. 等待腳本執行完成。腳本會自動選擇這台電腦對應的安裝套件，下載後核對檢查碼，再安裝。這一步不需要你操作。如果終端機顯示 `Waiting up to 300 seconds`，說明另一個程式正在使用系統的套件管理器，腳本會在它結束後繼續。

1. 終端機顯示出一個以 `http://` 開頭、帶 `?token=` 的位址時，就安裝好了。電腦有幾個網路埠，終端機就顯示幾個位址。

   ```text
   Installed neutrino-hub_0.6.0_amd64.deb
     The hub's service asks the same questions in a browser at:

       http://192.168.1.20:8080/?token=<wizard-token>

   NEUTRINO ─────────────────────────────────────
   ...
     Press Enter to begin:
   ```

最後一行是 `Press Enter to begin:`。這時不要按 Enter 鍵，因為按 Enter 鍵後會改成在終端機裡回答問題。讓終端機保持開啟，然後到瀏覽器裡操作。

## 完成設定精靈

按 **開始設定這個系統** 之後，精靈一共 7 個畫面。每個畫面按 **下一步** 前進，按 **返回** 回到上一個畫面。在最後一個畫面確認之前，精靈不寫入系統。

精靈和面板在你的螢幕上預設是深色的，下面的圖換成了淺色，便於檢視，按鈕和文字都相同。

1. 在瀏覽器裡開啟終端機顯示的位址。你要複製整行，包括 `?token=` 後面的部分。你可以在這台電腦上開啟，也可以在同一個網路裡的另一台電腦上開啟。開啟後，在第一個畫面按 **開始設定這個系統**。如果瀏覽器語言不是中文，這個按鈕顯示 **Set this box up**，下一個畫面可以更換語言。

   如果頁面顯示 **這個系統正等待設定**，說明位址缺少後面的權杖。回到終端機，複製整行再開啟一次。

   下一個畫面是 **語言**。點選擇框，選擇 **繁體中文**，再按 **下一步**。

   ![精靈的第一個畫面，開始設定的按鈕以紅框標示](/guide/zh/hub_install_02_wizard_start.webp "按 開始設定這個系統")
   ![語言選擇框展開，简体中文以紅框標示](/guide/zh/hub_install_03_language.webp "選擇 繁體中文，再按 下一步")

1. 在 **面板密碼，以及保險庫通關密語** 這個畫面設定面板密碼和保險庫通關密語，再按 **下一步**。

   - **面板密碼** 用來登入面板，至少 8 個字元。下面的 **再輸入一次** 填寫相同的內容。
   - **保險庫通關密語** 至少 16 個字元，要混用小寫字母、大寫字母、數字和符號，同樣輸入兩次。你要記下來，因為還原備份時要輸入它。如果你忘了通關密語，就無法還原備份裡的金鑰。
   - 讓 **面板使用 HTTPS** 保持關閉，以後可以在[設定：備份、更新、密碼](/zh-tw/hub/settings)頁開啟。

   下一個畫面是 **這個系統用來做什麼？**。選擇 **伺服器**，再按 **下一步**。伺服器模式不改變這台電腦的網路，筆電和桌機都選擇它。清單裡的其他選項只在 Linux 上提供，這裡用不到。這些選項的說明見[網路形態：伺服器、路由器、旁路閘道](/zh-tw/hub/network)。

   ![兩個密碼都填好，下一步按鈕以紅框標示](/guide/zh/hub_install_05_passwords.webp "設定兩個密碼，按 下一步")
   ![選擇用途這個畫面，伺服器以紅框標示](/guide/zh/hub_install_06_mode_server.webp "選擇 伺服器，按 下一步")

1. **用哪些網路埠？** 這個畫面不用修改，直接按 **下一步**。這裡列出了這台電腦的網路埠，**本機經此上網** 標出它連上網際網路使用的網路埠。只有 **面板連接埠** 的 8080 或 **HTTPS 連接埠** 的 443 已有程式佔用時，你才要更換數字，兩個連接埠不能相同。

   下一個畫面是 **透過代理連外**。讓 **在這裡設定** 保持關閉，再按 **下一步**。以後需要時，可以在[代理](/zh-tw/hub/proxy)頁設定。

   ![用哪些網路埠這個畫面，下一步按鈕以紅框標示](/guide/zh/hub_install_07_network.webp "不用修改，按 下一步")
   ![透過代理連外這個畫面，下一步按鈕以紅框標示](/guide/zh/hub_install_08_exit.webp "保持關閉，按 下一步")

1. 在 **你在這個系統上的帳戶** 這個畫面，**帳戶** 裡已經選好一個帳戶，通常是你平時登入這台電腦的帳戶。你選的帳戶就是這個系統的預設帳戶，之後不能更改，終端機和各個應用程式都以它執行。確認後按 **下一步**。在 Windows 上，你還要在 **密碼** 裡填寫這個帳戶登入 Windows 的密碼。如果你平時用 PIN 登入，這裡也要填寫密碼，不填 PIN。

   ![帳戶這個畫面，下一步按鈕以紅框標示](/guide/zh/hub_install_12_account.webp "確認帳戶，按 下一步")

   按 **下一步** 時，中樞先測試這個帳戶能不能登入。測試沒有通過時，精靈停在這個畫面，下面顯示原因，比如 Windows 不接受這個密碼。

1. 在 **就緒** 這個畫面核對你的選擇，**預設帳戶** 一行是上一個畫面選的帳戶。再按一次 **開始設定這個系統**。按下後，中樞才開始寫入。頁面變成 **正在設定**，逐步列出正在執行的操作，綠點表示這一步已完成。你不用操作，等待設定完成。

   ![就緒這個畫面列出全部選擇，開始設定按鈕以紅框標示](/guide/zh/hub_install_13_ready.webp "核對後按 開始設定這個系統")
   ![正在設定，逐步顯示進度](/guide/zh/hub_install_10_configuring.webp "等待設定完成")

   如果頁面顯示 **有一步失敗了，輸出在終端機裡**，回到剛才的終端機檢視輸出，再檢視[疑難排解](/zh-tw/reference/troubleshooting)。

1. 看到 **這個中樞已設定好**，中樞就安裝好了。頁面幾秒後自動轉到面板，你也可以直接按 **開啟面板**。

   ![這個中樞已設定好，開啟面板按鈕以紅框標示](/guide/zh/hub_install_11_done.webp)

## 登入面板

1. 在 **面板密碼** 裡填寫你剛才設定的密碼，再按 **登入**。

   ![登入頁，面板密碼輸入框以紅框標示](/guide/zh/hub_install_12_login.webp "填寫面板密碼")
   ![密碼已填好，登入按鈕以紅框標示](/guide/zh/hub_install_13_login_press.webp "按 登入")

1. 進入 **總覽** 頁，就登入成功了。左側欄下半部分的 **被控端** 一欄裡有這台電腦的名字，前面的綠點表示它在線上。精靈已經把這台電腦加入中樞，你不用另外安裝。

   ![登入後的總覽頁](/guide/zh/hub_install_14_dashboard.webp)

以後要開啟面板，在瀏覽器裡輸入終端機顯示的位址，去掉 `?token=` 和後面的部分，比如 `http://192.168.1.20:8080`。

如果你忘了位址，在這台電腦上執行 `sudo nhub open --print`。如果登入頁顯示 **多次失敗後已鎖定。**，執行 `sudo nhub unlock`。在 Windows 上，這兩條指令都在管理員 PowerShell 裡執行，並去掉 `sudo`。

## 手動安裝

如果你不想執行腳本，可以自行下載安裝套件。

1. 開啟發布頁，可以選擇[國際版](https://github.com/iffiX/neutrino/releases/latest)或[國內版](https://cnb.cool/iffi-X/neutrino/-/releases)，下載這台電腦對應的 `.deb`、`.rpm`、`.pkg.tar.zst`、`.pkg` 或 `.msi`。檔名以 `neutrino-hub` 開頭。
1. 安裝這個檔案。在 Debian 系上執行 `sudo apt install ./<file>`，在 RHEL 系上執行 `sudo dnf install ./<file>`，在 Arch 系上執行 `sudo pacman -U <file>`，在 macOS 和 Windows 上按兩下檔案。
1. 在 Linux 上執行 `sudo nhub setup`，在 macOS 和 Windows 上開啟 **Neutrino Hub**。然後按上面的步驟完成設定精靈。

不要用 `dpkg -i` 和 `rpm -i`，因為它們不安裝相依套件。在 RHEL 系上，你要先啟用 EPEL 軟體來源。安裝腳本會自動啟用；如果你手動安裝，要自己啟用。
