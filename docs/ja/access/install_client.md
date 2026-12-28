---
description: "Neutrinoハブには、Windows、macOS、Linux、Android、iPhone向けのクライアントがあります。インストールしてQRコードを読み取れば参加でき、自宅のコンピューターのアプリやファイルを開けます。"
---

# クライアントをインストールする

マシン上のアプリやファイルを使うには、スマートフォンかコンピューターにクライアントをインストールします。

スマートフォンのクライアントは**Neutrino**という名前のアプリです。コンピューターのクライアントは**Neutrino Client**という名前のウィンドウプログラムです。使うデバイスごとにインストールします。インストールしたら、[ハブに参加する](/ja/access/join)を参照してデバイスをハブに参加させます。

## 対応OSを確認する

| デバイス              | 動作要件                                                                                                  | 対応を始めたNeutrinoハブのバージョン |
| --------------------- | --------------------------------------------------------------------------------------------------------- | ------------------------------------ |
| Linuxコンピューター   | デスクトップ環境のあるDebian 12、Ubuntu 22.04、Fedora、RHEL 9、AlmaLinux 9またはそれ以降、Arch系（amd64） | 0.2.0                                |
| Windowsコンピューター | Windows 10 1809以降、amd64                                                                                | 0.2.0                                |
| Mac                   | macOS 13以降、AppleシリコンまたはIntel                                                                    | 0.2.0                                |
| Android               | Android 8.0以降、64ビットARM                                                                              | 0.5.0                                |
| iPhone                | iOS 16以降                                                                                                | 0.6.0                                |

## Androidスマートフォンにインストールする

スマートフォンのカメラかWeChatでQRコードを読み取り、ダウンロードしてインストールします。

![Androidクライアントのダウンロードページを開くQRコード](/home/qr_app.svg)

## iPhoneにインストールする

アプリはApp StoreにもTestFlightにもありません。`.ipa`ファイルをダウンロードし、自分のApple IDで署名してからインストールします。手順は[iOSアプリ](/ja/access/ios)を参照してください。

## コンピューターにインストールする

1. ターミナルを開きます。Linuxでは「端末」アプリを、macOSでは「アプリケーション」の「ユーティリティ」にある「ターミナル」を開きます。WindowsではスタートメニューでPowerShellを検索して開きます。次のコマンドは普段使っているアカウントで実行します。rootでは実行せず、先頭に`sudo`も付けません。

1. 次のコマンドをコピーしてターミナルに貼り付け、Enterキーを押します。4つのコマンドはどれも同じクライアントをインストールし、スクリプトは速いほうのサイトからダウンロードします。中国本土にいる場合は、スクリプトを速く取得できるCNBのコマンドを選びます。

   ::: code-group

   ```bash [Linux、macOS]
   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- client
   ```

   ```powershell [Windows]
   & ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) client
   ```

   ```bash [CNB Linux、macOS]
   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh -s -- client
   ```

   ```powershell [CNB Windows]
   & ([scriptblock]::Create((irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1))) client
   ```

   :::

1. 管理者権限の確認が表示されたら、一度だけ許可します。LinuxとmacOSでは、このコンピューターのログインパスワードを入力するようターミナルに表示されます。入力中の文字は画面に表示されません。入力したらEnterキーを押します。Windowsでは許可のダイアログが開くので、「はい」を選びます。

1. スクリプトが終わるまで待ちます。ターミナルの最後に`Installed`と表示され、次の行にハブへの参加の案内が出たら、インストールは完了です。

   ```text
   neutrino-client_0.7.6_amd64.deb matches its SHA256SUMS line
   Installing neutrino-client_0.7.6_amd64.deb
   ...
   Installed neutrino-client_0.7.6_amd64.deb
   Next, join this computer to a hub: nclient hub join '<client link from the hub's Clients page>'
   ```

1. クライアントを開きます。アプリケーションメニューかスタートメニューで**Neutrino Client**を探すか、`nclient gui`を実行します。ウィンドウが開くと**ハブ**ページが表示されます。上に**まだハブに参加していません**と表示され、その下にリンクを貼り付ける入力欄があります。

   ![クライアントのウィンドウ。まだハブに参加しておらず、入力欄が赤枠で囲まれている](/guide/en/access_install_client_02_empty.webp)

クライアントのアイコンはトレイにあります。ウィンドウを閉じてもクライアントは動き続けます。完全に終了するには、トレイのメニューで**終了**をクリックします。

## スクリプトを使わずにインストールする

スクリプトを実行したくない場合は、リリースページからダウンロードできます。ファイル名は`neutrino-client`で始まり、拡張子は`.deb`、`.rpm`、`.pkg.tar.zst`、`.pkg`、`.msi`のいずれかです。使っているOSに合わせて選びます。

ダウンロードしたら、OSに合わせてインストールします。

- **Debian系：** `sudo apt install ./<file>`を実行します。
- **RHEL系：** `sudo dnf install ./<file>`を実行します。
- **Arch系：** `sudo pacman -U <file>`を実行します。
- **macOSとWindows：**ファイルをダブルクリックします。

## アップグレードする

コンピューターとAndroidのクライアントは、**設定**ページで自分自身を更新できます。詳しくは[デスクトップクライアントの設定](/ja/access/desktop#設定)を参照してください。

ハブをアップグレードしたあと、クライアントの行に**バージョンが古すぎます · クライアントを更新**と表示されることがあります。その場合は**設定**ページで更新するか、上のコマンドをもう一度実行します。新しいインストールパッケージをダウンロードし、古いバージョンの上にそのままインストールしてもかまいません。

iPhoneでは、新しい`.ipa`に署名してインストールします。参加済みのハブはすべて残るので、参加し直す必要はありません。

0.5からアップグレードする場合は手順が異なります。[0.5からのアップグレード](/ja/hub/upgrade)を参照してください。
