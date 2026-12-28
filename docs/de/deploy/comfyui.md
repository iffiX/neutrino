---
title: "ComfyUI mit einem Klick bereitstellen"
description: "Neutrino Hub stellt ComfyUI mit einem Klick unter Linux, Windows und auf Macs mit Apple Silicon bereit. Es erzeugt Bilder und Videos, und Claude Code kann es steuern."
---

# ComfyUI

ComfyUI ist ein Programm, das Bilder und Videos aus Knoten-Workflows erzeugt. Sie verbinden Knoten wie Modell, Prompt und Sampler zu einem Graphen. ComfyUI berechnet daraus das Ergebnis Schritt für Schritt. Neutrino Hub installiert ComfyUI auf einem Rechner, und Sie nutzen es über den Client im Browser.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.3" />

Auf jedem Rechner läuft nur ein ComfyUI, unter seinem eigenen Dienstkonto. Nur das Standardkonto dieses Rechners kann seine Modelle und Ausgaben lesen und schreiben. Nur die AI-Tools dieses Kontos können es steuern. Sie wählen kein Konto und können keine weiteren Konten aktivieren.

Auf Macs mit Intel-Prozessor lässt es sich nicht installieren; die Karte im Dialog Modul hinzufügen ist dort grau. Seine Quelle ist **Externe Quelle** und seine Art **Systemdienst**, wie [Arten von Apps](/de/deploy/app_kinds) beschreibt. ComfyUI steht unter der Lizenz GPL-3.0.

## Unterstützte Systeme

