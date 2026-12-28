---
title: "MiniMax Code mit einem Klick bereitstellen"
description: "Neutrino Hub installiert MiniMax Code mit einem Klick unter Windows, macOS oder Linux, eine Kopie pro Konto. Ein Schalter verbindet es mit dem AI-Gateway des Hubs."
---

# MiniMax Code

MiniMax Code ist ein quelloffenes AI-Programmierwerkzeug von MiniMax für die Befehlszeile, sein Befehl ist `mcode`. Neutrino Hub installiert mit npm eine Kopie für jedes aktivierte Konto. Sie starten es mit `mcode` in einem Terminal auf diesem Rechner.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

MiniMax Code ist ein gewöhnliches Programm. Es läuft nur, solange Sie es ausführen, und hat kein Starten und Stoppen. Seine Quelle ist **Externe Quelle**, wie [Arten von Apps](/de/deploy/app_kinds) beschreibt.

Der Agent installiert zuerst das Node.js, das der Hub bereitstellt. Danach führt er npm unter jedem Konto aus und installiert MiniMax Code in den eigenen Ordner dieses Kontos. MiniMax Code steht unter der MIT-Lizenz.

## Unterstützte Systeme

| System                     | Architektur          | Erste Version von Neutrino Hub |
| -------------------------- | -------------------- | ------------------------------ |
| Linux                      | amd64, arm64         | 0.7.0                          |
| Windows 10 1809 oder neuer | amd64, arm64         | 0.7.0                          |
| macOS 13.5 oder neuer      | Apple Silicon, Intel | 0.7.0                          |

## Mehrere Konten

MiniMax Code wird für das Standardkonto dieses Rechners installiert, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto es nutzen, klicken Sie auf **Konfigurieren** und haken Sie das Konto unter **Aktivierte Konten** an. Klicken Sie dann auf **MiniMax Code anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt. npm installiert für jedes angehakte Konto eine eigene Kopie, unter Linux mit je etwa 430 MB Speicherplatz.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Haken Sie im Dialog in der Kategorie **AI-Agenten** die Karte **MiniMax Code** an. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_minimax_code_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte MiniMax Code rot markiert](/guide/en/deploy_minimax_code_02_catalog.webp "Auf MiniMax Code klicken")
   ![Die Karte MiniMax Code ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_minimax_code_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **MiniMax Code**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   Der Tab listet jeden Schritt auf. Der Schritt **npm für lab ausführen** installiert MiniMax Code für das Standardkonto lab.

   ![Die Modulliste, die Zeile MiniMax Code rot markiert](/guide/en/deploy_minimax_code_04_tab.webp "Auf MiniMax Code klicken")
   ![Der Tab MiniMax Code zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_minimax_code_05_install.webp "Auf Installieren klicken")
   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_minimax_code_06_installing.webp "Wird installiert")

1. Nach der Installation zeigt der Tab **bereit**. Unter Linux amd64 dauert die ganze Installation etwa 40 Sekunden. Unter Windows 11 mit eingeschaltetem Microsoft Defender und zwei weiteren Modulen, die gleichzeitig installiert werden, dauert sie etwa 5 Minuten.

   Der Agent hat `mcode` im PATH des Standardkontos bereits nach vorn gestellt. Der Tab hat nur **Installieren**, **Deinstallieren** und **Konfigurieren**, aber kein **Starten** und **Stoppen**.

   ![Der Tab zeigt bereit, die Schaltfläche Konfigurieren rot markiert](/guide/en/deploy_minimax_code_07_installed.webp)

Außer MiniMax Code selbst lädt der Schritt mit npm eine vorkompilierte Datei von better-sqlite3 herunter, die MiniMax Code nutzt. Er lädt sie zuerst von GitHub und, wenn das fehlschlägt, von npmmirror. Schlägt dieser Schritt fehl, zeigt der Tab den Grund, zum Beispiel eine nicht erreichbare Adresse oder zu wenig Arbeitsspeicher. Ist die Ursache behoben, klicken Sie erneut auf **Installieren**, um es noch einmal zu versuchen. Andere Fälle finden Sie unter [Fehlerbehebung](/de/reference/troubleshooting).

