---
description: "微子中樞幫你接好 NetBird，把手機、筆電和家裡的電腦連在一起，沒有公用 IP 也能從外面連上。"
---

# NetBird

NetBird 是把你的裝置組成一個虛擬網路的軟體。中樞和裝置加入同一個虛擬網路，裝置再連線中樞在虛擬網路裡的位址。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.1.0" />

| 免費帳號的額度 | 數值                            |
| -------------- | ------------------------------- |
| 使用者         | 最多 5 個                       |
| 裝置           | 最多 100 台                     |
| 讀取日期       | 2026-12-24，以 NetBird 官網為準 |

開始之前，你要把裝置[加入中樞](/zh-tw/access/join)，並開啟這台裝置的 **虛擬網路** 權限，見[用戶端](/zh-tw/hub/clients)。下面的步驟還會用到一個 netbird.io 帳號和一個 setup key。

只開啟 NetBird 時，中樞不產生[應用程式分享](/zh-tw/share/web_share)的連結。如果你要分享應用程式，再開啟 [SakuraFrp](/zh-tw/access/sakurafrp)。一台裝置同一時間只使用 NetBird、EasyTier 和 [Tailscale](/zh-tw/access/tailscale) 中的一個。在 iPhone 上，你要安裝 NetBird 自己的 App，見 [iOS 應用程式](/zh-tw/access/ios)。

## 建立 setup key

中樞和每個用戶端共用一個 setup key，所以它必須可以重複使用，不限次數。不要使用控制台 **Install NetBird** 頁面提供的 key，因為它只能使用一次。

1. 開啟 netbird.io，註冊並登入，進入控制台。

   ![NetBird 控制台的 Peers 頁，列著兩台裝置](/guide/zh/access_netbird_19_console_home.webp)

1. 在左側欄點選 **Settings**，開啟 **Setup Keys**，再按 **Create Key**。

   ![NetBird 控制台的 Setup Keys 頁，Setup Keys 和 Create Key 以紅框標示](/guide/zh/access_netbird_20_console_keys.webp)

1. 填寫 **Name**，開啟 **Make this key reusable**。**Usage limit** 保持空白，再清空 **Expires in** 裡預設的 7，然後按 **Create Setup Key**。

   ![新增 setup key 的表單，Expires in 預設填著 7](/guide/zh/access_netbird_21_console_key_form.webp)

1. 複製 key，因為它只顯示這一次。

   ![setup key 已建立，只顯示這一次，圖裡的 key 是範例](/guide/zh/access_netbird_22_console_key_once.webp)

## 把中樞加入虛擬網路

