---
description: "微子中樞把家裡會變的公用位址自動寫進你的網域，手機和筆電在外面用網域連回家，支援 Cloudflare 等四家 DNS 服務商。"
---

# DDNS

DDNS 是用網域連線中樞的外部存取方式。中樞把公用位址寫進你的網域的 A 記錄和 AAAA 記錄，位址變化後自動更新，裝置透過這個網域連線到中樞。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

中樞支援四家 DNS 服務商：Cloudflare、阿里雲 DNS、騰訊雲 DNSPod 和 Hurricane Electric。連線不經過第三方伺服器，外部網路的訪客也能開啟分享連結。

## 開始之前

- 你的寬頻有公用位址，位址變化也沒有關係。確認方法見[直連](/zh-tw/access/direct)。
- 你在路由器上設定了連接埠轉送，把路由器的一個對外連接埠轉送到中樞的連線連接埠。連線連接埠在面板 **網路** 頁的 **連接埠** 一節，預設是 8443，對外連接埠通常也用 8443。設定方法也在直連那一頁。
- 你有一個網域，它的 DNS 由上面四家中的一家管理。中樞只寫入你指定的一個名稱，比如 `home.example.com`，這個名稱下不能已有 CNAME 記錄。

## 在面板上開啟 DDNS

1. 在面板左側欄點選 **外部存取**，按 **新增外部存取**，勾選 **DDNS**，再按視窗下面的 **關閉**。

   ![新增外部存取的清單，DDNS 以紅框標示](/guide/zh/access_ddns_01_add.webp)

1. 開啟 **DDNS** 卡片的 **啟用** 開關，再按 **套用外部存取**。

   ![DDNS 卡片的啟用開關以紅框標示](/guide/zh/access_ddns_02_enable.webp)

1. 卡片下面出現 **狀態** 和 **設定**，狀態顯示 **未設定**。

   ![狀態一節顯示未設定](/guide/zh/access_ddns_03_status.webp)

## 準備服務商的金鑰

在 **設定** 一節的 **服務商** 裡選擇管理你的網域的那一家，再按下面對應的小節取得金鑰，填到面板上。

![服務商的清單，四家服務商以紅框標示](/guide/zh/access_ddns_10_provider.webp)

### Cloudflare

Cloudflare 使用 API 權杖。這個權杖要有兩項權限：Zone / DNS / Edit，以及 Zone / Zone / Read。

