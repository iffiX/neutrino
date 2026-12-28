---
description: "Neutrino Hub bietet Clients für Windows, macOS, Linux, Android und iPhone. Nach der Installation treten Sie per QR-Code dem Hub bei und öffnen die Apps und Dateien auf Ihrem Rechner zu Hause."
---

# Client installieren

Um die Apps und Dateien auf Ihren Rechnern zu nutzen, installieren Sie den Client auf Ihrem Smartphone oder Computer.

Auf dem Smartphone ist der Client eine App namens **Neutrino**. Auf dem Computer ist er ein Fensterprogramm namens **Neutrino Client**. Installieren Sie ihn auf jedem Gerät, das Sie nutzen möchten. Danach lassen Sie das Gerät dem Hub beitreten, siehe [Dem Hub beitreten](/de/access/join).

## Unterstützte Systeme

| Gerät            | Systemvoraussetzung                                                                                   | Erste Version von Neutrino Hub |
| ---------------- | ----------------------------------------------------------------------------------------------------- | ------------------------------ |
| Linux-Computer   | Debian 12, Ubuntu 22.04, Fedora, RHEL 9 oder AlmaLinux 9 mit Desktop oder neuer; Arch-basiert (amd64) | 0.2.0                          |
| Windows-Computer | Windows 10 1809 oder neuer, amd64                                                                     | 0.2.0                          |
| Mac              | macOS 13 oder neuer, Apple Silicon oder Intel                                                         | 0.2.0                          |
| Android          | Android 8.0 oder neuer, 64-Bit-ARM                                                                    | 0.5.0                          |
| iPhone           | iOS 16 oder neuer                                                                                     | 0.6.0                          |

## Auf einem Android-Smartphone installieren

Scannen Sie den Code mit der Kamera des Smartphones oder mit WeChat, laden Sie die App herunter und installieren Sie sie.

![QR-Code der Downloadseite des Android-Clients](/home/qr_app.svg)

## Auf einem iPhone installieren

Die iPhone-App gibt es als Datei `.ipa` außerhalb von App Store und TestFlight. Sie laden die Datei herunter, signieren sie mit Ihrer eigenen Apple-ID und installieren sie. Die Schritte stehen unter [iOS-App](/de/access/ios).

## Auf einem Computer installieren

1. Öffnen Sie ein Terminal. Unter Linux öffnen Sie das Programm Terminal, unter macOS das Terminal unter Dienstprogramme im Ordner Programme. Unter Windows suchen Sie im Startmenü nach PowerShell und öffnen das Programm.

   Führen Sie die folgenden Befehle mit Ihrem normalen Benutzerkonto aus, ohne root und ohne `sudo`.

1. Kopieren Sie den Befehl für Ihr System, fügen Sie ihn ins Terminal ein und drücken Sie die Eingabetaste. Alle vier Befehle installieren denselben Client, und das Skript lädt von der schnelleren Website herunter. In Festlandchina wählen Sie einen Befehl von CNB, der das Skript schneller lädt.

   ::: code-group

   ```bash [Linux, macOS]
   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- client
   ```

   ```powershell [Windows]
   & ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) client
   ```

   ```bash [CNB, Linux und macOS]
   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh -s -- client
   ```

   ```powershell [CNB, Windows]
   & ([scriptblock]::Create((irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1))) client
   ```

   :::

1. Fordert das Skript Administratorrechte an, erteilen Sie diese einmal. Unter Linux und macOS geben Sie bei der Abfrage das Anmeldepasswort dieses Computers ein und drücken die Eingabetaste. Beim Tippen zeigt das Terminal keine Zeichen. Unter Windows klicken Sie im Berechtigungsdialog auf **Ja**.

1. Warten Sie, bis das Skript fertig ist. Zeigt das Terminal zuletzt `Installed` und in der nächsten Zeile den Hinweis zum Beitritt zu einem Hub, ist die Installation abgeschlossen.

   ```text
   neutrino-client_0.7.6_amd64.deb matches its SHA256SUMS line
   Installing neutrino-client_0.7.6_amd64.deb
   ...
   Installed neutrino-client_0.7.6_amd64.deb
   Next, join this computer to a hub: nclient hub join '<client link from the hub's Clients page>'
   ```

1. Öffnen Sie den Client. Sie finden **Neutrino Client** im Anwendungsmenü oder im Startmenü, oder Sie führen `nclient gui` aus. Das Fenster öffnet sich mit der Seite **Hubs**. Oben steht **Noch keinem Hub beigetreten**, darunter ist ein Eingabefeld zum Einfügen eines Links.

   ![Das Fenster des Clients mit Noch keinem Hub beigetreten, das Eingabefeld rot markiert](/guide/en/access_install_client_02_empty.webp)

Der Client hat ein Symbol im Infobereich. Nach dem Schließen des Fensters läuft der Client weiter. Um den Client ganz zu beenden, klicken Sie im Menü des Symbols auf **Beenden**.

## Ohne Skript installieren

Möchten Sie kein Skript ausführen, laden Sie ein Paket von der Release-Seite herunter. Der Dateiname beginnt mit `neutrino-client`, die Endung ist `.deb`, `.rpm`, `.pkg.tar.zst`, `.pkg` oder `.msi`. Wählen Sie die Datei für Ihr System.

Installieren Sie das Paket nach dem Herunterladen passend zu Ihrem System. Setzen Sie dabei den heruntergeladenen Dateinamen für `<file>` ein:

- **Debian-basiert:** Führen Sie `sudo apt install ./<file>` aus.
- **RHEL-basiert:** Führen Sie `sudo dnf install ./<file>` aus.
- **Arch-basiert:** Führen Sie `sudo pacman -U <file>` aus.
- **macOS und Windows:** Öffnen Sie die Datei.

## Aktualisieren

Die Clients für Computer und Android aktualisieren sich selbst über die Seite **Einstellungen**, siehe [Einstellungen des Desktop-Clients](/de/access/desktop#einstellungen). Nach einem Upgrade des Hubs kann die Zeile dieses Hubs im Client **Version zu alt · Client aktualisieren** zeigen. Aktualisieren Sie dann über **Einstellungen** oder führen Sie den Installationsbefehl erneut aus. Sie können auch das neue Paket herunterladen und über die alte Version installieren.

Unter Android laden Sie die neue APK herunter und öffnen sie zur Installation. Auf dem iPhone signieren Sie die neue `.ipa` und installieren sie. Sie bleiben allen Hubs beigetreten und treten nicht erneut bei.

Für ein Upgrade von 0.5 gelten andere Schritte, siehe [Upgrade von 0.5](/de/hub/upgrade).
