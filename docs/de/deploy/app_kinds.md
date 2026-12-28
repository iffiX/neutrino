---
description: "Neutrino Hub kennzeichnet jede App mit Quelle, Art und Funktionen. Sie zeigen, wer sie installiert und aktualisiert, wie viele Instanzen laufen und wo Sie sie nutzen."
---

# Quellen und Arten von Apps

Quelle, Art und Funktion einer App sind die Markierungen, die das Panel auf jedem Modul-Tab zeigt. Die Quelle sagt, wer diese Software installiert, aktualisiert und deinstalliert. Die Art sagt, wie viele Instanzen laufen und unter wessen Identität. Die Funktion sagt, wo Sie die App nutzen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Klicken Sie auf der Rechnerseite unter **Modulkonfiguration** auf ein Modul. Die Markierungen stehen auf dem Tab hinter dem Titel und vor dem Laufzustand. Im folgenden Bild zeigt **Terminal** die Markierungen **Integriert** und **Kontodienst**. Terminal hat keine Funktionsmarkierung.

![Die Modulkonfiguration auf der Rechnerseite, hinter dem Titel des Tabs Terminal zwei kleine Markierungen](/guide/en/deploy_app_kinds_00_page.webp "Modulkonfiguration")
![Der Titel des Tabs Terminal, Integriert rot markiert, danach Kontodienst und der Laufzustand](/guide/en/deploy_app_kinds_01_chips.webp "Quelle und Art")

Die Module unter **Modulkonfiguration** stehen in fester Reihenfolge. Zuerst kommen Terminal, SSH-Server, Remotedesktop, Dateifreigabe, Gitea, Ollama und ComfyUI. Danach folgen die Editoren: VS Code, VSCodium, code-server, Grok Build Desktop, ZCode und OpenIDEA. Auf sie folgen CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code und Kimi Code, dann die Befehlszeilenprogramme: Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi und Antigravity CLI. Am Ende stehen SiYuan, Container, Hermes WebUI, Ayakaleaf und AstrBot.

## Quelle

| Quelle             | Bedeutung                                                                                                                                                                    | Module                                                                                                                                                                                                                                                                                                                |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Integriert**     | Wird mit dem Agenten installiert und vom Agenten verwaltet                                                                                                                   | Terminal, SSH-Server, Remotedesktop                                                                                                                                                                                                                                                                                   |
| **System**         | Wird vom Betriebssystem verwaltet: über den Paketmanager des Systems installiert oder ein Dienst, der zum System gehört. Was Sie bereits installiert hatten, zählt auch dazu | Dateifreigabe; Container unter Linux                                                                                                                                                                                                                                                                                  |
| **Externe Quelle** | Der Hub lädt die Software beim Herausgeber herunter und legt die Version fest                                                                                                | Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, Grok Build Desktop, ZCode, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, SiYuan; Container unter Windows und macOS |
| **Container**      | Ein Image, das Podman im Modul Container herunterlädt                                                                                                                        | Hermes WebUI, Ayakaleaf, AstrBot                                                                                                                                                                                                                                                                                      |

Software mit der Quelle **System** aktualisiert und deinstalliert der Paketmanager des Systems, egal ob Neutrino Hub sie installiert hat.

Hat der Rechner bereits gleichnamige Software, die Sie selbst installiert haben, übernimmt Neutrino Hub sie. Eine eigene Quelle gibt es dafür nicht. Beim Beitritt des Rechners liest der Agent diese Software nur und lässt ihre Dateien und Dienste unverändert. Erst wenn Sie zum ersten Mal eine Schaltfläche dieses Moduls anklicken, beginnt der Agent, sie zu verwalten.

Ausnahmen sind die Apps der Art **Programm** sowie CodeBuddy Code und Kimi Code. Das Modul installiert für sie immer eine eigene Kopie und stellt ihren Befehl an den Anfang des PATH der aktivierten Konten. Ihre eigene Kopie bleibt unberührt, siehe [Claude Code](/de/deploy/claude_code).

