---
title: "CodeBuddy Code mit einem Klick bereitstellen"
description: "Neutrino Hub stellt CodeBuddy Code mit einem Klick unter Windows, macOS und Linux bereit. Sie nutzen den Coding-Agenten von Tencent im Browser und können ihn an das AI-Gateway des Hubs anschließen."
---

# CodeBuddy Code

CodeBuddy Code ist der Coding-Agent von Tencent. Sie sprechen mit ihm im Browser oder im Terminal. Er liest und schreibt Code auf diesem Rechner und führt Befehle aus. Neutrino Hub installiert und betreibt für jedes aktivierte Konto eine eigene Webseite von CodeBuddy Code. Sie öffnen sie über den Client und können im Terminal dieses Kontos auch `codebuddy` ausführen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Seine Quelle ist **Externe Quelle** und seine Art **Kontodienst**, wie [Arten von Apps](/de/deploy/app_kinds) beschreibt. CodeBuddy Code steht unter der eigenen Lizenz von Tencent, die seine README nennt.

Die Version von CodeBuddy Code folgt dem Herausgeber. Der Hub liest einmal am Tag die Versionsliste auf npm. **Automatisches Update** auf dem Tab ist standardmäßig eingeschaltet. Gibt es eine neue Version, installiert der Hub sie automatisch.

Der Hub hat die Version 2.190.0 getestet; jede neuere Version trägt die Markierung **ungetestet**. Um das automatische Update abzuschalten, klicken Sie auf **Automatisches Update**. Wählen Sie über **Andere Version installieren…** eine Version, schaltet sich das automatische Update ebenfalls ab.

## Unterstützte Systeme

| System                | Architektur          | Erste Version von Neutrino Hub |
| --------------------- | -------------------- | ------------------------------ |
| Linux                 | amd64, arm64         | 0.7.0                          |
| Windows               | amd64, arm64         | 0.7.0                          |
| macOS 13.5 oder neuer | Apple Silicon, Intel | 0.7.0                          |

## Mehrere Konten

CodeBuddy Code läuft unter dem Standardkonto dieses Rechners, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto es nutzen, klicken Sie auf **Konfigurieren**, haken Sie das Konto unter **Aktivierte Konten** an und klicken Sie auf **CodeBuddy Code anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt. Jedes Konto hat seine eigene Kopie von CodeBuddy Code und seine eigene Zeile **CodeBuddy Code**, die Sie jeweils einzeln einschalten.

## Installieren

CodeBuddy Code braucht ein Modell, um zu arbeiten. Fügen Sie zuerst auf der Seite AI des Hubs einen API-Schlüssel oder ein Abonnement hinzu, wie [AI-Gateway](/de/hub/ai_gateway) beschreibt. Schalten Sie danach die Zeile **CodeBuddy Code** dieses Kontos ein. Ohne das Gateway des Hubs überspringen Sie die erste Gruppe von Schritten. Melden Sie sich dann später auf seiner Webseite mit Ihrem Konto bei CodeBuddy an.

### An das AI-Gateway anschließen

Solange das Gateway kein verfügbares Modell hat, lässt sich der Schalter dieser Zeile nicht einschalten. Schalten Sie die Zeile ein oder aus, startet der Dienst CodeBuddy Code dieses Kontos neu. Eine laufende Unterhaltung auf seiner Webseite bricht dann ab.

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten. Klicken Sie unter **Verfügbare Konten** in der Zeile des gewünschten Kontos auf **Bearbeiten**. Im Bild ist es das Konto lab.

   ![Verfügbare Konten auf der Rechnerseite, die Schaltfläche Bearbeiten in der Zeile lab rot markiert](/guide/en/deploy_codebuddy_code_01_account_edit.webp)

1. Das Kontoformular enthält den Bereich **AI-Tools nutzen das Gateway des Hubs**. Zeigt der Bereich Tabs, klicken Sie zuerst auf **Coding-Agent**. Die Liste zeigt acht Zeilen auf einmal, scrollen Sie deshalb zur Zeile **CodeBuddy Code** und schalten Sie ihren Schalter ein.

   Rechts neben dem Schalter erscheint eine Modellauswahl. Der erste Eintrag, **Gateway-Vorgabe**, nutzt das Standardmodell des Hubs. Sie können auch ein bestimmtes Modell wählen.

   ![Die Liste Coding-Agent, der Schalter der Zeile CodeBuddy Code rot markiert](/guide/en/deploy_codebuddy_code_02_coding_agent_row.webp "Die Zeile CodeBuddy Code einschalten")
   ![Die Modellauswahl der Zeile CodeBuddy Code ist aufgeklappt, ein Modell rot markiert](/guide/en/deploy_codebuddy_code_03_model.webp "Ein Modell wählen")

