---
title: "CloudCLI mit einem Klick bereitstellen"
description: "Neutrino Hub stellt CloudCLI mit einem Klick unter Windows, macOS und Linux bereit. Claude Code erhält eine Weboberfläche, und Sie programmieren mit AI auch auf dem Smartphone weiter."
---

# CloudCLI

CloudCLI ist eine Weboberfläche für AI-Programmiertools wie Claude Code. Über sie lassen Sie vom Smartphone aus ein AI-Tool den Code auf Ihrem Computer ändern.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

Pro Konto läuft eine Instanz von CloudCLI. Aktivieren Sie es deshalb für jedes Konto, unter dem Sie es nutzen. Möchten Sie mehrere AI-Tools auf einer Webseite nutzen, nehmen Sie stattdessen [Codeg](/de/deploy/codeg).

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub |
| ------- | -------------------- | ------------------------------ |
| Linux   | amd64, arm64         | 0.5.0                          |
| Windows | amd64                | 0.5.0                          |
| macOS   | Apple Silicon, Intel | 0.5.0                          |

## Mehrere Konten

CloudCLI läuft unter dem Standardkonto dieses Rechners, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto es nutzen, klicken Sie auf **Konfigurieren**, haken Sie das Konto unter **Aktivierte Konten** an und klicken Sie auf **CloudCLI anwenden**. Die Schritte stehen unter [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen).

## Installieren

CloudCLI enthält eine eigene Kopie von Claude Code. Geben Sie ihm vor der Installation Zugriff auf ein Modell.

Für die empfohlene Einrichtung fügen Sie auf der Seite **AI** des Hubs ein Abonnement oder einen API-Schlüssel hinzu. Bearbeiten Sie dann dieses Konto. Schalten Sie unter **AI-Tools nutzen das Gateway des Hubs** im Tab **Coding-Agent** die Zeile **Claude Code** ein, wie [AI-Gateway](/de/hub/ai_gateway) beschreibt. Codex in CloudCLI folgt der Zeile **Codex**.

Ohne das AI-Gateway melden Sie sich zuerst mit Ihrem Konto von Claude bei Claude Code an. Installieren Sie dazu zum Beispiel das Modul [Claude Code](/de/deploy/claude_code) und führen Sie im Terminal `claude` aus. Die Anmeldung wird in `~/.claude` dieses Kontos gespeichert, und CloudCLI nutzt sie mit.

CloudCLI sucht `claude` nur in den folgenden Ordnern, darunter dem Ordner, den der offizielle Installationsbefehl nutzt:

| System  | Ordner                                                         |
| ------- | -------------------------------------------------------------- |
| Linux   | `~/.local/bin`, `~/bin`, `/usr/local/bin`, `/usr/bin`          |
| macOS   | `~/.local/bin`, `~/bin`, `/opt/homebrew/bin`, `/usr/local/bin` |
| Windows | `%APPDATA%\npm` oder ein Ordner im `PATH` dieses Kontos        |

Installieren Sie CloudCLI im Panel:

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **CloudCLI**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_cloudcli_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte CloudCLI rot markiert](/guide/en/deploy_cloudcli_02_catalog.webp "Auf CloudCLI klicken")
   ![Die Karte CloudCLI ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_cloudcli_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **CloudCLI**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile CloudCLI rot markiert](/guide/en/deploy_cloudcli_04_tab.webp "Auf CloudCLI klicken")
   ![Der Tab CloudCLI zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_cloudcli_05_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf. Der erste Schritt installiert das mitgelieferte Node.js und ist schnell fertig. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert, der erste Schritt ist Node.js installieren](/guide/en/deploy_cloudcli_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_cloudcli_07_installed.webp "Auf Starten klicken")

1. Der Tab zeigt den Schritt **npm für lab ausführen**, der CloudCLI mit npm für das Standardkonto lab installiert. Beim ersten Mal dauert das einige Minuten bis über zehn Minuten, je nach Netzwerk und Leistung des Rechners. Sie können die Seite offen lassen oder schließen; der Schritt läuft auf dem Rechner weiter.
1. Etwa eine halbe Minute, nachdem alle Schritte grün sind, zeigt der Tab **läuft**, und die Installation ist abgeschlossen.

   ![Der Tab zeigt läuft, mit einem grünen Punkt bei jedem aufgelisteten Schritt](/guide/en/deploy_cloudcli_17_running.webp)

