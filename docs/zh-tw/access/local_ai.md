---
description: "微子中樞讓電腦上的 Claude Code、Codex 等 AI 工具直接在你的每個系統上執行指令，不用額外設定。"
---

# 讓本機 AI 工具操作你的系統

你不用額外設定，電腦上的 Claude Code 等 AI 工具就能透過執行指令操作你的每個系統。

AI 工具能在終端機裡執行指令，所以可以直接使用[終端機指令](/zh-tw/access/terminal)和 [SSH 連線](/zh-tw/access/ssh)。結束代碼原樣傳回，所以 AI 工具能判斷指令是否成功。

## 前提條件

這些指令都經過電腦用戶端，所以用戶端要保持執行。

- `nclient terminal exec` 需要 **終端機** 權限，那個系統的 **終端機** 分頁要啟用帳戶。
- `ssh`、`rsync` 需要 **SSH** 權限，還要按 [SSH 連線](/zh-tw/access/ssh)開啟開關。`rsync` 要在兩端都安裝。

## 告訴 AI 工具有哪些系統

在 `CLAUDE.md` 或 `AGENTS.md` 裡寫上系統的名稱和用途，比如：

```markdown
- my-computer：写代码用的台式机
- lab-gpu：运行实验用的显卡电脑，用 `ssh lab-gpu.nt` 连接
```

## AI 工具可用的指令

```bash
# 在其他系统上运行命令，退出码原样返回
nclient terminal exec lab-gpu -- nvidia-smi
ssh lab-gpu.nt nvidia-smi
# 传输文件、查询系统、使用应用
rsync -a data/ lab-gpu.nt:data/
nclient ssh list
nclient app use <app>
```

`nclient app use` 會顯示應用程式的本機位址，AI 工具用這個位址連線應用程式。

結束代碼原樣傳回。下面的指令在遠端以 7 結束，本機讀到的也是 7。

```bash
nclient terminal exec my-computer -- sh -c "exit 7"
echo $?
```

```text
7
```

## 限制 AI 工具的權限

AI 工具能做這個帳戶能做的一切，所以你要用權限限制它。

在面板的 **用戶端** 頁，為這台電腦單獨設定權限，只勾選它需要存取的系統。你也可以只開放終端機，不開放檔案，或者相反，做法見[用戶端](/zh-tw/hub/clients)。

如果你要在其他系統上開啟 AI 工作階段，使用 [CloudCLI](/zh-tw/deploy/cloudcli)。
