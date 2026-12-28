---
title: "Remotedesktop mit einem Klick bereitstellen"
description: "Neutrino Hub richtet den Remotedesktop mit einem Klick unter Windows, macOS oder Linux ein. Sie sehen und bedienen den Bildschirm Ihres Computers zu Hause mit Smartphone oder Laptop."
---

# Remotedesktop

Der Remotedesktop zeigt den Bildschirm eines Rechners auf Ihrem Smartphone oder einem anderen Computer, und Sie bedienen ihn direkt.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

Er nutzt RustDesk 1.5.5. Neutrino Hub installiert RustDesk auf jedem Rechner, der dem Hub beigetreten ist. Sie laden keine Software herunter und registrieren kein Konto. Schalten Sie zuerst im Panel die Freigabe ein und verbinden Sie sich dann über den Client.

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub | Hinweis                                               |
| ------- | -------------------- | ------------------------------ | ----------------------------------------------------- |
| Linux   | amd64, arm64         | 0.5.0                          | Braucht eine grafische Arbeitsumgebung                |
| Windows | amd64                | 0.5.0                          |                                                       |
| macOS   | Apple Silicon, Intel | 0.5.0                          | Beim ersten Mal braucht RustDesk Systemberechtigungen |

## Installieren

Der Remotedesktop ist bereits installiert. Sie schalten nur die Freigabe ein:

1. Öffnen Sie das Panel im Browser und melden Sie sich an.
1. Die untere Hälfte der linken Seitenleiste listet jeden Rechner auf, der dem Hub beigetreten ist. Klicken Sie auf den Rechner, den Sie freigeben möchten. Rechts öffnet sich seine Seite.
1. Klicken Sie in den Modul-Tabs dieser Seite auf **Remotedesktop**. Dieser Tab ist immer vorhanden und muss nicht hinzugefügt werden.

   ![Die Modulliste, die Zeile Remotedesktop rot markiert](/guide/en/deploy_remote_desktop_01_tab.webp)

1. Schalten Sie **Desktop dieses Rechners freigeben** ein.

   ![Der Tab Remotedesktop, der Schalter für die Freigabe rot markiert](/guide/en/deploy_remote_desktop_02_switch.webp)

1. Klicken Sie auf **Remotedesktop anwenden**. Erst dann wirkt die Änderung.

   ![Der Schalter ist eingeschaltet, die Schaltfläche Remotedesktop anwenden rot markiert](/guide/en/deploy_remote_desktop_03_apply.webp)

Zeigt der Tab **läuft**, ist die Freigabe eingeschaltet.

![Der Tab Remotedesktop zeigt läuft](/guide/en/deploy_remote_desktop_04_running.webp)

Geben Sie einen Mac frei, ist ein weiterer Schritt nötig. Auf dem Bildschirm dieses Macs erscheint ein Dialog, und die Systemeinstellungen öffnen sich. Schalten Sie unter **Datenschutz & Sicherheit** für RustDesk **Bildschirmaufnahme** und **Bedienungshilfen** ein. Ist das Bild nach dem Verbinden schwarz oder reagiert die Maus nicht, fehlen diese beiden Berechtigungen noch.

Unter Linux liest RustDesk den Bildschirm direkt über den Grafiktreiber, auch auf einem Desktop mit Wayland. Niemand muss am Bildschirm zustimmen.

## Verwenden

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt. Die Berechtigung **Remotedesktops** ist standardmäßig eingeschaltet.

1. Öffnen Sie den Client und wechseln Sie auf die Seite **Remotedesktops**. In der unteren Leiste des Smartphones heißt dieser Punkt **Desktops**.
1. Suchen Sie den Rechner, den Sie gerade freigegeben haben, und klicken Sie in seiner Zeile auf **Verbinden**.

   ![Die Seite Remotedesktops im Client, die Schaltfläche Verbinden rot markiert](/guide/en/deploy_remote_desktop_10_client_connect.webp)

Der Client holt das Passwort vom Hub und trägt es automatisch ein.

Auf einem Computer erscheint der Desktop in einem eigenen Fenster, und die Zeile im Client zeigt **Viewer geöffnet**. In diesem Fenster können Sie auch Dateien in beide Richtungen übertragen. Schließen Sie das Fenster, wenn Sie fertig sind; die Verbindung endet dann.

![Die Zeile zeigt Viewer geöffnet](/guide/en/deploy_remote_desktop_11_client_open.webp)

