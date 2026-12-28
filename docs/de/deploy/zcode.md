---
title: "ZCode mit einem Klick bereitstellen"
description: "Neutrino Hub installiert ZCode, den Desktop-Coding-Agenten von Z.ai, mit einem Klick unter Windows, macOS und Linux. Die Modelle kommen über das AI-Gateway des Hubs."
---

# ZCode

ZCode ist der Desktop-Coding-Agent von Z.ai. In seinem Fenster sprechen Sie mit der AI, und sie liest und schreibt Code und führt Befehle aus. Neutrino Hub installiert eine Kopie für den ganzen Rechner, und jedes Konto auf diesem Rechner öffnet sie über das Anwendungsmenü.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

ZCode ist ein gewöhnliches Programm. Es läuft nur, solange Sie es geöffnet haben, und lässt sich weder starten noch stoppen. Seine Quelle ist **Externe Quelle**, mit den Installationsdateien von den Download-Servern von Z.ai, siehe [Arten von Apps](/de/deploy/app_kinds). Es ist proprietäre Software von Z.ai, und Sie nutzen es nach den Bedingungen von Z.ai.

## Unterstützte Systeme

| System              | Architektur          | Erste Version von Neutrino Hub |
| ------------------- | -------------------- | ------------------------------ |
| Linux               | amd64, arm64         | 0.7.8                          |
| Windows             | amd64, arm64         | 0.7.8                          |
| macOS 13 oder neuer | Apple Silicon, Intel | 0.7.8                          |

ZCode lässt sich nur auf einem Rechner mit Desktop installieren. Auf einem Linux-Server ohne Desktop ist seine Karte ausgegraut.

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Haken Sie im Dialog die Karte **ZCode** an. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_zcode_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte ZCode rot markiert](/guide/en/deploy_zcode_02_catalog.webp "Auf ZCode klicken")
   ![Die Karte ZCode ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_zcode_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **ZCode**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**. Der Tab listet jeden Schritt auf.

   ![Die Modulliste, die Zeile ZCode rot markiert](/guide/en/deploy_zcode_04_tab.webp "Auf ZCode klicken")
   ![Der Tab ZCode zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_zcode_05_install.webp "Auf Installieren klicken")
   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_zcode_06_installing.webp "Wird installiert")

1. Der Agent lädt die Installationsdatei von Z.ai herunter: unter Linux ein AppImage, unter macOS ein Disk-Image und unter Windows ein Installationsprogramm. Der Agent entnimmt nur das Programm und kopiert es in den Programmordner des Moduls; das Installationsprogramm selbst läuft nie. Zeigt der Tab **bereit**, ist die Installation abgeschlossen. Als gewöhnliches Programm hat ZCode auf seinem Tab weder **Starten** noch **Stoppen**.

   ![Der Tab zeigt bereit](/guide/en/deploy_zcode_07_installed.webp)

## Verwenden

ZCode ist auf dem Rechner des Agenten installiert. Öffnen Sie es direkt an diesem Computer oder, wenn Sie nicht davor sitzen, über den [Remotedesktop](/de/deploy/remote_desktop). Unter Linux finden Sie **ZCode** im Anwendungsmenü des Systems, unter Windows im Startmenü. Unter macOS öffnen Sie den Ordner „Programme“ und dort **ZCode**.

![Das Anwendungsmenü von Linux, ZCode rot markiert](/guide/en/deploy_zcode_45_desktop_menu.webp "ZCode im Anwendungsmenü suchen")
![Das Fenster von ZCode](/guide/en/deploy_zcode_46_desktop_window.webp "ZCode")

Soll ZCode die Modelle des Hubs nutzen, öffnen Sie im Panel unter **Verfügbare Konten** das Formular dieses Kontos. Schalten Sie unter **AI-Tools nutzen das Gateway des Hubs** die Zeile **ZCode** ein und klicken Sie auf **Speichern**. Das ZCode dieses Kontos nutzt dann die Modelle des [AI-Gateways](/de/hub/ai_gateway), und Sie tragen in ZCode keinen eigenen Schlüssel ein.

![Das Kontoformular, die Zeile ZCode unter AI-Tools nutzen das Gateway des Hubs rot markiert](/guide/en/deploy_zcode_47_gateway.webp "Die Zeile ZCode einschalten")

Die Einstellungen und Sitzungen jedes Kontos liegen in dessen eigenem `~/.zcode`.

## Freigeben

ZCode hat keine Webseite, deshalb erzeugt die [App-Freigabe](/de/share/web_share) dafür keinen Link. Möchten Sie einen Coding-Agenten im Browser nutzen und freigeben, installieren Sie [OpenIDEA](/de/deploy/openidea), [CloudCLI](/de/deploy/cloudcli) oder [Codeg](/de/deploy/codeg).

## Hinweise

ZCode führt Befehle aus und liest und schreibt Dateien als dieses Konto, so wie Sie selbst in einem Terminal.

ZCode bringt ein eigenes Update-Programm mit, und Neutrino Hub schaltet es nicht ab. Um auf eine im Panel aufgeführte Version zu wechseln, nutzen Sie **Andere Version installieren…**.

## Einstellungen

Der Tab von ZCode hat keine Konten und keine Optionen zum Konfigurieren; diese zwei Einstellungen liegen an anderer Stelle.

| Einstellung                                  | Ort                                           | Wirkung                                                                                                   |
| -------------------------------------------- | --------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| **Update**, **Andere Version installieren…** | Unter dem Status auf dem Tab                  | Wechselt die Version, Schritte unter [Version wechseln](/de/deploy/on_a_machine#version-wechseln)         |
| **AI-Tools nutzen das Gateway des Hubs**     | Das Kontoformular unter **Verfügbare Konten** | Ist die Zeile **ZCode** eingeschaltet, nutzt das ZCode dieses Kontos das [AI-Gateway](/de/hub/ai_gateway) |

## Deinstallieren

Klicken Sie auf dem Tab **ZCode** auf **Deinstallieren** und bestätigen Sie im Dialog. Der Dialog nennt, was bleibt: die Einstellungen und Sitzungen jedes Kontos in `~/.zcode`.

![Der Dialog zum Deinstallieren von ZCode, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_zcode_14_uninstall_dialog.webp)

Die Deinstallation entfernt die Verknüpfung und den Programmordner des Moduls.

Erscheint eine Fehlermeldung, sehen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
