---
description: "NeutrinoハブでTailscaleを設定すると、グローバルアドレスがなくても、スマートフォンやノート型のコンピューターから外出先で自宅につながります。パネルにOAuthクライアントを1つ入力するとオンにできます。"
---

# Tailscale

Tailscaleは、手持ちのデバイスで仮想ネットワークを組むソフトウェアで、この仮想ネットワークをtailnetと呼びます。ハブは、Tailscaleのコンソールで作成したOAuthクライアントでtailnetに参加します。クライアントは、tailnet上のハブのアドレスに接続します。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| 無料アカウントのクォータ | 値                                                    |
| ------------------------ | ----------------------------------------------------- |
| ユーザー                 | 6人まで                                               |
| タグ付きデバイス         | 50台まで。ハブと各クライアントがそれぞれ1台と数えます |
| 用途                     | 非商用利用のみ                                        |
| 確認日                   | 2026-12-24（Tailscaleの公式サイトの情報が優先）       |

始める前に、デバイスを[ハブに参加](/ja/access/join)させ、そのデバイスの**仮想ネットワーク**権限をオンにしておく必要があります。手順は[クライアント](/ja/hub/clients)を参照してください。クライアントにTailscaleのアカウントは必要ありません。

Tailscaleだけをオンにした場合、ハブは[アプリ共有](/ja/share/web_share)のリンクを生成しません。1台のデバイスが同時に使えるのは、[NetBird](/ja/access/netbird)、[EasyTier](/ja/access/easytier)、Tailscaleのうち1つだけです。iPhoneでは、Tailscale自身のアプリをインストールします。[iOSアプリ](/ja/access/ios)を参照してください。

## ポリシーにタグを追加する

ハブと各クライアントは、1つのタグを付けてtailnetに参加します。このページでは`tag:neutrino`を使います。タグは、先にtailnetのポリシーファイルに書いておきます。

