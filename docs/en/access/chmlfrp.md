---
description: "Neutrino Hub sets up ChmlFrp, so your phone and laptop reach your home computer while away without a public IP. Sign in with QZhua Account."
---

# ChmlFrp

ChmlFrp is a third-party service that runs frp nodes; frp is an open-source port forwarding program. ChmlFrp's account service is called QZhua Account. The hub runs frpc against a ChmlFrp node, and the node forwards a public port to the hub's connection port. The content between the devices and the hub is encrypted, and the node cannot read it.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| Free account quota | Value                                              |
| ------------------ | -------------------------------------------------- |
| Tunnels            | 4; the hub uses 1                                  |
| Bandwidth          | 8 Mbps on nodes in China, 32 Mbps on nodes outside |
| Reading date       | 2026-12-24; the ChmlFrp website is authoritative   |

## Register an account

1. Open [ChmlFrp](https://www.chmlfrp.net/) and register an account.

1. Sign in to the ChmlFrp console and complete the real-name verification on the **个人资料** (Profile) page.

## Sign in from the panel

1. In the panel's left sidebar, select **Access**, select **Add access**, tick **ChmlFrp**, then select **Close** at the bottom of the window.

   ![The Add access list with ChmlFrp marked in red](/guide/en/access_chmlfrp_01_add.webp)

1. Turn on the **Enable** switch of the **ChmlFrp** card, then select **Apply access**.

   ![The Enable switch of the ChmlFrp card marked in red](/guide/en/access_chmlfrp_02_enable.webp)

1. The **Status** section appears under the cards and shows **Not signed in**.

   ![Status section showing Not signed in](/guide/en/access_chmlfrp_03_status.webp)

1. In the **Account** section, select **Log in**, and the browser opens QZhua Account in a new tab. The line **Uses the ChmlFrp API, signed in through QZhua Account** stays under **Account**.

   ![Account section with the Log in button marked in red](/guide/en/access_chmlfrp_04_login.webp)

1. In the new tab, sign in to QZhua Account with your ChmlFrp account. The page reads **ChmlFrpLauncher 请求访问你的账号** (ChmlFrpLauncher requests access to your account); select **确认授权** (Confirm authorization) within 5 minutes. Meanwhile, the panel shows **Confirm the login on the ChmlFrp page.** If the tab is closed, select **Open the login page again**. After 5 minutes the panel shows **The login was not confirmed within 5 minutes.**, and you select **Log in** again.

   ![QZhua Account's device confirmation page with the confirm button marked in red](/guide/zh/access_chmlfrp_05_confirm.webp)

1. After a successful login, **Log in** changes to **Log out**, and the status changes to **Enabled, not connected**.

   ![Account section with the Log out button marked in red](/guide/en/access_chmlfrp_06_signed_in.webp)

When the login stops working, the panel shows **The login has expired. The tunnel keeps running; log in again to pick another.** Select **Log in** to sign in again.

## Create a tunnel at ChmlFrp

1. Note the connection port, which is in the **Ports** section of the panel's **Network** page and is 8443 by default.

1. After you log in, the panel shows the **Tunnels** section. If the list is empty, select **Open the ChmlFrp console**.

1. In the ChmlFrp console, select **隧道管理** (Tunnel management) on the left, then **隧道列表** (Tunnel list), then **添加隧道** (Add tunnel).

   ![ChmlFrp's tunnel list with the Add tunnel button marked in red](/guide/zh/access_chmlfrp_10_list.webp)

1. In **选择节点** (Choose a node), expand **非会员节点** (Non-member nodes) and pick a node close to where you usually are. The picture shows 中国上海 (Shanghai).

   ![Node list with Shanghai marked in red](/guide/zh/access_chmlfrp_11_node.webp)

1. The page shows the node's details. Select **继续** (Continue).

1. Enter a name such as `neutrino` in **隧道名称** (Tunnel name). Keep **本地IP** (Local IP) at `127.0.0.1` and **端口类型** (Port type) at **TCP**. Enter the connection port in **内网端口** (Local port), keep the random number in **外网端口** (Remote port), then select **确定** (OK).

   ![Completed tunnel form with the local port and the OK button marked in red](/guide/zh/access_chmlfrp_12_form.webp)

1. The tunnel appears in the list as **离线** (Offline), because the hub has not connected to it yet.

   ![The new neutrino tunnel in the tunnel list, marked in red](/guide/zh/access_chmlfrp_13_created.webp)

## Pick the tunnel in the panel

1. Back in the panel, select **Refresh** in the **Tunnels** section. The list shows only TCP tunnels whose **内网端口** (Local port) is the connection port, and each row shows the tunnel name, the node, **Region** and **Latency**.

   ![Tunnels section in the panel with your new tunnel's row marked in red](/guide/en/access_chmlfrp_20_tunnels.webp)

1. Select the tunnel, then select **Apply tunnel**.

   ![Your new tunnel selected, Apply tunnel button marked in red](/guide/en/access_chmlfrp_21_apply.webp)

1. Wait for the status to show **Connected**; the result appears within a minute.

   ![Status showing Connected; the client address is an example](/guide/en/access_chmlfrp_22_connected.webp)

Each status means:

| Status                         | Meaning                                                                                |
| ------------------------------ | -------------------------------------------------------------------------------------- |
| **Not signed in**              | You have not logged in to ChmlFrp yet                                                  |
| **Vault locked**               | The hub cannot read the login                                                          |
| **Enabled, not connected**     | You are logged in, and no tunnel is selected yet                                       |
| **Connecting**                 | The first check has not finished, and the result appears within a minute               |
| **Connected**                  | Outside networks can connect to this hub                                               |
| **Local port in use**          | Another program uses the local port the hub reserves for frpc                          |
| **Tunnel config unavailable**  | The tunnel was deleted, the login expired, or ChmlFrp returned no configuration        |
| **Tunnel refused by the node** | Another tunnel uses the public port, or the tunnel was turned off at ChmlFrp           |
| **Public port closed**         | The tunnel runs, but outside networks cannot connect to it; create one on another node |
| **Node login failed**          | The node rejects this account                                                          |
| **Node unreachable**           | The hub cannot connect to the node, or the connection dropped                          |

## Verify the connection

Joined devices pick up this address automatically, so you do not join them again. In the client, select **Details** on the hub row. ChmlFrp works when its row under **Paths** shows **Handshake completed**.

![The Paths section of the client's Details, with the ChmlFrp row marked in red](/guide/en/access_chmlfrp_30_client_paths.webp)

## Maintenance

- **Changing the tunnel or turning off the card:** clients connected through this tunnel disconnect. If another access method is on, the clients reconnect automatically.
- **Changing the connection port:** after you change it on the **Network** page, change the tunnel's local port in the ChmlFrp console, then select **Refresh** and **Apply tunnel**.
- **Pausing:** turn off the card's **Enable** switch. The hub keeps the account and the tunnel.
- **Stopping use of this account:** select **Log out**. The hub deletes the login and the picked tunnel. The grant stays in your QZhua Account: open the [QZhua Account](https://account.qzhua.net/) console and revoke ChmlFrpLauncher under its authorized apps. Delete the tunnel itself in the ChmlFrp console.
