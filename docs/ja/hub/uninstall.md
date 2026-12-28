---
description: "Neutrinoハブは、アプリを1つだけアンインストールすることも、全体をアンインストールすることもできます。残るデータ、削除されるデータ、各ステップをこのページにまとめています。"
---

# アンインストール

アプリを1つだけアンインストールすることも、Neutrinoハブ全体をアンインストールすることもできます。

- **アプリを1つアンインストールする：**パネルで操作します。
- **Neutrinoハブ全体をアンインストールする：**クライアント、エージェント、ハブの順にアンインストールします。

## アプリ1つのアンインストール

そのマシンのページを開き、**モジュールの設定**でそのアプリのタブを選んで、**アンインストール**を押します。ダイアログに、データが残るか削除されるかが表示されます。読んでから**アンインストール**を押します。

![アンインストールボタンを赤枠で表示](/guide/en/deploy_on_a_machine_39_uninstall.webp "アンインストールを押す")
![アンインストールのダイアログ、アンインストールボタンを赤枠で表示](/guide/en/deploy_on_a_machine_40_uninstall_dialog.webp "読んでからアンインストールを押す")

ほとんどのアプリはデータが残ります。Ayakaleaf、Hermes WebUI、AstrBotは例外で、ダイアログの赤い文字に、データが削除されて元に戻せないことが書かれています。残したいデータは先にコピーしておきます。

![Ayakaleafのアンインストールダイアログの赤い文字](/guide/en/deploy_ayakaleaf_51_uninstall_dialog.webp)

## Neutrinoハブ全体のアンインストール

クライアント、エージェント、ハブの順に操作します。

### ステップ1：クライアント

各デバイスでクライアントの**ハブ**ページを開き、**離脱**を押します。ボタンが**もう一度押すと離脱**に変わり、もう一度押すと実行されます。

