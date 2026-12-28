---
title: "一鍵部署 ComfyUI"
description: "微子中樞一鍵部署 ComfyUI，Windows、Linux 和 Apple 晶片的 Mac 都能裝，用節點工作流產生圖片和影片，AI 工具也能呼叫。"
---

# ComfyUI

ComfyUI 是用節點工作流產生圖片和影片的程式。你把模型、提示詞和取樣這些節點連成一張圖，ComfyUI 按這張圖一步一步算出結果。微子·中樞在一個系統上安裝 ComfyUI，你從用戶端在瀏覽器裡使用它。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.3" />

每個系統只執行一個 ComfyUI，它以自己的服務帳戶執行。只有這個系統的預設帳戶能讀寫它的模型和輸出，也只有預設帳戶的 AI 工具能呼叫它，所以你不用選擇帳戶，也不能再啟用其他帳戶。Intel 晶片的 Mac 不能安裝，新增模組的對話框裡這張卡片是灰色的。它的來源是外部來源，種類是系統服務，見[應用程式的分類](/zh-tw/deploy/app_kinds)。ComfyUI 以 GPL-3.0 授權條款發布。

## 支援的系統

| 系統                  | 架構         | 開始支援的微子·中樞版本 |
| --------------------- | ------------ | ----------------------- |
| Linux                 | amd64、arm64 | 0.6.3                   |
| Windows               | amd64        | 0.6.3                   |
| macOS 14 或更新的版本 | Apple 晶片   | 0.6.3                   |

