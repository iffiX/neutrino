---
title: "OpenCode mit einem Klick bereitstellen"
description: "Neutrino Hub installiert OpenCode mit einem Klick unter Windows, macOS oder Linux. Ein Schalter verbindet es mit dem AI-Gateway, und Sie programmieren auch auf dem Smartphone."
---

# OpenCode

OpenCode ist ein quelloffenes AI-Programmierwerkzeug für die Befehlszeile, herausgegeben von Anomaly. Neutrino Hub installiert es für die aktivierten Konten. Sie starten es mit `opencode` in einem Terminal auf diesem Rechner.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.1" />

OpenCode ist ein gewöhnliches Programm. Es hat kein Starten und Stoppen und läuft nur, solange Sie es ausführen. Seine Quelle ist **Externe Quelle**: Der Hub lädt es beim Herausgeber herunter, siehe [Arten von Apps](/de/deploy/app_kinds). OpenCode steht unter der MIT-Lizenz.

## Unterstützte Systeme

| System                     | Architektur          | Erste Version von Neutrino Hub |
| -------------------------- | -------------------- | ------------------------------ |
| Linux                      | amd64, arm64         | 0.6.1                          |
| Windows 10 1809 oder neuer | amd64, arm64         | 0.6.1                          |
| macOS 13 oder neuer        | Apple Silicon, Intel | 0.6.1                          |

## Mehrere Konten

OpenCode wird für das Standardkonto dieses Rechners installiert, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto es nutzen, klicken Sie auf **Konfigurieren** und haken Sie das Konto unter **Aktivierte Konten** an. Klicken Sie dann auf **OpenCode anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Haken Sie im Dialog die Karte **OpenCode** an. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_opencode_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte OpenCode rot markiert](/guide/en/deploy_opencode_02_catalog.webp "Auf OpenCode klicken")
   ![Die Karte OpenCode ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_opencode_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **OpenCode**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**. Der Tab listet jeden Schritt auf.

   ![Die Modulliste, die Zeile OpenCode rot markiert](/guide/en/deploy_opencode_04_tab.webp "Auf OpenCode klicken")
   ![Der Tab OpenCode zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_opencode_05_install.webp "Auf Installieren klicken")
   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_opencode_06_installing.webp "Wird installiert")

1. Zeigt der Tab **bereit**, ist die Installation abgeschlossen. Der Agent hat die vom Modul installierte Kopie im PATH des Standardkontos bereits nach vorn gestellt. Als gewöhnliches Programm hat OpenCode auf seinem Tab nur **Installieren**, **Deinstallieren** und **Konfigurieren**, aber kein **Starten** und **Stoppen**.

   ![Der Tab zeigt bereit, die Schaltfläche Konfigurieren rot markiert](/guide/en/deploy_opencode_07_installed.webp)

## Verwenden

Bevor Sie beginnen, brauchen Sie ein Terminal dieses Kontos auf diesem Rechner. Sie können es direkt auf dem Rechner oder über den Client öffnen, siehe [Terminal](/de/deploy/terminal).

1. Öffnen Sie ein neues Terminal. Ein Terminal, das schon vor der Installation offen war, behält seinen alten PATH und findet die Kopie des Moduls nicht.
1. Führen Sie `opencode` aus. OpenCode öffnet seine Oberfläche im Terminal. In der Mitte steht das Eingabefeld, darunter das aktuelle Modell.

   Beim ersten Start ist das ein kostenloses Modell, das OpenCode mitbringt. Sein Name wechselt, zum Beispiel Seaglass Alpha Free. Für einen eigenen Anbieter geben Sie im Eingabefeld `/connect` ein. Fügen Sie den Anbieter dann nach den Anweisungen hinzu. Die Kosten legt der gewählte Anbieter fest.

   ![Ein Terminal führt opencode aus und zeigt den Bildschirm des ersten Starts](/guide/en/deploy_opencode_12_terminal.webp)

Für SSH-Verbindungen über Neutrino gilt dasselbe, zum Beispiel für `nclient ssh` und Remote-SSH in VS Code. Eine neue SSH-Sitzung stellt die angehakten Programme an den Anfang des PATH. Wenn Sie ein Konto anhaken oder den Haken entfernen, bleiben offene SSH-Sitzungen verbunden und behalten ihren alten PATH.

Soll OpenCode das AI-Gateway des Hubs nutzen, bearbeiten Sie dieses Konto auf der Rechnerseite unter **Verfügbare Konten**. Das Formular enthält **AI-Tools nutzen das Gateway des Hubs**. Schalten Sie dort im Tab **Coding-Agent** die Zeile **OpenCode** ein. Wählen Sie bei Bedarf ein **Modell** und klicken Sie auf **Speichern**.

