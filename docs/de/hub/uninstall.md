---
description: "Neutrino Hub deinstalliert eine einzelne App oder sich selbst vollständig. Diese Seite nennt, welche Daten bleiben, welche gelöscht werden, und jeden Schritt."
---

# Deinstallation

Sie können eine einzelne App deinstallieren oder Neutrino Hub vollständig entfernen:

- Eine einzelne App deinstallieren Sie im Panel.
- Um Neutrino Hub vollständig zu deinstallieren, deinstallieren Sie nacheinander die Clients, die Agenten und den Hub.

## Eine App deinstallieren

Öffnen Sie die Rechnerseite, wählen Sie unter **Modulkonfiguration** den Tab der App und klicken Sie auf **Deinstallieren**. Der Dialog nennt, ob die Daten bleiben oder gelöscht werden. Öffnen Sie die Rechnerseite, klicken Sie unter **Modulkonfiguration** auf den Tab der App und dann auf **Deinstallieren**.

![Die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_on_a_machine_39_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_on_a_machine_40_uninstall_dialog.webp "Lesen, dann auf Deinstallieren klicken")

Die meisten Apps behalten ihre Daten. Bei Ayakaleaf, Hermes WebUI und AstrBot ist das anders. Dort nennt roter Text im Dialog, dass die Daten gelöscht werden und sich nicht wiederherstellen lassen. Kopieren Sie die Daten, die Sie behalten möchten, vorher heraus.

![Der rote Text im Dialog zum Deinstallieren von Ayakaleaf](/guide/en/deploy_ayakaleaf_51_uninstall_dialog.webp)

## Neutrino Hub vollständig deinstallieren

Gehen Sie in dieser Reihenfolge vor: Clients, Agenten, Hub.

### Schritt 1: Clients

