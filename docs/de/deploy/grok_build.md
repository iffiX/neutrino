---
title: "Grok Build mit einem Klick bereitstellen"
description: "Neutrino Hub installiert Grok Build von xAI mit einem Klick unter Windows, macOS und Linux, eine Kopie pro Konto. Es nutzt die Modelle des AI-Gateways im Hub."
---

# Grok Build

Grok Build ist das AI-Programmierwerkzeug von xAI für die Befehlszeile. Neutrino Hub installiert mit npm eine Kopie für jedes aktivierte Konto, und Sie starten es mit `grok` in einem Terminal auf diesem Rechner.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Grok Build ist ein gewöhnliches Programm. Es läuft nur, solange Sie es ausführen, und hat kein Starten und Stoppen. Seine Quelle ist **Externe Quelle**, wie [Arten von Apps](/de/deploy/app_kinds) beschreibt. Der Agent installiert zuerst das Node.js, das der Hub bereitstellt. Danach führt er npm als das jeweilige Konto aus und installiert Grok Build in den eigenen Ordner dieses Kontos. Grok Build steht unter der Lizenz Apache-2.0. Der Desktop-Editor von xAI ist ein eigenes Modul, siehe [Grok Build Desktop](/de/deploy/grok_build_desktop).

## Unterstützte Systeme

| System                     | Architektur          | Erste Version von Neutrino Hub |
| -------------------------- | -------------------- | ------------------------------ |
| Linux                      | amd64, arm64         | 0.7.0                          |
| Windows 10 1809 oder neuer | amd64, arm64         | 0.7.0                          |
| macOS 13.5 oder neuer      | Apple Silicon, Intel | 0.7.0                          |

## Mehrere Konten

Grok Build wird für das Standardkonto dieses Rechners installiert, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto es nutzen, klicken Sie auf **Konfigurieren**, haken Sie das Konto unter **Aktivierte Konten** an und klicken Sie auf **Grok Build anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt. npm installiert für jedes angehakte Konto eine eigene Kopie, unter Linux mit je etwa 511 MB Speicherplatz.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog in der Kategorie **AI-Agenten** auf die Karte **Grok Build**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_grok_build_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Grok Build rot markiert](/guide/en/deploy_grok_build_02_catalog.webp "Auf Grok Build klicken")
   ![Die Karte Grok Build ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_grok_build_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Grok Build**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**. Der Tab listet jeden Schritt auf. Der Schritt **npm für lab ausführen** installiert Grok Build für das Standardkonto lab.

   ![Die Modulliste, die Zeile Grok Build rot markiert](/guide/en/deploy_grok_build_04_tab.webp "Auf Grok Build klicken")
   ![Der Tab Grok Build zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_grok_build_05_install.webp "Auf Installieren klicken")
   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_grok_build_06_installing.webp "Wird installiert")

1. Nach der Installation zeigt der Tab **bereit**. Unter Linux amd64 dauert die ganze Installation etwa 46 Sekunden. Unter Windows 11 mit eingeschaltetem Microsoft Defender und zwei weiteren Modulen, die gleichzeitig installiert werden, dauert sie etwa 3 Minuten. Der Agent hat `grok` im PATH des Standardkontos bereits nach vorn gestellt. Der Tab hat nur **Installieren**, **Deinstallieren** und **Konfigurieren**, aber kein **Starten** und **Stoppen**.

   ![Der Tab zeigt bereit, die Schaltfläche Konfigurieren rot markiert](/guide/en/deploy_grok_build_07_installed.webp)

Schlägt der Schritt mit npm fehl, zeigt der Tab den Grund, zum Beispiel eine Adresse, die nicht erreichbar ist, oder zu wenig Arbeitsspeicher. Ist die Ursache behoben, klicken Sie erneut auf **Installieren**, um es noch einmal zu versuchen. Andere Fälle finden Sie unter [Fehlerbehebung](/de/reference/troubleshooting).

## Verwenden

