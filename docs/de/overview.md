---
description: "Neutrino Hub ist ein Panel für die Bereitstellung mit einem Klick und ein intelligentes Routing für den Zugriff: Apps auf dem eigenen Computer mit Windows, macOS oder Linux mit einem Klick bereitstellen und überall öffnen."
---

# Was Neutrino Hub ist

Neutrino Hub ist ein quelloffenes, selbst gehostetes Panel für die Bereitstellung von Apps und ein Routing für den externen Zugriff. Sie installieren es auf Ihrem eigenen Computer mit Windows, macOS oder Linux. Sie brauchen weder eine Domain noch einen zusätzlichen Server.

Im Web-Panel stellen Sie Apps auf den Rechnern bereit, die dem Hub beigetreten sind. Diese Apps nutzen Sie dann vom Smartphone, von einem anderen Computer oder im Browser.

Der Hub bietet ein Web-Panel und lauscht auf einem Verbindungsport, standardmäßig 8443. Auf jedem beigetretenen Rechner läuft ein Agent, der Apps installiert und betreibt. Nachdem Sie den Client auf Smartphone oder Computer installiert haben, läuft jede seiner Verbindungen über diesen Port. Das Protokoll Noise verschlüsselt sie, und der Hub leitet sie an die App weiter, wenn das Gerät die Berechtigung hat.

![Die App-Liste auf einer Rechnerseite](/guide/en/overview_01_machine.webp "Panel: Apps bereitstellen und verwalten")
![Die Seite Apps auf einem Smartphone](/guide/en/access_android_11_use.webp "Smartphone: diese Apps öffnen")

Wie eine Verbindung im Einzelnen abläuft, steht unter [Funktionsweise](/de/how_it_works). Die Schutzmechanismen beschreibt das [Sicherheitsmodell](/de/share/security).

## Gelöste Probleme

Entwicklungswerkzeuge, Editoren für wissenschaftliche Arbeiten und Notizprogramme laufen meist auf einem einzigen Computer. Für die Nutzung vom Smartphone oder zum Teilen richten Sie meist eine Laufzeitumgebung ein und öffnen Ports. Außerdem kaufen Sie eine Domain und einen Server und kümmern sich selbst um die Sicherheit.

Neutrino Hub erledigt das in einem Panel: Apps bereitstellen, das Smartphone per Code-Scan verbinden und Apps per Link freigeben. Geräte treten über einmalige Links bei, die Sie erzeugen. Ein Kontosystem oder Single Sign-on richten Sie deshalb nicht ein. Neutrino Hub betreibt keine öffentlichen Server. Geräte und Besucher verbinden sich nur mit Ihrem eigenen Hub, und Neutrino Hub betreibt keinen öffentlichen Server.

## Grundbegriffe

| Begriff          | Bedeutung                                                                                                                                                                                                                                                                                                                            |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Hub              | Das Hauptprogramm auf Ihrem Computer. Es betreibt das Panel, verwahrt Zugangsdaten, prüft Berechtigungen und leitet jede Verbindung weiter. Der Computer mit dem Hub ist auch der erste Rechner.                                                                                                                                     |
| Rechner          | Ein Computer, der dem Hub beigetreten ist. Auf ihm läuft ein Agent, der selbst die Verbindung zum Hub aufbaut. Dieser Computer öffnet dafür also keinen Port.                                                                                                                                                                        |
| App              | Software, die auf einem Rechner bereitgestellt ist. Das Panel nennt sie Modul. Das kann eine App aus dem Katalog sein, die mit einem Klick installiert wird, oder ein Dienst oder Container, den Sie deklarieren.                                                                                                                    |
| Client           | Das Programm, mit dem Sie sich mit dem Hub verbinden: der Desktop-Client (Windows, macOS, Linux) und die Smartphone-App (Android, iOS). Er listet die Apps, für die Sie eine Berechtigung haben. Für jede App öffnet er auf dem eigenen Gerät eine Adresse, die zu ihr weiterleitet.                                                 |
| Externer Zugriff | Die Verbindung zum Hub, wenn Sie nicht im selben LAN sind. Eine Art, den Hub von außerhalb seines LAN zu erreichen, insgesamt 11: drei virtuelle Netzwerke, vier Arten von frp, SSH-Relay, Direkt, DDNS und Cloudflare Tunnel. Sie können mehrere gleichzeitig einschalten, und der Client nutzt die Art, die sich zuerst verbindet. |
| App-Freigabe     | Gibt eine Web-App per Link an andere Personen frei. Die andere Person öffnet den Link im Browser und installiert keine Software.                                                                                                                                                                                                     |

## Aufgabenteilung

| Neutrino Hub übernimmt                                                          | Sie übernehmen                                                                                                |
| ------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Apps herunterladen, ihre Prüfsummen abgleichen, Apps installieren und betreiben | Einen Computer bereitstellen, der dauerhaft eingeschaltet bleibt                                              |
| Jede Verbindung verschlüsseln und gemäß den Berechtigungen durchlassen          | Entscheiden, wer Beitrittslinks und Freigabelinks bekommt                                                     |
| Im Panel den Status und die Protokolle jeder App anzeigen                       | Die Passphrase des Tresors sicher aufbewahren und regelmäßig eine Sicherung herunterladen                     |
| Automatisch schnelle und stabile Download-Quellen und Verbindungswege wählen    | Eine Art des externen Zugriffs wählen und das nötige Konto, den VPS oder die Router-Einstellungen vorbereiten |
| Verbindungen trennen, wenn eine Freigabe abläuft oder Sie sie widerrufen        | Die eigenen Konten, Daten und Versionen der Apps verwalten                                                    |

## Verwandte Seiten

| Ihr Ziel                                                                    | Seite                                                      |
| --------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Loslegen                                                                    | [Schnellstart](/de/quick-start)                            |
| Den Ablauf einer Verbindung verstehen                                       | [Funktionsweise](/de/how_it_works)                         |
| Die Schutzmechanismen verstehen                                             | [Sicherheitsmodell](/de/share/security)                    |
| Nachsehen, wo Daten liegen und welche externen Adressen der Hub kontaktiert | [Daten und ausgehende Verbindungen](/de/hub/what_it_holds) |
| Mit Tools wie 1Panel und Tailscale vergleichen                              | [Vergleich mit anderen Tools](/de/compare)                 |
| Von 0.5 aktualisieren                                                       | [Upgrade von 0.5](/de/hub/upgrade)                         |
