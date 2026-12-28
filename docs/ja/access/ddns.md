---
description: "Neutrinoハブは、変動する自宅のグローバルアドレスを、お使いのドメインに自動で書き込みます。スマートフォンやノート型のコンピューターは外出先からドメイン名で自宅につながります。CloudflareなどDNSプロバイダー4社に対応しています。"
---

# DDNS

DDNSは、ドメイン名でハブに接続する外部アクセスの方法です。ハブはグローバルアドレスを、お使いのドメインのAレコードとAAAAレコードに書き込み、アドレスが変わると自動で更新します。デバイスはこのドメイン名でハブに接続します。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

ハブは4社のDNSプロバイダーに対応しています。Cloudflare、Alibaba Cloud DNS、Tencent Cloud DNSPod、Hurricane Electricです。接続はサードパーティのサーバーを通らず、外部のネットワークにいる訪問者も共有リンクを開けます。

## 始める前に

- 回線にグローバルアドレスが必要です。アドレスが変わってもかまいません。確認方法は[直接接続](/ja/access/direct)を参照してください。
- ルーターでポート転送を設定し、ルーターの外部ポート1つをハブの接続ポートに転送しておく必要があります。接続ポートはパネルの**ネットワーク**ページの**ポート**の節にあり、既定は8443です。外部ポートも通常は8443にします。設定方法も直接接続のページにあります。
- ドメインを1つ持ち、そのDNSを上の4社のいずれかが管理している必要があります。ハブが書き込むのは、`home.example.com`のように指定した1つの名前だけです。この名前にはCNAMEレコードがあってはいけません。

## パネルでDDNSをオンにする

1. パネルの左のサイドバーで**外部アクセス**をクリックし、**外部アクセスを追加**を押して、**DDNS**にチェックを入れ、ダイアログ下部の**閉じる**を押します。

   ![外部アクセスを追加の一覧。DDNSが赤枠で囲まれている](/guide/en/access_ddns_01_add.webp)

1. **DDNS**カードの**有効にする**スイッチをオンにし、**外部アクセスを適用**を押します。

   ![DDNSカードの有効にするスイッチが赤枠で囲まれている](/guide/en/access_ddns_02_enable.webp)

1. カードの下に**状態**と**設定**が表示され、状態に**未設定**と表示されます。

   ![状態の節に未設定と表示されている](/guide/en/access_ddns_03_status.webp)

## プロバイダーのキーを用意する

**設定**の節の**プロバイダー**で、ドメインを管理しているプロバイダーを選びます。次に、以下の該当する項に沿ってキーを取得し、パネルに入力します。

!["プロバイダーの一覧。4社のプロバイダーが赤枠で囲まれている"](/guide/en/access_ddns_10_provider.webp)

### Cloudflare

CloudflareではAPIトークンを使います。このトークンには、Zone / DNS / EditとZone / Zone / Readの2つの権限が必要です。