Auf dem Smartphone füllt der Desktop den ganzen Bildschirm. Oben rechts stehen drei runde Schaltflächen: **Tastatur**, **Sondertasten** und **Trennen**. Tasten, die der Smartphone-Tastatur fehlen, etwa Esc, Strg und die Pfeiltasten, liegen unter **Sondertasten**. Zwischen Smartphone und Rechner funktionieren Kopieren und Einfügen in beide Richtungen.

![Der Desktop des Computers auf dem Smartphone](/guide/en/access_android_32_viewer.webp)

## Freigeben

Für den Remotedesktop erzeugt die [App-Freigabe](/de/share/web_share) keinen Link. Die App-Freigabe gibt nur Apps mit Webseite frei.

Soll eine andere Person sich mit diesem Desktop verbinden, lassen Sie sie den Client installieren und dem Hub beitreten. Schalten Sie dann auf der Seite **Clients** für ihr Gerät die Berechtigung **Remotedesktops** ein, siehe [Clients](/de/hub/clients). Nach dem Verbinden bedient diese Person den ganzen Desktop. Geben Sie diese Berechtigung deshalb nur Personen, denen Sie vertrauen.

## Hinweise

Wer sich verbindet, sieht den Desktop des Kontos, das gerade am Bildschirm angemeldet ist. Alles, was dieses Konto kann, kann auch die verbundene Person.

Ist unter Windows und macOS niemand am Bildschirm angemeldet, zeigt die Zeile im Client **Am Bildschirm dieses Rechners ist niemand angemeldet.** Eine Verbindung ist dann nicht möglich. Melden Sie sich zuerst an diesem Computer an und klicken Sie dann auf **Verbinden**.

Ist unter Linux niemand am Bildschirm angemeldet, sehen Sie nach dem Verbinden den Anmeldebildschirm und können sich direkt dort anmelden. Nutzt der Anmeldebildschirm Wayland, braucht der Computer einen angeschlossenen und eingeschalteten Monitor oder einen HDMI-Dummy-Stecker. Fehlt beides, zeigt RustDesk `Login screen using Wayland is not supported`. Schließen Sie dann einen Monitor oder den Dummy-Stecker an und verbinden Sie sich erneut.

Läuft auf diesem Rechner bereits Ihr eigenes RustDesk, stoppt es beim Einschalten der Freigabe und läuft nach dem Ausschalten wieder.

## Einstellungen

Außer dem Freigabeschalter können die folgenden Einstellungen auf ihren Standardwerten bleiben:

| Einstellung                           | Ort                                                          | Wirkung                                                                                               |
| ------------------------------------- | ------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------- |
| **Desktop dieses Rechners freigeben** | Tab **Remotedesktop**                                        | Der Hauptschalter der Freigabe, bei neu beigetretenen Rechnern standardmäßig aus                      |
| **Platz-Passwort zurücksetzen**       | Tab **Remotedesktop**                                        | Wechselt das Passwort. Alle verbundenen Personen werden getrennt und klicken erneut auf **Verbinden** |
| **Passwort für Remotedesktop**        | Abschnitt **Vom Hub erzeugt** auf der Seite **Zugangsdaten** | Der Client holt es automatisch. Sie brauchen es nur, wenn Sie sich mit RustDesk von Hand anmelden     |
| **Codec**, **Qualität**               | **Konfigurieren** in dieser Zeile auf dem Smartphone         | Passen das Bild ab der nächsten Verbindung an                                                         |

![Die Seite Zugangsdaten, die Zeile Passwort für Remotedesktop rot markiert](/guide/en/deploy_remote_desktop_06_credentials.webp)

Sind auf diesem Rechner AnyDesk oder TeamViewer installiert, zeigt der Tab **Remotedesktop** zusätzlich deren ID. Daneben steht die Schaltfläche **Passwort für unbeaufsichtigten Zugriff festlegen**.

## Deinstallieren

Der Remotedesktop hat keine Schaltfläche zum Deinstallieren, weil RustDesk zusammen mit Neutrino Hub installiert wird. Er hat auch keine Daten, die erhalten bleiben müssten.

Nutzen Sie ihn nicht mehr, schalten Sie **Desktop dieses Rechners freigeben** aus und klicken Sie auf **Remotedesktop anwenden**. Das RustDesk von Neutrino Hub stoppt dann, und Ihr bisheriges RustDesk läuft wieder.

![Der Schalter ist ausgeschaltet, die Schaltfläche Remotedesktop anwenden rot markiert](/guide/en/deploy_remote_desktop_20_switch_off.webp)

Können Sie sich nicht verbinden, lesen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
