---
title: "Antigravity CLI mit einem Klick bereitstellen"
description: "Neutrino Hub installiert Antigravity CLI mit einem Klick unter Windows, macOS oder Linux. Der Hub verbindet es mit seinem AI-Gateway und öffnet es auf Ihrem Smartphone."
---

# Antigravity CLI

Antigravity CLI ist das AI-Programmierwerkzeug von Google für die Befehlszeile. Neutrino Hub installiert Antigravity CLI für die aktivierten Konten. Sie starten es mit `agy` in einem Terminal auf diesem Rechner.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Antigravity CLI ist ein gewöhnliches Programm. Es läuft nur, solange Sie es ausführen, und hat weder Starten noch Stoppen. Seine Quelle ist **Externe Quelle**: Der Hub lädt es beim Herausgeber herunter, wie [Arten von Apps](/de/deploy/app_kinds) beschreibt. Antigravity CLI ist keine Open-Source-Software, und sein Repository nennt keine Lizenz. Sie nutzen es nach den Bedingungen von Google.

## Unterstützte Systeme

| System                     | Architektur          | Erste Version von Neutrino Hub |
| -------------------------- | -------------------- | ------------------------------ |
| Linux                      | amd64, arm64         | 0.7.0                          |
| Windows 10 1809 oder neuer | amd64, arm64         | 0.7.0                          |
| macOS 13 oder neuer        | Apple Silicon, Intel | 0.7.0                          |

## Mehrere Konten

Antigravity CLI wird für das Standardkonto dieses Rechners installiert, deshalb wählen Sie bei der Installation kein Konto. Für ein weiteres Konto klicken Sie auf **Konfigurieren** und haken das Konto unter **Aktivierte Konten** an. Klicken Sie dann auf **Antigravity CLI anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **Antigravity CLI**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_agy_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Antigravity CLI rot markiert](/guide/en/deploy_agy_02_catalog.webp "Auf Antigravity CLI klicken")
   ![Die Karte Antigravity CLI ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_agy_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Antigravity CLI**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**. Der Tab listet jeden Schritt auf.

   ![Die Modulliste, die Zeile Antigravity CLI rot markiert](/guide/en/deploy_agy_04_tab.webp "Auf Antigravity CLI klicken")
   ![Der Tab Antigravity CLI zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_agy_05_install.webp "Auf Installieren klicken")
   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_agy_06_installing.webp "Wird installiert")

1. Zeigt der Tab **bereit**, ist die Installation abgeschlossen. Der Agent hat die vom Modul installierte Kopie im PATH des Standardkontos bereits nach vorn gestellt. Als gewöhnliches Programm hat Antigravity CLI auf seinem Tab nur **Installieren**, **Deinstallieren** und **Konfigurieren**, aber weder **Starten** noch **Stoppen**.

   ![Der Tab zeigt bereit, die Schaltfläche Konfigurieren rot markiert](/guide/en/deploy_agy_07_installed.webp)

## Verwenden

### Das AI-Gateway des Hubs nutzen

Soll Antigravity CLI das AI-Gateway des Hubs nutzen, schalten Sie vor dem ersten Start die Zeile **Antigravity CLI** dieses Kontos ein. Solange das AI-Gateway kein Modell bereitstellt, ist der Schalter grau. Fügen Sie zuerst auf der Seite **AI** einen Schlüssel oder ein Abonnement hinzu, wie [AI-Gateway](/de/hub/ai_gateway) beschreibt.

1. Klicken Sie auf der Rechnerseite im Bereich **Verfügbare Konten** in der Zeile dieses Kontos auf **Bearbeiten**.

   ![Der Bereich Verfügbare Konten, die Schaltfläche Bearbeiten in der Zeile des Kontos rot markiert](/guide/en/deploy_agy_08_account_edit.webp)

1. Schalten Sie im Bereich **AI-Tools nutzen das Gateway des Hubs** auf dem Tab **Coding-Agent** den Schalter der Zeile **Antigravity CLI** ein.

   ![Der Tab Coding-Agent, der Schalter der Zeile Antigravity CLI rot markiert](/guide/en/deploy_agy_09_tool_row.webp)