## Verwenden

Bevor Sie beginnen, brauchen Sie ein Terminal dieses Kontos auf diesem Rechner. Sie können es direkt auf dem Rechner oder über den Client öffnen, siehe [Terminal](/de/deploy/terminal).

1. Öffnen Sie ein neues Terminal. Ein Terminal, das schon vor der Installation offen war, behält seinen alten PATH und findet `mcode` nicht.
1. Führen Sie `mcode` aus. MiniMax Code öffnet seine Oberfläche im Terminal.

   Ist die Zeile **MiniMax Code** eingeschaltet, öffnet es mit **Ready** und nutzt das Modell des Hubs. Die unterste Zeile nennt dieses Modell. Ist die Zeile ausgeschaltet, richten Sie es beim ersten Start nach den Anweisungen auf dem Bildschirm ein. Die Kosten legt der gewählte Anbieter fest.

   ![Ein Terminal führt mcode aus und zeigt Ready und das Modell des Hubs](/guide/zh/deploy_minimax_code_12_terminal.webp)

Für SSH-Verbindungen über Neutrino gilt dasselbe, zum Beispiel für `nclient ssh` und Remote-SSH in VS Code. Eine neue SSH-Sitzung stellt die angehakten Programme an den Anfang des PATH. Eine schon offene SSH-Sitzung behält ihren alten PATH.

Soll MiniMax Code das AI-Gateway des Hubs nutzen, schalten Sie die Zeile MiniMax Code dieses Kontos ein:

1. Klicken Sie auf der Rechnerseite unter **Verfügbare Konten** in der Zeile dieses Kontos auf **Bearbeiten**.

   ![Die Rechnerseite, die Schaltfläche Bearbeiten in der Zeile des Kontos rot markiert](/guide/en/hub_ai_gateway_19_account_edit.webp)

1. Schalten Sie unter **AI-Tools nutzen das Gateway des Hubs** im Tab **Coding-Agent** den Schalter der Zeile **MiniMax Code** ein. Ist der Schalter eingeschaltet, zeigt die Zeile das Feld **Modell**, in dem Sie ein anderes Modell des Gateways wählen können.

   ![Der Tab Coding-Agent im Kontoformular, der Schalter der Zeile MiniMax Code rot markiert](/guide/en/deploy_minimax_code_13_gateway_row.webp)

1. Klicken Sie auf **Speichern**. Zeigt die Zeile des Kontos auf dem Tab MiniMax Code **Nutzt das AI-Gateway des Hubs**, ist die Einstellung wirksam.

   ![Der Tab MiniMax Code, die Zeile des Kontos zeigt Nutzt das AI-Gateway des Hubs](/guide/en/deploy_minimax_code_14_gateway_on.webp)

Ist der Schalter eingeschaltet, führt der Agent cc-switch aus und trägt den Anbieter `neutrino` des Hubs in `~/.minimax/config.yaml` ein. Die Anbieter und Einstellungen, die schon in der Datei stehen, bleiben erhalten.

Schalten Sie den Schalter aus, erhält die Datei wieder ihren vorigen Inhalt, und der Tab zeigt **Nutzt seine eigenen Einstellungen**. Eine Änderung des Schalters wird ohne **MiniMax Code anwenden** wirksam. Solange das Gateway kein Modell bereitstellt, bleibt der Schalter aus.

## Freigeben

Dieses Modul installiert nur das Befehlszeilenprogramm, und das Panel hat keine Webseite von MiniMax Code. Deshalb erzeugt die [App-Freigabe](/de/share/web_share) dafür keinen Link.

## Hinweise

MiniMax Code in einem Terminal kann alles, was dieses Konto kann. Dazu gehört, jede Datei des Kontos zu lesen und zu schreiben.

