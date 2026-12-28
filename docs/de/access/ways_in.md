---
description: "Neutrino Hub richtet 11 Methoden für den externen Zugriff ein, und der Client nimmt die schnellste. So erreichen Sie Ihren Rechner zu Hause auch ohne öffentliche IP-Adresse."
---

# Externer Zugriff: eine Methode wählen

Externer Zugriff ist der Weg zum Hub, wenn Sie nicht im LAN des Hubs sind. Der Hub bietet 11 Methoden, und eine davon genügt.

Sind Smartphone und Computer im selben WLAN oder am selben Router, brauchen Sie keinen externen Zugriff. Für unterwegs wählen Sie eine Methode nach dem, was Sie bereits haben:

| Was Sie haben                                            | Methode                                                                                               |
| -------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Nichts davon, und nur Sie nutzen den Hub                 | [NetBird](/de/access/netbird), [EasyTier](/de/access/easytier) oder [Tailscale](/de/access/tailscale) |
| Nichts davon, und Sie senden Links an Besucher von außen | [SakuraFrp](/de/access/sakurafrp), [OpenFrp](/de/access/openfrp) oder [ChmlFrp](/de/access/chmlfrp)   |
| Einen eigenen VPS                                        | [Eigener frp-Server](/de/access/frps) oder [SSH-Relay](/de/access/vps)                                |
| Eine feste öffentliche Adresse am Breitbandanschluss     | [Direkt](/de/access/direct)                                                                           |
| Eine öffentliche Adresse, die sich ändert                | [DDNS](/de/access/ddns)                                                                               |
| Eine Domain bei Cloudflare                               | [Cloudflare Tunnel](/de/access/cloudflare)                                                            |

Sie können mehrere Methoden gleichzeitig einschalten, und jeder Dienst hat ein kostenloses Kontingent. Die Identitätsprüfung bei SakuraFrp kostet 1 Yuan, und DDNS und Cloudflare Tunnel brauchen eine eigene Domain.

Schalten Sie eine Methode für den externen Zugriff ein, bevor Sie einen Freigabelink erzeugen und senden. Ein bereits erzeugter Link nutzt keine Verbindung, die Sie später einschalten.

## Voraussetzungen jeder Methode

| Methode                                    | Was Sie vorbereiten                                                                                       | Können Besucher von außen Freigabelinks öffnen        |
| ------------------------------------------ | --------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| LAN                                        | Nichts                                                                                                    | Nein                                                  |
| [NetBird](/de/access/netbird)              | Ein Konto und einen wiederverwendbaren Setup-Key                                                          | Nein                                                  |
| [EasyTier](/de/access/easytier)            | Ein Konto für die Konsole oder, ohne Konto, selbst eingetragene Bootstrap-Peers                           | Nein                                                  |
| [Tailscale](/de/access/tailscale)          | Ein Konto und einen in seiner Konsole angelegten OAuth-Client mit Tag                                     | Nein                                                  |
| [Eigener frp-Server](/de/access/frps)      | Einen Server, auf dem frps läuft                                                                          | Ja                                                    |
| [SakuraFrp](/de/access/sakurafrp)          | Ein Konto, 1 Yuan für die Identitätsprüfung und einen auf der Website angelegten Tunnel                   | Ja                                                    |
| [OpenFrp](/de/access/openfrp)              | Ein Konto, eine Identitätsprüfung und einen auf der Website angelegten Tunnel                             | Ja                                                    |
| [ChmlFrp](/de/access/chmlfrp)              | Ein Konto, eine Klarnamenprüfung und einen auf der Website angelegten Tunnel                              | Ja                                                    |
| [SSH-Relay](/de/access/vps)                | Einen eigenen VPS, dessen SSH-Einstellungen Sie ändern können                                             | Ja                                                    |
| [Direkt](/de/access/direct)                | Eine öffentliche Adresse und eine Portweiterleitung am Router                                             | Ja, nachdem Sie **Externe Adresse** eingetragen haben |
| [DDNS](/de/access/ddns)                    | Eine öffentliche Adresse, eine Portweiterleitung, eine Domain und einen Schlüssel des DNS-Dienstanbieters | Ja                                                    |
| [Cloudflare Tunnel](/de/access/cloudflare) | Ein Cloudflare-Konto, eine dort verwaltete Domain und ein API-Token                                       | Nein                                                  |

Die iPhone-App hat keine Zeile für virtuelle Netzwerke. Um NetBird, EasyTier oder Tailscale auf einem iPhone zu nutzen, installieren Sie die eigene App dieses Dienstes auf dem Smartphone.

## Externen Zugriff einschalten

