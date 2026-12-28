---
description: "Neutrinoハブのnclientコマンドで、Windows、macOS、Linuxのコマンドラインからアプリ、ターミナル、SSH、ファイル、リモートデスクトップを開けます。スクリプトでも使えます。"
---

# nclientコマンド

`nclient`はクライアントのコマンドラインプログラムです。ウィンドウでできる操作は、すべてターミナルやスクリプトからこのプログラムで実行できます。

`nclient`はクライアントに含まれ、スマートフォンにはありません。自分のアカウントで実行し、`sudo`は付けないでください。付けると`root_refused`を返します。

`nclient gui`以外のコマンドは、どれもクライアントが動いている必要があります。クライアントが動いていないとコマンドは1と`client_not_running`を返すので、まず`nclient gui`を実行してクライアントを開きます。ヘルプとメッセージはすべて英語で、クライアントの言語設定で変わるのはウィンドウだけです。下の出力はすべて実際に実行したもので、マシンの名前は`my-computer`です。

どの階層のコマンドも、後ろに`-h`を付けるとヘルプを表示できます。たとえば次のコマンドです。

```bash
nclient settings -h
```

```text
Usage: nclient settings <command> [arguments]

The client's own settings, the same as the Settings page.

  show         every setting and its value
  set          change one

Example: nclient settings set language zh-CN
```

## グローバルオプション

これらのオプションは、サブコマンドの前に書きます。

| オプション     | 役割                                                                                                                |
| -------------- | ------------------------------------------------------------------------------------------------------------------- |
| `-h`、`--help` | この階層のヘルプを表示します                                                                                        |
| `--version`    | クライアントのバージョンを表示します                                                                                |
| `--hub <hub>`  | 複数のハブに参加しているとき、このコマンドをどのハブに対して実行するかを指定します。1つだけに参加している場合は不要 |

## クライアント自体

| コマンド       | 役割                                                                                             |
| -------------- | ------------------------------------------------------------------------------------------------ |
| `nclient gui`  | クライアントを動かしてウィンドウを開きます。すでに動いている場合は、ウィンドウを前面に表示します |
| `nclient quit` | ウィンドウを閉じ、すべての転送を閉じ、すべての共有をマウント解除します                           |

## hub：ハブ

`nclient hub list`は、ハブごとに1行で、番号、名前、接続の状態、接続方法、往復時間を表示します。

```bash
nclient hub list
```

```text
1  my-computer  Connected · LAN · 0 ms
```

接続方法として、LAN、NetBird、EasyTier、Tailscale、Own frp serverのいずれかが表示されます。ほかにSakuraFrp、OpenFrp、ChmlFrp、SSH relay、Direct、Cloudflareも表示されます。DDNSのアドレスで接続している場合は、Directと表示されます。

| コマンド                                                          | 役割                                                                                                                                                                                                                              |
| ----------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient hub list`                                                | 各ハブとその状態を一覧にします                                                                                                                                                                                                    |
| `nclient hub join '<link>'`                                       | パネルの**新しいクライアントリンク**で生成したリンクで参加します。リンクは1回だけ使え、30分間有効                                                                                                                                 |
| `nclient hub leave <hub> [--yes]`                                 | 転送を閉じて共有をマウント解除し、仮想ネットワークから抜け、バインドを削除します。実行前に`[y/N]`を表示します                                                                                                                     |
| `nclient hub open <hub>`                                          | ブラウザーでパネルを開きます。このクライアントにパネルの権限が必要                                                                                                                                                                |
| `nclient hub show <hub>`                                          | ハブの**詳細**を表示する：接続、今日の機能ごとの使用量、各経路の結果、前回のテストのまとめ                                                                                                                                        |
| `nclient hub set <hub> --path <path>=on\|off`                     | 経路を1つオンまたはオフにします。何回でも書けます。経路には`lan`、`netbird`、`easytier`、`tailscale`、`frps`、`sakurafrp`、`openfrp`、`chmlfrp`、`ssh_relay`、`direct`、`cloudflare`を書きます。少なくとも1つはオンのままにします |
| `nclient hub set <hub> --auto-connect on\|off`                    | **起動時に自動で使用**をオンまたはオフにします。同時にオンにできるハブは1台だけ                                                                                                                                                   |
| `nclient hub test <hub> [--traffic 1\|10\|100] [--export <file>]` | パフォーマンステストを実行し、終わるとまとめの表を表示します。`--traffic`は経路ごとのトラフィック量（MB）で、既定は10。`--export`はJSONのレポートをファイルに書き出します                                                         |

`<hub>`には、名前も`nclient hub list`の番号も書けます。誤っている場合は、使えるハブをコマンドが一覧にします。

```bash
nclient hub leave 9
```

```text
no hub named 9; there are: my-computer
```

## app：アプリ

まず`nclient app list`で、どんなアプリがあるかを確認します。マシンごとに、アプリが1行ずつ、ソースと使用中かどうかとともに表示され、その下に各エントリとローカルアドレスが表示されます。

```bash
nclient app list
```

```text
my-computer
  whoami  declared  not in use
    8088  web  http://whoami.my-computer.localhost:24110/
