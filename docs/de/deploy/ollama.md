---
title: "Ollama mit einem Klick bereitstellen"
description: "Neutrino Hub stellt Ollama mit einem Klick unter Windows, macOS und Linux bereit. OpenCode, Claude Code und andere Tools auf jedem Computer nutzen seine lokalen Modelle."
---

# Ollama

Ollama ist ein Server, der große Sprachmodelle auf Ihrem eigenen Computer ausführt. Sie installieren Ollama im Panel auf einem Rechner und laden dort Modelle herunter. Diese nutzen Sie über den Client oder das AI-Gateway.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.1" />

Auf jedem Rechner läuft nur ein Ollama. Alle Konten teilen es und seine Modelle, deshalb wählen Sie kein Konto. Seine Quelle ist **Externe Quelle**: Der Hub lädt es beim Herausgeber herunter, wie [Arten von Apps](/de/deploy/app_kinds) beschreibt. Ollama steht unter der MIT-Lizenz.

## Unterstützte Systeme

| System                     | Architektur          | Erste Version von Neutrino Hub |
| -------------------------- | -------------------- | ------------------------------ |
| Linux                      | amd64, arm64         | 0.6.1                          |
| Windows 10 1809 oder neuer | amd64                | 0.6.1                          |
| macOS 14 oder neuer        | Apple Silicon, Intel | 0.6.1                          |

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Haken Sie im Dialog die Karte **Ollama** an. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_ollama_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Ollama rot markiert](/guide/en/deploy_ollama_02_catalog.webp "Auf Ollama klicken")
   ![Die Karte Ollama ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_ollama_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Ollama**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile Ollama rot markiert](/guide/en/deploy_ollama_04_tab.webp "Auf Ollama klicken")
   ![Der Tab Ollama zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_ollama_05_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf: Der Hub lädt zuerst das Archiv herunter und sendet es dann an den Agenten. Zeigt der Tab **installiert**, klicken Sie auf **Starten**. Der Tab zeigt zuerst **wird gestartet**. Zeigt er **läuft**, ist die Installation abgeschlossen.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_ollama_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_ollama_07_installed.webp "Auf Starten klicken")

Haben Sie Ollama auf diesem Rechner bereits selbst installiert, verfährt das Panel je nach System so:

| System         | Ihr selbst installiertes Ollama                                               | Was das Panel tut                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| -------------- | ----------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Linux          | Der Dienst `ollama.service` aus dem Installationsskript oder Paket von Ollama | Der Tab zeigt **installiert**. Beim ersten Klick auf **Starten** beginnt der Agent, diesen Dienst zu verwalten. Bei **Deinstallieren** kehrt der Dienst in den Zustand vor dem ersten Klick auf **Starten** zurück, und Ihre Dateien bleiben erhalten                                                                                                                                                                                                                                           |
| Windows, macOS | Die offizielle App von Ollama, die bei Ihrer Anmeldung am System startet      | Nach der Installation dieses Moduls stoppt Neutrino Hub diese App und schaltet ihren automatischen Start ab. Unter macOS öffnet sie sich bei Ihrer Anmeldung auch nicht mehr von selbst. Solange das Modul installiert ist, schließt der Agent die App innerhalb weniger Sekunden, wenn Sie sie von Hand öffnen. Nach der Deinstallation des Moduls ist ihr automatischer Start wieder eingeschaltet. War die App bei der Installation offen, öffnet der Hub sie nach der Deinstallation wieder |

Unter Linux aktualisieren Sie ein selbst installiertes Ollama selbst; das Panel verwaltet nur seine Modelle. Schlägt die Installation fehl, lesen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.

## Verwenden

### Ein Modell herunterladen

Ollama lädt Modelle aus seiner eigenen Modellbibliothek herunter, zum Beispiel `qwen2.5:7b`, und aus GGUF-Repositorys bei Hugging Face und ModelScope herunter. In Festlandchina laden Sie Modelle unter ihrem Namen bei ModelScope herunter. Das Ollama auf diesem Rechner lädt das Modell herunter, deshalb muss dieser Rechner die Quelle des Modells erreichen.

