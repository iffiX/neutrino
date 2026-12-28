---
description: "Neutrino Hub richtet SakuraFrp für Sie ein. Smartphone und Laptop erreichen Ihr Zuhause auch ohne öffentliche IP. Geben Sie dazu im Panel Ihren Zugriffsschlüssel ein."
---

# SakuraFrp

SakuraFrp ist ein Tunneldienst eines Drittanbieters. Der Hub startet frpc und verbindet sich mit einem Knoten von SakuraFrp. Der Knoten leitet einen öffentlichen Port an den Verbindungsport des Hubs weiter. Der Inhalt zwischen den Geräten und dem Hub ist verschlüsselt, der Knoten kann ihn nicht lesen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

| Kontingent des kostenlosen Kontos | Wert                                                 |
| --------------------------------- | ---------------------------------------------------- |
| Tunnel                            | 2, davon nutzt der Hub 1                             |
| Bandbreite                        | 10 Mibit/s                                           |
| Datenvolumen                      | 5 GiB pro Monat                                      |
| Stand                             | 2026-12-24; maßgeblich ist die Website von SakuraFrp |

## Konto registrieren

1. Öffnen Sie [SakuraFrp](https://www.natfrp.com/) und registrieren Sie ein Konto.

1. Schließen Sie auf der Website die Identitätsprüfung ab. Sie kostet 1 Yuan.

1. Kopieren Sie auf der Website Ihren **访问密钥** (Zugriffsschlüssel).

## Zugriffsschlüssel speichern

1. Klicken Sie in der linken Seitenleiste des Panels auf **Externer Zugriff**. Fehlt die Karte **SakuraFrp**, klicken Sie auf **Externen Zugriff hinzufügen**, haken Sie **SakuraFrp** an und klicken Sie auf **Schließen**, siehe [Externer Zugriff: eine Methode wählen](/de/access/ways_in#externen-zugriff-einschalten).

1. Schalten Sie auf der Karte **SakuraFrp** den Schalter **Aktivieren** ein und klicken Sie auf **Externen Zugriff anwenden**. Der Abschnitt **Status** erscheint und zeigt **Nicht angemeldet**.

   ![Der Abschnitt Status zeigt Nicht angemeldet](/guide/en/access_sakurafrp_01_status.webp)

1. Fügen Sie im Abschnitt **Konto** den Schlüssel unter **Zugriffsschlüssel** ein und klicken Sie auf **Zugriffsschlüssel speichern**. Der Hub prüft den Schlüssel bei SakuraFrp. Nach erfolgreicher Prüfung wechselt der Status zu **Aktiviert, nicht verbunden**.

   ![Das Eingabefeld Zugriffsschlüssel rot markiert](/guide/en/access_sakurafrp_02_key.webp "Schlüssel einfügen")
   ![Der Schlüssel ist eingetragen, die Schaltfläche Zugriffsschlüssel speichern rot markiert](/guide/en/access_sakurafrp_03_save.webp "Auf Zugriffsschlüssel speichern klicken")

## Tunnel erstellen

1. Notieren Sie den Verbindungsport. Er steht auf der Seite **Netzwerk** des Panels im Abschnitt **Ports** und ist standardmäßig 8443.

1. Nach dem Speichern des Schlüssels zeigt das Panel den Abschnitt **Tunnel**. Ist die Liste leer, klicken Sie auf **Konsole von SakuraFrp öffnen**.

1. Klicken Sie in der Tunnelliste auf der Website von SakuraFrp auf **创建隧道** (Tunnel erstellen) und wählen Sie zuerst einen Knoten. Beim Knoten muss die erzwungene Zugriffsauthentifizierung ausgeschaltet sein. Das Bild zeigt 日本 1 (Japan 1). Wählen Sie einen Knoten nahe dem Ort, an dem Sie sich meistens aufhalten.

   ![Die Knotenliste, Japan 1 rot markiert](/guide/zh/access_sakurafrp_12_node.webp)

1. Wählen Sie als Tunneltyp **TCP 隧道** (TCP-Tunnel). Geben Sie unter **隧道名** (Tunnelname) einen Namen ein, zum Beispiel `neutrino`, und unter **本地端口** (Lokaler Port) den Verbindungsport. Lassen Sie **本地 IP** (Lokale IP) und **访问密码** (Zugangspasswort) leer und klicken Sie auf **创建** (Erstellen).

   ![Das ausgefüllte Formular zum Erstellen eines Tunnels, lokaler Port und die Schaltfläche Erstellen rot markiert](/guide/zh/access_sakurafrp_14_form.webp)

1. Wechseln Sie zurück ins Panel und klicken Sie im Abschnitt **Tunnel** auf **Aktualisieren**. Die Liste zeigt nur nutzbare Tunnel. Jede Zeile zeigt Tunnelname, Knoten, **Region** und **Latenz**.

   ![Der Abschnitt Tunnel im Panel, die Zeile neutrino rot markiert](/guide/en/access_sakurafrp_20_tunnels.webp)

1. Wählen Sie diesen Tunnel aus und klicken Sie auf **Tunnel anwenden**.

   ![neutrino ist ausgewählt, die Schaltfläche Tunnel anwenden rot markiert](/guide/en/access_sakurafrp_21_apply.webp)

1. Warten Sie, bis der Status **Verbunden** zeigt. Das Ergebnis erscheint innerhalb einer Minute.

   ![Der Status zeigt Verbunden, die Adresse für Clients ist ein Beispiel](/guide/en/access_sakurafrp_22_connected.webp)

Die Status bedeuten Folgendes.

| Status                                 | Bedeutung                                                                                               |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| **Nicht angemeldet**                   | Der Hub hat keinen Zugriffsschlüssel gespeichert                                                        |
| **Tresor gesperrt**                    | Der Hub kann den Schlüssel nicht lesen                                                                  |
| **Aktiviert, nicht verbunden**         | Der Schlüssel ist gespeichert, und es ist noch kein Tunnel gewählt                                      |
| **Verbindung wird hergestellt**        | Die erste Prüfung ist noch nicht fertig; das Ergebnis erscheint innerhalb einer Minute                  |
| **Verbunden**                          | Dieser Hub ist aus anderen Netzen erreichbar                                                            |
| **Lokaler Port belegt**                | Ein anderes Programm belegt den lokalen Port, den der Hub für frpc reserviert                           |
| **Tunnelkonfiguration nicht abrufbar** | Der Tunnel ist gelöscht, der Schlüssel ist abgelaufen, oder SakuraFrp hat keine Konfiguration geliefert |
| **Tunnel vom Knoten abgelehnt**        | Ein anderer Tunnel nutzt den öffentlichen Port, oder der Tunnel ist bei SakuraFrp abgeschaltet          |
| **Öffentlicher Port geschlossen**      | Der Tunnel läuft, ist aber von außen nicht erreichbar                                                   |
| **Anmeldung am Knoten fehlgeschlagen** | Der Knoten lehnt dieses Konto ab                                                                        |
| **Knoten nicht erreichbar**            | Der Hub erreicht den Knoten nicht, oder die Verbindung ist abgebrochen                                  |

## Verbindung prüfen

Beigetretene Geräte erhalten diese Adresse automatisch, Sie müssen sie also nicht erneut beitreten lassen. Schalten Sie am Smartphone das WLAN aus und öffnen Sie den Client über das Mobilfunknetz. Zeigt die Zeile des Hubs **Verbunden · SakuraFrp**, funktioniert der Tunnel.

![Die Zeile des Hubs zeigt Verbunden und SakuraFrp](/guide/en/access_sakurafrp_09_client_connected.webp)

## Wartung

- **Tunnel wechseln oder Karte abschalten:** Clients, die über diesen Tunnel verbunden sind, werden getrennt. Ist ein anderer externer Zugriff eingeschaltet, verbinden sich die Clients automatisch neu.
- **Verbindungsport ändern:** Haben Sie ihn auf der Seite **Netzwerk** geändert, ändern Sie in der Konsole von SakuraFrp den lokalen Port und klicken Sie im Panel auf **Aktualisieren** und **Tunnel anwenden**.
- **Pausieren:** Schalten Sie auf der Karte den Schalter **Aktivieren** aus. Konto und Tunnel bleiben erhalten.
- **Zugriffsschlüssel wechseln:** Klicken Sie in der Zeile **Zugriffsschlüssel** auf **Ersetzen**, fügen Sie den neuen Schlüssel ein und klicken Sie auf **Zugriffsschlüssel speichern**.
- **Dieses Konto nicht mehr nutzen:** Klicken Sie in der Zeile **Zugriffsschlüssel** auf **Vergessen** und im Dialog erneut auf **Vergessen**. Der Tunnel stoppt. Clients, die über SakuraFrp verbunden sind, werden getrennt.
