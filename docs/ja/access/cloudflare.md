---
description: "Neutrinoハブは、お使いのドメインとCloudflareで自宅への接続を用意します。グローバルアドレスがなくても、スマートフォンとノート型のコンピューターで外出先から自宅のコンピューターにアクセスできます。"
---

# Cloudflare Tunnel

Cloudflare TunnelはCloudflareのトンネルサービスです。ハブが実行するcloudflaredはCloudflareのネットワークとの接続を保ち、クライアントはお使いのドメインの下のホスト名を通じてハブに接続します。トンネルとそのホスト名のDNSレコードは、ハブが自分で作成します。デバイスとハブの間の通信は暗号化されていて、Cloudflareからは読めません。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| 無料アカウントのクォータ | 値                                               |
| ------------------------ | ------------------------------------------------ |
| トンネル                 | 無料アカウントで使えます。ハブが使うのは1本      |
| ドメイン                 | Cloudflareに追加済みのドメインが1つ必要          |
| 確認日                   | 2026-12-24（Cloudflareの公式サイトの情報が優先） |

始める前に、Cloudflareのアカウントを用意し、そのアカウントにドメインを1つ追加しておく必要があります。Cloudflare Tunnelだけをオンにしている場合、ハブは[アプリ共有](/ja/share/web_share)のリンクを生成しません。

## APIトークンを作成する

ハブはAPIトークンを使ってトンネルとDNSレコードを作成します。このトークンには3つの権限が必要です。Account / Cloudflare Tunnel / Edit、Zone / DNS / Edit、Zone / Zone / Readです。

1. [Cloudflare](https://dash.cloudflare.com/)にログインしてユーザー設定を開きます。**API credentials**の下の**API tokens**をクリックし、**Create token**を押します。

   ![API tokensページ。Create tokenボタンが赤枠で囲まれている](/guide/en/access_cloudflare_10_tokens.webp)

1. **Token name**に`neutrino`と入力します。**Policies**のゾーンの権限は**Include**と**All zones**のままにするか、自分のドメインだけを選びます。検索欄に`DNS`と入力し、**DNS**の行の**Edit**と、**Zone**の行の**Read**にチェックを入れます。

   ![ゾーンの権限。DNSのEditとZoneのReadにチェックが入り、赤枠で囲まれている](/guide/en/access_cloudflare_11_zone_policy.webp)

1. **Add new policy**を押して、アカウントの権限を1つ追加します。**Include**と**All accounts**のままにし、検索欄に`Cloudflare Tunnel`と入力します。**Cloudflare Tunnel**の行の**Edit**にチェックを入れます。**Token expiration**は**No expiration**のままにします。

   ![アカウントの権限。Cloudflare TunnelのEditにチェックが入り、赤枠で囲まれている](/guide/en/access_cloudflare_12_account_policy.webp)

1. **Token Summary**ページで2つの権限を確認し、**Create Token**を押します。

   ![Token Summaryページに2つの権限が並び、Create Tokenボタンが赤枠で囲まれている](/guide/en/access_cloudflare_13_summary.webp)

1. ページに表示されたトークンをコピーします。トークンが表示されるのはこの1回だけです。

## パネルでオンにする

1. パネルの左のサイドバーで**外部アクセス**をクリックし、**外部アクセスを追加**を押します。**Cloudflare Tunnel**にチェックを入れ、ダイアログ下部の**閉じる**を押します。

   ![外部アクセスを追加の一覧。Cloudflare Tunnelが赤枠で囲まれている](/guide/en/access_cloudflare_01_add.webp)

1. **Cloudflare Tunnel**カードの**有効にする**スイッチをオンにし、**外部アクセスを適用**を押します。カードの下に**状態**と**設定**が表示され、状態は**未設定**になります。

   ![Cloudflare Tunnelカードの有効にするスイッチが赤枠で囲まれている](/guide/en/access_cloudflare_02_enable.webp)

1. **APIトークン**にトークンを貼り付け、**Cloudflare Tunnelを適用**を押します。ハブはCloudflareでトークンを確認し、問題がなければ保存して、トークンで読めるドメインを**ドメイン**に一覧表示します。

   ![APIトークンの行が赤枠で囲まれている。図のトークンは例](/guide/en/access_cloudflare_03_token.webp)

1. **ドメイン**で自分のドメインを選び、**サブドメイン**に`hub`などの名前を入力します。その下に、`hub.example.com`のような完全なホスト名が表示されます。もう一度**Cloudflare Tunnelを適用**を押します。ハブはトンネルとそのホスト名のDNSレコードを作成してから接続します。

   ![example.comを選び、サブドメインはhub。Cloudflare Tunnelを適用ボタンが赤枠で囲まれている](/guide/en/access_cloudflare_04_domain.webp)

1. 状態が**接続済み**になるまで待ちます。**クライアントの接続先アドレス**には`cf://`とホスト名が表示され、**接続**にはcloudflaredが接続しているCloudflareのデータセンターが表示されます。

   ![状態に接続済みと表示され、クライアントの接続先アドレスは例](/guide/en/access_cloudflare_05_connected.webp)

各状態の意味は次のとおりです。

| 状態                         | 意味                                                                                        |
| ---------------------------- | ------------------------------------------------------------------------------------------- |
| **オフ**                     | Cloudflare Tunnelカードがオフです                                                           |
| **未設定**                   | トークンがまだ保存されていないか、ドメインとサブドメインをまだ選んでいません                |
| **ボールトがロック中**       | ハブがトークンを読み取れません                                                              |
| **接続中**                   | cloudflaredは動いていますが、まだCloudflareに接続していません                               |
| **接続済み**                 | cloudflaredが少なくとも1つのCloudflareのデータセンターに接続しています                      |
| **トークンが拒否されました** | Cloudflareがこのトークンを受け付けません。トークンの3つの権限を確認します                   |
| **ホスト名が使用済み**       | このホスト名には、ハブが作成したものではないDNSレコードがあります。別のサブドメインにします |
| **エラー**                   | cloudflaredが停止しました                                                                   |

ハブは、自分で作成していないDNSレコードを置き換えません。そのレコードは、自分のWebサイトや別のサービスのものかもしれないからです。

## 接続を確認する

参加済みのデバイスはこのアドレスを自動で受け取るので、参加し直す必要はありません。クライアントでハブの行の**詳細**を押します。**各経路**のCloudflareの行に**ハンドシェイク完了**と表示されれば、設定は成功です。

![クライアントの詳細の各経路。Cloudflareの行が赤枠で囲まれている](/guide/en/access_cloudflare_30_client_paths.webp)

## 運用する

- **ホスト名を変える：**新しいドメインまたはサブドメインを選び、**Cloudflare Tunnelを適用**を押します。ハブは新しいDNSレコードを作成してから、古いレコードを削除します。
- **一時的に止める：**カードの**有効にする**をオフにします。cloudflaredは止まり、トンネルとDNSレコードは残ります。
- **使うのをやめる：** **APIトークン**の行で**削除**を押し、ダイアログでもう一度**削除**を押します。ハブはCloudflare上のトンネルとそのDNSレコードを削除し、Cloudflare経由で接続しているクライアントは切断されます。トークン自体は、Cloudflareの**API tokens**ページで削除します。
- **トークンを変える：** **APIトークン**の行で**置き換え**を押し、新しいトークンを貼り付けて**Cloudflare Tunnelを適用**を押します。

Cloudflare Tunnelだけで接続しているクライアントは、この方法をオフにするとハブに接続できなくなります。そのアドレスをもう一度受け取るには、別の方法で一度ハブに接続する必要があります。
