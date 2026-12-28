---
description: "Neutrino Hub öffnet mit dem Befehl nclient Apps, Terminals, SSH, Dateien und Remotedesktops in der Befehlszeile von Windows, macOS oder Linux. Das funktioniert auch in Skripten."
---

# Befehl nclient-Befehle

`nclient` ist das Befehlszeilenprogramm des Clients. Alles, was Sie im Fenster tun können, erledigen Sie damit auch im Terminal und in Skripten.

`nclient` wird mit dem Client installiert; auf dem Smartphone gibt es ihn nicht. Er läuft unter Ihrem eigenen Konto. Mit `sudo` gibt er `root_refused` zurück.

Außer `nclient gui` setzt jeder Befehl voraus, dass der Client läuft. Läuft der Client nicht, gibt der Befehl 1 und `client_not_running` zurück, und `nclient gui` öffnet den Client. Öffnen Sie den Client dann zuerst mit `nclient gui`. Hilfe und Meldungen sind immer auf Englisch, gleich in welcher Sprache das Fenster des Clients erscheint. Die folgenden Ausgaben stammen aus echten Aufrufen auf einem Rechner namens `my-computer`.

Jede Befehlsebene gibt mit `-h` ihre Hilfe aus, zum Beispiel:

```bash
nclient settings -h
```

```text
Usage: nclient settings <command> [arguments]

The client's own settings, the same as the Settings page.

  show         every setting and its value
  set          change one

Example: nclient settings set language zh-CN
```

## Globale Optionen

Diese Optionen stehen vor dem Unterbefehl.

| Option         | Wirkung                                                                                                       |
| -------------- | ------------------------------------------------------------------------------------------------------------- |
| `-h`, `--help` | Zeigt die Hilfe dieser Ebene                                                                                  |
| `--version`    | Gibt die Version des Clients aus                                                                              |
| `--hub <hub>`  | Legt bei mehreren beigetretenen Hubs fest, für welchen der Befehl gilt. Bei nur einem Hub entfällt die Option |

## Der Client selbst

| Befehl         | Wirkung                                                                                                   |
| -------------- | --------------------------------------------------------------------------------------------------------- |
| `nclient gui`  | Startet den Client und öffnet sein Fenster; läuft der Client schon, holt der Befehl das Fenster nach vorn |
| `nclient quit` | Schließt das Fenster, beendet alle Weiterleitungen und hängt alle Freigaben aus                           |

## hub: Hubs

`nclient hub list` gibt für jeden Hub eine Zeile aus: Nummer, Name, Verbindungszustand, Verbindungsweg und Umlaufzeit.

```bash
nclient hub list
```

```text
1  my-computer  Connected · LAN · 0 ms
```

Die Verbindungswege sind LAN, NetBird, EasyTier, Tailscale, eigener frp-Server, SakuraFrp, OpenFrp, ChmlFrp, SSH-Relay, Direkt und Cloudflare. Eine Verbindung über eine DDNS-Adresse erscheint als Direkt.

