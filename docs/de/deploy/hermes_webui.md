---
title: "Hermes WebUI mit einem Klick bereitstellen"
description: "Neutrino Hub stellt Hermes WebUI mit einem Klick unter Windows, macOS und Linux bereit: ein AI-Assistent mit Gedächtnis und Fähigkeiten, jederzeit auf dem Smartphone geöffnet und per Link freigegeben."
---

# Hermes WebUI

Hermes WebUI ist die Weboberfläche des AI-Assistenten Hermes Agent. Hermes Agent hat ein Gedächtnis und Fähigkeiten, und Sie öffnen ihn jederzeit auf dem Smartphone.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Hermes WebUI läuft im Modul [Container](/de/deploy/containers), mit einer Instanz pro Rechner. Alle, die es nutzen, teilen sich dieselben Unterhaltungen.

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub |
| ------- | -------------------- | ------------------------------ |
| Linux   | amd64, arm64         | 0.6.0                          |
| Windows | amd64                | 0.6.0                          |
| macOS   | Apple Silicon, Intel | 0.6.0                          |

## Installieren

Hermes WebUI richtet sich nach der Zeile **Hermes WebUI** im Tab **Andere Apps**. Diese Zeile steht beim Standardkonto unter **AI-Tools nutzen das Gateway des Hubs**. Ist die Zeile eingeschaltet, kommt jedes Modell darin vom AI-Gateway. Fügen Sie deshalb vorher im [AI-Gateway](/de/hub/ai_gateway) einen API-Schlüssel oder ein Abonnementkonto hinzu. Die Zeile erscheint, nachdem Sie auf **Installieren** geklickt haben. Bearbeiten Sie dann das Standardkonto auf der Rechnerseite und schalten Sie die Zeile ein, wie unter [Dem Hub beigetretene Rechner](/de/hub/ai_gateway#dem-hub-beigetretene-rechner) beschrieben.

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **Hermes WebUI**; die Karte zeigt **Benötigt: Container**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_hermes_webui_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Hermes WebUI rot markiert](/guide/en/deploy_hermes_webui_02_catalog.webp "Auf Hermes WebUI klicken")
   ![Die Karte Hermes WebUI ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_hermes_webui_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Hermes WebUI**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**. Ist das Modul Container noch nicht installiert, erscheint zuerst eine Rückfrage, und **Ja** installiert beide Module. Auf den Bildern ist das Modul Container bereits installiert, deshalb erscheint keine Rückfrage.

   ![Die Modulliste, die Zeile Hermes WebUI rot markiert](/guide/en/deploy_hermes_webui_04_tab.webp "Auf Hermes WebUI klicken")
   ![Der Tab Hermes WebUI zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_hermes_webui_05_install.webp "Auf Installieren klicken")

1. Bei der ersten Installation unter Windows und macOS erscheint anschließend der Dialog **Ausführungseinstellungen**. Prüfen Sie **CPUs**, **Arbeitsspeicher (GiB)** und **Datenträgerlimit (GiB)** und klicken Sie auf **Installieren**. Details stehen unter [Apps, die Container brauchen](/de/deploy/on_a_machine#apps-die-container-brauchen). Unter Linux gibt es diesen Dialog nicht.

   ![Der Dialog Ausführungseinstellungen, die Schaltfläche Installieren rot markiert](/guide/en/containers_run_settings.webp)

1. Ist unter Windows ein Neustart nötig, zeigt der Tab einen Hinweis mit der Schaltfläche **Jetzt neu starten**. Klicken Sie auf **Jetzt neu starten**. Nach dem Neustart des Computers läuft die Installation automatisch weiter.

   ![Der Tab Hermes WebUI meldet, dass Windows neu starten muss, die Schaltfläche Jetzt neu starten rot markiert](/guide/en/deploy_hermes_webui_10_reboot.webp)

1. Der Tab listet jeden Schritt auf. Dabei lädt der Agent zwei Images herunter, was einige Minuten dauert. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_hermes_webui_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_hermes_webui_07_installed.webp "Auf Starten klicken")

1. Dieser Schritt führt **Erster Start** aus, der beim ersten Mal einige Minuten dauert. Zeigt der Tab **läuft**, ist die Installation abgeschlossen.

   ![Der Tab führt gerade den Schritt Erster Start aus](/guide/en/deploy_hermes_webui_08_first_start.webp "Erster Start")
   ![Der Tab zeigt läuft](/guide/en/deploy_hermes_webui_09_running.webp "Läuft")

## Verwenden

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

1. Öffnen Sie den Client und gehen Sie zur Seite **Apps**. Suchen Sie die Zeile **Hermes WebUI** und klicken Sie auf **Verwenden**. Die Zeile zeigt dann die Schaltflächen **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

   ![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_hermes_webui_40_client_use.webp "Auf Verwenden klicken")
   ![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_hermes_webui_41_client_open.webp "Auf Öffnen klicken")

1. Der Browser öffnet die Seite, bereits angemeldet. Geben Sie Ihre Frage in das Eingabefeld unten ein und senden Sie sie ab. Eine neue Unterhaltung nutzt das [Standardmodell](/de/hub/ai_gateway#standardmodell) des AI-Gateways. Das Modell wechseln Sie in der Liste neben dem Eingabefeld. Sie zeigt die Modelle, die das AI-Gateway bereitstellt.

   ![Hermes WebUI im Browser](/guide/en/deploy_hermes_webui_24_visitor.webp)

Wenn Sie fertig sind, kehren Sie zum Client zurück und klicken auf **Beenden**. Auf dem Smartphone geht es genauso: Tippen Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**.

## Freigeben

Mit der [App-Freigabe](/de/share/web_share) erzeugen Sie einen Link für Hermes WebUI, den der Besucher im Browser öffnet.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**, suchen Sie die Zeile **Hermes WebUI** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben in der Zeile Hermes WebUI rot markiert](/guide/en/deploy_hermes_webui_20_services_share.webp)

1. Geben Sie im Dialog unter **Name** eine Bezeichnung ein, an der Sie den Link erkennen. Nur Sie sehen diesen Namen. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt; Sie können einen anderen Wert wählen. Klicken Sie auf **Link erzeugen**.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_hermes_webui_21_share_dialog.webp "Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_hermes_webui_22_share_generate.webp "Auf Link erzeugen klicken")

1. Klicken Sie sofort auf **Kopieren** und senden Sie den Link an den Besucher. Klicken Sie dann auf **Fertig**, um den Dialog zu schließen. Danach zeigt das Panel diesen Link nicht mehr an.

   ![Der Freigabedialog zeigt Link und QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_hermes_webui_23_share_link.webp "Auf Kopieren klicken")

Der gelbe Hinweis im Dialog nennt das Konto hermeswebui. Unter diesem Konto läuft Hermes WebUI in seinem Container. Der Besucher öffnet den Link, ohne sich anzumelden, und sieht die Seite aus dem Abschnitt Verwenden.

## Hinweise

Alle, die Hermes WebUI nutzen, teilen sich dieselben Unterhaltungen, dasselbe Gedächtnis und denselben Arbeitsbereich. Der Besucher sieht Ihre Unterhaltungen und verbraucht Ihr AI-Kontingent.

Ein Freigabelink, den die Seite von Hermes selbst erzeugt, öffnet sich nur in einem angemeldeten Browser.

Hermes WebUI belegt auf dem Datenträger etwa 3,2 GB für seine Images und etwa 2,4 GB für seinen Cache. Unter Windows und macOS teilen sich alle Container-Apps den Arbeitsspeicher einer virtuellen Maschine; diese App braucht davon 1 GiB.

Stoppt das Modul Container, zeigt auch Hermes WebUI **gestoppt**. Startet es wieder, läuft auch Hermes WebUI wieder.

## Einstellungen

Hermes WebUI hat keine Schaltfläche **Konfigurieren**, und sein Tab enthält nur den Status, das Journal und die Aktionsschaltflächen. Das Modell wählen Sie auf der Seite von Hermes.

Schalten Sie im Standardkonto die Zeile **Hermes WebUI** aus, nutzt Hermes WebUI das AI-Gateway nicht mehr. Das Standardmodell und die anderen Einstellungen, die Sie auf der Seite gespeichert haben, bleiben erhalten. Schalten Sie die Zeile wieder ein, nutzt Hermes WebUI wieder das AI-Gateway.

Die Seite von Hermes ist standardmäßig dunkel. Für die helle Darstellung klicken Sie links unten auf der Seite auf das Zahnrad und wählen unter **Appearance** bei **Theme** die Option **Light**.

![Die Seite Appearance, Light unter Theme rot markiert](/guide/en/deploy_hermes_webui_25_theme.webp)

Die Version ist festgelegt, deshalb listet der Dialog **Andere Version installieren…** nur eine Version, die sich nicht wählen lässt. Die zwei Images sind ein gemeinsam getestetes Paar, und jede neue Version von Neutrino Hub aktualisiert sie.

## Deinstallieren

Klicken Sie auf dem Tab **Hermes WebUI** auf **Deinstallieren**. Der rote Text im Dialog warnt, dass die Unterhaltungen, die Einstellungen und die Dateien im Arbeitsbereich endgültig gelöscht werden. Kopieren Sie zuerst alles heraus, was Sie behalten möchten, und klicken Sie dann auf das rote **Deinstallieren**.

![Der Tab Hermes WebUI, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_hermes_webui_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, roter Text warnt vor dem Löschen der Daten](/guide/en/deploy_hermes_webui_51_uninstall_dialog.webp "Bestätigen")

Nach dem Deinstallieren von Hermes WebUI bleibt das Modul Container installiert.

Startet Hermes WebUI nicht, sehen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