1. Klicken Sie unten rechts im Formular auf **Speichern**. Zeigt die Zeile des Kontos **Nutzt das AI-Gateway des Hubs**, ist die Einstellung wirksam.

   ![Die Zeile lab zeigt Nutzt das AI-Gateway des Hubs](/guide/en/deploy_codebuddy_code_04_saved.webp)

### Das Modul bereitstellen

1. Klicken Sie auf derselben Rechnerseite im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog in der Kategorie **AI-Agenten** auf die Karte **CodeBuddy Code**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_codebuddy_code_10_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte CodeBuddy Code rot markiert](/guide/en/deploy_codebuddy_code_11_catalog.webp "Auf CodeBuddy Code klicken")
   ![Die Karte CodeBuddy Code ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_codebuddy_code_12_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **CodeBuddy Code**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile CodeBuddy Code rot markiert](/guide/en/deploy_codebuddy_code_13_tab.webp "Auf CodeBuddy Code klicken")
   ![Der Tab CodeBuddy Code zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_codebuddy_code_14_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf: das eigene Node.js des Moduls, danach eine Prüfung der Installation. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_codebuddy_code_15_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_codebuddy_code_16_installed.webp "Auf Starten klicken")

1. Beim ersten Start installiert der Agent CodeBuddy Code mit npm für jedes aktivierte Konto, richtet dann das Konto ein und startet CodeBuddy Code. Der Tab zeigt nacheinander **wird gestartet** und **wird installiert** und schließlich **läuft**. Dann ist die Installation abgeschlossen. Der Schritt mit npm dauert unter Linux etwa 43 Sekunden, unter Windows mit eingeschaltetem Microsoft Defender etwa 7 Minuten.

   ![Der Tab zeigt läuft](/guide/en/deploy_codebuddy_code_17_running.webp)

Schlägt der Schritt mit npm fehl, zeigt der Tab den Grund, zum Beispiel eine Adresse, die nicht erreichbar ist. Ist das Netzwerk wieder da, klicken Sie erneut auf **Starten**, um es noch einmal zu versuchen. Andere Fälle finden Sie unter [Fehlerbehebung](/de/reference/troubleshooting).

## Verwenden

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

Öffnen Sie im Client die Seite **Apps** und suchen Sie die Zeile **CodeBuddy Code (lab)**; in Klammern steht das Konto. Klicken Sie auf **Verwenden**. Die Zeile zeigt dann die Schaltflächen **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_codebuddy_code_20_client_use.webp "Auf Verwenden klicken")
![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_codebuddy_code_21_client_open.webp "Auf Öffnen klicken")

Der Browser öffnet die Webseite von CodeBuddy Code, und Sie geben kein Passwort für die Seite ein. Ist die Zeile **CodeBuddy Code** dieses Kontos eingeschaltet, öffnet die Seite direkt die Unterhaltung mit den Modellen des Hubs. Eine Anmeldung bei CodeBuddy ist dann nicht nötig. Das Standardmodell ist das Modell, das Sie in dieser Zeile gewählt haben.

Ist die Zeile ausgeschaltet, zeigt die Seite zuerst die Anmeldeseite von CodeBuddy Code. Haben Sie selbst in `~/.codebuddy/settings.json` ein Modell eingestellt, nutzt CodeBuddy Code Ihr Modell.

![Die Chatseite von CodeBuddy Code, das Eingabefeld rot markiert](/guide/en/deploy_codebuddy_code_22_page.webp "Die Aufgabe eingeben")

Geben Sie in das Eingabefeld ein, was der Agent tun soll, und senden Sie es ab. Er läuft unter diesem Konto und liest und schreibt die Dateien dieses Kontos.

![CodeBuddy Code hat die erste Frage beantwortet](/guide/en/deploy_codebuddy_code_23_answer.webp "Eine Unterhaltung beginnen")

Sie können CodeBuddy Code auch im Terminal nutzen. Öffnen Sie ein neues Terminal dieses Kontos und führen Sie `codebuddy` aus. Ein Terminal, das schon vor der Installation offen war, behält seinen alten PATH und findet das vom Modul installierte `codebuddy` nicht. Sie können das Terminal direkt auf diesem Rechner oder über den Client öffnen, wie [Terminal](/de/deploy/terminal) beschreibt.

Beim ersten Start in einem Ordner zeigt CodeBuddy Code die Frage **Do you trust the files in this folder?**. Wählen Sie **Trust folder only** und drücken Sie die Eingabetaste, oder verlassen Sie das Programm mit Esc.

![Ein Terminal führt codebuddy aus und zeigt die Frage Do you trust the files in this folder](/guide/zh/deploy_codebuddy_code_25_terminal.webp)

Die Webseite und der Befehl `codebuddy` teilen sich den Ordner `~/.codebuddy` des Kontos. Einstellungen und Sitzungen sind deshalb dieselben.

Wenn Sie fertig sind, kehren Sie zum Client zurück und klicken Sie auf **Beenden**. Auf dem Smartphone ist der Ablauf gleich: Tippen Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**.