| Befehl                                                            | Wirkung                                                                                                                                                                                                                             |
| ----------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient hub list`                                                | Listet jeden Hub mit seinem Zustand auf                                                                                                                                                                                             |
| `nclient hub join '<link>'`                                       | Tritt mit einem Link bei, den **Neuer Client-Link** im Panel erzeugt hat. Ein Link funktioniert nur einmal und ist 30 Minuten gültig                                                                                                |
| `nclient hub leave <hub> [--yes]`                                 | Beendet Weiterleitungen, hängt Freigaben aus, verlässt das virtuelle Netzwerk und löscht die Bindung. Zeigt vorher `[y/N]`                                                                                                          |
| `nclient hub open <hub>`                                          | Öffnet das Panel im Browser; dieser Client braucht die Berechtigung für das Panel                                                                                                                                                   |
| `nclient hub show <hub>`                                          | Gibt die **Details** des Hubs aus: Verbindung, heutige Nutzung nach Funktion, Ergebnis jedes Pfads und die Zusammenfassung des letzten Tests                                                                                        |
| `nclient hub set <hub> --path <path>=on\|off`                     | Schaltet einen Pfad ein oder aus, mehrfach angebbar. Pfade sind `lan`, `netbird`, `easytier`, `tailscale`, `frps`, `sakurafrp`, `openfrp`, `chmlfrp`, `ssh_relay`, `direct` und `cloudflare`. Mindestens einer bleibt eingeschaltet |
| `nclient hub set <hub> --auto-connect on\|off`                    | Schaltet **Beim Start verwenden** ein oder aus. Die Option ist immer nur bei einem Hub eingeschaltet                                                                                                                                |
| `nclient hub test <hub> [--traffic 1\|10\|100] [--export <file>]` | Führt den Leistungstest aus und gibt danach eine Übersichtstabelle aus. `--traffic` ist die Datenmenge je Pfad in MB, Standard 10; `--export` schreibt den JSON-Bericht in eine Datei                                               |

Für `<hub>` schreiben Sie den Namen oder die Nummer aus `nclient hub list`. Ist die Angabe falsch, listet der Befehl die verfügbaren Hubs auf:

```bash
nclient hub leave 9
```

```text
no hub named 9; there are: my-computer
```

## app: Apps

`nclient app list` zeigt die Apps. Unter jedem Rechner steht jede App in einer Zeile, mit ihrer Quelle und ihrem Verwendungsstatus. Unter jeder App steht jeder Eintrag in einer Zeile mit seiner lokalen Adresse.

```bash
nclient app list
```

```text
my-computer
  whoami  declared  not in use
    8088  web  http://whoami.my-computer.localhost:24110/
```

`use` öffnet für jeden Eintrag einer App eine Weiterleitung und gibt die lokale Adresse aus. Diese Adresse geben Sie in den Browser oder in Ihr Programm ein.

```bash
nclient app use whoami
```

```text
forwarding http://whoami.my-computer.localhost:24110/
```

`stop` beendet die Verwendung der App.

```bash
nclient app stop whoami
```

```text
stopped whoami
```

Wird eine App nicht verwendet, kann `open` sie nicht öffnen. Der Befehl endet dann mit 1.

```bash
nclient app open whoami
```

```text
use the app first: nclient app use
```

| Befehl                                        | Wirkung                                                                                                      |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `nclient app list`                            | Listet je Rechner die Apps mit Quelle, Einträgen, lokalen Adressen und Verwendung auf                        |
| `nclient app use <app>`                       | Öffnet für jeden Eintrag eine Weiterleitung und gibt die lokalen Adressen aus                                |
| `nclient app open <app>`                      | Öffnet den ersten Web-Eintrag im Browser                                                                     |
| `nclient app stop <app>`                      | Beendet die Weiterleitungen dieser App                                                                       |
| `nclient app set <app> --port <entry>=<port>` | Legt den lokalen Port eines Eintrags fest, mehrfach angebbar. Ein leerer Port stellt den Standard wieder her |

Haben zwei Rechner eine App gleichen Namens, schreiben Sie die App als `<system>/<app>`.

Ein Web-Eintrag hat die Adresse `<app>.<system>.localhost:<port>`. Unter macOS hat eine vom Agenten installierte App `127.0.0.1:<port>`, und die Webseiten von deklarierten Apps, Gitea und Containern haben `[::1]:<port>`. Ein Port-Eintrag hat die Adresse `127.0.0.1:<port>`. Die Ports liegen zwischen 24000 und 31999 und bleiben nach der ersten Zuteilung gleich.

## ssh

`nclient ssh list` listet die Rechner mit eingeschaltetem SSH und ihre aktivierten Konten auf. Das erste Konto ist das Standardkonto, hinter den Konten steht die lokale Adresse.

```bash
nclient ssh list
```

```text
my-computer  lab 127.0.0.1:26261
```

| Befehl                                                 | Wirkung                                                                                                                                                          |
| ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient ssh list`                                     | Listet Rechner, Konten und lokale Adressen auf                                                                                                                   |
| `nclient ssh open [<account>@]<system> [-- <command>]` | Meldet sich an einem Rechner an. Mit `--` läuft nur dieser Befehl, und sein Exit-Code bleibt erhalten                                                            |
| `nclient ssh config show`                              | Gibt Pfad und Inhalt von `~/.ssh/neutrino_config` aus                                                                                                            |
| `nclient ssh config install`                           | Fügt am Anfang von `~/.ssh/config` eine Zeile `Include` ein. Danach erreichen ssh, scp und VS Code direkt `<system>.nt`                                          |
| `nclient ssh config uninstall`                         | Entfernt diese Zeile `Include`; die eigene Konfigurationsdatei von Neutrino Hub bleibt                                                                           |
| `nclient ssh proxy`                                    | Wird nur von `ProxyCommand` aufgerufen                                                                                                                           |
| `nclient ssh jump list`                                | Listet die Jump-Hosts auf: Name, `[<account>@]<host>:<port>`, der Rechner, über den die Verbindung läuft, und die Schlüsseldatei                                 |
| `nclient ssh jump add <name> <host> --via <system>`    | Fügt einen Jump-Host hinzu, wie **Hinzufügen** auf der Seite **SSH** des Clients. Möglich sind `--port` (Standard 22), `--account` und `--key`                   |
| `nclient ssh jump edit <name>`                         | Ändert nur die angegebenen Optionen: `--name`, `--host`, `--port`, `--via`, `--account`, `--key`. Ein leerer Wert für `--account` oder `--key` entfernt das Feld |
| `nclient ssh jump remove <name>`                       | Löscht den Jump-Host und seinen Block                                                                                                                            |

