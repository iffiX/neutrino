---
title: "Ayakaleaf mit einem Klick bereitstellen"
description: "Neutrino Hub stellt Ayakaleaf mit einem Klick unter Windows, macOS und Linux bereit. Sie öffnen Ihren LaTeX-Editor auf jedem Smartphone und Laptop und geben ihn per Link für Mitautoren frei."
---

# Ayakaleaf

Ayakaleaf ist ein Webeditor für wissenschaftliche Arbeiten in LaTeX. Sie können gemeinsam mit anderen schreiben, und die Arbeiten liegen auf Ihrem eigenen Computer.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Ayakaleaf läuft im Modul [Container](/de/deploy/containers), mit einer einzigen Instanz pro Rechner. Die Oberfläche ist auf Englisch und ähnelt Overleaf.

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub |
| ------- | -------------------- | ------------------------------ |
| Linux   | amd64, arm64         | 0.6.0                          |
| Windows | amd64                | 0.6.0                          |
| macOS   | Apple Silicon, Intel | 0.6.0                          |

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **Ayakaleaf**. Die Karte zeigt **Benötigt: Container**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_ayakaleaf_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Ayakaleaf rot markiert](/guide/en/deploy_ayakaleaf_02_catalog.webp "Auf Ayakaleaf klicken")
   ![Die Karte Ayakaleaf ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_ayakaleaf_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Ayakaleaf**, und rechts erscheint ihr Tab. Klicken Sie auf **Installieren**. Ist das Modul Container noch nicht installiert, erscheint zuerst eine Rückfrage, und **Ja** installiert beide Module. Auf den Bildern ist das Modul Container schon installiert, deshalb erscheint keine Rückfrage.

   ![Die Modulliste, die Zeile Ayakaleaf rot markiert](/guide/en/deploy_ayakaleaf_04_tab.webp "Auf Ayakaleaf klicken")
   ![Der Tab Ayakaleaf zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_ayakaleaf_05_install.webp "Auf Installieren klicken")

1. Bei der ersten Installation unter Windows und macOS erscheint danach der Dialog **Ausführungseinstellungen**. Prüfen Sie **CPUs**, **Arbeitsspeicher (GiB)** und **Datenträgerlimit (GiB)** und klicken Sie auf **Installieren**. Die Einzelheiten stehen unter [Apps, die Container brauchen](/de/deploy/on_a_machine#apps-die-container-brauchen). Unter Linux gibt es diesen Dialog nicht.

   ![Der Dialog Ausführungseinstellungen, die Schaltfläche Installieren rot markiert](/guide/en/containers_run_settings.webp)

1. Braucht Windows einen Neustart, zeigt der Tab einen Hinweis und daneben **Jetzt neu starten**. Klicken Sie auf **Jetzt neu starten**. Nach dem Neustart des Computers läuft die Installation automatisch weiter.

   ![Der Tab Ayakaleaf meldet, dass Windows neu starten muss, die Schaltfläche Jetzt neu starten rot markiert](/guide/en/deploy_ayakaleaf_10_reboot.webp)

1. Der Tab listet jeden Schritt auf. Er lädt drei Images herunter, das dauert einige Minuten. Zum Abbrechen klicken Sie auf **Abbrechen**. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_ayakaleaf_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_ayakaleaf_07_installed.webp "Auf Starten klicken")

1. Beim ersten Start initialisiert Ayakaleaf die Datenbank, legt den Administrator an und installiert die chinesischen TeX-Pakete. Das dauert einige Minuten bis über zehn Minuten, und der Start läuft weiter, wenn Sie die Seite schließen. Zum Abbrechen klicken Sie auf **Abbrechen**. Zeigt der Tab **läuft**, ist die Installation abgeschlossen.

   ![Der Tab führt den Schritt aus, der auf den Start der App wartet, die Schaltfläche Abbrechen rot markiert](/guide/en/deploy_ayakaleaf_08_first_start.webp "Erster Start")
   ![Der Tab zeigt läuft](/guide/en/deploy_ayakaleaf_09_running.webp "Läuft")

## Verwenden

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

1. Öffnen Sie den Client, wechseln Sie zur Seite **Apps** und suchen Sie die Zeile **Ayakaleaf**. Klicken Sie auf **Verwenden**. Die Zeile zeigt dann die Schaltflächen **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

   ![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_ayakaleaf_40_client_use.webp "Auf Verwenden klicken")
   ![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_ayakaleaf_41_client_open.webp "Auf Öffnen klicken")

1. Der Browser öffnet die Projektliste. Sie geben kein Passwort ein und sind direkt als Administrator angemeldet. Klicken Sie auf **Create a new project** und wählen Sie **Blank project**, um ein leeres Projekt anzulegen.

   ![Die Projektliste, Create a new project rot markiert](/guide/en/deploy_ayakaleaf_30_projects.webp "Auf Create a new project klicken")
   ![Das Menü ist geöffnet, Blank project rot markiert](/guide/en/deploy_ayakaleaf_31_new_menu.webp "Blank project wählen")

1. Geben Sie einen Projektnamen ein und klicken Sie auf **Create**. Im geöffneten Editor steht links der Quelltext und rechts das PDF. Um auf Chinesisch zu schreiben, klicken Sie unten links auf das Zahnrad.

   Stellen Sie **Compiler** von **pdfLaTeX** auf **XeLaTeX** um und schließen Sie den Dialog mit Esc. Der erste Start hat die chinesischen Pakete installiert, beginnen Sie das Dokument deshalb mit `\documentclass{ctexart}`.

   ![Der Dialog für ein neues Projekt, die Schaltfläche Create rot markiert](/guide/en/deploy_ayakaleaf_32_new_name.webp "Auf Create klicken")
   ![Der Dialog Einstellungen, das Feld Compiler rot markiert, XeLaTeX gewählt](/guide/en/deploy_ayakaleaf_33_compiler.webp "XeLaTeX wählen")

1. Klicken Sie nach dem Schreiben rechts oben auf **Recompile**. Das kompilierte PDF erscheint rechts.

   ![Der Editor, die Schaltfläche Recompile rot markiert](/guide/en/deploy_ayakaleaf_34_editor.webp "Auf Recompile klicken")
   ![Links der Quelltext, rechts das kompilierte chinesische PDF](/guide/en/deploy_ayakaleaf_35_pdf.webp "Das kompilierte PDF")

Klicken Sie nach der Arbeit im Client auf **Beenden**. Auf dem Smartphone ist der Ablauf gleich: Tippen Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**.

## Freigeben

Ayakaleaf kann über die [App-Freigabe](/de/share/web_share) einen Link erzeugen. Jeder Link hat ein eigenes Gastkonto. Der Besucher meldet sich deshalb an, ohne sich zu registrieren oder ein Passwort einzugeben.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**, suchen Sie die Zeile **Ayakaleaf** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben der Zeile Ayakaleaf rot markiert](/guide/en/deploy_ayakaleaf_20_services_share.webp)

