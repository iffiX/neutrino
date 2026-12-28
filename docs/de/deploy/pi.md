---
title: "pi mit einem Klick bereitstellen"
description: "Neutrino Hub installiert pi mit einem Klick unter Windows, macOS oder Linux. Eine Kopie pro Rechner dient jedem Konto und nutzt die Modelle des AI-Gateways im Hub."
---

# pi

pi ist ein schlankes, quelloffenes AI-Programmierwerkzeug für die Befehlszeile, herausgegeben von Earendil. Neutrino Hub installiert eine Kopie von pi auf diesem Rechner, und jedes aktivierte Konto kann sie nutzen. Sie öffnen es mit `pi` in einem Terminal.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

pi ist ein gewöhnliches Programm. Es hat kein Starten und Stoppen und läuft nur, solange Sie es ausführen. Seine Quelle ist **Externe Quelle**, siehe [Arten von Apps](/de/deploy/app_kinds).

Der Hub lädt das Archiv von der Release-Seite von pi auf GitHub herunter. Das Programm im Archiv bringt seine Laufzeitumgebung mit und braucht kein Node.js. pi steht unter der MIT-Lizenz.

## Unterstützte Systeme

| System                     | Architektur          | Erste Version von Neutrino Hub |
| -------------------------- | -------------------- | ------------------------------ |
| Linux                      | amd64, arm64         | 0.7.0                          |
| Windows 10 1809 oder neuer | amd64, arm64         | 0.7.0                          |
| macOS 13 oder neuer        | Apple Silicon, Intel | 0.7.0                          |

## Mehrere Konten

pi wird für das Standardkonto dieses Rechners installiert, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto es nutzen, klicken Sie auf **Konfigurieren** und haken Sie das Konto unter **Aktivierte Konten** an. Klicken Sie dann auf **pi anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt.

Alle angehakten Konten teilen sich dieselbe Kopie von pi. Ein weiteres Konto belegt keinen zusätzlichen Speicherplatz.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Haken Sie im Dialog die Karte **pi** an. Sie steht in der Kategorie **AI-Agenten**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_pi_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte pi rot markiert](/guide/en/deploy_pi_02_catalog.webp "Auf pi klicken")
   ![Die Karte pi ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_pi_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **pi**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**. Der Tab listet jeden Schritt auf.

   ![Die Modulliste, die Zeile pi rot markiert](/guide/en/deploy_pi_04_tab.webp "Auf pi klicken")
   ![Der Tab pi zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_pi_05_install.webp "Auf Installieren klicken")
   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_pi_06_installing.webp "Wird installiert")

1. Zeigt der Tab **bereit**, ist die Installation abgeschlossen. Das Archiv für Linux amd64 ist etwa 56 MiB groß und belegt entpackt etwa 126 MB. Der Agent hat `pi` im PATH des Standardkontos bereits nach vorn gestellt. Der Tab hat nur **Installieren**, **Deinstallieren** und **Konfigurieren**, aber kein **Starten** und **Stoppen**.

   ![Der Tab zeigt bereit, die Schaltfläche Konfigurieren rot markiert](/guide/en/deploy_pi_07_installed.webp)

Schlägt der Download fehl, zeigt der Tab den Grund. Das Archiv von pi gibt es nur auf GitHub und ohne Spiegel, deshalb muss der Hub GitHub erreichen. Ist das Problem behoben, klicken Sie erneut auf **Installieren**, um es noch einmal zu versuchen. Andere Fälle stehen unter [Fehlerbehebung](/de/reference/troubleshooting).

## Verwenden

Bevor Sie beginnen, brauchen Sie ein Terminal dieses Kontos auf diesem Rechner. Sie können es direkt auf dem Rechner oder über den Client öffnen, siehe [Terminal](/de/deploy/terminal).

1. Öffnen Sie ein neues Terminal. Ein Terminal, das schon vor der Installation offen war, behält seinen alten PATH und findet `pi` nicht.
1. Führen Sie `pi` aus. pi öffnet seine Oberfläche im Terminal und zeigt unten rechts das aktuelle Modell.

   Ist der Schalter für pi in diesem Konto eingeschaltet, startet pi mit einem Modell des Gateways im Hub, zum Beispiel `deepseek-flash`. Die folgenden Schritte beschreiben den Schalter. Ist der Schalter aus, fügen Sie in pi einen Anbieter und dessen Schlüssel hinzu. Die Kosten legt der gewählte Anbieter fest.

   ![Ein Terminal führt pi aus und zeigt den Bildschirm des ersten Starts](/guide/zh/deploy_pi_12_terminal.webp)

Für SSH-Verbindungen über Neutrino gilt dasselbe, zum Beispiel für `nclient ssh` und Remote-SSH in VS Code. Eine neue SSH-Sitzung stellt die angehakten Programme an den Anfang des PATH. Offene SSH-Sitzungen behalten ihren alten PATH.

Soll pi das AI-Gateway des Hubs nutzen, schalten Sie die Zeile pi dieses Kontos ein:

1. Klicken Sie auf der Rechnerseite unter **Verfügbare Konten** in der Zeile dieses Kontos auf **Bearbeiten**.

   ![Die Rechnerseite, die Schaltfläche Bearbeiten in der Kontozeile rot markiert](/guide/en/hub_ai_gateway_19_account_edit.webp)

