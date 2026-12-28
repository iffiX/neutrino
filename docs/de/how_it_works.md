---
description: "Neutrino Hub verbindet Smartphone und Laptop über einen einzigen Port des Hubs, prüft ihre Berechtigungen und erreicht erst dann die Apps, durchgehend Ende-zu-Ende-verschlüsselt."
---

# Funktionsweise

Jedes Ihrer Geräte verbindet sich mit einem einzigen Port des Hubs. Der Hub prüft die Berechtigung und verbindet das Gerät dann mit einer App.

![Clients, Smartphone-Apps und Agents verbinden sich mit Noise über denselben Port des Hubs, Browser von Besuchern über WebRTC](/guide/zh/security_topology.svg)

Details zu Protokoll, Schutz vor Scans und Schutz vor DoS stehen im [Sicherheitsmodell](/de/share/security).

## Bestandteile

| Teil   | Läuft auf                                                                | Aufgabe                                                                                                                                        |
| ------ | ------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| Hub    | Einem Windows-, macOS- oder Linux-Computer Ihrer Wahl                    | Stellt das Webpanel bereit, verwahrt Zugangsdaten, lauscht auf dem Verbindungsport, prüft Berechtigungen und leitet Verbindungen weiter        |
| Agent  | Jedem Rechner, der dem Hub beigetreten ist, auch dem Rechner mit dem Hub | Installiert und betreibt Apps und meldet ihren Status. Er baut die Verbindung zum Hub selbst auf und öffnet für den Hub keinen Port            |
| Client | Ihren Computern und Smartphones                                          | Verbindet sich mit dem Hub, listet die Apps, für die Sie eine Berechtigung haben, und öffnet eine lokale Adresse, die an jede App weiterleitet |

Der Hub speichert die Konfiguration des Panels und seine eigene. Jede Änderung im Panel schreibt der Hub zuerst in die Konfiguration. Daraus erzeugt er die Einstellungen jedes Programms und wendet sie zuletzt an. Eine Sicherung des Konfigurationsordners stellt deshalb den ganzen Hub wieder her.

## Ablauf einer Verbindung

Im folgenden Beispiel öffnet ein Smartphone CloudCLI auf einem Computer.

1. Das Smartphone verbindet sich gleichzeitig mit jeder Adresse des Hubs, mit der LAN-Adresse und mit jeder Art des externen Zugriffs, die Sie eingeschaltet haben. Es behält den Weg, der den Handshake zuerst abschließt. Ändert sich das Netzwerk, wechselt es den Weg deshalb automatisch.
1. Der Hub prüft die Bytes am Anfang der Verbindung. Passen sie nicht, sendet der Hub nichts zurück. Ein Scanner kann den Dienst deshalb nicht erkennen.
1. Ist die Prüfung bestanden, schließen Smartphone und Hub einen Noise-Handshake ab. Das Smartphone prüft den Hub mit dem öffentlichen Schlüssel aus dem Beitrittslink, der Hub prüft das Smartphone anhand seines gespeicherten Eintrags. Wege von Drittanbietern sehen nur verschlüsselte Daten.
1. Nach dem Handshake bündelt yamux viele Streams über diese eine TCP-Verbindung. Jede Nutzung einer Webseite, eines Ports, eines Terminals, einer Datei oder eines Remotedesktops ist ein neuer Stream.
1. Sie tippen auf der Seite **Apps** auf **Verwenden**. Das Smartphone öffnet eine lokale Adresse, die nur das Smartphone selbst erreicht. Jeder Eintrag behält einen festen lokalen Port, deshalb bleiben Lesezeichen gültig.
1. Sie tippen auf **Öffnen**, und der Browser ruft diese Adresse auf. Das Smartphone öffnet einen Stream zum Hub, und der Hub prüft, ob dieses Smartphone eine Berechtigung für die App hat.
1. Der Hub verbindet sich mit dem Rechner, auf dem die App läuft. Der Forwarder des Agenten prüft das Token und meldet Sie bei der App an. Sie geben deshalb kein Passwort ein.

Der Hub leitet jeden Stream weiter, ob das Gerät im LAN ist oder außerhalb. Verbindungen nehmen deshalb einen einzigen Weg und durchlaufen eine einzige Berechtigungsprüfung.

## Verbindungsarten

Jede Verbindungsart kommt am selben Verbindungsport an. Die Arten unterscheiden sich nur im Weg dorthin.

