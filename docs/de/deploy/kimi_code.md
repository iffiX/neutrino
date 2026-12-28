---
title: "Kimi Code mit einem Klick bereitstellen"
description: "Neutrino Hub stellt Kimi Code mit einem Klick unter Windows, macOS oder Linux bereit. Jedes Konto erhält eine Webseite, die Sie auf jedem Smartphone oder Laptop öffnen. Sie nutzt das AI-Gateway des Hubs."
---

# Kimi Code

Kimi Code ist der Open-Source-Coding-Agent von Moonshot AI. Sie geben ihm im Browser oder im Terminal Aufgaben. Er liest und schreibt Code auf diesem Rechner und führt Befehle aus. Neutrino Hub betreibt für jedes aktivierte Konto eine eigene Webseite von Kimi Code. Sie öffnen sie über den Client. Außerdem stellt der Hub `kimi` im Terminal dieses Kontos bereit.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Seine Quelle ist **Externe Quelle** und seine Art **Kontodienst**, wie [Arten von Apps](/de/deploy/app_kinds) beschreibt. Kimi Code steht unter der MIT-Lizenz.

Die Version von Kimi Code folgt dem Herausgeber. Der Hub liest einmal am Tag die Versionsliste des Herausgebers. **Automatisches Update** auf dem Tab ist standardmäßig eingeschaltet. Der Hub installiert dann jede neue Version. Der Hub hat die Version 2.9.1 getestet; jede neuere Version trägt die Markierung **ungetestet**.

Um das automatische Update abzuschalten, klicken Sie auf **Automatisches Update**. Wählen Sie über **Andere Version installieren…** eine Version, schaltet sich das automatische Update ebenfalls ab.

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub |
| ------- | -------------------- | ------------------------------ |
| Linux   | amd64, arm64         | 0.7.0                          |
| Windows | amd64, arm64         | 0.7.0                          |
| macOS   | Apple Silicon, Intel | 0.7.0                          |

## Mehrere Konten

Kimi Code läuft unter dem Standardkonto dieses Rechners, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto es nutzen, klicken Sie auf **Konfigurieren** und haken Sie das Konto unter **Aktivierte Konten** an. Klicken Sie dann auf **Kimi Code anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt. Jedes Konto hat seine eigene Zeile **Kimi Code** für das AI-Gateway des Hubs, die Sie jeweils einzeln einschalten.

## Installieren

Kimi Code braucht ein Modell, um zu arbeiten. Fügen Sie zuerst auf der Seite AI des Hubs einen API-Schlüssel oder ein Abonnement hinzu, wie [AI-Gateway](/de/hub/ai_gateway) beschreibt. Schalten Sie danach die Zeile **Kimi Code** dieses Kontos ein. Ohne das Gateway des Hubs überspringen Sie die erste Gruppe von Schritten. Melden Sie sich dann in Kimi Code selbst mit einem Konto von Kimi an oder geben Sie dort einen Schlüssel ein.

### An das AI-Gateway anschließen

Solange das Gateway kein verfügbares Modell hat, lässt sich der Schalter dieser Zeile nicht einschalten.

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten. Klicken Sie unter **Verfügbare Konten** in der Zeile des gewünschten Kontos auf **Bearbeiten**. In den Bildern ist es das Konto lab.

   ![Verfügbare Konten auf der Rechnerseite, die Schaltfläche Bearbeiten in der Zeile lab rot markiert](/guide/en/deploy_kimi_code_01_account_edit.webp)

1. Das Kontoformular enthält den Bereich **AI-Tools nutzen das Gateway des Hubs**. Stehen darüber Tabs, klicken Sie zuerst auf **Coding-Agent**. Die Liste zeigt acht Zeilen auf einmal. Scrollen Sie nach unten zur Zeile **Kimi Code** und schalten Sie ihren Schalter ein.

   Rechts neben dem Schalter erscheint eine Modellauswahl. Der erste Eintrag, **Gateway-Vorgabe**, nutzt das Standardmodell des Hubs. Sie können auch ein bestimmtes Modell wählen.

   ![Die Liste Coding-Agent, der Schalter der Zeile Kimi Code rot markiert](/guide/en/deploy_kimi_code_02_coding_agent_row.webp "Die Zeile Kimi Code einschalten")
   ![Die Modellauswahl der Zeile Kimi Code ist aufgeklappt, ein Modell rot markiert](/guide/en/deploy_kimi_code_03_model.webp "Ein Modell wählen")

1. Klicken Sie unten rechts im Formular auf **Speichern**. Zeigt die Zeile des Kontos **Nutzt das AI-Gateway des Hubs**, ist die Einstellung wirksam.

   ![Die Zeile lab zeigt Nutzt das AI-Gateway des Hubs](/guide/en/deploy_kimi_code_04_saved.webp)

### Das Modul bereitstellen