```

アプリを使うには、`use`を実行します。このアプリの各入口に転送を開き、ローカルアドレスを表示します。このアドレスを、ブラウザーや自分のプログラムに入力します。

```bash
nclient app use whoami
```

```text
forwarding http://whoami.my-computer.localhost:24110/
```

使い終わったら`stop`を実行します。

```bash
nclient app stop whoami
```

```text
stopped whoami
```

アプリを使用していないときは、`open`で開けず、コマンドは1を返します。

```bash
nclient app open whoami
```

```text
use the app first: nclient app use
```

| コマンド                                      | 役割                                                                                 |
| --------------------------------------------- | ------------------------------------------------------------------------------------ |
| `nclient app list`                            | マシンごとに、アプリ、ソース、入口、ローカルアドレス、使用中かどうかを一覧にします   |
| `nclient app use <app>`                       | 各入口に転送を開き、ローカルアドレスを表示します                                     |
| `nclient app open <app>`                      | 最初のWebの入口をブラウザーで開きます                                                |
| `nclient app stop <app>`                      | このアプリの転送を閉じます                                                           |
| `nclient app set <app> --port <entry>=<port>` | 入口のローカルポートを固定します。何回でも書けます。ポートを空にすると既定に戻ります |

2つのマシンに同じ名前のアプリがある場合は、`<system>/<app>`と書きます。

Webのエントリのアドレスは`<app>.<system>.localhost:<port>`です。macOSでは、エージェントがインストールしたアプリのアドレスは`127.0.0.1:<port>`です。宣言したアプリ、Gitea、コンテナのWebページは`[::1]:<port>`です。ポートのエントリのアドレスは`127.0.0.1:<port>`です。ポートは24000〜31999の範囲で、最初に割り当てた後は変わりません。

## ssh

`nclient ssh list`は、SSHをオンにしたマシンと、有効なアカウントを一覧にします。最初のアカウントが既定のアカウントで、アカウントの後ろがローカルアドレスです。

```bash
nclient ssh list
```

```text
my-computer  lab 127.0.0.1:26261
```

| コマンド                                               | 役割                                                                                                                                                                    |
| ------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient ssh list`                                     | マシン、アカウント、ローカルアドレスを一覧にします                                                                                                                      |
| `nclient ssh open [<account>@]<system> [-- <command>]` | マシンにログインします。`--`を書いた場合は、そのコマンドだけを実行し、終了コードをそのまま返します                                                                      |
| `nclient ssh config show`                              | `~/.ssh/neutrino_config`のパスと内容を表示します                                                                                                                        |
| `nclient ssh config install`                           | `~/.ssh/config`の先頭に`Include`の行を1行追加します。以後、ssh、scp、VS Codeから`<system>.nt`を直接使えます                                                             |
| `nclient ssh config uninstall`                         | その`Include`の行を取り除きます。Neutrinoハブ自身の設定ファイルは削除しません                                                                                           |
| `nclient ssh proxy`                                    | `ProxyCommand`から呼び出すためのもの。手動で実行する必要はありません                                                                                                    |
| `nclient ssh jump list`                                | 踏み台ホストを一覧にします：名前、`[<account>@]<host>:<port>`、経由するマシン、鍵ファイル                                                                               |
| `nclient ssh jump add <name> <host> --via <system>`    | 踏み台ホストを追加します。**SSH**ページの**追加**と同じ。`--port`（既定は22）、`--account`、`--key`も付けられます                                                       |
| `nclient ssh jump edit <name>`                         | 踏み台ホストを変更します。書いた項目だけを変える：`--name`、`--host`、`--port`、`--via`、`--account`、`--key`。`--account`や`--key`に空の値を渡すと、その項目を外します |
| `nclient ssh jump remove <name>`                       | 踏み台ホストとその設定を削除します                                                                                                                                      |

次のコマンドは、踏み台ホスト`server1`を追加します。

```bash
nclient ssh jump add server1 server1.example.org --via my-computer --account alice
```

```text
saved server1
```

これらのソフトウェアでの接続方法と踏み台ホストの使い方は、[SSH接続](/ja/access/ssh)を参照してください。

## terminal：ターミナル

コマンドを1つ実行してそのまま戻る場合は、`exec`を使います。入力、出力、終了コードはそのまま返るので、スクリプトに書くのに向いています。

```bash
nclient terminal exec my-computer -- uname -sr
```

```text
Linux 5.15.0-198-generic
```

