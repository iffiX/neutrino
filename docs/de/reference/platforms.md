---
description: "Hub, Agent und Client von Neutrino Hub laufen unter Linux, Windows und macOS, dazu kommen Clients für Android und iPhone. Diese Seite listet die Systeme jeder App."
---

# Unterstützte Plattformen

Jedes Paket von Neutrino Hub ist ein 64-Bit-Paket; 32-Bit-Versionen gibt es nicht. Hub, Agent und Client lassen sich unter Linux, Windows und macOS installieren. Auf dem Smartphone gibt es nur den Client.

## Hub, Agent, Client

Suchen Sie die Zeile Ihres Systems. Die letzten drei Spalten zeigen, welche Art von Installationspaket Sie herunterladen.

| System                                                                | Architektur   | Hub            | Agent          | Client                                                                  |
| --------------------------------------------------------------------- | ------------- | -------------- | -------------- | ----------------------------------------------------------------------- |
| Debian 12 oder neuer, Ubuntu 22.04 oder neuer, Raspberry Pi OS 64 Bit | x86-64, ARM64 | `.deb`         | `.deb`         | `.deb`                                                                  |
| RHEL-9-Familie (AlmaLinux, Rocky), Fedora                             | x86-64, ARM64 | `.rpm`         | `.rpm`         | `.rpm`                                                                  |
| Arch, EndeavourOS, Manjaro                                            | x86-64        | `.pkg.tar.zst` | `.pkg.tar.zst` | `.pkg.tar.zst`                                                          |
| Windows 10 1809 oder neuer, Windows 11                                | x86-64        | `.msi`         | `.msi`         | `.msi`                                                                  |
| macOS 13 oder neuer, Apple Silicon                                    | ARM64         | `.pkg`         | `.pkg`         | `.pkg`                                                                  |
| macOS 13 oder neuer, Intel                                            | x86-64        | `.pkg`         | `.pkg`         | `.pkg`                                                                  |
| Android 8.0 oder neuer                                                | arm64-v8a     | Keiner         | Keiner         | `.apk`                                                                  |
| iOS 16 oder neuer                                                     | arm64         | Keiner         | Keiner         | `.ipa`, unsigniert; Sie signieren die Datei vor der Installation selbst |

Die Linux-Pakete brauchen mindestens glibc 2.34. Für die RHEL-9-Familie muss EPEL aktiviert sein; das Installationsskript aktiviert es automatisch. Fedora braucht EPEL nicht. Unter Linux braucht der Client eine Desktop-Sitzung.

Für Windows gibt es nur x86-64, weil RustDesk keine ARM64-Version für Windows hat.

Ist die Einrichtung des Hubs abgeschlossen, wird auf demselben Rechner auch ein Agent installiert, unter Arch ebenso.

Die Dateien der Tabelle und `SHA256SUMS` erscheinen unter demselben Release-Tag.

## Konten, unter denen die Programme laufen

Hub und Agent laufen als Administrator, der Client läuft unter Ihrem eigenen Konto.

| Programm   | Linux             | macOS              | Windows           |
| ---------- | ----------------- | ------------------ | ----------------- |
| Hub, Agent | root              | root, LaunchDaemon | SYSTEM            |
| Client     | Ihr eigenes Konto | Ihr eigenes Konto  | Ihr eigenes Konto |

Der Agent hat kein Fenster. Auf dem Smartphone ist der Client die App selbst.

## Versionskompatibilität

Ein Hub der Version 0.7 nimmt Agenten und Clients der Versionen 0.6 und 0.7 an. Ein Client der Version 0.7 verbindet sich auch mit einem Hub der Version 0.6. Dort misst der Leistungstest nur den genutzten Pfad. Ein Hub der Version 0.6 lehnt einen Agenten der Version 0.7 ab. Aktualisieren Sie deshalb zuerst den Hub.

Ein Agent oder Client der Version 0.5 oder älter erhält von einem Hub der Version 0.7 keinerlei Antwort. Installieren Sie ihn neu und treten Sie dann mit einem neuen Link bei, siehe [Upgrade von 0.5](/de/hub/upgrade).

## Netzwerkmodi

Den Servermodus gibt es auf allen drei Systemen, Router und Seiten-Gateway nur unter Linux.

| Modus                                  | Linux | Windows | macOS |
| -------------------------------------- | ----- | ------- | ----- |
| Server                                 | Ja    | Ja      | Ja    |
| Router (einschließlich Ein-Arm-Router) | Ja    | Nein    | Nein  |
| Seiten-Gateway                         | Ja    | Nein    | Nein  |

Welche Ausgaben jeder Modus unterstützt, steht unter [Netzwerkmodi: Server, Router, Seiten-Gateway](/de/hub/network).

## Apps

Apps, die ein Rechner nicht ausführen kann, erscheinen im Dialog **Modul hinzufügen** grau.

