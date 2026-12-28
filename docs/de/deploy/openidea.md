---
title: "OpenIDEA mit einem Klick bereitstellen"
description: "Neutrino Hub installiert das quelloffene OpenIDEA mit einem Klick unter Windows, macOS oder Linux, für Browser und Desktop. Claude Code läuft direkt darin."
---

# OpenIDEA

OpenIDEA ist ein quelloffener Code-Editor nach dem Vorbild von IntelliJ IDEA, herausgegeben von l0ng-ai unter der Lizenz Apache-2.0. Neutrino Hub installiert zwei Komponenten: Den **Webdienst** nutzen Sie im Browser auf Computer, Smartphone oder Tablet. **OpenIDEA Desktop** ist ein Programm auf diesem Rechner, das Sie über das Anwendungsmenü des Systems öffnen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

Der Webdienst betreibt eine Instanz pro Konto, die Desktop-App teilen sich alle Konten. In OpenIDEA laufen Coding-Agenten direkt, zum Beispiel Claude Code und Codex dieses Kontos. Neutrino Hub unterstützt OpenIDEA ab Version 0.1.54, denn erst ab dieser Version gibt es den Webdienst.

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub |
| ------- | -------------------- | ------------------------------ |
| Linux   | amd64, arm64         | 0.7.8                          |
| Windows | amd64, arm64         | 0.7.8                          |
| macOS   | Apple Silicon, Intel | 0.7.8                          |

Unter Windows beginnt die Liste unter **Andere Version installieren…** bei 0.1.63, denn vorher hat OpenIDEA keinen Webserver für Windows veröffentlicht. Die Desktop-App lässt sich nur auf einem Rechner mit Desktop installieren. Auf einem Server mit Linux ohne Desktop wird nur der Webdienst installiert.

## Mehrere Konten

Der Webdienst von OpenIDEA läuft unter dem Standardkonto dieses Rechners, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto ihn nutzen, klicken Sie auf **Konfigurieren** und haken Sie das Konto unter **Aktivierte Konten** an. Klicken Sie dann auf **OpenIDEA anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt.

Die Desktop-App gilt für alle Konten. Jedes Konto, das sich an diesem Rechner anmelden kann, kann sie öffnen.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Haken Sie im Dialog die Karte **OpenIDEA** an. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_openidea_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte OpenIDEA rot markiert](/guide/en/deploy_openidea_02_catalog.webp "Auf OpenIDEA klicken")
   ![Die Karte OpenIDEA ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_openidea_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **OpenIDEA**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile OpenIDEA rot markiert](/guide/en/deploy_openidea_04_tab.webp "Auf OpenIDEA klicken")
   ![Der Tab OpenIDEA zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_openidea_05_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf. Der Hub holt zuerst das Programm und die Webseiten des Webdienstes aus den Release-Dateien von OpenIDEA. Das dauert 10 bis 20 Sekunden, einmal pro Version.

   Danach lädt der Agent diese Dateien und die Desktop-App herunter. Insgesamt dauert das meist einige Minuten. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_openidea_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_openidea_07_installed.webp "Auf Starten klicken")

1. Zeigt der Tab **läuft**, ist die Installation abgeschlossen. Hinter **Automatisches Update** stehen die beiden Kästchen **Webdienst** und **OpenIDEA Desktop**. Jede Komponente, die der Rechner installieren kann, ist angehakt. Auf einem Rechner ohne Desktop ist **OpenIDEA Desktop** grau.

   ![Der Tab zeigt läuft](/guide/en/deploy_openidea_17_running.webp)
   ![Die beiden Komponentenkästchen hinter Automatisches Update, beide angehakt](/guide/en/deploy_openidea_18_components.webp "Zwei Komponenten")

Brauchen Sie nur eine der beiden, entfernen Sie den Haken bei der anderen. Der Agent deinstalliert sie, und die verbleibende läuft normal weiter, siehe [Arten von Apps](/de/deploy/app_kinds#komponenten).

Haben Sie OpenIDEA unter Windows schon für den ganzen Computer installiert, nutzt das Modul Ihre Kopie und installiert keine eigene Desktop-App. Die Version ist dann auf Ihre installierte Version festgelegt, und beim Deinstallieren des Moduls bleibt diese Kopie erhalten.

## Verwenden

### Webdienst

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

Öffnen Sie den Client, wechseln Sie zur Seite **Apps** und suchen Sie die Zeile **OpenIDEA (lab)**. In der Klammer steht der Kontoname.

Klicken Sie auf **Verwenden**. Die Schaltflächen wechseln zu **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_openidea_40_client_use.webp "Auf Verwenden klicken")
![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_openidea_41_client_open.webp "Auf Öffnen klicken")

Der Browser öffnet OpenIDEA, und Sie geben kein Passwort ein. Beim ersten Öffnen erscheint die Willkommensseite.

Klicken Sie auf **Open**, wählen Sie einen Projektordner dieses Kontos und klicken Sie auf **Trust Project**. Das Projekt öffnet sich. **Terminal** unten ist ein Terminal dieses Kontos.

![OpenIDEA im Browser mit der Willkommensseite](/guide/en/deploy_openidea_16_visitor.webp "Willkommensseite")
![OpenIDEA mit einem geöffneten Projekt](/guide/en/deploy_openidea_19_project.webp "Ein geöffnetes Projekt")

Klicken Sie nach der Arbeit im Client auf **Beenden**. Die lokale Adresse schließt sich dann. Nach einem Neustart des Webdienstes ist die Anmeldung im Browser ungültig. Klicken Sie dann im Client erneut auf **Öffnen**.

Auf dem Smartphone ist der Ablauf gleich: Tippen Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**.

### Coding-Agenten

