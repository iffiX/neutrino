---
description: "微子中樞為 iPhone 提供用戶端，用自己的 Apple ID 簽名安裝一次，出門就能開啟家裡電腦的應用程式、檔案和終端機。"
---

# iOS 應用程式

iOS 應用程式是微子·中樞的 iPhone 用戶端。你用自己的 Apple ID 簽名並安裝一次後，就能在 iPhone 上使用電腦上的應用程式和檔案。

<Facts editions="国际版,国内版" since="0.6.0" />

App 不在 App Store，也不在 TestFlight。你要下載 `.ipa` 檔案，用自己的 Apple ID 簽名後安裝。系統要求是 iOS 16 或更新的版本。

## 安裝

1. 開啟發布頁，可以選擇 [GitHub](https://github.com/iffiX/neutrino/releases/latest) 或 [CNB](https://cnb.cool/iffi-X/neutrino/-/releases)，兩邊的檔案相同。下載 `neutrino-client-<version>-ios.ipa`。

1. 用 USB 線把 iPhone 連到一台 Windows 電腦或 Mac，用 Sideloadly 簽名並安裝。Sideloadly 只有 Windows 和 macOS 版，Linux 電腦上不能執行。在 Windows 上，先從蘋果官網安裝 iTunes，不要用 Microsoft Store 裡的版本。

   開啟 Sideloadly，**iDevice** 裡會顯示連著的 iPhone。把剛下載的檔案拖到左邊的 **IPA** 圖示上，在 **Apple ID** 裡填寫你的 Apple ID，再按 **Start**。按提示輸入 Apple ID 的密碼，手機收到驗證碼時也要輸入。iPhone 顯示是否信任這台電腦時，按 **信任**。進度顯示 100% 後，App 安裝完成。

   ![Sideloadly 的視窗，Start 按鈕以紅框標示，裝置號和 Apple ID 已遮住](/guide/zh/access_ios_02_sideloadly.webp "按 Start")

1. 在 iPhone 上開啟 **設定** → **隱私權與安全性** → **開發者模式**，開啟開關。iPhone 會要求重新啟動，重新啟動後再確認一次。

   ![開發者模式的開關已開啟，開關以紅框標示](/guide/zh/access_ios_03_developer_mode.webp)

1. 第一次開啟 App 時，螢幕會顯示 **不受信任的開發者**，這是因為簽名用的是你自己的 Apple ID。按 **取消**。

   ![不受信任的開發者的提示，開發者名字已打碼](/guide/zh/access_ios_05_untrusted_phone.webp)

1. 開啟 **設定** → **一般** → **VPN 與裝置管理**，在 **開發者 App** 下面點選你的 Apple ID。按 **信任**，再在對話框裡按 **信任**。下面顯示 **微子** 和 **已驗證** 時，這一步就完成了。

   ![設定裡的裝置管理，開發者 App 下面的一行以紅框標示](/guide/zh/access_ios_06_device_management.webp "點選你的 Apple ID")
   ![信任的對話框，信任按鈕以紅框標示](/guide/zh/access_ios_07_trust_dialog.webp "按 信任")
   ![微子這一行顯示已驗證](/guide/zh/access_ios_08_trusted.webp "已驗證")

1. 再開啟 App。如果螢幕顯示 **允許「微子」使用無線資料？**，選擇 **Wi-Fi 與行動網路**。只選 Wi-Fi 時，手機離開無線網路就連不上中樞。

   ![允許微子使用無線資料的提示，無線區域網路與行動網路以紅框標示](/guide/zh/access_ios_09_wireless_data_phone.webp)

1. 按 **加入中樞**，再掃描面板上的 QR 碼，或者把連結貼到下面的輸入框裡，按 **加入**。面板上的步驟見[加入中樞](/zh-tw/access/join)。

   ![加入中樞頁，貼上連結的輸入框以紅框標示](/guide/zh/access_ios_10_join.webp)

免費 Apple ID 的簽名 7 天後到期，手機上同時最多有 3 個這樣的 App，你要在到期前重新簽名。付費 Apple ID 的簽名有效期是一年。升級時，把新的 `.ipa` 簽名後安裝在舊版本上。

## 連線中樞

App 會同時嘗試連線中樞的每個位址，從最先連上的幾個裡選用排在前面的一個，順序見[外部存取：選擇一種方式](/zh-tw/access/ways_in#同時開啟多種方式)。使用 NetBird、EasyTier、Tailscale 以外的方式時，你不用安裝其他軟體。

**中樞** 頁每台中樞一行，從左到右有下面這些按鈕。

- **詳細資訊** 顯示連線、今天的用量、各條通路和效能測試，內容和[桌面用戶端](/zh-tw/access/desktop#詳情)相同。按 **匯出 JSON** 或 **匯出 HTML** 時，系統會開啟儲存位置的選擇框。
- **配置** 只有 **通路**，你可以關閉不想使用的通路，至少要留一條。
- **面板** 在 App 內建的瀏覽器裡開啟面板並自動登入，手機有 **免密碼進入中樞面板** 權限時才有這個按鈕。
- **離開** 要按兩次才生效。

![iPhone 的中樞頁，一行中樞和它的按鈕](/guide/zh/access_ios_11_hub_row.webp)

使用虛擬網路時步驟不同，App 裡沒有虛擬網路這一行。你要在手機上安裝 NetBird、EasyTier 或 Tailscale 自己的 App，並加入同一個虛擬網路。如果中國區 App Store 沒有這些 App，你可以使用美國區帳號。NetBird、EasyTier 或 Tailscale 連線或中斷時，App 會重新嘗試連線。

## 應用程式

按鈕和 [Android 應用程式](/zh-tw/access/android)相同：先按 **使用**，再按 **開啟**。

![iPhone 的應用程式頁，Gitea 這一行的開啟按鈕以紅框標示](/guide/zh/access_ios_20_apps.webp)

**開啟** 會在 App 內建的瀏覽器裡開啟網頁，按左上角的返回箭頭可以關閉這個頁面。入口一直開啟，直到你按 **停止**。

內建瀏覽器的頁面共用一份登入記錄，所以兩個應用程式可能互相登出，這時再按一次 **開啟**。連接埠入口只在 App 顯示在螢幕上時才能使用。

## 檔案

共用不會出現在系統的「檔案」應用程式裡，你要在 App 裡檢視。

1. 在這一行按 **開啟**，進入 App 裡的共用頁。這裡一個畫面顯示一個資料夾。

1. 點檔案可以預覽，再用預覽裡的分享按鈕把它儲存到別處。

1. 右下角的 **+** 裡有 **從「檔案」上傳**、**從「照片」上傳** 和 **新增資料夾**。

   ![共用頁右下角的選單展開，有新增資料夾和兩種上傳](/guide/zh/access_ios_21_share_menu.webp)

每行的選單裡有 **重新命名**、**儲存到「檔案」** 和 **刪除**。一次傳輸一個檔案，其餘檔案顯示 **等待中**，都可以 **取消**。手動宣告的共用第一次要填寫使用者名稱和密碼，再按 **連線**。

## 終端機和桌面

**終端機** 和 **桌面** 的用法與 [Android 應用程式](/zh-tw/access/android)相同。

![iPhone 上開啟的終端機，顯示 lab 的提示字元](/guide/zh/access_ios_22_terminal.webp)

## 切換到其他應用程式後

在 iPhone 上，切換到其他應用程式後，連線只保留約 30 秒，然後全部關閉。你回到 App 時，它會自動重新連線，入口恢復到原來的連接埠。

普通終端機會結束，開啟了 **持久** 或 **共用** 的終端機在你回到 App 後可以繼續連線。正在傳輸的檔案會顯示中斷，這時按 **重試**。如果你在這段時間內回到 App，桌面仍然連線。超過這段時間後，你要重新按 **連線**。

## 設定

修改 **語言** 和 **主題** 後按 **儲存**，語言和桌面用戶端一樣有八種。**關於** 裡的本機顯示 iPhone 這樣的型號，不是你給手機起的名稱。升級時，你要把新的 `.ipa` 簽名後安裝，見[安裝](#安裝)。
