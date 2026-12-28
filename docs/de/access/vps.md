---
description: "Neutrino Hub nutzt Ihren eigenen VPS als SSH-Relay. Der Hub verbindet sich selbst mit dem VPS. So erreichen Smartphone und Laptop Ihr Zuhause ohne öffentliche IP."
---

# SSH-Relay

Das SSH-Relay ist eine Methode für den externen Zugriff: Geräte erreichen den Hub über Ihren eigenen VPS. Der Hub verbindet sich per SSH mit dem VPS, und der VPS leitet einen öffentlichen Port an den Verbindungsport des Hubs weiter.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

Der gesamte Datenverkehr läuft über diesen VPS. Der Inhalt ist verschlüsselt, der VPS kann ihn nicht lesen. Auch Besucher von außen können Freigabelinks öffnen.

Sie brauchen einen Server mit öffentlicher Adresse und OpenSSH, dessen SSH-Einstellungen Sie ändern dürfen. Manche Anbieter beschränken Portweiterleitung, lesen Sie deshalb zuerst die Bedingungen Ihres Anbieters. Der Hub führt auf dem VPS keine Befehle aus, und die folgenden Einstellungen setzen Sie selbst.

## VPS einrichten

Melden Sie sich mit einem Schlüssel statt mit einem Passwort an. Nimmt ein öffentlicher Server Passwort-Anmeldungen an, versuchen andere fortlaufend, das Passwort zu erraten.

Die folgenden Einstellungen nutzen als Beispiel das Konto `relay` und den öffentlichen Port `8443`:

- Legen Sie das Konto ohne Login-Shell an.
- Erzeugen Sie ein Schlüsselpaar und geben Sie den öffentlichen Schlüssel in `authorized_keys` dieses Kontos ein. Sie können `restrict,port-forwarding,permitlisten="8443"` vor den öffentlichen Schlüssel setzen, damit der Schlüssel nur diesen Port weiterleitet.
- Setzen Sie in den SSH-Einstellungen `GatewayPorts` auf `clientspecified`, damit der Port auf der öffentlichen Adresse lauscht, und starten Sie SSH neu.
- Fügen Sie in denselben Einstellungen `ClientAliveInterval 15` und `ClientAliveCountMax 3` hinzu und starten Sie SSH neu. Der Hub kann seine Verbindung verlieren, zum Beispiel nach einem Netzwechsel. Der Server beendet die alte Verbindung dann nach etwa 45 Sekunden und gibt den Port frei. Ohne diese zwei Einstellungen hält die alte Verbindung den Port belegt, und jedes erneute Verbinden des Hubs zeigt **Weiterleitung abgelehnt**.
- Geben Sie TCP `8443` in der Konsole Ihres Anbieters frei. Läuft auf dem Server eine Firewall, geben Sie den Port auch dort frei.

## Zugangsdaten speichern

1. Klicken Sie in der linken Seitenleiste des Panels auf **Zugangsdaten**. Für die Anmeldung mit Schlüssel klicken Sie auf **Schlüssel hinzufügen**. Geben Sie unter **Name** einen Namen ein, fügen Sie unter **Privater Schlüssel** den gesamten Inhalt der privaten Schlüsseldatei ein und klicken Sie auf **Schlüssel speichern**.

   ![Die Seite Zugangsdaten, die Schaltfläche Schlüssel hinzufügen rot markiert](/guide/en/hub_add_machine_05_credentials.webp "Auf Schlüssel hinzufügen klicken")
   ![Das Formular für einen neuen Schlüssel, die Schaltfläche Schlüssel speichern rot markiert](/guide/en/hub_add_machine_06_key_form.webp "Ausfüllen und auf Schlüssel speichern klicken")

1. Für die Anmeldung mit Passwort klicken Sie stattdessen auf **Anmeldedaten hinzufügen**, geben Sie das Passwort dieses Kontos ein und klicken Sie auf **Anmeldedaten speichern**.

   ![Das Formular für neue Anmeldedaten, die Schaltfläche zum Speichern rot markiert](/guide/en/hub_add_machine_07_login_form.webp)

## VPS verbinden

