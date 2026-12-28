---
description: "Neutrino Hub sichert und stellt die Konfiguration auf der Seite Einstellungen wieder her, aktualisiert sich mit einem Klick und ändert dort das Passwort für das Panel."
---

# Einstellungen: Sicherung, Updates, Passwort

Auf der Seite **Einstellungen** sichern Sie die Konfiguration, aktualisieren den Hub und ändern das Passwort für das Panel.

Sie öffnen die Seite über **Einstellungen** in der linken Seitenleiste des Panels. Von oben nach unten enthält sie **Info**, **Update**, **Name des Hubs**, **Sprache**, **Darstellung**, **HTTPS**, **Passwort für das Panel** und **Konfigurationsarchiv**.

![Die Seite Einstellungen, Einstellungen in der linken Seitenleiste rot markiert](/guide/en/hub_settings_01_page.webp)

## Sicherung herunterladen

Eine Sicherung ist eine `.tar.gz`-Datei mit der gesamten Konfiguration. Die Schlüssel darin sind verschlüsselt, und nur die Tresor-Passphrase entschlüsselt sie. Der Rest ist Klartext, bewahren Sie die Datei deshalb sicher auf.

Nicht in der Sicherung enthalten sind Ihre Dateien, Gitea-Repositorys, die Volumes der Container und die Anmeldungen Ihrer AI-Abonnements.

1. Klicken Sie im Abschnitt **Konfigurationsarchiv** auf **Sicherung herunterladen**. Der Browser speichert die Datei in seinem Download-Ordner.

   ![Der Abschnitt Konfigurationsarchiv, die Schaltfläche Sicherung herunterladen rot markiert](/guide/en/hub_settings_02_backup.webp)

1. Notieren Sie die Tresor-Passphrase. Eine Wiederherstellung verlangt die Passphrase, mit der diese Sicherung verschlüsselt wurde.

## Sicherung wiederherstellen

Eine Wiederherstellung ersetzt die gesamte Konfiguration und beendet alle App-Freigaben. Danach startet das Panel neu.

1. Klicken Sie im Abschnitt **Konfigurationsarchiv** auf **Aus Datei wiederherstellen** und wählen Sie die Sicherungsdatei. Noch wird nichts wiederhergestellt. Geben Sie im Dialog unter **Tresor-Passphrase** die Passphrase ein, mit der diese Sicherung verschlüsselt wurde, und klicken Sie auf **Wiederherstellen**. Möchten Sie nicht wiederherstellen, klicken Sie auf **Abbrechen**.

   ![Der Abschnitt Konfigurationsarchiv, die Schaltfläche Aus Datei wiederherstellen rot markiert](/guide/en/hub_settings_03_restore_button.webp "Auf Aus Datei wiederherstellen klicken")
   ![Der Bestätigungsdialog der Wiederherstellung](/guide/en/hub_settings_04_restore_dialog.webp "Passphrase eingeben, auf Wiederherstellen klicken")

1. Melden Sie sich nach dem Neustart des Panels mit dem Passwort der wiederhergestellten Konfiguration an.

Agenten und Clients verbinden sich automatisch wieder, auch nach einer Wiederherstellung auf einem anderen Computer. Auf einem anderen Computer melden Sie sich erneut bei Ihren AI-Abonnements an.

Lässt sich die Konfiguration nicht anwenden, zeigt der Dialog den Grund. Beheben Sie ihn und führen Sie dann auf diesem Computer `sudo nhub apply` aus.

## Hub aktualisieren

1. Klicken Sie im Abschnitt **Update** auf **Nach Updates suchen**. Der Abschnitt listet die Hinweise zur neuen Version und den belegten Speicherplatz.

   ![Der Abschnitt Update, die Schaltfläche Nach Updates suchen rot markiert](/guide/en/hub_settings_05_update.webp)

1. Klicken Sie auf die Schaltfläche mit der Versionsnummer, zum Beispiel **0.6.1 installieren**. Lesen Sie den Bestätigungsdialog und bestätigen Sie.

   ![Der Abschnitt Update listet die neue Version 0.6.1, die Schaltfläche 0.6.1 installieren rot markiert](/guide/en/hub_settings_16_update_found.webp)

1. Das Panel startet neu. Melden Sie sich auf der Anmeldeseite wieder an. Der Abschnitt zeigt dann, von welcher auf welche Version der Hub aktualisiert wurde.

   ![Der Abschnitt Update zeigt das Update von 0.6.0 auf 0.6.1](/guide/en/hub_settings_17_updated.webp)

Antwortet die neue Version nicht innerhalb von drei Minuten, stellt der Hub automatisch die alte Version wieder her.

Der Agent auf diesem Computer wird mit dem Hub aktualisiert, die Agenten der anderen Rechner aktualisieren sich automatisch. Wurde ein Rechner nicht aktualisiert, klicken Sie auf seiner Seite auf **Agent aktualisieren**. Nennt der Bestätigungsdialog Agents mit einem älteren Protokoll, klicken Sie auf der Seite dieses Rechners auf **Neu installieren**. Neue Versionen der Clients installieren Sie selbst.

