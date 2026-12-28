---
description: "Neutrino Hub sets up eleven ways to reach your home computer from outside, and the client uses the fastest one, even without a public IP."
---

# Choose an access method

An access method is how you connect to the hub when you are away from its LAN. The hub offers eleven, and turning on one is enough.

A phone and a computer on the same Wi-Fi or router connect over the LAN without an access method. For use away from that network, pick one method by what you already have:

| What you have                                   | Method to turn on                                                                                   |
| ----------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| Neither, and only you use the hub               | [NetBird](/en/access/netbird), [EasyTier](/en/access/easytier) or [Tailscale](/en/access/tailscale) |
| Neither, and you send links to visitors outside | [SakuraFrp](/en/access/sakurafrp), [OpenFrp](/en/access/openfrp) or [ChmlFrp](/en/access/chmlfrp)   |
| A VPS of your own                               | [Own frp server](/en/access/frps) or [SSH relay](/en/access/vps)                                    |
| A fixed public address on your broadband        | [Direct](/en/access/direct)                                                                         |
| A public address that changes                   | [DDNS](/en/access/ddns)                                                                             |
| A domain on Cloudflare                          | [Cloudflare Tunnel](/en/access/cloudflare)                                                          |

You can turn on several methods at the same time, and every service has a free quota. SakuraFrp charges 1 yuan for its identity verification, and DDNS and Cloudflare Tunnel need a domain of your own.

To send a share link to someone, turn on an access method before you generate the link. A link generated earlier does not use a route turned on later.

## Requirements of each method

| Method                                     | What you prepare                                                                  | Can visitors outside open share links     |
| ------------------------------------------ | --------------------------------------------------------------------------------- | ----------------------------------------- |
| LAN                                        | Nothing                                                                           | No                                        |
| [NetBird](/en/access/netbird)              | An account and a reusable setup key                                               | No                                        |
| [EasyTier](/en/access/easytier)            | A console account, or no account and bootstrap peers you enter yourself           | No                                        |
| [Tailscale](/en/access/tailscale)          | An account, and an OAuth client with a tag made in its console                    | No                                        |
| [Own frp server](/en/access/frps)          | A server that runs frps                                                           | Yes                                       |
| [SakuraFrp](/en/access/sakurafrp)          | An account, 1 yuan for identity verification, and a tunnel created on its website | Yes                                       |
| [OpenFrp](/en/access/openfrp)              | An account, real-person verification, and a tunnel created on its website         | Yes                                       |
| [ChmlFrp](/en/access/chmlfrp)              | An account, real-name verification, and a tunnel created on its website           | Yes                                       |
| [SSH relay](/en/access/vps)                | A VPS of your own whose SSH settings you can change                               | Yes                                       |
| [Direct](/en/access/direct)                | A public address, with port forwarding set on the router                          | Yes, after you enter **External address** |
| [DDNS](/en/access/ddns)                    | A public address, port forwarding, a domain and a key from its DNS provider       | Yes                                       |
| [Cloudflare Tunnel](/en/access/cloudflare) | A Cloudflare account, a domain on it, and an API token                            | No                                        |

The iPhone app has no virtual network row. To use NetBird, EasyTier or Tailscale on an iPhone, install that service's own app on the phone.

## Turn on an access method

Every method turns on the same way. The following steps use OpenFrp:

1. In the panel's left sidebar, select **Access**, then select **Add access** in the upper-right corner.

   ![Access page with the Add access button marked in red](/guide/en/access_ways_in_01_page.webp)

1. The list holds all eleven methods, and the ones already on show **on**. Tick the method you want, then select **Close** at the bottom of the window. Its card appears under the page's **Methods** heading with its switch off.

   ![The Add access list with OpenFrp ticked and marked in red](/guide/en/access_ways_in_02_add.webp)

1. Turn on the card's **Enable** switch.

   ![The Enable switch of the OpenFrp card marked in red](/guide/en/access_ways_in_04_switch.webp)

1. Select **Apply access**. The change takes effect only after this step.

   ![Switch turned on, Apply access button marked in red](/guide/en/access_ways_in_05_apply.webp)

1. The card shows **active**, and its settings appear under it. Continue on that method's own page, which the first table links to.

If a card shows **No build for this machine**, you cannot turn that card on.

To view the settings of a card that is on, select the card itself. To turn a method off, turn off its **Enable** switch and select **Apply access**; the hub keeps every setting you entered. A yellow notice then states that the method stops and how many online clients use it. After a method is off, untick it in **Add access** to take its card off the page.

