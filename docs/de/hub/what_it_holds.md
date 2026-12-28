---
description: "Neutrino Hub speichert Schlüssel und Passwörter verschlüsselt auf Ihrem eigenen Computer. Diese Seite listet, was er speichert und welche externen Adressen er selbst aufruft."
---

# Daten und ausgehende Verbindungen

Der Hub speichert Schlüssel und Passwörter verschlüsselt auf Ihrem eigenen Computer. Er verbindet sich mit den externen Adressen, die die folgenden Tabellen aufführen. Für nichts davon müssen Sie etwas tun.

Ihre Dateien, die Repositorys von Gitea und die Volumes der Container bleiben auf ihren eigenen Computern und gelangen nicht in den Hub. Der Hub zeichnet weder Identität noch Adresse der Besucher einer Freigabe auf.

## Gespeicherte Daten

| Daten                                                                                                  | Art der Speicherung                                                 | Wer sie lesen kann                                                                                                                                                   |
| ------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **SSH-Schlüssel**, **Anmeldedaten** und **Token** auf der Seite **Zugangsdaten**                       | Im Tresor, nach dem Speichern nicht mehr angezeigt                  | Der laufende Hub; der Administrator dieses Computers                                                                                                                 |
| Der Abschnitt **Vom Hub erzeugt**: **SMB-Passwort**, **Passwort für Remotedesktop**, **SSH-Schlüssel** | Im Tresor, ein Satz pro Rechner                                     | Passwörter lassen sich in diesem Abschnitt mit **Anzeigen** einblenden, und der Hub protokolliert jedes Anzeigen; von SSH-Schlüsseln erscheint nur der Fingerabdruck |
| Schlüssel von Drittanbietern für den externen Zugriff, siehe die Liste nach der Tabelle                | Im Konfigurationsverzeichnis, mit dem Tresorschlüssel verschlüsselt | Der laufende Hub; der Administrator dieses Computers                                                                                                                 |
| Passwort für das Panel                                                                                 | Nur ein Hashwert                                                    | Niemand                                                                                                                                                              |
| Clients, Agenten                                                                                       | Vom Token nur ein Hashwert, dazu der öffentliche Schlüssel          | Niemand                                                                                                                                                              |
| Beitrittslinks, Freigabelinks                                                                          | Nur ein Hashwert                                                    | Das Panel kann sie nicht erneut anzeigen                                                                                                                             |
| Anmeldedateien von AI-Abonnements                                                                      | Im Zustandsverzeichnis, nicht in Sicherungen enthalten              | Der Administrator dieses Computers                                                                                                                                   |

![Der Abschnitt Vom Hub erzeugt auf der Seite Zugangsdaten, die Passwörter verdeckt](/guide/en/hub_what_it_holds_05_generated.webp)

Der externe Zugriff speichert die folgenden Schlüssel von Drittanbietern:

- Virtuelle Netzwerke: der Setup-Key von NetBird, das Netzwerkpasswort und die Konsolenadresse von EasyTier, das Secret des OAuth-Clients von Tailscale.
- frp: das Token des eigenen frp-Servers, der Zugangsschlüssel von SakuraFrp und die Anmeldedaten, die OpenFrp und ChmlFrp nach der Anmeldung liefern. Für ChmlFrp speichert der Hub nur das Aktualisierungstoken des QZhua Account.
- DDNS: das API-Token von Cloudflare, das AccessKey Secret von Alibaba Cloud, der SecretKey von DNSPod oder der DDNS-Schlüssel von Hurricane Electric. AccessKey ID und SecretId werden unverschlüsselt gespeichert.
- Cloudflare Tunnel: das API-Token und das Tunnel-Token.

Auch die Dateien, die frpc und cloudflared zur Laufzeit lesen, enthalten Token. Diese Dateien und der Knotenschlüssel von Tailscale liegen im Zustandsverzeichnis, das nur Administratoren lesen können.

Der Tresor ist mit der **Tresor-Passphrase** verschlüsselt, die Sie im Assistenten festgelegt haben. Zum Ändern der Passphrase führen Sie `sudo nhub vault rekey` aus.

Dieser Computer speichert einen Arbeitsschlüssel, deshalb gibt niemand die Passphrase ein, während der Hub läuft. Nur Administratoren können diesen Schlüssel lesen: unter Linux und macOS root, unter Windows SYSTEM und die Administratoren.

Im Konsolenmodus von EasyTier steht das Token in der Startbefehlszeile des Prozesses. Dort kann jedes lokale Konto dieses Computers es lesen.

Sicherungen enthalten den Hub-Schlüssel in verschlüsselter Form. Nach einer Wiederherstellung auf einem anderen Computer müssen die Geräte deshalb nicht erneut beitreten.

Diese Daten liegen in den folgenden Verzeichnissen:

| Verzeichnis   | Linux                   | macOS                                              | Windows                              |
| ------------- | ----------------------- | -------------------------------------------------- | ------------------------------------ |
| Konfiguration | `/etc/neutrino/hub`     | `/Library/Application Support/Neutrino/hub/config` | `C:\ProgramData\Neutrino\hub\config` |
| Zustand       | `/var/lib/neutrino/hub` | `/Library/Application Support/Neutrino/hub/state`  | `C:\ProgramData\Neutrino\hub\state`  |