1. Klicken Sie auf derselben Rechnerseite im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Haken Sie im Dialog in der Kategorie **AI-Agenten** die Karte **Kimi Code** an. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_kimi_code_10_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Kimi Code rot markiert](/guide/en/deploy_kimi_code_11_catalog.webp "Auf Kimi Code klicken")
   ![Die Karte Kimi Code ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_kimi_code_12_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Kimi Code**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile Kimi Code rot markiert](/guide/en/deploy_kimi_code_13_tab.webp "Auf Kimi Code klicken")
   ![Der Tab Kimi Code zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_kimi_code_14_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf. Der Agent lädt das Archiv von Kimi Code herunter, für linux-x64 etwa 62 MiB. Er entpackt es auf etwa 196 MB, eine Kopie pro Rechner. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_kimi_code_15_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_kimi_code_16_installed.webp "Auf Starten klicken")

1. Der Agent richtet zuerst jedes aktivierte Konto ein und startet dann dessen Instanz. Beim ersten Start einer Version entpackt Kimi Code etwa 34 MB Webdateien in `~/.cache/kimi-code` des Kontos. Unter Linux dauert das etwa 11 Sekunden. Zeigt der Tab **läuft**, ist die Installation abgeschlossen. Die Versionszeile zeigt die installierte Version; solange **Automatisches Update** eingeschaltet ist, die neueste des Herausgebers.

   ![Der Tab zeigt läuft](/guide/en/deploy_kimi_code_17_running.webp)

Schlägt der Download fehl, zeigt der Tab den Grund, zum Beispiel eine Adresse, die nicht erreichbar ist. Ist das Netzwerk wieder da, klicken Sie erneut auf **Installieren**, um es noch einmal zu versuchen. Andere Fälle finden Sie unter [Fehlerbehebung](/de/reference/troubleshooting).

## Verwenden

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

Öffnen Sie im Client die Seite **Apps** und suchen Sie die Zeile **Kimi Code (lab)**; in Klammern steht das Konto. Klicken Sie auf **Verwenden**. Die Zeile zeigt dann die Schaltflächen **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_kimi_code_20_client_use.webp "Auf Verwenden klicken")
![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_kimi_code_21_client_open.webp "Auf Öffnen klicken")

Der Browser öffnet die Webseite von Kimi Code, und Sie geben kein Passwort ein. Beim ersten Öffnen richten Sie Kimi Code in dieser Reihenfolge ein:

1. Wählen Sie im Willkommensschritt die Sprache und das Erscheinungsbild und fahren Sie fort. Sie können den Schritt auch überspringen.
1. Ist die Zeile **Kimi Code** dieses Kontos eingeschaltet, überspringen Sie den Schritt zum Modell. Die Modelle des Hubs sind dann schon in Kimi Code. Ist die Zeile ausgeschaltet, melden Sie sich mit einem Konto von kimi.com oder kimi.ai an. Sie können auch einen eigenen Anbieter hinzufügen.
1. Vor der ersten Nachricht zeigt Kimi Code die Auswahl eines Ordners als Arbeitsbereich. Legen Sie auf diesem Host ein neues Projekt an und geben Sie Namen und Ordner des Projekts ein.
1. Zeigt Kimi Code die Frage, ob Sie dem Projekt vertrauen, vertrauen Sie ihm.

Danach zeigt die Seite das Projekt und das Eingabefeld, unter dem Feld das aktuelle Modell. Schreiben Sie in das Eingabefeld, was der Agent tun soll, und senden Sie es ab. Er läuft unter diesem Konto und liest und schreibt die Dateien dieses Kontos. Der Browser behält die Anmeldung 7 Tage; danach klicken Sie im Client erneut auf **Öffnen**.

![Die Webseite von Kimi Code, das Eingabefeld rot markiert](/guide/en/deploy_kimi_code_22_page.webp "Die Webseite von Kimi Code")
![Kimi Code hat die erste Frage beantwortet](/guide/en/deploy_kimi_code_23_answer.webp "Eine Sitzung beginnen")

Sie können Kimi Code auch im Terminal nutzen. Öffnen Sie ein neues Terminal dieses Kontos und führen Sie `kimi` aus. Ein vor der Installation geöffnetes Terminal behält seinen alten PATH und findet das `kimi` des Moduls nicht. Sie können das Terminal direkt auf diesem Rechner oder über den Client öffnen, siehe [Terminal](/de/deploy/terminal).

Beim ersten Start in einem Ordner zeigt Kimi Code die Frage **Trust this project?**. Wählen Sie **Trust and continue** und drücken Sie die Eingabetaste, oder verlassen Sie das Programm mit **Exit**.

![Ein Terminal führt kimi aus und zeigt die Frage Trust this project](/guide/zh/deploy_kimi_code_25_terminal.webp)

