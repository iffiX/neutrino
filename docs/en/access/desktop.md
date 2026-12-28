---
description: "Neutrino Hub brings your home computer's apps, files, terminal and desktop to your laptop with a desktop client for Windows, macOS and Linux."
---

# Desktop client

The desktop client is a window program on your computer. In its window, you use the apps, files, terminals and desktops on each system.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

Before you start, install the client on this computer and join it to a hub, as [Install the client](/en/access/install_client) and [Join a hub](/en/access/join) describe. The pages are on the left side of the window: **Hubs**, **Apps**, **AI**, **Files**, **Terminals**, **Remote desktops**, **SSH** and **Settings**.

## Open and quit

The client starts only when you open it, never at login. Open **Neutrino Client** from the application menu or Start menu, or run `nclient gui`.

Closing the window only hides it, and connections and entries stay open. Select **Open** in the tray menu to show the window again. Select **Quit** in the tray menu to quit the client.

A computer runs the client for one account at a time. Another account can run it after this client quits.

## Hubs

The **Hubs** page has one row per hub, with its connection status and connection method. The connection status appears only on the **Hubs** page and in the hub's **Details**. Every other page lists the content of connected hubs alone.

![Hubs page with the Panel button marked in red](/guide/en/access_desktop_01_hubs.webp)

When connected, the row shows **Connected**, followed by the connection method and the round-trip time. The method is one of **LAN**, **NetBird**, **EasyTier**, **Tailscale**, **Own frp server**, **SakuraFrp**, **OpenFrp**, **ChmlFrp**, **SSH relay**, **Direct** or **Cloudflare**. A connection through a DDNS address shows **Direct**. When not connected, the row shows the reason, such as **The hub did not answer**, **Hub key mismatch** or **Version too old**. [Troubleshooting](/en/reference/troubleshooting) lists the fixes.

When the network changes, for example on a new Wi-Fi, the client immediately tries every path again. It moves to a better path when one answers. After the network drops and returns, the client switches to a new connection within seconds.

The right side of the row has these buttons, from left to right:

- **Details** opens the hub's connection, usage and performance test.
- **Configure** picks the paths the client uses and whether this computer joins the hub's virtual network.
- **Panel** opens the hub's panel without a password. It appears only when this computer has the **Hub panel without the password** permission.
- **Reconnect** appears only when the row shows **Replaced by another client**. That status means another client connected to the hub with the same binding.
- **Leave** leaves this hub. The first press changes it to **Press again to leave**, and the second press takes effect.

### Configure

A path is one way the client reaches the hub, such as LAN, SakuraFrp or Direct. At each connection, the client tries every path that is on at the same time.

1. Select **Configure** on the row. Under **Paths**, the dialog has one switch per path, with the path's address beside it. Turn off a path you do not want used, such as one billed by traffic. At least one path stays on.

   ![Configure dialog with a switch under Paths marked in red](/guide/en/access_desktop_16_configure.webp)

1. If the hub publishes NetBird, EasyTier or Tailscale, the dialog also has **Virtual network**. To join it, turn on **Use**. When the hub publishes two or more, pick one beside it. To join every time the client starts, also turn on **Use at start**.

1. Select **Save**. The path changes take effect immediately. If you turned on **Use**, the virtual network line under the hub's row shows **Connecting** and **Logging in to NetBird**. It then shows **Connected** with this computer's address on the virtual network. While the virtual network is off, the line shows **Not in use**.

   ![Virtual network line under the hub row showing Connected](/guide/en/access_desktop_17_overlay_on.webp)

If you turn off the path in use, the client moves the connection to the paths still on. Turning off any other path leaves the connection as it is. A computer joins the virtual network of one hub at a time, and **Use at start** is on for one hub at a time.

Another program on this computer can already be on one of the hub's virtual networks, such as a Tailscale you installed. The client then shows no line for that network. In the dialog, that network is grey and cannot be picked. The client still reaches the hub over it, and **Paths** in **Details** shows the result.

### Details

Select **Details** on the row to open the hub's page. Select the back arrow before the title to return to **Hubs**.

![Details page of a hub with its four cards](/guide/en/access_desktop_18_details.webp)

The page has four cards:

- **Connection** shows the path, the round trip, the session's length, and its traffic up and down. A chart under them shows the round trips of the last 10 minutes. For a hub that is not connected, it shows when the hub was last connected and through which path.
- **Today's usage** shows the traffic through the hub today, under the tabs **By feature**, **By app** and **By path**.
- **Paths** shows each path's result and handshake time in the last connection attempt. The path the client chose shows **Handshake completed · won**, and a path that completed its handshake but was not chosen shows **Handshake completed**. The other results are **No answer in 10 s**, **Refused** and **Switched off in Configure**.
- **Performance test** measures the speed and round trips of each path in turn.

### Performance test

The performance test measures each path in turn, on a separate test connection that leaves the connection in use in place. For a hub that is not connected, the test checks only whether each path connects.

1. In the **Performance test** card, pick the traffic per path, **About 10 MB per path** by default, then select **Start test**. The button shows **Testing…**, with one progress bar per path.

   ![Performance test card with the Start test button marked in red](/guide/en/access_desktop_19_test_start.webp)

1. When the test ends, the card shows a summary table and charts for each path. **What it suits** grades each path **Good**, **Usable** or **Poor** for **Terminal**, **Web apps**, **Remote desktop** and **Files**.

   ![Test results with the What it suits part](/guide/en/access_desktop_20_test_result.webp)

1. Optional: To keep the results, select **Export JSON** or **Export HTML**, and choose a place in the save dialog, which opens in your Downloads folder. The HTML file opens in any browser and holds every chart and table of the page. Neither report contains an address, a port, a hub name, a system name or an account name.

   ![Export JSON and Export HTML buttons, Export HTML marked in red](/guide/en/access_desktop_21_test_export.webp)

## Apps

The **Apps** page has one row per app, with the app's address on this computer under it. The address stays the same, so you can bookmark it.

1. Select **Use** on the row to open the local entry; no browser opens at this point. **Use** becomes **Stop**, and **Open** appears to its left.

   Select **Open**, and the system browser opens the app. Apps such as VSCodium and CloudCLI open already signed in, with no password prompt.

   ![Apps page with the Use button marked in red](/guide/en/access_desktop_02_apps.webp "Select Use")
   ![CloudCLI row with the Open button marked in red](/guide/en/access_desktop_03_apps_open.webp "Select Open")

1. When you finish, select **Stop** to close the entry.

Select **Configure** to change the local port the app uses; you rarely need to change it. While the app is in use, the button is grey, and you select **Stop** first.

![Dialog for setting the local port](/guide/en/access_desktop_04_app_port.webp)

## AI

On the **AI** page, you set the AI coding tools on this computer to use the hub's gateway:

1. Select **The AI tools use this gateway**. The switch turns green, and the row shows **The tools point at the hub**. Every tool turned on in **Configure** now uses the gateway; at first those are Claude Code, Codex, Gemini CLI and OpenCode. The tools reach the gateway only while the client keeps running. One hub's gateway is on at a time.

   ![AI page with The AI tools use this gateway marked in red](/guide/en/access_desktop_05_ai.webp)

1. Optional: To use other tools or pick models, select **Configure**. The dialog has one row per tool: turn on a tool's switch, then pick its model. **All on** and **All off** switch every tool together. Select **Save** when you finish.

   ![Switch turned on, Configure button marked in red](/guide/en/access_desktop_06_ai_on.webp "Select Configure")
   ![AI tool configuration dialog](/guide/en/access_desktop_07_ai_config.webp "Choose, then select Save")

If this computer also has the agent installed, the switch is grey. Use **AI tools use the hub's gateway** in the panel instead, as [AI gateway](/en/hub/ai_gateway) describes.

## Files

On the **Files** page, you mount the shares of your systems on this computer.

While a share is not mounted, its row has **Configure** and **Mount**. Select **Mount**; it mounts without a password. After mounting, the row shows the share's location, and the buttons become **Configure**, **Open** and **Unmount**. On Linux and macOS, shares mount under `~/remote/` by default, and on Windows a share mounts as a drive letter.

![Files page with the Mount button marked in red](/guide/en/access_desktop_08_files.webp "Select Mount")
![Mounted location shown, Open button marked in red](/guide/en/access_desktop_09_files_mounted.webp "Select Open")

Select **Open** to open the mounted folder in the system's file manager. Only the desktop client has this button. Select **Unmount** to unmount the share.

