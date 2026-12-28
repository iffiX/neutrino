---
title: "Gemini CLI mit einem Klick bereitstellen"
description: "Neutrino Hub installiert Gemini CLI mit einem Klick unter Windows, macOS und Linux, nutzt die Modelle des AI-Gateways im Hub, und Sie programmieren auch vom Smartphone aus weiter."
---

# Gemini CLI

Gemini CLI ist das Open-Source-AI-Programmierwerkzeug von Google für die Befehlszeile. Neutrino Hub installiert Gemini CLI für die aktivierten Konten. Sie starten es mit `gemini` in einem Terminal auf diesem Rechner.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Gemini CLI ist ein gewöhnliches Programm. Es läuft nur, solange Sie es ausführen, und hat kein Starten und Stoppen. Seine Quelle ist **Externe Quelle**: Der Hub lädt es beim Herausgeber herunter, wie [Arten von Apps](/de/deploy/app_kinds) beschreibt. Gemini CLI steht unter der Lizenz Apache-2.0.

## Unterstützte Systeme

| System                     | Architektur          | Erste Version von Neutrino Hub |
| -------------------------- | -------------------- | ------------------------------ |
| Linux                      | amd64, arm64         | 0.7.0                          |
| Windows 10 1809 oder neuer | amd64, arm64         | 0.7.0                          |
| macOS 13.5 oder neuer      | Apple Silicon, Intel | 0.7.0                          |

## Mehrere Konten

Gemini CLI wird für das Standardkonto dieses Rechners installiert, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto es nutzen, klicken Sie auf **Konfigurieren**, haken Sie das Konto unter **Aktivierte Konten** an und klicken Sie auf **Gemini CLI anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **Gemini CLI**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_gemini_cli_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Gemini CLI rot markiert](/guide/en/deploy_gemini_cli_02_catalog.webp "Auf Gemini CLI klicken")
   ![Die Karte Gemini CLI ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_gemini_cli_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Gemini CLI**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**. Der Tab listet jeden Schritt auf, darunter **Node.js installieren** und **Gemini CLI installieren**.

   ![Die Modulliste, die Zeile Gemini CLI rot markiert](/guide/en/deploy_gemini_cli_04_tab.webp "Auf Gemini CLI klicken")
   ![Der Tab Gemini CLI zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_gemini_cli_05_install.webp "Auf Installieren klicken")
   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_gemini_cli_06_installing.webp "Wird installiert")

1. Zeigt der Tab **bereit**, ist die Installation abgeschlossen. Der Agent hat die vom Modul installierte Kopie im PATH des Standardkontos bereits nach vorn gestellt. Als gewöhnliches Programm hat Gemini CLI auf seinem Tab nur **Installieren**, **Deinstallieren** und **Konfigurieren**, aber kein **Starten** und **Stoppen**.

   ![Der Tab zeigt bereit, die Schaltfläche Konfigurieren rot markiert](/guide/en/deploy_gemini_cli_07_installed.webp)

## Verwenden

### Das AI-Gateway des Hubs nutzen

Soll Gemini CLI das AI-Gateway des Hubs nutzen, schalten Sie vor dem ersten Start die Zeile **Gemini CLI** dieses Kontos ein. Solange das AI-Gateway kein Modell bereitstellt, ist der Schalter grau. Fügen Sie zuerst auf der Seite **AI** einen Schlüssel oder ein Abonnement hinzu, wie [AI-Gateway](/de/hub/ai_gateway) beschreibt.

1. Klicken Sie auf der Seite dieses Rechners im Bereich **Verfügbare Konten** in der Zeile dieses Kontos auf **Bearbeiten**.

   ![Der Bereich Verfügbare Konten, die Schaltfläche Bearbeiten in der Zeile des Kontos rot markiert](/guide/en/deploy_gemini_cli_08_account_edit.webp)

