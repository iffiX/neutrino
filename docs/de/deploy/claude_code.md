---
title: "Claude Code mit einem Klick bereitstellen"
description: "Neutrino Hub installiert Claude Code mit einem Klick unter Windows, macOS und Linux und verbindet es mit dem AI-Gateway des Hubs. Sie programmieren auch vom Smartphone aus weiter."
---

# Claude Code

Claude Code ist das AI-Programmierwerkzeug von Anthropic für die Befehlszeile. Neutrino Hub installiert Claude Code für die aktivierten Konten. Sie starten es mit `claude` in einem Terminal auf diesem Rechner.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Claude Code ist ein gewöhnliches Programm. Es läuft nur, solange Sie es ausführen, und lässt sich weder starten noch stoppen. Seine Quelle ist **Externe Quelle**: Der Hub lädt es beim Herausgeber herunter, wie [Arten von Apps](/de/deploy/app_kinds) beschreibt. Claude Code ist keine Open-Source-Software, und Sie nutzen es nach den rechtlichen Bedingungen von Anthropic.

## Unterstützte Systeme

| System                     | Architektur          | Erste Version von Neutrino Hub |
| -------------------------- | -------------------- | ------------------------------ |
| Linux                      | amd64, arm64         | 0.6.0                          |
| Windows 10 1809 oder neuer | amd64, arm64         | 0.6.0                          |
| macOS 13 oder neuer        | Apple Silicon, Intel | 0.6.0                          |

## Mehrere Konten

Claude Code wird für das Standardkonto dieses Rechners installiert, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto es nutzen, klicken Sie auf **Konfigurieren**, haken Sie das Konto unter **Aktivierte Konten** an und klicken Sie auf **Claude Code anwenden**. Die Schritte stehen unter [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen).

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **Claude Code**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_claude_code_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Claude Code rot markiert](/guide/en/deploy_claude_code_02_catalog.webp "Auf Claude Code klicken")
   ![Die Karte Claude Code ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_claude_code_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Claude Code**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**. Der Tab listet jeden Schritt auf.

   ![Die Modulliste, die Zeile Claude Code rot markiert](/guide/en/deploy_claude_code_04_tab.webp "Auf Claude Code klicken")
   ![Der Tab Claude Code zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_claude_code_05_install.webp "Auf Installieren klicken")
   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_claude_code_06_installing.webp "Wird installiert")

1. Zeigt der Tab **bereit**, ist die Installation abgeschlossen. Der Agent hat die vom Modul installierte Kopie im PATH des Standardkontos bereits nach vorn gestellt. Als gewöhnliches Programm hat Claude Code auf seinem Tab nur **Installieren**, **Deinstallieren** und **Konfigurieren**, aber weder **Starten** noch **Stoppen**.

   ![Der Tab zeigt bereit, die Schaltfläche Konfigurieren rot markiert](/guide/en/deploy_claude_code_07_installed.webp)

## Verwenden

Vorher brauchen Sie ein Terminal dieses Kontos auf diesem Rechner. Sie können es direkt auf dem Rechner oder über den Client öffnen, wie [Terminal](/de/deploy/terminal) beschreibt.

1. Öffnen Sie ein neues Terminal. Ein Terminal, das schon vor der Installation offen war, behält seinen alten PATH und findet die Kopie des Moduls nicht.
1. Führen Sie `claude` aus. Melden Sie sich beim ersten Start nach den Anweisungen auf dem Bildschirm mit Ihrem eigenen Konto bei Claude an. Die Kosten legt Anthropic fest.

   ![Ein Terminal führt claude aus und zeigt den Bildschirm des ersten Starts](/guide/zh/deploy_claude_code_12_terminal.webp)

Für SSH-Verbindungen über Neutrino gilt dasselbe, zum Beispiel für `nclient ssh` und Remote-SSH in VS Code. Eine neue SSH-Sitzung stellt die angehakten Programme an den Anfang des PATH. Wenn Sie ein Konto anhaken oder den Haken entfernen, bleiben offene SSH-Sitzungen verbunden und behalten ihren alten PATH.

