---
title: "VS Code mit einem Klick bereitstellen"
description: "Neutrino Hub installiert VS Code mit einem Klick unter Windows, macOS und Linux, im Browser und auf dem Desktop. So programmieren Sie von überall auf Ihrem Rechner zu Hause."
---

# VS Code

VS Code ist der Code-Editor von Microsoft. Neutrino Hub installiert zwei Komponenten davon. Der **Webdienst** führt den VS Code Server von Microsoft aus, und Sie nutzen ihn im Browser auf Computer, Smartphone oder Tablet. Die **Desktop-App** ist das Programm VS Code auf diesem Rechner, das Sie über das Anwendungsmenü des Systems öffnen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

Der Webdienst läuft als eine Instanz pro Konto, die Desktop-App teilen sich alle Konten. Die Desktop-App gibt es ab 0.7.8, und sie lässt sich nur auf einem Rechner mit Desktop installieren. Möchten Sie die Bedingungen von Microsoft nicht akzeptieren, nehmen Sie stattdessen das quelloffene [VSCodium](/de/deploy/vs_codium). Eines von beiden genügt.

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub     |
| ------- | -------------------- | ---------------------------------- |
| Linux   | amd64, arm64         | Webdienst 0.5.0, Desktop-App 0.7.8 |
| Windows | amd64                | Webdienst 0.5.0, Desktop-App 0.7.8 |
| macOS   | Apple Silicon, Intel | Webdienst 0.5.0, Desktop-App 0.7.8 |

## Mehrere Konten

VS Code läuft unter dem Standardkonto dieses Rechners, deshalb wählen Sie bei der Installation kein Konto. Für ein weiteres Konto klicken Sie auf **Konfigurieren** und haken das Konto unter **Aktivierte Konten** an. Klicken Sie dann auf **VS Code anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Haken Sie im Dialog die Karte **VS Code** an. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_vscode_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte VS Code rot markiert](/guide/en/deploy_vscode_02_catalog.webp "Auf VS Code klicken")
   ![Die Karte VS Code ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_vscode_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **VS Code**. Oben auf dem Tab stehen die Lizenzbedingungen von Microsoft. Klicken Sie auf **Bedingungen öffnen und akzeptieren**; der Browser öffnet die Seite mit den Bedingungen. Mit diesem Klick akzeptieren Sie die Bedingungen, und das ist pro Rechner nur einmal nötig.

   ![Die Modulliste, die Zeile VS Code rot markiert](/guide/en/deploy_vscode_04_tab.webp "Auf VS Code klicken")
   ![Der Tab VS Code, die Schaltfläche Bedingungen öffnen und akzeptieren rot markiert](/guide/en/deploy_vscode_21_terms.webp "Auf Bedingungen öffnen und akzeptieren klicken")

1. Erst wenn die Schaltfläche **Bedingungen akzeptiert** zeigt, erscheint darunter die Schaltfläche zum Installieren. Klicken Sie auf **Installieren**.

   ![Der Tab VS Code zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_vscode_05_install.webp)

1. Der Tab listet jeden Schritt auf, während der Rechner das Befehlszeilenprogramm von Microsoft herunterlädt. Das dauert meist weniger als eine Minute. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_vscode_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_vscode_07_installed.webp "Auf Starten klicken")

1. Zeigt der Tab **läuft**, ist die Installation abgeschlossen. Hinter **Automatisches Update** stehen die zwei Kästchen **Webdienst** und **Desktop-App**. Jede Komponente, die der Rechner installieren kann, ist bereits angehakt. Auf einem Rechner ohne Desktop ist **Desktop-App** ausgegraut, und nur der Webdienst ist installiert.

   ![Der Tab zeigt läuft](/guide/en/deploy_vscode_17_running.webp)
   ![Die zwei Kästchen der Komponenten hinter Automatisches Update, beide angehakt](/guide/en/deploy_vscode_18_components.webp "Zwei Komponenten")

Brauchen Sie nur eine der beiden, entfernen Sie den Haken bei der anderen. Der Agent deinstalliert sie, und die verbleibende läuft weiter wie bisher, siehe [Arten von Apps](/de/deploy/app_kinds#komponenten).

## Verwenden

### Webdienst

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

Öffnen Sie im Client die Seite **Apps** und suchen Sie die Zeile **VS Code (lab)**; in Klammern steht der Kontoname. Klicken Sie auf **Verwenden**. Die Zeile erhält eine lokale Adresse, und ihre Schaltflächen werden zu **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_vscode_40_client_use.webp "Auf Verwenden klicken")
![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_vscode_41_client_open.webp "Auf Öffnen klicken")

Der Browser öffnet den Editor, und Sie geben kein Passwort ein. Beim ersten Öffnen lädt der Rechner den Server von VS Code herunter, und die Seite zeigt nur eine Zeile auf Englisch. Ist der Download fertig, öffnet sich der Editor automatisch.

