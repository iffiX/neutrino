---
description: "Neutrino Hub richtet EasyTier für Sie ein: Smartphone und Laptop erreichen den Rechner zu Hause auch ohne öffentliche IP-Adresse."
---

# EasyTier

EasyTier ist eine Software, die Ihre Geräte zu einem virtuellen Netzwerk verbindet. Der Hub und die Geräte treten demselben virtuellen Netzwerk bei. Die Geräte verbinden sich mit der Adresse des Hubs in diesem Netzwerk. Eine öffentliche Adresse ist dafür nicht nötig.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

| Kontingent des kostenlosen Kontos | Wert                                                |
| --------------------------------- | --------------------------------------------------- |
| Funktionen                        | Alle Funktionen                                     |
| Offizielle Konsole                | P2P direkt unbegrenzt, Relay 1 GB pro Monat         |
| Geräte                            | Bis zu 20                                           |
| Stand                             | 2026-12-24; maßgeblich ist die Website von EasyTier |

EasyTier läuft in einem dieser Modi:

- **EasyTier-Konsole:** nutzt die offizielle Konsole, für die Sie ein Konto registrieren.
- **Manuelle Bootstrap-Peers:** braucht kein Konto. Sie tragen die Adresse eines Bootstrap-Peers ein, also eines Computers, der schon im virtuellen Netzwerk ist.

Lassen Sie das Gerät vorher [dem Hub beitreten](/de/access/join) und schalten Sie seine Berechtigung **Virtuelles Netzwerk** ein, siehe [Clients](/de/hub/clients). Ist nur EasyTier eingeschaltet, erzeugt der Hub keine Links für die [App-Freigabe](/de/share/web_share); möchten Sie Apps freigeben, schalten Sie zusätzlich [SakuraFrp](/de/access/sakurafrp) ein. Ein Gerät nutzt immer nur eines von [NetBird](/de/access/netbird), EasyTier und [Tailscale](/de/access/tailscale). Auf dem iPhone installieren Sie die eigene App von EasyTier.

## EasyTier einschalten

