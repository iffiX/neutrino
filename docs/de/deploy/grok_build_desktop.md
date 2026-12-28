---
title: "Grok Build Desktop mit einem Klick bereitstellen"
description: "Neutrino Hub installiert den Desktop-Editor Grok Build von xAI, früher Cursor, mit einem Klick unter Windows, macOS und Linux, für jedes Konto des Rechners."
---

# Grok Build Desktop

Grok Build Desktop, früher Cursor, ist der Code-Editor von xAI für den Desktop. Neutrino Hub installiert eine Kopie für den ganzen Rechner, und jedes Konto auf diesem Rechner öffnet sie über das Anwendungsmenü.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

Grok Build Desktop ist ein gewöhnliches Programm. Es läuft nur, solange Sie es geöffnet haben, und hat kein Starten und Stoppen. Seine Quelle ist **Externe Quelle**. Sein Tab zeigt die Markierung **Ohne Prüfsumme**, weil xAI für seine Installationsdateien keine Prüfsumme veröffentlicht, siehe [Arten von Apps](/de/deploy/app_kinds#ohne-prufsumme). Es ist proprietäre Software von xAI, und Sie nutzen es nach den Bedingungen von xAI. Grok Build für die Befehlszeile ist ein anderes Modul, siehe [Grok Build](/de/deploy/grok_build).

## Unterstützte Systeme

| System              | Architektur          | Erste Version von Neutrino Hub |
| ------------------- | -------------------- | ------------------------------ |
| Linux               | amd64, arm64         | 0.7.8                          |
| Windows             | amd64, arm64         | 0.7.8                          |
| macOS 12 oder neuer | Apple Silicon, Intel | 0.7.8                          |

Grok Build Desktop lässt sich nur auf einem Rechner mit Desktop installieren. Auf einem Linux-Server ohne Desktop ist seine Karte ausgegraut.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **Grok Build Desktop**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_grok_build_desktop_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Grok Build Desktop rot markiert](/guide/en/deploy_grok_build_desktop_02_catalog.webp "Auf Grok Build Desktop klicken")
   ![Die Karte Grok Build Desktop ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_grok_build_desktop_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Grok Build Desktop**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**. Der Tab listet jeden Schritt auf.

   ![Die Modulliste, die Zeile Grok Build Desktop rot markiert](/guide/en/deploy_grok_build_desktop_04_tab.webp "Auf Grok Build Desktop klicken")
   ![Der Tab Grok Build Desktop zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_grok_build_desktop_05_install.webp "Auf Installieren klicken")
   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_grok_build_desktop_06_installing.webp "Wird installiert")

1. Der Agent lädt die Installationsdatei von xAI herunter: unter Linux ein AppImage, unter macOS ein Disk-Image und unter Windows ein Installationsprogramm. Unter Windows führt das System das Installationsprogramm ohne Fenster aus und installiert nach `C:\Program Files\cursor\`. Die Datei ist einige hundert MB groß, deshalb dauert das meist einige Minuten. Zeigt der Tab **bereit**, ist die Installation abgeschlossen. Als gewöhnliches Programm hat Grok Build Desktop auf seinem Tab kein **Starten** und **Stoppen**.

   ![Der Tab zeigt bereit](/guide/en/deploy_grok_build_desktop_07_installed.webp)

Ist Grok Build unter Windows bereits für den ganzen Computer installiert, installiert das Modul keine eigene Kopie und nutzt Ihre vorhandene. Die Version ist dann auf Ihre installierte Version festgelegt, das automatische Update überspringt sie, und beim Deinstallieren des Moduls bleibt Ihre Kopie erhalten. Ein Grok Build, das nur für ein einzelnes Konto installiert ist, bleibt, wie es ist, und das Modul installiert seine eigene Kopie daneben.

## Verwenden

Grok Build Desktop ist auf dem Rechner des Agenten installiert. Sie öffnen es direkt an diesem Computer oder, wenn Sie nicht davor sitzen, über den [Remotedesktop](/de/deploy/remote_desktop). Unter Linux finden Sie **Grok Build** im Anwendungsmenü des Systems, unter Windows im Startmenü. Unter macOS öffnen Sie den Ordner „Programme“ und dort **Grok Build**.

![Das Anwendungsmenü von Linux, Grok Build rot markiert](/guide/en/deploy_grok_build_desktop_45_desktop_menu.webp "Grok Build im Anwendungsmenü suchen")
![Das Fenster von Grok Build Desktop](/guide/en/deploy_grok_build_desktop_46_desktop_window.webp "Grok Build Desktop")

Melden Sie sich beim ersten Öffnen nach den Anweisungen im Fenster mit Ihrem xAI-Konto an. Grok Build Desktop nutzt das Konto, mit dem Sie sich darin anmelden, und nicht das AI-Gateway des Hubs. Die Einstellungen und Erweiterungen jedes Kontos liegen in dessen eigenem `~/.cursor`.

## Freigeben

Grok Build Desktop hat keine Webseite, deshalb erzeugt die [App-Freigabe](/de/share/web_share) dafür keinen Link. Möchten Sie im Browser programmieren und den Editor freigeben, installieren Sie [VSCodium](/de/deploy/vs_codium) oder [OpenIDEA](/de/deploy/openidea).

## Hinweise

Grok Build Desktop bringt ein eigenes Update-Programm mit, und Neutrino Hub schaltet es nicht ab. Um auf eine im Panel aufgeführte Version zu wechseln, nutzen Sie **Andere Version installieren…**.

## Einstellungen

Grok Build Desktop hat keine Konten und keine Optionen zum Konfigurieren.

| Einstellung                                  | Ort                          | Wirkung                                                                                           |
| -------------------------------------------- | ---------------------------- | ------------------------------------------------------------------------------------------------- |
| **Update**, **Andere Version installieren…** | Unter dem Status auf dem Tab | Wechselt die Version, Schritte unter [Version wechseln](/de/deploy/on_a_machine#version-wechseln) |

## Deinstallieren

Klicken Sie auf dem Tab **Grok Build Desktop** auf **Deinstallieren** und bestätigen Sie im Dialog. Der Dialog nennt, was bleibt: die Einstellungen und Erweiterungen jedes Kontos in `~/.cursor` und seine Projekte.

![Der Dialog zum Deinstallieren von Grok Build Desktop, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_grok_build_desktop_14_uninstall_dialog.webp)

Die Deinstallation entfernt die Verknüpfung und den Programmordner des Moduls. Unter Windows führt der Agent zusätzlich das mitgelieferte Deinstallationsprogramm von Grok Build aus.

Erscheint eine Fehlermeldung, sehen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
