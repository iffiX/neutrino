---
description: "Neutrinoハブのnhubコマンドで、ハブのあるコンピューター上でインストール、設定、バックアップをし、トラブルを調べます。"
---

# nhubコマンド

`nhub`はNeutrinoハブに付属するコマンドで、ハブのインストールパッケージに含まれます。パネルが開けないときは、ハブのあるコンピューターのターミナルでこのコマンドを使ってハブを修復できます。

ここで紹介するコマンドは、すべてハブのあるコンピューターで実行します。LinuxとmacOSでは、管理者権限が必要なコマンドの前に`sudo`を付けます。Windowsでは、管理者としてターミナルを開いてから実行し、`sudo`は付けません。権限が足りないときは、実行すべき行をコマンドが表示します。

どの階層のコマンドも、後ろに`-h`を付けるとヘルプを表示できます。ヘルプは英語です。

## よく使うコマンド

各サービスが動いているかは、管理者権限なしで`nhub status`を実行して確認できます。Linuxではサービスごとに1行表示されます。`running, enabled`は動いていてOSの起動時に自動で開始することを、`not installed`はこの機能を一度もオンにしていないことを表します。macOSとWindowsでは1行だけです。

```bash
nhub status
```

```text
  xray: running, enabled
  router: running, enabled
  transport: running, enabled
  dnsmasq: running, enabled
  web: running, enabled
  cliproxyapi: running, enabled
  netbird: stopped, disabled
  easytier: stopped, disabled
  tailscale: not installed
  relay: not installed
  frps: not installed
  sakurafrp: not installed
  openfrp: not installed
  chmlfrp: not installed
  cloudflared: not installed
```