| System              | Architektur   | Erste Version von Neutrino Hub |
| ------------------- | ------------- | ------------------------------ |
| Linux               | amd64, arm64  | 0.6.3                          |
| Windows             | amd64         | 0.6.3                          |
| macOS 14 oder neuer | Apple Silicon | 0.6.3                          |

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **ComfyUI**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_comfyui_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte ComfyUI rot markiert](/guide/en/deploy_comfyui_02_catalog.webp "Auf ComfyUI klicken")
   ![Die Karte ComfyUI ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_comfyui_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **ComfyUI**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile ComfyUI rot markiert](/guide/en/deploy_comfyui_04_tab.webp "Auf ComfyUI klicken")
   ![Der Tab ComfyUI zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_comfyui_05_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf: Python, uv, ComfyUI und comfy-mcp installieren, das Ergebnis prüfen, das Konto neutrino_comfyui einrichten und zuletzt die Python-Pakete von ComfyUI installieren. Der letzte Schritt lädt PyTorch herunter, je nach Hardware etwa 1 GB bis 7,5 GB. Die Größen stehen unter [Einstellungen](#einstellungen). Mit CPU unter Linux dauert die ganze Installation ein bis zwei Minuten. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_comfyui_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_comfyui_07_installed.webp "Auf Starten klicken")

1. Der Tab zeigt zuerst **wird gestartet**. Der erste Start dauert länger als spätere: unter Linux weniger als eine Minute, unter Windows etwa zwei Minuten. Zeigt der Tab **läuft**, ist die Installation abgeschlossen.

   ![Der Tab zeigt läuft](/guide/en/deploy_comfyui_17_running.webp)

Bei der Installation stellt der Hub **Läuft auf** nach den Grafikkarten des Rechners ein. Eine Karte von NVIDIA ergibt NVIDIA, unter Linux eine Karte von AMD AMD, eine Karte Intel Arc Intel Arc, jeder andere Rechner CPU. Auf dem Mac gibt es diese Option nicht; ComfyUI nutzt dort das für Apple Silicon gebaute PyTorch. Schlägt die Installation fehl, lesen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.

## Verwenden

### Über den Client öffnen

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

Öffnen Sie den Client, wechseln Sie auf die Seite **Apps** und suchen Sie die Zeile **ComfyUI**. Klicken Sie auf **Verwenden**. Die Schaltflächen lauten dann **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

![Die Seite Apps im Client, die Schaltfläche Verwenden in der Zeile ComfyUI rot markiert](/guide/en/deploy_comfyui_40_client_use.webp "Auf Verwenden klicken")
![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_comfyui_41_client_open.webp "Auf Öffnen klicken")

Der Browser öffnet die Seite von ComfyUI. Ein Passwort brauchen Sie nicht.

![ComfyUI im Browser](/guide/en/deploy_comfyui_16_visitor.webp)

Ein frisch installiertes ComfyUI enthält keine Modelle. Die Modellknoten eines Workflows lesen Modelle aus dem **Modellordner**, dessen Pfad das Panel unter **Einstellungen** zeigt. Legen Sie heruntergeladene Modelldateien in seine Unterordner, zum Beispiel vollständige Modelle in `checkpoints`.

Kopieren Sie die Dateien hinein, verschieben Sie sie nicht. Aus Ihrem Benutzerordner verschobene Dateien behalten ihre alten Rechte, und ComfyUI kann sie nicht lesen. Haben Sie Dateien bereits verschoben, klicken Sie im Panel auf dem Tab **ComfyUI** auf **Stoppen** und dann auf **Starten**. Der Agent setzt die Rechte dieser Dateien dann neu.

Das Standardkonto kann den **Modellordner** sowie die Ordner `input` und `output` im selben Datenordner lesen und schreiben. Die Bilder und Videos, die ComfyUI erzeugt, liegen in `output`.

### Custom Nodes installieren

Custom Nodes sind Knoten, die andere geschrieben haben; ComfyUI führt ihren Code aus. Sie installieren sie auf der Seite von ComfyUI mit ComfyUI-Manager. Das Standardkonto kann keine Dateien direkt in den Ordner `custom_nodes` legen.

Nach jedem Start von ComfyUI liest ComfyUI-Manager die Liste aller Knoten aus dem Netz, was einige Minuten dauert. Installieren Sie vorher einen Knoten, meldet ComfyUI-Manager „is not a CNR node“. Warten Sie dann einige Minuten und installieren Sie ihn erneut.

### ComfyUI mit AI-Tools steuern

Hat das Standardkonto auch [Claude Code](/de/deploy/claude_code), [Codex](/de/deploy/codex) oder [OpenCode](/de/deploy/opencode), trägt Neutrino Hub in jedem dieser Tools einen MCP-Server ein. Er heißt `comfyui` und ist comfy-mcp. Öffnen Sie das Tool im Terminal dieses Kontos und lassen Sie es direkt mit ComfyUI arbeiten: zum Beispiel nachsehen, auf welcher Hardware ComfyUI läuft, Modelle suchen und herunterladen, Workflows ausführen und erzeugte Bilder abholen.

![Claude Code liest über comfyui die Systeminformationen von ComfyUI](/guide/en/deploy_comfyui_60_claude_mcp.webp)

Modelle, die ein Tool herunterlädt, landen direkt im **Modellordner**, und ComfyUI nutzt sie ohne Neustart. Welches Modell jedes AI-Tool nutzt, legt seine Zeile unter **AI-Tools nutzen das Gateway des Hubs** des Standardkontos fest, wie [AI-Gateway](/de/hub/ai_gateway#dem-hub-beigetretene-rechner) beschreibt. comfy-mcp kann weder Custom Nodes installieren noch ComfyUI starten oder stoppen; das Erste erledigen Sie auf der Seite von ComfyUI, das Zweite im Panel. Tools anderer Konten haben diesen MCP-Server nicht.

## Freigeben

Für ComfyUI erzeugt die [App-Freigabe](/de/share/web_share) einen Link, den der Besucher im Browser öffnet.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**, suchen Sie die Zeile **ComfyUI** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben der Zeile ComfyUI rot markiert](/guide/en/deploy_comfyui_12_services_share.webp)

1. Geben Sie im Dialog unter **Name** einen Namen ein, an dem Sie die Freigabe erkennen; nur Sie sehen ihn. Laut dem gelben Hinweis darunter nutzt der Besucher diese App als neutrino_comfyui. Unter diesem Konto läuft ComfyUI. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt; Sie können eine andere Option wählen und dann auf **Link erzeugen** klicken.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_comfyui_13_share_dialog.webp "Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_comfyui_14_share_generate.webp "Auf Link erzeugen klicken")

1. Klicken Sie sofort auf **Kopieren** und senden Sie den Link an den Besucher. Klicken Sie dann auf **Fertig**, um den Dialog zu schließen. Nach dem Schließen zeigt das Panel diesen Link nicht mehr an.

   ![Der Freigabedialog zeigt Link und QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_comfyui_15_share_link.webp "Auf Kopieren klicken")

Der Besucher meldet sich nach dem Öffnen des Links nicht an und nutzt denselben Arbeitsbereich wie Sie. Er sieht Ihre Eingaben, Ausgaben, Warteschlange und Verlauf, kann Workflows ausführen und mit ComfyUI-Manager Custom Nodes installieren.

## Hinweise

ComfyUI hat keine Anmeldung. Programme aller Konten auf diesem Rechner können sich damit verbinden, Workflows ausführen, Dateien hochladen und über ComfyUI-Manager Custom Nodes installieren.

Der Code von Custom Nodes läuft unter dem Konto, unter dem ComfyUI läuft. Die Python-Pakete, die er installiert, haben keine festen Versionen und können Pakete von ComfyUI ersetzen, auch PyTorch. Installieren Sie nur Knoten, denen Sie vertrauen.

Modelle und erzeugte Dateien liegen im Datenordner. Ein Modell ist oft mehrere GB groß; prüfen Sie vorher den freien Speicherplatz.

## Einstellungen

Diese Einstellungen können auf ihren Standardwerten bleiben. Klicken Sie auf dem Tab **ComfyUI** auf **Konfigurieren**. Darunter erscheint der Bereich **Einstellungen**.

| Einstellung                | Wirkung                                                                                                                                                                                    |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Läuft auf**              | Die Hardware, die ComfyUI nutzt: **NVIDIA-GPU (CUDA)**, **AMD-GPU (ROCm)**, **Intel-Arc-GPU (XPU)** oder **CPU**. Erscheint nicht auf dem Mac                                              |
| **Entladen nach Leerlauf** | Wie lange nach dem Ende der letzten Aufgabe die Modelle aus dem Speicher entfernt werden: **5 Minuten**, **30 Minuten**, **1 Stunde**, **4 Stunden** oder **Nie**, Standard ist 30 Minuten |
| **Modellordner**           | Der Ordner mit den Modellen, nur zur Ansicht                                                                                                                                               |

Klicken Sie nach einer Änderung auf **Einstellungen anwenden**. Eine neue Leerlaufzeit wirkt sofort, ohne dass ComfyUI neu startet. Ändern Sie **Läuft auf**, lädt der Hub das passende PyTorch herunter. Während des Downloads ist ComfyUI gestoppt und startet danach neu.

![Der Bereich Einstellungen, das Feld Läuft auf rot markiert](/guide/en/deploy_comfyui_30_settings.webp "Der Bereich Einstellungen")
![Läuft auf ist geändert, die Schaltfläche Einstellungen anwenden rot markiert, darüber der Hinweis auf den Download](/guide/en/deploy_comfyui_31_settings_apply.webp "Auf Einstellungen anwenden klicken")

Zu jeder Hardware gehört ein eigenes PyTorch. Welche Sie wählen können, hängt vom System ab:

| **Läuft auf**           | Unterstützte Systeme    | Download-Größe                            |
| ----------------------- | ----------------------- | ----------------------------------------- |
| **NVIDIA-GPU (CUDA)**   | Linux, Windows          | Unter Linux etwa 4 GB, unter Windows 3 GB |
| **AMD-GPU (ROCm)**      | Linux amd64             | 7,5 GB                                    |
| **Intel-Arc-GPU (XPU)** | Linux amd64, Windows    | Unter Linux 3,4 GB, unter Windows 2,3 GB  |
| **CPU**                 | Linux, Windows          | Etwa 1 GB                                 |
| Nicht angezeigt         | macOS mit Apple Silicon | 0,9 GB                                    |

Der **Modellordner** ist `data/models` im Datenordner von ComfyUI. Jeder Rechner legt den Datenordner hier ab und führt ComfyUI unter diesem Konto aus:

| System  | Datenordner                                                       | Konto, unter dem ComfyUI läuft |
| ------- | ----------------------------------------------------------------- | ------------------------------ |
| Linux   | `/var/lib/neutrino/agent/comfyui_data/`                           | `neutrino_comfyui`             |
| macOS   | `/Library/Application Support/Neutrino/agent/state/comfyui_data/` | `neutrino_comfyui`             |
| Windows | `%ProgramData%\Neutrino\agent\state\comfyui_data\`                | LOCAL SERVICE                  |

## Deinstallieren

Klicken Sie auf dem Tab **ComfyUI** auf **Deinstallieren**. Der Dialog sagt, dass Modelle, Eingaben, Ausgaben und Custom Nodes im Datenordner von ComfyUI bleiben. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab ComfyUI, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_comfyui_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_comfyui_51_uninstall_dialog.webp "Bestätigen")

Die Deinstallation löscht die Python-Umgebung und den Cache von ComfyUI und entfernt den Server `comfyui` aus den AI-Tools. Bei einer erneuten Installation installiert der Hub ComfyUI und seine Python-Umgebung neu und lädt auch PyTorch erneut herunter. Die bisherigen Modelle und Custom Nodes sind weiter nutzbar. Unter Linux und macOS bleibt auch das Konto `neutrino_comfyui` erhalten.