1. 登入 [Cloudflare](https://dash.cloudflare.com/)，開啟使用者設定，在 **API credentials** 下點選 **API tokens**，再按 **Create token**。

   ![API tokens 頁，Create token 按鈕以紅框標示](/guide/zh/access_ddns_30_cloudflare_tokens.webp)

1. **Token name** 填寫 `neutrino`。在 **Policies** 裡保持 **Include** 和 **All zones**，也可以只選你的網域。在搜尋框輸入 `DNS`，勾選 **DNS** 一行的 **Edit** 和 **Zone** 一行的 **Read**。

   ![權限清單，DNS 的 Edit 和 Zone 的 Read 已勾選並以紅框標示](/guide/zh/access_ddns_31_cloudflare_permissions.webp)

1. 按頁面最下面的按鈕建立權杖，複製頁面顯示的權杖。權杖只顯示這一次。

1. 回到面板，**服務商** 選 **Cloudflare**，把權杖貼到 **API 權杖**。

   ![服務商是 Cloudflare，API 權杖一行以紅框標示](/guide/zh/access_ddns_19_cloudflare.webp)

### 阿里雲 DNS

阿里雲使用 RAM 使用者的 AccessKey。這個 RAM 使用者要有 AliyunDNSFullAccess 權限。

1. 登入阿里雲，開啟 **云解析 DNS** 控制台的 **公网权威解析**。如果你的網域不在清單裡，按 **添加域名**（新增網域）。

   ![公網權威解析頁，新增網域按鈕以紅框標示](/guide/zh/access_ddns_20_add_domain.webp)

1. 填寫你的網域，**绑定实例**（繫結執行個體）選 **免费版**，再按 **确定**。如果網域不是在阿里雲註冊的，到註冊商把它的 DNS 伺服器改成阿里雲給出的位址。

   ![繫結執行個體的清單，免費版以紅框標示](/guide/zh/access_ddns_21_free_plan.webp "選擇 免费版")
   ![新增網域的視窗，確定按鈕以紅框標示](/guide/zh/access_ddns_22_domain_confirm.webp "按 确定")

1. 開啟 **RAM 访问控制**（RAM 存取控制）的 **用户**（使用者）頁，按 **创建用户**（建立使用者）。

   ![RAM 的使用者頁，建立使用者按鈕以紅框標示](/guide/zh/access_ddns_23_ram_users.webp)

1. **登录名称**（登入名稱）填寫 `neutrino-ddns`。在 **访问配置**（存取設定）裡勾選 **使用永久 AccessKey 访问**（使用永久 AccessKey 存取），再勾選 **我确认必须创建 AccessKey**（我確認必須建立 AccessKey），然後按 **确定**。阿里雲會發驗證碼到你的手機，完成驗證。

   ![建立使用者的表單，確定按鈕以紅框標示](/guide/zh/access_ddns_24_create_user.webp)

1. 頁面顯示新使用者的兩項金鑰：**AccessKey ID**、**AccessKey Secret**。離開這個頁面以後 Secret 無法再檢視，所以現在就複製這兩項。

   ![建立結果，AccessKey ID 和 AccessKey Secret 已遮住](/guide/zh/access_ddns_25_accesskey.webp)

1. 回到 **用户**（使用者）頁，在 `neutrino-ddns` 這一行按 **新增授权**。

   ![使用者清單，新增授權以紅框標示](/guide/zh/access_ddns_26_grant.webp)

1. 在 **权限策略** 裡搜尋 `AliyunDNSFullAccess`，勾選它，再按 **确认新增授权**。

   ![勾選了 AliyunDNSFullAccess](/guide/zh/access_ddns_27_policy.webp "勾選 AliyunDNSFullAccess")
   ![確認新增授權按鈕以紅框標示](/guide/zh/access_ddns_28_confirm_grant.webp "按 确认新增授权")

1. 回到面板，**服務商** 選 **阿里雲 DNS**，填寫 **AccessKey ID** 和 **AccessKey Secret**。

   ![服務商是阿里雲 DNS，AccessKey ID 一行以紅框標示](/guide/zh/access_ddns_29_aliyun.webp)

### 騰訊雲 DNSPod

DNSPod 使用 CAM 子使用者的 SecretId 和 SecretKey。這個子使用者要有 QcloudDNSPodFullAccess 權限，你的網域也要已經新增到 DNSPod。

1. 登入騰訊雲，開啟 **访问管理**（存取管理）的 **用户列表**（使用者清單），按 **新建用户**（新增使用者），再按 **快速创建**（快速建立）。

   ![新增使用者頁，快速建立以紅框標示](/guide/zh/access_ddns_30_quick_create.webp)

1. 使用者名稱填寫 `neutrino-ddns`，存取方式選擇程式設計存取，使用者權限只保留 QcloudDNSPodFullAccess，然後按 **创建用户**（建立使用者）。

1. 頁面顯示 **成功新建用户**（成功新增使用者）。複製 **SecretId**，再按 **显示**，複製 SecretKey。SecretKey 只在建立時顯示。

   ![成功新增使用者，SecretId 和 SecretKey 已遮住](/guide/zh/access_ddns_31_created.webp)

1. 回到面板，**服務商** 選 **騰訊雲 DNSPod**，填寫 **SecretId** 和 **SecretKey**。

   ![服務商是騰訊雲 DNSPod，SecretId 一行以紅框標示](/guide/zh/access_ddns_39_dnspod.webp)

### Hurricane Electric

Hurricane Electric 的免費 DNS 在 dns.he.net。它不提供列出網域的介面，所以你要先建好記錄，再把記錄的 DDNS 金鑰和完整名稱填到面板上。

1. 登入 [dns.he.net](https://dns.he.net/)，在左側點選 **Add a new domain**。頁面列出 ns1.he.net 到 ns5.he.net，你要到註冊商把網域的 DNS 伺服器改成這五個。

   ![Hurricane Electric 的首頁，Add a new domain 以紅框標示](/guide/zh/access_ddns_40_add_domain.webp)

1. 在 **Domain Name** 填寫網域，再按 **Add Domain!**。你也可以填寫一個已經委派給 Hurricane Electric 的子網域，比如下圖的 `hetest.neutrinohub.net`。

   ![填寫了網域，Add Domain! 以紅框標示](/guide/zh/access_ddns_41_domain_name.webp)

1. 在網域這一行點編輯圖示，再點選 **New A**。

   ![網域清單，編輯圖示以紅框標示](/guide/zh/access_ddns_42_edit_zone.webp "點編輯圖示")
   ![網域的記錄頁，New A 以紅框標示](/guide/zh/access_ddns_43_new_a.webp "點選 New A")

1. **Name** 填寫完整名稱，比如 `home.hetest.neutrinohub.net`。**IPv4 Address** 先填寫 `192.0.2.1`，中樞會改成真實位址。勾選 **Enable entry for dynamic dns**，再按 **Submit**。如果你還要 AAAA 記錄，用 **New AAAA** 在同一個名稱再建一條，同樣勾選這一項。

   ![A 記錄的表單，Enable entry for dynamic dns 以紅框標示](/guide/zh/access_ddns_44_a_record.webp)

1. 在新記錄這一行的 **DDNS** 一列點重新整理圖示，按 **Generate a key**，複製產生的金鑰，再按 **Submit**。

   ![新記錄的 DDNS 圖示以紅框標示](/guide/zh/access_ddns_45_ddns_key.webp "點選 DDNS 圖示")
   ![Generate a key 按鈕以紅框標示](/guide/zh/access_ddns_46_generate_key.webp "按 Generate a key")
   ![金鑰已遮住，Submit 按鈕以紅框標示](/guide/zh/access_ddns_47_key_submit.webp "複製金鑰後按 Submit")

1. 回到面板，**服務商** 選 **Hurricane Electric**，把金鑰填到 **DDNS 金鑰**，**主機名稱** 填寫記錄的完整名稱。

   ![服務商是 Hurricane Electric，主機名稱一行以紅框標示](/guide/zh/access_ddns_49_he.webp)

## 選擇網域並套用

1. 如果服務商是 Cloudflare、阿里雲 DNS 或騰訊雲 DNSPod，先按 **套用 DDNS** 儲存金鑰。**網域名稱** 會列出這個金鑰能管理的網域，選擇你的網域，再在 **子網域名稱** 填寫一個名稱，比如 `home`，下面會顯示 **完整主機名稱**。在 **子網域名稱** 填寫 `@` 表示網域本身。Hurricane Electric 已經填好 **主機名稱**，跳過這一步。

   ![網域的清單，example.com 以紅框標示](/guide/zh/access_ddns_50_zone.webp)

1. **對外連接埠** 填寫路由器轉送的對外連接埠，預設是 8443。**更新 IPv4（A 記錄）** 寫入寬頻的公用 IPv4 位址。**更新 IPv6（AAAA 記錄）** 寫入中樞所在電腦自己的 IPv6 位址，如果這台電腦沒有公用 IPv6 位址，關閉這個開關。然後按 **套用 DDNS**。

   ![填好的設定，套用 DDNS 按鈕以紅框標示](/guide/zh/access_ddns_52_apply.webp)

1. 狀態先顯示 **更新中**，然後變成 **已更新**。**目前 IPv4** 和 **目前 IPv6** 是記錄裡的位址，**用戶端連線位址** 是裝置使用的位址。

   ![狀態顯示已更新，下面是兩個位址和用戶端連線位址](/guide/zh/access_ddns_53_updated.webp)

如果 **網域名稱** 的位置顯示一句權限說明，表示這個金鑰讀不了網域清單。按這句話給金鑰加上權限，再按一次 **套用 DDNS**。

各狀態的含義如下。

| 狀態             | 含義                                                 |
| ---------------- | ---------------------------------------------------- |
| **未設定**       | 金鑰、網域、子網域或主機名稱還沒填，或兩個開關都關閉 |
| **保險庫已鎖定** | 中樞無法讀取儲存的金鑰                               |
| **更新中**       | 設定改動後，第一次更新還沒有完成                     |
| **已更新**       | 記錄裡已經是中樞現在的位址                           |
| **更新失敗**     | 服務商沒有寫入記錄，狀態下面顯示服務商傳回的原因     |

更新失敗時，按原因檢視[疑難排解](/zh-tw/reference/troubleshooting)。

## 驗證連線

已加入的裝置會自動取得這個網域，你不用重新加入。關閉手機的 Wi-Fi，用行動網路開啟用戶端，在中樞那一行按 **詳細資訊**。如果 **各條通路** 裡 DDNS 那一行顯示 **交握完成**，就表示設定成功。

![用戶端詳情的各條通路，DDNS 一行以紅框標示](/guide/zh/access_ddns_60_client_paths.webp)

## 後續維護

- **公用位址變化：** 中樞在 5 分鐘內把新位址寫進記錄，你不用操作。
- **修改連線連接埠：** 修改 **網路** 頁的連線連接埠後，路由器的連接埠轉送也要一起修改。
- **暫停使用：** 關閉卡片的 **啟用**，再按 **套用外部存取**。設定會保留。
- **更換金鑰：** 在金鑰那一行按 **取代** 填寫新金鑰，或者按 **忘記** 刪除它。刪除以後中樞不再更新記錄。
- **不再使用這個網域：** 關閉 DDNS 或刪除金鑰都不會刪除服務商那裡的記錄，你要到服務商的控制台自己刪除。