1. Geben Sie im Dialog unter **Name** einen Namen ein, an dem Sie den Link erkennen. Nur Sie sehen diesen Namen. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt, und Sie können eine andere Option wählen. Klicken Sie auf **Link erzeugen**.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_ayakaleaf_21_share_dialog.webp "Einen Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_ayakaleaf_22_share_generate.webp "Auf Link erzeugen klicken")

1. Klicken Sie sofort auf **Kopieren** und senden Sie den Link an den Besucher. Lassen Sie den Dialog offen, denn nach dem Schließen zeigt das Panel den Link nicht mehr an.

   ![Der Freigabedialog zeigt Link und QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_ayakaleaf_23_share_link.webp "Auf Kopieren klicken")

Unter dem Link zeigt der Dialog außerdem eine Gastadresse in der Form `guest-a1b2@share.neutrino`. Das Bild zeigt eine Beispieladresse. Kopieren Sie diese Adresse für die folgende Einladung und klicken Sie dann auf **Fertig**. Zeigt der **Status** der Freigabe **wird vorbereitet**, warten Sie einen Moment, bevor Sie weitermachen.

Der Besucher sieht nur die Projekte, zu denen Sie diese Gastadresse einladen. Senden Sie deshalb auch eine Einladung.

Öffnen Sie das Projekt und klicken Sie oben rechts auf **Share**. Fügen Sie die Gastadresse unter **Add email address** ein und klicken Sie auf **Invite**. Darunter erscheint eine neue Zeile mit dieser Adresse und **Editor**.

Die Meldung **Invite not yet accepted.** daneben können Sie ignorieren. Die Einladung wird automatisch angenommen, wenn der Besucher den Link öffnet.

