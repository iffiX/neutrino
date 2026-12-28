---
title: "Dateifreigabe mit einem Klick bereitstellen"
description: "Neutrino Hub richtet die Dateifreigabe mit einem Klick ein: Ein Ordner des Computers zu Hause wird auf dem Laptop als Laufwerk eingebunden, unter Windows, macOS und Linux."
---

# Dateifreigabe

Die Dateifreigabe bindet einen Ordner Ihres Rechners auf dem Client unter einem Pfad oder Laufwerksbuchstaben ein. Dort lesen und schreiben Sie seine Dateien direkt.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

Sie legen keine SMB-Benutzer an und merken sich kein Passwort. Der Client holt das Passwort vom Hub und trägt es selbst ein.

Es gibt diese Arten von Freigaben:

- **Freigaben der Benutzerordner:** Der Benutzerordner ist der eigene Ordner eines Kontos, unter Linux zum Beispiel `/home/lab`. Diese Freigabe gibt den ganzen Benutzerordner frei.
- **Ordnerfreigaben:** Eine Ordnerfreigabe gibt nur den einen Ordner frei, den Sie auswählen.

## Unterstützte Systeme

| System                           | Architektur          | Erste Version von Neutrino Hub | Verwendeter Dienst                                                        |
| -------------------------------- | -------------------- | ------------------------------ | ------------------------------------------------------------------------- |
| Linux (Debian- und RHEL-Familie) | amd64, arm64         | 0.2.0                          | Samba, bei der Installation über den Paketmanager des Systems installiert |
| Linux (Arch-Familie)             | amd64                | 0.2.0                          | Samba, bei der Installation über den Paketmanager des Systems installiert |
| Windows                          | amd64                | 0.5.0                          | Der eingebaute Freigabedienst des Systems, ohne Download                  |
| macOS                            | Apple Silicon, Intel | 0.5.0                          | Der eingebaute Freigabedienst des Systems, ohne Download                  |

## Mehrere Konten

Die Dateifreigabe gibt immer den Benutzerordner des Standardkontos frei. Soll ein weiteres Konto seinen Benutzerordner freigeben, klicken Sie auf **Konfigurieren**, haken Sie das Konto unter **Freigaben der Benutzerordner** an und klicken Sie auf **Dateifreigabe anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, dessen Dateien Sie freigeben möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Scrollen Sie im Dialog nach unten und klicken Sie auf die Karte **Dateifreigabe**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_file_share_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Dateifreigabe rot markiert](/guide/en/deploy_file_share_02_catalog.webp "Auf Dateifreigabe klicken")
   ![Die Karte Dateifreigabe ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_file_share_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Dateifreigabe**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile Dateifreigabe rot markiert](/guide/en/deploy_file_share_04_tab.webp "Auf Dateifreigabe klicken")
   ![Der Tab Dateifreigabe zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_file_share_05_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf. Unter Linux installiert der erste Schritt das Systempaket. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_file_share_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_file_share_07_installed.webp "Auf Starten klicken")

1. Zeigt der Tab **läuft**, ist die Installation abgeschlossen. Die Freigabe des Benutzerordners für das Standardkonto lab ist eingeschaltet und bleibt es.

   ![Der Tab zeigt läuft](/guide/en/deploy_file_share_17_running.webp)

Sie können zusätzlich einen Ordner freigeben. Konten, die Ordnerfreigaben nutzen sollen, haken Sie zuerst unter **Freigaben der Benutzerordner** an. Das Standardkonto ist bereits angehakt. So fügen Sie eine Ordnerfreigabe hinzu:

1. Klicken Sie auf **Konfigurieren**. Darunter öffnen sich die Einstellungen. Scrollen Sie zu **Ordnerfreigaben** und klicken Sie rechts auf **Hinzufügen**.

   ![Das Feld Ordnerfreigaben, die Schaltfläche Hinzufügen rot markiert](/guide/en/deploy_file_share_11_folder_add.webp)