Select **Configure** to change the mount location. A location saved for a mounted share applies at the next mount; the buttons and the current mount stay as they are. For a share declared by hand, such as a NAS, first enter **Share username** and **Share password** in **Configure**. On macOS, the system shows a confirmation dialog at the first connection.

## Terminals

On the **Terminals** page, you open a terminal on a system without a password:

1. Select the system name at the top. If the system has two or more accounts enabled, choose one in **Account** beside it. Then select **New terminal**.

   ![Terminals page with the system name marked in red](/guide/en/access_desktop_10_terminal_pick.webp "Select the system name")
   ![The New terminal button](/guide/en/access_desktop_11_terminal_new.webp "Select New terminal")

1. The terminal appears under the system names, ready for commands.

   ![Open terminal with the Persistent and Shared switches under it](/guide/en/access_desktop_12_terminal_open.webp)

You can open several tabs, and each keeps its output when you switch between them. The context menu has **Copy**, **Paste**, **Select all** and **Clear**. The lower-right corner of the terminal has the **Persistent** and **Shared** switches:

- With **Persistent** on, the session stays on that system after you close the window.
- With **Shared** on, every client with the **Terminals** permission for that system can connect to the same session.

You can also open a terminal on the command line, as [Terminal commands](/en/access/terminal) describes.

## Remote desktops

On the **Remote desktops** page, you connect to a desktop that a system shares. Turn on sharing on that system first, as [Remote desktop](/en/deploy/remote_desktop) describes.

Select **Connect** on the row; it connects without a password. The desktop opens in a separate viewer window, and the row shows **Viewer open**.

![Remote desktops page with the Connect button marked in red](/guide/en/access_desktop_13_desktops.webp "Select Connect")
![The row shows Viewer open](/guide/en/access_desktop_14_viewer_open.webp "Viewer open appears")

The computer and the system share one clipboard, and the viewer's file transfer window copies files in both directions. Closing the viewer ends the connection.

If a Mac shows a black screen or the mouse has no effect, that Mac lacks permissions. On that Mac, turn on Screen Recording and Accessibility for RustDesk.

## SSH

In the sidebar, the **SSH** page is the entry before **Settings**. It holds the **Jump hosts** card, then the systems with SSH and the switch **SSH programs reach the machines**. [SSH connections](/en/access/ssh) describes both.

## Settings

The **Settings** page has four cards, from top to bottom: **About**, **Update**, **Network** and **Settings**. In **About**, **This machine** shows this computer's name and platform. **Carried** lists the client version and the programs it carries, such as NetBird, EasyTier, Tailscale and RustDesk. Each row ends in its license and a **Source** link.

1. In the **Update** card, select **Check for updates**. When a newer client exists, the card shows its version, and the button becomes **Update to** with that version, such as **Update to 0.7.6**. When none exists, the card shows **This client is the newest version.**

   ![Update card of the Settings page with Check for updates marked in red](/guide/en/access_desktop_22_update.webp)

1. Select **Update to 0.7.6**. The client downloads the new version, checks it, and hands it to the system's installer, which asks for administrator consent: polkit's password prompt on Linux, User Account Control on Windows, and the Installer's password prompt on macOS. After the install, the client opens again with every hub you joined.

The **Network** card holds one switch, **Try to accept this network's routes**, which serves NetBird, EasyTier and Tailscale alike. It is off by default and takes effect as you press it, with no **Save**. While it is on, the client tries to take the subnet routes that the hub and other network members offer. You then reach the other devices on the hub's LAN.

The client takes all the routes or none of them. When no route overlaps a network this computer is on, it takes them all, and the switch shows **Accepted routes:** with the routes under it. When one route overlaps, it takes none, and the switch shows **No route is accepted:** in red, then each overlapping route with the network it overlaps. When the overlap ends, the client takes them all again.

The client never takes a default route, so this computer's other traffic uses its own network. NetBird and EasyTier take no route broader than a /8. An EasyTier network in console mode takes the routes its console sets, whatever the switch says.

![Network card of the Settings page with Accept subnet routes from virtual networks marked in red](/guide/en/access_desktop_23_routes.webp)

In the **Settings** card, change **Language** and **Theme** (**System**, **Dark** or **Light**), then select **Save**. **Language** offers eight languages: English, 简体中文, 繁體中文, 日本語, 한국어, Türkçe, Русский and Deutsch. A text missing in one language reads in English.

![Settings page with the Save button marked in red](/guide/en/access_desktop_15_settings.webp)