1. Schalten Sie im Bereich **AI-Tools nutzen das Gateway des Hubs** auf dem Tab **Coding-Agent** den Schalter der Zeile **Gemini CLI** ein.

   ![Der Tab Coding-Agent, der Schalter der Zeile Gemini CLI rot markiert](/guide/en/deploy_gemini_cli_09_tool_row.webp)

1. Optional: Wählen Sie unter **Modell** in dieser Zeile ein Modell. Bleibt **Gateway-Vorgabe** gewählt, nutzt Gemini CLI das Standardmodell des AI-Gateways.

   ![Die Modellauswahl der Zeile Gemini CLI ist aufgeklappt, ein Modell rot markiert](/guide/en/deploy_gemini_cli_10_tool_model.webp)

1. Klicken Sie auf **Speichern**.

   ![Unten im Kontoformular, die Schaltfläche Speichern rot markiert](/guide/en/deploy_gemini_cli_11_save.webp)

1. Kehren Sie zum Tab **Gemini CLI** zurück. Zeigt die Zeile des Kontos **Nutzt das AI-Gateway des Hubs**, ist die Einstellung wirksam. Ist der Schalter aus, zeigt die Zeile **Nutzt seine eigenen Einstellungen**. Dieser Schalter liegt nicht auf dem Tab Gemini CLI, und eine Änderung wirkt ohne **Gemini CLI anwenden**.

   ![Der Tab Gemini CLI, die Zeile des Kontos zeigt Nutzt das AI-Gateway des Hubs](/guide/en/deploy_gemini_cli_12_switched.webp)