1. Geben Sie unter **Name** den Namen der Freigabe ein, zum Beispiel demo. Diesen Namen zeigt der Client. Klicken Sie dann auf **Durchsuchen…** und öffnen Sie im Dialog die Ordner Ebene für Ebene.

   ![Das Formular mit eingetragenem Namen, die Schaltfläche Durchsuchen rot markiert](/guide/en/deploy_file_share_12_folder_form.webp "Namen eingeben, auf Durchsuchen klicken")
   ![Der Dialog zur Ordnerwahl, die Zeile lab rot markiert](/guide/en/deploy_file_share_13_folder_browse.webp "Ordner öffnen")

1. Sind Sie im gewünschten Ordner, klicken Sie auf **Diesen Ordner wählen**. Haken Sie unter **Konten** die Konten an, die diese Freigabe nutzen dürfen, und klicken Sie auf **Speichern**. Eine Anwenden-Schaltfläche gibt es hier nicht; die Freigabe wirkt sofort nach dem Speichern.

   ![Der Ordner demo ist geöffnet, die Schaltfläche Diesen Ordner wählen rot markiert](/guide/en/deploy_file_share_14_folder_choose.webp "Auf Diesen Ordner wählen klicken")
   ![Das ausgefüllte Formular, die Schaltfläche Speichern rot markiert](/guide/en/deploy_file_share_15_folder_save.webp "Auf Speichern klicken")

1. Nach dem Speichern steht eine neue Zeile in der Liste, mit Name, Ordner und Konten.

   ![In der Liste der Ordnerfreigaben steht die neue Zeile demo](/guide/en/deploy_file_share_16_folder_saved.webp)

Beim Speichern prüft der Agent zuerst den Ordner. Existiert der Ordner nicht, zeigt das Formular einen Fehler und speichert nichts. Dasselbe gilt für einen Link und für einen Ordner, der nur über einen Link erreichbar ist. Wählen Sie dann den Ordner selbst. Ist dieser Rechner offline, können Sie keine Freigaben hinzufügen oder ändern. Dasselbe gilt für den **Freigabepfad** eines Kontos und für das Anhaken von Konten.

![Im Feld Ordner steht ein Link, unter dem Formular roter Text](/guide/en/deploy_file_share_21_folder_link_error.webp)

Dateien, die über eine Ordnerfreigabe geschrieben werden, gehören dem Konto, mit dem die Verbindung besteht.

## Verwenden

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt. Die Berechtigung **Dateien** ist standardmäßig eingeschaltet. Freigegebene Dateien finden Sie im Client auf der Seite **Dateien**, nicht auf der Seite **Apps**.

Einbinden verbindet eine Freigabe mit Ihrem Computer, und Sie nutzen sie dann wie ein lokales Laufwerk oder einen lokalen Ordner. Auf einem Computer binden Sie eine Freigabe so ein:

1. Öffnen Sie den Client und wechseln Sie auf die Seite **Dateien**. Eine Freigabe des Benutzerordners heißt wie das Konto. Eine Ordnerfreigabe erscheint als `demo (lab)`, in Klammern das Konto. Eine Ordnerfreigabe hat so viele Zeilen, wie sie Konten hat. Klicken Sie in der gewünschten Zeile auf **Einbinden**; ein Passwort geben Sie nicht ein. Ist das Einbinden abgeschlossen, steht unter der Zeile der Ort der Dateien, und die Schaltflächen lauten **Konfigurieren**, **Öffnen** und **Aushängen**. Klicken Sie auf **Öffnen**, um den Ordner im Dateimanager des Systems zu öffnen.

   ![Die Seite Dateien im Client, die Schaltfläche Einbinden rot markiert](/guide/en/deploy_file_share_40_client_mount.webp "Auf Einbinden klicken")
   ![Unter der Zeile steht der lokale Pfad, die Schaltfläche Aushängen rot markiert](/guide/en/deploy_file_share_42_client_mounted.webp "Eingebunden")

