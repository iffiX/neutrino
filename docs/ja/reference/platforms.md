---
description: "Neutrinoハブは、ハブ、エージェント、クライアントをLinux、Windows、macOSにインストールでき、スマートフォン向けにはAndroidとiPhoneのクライアントがあります。このページでは各アプリが対応するOSを一覧にします。"
---

# 対応プラットフォーム

Neutrinoハブはすべて64ビット版で、32ビット版はありません。Linux、Windows、macOSにはハブ、エージェント、クライアントをインストールでき、スマートフォンにはクライアントだけがあります。

## ハブ、エージェント、クライアント

自分のOSの行を探します。右の3列が、ダウンロードするパッケージの種類です。

| OS                                                        | アーキテクチャ | ハブ           | エージェント   | クライアント                                           |
| --------------------------------------------------------- | -------------- | -------------- | -------------- | ------------------------------------------------------ |
| Debian 12以降、Ubuntu 22.04以降、Raspberry Pi OS 64ビット | x86-64、ARM64  | `.deb`         | `.deb`         | `.deb`                                                 |
| RHEL 9系（AlmaLinux、Rocky）、Fedora                      | x86-64、ARM64  | `.rpm`         | `.rpm`         | `.rpm`                                                 |
| Arch、EndeavourOS、Manjaro                                | x86-64         | `.pkg.tar.zst` | `.pkg.tar.zst` | `.pkg.tar.zst`                                         |
| Windows 10 1809以降、Windows 11                           | x86-64         | `.msi`         | `.msi`         | `.msi`                                                 |
| macOS 13以降、Appleシリコン                               | ARM64          | `.pkg`         | `.pkg`         | `.pkg`                                                 |
| macOS 13以降、Intel                                       | x86-64         | `.pkg`         | `.pkg`         | `.pkg`                                                 |
| Android 8.0以降                                           | arm64-v8a      | なし           | なし           | `.apk`                                                 |
| iOS 16以降                                                | arm64          | なし           | なし           | `.ipa`。署名なしのため、自分で署名してからインストール |

Linuxパッケージに必要なglibcは2.34以降です。RHEL 9系では先にEPELを有効にします。インストールスクリプトが自動で有効にし、Fedoraでは不要です。Linuxでクライアントを動かすには、デスクトップセッションが必要です。

Windows版はx86-64だけです。RustDeskにWindowsのARM64版がないためです。

ハブのセットアップは、同じマシンにエージェントも1つインストールします。Archでも同じです。

上の各ファイルと`SHA256SUMS`は、同じリリースタグにあります。

## 実行ユーザー

ハブとエージェントは管理者として動き、クライアントは自分のアカウントで動きます。

| プログラム         | Linux            | macOS              | Windows          |
| ------------------ | ---------------- | ------------------ | ---------------- |
| ハブ、エージェント | root             | root、LaunchDaemon | SYSTEM           |
| クライアント       | 自分のアカウント | 自分のアカウント   | 自分のアカウント |

エージェントにはウィンドウがありません。スマートフォンのクライアントは、アプリそのものです。

## バージョンの互換性

0.0.7のハブは、0.6と0.7のエージェントとクライアントを受け入れます。0.7のクライアントは0.6のハブにも接続でき、このときパフォーマンステストは使用中の経路だけを測ります。0.7のエージェントが0.6のハブに接続すると、ハブは接続を拒否します。先にハブをアップグレードします。

0.5以前のエージェントとクライアントが0.7のハブに接続しても、何の応答も返りません。そのため再インストールし、新しいリンクで参加し直します。[0.5からのアップグレード](/ja/hub/upgrade)を参照してください。

## ネットワークモード

サーバーモードは3つのOSすべてにあります。ルーターとサイドゲートウェイはLinuxだけです。

| モード                       | Linux | Windows | macOS |
| ---------------------------- | ----- | ------- | ----- |
| サーバー                     | あり  | あり    | あり  |
| ルーター（ワンアームを含む） | あり  | なし    | なし  |
| サイドゲートウェイ           | あり  | なし    | なし  |

各モードに対応するバージョンは、[ネットワーク形態：サーバー、ルーター、サイドゲートウェイ](/ja/hub/network)を参照してください。

## アプリ

マシンで動かせないアプリは、**モジュールを追加**ダイアログでグレー表示になります。