Unter Windows prüft das Installationsprogramm die Ordner unter `C:\ProgramData\Neutrino`. Hat ein anderes Konto einen Ordner angelegt oder ist er ein symbolischer Link, benennt das Installationsprogramm ihn um. Danach legt es den Ordner neu an. Eine Verzeichnisverbindung (junction) kann diese Ordner deshalb nicht auf ein anderes Laufwerk verlegen.

## Verbindungen, die der Hub aufbaut

Der Hub selbst baut die folgenden Verbindungen auf:

| Zeitpunkt                                                                                                                                                     | Ziel                                                                                                                                                                                                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Beim Suchen und Installieren von Updates                                                                                                                      | GitHub, CNB                                                                                                                                                                                                                                                                                                |
| Einmal täglich beim Lesen der Versionslisten der Apps; fehlt einer App noch die Liste, eine Stunde später erneut                                              | Der Herausgeber jeder App, meist api.github.com                                                                                                                                                                                                                                                            |
| Beim Installieren einer App oder beim Versionswechsel, wenn Dateien zuerst auf den Hub geladen werden                                                         | Herausgeber und Spiegelserver: GitHub, nodejs.org, npmmirror, der USTC-Spiegel, Microsoft, dl.gitea.com, release.liuyun.io, SourceForge, code.kimi.com; jeder Download wählt die schnellste Quelle                                                                                                         |
| Beim Holen des Installationspakets des Agenten für einen Rechner anderer Art                                                                                  | GitHub, CNB                                                                                                                                                                                                                                                                                                |
| Wenn **Container** die Tags eines Images auflistet                                                                                                            | Docker Hub                                                                                                                                                                                                                                                                                                 |
| Während NetBird, EasyTier oder Tailscale laufen                                                                                                               | Der Verwaltungsserver von NetBird; die Konsole von EasyTier oder die eingetragenen Bootstrap-Peers; der Koordinationsserver von Tailscale, controlplane.tailscale.com, und seine Relay-Server                                                                                                              |
| Beim Speichern des OAuth-Clients von Tailscale, beim Beitritt des Hubs zum Tailnet, beim Erzeugen eines Client-Links, beim Beitritt eines Clients zum Tailnet | api.tailscale.com, um einen Einmalschlüssel zu erzeugen                                                                                                                                                                                                                                                    |
| Nach dem Einschalten des eigenen frp-Servers                                                                                                                  | Der eingetragene Server                                                                                                                                                                                                                                                                                    |
| Beim Anmelden bei SakuraFrp, OpenFrp oder ChmlFrp oder beim Aktualisieren                                                                                     | api.natfrp.com; api.openfrp.net und access.openfrp.net; QZhua Account unter account-api.qzhua.net und cf-v2.uapis.cn; jeder Server der Liste (zum Messen der Latenz)                                                                                                                                       |
| Nach dem Einschalten von SakuraFrp, OpenFrp oder ChmlFrp und der Wahl eines Tunnels                                                                           | Der Server dieses Tunnels                                                                                                                                                                                                                                                                                  |
| Während das SSH-Relay läuft                                                                                                                                   | Ihr VPS                                                                                                                                                                                                                                                                                                    |
| Nach dem Einschalten von DDNS alle 5 Minuten, außerdem beim Speichern der Einstellungen                                                                       | Dienste, die die öffentliche IPv4-Adresse abfragen: nacheinander 1.1.1.1, api.ipify.org und ipv4.icanhazip.com, ohne Ergebnis dann myip.ipip.net, ddns.oray.com und ipv4.ddnspod.com; der gewählte Dienstanbieter: api.cloudflare.com, alidns.aliyuncs.com, dnspod.tencentcloudapi.com oder dyn.dns.he.net |
| Beim Anwenden oder Vergessen des API-Tokens von Cloudflare Tunnel; einmal nach dem Start des Hubs zum Lesen der Domainliste                                   | api.cloudflare.com                                                                                                                                                                                                                                                                                         |
| Nach dem Einschalten von Cloudflare Tunnel                                                                                                                    | Das Edge-Netzwerk von Cloudflare, mit dem cloudflared dauerhaft verbunden bleibt                                                                                                                                                                                                                           |
| Wenn das AI-Gateway eine Anfrage weiterleitet                                                                                                                 | Die hinzugefügten Anbieter oder der Dienst, zu dem das Abonnementkonto gehört                                                                                                                                                                                                                              |
| Nach dem Einschalten des Proxys                                                                                                                               | Ihre Exit-Knoten; die Referenz-URL, standardmäßig www.msftconnecttest.com; GitHub, wenn Sie auf **Geodaten aktualisieren** klicken                                                                                                                                                                         |

## Verbindungen, die nicht vom Hub ausgehen

Manche Dateien lädt der Rechner, der eine App installiert, selbst herunter: aus npm-Registrys, Container-Registrys, PyPI und CTAN-Spiegeln.

Öffnet ein Besucher einen Freigabelink, lädt der Browser die Seite von der Freigabeseite und verbindet sich dann mit Ihrem Verbindungsport.

DNS und Zeitsynchronisierung übernimmt das Betriebssystem.

Die vorigen Tabellen nennen nur die Verbindungen von Neutrino Hub selbst. Welche Adressen die mitgelieferten Programme und die einzelnen Apps aufrufen, steht in deren eigener Dokumentation.