Der Hub verwaltet die Version, wie [Version wechseln](/de/deploy/on_a_machine#version-wechseln) beschreibt. **Automatisches Update** auf dem Tab ist standardmäßig eingeschaltet: Der Hub liest einmal am Tag die Versionen auf npm und stellt auf die neueste um. Wählen Sie unter **Andere Version installieren…** eine Version, schaltet sich **Automatisches Update** ab.

MiniMax Code hat kein eigenes automatisches Update und aktualisiert sich nur, wenn Sie `mcode update` ausführen. Dieser Befehl ersetzt die Kopie dieses Kontos. Das nächste Anwenden des Moduls installiert wieder die Version des Hubs.

Die Einstellungen und Sitzungen von MiniMax Code liegen in `~/.minimax` dieses Kontos.

MiniMax Code erreicht das AI-Gateway des Hubs über den Agenten auf diesem Rechner. Ist der Agent gestoppt oder vom Hub getrennt, sind die Modelle des Gateways nicht erreichbar.

Unter Windows durchsucht das System zuerst den System-PATH und danach den Benutzer-PATH. Liegt eine andere Kopie von MiniMax Code im System-PATH, führt dieses Konto deshalb die andere Kopie aus. Soll dieses Konto die Kopie des Moduls nutzen, deinstallieren Sie die andere Kopie. Sie können auch ihren Ordner aus dem System-PATH entfernen.

## Einstellungen

Die folgenden Einstellungen können auf ihren Standardwerten bleiben.

| Einstellung                             | Ort                                                       | Wirkung                                                                                                                               |
| --------------------------------------- | --------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**                   | **Konfigurieren** auf dem Tab MiniMax Code                | Jedes angehakte Konto erhält seine eigene Kopie von MiniMax Code                                                                      |
| **Automatisches Update**                | Die Versionszeile auf dem Tab MiniMax Code                | Solange es eingeschaltet ist, stellt der Hub MiniMax Code auf die neueste Version um                                                  |
| **MiniMax Code** unter **Coding-Agent** | **AI-Tools nutzen das Gateway des Hubs** im Kontoformular | Das MiniMax Code dieses Kontos nutzt das [AI-Gateway](/de/hub/ai_gateway); die Kontozeile auf dem Tab MiniMax Code zeigt das Ergebnis |

Ist ein Konto aktiviert, richtet der Agent je nach System Folgendes ein, damit die Shell des Kontos zuerst `mcode` findet:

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

Entfernen Sie den Haken bei diesem Konto, nimmt der Agent den Programmordner von MiniMax Code aus `env.sh` heraus. Unter Windows nimmt er ihn aus dem Benutzer-PATH heraus. [Claude Code](/de/deploy/claude_code) und die anderen Module für Befehlszeilenprogramme nutzen dieselbe `env.sh` und dieselbe Zeile. Ist das Konto bei keinem dieser Module mehr angehakt, löscht der Agent die Zeile und `env.sh`. Die Startdateien des Kontos sind dann wieder im Originalzustand.

## Deinstallieren

Klicken Sie auf dem Tab **MiniMax Code** auf **Deinstallieren** und bestätigen Sie im Dialog. Der Dialog nennt, was bleibt: die Einstellungen und Sitzungen jedes Kontos in `~/.minimax`. Auch seine Kopie von MiniMax Code in `~/.local/share/neutrino/agent/minimax_code/` bleibt. Das ist der Pfad unter Linux; die folgende Tabelle nennt den Pfad auf jedem System.

![Der Dialog zum Deinstallieren von MiniMax Code, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_minimax_code_15_uninstall_dialog.webp)

Der Ordner von MiniMax Code jedes Kontos liegt unter folgendem Pfad, unter Linux mit etwa 430 MB. Brauchen Sie ihn nicht mehr, löschen Sie den Ordner selbst.

| System  | Ordner                                                      |
| ------- | ----------------------------------------------------------- |
| Linux   | `~/.local/share/neutrino/agent/minimax_code`                |
| macOS   | `~/Library/Application Support/Neutrino/agent/minimax_code` |
| Windows | `%LOCALAPPDATA%\Neutrino\agent\minimax_code`                |

Der Agent löscht nur Ordner, deren Name eindeutig zu Neutrino Hub gehört. Gemeinsam genutzte Ordner wie `~/.local/share`, `~/.local` und `~/.config/fish` bleiben erhalten.