1. Klicken Sie auf dem Tab **Ollama** auf **Konfigurieren**. Darunter erscheinen die Bereiche **Einstellungen** und **Modelle**.

   Ganz oben im Bereich **Modelle** steht die Belegung von **Arbeitsspeicher des Systems**. Hat der Rechner GPUs, hat jede GPU eine eigene Zeile. Gibt es noch kein Modell, zeigt die Liste **Noch keine Modelle.**

   ![Der Tab zeigt läuft, die Schaltfläche Konfigurieren rot markiert](/guide/en/deploy_ollama_17_started.webp "Auf Konfigurieren klicken")
   ![Der Bereich Modelle, das Eingabefeld rot markiert](/guide/en/deploy_ollama_08_models_empty.webp "Der Bereich Modelle")

1. Geben Sie den Modellnamen in das Eingabefeld ein und klicken Sie auf **Herunterladen**. Der folgende Name ist ein kleines Modell bei ModelScope; ein Name von Hugging Face beginnt mit `hf.co/`:

   ```text
   modelscope.cn/unsloth/SmolLM2-135M-Instruct-GGUF:Q4_K_M
   ```

   ![Im Eingabefeld steht der Modellname von ModelScope, die Schaltfläche Herunterladen rot markiert](/guide/en/deploy_ollama_09_pull.webp)

1. Das Modell erscheint in der Liste mit Fortschrittsbalken, heruntergeladener Größe, Gesamtgröße und Geschwindigkeit. Der Hub führt den Download aus, er läuft also weiter, wenn Sie die Seite schließen. Danach angeforderte Modelle zeigen **in Warteschlange** und werden der Reihe nach heruntergeladen.

   ![Ein Modell beim Herunterladen mit Fortschrittsbalken und Geschwindigkeit](/guide/en/deploy_ollama_10_pulling.webp)

1. Nach dem Download zeigt die Zeile **Parameter**, **Quantisierung**, **Größe** und **Geändert**. Hat der Name eine Quelle davor, steht die Quelle in der oberen Zeile und der eigentliche Modellname in der unteren. Oben rechts stehen die Anzahl der Modelle und ihre Gesamtgröße.

   ![Zwei fertig heruntergeladene Modelle, die Schaltfläche Laden rot markiert](/guide/en/deploy_ollama_11_pulled.webp)

**Abbrechen** stoppt den Download. Der heruntergeladene Teil bleibt erhalten, und ein späterer Download desselben Namens macht dort weiter. Schlägt ein Download fehl, zeigt die Zeile den Grund, bis Sie auf **Abbrechen** klicken.

Klicken Sie bei einem Modell auf **Laden**, damit Ollama es in den Speicher lädt. Dort bleibt es, bis Sie auf **Entladen** klicken. Startet Ollama neu, lädt der Hub dieses Modell automatisch wieder.

Modelle im Speicher stehen ganz oben in der Liste. Jedes zeigt seinen Speicherbedarf und seinen Anteil auf CPU und GPU, zum Beispiel **100 % CPU**. Die Zeile darunter nennt die tatsächlich genutzte Kontextlänge, zum Beispiel **Kontext 8192**. Unterstützt das Modell selbst nur eine kürzere Länge als eingestellt, steht hier die Länge des Modells.

Nutzt ein Programm über die API oder das AI-Gateway ein Modell, das nicht im Speicher ist, lädt Ollama es ebenfalls. Ist dieses Modell länger untätig als unter **Entladen nach Leerlauf** eingestellt, entlädt Ollama es. Um ein Modell von diesem Rechner zu löschen, klicken Sie auf **Entfernen** und bestätigen Sie im Dialog.

![Ein Modell im Speicher, unter der Zelle Speicher die Kontextlänge, die Schaltfläche Entladen rot markiert](/guide/en/deploy_ollama_12_loaded.webp "Auf Entladen klicken")
![Der Dialog zum Entfernen eines Modells, die Schaltfläche Entfernen rot markiert](/guide/en/deploy_ollama_13_remove_dialog.webp "Auf Entfernen klicken")