Zum Beispiel fügt `nclient ssh jump add server1 server1.example.org --via my-computer --account alice` den Jump-Host `server1` hinzu und gibt `saved server1` aus.

Wie Sie sich mit diesen Programmen verbinden und wie Jump-Hosts funktionieren, steht unter [SSH-Verbindungen](/de/access/ssh).

## terminal: Terminals

`exec` führt einen einzelnen Befehl aus und kehrt sofort zurück. Eingabe, Ausgabe und Exit-Code reicht der Befehl unverändert durch, deshalb eignet er sich für Skripte.

```bash
nclient terminal exec my-computer -- uname -sr
```

```text
Linux 5.15.0-198-generic
```

| Befehl                                        | Wirkung                                                                             |
| --------------------------------------------- | ----------------------------------------------------------------------------------- |
| `nclient terminal list <system>`              | Listet die Sitzungen auf dem Rechner auf                                            |
| `nclient terminal open <system>`              | Öffnet eine neue Shell; sie endet, wenn Sie die Shell verlassen                     |
| `nclient terminal attach <system> <session>`  | Verbindet sich mit einer laufenden Sitzung. Ctrl+] trennt, die Sitzung läuft weiter |
| `nclient terminal exec <system> -- <command>` | Führt einen Befehl aus                                                              |
| `nclient terminal set <system> <session>`     | Ändert eine Sitzung: `--persist on\|off`, `--share on\|off`                         |
| `nclient terminal stop <system> <session>`    | Beendet die Sitzung und die Programme darin                                         |

`--account` wählt ein aktiviertes Konto; ohne Angabe gilt das Standardkonto des Rechners. `open` und `exec` nehmen die Option beide an. Mit `--tty` erhält der Befehl bei `exec` ein Terminal. Das brauchen htop und vim.

`exec` gibt den Exit-Code des entfernten Befehls zurück. 125 heißt, die Anfrage wurde abgelehnt, und 126 heißt, kein Hub stellt diesen Rechner bereit. Bei einem falschen Rechnernamen zeigt der Befehl **no machine named lab-gpu; there are: my-computer** und gibt 126 zurück.

## file: Dateien