Schlägt der Schritt mit npm fehl, zeigt der Tab den Grund, zum Beispiel eine Adresse, die nicht erreichbar ist. Ist das Netzwerk wieder da, klicken Sie erneut auf **Starten**, um es noch einmal zu versuchen. Andere Fälle finden Sie unter [Fehlerbehebung](/de/reference/troubleshooting).

## Verwenden

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

Öffnen Sie im Client die Seite **Apps** und suchen Sie die Zeile **CloudCLI (lab)**; in Klammern steht das Konto. Klicken Sie auf **Verwenden**. Die Zeile zeigt dann die Schaltflächen **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_cloudcli_40_client_use.webp "Auf Verwenden klicken")
![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_cloudcli_41_client_open.webp "Auf Öffnen klicken")

Der Browser öffnet CloudCLI ohne Passwortabfrage. Beim ersten Besuch erscheinen zwei Einrichtungsbildschirme auf Englisch. Schließen Sie beide ab, um zu beginnen:

1. Der erste Bildschirm heißt **Git Configuration**. Geben Sie unter **Git Name** und **Git Email** Ihren Namen und Ihre E-Mail-Adresse ein. CloudCLI schreibt sie in die Git-Einstellungen dieses Kontos. Klicken Sie auf **Next**.

   ![Der Bildschirm Git Configuration, das Feld Git Name rot markiert](/guide/en/deploy_cloudcli_20_git_config.webp "Namen und E-Mail-Adresse eingeben")
   ![Beide Felder sind ausgefüllt, die Schaltfläche Next rot markiert](/guide/en/deploy_cloudcli_21_git_next.webp "Auf Next klicken")

1. Der zweite Bildschirm heißt **Connect Your AI Agents** und zeigt, ob jedes Tool angemeldet ist. Jede Anmeldung kann warten. Klicken Sie auf **Complete Setup**.

   ![Der Bildschirm Connect Your AI Agents, die Schaltfläche Complete Setup rot markiert](/guide/en/deploy_cloudcli_22_connect_agents.webp)

Auf der Hauptseite können Sie die Sprache der Oberfläche ändern, zum Beispiel auf Chinesisch:

1. Klicken Sie auf den kleinen Pfeil am rechten Fensterrand, um **Quick Settings** zu öffnen. Wählen Sie unter **Language** die Sprache, etwa **简体中文**.

   ![Die Hauptseite, der kleine Pfeil rechts rot markiert](/guide/en/deploy_cloudcli_23_home.webp "Auf den kleinen Pfeil klicken")
   ![Quick Settings ist geöffnet, das Feld Language rot markiert](/guide/en/deploy_cloudcli_24_language.webp "Eine Sprache wählen")

1. Die Oberfläche wechselt in diese Sprache und behält sie auch beim nächsten Öffnen.

   ![Die Hauptseite auf Chinesisch](/guide/en/deploy_cloudcli_25_home_zh.webp)

Ein Projekt in CloudCLI ist ein Ordner auf dem Rechner. Legen Sie vor der ersten Nutzung ein Projekt an:

1. Klicken Sie oben links auf **+**. Geben Sie unter **Workspace Path** den vollständigen Pfad des Ordners ein, hier `/home/lab/demo`. Klicken Sie auf **Next**.

   ![Die Plus-Schaltfläche oben links rot markiert](/guide/en/deploy_cloudcli_26_new_project.webp "Auf + klicken")
   ![Der Dialog für ein neues Projekt, das Feld Workspace Path rot markiert](/guide/en/deploy_cloudcli_27_new_project_path.webp "Den Pfad eingeben")

1. Prüfen Sie, ob der Pfad stimmt, und klicken Sie auf **Create Project**. Das Projekt erscheint in der Liste links. Klicken Sie auf das Projekt.

   ![Der Bestätigungsbildschirm, die Schaltfläche Create Project rot markiert](/guide/en/deploy_cloudcli_28_new_project_confirm.webp "Auf Create Project klicken")
   ![In der Liste links steht jetzt demo, rot markiert](/guide/en/deploy_cloudcli_29_project_listed.webp "Auf demo klicken")

1. Rechts öffnet sich eine neue Sitzung. Geben Sie in das Eingabefeld unten ein, was Claude Code tun soll, und senden Sie es mit der Eingabetaste ab. Mit den Tabs oben rechts wechseln Sie zu **Shell**, **Files** und **Source Control**.

   ![Das Projekt ist geöffnet, unten das Eingabefeld](/guide/en/deploy_cloudcli_30_project_open.webp)

CloudCLI 1.37.3 zeigt jede gesendete Nachricht zweimal an, sendet sie aber nur einmal.

