---
title: "VSCodium mit einem Klick bereitstellen"
description: "Neutrino Hub installiert das quelloffene VSCodium mit einem Klick unter Windows, macOS und Linux, im Browser und auf dem Desktop, und gibt es per Link frei."
---

# VSCodium

VSCodium ist das quelloffene VS Code des Projekts VSCodium, ohne die Marken und die Telemetrie von Microsoft und unter der MIT-Lizenz. Neutrino Hub installiert zwei Komponenten davon. Den **Webdienst** nutzen Sie im Browser auf Computer, Smartphone oder Tablet. Die **Desktop-App** ist das Programm auf diesem Rechner, das Sie über das Anwendungsmenü des Systems öffnen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

Der Webdienst läuft als eine Instanz pro Konto, die Desktop-App teilen sich alle Konten. Die Erweiterungen kommen aus Open VSX, und Sie müssen keine Bedingungen von Microsoft akzeptieren. Ab 0.7.8 ersetzt VSCodium code-server. Bevorzugen Sie die Version von Microsoft selbst, installieren Sie [VS Code](/de/deploy/vscode).

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub |
| ------- | -------------------- | ------------------------------ |
| Linux   | amd64, arm64         | 0.7.8                          |
| Windows | amd64                | 0.7.8                          |
| macOS   | Apple Silicon, Intel | 0.7.8                          |

Die Desktop-App lässt sich nur auf einem Rechner mit Desktop installieren. Auf einem Linux-Server ohne Desktop wird nur der Webdienst installiert.

## Mehrere Konten

Der Webdienst von VSCodium läuft unter dem Standardkonto dieses Rechners, deshalb wählen Sie bei der Installation kein Konto. Für ein weiteres Konto klicken Sie auf **Konfigurieren** und haken das Konto unter **Aktivierte Konten** an. Klicken Sie dann auf **VSCodium anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt. Die Desktop-App ist an kein Konto gebunden: Jedes Konto, das sich an diesem Rechner anmelden kann, kann sie öffnen.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Haken Sie im Dialog die Karte **VSCodium** an. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_vs_codium_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte VSCodium rot markiert](/guide/en/deploy_vs_codium_02_catalog.webp "Auf VSCodium klicken")
   ![Die Karte VSCodium ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_vs_codium_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **VSCodium**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile VSCodium rot markiert](/guide/en/deploy_vs_codium_04_tab.webp "Auf VSCodium klicken")
   ![Der Tab VSCodium zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_vs_codium_05_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf, während der Agent zwei Archive herunterlädt: eines für den Webdienst und eines für die Desktop-App. Unter Windows ist die Desktop-App ein Installationspaket, das der Installer des Systems ohne Fenster ausführt. Das dauert meist wenige Minuten. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_vs_codium_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_vs_codium_07_installed.webp "Auf Starten klicken")

1. Zeigt der Tab **läuft**, ist die Installation abgeschlossen. Hinter **Automatisches Update** stehen die zwei Kästchen **Webdienst** und **Desktop-App**. Jede Komponente, die der Rechner installieren kann, ist bereits angehakt. Auf einem Rechner ohne Desktop ist **Desktop-App** ausgegraut.

   ![Der Tab zeigt läuft](/guide/en/deploy_vs_codium_17_running.webp)
   ![Die zwei Kästchen der Komponenten hinter Automatisches Update, beide angehakt](/guide/en/deploy_vs_codium_18_components.webp "Zwei Komponenten")

Brauchen Sie nur eine der beiden, entfernen Sie den Haken bei der anderen. Der Agent deinstalliert sie, und die verbleibende läuft weiter wie bisher, siehe [Arten von Apps](/de/deploy/app_kinds#komponenten).

Ist VSCodium unter Windows bereits für den ganzen Computer installiert, installiert das Modul keine eigene Desktop-App und nutzt Ihre vorhandene. Die Version ist dann auf die von Ihnen installierte festgelegt, und beim Deinstallieren des Moduls bleibt diese Kopie erhalten.

## Verwenden

### Webdienst

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

Öffnen Sie den Client und gehen Sie zur Seite **Apps**. Suchen Sie die Zeile **VSCodium (lab)**; in Klammern steht der Kontoname. Klicken Sie auf **Verwenden**, und die Schaltflächen werden zu **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_vs_codium_40_client_use.webp "Auf Verwenden klicken")
![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_vs_codium_41_client_open.webp "Auf Öffnen klicken")

Der Browser öffnet den Editor ohne Passwort und zeigt beim ersten Öffnen die Willkommensseite. Wählen Sie im Menü oben links **File** und dann **Open Folder…** und wählen Sie Ihren Projektordner. Dann können Sie mit dem Programmieren beginnen. Im selben Menü öffnet **Terminal** ein Terminal dieses Kontos.

![VSCodium im Browser mit der Willkommensseite](/guide/en/deploy_vs_codium_16_visitor.webp)