![VS Code im Browser](/guide/en/deploy_vscode_16_visitor.webp)

Öffnen Sie im Editor Ihren Projektordner, dann können Sie mit dem Programmieren beginnen. Über das Menü oben links öffnen Sie auch ein Terminal dieses Kontos. Wenn Sie fertig sind, klicken Sie im Client auf **Beenden**.

Auf dem Smartphone geht es genauso: Tippen Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**.

### Desktop-App

Die Desktop-App ist auf dem Rechner des Agenten installiert. Öffnen Sie sie direkt an diesem Computer oder, wenn Sie nicht davor sitzen, über den [Remotedesktop](/de/deploy/remote_desktop). Unter Linux finden Sie **VS Code** im Anwendungsmenü des Systems, unter Windows im Startmenü. Unter macOS öffnen Sie den Ordner „Programme“ und doppelklicken auf **VS Code**.

![Das Anwendungsmenü von Linux, VS Code rot markiert](/guide/en/deploy_vscode_45_desktop_menu.webp "VS Code im Anwendungsmenü suchen")
![Das Fenster der Desktop-App von VS Code](/guide/en/deploy_vscode_46_desktop_window.webp "Desktop-App von VS Code")

Jedes Konto nutzt in der Desktop-App seine eigenen Einstellungen und Erweiterungen. Die Desktop-App erscheint nicht auf der Seite **Apps** des Clients.

## Freigeben

Mit der [App-Freigabe](/de/share/web_share) erzeugen Sie einen Link für VS Code, den andere im Browser öffnen.

Beim ersten Öffnen lädt der Rechner den Server herunter. Öffnet jemand den Link in dieser Zeit, zeigt die Seite einen Ladebildschirm. Ist der Download fertig, erscheint der Editor. Soll niemand warten, öffnen Sie VS Code vor dem Versenden des Links einmal über den Client. Warten Sie, bis der Editor geladen ist.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**. Suchen Sie die Zeile **VS Code (lab)** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben in der Zeile VS Code (lab) rot markiert](/guide/en/deploy_vscode_12_services_share.webp)

1. Geben Sie im Dialog unter **Name** eine Bezeichnung ein, an der Sie die Freigabe erkennen; die andere Person sieht diesen Namen nicht. Der gelbe Hinweis darunter zeigt, dass die andere Person die App als dieses Konto nutzt. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt, und Sie können einen anderen Wert wählen, bevor Sie auf **Link erzeugen** klicken. Klicken Sie sofort auf **Kopieren**, senden Sie den Link und klicken Sie dann auf **Fertig**; danach zeigt das Panel den Link nicht mehr an.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_vscode_13_share_dialog.webp "Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_vscode_14_share_generate.webp "Auf Link erzeugen klicken")
   ![Der Freigabedialog zeigt Link und QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_vscode_15_share_link.webp "Auf Kopieren klicken")

Wer den Link öffnet, meldet sich nicht an und nutzt dasselbe Konto wie Sie.

## Hinweise

Das Terminal in VS Code ist die Shell dieses Kontos. Es liest und schreibt die Dateien des Kontos und führt Befehle aus, und die andere Person kann das ebenso. Senden Sie den Link deshalb nur an Personen, denen Sie vertrauen.

Ein Entwicklungsserver, den Sie in VS Code starten, erscheint nicht im Client. Möchten Sie ihn nutzen, deklarieren Sie ihn wie unter [Vorhandene Dienste hinzufügen](/de/deploy/services) beschrieben.

## Einstellungen

Außer den aktivierten Konten können die folgenden Einstellungen auf ihren Standardwerten bleiben.

| Einstellung                                  | Ort                                           | Wirkung                                                                                                                                |
| -------------------------------------------- | --------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| **Aktivierte Konten**                        | **Konfigurieren** auf dem Tab                 | Jedes angehakte Konto führt eine Instanz aus                                                                                           |
| Kästchen der Komponenten                     | Hinter **Automatisches Update**               | Haken bei **Webdienst** oder **Desktop-App** setzen oder entfernen; der Agent installiert diese Komponente nach oder deinstalliert sie |
| **Update**, **Andere Version installieren…** | Unter dem Status auf dem Tab                  | Wechselt die Version, Schritte unter [Version wechseln](/de/deploy/on_a_machine#version-wechseln)                                      |
| **AI-Tools nutzen das Gateway des Hubs**     | Das Kontoformular unter **Verfügbare Konten** | Schalten Sie die Zeile eines Tools ein, nutzt dieses Tool des Kontos das [AI-Gateway](/de/hub/ai_gateway), auch im Terminal            |

## Deinstallieren

Klicken Sie auf dem Tab **VS Code** auf **Deinstallieren**. Der Dialog nennt, was bleibt: die Einstellungen und Erweiterungen jedes Kontos in seinem Benutzerordner. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab VS Code, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_vscode_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_vscode_51_uninstall_dialog.webp "Bestätigen")

Erscheint eine Fehlermeldung, sehen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
