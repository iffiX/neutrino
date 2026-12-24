---
description: "Neutrino Hub connects to the frps on your own server, so your phone and laptop reach home without a public IP, and visitors open share links."
---

# Own frp server

The own frp server is the access method that reaches the hub through an frps you run. frp is an open-source port forwarding program, and frps is its server side. The hub's frpc logs in to your frps and has it open one TCP port; devices connect to that port.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

The content between the devices and the hub is encrypted, and frps cannot read it. Visitors outside can open share links. You need a server with a public address where you install programs and change the firewall. The hub runs nothing on that server.

## Run frps on the server

The steps use a Linux server. frps takes frpc logins on port 7000 and opens public port 8443 for the hub.

1. Download the archive for your server from the [frp releases](https://github.com/fatedier/frp/releases) and unpack it. The hub carries frpc 0.71.1, and these commands use that version for amd64; an ARM server takes the arm64 archive:

   ```bash
   curl -LO https://github.com/fatedier/frp/releases/download/v0.71.1/frp_0.71.1_linux_amd64.tar.gz
   tar -xzf frp_0.71.1_linux_amd64.tar.gz
   sudo install frp_0.71.1_linux_amd64/frps /usr/local/bin/frps
   sudo mkdir -p /etc/frp
   ```

1. Generate a token and copy the output. The hub and frps check each other with it.

   ```bash
   openssl rand -hex 16
   ```

1. Create `/etc/frp/frps.toml` with these lines, replacing `<token>` with the token. `allowPorts` lets frpc open port 8443 and no other.

   ```toml
   bindPort = 7000
   auth.token = "<token>"
   allowPorts = [{ single = 8443 }]
   ```

1. Create `/etc/systemd/system/frps.service`, so frps starts at boot and restarts after it exits:

   ```ini
   [Unit]
   Description=frps
   After=network-online.target

   [Service]
   ExecStart=/usr/local/bin/frps -c /etc/frp/frps.toml
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

1. Start frps:

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now frps
   ```

1. Open TCP 7000 and TCP 8443 in the server's firewall and in the security group of your provider's console. On a server with ufw, run:

   ```bash
   sudo ufw allow 7000/tcp
   sudo ufw allow 8443/tcp
   ```

## Connect the panel to frps

1. In the panel's left sidebar, select **Access**, select **Add access**, tick **Own frp server**, then select **Close** at the bottom of the window.

   ![The Add access list with Own frp server marked in red](/guide/en/access_frps_01_add.webp)

1. Turn on the **Enable** switch of the **Own frp server** card, then select **Apply access**.

   ![The Enable switch of the Own frp server card marked in red](/guide/en/access_frps_02_enable.webp)

1. The **Status** and **Settings** sections appear under the cards, and the status reads **Not configured**.

   ![Status section showing Not configured](/guide/en/access_frps_03_status.webp)

1. Enter the server's host name or IP address in **Server address**. Keep **Server port** at 7000, the `bindPort`, and **Public port** at 8443, the port in `allowPorts`. Paste the token into **Token**.

   ![The Server address field marked in red](/guide/en/access_frps_10_host.webp "Enter Server address")
   ![The Token row marked in red](/guide/en/access_frps_11_token.webp "Paste the token")

1. Optional: turn on **TLS** to wrap the link between frpc and frps in TLS; frps takes both kinds by default. Select **Apply own frp server**.

   ![The TLS switch marked in red](/guide/en/access_frps_12_tls.webp "Turn on TLS")
   ![The Apply own frp server button marked in red](/guide/en/access_frps_13_apply.webp "Select Apply own frp server")

1. Wait for the status to show **Connected**; the result appears within a minute. **Address for clients** is the address devices use.

   ![Status showing Connected; the client address is an example](/guide/en/access_frps_14_connected.webp)

In these statuses, the node is your frps.

| Status                         | Meaning                                                                                             |
| ------------------------------ | --------------------------------------------------------------------------------------------------- |
| **Not configured**             | **Server address** is empty                                                                         |
| **Vault locked**               | The hub cannot read the saved token                                                                 |
| **Local port in use**          | Another program uses the local port the hub reserves for frpc                                       |
| **Connecting**                 | The first check has not finished, and the result appears within a minute                            |
| **Connected**                  | Outside networks can connect to this hub                                                            |
| **Tunnel refused by the node** | frps did not open the public port, for example one outside `allowPorts`                             |
| **Public port closed**         | frpc runs, but outside networks cannot reach the public port; check the firewall and security group |
| **Node login failed**          | frps rejects the token                                                                              |
| **Node unreachable**           | The hub cannot reach the frps `bindPort`, or the connection dropped                                 |

Under a status other than **Connected**, the section shows frpc's last line. [Troubleshooting](/en/reference/troubleshooting) covers what to do.

## Verify the connection

Joined devices pick up this address automatically. On a phone with Wi-Fi off, open the client and select **Details** on the hub row. The server works when its **Own frp server** row under **Paths** shows **Handshake completed**.

![The Paths section of the client's Details, with the Own frp server row marked in red](/guide/en/access_frps_60_client_paths.webp)

## Maintenance

- **Changing the public port:** add the new port to `allowPorts` in `frps.toml`, restart frps and open the port in the firewall. Then change **Public port** in the panel.
- **Changing the token:** edit `frps.toml` and restart frps. In the panel, select **Replace**, enter the new token, and select **Apply own frp server**.
- **Pausing:** turn off the card's **Enable** switch and select **Apply access**. The settings stay.
- **Several hubs on one frps:** give each hub its own public port, such as 8443 and 8444. List both as `[{ single = 8443 }, { single = 8444 }]` in `allowPorts`, restart frps and open the new port.