## Freigeben

Für CodeBuddy Code erzeugt die [App-Freigabe](/de/share/web_share) einen Link, den der Besucher im Browser öffnet.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**. Suchen Sie die Zeile **CodeBuddy Code (lab)** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben in der Zeile CodeBuddy Code (lab) rot markiert](/guide/en/deploy_codebuddy_code_30_services_share.webp)

1. Geben Sie im Dialog unter **Name** einen Namen ein, an dem Sie den Link wiedererkennen; nur Sie sehen ihn. Laut dem gelben Hinweis darunter nutzt der Besucher diese App als dieses Konto. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt, und Sie können eine andere Option wählen. Klicken Sie auf **Link erzeugen**.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_codebuddy_code_31_share_dialog.webp "Einen Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_codebuddy_code_32_share_generate.webp "Auf Link erzeugen klicken")

1. Klicken Sie sofort auf **Kopieren** und senden Sie den Link an den Besucher. Klicken Sie dann auf **Fertig**, um den Dialog zu schließen. Nach dem Schließen zeigt das Panel den Link nicht mehr an.

   ![Der Freigabedialog zeigt den Link und einen QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_codebuddy_code_33_share_link.webp "Auf Kopieren klicken")

Der Besucher meldet sich nirgends an und nutzt Ihr Konto, Ihre Sitzungen und Ihr Modellkontingent mit.

## Hinweise

Der Agent in einer Sitzung läuft unter diesem Konto. Er kann die Dateien des Kontos lesen und schreiben und Befehle ausführen. Der Besucher kann dasselbe. Senden Sie den Link deshalb nur an Personen, denen Sie vertrauen.

Schalten Sie die Zeile **CodeBuddy Code** des Kontos ein oder aus, startet der Dienst CodeBuddy Code dieses Kontos neu. Eine laufende Unterhaltung auf seiner Webseite bricht ab. Warten Sie mit der Änderung, bis die Unterhaltung beendet ist.

In der Kopie des Moduls ist das eigene automatische Update von CodeBuddy Code abgeschaltet, und der Hub verwaltet die Version.

Die Installation belegt pro Konto etwa 542 MB Speicherplatz.

Unter Windows durchsucht das System zuerst den System-PATH und danach den Benutzer-PATH. Liegt eine andere Kopie von CodeBuddy Code im System-PATH, führt das Terminal dieses Kontos deshalb die andere Kopie aus. Um das `codebuddy` des Moduls zu nutzen, deinstallieren Sie die andere Kopie oder entfernen Sie ihren Ordner aus dem System-PATH.

## Einstellungen

Außer den aktivierten Konten und der Zeile **CodeBuddy Code** können die folgenden Einstellungen auf ihren Standardwerten bleiben.

| Einstellung              | Ort                                                                   | Wirkung                                                                                                                                                                                                                                |
| ------------------------ | --------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**    | **Konfigurieren** auf dem Tab                                         | Jedes angehakte Konto erhält eine eigene Kopie von CodeBuddy Code und eine laufende Instanz, und `codebuddy` steht vorn im PATH dieses Kontos                                                                                          |
| Zeile **CodeBuddy Code** | **AI-Tools nutzen das Gateway des Hubs** im Kontoformular             | Eingeschaltet trägt der Hub sein Modell in `~/.codebuddy/models.json` dieses Kontos ein, und Ihre eigenen Modelle bleiben erhalten. Ausgeschaltet erhalten `models.json` und `settings.json` wieder den Inhalt von vor dem Einschalten |
| **Automatisches Update** | Hinter **Andere Version installieren…** in der Versionszeile des Tabs | Standardmäßig eingeschaltet; der Hub installiert jede neue Version, die der Herausgeber listet                                                                                                                                         |

Wie der Agent `codebuddy` an den Anfang des PATH stellt, beschreibt der Abschnitt Einstellungen von [Claude Code](/de/deploy/claude_code#einstellungen).

## Deinstallieren

Klicken Sie auf dem Tab **CodeBuddy Code** auf **Deinstallieren**. Der Dialog nennt, was bleibt: die Einstellungen und Sitzungen jedes Kontos in `~/.codebuddy` und die Kopie von CodeBuddy Code jedes Kontos in `~/.local/share/neutrino/agent/codebuddy_code/`. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab CodeBuddy Code, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_codebuddy_code_40_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_codebuddy_code_41_uninstall_dialog.webp "Bestätigen")

Beim Deinstallieren löscht der Agent jede Instanz und das Node.js des Moduls. Er nimmt `codebuddy` aus dem PATH jedes aktivierten Kontos heraus. Die Zeile **CodeBuddy Code** im Kontoformular bleibt unverändert. Brauchen Sie das Gateway des Hubs nicht mehr, schalten Sie die Zeile aus. Dann erhalten die beiden Dateien in `~/.codebuddy` wieder ihren ursprünglichen Inhalt.
