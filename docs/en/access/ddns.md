---
description: "Neutrino Hub writes your changing home address into your domain at Cloudflare, Alibaba Cloud, DNSPod or Hurricane Electric, so devices reach home by name."
---

# DDNS

DDNS is the access method that reaches the hub by a domain name. The hub writes its public address into the name's A and AAAA records and updates them when the address changes.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

The hub supports four DNS providers: Cloudflare, Alibaba Cloud DNS, Tencent Cloud DNSPod and Hurricane Electric. Devices connect straight to the hub, and visitors outside can open share links.

## Before you start

- Your broadband has a public address, fixed or changing. [Direct](/en/access/direct) shows how to check.
- Your router forwards one of its ports, the public port, to the hub's connection port. The connection port is in the **Ports** section of the **Network** page, 8443 by default, and the public port is usually 8443 too. The Direct page covers this.
- One of the four providers runs DNS for your domain. The hub writes one name, such as `home.example.com`, and that name holds no CNAME record.

## Turn on DDNS in the panel

1. In the panel's left sidebar, select **Access**, select **Add access**, tick **DDNS**, then select **Close** at the bottom of the window.

   ![The Add access list with DDNS marked in red](/guide/en/access_ddns_01_add.webp)

1. Turn on the **Enable** switch of the **DDNS** card, then select **Apply access**.

   ![The Enable switch of the DDNS card marked in red](/guide/en/access_ddns_02_enable.webp)

1. The **Status** and **Settings** sections appear under the cards, and the status reads **Not configured**.

   ![Status section showing Not configured](/guide/en/access_ddns_03_status.webp)

## Get the provider's key

In **Settings**, pick the company that runs your domain's DNS under **Provider**, then follow its subsection to get a key.

![The Provider list with its four entries marked in red](/guide/en/access_ddns_10_provider.webp)

### Cloudflare

Cloudflare takes an API token with two permissions: Zone / DNS / Edit and Zone / Zone / Read.