Klicken Sie in der linken Seitenleiste des Panels auf **Externer Zugriff**. Fehlt auf der Seite die Karte **EasyTier**, klicken Sie auf **Externen Zugriff hinzufügen**. Haken Sie **EasyTier** an und klicken Sie auf **Schließen**, siehe [Externer Zugriff: eine Methode wählen](/de/access/ways_in#externen-zugriff-einschalten).

Schalten Sie dann auf der Karte **EasyTier** den Schalter **Aktivieren** ein und klicken Sie auf **Externen Zugriff anwenden**. Darunter erscheint **Einstellungen** mit den Karten **EasyTier-Konsole** und **Manuelle Bootstrap-Peers**. Wählen Sie eine Karte und folgen Sie ihrem Abschnitt.

![EasyTier ist eingeschaltet, die Schaltfläche Externen Zugriff anwenden rot markiert](/guide/en/access_easytier_01_switch.webp "Auf Externen Zugriff anwenden klicken")
![Die Einstellungen von EasyTier, die Karte EasyTier-Konsole rot markiert](/guide/en/access_easytier_02_settings.webp "Eine Karte wählen")

## Die Konsole nutzen

1. Öffnen Sie im Browser console.easytier.net, registrieren Sie sich und melden Sie sich an.

1. Klicken Sie oben rechts auf **设备接入方法** (Methode zur Geräteanbindung) und wählen Sie dann unter **接入密钥** (Anbindungsschlüssel) einen Schlüssel.

   ![Die Geräteliste der EasyTier-Konsole, oben rechts die Methode zur Geräteanbindung](/guide/zh/access_easytier_30_console_devices.webp)

1. Kopieren Sie im Befehl die ganze Adresse nach `--config-server`.

1. Klicken Sie im Panel auf die Karte **EasyTier-Konsole** und fügen Sie die Adresse unter **Konsolenadresse** ein. Schalten Sie **Sicherer Modus** ein, denn die EasyTier-Konsole nutzt standardmäßig den sicheren Modus. Klicken Sie dann auf **EasyTier-Einstellungen anwenden**. Das Panel zeigt **Warten auf die Konsole**.

   ![Das Feld Konsolenadresse rot markiert](/guide/en/access_easytier_03_console.webp "Adresse einfügen")
   ![Die Adresse ist eingetragen, Sicherer Modus eingeschaltet und rot markiert](/guide/en/access_easytier_04_console_filled.webp "Sicherer Modus einschalten, dann auf EasyTier-Einstellungen anwenden klicken")

1. Legen Sie in der Konsole unter **网络** (Netzwerke) ein Netzwerk an und ordnen Sie den Hub diesem Netzwerk zu.

   ![Der Dialog der Konsole zum Anlegen eines Netzwerks](/guide/zh/access_easytier_31_console_network.webp "Netzwerk anlegen")
   ![Der Dialog der Konsole zum Zuordnen von Geräten mit den verfügbaren Geräten](/guide/zh/access_easytier_32_console_attach.webp "Den Hub dem Netzwerk zuordnen")

1. Das Panel zeigt zuerst **noch keine Peers** und, sobald sich ein anderes Gerät verbindet, **verbunden**. **Netzwerke aus der Konsole** listet jedes Netzwerk.

   ![EasyTier zeigt verbunden, in der Topologie ist ein Gerät angebunden](/guide/en/access_easytier_08_connected.webp)

Schalten Sie auf einem Client zum ersten Mal **Verwenden** ein und speichern, zeigt die Zeile des virtuellen Netzwerks unter dem Hub **Verbindung wird hergestellt**. Darunter steht **Dieser Computer ist bei der Konsole registriert. Ihn dort einem Netzwerk zuordnen.** Ordnen Sie dann auch diesen Client in der Konsole demselben Netzwerk zu, und die Zeile zeigt **Verbunden** und eine Adresse.

## Manuelle Bootstrap-Peers nutzen

1. Klicken Sie auf die Karte **Manuelle Bootstrap-Peers** und dann neben **Einstellungen** auf **Erzeugen**. Der Hub füllt **Netzwerkname**, **Passwort des Netzwerks** und **Adresse dieses Rechners** automatisch aus.

   Geben Sie unter **Bootstrap-Peers** die Adresse eines Computers ein, der schon im virtuellen Netzwerk ist. Sie beginnt mit `tcp://`, `udp://`, `ws://`, `wss://` oder `quic://`. Klicken Sie dann auf **Hinzufügen**. Solange kein Peer eingetragen ist, bleibt die Schaltfläche zum Anwenden grau.

   ![Die Einstellungen für manuelle Bootstrap-Peers, die Schaltfläche Erzeugen rot markiert](/guide/en/access_easytier_05_generate.webp "Auf Erzeugen klicken")
   ![Ein Bootstrap-Peer ist eingetragen, die Schaltfläche Hinzufügen rot markiert](/guide/en/access_easytier_06_manual.webp "Bootstrap-Peer eintragen, auf Hinzufügen klicken")

1. Klicken Sie auf **EasyTier-Einstellungen anwenden**.

Ist noch kein anderer Computer im virtuellen Netzwerk, führen Sie den zweiten Befehl unter **Befehle für einen anderen Rechner** auf einem Computer mit öffentlicher Adresse aus. Dieser Computer wird dann zum Bootstrap-Peer. Andere Computer treten mit dem ersten Befehl bei. **Mit Netzwerkpasswort kopieren** kopiert den Befehl mit dem echten Passwort.

Ein neues Passwort entspricht einem neuen virtuellen Netzwerk. Andere Computer bleiben im alten Netzwerk, bis auch ihr Passwort geändert ist.

## Client verbinden

Der Client erhält seine EasyTier-Einstellungen vom Hub, deshalb geben Sie auf dem Client nichts ein.

Öffnen Sie im Client die Seite **Hubs**. Unter der Zeile des Hubs steht **Virtuelles Netzwerk EasyTier · Nicht in Verwendung**.

1. Klicken Sie in der Zeile auf **Konfigurieren**, schalten Sie unter **Virtuelles Netzwerk** **Verwenden** ein und klicken Sie auf **Speichern**.

   ![Der Dialog Konfigurieren, der Schalter Verwenden unter Virtuelles Netzwerk rot markiert](/guide/en/access_easytier_08_client_connect.webp)

1. Unter Android zeigt das System bei der ersten Verbindung einen Dialog mit einer Verbindungsanfrage; tippen Sie auf **OK**.

1. Zeigt die Zeile des virtuellen Netzwerks EasyTier als **Verbunden** mit einer Adresse, steht die Verbindung. Unter Android zeigt die Zeile zuerst **Virtuelles Netzwerk · Nicht in Verwendung · EasyTier** und danach **Verbunden**, die Adresse und EasyTier.

   ![Unter der Zeile des Hubs steht das verbundene virtuelle Netzwerk EasyTier mit Adresse](/guide/en/access_easytier_09_client_connected.webp)

Soll der Client zu NetBird oder Tailscale wechseln, schalten Sie unter **Konfigurieren** **Verwenden** aus und speichern. Sobald die Zeile des virtuellen Netzwerks **Nicht in Verwendung** zeigt, wählen Sie das andere Netzwerk neben **Verwenden**. Ein Gerät tritt immer nur dem virtuellen Netzwerk eines Hubs bei.

## Wartung

Der Abschnitt **Peers** listet jedes Gerät im virtuellen Netzwerk, und **Topologie** zeigt, wie sie verbunden sind.

![Der Abschnitt Peers mit dem beigetretenen Laptop](/guide/en/access_easytier_07_nodes.webp)

Um **Passwort des Netzwerks** oder **Konsolenadresse** zu ändern, klicken Sie in der jeweiligen Zeile auf **Ersetzen**. Geben Sie den neuen Wert ein und klicken Sie auf **EasyTier-Einstellungen anwenden**. Zum Löschen klicken Sie auf **Vergessen** und im Dialog erneut auf **Vergessen**. Bis Sie wieder einen Wert speichern, stoppt EasyTier.

Ein im manuellen Modus neu angelegtes EasyTier-Netzwerk erhält einen zufälligen Adressbereich `/24` aus `10.0.0.0/8`, abseits der Bereiche, die Heimrouter oft nutzen. Zeigt die Tabelle **Adressbereiche der virtuellen Netzwerke** eine Überschneidung mit einem anderen Netzwerk, klicken Sie in den EasyTier-Einstellungen auf **Anderen Bereich wählen**. Bestätigen Sie im Dialog. Jeder Rechner erhält eine neue Adresse, und verbundene Rechner trennen sich kurz. Im Konsolenmodus ändern Sie den Bereich in der EasyTier-Konsole.

![Die Schaltfläche Anderen Bereich wählen in den EasyTier-Einstellungen rot markiert](/guide/en/access_easytier_12_rotate.webp "Auf Anderen Bereich wählen klicken")

Beim Wechsel des Modus startet EasyTier neu, und Verbindungen darüber brechen kurz ab. Relay-Datenverkehr über die Server von EasyTier zählt zum Kontingent der Konsole.

Der Schalter dieses virtuellen Netzwerks unter **Freigabebereich** auf der Seite **Netzwerk** ist standardmäßig eingeschaltet. Ist er aus, erreichen Geräte im virtuellen Netzwerk den Hub nicht.

Wie Sie Geräte im LAN ohne installierten Agent erreichen, steht unter [Geräte ohne Agent erreichen](/de/deploy/without_agent).