OpenIDEA findet die Coding-Agenten dieses Kontos über ihre Befehlsnamen, zum Beispiel `claude` für Claude Code und `codex` für Codex. Installieren Sie zuerst auf demselben Rechner das Modul [Claude Code](/de/deploy/claude_code) oder [Codex](/de/deploy/codex) und aktivieren Sie es für dieses Konto. OpenIDEA listet die Agenten dann beim Anlegen einer neuen Aufgabe auf.

Diese Agenten lesen die Einstellungen von Claude Code und Codex dieses Kontos. Schalten Sie im Kontoformular unter **Verfügbare Konten** für diese beiden Tools **AI-Tools nutzen das Gateway des Hubs** ein. Dann nutzen auch die Aufgaben in OpenIDEA das [AI-Gateway](/de/hub/ai_gateway). OpenIDEA kann auch selbst Anbieter festlegen, unter **Settings › Agents › Providers**. Ist dort ein Anbieter festgelegt, nutzen neue Aufgaben ihn.

### Desktop-App

Die Desktop-App ist auf dem Rechner des Agenten installiert. Öffnen Sie sie an diesem Computer. Sind Sie nicht am Computer, öffnen Sie sie über den [Remotedesktop](/de/deploy/remote_desktop).

Öffnen Sie unter Linux das Anwendungsmenü des Systems und suchen Sie **OpenIDEA**. Öffnen Sie unter Windows das Startmenü oder die Verknüpfung **OpenIDEA** auf dem Desktop. Öffnen Sie unter macOS den Ordner „Programme“ und dort **OpenIDEA**.

![Das Anwendungsmenü unter Linux, OpenIDEA rot markiert](/guide/en/deploy_openidea_45_desktop_menu.webp "OpenIDEA im Anwendungsmenü finden")
![Das Fenster von OpenIDEA Desktop](/guide/en/deploy_openidea_46_desktop_window.webp "OpenIDEA Desktop")

Jedes Konto, das die Desktop-App öffnet, behält seine eigenen Einstellungen in seinem `~/.openidea`. Die Desktop-App erscheint nicht auf der Seite **Apps** des Clients.

## Freigeben

Der Webdienst von OpenIDEA kann über die [App-Freigabe](/de/share/web_share) einen Link erzeugen. Die andere Person öffnet ihn im Browser und installiert nichts.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**. Suchen Sie die Zeile **OpenIDEA (lab)** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben der Zeile OpenIDEA (lab) rot markiert](/guide/en/deploy_openidea_12_services_share.webp)

1. Geben Sie im geöffneten Dialog unter **Name** einen Namen ein, an dem Sie die Freigabe erkennen. Die andere Person sieht diesen Namen nicht. Der gelbe Hinweis darunter besagt, dass die andere Person diese App als dieses Konto nutzt. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt; Sie können eine andere Option wählen. Klicken Sie dann auf **Link erzeugen**.

   Klicken Sie sofort auf **Kopieren**, senden Sie den Link und klicken Sie dann auf **Fertig**. Nach dem Schließen des Dialogs zeigt das Panel diesen Link nicht mehr an.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_openidea_13_share_dialog.webp "Einen Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_openidea_14_share_generate.webp "Auf Link erzeugen klicken")
   ![Der Freigabedialog zeigt Link und QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_openidea_15_share_link.webp "Auf Kopieren klicken")

Die andere Person öffnet den Link ohne Anmeldung, landet direkt in OpenIDEA und nutzt dasselbe Konto wie Sie.

## Hinweise

Die andere Person kann das Terminal öffnen und Coding-Agenten Befehle ausführen lassen, die die Dateien dieses Kontos lesen und schreiben. Senden Sie den Link deshalb nur an Personen, denen Sie vertrauen.

Ein Entwicklungsserver, den Sie in OpenIDEA starten, erscheint nicht im Client. Möchten Sie ihn nutzen, deklarieren Sie ihn wie unter [Vorhandene Dienste hinzufügen](/de/deploy/services) beschrieben.

## Einstellungen

Bis auf die aktivierten Konten können die folgenden Einstellungen auf ihren Standardwerten bleiben.

| Einstellung                                  | Ort                                           | Wirkung                                                                                                                                                                |
| -------------------------------------------- | --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**                        | **Konfigurieren** auf dem Tab                 | Jedes angehakte Konto betreibt eine Instanz des Webdienstes                                                                                                            |
| Komponentenkästchen                          | Hinter **Automatisches Update**               | Setzen oder entfernen Sie den Haken bei **Webdienst** oder **OpenIDEA Desktop**, installiert oder deinstalliert der Agent diese Komponente nach oder deinstalliert sie |
| **Update**, **Andere Version installieren…** | Unter dem Status auf dem Tab                  | Wechselt die Version, die Schritte stehen unter [Version wechseln](/de/deploy/on_a_machine#version-wechseln)                                                           |
| **AI-Tools nutzen das Gateway des Hubs**     | Das Kontoformular unter **Verfügbare Konten** | Ist die Zeile von Claude Code oder Codex eingeschaltet, nutzt dieser Agent in OpenIDEA das [AI-Gateway](/de/hub/ai_gateway)                                            |
| Anbieter                                     | **Settings** in OpenIDEA                      | Der unter **Agents › Providers** festgelegte Anbieter gilt für danach angelegte Aufgaben                                                                               |

## Deinstallieren

Klicken Sie auf dem Tab **OpenIDEA** auf **Deinstallieren**. Der Dialog nennt, was bleibt: die Einstellungen und Projektdaten jedes Kontos in `~/.openidea` und die Projekte selbst. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab OpenIDEA, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_openidea_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_openidea_51_uninstall_dialog.webp "Bestätigen")

Bei Fehlermeldungen sehen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