Soll Claude Code das AI-Gateway des Hubs nutzen, bearbeiten Sie dieses Konto auf der Rechnerseite unter **Verfügbare Konten**. Schalten Sie unter **AI-Tools nutzen das Gateway des Hubs** im Tab **Coding-Agent** die Zeile **Claude Code** ein. Möchten Sie andere Modelle, wählen Sie sie unter **Standardmodell**, **Opus-Stufe**, **Sonnet-Stufe** und **Haiku-Stufe**. Klicken Sie dann auf **Speichern**. Die Schritte stehen unter [AI-Gateway](/de/hub/ai_gateway#dem-hub-beigetretene-rechner).

Die Kontozeile auf dem Tab Claude Code zeigt dann **Nutzt das AI-Gateway des Hubs**. Ist die Zeile aus, zeigt sie **Nutzt seine eigenen Einstellungen**. Der Schalter liegt außerhalb des Tabs Claude Code, und eine Änderung daran wirkt, ohne dass Sie auf **Claude Code anwenden** klicken.

## Freigeben

Claude Code hat keine Webseite, deshalb erzeugt die [App-Freigabe](/de/share/web_share) dafür keinen Link. Möchten Sie Claude Code im Browser nutzen, installieren Sie [CloudCLI](/de/deploy/cloudcli) oder [Codeg](/de/deploy/codeg) und geben Sie diese App frei.

## Hinweise

Claude Code in einem Terminal kann alles, was dieses Konto kann. Dazu gehört, jede Datei des Kontos zu lesen und zu schreiben.

In der Kopie des Moduls ist das eigene automatische Update von Claude Code abgeschaltet, und der Hub verwaltet die Version. **Automatisches Update** auf dem Tab ist standardmäßig eingeschaltet. Erscheint beim Herausgeber eine neue Version, stellt der Hub das Modul darauf um, wie [Automatisches Update](/de/deploy/on_a_machine#automatisches-update) beschreibt.

Unter Windows durchsucht das System zuerst den System-PATH und danach den Benutzer-PATH. Liegt eine andere Kopie von Claude Code im System-PATH, führt dieses Konto deshalb die andere Kopie aus. Soll das Konto die Kopie des Moduls nutzen, deinstallieren Sie die andere Kopie zuerst oder entfernen Sie ihren Ordner aus dem System-PATH.

## Einstellungen

Die folgenden Einstellungen können auf ihren Standardwerten bleiben.

| Einstellung                                                    | Ort                                           | Wirkung                                                                                                                             |
| -------------------------------------------------------------- | --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**                                          | **Konfigurieren** auf dem Tab Claude Code     | Die angehakten Konten nutzen das vom Modul installierte Claude Code                                                                 |
| **Claude Code** unter **AI-Tools nutzen das Gateway des Hubs** | Das Kontoformular unter **Verfügbare Konten** | Das Claude Code dieses Kontos nutzt das [AI-Gateway](/de/hub/ai_gateway); die Kontozeile auf dem Tab Claude Code zeigt das Ergebnis |

Ist ein Konto aktiviert, sorgt der Agent dafür, dass seine Shell zuerst die Kopie des Moduls findet. Dazu richtet er je nach System Folgendes ein:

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

Entfernen Sie den Haken bei diesem Konto, nimmt der Agent den Programmordner von Claude Code aus `env.sh` heraus. Unter Windows entfernt er ihn aus dem Benutzer-PATH. [Codex](/de/deploy/codex), [OpenCode](/de/deploy/opencode) und die anderen Befehlszeilenprogramme nutzen dieselbe `env.sh` und dieselbe Zeile. Ist das Konto bei keinem dieser Module mehr angehakt, löscht der Agent die Zeile und `env.sh`. Die Startdateien des Kontos sind dann wieder im Originalzustand.

## Deinstallieren

Klicken Sie auf dem Tab **Claude Code** auf **Deinstallieren** und bestätigen Sie im Dialog. Der Dialog nennt, was bleibt: die Einstellungen jedes Kontos in `~/.claude` und jedes Claude Code, das außerhalb dieses Moduls installiert wurde.

![Der Dialog zum Deinstallieren von Claude Code, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_claude_code_14_uninstall_dialog.webp)

Der Agent löscht nur Ordner, deren Name eindeutig zu Neutrino Hub gehört. Gemeinsam genutzte Ordner wie `~/.local/share`, `~/.local` und `~/.config/fish` bleiben erhalten.