1. Optional: Wählen Sie unter **Modell** in dieser Zeile ein Modell. Bleibt **Gateway-Vorgabe** gewählt, nutzt Antigravity CLI das Standardmodell des AI-Gateways.

   ![Die Modellauswahl der Zeile Antigravity CLI ist aufgeklappt, ein Modell rot markiert](/guide/en/deploy_agy_10_tool_model.webp)

1. Klicken Sie auf **Speichern**.

   ![Unten im Kontoformular, die Schaltfläche Speichern rot markiert](/guide/en/deploy_agy_11_save.webp)

1. Kehren Sie zum Tab **Antigravity CLI** zurück. Zeigt die Zeile des Kontos **Nutzt das AI-Gateway des Hubs**, ist die Einstellung wirksam. Ist der Schalter aus, zeigt die Zeile **Nutzt seine eigenen Einstellungen**. Dieser Schalter liegt nicht auf dem Tab Antigravity CLI, und eine Änderung wirkt ohne **Antigravity CLI anwenden**.

   ![Der Tab Antigravity CLI, die Zeile des Kontos zeigt Nutzt das AI-Gateway des Hubs](/guide/en/deploy_agy_12_switched.webp)

Ist der Schalter eingeschaltet, ändert der Agent `~/.gemini/config/config.json` dieses Kontos und macht den Hub zum aktuellen Anbieter von Antigravity CLI. Wenn Sie den Schalter ausschalten, erhält die Datei wieder ihren vorigen Inhalt.

### Im Terminal ausführen

Sie brauchen ein Terminal dieses Kontos auf diesem Rechner. Sie können es direkt auf dem Rechner oder über den Client öffnen, siehe [Terminal](/de/deploy/terminal).

1. Öffnen Sie ein neues Terminal. Ein Terminal, das schon vor der Installation offen war, behält seinen alten PATH und findet die Kopie des Moduls nicht.
1. Führen Sie `agy` aus. Ist der Schalter **Antigravity CLI** dieses Kontos aus, fordert der erste Start eine Anmeldung an. Melden Sie sich mit Ihrem Google-Konto an oder geben Sie einen Gemini-API-Schlüssel ein. Die Kosten legt Google fest.

   ![Ein Terminal führt agy aus und zeigt den Bildschirm des ersten Starts](/guide/zh/deploy_agy_13_terminal.webp)

Für die SSH-Verbindungen von Neutrino gilt dasselbe, zum Beispiel für `nclient ssh` und Remote-SSH in VS Code. Eine neue SSH-Sitzung stellt die angehakten Programme an den Anfang des PATH. Wenn Sie ein Konto anhaken oder den Haken entfernen, bleiben offene SSH-Sitzungen verbunden und behalten ihren alten PATH.

## Freigeben

Antigravity CLI hat keine Webseite, deshalb erzeugt die [App-Freigabe](/de/share/web_share) dafür keinen Link.

## Hinweise

Antigravity CLI in einem Terminal kann alles, was dieses Konto kann. Dazu gehört, jede Datei des Kontos zu lesen und zu schreiben.

In der Kopie des Moduls ist das eigene automatische Update von Antigravity CLI abgeschaltet, und der Hub verwaltet die Version. Er liest einmal am Tag die Versionsliste auf GitHub; der Herausgeber veröffentlicht etwa jeden Tag eine neue Version. **Automatisches Update** auf dem Tab Antigravity CLI ist standardmäßig eingeschaltet. Der Hub stellt den Rechner dann auf jede neue Version um, ohne dass Sie auf **Update** klicken.

Der Hub lädt Antigravity CLI nur von der Release-Seite auf GitHub herunter, ohne Spiegelserver. Der Computer des Hubs muss GitHub erreichen, um es zu installieren und zu aktualisieren.

Unter Linux amd64 ist das entpackte Programm eine einzige Datei von 323 MB. Es gibt sie auf jedem Rechner nur einmal, und alle aktivierten Konten teilen sie.