Sie brauchen ein Terminal dieses Kontos auf diesem Rechner. Sie können es direkt auf dem Rechner oder über den Client öffnen, siehe [Terminal](/de/deploy/terminal).

1. Öffnen Sie ein neues Terminal. Ein Terminal, das schon vor der Installation offen war, behält seinen alten PATH und findet `grok` nicht.
1. Führen Sie `grok` aus. Grok Build öffnet seine Oberfläche im Terminal. Haben Sie den Schalter Grok Build dieses Kontos mit den folgenden Schritten eingeschaltet, steht unter dem Eingabefeld **Neutrino Hub**. Unten rechts steht **Signed in with API key**. Sie können dann eine Anfrage eingeben. Ist der Schalter aus, richten Sie es nach den Anweisungen auf dem Bildschirm ein. Die Kosten legt der gewählte Anbieter fest.

   ![Ein Terminal führt grok aus und zeigt den Bildschirm des ersten Starts](/guide/zh/deploy_grok_build_12_terminal.webp)

Für SSH-Verbindungen über Neutrino gilt dasselbe, zum Beispiel für `nclient ssh` und Remote-SSH in VS Code. Eine neue SSH-Sitzung stellt die angehakten Programme an den Anfang des PATH, und eine schon offene SSH-Sitzung behält ihren alten PATH.

Soll Grok Build das AI-Gateway des Hubs nutzen, schalten Sie die Zeile Grok Build dieses Kontos ein:

1. Klicken Sie auf der Rechnerseite unter **Verfügbare Konten** in der Zeile dieses Kontos auf **Bearbeiten**.

   ![Die Rechnerseite, die Schaltfläche Bearbeiten in der Zeile des Kontos rot markiert](/guide/en/hub_ai_gateway_19_account_edit.webp)

1. Schalten Sie unter **AI-Tools nutzen das Gateway des Hubs** im Tab **Coding-Agent** den Schalter der Zeile **Grok Build** ein. Ist der Schalter eingeschaltet, zeigt die Zeile das Feld **Modell**, in dem Sie ein anderes Modell des Gateways wählen können.

   ![Der Tab Coding-Agent im Kontoformular, der Schalter der Zeile Grok Build rot markiert](/guide/en/deploy_grok_build_13_gateway_row.webp)

1. Klicken Sie auf **Speichern**. Zeigt die Zeile des Kontos auf dem Tab Grok Build **Nutzt das AI-Gateway des Hubs**, ist die Einstellung wirksam.

   ![Der Tab Grok Build, die Zeile des Kontos zeigt Nutzt das AI-Gateway des Hubs](/guide/en/deploy_grok_build_14_gateway_on.webp)

Ist der Schalter eingeschaltet, führt der Agent cc-switch aus, ändert `~/.grok/config.toml` und macht den Hub zum aktuellen Anbieter von Grok Build in diesem Konto. Schalten Sie den Schalter aus, kehrt Grok Build zu seinem früheren Anbieter zurück, und die Datei erhält wieder ihren vorigen Inhalt. Der Tab zeigt dann **Nutzt seine eigenen Einstellungen**. Eine Änderung des Schalters wird ohne **Grok Build anwenden** wirksam. Solange das Gateway kein Modell bereitstellt, bleibt der Schalter aus.

## Freigeben

Dieses Modul installiert nur das Befehlszeilenprogramm, und das Panel hat keine Webseite von Grok Build. Deshalb erzeugt die [App-Freigabe](/de/share/web_share) dafür keinen Link.

## Hinweise

Grok Build in einem Terminal kann alles, was dieses Konto kann. Dazu gehört, jede Datei des Kontos zu lesen und zu schreiben.

