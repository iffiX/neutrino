---
description: "Mit Neutrino Hub erreichen Sie von unterwegs auch Drucker, Router und andere Geräte ohne eigene Software. Ihre Verwaltungsseiten öffnen Sie auf Smartphone und Laptop."
---

# Geräte ohne Agent erreichen

Geräte wie Drucker und Router, auf denen sich keine Software installieren lässt, erreichen Sie auch aus einem externen Netz.

Brauchen Sie nur ihre Webseiten, versuchen Sie zuerst [Vorhandene Dienste hinzufügen](/de/deploy/services). Dort richten Sie keine Routen ein. Der Weg auf dieser Seite verbindet Ihr Gerät direkt mit dem Adressbereich, in dem der Hub steht. Von den Arten des externen Zugriffs unterstützen ihn nur [NetBird](/de/access/netbird) und [EasyTier](/de/access/easytier).

Die Routen legen Sie selbst in der Konsole von NetBird oder EasyTier fest; der Hub verwaltet sie nicht. Für Apps, Terminals, Dateien und Remotedesktops brauchen Sie keine Routen, weil diese Verbindungen über den Hub laufen.

## Voraussetzungen

Prüfen Sie diese Bedingungen:

- Der Hub ist diesem virtuellen Netzwerk beigetreten, und Ihr Gerät ist mit diesem virtuellen Netzwerk verbunden.
- Sie haben in der Konsole Ihres Kontos bei NetBird oder EasyTier Administratorrechte.
- Sie kennen den Adressbereich, den Sie erreichen möchten, zum Beispiel `192.168.1.0/24`.

Den Adressbereich finden Sie im Panel auf der Seite **Externer Zugriff** in der Karte **NetBird** unter **LAN-Routen**. Dort steht jeder Adressbereich des Computers, auf dem der Hub läuft. Ein Klick auf einen Adressbereich kopiert ihn.

![Das Feld LAN-Routen in der Karte NetBird](/guide/en/access_netbird_05_routes.webp)

## NetBird

Führen Sie die folgenden Schritte in der Konsole von NetBird aus:

1. Öffnen Sie die Konsole von NetBird und wechseln Sie zu **Networks**. Klicken Sie auf **Add Network** und geben Sie einen Namen ein.

   ![Ein Netzwerk in der Konsole von NetBird mit der Ressource home LAN](/guide/zh/deploy_without_agent_01_netbird_network.webp)

1. Klicken Sie dann auf **Add Resource** und fügen Sie unter **Address** den kopierten Adressbereich ein.

1. Klicken Sie auf **Add Policy**. Wählen Sie als Quelle die Gruppe der Clients, als Ziel diese Ressource und als Protokoll **All**. Die Gruppe der Clients steht in der Liste **Setup Keys** der Konsole in der Spalte **Groups**.

1. Klicken Sie zuletzt auf **Add Routing Peer** und wählen Sie den Hub. Klicken Sie dann auf **Submit**.

Wie jeder Schritt in der Konsole von NetBird aussieht, zeigt die offizielle Anleitung [Networks](https://docs.netbird.io/manage/networks) von NetBird.

## EasyTier

Nutzen Sie die Konsole, gehen Sie so vor:

1. Öffnen Sie die Konsole von EasyTier und wählen Sie unter **Networks** das Netzwerk des Hubs. Öffnen Sie dann **Subnet Routes**.

   ![Die Subnet Routes der Konsole von EasyTier mit einer Route über den Hub](/guide/zh/deploy_without_agent_05_easytier_subnet.webp)

1. Klicken Sie auf **Add Route** und geben Sie **Target subnet** ein. Wählen Sie den Hub als Gerät, über das die Route läuft, und klicken Sie auf **Create Route**.

1. Kehren Sie im Panel zur Karte **EasyTier** zurück. Unter **Netzwerke aus der Konsole** steht dieser Adressbereich im Feld **Subnetzrouten**.

   ![Netzwerke aus der Konsole, 192.168.1.0/24 im Feld Subnetzrouten rot markiert](/guide/en/deploy_without_agent_07_easytier_routes.webp)

Haben Sie **Manuelle Bootstrap-Peers** gewählt, gibt es keine Konsole. Haken Sie dann in der Karte unter **Freigegebene Netzwerke** den Adressbereich an und klicken Sie auf **EasyTier-Einstellungen anwenden**.

## Verbindung prüfen

1. Trennen Sie Ihr Gerät vom LAN des Hubs, zum Beispiel indem Sie das Smartphone auf mobile Daten umschalten.
1. Prüfen Sie, ob die Zeile **Virtuelles Netzwerk** im Client **Verbunden** zeigt.
1. Öffnen Sie im Browser die LAN-Adresse des Geräts. Öffnet sich die Seite, ist die Einrichtung gelungen.

Unter Android zeigt das System bei der ersten Verbindung mit dem virtuellen Netzwerk eine Abfrage zur Berechtigung; erlauben Sie sie. Die iPhone-App hat keine Zeile für das virtuelle Netzwerk. Treten Sie dem virtuellen Netzwerk dort mit der eigenen App von NetBird oder EasyTier bei.

## Verbindungsfehler beheben

Prüfen Sie bei NetBird, ob eine Policy in der Konsole diese Gruppe zulässt.

Zeigt der Client bei EasyTier dauerhaft **Verbindung wird hergestellt…**, ist er noch keinem Netzwerk zugeordnet. Ordnen Sie ihn in der Konsole einem Netzwerk zu.

Steht oben auf der Seite **Externer Zugriff** im Panel roter Text, überschneidet sich eine Route mit dem Adressbereich des Hubs, siehe [Fehlerbehebung](/de/reference/troubleshooting).

Der Hub löscht die Standardroute `0.0.0.0/0`. Fügen Sie deshalb nur konkrete Adressbereiche hinzu.

## Risiken

Dieser Verbindungsweg umgeht die Berechtigungsprüfung des Hubs. Jedes Mitglied dieses virtuellen Netzwerks erreicht jeden Port jedes Geräts in diesem Adressbereich. Schutz bietet nur die Anmeldung des Geräts selbst.