Eine neue Hauptversion lässt sich hier nicht installieren. Auf eine neue Hauptversion aktualisieren Sie von Hand nach [Upgrade von 0.5](/de/hub/upgrade).

Sie können auch in der Befehlszeile mit `sudo nhub update` aktualisieren. Der Befehl zeigt zuerst die Abfrage `[y/N]`, und `--yes` überspringt sie. Haben Sie das Installationspaket selbst heruntergeladen, führen Sie `sudo nhub update --package <file>` aus. Setzen Sie für `<file>` den Pfad des Pakets ein.

## Passwort für das Panel ändern

Füllen Sie im Abschnitt **Passwort für das Panel** die Felder **Aktuelles Passwort**, **Neues Passwort** und **Neues Passwort bestätigen** aus und klicken Sie auf **Passwort ändern**.

![Der Abschnitt Passwort für das Panel, die Schaltfläche Passwort ändern rot markiert](/guide/en/hub_settings_12_password.webp)

Haben Sie das Passwort vergessen, führen Sie auf diesem Computer `sudo nhub reset password` aus. Der Befehl setzt ein neues Passwort und meldet alle Sitzungen ab. Zeigt die Anmeldeseite **Nach wiederholten Fehlversuchen gesperrt.**, führen Sie `sudo nhub unlock` aus. Unter Windows führen Sie beide Befehle in einer PowerShell als Administrator aus, ohne `sudo`.

## HTTPS einschalten

Das Panel nutzt standardmäßig HTTP. Mit HTTPS leitet jede HTTP-Adresse auf HTTPS um. Installieren Sie deshalb zuerst auf jedem Gerät, das das Panel öffnet, das Zertifikat. Sonst zeigt der Browser eine Warnung.

1. Öffnen Sie das Panel über seine http-Adresse und suchen Sie den Abschnitt **HTTPS**. Klicken Sie auf **Zertifikat installieren**, und der Browser lädt das Zertifikat herunter. Klicken Sie dann auf den Tab Ihres Systems, zum Beispiel **Windows**. Installieren Sie das Zertifikat nach den dort aufgeführten Schritten und starten Sie den Browser neu.

   ![Der Abschnitt HTTPS, Zertifikat installieren rot markiert](/guide/en/hub_settings_08_https.webp "Auf Zertifikat installieren klicken")
   ![Die Schritte auf dem Tab Windows](/guide/en/hub_settings_09_https_windows.webp "Den Schritten folgen")

1. Kehren Sie zu diesem Abschnitt zurück. Erst wenn **Dieser Browser vertraut dem Zertifikat.** erscheint, ist **HTTPS einschalten** anklickbar. Die Schaltfläche hat keinen Bestätigungsdialog und wirkt sofort.

   ![Die Schaltfläche HTTPS einschalten rot markiert; ohne installiertes Zertifikat ist sie grau](/guide/en/hub_settings_10_https_enable.webp)

Das Zertifikat gilt nur für private Adressen, Adressen im virtuellen Netzwerk und lokale Namen. Öffnen Sie das Panel über eine öffentliche Adresse, warnt der Browser weiterhin. Das Öffnen über die Schaltfläche **Panel** im Client ist davon nicht betroffen.

Möchten Sie das **Zertifikat neu erstellen**, klicken Sie zuerst auf **HTTPS ausschalten**. Nach Ihrer Bestätigung im Dialog muss jeder Browser, der das alte Zertifikat installiert hatte, das Zertifikat neu installieren.

![Der Bestätigungsdialog zum Neuerstellen des Zertifikats](/guide/en/hub_settings_11_regen_dialog.webp)

## Weitere Einstellungen

**Name des Hubs** ist der Name, den beigetretene Clients anzeigen. Eine Änderung gilt erst, wenn Sie auf **Name anwenden** klicken.

![Der Abschnitt Name des Hubs, die Schaltfläche Name anwenden rot markiert](/guide/en/hub_settings_07_name.webp)

Nach einer Änderung von **Sprache** oder **Darstellung** klicken Sie auf die Schaltfläche zum Anwenden des Abschnitts. Danach werden alle Seiten aktualisiert. **Sprache** bietet acht Sprachen: English, 简体中文, 繁體中文, 日本語, 한국어, Türkçe, Русский und Deutsch. Fehlt einer Sprache ein Text, erscheint er auf Englisch.

![Der Abschnitt Sprache](/guide/en/hub_settings_14_language.webp "Sprache")
![Der Abschnitt Darstellung](/guide/en/hub_settings_15_theme.webp "Darstellung")

Der Abschnitt **Info** zeigt die Version und die Open-Source-Software im Installationspaket.

![Der Abschnitt Info](/guide/en/hub_settings_13_about.webp)
