---
title: "Codeg mit einem Klick bereitstellen"
description: "Neutrino Hub stellt Codeg mit einem Klick unter Windows, macOS und Linux bereit. Sie nutzen Claude Code, Codex und OpenCode auf einer Webseite und setzen die Unterhaltung auf dem Smartphone fort."
---

# Codeg

Codeg ist ein Arbeitsbereich für AI-Programmierung. Sie können Claude Code, Codex, OpenCode und Gemini auf einer Webseite nutzen und eine Unterhaltung auf einem anderen Gerät fortsetzen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.1" />

Pro Konto läuft eine Instanz von Codeg. Nutzen Sie nur Claude Code und möchten Sie eine einfachere Seite, verwenden Sie stattdessen [CloudCLI](/de/deploy/cloudcli).

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub |
| ------- | -------------------- | ------------------------------ |
| Linux   | amd64, arm64         | 0.5.1                          |
| Windows | amd64                | 0.5.1                          |
| macOS   | Apple Silicon, Intel | 0.5.1                          |

## Mehrere Konten

Codeg läuft unter dem Standardkonto dieses Rechners, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto es nutzen, klicken Sie auf **Konfigurieren**, haken Sie das Konto unter **Aktivierte Konten** an und klicken Sie auf **Codeg anwenden**. Die Schritte stehen unter [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen).

## Installieren

Codeg nutzt die AI-Tools, die in Ihrem Konto installiert sind. Das sind eigene Programme. Installieren Sie zuerst die gewünschten Tools unter Ihrem Konto auf diesem Rechner und melden Sie sich bei jedem an. Einige dieser Tools haben eigene Module: [Claude Code](/de/deploy/claude_code), [Codex](/de/deploy/codex), [OpenCode](/de/deploy/opencode) und [Gemini CLI](/de/deploy/gemini_cli).

Codeg führt das OpenCode aus, das das Modul OpenCode installiert hat. Sie installieren oder aktualisieren deshalb kein OpenCode in Codeg, und beide teilen dieselben Sitzungen. Meldet Codeg, dass OpenCode zu alt ist, betrifft das eine eigene Kopie. Diese Kopie hat eine ältere Version von Codeg installiert. Sie können sie in den Einstellungen von Codeg aktualisieren, und sie liest dieselben Sitzungen.

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **Codeg**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_codeg_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Codeg rot markiert](/guide/en/deploy_codeg_02_catalog.webp "Auf Codeg klicken")
   ![Die Karte Codeg ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_codeg_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Codeg**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile Codeg rot markiert](/guide/en/deploy_codeg_04_tab.webp "Auf Codeg klicken")
   ![Der Tab Codeg zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_codeg_05_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf. Er installiert zuerst den Server von Codeg und dann das mitgelieferte Node.js. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_codeg_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_codeg_07_installed.webp "Auf Starten klicken")

1. Zeigt der Tab **läuft**, ist die Installation abgeschlossen.

   ![Der Tab zeigt läuft](/guide/en/deploy_codeg_17_running.webp)

## Verwenden

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

Öffnen Sie den Client, wechseln Sie zur Seite **Apps** und suchen Sie die Zeile **Codeg (lab)**; in Klammern steht der Kontoname. Klicken Sie auf **Verwenden**. Die Zeile zeigt dann die Schaltflächen **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_codeg_40_client_use.webp "Auf Verwenden klicken")
![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_codeg_41_client_open.webp "Auf Öffnen klicken")

Der Browser öffnet direkt den Arbeitsbereich, und Sie geben kein Passwort ein. Erscheint die Anmeldeseite von Codeg, kehren Sie zum Client zurück und klicken Sie erneut auf **Öffnen**.

Codeg verbindet sich mit jedem Tool über einen Adapter. Der Adapter ist ein anderes Programm als das Tool in Ihrem Konto. Installieren Sie den Adapter eines Tools, bevor Sie das Tool zum ersten Mal nutzen:

1. In der Mitte des Arbeitsbereichs meldet eine rote Zeile, dass der Adapter dieses Tools nicht installiert ist. Klicken Sie auf diesen Text. In einem neuen Browser-Tab öffnet sich die Seite **Agents** unter **Settings**; links stehen alle Tools.

   ![Der Arbeitsbereich, der rote Hinweis auf den fehlenden Adapter rot markiert](/guide/en/deploy_codeg_20_workspace.webp "Auf den roten Text klicken")
   ![Die Liste der Agenten auf der Einstellungsseite](/guide/en/deploy_codeg_21_agents_settings.webp "Die Seite Agents")

1. Klicken Sie unter **Version Status** auf **Install**. Codeg lädt den Adapter aus der offiziellen npm-Registry herunter, meist in weniger als einer Minute. Zeigt die Einstellungsseite nur HTTP 502, laden Sie die Seite einmal neu.

   ![Die Details eines Agenten, die Schaltfläche Install rot markiert](/guide/en/deploy_codeg_22_agent_install.webp)

Wählen Sie zurück im Arbeitsbereich über dem Eingabefeld das Tool. Geben Sie ein, was es tun soll, und klicken Sie auf die Schaltfläche zum Senden. Mit **Open Folder** links wählen Sie Ihr Projekt.

Klicken Sie nach der Arbeit im Client auf **Beenden**. Auf dem Smartphone ist der Ablauf gleich: Tippen Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**.

![Der Arbeitsbereich von Codeg auf dem Smartphone](/guide/en/deploy_codeg_60_phone.webp)

