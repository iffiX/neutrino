---
description: "微子中樞讓你在筆電的命令列和腳本裡開啟家裡每個系統的終端機並執行指令，結果和在那台電腦上一樣。"
---

# 終端機指令

你可以在命令列和腳本裡開啟其他系統的終端機並執行指令，結果和在那個系統上執行時相同。

這些指令只在電腦用戶端上提供。開始之前，確認滿足下面的條件。

- 用戶端正在執行。
- 你已經給這台電腦開啟 **終端機** 權限。
- 那個系統已經有預設帳戶，左側欄裡沒有顯示 **未完成**。

終端機指令預設以那個系統的預設帳戶執行。如果要用其他帳戶，開啟那個系統的頁面，在 **終端機** 分頁裡勾選它，再按 **套用終端機設定**。

## 執行一條指令

`nclient terminal exec` 執行完指令後立即結束。把 `my-computer` 換成你的系統在面板上的名稱，`--` 後面是要執行的指令。

```bash
nclient terminal exec my-computer -- uname -sr
```

輸出和結束代碼都原樣傳回，所以腳本可以判斷指令是否成功。

```text
Linux 5.15.0-198-generic
```

結束代碼 125 表示拒絕執行，比如那個系統還沒有帳戶。126 表示找不到這個系統，這時指令會列出可用的系統。其他結束代碼都來自執行的指令。

`exec` 不佔用工作階段，其他視窗看不到它的輸入。

## 開啟一個終端機

下面的指令開啟一個新終端機，顯示在你目前的視窗裡。結束 shell 後，終端機結束。

```bash
nclient terminal open my-computer
```

如果要檢視有哪些工作階段，執行下面的指令。

```bash
nclient terminal list my-computer
```

```text
SESSION   ACCOUNT  OPEN  PERSISTENT  SHARED  ATTACHED
91c99b07  lab      5s    no          no      1
```

如果要重新連線一個仍在執行的工作階段，執行下面的指令。`<session>` 填寫清單裡的前幾個字元，如果有兩個符合，指令會列出候選。按 `Ctrl+]` 離開後，工作階段繼續執行。

```bash
nclient terminal attach my-computer <session>
```

如果要在關閉視窗後保留一個工作階段，執行下面的指令。

```bash
nclient terminal set my-computer <session> --persist on
```

## 其他選項

| 選項                                         | 作用                                                        |
| -------------------------------------------- | ----------------------------------------------------------- |
| `--account <account>`                        | 用 `open`、`exec` 時選擇帳戶，不寫時使用預設帳戶            |
| `--tty`                                      | 給 `exec` 分配一個終端機，`top`、`vim` 這類全螢幕程式需要它 |
| `--hub <hub>`                                | 兩台中樞有同名系統時，指定其中一台                          |
| `terminal set <system> <session> --share on` | 讓有權限的用戶端都能連線這個工作階段                        |
| `terminal stop <system> <session>`           | 結束工作階段和裡面的程式                                    |

每一級指令都可以加 `-h` 檢視說明，全部指令見 [nclient 指令](/zh-tw/reference/nclient)。