## 安裝

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **ComfyUI** 卡片，卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_comfyui_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，ComfyUI 的卡片以紅框標示](/guide/zh/deploy_comfyui_02_catalog.webp "勾選 ComfyUI")
   ![ComfyUI 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_comfyui_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **ComfyUI** 這一行，右邊會顯示它的分頁。按 **安裝**。

   ![模組清單，ComfyUI 這一行以紅框標示](/guide/zh/deploy_comfyui_04_tab.webp "點選 ComfyUI")
   ![ComfyUI 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_comfyui_05_install.webp "按 安裝")

1. 分頁會列出每一步：安裝 Python、uv、ComfyUI 和 comfy-mcp，檢查安裝結果，設定帳戶 neutrino_comfyui，最後安裝 ComfyUI 的 Python 套件。最後一步要下載 PyTorch，大約 1 GB 到 7.5 GB，取決於 ComfyUI 在哪種硬體上執行，見[設定](#設定)。在 Linux 上選 CPU 時，整個安裝要一兩分鐘。分頁變成 **已安裝** 後，按 **啟動**。

   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_comfyui_06_installing.webp "安裝中")
   ![分頁顯示已安裝，啟動按鈕以紅框標示](/guide/zh/deploy_comfyui_07_installed.webp "按 啟動")

1. 分頁先顯示 **啟動中**。第一次啟動比之後慢，Linux 上不到一分鐘，Windows 上大約兩分鐘。分頁變成 **執行中** 時，安裝完成。

   ![分頁顯示執行中](/guide/zh/deploy_comfyui_17_running.webp)

安裝時，中樞按這個系統的顯示卡選好 **執行於**：有 NVIDIA 顯示卡選 NVIDIA，Linux 上有 AMD 顯示卡選 AMD，有 Intel Arc 顯示卡選 Intel Arc，都沒有就選 CPU。Mac 上沒有這個選項，ComfyUI 使用為 Apple 晶片發布的 PyTorch。如果安裝失敗，檢視[疑難排解](/zh-tw/reference/troubleshooting)。

## 使用

### 從用戶端開啟

開始之前，你要先把手機或電腦加入中樞，見[加入中樞](/zh-tw/access/join)。

開啟用戶端，進入 **應用程式** 頁，找到 **ComfyUI** 這一行。按 **使用**，按鈕變成 **配置**、**開啟** 和 **停止**。按 **開啟**。

![用戶端的應用程式頁，ComfyUI 這一行的使用按鈕以紅框標示](/guide/zh/deploy_comfyui_40_client_use.webp "按 使用")
![這一行有了本機位址，開啟按鈕以紅框標示](/guide/zh/deploy_comfyui_41_client_open.webp "按 開啟")

瀏覽器會開啟 ComfyUI 的頁面，你不用輸入密碼。

![瀏覽器裡的 ComfyUI](/guide/zh/deploy_comfyui_16_visitor.webp)

剛安裝的 ComfyUI 裡沒有模型。工作流裡的模型節點從 **模型資料夾** 讀取模型，這個資料夾的路徑顯示在面板的 **設定** 裡。你可以把下載好的模型檔案放進它的子資料夾，比如把完整的模型放進 `checkpoints`。

用複製的方式放進去，不要用移動。從你的主資料夾移動進來的檔案保留原來的權限，ComfyUI 讀不到。如果已經移動了，在面板的 **ComfyUI** 分頁上按 **停止**，再按 **啟動**，被控端會重新設定這些檔案的權限。

預設帳戶能讀寫 **模型資料夾**，以及同一個資料目錄裡的 `input` 和 `output` 資料夾，ComfyUI 產生的圖片和影片儲存在 `output` 裡。

### 安裝自訂節點

自訂節點是別人寫的節點，ComfyUI 執行它們的程式碼。你要在 ComfyUI 的頁面裡用 ComfyUI-Manager 安裝，預設帳戶不能直接往 `custom_nodes` 資料夾裡放檔案。

ComfyUI 每次啟動後，ComfyUI-Manager 要從網路上讀取全部節點的清單，大約要幾分鐘。讀完之前安裝節點，會提示 is not a CNR node，這時等幾分鐘再裝。

### 讓 AI 工具呼叫 ComfyUI

如果預設帳戶也安裝了 [Claude Code](/zh-tw/deploy/claude_code)、[Codex](/zh-tw/deploy/codex) 或 [OpenCode](/zh-tw/deploy/opencode)，微子·中樞會在每個工具裡新增一個名為 `comfyui` 的 MCP 伺服器，也就是 comfy-mcp。在這個帳戶的終端機裡開啟工具，直接讓它用 ComfyUI 做事，比如檢視 ComfyUI 在什麼硬體上執行、搜尋和下載模型、執行工作流、取回產生的圖片。

![Claude Code 透過 comfyui 讀出系統資訊](/guide/zh/deploy_comfyui_60_claude_mcp.webp)

工具下載的模型直接放進 **模型資料夾**，ComfyUI 不用重新啟動就能使用。每個 AI 工具用哪個模型，看預設帳戶 **AI 工具使用中樞閘道** 裡這個工具的那一行，見 [AI 閘道](/zh-tw/hub/ai_gateway#加入了中樞的系統)。comfy-mcp 不能安裝自訂節點，也不能啟動或停止 ComfyUI，這兩件事分別在 ComfyUI 的頁面和面板上做。其他帳戶的工具沒有這個 MCP 伺服器。

## 分享

ComfyUI 能用[應用程式分享](/zh-tw/share/web_share)產生連結，對方用瀏覽器就能開啟。

1. 在面板左側欄點選 **服務**，找到 **ComfyUI** 這一行，按 **分享**。

   ![服務頁，ComfyUI 這一行的分享按鈕以紅框標示](/guide/zh/deploy_comfyui_12_services_share.webp)

1. 對話框開啟後，在 **名稱** 裡填寫便於你自己辨識的名稱，對方看不到這個名稱。下面的黃色提示說明，對方會以 neutrino_comfyui 的身分使用這個應用程式，也就是執行 ComfyUI 的帳戶。**有效期** 預設是 7 天，你可以選擇其他選項。選好後按 **產生連結**。立即按 **複製**，把連結發給對方，再按 **完成** 關閉對話框。對話框關閉後，面板不再顯示這條連結。

   ![分享對話框，名稱一欄以紅框標示](/guide/zh/deploy_comfyui_13_share_dialog.webp "填寫名稱")
   ![分享對話框填好了，產生連結按鈕以紅框標示](/guide/zh/deploy_comfyui_14_share_generate.webp "按 產生連結")
   ![分享對話框顯示連結和 QR 碼，連結一行以紅框標示](/guide/zh/deploy_comfyui_15_share_link.webp "按 複製")

對方開啟連結後不用登入，和你使用同一個工作區：能看到你的輸入、輸出、佇列和歷史，能執行工作流，也能用 ComfyUI-Manager 安裝自訂節點。

## 注意

ComfyUI 沒有登入。這個系統上所有帳戶的程式都能連線它，執行工作流、上傳檔案，並透過 ComfyUI-Manager 安裝自訂節點。

自訂節點的程式碼以執行 ComfyUI 的帳戶執行，它安裝的 Python 套件沒有固定版本，可能替換 ComfyUI 原來的套件，包括 PyTorch。只安裝你信任的節點。

模型和產生的檔案都放在資料目錄裡，一個模型通常有幾 GB，放進去之前確認磁碟空間。

## 設定

下面的設定保持預設即可。在 **ComfyUI** 分頁上按 **配置**，下面顯示 **設定** 區域。

| 設定                     | 作用                                                                                                                               |
| ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| **執行於**               | ComfyUI 使用的硬體，可以選 **NVIDIA 顯示卡（CUDA）**、**AMD 顯示卡（ROCm）**、**Intel Arc 顯示卡（XPU）** 或 **CPU**。Mac 上不顯示 |
| **閒置多久後移出記憶體** | 最後一個任務結束多久後，把模型移出記憶體，可以選 **5 分鐘**、**30 分鐘**、**1 小時**、**4 小時** 或 **從不**，預設是 30 分鐘       |
| **模型資料夾**           | 模型所在的資料夾，只能檢視                                                                                                         |

修改後按 **套用設定**。新的閒置時間立即生效，ComfyUI 不重新啟動。換了 **執行於** 時，中樞下載對應的 PyTorch，下載期間 ComfyUI 停止，下載完後重新啟動。

![設定區域，執行於一欄以紅框標示](/guide/zh/deploy_comfyui_30_settings.webp "設定區域")
![換了執行於，套用設定按鈕以紅框標示，上面顯示下載提示](/guide/zh/deploy_comfyui_31_settings_apply.webp "按 套用設定")

每種硬體對應一個 PyTorch，能選哪些取決於系統：

| **執行於**                  | 支援的系統             | 要下載的大小                       |
| --------------------------- | ---------------------- | ---------------------------------- |
| **NVIDIA 顯示卡（CUDA）**   | Linux、Windows         | Linux 上約 4 GB，Windows 上 3 GB   |
| **AMD 顯示卡（ROCm）**      | Linux amd64            | 7.5 GB                             |
| **Intel Arc 顯示卡（XPU）** | Linux amd64、Windows   | Linux 上 3.4 GB，Windows 上 2.3 GB |
| **CPU**                     | Linux、Windows         | 約 1 GB                            |
| 不顯示                      | macOS，使用 Apple 晶片 | 0.9 GB                             |

ComfyUI 的資料目錄和執行它的帳戶如下，**模型資料夾** 是資料目錄裡的 `data/models`：

| 系統    | 資料目錄                                                          | 執行 ComfyUI 的帳戶 |
| ------- | ----------------------------------------------------------------- | ------------------- |
| Linux   | `/var/lib/neutrino/agent/comfyui_data/`                           | `neutrino_comfyui`  |
| macOS   | `/Library/Application Support/Neutrino/agent/state/comfyui_data/` | `neutrino_comfyui`  |
| Windows | `%ProgramData%\Neutrino\agent\state\comfyui_data\`                | LOCAL SERVICE       |

## 解除安裝

在 **ComfyUI** 分頁上按 **解除安裝**。對話框說明，模型、輸入、輸出和自訂節點都留在它的資料目錄裡。確認後按 **解除安裝**。

![ComfyUI 分頁，解除安裝按鈕以紅框標示](/guide/zh/deploy_comfyui_50_uninstall.webp "按 解除安裝")
![解除安裝的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_comfyui_51_uninstall_dialog.webp "確認")

解除安裝會刪除 ComfyUI 的 Python 環境和快取，AI 工具裡的 `comfyui` 也會刪除。再次安裝時，中樞重新安裝 ComfyUI 和它的 Python 環境，PyTorch 也要重新下載，原來的模型和自訂節點仍然可以使用。在 Linux 和 macOS 上，帳戶 `neutrino_comfyui` 也保留。