Der Hub verwaltet die Version, wie [Version wechseln](/de/deploy/on_a_machine#version-wechseln) beschreibt. In der Kopie des Moduls ist das eigene automatische Update von Grok Build abgeschaltet. **Automatisches Update** auf dem Tab ist standardmäßig eingeschaltet: Der Hub liest einmal am Tag die Versionen auf npm und stellt auf die neueste um. Die Versionsliste enthält die Versionen, die xAI veröffentlicht, ohne seine Alpha-Builds. Wählen Sie unter **Andere Version installieren…** eine Version, schaltet sich **Automatisches Update** ab.

Die Einstellungen und Sitzungen von Grok Build liegen in `~/.grok` dieses Kontos. Ein `grok`, das Sie selbst installieren, liest denselben Ordner. Beide Kopien teilen sich deshalb diese Einstellungen und Sitzungen.

Grok Build erreicht das AI-Gateway des Hubs über den Agenten auf diesem Rechner. Ist der Agent gestoppt oder vom Hub getrennt, sind die Modelle des Gateways nicht erreichbar.

Unter Windows durchsucht das System zuerst den System-PATH und danach den Benutzer-PATH. Liegt eine andere Kopie von Grok Build im System-PATH, führt dieses Konto deshalb die andere Kopie aus. Soll dieses Konto die Kopie des Moduls nutzen, deinstallieren Sie die andere Kopie oder entfernen Sie ihren Ordner aus dem System-PATH.

## Einstellungen

Die folgenden Einstellungen können auf ihren Standardwerten bleiben.

| Einstellung                           | Ort                                                       | Wirkung                                                                                                                           |
| ------------------------------------- | --------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**                 | **Konfigurieren** auf dem Tab Grok Build                  | Jedes angehakte Konto erhält seine eigene Kopie von Grok Build                                                                    |
| **Automatisches Update**              | Die Versionszeile auf dem Tab Grok Build                  | Solange es eingeschaltet ist, stellt der Hub Grok Build auf die neueste Version um                                                |
| **Grok Build** unter **Coding-Agent** | **AI-Tools nutzen das Gateway des Hubs** im Kontoformular | Das Grok Build dieses Kontos nutzt das [AI-Gateway](/de/hub/ai_gateway); die Kontozeile auf dem Tab Grok Build zeigt das Ergebnis |

Ist ein Konto aktiviert, richtet der Agent je nach System Folgendes ein, damit die Shell des Kontos zuerst `grok` findet:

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

Entfernen Sie den Haken bei diesem Konto, nimmt der Agent den Programmordner von Grok Build aus `env.sh` heraus; unter Windows entfernt er ihn aus dem Benutzer-PATH. [Claude Code](/de/deploy/claude_code) und die anderen Module für Befehlszeilenprogramme nutzen dieselbe `env.sh` und dieselbe Zeile. Ist das Konto bei keinem dieser Module mehr angehakt, löscht der Agent die Zeile und `env.sh`, und die Startdateien des Kontos sind wieder im Originalzustand.

## Deinstallieren

Klicken Sie auf dem Tab **Grok Build** auf **Deinstallieren** und bestätigen Sie im Dialog. Der Dialog nennt, was bleibt: die Einstellungen und Sitzungen jedes Kontos in `~/.grok` und seine Kopie von Grok Build in `~/.local/share/neutrino/agent/grok_build/`. Das ist der Pfad unter Linux; die folgende Tabelle nennt den Pfad auf jedem System.

![Der Dialog zum Deinstallieren von Grok Build, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_grok_build_15_uninstall_dialog.webp)

Der Ordner von Grok Build jedes Kontos liegt unter folgendem Pfad, unter Linux mit etwa 511 MB. Brauchen Sie ihn nicht mehr, löschen Sie den Ordner selbst.

| System  | Ordner                                                    |
| ------- | --------------------------------------------------------- |
| Linux   | `~/.local/share/neutrino/agent/grok_build`                |
| macOS   | `~/Library/Application Support/Neutrino/agent/grok_build` |
| Windows | `%LOCALAPPDATA%\Neutrino\agent\grok_build`                |

Der Agent löscht nur Ordner, deren Name eindeutig zu Neutrino Hub gehört. Gemeinsam genutzte Ordner wie `~/.local/share`, `~/.local` und `~/.config/fish` bleiben erhalten.