Die Webseite und der Befehl `kimi` teilen sich den Ordner `~/.kimi-code` dieses Kontos. Einstellungen und Sitzungen sind deshalb dieselben.

Wenn Sie fertig sind, kehren Sie zum Client zurück und klicken Sie auf **Beenden**. Auf dem Smartphone ist der Ablauf gleich: Tippen Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**.

## Freigeben

Für Kimi Code erzeugt die [App-Freigabe](/de/share/web_share) einen Link, den der Besucher im Browser öffnet.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**. Suchen Sie die Zeile **Kimi Code (lab)** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben in der Zeile Kimi Code (lab) rot markiert](/guide/en/deploy_kimi_code_30_services_share.webp)

1. Geben Sie im Dialog unter **Name** einen Namen ein, an dem Sie den Link wiedererkennen. Nur Sie sehen diesen Namen.

   Der gelbe Hinweis darunter besagt, dass der Besucher diese App als dieses Konto nutzt. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt, und Sie können eine andere Option wählen. Klicken Sie auf **Link erzeugen**.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_kimi_code_31_share_dialog.webp "Einen Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_kimi_code_32_share_generate.webp "Auf Link erzeugen klicken")

1. Klicken Sie sofort auf **Kopieren** und senden Sie den Link an den Besucher. Klicken Sie dann auf **Fertig**, um den Dialog zu schließen. Nach dem Schließen zeigt das Panel den Link nicht mehr an.

   ![Der Freigabedialog zeigt den Link und einen QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_kimi_code_33_share_link.webp "Auf Kopieren klicken")

Der Besucher meldet sich nirgends an und nutzt Ihr Konto, Ihre Sitzungen und Ihr Modellkontingent mit.

## Hinweise

Der Agent in einer Sitzung läuft unter diesem Konto. Er kann die Dateien des Kontos lesen und schreiben und Befehle ausführen. Der Besucher kann dasselbe. Senden Sie den Link deshalb nur an Personen, denen Sie vertrauen.

Vor jedem Start einer Instanz schreibt der Agent das Token der Webseite in `~/.kimi-code/server.token` im Benutzerordner dieses Kontos. Ein `kimi web`, das Sie in diesem Konto selbst starten, nutzt dasselbe Token.

In der Kopie des Moduls ist das eigene automatische Update von Kimi Code abgeschaltet, und der Hub verwaltet die Version.

Unter Windows durchsucht das System zuerst den System-PATH und danach den Benutzer-PATH. Liegt eine andere Kopie von Kimi Code im System-PATH, führt das Terminal dieses Kontos deshalb die andere Kopie aus. Um das `kimi` des Moduls zu nutzen, deinstallieren Sie die andere Kopie oder entfernen Sie ihren Ordner aus dem System-PATH.

## Einstellungen

Außer den aktivierten Konten und der Zeile **Kimi Code** können die folgenden Einstellungen auf ihren Standardwerten bleiben.

| Einstellung              | Ort                                                                   | Wirkung                                                                                                                                                                                                           |
| ------------------------ | --------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**    | **Konfigurieren** auf dem Tab                                         | Jedes angehakte Konto betreibt eine Instanz, und `kimi` steht vorn im PATH dieses Kontos                                                                                                                          |
| Zeile **Kimi Code**      | **AI-Tools nutzen das Gateway des Hubs** im Kontoformular             | Eingeschaltet trägt der Hub seinen Anbieter in `~/.kimi-code/config.toml` dieses Kontos ein, und Ihre eigenen Anbieter bleiben erhalten. Ausgeschaltet erhält die Datei wieder den Inhalt von vor dem Einschalten |
| **Automatisches Update** | Hinter **Andere Version installieren…** in der Versionszeile des Tabs | Standardmäßig eingeschaltet; der Hub installiert jede neue Version, die der Herausgeber listet                                                                                                                    |

Wie der Agent `kimi` an den Anfang des PATH stellt, beschreibt der Abschnitt Einstellungen von [Claude Code](/de/deploy/claude_code#einstellungen).

## Deinstallieren

Klicken Sie auf dem Tab **Kimi Code** auf **Deinstallieren**. Der Dialog nennt, was bleibt: die Einstellungen und Sitzungen jedes Kontos in `~/.kimi-code`. Auch jedes Kimi Code außerhalb dieses Moduls bleibt installiert. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab Kimi Code, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_kimi_code_40_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_kimi_code_41_uninstall_dialog.webp "Bestätigen")

Beim Deinstallieren löscht der Agent jede Instanz und das Programm des Moduls. Er nimmt `kimi` aus dem PATH jedes aktivierten Kontos heraus. Die Zeile **Kimi Code** im Kontoformular bleibt unverändert. Brauchen Sie das Gateway des Hubs nicht mehr, schalten Sie die Zeile aus. Dann erhält `~/.kimi-code/config.toml` wieder seinen vorigen Inhalt.