1. [Tailscale](https://login.tailscale.com/)を開き、登録してログインし、コンソールに入ります。

1. 左のサイドバーで**Access controls**をクリックし、**JSON editor**をクリックします。1行目の`{`の下に次の1行を追加し、**Save**を押します。

   ```json
   "tagOwners": {"tag:neutrino": ["autogroup:admin"]},
   ```

   ![JSON editor。追加したtagOwnersの行とSaveボタンが赤枠で囲まれている](/guide/en/access_tailscale_10_policy.webp)

   ファイルにすでに`tagOwners`がある場合は、もう1つ追加せず、既存の`tagOwners`の中に次の項目を加えます。

   ```json
   "tag:neutrino": ["autogroup:admin"]
   ```

## OAuthクライアントを作成する

1. 左のサイドバーで**Settings**をクリックし、**Trust credentials**をクリックして、**+ Credential**を押します。

   ![Trust credentialsページ。Credentialボタンが赤枠で囲まれている](/guide/en/access_tailscale_11_trust.webp)

1. **OAuth**を選びます。**Description**に`neutrino`などの名前を入力し、**Continue**を押します。

   ![New credentialページ。OAuthとContinueが赤枠で囲まれている](/guide/en/access_tailscale_12_new.webp)

1. **Keys**の下にある**Auth Keys**を探し、**Write**にチェックを入れます。その下の**Tags**で`tag:neutrino`を選びます。ほかの権限にはチェックを入れないでください。

   ![Auth KeysのWriteにチェックが入り、Tagsでtag:neutrinoが選ばれている](/guide/en/access_tailscale_13_scope.webp)

1. ページ下部の**Generate credential**を押します。

   ![Generate credentialボタンが赤枠で囲まれている](/guide/en/access_tailscale_14_generate.webp)

1. ウィンドウに**Client ID**と**Client secret**が表示されます。シークレットが完全な形で表示されるのはこの1回だけなので、両方をコピーします。そのあと**Done**を押します。

   ![Credential createdウィンドウ。クライアントIDとシークレットは黒く塗りつぶされている](/guide/en/access_tailscale_15_created.webp)

## ハブをtailnetに参加させる

1. パネルの左のサイドバーで**外部アクセス**をクリックし、**外部アクセスを追加**を押して、**Tailscale**にチェックを入れ、ダイアログ下部の**閉じる**を押します。

   ![外部アクセスを追加の一覧。Tailscaleが赤枠で囲まれている](/guide/en/access_tailscale_01_add.webp)

1. **Tailscale**カードの**有効にする**スイッチをオンにし、**外部アクセスを適用**を押します。下に**設定**が表示されます。

   ![Tailscaleカードの有効にするスイッチが赤枠で囲まれている](/guide/en/access_tailscale_02_enable.webp)

1. **設定**で、**クライアントID**にClient ID、**タグ**に`tag:neutrino`、**クライアントシークレット**にClient secretを入力します。続いて**OAuthクライアントを保存**を押します。ハブはまずTailscaleでこのクライアントを確認し、確認が通れば保存して、tailnetに参加します。

   ![入力済みの設定。OAuthクライアントを保存ボタンが赤枠で囲まれている。画像の値は例](/guide/en/access_tailscale_03_oauth.webp)

1. **Tailscale**の見出しの横に**接続済み**と表示されるまで待ちます。**構成**には、ハブ、tailnet内のデバイス、LANが表示されます。

   ![Tailscaleが接続済みと表示され、構成に2台のデバイスがつながっている](/guide/en/access_tailscale_04_connected.webp)

各状態の意味は次のとおりです。

| 状態                                     | 意味                                                                           |
| ---------------------------------------- | ------------------------------------------------------------------------------ |
| **未接続**                               | Tailscaleカードがオフになっています                                            |
| **未参加**                               | ハブがまだtailnetに参加しておらず、完全なOAuthクライアントも保存されていません |
| **ボールトがロック中**                   | ハブがクライアントシークレットを読み取れません                                 |
| **接続中**                               | ハブが参加中で、まだアドレスを取得していません                                 |
| **接続済み**                             | ハブがtailnetに参加しています                                                  |
| **OAuthクライアントが拒否されました**    | TailscaleがこのクライアントIDかシークレットを受け付けません                    |
| **タグが許可されていません**             | このOAuthクライアントは、入力したタグを割り当てられません                      |
| **コントロールサーバーに接続できません** | ハブがTailscaleに接続できません                                                |

**タグが許可されていません**と表示された場合は、ポリシーファイル、OAuthクライアントの**Tags**、パネルの**タグ**の3か所でタグが同じかどうかを確認します。

## クライアントを接続する

クライアントでキーを入力する必要はありません。クライアントが初めてTailscaleを使うとき、ハブはOAuthクライアントを使って、そのクライアント用に1回だけ使えるキーを生成します。

クライアントの**ハブ**ページを開くと、ハブの行の下に**仮想ネットワーク Tailscale · 未使用**と表示されます。その行の**構成**を押し、**仮想ネットワーク**の下の**使用**をオンにして、**保存**を押します。Androidで初めて接続するときは**接続リクエスト**のダイアログが表示されるので、**OK**をタップします。

![構成ダイアログ。仮想ネットワークの下の使用スイッチが赤枠で囲まれている](/guide/en/access_tailscale_08_client_connect.webp "使用をオンにする")
![ハブの行に接続済み · Tailscaleと表示され、その下に仮想ネットワーク Tailscaleの接続済みとアドレスが表示されている](/guide/en/access_tailscale_09_client_connected.webp "接続済みと表示される")

仮想ネットワークの行に**接続済み**とアドレスが表示されれば、接続は成功です。Tailscaleのコンソールの**Machines**ページでは、各クライアントがハブと並んで表示されます。

クライアントでNetBirdかEasyTierに切り替える場合は、先に**構成**で**使用**をオフにして保存します。仮想ネットワークの行が**未使用**になってから、**使用**の横で選びます。

## 運用する

**ピア**の欄には、tailnet内の各デバイスが並びます。

**ネットワーク**ページの**公開範囲**にあるこの仮想ネットワークのスイッチは、既定でオンです。オフにすると、tailnet内のデバイスはハブに接続できません。

**LANルート**には、ハブのあるサブネットが並びます。tailnet内のデバイスからこれらのサブネットにアクセスさせるには、コンソールの**Machines**でハブの行のメニューを開きます。**Edit route settings**を選び、各サブネットを承認します。手順は[エージェントのないデバイスにアクセスする](/ja/deploy/without_agent)を参照してください。

![LANルートの欄](/guide/en/access_tailscale_05_routes.webp)

シークレットを変更するには、**クライアントシークレット**の行で**置き換え**を押し、新しいシークレットを貼り付けて**OAuthクライアントを保存**を押します。保存済みのシークレットを削除するには、**削除**を押し、ダイアログでもう一度**削除**を押します。ハブはtailnetに残りますが、新しいシークレットを保存するまで、新しいクライアントは参加できません。

抜けるには、**離脱**を押し、ダイアログでもう一度**離脱**を押します。ハブはtailnetから抜け、OAuthクライアントを削除します。この時点で、Tailscaleだけで接続していたデバイスはハブに接続できなくなります。そのあと、コンソールの**Machines**でハブの古い記録を削除します。

## Tailscaleが割り当てるアドレスを変更する

ハブが`overlay_subnet_overlap`を返した場合は、Tailscaleのアドレスが、このマシンのネットワークか別の仮想ネットワークと重なっています。そのときは、Tailscaleのコンソールでハブのアドレスを変更します。ハブはTailscale側の設定を変更しません。Tailscaleのアドレスは`100.64.0.0/10`の中にあり、NetBirdのアドレスも同じ範囲にあります。

1. 管理者のアカウントでTailscaleのコンソールにログインし、**Machines**ページを開きます。
1. ハブの行のメニューを開き、IPv4アドレスを変更する項目を選びます。`100.64.0.0/10`の中で重ならないアドレスを入力し、保存します。
1. パネルに戻り、**Tailscale**の見出しの横にもう一度**接続済み**と表示されるまで待ちます。

これから新しく参加するデバイスに狭いアドレス範囲からアドレスを割り当てるには、ポリシーファイルの`nodeAttrs`で`ipPool`を設定します。詳しくは[Tailscaleのドキュメント](https://tailscale.com/kb/1304/ip-pool)を参照してください。
