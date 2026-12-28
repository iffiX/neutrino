---
title: "Qoder CLI mit einem Klick bereitstellen"
description: "Neutrino Hub installiert die internationale Ausgabe von Qoder CLI mit einem Klick unter Windows, macOS oder Linux und verbindet sie mit dem AI-Gateway des Hubs."
---

# Qoder CLI

Qoder CLI ist der Coding-Agent von Qoder für die Befehlszeile. Dieses Modul installiert seine internationale Ausgabe. Neutrino Hub installiert mit npm für jedes aktivierte Konto eine eigene Kopie von Qoder CLI. Sie starten es mit `qodercli` in einem Terminal auf diesem Rechner.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Qoder CLI ist ein gewöhnliches Programm. Es hat kein Starten und Stoppen und läuft nur, solange Sie es ausführen. Seine Quelle ist **Externe Quelle**, siehe [Arten von Apps](/de/deploy/app_kinds).

Die Version von Qoder CLI folgt dem Herausgeber. Der Hub liest einmal täglich die Versionsliste auf npm. Betaversionen stehen nicht in der Liste. **Automatisches Update** auf dem Tab ist standardmäßig eingeschaltet, und der Hub installiert jede neue Version automatisch.

Die vom Hub getestete Version ist 1.1.108. Neuere Versionen tragen die Markierung **ungetestet**. Zum Abschalten des automatischen Updates klicken Sie auf **Automatisches Update**. Wählen Sie unter **Andere Version installieren…** eine Version, schaltet sich das automatische Update ebenfalls aus.

## Unterstützte Systeme

| System                | Architektur          | Erste Version von Neutrino Hub |
| --------------------- | -------------------- | ------------------------------ |
| Linux                 | amd64, arm64         | 0.7.0                          |
| Windows               | amd64, arm64         | 0.7.0                          |
| macOS 13.5 oder neuer | Apple Silicon, Intel | 0.7.0                          |

## Mehrere Konten

Qoder CLI wird für das Standardkonto dieses Rechners installiert, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto es nutzen, klicken Sie auf **Konfigurieren** und haken Sie das Konto unter **Aktivierte Konten** an. Klicken Sie dann auf **Qoder CLI anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt. Jedes Konto hat seine eigene Kopie von Qoder CLI und seine eigene Zeile **Qoder CLI**, die Sie jeweils einzeln einschalten.

## Installieren

Soll Qoder CLI die Modelle des Hubs nutzen, fügen Sie zuerst auf der Seite AI des Hubs einen API-Schlüssel oder ein Abonnement hinzu. Wie das geht, beschreibt [AI-Gateway](/de/hub/ai_gateway). Schalten Sie danach die Zeile **Qoder CLI** dieses Kontos ein. Nutzen Sie das Gateway des Hubs nicht, überspringen Sie die erste Gruppe von Schritten.

### An das AI-Gateway anschließen

Qoder CLI nutzt die Modelle des Hubs nur unter zwei Bedingungen: Sie sind in Qoder CLI mit einem Konto von Qoder angemeldet, und der Tarif dieses Kontos erlaubt eigene Modelle (BYOK). Diese Vorgabe stammt von Qoder, und Neutrino Hub kann sie nicht ändern. Stellt das Gateway kein Modell bereit, lässt sich der Schalter der Zeile nicht einschalten.

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten. Klicken Sie unter **Verfügbare Konten** in der Zeile des gewünschten Kontos auf **Bearbeiten**. In den Bildern ist es das Konto lab.

   ![Verfügbare Konten auf der Rechnerseite, die Schaltfläche Bearbeiten der Zeile lab rot markiert](/guide/en/deploy_qoder_cli_01_account_edit.webp)

1. Das Kontoformular enthält den Bereich **AI-Tools nutzen das Gateway des Hubs**. Zeigt er oben Tabs, klicken Sie zuerst auf **Coding-Agent**. **Qoder CLI** ist die letzte Zeile der Liste. Scrollen Sie nach unten und schalten Sie ihren Schalter ein.

   Rechts daneben erscheint die Modellauswahl. Der erste Eintrag, **Gateway-Vorgabe**, nutzt das Standardmodell des Hubs. Sie können auch ein bestimmtes Modell wählen.

   ![Die Liste Coding-Agent, der Schalter der Zeile Qoder CLI rot markiert](/guide/en/deploy_qoder_cli_02_coding_agent_row.webp "Die Zeile Qoder CLI einschalten")
   ![Die Modellauswahl der Zeile Qoder CLI ist geöffnet, ein Modell rot markiert](/guide/en/deploy_qoder_cli_03_model.webp "Ein Modell wählen")