![Der Dialog Share Project, die Schaltfläche Invite rot markiert](/guide/en/deploy_ayakaleaf_36_share_project.webp "Auf Invite klicken")
![Im Dialog steht eine neue Zeile mit der Gastadresse](/guide/en/deploy_ayakaleaf_37_invited.webp "Eine neue Zeile")

Öffnet der Besucher den Link, erscheint direkt die Projektliste.

![Die Projektliste im Browser des Besuchers](/guide/en/deploy_ayakaleaf_24_visitor.webp)

Wird die Freigabe widerrufen oder läuft sie ab, wird auch dieses Gastkonto gelöscht. Seine Änderungen bleiben im Projekt erhalten.

## Hinweise

Alle Kompilierungen laufen im selben Container ohne Trennung voneinander. Senden Sie den Link deshalb nur an Personen, denen Sie vertrauen.

Ayakaleaf belegt im Leerlauf etwa 1,6 GB Arbeitsspeicher und etwa 5,5 GB Speicherplatz. Unter Windows und macOS muss die virtuelle Maschine 3 GiB Arbeitsspeicher reservieren. Bei zu wenig Arbeitsspeicher zeigt der Tab den empfohlenen Wert. Zu wenig Arbeitsspeicher verhindert den Betrieb nicht, macht ihn aber langsamer.

Bei einem Versionswechsel werden die TeX-Pakete neu installiert. Das dauert wieder einige Minuten.

Ayakaleaf erlaubt höchstens 10 ZIP-Downloads pro Minute. Über diesem Limit zeigt die Seite einen Fehler. Nach dem Neuladen der Seite funktioniert es wieder.

Die Git-Synchronisierung von Ayakaleaf ist nicht verfügbar.

## Einstellungen

Der Tab von Ayakaleaf hat keine Schaltfläche **Konfigurieren**. Bis auf die Version können die folgenden Einstellungen auf ihren Standardwerten bleiben.

![Die Zeile Ayakaleaf unter Andere Apps im Kontoformular](/guide/en/deploy_ayakaleaf_47_config.webp)

| Einstellung                                  | Ort                                                                                                  | Wirkung                                                                                                                                                                            |
| -------------------------------------------- | ---------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Die Zeile **Ayakaleaf** und ihr **Modell**   | Das Kontoformular des Standardkontos, **Andere Apps** unter **AI-Tools nutzen das Gateway des Hubs** | Ob der AI-Assistent im Editor das [AI-Gateway](/de/hub/ai_gateway) nutzt und mit welchem Modell. Nach einer Änderung startet Ayakaleaf neu, und offene Editoren verbinden sich neu |
| **Update**, **Andere Version installieren…** | Unter dem Status auf dem Tab                                                                         | Wechselt die Version, die Schritte stehen unter [Version wechseln](/de/deploy/on_a_machine#version-wechseln)                                                                       |

Die Zeile **Ayakaleaf** erscheint unter **Andere Apps** erst, nachdem Sie auf **Installieren** geklickt haben. Schalten Sie die Zeile aus, nutzt Ayakaleaf das AI-Gateway nicht mehr und startet neu. Das in der Zeile gewählte **Modell** bleibt erhalten und gilt wieder, wenn Sie die Zeile einschalten.

Ayakaleaf lässt nur Upgrades zu. Eine ältere Version kann Daten, die eine neuere migriert hat, nicht immer lesen. In der Liste unter **Andere Version installieren…** sind Versionen, die älter als die installierte sind, grau und nicht wählbar.

![Die Versionsliste, ältere Versionen als die installierte sind grau](/guide/en/deploy_ayakaleaf_44_version_dialog.webp)

## Deinstallieren

Klicken Sie auf dem Tab **Ayakaleaf** auf **Deinstallieren**. Der rote Text im Dialog warnt, dass Arbeiten und Projekte endgültig gelöscht werden. Laden Sie zuerst in Ayakaleaf die Projekte herunter, die Sie behalten möchten. Klicken Sie danach auf das rote **Deinstallieren**.

![Der Tab Ayakaleaf, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_ayakaleaf_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, roter Text warnt vor dem Löschen der Daten](/guide/en/deploy_ayakaleaf_51_uninstall_dialog.webp "Bestätigen")

Beim Deinstallieren von Ayakaleaf bleibt das Modul Container installiert.

Bleibt die Installation oder der Start bei einem Schritt stehen, sehen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