Die Schritte stehen unter [AI-Gateway](/de/hub/ai_gateway#dem-hub-beigetretene-rechner). Die Kontozeile auf dem Tab OpenCode zeigt dann **Nutzt das AI-Gateway des Hubs**. Ist der Schalter im Formular aus, zeigt sie **Nutzt seine eigenen Einstellungen**. Dieser Schalter liegt nicht auf dem Tab OpenCode, und eine Änderung wird ohne **OpenCode anwenden** wirksam.

Ist die Zeile eingeschaltet, trägt der Agent den Anbieter `neutrino` in die Einstellungsdatei von OpenCode ein. OpenCode zeigt ihn als **Neutrino Hub** an. Die Einstellungsdatei ist `~/.config/opencode/opencode.json`. Die Anbieter und Einstellungen, die schon darin stehen, bleiben erhalten.

Legt die Datei mit `model` kein Modell fest, schreibt der Agent `neutrino/<model>` hinein. Dabei ist `<model>` das in dieser Zeile gewählte Modell, bei **Gateway-Vorgabe** das Standardmodell des Gateways. OpenCode startet dann direkt mit dem Modell des Hubs.

Legt die Datei schon ein `model` fest, bleibt es unverändert, und OpenCode startet mit diesem Modell. Geben Sie in diesem Fall im Eingabefeld `/models` ein und wählen Sie ein Modell unter **Neutrino Hub**. Schalten Sie die Zeile aus, erhält die Datei wieder den Stand von vor dem Einschalten.

## Freigeben

Dieses Modul installiert nur das Befehlszeilenprogramm. Das Panel hat keine Webseite von OpenCode, deshalb erzeugt die [App-Freigabe](/de/share/web_share) dafür keinen Link.

## Hinweise

OpenCode in einem Terminal kann alles, was dieses Konto kann. Dazu gehört, jede Datei des Kontos zu lesen und zu schreiben.

Der Hub verwaltet die Version. Die Schritte zum Wechsel stehen unter [Version wechseln](/de/deploy/on_a_machine#version-wechseln). **Automatisches Update** auf dem Tab ist standardmäßig eingeschaltet. Erscheint beim Herausgeber eine neue Version, stellt der Hub automatisch auf die neueste Version um, siehe [Automatisches Update](/de/deploy/on_a_machine#automatisches-update).

Das vom Modul installierte OpenCode sucht nicht nach neuen Versionen und zeigt keinen Hinweis auf ein Upgrade. `opencode upgrade` und `/update` ändern die Kopie des Moduls nicht, denn sie gehört root.

Der Tab von OpenCode trägt **Nur Upgrade**, und die Versionsliste enthält nur 2.x. Nach dem Upgrade von 1.x auf 2 sind alle bisherigen Sitzungen noch da. Die Sitzungsdaten dieses Kontos funktionieren aber nicht mehr mit 1.x. Deshalb ist ein Wechsel zurück auf eine ältere Version nicht möglich.

Unter Windows durchsucht das System zuerst den System-PATH und danach den Benutzer-PATH. Liegt eine andere Kopie von OpenCode im System-PATH, führt dieses Konto deshalb die andere Kopie aus. Soll das Konto die Kopie des Moduls nutzen, deinstallieren Sie zuerst die andere Kopie. Sie können auch ihren Ordner aus dem System-PATH entfernen.

OpenCode erlaubt Kommentare in `opencode.json`. Der Agent ändert diese Datei mit cc-switch, und cc-switch kann keine Datei mit Kommentaren lesen. Enthält die Datei Kommentare, schlägt das Einschalten der Zeile **OpenCode** fehl, und die Zeile dieses Kontos zeigt den Grund. Löschen Sie die Kommentare und schalten Sie die Zeile dann aus und wieder ein.

## Einstellungen

Die folgenden Einstellungen können auf ihren Standardwerten bleiben.

| Einstellung                                                 | Ort                                           | Wirkung                                                                                                                       |
| ----------------------------------------------------------- | --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**                                       | **Konfigurieren** auf dem Tab OpenCode        | Die angehakten Konten nutzen das vom Modul installierte OpenCode                                                              |
| **OpenCode** unter **AI-Tools nutzen das Gateway des Hubs** | Das Kontoformular unter **Verfügbare Konten** | Das OpenCode dieses Kontos nutzt das [AI-Gateway](/de/hub/ai_gateway); die Kontozeile auf dem Tab OpenCode zeigt das Ergebnis |

Für jedes aktivierte Konto richtet der Agent je nach System Folgendes ein. Danach findet die Shell des Kontos zuerst die Kopie des Moduls:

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

Entfernen Sie den Haken bei diesem Konto, nimmt der Agent den Programmordner von OpenCode aus `env.sh` heraus. Unter Windows nimmt er ihn aus dem Benutzer-PATH heraus. Die Module von Codex, Claude Code und den anderen Befehlszeilenprogrammen nutzen dieselbe `env.sh` und dieselbe Zeile. Ist das Konto bei keinem dieser Module mehr angehakt, löscht der Agent die Zeile und `env.sh`. Die Startdateien des Kontos sind dann wieder im Originalzustand.

## Deinstallieren

Klicken Sie auf dem Tab **OpenCode** auf **Deinstallieren** und bestätigen Sie im Dialog. Der Dialog nennt, was bleibt: die Einstellungen jedes Kontos in `~/.config/opencode` und jedes OpenCode, das außerhalb dieses Moduls installiert wurde.

![Der Dialog zum Deinstallieren von OpenCode, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_opencode_14_uninstall_dialog.webp)

OpenCode schreibt beim Laufen außerdem drei Ordner im Benutzerordner des Kontos: `~/.local/share/opencode`, `~/.local/state/opencode` und `~/.cache/opencode`. Die Sitzungsverläufe und Protokolle liegen im ersten Ordner. Alle drei Ordner bleiben nach der Deinstallation erhalten.

Der Agent löscht nur Ordner, deren Name eindeutig zu Neutrino Hub gehört. Gemeinsam genutzte Ordner wie `~/.local/share`, `~/.local` und `~/.config/fish` bleiben erhalten.
