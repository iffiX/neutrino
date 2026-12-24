---
description: "Neutrino Hub connects you home through Cloudflare on your own domain, so your phone and laptop reach your computer while away without a public IP."
---

# Cloudflare Tunnel

Cloudflare Tunnel is Cloudflare's tunnel service. The hub runs cloudflared, which keeps connections to Cloudflare's network, and clients reach the hub through a hostname under your domain. The hub creates the tunnel and the hostname's DNS record itself. The traffic between a device and the hub is encrypted, and Cloudflare cannot read it.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| Free account quota | Value                                               |
| ------------------ | --------------------------------------------------- |
| Tunnels            | Available on a free account; the hub uses 1         |
| Domain             | One domain added to Cloudflare                      |
| Reading date       | 2026-12-24; the Cloudflare website is authoritative |

Before you start, you need a Cloudflare account with a domain added to it. With only Cloudflare Tunnel on, the hub refuses to generate [App share](/en/share/web_share) links.

## Create an API token

The hub creates the tunnel and the DNS record with an API token. The token needs three permissions: Account / Cloudflare Tunnel / Edit, Zone / DNS / Edit and Zone / Zone / Read.

1. Sign in to [Cloudflare](https://dash.cloudflare.com/), open the user settings, select **API tokens** under **API credentials**, then select **Create token**.

   ![API tokens page with the Create token button marked in red](/guide/en/access_cloudflare_10_tokens.webp)

1. Enter `neutrino` in **Token name**. In the zone policy under **Policies**, keep **Include** and **All zones**, or pick only your domain. Type `DNS` in the search box, then tick **Edit** on the **DNS** row and **Read** on the **Zone** row.

   ![Zone policy with Edit on DNS and Read on Zone ticked and marked in red](/guide/en/access_cloudflare_11_zone_policy.webp)

1. Select **Add new policy** and add an account policy. Keep **Include** and **All accounts**, type `Cloudflare Tunnel` in the search box, then tick **Edit** on the **Cloudflare Tunnel** row. Keep **No expiration** under **Token expiration**.

   ![Account policy with Edit on Cloudflare Tunnel ticked and marked in red](/guide/en/access_cloudflare_12_account_policy.webp)

1. On the **Token Summary** page, check the two policies, then select **Create Token**.

   ![Token Summary page listing the two policies, with Create Token marked in red](/guide/en/access_cloudflare_13_summary.webp)

1. Copy the token the page shows. The page shows it this one time only.

## Turn it on in the panel

1. In the panel's left sidebar, select **Access**, select **Add access**, tick **Cloudflare Tunnel**, then select **Close** at the bottom of the dialog.

   ![The Add access list with Cloudflare Tunnel marked in red](/guide/en/access_cloudflare_01_add.webp)

1. Turn on the **Cloudflare Tunnel** card's **Enable** switch, then select **Apply access**. **Status** and **Settings** appear under the cards, and the status shows **Not configured**.

   ![The Cloudflare Tunnel card's Enable switch marked in red](/guide/en/access_cloudflare_02_enable.webp)

1. Paste the token into **API token**, then select **Apply Cloudflare Tunnel**. The hub checks the token with Cloudflare, stores it, and lists the domains the token can read under **Domain**.

   ![API token row marked in red; the token is an example](/guide/en/access_cloudflare_03_token.webp)

1. Pick your domain under **Domain** and enter a name in **Subdomain**, such as `hub`. The full hostname appears under it, such as `hub.example.com`. Select **Apply Cloudflare Tunnel** again. The hub creates the tunnel and the hostname's DNS record, then connects.

   ![example.com picked and hub as the subdomain, with Apply Cloudflare Tunnel marked in red](/guide/en/access_cloudflare_04_domain.webp)

1. Wait for the status to show **Connected**. **Address for clients** shows `cf://` and the hostname, and **Connections** shows the Cloudflare locations cloudflared holds.

   ![Status shows Connected; the client address is an example](/guide/en/access_cloudflare_05_connected.webp)

Each status means:

| Status             | Meaning                                                                              |
| ------------------ | ------------------------------------------------------------------------------------ |
| **Off**            | The Cloudflare Tunnel card is off                                                    |
| **Not configured** | No token is saved yet, or no domain and subdomain are chosen                         |
| **Vault locked**   | The hub cannot read the token                                                        |
| **Connecting**     | cloudflared runs and has not reached Cloudflare yet                                  |
| **Connected**      | cloudflared holds at least one Cloudflare location                                   |
| **Token refused**  | Cloudflare refuses the token. Check its three permissions                            |
| **Hostname taken** | The hostname already has a DNS record the hub did not create. Pick another subdomain |
| **Failed**         | cloudflared stopped running                                                          |

The hub never replaces a DNS record it did not create, because the record can belong to your website or another service.

## Verify the connection

Devices that have joined get the address automatically, so they need not join again. Select **Details** on the hub row in the client. When the Cloudflare row under **Paths** shows **Handshake completed**, the setup works.

![The client's Details, with the Cloudflare row under Paths marked in red](/guide/en/access_cloudflare_30_client_paths.webp)

## Maintenance

- **Change the hostname:** pick another domain or subdomain, then select **Apply Cloudflare Tunnel**. The hub creates the new DNS record, then deletes the old one.
- **Pause:** turn off the card's **Enable**. cloudflared stops, and the tunnel and the DNS record stay.
- **Stop using it:** select **Forget** in the **API token** row, then **Forget** in the dialog. The hub deletes the tunnel and its DNS record at Cloudflare, and clients connected through Cloudflare disconnect. Delete the token itself on Cloudflare's **API tokens** page.
- **Change the token:** select **Replace** in the **API token** row, paste the new token, then select **Apply Cloudflare Tunnel**.

A client that connects only through Cloudflare Tunnel cannot reach the hub after you turn it off. It gets the address again only after it connects to the hub another way.