## Freigeben

Codeg kann über die [App-Freigabe](/de/share/web_share) einen Link erzeugen, den der Besucher im Browser öffnet.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**, suchen Sie die Zeile **Codeg (lab)** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben der Zeile Codeg (lab) rot markiert](/guide/en/deploy_codeg_12_services_share.webp)

1. Geben Sie im Dialog unter **Name** einen Namen ein, an dem Sie den Link erkennen; nur Sie sehen ihn. Laut dem gelben Hinweis darunter nutzt der Besucher diese App als dieses Konto. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt, und Sie können eine andere Option wählen. Klicken Sie auf **Link erzeugen**.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_codeg_13_share_dialog.webp "Einen Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_codeg_14_share_generate.webp "Auf Link erzeugen klicken")

1. Klicken Sie sofort auf **Kopieren** und senden Sie den Link an den Besucher. Klicken Sie dann auf **Fertig**, um den Dialog zu schließen. Nach dem Schließen zeigt das Panel den Link nicht mehr an.

   ![Der Freigabedialog zeigt Link und QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_codeg_15_share_link.webp "Auf Kopieren klicken")

Der Besucher öffnet den Link und gelangt ohne Anmeldung in den Arbeitsbereich. Er nutzt dasselbe Konto und dasselbe AI-Kontingent wie Sie.

![Der Arbeitsbereich von Codeg im Browser des Besuchers](/guide/en/deploy_codeg_16_visitor.webp)

## Hinweise

Die Tools in einer Sitzung laufen unter diesem Konto. Sie können dessen Dateien lesen und schreiben und Befehle ausführen. Der Besucher kann das ebenso. Senden Sie den Link deshalb nur an Personen, denen Sie vertrauen.

Jede offene Sitzung belegt etwa 300 MB Arbeitsspeicher. Codeg gibt ihn einige Minuten nach dem Schließen der Seite wieder frei.

Die Tools brauchen eine Verbindung zu einem AI-Dienst. Sie können sich in diesem Konto selbst anmelden. Sie können auch das Konto bearbeiten und unter **AI-Tools nutzen das Gateway des Hubs** die Zeilen **Claude Code** und **Codex** einschalten. Die Sitzungen dieser beiden Tools in Codeg nutzen dann das AI-Gateway.

Die eigene Einstellung **Model Providers** von Codeg schreibt in dieselben Dateien. Solange diese Zeilen eingeschaltet sind, haben die Zeilen Vorrang.

Unten rechts im Arbeitsbereich kann ein Hinweis auf eine neue Version erscheinen. Das Panel verwaltet die Version, und nur das Panel wechselt sie: Klicken Sie dort auf **Update**.

## Einstellungen

Bis auf die aktivierten Konten können die folgenden Einstellungen auf ihren Standardwerten bleiben.

| Einstellung                                                                  | Ort                                           | Wirkung                                                                             |
| ---------------------------------------------------------------------------- | --------------------------------------------- | ----------------------------------------------------------------------------------- |
| **Aktivierte Konten**                                                        | **Konfigurieren** auf dem Tab                 | Jedes angehakte Konto betreibt eine Instanz                                         |
| **Update**, **Andere Version installieren…**                                 | Unter dem Status auf dem Tab                  | Wechselt die Version; die Schritte folgen auf diese Tabelle                         |
| **Claude Code** und **Codex** unter **AI-Tools nutzen das Gateway des Hubs** | Das Kontoformular unter **Verfügbare Konten** | Die Sitzungen von Claude Code und Codex nutzen das [AI-Gateway](/de/hub/ai_gateway) |

Die Versionszeile auf dem Tab zeigt die aktuelle Version und die neueste Version des Herausgebers. So wechseln Sie die Version:

1. Klicken Sie auf **Andere Version installieren…**. Der Dialog listet neuere Versionen zuerst: **getestet** markiert eine getestete Version, **ungetestet** eine neuere, und ein Haken die installierte. Klicken Sie auf die gewünschte Version.

   ![Die Versionszeile, die Schaltfläche Andere Version installieren rot markiert](/guide/en/deploy_codeg_30_version_button.webp "Auf Andere Version installieren klicken")
   ![Die Versionsliste, eine Version rot markiert](/guide/en/deploy_codeg_31_version_dialog.webp "Auf eine Version klicken")

1. Nach dem Schließen des Dialogs wechselt der Tab die Version. Zeigt der Tab wieder **läuft**, steht in der Versionszeile die neue Version.

   ![Der Tab zeigt wird installiert, der erste Schritt ist der Wechsel zur Version](/guide/en/deploy_codeg_32_version_switching.webp "Wird gewechselt")
   ![Die Versionszeile zeigt die neue Version, die Schaltfläche Update rot markiert](/guide/en/deploy_codeg_33_version_older.webp "Wechsel abgeschlossen")

Möchten Sie zur getesteten Version zurück, klicken Sie im Dialog ganz oben auf **Der getesteten Version folgen**.

## Deinstallieren

Klicken Sie auf dem Tab **Codeg** auf **Deinstallieren**. Der Dialog nennt den Ordner, in dem die Daten jedes Kontos erhalten bleiben. Dort liegen die Datenbank, die hochgeladenen Dateien und die von Codeg installierten Tools. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab Codeg, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_codeg_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_codeg_51_uninstall_dialog.webp "Bestätigen")

Funktioniert Codeg nicht, sehen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
