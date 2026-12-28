---
description: "Neutrinoハブを使うと、コンピューター上のClaude CodeやCodexなどのAIツールが、追加の設定なしで各マシンでコマンドを実行できます。"
---

# ローカルのAIツールにマシンを操作させる

コンピューター上のClaude CodeなどのAIツールは、追加の設定なしで、コマンドを実行して各マシンを操作できます。

AIツールはターミナルでコマンドを実行できるため、[ターミナルコマンド](/ja/access/terminal)と[SSH接続](/ja/access/ssh)をそのまま使えます。終了コードはそのまま返るので、AIツールはコマンドが成功したかどうかを終了コードで確認できます。

## 前提条件を確認する

これらのコマンドはデスクトップクライアントを経由します。そのため、クライアントを起動したままにしておきます。

- `nclient terminal exec`には**ターミナル**の権限が必要です。また、そのマシンの**ターミナル**タブでアカウントを有効にしておきます。
- `ssh`と`rsync`には**SSH**の権限が必要です。さらに、[SSH接続](/ja/access/ssh)の手順でスイッチをオンにします。`rsync`は両方のマシンにインストールしておきます。

## AIツールにマシンを伝える

`CLAUDE.md`または`AGENTS.md`に、マシンの名前と用途を書きます。例を示します。

```markdown
- my-computer：写代码用的台式机
- lab-gpu：运行实验用的显卡电脑，用 `ssh lab-gpu.nt` 连接
```

## AIツールにコマンドを使わせる

```bash
# 在其他系统上运行命令，退出码原样返回
nclient terminal exec lab-gpu -- nvidia-smi
ssh lab-gpu.nt nvidia-smi
# 传输文件、查询系统、使用应用
rsync -a data/ lab-gpu.nt:data/
nclient ssh list
nclient app use <app>
```

`nclient app use`はアプリのローカルアドレスを表示します。AIツールはこのアドレスでアプリに接続します。

終了コードはそのまま返ります。次のコマンドはリモートで7を返して終了し、手元でも7を受け取ります。

```bash
nclient terminal exec my-computer -- sh -c "exit 7"
echo $?
```

```text
7
```

## AIツールの権限を制限する

AIツールは、このアカウントにできることをすべて実行できます。そのため、権限で制限します。

パネルの**クライアント**ページで、このコンピューターに個別の権限を設定し、必要なマシンだけにチェックを入れます。ターミナルだけを開放してファイルは開放しない、またはその逆にすることもできます。手順は[クライアント](/ja/hub/clients)を参照してください。

別のマシンでAIのセッションを開く場合は、[CloudCLI](/ja/deploy/cloudcli)を使います。
