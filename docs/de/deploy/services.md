---
description: "Neutrino Hub macht Dienste, die zu Hause schon laufen, etwa die Verwaltungsseite des Routers, zu Apps. Sie öffnen sie auf Smartphone und Laptop oder geben sie per Link frei."
---

# Vorhandene Dienste hinzufügen

Vorhandene Dienste sind Dienste, die bereits laufen, etwa die Verwaltungsseite eines Routers oder ein NAS. Nachdem Sie sie als Apps deklariert haben, öffnen Sie sie über den Client.

Zum Deklarieren muss nur der Hub den Dienst erreichen. Der Client verbindet sich nur mit dem Hub, und der Hub verbindet sich mit dem Gerät. Deshalb öffnen Sie den Dienst auch aus einem externen Netz.

## Eine App deklarieren

Die folgenden Schritte nutzen die Verwaltungsseite eines Routers als Beispiel:

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste** und oben rechts auf **App deklarieren**.

   ![Die Seite Dienste, die Schaltfläche App deklarieren rot markiert](/guide/en/deploy_services_01_page.webp)

1. Geben Sie im Dialog unter **Name** den angezeigten Namen ein. Geben Sie unter **Host** die IP-Adresse oder den Hostnamen des Geräts ein. Hier ist es `192.168.122.1`; der Hub muss diese Adresse erreichen. `127.0.0.1` oder `localhost` bezeichnen den Hub selbst. **Beschreibung** ist optional.

   ![Der Dialog App deklarieren, das Feld Host rot markiert](/guide/en/deploy_services_02_name_host.webp "Name und Host eingeben")

1. Öffnen Sie im Bereich **Einträge** den ersten **Typ** und wählen Sie den Typ des Eintrags: **Web**, **Port** oder **Datei**. Wählen Sie hier **Web**.

   ![Die Liste Typ, die Zeile Web rot markiert](/guide/en/deploy_services_03_entry_type.webp "Web wählen")

1. Geben Sie unter **Port** den Port des Dienstes ein, bei Webseiten meist 80 oder 443. Wählen Sie unter **Schema** http oder https. Lassen Sie **Pfad** auf `/`, sofern die Seite des Dienstes nicht unter einem anderen Pfad liegt.

   ![Das Feld Port zeigt 80, rot markiert](/guide/en/deploy_services_04_entry_port.webp "Port eingeben")

1. Hat das Gerät weitere Ports, die Sie nutzen möchten, klicken Sie auf **Eintrag hinzufügen**, um eine weitere Zeile hinzuzufügen. Fügen Sie hier einen zweiten Eintrag vom Typ **Port** hinzu und wählen Sie unter **Protokoll** TCP. Derselbe Eintrag lässt sich nicht zweimal hinzufügen.

   ![Der zweite Eintrag vom Typ Port, rot markiert](/guide/en/deploy_services_05_entry_second.webp "Einen weiteren Eintrag hinzufügen")

1. Ist alles ausgefüllt, klicken Sie auf **Deklarieren**.

   ![Die Schaltfläche Deklarieren rot markiert](/guide/en/deploy_services_06_save.webp)

1. Im Bereich **Apps** steht eine neue Zeile mit Host, Beschreibung, jedem Eintrag und der Quelle **deklariert**.

   ![Die Seite Dienste, die Zeile des Routers rot markiert](/guide/en/deploy_services_07_declared_row.webp)

Hinter jedem Eintrag steht **erreichbar**, **nicht erreichbar**, **wird geprüft…** oder **nicht geprüft**. Zeigt die Zeile **nicht erreichbar**, steht darunter zusätzlich **Der Host hat nicht geantwortet.** Der Hub erreicht den Dienst dann nicht.

Prüfen Sie, ob **Host** und **Port** stimmen, und klicken Sie in der Zeile auf **Testen**. Der Hub prüft sofort erneut.

![Die Zeile des Routers, die Schaltfläche Testen rot markiert](/guide/en/deploy_services_08_tested.webp)

Erreicht der Hub den Dienst, zeigen die Einträge **erreichbar**:

![Die Zeile des Druckers, die Einträge zeigen erreichbar, rot markiert](/guide/en/deploy_services_10_reachable.webp)

## Über den Client öffnen

Öffnen Sie im Client die Seite **Apps**. Die deklarierte App steht bereits dort.

![Die Seite Apps im Client, die Zeile des Druckers rot markiert](/guide/en/deploy_services_11_client_row.webp)

So nutzen Sie die einzelnen Typen von Einträgen:

