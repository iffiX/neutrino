---
title: "Gitea mit einem Klick bereitstellen"
description: "Neutrino Hub stellt Gitea mit einem Klick bereit: Ihr eigenes Code-Hosting unter Windows, macOS und Linux. Der Code liegt auf Ihrem eigenen Rechner, und ein Link reicht, um Repositorys gemeinsam zu verwalten."
---

# Gitea

Gitea ist ein selbst gehosteter Dienst für Code-Hosting, ähnlich wie GitHub. Der Code liegt auf Ihrem eigenen Rechner, und Sie können Repositorys gemeinsam mit anderen verwalten.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

Pro Rechner läuft eine Instanz. Gitea läuft unter einem eigenen Konto, deshalb wählen Sie kein Konto.

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub | git                                                                      |
| ------- | -------------------- | ------------------------------ | ------------------------------------------------------------------------ |
| Linux   | amd64, arm64         | 0.2.0                          | Wird zusammen mit Gitea installiert                                      |
| Windows | amd64                | 0.5.0                          | In Gitea enthalten                                                       |
| macOS   | Apple Silicon, Intel | 0.5.0                          | Die Installation fügt die Command Line Tools von Apple automatisch hinzu |

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **Gitea**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_gitea_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Gitea rot markiert](/guide/en/deploy_gitea_02_catalog.webp "Auf Gitea klicken")
   ![Die Karte Gitea ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_gitea_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Gitea**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile Gitea rot markiert](/guide/en/deploy_gitea_04_tab.webp "Auf Gitea klicken")
   ![Der Tab Gitea zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_gitea_05_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf. Unter Linux installiert der Agent zusätzlich das Systempaket git. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_gitea_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_gitea_07_installed.webp "Auf Starten klicken")

1. Der Tab zeigt **läuft**. Klicken Sie auf **Konfigurieren**; darunter klappen die Einstellungen auf. Füllen Sie im Bereich **Administrator** die Felder **Benutzername** und **Passwort** aus. Damit melden Sie sich später bei Gitea an. **E-Mail (optional)** können Sie leer lassen.

   ![Der Tab zeigt läuft, die Schaltfläche Konfigurieren rot markiert](/guide/en/deploy_gitea_17_started.webp "Auf Konfigurieren klicken")
   ![Der Bereich Administrator, das Feld Benutzername rot markiert](/guide/en/deploy_gitea_08_config.webp "Benutzernamen und Passwort eingeben")

1. Klicken Sie auf **Administrator erstellen**. Neben **Administrator** steht nun **vorhanden**, und darunter erscheint der Benutzername. Die Installation ist abgeschlossen.

   ![Benutzername und Passwort ausgefüllt, die Schaltfläche Administrator erstellen rot markiert](/guide/en/deploy_gitea_09_admin_create.webp "Auf Administrator erstellen klicken")
   ![Der Bereich Administrator zeigt vorhanden](/guide/en/deploy_gitea_10_admin_created.webp "Vorhanden")

## Verwenden

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

1. Öffnen Sie den Client und gehen Sie zur Seite **Apps**. Suchen Sie die Zeile **Gitea**. Darunter stehen zwei Adressen: die Webadresse und die SSH-Adresse für git. Klicken Sie auf **Verwenden** und dann auf **Öffnen**.

   ![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_gitea_40_client_use.webp "Auf Verwenden klicken")
   ![Die Zeile Gitea, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_gitea_41_client_open.webp "Auf Öffnen klicken")

1. Der Browser öffnet die Startseite von Gitea. Klicken Sie oben rechts auf **Sign In**. Geben Sie den Benutzernamen und das Passwort ein, die Sie eben festgelegt haben, und klicken Sie auf **Sign In**.

   ![Die Startseite von Gitea, die Schaltfläche zum Anmelden rot markiert](/guide/en/deploy_gitea_42_home.webp "Auf Sign In klicken")
   ![Die Anmeldeseite, die Schaltfläche zum Anmelden rot markiert](/guide/en/deploy_gitea_43_login.webp "Ausfüllen und auf Sign In klicken")

1. Nach der Anmeldung öffnet sich Ihr Dashboard. Für ein neues Repository klicken Sie oben rechts auf **+**. Geben Sie unter **Repository Name** einen Namen ein. Die übrigen Felder können bleiben, wie sie sind. Scrollen Sie nach unten und klicken Sie auf **Create Repository**.

   ![Das Dashboard nach der Anmeldung](/guide/en/deploy_gitea_44_dashboard.webp "Auf + klicken")
   ![Die Seite zum Erstellen eines Repositorys, das Feld für den Namen rot markiert](/guide/en/deploy_gitea_45_new_repo.webp "Namen des Repositorys eingeben")