Jede Methode wird gleich eingeschaltet. Die folgenden Schritte nutzen OpenFrp:

1. Klicken Sie in der linken Seitenleiste des Panels auf **Externer Zugriff** und dann oben rechts auf **Externen Zugriff hinzufügen**.

   ![Die Seite Externer Zugriff, die Schaltfläche Externen Zugriff hinzufügen rot markiert](/guide/en/access_ways_in_01_page.webp)

1. Die Liste enthält alle 11 Methoden; eingeschaltete zeigen **ein**. Haken Sie die gewünschte Methode an und klicken Sie unten im Fenster auf **Schließen**. Unter der Überschrift **Methoden** erscheint ihre Karte mit ausgeschaltetem Schalter.

   ![Die Liste Externen Zugriff hinzufügen, OpenFrp angehakt und rot markiert](/guide/en/access_ways_in_02_add.webp)

1. Schalten Sie auf der Karte den Schalter **Aktivieren** ein.

   ![Der Schalter Aktivieren der Karte OpenFrp rot markiert](/guide/en/access_ways_in_04_switch.webp)

1. Klicken Sie auf **Externen Zugriff anwenden**. Erst dann wirkt die Änderung.

   ![Der Schalter ist eingeschaltet, die Schaltfläche Externen Zugriff anwenden rot markiert](/guide/en/access_ways_in_05_apply.webp)

1. Die Karte zeigt **aktiv**, und darunter erscheinen ihre Einstellungen. Fahren Sie auf der eigenen Seite der Methode fort, die die erste Tabelle verlinkt.

Zeigt eine Karte **Keine Version für diesen Rechner**, lässt sie sich nicht einschalten.

Die Einstellungen einer eingeschalteten Karte sehen Sie, wenn Sie auf die Karte selbst klicken. Um eine Methode auszuschalten, schalten Sie ihren Schalter **Aktivieren** aus und klicken auf **Externen Zugriff anwenden**. Alle eingetragenen Einstellungen bleiben erhalten.

Ein gelber Hinweis meldet dann, dass die Methode stoppt. Er nennt auch die Zahl der Online-Clients, die sie gerade nutzen. Ist die Methode aus, entfernen Sie den Haken unter **Externen Zugriff hinzufügen**, um ihre Karte von der Seite zu nehmen.

![Der gelbe Hinweis nach dem Ausschalten von NetBird, die Schaltfläche Externen Zugriff anwenden rot markiert](/guide/en/access_ways_in_03_leave.webp)

## Mehrere Methoden gleichzeitig

Sie können mehrere Methoden gleichzeitig einschalten. Beim Verbinden und bei jeder Änderung des Netzwerks probiert der Client alle Verbindungen parallel aus. Von den ersten, die sich verbinden, nimmt er die am höchsten eingestufte. Die Reihenfolge ist: LAN, dann Direkt und DDNS, die drei virtuellen Netzwerke, die vier frp-Methoden, Cloudflare Tunnel und zuletzt das SSH-Relay.

Fällt eine Verbindung aus, kann der Client eine andere nutzen.