Auch Ollama verhält sich anders, wenn Sie die offizielle App unter Windows oder macOS selbst installiert haben. Nach der Installation des Moduls Ollama stoppt der Hub diese App und schaltet ihren Start bei der Anmeldung ab. Das gilt, bis Sie das Modul deinstallieren, siehe [Ollama](/de/deploy/ollama).

Haben Sie unter Windows VSCodium, OpenIDEA oder Grok Build Desktop selbst für den ganzen Computer installiert, gehört diese Kopie weiter Ihnen. Das Modul installiert keine eigene Kopie und nutzt Ihre, deren Version dann festgelegt ist. **Andere Version installieren…** listet nur diese eine Version, und das automatische Update überspringt sie. Bei der Deinstallation des Moduls bleibt Ihre Kopie erhalten.

## Art

| Art              | Bedeutung                                                                                                                                                                   | Module                                                                                                                                     |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| **Systemdienst** | Eine Instanz für den ganzen Rechner. Läuft unter dem eigenen Dienstkonto des Moduls, als root oder SYSTEM oder in einem Container                                           | Remotedesktop, Dateifreigabe, Container, Ollama, ComfyUI, Gitea, Hermes WebUI, Ayakaleaf, AstrBot                                          |
| **Kontodienst**  | Eine Instanz pro aktiviertem Konto, unter der Identität dieses Kontos                                                                                                       | Terminal, SSH-Server, VS Code, VSCodium, code-server, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, SiYuan       |
| **Programm**     | Hat weder Starten noch Stoppen. Läuft nur, wenn Sie es ausführen, und unter Ihrer Identität. Es ist ein Befehlszeilenprogramm, ein Desktop-Programm mit Fenster oder beides | Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Grok Build Desktop, ZCode |

Terminal, SSH-Server und Remotedesktop führt der Agent aus. Ihre Tabs haben deshalb keine Schaltfläche **Starten**, zeigen aber trotzdem ihre Art.

## Funktion

Die Funktionsmarkierung sagt, wo Sie die App nutzen. Eine Markierung nennt alle zutreffenden Punkte in fester Reihenfolge: **Befehlszeile** · **Netzwerk-App** · **Desktop**. Trifft keiner zu, zeigt die App diese Markierung nicht.

| Funktion         | Bedeutung                                                                                                                              | Module                                                                                                                                                                   |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Befehlszeile** | Das Modul nimmt seinen Befehl in den PATH jedes aktivierten Kontos auf. Sie führen ihn im Terminal aus                                 | Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, CodeBuddy Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Kimi Code                               |
| **Netzwerk-App** | Das Modul veröffentlicht einen HTTP-, HTTPS-, TCP- oder UDP-Eintrag. Der Client öffnet ihn über Neutrino Hub oder verbindet sich damit | Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, SiYuan, Hermes WebUI, Ayakaleaf, AstrBot |
| **Desktop**      | Das Modul installiert ein Programm mit Fenster und legt eine Verknüpfung im Anwendungsmenü des Systems an                              | VS Code, VSCodium, OpenIDEA, Grok Build Desktop, ZCode                                                                                                                   |

Terminal, SSH-Server, Remotedesktop, Dateifreigabe und Container haben keine Funktionsmarkierung. Sie haben im Client jeweils eine eigene Seite und gelten nicht als Netzwerk-Apps.

Ein Desktop-Programm lässt sich nur auf einem Rechner mit Desktop installieren. Auf einem Linux-Server ohne Desktop installieren VS Code, VSCodium und OpenIDEA nur ihren Webteil, und Grok Build Desktop und ZCode lassen sich nicht installieren.

## Komponenten

VS Code, VSCodium und OpenIDEA haben je zwei Komponenten: **Webdienst** und die Desktop-Version. Diese heißt bei VS Code und VSCodium **Desktop-App** und bei OpenIDEA **OpenIDEA Desktop**. Auf dem Modul-Tab steht hinter **Automatisches Update** ein Kästchen für jede Komponente. Bei der ersten Installation sind alle Komponenten angehakt, die der Rechner installieren kann.

