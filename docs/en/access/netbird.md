---
description: "Neutrino Hub sets up NetBird for you, linking your phone, laptop and home computer so you reach it while away without a public IP."
---

# NetBird

NetBird is a virtual network service: the hub and your devices join one NetBird network, and the devices connect to the hub's address in it.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.1.0" />

| Free account quota | Value                                            |
| ------------------ | ------------------------------------------------ |
| Users              | Up to 5                                          |
| Devices            | Up to 100                                        |
| Reading date       | 2026-10-30; the NetBird website is authoritative |

Before you start, [join the device to the hub](/en/access/join) and turn on its **Virtual network** permission, as [Clients](/en/hub/clients) describes. The following steps also use a netbird.io account and a setup key.

With only NetBird on, the hub refuses to generate [App share](/en/share/web_share) links. To share an app, also turn on [SakuraFrp](/en/access/sakurafrp). A device uses one of NetBird, EasyTier and [Tailscale](/en/access/tailscale) at a time. On an iPhone, install NetBird's own app, as [iOS app](/en/access/ios) describes.

## Create a setup key

The hub and every client share one setup key, so the key must be reusable with no usage limit. Do not use the key from the console's **Install NetBird** page, because it works one time only.

1. Open netbird.io, register, sign in and go to the console.

   ![NetBird console Peers page listing two devices](/guide/zh/access_netbird_19_console_home.webp)

1. In the left sidebar, select **Settings**, open **Setup Keys**, then select **Create Key**.

   ![NetBird console Setup Keys page with Setup Keys and Create Key marked in red](/guide/zh/access_netbird_20_console_keys.webp)

1. Enter a **Name** and turn on **Make this key reusable**. Leave **Usage limit** empty and clear the default 7 in **Expires in**. Then select **Create Setup Key**.

   ![New setup key form, with 7 as the default in Expires in](/guide/zh/access_netbird_21_console_key_form.webp)

1. Copy the key, because the console shows it this one time only.

   ![Setup key created and shown one time; the key in the picture is an example](/guide/zh/access_netbird_22_console_key_once.webp)

## Join the hub to the virtual network

1. In the panel's left sidebar, select **Access**. If the page has no **NetBird** card, select **Add access**, tick **NetBird**, then select **Close**, as [Choose an access method](/en/access/ways_in#turn-on-an-access-method) describes.

1. Turn on the **NetBird** card's **Enable** switch, then select **Apply access**. The **Settings** section appears. **Open console** beside the **NetBird** heading also opens the NetBird website.

   ![NetBird switch on, Apply access button marked in red](/guide/en/access_netbird_01_switch.webp "Select Apply access")
   ![NetBird settings with Open console marked in red](/guide/en/access_netbird_02_console.webp "This also opens the NetBird website")

1. Paste the key into the setup key box. With netbird.io, leave the management URL box beside it empty; it holds the NetBird management server address and is only for a self-hosted NetBird. Then select **Join**.

   ![Setup key box marked in red](/guide/en/access_netbird_03_steps.webp "Paste the key")
   ![Key filled in, Join button marked in red](/guide/en/access_netbird_04_join.webp "Select Join")

1. Wait for the panel to show **connected**.

   ![NetBird shows connected, with one device linked in the topology](/guide/en/access_netbird_06_connected.webp)

Each status means:

| Status                     | Meaning                                                                      |
| -------------------------- | ---------------------------------------------------------------------------- |
| **joining**                | The hub is joining with the key                                              |
| **connected**              | The hub has joined the virtual network                                       |
| **connecting**             | NetBird restarted and is reconnecting                                        |
| **not joined**             | The hub has not joined, or its last login expired; join again with a new key |
| **management unreachable** | The hub cannot connect to the NetBird management server                      |
| **not running**            | NetBird is not running                                                       |

## Connect a client

The client receives the setup key from the hub, so you enter no key on the client.

Open the client's **Hubs** page; the line under the hub row shows **Virtual network NetBird · Not in use**. Select **Configure** on the row, turn on **Use** under **Virtual network**, then select **Save**. On Android, the system shows a connection request dialog at the first connection; select **OK**. The connection works when the virtual network line shows **Connected** and an address. Then turn off Wi-Fi and try again over mobile data, and the hub row shows **Connected · NetBird**.

![Configure dialog with the Use switch under Virtual network marked in red](/guide/en/access_netbird_08_client_connect.webp "Turn on Use")
![The hub row shows Connected · NetBird, and the line under it shows NetBird connected with an address](/guide/en/access_netbird_09_client_connected.webp "Connected appears")

To switch the client to EasyTier or Tailscale, turn off **Use** in **Configure** and save. After the virtual network line shows **Not in use**, pick the other network beside **Use**.

## Maintenance

The **Peers** section lists every device on the virtual network.

The virtual network's switch under **Exposure** on the **Network** page is on by default. With it off, devices on the virtual network cannot connect to the hub.

**LAN routes** is for reaching devices that have no agent installed. Add their subnets in the NetBird console, as [Access devices without the agent](/en/deploy/without_agent) describes.

![LAN routes section](/guide/en/access_netbird_05_routes.webp)

To change the key, select **Replace** in the **Setup key** row, paste the new key, then select **Save**. To delete the saved key, select **Forget**, then select **Forget** in the dialog. Until you save a new key, clients cannot join the virtual network.

To leave, select **Leave**, then select **Leave** in the dialog. Devices that connect only through NetBird then lose their connection to the hub. Afterwards, delete the hub's old entry under **Peers** in the console.

## Change the range NetBird assigns

When the hub reports `overlay_subnet_overlap` because NetBird's range overlaps this system's network or another virtual network, choose another range in the NetBird console. The hub changes nothing on the NetBird side. A new account's range is a `/16` picked at random inside `100.64.0.0/10`.

1. Sign in to the NetBird console with an owner or admin account. Only these two roles can change the range.
1. Open **Settings** → **Networks**, enter an IPv4 range under **Network Range**, and save. The smallest range is a `/28`, and it must hold your current devices plus half again. It need not lie inside `100.64.0.0/10`.
1. After the save, every device on the virtual network moves to an address in the new range right away. Update any rule elsewhere that names an old address, such as a firewall rule.

A self-hosted NetBird has the setting in the same place. [NetBird's documentation](https://docs.netbird.io/manage/settings/networks) describes it in detail.