Ist der Schalter eingeschaltet, ändert der Agent `.env` und `settings.json` im Ordner `~/.gemini` des Kontos und macht den Hub zum aktuellen Anbieter von Gemini CLI. Schalten Sie den Schalter aus, erhalten beide Dateien Byte für Byte wieder den Inhalt von vor dem Einschalten. Danach schreibt der Agent erneut die zwei Einstellungen, die das automatische Update abschalten, wie [Hinweise](#hinweise) beschreibt.

### Im Terminal ausführen

Sie brauchen ein Terminal dieses Kontos auf diesem Rechner. Sie können es direkt auf dem Rechner oder über den Client öffnen, siehe [Terminal](/de/deploy/terminal).

1. Öffnen Sie ein neues Terminal. Ein Terminal, das schon vor der Installation offen war, behält seinen alten PATH und findet die Kopie des Moduls nicht.
1. Führen Sie `gemini` aus. Ist der Schalter **Gemini CLI** dieses Kontos aus, wählen Sie beim ersten Start nach den Anweisungen auf dem Bildschirm eine Anmeldeart. Die Kosten legt Google fest.

   ![Ein Terminal führt gemini aus und zeigt den Bildschirm des ersten Starts](/guide/zh/deploy_gemini_cli_13_terminal.webp)

Für SSH-Verbindungen über Neutrino gilt dasselbe, zum Beispiel für `nclient ssh` und Remote-SSH in VS Code. Eine neue SSH-Sitzung stellt die angehakten Programme an den Anfang des PATH. Wenn Sie ein Konto anhaken oder den Haken entfernen, bleiben offene SSH-Sitzungen verbunden und behalten ihren alten PATH.

## Freigeben

Gemini CLI hat keine Webseite, deshalb erzeugt die [App-Freigabe](/de/share/web_share) dafür keinen Link.

## Hinweise

Gemini CLI in einem Terminal kann alles, was dieses Konto kann. Dazu gehört, jede Datei des Kontos zu lesen und zu schreiben.

Der Hub verwaltet die Version. Er liest einmal am Tag die Versionsliste des Herausgebers. **Automatisches Update** auf dem Tab Gemini CLI ist standardmäßig eingeschaltet. Der Hub stellt den Rechner dann auf jede neue Version um, ohne dass Sie auf **Update** klicken.

Der Agent schreibt als das jeweilige aktivierte Konto die folgenden zwei Einstellungen in `~/.gemini/settings.json` des Kontos, um das automatische Update von Gemini CLI abzuschalten. Die übrigen Einstellungen in der Datei bleiben unverändert.

```json
{
  "general": {
    "enableAutoUpdate": false,
    "enableAutoUpdateNotification": false
  }
}
```

Ist die Datei kein JSON-Objekt oder enthält sie einen Kommentar, lässt der Agent sie unverändert und nennt die Datei in seinem Protokoll. Dann bleibt das eigene automatische Update von Gemini CLI eingeschaltet, und es installiert mit npm eine weitere Kopie von Gemini CLI an einem globalen Ort.

Das Modul bringt sein eigenes Node.js 24.22.3 mit und lässt jedes Node.js auf dem Rechner unberührt. Das entpackte Programm belegt 96 MB, Node.js etwa 190 MB. Beide gibt es auf jedem Rechner nur einmal, und alle aktivierten Konten teilen sie.

Unter Windows durchsucht das System zuerst den System-PATH und danach den Benutzer-PATH. Liegt eine andere Kopie von Gemini CLI im System-PATH, führt dieses Konto deshalb die andere Kopie aus. Soll dieses Konto die Kopie des Moduls nutzen, deinstallieren Sie die andere Kopie oder entfernen Sie ihren Ordner aus dem System-PATH.

## Einstellungen

Die folgenden Einstellungen können auf ihren Standardwerten bleiben.

| Einstellung                     | Ort                                                                             | Wirkung                                                                                                                                                |
| ------------------------------- | ------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Aktivierte Konten**           | **Konfigurieren** auf dem Tab Gemini CLI                                        | Die angehakten Konten nutzen das vom Modul installierte Gemini CLI                                                                                     |
| Zeile **Gemini CLI** und Modell | **AI-Tools nutzen das Gateway des Hubs** im Kontoformular, Tab **Coding-Agent** | Das Gemini CLI dieses Kontos nutzt die Modelle des AI-Gateways; die Kontozeile auf dem Tab Gemini CLI zeigt das Ergebnis                               |
| **Automatisches Update**        | Die Versionszeile auf dem Tab Gemini CLI                                        | Standardmäßig eingeschaltet: Der Hub installiert jede neue Version. Wählen Sie über **Andere Version installieren…** eine Version, schaltet es sich ab |

![Die Versionszeile auf dem Tab Gemini CLI, die Schaltfläche Automatisches Update rot markiert](/guide/en/deploy_gemini_cli_14_auto_update.webp)

Ist ein Konto aktiviert, richtet der Agent je nach System Folgendes ein, damit die Shell des Kontos zuerst die Kopie des Moduls findet:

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

Entfernen Sie den Haken bei diesem Konto, nimmt der Agent den Programmordner von Gemini CLI aus `env.sh` heraus; unter Windows entfernt er ihn aus dem Benutzer-PATH. [Claude Code](/de/deploy/claude_code), [Codex](/de/deploy/codex) und die anderen Befehlszeilenprogramme nutzen dieselbe `env.sh` und dieselbe Zeile. Ist das Konto bei keinem dieser Module mehr angehakt, löscht der Agent die Zeile und `env.sh`, und die Startdateien des Kontos sind wieder im Originalzustand.

## Deinstallieren

Klicken Sie auf dem Tab **Gemini CLI** auf **Deinstallieren** und bestätigen Sie im Dialog. Der Dialog nennt, was bleibt: die Einstellungen jedes Kontos in `~/.gemini` und jedes Gemini CLI, das außerhalb dieses Moduls installiert wurde.

![Der Dialog zum Deinstallieren von Gemini CLI, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_gemini_cli_15_uninstall_dialog.webp)

Der Agent löscht das vom Modul installierte Programm und sein eigenes Node.js. Er löscht nur Ordner, deren Name eindeutig zu Neutrino Hub gehört. Gemeinsam genutzte Ordner wie `~/.local/share`, `~/.local` und `~/.config/fish` bleiben erhalten.