1. Möchten Sie einen anderen Ort, klicken Sie vor dem Einbinden in der Zeile auf **Konfigurieren**, füllen Sie das Formular aus und klicken Sie auf **Einbinden**. Ein Ort, den Sie nach dem Einbinden speichern, gilt erst beim nächsten Einbinden.

   ![Das geöffnete Konfigurationsformular mit dem Feld für den Einbindepfad](/guide/en/deploy_file_share_41_client_form.webp)

Wo die Dateien nach dem Einbinden liegen, hängt vom System des Computers ab. In der Tabelle steht `<system-name>` für den Namen des Rechners und `<share-name>` für den Namen der Freigabe:

| System  | Ort der Dateien                                                                                 |
| ------- | ----------------------------------------------------------------------------------------------- |
| Windows | Ein neues Laufwerk im Datei-Explorer, zum Beispiel `Z:`                                         |
| Linux   | `remote/<system-name>-<share-name>` im Benutzerordner                                           |
| macOS   | `remote/<system-name>-<share-name>` im Benutzerordner, auch im Finder unter **Orte** aufgeführt |

Auf dem Smartphone binden Sie nichts ein. Öffnen Sie in der App die Seite **Dateien**:

- **Android:** Tippen Sie auf **In „Dateien“ öffnen**. Die App „Dateien“ des Systems erhält einen neuen Ort.
- **iPhone:** Tippen Sie in der Zeile auf die Schaltfläche zum Öffnen. Die Dateiseite der App öffnet sich, und Sie können Dateien hochladen, umbenennen und löschen.

![Die Seite Dateien auf dem Smartphone](/guide/en/access_android_20_files.webp)

Schlägt das Einbinden fehl, lesen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.

## Freigeben

Für die Dateifreigabe erzeugt die [App-Freigabe](/de/share/web_share) keinen Link. Die App-Freigabe gibt nur Apps mit Webseite frei.

Soll eine andere Person eine Freigabe nutzen, lassen Sie sie den Client installieren und dem Hub beitreten. Schalten Sie dann auf der Seite **Clients** für ihr Gerät die Berechtigung **Dateien** ein, siehe [Clients](/de/hub/clients). Soll sie nur eine der Freigaben nutzen, schalten Sie in den Berechtigungen **Pro App wählen** ein und danach nur diese Zeile.

Hat die Person keinen Client, können Sie mit dem Modul [Container](/de/deploy/containers) eine Datei-App mit Webseite ausführen und diese freigeben.

## Hinweise

Eine Freigabe des Benutzerordners gibt standardmäßig den ganzen Benutzerordner des Kontos frei. Jeder Client mit Berechtigung für diese Freigabe kann alle Dateien darin lesen und schreiben. Um den Umfang zu verkleinern, ändern Sie den **Freigabepfad** des Kontos oder schalten Sie in den Berechtigungen unter [Clients](/de/hub/clients) nur die benötigten Freigaben ein.

Unter Linux nehmen Freigaben nur Verbindungen vom eigenen Rechner an; andere Computer greifen über den Client zu. Unter Windows und macOS nutzt die Dateifreigabe den eigenen Dienst des Systems. Die Firewall des Systems legt fest, ob Geräte im LAN sich direkt verbinden können.

Unter Windows und macOS ändert der Agent beim Beitritt des Rechners den SMB-Dienst des Systems nicht. Läuft der SMB-Dienst bereits, zeigt die Zeile **Dateifreigabe** den Zustand **läuft, keine Konten**. Ist er gestoppt, zeigt die Zeile **gestoppt**.

Das Panel verwaltet und ändert keine Freigaben und Benutzer, die Sie selbst angelegt haben. Hat eine Ihrer Freigaben denselben Namen wie eine Freigabe von Neutrino Hub, bleibt nur diese Freigabe von Neutrino Hub offline; die anderen Freigaben arbeiten normal. Geben Sie der Freigabe von Neutrino Hub dann einen anderen Namen.

