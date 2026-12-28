---
description: "Neutrino Hub installiert, richtet ein, sichert und repariert sich mit dem Befehl nhub. Sie führen ihn in der Befehlszeile des Computers aus, auf dem der Hub läuft."
---

# Befehl nhub

`nhub` ist der Befehl, den Neutrino Hub mitbringt. Er wird mit dem Installationspaket des Hubs installiert. Öffnet sich das Panel nicht, reparieren Sie den Hub damit im Terminal des Computers, auf dem er läuft.

Führen Sie die folgenden Befehle auf dem Computer aus, auf dem der Hub läuft. Unter Linux und macOS stellen Sie Befehlen, die Administratorrechte brauchen, `sudo` voran. Unter Windows öffnen Sie ein Terminal als Administrator und lassen `sudo` weg. Fehlen die Rechte, gibt der Befehl die auszuführende Zeile aus.

Jede Befehlsebene gibt mit `-h` ihre Hilfe aus, auf Englisch.

## Häufige Befehle

Ob jeder Dienst läuft, zeigt `nhub status`, auch ohne Administratorrechte. Unter Linux steht jeder Dienst in einer eigenen Zeile: `running, enabled` heißt, der Dienst läuft und startet beim Hochfahren, `not installed` heißt, diese Funktion war noch nie eingeschaltet. Unter macOS und Windows gibt es nur eine Zeile.

```bash
nhub status
```

```text
  xray: running, enabled
  router: running, enabled
  transport: running, enabled
  dnsmasq: running, enabled
  web: running, enabled
  cliproxyapi: running, enabled
  netbird: stopped, disabled
  easytier: stopped, disabled
  tailscale: not installed
  relay: not installed
  frps: not installed
  sakurafrp: not installed
  openfrp: not installed
  chmlfrp: not installed
  cloudflared: not installed
```

