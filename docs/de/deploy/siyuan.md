---
title: "SiYuan mit einem Klick bereitstellen"
description: "Neutrino Hub stellt SiYuan mit einem Klick unter Windows, macOS und Linux bereit. Die Notizen liegen auf Ihrem eigenen Rechner, Smartphone und Laptop öffnen dieselben Notizen. Per Link geben Sie sie frei."
---

# SiYuan

SiYuan ist eine Software für Notizen und Wissensdatenbanken. Auf Smartphone und Laptop öffnen Sie dieselben Notizen, und gespeichert sind sie auf Ihrem eigenen Rechner.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

SiYuan läuft als eine Instanz pro Konto, und die Notizen jedes Kontos sind von denen der anderen getrennt.

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub |
| ------- | -------------------- | ------------------------------ |
| Linux   | amd64, arm64         | 0.6.0                          |
| Windows | amd64                | 0.6.0                          |
| macOS   | Apple Silicon, Intel | 0.6.0                          |

## Mehrere Konten

SiYuan läuft unter dem Standardkonto dieses Rechners, deshalb wählen Sie bei der Installation kein Konto. Für ein weiteres Konto klicken Sie auf **Konfigurieren** und haken das Konto unter **Aktivierte Konten** an. Klicken Sie dann auf **SiYuan anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Haken Sie im Dialog die Karte **SiYuan** an. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_siyuan_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte SiYuan rot markiert](/guide/en/deploy_siyuan_02_catalog.webp "Auf SiYuan klicken")
   ![Die Karte SiYuan ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_siyuan_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **SiYuan**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile SiYuan rot markiert](/guide/en/deploy_siyuan_04_tab.webp "Auf SiYuan klicken")
   ![Der Tab SiYuan zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_siyuan_05_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf. Der Agent lädt die vollständige Desktop-Version herunter, die entpackt 700 bis 800 MB groß ist. Dieser Schritt dauert deshalb eine Weile. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_siyuan_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_siyuan_07_installed.webp "Auf Starten klicken")

1. In der Schrittliste des Tabs erscheint zusätzlich **Konto lab einrichten**. Einige Sekunden, nachdem jeder Schritt grün geworden ist, zeigt der Tab **läuft**, und die Installation ist abgeschlossen.

   ![Der Tab zeigt läuft, an jedem Schritt ein grüner Punkt](/guide/en/deploy_siyuan_17_running.webp)

## Verwenden

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

Öffnen Sie den Client und gehen Sie zur Seite **Apps**. Suchen Sie die Zeile **SiYuan (lab)**; in Klammern steht der Kontoname. Klicken Sie auf **Verwenden**, dann zeigt die Zeile die Schaltflächen **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_siyuan_40_client_use.webp "Auf Verwenden klicken")
![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_siyuan_41_client_open.webp "Auf Öffnen klicken")

SiYuan öffnet sich im Browser ohne Zugangspasswort. Beim ersten Öffnen gibt es bereits ein Notizbuch mit dem Dokument **A Fresh Start**, und Sie können direkt im Text schreiben.

![SiYuan im Browser](/guide/en/deploy_siyuan_16_visitor.webp)

Die Sprache der Oberfläche ändern Sie in den Einstellungen von SiYuan selbst. Wenn Sie fertig sind, kehren Sie zum Client zurück und klicken auf **Beenden**. Auf dem Smartphone geht es genauso: Tippen Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**.

## Freigeben

Mit der [App-Freigabe](/de/share/web_share) erzeugen Sie einen Link für SiYuan, den der Besucher im Browser öffnet.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**. Suchen Sie die Zeile **SiYuan (lab)** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben in der Zeile SiYuan (lab) rot markiert](/guide/en/deploy_siyuan_12_services_share.webp)

1. Geben Sie im Dialog unter **Name** eine Bezeichnung ein, an der Sie den Link erkennen; nur Sie sehen diesen Namen. Der gelbe Hinweis darunter zeigt, dass der Besucher die App als dieses Konto nutzt. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt; Sie können einen anderen Wert wählen. Klicken Sie auf **Link erzeugen**.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_siyuan_13_share_dialog.webp "Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_siyuan_14_share_generate.webp "Auf Link erzeugen klicken")

1. Klicken Sie sofort auf **Kopieren** und senden Sie den Link an den Besucher. Klicken Sie dann auf **Fertig**, um den Dialog zu schließen. Danach zeigt das Panel diesen Link nicht mehr an.

   ![Der Freigabedialog zeigt Link und QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_siyuan_15_share_link.webp "Auf Kopieren klicken")

Der Besucher öffnet den Link, ohne sich anzumelden, und nutzt dasselbe Konto wie Sie. Er kann jede Notiz dieses Kontos ansehen, ändern und löschen.

Möchten Sie nur einen Teil der Notizen freigeben, fügen Sie auf diesem Rechner ein weiteres Konto hinzu und legen Sie dort nur die freizugebenden Notizen ab. Geben Sie dann die Zeile dieses Kontos frei.

## Hinweise

SiYuan hier und die Desktop-Version auf Ihrem Computer führen getrennte Notizen. Importieren Sie vorhandene Notizen deshalb von Hand.

Bearbeiten Sie dieses Konto und schalten Sie unter **AI-Tools nutzen das Gateway des Hubs** im Tab **Andere Apps** die Zeile **SiYuan** ein. Die AI-Einstellungen von SiYuan erhalten dann einen Anbieter. Er nutzt Modelle aus dem [AI-Gateway](/de/hub/ai_gateway), und auch der Besucher kann ihn nutzen.

Schalten Sie die Zeile aus, entfernt das diesen Anbieter. Anbieter, die Sie selbst hinzugefügt haben, bleiben. Ändern sich die Konten oder Anbieter des Gateways, startet SiYuan in jedem Konto einmal neu.

## Einstellungen

Außer den aktivierten Konten können die folgenden Einstellungen auf ihren Standardwerten bleiben.

| Einstellung                                  | Ort                           | Wirkung                                                                                                                                                            |
| -------------------------------------------- | ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Aktivierte Konten**                        | **Konfigurieren** auf dem Tab | Jedes angehakte Konto hat eigene, getrennte Notizen                                                                                                                |
| **Update**, **Andere Version installieren…** | Unter dem Status auf dem Tab  | Wechselt die Version, Schritte unter [Version wechseln](/de/deploy/on_a_machine#version-wechseln). SiYuan lädt neue Installationspakete nicht automatisch herunter |

## Deinstallieren

Klicken Sie auf dem Tab **SiYuan** auf **Deinstallieren**. Der Dialog nennt den Ordner, in dem die Notizen jedes Kontos erhalten bleiben. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab SiYuan, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_siyuan_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_siyuan_51_uninstall_dialog.webp "Bestätigen")

Entfernen Sie nur den Haken bei einem Konto, bleiben dessen Notizen ebenfalls erhalten.

Startet SiYuan nicht, sehen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
