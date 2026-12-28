---
title: "DeepSeek Harness mit einem Klick bereitstellen"
description: "Neutrino Hub stellt DeepSeek Harness mit einem Klick unter Windows, macOS und Linux bereit. Sie nutzen den Coding-Agent von DeepSeek im Browser, verbunden mit dem Gateway des Hubs."
---

# DeepSeek Harness

DeepSeek Harness ist ein Coding-Agent von DeepSeek. Sie unterhalten sich im Browser mit ihm, und er liest und schreibt Code und führt Befehle auf diesem Rechner aus. Neutrino Hub installiert ihn für ein Konto, und Sie öffnen seine Webseite über den Client.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.4" />

Jedes aktivierte Konto betreibt eine Instanz. Die Quelle von DeepSeek Harness ist **Externe Quelle** und seine Art **Kontodienst**, siehe [Arten von Apps](/de/deploy/app_kinds). Die Liste unter **Andere Version installieren…** enthält die Versionen ab 0.3.0, auch Vorschauversionen. Der Hub hat 0.3.0-rc.4 getestet. [Automatisches Update](/de/deploy/on_a_machine#automatisches-update) ist standardmäßig eingeschaltet. Nach 0.3.0 kann das Konto nicht zu 0.2.x zurückkehren. DeepSeek Harness steht unter der MIT-Lizenz.

## Unterstützte Systeme

| System                | Architektur          | Erste Version von Neutrino Hub |
| --------------------- | -------------------- | ------------------------------ |
| Linux                 | amd64, arm64         | 0.6.4                          |
| Windows               | amd64, arm64         | 0.6.4                          |
| macOS 13.5 oder neuer | Apple Silicon, Intel | 0.6.4                          |

## Mehrere Konten

DeepSeek Harness läuft als Standardkonto dieses Rechners, deshalb wählen Sie bei der Installation kein Konto. Soll ein weiteres Konto es nutzen, klicken Sie auf **Konfigurieren**, haken Sie das Konto unter **Aktivierte Konten** an und klicken Sie auf **DeepSeek Harness anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt.

## Installieren

DeepSeek Harness braucht ein Modell, um zu arbeiten. Fügen Sie auf der Seite AI des Hubs einen API-Schlüssel oder ein Abonnement hinzu. Bearbeiten Sie dann dieses Konto. Schalten Sie unter **AI-Tools nutzen das Gateway des Hubs** im Tab **Coding-Agent** die Zeile **DeepSeek Harness** ein, siehe [AI-Gateway](/de/hub/ai_gateway). Sie können auch später auf seiner eigenen Modellseite einen Anbieter hinzufügen.

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **DeepSeek Harness**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_dsh_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte DeepSeek Harness rot markiert](/guide/en/deploy_dsh_02_catalog.webp "Auf DeepSeek Harness klicken")
   ![Die Karte DeepSeek Harness ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_dsh_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **DeepSeek Harness**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile DeepSeek Harness rot markiert](/guide/en/deploy_dsh_04_tab.webp "Auf DeepSeek Harness klicken")
   ![Der Tab DeepSeek Harness zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_dsh_05_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf: das eigene Node.js, dann eine Prüfung der Installation. Das dauert nur wenige Sekunden. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_dsh_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_dsh_07_installed.webp "Auf Starten klicken")

1. Beim ersten Start installiert der Agent DeepSeek Harness zuerst mit npm für jedes aktivierte Konto, richtet dann die Konten ein und startet DeepSeek Harness. Der Tab zeigt **wird gestartet** und **wird installiert** und kann kurz **gestoppt** zeigen. Zeigt er am Ende **läuft**, ist die Installation abgeschlossen. Der Schritt mit npm dauert etwa eine Minute, unter Windows mit eingeschaltetem Microsoft Defender sieben bis acht Minuten.

   ![Der Tab zeigt läuft](/guide/en/deploy_dsh_17_running.webp)

Schlägt der Schritt mit npm fehl, zeigt der Tab den Grund, zum Beispiel eine Adresse, die nicht erreichbar ist. Funktioniert das Netzwerk wieder, klicken Sie erneut auf **Starten**, um es noch einmal zu versuchen. Andere Fälle stehen unter [Fehlerbehebung](/de/reference/troubleshooting).

## Verwenden

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

Öffnen Sie den Client, wechseln Sie zur Seite **Apps** und suchen Sie die Zeile **DeepSeek Harness (lab)**. In der Klammer steht der Kontoname. Klicken Sie auf **Verwenden**. Die Zeile zeigt dann die Schaltflächen **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_dsh_40_client_use.webp "Auf Verwenden klicken")
![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_dsh_41_client_open.webp "Auf Öffnen klicken")

Der Browser öffnet DeepSeek Harness, und Sie geben kein Passwort ein. Beim ersten Öffnen erscheint zuerst ein Hinweis zur Vorschauversion. Schließen Sie ihn, um fortzufahren. Wählen Sie bei der ersten Nutzung in der Modellliste neben dem Eingabefeld ein Modell des Hubs. Diese Modelle stehen unter **Neutrino**. Das gewählte Modell ist danach das Standardmodell neuer Sitzungen.

![Die geöffnete Modellliste, ein Modell unter Neutrino rot markiert](/guide/en/deploy_dsh_20_model.webp "Ein Modell des Hubs wählen")
![DeepSeek Harness hat die erste Frage beantwortet](/guide/en/deploy_dsh_21_answer.webp "Eine Sitzung beginnen")

Geben Sie in das Eingabefeld ein, was er tun soll, und senden Sie es ab. Er läuft als dieses Konto und liest und schreibt die Dateien dieses Kontos.