| コマンド                                      | 役割                                                                       |
| --------------------------------------------- | -------------------------------------------------------------------------- |
| `nclient terminal list <system>`              | マシン上のセッションを一覧にします                                         |
| `nclient terminal open <system>`              | 新しいシェルを開きます。シェルを終了すると終わります                       |
| `nclient terminal attach <system> <session>`  | 動いているセッションに接続します。Ctrl+]で切断し、セッションは動き続けます |
| `nclient terminal exec <system> -- <command>` | コマンドを1つ実行します                                                    |
| `nclient terminal set <system> <session>`     | セッションを変更する：`--persist on\|off`、`--share on\|off`               |
| `nclient terminal stop <system> <session>`    | セッションと、その中のプログラムを終了します                               |

`--account`は有効なアカウントを選ぶオプションで、既定はこのマシンの既定のアカウントです。`open`と`exec`のどちらでも使えます。`exec`に`--tty`を付けると、コマンドにターミナルを割り当てます。htopやvimを実行するときに必要です。

`exec`はリモートのコマンドの終了コードを返します。125は拒否を、126はこのマシンを提供するハブがないことを表します。マシンの名前を誤ると、**no machine named lab-gpu; there are: my-computer**と表示し、126を返します。

## file：ファイル

| コマンド                                  | 役割                                                                                                                                                 |
| ----------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient file list`                       | マシンごとに共有を一覧にする：共有名、手元のマウント先、マウントの状態                                                                               |
| `nclient file mount <system>[/<share>]`   | マウントします。パスワードの入力は不要。既定の場所は`~/remote/<system>-<share>`、Windowsでは最初の空いているドライブ文字                             |
| `nclient file unmount <system>[/<share>]` | マウント解除します。フォルダーの共有を複数のアカウントでマウントしている場合は、`--account`で指定します                                              |
| `nclient file open <system>[/<share>]`    | マウント済みの共有をOSのファイルマネージャーで開きます。マウントしていない場合は**mount the share first: nclient file mount**と表示し、終了コードは1 |

`nclient file mount`には、ほかに次のオプションがあります。`--account`でアカウントを、`--path`でフォルダーを（Linux、macOS）、`--drive`でドライブ文字を（Windows）選びます。`nclient file open`も`--account`でアカウントを選べます。

## ai

| コマンド          | 役割                                                                                                                    |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `nclient ai show` | AIツールごとに1行で、接続先のゲートウェイのアドレスと、ハブのゲートウェイと自分の設定のどちらを使っているかを表示します |
| `nclient ai set`  | **AI**ページの**構成**でオンにしたツールに、ハブのAIゲートウェイを書き込みます。もう一度実行すると更新します            |

エージェントをインストールしたコンピューターでは、この2つのコマンドは使いません。パネルのこのマシンのページで設定します。詳しくは[AIゲートウェイ](/ja/hub/ai_gateway)を参照してください。この場合、`nclient ai show`の出力の下に次の1行が加わります。

```text
This is a managed device: set its AI tools on the hub's panel, on its machine page.
```

## rdp：リモートデスクトップ

| コマンド                       | 役割                                                                           |
| ------------------------------ | ------------------------------------------------------------------------------ |
| `nclient rdp list`             | デスクトップを共有しているマシンを一覧にする：画面の前のユーザー、見ている人数 |
| `nclient rdp connect <system>` | ビューアーを開きます。パスワードはクライアントが自動で取得します               |

## settings：設定

`nclient settings show`は、項目ごとに1行で、項目名、現在の値、選べる値を表示します。

```bash
nclient settings show
```

```text
language        zh-CN  en, zh-CN, zh-TW, ja, ko, tr, ru, de
theme           system  system, dark, light
overlay_routes  off  on, off
ssh_include     off  on, off
```

項目を変えるには、`nclient settings set`の後ろに項目名と値を書いて実行します。たとえば`nclient settings set theme dark`です。`overlay_routes`は、**設定**ページの**ネットワーク**カードにある**この仮想ネットワークのルートの受け入れを試みる**で、既定は`off`です。`ssh_include`は、**SSH**ページの**SSHプログラムからマシンに直接接続**に当たります。

## update：更新

| コマンド                         | 役割                                                                                                                                                                              |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient update check`           | 配布サイトで新しいクライアントを確認し、このクライアントのバージョンを表示します。新しいバージョンがある場合は、そのバージョン番号も表示します                                    |
| `nclient update install [--yes]` | 新しいクライアントをダウンロードし、`SHA256SUMS`で検証してから、OSのインストーラーに渡します。インストーラーが管理者の承認を確認する画面を表示します。実行前に`[y/N]`を表示します |

## 権限と確認

1台のコンピューターで同時に動かせるクライアントは、1つのアカウントの分だけです。そのため、このコンピューターでほかのアカウントのクライアントが動いていると、コマンドは`client_held`を返します。

実行前に`[y/N]`を表示するコマンドは、`nclient hub leave`と`nclient update install`だけです。ほかのコマンドは確認なしで実行します。
