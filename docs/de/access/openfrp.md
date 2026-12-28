---
description: "Neutrino Hub richtet OpenFrp für Sie ein. Smartphone und Laptop erreichen Ihr Zuhause auch ohne öffentliche IP. Melden Sie sich dazu im Panel bei OpenFrp an."
---

# OpenFrp

OpenFrp ist ein Tunneldienst eines Drittanbieters. Der Hub startet frpc und verbindet sich mit einem Knoten von OpenFrp. Der Knoten leitet einen öffentlichen Port an den Verbindungsport des Hubs weiter. Der Inhalt zwischen den Geräten und dem Hub ist verschlüsselt, der Knoten kann ihn nicht lesen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

| Kontingent des kostenlosen Kontos | Wert                                               |
| --------------------------------- | -------------------------------------------------- |
| Bandbreite                        | 12 Mbit/s                                          |
| Kostenlose Server                 | Zu Spitzenzeiten oft überlastet                    |
| Stand                             | 2026-12-24; maßgeblich ist die Website von OpenFrp |

## Konto registrieren

1. Öffnen Sie [OpenFrp](https://www.openfrp.net/) und registrieren Sie ein Konto.

1. Schließen Sie auf der Website die Personenprüfung ab.

## Im Panel anmelden

1. Klicken Sie in der linken Seitenleiste des Panels auf **Externer Zugriff**. Fehlt die Karte **OpenFrp**, klicken Sie auf **Externen Zugriff hinzufügen**, haken Sie **OpenFrp** an und klicken Sie auf **Schließen**, siehe [Externer Zugriff: eine Methode wählen](/de/access/ways_in#externen-zugriff-einschalten).

1. Schalten Sie auf der Karte **OpenFrp** den Schalter **Aktivieren** ein und klicken Sie auf **Externen Zugriff anwenden**. Der Abschnitt **Status** erscheint und zeigt **Nicht angemeldet**.

   ![Der Abschnitt Status zeigt Nicht angemeldet](/guide/en/access_openfrp_01_status.webp)

1. Klicken Sie im Abschnitt **Konto** auf **Anmelden**. Der Browser öffnet einen neuen Tab. Unter **Konto** stehen immer die zwei Zeilen **Verwendet die OpenFrp OPENAPI** und **Dieses Projekt wird von seiner Community entwickelt. OpenFrp bietet technischen Support nur bei Problemen mit Knoten.** Die Bedingungen von OpenFrp verlangen sie.

   ![Der Abschnitt Konto, die Schaltfläche Anmelden rot markiert](/guide/en/access_openfrp_02_login.webp)

1. Melden Sie sich im Tab bei OpenFrp an und bestätigen Sie innerhalb von 5 Minuten. Das Panel zeigt währenddessen **Die Anmeldung auf der Seite von OpenFrp bestätigen.** Ist der Tab geschlossen, klicken Sie auf **Anmeldeseite erneut öffnen**.

1. Nach der Anmeldung wird aus **Anmelden** die Schaltfläche **Abmelden**, und der Status wechselt zu **Aktiviert, nicht verbunden**.

   ![Der Abschnitt Konto, die Schaltfläche Abmelden rot markiert](/guide/en/access_openfrp_04_signed_in.webp)

Eine Anmeldung gilt höchstens 30 Tage. Danach zeigt das Panel **Die Anmeldung ist abgelaufen. Der Tunnel läuft weiter; zum Wechseln des Tunnels erneut anmelden.**

## Tunnel erstellen

1. Notieren Sie den Verbindungsport. Er steht auf der Seite **Netzwerk** des Panels im Abschnitt **Ports** und ist standardmäßig 8443.

1. Nach der Anmeldung zeigt das Panel den Abschnitt **Tunnel**. Ist die Liste leer, klicken Sie auf **Konsole von OpenFrp öffnen**.

1. Klicken Sie in der Konsole von OpenFrp links auf **创建隧道** (Tunnel erstellen) und wählen Sie einen Knoten. Entfernen Sie die Haken bei **满载** (Voll) und **无权限** (Keine Berechtigung), damit die Liste nur nutzbare Knoten zeigt. Das Bild zeigt 韩国-春川 (Korea-Chuncheon) aus der Gruppe für das Ausland. Wählen Sie einen Knoten nahe dem Ort, an dem Sie sich meistens aufhalten.

   ![Die Knotenliste beim Erstellen eines Tunnels, Korea-Chuncheon rot markiert](/guide/zh/access_openfrp_12_node.webp)

   Manche Knoten verwerfen verschlüsselten Datenverkehr, und der Hub kann sich dann nicht verbinden. Zeigt der Status in diesem Fall **Öffentlicher Port geschlossen**, erstellen Sie den Tunnel auf einem anderen Knoten neu.

1. Geben Sie unter **隧道名称** (Tunnelname) einen Namen ein, zum Beispiel `neutrino`, und lassen Sie **隧道类型** (Tunneltyp) auf **TCP**. Lassen Sie **本地地址** (Lokale Adresse) auf `127.0.0.1`, geben Sie unter **本地端口** (Lokaler Port) den Verbindungsport ein und erzeugen Sie **远程端口** (Entfernter Port) mit der Schaltfläche rechts davon.

   Klappen Sie **高级配置** (Erweiterte Konfiguration) auf, prüfen Sie, ob **自动 TLS** (Automatisches TLS) auf **关闭** (Aus) steht, und klicken Sie auf **创建** (Erstellen).

   ![Das ausgefüllte Formular zum Erstellen eines Tunnels, lokaler Port, automatisches TLS und die Schaltfläche Erstellen rot markiert](/guide/zh/access_openfrp_14_form.webp)

1. Wechseln Sie zurück ins Panel und klicken Sie im Abschnitt **Tunnel** auf **Aktualisieren**. Die Liste zeigt nur nutzbare Tunnel. Jede Zeile zeigt Tunnelname, Knoten, **Region** und **Latenz**.

   ![Der Abschnitt Tunnel im Panel, die Zeile neutrino rot markiert](/guide/en/access_openfrp_20_tunnels.webp)

1. Wählen Sie diesen Tunnel aus und klicken Sie auf **Tunnel anwenden**.

   ![neutrino ist ausgewählt, die Schaltfläche Tunnel anwenden rot markiert](/guide/en/access_openfrp_21_apply.webp)

1. Warten Sie, bis der Status **Verbunden** zeigt. Das Ergebnis erscheint innerhalb einer Minute.

   ![Der Status zeigt Verbunden, die Adresse für Clients ist ein Beispiel](/guide/en/access_openfrp_22_connected.webp)

Die Status bedeuten Folgendes.

| Status                                 | Bedeutung                                                                                                                                                             |
| -------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Nicht angemeldet**                   | Sie haben sich noch nicht bei OpenFrp angemeldet                                                                                                                      |
| **Tresor gesperrt**                    | Der Hub kann die Anmeldedaten nicht lesen                                                                                                                             |
| **Aktiviert, nicht verbunden**         | Sie sind angemeldet, und es ist noch kein Tunnel gewählt                                                                                                              |
| **Verbindung wird hergestellt**        | Die erste Prüfung ist noch nicht fertig; das Ergebnis erscheint innerhalb einer Minute                                                                                |
| **Verbunden**                          | Dieser Hub ist aus anderen Netzen erreichbar                                                                                                                          |
| **Lokaler Port belegt**                | Ein anderes Programm belegt den lokalen Port, den der Hub für frpc reserviert                                                                                         |
| **Tunnelkonfiguration nicht abrufbar** | Der Tunnel ist gelöscht, die Anmeldung ist abgelaufen, oder OpenFrp hat keine Konfiguration geliefert                                                                 |
| **Tunnel vom Knoten abgelehnt**        | Ein anderer Tunnel nutzt den öffentlichen Port, oder der Tunnel ist bei OpenFrp abgeschaltet                                                                          |
| **Öffentlicher Port geschlossen**      | Der Tunnel läuft, ist aber von außen nicht erreichbar. Manche Knoten verwerfen verschlüsselten Datenverkehr; erstellen Sie dann einen Tunnel auf einem anderen Knoten |
| **Anmeldung am Knoten fehlgeschlagen** | Der Knoten lehnt dieses Konto ab                                                                                                                                      |
| **Knoten nicht erreichbar**            | Der Hub erreicht den Knoten nicht, oder die Verbindung ist abgebrochen                                                                                                |

## Verbindung prüfen

Beigetretene Geräte erhalten diese Adresse automatisch, Sie müssen sie also nicht erneut beitreten lassen. Schalten Sie am Smartphone das WLAN aus und öffnen Sie den Client über das Mobilfunknetz. Zeigt die Zeile des Hubs **Verbunden · OpenFrp**, funktioniert OpenFrp.

![Die Zeile des Hubs zeigt Verbunden und OpenFrp](/guide/en/access_openfrp_09_client_connected.webp)

## Wartung

- **Tunnel wechseln oder Karte abschalten:** Clients, die über diesen Tunnel verbunden sind, werden getrennt. Ist ein anderer externer Zugriff eingeschaltet, verbinden sich die Clients automatisch neu.
- **Verbindungsport ändern:** Haben Sie ihn auf der Seite **Netzwerk** geändert, ändern Sie in der Konsole von OpenFrp den lokalen Port und klicken Sie im Panel auf **Aktualisieren** und **Tunnel anwenden**.
- **Pausieren:** Schalten Sie auf der Karte den Schalter **Aktivieren** aus. Konto und Tunnel bleiben erhalten.
- **Dieses Konto nicht mehr nutzen:** Klicken Sie auf **Abmelden** und im Dialog erneut auf **Abmelden**.
