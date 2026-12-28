---
description: "Neutrino Hub richtet ChmlFrp für Sie ein: Smartphone und Laptop erreichen den Rechner zu Hause auch ohne öffentliche IP-Adresse. Sie melden sich mit QZhua Account an."
---

# ChmlFrp

ChmlFrp ist ein Drittanbieterdienst, der frp-Knoten betreibt; frp ist ein Open-Source-Programm zur Portweiterleitung. Der Kontodienst von ChmlFrp heißt QZhua Account. Der Hub führt frpc gegen einen Knoten von ChmlFrp aus, und der Knoten leitet einen öffentlichen Port an den Verbindungsport des Hubs weiter. Der Inhalt zwischen den Geräten und dem Hub ist verschlüsselt, und der Knoten kann ihn nicht lesen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| Kontingent des kostenlosen Kontos | Wert                                                         |
| --------------------------------- | ------------------------------------------------------------ |
| Tunnel                            | 4; der Hub nutzt 1                                           |
| Bandbreite                        | 8 Mbit/s auf Knoten in China, 32 Mbit/s auf Knoten außerhalb |
| Stand                             | 2026-12-24; maßgeblich ist die Website von ChmlFrp           |

## Konto registrieren

1. Öffnen Sie [ChmlFrp](https://www.chmlfrp.net/) und registrieren Sie ein Konto.

1. Melden Sie sich an der ChmlFrp-Konsole an und schließen Sie auf der Seite **个人资料** (Profil) die Identitätsprüfung ab.

## Im Panel anmelden

1. Klicken Sie in der linken Seitenleiste des Panels auf **Externer Zugriff** und auf **Externen Zugriff hinzufügen**. Haken Sie **ChmlFrp** an und klicken Sie unten im Fenster auf **Schließen**.

   ![Die Liste Externen Zugriff hinzufügen, ChmlFrp rot markiert](/guide/en/access_chmlfrp_01_add.webp)

1. Schalten Sie auf der Karte **ChmlFrp** den Schalter **Aktivieren** ein und klicken Sie auf **Externen Zugriff anwenden**.

   ![Der Schalter Aktivieren der Karte ChmlFrp rot markiert](/guide/en/access_chmlfrp_02_enable.webp)

1. Unter den Karten erscheint der Abschnitt **Status** und zeigt **Nicht angemeldet**.

   ![Der Abschnitt Status zeigt Nicht angemeldet](/guide/en/access_chmlfrp_03_status.webp)

1. Klicken Sie im Abschnitt **Konto** auf **Anmelden**. Der Browser öffnet QZhua Account in einem neuen Tab. Unter **Konto** steht dauerhaft **Verwendet die ChmlFrp API, angemeldet über QZhua Account**.

   ![Der Abschnitt Konto, die Schaltfläche Anmelden rot markiert](/guide/en/access_chmlfrp_04_login.webp)

1. Melden Sie sich im Tab mit Ihrem ChmlFrp-Konto bei QZhua Account an. Die Seite zeigt **ChmlFrpLauncher 请求访问你的账号** (ChmlFrpLauncher fordert Zugriff auf Ihr Konto an); klicken Sie innerhalb von 5 Minuten auf **确认授权** (Autorisierung bestätigen). Das Panel zeigt währenddessen **Die Anmeldung auf der Seite von ChmlFrp bestätigen.**

   Ist der Tab geschlossen, klicken Sie auf **Anmeldeseite erneut öffnen**. Nach 5 Minuten zeigt das Panel **Die Anmeldung wurde nicht innerhalb von 5 Minuten bestätigt.**, und Sie klicken erneut auf **Anmelden**.

   ![Die Seite von QZhua Account zur Bestätigung der Geräteautorisierung, die Schaltfläche zum Bestätigen rot markiert](/guide/zh/access_chmlfrp_05_confirm.webp)

1. Nach erfolgreicher Anmeldung wird aus **Anmelden** die Schaltfläche **Abmelden**, und der Status lautet **Aktiviert, nicht verbunden**.

   ![Der Abschnitt Konto, die Schaltfläche Abmelden rot markiert](/guide/en/access_chmlfrp_06_signed_in.webp)

Läuft die Anmeldung ab, zeigt das Panel **Die Anmeldung ist abgelaufen. Der Tunnel läuft weiter; zum Wechseln des Tunnels erneut anmelden.** Klicken Sie auf **Anmelden**, um sich erneut anzumelden.

## Tunnel bei ChmlFrp anlegen

1. Notieren Sie den Verbindungsport. Er steht im Panel auf der Seite **Netzwerk** im Abschnitt **Ports** und ist standardmäßig 8443.

1. Nach der Anmeldung zeigt das Panel den Abschnitt **Tunnel**. Ist die Liste leer, klicken Sie auf **Konsole von ChmlFrp öffnen**.

1. Klicken Sie in der ChmlFrp-Konsole links auf **隧道管理** (Tunnelverwaltung), dann auf **隧道列表** (Tunnelliste) und danach auf **添加隧道** (Tunnel hinzufügen).

   ![Die Tunnelliste von ChmlFrp, Tunnel hinzufügen rot markiert](/guide/zh/access_chmlfrp_10_list.webp)

1. Klappen Sie unter **选择节点** (Knoten wählen) den Eintrag **非会员节点** (Knoten für Nichtmitglieder) auf und wählen Sie einen Knoten nahe Ihrem üblichen Aufenthaltsort. Das Bild zeigt **中国上海** (Shanghai).

   ![Die Liste zur Knotenauswahl, Shanghai rot markiert](/guide/zh/access_chmlfrp_11_node.webp)

1. Die Seite zeigt die Details des Knotens. Klicken Sie auf **继续** (Weiter).

1. Geben Sie unter **隧道名称** (Tunnelname) einen Namen ein, zum Beispiel `neutrino`. Lassen Sie **本地IP** (lokale IP) auf `127.0.0.1` und **端口类型** (Porttyp) auf **TCP**. Geben Sie unter **内网端口** (lokaler Port) den Verbindungsport ein. Lassen Sie unter **外网端口** (öffentlicher Port) die zufällige Zahl stehen und klicken Sie auf **确定** (OK).

   ![Das ausgefüllte Formular für einen neuen Tunnel, lokaler Port und OK rot markiert](/guide/zh/access_chmlfrp_12_form.webp)

1. Der Tunnel erscheint in der Liste als **离线** (offline), weil der Hub noch nicht mit ihm verbunden ist.

   ![Der neue Tunnel neutrino in der Tunnelliste rot markiert](/guide/zh/access_chmlfrp_13_created.webp)

## Tunnel im Panel wählen

1. Klicken Sie im Panel im Abschnitt **Tunnel** auf **Aktualisieren**. Die Liste zeigt nur TCP-Tunnel, deren **内网端口** (lokaler Port) der Verbindungsport ist. Jede Zeile zeigt Tunnelname, Knoten, **Region** und **Latenz**.

   ![Der Abschnitt Tunnel im Panel, die Zeile Ihres neuen Tunnels rot markiert](/guide/en/access_chmlfrp_20_tunnels.webp)

1. Wählen Sie den Tunnel und klicken Sie auf **Tunnel anwenden**.

   ![Ihr neuer Tunnel ist gewählt, die Schaltfläche Tunnel anwenden rot markiert](/guide/en/access_chmlfrp_21_apply.webp)

1. Warten Sie, bis der Status **Verbunden** lautet. Das Ergebnis steht innerhalb einer Minute fest.

   ![Der Status zeigt Verbunden; die Adresse für Clients ist ein Beispiel](/guide/en/access_chmlfrp_22_connected.webp)

Die Status bedeuten:

| Status                                 | Bedeutung                                                                                                      |
| -------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| **Nicht angemeldet**                   | Sie haben sich noch nicht bei ChmlFrp angemeldet                                                               |
| **Tresor gesperrt**                    | Der Hub kann die Anmeldedaten nicht lesen                                                                      |
| **Aktiviert, nicht verbunden**         | Sie sind angemeldet, haben aber noch keinen Tunnel gewählt                                                     |
| **Verbindung wird hergestellt**        | Die erste Prüfung läuft noch; das Ergebnis kommt innerhalb einer Minute                                        |
| **Verbunden**                          | Dieser Hub ist von außen erreichbar                                                                            |
| **Lokaler Port belegt**                | Ein anderes Programm belegt den lokalen Port, den der Hub für frpc reserviert                                  |
| **Tunnelkonfiguration nicht abrufbar** | Der Tunnel ist gelöscht, die Anmeldung ist abgelaufen, oder ChmlFrp hat keine Konfiguration geliefert          |
| **Tunnel vom Knoten abgelehnt**        | Ein anderer Tunnel nutzt den öffentlichen Port bereits, oder der Tunnel ist bei ChmlFrp abgeschaltet           |
| **Öffentlicher Port geschlossen**      | Der Tunnel läuft, ist aber von außen nicht erreichbar. Legen Sie dann einen Tunnel auf einem anderen Knoten an |
| **Anmeldung am Knoten fehlgeschlagen** | Der Knoten akzeptiert dieses Konto nicht                                                                       |
| **Knoten nicht erreichbar**            | Der Hub erreicht den Knoten nicht, oder die Verbindung ist abgebrochen                                         |

## Verbindung prüfen

Beigetretene Geräte übernehmen diese Adresse automatisch, deshalb lassen Sie sie nicht erneut beitreten. Klicken Sie im Client in der Zeile des Hubs auf **Details**. ChmlFrp funktioniert, wenn seine Zeile unter **Pfade** **Handshake abgeschlossen** zeigt.

![Pfade in den Details des Clients, die Zeile ChmlFrp rot markiert](/guide/en/access_chmlfrp_30_client_paths.webp)

## Wartung

- **Tunnel wechseln oder Karte ausschalten:** Clients, die über diesen Tunnel verbunden sind, werden getrennt. Ist ein anderer externer Zugriff eingeschaltet, verbinden sich die Clients automatisch neu.
- **Verbindungsport ändern:** Ändern Sie den Verbindungsport auf der Seite **Netzwerk** und passen Sie dann in der ChmlFrp-Konsole den lokalen Port des Tunnels an. Klicken Sie danach auf **Aktualisieren** und **Tunnel anwenden**.
- **Nutzung pausieren:** Schalten Sie **Aktivieren** auf der Karte aus. Konto und Tunnel bleiben erhalten.
- **Dieses Konto nicht mehr nutzen:** Klicken Sie auf **Abmelden**. Der Hub löscht die Anmeldedaten und den gewählten Tunnel. Die Autorisierung bleibt in QZhua Account bestehen: Öffnen Sie die Konsole von [QZhua Account](https://account.qzhua.net/) und widerrufen Sie ChmlFrpLauncher unter den autorisierten Apps. Den Tunnel selbst löschen Sie in der ChmlFrp-Konsole.