各行がどのサービスかは、[サービスの名前](#サービスの名前)を参照してください。

パネルのアドレスを忘れた場合は、次のコマンドを実行します。アドレスを表示するだけで、ブラウザーは開きません。`sudo`を付けると設定にあるアドレスとセットアップトークンを表示し、付けないと下に案内の行が1行増えます。

```bash
nhub open --print
```

```text
http://192.168.1.20:8080/
for the panel's configured address and the setup token, run: sudo nhub open --print
```

パネルのパスワードを忘れた場合は、`sudo nhub reset password`を実行します。コマンドはまず確認を表示し、`y`と答えると新しいパスワードを入力できます。このとき全員がログアウトし、ほかの設定は変わりません。

パスワードを何度も間違えてパネルがロックされた場合は、`sudo nhub unlock`を実行します。このコマンドは、パネルのログインのロックとSSHのブロックを解除します。

## すべてのコマンド

並び順は`nhub -h`と同じです。

| コマンド              | 役割                                                                                                                              | オプション                                                                    |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `nhub setup`          | このマシンを初めて設定します。1回だけ実行します。ふつうはブラウザーのウィザードを使い、このコマンドは使いません                   | `--stdin`、`--json <file>`：JSONファイルを1つ読み、すべての回答として使います |
| `nhub run`            | 1つのプロセスをフォアグラウンドで動かします。サービスマネージャーが呼び出すので、手動で実行する必要はありません                   | `--only-<name>`                                                               |
| `nhub open`           | ブラウザーでパネルを開きます。まだ設定していない場合はウィザードを開きます                                                        | `--print`：アドレスを表示するだけ                                             |
| `nhub start`          | 有効になっているサービスをすべて開始します                                                                                        | `--yes`、`--only-<name>`、`--interface <interface>`                           |
| `nhub stop`           | ハブが動かしているサービスを停止します。次にマシンを起動すると再び開始します。LinuxではNetBird、EasyTier、Tailscaleは停止しません | `--yes`、`--only-<name>`、`--interface <interface>`                           |
| `nhub status`         | 各サービスが動いているかを表示します                                                                                              | なし                                                                          |
| `nhub service run`    | Windowsのサービスマネージャーが呼び出す入口。手動で実行する必要はありません                                                       | なし                                                                          |
| `nhub apply`          | `config/`から各設定を生成し直し、検証してから反映します                                                                           | `--dry-run`：生成と検証だけをし、反映しない。`--skip-apply`、`--only <part>`  |
| `nhub unlock`         | パネルのログインのロックとSSHのブロックを解除します                                                                               | なし                                                                          |
| `nhub reset <target>` | 一部をインストール直後の状態に戻します。対象は下を参照                                                                            | `--yes`、`--stdin`                                                            |
| `nhub update`         | 最新のリリースをインストールします。新しいバージョンが応答しない場合は古いバージョンに戻します                                    | `--yes`、`--package <file>`：このファイルをインストールします                 |
| `nhub vault rekey`    | ボールトのパスフレーズを変更します。古いバックアップは古いパスフレーズのまま                                                      | `--stdin`                                                                     |

グローバルオプションは`--version`と`--dev`の2つです。

- `--version`はバージョンを表示します。
- `--dev`はサブコマンドの前に書き、ソースコードのフォルダーで実行するときに使います。

## resetの対象

`sudo nhub reset`を対象なしで実行すると、リセットできるものを一覧にするだけで、何も実行しません。実際の出力は次のとおりで、終了コードは2です。

```bash
sudo nhub reset
```

```text
nhub reset <target>, where target is one of:

  all       every module's config, the panel password, and the keys and tokens this box collected; stops the hub's services too
  network   hands the machine's network back (the firewall, the engines, the resolver) and changes no config; removing the package runs it
  password  the panel password, leaving every other setting alone

Nothing was reset.
```

| 対象       | 役割                                                                                                                                      | その後の操作                                                        |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| `password` | パネルのパスワードを変更し、全員をログアウトさせます。`--stdin`を付けると、新しいパスワードを標準入力から読みます                         | 新しいパスワードでログインします                                    |
| `network`  | このマシンのネットワークをOSに返します。設定は変更しません。パネルは停止します                                                            | ネットワークが戻ったら`sudo nhub start`を実行します                 |
| `all`      | ハブがCloudflareに作ったトンネルとそのDNSレコードを削除し、設定をすべてサンプルの状態に戻し、パスワードと鍵を消去し、サービスを停止します | `sudo nhub setup`を実行するか、ウィザードをもう一度最後まで進めます |

`nhub reset all`を実行すると、ハブの鍵が変わるため、すべてのエージェントとクライアントは新しいリンクで参加し直す必要があります。`all`は、次の外部アクセスのデータも消去します。

- 仮想ネットワーク：NetBirdのIDとTailscaleのノードの鍵。tailnetにあるハブのデバイスはTailscaleのコンソールに残るので、コンソールで削除できます。
- frp：自分のfrpサーバー、SakuraFrp、OpenFrp、ChmlFrpそれぞれのfrpcの設定ファイル。中にはアカウントやサーバーのトークンが入っています。
- DDNS：プロバイダー側のDNSレコードは削除しません。
- Cloudflare Tunnel：まずトンネルとDNSレコードを削除し、それからAPIトークンを消去します。Cloudflareが拒否したり応答しなかったりした場合は、コマンドが理由を表示し、リセットを続けます。

## サービスの名前

開始や停止のときに`--only-<name>`を付けると（例：`sudo nhub stop --only-web`）、1つのサービスだけを操作します。このオプションはLinuxでだけ使えます。`nhub status`に表示される名前も同じです。 (new paragraph) `nhub stop`を`--only-`なしで実行すると、まずパネルを停止します。次に、接続ポートを外部に公開するプログラム（各frpc、SSHリレー、cloudflared）を停止します。最後に、接続ポートとほかのサービスを停止します。

| 名前                                      | 意味                                                                                    |
| ----------------------------------------- | --------------------------------------------------------------------------------------- |
| `web`                                     | パネル                                                                                  |
| `transport`                               | 接続ポート。クライアントとエージェントはここに接続します                                |
| `netbird`、`easytier`、`tailscale`        | 3種類の仮想ネットワーク。`nhub status`にだけ表示され、`--only-`の後ろには付けられません |
| `frps`、`sakurafrp`、`openfrp`、`chmlfrp` | 自分のfrpサーバー、SakuraFrp、OpenFrp、ChmlFrpそれぞれのfrpc                            |
| `relay`                                   | SSHリレー                                                                               |
| `cloudflared`                             | Cloudflare Tunnelのcloudflared                                                          |
| `cliproxyapi`                             | AIゲートウェイ                                                                          |
| `dnsmasq`、`router`                       | DNSとルーティング                                                                       |
| `xray`                                    | 出口のプログラム                                                                        |
| `supplicant`、`dhcpcd`                    | ポートごとに動きます。`--interface <interface>`も付けます                               |

`nhub apply --only`の後ろには、`router`、`dnsmasq`、`cliproxyapi`、`overlay`、`transport`、`xray`を書けます。

## 権限、確認、終了コード

`nhub status`と`nhub run`以外のコマンドには、管理者権限が必要です。例外は`nhub open`で、パネルが動いているときは管理者権限は必要ありません。`nhub open --print`も同じです。

`nhub start`、`nhub stop`、`nhub reset <target>`、`nhub update`は、まず`[y/N]`を表示し、`y`と答えたときだけ実行します。`--yes`を付けると表示しません。ターミナルがなく`--yes`も付いていない場合、コマンドは何も実行しません。そのため、スクリプトに書くときは`--yes`を付けます。

| 終了コード | 意味                                         |
| ---------- | -------------------------------------------- |
| 0          | 完了                                         |
| 1          | noと答えた、またはどこかの手順が失敗しました |
| 2          | 権限が足りない、または対象を書いていません   |
| 130        | Ctrl-Cを押しました                           |
