---
description: "微子中樞按螢幕上的提示和錯誤碼列出每個問題的原因和解決辦法。"
---

# 疑難排解

你可以按螢幕上的提示或錯誤碼，在下面的條目裡查到原因和解決辦法。

條目按介面分組，每條先寫原因，再寫解決辦法。你可以按 Ctrl+F 搜尋螢幕上的文字和錯誤碼。最常見的條目如下。

- [**多次失敗後已鎖定。**](#面板存取和登入)：執行 `sudo nhub unlock`
- [忘記面板密碼](#面板存取和登入)：執行 `sudo nhub reset password`
- [**中樞未回應**](#用戶端-中樞一行)：先確認中樞正在執行，再開啟一種外部存取，見[外部存取：選擇一種方式](/zh-tw/access/ways_in)
- [**中樞金鑰不符**](#用戶端-中樞一行)：中樞重設過，按 **離開**，再用新連結加入
- [`agent_offline`](#通用錯誤)：到那個系統上執行 `sudo nagent status`
- [`download_failed`](#系統頁-安裝、啟動、解除安裝)：檢查那個系統和中樞的網路
- [**這個連結已失效。**](#分享連結)：分享已結束，重新產生一條分享連結

![用戶端的中樞頁，這一行顯示中樞金鑰不符](/guide/zh/reference_troubleshooting_01_untrusted.webp)

## 通用錯誤

### `agent_offline`

你要使用的系統現在沒有連線中樞。

1. 到那個系統上執行 `sudo nagent status`，檢視 `service` 和 `heartbeat` 兩行。
1. 如果服務已停止，執行 `sudo nagent start`。
1. 回到面板，等這個系統上線後，再重新操作。

### `hub_unreachable`

無法連線中樞的連線連接埠，這個連接埠預設是 8443。

1. 確認中樞所在的電腦已開機，再執行 `nhub status`，`transport` 這一行應該顯示 `running`。
1. 如果你不在中樞所在的區域網路，確認 **外部存取** 頁開啟了一種方式。
1. 到 **網路** 頁檢視 **開放範圍**，你使用的網路要開啟。

### `permission_denied`

這個用戶端沒有這類權限，或者權限不包括那個系統。

到面板 **用戶端** 頁，按這一行的 **權限**，開啟對應的權限，再按 **套用權限**。

### `control_unavailable`

中樞正忙，沒有及時回應。這不算失敗，程式會自動重試，你不用操作。

### `result_too_large`

這這個系統傳回的結果超過了一筆記錄最多能裝的 65536 位元組（64 KiB），被控端改為傳回這個代碼。面板顯示 **這個系統傳回的結果超過了一筆記錄最多能裝的 65536 位元組。**

### `vault_locked`

這個系統上沒有保險庫的工作金鑰，所以中樞無法讀取認證資訊。

到 **設定** 頁還原一份備份，並填寫做這份備份時的保險庫通關密語。

## 面板存取和登入

### 瀏覽器打不開面板位址

可能的原因是服務沒有執行、連接埠已修改，或者你的裝置不在開放範圍內。

1. 在中樞所在的電腦上執行 `nhub status`，`web` 這一行應該顯示 `running`。
1. 執行 `sudo nhub open --print`，檢視面板目前的位址。
1. 進入面板後，到 **網路** 頁檢視 **連接埠** 和 **開放範圍**。

### 修改面板連接埠或者切換 HTTPS 後已登出登入

切換會結束所有工作階段，這是正常現象。在重新導向後的新位址重新登入。

### **瀏覽器裡的舊工作階段擋住了這次登入。**

瀏覽器還保留著 HTTPS 連接埠的舊登入記錄。按 **清除舊工作階段**，再登入。

### **多次失敗後已鎖定。**

你連續輸錯了密碼。在中樞所在的電腦上執行 `sudo nhub unlock`，SSH 封禁也會一起解除。

### 忘記面板密碼

面板密碼無法讀取，只能更換。

1. 在中樞所在的電腦上執行 `sudo nhub reset password`。
1. 輸入 `y`，再輸入新密碼。所有人都會登出，之後用新密碼重新登入。

### 忘記保險庫通關密語

用舊通關密語建立的備份無法開啟，執行中的中樞不受影響。

1. 執行 `sudo nhub vault rekey`，設定新通關密語。
1. 到 **設定** 頁下載一份新備份，以後使用這一份。

### `setup_in_progress`

這個中樞的精靈已經在執行。等精靈結束，或者回到精靈頁面繼續操作。

## 面板的 HTTPS 憑證

下面的條目只和面板的 HTTPS 連接埠有關，和裝置連線中樞無關。

### 瀏覽器提示憑證不可信

你還沒有在這台裝置上安裝中樞的憑證。到 **設定** 頁按 **安裝憑證**，按步驟操作，再重新啟動瀏覽器。

### **啟用 HTTPS** 是灰色的，顯示 **先安裝憑證並重新啟動瀏覽器。**

這個瀏覽器不信任中樞的憑證。

1. 到 **設定** 頁按 **安裝憑證**，按步驟操作，再重新啟動瀏覽器。
1. 用 `http://` 位址開啟面板，再按 **啟用 HTTPS**。

### 同一台電腦上 Firefox 顯示警告，Chrome 不顯示

Firefox 有自己的憑證清單，所以你要按 **安裝憑證** 裡 Firefox 的步驟再操作一次。

### 修改設定後每個瀏覽器都顯示警告

有人按過 **重新產生憑證**。這時每台裝置都要重新安裝憑證，再重新啟動瀏覽器。

### 瀏覽器提示憑證屬於其他名稱

網址列的位址不在憑證上，憑證不包含公用位址。改用憑證上列出的名稱或者位址開啟。

### `https_authority_missing`

這個中樞還沒有憑證授權單位，先到 **設定** 頁產生。

### `https_reset_over_https`

只能從 HTTP 位址重新產生憑證。用 `http://` 位址開啟面板，再操作一次。

## 設定頁和精靈

還原備份時，錯誤碼可能以 `backup_` 或 `vault_passphrase_` 開頭。這表示中樞沒有還原任何內容，你的設定保持不變。這一節最後三個錯誤碼出現在更新中樞時。

### `backup_wrong_extension`

你選擇的不是面板匯出的備份檔案。改選面板下載的備份檔案。

### `backup_unrecognized`、`backup_corrupt`

中樞無法辨識這個檔案，或者檔案已經損壞。換一份備份。

### `backup_mode_unavailable`

這個中樞沒有備份裡的網路模式。換一份備份，或者換對應版本的中樞。

### `vault_passphrase_needed`、`vault_passphrase_wrong`

你沒有填寫通關密語，或者通關密語錯誤。填寫做這份備份時的保險庫通關密語。

### 檔案已還原，對話框提示套用未完成

檔案已經還原，但生效的某一步失敗了。按對話框顯示的原因處理，再執行 `sudo nhub apply`。

### `health_gate_failed`

新版本沒有在限定時間內回應，所以中樞已恢復舊版本。檢視日誌找到原因，再更新一次。

### `disk_space_short`

磁碟空間不足，無法儲存新版本。釋放空間後再更新。

### `release_major`

新的大版本不能在面板上直接升級。按升級說明手動操作，比如[從 0.5 升級](/zh-tw/hub/upgrade)。

## 認證資訊頁

### `key_is_public`

你貼上的是公開金鑰。這裡要貼上配對的私密金鑰，也就是不帶 `.pub` 的檔案。

### `key_passphrase_needed`

這個私密金鑰有通關密語保護，你要同時填寫通關密語。

## 被控端頁

### `unsupported_remote_install`

**用 SSH 新增** 只能安裝到 Linux。這時先在那個系統上安裝被控端，再改用 **用連結新增**。

### `key_passphrase_not_stored`

**用 SSH 新增** 或 **重新安裝** 的對話框顯示 **這個金鑰有通關密語保護，中樞打不開它。請在認證資訊頁帶上通關密語新增這個金鑰。** 中樞存著這個金鑰，但沒有它的通關密語。到 **認證資訊** 頁按 **新增金鑰**，貼上私密金鑰並填寫 **金鑰通關密語**，再在對話框裡選擇這條新金鑰。

### `install_credentials_invalid`

那個系統不接受這份登入資訊。核對使用者名稱、金鑰或者密碼。

### `agent_package_missing`

中樞沒有這個平台的被控端安裝套件。到那個系統上用安裝腳本安裝。

### `transport_key_missing`

連線連接埠還沒有就緒。稍後再產生連結。

### `wol_no_mac`

這個系統沒有回報過 MAC 位址，所以無法喚醒。讓它上線一次後，以後就能喚醒。

### `reinstall_failed`、`update_failed`

被控端重新安裝或者更新失敗。到那個系統上重新執行安裝腳本。

## 外部存取頁

這一組是每種外部存取都會遇到的條目。

### **保險庫已鎖定**

這和上面的 `vault_locked` 相同，到 **設定** 頁還原一份備份。

### `overlay_switch_failed`

中樞沒能啟動或停止外部存取的程式，後面顯示原因。按原因處理後，再按一次套用按鈕。

## 外部存取頁：虛擬網路

### `overlay_subnet_overlap`

虛擬網路的網段和另一個虛擬網路重疊，或者和這個系統的網路重疊。修改 EasyTier 的位址，或者到 **網路** 頁修改區域網路位址。NetBird 的網段在它的控制台裡修改，見[修改 NetBird 分配的網段](/zh-tw/access/netbird#修改-netbird-分配的網段)。

### `overlay_range_blocked`

這個虛擬網路的網段和這個系統自己的網路重疊，所以沒有啟動。外部存取頁的 **虛擬網路網段** 表裡，重疊的那一行標著 **重疊**，後面說明去哪裡修改。手動模式的 EasyTier 在設定裡按 **換一個網段**。

### `easytier_range_exhausted`

`10.0.0.0/8` 裡的網段都已經有虛擬網路在用，**換一個網段** 找不到空的。先停用一個不用的虛擬網路，空出一個網段，再按一次。

### `easytier_range_console`

控制台模式的 EasyTier，網段在 EasyTier 控制台裡這個網路的設定中修改，面板上不能換。

### `overlay_route_overlap`

一條虛擬網路路由和這個系統的網路重疊。到管理這個虛擬網路的控制台修改這條路由。

### `overlay_default_route_refused`

控制台向中樞推送了一條預設路由，中樞已經刪除它，始終經由自己的上行網路連上網際網路。你也要到控制台刪除這條路由。

### `overlay_not_integrated`、`overlay_not_supported`

這個中樞的安裝套件裡沒有這種虛擬網路，或者沒有適合這個系統的版本。改用另一種外部存取。

### `overlay_leave_failed`

按 **離開** 時，中樞沒能離開 NetBird 或 Tailscale 的網路，後面顯示原因。按原因處理後，再按一次 **離開**。

### `easytier_config_server_invalid`

控制台位址錯誤。從 EasyTier 控制台重新複製。

### `easytier_invalid`

手動模式下沒有填寫引導節點，至少要填寫一個。

### `easytier_secret_missing`

手動模式下沒有網路密碼，忘記密碼後會出現這種情況。填寫 **網路密碼**，再按 **套用 EasyTier 設定**。

### NetBird 顯示 **未加入**

中樞沒有 NetBird 身分，或者登入已經失效。用新的 setup key 重新加入。

### NetBird 顯示 **管理端無法連線。**

中樞無法連線 NetBird 的管理端。檢查這個系統的上行網路和 DNS。

### NetBird 顯示 **未執行**

NetBird 沒有執行。關閉卡片再開啟，然後按 **套用外部存取**。

### EasyTier 顯示 **還沒有系統加入。**

另一個系統的網路名稱或者密碼不一致。重新複製指令，到那個系統上再執行一次。

### `tailscale_invalid`

**用戶端 ID** 或 **標籤** 的格式不對，或者還沒有填寫 **用戶端金鑰**。從 Tailscale 控制台重新複製用戶端 ID 和金鑰，標籤寫成 `tag:neutrino` 這樣的形式，再按 **儲存 OAuth 用戶端**。

### `tailscale_join_failed`

中樞的 tailscaled 沒能加入 tailnet，後面顯示原因。按原因處理後，再按 **儲存 OAuth 用戶端**。

### Tailscale 顯示 **未設定**（`tailscale_not_configured`）

中樞還沒有加入 tailnet，也沒有儲存完整的 OAuth 用戶端。填寫 **用戶端 ID**、**用戶端金鑰** 和 **標籤**，再按 **儲存 OAuth 用戶端**。

### **OAuth 用戶端遭拒**（`tailscale_oauth_refused`）

Tailscale 不接受這個 OAuth 用戶端。它可能已經刪除，或者沒有寫入 `auth_keys` 的權限。

1. 開啟 Tailscale 控制台的 **Trust credentials**，新增一個 OAuth 用戶端，勾選 `auth_keys` 的寫入權限和你的標籤。
1. 在 **用戶端金鑰** 一行按 **取代**，填寫新的用戶端 ID 和金鑰。
1. 按 **儲存 OAuth 用戶端**，卡片顯示 **已連線** 就恢復了。

### **標籤不被允許**（`tailscale_tag_refused`）

這個 OAuth 用戶端不能分配你填寫的標籤。到 Tailscale 控制台，在 tailnet 原則的 `tagOwners` 裡寫上這個標籤，並把它加到 OAuth 用戶端上，或者把 **標籤** 改成用戶端已有的標籤。再按 **儲存 OAuth 用戶端**。

### **連不上控制伺服器**（`tailscale_unreachable`）

Tailscale 的伺服器沒有正常回應。檢查這個系統的上行網路和 DNS，再按 **儲存 OAuth 用戶端**。

### 無法透過虛擬網路連線中樞

**開放範圍** 裡沒有開啟虛擬網路。到 **網路** 頁開啟它，再按 **套用開放範圍**。

## 外部存取頁：frp

### `frpc_missing`

中樞的安裝套件缺少 frpc。在原來的系統上重新安裝中樞。

### `frps_host_invalid`

**伺服器位址** 既不是 IP 位址，也不是主機名稱。改正後按 **套用自己的 frp 伺服器**。

### 自己的 frp 伺服器顯示 **未設定**

還沒有填寫 **伺服器位址**。填寫後按 **套用自己的 frp 伺服器**。

### `frp_credential_refused`

服務商不接受這個登入資訊。重新複製存取金鑰，或者重新登入。

### `frp_not_signed_in`、**未登入**

你還沒有登入服務商，或者登入已過期。重新登入，見 [OpenFrp](/zh-tw/access/openfrp) 和 [ChmlFrp](/zh-tw/access/chmlfrp)。SakuraFrp 要重新儲存存取金鑰。

### `frp_tunnel_unknown`

選取的通道已經不在帳戶的清單裡。重新整理清單，選擇一條列出的通道。

### `frp_vendor_unreachable`

中樞沒有從服務商取得可用的回覆。檢查中樞的上行網路和 DNS，再試一次。

### `frp_config_unusable`

服務商傳回的設定裡沒有這條通道。到服務商的控制台查詢，再重新整理。

### **已啟用，未連線**

你已經登入，但還沒有選擇通道。選擇一行，再按 **套用通道**。

### **本機連接埠已有程式在使用**

其他程式佔用了本機連接埠。SakuraFrp 使用 18443，OpenFrp 使用 18444，ChmlFrp 使用 18445，自己的 frp 伺服器使用 18446。停止那個程式，關閉卡片再開啟。

### 卡片上的其他紅字

服務商的通道或者伺服器出現問題，見[外部存取：選擇一種方式](/zh-tw/access/ways_in)裡這個服務商的頁面。使用自己的 frp 伺服器時，按下面的紅字處理。

- **節點登入失敗**：伺服器不接受這個權杖，或者要求權杖而你沒有填寫。在 **權杖** 一行按 **取代**，填寫伺服器的 `auth.token`。
- **節點拒絕了通道**：伺服器的 `allowPorts` 不包含 **對外連接埠**。在伺服器上加上這個連接埠，或者換一個連接埠。
- **連不上節點**：伺服器沒有執行，或者防火牆擋住了 **伺服器連接埠**。

## 外部存取頁：SSH 中繼

### `relay_host_invalid`、`relay_account_invalid`

**伺服器** 或 **帳戶** 為空，含有空格，或者以短橫線開頭，帳戶裡還不能有 `@`。伺服器只填寫主機名稱或 IP 位址，帳戶單獨填寫。

### `relay_ssh_missing`

這個系統沒有 OpenSSH 用戶端。安裝 OpenSSH 用戶端，再開啟 SSH 中繼。

### `relay_apply_failed`

中樞沒能套用 SSH 中繼的設定，後面顯示原因。按原因處理後，再按 **套用 SSH 中繼**。

### SSH 中繼顯示 **連線中**

第一次檢查還沒有完成，一分鐘後再檢視。

### SSH 中繼顯示 **未設定**

伺服器、帳戶或者認證資訊沒有填寫。填寫後按 **套用 SSH 中繼**。

### **驗證失敗**

伺服器不接受這個金鑰或者這個密碼。核對伺服器上的 `authorized_keys`，或者核對密碼。

### **伺服器不允許對外監聽**

伺服器拒絕監聽，或者這個連接埠已有其他程式在使用，也可能是中樞自己的舊連線還佔著它。確認 `permitlisten` 的設定，再釋放這個連接埠。在伺服器的 SSH 設定裡加上 `ClientAliveInterval 15`，再加上 `ClientAliveCountMax 3`，然後重新啟動 SSH。伺服器約 45 秒後清掉舊連線。已經卡住時，結束佔著連接埠的那個 sshd 工作階段，或者換一個連接埠。

### **對外連接埠不通**

轉送在執行，但公用位址沒有回應。使用 SSH 中繼時，檢查 `GatewayPorts` 和防火牆。使用自己的 frp 伺服器時，檢查伺服器的防火牆是否放行對外連接埠。使用其他 frp 服務時，到服務商那裡查詢。

### **主機金鑰已變更**

伺服器提供的金鑰已更改。確認你重新安裝過伺服器後，再按 **忘記主機金鑰**。如果你沒有重新安裝過，不要繼續操作。

### **連不上伺服器**

SSH 無法連線伺服器。檢查伺服器是否正在執行，SSH 連接埠是否填寫正確。

## 外部存取頁：直連和 DDNS

### `direct_host_invalid`

**對外位址** 既不是 IP 位址，也不是主機名稱。改正後按 **套用直連**。

### `direct_apply_failed`

中樞沒能套用直連的設定，後面顯示原因。按原因處理後，再按 **套用直連**。

### DDNS 顯示 **未設定**

認證資訊、網域、子網域還沒有填寫完整，或者兩種記錄都沒有勾選。Hurricane Electric 要填寫的是 **主機名稱**。填寫後按 **套用 DDNS**。

### `ddns_subdomain_invalid`

**子網域名稱** 既不是 `@`，也不是主機名稱。只用字母、數字和短橫線，`@` 表示網域本身。

### `ddns_hostname_invalid`

**主機名稱** 不是完整的網域。填寫你在 dns.he.net 建立記錄的完整名字，比如 `home.example.com`。

### `ddns_zone_unknown`

儲存的認證資訊讀不到這個網域。從清單裡選擇一個網域。如果清單裡沒有它，先到服務商那裡給認證資訊加上這個網域的權限，再在認證資訊一行按 **取代**。

### `ddns_provider_unreachable`

服務商沒有正常回應，後面顯示原因。檢查中樞的上行網路和 DNS，再按 **套用 DDNS**。

### `ddns_apply_failed`

中樞沒能套用 DDNS 的設定，後面顯示原因。按原因處理後，再按 **套用 DDNS**。

### DDNS 顯示 **更新失敗**

服務商拒絕了這次更新，卡片上顯示服務商的原話或者中樞的原因。按下面的情況處理後，再按 **套用 DDNS**。

- 服務商拒絕認證資訊，或者認證資訊沒有寫入解析記錄的權限：到服務商那裡給認證資訊加上權限，再按 **取代**。
- 這個名字上已有 CNAME 記錄或者 URL 轉送：中樞不覆蓋它。換一個子網域，或者到服務商那裡刪除它。
- 這個名字上有不止一條同類型的記錄：到服務商那裡只留一條。
- Hurricane Electric 顯示 `badauth`：DDNS 金鑰不對，或者這條記錄沒有勾選 **Enable entry for dynamic dns**。
- Hurricane Electric 顯示 `abuse`：更新太頻繁，一小時後自動恢復。

## 外部存取頁：Cloudflare Tunnel

### `cloudflared_missing`

中樞的安裝套件缺少 cloudflared。在原來的系統上重新安裝中樞。

### `cloudflare_no_token`

還沒有儲存 API 權杖。填寫 **API 權杖**，再按 **套用 Cloudflare Tunnel**。

### **權杖遭拒**（`cloudflare_token_refused`）

Cloudflare 不接受這個 API 權杖，後面顯示 Cloudflare 的原話。

1. 在 Cloudflare 控制台新增一個 API 權杖，給它 Account / Cloudflare Tunnel / Edit、Zone / DNS / Edit、Zone / Zone / Read 三項權限。
1. 在 **API 權杖** 一行按 **取代**，貼上新權杖。
1. 按 **套用 Cloudflare Tunnel**，卡片顯示 **已連線** 就恢復了。

### `cloudflare_zone_unknown`

這個 API 權杖讀不到你選的網域。給權杖加上這個網域的 Zone / Zone / Read 權限，或者從清單裡選擇另一個網域。

### `cloudflare_subdomain_invalid`

**子網域名稱** 裡有不能用的字元。只用字母、數字、短橫線和點。

### **主機名稱已被占用**（`cloudflare_hostname_taken`）

這個主機名稱上已有一條 DNS 記錄，不是中樞建立的，中樞不覆蓋它。換一個子網域。如果那條記錄已經不用，到 Cloudflare 的 DNS 頁面刪除它，再按 **套用 Cloudflare Tunnel**。

### `cloudflare_api_failed`

Cloudflare 拒絕了這個請求，後面顯示的原話常常寫出缺少的權限。核對權杖的三項權限，再試一次。忘記權杖時遇到它，中樞保留全部設定，你可以稍後再按 **忘記**。

### `cloudflare_unreachable`

Cloudflare 沒有回應。檢查中樞的上行網路和 DNS，再試一次。忘記權杖時遇到它，中樞保留全部設定，你可以稍後再按 **忘記**。

### Cloudflare Tunnel 顯示 **未設定**

還沒有儲存 API 權杖，或者還沒有選擇網域和子網域。填寫後按 **套用 Cloudflare Tunnel**。

### Cloudflare Tunnel 顯示 **發生錯誤**

cloudflared 已經結束，卡片上顯示它的最後一行輸出。按這一行處理後，關閉卡片再開啟，然後按 **套用外部存取**。

## 網路頁

### `network_invalid`

**開放範圍** 裡開啟的網路埠，角色是 **停用**。修改它的角色，或者取消開放它。

### `port_out_of_range`

連接埠不在允許的範圍內。改成提示顯示的範圍。

### `port_already_in_use`

頁面顯示 **已被占用**，其他程式正在使用這個連接埠。更換連接埠，或者停止那個程式。連接埠 18443 到 18448 留給外部存取，連線連接埠和面板連接埠都不能用它們。

### `lan_subnet_overlaps`

兩個網路的網段重疊。修改其中一個。

### `dhcp_range_invalid`

DHCP 範圍錯誤。改成這個網段裡的範圍。

### `interface_not_ap_capable`

這個無線網路卡只能加入其他網路。更換網路卡，或者用它加入其他網路。

### `wifi_join_failed`

這個系統無法接入無線網路。核對網路名稱和密碼。

### `resolver_required`、`no_exit_node_enabled`、`xray_refused`

這三個錯誤碼只在出口設定裡出現。`resolver_required` 表示沒有遠端解析器，`no_exit_node_enabled` 表示沒有啟用任何出口，`xray_refused` 後面顯示 xray 的原始輸出。

## 系統頁：安裝、啟動、解除安裝

處理原因後，再按一次原來的按鈕就會重試。

### `download_failed`

所有下載來源都無法提供這個檔案，後面列出了每個下載來源和失敗的原因。

1. 檢查這個系統和中樞能否連上網際網路。
1. 網路恢復後，再按一次剛才的按鈕。

### `no_platform_build`、`module_architecture_unsupported`

這個系統或者架構不能執行這個應用程式。檢視[支援的平台](/zh-tw/reference/platforms)。

### `install_failed`

安裝失敗，後面顯示原因。按原因處理後，再按 **安裝**。

### `install_unconfirmed`

安裝結束，但找不到這個軟體。再按一次 **安裝**。

### `uninstall_unconfirmed`

解除安裝結束，但軟體仍然存在。再按一次 **解除安裝**。

### `module_digest_mismatch`

下載的檔案和檢查碼不符。再按一次。如果仍然失敗，更換網路後再試。

### `package_manager_busy`

其他程式佔用系統的套件管理員已有 5 分鐘，比如系統在自動更新。等更新結束後再按。

### `module_needed`

它依賴的應用程式沒有執行，提示會說明是哪一個。如果提示要按 **安裝**，就按 **安裝**。如果提示要按 **啟動**，就按 **啟動**。兩個應用程式會一起重試。

### `containers_not_applied`

**容器** 無法執行這個應用程式的容器。先處理 **容器** 分頁上的錯誤，再按 **啟動**。

### `module_in_use`

還有應用程式依賴它，提示會說明是哪一個。先解除安裝那個應用程式，再解除安裝它。

### `state_not_settled`

這個應用程式正在套用設定。稍後再按。

### `version_switch_failed`

新版本啟動失敗，已經恢復原來的版本。檢視後面顯示的原因，或者繼續使用原來的版本。

### `version_locked`

這個應用程式的版本是固定的，不能選擇。

如果這個應用程式的版本跟隨系統或者被控端，你不用處理。

如果系統上的這個程式是你自己安裝的，中樞只列出它現在的版本。例如你自己的 Podman 或 Ollama，或者 Windows 上你給整台電腦安裝的 VSCodium、OpenIDEA、Grok Build 桌面端。要讓應用程式換版本，先解除安裝你自己安裝的那一份。

### `apply_failed`

這個系統無法套用這份設定，後面顯示原因。按原因處理後，再按一次。

### `module_obsolete`

這個模組已經不再支援，見[應用程式的分類](/zh-tw/deploy/app_kinds#不再支援)。已經安裝的可以啟動、停止和解除安裝，不能新安裝、換版本、勾選元件或啟用新帳戶。code-server 請換成 [VSCodium](/zh-tw/deploy/vs_codium)。

### `components_empty`

至少要勾選一個元件。要整個去掉這個應用程式，按 **解除安裝**。

### `component_unsupported`、`component_unknown`

這個系統不能安裝這個元件，比如沒有桌面的系統不能裝桌面版。這種元件的勾選框是灰色的。

### `network_app_not_chosen`

這個模組的 **網頁服務** 沒有勾選，所以不能為帳戶啟用。先勾選 **網頁服務**，再啟用帳戶。

### `module_make_failed`

中樞從發布方的檔案裡做 OpenIDEA 的模組檔案時失敗，後面是檔名和原因。檢查中樞所在系統的磁碟空間，再按一次 **安裝**，或者換一個版本。

### 灰色的卡片

這個系統不能執行這個應用程式。檢視[支援的平台](/zh-tw/reference/platforms)。

### **在等系統的套件管理員空出來** 這類等待提示

這不是錯誤，操作正在排隊。等待操作完成。

## 系統頁：帳戶

### `account_unknown`

系統上沒有這個帳戶。更換帳戶，或者先在系統上建立它。

### `account_invalid`

這個名稱在這個應用程式裡不能使用。更換帳戶。

### `account_duplicate`

這個帳戶已經新增過，不用再新增。

### `account_no_profile`

這個 Windows 帳戶從未登入過，而這個應用程式要使用它的主資料夾。用這個帳戶在電腦上登入一次，再按一次原來的按鈕。容器不受這條限制。

### `account_no_login`

這個帳戶沒有登入 shell，或者主資料夾不存在，所以不能登入。在系統上給這個帳戶設定登入 shell、建好主資料夾，或者換一個帳戶。

### `default_account_missing`

這個系統還沒有預設帳戶，所有模組都是灰色的。在 **可用帳戶** 裡新增第一個帳戶，它就是預設帳戶，見[新增第一個帳戶](/zh-tw/deploy/on_a_machine#新增第一個帳戶)。

### `credential_missing`

這個 Windows 帳戶沒有儲存密碼。在 **可用帳戶** 裡按這一行的 **編輯**，填寫 **密碼**。

### `credential_invalid`

Windows 不接受這個密碼，比如密碼已修改。在帳戶表單或者設定精靈裡填寫正確的密碼。

### `account_logon_refused`

這個帳戶已鎖定、已停用或者密碼已過期，後面顯示 Windows 的原始提示。到 Windows 裡處理這個帳戶。

## 系統頁：各個應用程式

### `page_silent`

容器都在執行，但應用程式的頁面 5 分鐘沒有回應。檢查這個連接埠上還有什麼程式在監聽。

### `gitea_git_missing`

Mac 上安裝了 Apple 命令列工具後，Gitea 仍找不到 git。安裝開發者工具或者 Homebrew 的 git，再按 **安裝**。

### `terms_not_accepted`

你還沒有在這個系統上接受微軟的條款。到 **VS Code** 分頁按 **開啟並接受條款**。

### `cloudcli_npm_install_failed`

npm 安裝失敗，後面顯示原因。按原因處理後，再按 **套用 CloudCLI**。

### `dsh_npm_install_failed`、`dsh_install_out_of_memory`

npm 為這個帳戶安裝 DeepSeek Harness 失敗，或者安裝時記憶體用完了，後面顯示原因。按原因處理或騰出記憶體後，再按 **套用 DeepSeek Harness**。

### `grok_build_npm_install_failed`、`grok_build_install_out_of_memory`

npm 為這個帳戶安裝 Grok Build 失敗，或者安裝時記憶體用完了，後面顯示原因。按原因處理或騰出記憶體後，再按一次原來的按鈕。

### `minimax_code_npm_install_failed`、`minimax_code_install_out_of_memory`

npm 為這個帳戶安裝 MiniMax Code 失敗，或者安裝時記憶體用完了。按後面的原因處理或騰出記憶體後，再按一次原來的按鈕。

### `qoder_cli_npm_install_failed`、`qoder_cli_install_out_of_memory`

npm 為這個帳戶安裝 Qoder CLI 失敗，或者記憶體不夠用。處理後面顯示的原因或騰出記憶體，再按一次原來的按鈕。

### `codebuddy_code_npm_install_failed`、`codebuddy_code_install_out_of_memory`

npm 為這個帳戶安裝 CodeBuddy Code 時失敗，或者記憶體用完了。處理原因或騰出記憶體後，再按 **套用 CodeBuddy Code**。

### `dsh_gateway_failed`

被控端沒能改動這個帳戶 `~/.dsh` 裡的閘道設定，後面顯示原因。按原因處理後，編輯這個帳戶。在 **AI 工具使用中樞閘道** 裡開啟 **Coding agent** 分頁，DeepSeek Harness 這一行先關掉再開啟，然後按 **儲存**。

### `cloudcli_native_module_failed`

一個預編譯檔案下載失敗。確認這個系統能存取 GitHub，再按 **套用 CloudCLI**。

### `cloudcli_install_out_of_memory`

npm 安裝時記憶體耗盡。關閉其他程式釋放記憶體，再按 **套用 CloudCLI**。

### `cloudcli_register_failed`

這個 CloudCLI 已經有一個密碼不同的管理員。中樞重設或者重新安裝後，CloudCLI 會自動使用新的資料庫，舊檔案會保留。

### `cloudcli_port_taken`、`code_server_port_taken`、`codeg_port_taken`、`siyuan_port_taken`、`codebuddy_code_port_taken`、`openidea_port_taken`

頁面顯示 **已被占用**，其他程式正在使用這個連接埠。停止那個程式，再按一次。

### `ayakaleaf_setup_failed`

第一次啟動停在某一步，後面顯示是哪一步。按原因處理後，再按 **安裝**。

### `ayakaleaf_guest_failed`

訪客帳戶建立失敗，所以分享顯示 **失敗**。下次套用時會自動重試，你可以檢視後面的原因。

### `share_name_taken`

這個系統已經有同名的共用。新增時遇到它，給新共用換一個名稱。如果同名的是你自己建立的共用，只有微子的這個共用不上線，其他共用照常。給微子的共用換一個名稱，或者修改你自己的共用。

### `share_path_missing`

共用的資料夾不存在，或者被控端讀不到它。新增或修改共用時遇到它，表單什麼都不儲存，改選一個存在的資料夾。如果共用新增以後資料夾才不見，共用會保留，暫時不上線。資料夾回來後，共用會自動上線。如果你不再需要這個共用，按 **移除**，或者取消勾選這個帳戶。

### `share_path_link`

共用的資料夾是一個連結，或者路徑上有連結。改選連結指向的那個資料夾。

### `share_not_served`

在 Windows 和 macOS 上，系統的 SMB 服務拒絕了這個共用，後面是系統給出的原因。其他共用照常。按原因處理後，再按 **套用檔案共用**。

### `user_name_taken`

這個系統已有同名帳戶，這個帳戶不是檔案共用建立的。修改那個帳戶。

### `share_users_unknown`

一個資料夾共用沒有勾選帳戶，所以中樞沒有提供它。給它勾選帳戶，或者移除它。

### `samba_domain_member`

這個系統的 Samba 是網域成員，這樣的系統不能使用檔案共用。

### `samba_hosts_allow_no_loopback`、`samba_interfaces_no_loopback`

Samba 設定排除了本機。在 Samba 設定裡新增 `127.0.0.1` 和 `lo`。

### `reboot_required`

安裝 WSL 要重新啟動電腦。按 **立即重新啟動**，重新啟動後會自動繼續安裝。

### `windows_feature_failed`

Windows 無法開啟 WSL 需要的功能。確認內部版本是 19041 及以上，再按 **安裝**。

### `podman_install_failed`

WSL 或者 Podman 的安裝套件傳回了錯誤。查詢這個結束代碼，再按 **安裝**。

### `machine_account_missing`

這個系統還沒有預設帳戶，容器在 Windows 和 macOS 上要用預設帳戶執行。先新增第一個帳戶，見[新增第一個帳戶](/zh-tw/deploy/on_a_machine#新增第一個帳戶)。

### `machine_image_missing`

虛擬機器映像已遺失。按 **解除安裝**，再按 **安裝**。

### `machine_init_failed`、`machine_set_failed`

Podman 無法建立或者修改虛擬機器。確認電腦韌體裡已開啟虛擬化，再檢視後面的輸出。

### `machine_unreachable`

虛擬機器沒有回應。剛開機時等待 30 秒。如果一直沒有回應，按 **啟動**。

### `machine_cpus_invalid`、`machine_memory_invalid`

填寫的數字超過了電腦實際的數量。改成提示顯示的上限以內。

### `machine_disk_shrink`、`machine_disk_invalid`

磁碟上限小於目前大小，或者在 Windows 上填寫了 0。填寫目前大小或者更大的值。

### `volume_not_shared`

虛擬機器無法存取磁碟區的資料夾。在 Windows 上使用固定磁碟，在 macOS 上使用 `/Users` 下的資料夾，或者改用命名磁碟區。

### `udp_not_forwarded`

你在 Windows 上發布了 UDP 連接埠，Windows 上不支援。改用 TCP 發布。

### `container_name_invalid`、`container_name_duplicate`、`container_name_reserved`

**名稱** 不符合規則、重名，或者以 `neutrino_` 開頭。更換 **名稱**。

### `container_hub_owned`

這個容器由應用程式執行，你要到那個應用程式的分頁裡修改。

### `image_invalid`

**映像檔標籤** 為空，或者含有空格。填寫正確的標籤，比如 `redis:7`。

### `port_mapping_invalid`

**連接埠** 格式錯誤。寫成 `8080:80`，UDP 在後面加 `/udp`。

### `service_invalid`、`service_protocol_none`

**服務** 裡的連接埠錯誤，或者 TCP、UDP 都沒有勾選。每個連接埠保留一行，並勾選協定。

### `volume_invalid`、`environment_invalid`、`command_invalid`

**磁碟區**、**環境變數** 或者 **指令（選填）** 格式錯誤。按提示修改。

### `mirror_invalid`

**鏡像來源** 不是主機名稱。只填寫主機名稱，不帶 `http://`。

### `rdp_takeover_failed`、`rdp_restore_failed`

啟動或者還原 RustDesk 的某一步失敗。按後面的原因處理，再按 **套用遠端桌面**。

### `terminal_account_missing`

這個系統還沒有帳戶，所以終端機沒有啟用的帳戶。先新增第一個帳戶，見[新增第一個帳戶](/zh-tw/deploy/on_a_machine#新增第一個帳戶)。

### `key_missing`

SSH 伺服器沒有中樞產生的金鑰。再按一次 **套用 SSH 伺服器**。

## 服務頁

### `entry_unknown`

按 **開啟** 時，這個應用程式的網頁已經不再發布，比如應用程式已經停止或解除安裝。重新整理頁面，確認這一行還在再按。

### `declared_service_name_invalid`

服務名稱只能用英文字母、數字、空格、`-`、`_` 和 `.`。改一個名稱，再按一次。

### `forward_port_unavailable`

中樞給 **開啟** 用的連接埠 19000 到 19099 都已經有程式在用。關掉不用的應用程式分頁，30 分鐘後閒置的連接埠會自動釋放，再按 **開啟**。

## AI

手機上沒有 AI 頁。

### `gateway_not_serving`、`gateway_no_models`

AI 閘道還沒有可用的模型。先到 **AI** 頁新增提供者，或者登入訂閱。

### `gateway_unreachable`

閘道沒有回應。檢視 **AI** 頁的日誌，在 Linux 上也可以執行下面的指令。

```bash
systemctl status neutrino_hub_cliproxyapi
```

### `gateway_settings_refused`

閘道不接受這些設定。按後面顯示的原因修改。

### `login_expired`

這次登入逾時。重新按 **登入**，儘快完成。

### `quota_read_failed`

按 **重新整理** 時，服務商沒有正常回應，後面的數字是它傳回的狀態碼，0 表示請求沒有到達服務商。帳號一行保留上一次讀到的額度。過一會兒再按 **重新整理**。

### `quota_read_unparsed`

服務商的回應裡讀不出額度，可能是服務商改了格式。帳號一行保留上一次讀到的額度，帳號本身照常使用。

### `quota_read_unsupported`

這種帳號不能讀取額度，比如 xAI 的帳號。

### `price_invalid`、`currency_invalid`

價格要是 0 到 10000 之間的數，最多 6 位小數，輸入價格和輸出價格要一起填寫。幣別只能是美元或人民幣。

### `switch_failed`

cc-switch 無法把工具指向閘道，後面顯示出錯的工具和原因。按原因處理後，把那個工具這一行的開關關掉再開啟。

### `no_exit_hub`

開啟開關時，那個中樞沒有連線。等中樞那一行顯示 **已連線**。

### `no_endpoint`

中樞還沒有給這個用戶端分配金鑰。到 **AI** 頁撤銷它的金鑰，中樞會重新分配。

### `ai_tools_managed`

這台電腦安裝了被控端，由中樞設定。到它的系統頁面，在帳戶表單裡設定。

### 工具無法連線

工具連線的是用戶端的轉送。用戶端關閉後轉送也關閉，所以你要保持用戶端執行。

## 分享連結

### **這個連結不完整。**

複製時連結缺了一部分。重新複製完整的連結。

### **這個連結已失效。**

頁面開啟期間分享已結束。重新產生一條分享連結。

### **中樞已離線。**

無法連線中樞所在的電腦，或者分享已經結束。頁面會自動重試。如果一直顯示這個提示，重新產生一條分享連結。

### **應用程式暫時打不開。**

應用程式所在的系統已離線，或者應用程式已停止。恢復後頁面會自動開啟應用程式。

### **線路較慢，仍在連線…**

線路較慢，頁面仍在連線。如果 30 秒後仍未連線成功，頁面顯示 **中樞已離線。**

### `web_share_entry_invalid`

這個應用程式的頁面不能分享。選擇清單裡的應用程式。

### `web_share_site_invalid`

網站不是 `https://` 網址。改成以 `https://` 開頭的網址。

### `web_share_unknown`

這個分享已經不存在。重新整理頁面。

### `web_share_no_public_address`

能讓外部網路連線的外部存取一種都沒有開啟，中樞不產生分享連結。面板顯示 **先開啟一種公網可達的外部存取：直連、DDNS、frps、SakuraFrp、OpenFrp、ChmlFrp 或 SSH 中繼。** 只開啟 NetBird、EasyTier、Tailscale 或 Cloudflare Tunnel 也是這樣。

1. 開啟自己的 frp 伺服器、SakuraFrp、OpenFrp、ChmlFrp、SSH 中繼、直連或者 DDNS 中的一種，見[外部存取：選擇一種方式](/zh-tw/access/ways_in)。
1. 重新產生分享連結，見[應用程式分享](/zh-tw/share/web_share)。

## 用戶端：中樞一行

帶倒數計時的狀態，倒數到 0 時用戶端會自動重新連線。

### 一直在 **連線中…** 和 **中樞未回應** 之間切換

連結裡的位址都無法連線，比如手機不在中樞所在的區域網路。回到中樞所在的網路，或者連線虛擬網路。

### **中樞未回應 · 5 秒後重試**

這一輪嘗試的位址都沒有連線成功。確認中樞正在執行。如果你不在中樞所在的區域網路，確認開啟了一種外部存取，見[外部存取：選擇一種方式](/zh-tw/access/ways_in)。

### **中樞未上虛擬網路 · 5 秒後重試**

本機在虛擬網路裡，但無法透過虛擬網路連線中樞。到面板檢視這個虛擬網路的狀態和 **開放範圍**。

### **無網路**

本機沒有網路。連上網路後會恢復。

### **中樞金鑰不符 · 60 秒後重試**（`hub_untrusted`）

中樞重設或者重新安裝過，金鑰已更改。

1. 在這一行按 **離開**。
1. 到面板 **用戶端** 頁產生新連結，重新加入。

### **中樞暫停接納 · 60 秒後重試**（`admission_paused`）

失敗的加入過多，中樞暫時不接受新的加入。倒數到 0 時，用戶端會自動重新加入。

### **中樞沒有本機的紀錄**（`binding_unknown`）

中樞的 **用戶端** 頁上沒有這個用戶端。按 **離開**，再用新連結加入。

### **版本太舊 · 更新用戶端**（`protocol_too_old`）

用戶端比中樞舊。安裝新版用戶端，已加入的中樞都會保留。

### **版本太舊**（`protocol_too_new`）

用戶端比中樞新，你要升級中樞。

### **加入被拒**（`ticket_spent`、`role_mismatch`、`hub_key_missing`）

連結已過期、已使用或者不是用戶端連結，或者繫結來自 0.5。按 **離開**，再用新連結加入。

### **已被取代 · 重新連線**（`replaced`）

另一個用戶端用同一個繫結連線了中樞。按 **重新連線**。

### **已停用**（`client_disabled`）

螢幕顯示 **中樞已將本機停用。** 你在面板上停用了這台裝置。到面板的 **用戶端** 頁按 **啟用**。

### `channel_full`

中樞的連線數已達到上限。這不算失敗，程式會自動重試。

## 用戶端：加入框

### `link_not_for_client`

你貼上的是被控端的連結。到面板 **用戶端** 頁產生一條用戶端連結。

### `link_unreadable`、`link_incomplete`

連結沒有貼上完整。從面板複製完整的連結。

## 用戶端：虛擬網路一行

失敗後用戶端不會自動重試，你處理後再按 **使用**。

### `overlay_join_failed`

加入失敗，常見原因是 setup key 只能使用一次。建立一個可以重複使用的 setup key，到 **NetBird** 卡片按 **取代**。

### `overlay_other_network`

本機已經在另一個虛擬網路裡。先中斷那個虛擬網路。

### `overlay_no_address`

90 秒內沒有取得位址。確認本機能連上網際網路，再按 **使用**。

### `overlay_daemon_down`、`bundle_missing`

安裝不完整。重新安裝用戶端。

### `overlay_console_invalid`

中樞提供的 EasyTier 控制台位址不可用。到 **EasyTier** 卡片上核對。

### `overlay_withdrawn`

中樞不再提供這個網路。到 **外部存取** 頁重新開啟它。

### `overlay_not_authorized`

你沒有在手機上選擇允許，或者在系統設定裡撤銷了授權。到系統設定裡允許，再按 **使用**。

### 一直顯示 **連線中…**，提示本機已登記到控制台

EasyTier 控制台還沒有把它掛載到網路。到控制台把它掛載到中樞所在的網路。

### `overlay_key_failed`

加入 Tailscale 要先從中樞領取金鑰，但用戶端現在沒有連上中樞。先透過區域網路或者另一種外部存取連上中樞，再按 **使用**。

### `overlay_key_refused`

Tailscale 不接受中樞給的這個金鑰。再按一次 **使用**，中樞會產生新的金鑰。

### `overlay_unknown`

中樞沒有執行 Tailscale。到中樞的 **外部存取** 頁開啟 Tailscale，再按 **使用**。

### 以 `tailscale_` 開頭的代碼

中樞的 OAuth 用戶端出了問題，用戶端領不到金鑰。用戶端顯示的代碼是下面四個之一，到中樞上處理，見上面的[外部存取頁：虛擬網路](#外部存取頁-虛擬網路)。

- `tailscale_not_configured`
- `tailscale_oauth_refused`
- `tailscale_tag_refused`
- `tailscale_unreachable`

## 用戶端：中樞的設定和詳細資訊

### `overlay_auto_connect_other`

另一個中樞已經開啟了 **啟動時自動使用**，同一時間只能有一個中樞開啟它。先到那個中樞的 **配置** 裡關掉，再回來開啟。

### `path_last`

**通路** 裡的開關全關了。至少留一條通路開著，再按 **儲存**。

### `config_unwritable`

用戶端沒能把設定寫進自己的檔案，後面顯示原因。按原因處理，比如騰出磁碟空間，再按一次 **儲存**。

### `bench_busy`

中樞正在給另一個用戶端做效能測試，一個中樞同一時間只做一個。等一會兒再按 **開始測試**。

### `test_missing`

這個中樞還沒有做完一次效能測試，所以沒有報告可以匯出。先按 **開始測試**，等它做完。

### `export_failed`

報告沒能儲存到你選的位置，後面顯示原因。換一個能寫入的資料夾，再匯出一次。

## 用戶端：程式本身

### `client_not_running`

用戶端沒有執行。執行 `nclient gui`。

### `client_held`

這台電腦上其他帳戶的用戶端正在執行。讓那個帳戶從系統匣結束用戶端。

### `root_refused`

你用 `sudo` 啟動了用戶端。改用你自己的帳戶啟動。

### `gui_webkitgtk_missing`、`gui_webview2_missing`

缺少視窗需要的元件。安裝提示裡列出的套件。

### `transport_unavailable`

傳輸程式沒有執行。結束用戶端再開啟。如果仍然失敗，重新安裝用戶端。

## 用戶端：應用程式頁

### **目前無法存取**

提供它的系統或者服務現在無法連線。讓它重新上線。

### `connect_failed`

那個服務沒有回應。確認服務正在執行。如果是宣告的應用程式，再核對位址。

### `port_not_published`

那個系統不再發布這個連接埠。到它的頁面重新啟動應用程式。

### `service_unknown`

中樞不再發布這一項。重新整理用戶端。

### `connect_limit`

這個用戶端開啟的連線過多。關閉不需要的轉送或者程式。

### `port_taken`

頁面顯示 **已被占用**，其他程式正在使用這個本機連接埠。按 **配置** 更換連接埠。

### `app_in_use`

應用程式正在使用時不能修改本機連接埠。先按 **停止**。

### `app_not_in_use`

你還沒有按 **使用**。先按 **使用**。

### `web_token_missing`

中樞沒有提供這個網頁的權杖。再按一次 **開啟**。

## 用戶端：檔案頁

### `mountpoint_invalid`

路徑不在你的主資料夾下。填寫主資料夾下的資料夾。

### `mountpoint_not_drive_letter`

你在 Windows 上選擇的不是未使用的磁碟機代號。選擇一個未使用的磁碟機代號。

### `mountpoint_not_empty`

這個資料夾裡有檔案。更換一個空資料夾。

### `mountpoint_in_use`

另一個共用已經設定為掛載到這裡。更換位置。

### `mount_not_authorized`

登入框已關閉，或者用戶端是從 ssh 這類非桌面工作階段啟動的。再按一次 **掛載**，在 Linux 上要從桌面啟動用戶端。

### `mount_timed_out`

系統十分鐘內沒有完成掛載。再按一次 **掛載**。

### `mount_tooling_missing`

缺少掛載工具。重新安裝用戶端的套件。

### `share_not_mounted`

這個共用還沒有掛載，所以打不開。介面顯示 **先掛載這個共用。** 先按 **掛載**，或者執行 `nclient file mount`。

### `folder_open_failed`

系統的檔案管理員打不開掛載的資料夾，介面顯示 **檔案管理員打不開**，後面是資料夾的路徑。確認這台電腦裝有檔案管理員，再按一次 **開啟**。

### `pkexec_missing`

Linux 上沒有 `pkexec`。用套件管理員安裝它。

### `credentials_missing`

儲存的登入資訊已遺失。按 **配置** 重新填寫。

### `share_login_rejected`

使用者名稱或者密碼錯誤。到 **配置** 裡重新填寫。

### `share_hub_login_rejected`

螢幕顯示 **中樞給的登入被拒絕了，請在面板檢查這個系統的檔案共用。** 這時到面板開啟這個系統的 **檔案共用** 分頁，按 **配置**，再按 **套用檔案共用**。

### `share_access_denied`

螢幕顯示 **登入被拒絕：密碼不對，或者這個帳號不能用這個共用。** 這時核對密碼和這個共用勾選的帳戶。

### `share_not_found`

主機上沒有這個共用。到面板確認共用是否存在。

### `share_unreachable`

無法連線主機，電腦和手機都可能出現。先檢視中樞一行，再讓那個系統上線。

### `share_session_conflict`

Windows 已經用另一個帳號連線這台伺服器。先中斷那個連線。

### `files_adapter_unavailable`

Windows 的用戶端守護服務缺失或者已停止，檔案介面卡由它執行。執行 `sc query NeutrinoClientDaemon`。如果服務缺失，重新安裝用戶端。

### `client_not_holder`

掛載的一行顯示 **用戶端的系統服務沒有接受這個用戶端；請結束用戶端後重新開啟**。用戶端的系統服務只為持有這台電腦的那個用戶端掛載共用。結束用戶端，再重新開啟它。

## 用戶端：終端機頁

### **這個系統的終端機沒有啟用的帳戶。**

這個系統還沒有帳戶。到它的頁面新增第一個帳戶，見[新增第一個帳戶](/zh-tw/deploy/on_a_machine#新增第一個帳戶)。

### `account_not_enabled`

這個帳戶沒有啟用。到 **終端機** 分頁勾選它。

### `session_not_owned`

這個工作階段是在其他位置開啟的。讓對方開啟 **共用**，或者新開一個終端機。

### `session_unknown`

工作階段已經結束，比如被控端重新啟動過。新開一個終端機。

### `unknown_terminal`

中樞沒有提供那個系統的終端機。選擇清單裡的系統。

### **中樞已將本機停用，這個終端機已結束。**

你在面板上停用了這台裝置，普通終端機隨之結束。到面板的 **用戶端** 頁按 **啟用**，再新開一個終端機。開啟了 **持久** 或 **共用** 的終端機會顯示 **已中斷，正在等待中樞**，啟用後自動接回。

### **中樞沒有本機的紀錄，這個終端機已結束。**

中樞已經沒有這台裝置的記錄，比如裝置已刪除。用新連結重新加入中樞，見[加入中樞](/zh-tw/access/join)。如果顯示 **這個終端機仍在它所在的系統上執行**，說明這是持久或共用的終端機，重新加入後可以再次連線這個工作階段。

### **已中斷，這個終端機已結束。**

網路中斷，普通終端機隨之結束。恢復連線後新開一個終端機。如果要在斷網時保留工作階段，開啟終端機下面的 **持久**。

### **已中斷，正在等待中樞**

持久或共用的終端機在等待重新連線，指令仍在系統上執行。連線恢復後，用戶端會自動接回原來的 shell，你不需要操作。

### `shell_program_unusable`

這個程式不存在，或者不能執行。更換程式，或者把 **預設 shell** 留空。

## 用戶端：遠端桌面頁

### `rdp_viewer_open`

這個桌面已經開啟了一個檢視器。關閉那個視窗，再按 **連線**。

### `rdp_not_shared`

那個系統停止了共用。到它的 **遠端桌面** 分頁開啟共用。

### `rdp_nobody_seated`

螢幕前沒有人登入。在那台電腦上登入桌面。Linux 系統在螢幕前沒人登入時會共用登入介面，你連線後在登入介面上登入。

### `rdp_screen_not_allowed`

這個 Linux 系統的 Wayland 桌面還沒有允許螢幕分享。到螢幕前允許一次。

### RustDesk 顯示 `Login screen using Wayland is not supported`

這個 Linux 系統的登入介面使用 Wayland，而它沒有接著並亮著的顯示器，RustDesk 讀不到畫面。給它接上顯示器或者 HDMI 假負載，再按 **連線**。你也可以先在那台電腦上登入桌面。

### `rdp_permissions_needed`

你還沒有在 Mac 上給 RustDesk 權限。開啟「螢幕錄製」和「輔助使用」。

### `rdp_no_desktop`

這個工作階段沒有螢幕。在有桌面的工作階段裡開啟。

### `rdp_launch_failed`

檢視器啟動失敗。按後面的原因處理。如果仍然失敗，重新安裝用戶端。

### `rdp_no_address`

那個系統沒有發布可連線的位址。到它的 **遠端桌面** 分頁再按一次 **套用遠端桌面**。

## 用戶端：SSH 頁

### `ssh_jump_invalid`

跳板主機有一欄填得不對，提示裡會說明是哪一欄。名稱只能用字母、數字、點、橫線和底線，不能以 `.nt` 結尾；主機位址和帳戶不能有空格、引號或 @；連接埠是 1 到 65535。改好後再按 **儲存**。

### `ssh_jump_name_taken`

已經有一台跳板主機用了這個名稱。換一個名稱。

### `ssh_jump_unknown`

要修改的跳板主機已經刪除了，比如在另一個視窗或者用 `nclient` 刪除的。按 **新增** 重新新增它。

### `ssh_jump_via_unknown`

**經由** 選的系統不在任何一個已連線的中樞裡。等那個中樞連上，或者在 **經由** 裡換一個開放 SSH 的系統。

## 用戶端：設定頁

### `update_not_packaged`

這個用戶端不是從發布的安裝套件安裝的，比如從原始碼執行，所以不檢查更新。安裝發布的用戶端，見[安裝用戶端](/zh-tw/access/install_client)。

### `download_failed`

所有發布站都沒有給出後面寫的檔案，比如 `latest.json` 或者安裝套件。檢查這台電腦的網路，稍後再按 **檢查更新**。

### `update_no_package`

最新的發布裡沒有這個系統和架構的用戶端安裝套件。繼續使用現在的版本。

### `update_declined`

系統請求管理員授權時，你沒有同意，所以什麼都沒有安裝。再按一次 **更新到**，在系統的授權視窗裡同意。

### `update_install_failed`

系統的安裝程式出錯結束，後面是它的結束代碼。再按一次 **更新到**。如果仍然失敗，手動安裝新版用戶端。

### `update_pkexec_missing`

這台 Linux 電腦沒有 pkexec，用戶端更新要經過它。用系統的套件管理員安裝 pkexec，或者手動安裝新版用戶端。

## 被控端所在的系統

`nagent status` 顯示的內容見 [nagent 指令](/zh-tw/reference/nagent)。

### `hub_key_missing`

這份繫結來自 0.5。用新連結執行 `sudo nagent join`，見[從 0.5 升級](/zh-tw/hub/upgrade)。

### `binding_unknown`、`hub_untrusted`

中樞沒有這個系統的記錄，或者中樞的金鑰已更改。

1. 到面板 **被控端** 頁按 **用連結新增**，產生新連結。
1. 在這個系統上執行 `sudo nagent join '<link>'`。

### `replaced`

另一個工作階段佔用了這份繫結。重新啟動服務，或者用新連結加入。

## 日誌位置

上面沒有列出的問題，可以檢視日誌。

| 日誌             | Linux                                                   | macOS                                       | Windows                                       |
| ---------------- | ------------------------------------------------------- | ------------------------------------------- | --------------------------------------------- |
| 中樞             | `journalctl -u neutrino_hub_web -n 200`，其他服務同樣寫 | `/Library/Logs/Neutrino/hub/`               | `C:\ProgramData\Neutrino\hub\log\`            |
| 被控端           | `journalctl -u neutrino_agent -n 200`                   | `/Library/Logs/Neutrino/agent/agent.log`    | `C:\ProgramData\Neutrino\agent\log\agent.log` |
| 用戶端           | `~/.config/neutrino/client/client.log`                  | `~/Library/Logs/Neutrino/client/client.log` | `%LOCALAPPDATA%\Neutrino\client\client.log`   |
| 第一次設定的過程 | `/var/log/neutrino/hub/setup.log`                       |                                             |                                               |

AI 閘道的日誌也在面板 **AI** 頁。
