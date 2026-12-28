---
description: "Neutrino Hub richtet NetBird für Sie ein und verbindet Smartphone, Laptop und den Rechner zu Hause. So erreichen Sie ihn unterwegs auch ohne öffentliche IP-Adresse."
---

# NetBird

NetBird ist ein Dienst für virtuelle Netzwerke. Der Hub und Ihre Geräte treten demselben NetBird-Netzwerk bei. Die Geräte verbinden sich dort mit der Adresse des Hubs.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.1.0" />

| Kontingent des kostenlosen Kontos | Wert                                               |
| --------------------------------- | -------------------------------------------------- |
| Benutzer                          | Bis zu 5                                           |
| Geräte                            | Bis zu 100                                         |
| Stand                             | 2026-12-24; maßgeblich ist die Website von NetBird |

Lassen Sie das Gerät vorher [dem Hub beitreten](/de/access/join) und schalten Sie seine Berechtigung **Virtuelles Netzwerk** ein, siehe [Clients](/de/hub/clients). Für die folgenden Schritte brauchen Sie außerdem ein Konto bei netbird.io und einen Setup-Key.

Ist nur NetBird eingeschaltet, erzeugt der Hub keine Links für die [App-Freigabe](/de/share/web_share). Möchten Sie Apps freigeben, schalten Sie zusätzlich [SakuraFrp](/de/access/sakurafrp) ein. Ein Gerät nutzt immer nur eines von NetBird, EasyTier und [Tailscale](/de/access/tailscale). Auf dem iPhone installieren Sie die eigene App von NetBird, siehe [iOS-App](/de/access/ios).

## Setup-Key anlegen

Der Hub und alle Clients teilen sich einen Setup-Key. Er muss deshalb wiederverwendbar sein, ohne Nutzungslimit. Verwenden Sie den Schlüssel von der Seite **Install NetBird** der Konsole nicht, denn er funktioniert nur einmal.

1. Öffnen Sie netbird.io, registrieren Sie sich, melden Sie sich an und öffnen Sie die Konsole.

   ![Die Seite Peers der NetBird-Konsole mit zwei Geräten](/guide/zh/access_netbird_19_console_home.webp)

1. Klicken Sie in der linken Seitenleiste auf **Settings**, öffnen Sie **Setup Keys** und klicken Sie auf **Create Key**.

   ![Die Seite Setup Keys der NetBird-Konsole, Setup Keys und Create Key rot markiert](/guide/zh/access_netbird_20_console_keys.webp)

1. Geben Sie unter **Name** einen Namen ein und schalten Sie **Make this key reusable** ein. Lassen Sie **Usage limit** leer und löschen Sie die vorgegebene 7 unter **Expires in**. Klicken Sie dann auf **Create Setup Key**.

   ![Das Formular für einen neuen Setup-Key, unter Expires in steht standardmäßig 7](/guide/zh/access_netbird_21_console_key_form.webp)

1. Kopieren Sie den Schlüssel, denn die Konsole zeigt ihn nur dieses eine Mal.

   ![Der Setup-Key ist angelegt und wird nur einmal angezeigt; der Schlüssel im Bild ist ein Beispiel](/guide/zh/access_netbird_22_console_key_once.webp)

## Den Hub dem virtuellen Netzwerk hinzufügen