Verschwindet ein freigegebener Ordner später, bleibt die Freigabe bestehen und ist vorübergehend offline. Ursachen sind etwa ein verschobener Ordner oder ein nicht eingebundener Datenträger. Oben auf dem Tab **Dateifreigabe** nennt ein gelber Hinweis die Freigabe, deren Ordner fehlt. Kommt der Ordner zurück, geht die Freigabe automatisch wieder online. Brauchen Sie die Freigabe nicht mehr, klicken Sie auf **Entfernen** oder entfernen Sie den Haken bei diesem Konto.

![Der gelbe Hinweis oben auf dem Tab Dateifreigabe meldet, dass der Ordner von photos fehlt](/guide/en/deploy_file_share_22_folder_missing.webp)

Nach einem Klick auf **Stoppen** öffnet das Panel zuerst einen Bestätigungsdialog, weil alle Freigaben auf diesem Rechner stoppen.

Unter Windows bietet dieser Computer nach **Stoppen** keine Freigaben mehr an, Port 445 schließt Windows aber erst beim nächsten Neustart. Das ist das eigene Verhalten von Windows. Schlägt das Stoppen fehl, zeigt die Zeile einen Fehler. Klicken Sie dann erneut auf **Stoppen**.

![Der Dialog zum Stoppen der Dateifreigabe, die Schaltfläche Stoppen rot markiert](/guide/en/deploy_file_share_19_stop_dialog.webp)

Auf Systemen wie Rocky und RHEL mit SELinux im Enforcing-Modus schaltet die Dateifreigabe den Systemschalter `samba_export_all_rw` ein. Bei der Deinstallation schaltet sie ihn nur dann wieder aus, wenn sie ihn selbst eingeschaltet hat. Für Ubuntu und Debian gilt das nicht.

## Einstellungen

Die folgenden Einstellungen können auf ihren Standardwerten bleiben.

| Einstellung                      | Ort                                                          | Wirkung                                                                                                     |
| -------------------------------- | ------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------- |
| **Freigaben der Benutzerordner** | **Konfigurieren** auf dem Tab                                | Für das Standardkonto immer eingeschaltet; andere Konten anhaken und auf **Dateifreigabe anwenden** klicken |
| **Ordnerfreigaben**              | **Konfigurieren** auf dem Tab                                | **Hinzufügen**, **Bearbeiten**, **Entfernen**; wirkt sofort nach dem Speichern, der Name ist nicht änderbar |
| **Freigabepfad**                 | Das Kontoformular unter **Verfügbare Konten**                | Der Ort der Freigabe des Benutzerordners. Leer bedeutet den Benutzerordner                                  |
| **Aktuelle Verbindungen**        | **Konfigurieren** auf dem Tab                                | Zeigt, wer mit welcher Freigabe verbunden ist, und die Belegung des Datenträgers                            |
| **SMB-Passwort · Konto**         | Abschnitt **Vom Hub erzeugt** auf der Seite **Zugangsdaten** | Der Client holt es automatisch. Sie brauchen es nur, wenn Sie sich von Hand an einer Freigabe anmelden      |

**Aktuelle Verbindungen** steht ganz unten in den Einstellungen, mit der Belegung des Datenträgers unter jeder Freigabe.

![Der Bereich Aktuelle Verbindungen, darunter die Belegung zweier Freigaben](/guide/en/deploy_file_share_17_status.webp)

Möchten Sie sich von Hand anmelden, suchen Sie auf der Seite **Zugangsdaten** das **SMB-Passwort** dieses Kontos. Der Benutzername ist `neutrino_`, gefolgt vom Kontonamen.

![Die Seite Zugangsdaten, die Zeile SMB-Passwort · lab rot markiert](/guide/en/deploy_file_share_18_credentials.webp)

## Deinstallieren

Klicken Sie auf dem Tab **Dateifreigabe** auf **Deinstallieren**. Der Dialog sagt, dass die freigegebenen Ordner und ihre Dateien unverändert bleiben. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab Dateifreigabe, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_file_share_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_file_share_51_uninstall_dialog.webp "Bestätigen")

Auch beim Entfernen einer Ordnerfreigabe bleiben der Ordner und seine Dateien erhalten.
