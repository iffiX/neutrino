---
description: "Neutrinoハブのパネルにあるすべてのメニューと、それぞれに対応するマニュアルのページを一覧にした表です。"
---

# パネルメニュー対応表

パネルメニュー対応表は、パネルの各メニュー名とマニュアルのページを対応づけた表です。

パネル左のサイドバーは2つの欄に分かれています。**ハブ**の欄は固定のページで、**エージェント**の欄はハブに参加した各マシンです。

## ハブの欄

下の図では、サイドバー上の各メニューの位置を赤枠で示しています。

| メニュー           | 英語の画面  | 内容                                                                                                        | マニュアルのページ                                                          | 図                                                                                                          |
| ------------------ | ----------- | ----------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| **ダッシュボード** | Dashboard   | リアルタイムのスループットとエージェントの数                                                                | [ダッシュボード](/ja/hub/dashboard)                                         | ![ダッシュボードページ。サイドバーのダッシュボードに赤枠](/guide/en/reference_panel_menu_01_dashboard.webp) |
| **ネットワーク**   | Network     | モード、公開範囲、パネルのポートと接続ポート                                                                | [ネットワーク形態：サーバー、ルーター、サイドゲートウェイ](/ja/hub/network) | ![ネットワークページ。サイドバーのネットワークに赤枠](/guide/en/reference_panel_menu_02_network.webp)       |
| **外部アクセス**   | Access      | 11種類の方法。**外部アクセスを追加**から加え、方法ごとにカードが1枚                                         | [外部アクセス：方法を選ぶ](/ja/access/ways_in)                              | ![外部アクセスページ。サイドバーの外部アクセスに赤枠](/guide/en/reference_panel_menu_03_overlay.webp)       |
| **プロキシ**       | Proxy       | 出口、振り分け、DNS                                                                                         | [プロキシ](/ja/hub/proxy)                                                   | ![プロキシページ。サイドバーのプロキシに赤枠](/guide/en/reference_panel_menu_04_proxy.webp)                 |
| **AI**             | AI          | すべてのAIツールが共有するエンドポイント、プロバイダー、使用量                                              | [AIゲートウェイ](/ja/hub/ai_gateway)                                        | ![AIページ。サイドバーのAIに赤枠](/guide/en/reference_panel_menu_05_ai.webp)                                |
| **エージェント**   | Agents      | 1行に1台のマシン。右上に**リンクで追加**と**SSHで追加**                                                     | [エージェント](/ja/hub/agents)                                              | ![エージェントページ。サイドバーのエージェントに赤枠](/guide/en/reference_panel_menu_06_agents.webp)        |
| **クライアント**   | Clients     | 上が**クライアント**パネル、下が**アプリ共有**パネル                                                        | [クライアント](/ja/hub/clients)、[アプリ共有](/ja/share/web_share)          | ![クライアントページ。サイドバーのクライアントに赤枠](/guide/en/reference_panel_menu_07_clients.webp)       |
| **サービス**       | Services    | **アプリ**、**AI**、**ファイル**、**ターミナル**、**リモートデスクトップ**の5つの節。右上に**アプリを宣言** | [既存のサービスを追加する](/ja/deploy/services)                             | ![サービスページ。サイドバーのサービスに赤枠](/guide/en/reference_panel_menu_08_services.webp)              |
| **認証情報**       | Credentials | **SSH鍵**、**ログイン情報**、**トークン**、**ハブが生成**                                                   | [データと外部への接続](/ja/hub/what_it_holds)                               | ![認証情報ページ。サイドバーの認証情報に赤枠](/guide/en/reference_panel_menu_09_credentials.webp)           |
| **設定**           | Settings    | パスワード、バックアップ、バージョン                                                                        | [設定：バックアップ、アップデート、パスワード](/ja/hub/settings)            | ![設定ページ。サイドバーの設定に赤枠](/guide/en/reference_panel_menu_10_settings.webp)                      |

## エージェントの欄

ハブに参加した各マシンが1項目ずつ、その名前で並びます。クリックするとそのマシンのページが開き、このページでアプリをインストールします。手順は[マシンにアプリをインストールする](/ja/deploy/on_a_machine)を参照してください。

![マシンのページ。サイドバーのmy-computerに赤枠](/guide/en/reference_panel_menu_11_machine.webp)

このページは上から順に、**モニター**、**モジュール**、**エージェント本体**の3つの部分に分かれています。

| 部分                 | 内容                                                              |
| -------------------- | ----------------------------------------------------------------- |
| **モニター**         | 稼働時間、負荷、ディスク、温度、CPUとメモリのグラフ、プロセス一覧 |
| **モジュール**       | **使用できるアカウント**、**モジュールの設定**                    |
| **エージェント本体** | バージョン、**エージェントを更新**、**再インストール**            |

## モジュールの設定のタブ

**モジュールの設定**の左側の各行が1つのアプリで、クリックするとそのタブが開きます。タブのタイトルの後ろにある2つの小さなラベルは、入手元と種類です。意味は[アプリの分類](/ja/deploy/app_kinds)を参照してください。各タブは下の表の順に並び、対応するマニュアルのページは次のとおりです。