1. Sign in to [Cloudflare](https://dash.cloudflare.com/), open your user settings, select **API tokens** under **API credentials**, then select **Create token**.

   ![The API tokens page with Create token marked in red](/guide/en/access_ddns_30_cloudflare_tokens.webp)

1. Enter `neutrino` in **Token name**. Under **Policies**, keep **Include** and **All zones**, or pick your domain. Search for `DNS`, then tick **Edit** on the **DNS** row and **Read** on the **Zone** row.

   ![The permission list with DNS Edit and Zone Read ticked and marked in red](/guide/en/access_ddns_31_cloudflare_permissions.webp)

1. Create the token with the button at the bottom of the page, and copy the token it shows. Cloudflare shows it only on that page.

1. In the panel, set **Provider** to **Cloudflare** and paste the token into **API token**.

   ![Provider set to Cloudflare, the API token row marked in red](/guide/en/access_ddns_19_cloudflare.webp)

### Alibaba Cloud DNS

Alibaba Cloud takes the AccessKey of a RAM user that holds the AliyunDNSFullAccess policy.

1. In the Alibaba Cloud console, open **公网权威解析** (Public authoritative DNS) in **云解析 DNS** (Cloud DNS). If your domain is missing from the list, select **添加域名** (Add domain).

   ![Cloud DNS list with the Add domain button marked in red](/guide/zh/access_ddns_20_add_domain.webp)

1. Enter the domain, set **绑定实例** (Instance) to **免费版** (Free), then select **确定** (OK). A domain registered elsewhere needs its name servers changed to the ones Alibaba Cloud lists.

   ![The Free instance marked in red](/guide/zh/access_ddns_21_free_plan.webp "Pick Free")
   ![The OK button marked in red](/guide/zh/access_ddns_22_domain_confirm.webp "Select OK")

1. Open **用户** (Users) in **RAM 访问控制** (RAM), then select **创建用户** (Create user).

   ![RAM users page with the Create user button marked in red](/guide/zh/access_ddns_23_ram_users.webp)

1. Enter `neutrino-ddns` as the login name and tick **使用永久 AccessKey 访问** (Permanent AccessKey access) and **我确认必须创建 AccessKey** (Confirm that an AccessKey is needed). Select **确定** (OK) and enter the code sent to your phone.

   ![The create user form with the OK button marked in red](/guide/zh/access_ddns_24_create_user.webp)

1. Copy the **AccessKey ID** and **AccessKey Secret** the result page shows. The Secret cannot be viewed again after you leave the page.

   ![The result page with both keys covered](/guide/zh/access_ddns_25_accesskey.webp)

1. Back on **用户** (Users), select **新增授权** (Grant permission) on the `neutrino-ddns` row.

   ![The user list with Grant permission marked in red](/guide/zh/access_ddns_26_grant.webp)

1. Under **权限策略** (Policies), search for `AliyunDNSFullAccess`, tick it, and select **确认新增授权** (Confirm).

   ![AliyunDNSFullAccess ticked](/guide/zh/access_ddns_27_policy.webp "Tick the policy")
   ![The Confirm button marked in red](/guide/zh/access_ddns_28_confirm_grant.webp "Select Confirm")

1. In the panel, set **Provider** to **Alibaba Cloud DNS** and enter **AccessKey ID** and **AccessKey Secret**.

   ![Provider set to Alibaba Cloud DNS, the AccessKey ID row marked in red](/guide/en/access_ddns_29_aliyun.webp)

### Tencent Cloud DNSPod

DNSPod takes the SecretId and SecretKey of a CAM sub-user that holds QcloudDNSPodFullAccess. Your domain must already be in DNSPod.

1. In the Tencent Cloud console, open the user list in **访问管理** (CAM), select **新建用户** (Create user), then **快速创建** (Quick create).

   ![Create user page with Quick create marked in red](/guide/zh/access_ddns_30_quick_create.webp)

1. Enter `neutrino-ddns` as the user name, choose programmatic access, keep QcloudDNSPodFullAccess as the only policy, and select **创建用户** (Create user).

1. On **成功新建用户** (User created), copy **SecretId**, select **显示** (Show), and copy SecretKey. SecretKey shows only at creation.

   ![The created user with SecretId and SecretKey covered](/guide/zh/access_ddns_31_created.webp)

1. In the panel, set **Provider** to **Tencent Cloud DNSPod** and enter **SecretId** and **SecretKey**.

   ![Provider set to Tencent Cloud DNSPod, the SecretId row marked in red](/guide/en/access_ddns_39_dnspod.webp)

### Hurricane Electric

Hurricane Electric runs free DNS at dns.he.net and has no API that lists domains. You create the record there, then give the panel its full name and DDNS key.

1. Sign in to [dns.he.net](https://dns.he.net/) and select **Add a new domain**. At your registrar, point the domain's name servers to ns1.he.net through ns5.he.net.

   ![Hurricane Electric's start page with Add a new domain marked in red](/guide/zh/access_ddns_40_add_domain.webp)

1. Enter the domain, or a subdomain delegated to Hurricane Electric, in **Domain Name**, then select **Add Domain!**.

   ![The domain entered, Add Domain! marked in red](/guide/zh/access_ddns_41_domain_name.webp)

1. Select the edit icon on the domain's row, then **New A**.

   ![The edit icon marked in red](/guide/zh/access_ddns_42_edit_zone.webp "Select the edit icon")
   ![New A marked in red](/guide/zh/access_ddns_43_new_a.webp "Select New A")

1. Enter the full name, such as `home.hetest.neutrinohub.net`, in **Name** and `192.0.2.1` in **IPv4 Address**; the hub replaces it. Tick **Enable entry for dynamic dns** and select **Submit**. For an AAAA record, repeat with **New AAAA** at the same name.

   ![The A record form with the dynamic DNS box marked in red](/guide/zh/access_ddns_44_a_record.webp)

1. Select the refresh icon in the record's **DDNS** column, select **Generate a key**, copy the key, then select **Submit**.

   ![The DDNS icon marked in red](/guide/zh/access_ddns_45_ddns_key.webp "Select the DDNS icon")
   ![Generate a key marked in red](/guide/zh/access_ddns_46_generate_key.webp "Select Generate a key")
   ![The key covered, Submit marked in red](/guide/zh/access_ddns_47_key_submit.webp "Copy the key, then Submit")

1. In the panel, set **Provider** to **Hurricane Electric**, paste the key into **DDNS key**, and enter the record's full name in **Hostname**.

   ![Provider set to Hurricane Electric, the Hostname row marked in red](/guide/en/access_ddns_49_he.webp)

## Pick the name and apply

1. For Cloudflare, Alibaba Cloud DNS and Tencent Cloud DNSPod, select **Apply DDNS** to save the key. **Domain** then lists the domains the key manages. Pick yours and enter a name such as `home` in **Subdomain**, and **Full hostname** appears under it. `@` in **Subdomain** means the domain itself.

   ![The Domain list with example.com marked in red](/guide/en/access_ddns_50_zone.webp)

1. Enter the router's forwarded port in **Public port**, 8443 by default. Turn off **Update IPv6 (AAAA record)** if the hub's computer has no public IPv6 address. Select **Apply DDNS**.

   ![The filled settings with Apply DDNS marked in red](/guide/en/access_ddns_52_apply.webp)

1. The status reads **Updating**, then **Updated**. **Current IPv4** and **Current IPv6** are the addresses in the records.

   ![Status showing Updated, with both addresses and the address for clients](/guide/en/access_ddns_53_updated.webp)

When **Domain** shows a permission sentence instead of a list, the key cannot read the domain list. Add that permission to the key and select **Apply DDNS** again.

| Status             | Meaning                                                                     |
| ------------------ | --------------------------------------------------------------------------- |
| **Not configured** | The key, domain, subdomain or hostname is missing, or both switches are off |
| **Vault locked**   | The hub cannot read the saved key                                           |
| **Updating**       | The first update after a change has not finished                            |
| **Updated**        | The records hold the hub's current address                                  |
| **Update failed**  | The provider did not write the records; its reason shows under the status   |

For a failed update, look up its reason in [Troubleshooting](/en/reference/troubleshooting).

## Verify the connection

Joined devices pick up the name automatically. On a phone with Wi-Fi off, open the client and select **Details** on the hub row. DDNS works when its row under **Paths** shows **Handshake completed**.

![The Paths section of the client's Details, with the DDNS row marked in red](/guide/en/access_ddns_60_client_paths.webp)

## Maintenance

- **Address changes:** the hub writes a new address into the records within 5 minutes.
- **Changing the connection port:** after you change it on the **Network** page, change the router's forwarding to match.
- **Pausing:** turn off the card's **Enable** switch and select **Apply access**. The settings stay.
- **Replacing the key:** select **Replace** on the key's row, or **Forget** to delete it. Without a key, the hub stops updating the records.
- **Stopping use of the name:** turning DDNS off or forgetting the key leaves the records at the provider. Delete them in the provider's console.