| Verbindungsart               | Weg zum Port                                                                                                                          | Voraussetzung                                            |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| LAN                          | Das Gerät verbindet sich direkt mit der LAN-Adresse des Hubs                                                                          | Gerät und Hub sind im selben Netzwerk                    |
| NetBird, EasyTier, Tailscale | Hub und Gerät treten demselben virtuellen Netzwerk bei, und das Gerät verbindet sich mit der Adresse des Hubs in diesem Netzwerk      | Ein Konto oder Bootstrap-Peers, die Sie selbst eintragen |
| Eigener frp-Server           | Der Hub betreibt frpc, das sich mit Ihrem frps verbindet, und frps leitet die Verbindungen weiter                                     | Ein Server, auf dem frps läuft                           |
| SakuraFrp, OpenFrp, ChmlFrp  | Der Hub betreibt frpc, das sich mit dem Knoten des Dienstanbieters verbindet, und der Knoten leitet die Verbindungen weiter           | Ein Konto                                                |
| SSH-Relay                    | Der Hub verbindet sich per SSH mit Ihrem VPS, und der VPS leitet einen Port an den Hub weiter                                         | Ein eigener VPS                                          |
| Direkt                       | Der Router leitet einen Port der öffentlichen Adresse an den Hub weiter                                                               | Ihr Internetanschluss hat eine öffentliche Adresse       |
| DDNS                         | Eine Domain folgt der öffentlichen Adresse des Hubs, und der Router leitet einen Port an den Hub weiter                               | Eine öffentliche Adresse und eine Domain                 |
| Cloudflare Tunnel            | Der Hub betreibt cloudflared, das sich mit Cloudflare verbindet, und Cloudflare reicht Verbindungen zu Ihrer Domain an den Hub weiter | Ein Konto bei Cloudflare und eine Domain darin           |

Bei jeder Verbindungsart sind Gerät und Hub die beiden Enden der Verschlüsselung. Server dazwischen können den Inhalt deshalb nicht lesen.

## Ablauf einer App-Freigabe

Der Browser eines Besuchers hat keinen Client. Er nimmt deshalb einen anderen Weg zum selben Port.

1. Der Besucher öffnet den Link, und der Browser lädt eine statische Seite von der Freigabeseite. Den Teil eines Links nach `#` senden Browser nicht an die Website.
1. Die Seite liest Adresse und Zertifikatsfingerabdruck des Hubs aus dem Teil nach `#` und verbindet sich dann über das WebRTC des Browsers mit dem Hub.
1. Der Hub liest die ersten Bytes der Verbindung, erkennt STUN und wählt den Weg für Besucher. Der Browser prüft den Hub anhand des Fingerabdrucks. Beide richten eine DTLS-Verschlüsselung ein und öffnen dann einen Datenkanal.
1. Die Seite schreibt jede Webanfrage der App in diesen Datenkanal, und der Hub leitet die Anfragen an die App weiter. Der Besucher kann nur diese eine App öffnen.

Die Freigabe-Site liefert nur die Dateien der Seite aus und verarbeitet keine Inhalte. Sie können sie auch durch eine selbst bereitgestellte Site ersetzen.

## Verwendete Technik

| Zweck                                    | Technik                                                                              |
| ---------------------------------------- | ------------------------------------------------------------------------------------ |
| Verschlüsselung zwischen Geräten und Hub | Das Noise-Protokoll                                                                  |
| Viele Streams über eine Verbindung       | go-yamux                                                                             |
| Verbindungen von Besuchern im Browser    | WebRTC (STUN, DTLS, SCTP), umgesetzt mit pion                                        |
| Verbindungsschicht                       | Go, eine gemeinsame Codebasis für Hub, Agent und die drei Clients                    |
| Hub und Agent                            | Python; das Panel nutzt FastAPI und React                                            |
| Smartphone-Apps                          | Kotlin unter Android, Swift unter iOS                                                |
| Remotedesktop                            | RustDesk                                                                             |
| Dateifreigabe                            | Samba unter Linux, der eingebaute Freigabedienst des Systems unter Windows und macOS |
| Container                                | Podman, unter Windows über WSL 2, unter macOS über die Podman-Maschine               |
| Externer Zugriff                         | NetBird, EasyTier, OpenSSH, frpc                                                     |
| AI-Gateway                               | CLIProxyAPI                                                                          |

## Ausfall eines Bestandteils

| Was ausfällt                             | Folge                                                                                                                                                       |
| ---------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Der Computer mit dem Hub fährt herunter  | Clients und Freigabelinks verbinden sich nicht. Apps auf anderen Rechnern laufen weiter und sind wieder erreichbar, sobald der Computer mit dem Hub startet |
| Ein Rechner geht offline                 | Die Apps dieses Rechners öffnen sich erst wieder, wenn er wieder online ist. Andere Rechner sind nicht betroffen                                            |
| Eine Art des externen Zugriffs fällt aus | Ändert sich das Netzwerk oder verbindet sich der Client neu, nutzt er automatisch eine andere eingeschaltete Art                                            |
| Die Freigabeseite ist nicht erreichbar   | Neu geöffnete Freigabelinks laden erst, wenn die Freigabe-Site wieder läuft. Sie können auch auf eine selbst bereitgestellte Site wechseln                  |
