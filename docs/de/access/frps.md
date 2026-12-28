---
description: "Neutrino Hub verbindet sich mit dem frps auf Ihrem eigenen Server. So erreichen Smartphone und Laptop Ihr Zuhause auch ohne öffentliche IP, und Besucher öffnen Freigabelinks."
---

# Eigener frp-Server

Beim eigenen frp-Server erreichen Geräte den Hub über Ihr frps. frp ist ein Open-Source-Programm für Portweiterleitung, frps ist seine Serverseite. Der Hub startet frpc, meldet sich damit an Ihrem frps an und lässt frps einen TCP-Port öffnen. Über diesen Port verbinden sich die Geräte mit dem Hub.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

Der Inhalt zwischen den Geräten und dem Hub ist verschlüsselt, frps kann ihn nicht lesen. Auch Besucher aus anderen Netzen öffnen Freigabelinks. Sie brauchen einen Server mit öffentlicher Adresse, auf dem Sie Programme installieren und die Firewall ändern dürfen. Der Hub führt auf diesem Server nichts aus.

## frps auf dem Server ausführen

Die Schritte gehen von einem Linux-Server aus. frps nimmt Anmeldungen von frpc auf Port 7000 an und öffnet für den Hub den öffentlichen Port 8443.

1. Öffnen Sie die [Release-Seite von frp](https://github.com/fatedier/frp/releases), laden Sie das Archiv für das System Ihres Servers herunter und entpacken Sie es. Der Hub bringt frpc in Version 0.71.1 mit. Die folgenden Befehle nutzen diese Version für amd64. Für einen ARM-Server nehmen Sie das arm64-Archiv.

   ```bash
   curl -LO https://github.com/fatedier/frp/releases/download/v0.71.1/frp_0.71.1_linux_amd64.tar.gz
   tar -xzf frp_0.71.1_linux_amd64.tar.gz
   sudo install frp_0.71.1_linux_amd64/frps /usr/local/bin/frps
   sudo mkdir -p /etc/frp
   ```

1. Erzeugen Sie ein Token und kopieren Sie die ausgegebene Zeichenfolge. Hub und frps prüfen sich damit gegenseitig.

   ```bash
   openssl rand -hex 16
   ```

1. Legen Sie `/etc/frp/frps.toml` mit den folgenden drei Zeilen an. Ersetzen Sie `<token>` durch das Token aus dem vorigen Schritt. `allowPorts` erlaubt frpc nur, Port 8443 zu öffnen.

   ```toml
   bindPort = 7000
   auth.token = "<token>"
   allowPorts = [{ single = 8443 }]
   ```

1. Legen Sie `/etc/systemd/system/frps.service` an. Damit startet frps beim Hochfahren und startet nach jedem Beenden neu.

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

1. Starten Sie frps.

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now frps
   ```

1. Geben Sie in der Firewall des Servers und in der Sicherheitsgruppe in der Konsole Ihres Anbieters TCP 7000 und TCP 8443 frei. Nutzt der Server ufw, führen Sie diese Befehle aus.

   ```bash
   sudo ufw allow 7000/tcp
   sudo ufw allow 8443/tcp
   ```

## frps im Panel verbinden

1. Klicken Sie in der linken Seitenleiste des Panels auf **Externer Zugriff** und dann auf **Externen Zugriff hinzufügen**. Haken Sie **Eigener frp-Server** an und klicken Sie unten im Fenster auf **Schließen**.

   ![Die Liste Externen Zugriff hinzufügen, Eigener frp-Server rot markiert](/guide/en/access_frps_01_add.webp)

1. Schalten Sie auf der Karte **Eigener frp-Server** den Schalter **Aktivieren** ein und klicken Sie auf **Externen Zugriff anwenden**.

   ![Der Schalter Aktivieren auf der Karte Eigener frp-Server rot markiert](/guide/en/access_frps_02_enable.webp)

1. Unter den Karten erscheinen **Status** und **Einstellungen**. Der Status zeigt **Nicht konfiguriert**.

   ![Der Abschnitt Status zeigt Nicht konfiguriert](/guide/en/access_frps_03_status.webp)

1. Geben Sie unter **Serveradresse** den Hostnamen oder die IP-Adresse des Servers ein. Lassen Sie **Serverport** auf 7000, dem `bindPort`, und **Öffentlicher Port** auf 8443, dem Port aus `allowPorts`. Fügen Sie dann unter **Token** das Token von frps ein.

   ![Das Eingabefeld Serveradresse rot markiert](/guide/en/access_frps_10_host.webp "Serveradresse eingeben")
   ![Die Zeile Token rot markiert](/guide/en/access_frps_11_token.webp "Token einfügen")

1. Optional: Schalten Sie **TLS** ein, um die Verbindung zwischen frpc und frps mit TLS zu verschlüsseln. frps nimmt standardmäßig Verbindungen mit und ohne TLS an. Klicken Sie dann auf **Eigenen frp-Server anwenden**.

   ![Der Schalter TLS rot markiert](/guide/en/access_frps_12_tls.webp "TLS einschalten")
   ![Die Schaltfläche Eigenen frp-Server anwenden rot markiert](/guide/en/access_frps_13_apply.webp "Auf Eigenen frp-Server anwenden klicken")

1. Warten Sie, bis der Status **Verbunden** zeigt. Das Ergebnis kommt innerhalb einer Minute. **Adresse für Clients** ist die Adresse, die Geräte verwenden.

   ![Der Status zeigt Verbunden, die Adresse für Clients ist ein Beispiel](/guide/en/access_frps_14_connected.webp)

Die Status bedeuten Folgendes. Mit „Knoten“ ist Ihr frps gemeint.

| Status                                 | Bedeutung                                                                                                       |
| -------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| **Nicht konfiguriert**                 | **Serveradresse** ist noch leer                                                                                 |
| **Tresor gesperrt**                    | Der Hub kann das gespeicherte Token nicht lesen                                                                 |
| **Lokaler Port belegt**                | Ein anderes Programm belegt den lokalen Port, den der Hub für frpc reserviert                                   |
| **Verbindung wird hergestellt**        | Die erste Prüfung ist noch nicht fertig; das Ergebnis kommt innerhalb einer Minute                              |
| **Verbunden**                          | Dieser Hub ist aus anderen Netzen erreichbar                                                                    |
| **Tunnel vom Knoten abgelehnt**        | frps hat den öffentlichen Port nicht geöffnet, zum Beispiel weil er nicht in `allowPorts` steht                 |
| **Öffentlicher Port geschlossen**      | frpc läuft, aber der öffentliche Port ist von außen nicht erreichbar; prüfen Sie Firewall und Sicherheitsgruppe |
| **Anmeldung am Knoten fehlgeschlagen** | frps nimmt dieses Token nicht an                                                                                |
| **Knoten nicht erreichbar**            | Der Hub erreicht den `bindPort` von frps nicht, oder die Verbindung ist abgebrochen                             |

Bei jedem Status außer **Verbunden** zeigt der Abschnitt die letzte Ausgabezeile von frpc. Was Sie dann tun, steht unter [Fehlerbehebung](/de/reference/troubleshooting).

## Verbindung prüfen

Beigetretene Geräte erhalten diese Adresse automatisch. Schalten Sie am Smartphone das WLAN aus, öffnen Sie den Client und tippen Sie in der Zeile des Hubs auf **Details**. Zeigt unter **Pfade** die Zeile **Eigener frp-Server** den Wert **Handshake abgeschlossen**, funktioniert der Server.

![Die Pfade in den Details des Clients, die Zeile Eigener frp-Server rot markiert](/guide/en/access_frps_60_client_paths.webp)

## Wartung

- **Öffentlichen Port ändern:** Tragen Sie den neuen Port zuerst in `allowPorts` in `frps.toml` ein und starten Sie frps neu. Geben Sie den Port in der Firewall frei und ändern Sie danach im Panel **Öffentlicher Port**.
- **Token wechseln:** Ändern Sie `frps.toml` und starten Sie frps neu. Klicken Sie im Panel auf **Ersetzen**, geben Sie das neue Token ein und klicken Sie auf **Eigenen frp-Server anwenden**.
- **Pausieren:** Schalten Sie **Aktivieren** auf der Karte aus und klicken Sie auf **Externen Zugriff anwenden**. Die Einstellungen bleiben erhalten.
- **Mehrere Hubs an einem frps:** Geben Sie jedem Hub einen eigenen öffentlichen Port, etwa 8443 und 8444. Geben Sie beide als `[{ single = 8443 }, { single = 8444 }]` in `allowPorts` ein. Starten Sie frps neu und geben Sie den neuen Port frei.