| App                | Linux                                     | Windows                       | macOS                | Weitere Voraussetzungen                                                                                                   |
| ------------------ | ----------------------------------------- | ----------------------------- | -------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| Remotedesktop      | Ja                                        | Ja                            | Ja                   | Im Agent enthalten                                                                                                        |
| Dateifreigabe      | Die Familien Debian, RHEL und Arch        | Im System enthalten           | Im System enthalten  | Unter Linux Samba 4.15 oder neuer aus dem System                                                                          |
| Terminal           | Ja                                        | Ja                            | Ja                   | Im Agent enthalten                                                                                                        |
| SSH-Server         | amd64, arm64                              | amd64                         | Apple Silicon, Intel | Im Agent enthalten                                                                                                        |
| VS Code            | amd64, arm64                              | amd64                         | Apple Silicon, Intel | Sie müssen zuerst die Bedingungen von Microsoft akzeptieren; die Desktop-Version braucht einen Desktop                    |
| VSCodium           | amd64, arm64                              | amd64                         | Apple Silicon, Intel | Die Desktop-Version braucht einen Desktop                                                                                 |
| code-server        | amd64, arm64                              | Keine                         | Apple Silicon, Intel | Ab 0.7.8 veraltet, keine neuen Installationen                                                                             |
| Grok Build Desktop | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Gewöhnliches Programm, braucht einen Desktop; macOS 12 oder neuer                                                         |
| ZCode              | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Gewöhnliches Programm, braucht einen Desktop; macOS 13 oder neuer                                                         |
| OpenIDEA           | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Die Desktop-Version braucht einen Desktop; unter Windows ab OpenIDEA 0.1.63                                               |
| Gitea              | amd64, arm64                              | amd64                         | Apple Silicon, Intel | Unter Windows und macOS installieren Sie git 2.0 oder neuer selbst                                                        |
| CloudCLI           | amd64, arm64                              | amd64                         | Apple Silicon, Intel | Bringt Claude Code mit; empfohlen ist, unter **AI-Tools nutzen das Gateway des Hubs** die Zeile Claude Code einzuschalten |
| Codeg              | amd64, arm64                              | amd64                         | Apple Silicon, Intel |                                                                                                                           |
| DeepSeek Harness   | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | macOS 13.5 oder neuer                                                                                                     |
| CodeBuddy Code     | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | macOS 13.5 oder neuer                                                                                                     |
| Kimi Code          | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel |                                                                                                                           |
| Hermes WebUI       | Jedes System, auf dem **Container** läuft | amd64                         | Apple Silicon, Intel | Braucht **Container**, empfohlen 1 GiB Arbeitsspeicher                                                                    |
| Ayakaleaf          | Jedes System, auf dem **Container** läuft | amd64                         | Apple Silicon, Intel | Braucht **Container**, empfohlen 3 GiB Arbeitsspeicher                                                                    |
| AstrBot            | Jedes System, auf dem **Container** läuft | amd64                         | Apple Silicon, Intel | Braucht **Container**, empfohlen 1 GiB Arbeitsspeicher                                                                    |
| SiYuan             | amd64, arm64                              | amd64                         | Apple Silicon, Intel |                                                                                                                           |
| Claude Code        | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Gewöhnliches Programm, läuft im Terminal                                                                                  |
| Codex              | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Gewöhnliches Programm, läuft im Terminal                                                                                  |
| OpenCode           | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Gewöhnliches Programm, läuft im Terminal                                                                                  |
| Grok Build         | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Gewöhnliches Programm, läuft im Terminal; macOS 13.5 oder neuer                                                           |
| MiniMax Code       | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Gewöhnliches Programm, läuft im Terminal; macOS 13.5 oder neuer                                                           |
| Qoder CLI          | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Gewöhnliches Programm, läuft im Terminal; macOS 13.5 oder neuer                                                           |
| Copilot CLI        | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Gewöhnliches Programm, läuft im Terminal                                                                                  |
| Gemini CLI         | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Gewöhnliches Programm, läuft im Terminal; macOS 13.5 oder neuer                                                           |
| pi                 | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Gewöhnliches Programm, läuft im Terminal                                                                                  |
| Antigravity CLI    | amd64, arm64                              | amd64, arm64                  | Apple Silicon, Intel | Gewöhnliches Programm, läuft im Terminal                                                                                  |
| Ollama             | amd64, arm64                              | amd64                         | Apple Silicon, Intel | Unter Linux wird zstd aus dem System automatisch installiert; macOS 14 oder neuer                                         |
| ComfyUI            | amd64, arm64                              | amd64                         | Apple Silicon        | macOS 14 oder neuer                                                                                                       |
| Container          | Die Familien Debian, RHEL und Arch        | amd64, Build 19041 oder neuer | 13 oder neuer        | Unter Linux Podman 3.4 oder neuer aus dem System                                                                          |

Linux-Systeme außerhalb dieser drei Familien, zum Beispiel Alpine, haben keine Container. Deshalb laufen dort auch Hermes WebUI, Ayakaleaf und AstrBot nicht.

Container unter Windows sind nur auf Build 26100 getestet. 19041 ist der niedrigste Build, den das Installationspaket annimmt.

**AI-Tools nutzen das Gateway des Hubs** verwendet cc-switch. cc-switch unterstützt Linux und Windows auf amd64 und arm64 sowie macOS auf Apple Silicon und Intel.