Unter Windows durchsucht das System zuerst den System-PATH und danach den Benutzer-PATH. Liegt eine andere Kopie von Antigravity CLI im System-PATH, führt dieses Konto deshalb die andere Kopie aus. Soll dieses Konto die Kopie des Moduls nutzen, deinstallieren Sie die andere Kopie oder entfernen Sie ihren Ordner aus dem System-PATH.

## Einstellungen

Die folgenden Einstellungen können auf ihren Standardwerten bleiben.

| Einstellung                          | Ort                                                                             | Wirkung                                                                                                                                                    |
| ------------------------------------ | ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**                | **Konfigurieren** auf dem Tab Antigravity CLI                                   | Die angehakten Konten nutzen das vom Modul installierte Antigravity CLI                                                                                    |
| Zeile **Antigravity CLI** und Modell | **AI-Tools nutzen das Gateway des Hubs** im Kontoformular, Tab **Coding-Agent** | Das Antigravity CLI dieses Kontos nutzt die Modelle des AI-Gateways; die Kontozeile auf dem Tab Antigravity CLI zeigt das Ergebnis                         |
| **Automatisches Update**             | Die Versionszeile auf dem Tab Antigravity CLI                                   | Standardmäßig eingeschaltet: Der Hub installiert jeweils die neueste Version. Die Wahl einer Version über **Andere Version installieren…** schaltet es aus |

![Die Versionszeile auf dem Tab Antigravity CLI, die Schaltfläche Automatisches Update rot markiert](/guide/en/deploy_agy_14_auto_update.webp)

Damit die Shell des Kontos zuerst die Kopie des Moduls findet, richtet der Agent für ein aktiviertes Konto je nach System Folgendes ein:

| System  | Was der Agent einrichtet                                                                                                                                                                              |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Linux   | Schreibt `~/.local/share/neutrino/agent/env.sh` und fügt am Ende der Startdatei des Kontos eine Zeile an, die diese Datei lädt. Die Datei stellt den Programmordner des Moduls an den Anfang des PATH |
| macOS   | Wie unter Linux, die Datei ist `~/Library/Application Support/Neutrino/agent/env.sh`                                                                                                                  |
| Windows | Stellt den Programmordner des Moduls an den Anfang des Benutzer-PATH dieses Kontos                                                                                                                    |

Welche Startdatei die Zeile erhält, hängt von der Login-Shell des Kontos ab:

| Login-Shell   | Startdatei                                                                                                      |
| ------------- | --------------------------------------------------------------------------------------------------------------- |
| bash          | `~/.bashrc` und eine Login-Datei: `~/.bash_profile`; fehlt sie, `~/.bash_login`; fehlt auch diese, `~/.profile` |
| zsh           | `~/.zshrc`                                                                                                      |
| fish          | `~/.config/fish/config.fish`; die Zeile lädt `env.fish` neben `env.sh`                                          |
| Andere Shells | `~/.profile`                                                                                                    |

Wenn Sie den Haken bei diesem Konto entfernen, nimmt der Agent den Programmordner von Antigravity CLI aus `env.sh` heraus; unter Windows entfernt er den Ordner aus dem Benutzer-PATH. [Claude Code](/de/deploy/claude_code), [Codex](/de/deploy/codex) und die anderen Befehlszeilenprogramme nutzen dieselbe `env.sh` und dieselbe Zeile. Ist das Konto bei keinem dieser Module mehr angehakt, löscht der Agent die Zeile und `env.sh`. Die Startdateien des Kontos sind dann wieder im Originalzustand.

## Deinstallieren

Klicken Sie auf dem Tab **Antigravity CLI** auf **Deinstallieren** und bestätigen Sie im Dialog. Der Dialog nennt, was bleibt: die Einstellungen jedes Kontos in `~/.gemini/antigravity-cli` und jedes Antigravity CLI, das außerhalb dieses Moduls installiert wurde.

![Der Dialog zum Deinstallieren von Antigravity CLI, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_agy_15_uninstall_dialog.webp)

Der Agent löscht das vom Modul installierte Programm. Er löscht nur Ordner, deren Name eindeutig zu Neutrino Hub gehört. Gemeinsam genutzte Ordner wie `~/.local/share`, `~/.local` und `~/.config/fish` bleiben erhalten.
