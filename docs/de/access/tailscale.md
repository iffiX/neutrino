---
description: "Neutrino Hub richtet Tailscale für Sie ein: Smartphone und Laptop erreichen den Rechner zu Hause auch ohne öffentliche IP-Adresse, eingeschaltet mit einem OAuth-Client im Panel."
---

# Tailscale

Tailscale ist ein Dienst für virtuelle Netzwerke, und sein Netzwerk heißt Tailnet. Der Hub tritt dem Tailnet mit einem OAuth-Client bei, den Sie in der Tailscale-Konsole anlegen. Die Clients verbinden sich mit der Adresse des Hubs im Tailnet.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| Kontingent des kostenlosen Kontos | Wert                                                 |
| --------------------------------- | ---------------------------------------------------- |
| Benutzer                          | Bis zu 6                                             |
| Geräte mit Tag                    | Bis zu 50; der Hub und jeder Client zählen je als 1  |
| Nutzung                           | Nur nicht kommerziell                                |
| Stand                             | 2026-12-24; maßgeblich ist die Website von Tailscale |

Lassen Sie das Gerät vorher [dem Hub beitreten](/de/access/join) und schalten Sie seine Berechtigung **Virtuelles Netzwerk** ein, siehe [Clients](/de/hub/clients). Clients brauchen kein Tailscale-Konto.

Ist nur Tailscale eingeschaltet, erzeugt der Hub keine Links für die [App-Freigabe](/de/share/web_share). Ein Gerät nutzt immer nur eines von [NetBird](/de/access/netbird), [EasyTier](/de/access/easytier) und Tailscale. Auf dem iPhone installieren Sie die eigene App von Tailscale, siehe [iOS-App](/de/access/ios).

## Den Tag in die Richtlinie eintragen

Der Hub und jeder Client treten dem Tailnet mit einem Tag bei, auf dieser Seite `tag:neutrino`. Der Tag muss zuerst in der Richtliniendatei des Tailnets stehen.