![Yellow notice after turning off NetBird, with the Apply access button marked in red](/guide/en/access_ways_in_03_leave.webp)

## Turn on several methods

You can turn on several methods at the same time. When connecting and when the network changes, the client tries every route in parallel. Among the first routes that connect, it uses the one ranked highest. The order is LAN, then Direct and DDNS, the three virtual networks, the four frp methods, Cloudflare Tunnel, and last the SSH relay. When one route fails, the client can use another.

In the hub row's **Configure** in the client, you can turn off a route you do not want used. **Details** shows each route's last result and can test each route's speed, as [Desktop client](/en/access/desktop#details) describes.

The hub can run NetBird, EasyTier and Tailscale at the same time, and you choose one in the hub row's **Configure** in the client.

Smart routing applies only to clients. A share link holds one address, fixed when the link is generated. To make a share use a route turned on later, share again, as [App share](/en/share/web_share) describes.

## Virtual network ranges and routes

With a virtual network on, the **Access** page shows a **Virtual network ranges** table under its **Methods** card. Each row is one virtual network with its range, then **Overlap** or **No overlap**. A range can overlap another virtual network or a network of this system. The row then names the network it overlaps and where to change the range:

- **NetBird:** in the NetBird console, under **Settings › Networks › Network Range**; see [Change the range NetBird assigns](/en/access/netbird#change-the-range-netbird-assigns).
- **EasyTier in manual mode:** select **Pick another range** in EasyTier's settings; see [EasyTier](/en/access/easytier#maintenance).
- **EasyTier in console mode:** in this network's settings in the EasyTier console.
- **Tailscale:** in the Tailscale console's settings; see [Change the address Tailscale assigns](/en/access/tailscale#change-the-address-tailscale-assigns).

![The Virtual network ranges table, listing each virtual network's range and whether it overlaps](/guide/en/access_ways_in_10_ranges.webp "Virtual network ranges")

A virtual network whose range overlaps a network of this system itself does not start. Change the range, then select **Apply access** again.

In each virtual network's settings, the **LAN routes** section also has the switch **Try to accept this network's routes**, which is off by default. Turn it on and select **Apply LAN routes**. While it is on, the hub tries to take the subnet routes that other members of the network offer. The hub then reaches the networks those members sit on. The hub takes all the routes or none: when none overlaps a network of the hub, it takes them all and the section shows the accepted routes; when one overlaps, it takes none and the section lists the overlapping routes. The client's Settings page has a switch of the same name, which decides whether the client itself takes routes; see [Desktop client](/en/access/desktop#settings).

![The Try to accept this network's routes switch in the LAN routes section, boxed in red](/guide/en/access_ways_in_11_routes_switch.webp "Try to accept this network's routes")

## Free quotas

Free accounts have these limits:

| Service                                    | Bandwidth and traffic                                            | Count                                   | Other limits                                                              |
| ------------------------------------------ | ---------------------------------------------------------------- | --------------------------------------- | ------------------------------------------------------------------------- |
| NetBird cloud                              | See the official website                                         | Up to 5 users and 100 devices           | See the official website                                                  |
| EasyTier                                   | Official console: unlimited P2P, 1 GB of relay traffic per month | Up to 20 devices                        | All features included                                                     |
| [Tailscale](/en/access/tailscale)          | See the official website                                         | Up to 6 users and 50 tagged devices     | Non-commercial use only                                                   |
| SakuraFrp                                  | 10 Mibps, 5 GiB per month                                        | 2 tunnels                               | Identity verification costs 1 yuan                                        |
| OpenFrp                                    | 12 Mbps                                                          | See the official website                | Real-person verification; free servers are often overloaded at peak hours |
| ChmlFrp                                    | 8 Mbps on nodes in China, 32 Mbps on nodes outside               | 4 tunnels                               | Real-name verification                                                    |
| [Cloudflare Tunnel](/en/access/cloudflare) | See the official website                                         | See the official website                | Needs a domain on Cloudflare                                              |
| Reading date                               | 2026-12-24                                                       | Each service's website is authoritative |                                                                           |

The hub uses one tunnel. The service you use sets your quota. In Tailscale, the hub and each client count as one tagged device. To send links to visitors outside without a public address or a VPS, turn on at least one of SakuraFrp, OpenFrp and ChmlFrp.