| Befehl                                    | Wirkung                                                                                                                                                                               |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient file list`                       | Listet die Freigaben je Rechner auf: Freigabename, lokaler Einbindungsort, Einbindungsstatus                                                                                          |
| `nclient file mount <system>[/<share>]`   | Bindet ohne Passwort ein. Standardort ist `~/remote/<system>-<share>`, unter Windows der erste freie Laufwerksbuchstabe                                                               |
| `nclient file unmount <system>[/<share>]` | Hängt aus. Ist eine Ordnerfreigabe für mehrere Konten eingebunden, wählen Sie eines mit `--account`                                                                                   |
| `nclient file open <system>[/<share>]`    | Öffnet eine eingebundene Freigabe im Dateimanager des Systems. Ist sie nicht eingebunden, zeigt der Befehl **mount the share first: nclient file mount** und endet mit 1, Exit-Code 1 |

`nclient file mount` hat außerdem diese Optionen: `--account` wählt das Konto, `--path` das Verzeichnis (Linux, macOS), `--drive` den Laufwerksbuchstaben (Windows). Auch `nclient file open` wählt mit `--account` das Konto.

## ai

| Befehl            | Wirkung                                                                                                                                                                                                                                 |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient ai show` | Gibt für jedes AI-Tool eine Zeile aus: die Gateway-Adresse, auf die es zeigt. Die Zeile nennt auch, ob das das Gateway des Hubs oder eine eigene Einstellung ist, und ob es das Gateway des Hubs oder seine eigenen Einstellungen nutzt |
| `nclient ai set`  | Trägt das AI-Gateway des Hubs in jedes Tool ein, das auf der Seite **AI** unter **Konfigurieren** eingeschaltet ist. Ein erneuter Aufruf aktualisiert die Tools                                                                         |

Ein Computer mit installiertem Agent erhält diese Einstellungen von seiner Rechnerseite im Panel. Dort werden die beiden Befehle nicht verwendet, siehe [AI-Gateway](/de/hub/ai_gateway). Auf einem solchen Computer gibt `nclient ai show` eine zusätzliche Zeile aus: **This is a managed device: set its AI tools on the hub's panel, on its machine page.**

## rdp: Remotedesktop

| Befehl                         | Wirkung                                                                                              |
| ------------------------------ | ---------------------------------------------------------------------------------------------------- |
| `nclient rdp list`             | Listet die Rechner mit freigegebenem Desktop auf: Benutzer vor dem Bildschirm, Anzahl der Betrachter |
| `nclient rdp connect <system>` | Öffnet den Viewer; der Client holt das Passwort automatisch                                          |

## settings: Einstellungen

`nclient settings show` gibt jede Einstellung in einer Zeile aus: Name, aktueller Wert und mögliche Werte.

```bash
nclient settings show
```

```text
language        en  en, zh-CN, zh-TW, ja, ko, tr, ru, de
theme           system  system, dark, light
overlay_routes  off  on, off
ssh_include     off  on, off
```

Um eine Einstellung zu ändern, führen Sie `nclient settings set <setting> <value>` aus, zum Beispiel `nclient settings set theme dark`. `overlay_routes` ist **Versuchen, die Routen dieses virtuellen Netzwerks anzunehmen** auf der Karte **Netzwerk** der Seite **Einstellungen**, Standard `off`. `ssh_include` entspricht **SSH-Programme direkt mit den Rechnern verbinden** auf der Seite **SSH** des Clients.

## update: Client-Updates

| Befehl                           | Wirkung                                                                                                                                                                           |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient update check`           | Sucht auf den Release-Seiten nach einer neueren Client-Version und gibt die Version dieses Clients und die neuere aus                                                             |
| `nclient update install [--yes]` | Lädt die neue Client-Version herunter, prüft sie mit `SHA256SUMS` und übergibt sie dem Installationsprogramm des Systems, das Administratorrechte anfordert. Zeigt vorher `[y/N]` |

## Rechte und Bestätigung

Auf einem Computer läuft immer nur der Client eines Kontos. Läuft auf diesem Computer der Client eines anderen Kontos, geben die Befehle `client_held` zurück.

Nur `nclient hub leave` und `nclient update install` zeigen vorher `[y/N]`. Alle anderen Befehle laufen sofort.