1. Klicken Sie in der linken Seitenleiste des Panels auf **Externer Zugriff**. Fehlt auf der Seite die Karte **NetBird**, klicken Sie auf **Externen Zugriff hinzufügen**, haken **NetBird** an und klicken auf **Schließen**, siehe [Externer Zugriff: eine Methode wählen](/de/access/ways_in#externen-zugriff-einschalten).

1. Schalten Sie auf der Karte **NetBird** den Schalter **Aktivieren** ein und klicken Sie auf **Externen Zugriff anwenden**. Der Abschnitt **Einstellungen** erscheint. Auch **Konsole öffnen** neben der Überschrift **NetBird** öffnet die Website von NetBird.

   ![NetBird ist eingeschaltet, die Schaltfläche Externen Zugriff anwenden rot markiert](/guide/en/access_netbird_01_switch.webp "Auf Externen Zugriff anwenden klicken")
   ![Die Einstellungen von NetBird, Konsole öffnen rot markiert](/guide/en/access_netbird_02_console.webp "Auch hier öffnet sich die Website von NetBird")

1. Fügen Sie den Schlüssel in das Feld für den Setup-Key ein. Bei netbird.io lassen Sie das Feld für die Verwaltungs-URL daneben leer. Es nimmt die Adresse des NetBird-Verwaltungsservers auf und ist nur für ein selbst betriebenes NetBird gedacht. Klicken Sie dann auf **Beitreten**.

   ![Das Feld für den Setup-Key rot markiert](/guide/en/access_netbird_03_steps.webp "Schlüssel einfügen")
   ![Der Schlüssel ist eingetragen, die Schaltfläche Beitreten rot markiert](/guide/en/access_netbird_04_join.webp "Auf Beitreten klicken")

1. Warten Sie, bis das Panel **verbunden** zeigt.

   ![NetBird zeigt verbunden, in der Topologie ist ein Gerät angebunden](/guide/en/access_netbird_06_connected.webp)

Die Status bedeuten:

| Status                          | Bedeutung                                                                                                                  |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| **tritt bei**                   | Der Hub tritt mit dem Schlüssel bei                                                                                        |
| **verbunden**                   | Der Hub ist dem virtuellen Netzwerk beigetreten                                                                            |
| **Verbindung wird hergestellt** | NetBird wurde neu gestartet und verbindet sich erneut                                                                      |
| **nicht beigetreten**           | Der Hub ist nicht beigetreten, oder seine letzte Anmeldung ist abgelaufen; treten Sie mit einem neuen Schlüssel erneut bei |
| **Verwaltung nicht erreichbar** | Der Hub erreicht den Verwaltungsserver von NetBird nicht                                                                   |
| **läuft nicht**                 | NetBird läuft nicht                                                                                                        |

## Client verbinden

Der Client erhält den Setup-Key vom Hub, deshalb geben Sie auf dem Client keinen Schlüssel ein.

Öffnen Sie im Client die Seite **Hubs**. Unter der Zeile des Hubs steht **Virtuelles Netzwerk NetBird · Nicht in Verwendung**. Klicken Sie in der Zeile auf **Konfigurieren**, schalten Sie unter **Virtuelles Netzwerk** **Verwenden** ein und klicken Sie auf **Speichern**.

Unter Android zeigt das System bei der ersten Verbindung einen Dialog mit einer Verbindungsanfrage; tippen Sie auf **OK**. Zeigt die Zeile des virtuellen Netzwerks **Verbunden** und eine Adresse, steht die Verbindung.

Schalten Sie dann das WLAN aus und versuchen Sie es über Mobilfunk erneut. Die Zeile des Hubs zeigt **Verbunden · NetBird**.

![Der Dialog Konfigurieren, der Schalter Verwenden unter Virtuelles Netzwerk rot markiert](/guide/en/access_netbird_08_client_connect.webp "Verwenden einschalten")
![Die Zeile des Hubs zeigt Verbunden · NetBird, darunter das verbundene NetBird mit Adresse](/guide/en/access_netbird_09_client_connected.webp "Verbunden erscheint")

Soll der Client zu EasyTier oder Tailscale wechseln, schalten Sie unter **Konfigurieren** **Verwenden** aus und speichern. Sobald die Zeile des virtuellen Netzwerks **Nicht in Verwendung** zeigt, wählen Sie das andere Netzwerk neben **Verwenden**.

## Wartung

Der Abschnitt **Peers** listet jedes Gerät im virtuellen Netzwerk.

Der Schalter dieses virtuellen Netzwerks unter **Freigabebereich** auf der Seite **Netzwerk** ist standardmäßig eingeschaltet. Ist er aus, erreichen Geräte im virtuellen Netzwerk den Hub nicht.

**LAN-Routen** dienen dem Zugriff auf Geräte ohne installierten Agent. Fügen Sie ihre Subnetze in der NetBird-Konsole hinzu, siehe [Geräte ohne Agent erreichen](/de/deploy/without_agent).

![Der Abschnitt LAN-Routen](/guide/en/access_netbird_05_routes.webp)

Um den Schlüssel zu wechseln, klicken Sie in der Zeile **Setup-Key** auf **Ersetzen**, fügen den neuen Schlüssel ein und klicken auf **Speichern**. Um den gespeicherten Key zu löschen, klicken Sie auf **Vergessen** und im Dialog erneut auf **Vergessen**. Bis Sie einen neuen Schlüssel speichern, können Clients dem virtuellen Netzwerk nicht beitreten.

Zum Austreten klicken Sie auf **Verlassen** und im Dialog erneut auf **Verlassen**. Geräte, die den Hub nur über NetBird erreichen, verlieren dann die Verbindung. Löschen Sie danach in der Konsole unter **Peers** den alten Eintrag des Hubs.

## Den von NetBird vergebenen Adressbereich ändern

Der Hub meldet `overlay_subnet_overlap`, wenn sich der NetBird-Bereich mit einem Netzwerk dieses Rechners oder einem anderen virtuellen Netzwerk überschneidet. Wählen Sie dann in der NetBird-Konsole einen anderen Bereich. Der Hub ändert nichts an den Einstellungen bei NetBird. Ein neues Konto erhält standardmäßig ein zufälliges `/16` innerhalb von `100.64.0.0/10`.

1. Melden Sie sich mit einem Konto der Rolle owner oder admin an der NetBird-Konsole an. Nur diese beiden Rollen können den Bereich ändern.
1. Öffnen Sie **Settings** → **Networks**, geben Sie unter **Network Range** einen IPv4-Bereich ein und speichern Sie. Der kleinste Bereich ist `/28`. Er muss die vorhandenen Geräte plus die Hälfte davon aufnehmen und muss nicht in `100.64.0.0/10` liegen.
1. Nach dem Speichern erhalten alle Geräte im virtuellen Netzwerk sofort Adressen aus dem neuen Bereich. Passen Sie Regeln an anderer Stelle an, die eine alte Adresse nennen, etwa Firewall-Regeln.

Ein selbst betriebenes NetBird hat die Einstellung an derselben Stelle. Die Einzelheiten stehen in der [Dokumentation von NetBird](https://docs.netbird.io/manage/settings/networks).
