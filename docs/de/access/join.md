---
description: "Neutrino Hub nimmt Smartphones und Laptops über einen Beitrittslink auf: Sie scannen den Code und legen fest, welche Apps und Funktionen jedes Gerät nutzt."
---

# Dem Hub beitreten

Ein Gerät tritt dem Hub bei, bevor Sie darauf Apps nutzen, und Sie legen fest, welche Funktionen jedes Gerät nutzen darf.

Für den Beitritt erzeugen Sie im Panel einen Link und scannen ihn auf dem Gerät oder fügen ihn dort ein. Installieren Sie vorher den Client auf dem Gerät, siehe [Client installieren](/de/access/install_client).

## Beitrittslink erzeugen

1. Öffnen Sie das Panel, klicken Sie in der linken Seitenleiste auf **Clients** und dann oben rechts auf **Neuer Client-Link**.

   ![Die Seite Clients, die Schaltfläche Neuer Client-Link rot markiert](/guide/en/access_join_01_clients.webp)

1. Geben Sie unter **Name** einen Namen für das Gerät ein, zum Beispiel „Mein Smartphone“. Diesen Namen zeigt nur das Panel. Ist es Ihr eigenes Gerät, lassen Sie die Berechtigungen unverändert und klicken Sie auf **Link erzeugen**. Gehört das Gerät jemand anderem, ändern Sie zuerst die Berechtigungen, siehe [Clients](/de/hub/clients).

   Der Dialog zeigt einen Link und einen QR-Code. Lassen Sie den Dialog für den Beitritt offen. Scannen Sie den QR-Code mit einem Smartphone, oder kopieren Sie den Link auf einem Computer.

   ![Der Dialog mit eingetragenem Namen, die Schaltfläche Link erzeugen rot markiert](/guide/en/access_join_02_name.webp "Namen eingeben, auf Link erzeugen klicken")
   ![Link und QR-Code im Dialog](/guide/en/access_join_03_link.webp "Link und QR-Code")

Für den Link gelten diese Grenzen:

- Senden Sie ihn nur an das Gerät, das beitreten soll. Wer den Link hat, kann damit Ihrem Hub beitreten.
- Er gilt 30 Minuten und funktioniert ein Mal.
- Ein Link nimmt ein Gerät auf. Ein neuer Link macht den vorherigen, noch unbenutzten Link ungültig. Lassen Sie zwei Geräte deshalb nacheinander beitreten und erzeugen Sie den zweiten Link erst, wenn das erste Gerät beigetreten ist.
- Ist die Berechtigung **Virtuelles Netzwerk** eingeschaltet, enthält der Link die Zugangsdaten für das virtuelle Netzwerk. Das sind der Setup-Key von NetBird, das Netzwerkpasswort oder die Konsolenadresse von EasyTier oder der Auth-Key von Tailscale.

Klicken Sie auf **Fertig**, wenn das Gerät beigetreten ist. Wenn Sie den Dialog vorher schließen, zeigt das Panel den Link nicht mehr. Ein bereits kopierter Link funktioniert bis zu seinem Ablauf; sonst erzeugen Sie einen neuen.

Nach dem Schließen des Dialogs erscheint unter **Clients** eine neue Zeile mit **Wartet auf Beitritt (noch N min)**. Läuft der Link unbenutzt ab, verschwindet die Zeile automatisch.

![Eine wartende Zeile unter Clients](/guide/en/access_join_04_waiting.webp)

## Auf dem Smartphone beitreten

1. Öffnen Sie auf dem Smartphone die Client-App **Neutrino** und tippen Sie auf der Seite **Hubs** auf **Einem Hub beitreten**. Beim ersten Mal erteilen Sie die Kameraberechtigung: Tippen Sie auf **Kamera erlauben** und erlauben Sie den Zugriff im Dialog des Systems.

   ![Die Seite Hubs auf dem Smartphone mit der Schaltfläche Einem Hub beitreten](/guide/en/access_android_01_home_empty.webp "Auf Einem Hub beitreten tippen")
   ![Die Beitrittsseite mit der Schaltfläche Kamera erlauben](/guide/en/access_android_03_allow_camera.webp "Auf Kamera erlauben tippen")
   ![Der Dialog des Systems für die Kameraberechtigung](/guide/en/access_android_04_camera_prompt.webp "Erlauben wählen")

1. Richten Sie die Kamera auf den QR-Code im Panel. Nach erfolgreichem Scannen kehrt das Smartphone automatisch zur Seite **Hubs** zurück. Ist die Kamera nicht verfügbar, fügen Sie den Link in das Eingabefeld unter dem Kamerabild ein und tippen Sie auf **Beitreten**.

   ![Der QR-Code im Dialog des Panels](/guide/en/access_join_03_link.webp "Das Panel zeigt den QR-Code")
   ![Die Beitrittsseite auf dem Smartphone mit dem Kamerabild](/guide/en/access_android_05_camera_on.webp "Smartphone auf den QR-Code richten")