1. Klicken Sie unten rechts im Formular auf **Speichern**. Zeigt die Zeile des Kontos **Nutzt das AI-Gateway des Hubs**, ist die Einstellung wirksam.

   ![Die Zeile lab zeigt Nutzt das AI-Gateway des Hubs](/guide/en/deploy_qoder_cli_04_saved.webp)

### Das Modul bereitstellen

1. Klicken Sie auf derselben Rechnerseite im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Haken Sie im Dialog die Karte **Qoder CLI** an. Sie steht in der Kategorie **AI-Agenten**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_qoder_cli_10_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Qoder CLI rot markiert](/guide/en/deploy_qoder_cli_11_catalog.webp "Auf Qoder CLI klicken")
   ![Die Karte Qoder CLI ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_qoder_cli_12_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Qoder CLI**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**. Der Tab listet jeden Schritt auf: das eigene Node.js, die Installation von Qoder CLI mit npm für jedes aktivierte Konto und danach die Einrichtung der Konten.

   ![Die Modulliste, die Zeile Qoder CLI rot markiert](/guide/en/deploy_qoder_cli_13_tab.webp "Auf Qoder CLI klicken")
   ![Der Tab Qoder CLI zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_qoder_cli_14_install.webp "Auf Installieren klicken")
   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_qoder_cli_15_installing.webp "Wird installiert")

1. Zeigt der Tab **bereit**, ist die Installation abgeschlossen. Unter Linux dauert die ganze Installation etwa 28 Sekunden. Unter Windows mit eingeschaltetem Microsoft Defender dauert sie bis zu etwa 5 Minuten.

   Der Agent hat das vom Modul installierte `qodercli` im PATH des Standardkontos bereits nach vorn gestellt. Als gewöhnliches Programm hat Qoder CLI auf seinem Tab kein **Starten** und **Stoppen**.

   ![Der Tab zeigt bereit, die Schaltfläche Konfigurieren rot markiert](/guide/en/deploy_qoder_cli_16_ready.webp)

Schlägt der Schritt mit npm fehl, zeigt der Tab den Grund, zum Beispiel eine Adresse, die nicht erreichbar ist. Funktioniert das Netzwerk wieder, klicken Sie erneut auf **Installieren**, um es noch einmal zu versuchen. Andere Fälle stehen unter [Fehlerbehebung](/de/reference/troubleshooting).

## Verwenden

Bevor Sie beginnen, brauchen Sie ein Terminal dieses Kontos auf diesem Rechner. Sie können es direkt auf dem Rechner oder über den Client öffnen, siehe [Terminal](/de/deploy/terminal).

1. Öffnen Sie ein neues Terminal. Ein Terminal, das schon vor der Installation offen war, behält seinen alten PATH und findet die Kopie des Moduls nicht.
1. Führen Sie `qodercli` aus. Beim ersten Start zeigt Qoder CLI **Not Login Please Auth** und die Aufforderung, sich mit einem Konto von Qoder anzumelden. Wählen Sie **Sign in to continue** und melden Sie sich nach den Anweisungen auf dem Bildschirm an. Danach nutzt Qoder CLI standardmäßig das Modell aus der Zeile **Qoder CLI** dieses Kontos. Das gilt, solange die Zeile eingeschaltet ist und der Tarif eigene Modelle erlaubt.

   ![Ein Terminal führt qodercli aus und zeigt Not Login Please Auth und Sign in to continue](/guide/zh/deploy_qoder_cli_20_terminal.webp)

Geben Sie ein, was Qoder CLI tun soll, und drücken Sie die Eingabetaste. Der Agent läuft als dieses Konto und liest und schreibt die Dateien dieses Kontos.

Für SSH-Verbindungen über Neutrino gilt dasselbe, zum Beispiel für `nclient ssh` und Remote-SSH in VS Code. Eine neue SSH-Sitzung stellt die angehakten Programme an den Anfang des PATH. Wenn Sie ein Konto anhaken oder den Haken entfernen, bleiben offene SSH-Sitzungen verbunden und behalten ihren alten PATH.

## Freigeben

