---
description: "Neutrino Hub prüft mit dem Befehl nagent auf dem Rechner des Agenten den Status. Mit nagent tritt der Rechner einem Hub bei oder verlässt ihn."
---

# Befehl nagent-Befehle

`nagent` ist der Befehl, den der Agent mitbringt, und heißt unter Linux, Windows und macOS gleich. Erreicht ein Rechner den Hub nicht, finden Sie damit auf diesem Rechner die Ursache und treten danach erneut bei.

Führen Sie die folgenden Befehle auf dem Rechner aus, auf dem der Agent installiert ist. Unter Linux und macOS stellen Sie `sudo` voran. Unter Windows öffnen Sie ein Terminal als Administrator und lassen `sudo` weg. Fehlen die Rechte, gibt der Befehl den Grund und die auszuführende Zeile aus und endet mit 2:

```bash
nagent status
```

```text
nagent status needs root (it asks the agent over its root-only control socket):
    sudo nagent status
```

## Status anzeigen

Erreicht der Rechner den Hub nicht, führen Sie zuerst `sudo nagent status` aus. Im Normalfall sieht die Ausgabe so aus, und der Exit-Code ist 0.

```bash
sudo nagent status
```

```text
neutrino-agent 0.7.8
hub        tcp://192.168.1.20:8443
binding    486e750d56454a11b1e71d7179789450
service    running
heartbeat  ok. The service holds its session to the hub
```

Die Zeilen bedeuten:

| Zeile       | Bedeutung                                                |
| ----------- | -------------------------------------------------------- |
| Erste Zeile | Die Version des Agenten                                  |
| `hub`       | Die Adresse des Hubs, dem dieser Rechner beigetreten ist |
| `binding`   | Die Kennung dieses Rechners im Hub                       |
| `service`   | Ob der Dienst des Agenten läuft                          |
| `heartbeat` | Der Zustand der Verbindung zum Hub; `ok` heißt verbunden |

Im Fehlerfall endet der Befehl mit 1. Die Ausgabe zeigt dann, dass der Rechner keinem Hub beigetreten ist, dass der Dienst nicht läuft oder dass der Hub nicht erreichbar ist. Im letzten Fall zeigt die Zeile `heartbeat` einen der folgenden Codes. Die ausführlichen Schritte stehen unter [Fehlerbehebung](/de/reference/troubleshooting).

| Code                    | Bedeutung                                                                                  | Abhilfe                                                                                                    |
| ----------------------- | ------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------- |
| `hub_untrusted`         | Der Schlüssel des Hubs passt nicht; meist wurde der Hub zurückgesetzt oder neu installiert | Im Panel einen neuen Link erzeugen und `sudo nagent join` ausführen                                        |
| `hub_key_missing`       | Diese Bindung stammt aus 0.5                                                               | `sudo nagent join` mit einem neuen Link ausführen, siehe [Upgrade von 0.5](/de/hub/upgrade)                |
| `binding_unknown`       | Der Hub kennt diesen Rechner nicht mehr; meist wurde im Panel auf **Entfernen** geklickt   | `sudo nagent join` mit einem neuen Link ausführen                                                          |
| `replaced`              | Eine andere Sitzung belegt diese Bindung                                                   | Den Dienst neu starten oder mit einem neuen Link beitreten                                                 |
| `hub_unreachable`       | Der Hub ist nicht erreichbar                                                               | Das Netzwerk zwischen diesem Rechner und dem Hub prüfen; die Firewall muss den Verbindungsport durchlassen |
| `protocol_too_old`      | Die Version des Agenten ist zu alt                                                         | Auf seiner Seite auf **Agent aktualisieren** klicken                                                       |
| `protocol_too_new`      | Die Version des Hubs ist zu alt                                                            | Zuerst den Hub aktualisieren                                                                               |
| `control_unavailable`   | Der Hub ist beschäftigt und antwortet nicht                                                | Warten; der Agent verbindet sich automatisch neu                                                           |
| `transport_unavailable` | Das Transportprogramm des Agenten fehlt oder ist beschädigt                                | Den Agent neu installieren                                                                                 |