Wenn Sie fertig sind, klicken Sie im Client auf **Beenden**. Damit schließt der Client die lokale Adresse. Ist die Anmeldung abgelaufen, klicken Sie im Client erneut auf **Öffnen**.

Auf dem Smartphone geht es genauso: Tippen Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**.

### Desktop-App

Die Desktop-App ist auf dem Rechner des Agenten installiert. Öffnen Sie sie direkt an diesem Computer oder, wenn Sie nicht davor sitzen, über den [Remotedesktop](/de/deploy/remote_desktop). Unter Linux finden Sie **VSCodium** im Anwendungsmenü des Systems, unter Windows im Startmenü. Unter macOS öffnen Sie den Ordner „Programme“ und dort **VSCodium**.

![Das Anwendungsmenü von Linux, VSCodium rot markiert](/guide/en/deploy_vs_codium_45_desktop_menu.webp "VSCodium im Anwendungsmenü suchen")
![Das Fenster der Desktop-App von VSCodium](/guide/en/deploy_vs_codium_46_desktop_window.webp "Desktop-App von VSCodium")

Jedes Konto nutzt in der Desktop-App seine eigenen Einstellungen und Erweiterungen. Die Desktop-App erscheint nicht auf der Seite **Apps** des Clients.

## Freigeben

Mit der [App-Freigabe](/de/share/web_share) erzeugen Sie einen Link für den Webdienst von VSCodium. Andere öffnen ihn im Browser und installieren dafür nichts.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**. Suchen Sie die Zeile **VSCodium (lab)** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben in der Zeile VSCodium (lab) rot markiert](/guide/en/deploy_vs_codium_12_services_share.webp)

1. Geben Sie im Dialog unter **Name** eine Bezeichnung ein, an der Sie die Freigabe erkennen. Die andere Person sieht diesen Namen nicht. Der gelbe Hinweis darunter zeigt, dass die andere Person die App als dieses Konto nutzt. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt; Sie können einen anderen Wert wählen und dann auf **Link erzeugen** klicken.

   Klicken Sie sofort auf **Kopieren**, senden Sie den Link an die andere Person und klicken Sie dann auf **Fertig**. Danach zeigt das Panel diesen Link nicht mehr an.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_vs_codium_13_share_dialog.webp "Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_vs_codium_14_share_generate.webp "Auf Link erzeugen klicken")
   ![Der Freigabedialog zeigt Link und QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_vs_codium_15_share_link.webp "Auf Kopieren klicken")

Wer den Link öffnet, meldet sich nicht an, landet im selben Editor und nutzt dasselbe Konto wie Sie.

## Hinweise

Öffnet die andere Person das Terminal im Editor, kann sie die Dateien dieses Kontos lesen und schreiben und Befehle ausführen. Senden Sie den Link deshalb nur an Personen, denen Sie vertrauen.

Ein Entwicklungsserver, den Sie in VSCodium starten, erscheint nicht im Client. Möchten Sie ihn nutzen, deklarieren Sie ihn wie unter [Vorhandene Dienste hinzufügen](/de/deploy/services) beschrieben.

GitHub Copilot gibt es in Open VSX nicht. AI-Erweiterungen wie Claude Code, Codex, Cline, Gemini Code Assist und Tongyi Lingma finden Sie dort alle.

## Einstellungen

Außer den aktivierten Konten können die folgenden Einstellungen auf ihren Standardwerten bleiben.

| Einstellung                                  | Ort                                           | Wirkung                                                                                                                                |
| -------------------------------------------- | --------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**                        | **Konfigurieren** auf dem Tab                 | Jedes angehakte Konto führt eine Instanz des Webdienstes aus                                                                           |
| Kästchen der Komponenten                     | Hinter **Automatisches Update**               | Haken bei **Webdienst** oder **Desktop-App** setzen oder entfernen; der Agent installiert diese Komponente nach oder deinstalliert sie |
| **Update**, **Andere Version installieren…** | Unter dem Status auf dem Tab                  | Wechselt die Version, Schritte unter [Version wechseln](/de/deploy/on_a_machine#version-wechseln)                                      |
| **AI-Tools nutzen das Gateway des Hubs**     | Das Kontoformular unter **Verfügbare Konten** | Schalten Sie die Zeile eines Tools ein, nutzt dieses Tool des Kontos das [AI-Gateway](/de/hub/ai_gateway), auch im Terminal            |
| Erweiterungen                                | **Extensions** links im Editor                | Suchen und auf **Install** klicken                                                                                                     |

## Deinstallieren

Klicken Sie auf dem Tab **VSCodium** auf **Deinstallieren**. Der Dialog nennt, was bleibt: für jedes Konto die Einstellungen und Erweiterungen von VSCodium in seinem Benutzerordner. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab VSCodium, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_vs_codium_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_vs_codium_51_uninstall_dialog.webp "Bestätigen")

Erscheint eine Fehlermeldung, sehen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