Unter **Konfigurieren** in der Zeile des Hubs im Client können Sie Verbindungen ausschalten, die Sie nicht nutzen möchten. **Details** zeigt das letzte Ergebnis jeder Verbindung und misst auf Wunsch die Geschwindigkeit jeder einzelnen, siehe [Desktop-Client](/de/access/desktop#details).

Der Hub kann NetBird, EasyTier und Tailscale gleichzeitig betreiben. Unter **Konfigurieren** in der Zeile des Hubs im Client wählen Sie eines davon.

Intelligentes Routing gilt nur für Clients. Ein Freigabelink enthält genau eine Adresse, die beim Erzeugen feststeht. Soll eine Freigabe eine später eingeschaltete Verbindung nutzen, geben Sie die App erneut frei, siehe [App-Freigabe](/de/share/web_share).

## Adressbereiche und Routen der virtuellen Netzwerke

Ist ein virtuelles Netzwerk eingeschaltet, zeigt die Seite **Externer Zugriff** unter der Karte **Methoden** die Tabelle **Adressbereiche der virtuellen Netzwerke**. Jede Zeile nennt ein virtuelles Netzwerk mit seinem Adressbereich, dahinter **Überschneidung** oder **Keine Überschneidung**. Ein Bereich kann sich mit einem anderen virtuellen Netzwerk oder einem Netzwerk dieses Rechners überschneiden. Die Zeile nennt dann das Netzwerk und den Ort, an dem Sie den Bereich ändern:

- **NetBird:** in der NetBird-Konsole unter **Settings › Networks › Network Range**, siehe [Den von NetBird vergebenen Adressbereich ändern](/de/access/netbird#den-von-netbird-vergebenen-adressbereich-andern).
- **EasyTier im manuellen Modus:** in den EasyTier-Einstellungen mit **Anderen Bereich wählen**, siehe [EasyTier](/de/access/easytier#wartung).
- **EasyTier im Konsolenmodus:** in den Einstellungen dieses Netzwerks in der EasyTier-Konsole.
- **Tailscale:** in den Einstellungen der Tailscale-Konsole, siehe [Die von Tailscale vergebenen Adressen ändern](/de/access/tailscale#die-von-tailscale-vergebenen-adressen-andern).

![Die Tabelle Adressbereiche der virtuellen Netzwerke mit dem Bereich jedes Netzwerks und ob er sich überschneidet](/guide/en/access_ways_in_10_ranges.webp "Adressbereiche der virtuellen Netzwerke")

Ein virtuelles Netzwerk, das sich mit einem Netzwerk dieses Rechners selbst überschneidet, startet nicht. Ändern Sie den Bereich und klicken Sie danach erneut auf **Externen Zugriff anwenden**.

In den Einstellungen jedes virtuellen Netzwerks hat der Abschnitt **LAN-Routen** zusätzlich den Schalter **Versuchen, die Routen dieses virtuellen Netzwerks anzunehmen**, standardmäßig ausgeschaltet. Schalten Sie ihn ein und klicken Sie auf **LAN-Routen anwenden**.

Der Hub versucht dann, die Subnetzrouten anderer Geräte im virtuellen Netzwerk anzunehmen, und erreicht so auch die Netzwerke dieser Geräte. Der Hub nimmt alle Routen an oder keine. Überschneidet sich keine mit den Netzwerken des Hubs, nimmt er alle an. Der Abschnitt zeigt dann **Angenommene Routen**. Überschneidet sich eine, nimmt er keine an, und der Abschnitt listet die überschneidenden Routen.

Die Seite Einstellungen des Clients hat einen gleichnamigen Schalter; er legt fest, ob der Client selbst Routen annimmt, siehe [Desktop-Client](/de/access/desktop#einstellungen).

![Der Schalter Versuchen, die Routen dieses virtuellen Netzwerks anzunehmen im Abschnitt LAN-Routen rot markiert](/guide/en/access_ways_in_11_routes_switch.webp "Versuchen, die Routen dieses virtuellen Netzwerks anzunehmen")

## Kostenlose Kontingente

Für kostenlose Konten gelten diese Grenzen:

| Dienst                                     | Bandbreite und Datenvolumen                                     | Anzahl                                    | Weitere Grenzen                                                            |
| ------------------------------------------ | --------------------------------------------------------------- | ----------------------------------------- | -------------------------------------------------------------------------- |
| NetBird Cloud                              | Siehe offizielle Website                                        | Bis zu 5 Benutzer und 100 Geräte          | Siehe offizielle Website                                                   |
| EasyTier                                   | Offizielle Konsole: P2P direkt unbegrenzt, Relay 1 GB pro Monat | Bis zu 20 Geräte                          | Alle Funktionen enthalten                                                  |
| [Tailscale](/de/access/tailscale)          | Siehe offizielle Website                                        | Bis zu 6 Benutzer und 50 Geräte mit Tag   | Nur nicht kommerzielle Nutzung                                             |
| SakuraFrp                                  | 10 Mibit/s, 5 GiB pro Monat                                     | 2 Tunnel                                  | Identitätsprüfung kostet 1 Yuan                                            |
| OpenFrp                                    | 12 Mbit/s                                                       | Siehe offizielle Website                  | Identitätsprüfung nötig; kostenlose Server zu Spitzenzeiten oft überlastet |
| ChmlFrp                                    | 8 Mbit/s auf Knoten in China, 32 Mbit/s auf Knoten außerhalb    | 4 Tunnel                                  | Klarnamenprüfung nötig                                                     |
| [Cloudflare Tunnel](/de/access/cloudflare) | Siehe offizielle Website                                        | Siehe offizielle Website                  | Braucht eine bei Cloudflare verwaltete Domain                              |
| Stand                                      | 2026-12-24                                                      | Maßgeblich ist die Website jedes Dienstes |                                                                            |

Der Hub nutzt einen Tunnel. Ihr Kontingent legt der Dienst fest, den Sie nutzen. In Tailscale zählen der Hub und jeder Client je als ein Gerät mit Tag. Für Links an Besucher von außen ohne öffentliche Adresse und ohne VPS schalten Sie mindestens eine der Methoden SakuraFrp, OpenFrp oder ChmlFrp ein.