## Beitreten und verlassen

Um diesen Rechner einem Hub hinzuzufügen, Erzeugen Sie zuerst einen Link: Klicken Sie im Panel auf der Seite **Agents** auf **Per Link hinzufügen**. Führen Sie dann den folgenden Befehl aus und ersetzen Sie dabei `<link>` durch diesen Link in einfachen Anführungszeichen:

```bash
sudo nagent join '<link>'
```

Sie können den Link auch weglassen; dann fordert der Befehl Sie zum Einfügen auf. Nach dem Beitritt erhält der Rechner seine bisherige Zeile im Panel zurück, Name und Einstellungen bleiben erhalten.

War der Rechner bereits einem anderen Hub beigetreten, zeigt der Befehl `this machine is bound to ...; replace it? [y/N]`. Mit `y` wechseln Sie zum neuen Hub. Mit `--yes` entfällt die Frage.

Um den Hub zu verlassen, führen Sie `sudo nagent leave` aus. Der Befehl löscht die Bindung; Agent und Dienst bleiben. Gibt es keine Bindung, endet der Befehl mit 1.

## Alle Befehle

Die Reihenfolge entspricht `nagent -h`:

| Befehl                     | Wirkung                                                                                                     | Parameter                            |
| -------------------------- | ----------------------------------------------------------------------------------------------------------- | ------------------------------------ |
| `nagent join [<link>]`     | Tritt dem Hub bei, den der Link nennt                                                                       | `--yes`: vorhandene Bindung ersetzen |
| `nagent leave`             | Verlässt den Hub und löscht die Bindung; Agent und Dienst bleiben                                           | `--yes`                              |
| `nagent status`            | Gibt Version, gebundenen Hub, Dienst und Verbindungszustand aus                                             | Keine                                |
| `nagent sync`              | Sendet sofort einen Bericht an den Hub. Endet mit 1, wenn der Dienst nicht läuft oder keine Bindung besteht | Keine                                |
| `nagent start`             | Startet den Dienst des Agenten                                                                              | `--yes`                              |
| `nagent stop`              | Stoppt den Dienst; die Bindung bleibt, und beim nächsten Systemstart läuft er wieder                        | `--yes`                              |
| `nagent run`               | Läuft im Vordergrund; nur systemd und der LaunchDaemon von macOS rufen ihn auf                              | Keine                                |
| `nagent service run`       | Einstiegspunkt, den nur der Windows-Dienststeuerungs-Manager aufruft, nicht von Hand auszuführen            | Keine                                |
| `nagent service uninstall` | Löscht die Dienste, geplanten Aufgaben und Firewallregeln, die Agent und Apps angelegt haben                | `--yes`                              |
| `nagent answer`            | Wird nur vom Agent aufgerufen, nicht von Hand auszuführen                                                   | `--prompt`, `--answer`               |
| `nagent step-down`         | Wird nur vom Agent aufgerufen, nicht von Hand auszuführen                                                   | `--uid`, `--gid`                     |

`nagent service uninstall` behält Freigaben, Konten und App-Daten. Das Installationspaket führt den Befehl beim Deinstallieren automatisch aus, beim Upgrade nicht. macOS hat kein Deinstallationsprogramm, deshalb löscht der Befehl dort auch den Agenten, siehe [Deinstallation](/de/hub/uninstall).

## Rechte, Bestätigung und Exit-Codes

Außer `--version`, `nagent answer` und `nagent step-down` brauchen alle Befehle Administratorrechte.

`nagent leave`, `nagent start`, `nagent stop` und `nagent service uninstall` zeigen zuerst `[y/N]`. Mit `--yes` entfällt die Frage. `nagent join` zeigt die Abfrage nur, wenn der Rechner bereits an einen Hub gebunden ist. Ohne Terminal und ohne `--yes` gibt der Befehl nur eine Zeile mit einer Erklärung aus und führt nichts aus.

Ohne Unterbefehl, oder bei `nagent service` ohne Aktion, gibt der Befehl die Hilfe aus und endet mit 2.
