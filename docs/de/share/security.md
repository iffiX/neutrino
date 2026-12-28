---
description: "Neutrino Hub nimmt alle externen Verbindungen über einen einzigen Port an und lässt Geräte mit den Schlüsseln aus dem Beitrittslink zu. Jeden Link können Sie widerrufen."
---

# Sicherheitsmodell

Alle externen Verbindungen von Neutrino Hub laufen über einen TCP-Port, standardmäßig 8443. Geräte mit einem Beitrittslink verbinden sich über das Noise-Protokoll mit diesem Port, Browser mit einem Freigabelink über WebRTC. Alle anderen Verbindungen erhalten keine Daten.

## Kurze Antworten

| Frage                                                          | Antwort                                                                                                                                                                                                                                                                                                                               |
| -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Wer kann sich mit diesem Port verbinden                        | Ist ein frp-Zugang, das SSH-Relay, **Direkt**, DDNS oder Cloudflare Tunnel eingeschaltet, kann jeder Host im Internet eine TCP-Verbindung aufbauen. Nur Verbindungen mit einem Link bestehen die Prüfung.                                                                                                                             |
| Was sieht jemand ohne Link                                     | Der Hub sendet solchen Verbindungen keine Daten. Er hält sie eine zufällige Zeit lang und setzt sie dann zurück. Ein Scanner erkennt nur, dass der Port offen ist, aber nicht den Dienst.                                                                                                                                             |
| Können sich andere registrieren oder beitreten                 | Der Hub hat keine Registrierung. Ein Gerät braucht einen Beitrittslink, den Sie im Panel erzeugen. Der Link gilt 30 Minuten und nur für einen Beitritt.                                                                                                                                                                               |
| Können Server von Drittanbietern die Inhalte lesen             | Nein. Auch über NetBird, EasyTier, Tailscale, frp-Knoten, Ihren VPS oder Cloudflare verschlüsseln nur Gerät und Hub. Ob die Verbindung steht und wie schnell sie ist, bestimmen diese Server und Strecken.                                                                                                                            |
| Was tun, wenn ein Freigabelink in falsche Hände gerät          | Jeder mit dem Link kann diese App öffnen, bis die Freigabe endet. Der Link gilt für beliebig viele Personen und speichert keine Identität der Besucher. Bemerken Sie das, klicken Sie auf **Widerrufen**. Die Verbindungen werden dann sofort getrennt.                                                                               |
| Was öffnet ein Freigabelink                                    | Nur die eine freigegebene App, weder das Panel noch Terminals oder Dateien. Was Besucher in der App tun können, bestimmt aber die App. code-server hat ein Terminal, deshalb erreichen Besucher jede Datei, die das ausführende Konto erreicht.                                                                                       |
| Können Fremde eine Schwachstelle einer App ausnutzen           | Über den Verbindungsport nicht. Ein Client ohne Berechtigung sieht die App nicht und kann sie nicht öffnen. Nur wenn ein von Ihnen berechtigter Client oder ein Freigabelink missbraucht wird, kommt jemand an Schwachstellen der App. Den Umfang beschreibt [Apps sind nicht direkt erreichbar](#apps-sind-nicht-direkt-erreichbar). |
| Was tun, wenn das Smartphone verloren geht                     | Deaktivieren Sie das Gerät auf der Seite **Clients**. Der Hub schließt seine Verbindungen sofort. **Hub-Panel ohne Passwort** ist standardmäßig aus; schalten Sie es nur für Ihre eigenen Geräte ein.                                                                                                                                 |
| Können andere Programme auf diesem Computer die Apps erreichen | Die Weiterleitungen des Clients lauschen auf `127.0.0.1`, also kann sich jedes Programm auf diesem Computer verbinden. Web-Einträge haben ein eigenes Token, Port-Einträge nicht.                                                                                                                                                     |

### Annahmen hinter diesen Antworten

- Sie verwalten den Computer, auf dem der Hub läuft. Der Administrator dieses Computers kann den Tresor öffnen, siehe [Daten und ausgehende Verbindungen](/de/hub/what_it_holds).
- Nur Sie kennen das Panel-Passwort. Beitritts- und Freigabelinks erzeugt nur, wer im Panel angemeldet ist.
- Sie senden Links nur an die Personen, für die sie gedacht sind.
- Die Seite, die der Browser eines Besuchers lädt, kommt von der Site Ihrer Wahl, standardmäßig `share.neutrinohub.net`. Diese Website liefert nur statische Seiten aus, und Sie können sie auch [selbst bereitstellen](/de/share/web_share).

### Was nicht geschützt ist

- **Missbrauch eines berechtigten Clients oder Freigabelinks:** Der Hub prüft, wer eine App öffnen darf. Was in der App geschieht, liegt außerhalb seiner Prüfung. Wer einen von Ihnen berechtigten Client oder einen Freigabelink missbraucht, kommt an die Schwachstellen der App selbst. Geben Sie einem Client nur die Apps frei, die er braucht. Deaktivieren Sie ungenutzte Clients und widerrufen Sie ungenutzte Freigaben.
- **Fremde Kontrolle über den Computer mit dem Hub:** Wer auf diesem Computer root ist, kann den Tresor lesen und den durchlaufenden Datenverkehr sehen. Der Hub entschlüsselt nämlich jede Verbindung, bevor er sie weiterleitet.
- **Von Hand hinzugefügte Subnetzrouten:** Eine solche Route erreicht jeden Port jedes Geräts im Adressbereich, ohne die Berechtigungsprüfung des Hubs.
- **Angriffe, die die Leitung mit Datenverkehr füllen:** Die Grenzen des Hubs schützen seine eigene CPU und seinen Speicher. Mehr Bandbreite schaffen sie nicht.

## Technische Architektur

### Verbindungstopologie

![Client, Clients, Smartphone-Apps und Agents verbinden sich über Noise mit einem Port des Hubs, Browserbesucher über WebRTC](/guide/zh/security_topology.svg)

Die Verbindungsschicht ist das Go-Modul `transport/`. So läuft es an den verschiedenen Stellen:

| Ort                   | Ausführung                                                                                                                                                                                        |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Hub                   | Eigener Prozess `neutrino_transport`, der den Verbindungsport hält. Unter Linux läuft er unter dem Systemkonto `neutrino_transport`, nicht als root; unter macOS und Windows als root oder SYSTEM |
| Agent, Desktop-Client | Ein Unterprozess, den das Python-Programm startet                                                                                                                                                 |
| Android, iOS          | Derselbe Go-Code, als Bibliothek in die App eingebettet                                                                                                                                           |
| Browserbesucher       | Kein Go-Code. Die Freigabeseite ist reines JavaScript, komprimiert unter 40 KB, und die Verbindung baut das WebRTC des Browsers auf                                                               |

Jedes Gerät hält nur eine TCP-Verbindung zum Hub. Der Agent verbindet sich von sich aus mit dem Hub. Der Rechner des Agenten öffnet deshalb keinen Port für den Hub und kann hinter NAT stehen.

Ein Gerät verbindet sich gleichzeitig mit allen Adressen des Hubs und behält die Verbindung, deren Handshake zuerst fertig ist.

Der Go-Prozess überträgt nur Bytes; Berechtigungen, Tickets und Bindungen verwaltet Python. Zwischen beiden liegt ein lokaler Kanal: unter Linux und macOS ein Unix-Socket, unter Windows eine Named Pipe. Der Go-Prozess sendet Python eine Abfrage beim Aufbau einer Sitzung und eine beim Öffnen jedes Streams, während der Übertragung keine. Antwortet Python nicht rechtzeitig, lehnt der Hub neue Verbindungen ab; bereits offene Streams bleiben unberührt.

### Wie Port 8443 den Pfad wählt

Der Hub liest die ersten Bytes jeder Verbindung und wählt danach den Pfad. Jede Verbindung behält so vom ersten Byte an ein einziges Protokoll.

![Der Verbindungsport wählt nach den ersten Bytes den Mitgliederpfad, den Gastpfad oder die Ablehnung; vor der Prüfung schreibt der Hub kein Byte](/guide/zh/security_door.svg)

| Erste Bytes der Verbindung | Pfad                                          | Herkunft                                           |
| -------------------------- | --------------------------------------------- | -------------------------------------------------- |
| Magic Bytes dieses Hubs    | Mitgliederpfad: erste Nachricht, Noise, yamux | Clients und Agents                                 |
| STUN Binding Request       | Gastpfad: DTLS, SCTP, yamux                   | Browser, wenn eine Freigabe aktiv ist              |
| Alles andere               | Ablehnung                                     | Scanner, falsche Clients, TLS-Verbindungen von 0.5 |

Die Magic Bytes werden aus dem statischen öffentlichen Schlüssel des Hubs abgeleitet und sind für jeden Hub anders. Ihr Anfang unterscheidet sich von STUN und von TLS. Deshalb erkennt der Hub den Pfad schon an den ersten Bytes.

Browser nehmen einen eigenen Pfad, weil eine Webseite keine rohe TCP-Verbindung öffnen kann. `wss://` bricht bei einem selbstsignierten Zertifikat ab, und `ws://` blockiert der Browser in einer Seite mit `https` als gemischten Inhalt. Das DTLS von WebRTC vertraut dem Zertifikatsfingerabdruck, den die Seite angibt. Deshalb funktioniert es ohne Domain und ohne Zertifizierungsstelle.

Der Gastpfad funktioniert ohne Signalisierungsserver. Die Freigabeseite liest aus dem Teil des Links hinter `#` sechs Angaben des Hubs: IP-Adresse, Port, Zertifikatsfingerabdruck, ufrag, pwd und Ticket. Daraus erstellt die Seite selbst den Teil der Sitzungsbeschreibung, der zum Hub gehört. Browser senden den Teil hinter `#` nicht an die Website.

Der Hub ist ICE-lite und bietet nur einen passiven TCP-Kandidaten an, den Verbindungsport. Freigaben funktionieren deshalb auch in Netzen, die UDP verwerfen, über SSH-Relays und über frp-Tunnel.

Als WebAssembly kämen erste Nachricht, Noise und yamux komprimiert auf 1,7 MB. Für die Freigabeseite hat die Ladezeit Vorrang. Deshalb verschlüsselt der Gastpfad mit dem DTLS des Browsers und weist den Zugriff mit dem Ticket der Freigabe nach.

### Erste Nachricht und Handshake auf dem Mitgliederpfad

Das Noise-Muster des Mitgliederpfads ist dasselbe wie bei WireGuard, `Noise_IKpsk2_25519_ChaChaPoly_BLAKE2s`, mit denselben Mechanismen mac1, mac2 und Cookie. Anders als WireGuard läuft er über TCP, denn TCP funktioniert über LAN, SSH-Relays, frp-Tunnel und virtuelle Netzwerke.

Ein Gerät beginnt jede Verbindung mit seiner ersten Nachricht. Der Hub prüft darin die Magic Bytes und dann mac1 und führt erst danach die Diffie-Hellman-Berechnung aus. Erst wenn beides stimmt, rechnet er Diffie-Hellman. Die Berechnung von mac1 braucht den öffentlichen Schlüssel des Hubs, und den enthält nur der Beitrittslink. Ein Absender ohne Link scheitert deshalb schon an diesem Schritt.

Der Handshake verwendet die folgenden Nachweise.

| Nachweis                        | Inhalt                                                                     | Gültigkeit                                            | Beim Hub gespeichert                                  |
| ------------------------------- | -------------------------------------------------------------------------- | ----------------------------------------------------- | ----------------------------------------------------- |
| Statischer Schlüssel des Hubs   | Curve25519-Schlüsselpaar, der öffentliche Schlüssel steht im Beitrittslink | Bis `nhub reset all`                                  | Den privaten Schlüssel nutzt nur der Transportprozess |
| Ticket                          | Zufällig erzeugt, steht im Beitrittslink                                   | 30 Minuten, nur einmal verwendbar                     | SHA-256                                               |
| Statischer Schlüssel des Geräts | Curve25519-Schlüsselpaar, erzeugt beim Lesen des Links auf dem Gerät       | Bis das Gerät austritt oder die Bindung gelöscht wird | Öffentlicher Schlüssel                                |
| Token                           | Zufällig erzeugt, nach erfolgreichem Beitritt zurückgegeben                | Wie die Bindung                                       | SHA-256, als PSK für jeden späteren Handshake         |

Jeder Handshake weist den statischen privaten Schlüssel des Geräts und das Token zugleich nach. Der private Schlüssel des Geräts liegt nur in seiner Bindungsdatei. Mit dem gespeicherten öffentlichen Schlüssel und dem Hash des Tokens kann sich deshalb niemand als Gerät ausgeben. Das Gerät prüft den Hub mit dem öffentlichen Schlüssel aus dem Link. Ein Server, der sich als Hub ausgibt, kann den Handshake deshalb nicht abschließen.

Der verschlüsselte Teil der ersten Nachricht trägt einen Zeitstempel. Der Hub speichert für jeden öffentlichen Geräteschlüssel den neuesten Zeitstempel und lehnt eine erste Nachricht ab, die nicht neuer ist. Eine mitgeschnittene und wiederholte erste Nachricht erhält deshalb keine Antwort.

Jeder Handshake nutzt neue temporäre Schlüssel. Alter Datenverkehr lässt sich deshalb auch dann nicht entschlüsseln, wenn ein langfristiger privater Schlüssel bekannt wird. Eine Sitzung behält ihre Schlüssel bis zu ihrem Ende.

### Schutz vor Scans

| Mechanismus                                                                           | Wirkung                                                                                                 |
| ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| Bis mac1 oder die HMAC-Prüfung der Freigabe bestanden ist, schreibt der Hub kein Byte | Ein Absender ohne Link sieht nur die Pakete von TCP selbst                                              |
| Der Hub liest von jeder Verbindung eine zufällige Anzahl Bytes, bevor er sie ablehnt  | Aus der Stelle des Abbruchs lassen sich die Magic Bytes nicht Byte für Byte erraten                     |
| Der Hub hält jede Verbindung eine zufällige Zeit, bevor er sie zurücksetzt            | Am Timing lassen sich falsche Magic Bytes, falsches mac1 und geschlossener Gastpfad nicht unterscheiden |
| Verbindungen schließen immer mit RST                                                  | Aus RST oder FIN lässt sich nicht ablesen, ob noch ungelesene Daten vorliegen                           |
| Erste Nachricht und Antwort tragen Füllbytes zufälliger Länge                         | Es gibt keine feste Paketlänge als Merkmal                                                              |
| Ohne aktive Freigabe ist der Gastpfad geschlossen                                     | Ohne Freigabe reagieren STUN-Verbindungen wie jede andere falsche Verbindung                            |

In Labortests gibt der Hub keine Daten zurück, weder auf leere Verbindungen noch auf zufällige Bytes oder HTTP. Dasselbe gilt für TLS-Handshakes, falsche erste Nachrichten und STUN ohne passende Freigabe. Mitschnitte enthalten kein Paket mit Inhalt, und nmap kann den Dienst nur anhand der Portnummer raten.

### Schutz vor DoS

Die folgenden Grenzen gelten für den ganzen Port und nicht pro Quelladresse. Über SSH-Relay und frp kommen nämlich alle Verbindungen von der Loopback-Adresse.

| Verbrauchte Ressource | Grenze                                                                                                                                        | Bei Erreichen der Grenze                                                                                                                       |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| Verbindungsplätze     | Nicht zugelassene Verbindungen haben eine Obergrenze                                                                                          | Der Hub schließt zuerst gehaltene abgelehnte Verbindungen, dann die ältesten unfertigen Handshakes, dann die ältesten Verbindungen             |
| Speicher              | Eine gehaltene Verbindung belegt nur den Puffer für die ersten Bytes; der Hub liest nicht weiter. Die TCP-Flusskontrolle hält den Absender an | Jede Verbindung belegt höchstens einen Empfangspuffer des Kernels                                                                              |
| CPU                   | DH erst nach bestandenem mac1; gleichzeitige Handshakes haben eine Obergrenze                                                                 | Der Hub schließt neue Verbindungen sofort, ohne ein Byte zu schreiben                                                                          |
| CPU unter hoher Last  | Laufen zu viele erste Nachrichten gleichzeitig, ist ein gültiges mac2 nötig                                                                   | Der Hub sendet eine Cookie-Antwort und schließt. Der Absender muss zeigen, dass er Daten des Hubs empfangen kann; Cookies verfallen regelmäßig |
| Zulassungszeit        | Handshake und gesamte Zulassung haben ein Zeitlimit                                                                                           | Die Verbindung wird geschlossen                                                                                                                |
| Beitrittstickets      | Zu viele falsche Nachweise in kurzer Zeit                                                                                                     | Neue Beitritte werden pausiert; gebundene Geräte verbinden sich weiter wie gewohnt                                                             |
| Zugelassene Sitzungen | Anzahl der Sitzungen und Streams pro Sitzung haben eine Obergrenze                                                                            | Neue Sitzungen oder Streams werden abgelehnt                                                                                                   |
| Speicher der Streams  | Das Fenster eines Streams und der Gesamtspeicher aller Streams haben eine Obergrenze                                                          | Das Fenster wächst nicht weiter, und der Absender pausiert                                                                                     |
| Rahmengröße           | Steuerrahmen und Datensätze haben eine Größenobergrenze                                                                                       | Die Sitzung endet, oder der Stream wird zurückgesetzt                                                                                          |

Scans und Flutangriffe zählen nicht als fehlgeschlagene Beitritte, denn Zeitüberschreitungen, falsche erste Nachrichten und Formatfehler sind keine falschen Nachweise. Solcher Datenverkehr pausiert deshalb den Beitritt Ihrer neuen Geräte nicht.

In Tests, bei denen schlechte Verbindungen alle Plätze belegen, schließt ein echter Agent seinen Beitritt in unter 1 Sekunde ab. Ein Absender ohne Link erhält vom Hub keine Antwortpakete, daher gibt es auf diesem Weg keine Verstärkung des Datenverkehrs.

### Wie Daten weitergeleitet werden

Das Beispiel folgt einer Web-App. Die Nummern im Bild entsprechen den folgenden Schritten:

![Die Daten der App erreichen den Hub über einen yamux-Stream des Clients; der Hub prüft die Berechtigung und verbindet ihn mit einem anderen Stream beim Agenten](/guide/zh/security_relay.svg)

1. Der Browser verbindet sich mit dem lokalen Port, auf dem der Client lauscht, `127.0.0.1:<local-port>`.
1. Die Transportschicht des Clients öffnet in der bestehenden Sitzung einen yamux-Stream. Der erste Datensatz ist `open {kind: connect, id}`. `id` ist die Eintrags-ID der App, und der Datensatz enthält keine Adresse.
1. Die Transportschicht des Hubs sendet eine Abfrage an Python. Python prüft Art, Rechner und Eintrag anhand der Berechtigungen dieses Geräts. Das Ziel holt Python aus den eigenen Daten des Hubs.
1. Der Hub öffnet einen weiteren Stream in der Sitzung des Agenten auf dem Zielrechner.
1. Der Agent prüft, ob dieser Port veröffentlicht ist, und verbindet sich dann mit `127.0.0.1:<app-port>`. Der Agent lehnt nicht veröffentlichte Ports ab, deshalb öffnet auch ein Fehler in der Prüfung des Hubs keinen anderen Port.
1. Haben beide Seiten angenommen, kopiert die Transportschicht des Hubs die Bytes zwischen den beiden Streams und sendet keine Abfragen mehr an Python.
1. Anfragen von Besuchern laufen durch dieselbe Weiterleitung. Der Service Worker gibt die Anfragen der App-Seite an `shell.js` weiter. `shell.js` schreibt sie als HTTP/1.1 in einen Stream `connect` im Datenkanal. Eine Gastsitzung öffnet nur den freigegebenen Eintrag, und der Hub schließt Streams `shell`, `exec` und `file` sofort.

Gerät zum Hub und Hub zum Agenten sind zwei getrennt verschlüsselte Abschnitte, und der Hub entschlüsselt vor dem Weiterleiten. So gibt es zu Hause und unterwegs nur einen Pfad und nur eine Berechtigungsprüfung.

Entziehen Sie eine Berechtigung, schließt der Hub sofort die Streams und Sitzungen, die diese Berechtigung abdeckt. Den nächsten Stream prüft der Hub nach den neuen Berechtigungen, und das Gerät verbindet sich nicht neu.

Alle Streams teilen sich eine TCP-Verbindung. Das hat diese Kosten:

- Bei Paketverlust warten alle Streams dieser Verbindung auf die erneute Übertragung.
- Bei 100 Millisekunden Umlaufzeit braucht eine Anfrage von 3 KB in einer ruhenden Sitzung 102 Millisekunden. Während einer Dateikopie braucht sie 200 Millisekunden, höchstens 300 Millisekunden.

### Apps sind nicht direkt erreichbar

Ein Ziel von Neutrino Hub ist, dass Apps nicht direkt im Netz erreichbar sind. Ein eingeschalteter externer Zugriff legt die Schwachstellen einer App aus diesen Gründen nicht für Fremde offen:

- **Nach außen nur der Verbindungsport:** Externer Zugriff öffnet nach außen nur den Verbindungsport, nicht die Ports des Panels und der Apps.
- **Ohne Berechtigung unsichtbar:** Der Zustand, den der Hub an einen Client sendet, enthält nur Apps, die die Berechtigungen erlauben. Ein Client ohne Berechtigung hat die App deshalb nicht auf seiner Seite **Apps**.
- **Ohne Berechtigung nicht zu öffnen:** Fordert ein Client den Eintrag dieser App direkt an, prüft der Hub die Berechtigungen und lehnt die Anfrage ab.
- **Apps lauschen nur lokal:** Die Web-Apps, die Neutrino Hub bereitstellt, lauschen nur auf `127.0.0.1` und werden über die Weiterleitung des Agenten erreicht.
- **Ein Freigabelink führt nur zu einer App:** Besucher mit einem Freigabelink öffnen nur die freigegebene App.

Folgendes läuft nicht über den Verbindungsport und liegt außerhalb dieses Schutzes:

- **Dienste, die Sie deklarieren:** Sie lauschen auf ihren eigenen Adressen, deshalb können sich Geräte im selben Netz direkt mit ihnen verbinden. Sie sind durch ihre eigene Anmeldung geschützt.
- **Containerports unter Linux, die an eine LAN-Adresse gebunden sind:** Geräte im selben Netz können sich direkt mit ihnen verbinden.
- **Dateifreigabe unter Windows und macOS:** Sie nutzt den SMB-Dienst des Systems. Geräte im selben Netz können sich deshalb direkt verbinden. Sie ist durch die Kontoanmeldung geschützt.
- **Andere Dienste, die Sie selbst auf dem Rechner betreiben:** Ob sie von außen erreichbar sind, bestimmt die Firewall des Systems.

### Protokoll 4 und Protokoll 3

0.6.0 nutzt Protokoll 4, 0.5.2 Protokoll 3. Die beiden sind nicht kompatibel. Ein Gerät mit 0.5 erhält von einem Hub mit 0.6 keine Daten. Geräte müssen deshalb nach dem Upgrade erneut beitreten, siehe [Upgrade von 0.5](/de/hub/upgrade).

| Punkt                 | Protokoll 3 (0.5.2)                                                           | Protokoll 4 (0.6.0)                                                   |
| --------------------- | ----------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| Prozess auf dem Hub   | Der Python-Prozess des Panels                                                 | Eigener Go-Prozess, unter Linux nicht als root                        |
| Verschlüsselung       | TLS 1.2 oder neuer                                                            | Noise_IKpsk2_25519_ChaChaPoly_BLAKE2s                                 |
| Prüfung des Hubs      | Festgelegter SHA-256-Fingerabdruck des Zertifikats                            | Statischer öffentlicher Schlüssel aus dem Link                        |
| Prüfung des Geräts    | Token in `hello` nach dem Verbindungsaufbau                                   | Handshake weist statischen privaten Schlüssel und Token zugleich nach |
| Bei einem Scan        | Jeder kann den TLS-Handshake abschließen, Scandienste erfassen das Zertifikat | Der Hub schreibt kein Byte                                            |
| Mehrere Streams       | Ein WebSocket, Binärrahmen beginnen mit einer 4 Byte langen Stream-ID         | go-yamux                                                              |
| Fenster eines Streams | Fest 1 MiB                                                                    | Wächst mit der Umlaufzeit                                             |
| Browserbesucher       | Nicht unterstützt                                                             | WebRTC                                                                |

Die gemessenen Ergebnisse:

| Messung                                                                        | Protokoll 3                      | Protokoll 4                      |
| ------------------------------------------------------------------------------ | -------------------------------- | -------------------------------- |
| SMB-Download, 100 Millisekunden Umlaufzeit                                     | 4,7 MB/s                         | 25,8 MB/s                        |
| SMB-Upload, 100 Millisekunden Umlaufzeit                                       | 4,9 MB/s                         | 26,4 MB/s                        |
| SMB-Download, LAN                                                              | 243 MB/s                         | 433 MB/s                         |
| CPU-Zeit des Hubs pro übertragenem GiB, 100 Millisekunden Umlaufzeit           | 5,5 Sekunden                     | 2,1 bis 2,8 Sekunden             |
| Erster Bildschirm nach Kaltstart von code-server, 100 Millisekunden Umlaufzeit | 5,85 Sekunden                    | 2,84 Sekunden                    |
| Speicher des Hubs                                                              | 137 MiB (gesamter Panel-Prozess) | 12 bis 15 MiB (Transportprozess) |

Die Tests nutzen drei virtuelle Maschinen auf einem Host, auf denen Client, Hub und Agent laufen. Jede hat 4 Kerne und 4 GiB Arbeitsspeicher und läuft unter Ubuntu 22.04. Gemessen wird eine SMB-Kopie von 2 GiB, der Median aus 3 Läufen, mit einer von netem simulierten Umlaufzeit. Die Spalte Protokoll 3 nutzt dasselbe Fenster von 1 MiB wie 0.5.2.

Die LAN-Ergebnisse begrenzt der gemeinsame Host. Bei 100 Millisekunden Umlaufzeit begrenzen die Standard-TCP-Puffer von Ubuntu die Ergebnisse, und 0.6.0 ändert die TCP-Einstellungen des Systems nicht. Unter denselben Bedingungen erreicht einfaches TCP etwa 30 MB/s.