| アプリ                    | Linux                                | Windows                | macOS                | その他の要件                                                                                     |
| ------------------------- | ------------------------------------ | ---------------------- | -------------------- | ------------------------------------------------------------------------------------------------ |
| リモートデスクトップ      | あり                                 | あり                   | あり                 | エージェントに付属                                                                               |
| ファイル共有              | Debian、RHEL、Archの3系統            | OSに付属               | OSに付属             | LinuxではOSのSamba 4.15以降                                                                      |
| ターミナル                | あり                                 | あり                   | あり                 | エージェントに付属                                                                               |
| SSHサーバー               | amd64、arm64                         | amd64                  | Appleシリコン、Intel | エージェントに付属                                                                               |
| VS Code                   | amd64、arm64                         | amd64                  | Appleシリコン、Intel | 先にMicrosoftの条項への同意が必要。デスクトップ版にはデスクトップが必要                          |
| VSCodium                  | amd64、arm64                         | amd64                  | Appleシリコン、Intel | デスクトップ版にはデスクトップが必要                                                             |
| code-server               | amd64、arm64                         | なし                   | Appleシリコン、Intel | 0.7.8からサポート対象外。新規インストールは不可                                                  |
| Grok Build デスクトップ版 | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | 通常のプログラムで、デスクトップが必要。macOS 12以降                                             |
| ZCode                     | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | 通常のプログラムで、デスクトップが必要。macOS 13以降                                             |
| OpenIDEA                  | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | デスクトップ版にはデスクトップが必要。WindowsではOpenIDEA 0.1.63から                             |
| Gitea                     | amd64、arm64                         | amd64                  | Appleシリコン、Intel | WindowsとmacOSでは、git 2.0以降を自分でインストールする必要あり                                  |
| CloudCLI                  | amd64、arm64                         | amd64                  | Appleシリコン、Intel | Claude Codeを同梱。**AIツールでハブのゲートウェイを使用**でClaude Codeの行をオンにすることを推奨 |
| Codeg                     | amd64、arm64                         | amd64                  | Appleシリコン、Intel |                                                                                                  |
| DeepSeek Harness          | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | macOS 13.5以降                                                                                   |
| CodeBuddy Code            | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | macOS 13.5以降                                                                                   |
| Kimi Code                 | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel |                                                                                                  |
| Hermes WebUI              | **コンテナ**を動かせるシステムすべて | amd64                  | Appleシリコン、Intel | **コンテナ**が必要。推奨メモリ1 GiB                                                              |
| Ayakaleaf                 | **コンテナ**を動かせるシステムすべて | amd64                  | Appleシリコン、Intel | **コンテナ**が必要。推奨メモリ3 GiB                                                              |
| AstrBot                   | **コンテナ**を動かせるシステムすべて | amd64                  | Appleシリコン、Intel | **コンテナ**が必要。推奨メモリ1 GiB                                                              |
| SiYuan                    | amd64、arm64                         | amd64                  | Appleシリコン、Intel |                                                                                                  |
| Claude Code               | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | 通常のプログラムで、ターミナルで実行                                                             |
| Codex                     | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | 通常のプログラムで、ターミナルで実行                                                             |
| OpenCode                  | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | 通常のプログラムで、ターミナルで実行                                                             |
| Grok Build                | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | 通常のプログラムで、ターミナルで実行。macOS 13.5以降                                             |
| MiniMax Code              | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | 通常のプログラムで、ターミナルで実行。macOS 13.5以降                                             |
| Qoder CLI                 | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | 通常のプログラムで、ターミナルで実行。macOS 13.5以降                                             |
| Copilot CLI               | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | 通常のプログラムで、ターミナルで実行                                                             |
| Gemini CLI                | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | 通常のプログラムで、ターミナルで実行。macOS 13.5以降                                             |
| pi                        | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | 通常のプログラムで、ターミナルで実行                                                             |
| Antigravity CLI           | amd64、arm64                         | amd64、arm64           | Appleシリコン、Intel | 通常のプログラムで、ターミナルで実行                                                             |
| Ollama                    | amd64、arm64                         | amd64                  | Appleシリコン、Intel | Linuxではシステムのzstdを自動でインストール。macOS 14以降                                        |
| ComfyUI                   | amd64、arm64                         | amd64                  | Appleシリコン        | macOS 14以降                                                                                     |
| コンテナ                  | Debian、RHEL、Archの3系統            | amd64、ビルド19041以降 | 13以降               | LinuxではシステムのPodman 3.4以降                                                                |

この3系統に属さないLinux（Alpineなど）にはコンテナがないため、Hermes WebUI、Ayakaleaf、AstrBotも動かせません。

Windowsのコンテナが実際に動作確認されているのは、ビルド26100だけです。19041は、インストールパッケージが受け付ける最低のバージョンです。

**AIツールでハブのゲートウェイを使用**はcc-switchを使います。LinuxとWindowsのamd64とarm64、macOSのAppleシリコンとIntelに対応します。