1. 在面板左側欄點選 **外部存取**。如果頁面上沒有 **NetBird** 卡片，按 **新增外部存取**，勾選 **NetBird**，再按 **關閉**，見[外部存取：選擇一種方式](/zh-tw/access/ways_in#開啟外部存取)。

1. 開啟 **NetBird** 卡片的 **啟用** 開關，再按 **套用外部存取**。下面會出現 **設定**。**NetBird** 標題旁的 **開啟控制台** 也能開啟 NetBird 的網站。

   ![NetBird 開關已開啟，套用外部存取按鈕以紅框標示](/guide/zh/access_netbird_01_switch.webp "按 套用外部存取")
   ![NetBird 的設定，開啟控制台以紅框標示](/guide/zh/access_netbird_02_console.webp "這裡也能開啟 NetBird 的網站")

1. 把 key 貼到 setup key 輸入框。如果你使用 netbird.io，旁邊的管理端位址（NetBird 管理伺服器的位址）留空，只有自建的 NetBird 才填寫它。再按 **加入**。

   ![Setup key 輸入框以紅框標示](/guide/zh/access_netbird_03_steps.webp "貼上 key")
   ![key 已填寫，加入按鈕以紅框標示](/guide/zh/access_netbird_04_join.webp "按 加入")

1. 等待面板顯示 **已連線**。

   ![NetBird 顯示已連線，拓樸裡連著一台裝置](/guide/zh/access_netbird_06_connected.webp)

各狀態的含義如下。

| 狀態               | 含義                                                      |
| ------------------ | --------------------------------------------------------- |
| **加入中**         | 中樞正在用 key 加入                                       |
| **已連線**         | 中樞已加入虛擬網路                                        |
| **正在連線**       | NetBird 重新啟動後正在重新連線                            |
| **未加入**         | 中樞還沒有加入，或上次的登入已失效，你要用新 key 重新加入 |
| **管理端無法連線** | 中樞無法連線 NetBird 的管理端                             |
| **未執行**         | NetBird 沒有執行                                          |

## 連線用戶端

你不需要在用戶端上填寫 key。

開啟用戶端的 **中樞** 頁，中樞那一行下面顯示 **虛擬網路 NetBird · 未使用**。按這一行的 **配置**，在 **虛擬網路** 下開啟 **使用**，再按 **儲存**。在 Android 上第一次連線時，系統會彈出 **網路連線要求**，按 **確定**。虛擬網路這一行顯示 **已連線** 和位址，就說明連線成功。然後關閉 Wi-Fi，用行動網路再試一次，中樞那一行會顯示 **已連線 · NetBird**。

![設定對話框，虛擬網路下的使用開關以紅框標示](/guide/zh/access_netbird_08_client_connect.webp "開啟 使用")
![中樞那一行顯示已連線 · NetBird，下面顯示虛擬網路 NetBird 已連線和位址](/guide/zh/access_netbird_09_client_connected.webp "顯示 已連線")

如果用戶端要換用 EasyTier 或 Tailscale，先在 **配置** 裡關閉 **使用** 並儲存。等虛擬網路這一行顯示 **未使用** 後，再在 **使用** 旁邊選擇。

## 後續維護

**節點** 一欄列出虛擬網路裡的每台裝置。

**網路** 頁 **開放範圍** 裡這個虛擬網路的開關預設開啟。關閉後，虛擬網路裡的裝置無法連線中樞。

**區域網路路由** 用來存取沒有安裝被控端的裝置，你要在 NetBird 控制台裡新增這些子網，步驟見[存取沒有安裝被控端的裝置](/zh-tw/deploy/without_agent)。

![區域網路路由一欄](/guide/zh/access_netbird_05_routes.webp)

如果你要更換 key，在 **Setup key** 一行按 **取代**，貼上新 key 後按 **儲存**。如果你要刪除已儲存的 key，按 **忘記**，再在對話框裡按 **忘記**。刪除以後、儲存新 key 之前，用戶端無法加入虛擬網路。

如果你要離開，按 **離開**，再在對話框裡按 **離開**。這時只透過 NetBird 連線的裝置無法連線中樞。然後到控制台的 **Peers** 刪除中樞的舊記錄。

## 修改 NetBird 分配的網段

中樞報 `overlay_subnet_overlap`，說 NetBird 的網段和這個系統的網路或另一個虛擬網路重疊時，你要在 NetBird 控制台裡換一個網段。中樞不修改 NetBird 那邊的設定。新帳號的網段預設是在 `100.64.0.0/10` 裡隨機分到的一個 `/16`。

1. 用 owner 或 admin 的帳號登入 NetBird 控制台，只有這兩種角色能改網段。
1. 開啟 **Settings** → **Networks**，在 **Network Range** 裡填一個 IPv4 網段，再儲存。網段最小是 `/28`，要能容下現有的裝置數再多一半，不必在 `100.64.0.0/10` 裡。
1. 儲存後，虛擬網路裡的所有裝置馬上換成新網段的位址。別處寫死了舊位址的規則，比如防火牆規則，你要自己改。

自建的 NetBird 也在同一個位置修改。詳細說明見 [NetBird 的文件](https://docs.netbird.io/manage/settings/networks)。