- Wenn Sie eine Komponente anhaken, installiert der Agent sie nach. Die andere, bereits installierte Komponente bleibt unberührt.
- Wenn Sie den Haken bei einer Komponente entfernen, deinstalliert der Agent sie. Die andere Komponente läuft weiter. Mindestens eine Komponente bleibt angehakt.
- Komponenten, die der Rechner nicht installieren kann, haben ein graues Kästchen.
- Ohne Haken bei **Webdienst** werden alle Konten unter **Aktivierte Konten** grau und lassen sich nicht anhaken. Es gibt dann keine Webseite für die Konten.

## Ohne Prüfsumme

Die Markierung **Ohne Prüfsumme** auf einem Tab bedeutet, dass der Herausgeber keine Prüfsumme für die Installationsdatei angibt. Der Agent kann deshalb nicht prüfen, ob die heruntergeladene Datei die des Herausgebers ist. Grok Build Desktop ist das einzige Modul mit dieser Markierung.

## Veraltet

**Veraltet** ist eine gelbe Markierung an einem Modul, das Neutrino Hub nicht mehr pflegt. code-server ist das einzige solche Modul: Ab 0.7.8 ersetzt VSCodium es. Die Markierung erscheint an drei Stellen:

- Im Dialog Modul hinzufügen oben rechts auf der Modulkarte, links vom Laufzustand.
- In der Liste unter **Modulkonfiguration** als Warnsymbol links vom Punkt des Laufzustands.
- Auf dem Modul-Tab links vom Laufzustand.

Eine bereits installierte Kopie läuft weiter und lässt sich starten, stoppen und deinstallieren. Neutrino Hub deinstalliert sie nie von sich aus. Eine neue Installation, ein Versionswechsel, das automatische Update, eine Änderung der Komponenten und ein neu aktiviertes Konto werden alle abgelehnt.

## Nur Upgrade

Die Tabs von Gitea, Ayakaleaf, AstrBot, Codeg, CloudCLI, OpenCode und DeepSeek Harness zeigen eine dritte Markierung, **Nur Upgrade**. Die Daten dieser Apps lassen sich nach einem Upgrade nicht auf eine ältere Version zurückführen. Deshalb sind in der Liste von **Andere Version installieren…** Versionen, die älter als die installierte sind, grau und nicht wählbar.

## Typen von Installationsdateien

Der Agent legt Software je nach Typ ihrer Installationsdatei ab. Das Panel zeigt diese Typen nicht an.

| Art                    | Dateiformat                                       | Was der Agent tut                                                                                                                                                                                      | Module                                                                                                                                                                                                                                                             |
| ---------------------- | ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Archiv                 | `tar_gz`, `zip`; unter Linux `tar_zst` von Ollama | Entpackt in den Programmordner des Moduls und setzt ihn schreibgeschützt. `tar_zst` von Ollama unter Linux entpackt das zstd des Systems                                                               | VS Code, VSCodium, code-server, der Webdienst von OpenIDEA, der Server von Codeg, SiYuan unter Linux, Ollama, Claude Code, Codex, OpenCode, Kimi Code, Copilot CLI, Gemini CLI, pi, Antigravity CLI sowie das mitgelieferte Node.js der Apps, die Node.js brauchen |
| Installationspaket     | `msi` und `inno` unter Windows, `pkg` unter macOS | Legt das Paket in den Programmordner des Moduls und übergibt es dem Installationsprogramm des Systems zur stillen Installation. Bei der Deinstallation läuft das mitgelieferte Deinstallationsprogramm | die Desktop-App von VSCodium, OpenIDEA Desktop und Grok Build Desktop unter Windows; Container unter Windows und macOS                                                                                                                                             |
| Datenträgerabbild      | `dmg` unter macOS, `nsis` unter Windows           | Entnimmt das Programm, kopiert es in den Programmordner des Moduls und setzt es schreibgeschützt. Das Programm im Abbild läuft nicht                                                                   | OpenIDEA Desktop, Grok Build Desktop und ZCode unter macOS; ZCode unter Windows; SiYuan unter Windows und macOS                                                                                                                                                    |
| VM-Image               | `tar_zst`, `raw_zst`                              | Der Hub lädt es herunter und legt es unverändert in den Programmordner des Moduls. Podman erzeugt daraus die virtuelle Maschine                                                                        | Container unter Windows und macOS                                                                                                                                                                                                                                  |
| Container-Image        | `image`                                           | Podman auf dem Rechner lädt es aus der Registry                                                                                                                                                        | Hermes WebUI, Ayakaleaf, AstrBot                                                                                                                                                                                                                                   |
| Einzelne Programmdatei | `binary`; `appimage` unter Linux                  | Behält die Originaldatei des Herausgebers und setzt das Ausführungsrecht. Ein AppImage entpackt sich beim Start selbst in einen temporären Ordner und braucht keine FUSE-Unterstützung des Systems     | Gitea; OpenIDEA Desktop, Grok Build Desktop und ZCode unter Linux                                                                                                                                                                                                  |
| npm-Paket              | `npm`                                             | npm installiert es unter der Identität des Kontos in den Datenordner des Kontos                                                                                                                        | CloudCLI, DeepSeek Harness, CodeBuddy Code, Grok Build, MiniMax Code, Qoder CLI                                                                                                                                                                                    |