そのあとプログラムをアンインストールします。方法は[プログラムのアンインストール](#プログラムのアンインストール)を参照してください。AndroidとiOSでは、アプリをそのまま削除します。

![ハブページ、離脱ボタンを赤枠で表示](/guide/en/hub_uninstall_01_leave.webp "離脱を押す")
![ボタンがもう一度押すと離脱に変わった状態](/guide/en/hub_uninstall_01b_leave_armed.webp "もう一度押す")

クライアントがハブに接続できない場合は、パネルの**クライアント**ページで、その行の**削除**を押します。コマンドラインで離脱する場合は、`nclient hub leave <hub>`を実行します。`<hub>`はハブの名前か、`nclient hub list`でのハブの番号です。

### ステップ2：エージェント

パネルの**エージェント**ページで、各マシンの行の**登録を解除**を押し、ダイアログでも**登録を解除**を押します。そのあと、そのコンピューターでプログラムをアンインストールします。コマンドラインで離脱する場合は、`sudo nagent leave`を実行します。

![その行の登録を解除ボタンを赤枠で表示](/guide/en/hub_uninstall_02_forget.webp)

### ステップ3：ハブ

バックアップを残す場合は、先に**設定**ページで**バックアップをダウンロード**を押し、ボールトのパスフレーズを控えます。そのあとプログラムをアンインストールします。このコンピューターのエージェントは別にアンインストールします。

![設定アーカイブセクション、バックアップをダウンロードボタンを赤枠で表示](/guide/en/hub_uninstall_03_backup.webp)

自分のファイル、Giteaのリポジトリ、コンテナのデータは、コンピューターに残ります。

## プログラムのアンインストール

インストールパッケージの名前は`neutrino-hub`、`neutrino-agent`、`neutrino-client`です。次の表の`<package-name>`は、このうちの1つです。

| OS       | アンインストール方法                                                                                                     |
| -------- | ------------------------------------------------------------------------------------------------------------------------ |
| Debian系 | `sudo apt remove <package-name>`。設定と状態は残ります                                                                   |
| RHEL系   | `sudo dnf remove <package-name>`。設定と状態は残ります                                                                   |
| Arch系   | `sudo pacman -R <package-name>`。設定と状態は残ります                                                                    |
| Windows  | Windowsの設定の**アプリ**で、**Neutrino Hub**、**Neutrino Agent**、**Neutrino Client**のいずれかをアンインストールします |
| macOS    | アンインストーラーはありません。下の対応するコマンドを実行します                                                         |

Debian系で`sudo apt purge <package-name>`を実行すると、設定と状態も一緒に削除されます。ハブのボールトも削除され、元に戻せるのはバックアップだけです。

Windowsでクライアントをアンインストールするときに**Keep my configuration**にチェックを入れると、参加していたハブの情報が残ります。

インストールスクリプトでもアンインストールできます。macOS と Linux では次を実行します。

```sh
curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- --uninstall
```

Windows では次を実行します。

```powershell
& ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) -Uninstall
```

スクリプトはこのシステムにある Neutrino Hub のプログラムを一覧にして一度だけ確認し、クライアント、エージェント、ハブの順にアンインストールします。設定はすべて残ります。後ろに `hub`、`agent`、`client` のどれかを付けるとそれだけをアンインストールし、`--yes`（Windows では `-Yes`）を付けると確認しません。

## macOSでのアンインストール

ハブをアンインストールするときは、先に`sudo nhub reset network`を実行してから、次のコマンドを実行します。

```bash
sudo launchctl bootout system/com.neutrino.hub
sudo rm -rf "/Library/Application Support/Neutrino/hub/app" "/Applications/Neutrino Hub.app"
sudo rm -f /Library/LaunchDaemons/com.neutrino.hub.plist /usr/local/bin/nhub
```

エージェントをアンインストールするときは、次のコマンドを実行します。

```bash
sudo nagent service uninstall
sudo rm -rf "/Library/Application Support/Neutrino/agent" /Library/Logs/Neutrino/agent
```

クライアントをアンインストールするときは、次のコマンドを実行します。

```bash
sudo launchctl bootout system/com.neutrino.client.daemon
sudo rm -f /Library/LaunchDaemons/com.neutrino.client.*.plist /usr/local/bin/nclient
sudo rm -rf "/Applications/Neutrino Client.app"
```

## 各部分のアンインストールで削除される内容

ハブをアンインストールすると、インストールパッケージのアンインストールスクリプトがまずネットワークをOSに返し、そのあとプログラムを削除します。

エージェントをアンインストールすると、アプリが追加したサービスとスケジュールされたタスクが削除されます。AIツールは元の設定に戻り、デスクトップ共有はオフになります。共有とアカウント（OSのSMBサービスは引き続き提供されます）、リポジトリ、アカウント内のデータ、コンテナのデータは残ります。

自分のアカウントのClaude Code、そのセッション、自分のファイルには影響しません。

SELinuxが有効なOSでは、ファイル共有がOSのスイッチ`samba_export_all_rw`をオンにしています。`sudo nagent service uninstall`を実行したあとも、このスイッチはオンのままです。オフにする場合は、次のコマンドを実行します。

```bash
sudo setsebool -P samba_export_all_rw off
```

## インストール直後の状態への復帰

プログラムはアンインストールせず、インストール直後の状態に戻すだけなら、次のコマンドを実行します。どのコマンドも最初に`[y/N]`の確認が表示されます。`--yes`を付けると表示されません。Windowsでは管理者のPowerShellを使い、`sudo`を外します。

- `sudo nhub reset network`は、ネットワークをこのコンピューターに返し、パネルを止めます。設定は変わりません。
- `sudo nhub reset all`は、設定をサンプルの状態に戻し、ボールトの鍵、ハブの鍵、パネルの証明書を削除して、サービスを止めます。そのあと`sudo nhub setup`を実行して設定し直します。デバイスはすべて新しいリンクで参加し直す必要があります。

## アンインストール後に残る内容

不要になったら、手動で削除します。てください。次の表の`<part>`は`hub`、`agent`、`client`のいずれかです。

| 内容                               | Linux                           | macOS                                                 | Windows                                 |
| ---------------------------------- | ------------------------------- | ----------------------------------------------------- | --------------------------------------- |
| 設定                               | `/etc/neutrino/<part>`          | `/Library/Application Support/Neutrino/<part>/config` | `C:\ProgramData\Neutrino\<part>\config` |
| 状態                               | `/var/lib/neutrino/<part>`      | `/Library/Application Support/Neutrino/<part>/state`  | `C:\ProgramData\Neutrino\<part>\state`  |
| ログ                               | `/var/log/neutrino/<part>`      | `/Library/Logs/Neutrino/<part>`                       | `C:\ProgramData\Neutrino\<part>\log`    |
| アカウントごとのクライアントの設定 | `~/.config/neutrino/client`     | `~/Library/Application Support/Neutrino/client`       | `%APPDATA%\Neutrino\client`             |
| CloudCLI、Codeg、SiYuanのデータ    | `~/.local/share/neutrino/agent` | `~/Library/Application Support/Neutrino/agent`        | `%LOCALAPPDATA%\Neutrino\agent`         |

Windowsでは、インストーラーが`C:\ProgramData\Neutrino`の下のフォルダーを確認します。ほかのアカウントが作ったフォルダーやリンクがあると、インストーラーはその名前を変え、フォルダーを作り直します。そのため、ディレクトリジャンクション（junction）でこれらのフォルダーを別のドライブに移すことはできません。