1. Das Repository ist angelegt. Die Seite zeigt die Klonadresse und die auszuführenden Befehle.

   ![Die Seite des neuen Repositorys mit der Klonadresse](/guide/en/deploy_gitea_46_repo.webp)

Sobald Sie im Client auf **Verwenden** geklickt haben, kann git die Klonadresse von der Seite nutzen. Möchten Sie über die SSH-Adresse klonen, fügen Sie zuerst auf der Webseite von Gitea Ihren SSH-Schlüssel hinzu.

![Die Startseite eines Repositorys mit zwei Dateien, darunter die README](/guide/en/deploy_gitea_47_repo_files.webp)

## Freigeben

Mit der [App-Freigabe](/de/share/web_share) erzeugen Sie einen Link für Gitea.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**, suchen Sie die Zeile **Gitea** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben in der Zeile Gitea rot markiert](/guide/en/deploy_gitea_20_services_share.webp)

1. Geben Sie im Dialog unter **Name** eine Bezeichnung ein, an der Sie die Freigabe erkennen. Die andere Person sieht diesen Namen nicht. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt; Sie können einen anderen Wert wählen. Klicken Sie dann auf **Link erzeugen**. Klicken Sie sofort auf **Kopieren**, senden Sie den Link an die andere Person und klicken Sie dann auf **Fertig**. Danach zeigt das Panel diesen Link nicht mehr an.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_gitea_21_share_dialog.webp "Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_gitea_22_share_generate.webp "Auf Link erzeugen klicken")
   ![Der Freigabedialog zeigt Link und QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_gitea_23_share_link.webp "Auf Kopieren klicken")

Wer den Link öffnet, sieht die Startseite von Gitea und meldet sich selbst an. Dazu legen Sie in Gitea zuerst ein Konto für diese Person an.

![Die Startseite von Gitea im Browser eines Besuchers](/guide/en/deploy_gitea_24_visitor.webp)

## Hinweise

Ist **Offene Registrierung** eingeschaltet, kann jeder mit dem Freigabelink selbst ein Konto anlegen.

Konten und Repositorys verwalten Sie auf der Webseite von Gitea selbst. Das Panel verwaltet nur den ersten Administrator.

## Einstellungen

Außer dem Administrator können die folgenden Einstellungen auf ihren Standardwerten bleiben.

| Einstellung                                  | Ort                          | Wirkung                                                           |
| -------------------------------------------- | ---------------------------- | ----------------------------------------------------------------- |
| **Offene Registrierung**                     | **Zugriff**                  | Ob Besucher selbst ein Konto anlegen können, standardmäßig aus    |
| **Port**, **Root URL**                       | **Zugriff**                  | Müssen meist nicht geändert werden                                |
| **Zugriff anwenden**                         | **Zugriff**                  | Speichert die Einstellungen der vorigen Zeilen; Gitea startet neu |
| **Passwort zurücksetzen**                    | **Administrator**            | Setzt das Passwort des Administrators zurück                      |
| **Update**, **Andere Version installieren…** | Unter dem Status auf dem Tab | Wechselt die Version; die Schritte folgen nach dieser Tabelle     |

Um die Version zu wechseln, lesen Sie zuerst die Versionszeile auf dem Tab, zum Beispiel **Installiert: 28.3.0**. Hat der Herausgeber eine neuere Version, zeigt die Zeile zusätzlich **· neueste:** und diese Version. Gehen Sie dann so vor:

1. Klicken Sie auf **Andere Version installieren…**. Der Dialog listet neuere Versionen zuerst, und **getestet** markiert die getestete Version. Eine neue Version migriert beim Start die Daten. Deshalb lässt sich Gitea nur aktualisieren: Versionen, die älter als die aktuelle sind, sind ausgegraut und nicht wählbar. Wählen Sie die gewünschte neuere Version.

   ![Die Versionszeile, die Schaltfläche Andere Version installieren rot markiert](/guide/en/deploy_gitea_30_version_button.webp "Auf Andere Version installieren klicken")
   ![Die Versionsliste, ältere Versionen als die aktuelle ausgegraut](/guide/en/deploy_gitea_31_version_dialog.webp "Ältere Versionen sind nicht wählbar")

1. Gibt es eine neuere Version, wechselt **Update** daneben direkt zur neuesten. Der Tab listet die Schritte **Zu Version … wechseln** auf und zeigt danach wieder **läuft**. Ist bereits die neueste Version installiert, ist **Update** ausgegraut.

## Deinstallieren

Klicken Sie auf dem Tab **Gitea** auf **Deinstallieren**. Der Dialog nennt, was bleibt: die Repositorys, die Konten von Gitea und die Datenbank in seinem Datenordner. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab Gitea, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_gitea_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_gitea_51_uninstall_dialog.webp "Bestätigen")

Installieren Sie Gitea erneut, funktionieren die bisherigen Repositorys und Konten wie zuvor.

Schlägt die Installation fehl, sehen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