### Über den Client verbinden

Lassen Sie Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt. Er braucht außerdem die Berechtigung **Ports**, die Sie im Panel auf der Seite **Clients** setzen, siehe [Clients](/de/hub/clients).

1. Öffnen Sie den Client, wechseln Sie auf die Seite **Apps** und suchen Sie die Zeile **Ollama**. Darunter stehen die lokale Adresse `127.0.0.1` und eine Portnummer. Klicken Sie auf **Verwenden**.

   ![Die Seite Apps im Client, die Schaltfläche Verwenden in der Zeile Ollama rot markiert](/guide/en/deploy_ollama_40_client_use.webp)

1. Aus **Verwenden** wird **Beenden**. Programme auf diesem Computer erreichen jetzt die API von Ollama. Ollama hat keine Webseite, deshalb hat die Zeile kein **Öffnen**.

   ![Die Zeile Ollama zeigt die Schaltfläche Beenden](/guide/en/deploy_ollama_41_client_in_use.webp)

Um die Modelle aufzulisten, führen Sie den folgenden Befehl aus. Ersetzen Sie `<local-port>` durch den Port in der Zeile **Ollama**:

```bash
curl http://127.0.0.1:<local-port>/api/tags
```

Auch andere Tools, die die API von Ollama nutzen, verwenden die Adresse `http://127.0.0.1:<local-port>`. Mit **Konfigurieren** in dieser Zeile des Clients ändern Sie den lokalen Port. Während der Nutzung ist die Schaltfläche grau; klicken Sie zuerst auf **Beenden**.

### Über das AI-Gateway nutzen