Haben Sie in diesem Konto selbst `dsh` installiert, teilen sich beide den Ordner `~/.dsh`. Einstellungen und Sitzungen sind dann dieselben.

Klicken Sie nach der Arbeit im Client auf **Beenden**. Auf dem Smartphone ist der Ablauf gleich: Tippen Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**.

## Freigeben

DeepSeek Harness kann über die [App-Freigabe](/de/share/web_share) einen Link erzeugen, den der Besucher im Browser öffnet.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**, suchen Sie die Zeile **DeepSeek Harness (lab)** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben der Zeile DeepSeek Harness (lab) rot markiert](/guide/en/deploy_dsh_12_services_share.webp)

1. Geben Sie im Dialog unter **Name** einen Namen ein, an dem Sie den Link erkennen. Nur Sie sehen diesen Namen. Der gelbe Hinweis darunter sagt, dass der Besucher diese App als dieses Konto nutzt. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt, und Sie können eine andere Option wählen. Klicken Sie auf **Link erzeugen**.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_dsh_13_share_dialog.webp "Einen Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_dsh_14_share_generate.webp "Auf Link erzeugen klicken")

1. Klicken Sie sofort auf **Kopieren** und senden Sie den Link an den Besucher. Klicken Sie dann auf **Fertig**, um den Dialog zu schließen. Nach dem Schließen zeigt das Panel den Link nicht mehr an.

   ![Der Freigabedialog zeigt Link und QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_dsh_15_share_link.webp "Auf Kopieren klicken")

Der Besucher meldet sich nirgends an und teilt Ihr Konto, Ihre Sitzungen und Ihr Modellkontingent.

## Hinweise

Der Agent in einer Sitzung läuft als dieses Konto. Er kann dessen Dateien lesen und schreiben und Befehle ausführen. Der Besucher kann das ebenso. Senden Sie den Link deshalb nur an Personen, denen Sie vertrauen.

Unter Linux schreibt DeepSeek Harness bei jedem Start sein Anmeldetoken in das Systemprotokoll. Konten in der Gruppe `adm`, `systemd-journal` oder `wheel` können das Systemprotokoll lesen und sich deshalb bei laufenden Instanzen anderer Konten anmelden. Unter macOS und Windows kann nur das Konto selbst das Protokoll lesen.

Setzt eine Datei `.env` im Benutzerordner dieses Kontos Variablen für den Programmstart oder den Netzwerkzugang, startet DeepSeek Harness nicht. Entfernen Sie dann diese Variablen und klicken Sie auf **Starten**.

Unter Windows läuft jede Instanz in der eigenen Desktopsitzung dieses Kontos. Deshalb funktioniert die automatische Steuerung des Computers. Die Instanz läuft nur, solange das Konto am Desktop dieses Rechners angemeldet ist. Ist es nicht angemeldet, zeigt das Panel **lab ist am Desktop dieses Rechners nicht angemeldet.**, und die Zeile ist im Client nicht nutzbar. Meldet sich das Konto das nächste Mal am Desktop an, startet die Instanz automatisch.

Unter macOS braucht die automatische Steuerung des Computers die Erlaubnis für **Bedienungshilfen** und **Bildschirmaufnahme** in den Systemeinstellungen. Diese erteilt eine Person, die an diesem Computer sitzt. Folgen Sie den Anweisungen von DeepSeek Harness. Nach der Erlaubnis für die Bildschirmaufnahme beenden Sie das Hilfsprogramm von DeepSeek Harness und öffnen es neu, wie macOS es anzeigt.

Unter Linux hat DeepSeek Harness keine automatische Steuerung des Computers. Für die Vorschau von Office-Dokumenten nutzt es die Schriften des Systems. Fehlt eine chinesische Schrift, erscheint chinesischer Text leer. Installieren Sie unter Ubuntu und Debian eine chinesische Schrift mit diesem Befehl:

```bash
sudo apt install fonts-noto-cjk
```

Die Installation belegt pro Konto etwa 850 MB Speicherplatz. Jede laufende Instanz belegt im Leerlauf etwa 460 MB Arbeitsspeicher.

## Einstellungen

Bis auf die aktivierten Konten können die folgenden Einstellungen auf ihren Standardwerten bleiben.

| Einstellung                                                         | Ort                                           | Wirkung                                                                                                                                                                                                                         |
| ------------------------------------------------------------------- | --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**                                               | **Konfigurieren** auf dem Tab                 | Jedes angehakte Konto betreibt eine Instanz                                                                                                                                                                                     |
| **DeepSeek Harness** unter **AI-Tools nutzen das Gateway des Hubs** | Das Kontoformular unter **Verfügbare Konten** | Eingeschaltet fügt der Hub im DeepSeek Harness dieses Kontos den Anbieter **Neutrino** mit den Modellen des [AI-Gateways](/de/hub/ai_gateway) hinzu. Ausgeschaltet löscht er nur diesen Anbieter; Ihre eigenen bleiben erhalten |

## Deinstallieren

Klicken Sie auf dem Tab **DeepSeek Harness** auf **Deinstallieren**. Der Dialog nennt, was bleibt: `~/.dsh` jedes Kontos und sein Installationsordner. Sitzungen und Einstellungen liegen in `~/.dsh`. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab DeepSeek Harness, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_dsh_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_dsh_51_uninstall_dialog.webp "Bestätigen")

Beim Deinstallieren löscht der Agent zuerst den Anbieter und den Schlüssel, die der Hub in `~/.dsh` jedes Kontos eingetragen hat. Der übrige Inhalt bleibt unverändert.