Welcher Dienst zu welcher Zeile gehört, steht unter [Namen der Dienste](#namen-der-dienste).

Haben Sie die Adresse des Panels vergessen, führen Sie den folgenden Befehl aus. Er gibt die Adresse aus und öffnet keinen Browser. Mit `sudo` gibt er die konfigurierte Adresse und das Einrichtungstoken aus. Ohne `sudo` folgt darunter eine zusätzliche Zeile mit einem Hinweis.

```bash
nhub open --print
```

```text
http://192.168.1.20:8080/
for the panel's configured address and the setup token, run: sudo nhub open --print
```

Haben Sie das Passwort des Panels vergessen, führen Sie `sudo nhub reset password` aus. Der Befehl zeigt zuerst eine Bestätigungsabfrage. Antworten Sie mit `y` und geben Sie dann das neue Passwort ein. Danach sind alle abgemeldet, alle anderen Einstellungen bleiben.

Ist das Panel nach mehreren falschen Passwörtern gesperrt, führen Sie `sudo nhub unlock` aus. Der Befehl hebt die Anmeldesperre des Panels und die SSH-Sperre auf.

## Alle Befehle

Die Reihenfolge entspricht `nhub -h`:

| Befehl                | Wirkung                                                                                                                                  | Parameter                                                                             |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `nhub setup`          | Richtet diesen Rechner zum ersten Mal ein und läuft nur ein einziges Mal. Meist nutzen Sie dafür den Assistenten im Browser              | `--stdin`, `--json <file>`: liest alle Antworten aus einer JSON-Datei                 |
| `nhub run`            | Führt einen Prozess im Vordergrund aus; nur der Dienstmanager ruft ihn auf                                                               | `--only-<name>`                                                                       |
| `nhub open`           | Öffnet das Panel im Browser, vor der Einrichtung den Assistenten                                                                         | `--print`: gibt nur die Adresse aus                                                   |
| `nhub start`          | Startet alle aktivierten Dienste                                                                                                         | `--yes`, `--only-<name>`, `--interface <interface>`                                   |
| `nhub stop`           | Stoppt die Dienste des Hubs; beim nächsten Hochfahren starten sie wieder. Unter Linux bleiben NetBird, EasyTier und Tailscale in Betrieb | `--yes`, `--only-<name>`, `--interface <interface>`                                   |
| `nhub status`         | Zeigt, ob jeder Dienst läuft                                                                                                             | Keine                                                                                 |
| `nhub service run`    | Einstiegspunkt, den nur der Windows-Dienststeuerungs-Manager aufruft, nicht von Hand auszuführen                                         | Keine                                                                                 |
| `nhub apply`          | Erzeugt jede Konfiguration neu aus `config/`, prüft sie und wendet sie an                                                                | `--dry-run`: nur erzeugen und prüfen, nicht anwenden. `--skip-apply`, `--only <part>` |
| `nhub unlock`         | Hebt die Anmeldesperre des Panels und die SSH-Sperre auf                                                                                 | Keine                                                                                 |
| `nhub reset <target>` | Setzt einen Teil auf den Zustand direkt nach der Installation zurück; die Ziele stehen im nächsten Abschnitt                             | `--yes`, `--stdin`                                                                    |
| `nhub update`         | Installiert die neueste Version; antwortet die neue Version nicht, stellt er die alte wieder her                                         | `--yes`, `--package <file>`: installiert diese Datei                                  |
| `nhub vault rekey`    | Ändert die Passphrase des Tresors; alte Sicherungen nutzen weiter die alte Passphrase                                                    | `--stdin`                                                                             |

Die globalen Parameter sind `--version` und `--dev`:

- `--version` gibt die Version aus.
- `--dev` steht vor dem Unterbefehl und lässt den Hub aus einem Quellcodeverzeichnis laufen.

## Ziele von reset

Ohne Ziel listet `sudo nhub reset` nur auf, was sich zurücksetzen lässt, und ändert nichts. Er gibt Folgendes aus und endet mit 2:

```bash
sudo nhub reset
```

```text
nhub reset <target>, where target is one of:

  all       every module's config, the panel password, and the keys and tokens this box collected; stops the hub's services too
  network   hands the machine's network back (the firewall, the engines, the resolver) and changes no config; removing the package runs it
  password  the panel password, leaving every other setting alone

Nothing was reset.
```

| Ziel       | Wirkung                                                                                                                                                                                         | Danach                                                              |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| `password` | Ändert das Passwort des Panels und meldet alle ab. Mit `--stdin` liest der Befehl das neue Passwort von der Standardeingabe                                                                     | Mit dem neuen Passwort anmelden                                     |
| `network`  | Gibt das Netzwerk dieses Rechners an das System zurück, ändert keine Konfiguration und stoppt das Panel                                                                                         | Wenn das Netzwerk wieder funktioniert, `sudo nhub start` ausführen  |
| `all`      | Löscht den Tunnel und den DNS-Eintrag, die der Hub bei Cloudflare angelegt hat. Setzt jede Konfiguration auf die Beispiele zurück, löscht das Passwort und die Schlüssel und stoppt die Dienste | `sudo nhub setup` ausführen oder den Assistenten erneut durchlaufen |

Nach `nhub reset all` müssen alle Agenten und Clients mit einem neuen Link erneut beitreten, weil der Hub-Schlüssel gewechselt hat. `all` löscht außerdem die Daten der folgenden externen Zugriffe.

- Virtuelle Netzwerke: die Identität von NetBird und den Knotenschlüssel von Tailscale. Das Gerät des Hubs bleibt in der Tailscale-Konsole aufgeführt. Sie können es dort löschen.
- frp: die frpc-Dateien des eigenen frp-Servers, von SakuraFrp, OpenFrp und ChmlFrp. Sie enthalten das Token des Kontos oder des Servers.
- DDNS: Die Einträge beim DNS-Anbieter bleiben bestehen.
- Cloudflare Tunnel: Zuerst löscht der Befehl Tunnel und DNS-Eintrag, danach das API-Token. Lehnt Cloudflare ab oder antwortet nicht, gibt der Befehl den Grund aus und setzt weiter zurück.

## Namen der Dienste

Mit `--only-<name>` startet oder stoppt nur einen Dienst, zum Beispiel `sudo nhub stop --only-web`. Diesen Parameter gibt es nur unter Linux. Dieselben Namen erscheinen in `nhub status`. Ohne `--only-` stoppt `nhub stop` zuerst das Panel. Danach stoppt er die Programme, die den Verbindungsport nach außen veröffentlichen: jedes frpc, das SSH-Relay und cloudflared. Zuletzt stoppen der Verbindungsport und die übrigen Dienste.

| Name                                      | Bedeutung                                                                   |
| ----------------------------------------- | --------------------------------------------------------------------------- |
| `web`                                     | Das Panel                                                                   |
| `transport`                               | Der Verbindungsport, mit dem sich Clients und Agents verbinden              |
| `netbird`, `easytier`, `tailscale`        | Die drei virtuellen Netzwerke; nur in `nhub status`, nicht hinter `--only-` |
| `frps`, `sakurafrp`, `openfrp`, `chmlfrp` | Das frpc des eigenen frp-Servers, von SakuraFrp, OpenFrp und ChmlFrp        |
| `relay`                                   | Das SSH-Relay                                                               |
| `cloudflared`                             | cloudflared von Cloudflare Tunnel                                           |
| `cliproxyapi`                             | Das AI-Gateway                                                              |
| `dnsmasq`, `router`                       | DNS und Routing                                                             |
| `xray`                                    | Das Programm für die Exit-Knoten                                            |
| `supplicant`, `dhcpcd`                    | Laufen je Port und nehmen zusätzlich `--interface <interface>` an           |

Hinter `nhub apply --only` sind `router`, `dnsmasq`, `cliproxyapi`, `overlay`, `transport` und `xray` erlaubt.

## Rechte, Bestätigung und Exit-Codes

Außer `nhub status` und `nhub run` brauchen alle Befehle Administratorrechte. `nhub open` ist eine Ausnahme: Läuft das Panel, braucht er keine Administratorrechte. Das gilt auch für `nhub open --print`.

`nhub start`, `nhub stop`, `nhub reset <target>` und `nhub update` zeigen zuerst `[y/N]` und laufen erst nach der Antwort `y`. Mit `--yes` entfällt die Frage. Ohne Terminal und ohne `--yes` führt der Befehl nichts aus. Schreiben Sie in Skripten deshalb `--yes` dazu.

| Exit-Code | Bedeutung                                                 |
| --------- | --------------------------------------------------------- |
| 0         | Erledigt                                                  |
| 1         | Die Antwort war nein, oder ein Schritt ist fehlgeschlagen |
| 2         | Fehlende Rechte, oder kein Ziel angegeben                 |
| 130       | Ctrl-C gedrückt                                           |