Ist dieser Rechner online und läuft Ollama mit mindestens einem Modell, nimmt der Hub die Modelle in das [AI-Gateway](/de/hub/ai_gateway) auf. Sie behalten ihre Namen aus Ollama. Jedes Tool, das das Gateway nutzt, kann diese Modelle wählen. Der Hub trägt die [Kontextlänge](/de/hub/ai_gateway#kontextlange) jedes Modells in diese Tools ein.

Auf der Seite **AI** des Panels erscheint in der Liste **Anbieter** die Zeile **aus Ollama auf my-computer**. Dabei ist my-computer der Name dieses Rechners. **Verwalten** in dieser Zeile öffnet den Tab Ollama dieses Rechners mit seinem Bereich **Modelle**. Embedding-Modelle, die nur Vektoren erzeugen und keine Unterhaltung führen, kommen nicht ins Gateway.

![Die Liste Anbieter auf der Seite AI, die Zeile aus Ollama auf my-computer rot markiert](/guide/en/hub_ai_gateway_30_ollama_row.webp)

## Freigeben

Ollama hat keine Webseite, deshalb erzeugt die [App-Freigabe](/de/share/web_share) dafür keinen Link. Soll eine andere Person diese Modelle nutzen, lassen Sie ihren Computer dem Hub beitreten. Schalten Sie dann auf der Seite **Clients** seine Berechtigung **Ports** ein.

## Hinweise

Die API von Ollama hat keine Anmeldung. Jedes Programm, das sie erreicht, kann Modelle nutzen, herunterladen und löschen. Dazu gehören:

- Die Programme aller Konten auf diesem Rechner, über `127.0.0.1:11434`.
- Alle Programme auf einem Computer, auf dem **Verwenden** geklickt wurde. Sie erreichen den lokalen Port dieses Computers.

Ollama lauscht nur auf `127.0.0.1`. Andere Computer im LAN verbinden sich über den Client.

Die Cloud-Modelle von Ollama sind abgeschaltet. Dieser Rechner führt nur heruntergeladene Modelle aus. Ein Modell ist oft einige GB groß; prüfen Sie vor dem Download den freien Speicherplatz.

## Einstellungen

Außer dem Herunterladen von Modellen können die folgenden Einstellungen auf ihren Standardwerten bleiben.

| Einstellung                                  | Ort                                                 | Wirkung                                                                                                                                                                                                                                                                                                                 |
| -------------------------------------------- | --------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Entladen nach Leerlauf**                   | Bereich **Einstellungen** unter **Konfigurieren**   | Wie lange ein von einem Programm geladenes Modell ohne Anfragen im Speicher bleibt. Zur Wahl stehen **5 Minuten**, **30 Minuten**, **1 Stunde**, **4 Stunden** oder **Nie**; Standard ist 30 Minuten. Mit **Laden** geladene Modelle bleiben immer im Speicher                                                          |
| **Kontextlänge (Tokens)**                    | Bereich **Einstellungen** unter **Konfigurieren**   | Die höchste Zahl an Tokens, die ein Modell auf einmal verarbeitet, einschließlich Prompt, Unterhaltung und Antwort. Standard ist 65 536, erlaubt sind 4096 bis 262 144. AI-Tools senden bei jeder Anfrage lange Prompts. Ist die Länge zu klein, schlagen Anfragen fehl oder Ollama schneidet einen Teil des Prompts ab |
| **GPUs**                                     | Bereich **Einstellungen** unter **Konfigurieren**   | Die GPUs, die Ollama nutzt, standardmäßig alle. Erscheint nur, wenn der Rechner GPUs hat, unter macOS nie                                                                                                                                                                                                               |
| **Modelle**                                  | Bereich **Modelle** unter **Konfigurieren**         | Modelle herunterladen, laden, entladen und entfernen                                                                                                                                                                                                                                                                    |
| **Update**, **Andere Version installieren…** | Unter dem Zustand auf dem Tab                       | Die Version von Ollama wechseln                                                                                                                                                                                                                                                                                         |
| **Konfigurieren**                            | Die Zeile Ollama auf der Seite **Apps** des Clients | Den lokalen Port auf diesem Computer ändern                                                                                                                                                                                                                                                                             |

Klicken Sie nach einer Änderung im Bereich **Einstellungen** auf **Einstellungen anwenden**. Ollama startet neu, und alle Modelle werden aus dem Speicher entfernt. Mit **Laden** geladene Modelle kommen automatisch in den Speicher zurück.

Je größer die Kontextlänge, desto mehr Speicher belegt das Modell. Was nicht in die GPU passt, kommt in den Arbeitsspeicher des Systems. Die Zelle **Speicher** im Bereich **Modelle** zeigt die Anteile. Passt es auch dort nicht hinein, lässt sich das Modell nicht laden, und Anfragen daran schlagen fehl. Verkleinern Sie dann die Kontextlänge.

![Der Bereich Einstellungen, das Feld Kontextlänge (Tokens) rot markiert](/guide/en/deploy_ollama_14_settings.webp "Der Bereich Einstellungen")
![Die Schaltfläche Einstellungen anwenden rot markiert, darüber der Hinweis auf den Neustart](/guide/en/deploy_ollama_15_settings_apply.webp "Auf Einstellungen anwenden klicken")

Startet der Agent Ollama, lauscht es fest auf `127.0.0.1:11434`, und die Modelle liegen in diesen Ordnern:

| System  | Modellordner                                                            | Konto, unter dem Ollama läuft |
| ------- | ----------------------------------------------------------------------- | ----------------------------- |
| Linux   | `/var/lib/neutrino/agent/ollama_data/models/`                           | `neutrino_ollama`             |
| macOS   | `/Library/Application Support/Neutrino/agent/state/ollama_data/models/` | `neutrino_ollama`             |
| Windows | `%ProgramData%\Neutrino\agent\state\ollama_data\models\`                | SYSTEM                        |

## Deinstallieren

Klicken Sie auf dem Tab **Ollama** auf **Deinstallieren**. Der Dialog sagt, dass alle heruntergeladenen Modelle im Datenordner von Ollama bleiben. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab Ollama, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_ollama_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_ollama_51_uninstall_dialog.webp "Bestätigen")

Nach einer erneuten Installation sind die bisherigen Modelle wieder nutzbar. Unter Linux und macOS bleibt auch das Konto `neutrino_ollama` erhalten.
