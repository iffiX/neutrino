---
description: "Neutrino Hub sets up Tailscale for you, so your phone and laptop reach home while away without a public IP, with one OAuth client in the panel."
---

# Tailscale

Tailscale is a virtual network service, and its network is called a tailnet. The hub joins the tailnet with an OAuth client you create in the Tailscale console, and clients connect to the hub's address in the tailnet.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| Free account quota | Value                                              |
| ------------------ | -------------------------------------------------- |
| Users              | Up to 6                                            |
| Tagged devices     | Up to 50; the hub and each client count as one     |
| Use                | Non-commercial only                                |
| Reading date       | 2026-12-24; the Tailscale website is authoritative |

Before you start, [join the device to the hub](/en/access/join) and turn on its **Virtual network** permission, as [Clients](/en/hub/clients) describes. Clients need no Tailscale account.

With only Tailscale on, the hub refuses to generate [App share](/en/share/web_share) links. A device uses one of [NetBird](/en/access/netbird), [EasyTier](/en/access/easytier) and Tailscale at a time. On an iPhone, install Tailscale's own app, as [iOS app](/en/access/ios) describes.

## Add the tag to the policy

The hub and every client join the tailnet with one tag, here `tag:neutrino`. The tag must first be named in the tailnet's policy file.

1. Open [Tailscale](https://login.tailscale.com/), register, sign in and go to the console.

1. In the left sidebar, select **Access controls**, then **JSON editor**. Add this line after the first line `{`, then select **Save**.

   ```json
   "tagOwners": {"tag:neutrino": ["autogroup:admin"]},
   ```

   ![JSON editor with the new tagOwners line and the Save button marked in red](/guide/en/access_tailscale_10_policy.webp)

   If the file already has `tagOwners`, do not add a second one. Add this entry inside the existing `tagOwners`.

   ```json
   "tag:neutrino": ["autogroup:admin"]
   ```

## Create the OAuth client

1. In the left sidebar, select **Settings**, then **Trust credentials**, then select **+ Credential**.

   ![Trust credentials page with the Credential button marked in red](/guide/en/access_tailscale_11_trust.webp)

1. Choose **OAuth**. Enter a name in **Description**, such as `neutrino`, then select **Continue**.

   ![New credential page with OAuth and Continue marked in red](/guide/en/access_tailscale_12_new.webp)

1. Under **Keys**, find **Auth Keys** and tick **Write**. In its **Tags**, choose `tag:neutrino`. Leave every other scope unticked.

   ![Auth Keys with Write ticked and tag:neutrino chosen in Tags](/guide/en/access_tailscale_13_scope.webp)

1. Select **Generate credential** at the bottom of the page.

   ![Generate credential button marked in red](/guide/en/access_tailscale_14_generate.webp)

1. The dialog shows the **Client ID** and the **Client secret**. Copy both, because the secret is shown in full this one time only. Then select **Done**.

   ![Credential created dialog, with the client ID and the secret blacked out](/guide/en/access_tailscale_15_created.webp)

## Join the hub to the tailnet

1. In the panel's left sidebar, select **Access**, select **Add access**, tick **Tailscale**, then select **Close** at the bottom of the dialog.

   ![The Add access list with Tailscale marked in red](/guide/en/access_tailscale_01_add.webp)

1. Turn on the **Tailscale** card's **Enable** switch, then select **Apply access**. The **Settings** section appears.

   ![The Tailscale card's Enable switch marked in red](/guide/en/access_tailscale_02_enable.webp)

1. In **Settings**, enter the Client ID in **Client ID**, `tag:neutrino` in **Tag** and the Client secret in **Client secret**, then select **Save OAuth client**. The hub checks the client with Tailscale, stores it, and joins the tailnet.

   ![Filled settings with Save OAuth client marked in red; the values are examples](/guide/en/access_tailscale_03_oauth.webp)

1. Wait for **connected** beside the **Tailscale** heading. **Topology** shows the hub, the devices on the tailnet and the LAN.

   ![Tailscale shows connected, with two devices linked in the topology](/guide/en/access_tailscale_04_connected.webp)

Each status means:

| Status                         | Meaning                                                                |
| ------------------------------ | ---------------------------------------------------------------------- |
| **not connected**              | The Tailscale card is off                                              |
| **not joined**                 | The hub has not joined the tailnet and stores no complete OAuth client |
| **Vault locked**               | The hub cannot read the client secret                                  |
| **connecting**                 | The hub is joining and has no address yet                              |
| **connected**                  | The hub has joined the tailnet                                         |
| **OAuth client refused**       | Tailscale refuses this client ID or secret                             |
| **Tag not permitted**          | This OAuth client cannot assign the tag entered                        |
| **Control server unreachable** | The hub cannot connect to Tailscale                                    |

On **Tag not permitted**, check that the tag is the same in three places: the policy file, the OAuth client's **Tags**, and **Tag** in the panel.

## Connect a client

You enter no key on the client. The first time a client uses Tailscale, the hub makes a one-time key for it with the OAuth client.

Open the client's **Hubs** page; the line under the hub row shows **Virtual network Tailscale · Not in use**. Select **Configure** on the row, turn on **Use** under **Virtual network**, then select **Save**. On Android, the system shows a connection request dialog at the first connection; select **OK**.

![Configure dialog with the Use switch under Virtual network marked in red](/guide/en/access_tailscale_08_client_connect.webp "Turn on Use")
![The hub row shows Connected · Tailscale, and the line under it shows Tailscale connected with an address](/guide/en/access_tailscale_09_client_connected.webp "Connected appears")

The connection works when the virtual network line shows **Connected** and an address. On the **Machines** page of the Tailscale console, each client appears beside the hub.

To switch the client to NetBird or EasyTier, turn off **Use** in **Configure** and save. After the virtual network line shows **Not in use**, pick the other network beside **Use**.

## Maintenance

The **Peers** section lists every device on the tailnet.

The virtual network's switch under **Exposure** on the **Network** page is on by default. With it off, devices on the tailnet cannot connect to the hub.

**LAN routes** lists the subnets the hub is on. For devices on the tailnet to reach them, approve each subnet in the console. Open the hub's menu under **Machines** and choose **Edit route settings**, as [Access devices without the agent](/en/deploy/without_agent) describes.

![LAN routes section](/guide/en/access_tailscale_05_routes.webp)

To change the secret, select **Replace** in the **Client secret** row, paste the new secret, then select **Save OAuth client**. To delete the saved secret, select **Forget**, then select **Forget** in the dialog. The hub stays on the tailnet, but new clients cannot join until you save a new secret.

To leave, select **Leave**, then select **Leave** in the dialog. The hub leaves the tailnet and deletes the OAuth client. Devices that connect only through Tailscale then lose their connection to the hub. Afterwards, delete the hub's old entry under **Machines** in the console.

## Change the address Tailscale assigns

When the hub reports `overlay_subnet_overlap` because Tailscale's address overlaps this system's network or another virtual network, give the hub another address in the Tailscale console. The hub changes nothing on the Tailscale side. Tailscale's addresses lie in `100.64.0.0/10`, as NetBird's do.

1. Sign in to the Tailscale console with an admin account and open the **Machines** page.
1. Open the hub's menu, choose the item that edits its IPv4 address, enter an address in `100.64.0.0/10` that overlaps nothing, and save.
1. Back in the panel, wait for **connected** beside the **Tailscale** heading again.

For devices that join later to take addresses from a smaller range, set `ipPool` under `nodeAttrs` in the policy file. [Tailscale's documentation](https://tailscale.com/kb/1304/ip-pool) describes it in detail.