| **Typ**   | Zusätzlich einzutragen                       | Nutzung im Client                                                                                                                           |
| --------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| **Web**   | **Schema** http oder https und der **Pfad**  | Klicken Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**                                                                |
| **Port**  | **Protokoll** TCP oder UDP                   | Klicken Sie auf der Seite **Apps** auf **Verwenden** und geben Sie die lokale Adresse in Ihr Programm ein                                   |
| **Datei** | **Freigabename**; **Port** kann leer bleiben | Klicken Sie auf der Seite **Dateien** auf **Konfigurieren**, geben Sie Benutzername und Passwort ein und klicken Sie dann auf **Einbinden** |

Für einen Webeintrag erzeugt außerdem die [App-Freigabe](/de/share/web_share) einen Link; klicken Sie dazu in der Zeile auf **Freigeben**. Die andere Person sieht die eigene Seite dieser App. Hat die App eine Anmeldeseite, meldet sich die Person dort selbst an. Port- und Dateieinträge lassen sich nicht freigeben.

## Direkt im Panel öffnen

Öffnen Sie das Panel auf dem Computer des Hubs oder im LAN über die Adresse des Hubs. Rechts in der Zeile einer Web-App steht dann **Öffnen**, vor **Freigeben**. Klicken Sie auf **Öffnen**. Der Browser öffnet die App in einem neuen Tab. Dafür brauchen Sie keinen Client, und eine installierte App öffnet sich ohne Passwort.

![Die Seite Dienste, die Schaltfläche Öffnen einer Web-App rot markiert](/guide/en/deploy_services_20_open.webp)

- Der Hub öffnet für die App eine Weiterleitung auf einem Port von 19000 bis 19099. Die Adresse des neuen Tabs ist die Adresse des Hubs mit diesem Port.
- Hat die Weiterleitung 30 Minuten keine Verbindung, schließt der Hub sie. Klicken Sie erneut auf **Öffnen**, um eine neue zu erhalten.
- Zeigt die App **nicht erreichbar**, ist die Schaltfläche grau. Port- und Dateieinträge haben kein **Öffnen**.
- In einem Panel, das über den Client geöffnet wurde, fehlt diese Schaltfläche. Nutzen Sie dann die Seite **Apps** des Clients. Auch Programme auf anderen Computern verbinden sich über den Client mit der App.

## Automatisch erscheinende Apps

Apps, die Sie auf einem Rechner installieren, erscheinen nach dem Start automatisch. Auch jeder Port, den ein Container veröffentlicht, erscheint automatisch. Der Hub erkennt den Typ des Eintrags, Web oder Port, automatisch, und die Quelle lautet **deklariert** oder **manuell**. Neue Software können Sie mit [Container](/de/deploy/containers) ausführen.

## Eine deklarierte App löschen

Brauchen Sie die App nicht mehr, klicken Sie in ihrer Zeile auf **Löschen** und im Dialog erneut auf **Löschen**. Auch die Freigaben dieser App enden. Nur deklarierte Apps haben **Testen** und **Löschen**.

![Der Dialog zum Löschen, die Schaltfläche Löschen rot markiert](/guide/en/deploy_services_09_delete_dialog.webp)

## Hinweise

Ein Client sieht deklarierte Apps nur mit der Berechtigung **Webseiten**, **Ports** oder **Dateien**, siehe [Clients](/de/hub/clients).

Liegt die Adresse auf keinem beigetretenen Rechner, sieht ein Client mit einer anderen Berechtigung als **Alle Agents** die App nicht. Schalten Sie dann in der Berechtigung **Pro App wählen** ein und danach diese Zeile.

Der Hub kann UDP-Ports nicht prüfen. Sie zeigen deshalb immer **nicht geprüft**, und Clients können sie trotzdem nutzen.

UDP teilt sich eine Verbindung mit dem übrigen Verkehr. Es eignet sich für wenig Verkehr wie Abfragen und Zeitsynchronisierung. Für Sprache, Video und schnelle Spiele eignet es sich nicht.

Ist ein Eintrag nicht erreichbar, zeigt die Zeile im Client **Derzeit nicht erreichbar**.

Der Hub speichert kein Passwort für eine deklarierte Dateifreigabe. Geben Sie das Passwort deshalb im Client selbst ein.

Deklarierte Einträge haben keine Einmal-Passphrase. Nach **Verwenden** kann jedes Programm auf diesem Client-Computer die lokale Adresse erreichen.

Unter macOS und iOS öffnen sich die Webseiten deklarierter Apps, von Gitea und von Containern alle unter der Adresse `[::1]`. Speichern zwei dieser Apps ihre Anmeldung unter demselben Namen, meldet die Anmeldung bei der einen Sie bei der anderen ab.
