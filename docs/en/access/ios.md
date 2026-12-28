---
description: "Neutrino Hub puts your home computer's apps, files and terminal on your iPhone: sign the app once with your own Apple ID and open them anywhere."
---

# iOS app

The iPhone client of Neutrino Hub is the iOS app. After you sign it with your own Apple ID and install it one time, you use the apps and files on your computers from the iPhone.

<Facts editions="国际版,国内版" since="0.6.0" />

The app comes as an `.ipa` file from outside the App Store and TestFlight. You download the file, sign it with your own Apple ID, and install it. The app requires iOS 16 or later.

## Install

1. Open the release page on [GitHub](https://github.com/iffiX/neutrino/releases/latest) or [CNB](https://cnb.cool/iffi-X/neutrino/-/releases); both hold the same files. Download `neutrino-client-<version>-ios.ipa`, where `<version>` is the release number.

1. Connect the iPhone to a Windows computer or a Mac with a USB cable, and sign and install the app with Sideloadly. Sideloadly runs on Windows and macOS only, not on Linux. On Windows, first install iTunes from Apple's website, not the Microsoft Store version.

   Open Sideloadly, and **iDevice** shows the connected iPhone. Drag the downloaded file onto the **IPA** icon on the left, enter your Apple ID under **Apple ID**, then select **Start**. Enter your Apple ID password when asked, and the code your phone receives if one arrives. When the iPhone asks whether to trust this computer, tap **Trust**. The app is installed when the progress reads 100%.

   ![The Sideloadly window with Start marked in red, the device ID and the Apple ID covered](/guide/en/access_ios_02_sideloadly.webp "Select Start")

1. On the iPhone, open **Settings** > **Privacy & Security** > **Developer Mode** and turn on the switch. The iPhone prompts for a restart; after it restarts, confirm one more time.

   ![Developer Mode switch turned on and marked in red](/guide/en/access_ios_03_developer_mode.webp)

1. The first time you open the app, the screen shows **Untrusted Developer**, because the signature uses your own Apple ID. Select **Cancel**.

   ![Untrusted Developer prompt with the developer name masked](/guide/en/access_ios_05_untrusted_phone.webp)

1. Open **Settings** > **General** > **VPN & Device Management**, and select your Apple ID under **Developer App**. Select **Trust**, then select **Trust** in the dialog. The step is complete when **Neutrino** appears with **Verified**.

   ![Device management in Settings, the row under Developer App marked in red](/guide/en/access_ios_06_device_management.webp "Select your Apple ID")
   ![Trust dialog with the Trust button marked in red](/guide/en/access_ios_07_trust_dialog.webp "Select Trust")
   ![The Neutrino row shows Verified](/guide/en/access_ios_08_trusted.webp "Verified")

1. Open the app again. If the screen shows **Allow “Neutrino” to Use Wireless Data?**, select **WLAN & Cellular**. With WLAN alone, the phone loses the hub when it leaves the wireless network.

   ![Wireless data prompt for Neutrino with WLAN & Cellular marked in red](/guide/en/access_ios_09_wireless_data_phone.webp)

1. Select **Join a hub**, then scan the QR code in the panel, or paste the link into the input box and select **Join**. [Join a hub](/en/access/join) covers the panel steps.

   ![Join a hub page with the link input box marked in red](/guide/en/access_ios_10_join.webp)

A signature from a free Apple ID expires after 7 days, and a phone holds at most 3 such apps at a time. Sign the app again before it expires. A paid Apple ID's signature is valid for one year. To upgrade, sign the new `.ipa` and install it over the old version.

## Connect to the hub

The app tries every hub address at the same time. Among the first that connect, it uses the one ranked highest, in the order [Choose an access method](/en/access/ways_in#turn-on-several-methods) gives. Every method other than NetBird, EasyTier and Tailscale works with the app alone.

On the **Hubs** page, each hub's row has these buttons, from left to right:

- **Details** shows the connection, today's usage, the paths and the performance test, as in the [Desktop client](/en/access/desktop#details). **Export JSON** and **Export HTML** open the system's export picker, where you choose a location.
- **Configure** holds **Paths** alone. Turn off a path you do not want used; at least one stays on.
- **Panel** opens the panel in the app's own browser and signs you in. It appears only when the phone has the **Hub panel without the password** permission.
- **Leave** takes effect on the second press.

![iPhone Hubs page with one hub row and its buttons](/guide/en/access_ios_11_hub_row.webp)

A virtual network takes different steps, because the app has no virtual network row. Install the NetBird, EasyTier or Tailscale app on the phone and join the same virtual network. If the App Store in mainland China lacks these apps, you can use an Apple ID from the United States store. When NetBird, EasyTier or Tailscale connects or disconnects, the app tries to connect again.

## Apps

The buttons match the [Android app](/en/access/android): select **Use**, then **Open**.

![iPhone Apps page with the Open button of the Gitea row marked in red](/guide/en/access_ios_20_apps.webp)

**Open** shows the web page in the app's built-in browser, and the back arrow in the upper-left corner closes the page. The entry stays open until you select **Stop**.

Pages in the built-in browser share one set of sign-in data, so two apps can sign each other out; select **Open** again when that happens. A port entry works only while the app is on screen.

## Files

You view shares inside the app; the system's Files app does not list them.

1. Select **Open** on the row to open the app's share page. The page shows one folder per screen.

1. Select a file to preview it, then use the share button in the preview to save it elsewhere.

1. The **+** button in the lower-right corner holds **Upload from Files**, **Upload from Photos** and **New folder**.

   ![Share page with the lower-right menu open, showing New folder and the two upload choices](/guide/en/access_ios_21_share_menu.webp)

Each row's menu has **Rename**, **Save to Files** and **Delete**. Files transfer one at a time, the rest show **Waiting**, and you can **Cancel** any of them. For a share declared by hand, enter the username and password the first time, then select **Connect**.

## Terminals and desktops

**Terminals** and **Desktops** work as in the [Android app](/en/access/android).

![Terminal open on the iPhone, showing the lab prompt](/guide/en/access_ios_22_terminal.webp)

## After switching to another app

On iPhone, connections stay open for about 30 seconds after you switch to another app, then all of them close. When you return, the app reconnects automatically, and each entry returns to its previous port.

Plain terminals end. After you return, you can reconnect to terminals with **Persistent** or **Shared** on. Transfers in progress show as interrupted; select **Retry**.

If you return within that time, the desktop stays connected. After that time, select **Connect** again.

## Settings

Change **Language** and **Theme**, then select **Save**; the languages are the same eight as on the desktop client. In **About**, this device appears by its model, such as iPhone, in place of the name you gave the phone. To upgrade, sign the new `.ipa` and install it, as [Install](#install) describes.