1. Schalten Sie unter **AI-Tools nutzen das Gateway des Hubs** im Tab **Coding-Agent** den Schalter der Zeile **pi** ein. Ist der Schalter an, zeigt die Zeile das Feld **Modell**. Dort können Sie ein anderes Modell wählen, das das Gateway bereitstellt.

   ![Der Tab Coding-Agent im Kontoformular, der Schalter der Zeile pi rot markiert](/guide/en/deploy_pi_13_gateway_row.webp)

1. Klicken Sie auf **Speichern**. Zeigt die Kontozeile auf dem Tab pi **Nutzt das AI-Gateway des Hubs**, ist die Einstellung wirksam.

   ![Der Tab pi, die Kontozeile zeigt Nutzt das AI-Gateway des Hubs](/guide/en/deploy_pi_14_gateway_on.webp)

Ist der Schalter eingeschaltet, führt der Agent cc-switch aus. Er trägt den Anbieter `neutrino` des Hubs in die Modelldatei von pi ein. Die Modelldatei ist `~/.pi/agent/models.json`. Die Anbieter, die schon darin stehen, bleiben erhalten. pi startet dann direkt mit dem Modell des Gateways im Hub.

Schalten Sie den Schalter aus, erhält die Datei wieder den Stand von vor dem Einschalten. Der Tab zeigt dann **Nutzt seine eigenen Einstellungen**. Eine Änderung des Schalters wird ohne **pi anwenden** wirksam. Stellt das Gateway kein Modell bereit, bleibt der Schalter aus.

## Freigeben

Dieses Modul installiert nur das Befehlszeilenprogramm. Das Panel hat keine Webseite von pi, deshalb erzeugt die [App-Freigabe](/de/share/web_share) dafür keinen Link.

## Hinweise

pi in einem Terminal kann alles, was dieses Konto kann. Dazu gehört, jede Datei des Kontos zu lesen und zu schreiben.

Der Hub verwaltet die Version. Die Schritte zum Wechsel stehen unter [Version wechseln](/de/deploy/on_a_machine#version-wechseln). Die Kopie des Moduls sucht beim Start nicht nach neuen Versionen. pi ersetzt nur Kopien, die es selbst installiert hat.

**Automatisches Update** auf dem Tab ist standardmäßig eingeschaltet. Der Hub liest täglich die Versionen von pi auf GitHub und stellt auf die neueste um. Wählen Sie unter **Andere Version installieren…** eine Version, schaltet sich **Automatisches Update** aus.

Führt ein aktiviertes Konto `pi` aus, findet es immer zuerst das vom Modul installierte pi. Ein pi, das Sie selbst installiert haben, bleibt erhalten und steht im PATH weiter hinten. Die Einstellungen von pi liegen in `~/.pi/agent` dieses Kontos, und beide Kopien lesen denselben Ordner.

pi erreicht das AI-Gateway des Hubs über den Agenten auf diesem Rechner. Läuft der Agent nicht oder ist er vom Hub getrennt, kann pi die Modelle des Gateways nicht nutzen.

Unter Windows durchsucht das System zuerst den System-PATH und danach den Benutzer-PATH. Liegt eine andere Kopie von pi im System-PATH, führt dieses Konto deshalb die andere Kopie aus. Soll das Konto die Kopie des Moduls nutzen, deinstallieren Sie zuerst die andere Kopie. Sie können auch ihren Ordner aus dem System-PATH entfernen.

## Einstellungen

Die folgenden Einstellungen können auf ihren Standardwerten bleiben.

| Einstellung                   | Ort                                                       | Wirkung                                                                                                           |
| ----------------------------- | --------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**         | **Konfigurieren** auf dem Tab pi                          | Die angehakten Konten nutzen das vom Modul installierte pi                                                        |
| **Automatisches Update**      | Die Versionszeile auf dem Tab pi                          | Ist es eingeschaltet, stellt der Hub automatisch auf die neueste Version um                                       |
| **pi** unter **Coding-Agent** | **AI-Tools nutzen das Gateway des Hubs** im Kontoformular | Das pi dieses Kontos nutzt das [AI-Gateway](/de/hub/ai_gateway); die Kontozeile auf dem Tab pi zeigt das Ergebnis |

Ist ein Konto aktiviert, richtet der Agent je nach System Folgendes ein, damit die Shell des Kontos zuerst `pi` findet:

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

Entfernen Sie den Haken bei diesem Konto, nimmt der Agent den Programmordner von pi aus `env.sh` heraus. Unter Windows nimmt er ihn aus dem Benutzer-PATH heraus. [Claude Code](/de/deploy/claude_code) und die Module der anderen Befehlszeilenprogramme nutzen dieselbe `env.sh` und dieselbe Zeile. Ist das Konto bei keinem dieser Module mehr angehakt, löscht der Agent die Zeile und `env.sh`. Die Startdateien des Kontos sind dann wieder im Originalzustand.

## Deinstallieren

Klicken Sie auf dem Tab **pi** auf **Deinstallieren** und bestätigen Sie im Dialog. Der Dialog nennt, was bleibt: die Einstellungen jedes Kontos in `~/.pi` und jedes pi, das außerhalb dieses Moduls installiert wurde.

![Der Dialog zum Deinstallieren von pi, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_pi_15_uninstall_dialog.webp)

Die Deinstallation löscht die vom Modul installierte Kopie von pi. Der Agent löscht nur Ordner, deren Name eindeutig zu Neutrino Hub gehört. Gemeinsam genutzte Ordner wie `~/.local/share`, `~/.local` und `~/.config/fish` bleiben erhalten.