1. Klicken Sie in der linken Seitenleiste auf **Externer Zugriff**. Fehlt die Karte **SSH-Relay**, klicken Sie auf **Externen Zugriff hinzufügen**, haken Sie **SSH-Relay** an und klicken Sie auf **Schließen**, siehe [Externer Zugriff: eine Methode wählen](/de/access/ways_in#externen-zugriff-einschalten).

1. Schalten Sie auf der Karte **SSH-Relay** den Schalter **Aktivieren** ein und klicken Sie auf **Externen Zugriff anwenden**. Die Abschnitte **Status** und **Einstellungen** erscheinen. Der Status zeigt **Nicht konfiguriert**.

   ![Der Abschnitt Status zeigt Nicht konfiguriert](/guide/en/access_vps_05_status.webp)

1. Geben Sie unter **Einstellungen** den **Server** (die Adresse des VPS), den **SSH-Port**, das **Konto** (`relay`) und unter **Öffentlicher Port** den Port (`8443`) ein. Wählen Sie unter **Zugangsdaten** **SSH-Schlüssel** oder **Passwort** und dann die eben gespeicherten Zugangsdaten. Klicken Sie danach auf **SSH-Relay anwenden**.

   ![Das Einstellungsformular des SSH-Relays](/guide/en/access_vps_06_settings.webp "Dieses Formular ausfüllen")
   ![Die ausgefüllten Einstellungen, die Schaltfläche SSH-Relay anwenden rot markiert](/guide/en/access_vps_07_filled.webp "Auf SSH-Relay anwenden klicken")

1. Warten Sie, bis der Status **Verbunden** zeigt. Das Ergebnis erscheint innerhalb einer Minute.

   ![Der Status des SSH-Relays zeigt Verbunden](/guide/en/access_vps_08_connected.webp)

Die Status bedeuten Folgendes.

| Status                               | Bedeutung                                                                                                                                   |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------- |
| **Verbindung wird hergestellt**      | Die erste Prüfung ist noch nicht fertig; das Ergebnis erscheint innerhalb einer Minute                                                      |
| **Verbunden**                        | Dieser Hub ist aus anderen Netzen erreichbar                                                                                                |
| **Nicht konfiguriert**               | Server, Konto oder Zugangsdaten fehlen, oder die Zugangsdaten sind gelöscht                                                                 |
| **Tresor gesperrt**                  | Der Hub kann den Schlüssel oder das Passwort nicht lesen                                                                                    |
| **Authentifizierung fehlgeschlagen** | Der Server lehnt den Schlüssel oder das Passwort ab                                                                                         |
| **Weiterleitung abgelehnt**          | Der Server erlaubt das Lauschen auf dem Port nicht, ein anderes Programm nutzt den Port, oder eine alte Verbindung des Hubs belegt ihn noch |
| **Öffentlicher Port geschlossen**    | Meist ist `GatewayPorts` ausgeschaltet, oder die Firewall gibt den Port nicht frei                                                          |
| **Hostschlüssel geändert**           | Der Schlüssel des Servers weicht von dem ab, den der Hub gespeichert hat                                                                    |
| **Server nicht erreichbar**          | SSH erreicht den Server nicht, oder die Verbindung ist abgebrochen                                                                          |

## Verbindung prüfen

Beigetretene Geräte erhalten diese Adresse automatisch, Sie müssen sie also nicht erneut beitreten lassen. Trennen Sie am Smartphone das virtuelle Netzwerk und schalten Sie das WLAN aus. Zeigt die Zeile des Hubs **Verbunden · SSH-Relay**, funktioniert das Relay.

![Die Zeile des Hubs zeigt Verbunden und SSH-Relay](/guide/en/access_vps_09_client_connected.webp)

## Wartung

- **Einstellungen anwenden:** Bei jedem Klick auf **SSH-Relay anwenden** werden die darüber verbundenen Clients getrennt und verbinden sich neu.
- **Server wechseln:** Geben Sie den neuen **Server** ein und wenden Sie die Einstellungen an.
- **System unter derselben Adresse neu installiert:** Richten Sie den VPS mit den vorigen Schritten neu ein. Klicken Sie dann auf **Hostschlüssel vergessen** und im Dialog auf **Vergessen**.
- **Nicht mehr nutzen:** Schalten Sie auf der Karte den Schalter **Aktivieren** aus und klicken Sie auf **Externen Zugriff anwenden**. Löschen Sie danach das Konto `relay` auf dem VPS und setzen Sie die SSH-Einstellungen zurück, die Sie für das Relay geändert haben.