Den Webdienst von OpenIDEA bereitet der Hub selbst vor. Er entnimmt Server und Web-Frontend aus den Release-Dateien und packt sie in ein Archiv für den Agenten. Das geschieht einmal pro Version. Die erste Installation dauert deshalb etwa zehn Sekunden länger.

## Installationsorte

Programmordner des Moduls und Datenordner des Kontos liegen auf den einzelnen Systemen an diesen Orten, wobei `<module>` der Name des Moduls ist:

| Ordner                 | Linux                                     | macOS                                                         | Windows                                        |
| ---------------------- | ----------------------------------------- | ------------------------------------------------------------- | ---------------------------------------------- |
| Programmordner         | `/var/lib/neutrino/agent/<module>/`       | `/Library/Application Support/Neutrino/agent/state/<module>/` | `%ProgramData%\Neutrino\agent\state\<module>\` |
| Datenordner des Kontos | `~/.local/share/neutrino/agent/<module>/` | `~/Library/Application Support/Neutrino/agent/<module>/`      | `%LOCALAPPDATA%\Neutrino\agent\<module>\`      |

Einige Typen nutzen andere Orte:

- **Einzelne Programmdatei:** Gitea liegt unter Linux in `/usr/local/bin/`, unter macOS und Windows im Programmordner des Moduls. Ein AppImage liegt im Programmordner des Moduls. Eine neue Version ersetzt die alte Datei vollständig.
- **Container-Image:** Liegt im eigenen Speicher von Podman, nicht im Programmordner des Moduls. Unter Linux ist das der Speicher von root, unter Windows und macOS der Speicher in der virtuellen Maschine von Podman.
- **Programm:** Das Programm liegt im Programmordner des Moduls. Ausnahmen sind Grok Build, MiniMax Code und Qoder CLI, die npm in den Datenordner jedes Kontos installiert. Der Agent stellt den Ordner des Programms an den Anfang des PATH der aktivierten Konten, siehe den Abschnitt „Einstellungen“ unter [Claude Code](/de/deploy/claude_code).
- **Installationspaket:** Das Installationsprogramm des Systems legt das Programm an seinem eigenen Ort ab. Podman liegt unter Windows in `C:\Program Files\Podman\` und unter macOS in `/opt/podman/`. Die übrigen liegen unter Windows hier: VSCodium in `C:\Program Files\VSCodium\`, OpenIDEA in `C:\Program Files\OpenIDEA\`, Grok Build Desktop in `C:\Program Files\cursor\`.
- **Verknüpfungen von Desktop-Programmen:** Unter Linux im Anwendungsmenü des Systems, unter macOS im Ordner „Programme“, unter Windows im Startmenü, das jedes Konto sieht. Die Verknüpfung zeigt auf das Programm im Programmordner des Moduls.

Die Schritte zur Installation auf einem Rechner stehen unter [Eine App auf einem Rechner installieren](/de/deploy/on_a_machine).