Wenn Sie fertig sind, kehren Sie zum Client zurück und klicken Sie auf **Beenden**. Die lokale Adresse wird dann geschlossen. Zeigt der Browser eine Anmeldeaufforderung, klicken Sie im Client erneut auf **Öffnen**.

Auf dem Smartphone ist der Ablauf gleich: Tippen Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**. Die App öffnet sich im Browser des Smartphones.

![CloudCLI auf dem Smartphone](/guide/en/access_android_14_browser.webp)

## Freigeben

Für CloudCLI erzeugt die [App-Freigabe](/de/share/web_share) einen Link, und der Besucher braucht zum Öffnen nur einen Browser.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**. Suchen Sie die Zeile **CloudCLI (lab)** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben in der Zeile CloudCLI rot markiert](/guide/en/deploy_cloudcli_12_services_share.webp)

1. Geben Sie im Dialog unter **Name** einen Namen ein, an dem Sie den Link wiedererkennen; nur Sie sehen ihn. Laut dem gelben Hinweis darunter nutzt der Besucher diese App als lab. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt, und Sie können eine andere Option wählen. Klicken Sie auf **Link erzeugen**.

   ![Der Freigabedialog, das Feld Name rot markiert, darunter ein gelber Hinweis](/guide/en/deploy_cloudcli_13_share_dialog.webp "Einen Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_cloudcli_14_share_generate.webp "Auf Link erzeugen klicken")

1. Klicken Sie sofort auf **Kopieren** und senden Sie den Link an den Besucher. Klicken Sie dann auf **Fertig**, um den Dialog zu schließen. Nach dem Schließen zeigt das Panel den Link nicht mehr an.

   ![Der Freigabedialog zeigt den Link und einen QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_cloudcli_15_share_link.webp "Auf Kopieren klicken")

Der Besucher öffnet den Link und gelangt ohne Anmeldung in CloudCLI, mit demselben Konto wie Sie.

![CloudCLI im Browser eines Besuchers](/guide/en/deploy_cloudcli_16_visitor.webp)

## Hinweise

Der Besucher sieht Ihre Projekte und Sitzungen und verbraucht Ihr AI-Kontingent. Die AI-Tools können die Dateien dieses Kontos lesen und schreiben und Befehle ausführen, und der Besucher kann dasselbe. Senden Sie den Link nur an Personen, denen Sie vertrauen.

CloudCLI kann unten links einen Hinweis auf ein Update zeigen. Die Version verwaltet das Panel; zum Aktualisieren klicken Sie im Panel auf **Update**.

Nach dem Zurücksetzen oder Neuinstallieren von Neutrino Hub nutzt CloudCLI eine neue Kontodatenbank. Ihre Dateien bleiben auf dem Computer, und die neue Datenbank enthält keinen der früheren Einträge.

## Einstellungen

Außer den aktivierten Konten können die folgenden Einstellungen auf ihren Standardwerten bleiben.

| Einstellung                                  | Ort                                           | Wirkung                                                                                                      |
| -------------------------------------------- | --------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| **Aktivierte Konten**                        | **Konfigurieren** auf dem Tab                 | Jedes angehakte Konto betreibt eine eigene Instanz, unabhängig von den anderen                               |
| **Update**, **Andere Version installieren…** | Unter dem Status auf dem Tab                  | Wechselt die Version; die Schritte stehen unter [Version wechseln](/de/deploy/on_a_machine#version-wechseln) |
| **AI-Tools nutzen das Gateway des Hubs**     | Das Kontoformular unter **Verfügbare Konten** | Jede eingeschaltete Zeile lässt das jeweilige Tool dieses Kontos das [AI-Gateway](/de/hub/ai_gateway) nutzen |

## Deinstallieren

1. Klicken Sie auf dem Tab **CloudCLI** auf **Deinstallieren**.

   ![Der Tab CloudCLI, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_cloudcli_50_uninstall.webp)

1. Der Dialog zeigt den Ordner, in dem die Daten jedes Kontos liegen; beim Deinstallieren bleiben diese Daten erhalten. Klicken Sie zum Bestätigen auf **Deinstallieren**.

   ![Der Dialog zum Deinstallieren nennt den Ort der Daten, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_cloudcli_51_uninstall_dialog.webp)

Das Deinstallieren beendet jede Freigabe dieser App. Installieren Sie sie erneut, bleiben die zuletzt angehakten Konten angehakt, und ein Klick auf **Starten** startet ihre Instanzen.