Qoder CLI hat keine Webseite, deshalb erzeugt die [App-Freigabe](/de/share/web_share) dafür keinen Link. Soll ein Besucher es im Browser nutzen, geben Sie [VSCodium](/de/deploy/vs_codium) frei. Es enthält ein Terminal dieses Kontos.

## Hinweise

Qoder CLI in einem Terminal kann alles, was dieses Konto kann. Dazu gehört, jede Datei des Kontos zu lesen und zu schreiben.

Qoder CLI funktioniert nur nach der Anmeldung mit einem Konto von Qoder. Für die Modelle des Hubs muss der Tarif dieses Kontos außerdem eigene Modelle (BYOK) erlauben. Erlaubt der Tarif das nicht, nutzt Qoder CLI die Modelle des Hubs auch bei eingeschalteter Zeile **Qoder CLI** nicht.

Dieses Modul verwaltet nur die internationale Ausgabe von Qoder CLI. Ihre Einstellungen und Sitzungen liegen in `~/.qoder` dieses Kontos. Die Ausgabe von Qoder für Festlandchina meldet sich bei einem anderen Dienst an und gehört nicht zu diesem Modul.

Das Modul schaltet das eigene automatische Update von Qoder CLI ab, und der Hub verwaltet die Version. Der Agent ändert als dieses Konto die Datei `~/.qoder/settings.json` und setzt `general.enableAutoUpdate` auf `false`. Der übrige Inhalt der Datei bleibt unverändert. Ändern Sie den Wert auf `true`, setzt das Modul ihn bei seiner nächsten Aufgabe wieder auf `false`.

Unter Windows durchsucht das System zuerst den System-PATH und danach den Benutzer-PATH. Liegt eine andere Kopie von Qoder CLI im System-PATH, führt dieses Konto deshalb die andere Kopie aus. Möchten Sie die Kopie des Moduls nutzen, deinstallieren Sie zuerst die andere Kopie. Sie können auch ihren Ordner aus dem System-PATH entfernen.

Die Installation belegt pro Konto etwa 171 MB Speicherplatz.

## Einstellungen

Bis auf die aktivierten Konten und die Zeile **Qoder CLI** können die folgenden Einstellungen auf ihren Standardwerten bleiben.

| Einstellung              | Ort                                                                   | Wirkung                                                                                                                                                                                                                      |
| ------------------------ | --------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**    | **Konfigurieren** auf dem Tab Qoder CLI                               | Jedes angehakte Konto erhält mit npm eine Kopie von Qoder CLI, und `qodercli` steht vorn im PATH dieses Kontos                                                                                                               |
| Zeile **Qoder CLI**      | **AI-Tools nutzen das Gateway des Hubs** im Kontoformular             | Eingeschaltet trägt der Hub seinen Anbieter in `~/.qoder/settings.json` dieses Kontos ein. Ausgeschaltet erhält die Datei wieder ihren Inhalt von vor dem Einschalten, und der Agent setzt `general.enableAutoUpdate` erneut |
| **Automatisches Update** | Hinter **Andere Version installieren…** in der Versionszeile des Tabs | Standardmäßig eingeschaltet; erscheint beim Herausgeber eine neue Version, installiert der Hub sie automatisch                                                                                                               |

Wie der Agent `qodercli` an den Anfang des PATH stellt, steht im Abschnitt Einstellungen von [Claude Code](/de/deploy/claude_code#einstellungen).

## Deinstallieren

Klicken Sie auf dem Tab **Qoder CLI** auf **Deinstallieren** und bestätigen Sie im Dialog. Der Dialog nennt, was bleibt: die Einstellungen und Sitzungen jedes Kontos in `~/.qoder`. Auch die Kopie von Qoder CLI jedes Kontos in `~/.local/share/neutrino/agent/qoder_cli/` bleibt.

![Der Tab Qoder CLI, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_qoder_cli_30_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren von Qoder CLI, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_qoder_cli_31_uninstall_dialog.webp "Bestätigen")

Bei der Deinstallation nimmt der Agent `qodercli` aus dem PATH jedes aktivierten Kontos heraus. `~/.qoder/settings.json` bleibt unverändert, auch `general.enableAutoUpdate: false` bleibt darin. Die Zeile **Qoder CLI** im Kontoformular ändert sich durch die Deinstallation nicht. Brauchen Sie das Gateway des Hubs nicht mehr, schalten Sie die Zeile aus.