1. Die neue Zeile zeigt zuerst **Verbindung wird hergestellt…**. Zeigt sie **Verbunden · LAN** oder eine andere Verbindungsart, ist der Beitritt abgeschlossen.

   ![Die Seite Hubs auf dem Smartphone, verbunden](/guide/en/access_android_07_joined.webp)

## Auf dem Computer beitreten

1. Klicken Sie im Dialog des Panels auf **Kopieren**, um den Link zu kopieren. Öffnen Sie das Fenster des Clients. Fügen Sie den Link auf der Seite **Hubs** in die Zeile **Einem Hub beitreten** ein und klicken Sie auf **Beitreten**.

   ![Das Fenster des Clients mit eingefügtem Link, die Schaltfläche Beitreten rot markiert](/guide/en/access_install_client_03_join.webp)

1. Die neue Zeile zeigt zuerst **Verbindung wird hergestellt…**. Zeigt sie **Verbunden · LAN** und danach die Umlaufzeit, ist der Beitritt abgeschlossen.

   ![Die neue Zeile zeigt Verbindung wird hergestellt](/guide/en/access_install_client_04_connecting.webp "Verbindung wird hergestellt")
   ![Die Zeile zeigt Verbunden und LAN](/guide/en/access_install_client_05_connected.webp "Verbunden")

In der Befehlszeile führen Sie stattdessen `nclient hub join '<link>'` aus, mit dem kopierten Link anstelle von `<link>`. Das Terminal zeigt `joined` und die Adresse des Hubs.

Ein Beitrittslink beginnt mit `neutrino://enroll/`. Wenn Sie einen solchen Link auf einem Computer oder einem Android-Smartphone in einem Browser, einer Chat-App oder einem QR-Scanner öffnen, öffnet sich der Client. Er trägt den Link in das Beitrittsfeld ein, und Sie klicken auf **Beitreten**. Der Client tritt nie von selbst bei. Ein iPhone öffnet solche Links nicht; dort fügen Sie den Link ein.

Klicken Sie danach im Panel im Dialog auf **Fertig**. Die Zeile des Geräts zeigt Hostnamen, System und Version und den Status **online**.

![Eine Zeile mit dem Status online unter Clients](/guide/en/access_join_05_joined.webp)

Auch außerhalb des LANs des Hubs können Sie beitreten, sofern der Hub einen [externen Zugriff](/de/access/ways_in) eingeschaltet hat. Auf dem Gerät erscheint sofort eine neue Zeile; als benutzt gilt der Link erst bei der ersten Verbindung zum Hub. Gelingt innerhalb von 30 Minuten keine Verbindung, zeigt die Zeile **Beitritt abgelehnt**. Klicken Sie dann auf **Verlassen** und treten Sie mit einem neuen Link erneut bei.

## Berechtigungen festlegen

Ein neues Gerät folgt den **Standardberechtigungen**. Auf der Seite **Clients** im Panel ändern Sie die Berechtigungen eines Geräts oder beschränken sie auf einzelne Rechner oder Apps. Dort benennen Sie Geräte auch um, deaktivieren oder löschen sie, siehe [Clients](/de/hub/clients).

## Einem zweiten Hub beitreten

Ein Gerät kann mehreren Hubs gleichzeitig beitreten:

1. Öffnen Sie das Panel des zweiten Hubs und ändern Sie auf der Seite **Einstellungen** das Feld **Name des Hubs**. Sonst lassen sich zwei gleichnamige Hubs nicht unterscheiden.
1. Erzeugen Sie auf der Seite **Clients** des zweiten Hubs einen neuen Link und treten Sie mit den vorigen Schritten bei.

Danach hat die Seite **Hubs** eine Zeile mehr, und die Seiten **Apps**, **Dateien**, **Terminals** und **Remotedesktops** zeigen die Inhalte beider Hubs. Was das Gerät nutzen darf, legt die Seite **Clients** jedes Hubs für sich fest.

Ein Gerät tritt immer nur dem virtuellen Netzwerk eines Hubs bei. Zum Wechseln schalten Sie beim aktuellen Hub unter **Konfigurieren** **Verwenden** aus und klicken auf **Speichern**. Dann schalten Sie beim anderen Hub unter **Konfigurieren** **Verwenden** ein.

Auch die Seite **AI** auf dem Computer öffnet immer nur das Gateway eines Hubs. **Verlassen** bei einem Hub lässt den anderen Hub unverändert.