1. [Cloudflare](https://dash.cloudflare.com/)にログインしてユーザー設定を開きます。**API credentials**の下にある**API tokens**をクリックし、**Create token**を押します。

   ![API tokensページ。Create tokenボタンが赤枠で囲まれている](/guide/en/access_ddns_30_cloudflare_tokens.webp)

1. **Token name**に`neutrino`と入力します。**Policies**は**Include**と**All zones**のままにします。自分のドメインだけを選んでもかまいません。検索欄に`DNS`と入力し、**DNS**の行の**Edit**と、**Zone**の行の**Read**にチェックを入れます。

   ![権限の一覧。DNSのEditとZoneのReadにチェックが入り、赤枠で囲まれている](/guide/en/access_ddns_31_cloudflare_permissions.webp)

1. ページ最下部のボタンでトークンを作成し、表示されたトークンをコピーします。トークンが表示されるのはこの1回だけです。

1. パネルに戻り、**プロバイダー**で**Cloudflare**を選んで、**APIトークン**にトークンを貼り付けます。

   ![プロバイダーがCloudflareで、APIトークンの行が赤枠で囲まれている](/guide/en/access_ddns_19_cloudflare.webp)

### Alibaba Cloud DNS

Alibaba CloudではRAMユーザーのAccessKeyを使います。このRAMユーザーには、AliyunDNSFullAccessの権限が必要です。

1. Alibaba Cloudにログインし、**云解析 DNS**（Cloud DNS）コンソールの**公网权威解析**（パブリック権威DNS）を開きます。ドメインが一覧にない場合は、**添加域名**（ドメインを追加）を押します。

   ![公网权威解析ページ。添加域名ボタンが赤枠で囲まれている](/guide/zh/access_ddns_20_add_domain.webp)

1. ドメインを入力し、**绑定实例**（インスタンス）で**免费版**（無料版）を選んで、**确定**（OK）を押します。ドメインをAlibaba Cloudで登録していない場合は、レジストラーでドメインのDNSサーバーをAlibaba Cloudが示すアドレスに変更します。

   ![インスタンスの一覧。免费版が赤枠で囲まれている](/guide/zh/access_ddns_21_free_plan.webp "免费版を選ぶ")
   ![ドメイン追加のウィンドウ。确定ボタンが赤枠で囲まれている](/guide/zh/access_ddns_22_domain_confirm.webp "确定を押す")

1. **RAM 访问控制**（RAMアクセス制御）の**用户**（ユーザー）ページを開き、**创建用户**（ユーザーを作成）を押します。

   ![RAMのユーザーページ。创建用户ボタンが赤枠で囲まれている](/guide/zh/access_ddns_23_ram_users.webp)

1. **登录名称**（ログイン名）に`neutrino-ddns`と入力します。**访问配置**（アクセス設定）で**使用永久 AccessKey 访问**（永続AccessKeyでアクセス）にチェックを入れます。**我确认必须创建 AccessKey**（AccessKeyの作成が必要であることを確認）にもチェックを入れ、**确定**（OK）を押します。Alibaba Cloudからスマートフォンに確認コードが届くので、確認を済ませます。

   ![ユーザー作成のフォーム。确定ボタンが赤枠で囲まれている](/guide/zh/access_ddns_24_create_user.webp)

1. ページに新しいユーザーの2つのキー、**AccessKey ID**と**AccessKey Secret**が表示されます。このページを離れるとSecretは二度と見られないので、ここで両方をコピーします。

   ![作成結果。AccessKey IDとAccessKey Secretは隠されている](/guide/zh/access_ddns_25_accesskey.webp)

1. **用户**ページに戻り、`neutrino-ddns`の行で**新增授权**（権限を追加）を押します。

   ![ユーザーの一覧。新增授权が赤枠で囲まれている](/guide/zh/access_ddns_26_grant.webp)

1. **权限策略**（権限ポリシー）で`AliyunDNSFullAccess`を検索してチェックを入れ、**确认新增授权**（権限の追加を確定）を押します。

   ![AliyunDNSFullAccessにチェックが入っている](/guide/zh/access_ddns_27_policy.webp "AliyunDNSFullAccessにチェックを入れる")
   ![确认新增授权ボタンが赤枠で囲まれている](/guide/zh/access_ddns_28_confirm_grant.webp "确认新增授权を押す")

1. パネルに戻り、**プロバイダー**で**Alibaba Cloud DNS**を選んで、**AccessKey ID**と**AccessKey Secret**を入力します。

   ![プロバイダーがAlibaba Cloud DNSで、AccessKey IDの行が赤枠で囲まれている](/guide/en/access_ddns_29_aliyun.webp)

### Tencent Cloud DNSPod

DNSPodでは、CAMサブユーザーのSecretIdとSecretKeyを使います。このサブユーザーにはQcloudDNSPodFullAccessの権限が必要で、ドメインもDNSPodに追加済みである必要があります。

1. Tencent Cloudにログインし、**访问管理**（アクセス管理）の**用户列表**（ユーザー一覧）を開きます。**新建用户**（ユーザーを作成）を押し、**快速创建**（クイック作成）を押します。

   ![ユーザー作成ページ。快速创建が赤枠で囲まれている](/guide/zh/access_ddns_30_quick_create.webp)

1. ユーザー名に`neutrino-ddns`と入力し、アクセス方法でプログラムによるアクセスを選びます。ユーザーの権限はQcloudDNSPodFullAccessだけを残し、**创建用户**（ユーザーを作成）を押します。

1. ページに**成功新建用户**（ユーザーを作成しました）と表示されます。**SecretId**をコピーし、**显示**（表示）を押してSecretKeyをコピーします。SecretKeyは作成時にしか表示されません。

   ![ユーザー作成の成功画面。SecretIdとSecretKeyは隠されている](/guide/zh/access_ddns_31_created.webp)

1. パネルに戻り、**プロバイダー**で**Tencent Cloud DNSPod**を選んで、**SecretId**と**SecretKey**を入力します。

   ![プロバイダーがTencent Cloud DNSPodで、SecretIdの行が赤枠で囲まれている](/guide/en/access_ddns_39_dnspod.webp)

### Hurricane Electric

Hurricane Electricの無料DNSはdns.he.netにあります。ドメインを一覧で取得するAPIがないため、先にレコードを作り、そのレコードのDDNSキーと完全な名前をパネルに入力します。

1. [dns.he.net](https://dns.he.net/)にログインし、左側の**Add a new domain**をクリックします。ページにns1.he.netからns5.he.netまでが表示されるので、レジストラーでドメインのDNSサーバーをこの5つに変更します。

   ![Hurricane Electricのトップページ。Add a new domainが赤枠で囲まれている](/guide/zh/access_ddns_40_add_domain.webp)

1. **Domain Name**にドメインを入力し、**Add Domain!**を押します。下の画像の`hetest.neutrinohub.net`のように、すでにHurricane Electricに委任したサブドメインを入力してもかまいません。

   ![ドメインを入力済みで、Add Domain!が赤枠で囲まれている](/guide/zh/access_ddns_41_domain_name.webp)

1. ドメインの行の編集アイコンをクリックし、**New A**をクリックします。

   ![ドメインの一覧。編集アイコンが赤枠で囲まれている](/guide/zh/access_ddns_42_edit_zone.webp "編集アイコンをクリックする")
   ![ドメインのレコードページ。New Aが赤枠で囲まれている](/guide/zh/access_ddns_43_new_a.webp "New Aをクリックする")

1. **Name**に`home.hetest.neutrinohub.net`のような完全な名前を入力します。**IPv4 Address**にはひとまず`192.0.2.1`と入力します。ハブが実際のアドレスに書き換えます。**Enable entry for dynamic dns**にチェックを入れ、**Submit**を押します。AAAAレコードも必要な場合は、**New AAAA**で同じ名前にもう1つ作り、同じ項目にチェックを入れます。

   ![Aレコードのフォーム。Enable entry for dynamic dnsが赤枠で囲まれている](/guide/zh/access_ddns_44_a_record.webp)

1. 新しいレコードの行の**DDNS**列にある更新アイコンをクリックし、**Generate a key**を押して、生成されたキーをコピーし、**Submit**を押します。

   ![新しいレコードのDDNSアイコンが赤枠で囲まれている](/guide/zh/access_ddns_45_ddns_key.webp "DDNSアイコンをクリックする")
   ![Generate a keyボタンが赤枠で囲まれている](/guide/zh/access_ddns_46_generate_key.webp "Generate a keyを押す")
   ![キーは隠され、Submitボタンが赤枠で囲まれている](/guide/zh/access_ddns_47_key_submit.webp "キーをコピーしてからSubmitを押す")

1. パネルに戻り、**プロバイダー**で**Hurricane Electric**を選んで、**DDNSキー**にキーを、**ホスト名**にレコードの完全な名前を入力します。

   ![プロバイダーがHurricane Electricで、ホスト名の行が赤枠で囲まれている](/guide/en/access_ddns_49_he.webp)

## ドメインを選んで適用する

1. プロバイダーがCloudflare、Alibaba Cloud DNS、Tencent Cloud DNSPodの場合は、先に**DDNSを適用**を押します。キーが保存され、**ドメイン**にこのキーで管理できるドメインが並ぶので、自分のドメインを選びます。次に**サブドメイン**に`home`などの名前を入力すると、下に**完全なホスト名**が表示されます。**サブドメイン**に`@`と入力すると、ドメインそのものを指します。Hurricane Electricでは**ホスト名**を入力済みなので、この手順は飛ばします。

   ![ドメインの一覧。example.comが赤枠で囲まれている](/guide/en/access_ddns_50_zone.webp)

1. **外部ポート**に、ルーターが転送する外部ポートを入力します。既定は8443です。**IPv4を更新（Aレコード）**は、回線のグローバルIPv4アドレスを書き込みます。**IPv6を更新（AAAAレコード）**は、ハブが動いているコンピューター自身のIPv6アドレスを書き込みます。このコンピューターにグローバルIPv6アドレスがない場合は、このスイッチをオフにします。続いて**DDNSを適用**を押します。

   ![入力済みの設定。DDNSを適用ボタンが赤枠で囲まれている](/guide/en/access_ddns_52_apply.webp)

1. 状態は最初**更新中**と表示され、次に**更新済み**に変わります。**現在のIPv4**と**現在のIPv6**はレコードに入っているアドレスで、**クライアントの接続先アドレス**はデバイスが使うアドレスです。

   ![状態が更新済みと表示され、その下に2つのアドレスとクライアントの接続先アドレスがある](/guide/en/access_ddns_53_updated.webp)

**ドメイン**の位置に権限についての文が表示された場合、このキーではドメインの一覧を読み取れません。その文に従ってキーに権限を付与し、もう一度**DDNSを適用**を押します。

各状態の意味は次のとおりです。

| 状態                   | 意味                                                                                             |
| ---------------------- | ------------------------------------------------------------------------------------------------ |
| **未設定**             | キー、ドメイン、サブドメイン、ホスト名のいずれかが未入力か、2つのスイッチがどちらもオフです      |
| **ボールトがロック中** | ハブが保存済みのキーを読み取れません                                                             |
| **更新中**             | 設定を変更したあとの最初の更新がまだ終わっていません                                             |
| **更新済み**           | レコードがハブの現在のアドレスになっています                                                     |
| **更新に失敗**         | プロバイダーがレコードを書き込みませんでした。状態の下に、プロバイダーが返した理由が表示されます |

更新に失敗した場合は、理由をもとに[トラブルシューティング](/ja/reference/troubleshooting)を参照してください。

## 接続を確認する

参加済みのデバイスはこのドメイン名を自動で受け取るので、参加し直す必要はありません。スマートフォンのWi-Fiをオフにし、モバイル回線でクライアントを開いて、ハブの行で**詳細**を押します。**各経路**のDDNSの行に**ハンドシェイク完了**と表示されていれば、設定は成功です。

![クライアントの詳細の各経路。DDNSの行が赤枠で囲まれている](/guide/en/access_ddns_60_client_paths.webp)

## 運用する

- **グローバルアドレスが変わったとき：**ハブが5分以内に新しいアドレスをレコードに書き込みます。操作は不要です。
- **接続ポートを変更する：** **ネットワーク**ページで接続ポートを変更したら、ルーターのポート転送も合わせて変更します。
- **一時的に使わない：**カードの**有効にする**をオフにし、**外部アクセスを適用**を押します。設定は残ります。
- **キーを変える：**キーの行で**置き換え**を押して新しいキーを入力するか、**削除**を押して削除します。削除すると、ハブはレコードを更新しなくなります。
- DDNSをオフにしても、キーを削除しても、ハブはプロバイダー側のレコードを削除しません。プロバイダーのコンソールで自分で削除します。