1. Öffnen Sie [Tailscale](https://login.tailscale.com/), registrieren Sie sich, melden Sie sich an und öffnen Sie die Konsole.

1. Klicken Sie in der linken Seitenleiste auf **Access controls** und dann auf **JSON editor**. Fügen Sie unter der ersten Zeile `{` diese Zeile ein und klicken Sie auf **Save**.

   ```json
   "tagOwners": {"tag:neutrino": ["autogroup:admin"]},
   ```

   ![Der JSON editor, die neue Zeile tagOwners und die Schaltfläche Save rot markiert](/guide/en/access_tailscale_10_policy.webp)

   Enthält die Datei bereits `tagOwners`, fügen Sie kein zweites `tagOwners` hinzu. Ergänzen Sie stattdessen im vorhandenen `tagOwners` diesen Eintrag.

   ```json
   "tag:neutrino": ["autogroup:admin"]
   ```

## OAuth-Client anlegen

1. Klicken Sie in der linken Seitenleiste auf **Settings**, dann auf **Trust credentials** und danach auf **+ Credential**.

   ![Die Seite Trust credentials, die Schaltfläche Credential rot markiert](/guide/en/access_tailscale_11_trust.webp)

1. Wählen Sie **OAuth**. Geben Sie unter **Description** einen Namen ein, zum Beispiel `neutrino`, und klicken Sie auf **Continue**.

   ![Die Seite New credential, OAuth und Continue rot markiert](/guide/en/access_tailscale_12_new.webp)

1. Suchen Sie unter **Keys** den Eintrag **Auth Keys** und haken Sie **Write** an. Wählen Sie in seinem Feld **Tags** den Tag `tag:neutrino`. Haken Sie keine weiteren Berechtigungen an.

   ![Unter Auth Keys ist Write angehakt, unter Tags ist tag:neutrino gewählt](/guide/en/access_tailscale_13_scope.webp)

1. Klicken Sie unten auf der Seite auf **Generate credential**.

   ![Die Schaltfläche Generate credential rot markiert](/guide/en/access_tailscale_14_generate.webp)

1. Der Dialog zeigt **Client ID** und **Client secret**. Kopieren Sie beide, denn der geheime Schlüssel erscheint nur dieses eine Mal vollständig. Klicken Sie dann auf **Done**.

   ![Der Dialog Credential created, Client-ID und geheimer Schlüssel geschwärzt](/guide/en/access_tailscale_15_created.webp)

## Den Hub dem Tailnet hinzufügen

1. Klicken Sie in der linken Seitenleiste des Panels auf **Externer Zugriff** und dann auf **Externen Zugriff hinzufügen**. Haken Sie **Tailscale** an und klicken Sie unten im Dialog auf **Schließen**.

   ![Die Liste Externen Zugriff hinzufügen, Tailscale rot markiert](/guide/en/access_tailscale_01_add.webp)

1. Schalten Sie auf der Karte **Tailscale** den Schalter **Aktivieren** ein und klicken Sie auf **Externen Zugriff anwenden**. Der Abschnitt **Einstellungen** erscheint.

   ![Der Schalter Aktivieren der Karte Tailscale rot markiert](/guide/en/access_tailscale_02_enable.webp)

1. Geben Sie unter **Einstellungen** bei **Client-ID** die Client-ID und bei **Tag** den Tag `tag:neutrino` ein. Geben Sie bei **Geheimer Clientschlüssel** den geheimen Schlüssel ein. Klicken Sie dann auf **OAuth-Client speichern**. Der Hub prüft den Client bei Tailscale, speichert ihn und tritt dem Tailnet bei.

   ![Die ausgefüllten Einstellungen, die Schaltfläche OAuth-Client speichern rot markiert; die Werte im Bild sind Beispiele](/guide/en/access_tailscale_03_oauth.webp)

1. Warten Sie, bis neben der Überschrift **Tailscale** **verbunden** steht. **Topologie** zeigt den Hub, die Geräte im Tailnet und das LAN.

   ![Tailscale zeigt verbunden, in der Topologie sind zwei Geräte angebunden](/guide/en/access_tailscale_04_connected.webp)

Die Status bedeuten:

| Status                                | Bedeutung                                                                                       |
| ------------------------------------- | ----------------------------------------------------------------------------------------------- |
| **nicht verbunden**                   | Die Karte Tailscale ist ausgeschaltet                                                           |
| **nicht beigetreten**                 | Der Hub ist dem Tailnet nicht beigetreten und hat keinen vollständigen OAuth-Client gespeichert |
| **Tresor gesperrt**                   | Der Hub kann den geheimen Clientschlüssel nicht lesen                                           |
| **Verbindung wird hergestellt**       | Der Hub tritt gerade bei und hat noch keine Adresse                                             |
| **verbunden**                         | Der Hub ist dem Tailnet beigetreten                                                             |
| **OAuth-Client abgelehnt**            | Tailscale akzeptiert diese Client-ID oder diesen geheimen Schlüssel nicht                       |
| **Tag nicht zulässig**                | Dieser OAuth-Client darf den eingetragenen Tag nicht vergeben                                   |
| **Steuerungsserver nicht erreichbar** | Der Hub erreicht Tailscale nicht                                                                |

Erscheint **Tag nicht zulässig**, prüfen Sie, ob der Tag an drei Stellen gleich lautet: in der Richtliniendatei, unter **Tags** des OAuth-Clients und unter **Tag** im Panel.

## Client verbinden

Auf dem Client geben Sie keinen Schlüssel ein. Nutzt ein Client Tailscale zum ersten Mal, erzeugt der Hub mit dem OAuth-Client einen Einmalschlüssel für ihn.

Öffnen Sie im Client die Seite **Hubs**. Unter der Zeile des Hubs steht **Virtuelles Netzwerk Tailscale · Nicht in Verwendung**. Klicken Sie in der Zeile auf **Konfigurieren**, schalten Sie unter **Virtuelles Netzwerk** **Verwenden** ein und klicken Sie auf **Speichern**. Unter Android zeigt das System bei der ersten Verbindung einen Dialog mit einer Verbindungsanfrage; tippen Sie auf **OK**.

![Der Dialog Konfigurieren, der Schalter Verwenden unter Virtuelles Netzwerk rot markiert](/guide/en/access_tailscale_08_client_connect.webp "Verwenden einschalten")
![Die Zeile des Hubs zeigt Verbunden · Tailscale, darunter das verbundene Tailscale mit Adresse](/guide/en/access_tailscale_09_client_connected.webp "Verbunden erscheint")

Zeigt die Zeile des virtuellen Netzwerks **Verbunden** und eine Adresse, steht die Verbindung. Auf der Seite **Machines** der Tailscale-Konsole erscheint jeder Client neben dem Hub.

Soll der Client zu NetBird oder EasyTier wechseln, schalten Sie unter **Konfigurieren** **Verwenden** aus und speichern. Sobald die Zeile des virtuellen Netzwerks **Nicht in Verwendung** zeigt, wählen Sie das andere Netzwerk neben **Verwenden**.

## Wartung

Der Abschnitt **Peers** listet jedes Gerät im Tailnet.

Der Schalter dieses virtuellen Netzwerks unter **Freigabebereich** auf der Seite **Netzwerk** ist standardmäßig eingeschaltet. Ist er aus, erreichen Geräte im Tailnet den Hub nicht.

Der Abschnitt **LAN-Routen** listet die Subnetze, in denen sich der Hub befindet. Damit Geräte im Tailnet diese Subnetze erreichen, genehmigen Sie jedes Subnetz in der Konsole. Öffnen Sie dazu unter **Machines** das Menü des Hubs und wählen Sie **Edit route settings**. Die Schritte stehen unter [Geräte ohne Agent erreichen](/de/deploy/without_agent).

![Der Abschnitt LAN-Routen](/guide/en/access_tailscale_05_routes.webp)

Um den geheimen Schlüssel zu wechseln, klicken Sie in der Zeile **Geheimer Clientschlüssel** auf **Ersetzen**, fügen den neuen Schlüssel ein und klicken auf **OAuth-Client speichern**. Um den gespeicherten Schlüssel zu löschen, klicken Sie auf **Vergessen** und im Dialog erneut auf **Vergessen**. Der Hub bleibt im Tailnet. Neue Clients können erst wieder beitreten, wenn Sie einen neuen Schlüssel speichern.

Zum Austreten klicken Sie auf **Verlassen** und im Dialog erneut auf **Verlassen**. Der Hub verlässt das Tailnet und löscht den OAuth-Client. Geräte, die den Hub nur über Tailscale erreichen, verlieren dann die Verbindung. Löschen Sie danach in der Konsole unter **Machines** den alten Eintrag des Hubs.

## Die von Tailscale vergebenen Adressen ändern

Der Hub meldet `overlay_subnet_overlap`, wenn sich die Tailscale-Adresse mit einem Netzwerk dieses Rechners oder einem anderen virtuellen Netzwerk überschneidet. Geben Sie dem Hub dann in der Tailscale-Konsole eine andere Adresse. Der Hub ändert nichts an den Einstellungen bei Tailscale. Die Adressen von Tailscale liegen in `100.64.0.0/10`, ebenso die von NetBird.

1. Melden Sie sich mit einem Administratorkonto an der Tailscale-Konsole an und öffnen Sie die Seite **Machines**.
1. Öffnen Sie das Menü der Zeile des Hubs, wählen Sie den Eintrag zum Ändern der IPv4-Adresse, geben Sie eine Adresse aus `100.64.0.0/10` ein, die sich mit nichts überschneidet, und speichern Sie.
1. Warten Sie im Panel, bis neben der Überschrift **Tailscale** wieder **verbunden** steht.

Sollen alle künftig beitretenden Geräte ihre Adressen aus einem kleineren Bereich erhalten, setzen Sie in der Richtliniendatei unter `nodeAttrs` den Eintrag `ipPool`. Die Einzelheiten stehen in der [Dokumentation von Tailscale](https://tailscale.com/kb/1304/ip-pool).