Öffnen Sie auf jedem Gerät im Client die Seite **Hubs** und klicken Sie auf **Verlassen**. Die Schaltfläche wird zu **Zum Verlassen erneut drücken**, und erst der zweite Klick wirkt. Deinstallieren Sie dann das Programm, siehe [Programme deinstallieren](#programme-deinstallieren). Unter Android und iOS löschen Sie die App.

![Die Seite Hubs, die Schaltfläche Verlassen rot markiert](/guide/en/hub_uninstall_01_leave.webp "Auf Verlassen klicken")
![Die Schaltfläche zeigt jetzt Zum Verlassen erneut drücken](/guide/en/hub_uninstall_01b_leave_armed.webp "Noch einmal klicken")

Erreicht der Client den Hub nicht, klicken Sie im Panel auf der Seite **Clients** in seiner Zeile auf **Löschen**. Über die Befehlszeile verlassen Sie den Hub mit `nclient hub leave <hub>`. Dabei ist `<hub>` der Name des Hubs oder seine Nummer in `nclient hub list`.

### Schritt 2: Agenten

Klicken Sie im Panel auf der Seite **Agents** in der Zeile jedes Rechners auf **Entfernen**. Klicken Sie im Dialog noch einmal auf **Entfernen**. Deinstallieren Sie dann das Programm auf diesem Computer. Über die Befehlszeile verlassen Sie den Hub mit `sudo nagent leave`.

![Die Schaltfläche Entfernen der Zeile rot markiert](/guide/en/hub_uninstall_02_forget.webp)

### Schritt 3: Hub

Möchten Sie eine Sicherung behalten, klicken Sie zuerst auf der Seite **Einstellungen** auf **Sicherung herunterladen** und notieren Sie die Tresor-Passphrase. Deinstallieren Sie dann das Programm. Den Agent auf diesem Computer deinstallieren Sie getrennt.

![Der Abschnitt Konfigurationsarchiv, die Schaltfläche Sicherung herunterladen rot markiert](/guide/en/hub_uninstall_03_backup.webp)

Ihre Dateien, die Repositorys von Gitea und die Daten der Container bleiben auf dem Computer.

## Programme deinstallieren

Die Pakete heißen `neutrino-hub`, `neutrino-agent` und `neutrino-client`. In der folgenden Tabelle steht `<package-name>` für einen dieser Namen.

| System         | So deinstallieren Sie                                                                                                  |
| -------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Debian-basiert | `sudo apt remove <package-name>`, Konfiguration und Zustand bleiben                                                    |
| RHEL-basiert   | `sudo dnf remove <package-name>`, Konfiguration und Zustand bleiben                                                    |
| Arch-basiert   | `sudo pacman -R <package-name>`, Konfiguration und Zustand bleiben                                                     |
| Windows        | In den Systemeinstellungen unter **Apps** **Neutrino Hub**, **Neutrino Agent** oder **Neutrino Client** deinstallieren |
| macOS          | Es gibt kein Deinstallationsprogramm. Führen Sie die passenden Befehle im folgenden Abschnitt zu macOS aus             |

Auf Debian-basierten Systemen löscht `sudo apt purge <package-name>` auch Konfiguration und Zustand. Damit wird auch der Tresor des Hubs gelöscht, und nur eine Sicherung stellt ihn wieder her.

Wählen Sie beim Deinstallieren des Clients unter Windows **Keep my configuration**, damit die beigetretenen Hubs erhalten bleiben.

Das Installationsskript kann auch deinstallieren. Unter macOS und Linux führen Sie aus:

```sh
curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- --uninstall
```

Unter Windows führen Sie aus:

```powershell
& ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) -Uninstall
```

Das Skript listet die Neutrino-Hub-Programme dieses Systems auf und stellt Ihnen eine Frage. Dann deinstalliert es sie in der Reihenfolge Client, Agent, Hub und behält jede Konfiguration. Hängen Sie `hub`, `agent` oder `client` an, um nur diesen Teil zu deinstallieren, und `--yes` (`-Yes` unter Windows), um die Frage zu überspringen.

## Deinstallation unter macOS

Zum Deinstallieren des Hubs führen Sie zuerst `sudo nhub reset network` und dann die folgenden Befehle aus.

```bash
sudo launchctl bootout system/com.neutrino.hub
sudo rm -rf "/Library/Application Support/Neutrino/hub/app" "/Applications/Neutrino Hub.app"
sudo rm -f /Library/LaunchDaemons/com.neutrino.hub.plist /usr/local/bin/nhub
```

Zum Deinstallieren des Agenten führen Sie die folgenden Befehle aus.

```bash
sudo nagent service uninstall
sudo rm -rf "/Library/Application Support/Neutrino/agent" /Library/Logs/Neutrino/agent
```

Zum Deinstallieren des Clients führen Sie die folgenden Befehle aus.

```bash
sudo launchctl bootout system/com.neutrino.client.daemon
sudo rm -f /Library/LaunchDaemons/com.neutrino.client.*.plist /usr/local/bin/nclient
sudo rm -rf "/Applications/Neutrino Client.app"
```

## Was jede Deinstallation entfernt

Beim Deinstallieren des Hubs gibt das Deinstallationsskript des Pakets zuerst das Netzwerk an das System zurück. Danach löscht es das Programm.

Beim Deinstallieren löscht der Agent die Dienste und geplanten Aufgaben, die Apps angelegt haben. Er stellt die AI-Tools auf ihre eigenen Einstellungen zurück und schaltet die Desktopfreigabe aus. Freigaben und Konten bleiben, der SMB-Dienst des Systems stellt sie weiter bereit. Auch Repositorys, die Daten in den Konten und die Daten der Container bleiben.

Claude Code in Ihrem Konto, seine Sitzungen und Ihre Dateien bleiben unberührt.

Auf einem System mit eingeschaltetem SELinux hat die Dateifreigabe den Systemschalter `samba_export_all_rw` eingeschaltet. Nach `sudo nagent service uninstall` bleibt er eingeschaltet. Zum Ausschalten führen Sie den folgenden Befehl aus.

```bash
sudo setsebool -P samba_export_all_rw off
```

## Zustand nach der Installation wiederherstellen

Um nur den Zustand direkt nach der Installation wiederherzustellen, führen Sie einen der folgenden Befehle aus. Jeder zeigt zuerst die Abfrage `[y/N]`, und `--yes` überspringt sie. Unter Windows nutzen Sie eine PowerShell als Administrator und lassen `sudo` weg.

- `sudo nhub reset network` gibt das Netzwerk an diesen Computer zurück und stoppt das Panel. Die Konfiguration bleibt unverändert.
- `sudo nhub reset all` setzt die Konfiguration auf die Beispiele zurück und löscht den Tresorschlüssel, den Hub-Schlüssel und das Zertifikat des Panels. Er stoppt auch die Dienste. Richten Sie danach alles mit `sudo nhub setup` neu ein. Alle Geräte müssen mit neuen Links erneut beitreten.

## Was nach der Deinstallation bleibt

Brauchen Sie diese Daten nicht mehr, löschen Sie sie von Hand. In der Tabelle steht `<part>` für `hub`, `agent` oder `client`.

| Inhalt                               | Linux                           | macOS                                                 | Windows                                 |
| ------------------------------------ | ------------------------------- | ----------------------------------------------------- | --------------------------------------- |
| Konfiguration                        | `/etc/neutrino/<part>`          | `/Library/Application Support/Neutrino/<part>/config` | `C:\ProgramData\Neutrino\<part>\config` |
| Zustand                              | `/var/lib/neutrino/<part>`      | `/Library/Application Support/Neutrino/<part>/state`  | `C:\ProgramData\Neutrino\<part>\state`  |
| Protokolle                           | `/var/log/neutrino/<part>`      | `/Library/Logs/Neutrino/<part>`                       | `C:\ProgramData\Neutrino\<part>\log`    |
| Client-Konfiguration jedes Kontos    | `~/.config/neutrino/client`     | `~/Library/Application Support/Neutrino/client`       | `%APPDATA%\Neutrino\client`             |
| Daten von CloudCLI, Codeg und SiYuan | `~/.local/share/neutrino/agent` | `~/Library/Application Support/Neutrino/agent`        | `%LOCALAPPDATA%\Neutrino\agent`         |

Unter Windows prüft das Installationsprogramm die Ordner unter `C:\ProgramData\Neutrino`. Hat ein anderes Konto einen Ordner angelegt oder ist er ein symbolischer Link, benennt das Installationsprogramm ihn um. Danach legt es den Ordner neu an. Eine Verzeichnisverbindung (junction) kann diese Ordner deshalb nicht auf ein anderes Laufwerk verlegen.