| タブ                          | マニュアルのページ                                         |
| ----------------------------- | ---------------------------------------------------------- |
| **ターミナル**                | [ターミナル](/ja/deploy/terminal)                          |
| **SSHサーバー**               | [SSH](/ja/deploy/ssh)                                      |
| **リモートデスクトップ**      | [リモートデスクトップ](/ja/deploy/remote_desktop)          |
| **ファイル共有**              | [ファイル共有](/ja/deploy/file_share)                      |
| **Gitea**                     | [Gitea](/ja/deploy/gitea)                                  |
| **Ollama**                    | [Ollama](/ja/deploy/ollama)                                |
| **ComfyUI**                   | [ComfyUI](/ja/deploy/comfyui)                              |
| **VS Code**                   | [VS Code](/ja/deploy/vscode)                               |
| **VSCodium**                  | [VSCodium](/ja/deploy/vs_codium)                           |
| **Grok Build デスクトップ版** | [Grok Build デスクトップ版](/ja/deploy/grok_build_desktop) |
| **ZCode**                     | [ZCode](/ja/deploy/zcode)                                  |
| **OpenIDEA**                  | [OpenIDEA](/ja/deploy/openidea)                            |
| **CloudCLI**                  | [CloudCLI](/ja/deploy/cloudcli)                            |
| **Codeg**                     | [Codeg](/ja/deploy/codeg)                                  |
| **DeepSeek Harness**          | [DeepSeek Harness](/ja/deploy/dsh)                         |
| **CodeBuddy Code**            | [CodeBuddy Code](/ja/deploy/codebuddy_code)                |
| **Kimi Code**                 | [Kimi Code](/ja/deploy/kimi_code)                          |
| **Claude Code**               | [Claude Code](/ja/deploy/claude_code)                      |
| **Codex**                     | [Codex](/ja/deploy/codex)                                  |
| **OpenCode**                  | [OpenCode](/ja/deploy/opencode)                            |
| **Grok Build**                | [Grok Build](/ja/deploy/grok_build)                        |
| **MiniMax Code**              | [MiniMax Code](/ja/deploy/minimax_code)                    |
| **Qoder CLI**                 | [Qoder CLI](/ja/deploy/qoder_cli)                          |
| **Copilot CLI**               | [Copilot CLI](/ja/deploy/copilot_cli)                      |
| **Gemini CLI**                | [Gemini CLI](/ja/deploy/gemini_cli)                        |
| **pi**                        | [pi](/ja/deploy/pi)                                        |
| **Antigravity CLI**           | [Antigravity CLI](/ja/deploy/agy)                          |
| **SiYuan**                    | [SiYuan](/ja/deploy/siyuan)                                |
| **コンテナ**                  | [コンテナ](/ja/deploy/containers)                          |
| **Hermes WebUI**              | [Hermes WebUI](/ja/deploy/hermes_webui)                    |
| **Ayakaleaf**                 | [Ayakaleaf](/ja/deploy/ayakaleaf)                          |
| **AstrBot**                   | [AstrBot](/ja/deploy/astrbot)                              |

## 外部アクセスのカード

**外部アクセス**ページの各カードに対応するマニュアルのページは次のとおりです。

| カード                | マニュアルのページ                         |
| --------------------- | ------------------------------------------ |
| **NetBird**           | [NetBird](/ja/access/netbird)              |
| **EasyTier**          | [EasyTier](/ja/access/easytier)            |
| **Tailscale**         | [Tailscale](/ja/access/tailscale)          |
| **自分のfrpサーバー** | [自分のfrpサーバー](/ja/access/frps)       |
| **SakuraFrp**         | [SakuraFrp](/ja/access/sakurafrp)          |
| **OpenFrp**           | [OpenFrp](/ja/access/openfrp)              |
| **ChmlFrp**           | [ChmlFrp](/ja/access/chmlfrp)              |
| **SSHリレー**         | [SSHリレー](/ja/access/vps)                |
| **直接接続**          | [直接接続](/ja/access/direct)              |
| **DDNS**              | [DDNS](/ja/access/ddns)                    |
| **Cloudflare Tunnel** | [Cloudflare Tunnel](/ja/access/cloudflare) |

## 狭い画面と以前の名前

スマートフォンのブラウザーのような狭い画面や縦向きの画面では、サイドバーが下部のアイコンの列に変わり、**ハブ**の欄のページだけになります。マシンのページに入るには、先に**エージェント**のアイコンをタップします。

![スマートフォンの幅で表示したパネル。下部のアイコンの列に赤枠](/guide/en/reference_panel_menu_12_phone.webp)

0.0.5を使っていた場合、**デバイス**ページは現在**エージェント**という名前です。**ターミナル**、**ファイル**、**モジュール**の3ページはなくなり、その内容はどれもマシンのページにあります。

サイドバー下部の**ログアウト**はボタンで、ページではありません。
