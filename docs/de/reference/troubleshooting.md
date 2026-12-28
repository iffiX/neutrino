---
description: "Neutrino Hub nennt für jede Meldung und jeden Fehlercode auf dem Bildschirm die Ursache und die Lösung."
---

# Fehlerbehebung

Zu jeder Meldung und jedem Fehlercode auf Ihrem Bildschirm finden Sie in den folgenden Einträgen die Ursache und die Lösung.

Die Einträge sind nach Bildschirm gruppiert. Jeder nennt zuerst die Ursache, dann die Lösung. Mit Strg+F suchen Sie nach dem Text oder dem Code auf Ihrem Bildschirm. Die häufigsten Einträge sind diese.

- [**Nach wiederholten Fehlversuchen gesperrt.**](#zugriff-auf-das-panel-und-anmeldung): Führen Sie `sudo nhub unlock` aus.
- [Panel-Passwort vergessen](#zugriff-auf-das-panel-und-anmeldung): Führen Sie `sudo nhub reset password` aus.
- [**Der Hub hat nicht geantwortet**](#client-die-zeile-des-hubs): Prüfen Sie, ob der Hub läuft, und schalten Sie dann einen externen Zugriff ein, siehe [Externer Zugriff: eine Methode wählen](/de/access/ways_in)
- [**Hub-Schlüssel stimmt nicht überein**](#client-die-zeile-des-hubs): Der Hub wurde zurückgesetzt. Klicken Sie auf **Verlassen** und treten Sie mit einem neuen Link bei.
- [`agent_offline`](#allgemeine-fehler): Führen Sie auf diesem Rechner `sudo nagent status` aus.
- [`download_failed`](#rechnerseite-installieren-starten-deinstallieren): Prüfen Sie das Netzwerk dieses Rechners und des Hubs. prüfen
- [**Dieser Link ist nicht mehr gültig.**](#freigabelinks): Die Freigabe ist beendet. Erzeugen Sie einen neuen Freigabelink

![Die Hub-Seite des Clients, die Zeile zeigt Hub-Schlüssel stimmt nicht überein](/guide/en/reference_troubleshooting_01_untrusted.webp)

## Allgemeine Fehler

### `agent_offline`

Der Rechner, den Sie nutzen möchten, ist gerade nicht mit dem Hub verbunden. So stellen Sie die Verbindung wieder her:

1. Führen Sie auf diesem Rechner `sudo nagent status` aus und sehen Sie sich die Zeilen `service` und `heartbeat` an.
1. Ist der Dienst gestoppt, führen Sie `sudo nagent start` aus.
1. Warten Sie im Panel, bis der Rechner online ist, und versuchen Sie es dann erneut.

### `hub_unreachable`

Der Verbindungsport des Hubs ist nicht erreichbar. Standardmäßig ist das Port 8443. So stellen Sie die Verbindung wieder her:

1. Prüfen Sie, ob der Computer des Hubs eingeschaltet ist, und führen Sie dann `nhub status` aus. Die Zeile `transport` muss `running` zeigen.
1. Sind Sie nicht im LAN des Hubs, prüfen Sie, ob auf der Seite **Externer Zugriff** eine Methode eingeschaltet ist.
1. Prüfen Sie auf der Seite **Netzwerk** den **Freigabebereich**. Das Netzwerk, das Sie nutzen, muss dort eingeschaltet sein.

### `permission_denied`

Dieser Client hat diese Art von Berechtigung nicht, oder die Berechtigung umfasst diesen Rechner nicht.

Klicken Sie im Panel auf der Seite **Clients** in der Zeile dieses Clients auf **Berechtigungen**. Schalten Sie die passende Berechtigung ein und klicken Sie auf **Berechtigungen anwenden**.

### `control_unavailable`

Der Hub ist beschäftigt und hat nicht rechtzeitig geantwortet. Das gilt als Verzögerung: Das Programm versucht es automatisch erneut, Sie müssen nichts tun.

### `result_too_large`

Die Antwort des Rechners war größer als die 65 536 Byte (64 KiB), die ein Eintrag fasst. Der Agent sendet deshalb stattdessen diesen Code. Das Panel zeigt **Die Antwort des Rechners war größer als die 65536 Byte, die ein Eintrag fasst.**

### `vault_locked`

Auf diesem Rechner fehlt der Arbeitsschlüssel des Tresors, deshalb kann der Hub die Zugangsdaten nicht lesen.

Stellen Sie auf der Seite **Einstellungen** eine Sicherung wieder her und geben Sie die Tresor-Passphrase ein, die beim Anlegen dieser Sicherung galt.

## Zugriff auf das Panel und Anmeldung

### Der Browser öffnet die Adresse des Panels nicht

Der Dienst läuft nicht, der Port hat sich geändert, oder Ihr Gerät liegt nicht im **Freigabebereich**. So finden Sie die Ursache:

1. Führen Sie auf dem Computer des Hubs `nhub status` aus. Die Zeile `web` muss `running` zeigen.
1. Führen Sie `sudo nhub open --print` aus, um die Adresse anzuzeigen, unter der das Panel erreichbar ist.
1. Prüfen Sie im Panel auf der Seite **Netzwerk** die **Ports** und den **Freigabebereich**.

### Abgemeldet nach einer Änderung des Panel-Ports oder dem Umschalten auf HTTPS

Die Änderung beendet alle Sitzungen, das ist normal. Melden Sie sich unter der neuen Adresse, die der Browser öffnet, erneut an.

### Eine alte Sitzung in diesem Browser blockiert diese Anmeldung

Der Browser hat noch eine alte Anmeldung für den HTTPS-Port gespeichert. Klicken Sie auf **Alte Sitzung löschen** und melden Sie sich dann an.

### Nach wiederholten Fehlversuchen gesperrt

Das Passwort wurde zu oft hintereinander falsch eingegeben. Führen Sie auf dem Computer des Hubs `sudo nhub unlock` aus. Der Befehl hebt auch die SSH-Sperre auf.

### Panel-Passwort vergessen

Das Panel-Passwort lässt sich nicht auslesen, nur ersetzen. So ersetzen Sie es:

1. Führen Sie auf dem Computer des Hubs `sudo nhub reset password` aus.
1. Geben Sie `y` ein und danach das neue Passwort. Alle werden abgemeldet. Melden Sie sich dann mit dem neuen Passwort erneut an.

### Tresor-Passphrase vergessen

Sicherungen mit der alten Passphrase lassen sich nicht mehr öffnen. Der laufende Hub arbeitet weiter. So beginnen Sie mit einer neuen Passphrase:

1. Führen Sie `sudo nhub vault rekey` aus und legen Sie eine neue Passphrase fest.
1. Laden Sie auf der Seite **Einstellungen** eine neue Sicherung herunter und verwenden Sie künftig diese.

### `setup_in_progress`

Der Assistent dieses Hubs läuft bereits. Warten Sie, bis der Assistent fertig ist, oder kehren Sie zur Seite des Assistenten zurück und machen Sie dort weiter.

## HTTPS-Zertifikat des Panels

Die folgenden Einträge betreffen nur den HTTPS-Port des Panels. Mit der Verbindung der Geräte zum Hub haben sie nichts zu tun.

### Der Browser meldet ein nicht vertrauenswürdiges Zertifikat

Auf diesem Gerät ist das Zertifikat des Hubs noch nicht installiert. Klicken Sie auf der Seite **Einstellungen** auf **Zertifikat installieren**, folgen Sie den Schritten und starten Sie den Browser neu.

### HTTPS einschalten ist grau

**HTTPS einschalten** ist grau und zeigt **Das Zertifikat installieren und den Browser neu starten.** Die Ursache: Dieser Browser vertraut dem Zertifikat des Hubs nicht. So schalten Sie HTTPS ein:

1. Klicken Sie auf der Seite **Einstellungen** auf **Zertifikat installieren**, folgen Sie den Schritten und starten Sie den Browser neu.
1. Öffnen Sie das Panel über die `http://`-Adresse und klicken Sie auf **HTTPS einschalten**.

### Firefox warnt auf demselben Computer, Chrome nicht

Firefox führt eine eigene Zertifikatsliste. Führen Sie deshalb die Firefox-Schritte unter **Zertifikat installieren** noch einmal aus.

### Nach einer Änderung der Einstellungen warnt jeder Browser

Jemand hat auf **Zertifikat neu erstellen** geklickt. Jedes Gerät muss das Zertifikat dann neu installieren und den Browser neu starten.

### Der Browser meldet, das Zertifikat gehöre zu einem anderen Namen

Die Adresse in der Adressleiste steht nicht im Zertifikat. Öffentliche Adressen enthält das Zertifikat nicht. Öffnen Sie das Panel über einen Namen oder eine Adresse, die das Zertifikat aufführt.

### `https_authority_missing`

Dieser Hub hat noch keine Zertifizierungsstelle. Erzeugen Sie zuerst eine auf der Seite **Einstellungen**.

### `https_reset_over_https`

Das Zertifikat lässt sich nur über die HTTP-Adresse neu erstellen. Öffnen Sie das Panel über die `http://`-Adresse und versuchen Sie es erneut.

## Seite Einstellungen und Assistent

Beim Wiederherstellen einer Sicherung kann ein Fehlercode mit `backup_` oder `vault_passphrase_` beginnen. Dann hat der Hub nichts wiederhergestellt, und Ihre Einstellungen sind unverändert. Die letzten drei Codes dieses Abschnitts erscheinen beim Aktualisieren des Hubs.

### `backup_wrong_extension`

Die gewählte Datei ist keine Sicherung, die das Panel exportiert hat. Wählen Sie eine Sicherungsdatei, die das Panel heruntergeladen hat.

### `backup_unrecognized`, `backup_corrupt`

Der Hub erkennt diese Datei nicht, oder die Datei ist beschädigt. Verwenden Sie eine andere Sicherung.

### `backup_mode_unavailable`

Dieser Hub hat den Netzwerkmodus der Sicherung nicht. Verwenden Sie eine andere Sicherung oder einen Hub der passenden Ausgabe.

### `vault_passphrase_needed`, `vault_passphrase_wrong`

Die Passphrase fehlt oder ist falsch. Geben Sie die Tresor-Passphrase ein, die beim Anlegen dieser Sicherung galt.

### Dateien wiederhergestellt, aber das Anwenden ist laut Dialog nicht abgeschlossen

Die Dateien sind wiederhergestellt, aber ein Schritt beim Anwenden ist fehlgeschlagen. Beheben Sie die Ursache, die der Dialog nennt, und führen Sie dann `sudo nhub apply` aus.

### `health_gate_failed`

Die neue Version hat nicht innerhalb der Frist geantwortet, deshalb hat der Hub die alte Version wiederhergestellt. Suchen Sie die Ursache in den Protokollen und aktualisieren Sie erneut.

### `disk_space_short`

Auf der Festplatte fehlt der Platz für die neue Version. Geben Sie Speicherplatz frei und aktualisieren Sie erneut.

### `release_major`

Eine neue Hauptversion lässt sich nicht direkt im Panel aktualisieren. Folgen Sie von Hand der Upgrade-Anleitung, zum Beispiel [Upgrade von 0.5](/de/hub/upgrade).

## Seite Zugangsdaten

### `key_is_public`

Sie haben einen öffentlichen Schlüssel eingefügt. Fügen Sie hier den passenden privaten Schlüssel ein, also die Datei ohne `.pub`.

### `key_passphrase_needed`

Dieser private Schlüssel ist mit einer Passphrase geschützt. Geben Sie die Passphrase mit ein.

## Seite Agents

### `unsupported_remote_install`

**Per SSH hinzufügen** installiert nur unter Linux. Installieren Sie in diesem Fall den Agenten zuerst auf diesem Rechner und verwenden Sie dann **Per Link hinzufügen**.

### `key_passphrase_not_stored`

Der Dialog von **Per SSH hinzufügen** oder **Neu installieren** zeigt **Dieser Schlüssel ist mit einer Passphrase geschützt, und der Hub kann ihn nicht öffnen. Den Schlüssel auf der Seite Zugangsdaten mit seiner Passphrase hinzufügen.** Der Hub hat diesen Schlüssel gespeichert, aber nicht seine Passphrase. Klicken Sie auf der Seite **Zugangsdaten** auf **Schlüssel hinzufügen**, fügen Sie den privaten Schlüssel ein und füllen Sie **Schlüssel-Passphrase** aus. Wählen Sie dann im Dialog den neuen Schlüssel.

### `install_credentials_invalid`

Dieser Rechner nimmt diese Anmeldedaten nicht an. Prüfen Sie Benutzernamen, Schlüssel oder Passwort.

### `agent_package_missing`

Der Hub hat kein Agent-Paket für diese Plattform. Installieren Sie den Agenten auf diesem Rechner mit dem Installationsskript.

### `transport_key_missing`

Der Verbindungsport ist noch nicht bereit. Erzeugen Sie den Link später erneut.

### `wol_no_mac`

Dieser Rechner hat noch nie eine MAC-Adresse gemeldet und lässt sich deshalb nicht aufwecken. Ist er einmal online gewesen, lässt er sich künftig aufwecken.

### `reinstall_failed`, `update_failed`

Neuinstallation oder Update des Agenten ist fehlgeschlagen. Führen Sie das Installationsskript auf diesem Rechner erneut aus.

## Seite Externer Zugriff

Diese Einträge betreffen jede Art von externem Zugriff.

### Tresor gesperrt

Das entspricht dem vorigen Eintrag `vault_locked`. Stellen Sie auf der Seite **Einstellungen** eine Sicherung wieder her.

### `overlay_switch_failed`

Der Hub konnte das Programm eines externen Zugriffs nicht starten oder stoppen. Der Grund steht hinter dem Code. Beheben Sie ihn und klicken Sie erneut auf die Schaltfläche zum Anwenden.

## Seite Externer Zugriff: virtuelle Netzwerke

### `overlay_subnet_overlap`

Der Adressbereich des virtuellen Netzwerks überschneidet sich mit einem anderen virtuellen Netzwerk oder mit dem Netzwerk dieses Rechners. Ändern Sie die Adresse von EasyTier oder ändern Sie auf der Seite **Netzwerk** die LAN-Adresse. Den Adressbereich von NetBird ändern Sie in seiner Konsole, siehe [Den von NetBird vergebenen Adressbereich ändern](/de/access/netbird#den-von-netbird-vergebenen-adressbereich-andern).

### `overlay_range_blocked`

Der Adressbereich dieses virtuellen Netzwerks überschneidet sich mit dem eigenen Netzwerk dieses Rechners, deshalb ist es nicht gestartet. In der Tabelle **Adressbereiche der virtuellen Netzwerke** auf der Seite Externer Zugriff trägt die betroffene Zeile die Markierung **Überschneidung**. Dahinter steht, wo Sie den Bereich ändern. Bei EasyTier im manuellen Modus klicken Sie in den Einstellungen auf **Anderen Bereich wählen**.

### `easytier_range_exhausted`

Alle Adressbereiche in `10.0.0.0/8` sind bereits von virtuellen Netzwerken belegt, und **Anderen Bereich wählen** findet keinen freien. Schalten Sie ein virtuelles Netzwerk aus, das Sie nicht mehr nutzen, damit ein Bereich frei wird. Versuchen Sie es dann erneut.

### `easytier_range_console`

Bei EasyTier im Konsolenmodus ändern Sie den Adressbereich in der EasyTier-Konsole in den Einstellungen dieses Netzwerks. Im Panel lässt er sich nicht ändern.

### `overlay_route_overlap`

Eine Route des virtuellen Netzwerks überschneidet sich mit dem Netzwerk dieses Rechners. Ändern Sie diese Route in der Konsole, die dieses virtuelle Netzwerk verwaltet.

### `overlay_default_route_refused`

Die Konsole hat dem Hub eine Standardroute übermittelt. Der Hub hat sie gelöscht und erreicht das Internet weiterhin über seinen eigenen Uplink. Löschen Sie diese Route auch in der Konsole.

### `overlay_not_integrated`, `overlay_not_supported`

Das Installationspaket dieses Hubs enthält dieses virtuelle Netzwerk nicht, oder es gibt keine Version für diesen Rechner. Verwenden Sie eine andere Art von externem Zugriff.

### `overlay_leave_failed`

Beim Klick auf **Verlassen** konnte der Hub das Netzwerk von NetBird oder Tailscale nicht verlassen. Der Grund steht hinter dem Code. Beheben Sie ihn und klicken Sie erneut auf **Verlassen**.

### `easytier_config_server_invalid`

Die Adresse der Konsole ist falsch. Kopieren Sie sie erneut aus der EasyTier-Konsole.

### `easytier_invalid`

Im manuellen Modus ist kein Bootstrap-Peer eingetragen. Geben Sie mindestens einen ein.

### `easytier_secret_missing`

Im manuellen Modus fehlt das Netzwerkpasswort, zum Beispiel nachdem Sie es vergessen haben. Füllen Sie **Passwort des Netzwerks** aus und klicken Sie auf **EasyTier-Einstellungen anwenden**.

### NetBird zeigt nicht beigetreten

Der Hub hat keine NetBird-Identität, oder die Anmeldung ist abgelaufen. Treten Sie mit einem neuen Setup-Key erneut bei.

### NetBird zeigt Verwaltungsebene nicht erreichbar

Der Hub erreicht die Verwaltungsebene von NetBird nicht. Prüfen Sie den Uplink und das DNS dieses Rechners.

### NetBird zeigt läuft nicht

NetBird läuft nicht. Schalten Sie die Karte aus und wieder ein und klicken Sie dann auf **Externen Zugriff anwenden**.

### EasyTier zeigt Noch kein Rechner beigetreten

Auf dem anderen Rechner stimmen Netzwerkname oder Passwort nicht überein. Kopieren Sie den Befehl erneut und führen Sie ihn auf diesem Rechner noch einmal aus.

### `tailscale_invalid`

**Client-ID** oder **Tag** hat das falsche Format, oder **Geheimer Clientschlüssel** ist noch leer. Kopieren Sie Client-ID und Schlüssel erneut aus der Tailscale-Konsole, geben Sie das Tag in der Form `tag:neutrino` ein und klicken Sie auf **OAuth-Client speichern**.

### `tailscale_join_failed`

Der Dienst tailscaled des Hubs konnte dem Tailnet nicht beitreten. Der Grund steht hinter dem Code. Beheben Sie ihn und klicken Sie erneut auf **OAuth-Client speichern**.

### Tailscale zeigt Nicht konfiguriert (`tailscale_not_configured`)

Der Hub ist noch keinem Tailnet beigetreten und hat keinen vollständigen OAuth-Client gespeichert. Füllen Sie **Client-ID**, **Geheimer Clientschlüssel** und **Tag** aus und klicken Sie auf **OAuth-Client speichern**.

### OAuth-Client abgelehnt (`tailscale_oauth_refused`)

Tailscale nimmt diesen OAuth-Client nicht an. Der Client wurde gelöscht, oder ihm fehlt das Schreibrecht für `auth_keys`.

1. Öffnen Sie in der Tailscale-Konsole **Trust credentials** und legen Sie einen neuen OAuth-Client an. Haken Sie dabei das Schreibrecht für `auth_keys` und Ihr Tag an.
1. Klicken Sie in der Zeile **Geheimer Clientschlüssel** auf **Ersetzen** und geben Sie die neue Client-ID und den neuen Schlüssel ein.
1. Klicken Sie auf **OAuth-Client speichern**. Zeigt die Karte **Verbunden**, ist das Problem behoben.

### Tag nicht zulässig (`tailscale_tag_refused`)

Dieser OAuth-Client darf das eingetragene Tag nicht vergeben. Geben Sie in der Tailscale-Konsole das Tag unter `tagOwners` in der Tailnet-Richtlinie ein und fügen Sie es dem OAuth-Client hinzu. Oder ändern Sie **Tag** in ein Tag, das der Client bereits hat. Klicken Sie dann erneut auf **OAuth-Client speichern**.

### Steuerungsserver nicht erreichbar (`tailscale_unreachable`)

Die Server von Tailscale antworten nicht wie erwartet. Prüfen Sie den Uplink und das DNS dieses Rechners und klicken Sie dann auf **OAuth-Client speichern**.

### Keine Verbindung zum Hub über das virtuelle Netzwerk nicht erreichbar

Im **Freigabebereich** ist das virtuelle Netzwerk nicht eingeschaltet. Schalten Sie es auf der Seite **Netzwerk** ein und klicken Sie auf **Freigabebereich anwenden**.

## Seite Externer Zugriff: frp

### `frpc_missing`

Im Installationspaket des Hubs fehlt frpc. Installieren Sie den Hub auf demselben Rechner neu.

### `frps_host_invalid`

**Serveradresse** ist weder eine IP-Adresse noch ein Hostname. Korrigieren Sie sie und klicken Sie auf **Eigenen frp-Server anwenden**.

### Eigener frp-Server zeigt Nicht konfiguriert

**Serveradresse** ist noch leer. Füllen Sie sie aus und klicken Sie auf **Eigenen frp-Server anwenden**.

### `frp_credential_refused`

Der Dienstanbieter nimmt diese Anmeldedaten nicht an. Kopieren Sie den Zugriffsschlüssel erneut oder melden Sie sich erneut an.

### `frp_not_signed_in`, Nicht angemeldet

Sie sind beim Dienstanbieter nicht angemeldet, oder die Anmeldung ist abgelaufen. Melden Sie sich erneut an, siehe [OpenFrp](/de/access/openfrp) und [ChmlFrp](/de/access/chmlfrp). Bei SakuraFrp speichern Sie den Zugriffsschlüssel erneut.

### `frp_tunnel_unknown`

Der gewählte Tunnel steht nicht mehr in der Liste des Kontos. Aktualisieren Sie die Liste und wählen Sie einen aufgeführten Tunnel.

### `frp_vendor_unreachable`

Der Hub hat vom Dienstanbieter keine verwertbare Antwort erhalten. Prüfen Sie den Uplink und das DNS des Hubs und versuchen Sie es erneut.

### `frp_config_unusable`

Die Konfiguration, die der Dienstanbieter geliefert hat, enthält diesen Tunnel nicht. Prüfen Sie ihn in der Konsole des Dienstanbieters und aktualisieren Sie dann.

### Aktiviert, nicht verbunden

Sie sind angemeldet, haben aber noch keinen Tunnel gewählt. Wählen Sie eine Zeile und klicken Sie auf **Tunnel anwenden**.

### Lokaler Port belegt

Ein anderes Programm belegt den lokalen Port. SakuraFrp verwendet 18443, OpenFrp 18444, ChmlFrp 18445 und der eigene frp-Server 18446. Beenden Sie dieses Programm und schalten Sie die Karte aus und wieder ein.

### Anderer roter Text auf der Karte

Tunnel oder Server des Dienstanbieters haben ein Problem, siehe die Seite dieses Dienstanbieters unter [Externer Zugriff: eine Methode wählen](/de/access/ways_in). Beim eigenen frp-Server gehen Sie je nach rotem Text so vor.

- **Anmeldung am Knoten fehlgeschlagen**: Der Server nimmt dieses Token nicht an, oder er verlangt ein Token und keines ist eingetragen. Klicken Sie in der Zeile **Token** auf **Ersetzen** und geben Sie das `auth.token` des Servers ein.
- **Tunnel vom Knoten abgelehnt**: `allowPorts` auf dem Server enthält den Port aus **Öffentlicher Port** nicht. Fügen Sie den Port auf dem Server hinzu oder wählen Sie einen anderen.
- **Knoten nicht erreichbar**: Der Server läuft nicht, oder seine Firewall blockiert den **Serverport**.

## Seite Externer Zugriff: SSH-Relay

### `relay_host_invalid`, `relay_account_invalid`

**Server** oder **Konto** ist leer, enthält ein Leerzeichen oder beginnt mit einem Bindestrich. Das Konto darf außerdem kein `@` enthalten. Geben Sie beim Server nur Hostname oder IP-Adresse ein und das Konto im eigenen Feld.

### `relay_ssh_missing`

Auf diesem Rechner fehlt der OpenSSH-Client. Installieren Sie den OpenSSH-Client und schalten Sie das SSH-Relay dann wieder ein.

### `relay_apply_failed`

Der Hub konnte die Einstellungen des SSH-Relays nicht anwenden. Der Grund steht hinter dem Code. Beheben Sie ihn und klicken Sie erneut auf **SSH-Relay anwenden**.

### SSH-Relay zeigt Verbindung wird hergestellt

Die erste Prüfung ist noch nicht abgeschlossen. Sehen Sie nach einer Minute wieder nach.

### SSH-Relay zeigt Nicht konfiguriert

Server, Konto oder Zugangsdaten sind nicht ausgefüllt. Füllen Sie sie aus und klicken Sie auf **SSH-Relay anwenden**.

### Authentifizierung fehlgeschlagen

Der Server nimmt diesen Schlüssel oder dieses Passwort nicht an. Prüfen Sie `authorized_keys` auf dem Server oder das Passwort.

### Weiterleitung abgelehnt

Der Server lehnt die Listen-Anfrage ab, oder ein anderes Programm belegt diesen Port. Möglicherweise hält auch eine alte Verbindung des Hubs den Port noch. Prüfen Sie die Einstellung `permitlisten` und geben Sie den Port frei.

Fügen Sie in den SSH-Einstellungen des Servers `ClientAliveInterval 15` und `ClientAliveCountMax 3` hinzu und starten Sie SSH neu. Der Server räumt alte Verbindungen dann nach etwa 45 Sekunden ab. Hängt der Port bereits fest, beenden Sie die sshd-Sitzung, die ihn belegt, oder wählen Sie einen anderen Port.

### Öffentlicher Port geschlossen

Die Weiterleitung läuft, aber die öffentliche Adresse antwortet nicht. Beim SSH-Relay prüfen Sie `GatewayPorts` und die Firewall. Beim eigenen frp-Server prüfen Sie, ob die Firewall des Servers den öffentlichen Port durchlässt. Bei anderen frp-Diensten fragen Sie beim Dienstanbieter nach.

### Hostschlüssel geändert

Der Server liefert einen anderen Schlüssel als zuvor. Prüfen Sie, ob Sie den Server neu installiert haben, und klicken Sie erst dann auf **Hostschlüssel vergessen**. Haben Sie ihn nicht neu installiert, machen Sie nicht weiter.

### Server nicht erreichbar

SSH erreicht den Server nicht. Prüfen Sie, ob der Server läuft und ob der SSH-Port richtig eingetragen ist.

## Seite Externer Zugriff: Direkt und DDNS

### `direct_host_invalid`

**Externe Adresse** ist weder eine IP-Adresse noch ein Hostname. Korrigieren Sie sie und klicken Sie auf **Direkt anwenden**.

### `direct_apply_failed`

Der Hub konnte die Einstellungen von Direkt nicht anwenden. Der Grund steht hinter dem Code. Beheben Sie ihn und klicken Sie erneut auf **Direkt anwenden**.

### DDNS zeigt Nicht konfiguriert

Zugangsdaten, Domain oder Subdomain fehlen, oder keiner der beiden Eintragstypen ist angehakt. Bei Hurricane Electric heißt das Feld **Hostname**. Füllen Sie die Felder aus und klicken Sie auf **DDNS anwenden**.

### `ddns_subdomain_invalid`

**Subdomain** ist weder `@` noch ein Hostname. Verwenden Sie nur Buchstaben, Ziffern und Bindestriche. `@` steht für die Domain selbst.

### `ddns_hostname_invalid`

**Hostname** ist kein vollständiger Domainname. Geben Sie den vollständigen Namen ein, unter dem Sie den Eintrag auf dns.he.net angelegt haben, zum Beispiel `home.example.com`.

### `ddns_zone_unknown`

Die gespeicherten Zugangsdaten dürfen diese Domain nicht lesen. Wählen Sie eine Domain aus der Liste. Fehlt sie in der Liste, geben Sie den Zugangsdaten beim Dienstanbieter zuerst das Recht für diese Domain und klicken Sie dann in der Zeile der Zugangsdaten auf **Ersetzen**.

### `ddns_provider_unreachable`

Der Dienstanbieter antwortet nicht wie erwartet. Der Grund steht hinter dem Code. Prüfen Sie den Uplink und das DNS des Hubs und klicken Sie dann auf **DDNS anwenden**.

### `ddns_apply_failed`

Der Hub konnte die Einstellungen von DDNS nicht anwenden. Der Grund steht hinter dem Code. Beheben Sie ihn und klicken Sie erneut auf **DDNS anwenden**.

### DDNS zeigt Aktualisierung fehlgeschlagen

Der Dienstanbieter hat die Aktualisierung abgelehnt. Die Karte zeigt den Wortlaut des Dienstanbieters oder den Grund des Hubs. Gehen Sie je nach Fall so vor und klicken Sie danach erneut auf **DDNS anwenden**.

- Der Dienstanbieter lehnt die Zugangsdaten ab, oder ihnen fehlt das Schreibrecht für DNS-Einträge: Geben Sie den Zugangsdaten beim Dienstanbieter das Recht und klicken Sie dann auf **Ersetzen**.
- Unter diesem Namen gibt es bereits einen CNAME-Eintrag oder eine URL-Weiterleitung: Der Hub überschreibt solche Einträge nicht. Wählen Sie eine andere Subdomain oder löschen Sie den Eintrag beim Dienstanbieter.
- Unter diesem Namen gibt es mehr als einen Eintrag desselben Typs: Behalten Sie beim Dienstanbieter nur einen.
- Hurricane Electric antwortet mit `badauth`: Der DDNS-Schlüssel ist falsch, oder bei diesem Eintrag ist **Enable entry for dynamic dns** nicht angehakt.
- Hurricane Electric antwortet mit `abuse`: Die Aktualisierungen kamen zu häufig. Nach einer Stunde sendet der Hub wieder.

## Seite Externer Zugriff: Cloudflare Tunnel

### `cloudflared_missing`

Im Installationspaket des Hubs fehlt cloudflared. Installieren Sie den Hub auf demselben Rechner neu.

### `cloudflare_no_token`

Es ist noch kein API-Token gespeichert. Füllen Sie **API-Token** aus und klicken Sie auf **Cloudflare Tunnel anwenden**.

### Token abgelehnt (`cloudflare_token_refused`)

Cloudflare nimmt dieses API-Token nicht an. Hinter dem Code steht der Wortlaut von Cloudflare.

1. Legen Sie im Cloudflare-Dashboard ein neues API-Token mit drei Rechten an: Account / Cloudflare Tunnel / Edit, Zone / DNS / Edit und Zone / Zone / Read.
1. Klicken Sie in der Zeile **API-Token** auf **Ersetzen** und fügen Sie das neue Token ein.
1. Klicken Sie auf **Cloudflare Tunnel anwenden**. Zeigt die Karte **Verbunden**, ist das Problem behoben.

### `cloudflare_zone_unknown`

Dieses API-Token darf die gewählte Domain nicht lesen. Geben Sie dem Token für diese Domain das Recht Zone / Zone / Read oder wählen Sie eine andere Domain aus der Liste.

### `cloudflare_subdomain_invalid`

**Subdomain** enthält ein Zeichen, das Cloudflare Tunnel nicht verwenden kann. Verwenden Sie nur Buchstaben, Ziffern, Bindestriche und Punkte.

### Hostname belegt (`cloudflare_hostname_taken`)

Unter diesem Hostnamen gibt es bereits einen DNS-Eintrag, den nicht der Hub angelegt hat. Der Hub überschreibt ihn nicht. Wählen Sie eine andere Subdomain. Nutzt nichts mehr diesen Eintrag, löschen Sie ihn auf der DNS-Seite von Cloudflare und klicken Sie dann auf **Cloudflare Tunnel anwenden**.

### `cloudflare_api_failed`

Cloudflare hat diese Anfrage abgelehnt. Der Wortlaut dahinter nennt oft das fehlende Recht. Prüfen Sie die drei Rechte des Tokens und versuchen Sie es erneut. Tritt der Fehler beim Vergessen des Tokens auf, behält der Hub alle Einstellungen. Sie können später erneut auf **Vergessen** klicken.

### `cloudflare_unreachable`

Cloudflare antwortet nicht. Prüfen Sie den Uplink und das DNS des Hubs und versuchen Sie es erneut. Tritt der Fehler beim Vergessen des Tokens auf, behält der Hub alle Einstellungen. Sie können später erneut auf **Vergessen** klicken.

### Cloudflare Tunnel zeigt Nicht konfiguriert

Es ist noch kein API-Token gespeichert, oder Domain und Subdomain sind noch nicht gewählt. Füllen Sie sie aus und klicken Sie auf **Cloudflare Tunnel anwenden**.

### Cloudflare Tunnel zeigt Fehler

cloudflared hat sich beendet, und die Karte zeigt seine letzte Ausgabezeile. Beheben Sie, was diese Zeile nennt, schalten Sie die Karte aus und wieder ein und klicken Sie dann auf **Externen Zugriff anwenden**.

## Seite Netzwerk

### `network_invalid`

Ein Port, der im **Freigabebereich** eingeschaltet ist, hat die Rolle **Deaktiviert**. Ändern Sie seine Rolle oder schalten Sie seine Freigabe aus.

### `port_out_of_range`

Der Port liegt außerhalb des erlaubten Bereichs. Wählen Sie einen Wert im angezeigten Bereich.

### `port_already_in_use`

Die Seite zeigt **bereits belegt**: Ein anderes Programm verwendet diesen Port. Wählen Sie einen anderen Port oder beenden Sie dieses Programm. Die Ports 18443 bis 18448 gehören zu frp und Cloudflare Tunnel. Weder der Verbindungsport noch der Panel-Port darf sie verwenden.

### `lan_subnet_overlaps`

Die Adressbereiche zweier Netzwerke überschneiden sich. Ändern Sie einen davon.

### `dhcp_range_invalid`

Der DHCP-Bereich ist falsch. Wählen Sie einen Bereich innerhalb dieses Adressbereichs.

### `interface_not_ap_capable`

Diese WLAN-Karte kann nur anderen Netzwerken beitreten. Verwenden Sie eine andere Karte oder lassen Sie diese einem anderen Netzwerk beitreten.

### `wifi_join_failed`

Dieser Rechner kann sich nicht mit dem WLAN verbinden. Prüfen Sie Netzwerkname und Passwort.

### `resolver_required`, `no_exit_node_enabled`, `xray_refused`

Diese drei Codes erscheinen nur in den Exit-Einstellungen. `resolver_required` heißt, es gibt keinen entfernten Resolver. `no_exit_node_enabled` heißt, kein Exit-Knoten ist aktiviert. Hinter `xray_refused` steht die Originalausgabe von xray.

## Rechnerseite: Installieren, Starten, Deinstallieren

Haben Sie die Ursache behoben, klicken Sie erneut auf dieselbe Schaltfläche, um es noch einmal zu versuchen.

### `download_failed`

Keine Downloadquelle konnte diese Datei liefern. Die Meldung nennt jede Quelle mit ihrem Grund. So versuchen Sie es erneut:

1. Prüfen Sie, ob dieser Rechner und der Hub das Internet erreichen.
1. Funktioniert das Netzwerk wieder, klicken Sie erneut auf dieselbe Schaltfläche.

### `no_platform_build`, `module_architecture_unsupported`

Dieses System oder diese Architektur kann die App nicht ausführen. Sehen Sie unter [Unterstützte Plattformen](/de/reference/platforms) nach.

### `install_failed`

Die Installation ist fehlgeschlagen. Die Meldung nennt den Grund. Beheben Sie ihn und klicken Sie erneut auf **Installieren**.

### `install_unconfirmed`

Die Installation ist beendet, aber die Software ist nicht auffindbar. Klicken Sie erneut auf **Installieren**.

### `uninstall_unconfirmed`

Die Deinstallation ist beendet, aber die Software ist noch vorhanden. Klicken Sie erneut auf **Deinstallieren**.

### `module_digest_mismatch`

Die heruntergeladene Datei passt nicht zur Prüfsumme. Versuchen Sie es erneut. Schlägt es wieder fehl, versuchen Sie es über ein anderes Netzwerk.

### `package_manager_busy`

Ein anderes Programm belegt den Paketmanager des Systems seit 5 Minuten, zum Beispiel ein automatisches Systemupdate. Warten Sie, bis das Update fertig ist, und versuchen Sie es dann erneut.

### `module_needed`

Eine App, von der diese App abhängt, läuft nicht. Die Meldung nennt, welche. Nennt die Meldung **Installieren**, klicken Sie auf **Installieren**. Nennt sie **Starten**, klicken Sie auf **Starten**. Für beide Apps startet dann gemeinsam ein neuer Versuch.

### `containers_not_applied`

**Container** kann die Container dieser App nicht ausführen. Beheben Sie zuerst den Fehler auf dem Tab **Container** und klicken Sie dann auf **Starten**.

### `module_in_use`

Eine andere App hängt noch von dieser ab. Die Meldung nennt, welche. Deinstallieren Sie zuerst diese andere App und dann diese.

### `state_not_settled`

Diese App wendet gerade ihre Konfiguration an. Versuchen Sie es später erneut.

### `version_switch_failed`

Die neue Version ist nicht gestartet, die bisherige Version ist wiederhergestellt. Lesen Sie den Grund hinter dem Code oder verwenden Sie die bisherige Version weiter.

### `version_locked`

Die Version dieser App ist festgelegt und lässt sich nicht wählen.

Folgt die Version dem System oder dem Agenten, lassen Sie sie so.

Haben Sie das Programm selbst auf diesem Rechner installiert, listet der Hub nur die vorhandene Version. Beispiele sind Ihr eigenes Podman oder Ollama, oder VSCodium, OpenIDEA oder Grok Build Desktop, die Sie unter Windows für den ganzen Computer installiert haben. Soll die App die Version wechseln können, deinstallieren Sie zuerst Ihre eigene Kopie.

### `apply_failed`

Dieser Rechner kann diese Konfiguration nicht anwenden. Die Meldung nennt den Grund. Beheben Sie ihn und versuchen Sie es erneut.

### `module_obsolete`

Dieses Modul wird nicht mehr unterstützt, siehe [Arten von Apps](/de/deploy/app_kinds#veraltet). Eine bestehende Installation lässt sich starten, stoppen und deinstallieren. Neu installieren, die Version wechseln, Komponenten ändern oder neue Konten aktivieren ist nicht möglich. Ersetzen Sie code-server durch [VSCodium](/de/deploy/vs_codium).

### `components_empty`

Mindestens eine Komponente muss angehakt sein. Um die ganze App zu entfernen, klicken Sie auf **Deinstallieren**.

### `component_unsupported`, `component_unknown`

Dieser Rechner kann diese Komponente nicht installieren. Ein Rechner ohne Desktop kann zum Beispiel kein Desktop-Programm installieren. Das Kästchen einer solchen Komponente ist grau.

### `network_app_not_chosen`

Der **Webdienst** dieses Moduls ist nicht angehakt, deshalb lässt er sich für kein Konto aktivieren. Haken Sie zuerst **Webdienst** an und aktivieren Sie dann das Konto.

### `module_make_failed`

Der Hub konnte aus den Dateien des Herausgebers die Moduldateien von OpenIDEA nicht erstellen. Die Meldung nennt Dateiname und Grund. Prüfen Sie den freien Speicherplatz auf dem Rechner des Hubs und klicken Sie erneut auf **Installieren**, oder wählen Sie eine andere Version.

### Graue Karten

Dieser Rechner kann diese App nicht ausführen. Sehen Sie unter [Unterstützte Plattformen](/de/reference/platforms) nach.

### Wartemeldungen wie Warten auf den Paketmanager des Systems

Eine Meldung wie **Warten auf den Paketmanager des Systems** bedeutet, dass der Vorgang in einer Warteschlange steht. Warten Sie, bis er abgeschlossen ist.

## Rechnerseite: Konten

### `account_unknown`

Dieses Konto gibt es auf dem Rechner nicht. Wählen Sie ein anderes Konto oder legen Sie es zuerst auf dem Rechner an.

### `account_invalid`

Dieser Name ist in dieser App nicht zulässig. Wählen Sie ein anderes Konto.

### `account_duplicate`

Dieses Konto ist bereits hinzugefügt. Sie müssen es nicht erneut hinzufügen.

### `account_no_profile`

Dieses Windows-Konto hat sich noch nie angemeldet, die App braucht aber seinen Benutzerordner. Melden Sie sich einmal mit diesem Konto am Computer an und klicken Sie dann erneut auf dieselbe Schaltfläche. Für Container gilt diese Einschränkung nicht.

### `account_no_login`

Dieses Konto hat keine Login-Shell oder keinen Benutzerordner. Deshalb kann es sich nicht anmelden. Geben Sie dem Konto auf dem Rechner eine Login-Shell und einen Benutzerordner, oder wählen Sie ein anderes Konto.

### `default_account_missing`

Dieser Rechner hat noch kein Standardkonto, deshalb sind alle Module grau. Fügen Sie unter **Verfügbare Konten** das erste Konto hinzu. Es wird zum Standardkonto, siehe [Das erste Konto hinzufügen](/de/deploy/on_a_machine#das-erste-konto-hinzufugen).

### `credential_missing`

Für dieses Windows-Konto ist kein Passwort gespeichert. Klicken Sie unter **Verfügbare Konten** in seiner Zeile auf **Bearbeiten** und füllen Sie **Passwort** aus.

### `credential_invalid`

Windows nimmt dieses Passwort nicht an, zum Beispiel weil es geändert wurde. Geben Sie im Kontoformular oder im Einrichtungsassistenten das richtige Passwort ein.

### `account_logon_refused`

Dieses Konto ist gesperrt, deaktiviert, oder sein Passwort ist abgelaufen. Hinter dem Code steht die Originalmeldung von Windows. Bringen Sie das Konto in Windows in Ordnung.

## Rechnerseite: einzelne Apps

### `page_silent`

Alle Container laufen, aber die Seite der App antwortet seit 5 Minuten nicht. Prüfen Sie, welches andere Programm auf diesem Port lauscht.

### `gitea_git_missing`

Auf dem Mac findet Gitea nach der Installation der Apple-Befehlszeilenwerkzeuge git immer noch nicht. Installieren Sie die Entwicklerwerkzeuge oder git aus Homebrew und klicken Sie dann auf **Installieren**.

### `terms_not_accepted`

Sie haben die Bedingungen von Microsoft auf diesem Rechner noch nicht akzeptiert. Klicken Sie auf dem Tab **VS Code** auf **Bedingungen öffnen und akzeptieren**.

### `cloudcli_npm_install_failed`

Die Installation mit npm ist fehlgeschlagen. Die Ursache steht dahinter. Beheben Sie sie und klicken Sie dann auf **CloudCLI anwenden**.

### `dsh_npm_install_failed`, `dsh_install_out_of_memory`

npm konnte DeepSeek Harness für dieses Konto nicht installieren, oder bei der Installation ging der Arbeitsspeicher aus. Die Ursache steht dahinter. Beheben Sie sie oder geben Sie Arbeitsspeicher frei. Klicken Sie dann erneut auf **DeepSeek Harness anwenden**.

### `grok_build_npm_install_failed`, `grok_build_install_out_of_memory`

npm konnte Grok Build für dieses Konto nicht installieren, oder bei der Installation ging der Arbeitsspeicher aus. Die Ursache steht dahinter. Beheben Sie sie oder geben Sie Arbeitsspeicher frei. Klicken Sie dann erneut auf dieselbe Schaltfläche.

### `minimax_code_npm_install_failed`, `minimax_code_install_out_of_memory`

npm konnte MiniMax Code für dieses Konto nicht installieren, oder bei der Installation ging der Arbeitsspeicher aus. Beheben Sie die Ursache hinter dem Code oder geben Sie Arbeitsspeicher frei. Klicken Sie dann erneut auf dieselbe Schaltfläche.

### `qoder_cli_npm_install_failed`, `qoder_cli_install_out_of_memory`

npm konnte Qoder CLI für dieses Konto nicht installieren, oder der Arbeitsspeicher reichte nicht. Beheben Sie die angezeigte Ursache oder geben Sie Arbeitsspeicher frei. Klicken Sie dann erneut auf dieselbe Schaltfläche.

### `codebuddy_code_npm_install_failed`, `codebuddy_code_install_out_of_memory`

npm konnte CodeBuddy Code für dieses Konto nicht installieren, oder der Arbeitsspeicher ging aus. Beheben Sie die Ursache oder geben Sie Arbeitsspeicher frei. Klicken Sie dann auf **CodeBuddy Code anwenden**.

### `dsh_gateway_failed`

Der Agent konnte die Gateway-Einstellungen in `~/.dsh` dieses Kontos nicht ändern. Die Ursache steht dahinter. Beheben Sie sie und bearbeiten Sie dann dieses Konto. Schalten Sie unter **AI-Tools nutzen das Gateway des Hubs** auf dem Tab **Coding-Agent** die Zeile DeepSeek Harness aus und wieder ein. Klicken Sie dann auf **Speichern**.

### `cloudcli_native_module_failed`

Eine vorkompilierte Datei ließ sich nicht herunterladen. Prüfen Sie, ob dieser Rechner GitHub erreicht, und klicken Sie dann auf **CloudCLI anwenden**.

### `cloudcli_install_out_of_memory`

Bei der Installation mit npm ging der Arbeitsspeicher aus. Schließen Sie andere Programme, um Arbeitsspeicher freizugeben, und klicken Sie dann auf **CloudCLI anwenden**.

### `cloudcli_register_failed`

Dieses CloudCLI hat bereits einen Administrator mit einem anderen Passwort. Nach dem Zurücksetzen oder Neuinstallieren des Hubs verwendet CloudCLI automatisch eine neue Datenbank. Die alten Dateien bleiben erhalten.

### `cloudcli_port_taken`, `code_server_port_taken`, `codeg_port_taken`, `siyuan_port_taken`, `codebuddy_code_port_taken`, `openidea_port_taken`

Die Meldung lautet, der Port **ist belegt**: Ein anderes Programm verwendet ihn. Beenden Sie dieses Programm und versuchen Sie es erneut.

### `ayakaleaf_setup_failed`

Der erste Start ist bei einem Schritt stehen geblieben. Die Meldung nennt den Schritt. Beheben Sie die Ursache und klicken Sie dann auf **Installieren**.

### `ayakaleaf_guest_failed`

Das Gastkonto ließ sich nicht anlegen, deshalb zeigt die Freigabe **fehlgeschlagen**. Beim nächsten Anwenden läuft der Versuch automatisch erneut. Den Grund sehen Sie dahinter.

### `share_name_taken`

Dieser Rechner hat bereits eine Freigabe gleichen Namens. Tritt der Fehler beim Hinzufügen auf, geben Sie der neuen Freigabe einen anderen Namen. Ist die gleichnamige Freigabe eine, die Sie selbst angelegt haben, geht nur die Freigabe von Neutrino nicht online. Die anderen Freigaben laufen normal. Benennen Sie die Freigabe von Neutrino um oder ändern Sie Ihre eigene Freigabe.

### `share_path_missing`

Der freigegebene Ordner existiert nicht, oder der Agent kann ihn nicht lesen. Beim Hinzufügen oder Ändern einer Freigabe speichert das Formular dann nichts, wählen Sie deshalb einen vorhandenen Ordner. Verschwindet der Ordner erst nach dem Hinzufügen, bleibt die Freigabe bestehen und ist bis dahin offline. Taucht der Ordner wieder auf, geht die Freigabe automatisch online.

Brauchen Sie die Freigabe nicht mehr, klicken Sie auf **Entfernen** oder entfernen Sie den Haken bei diesem Konto.

### `share_path_link`

Der freigegebene Ordner ist ein Link, oder der Pfad enthält einen Link. Wählen Sie stattdessen den Ordner, auf den der Link zeigt.

### `share_not_served`

Unter Windows und macOS hat der SMB-Dienst des Systems diese Freigabe abgelehnt. Dahinter steht der Grund des Systems. Die anderen Freigaben laufen normal. Beheben Sie die Ursache und klicken Sie dann auf **Dateifreigabe anwenden**.

### `user_name_taken`

Auf diesem Rechner gibt es bereits ein Konto gleichen Namens, das nicht von der Dateifreigabe angelegt wurde. Ändern Sie dieses Konto.

### `share_users_unknown`

Bei einer Ordnerfreigabe ist kein Konto angehakt, deshalb stellt der Hub sie nicht bereit. Haken Sie ein Konto an oder entfernen Sie die Freigabe.

### `samba_domain_member`

Samba auf diesem Rechner ist Domänenmitglied. Ein solcher Rechner kann die Dateifreigabe nicht verwenden.

### `samba_hosts_allow_no_loopback`, `samba_interfaces_no_loopback`

Die Samba-Konfiguration schließt den lokalen Rechner aus. Fügen Sie in der Samba-Konfiguration `127.0.0.1` und `lo` hinzu.

### `reboot_required`

Für die Installation von WSL muss der Computer neu starten. Klicken Sie auf **Jetzt neu starten**. Nach dem Neustart läuft die Installation automatisch weiter.

### `windows_feature_failed`

Windows kann die Features, die WSL braucht, nicht einschalten. Prüfen Sie, ob der Build 19041 oder neuer ist, und klicken Sie dann auf **Installieren**.

### `podman_install_failed`

Das Installationspaket von WSL oder Podman hat einen Fehler gemeldet. Schlagen Sie dessen Exit-Code nach und klicken Sie dann auf **Installieren**.

### `machine_account_missing`

Dieser Rechner hat noch kein Standardkonto. Unter Windows und macOS laufen Container unter dem Standardkonto. Fügen Sie zuerst das erste Konto hinzu, siehe [Das erste Konto hinzufügen](/de/deploy/on_a_machine#das-erste-konto-hinzufugen).

### `machine_image_missing`

Das Image der virtuellen Maschine fehlt. Klicken Sie auf **Deinstallieren** und dann auf **Installieren**.

### `machine_init_failed`, `machine_set_failed`

Podman kann die virtuelle Maschine nicht anlegen oder ändern. Prüfen Sie, ob die Virtualisierung in der Firmware des Computers eingeschaltet ist, und sehen Sie sich die Ausgabe dahinter an.

### `machine_unreachable`

Die virtuelle Maschine antwortet nicht. Warten Sie direkt nach dem Hochfahren 30 Sekunden. Antwortet sie dauerhaft nicht, klicken Sie auf **Starten**.

### `machine_cpus_invalid`, `machine_memory_invalid`

Die eingetragene Zahl übersteigt, was der Computer tatsächlich hat. Bleiben Sie innerhalb der angezeigten Obergrenze.

### `machine_disk_shrink`, `machine_disk_invalid`

Die Obergrenze der Festplatte ist kleiner als die aktuelle Größe, oder unter Windows wurde 0 eingetragen. Geben Sie die aktuelle Größe oder einen größeren Wert ein.

### `volume_not_shared`

Die virtuelle Maschine erreicht den Ordner des Volumes nicht. Verwenden Sie unter Windows eine fest eingebaute Festplatte und unter macOS einen Ordner unter `/Users`. Sie können auch ein benanntes Volume verwenden.

### `udp_not_forwarded`

Sie haben unter Windows einen UDP-Port veröffentlicht. Windows unterstützt das nicht. Veröffentlichen Sie stattdessen über TCP.

### `container_name_invalid`, `container_name_duplicate`, `container_name_reserved`

**Name** ist ungültig, doppelt vergeben oder beginnt mit `neutrino_`. Ändern Sie den Eintrag unter **Name**.

### `container_hub_owned`

Diesen Container betreibt eine App. Ändern Sie ihn auf dem Tab dieser App.

### `image_invalid`

**Image-Tag** ist leer oder enthält ein Leerzeichen. Geben Sie ein gültiges Tag ein, zum Beispiel `redis:7`.

### `port_mapping_invalid`

**Ports** hat ein falsches Format. Geben Sie die Ports im Format `8080:80` ein und hängen Sie für UDP `/udp` an.

### `service_invalid`, `service_protocol_none`

Ein Port unter **Dienste** ist falsch, oder weder TCP noch UDP ist angehakt. Behalten Sie für jeden Port eine Zeile und haken Sie ein Protokoll an.

### `volume_invalid`, `environment_invalid`, `command_invalid`

**Volumes**, **Umgebungsvariablen** oder **Befehl (optional)** hat ein falsches Format. Korrigieren Sie den Eintrag so, wie die Meldung angibt.

### `mirror_invalid`

**Registry-Mirrors** enthält etwas anderes als einen Hostnamen. Geben Sie nur den Hostnamen ein, ohne `http://`.

### `rdp_takeover_failed`, `rdp_restore_failed`

Ein Schritt beim Starten oder Wiederherstellen von RustDesk ist fehlgeschlagen. Beheben Sie die Ursache hinter dem Code und klicken Sie dann auf **Remotedesktop anwenden**.

### `terminal_account_missing`

Dieser Rechner hat noch kein Konto, deshalb hat das Terminal kein aktiviertes Konto. Fügen Sie das erste Konto hinzu, siehe [Das erste Konto hinzufügen](/de/deploy/on_a_machine#das-erste-konto-hinzufugen).

### `key_missing`

Dem SSH-Server fehlt der Schlüssel, den der Hub erzeugt hat. Klicken Sie erneut auf **SSH-Server anwenden**.

## Seite Dienste

### `entry_unknown`

Die App veröffentlicht ihre Seite nicht mehr, zum Beispiel weil sie gestoppt oder deinstalliert wurde. Laden Sie die Seite neu. Ist die Zeile noch da, klicken Sie erneut auf **Öffnen**.

### `declared_service_name_invalid`

Ein Dienstname darf nur englische Buchstaben, Ziffern, Leerzeichen, `-`, `_` und `.` enthalten. Ändern Sie den Namen und versuchen Sie es erneut.

### `forward_port_unavailable`

Alle Ports von 19000 bis 19099, die der Hub für **Öffnen** verwendet, sind belegt. Schließen Sie nicht mehr benötigte Browser-Tabs von Apps. Nach 30 Minuten werden ungenutzte Ports automatisch frei. Klicken Sie dann erneut auf **Öffnen**.

## AI

Auf dem Smartphone gibt es keine Seite AI.

### `gateway_not_serving`, `gateway_no_models`

Das AI-Gateway hat noch kein verfügbares Modell. Fügen Sie zuerst auf der Seite **AI** einen Anbieter hinzu oder melden Sie sich bei einem Abonnement an.

### `gateway_unreachable`

Das Gateway antwortet nicht. Sehen Sie sich das Protokoll auf der Seite **AI** an. Unter Linux können Sie auch den folgenden Befehl ausführen.

```bash
systemctl status neutrino_hub_cliproxyapi
```

### `gateway_settings_refused`

Das Gateway nimmt diese Einstellungen nicht an. Ändern Sie sie so, wie der Grund hinter dem Code angibt.

### `login_expired`

Diese Anmeldung hat zu lange gedauert. Klicken Sie erneut auf **Anmelden** und schließen Sie die Anmeldung zügig ab.

### `quota_read_failed`

Beim Klick auf **Aktualisieren** hat der Dienstanbieter nicht wie erwartet geantwortet. Die Zahl dahinter ist sein Statuscode; 0 heißt, die Anfrage hat den Dienstanbieter nicht erreicht. Die Kontozeile behält das zuletzt gelesene Kontingent. Klicken Sie etwas später erneut auf **Aktualisieren**.

### `quota_read_unparsed`

Aus der Antwort des Dienstanbieters lässt sich kein Kontingent lesen. Möglicherweise hat er das Format geändert. Die Kontozeile behält das zuletzt gelesene Kontingent, und das Konto selbst funktioniert normal.

### `quota_read_unsupported`

Bei dieser Art von Konto lässt sich das Kontingent nicht lesen, zum Beispiel bei einem Konto von xAI.

### `price_invalid`, `currency_invalid`

Ein Preis muss eine Zahl von 0 bis 10 000 mit höchstens 6 Nachkommastellen sein. Eingabepreis und Ausgabepreis müssen beide ausgefüllt sein. Als Währung sind nur USD und CNY möglich.

### `switch_failed`

cc-switch konnte ein Tool nicht auf das Gateway umstellen. Dahinter stehen die betroffenen Tools und der Grund. Beheben Sie die Ursache und schalten Sie die Zeile dieses Tools aus und wieder ein.

### `no_exit_hub`

Dieser Hub war beim Einschalten nicht verbunden. Warten Sie, bis die Zeile des Hubs **Verbunden** zeigt.

### `no_endpoint`

Der Hub hat diesem Client noch keinen Schlüssel zugeteilt. Widerrufen Sie auf der Seite **AI** seinen Schlüssel, dann teilt der Hub ihm einen neuen zu.

### `ai_tools_managed`

Auf diesem Rechner ist ein Agent installiert, deshalb stellt der Hub seine Tools ein. Stellen Sie die Tools auf seiner Rechnerseite im Kontoformular ein.

### Ein Tool kann sich nicht verbinden

Das Tool verbindet sich mit der Weiterleitung des Clients. Wird der Client geschlossen, endet auch die Weiterleitung. Lassen Sie den Client deshalb laufen.

## Freigabelinks

### Dieser Link ist unvollständig

Beim Kopieren fehlte ein Teil des Links. Kopieren Sie den vollständigen Link erneut.

### Dieser Link ist nicht mehr gültig

Die Freigabe wurde beendet, während die Seite offen war. Erzeugen Sie einen neuen Freigabelink.

### Der Hub ist offline

Der Computer des Hubs ist nicht erreichbar, oder die Freigabe ist beendet. Die Seite versucht es automatisch erneut. Bleibt die Meldung stehen, erzeugen Sie einen neuen Freigabelink.

### Die App lässt sich gerade nicht öffnen

Der Rechner der App ist offline, oder die App ist gestoppt. Sobald sie wieder verfügbar ist, öffnet die Seite die App automatisch.

### Die Leitung ist langsam, Verbindung läuft noch…

Die Leitung ist langsam, und die Seite verbindet sich noch. Steht nach 30 Sekunden noch keine Verbindung, zeigt die Seite **Der Hub ist offline.**

### `web_share_entry_invalid`

Die Seite dieser App lässt sich nicht freigeben. Wählen Sie eine App aus der Liste.

### `web_share_site_invalid`

Die Site ist keine `https://`-Adresse. Geben Sie eine Adresse ein, die mit `https://` beginnt.

### `web_share_unknown`

Diese Freigabe gibt es nicht mehr. Laden Sie die Seite neu.

### `web_share_no_public_address`

Kein externer Zugriff ist eingeschaltet, der aus fremden Netzwerken erreichbar ist. Deshalb erzeugt der Hub keinen Freigabelink. Das Panel zeigt **Zuerst einen aus dem Internet erreichbaren externen Zugriff einschalten: Direkt, DDNS, frps, SakuraFrp, OpenFrp, ChmlFrp oder SSH-Relay.** Dasselbe gilt, wenn nur NetBird, EasyTier, Tailscale oder Cloudflare Tunnel eingeschaltet ist. So beheben Sie den Fehler:

1. Schalten Sie einen dieser Zugriffe ein: Eigener frp-Server, SakuraFrp, OpenFrp, ChmlFrp, SSH-Relay, Direkt oder DDNS, wie [Externer Zugriff: eine Methode wählen](/de/access/ways_in) beschreibt.
1. Erzeugen Sie den Freigabelink erneut, siehe [App-Freigabe](/de/share/web_share).

## Client: die Zeile des Hubs

Ein Zustand mit Countdown bedeutet: Erreicht der Countdown 0, verbindet sich der Client automatisch neu.

### Wechselt ständig zwischen Verbindung wird hergestellt… und Der Hub hat nicht geantwortet

Keine Adresse im Link ist erreichbar, zum Beispiel weil das Smartphone nicht im LAN des Hubs ist. Kehren Sie in das Netzwerk des Hubs zurück oder verbinden Sie sich mit dem virtuellen Netzwerk.

### Der Hub hat nicht geantwortet · neuer Versuch in 5 s

Keine der Adressen dieser Runde hat eine Verbindung hergestellt. Prüfen Sie, ob der Hub läuft. Sind Sie nicht im LAN des Hubs, prüfen Sie, ob ein externer Zugriff eingeschaltet ist, wie [Externer Zugriff: eine Methode wählen](/de/access/ways_in) beschreibt.

### Der Hub ist nicht im virtuellen Netzwerk · neuer Versuch in 5 s

Dieses Gerät ist im virtuellen Netzwerk, erreicht den Hub darüber aber nicht. Prüfen Sie im Panel den Zustand dieses virtuellen Netzwerks und den **Freigabebereich**.

### Kein Netzwerk

Dieses Gerät hat kein Netzwerk. Sobald Sie es mit einem Netzwerk verbinden, zeigt die Zeile wieder den normalen Zustand.

### Hub-Schlüssel stimmt nicht überein · neuer Versuch in 60 s (`hub_untrusted`)

Der Hub wurde zurückgesetzt oder neu installiert, und sein Schlüssel hat sich geändert. So treten Sie erneut bei:

1. Klicken Sie in dieser Zeile auf **Verlassen**.
1. Erzeugen Sie im Panel auf der Seite **Clients** einen neuen Link und treten Sie erneut bei.

### Der Hub nimmt keine neuen Geräte an · neuer Versuch in 60 s (`admission_paused`)

Es gab zu viele fehlgeschlagene Beitritte, deshalb nimmt der Hub vorübergehend keine neuen Beitritte an. Erreicht der Countdown 0, tritt der Client automatisch erneut bei.

### Der Hub kennt dieses Gerät nicht (`binding_unknown`)

Auf der Seite **Clients** des Hubs fehlt dieser Client. Klicken Sie auf **Verlassen** und treten Sie mit einem neuen Link bei.

### Version zu alt · Client aktualisieren (`protocol_too_old`)

Der Client ist älter als der Hub. Installieren Sie die neue Client-Version. Alle beigetretenen Hubs bleiben erhalten.

### Version zu alt (`protocol_too_new`)

Der Client ist neuer als der Hub. Aktualisieren Sie den Hub.

### Beitritt abgelehnt (`ticket_spent`, `role_mismatch`, `hub_key_missing`)

Der Link ist abgelaufen, bereits verwendet oder kein Client-Link, oder die Bindung stammt aus 0.5. Klicken Sie auf **Verlassen** und treten Sie mit einem neuen Link bei.

### Durch einen anderen Client ersetzt · Erneut verbinden (`replaced`)

Ein anderer Client hat sich mit derselben Bindung beim Hub angemeldet. Klicken Sie auf **Erneut verbinden**.

### Vom Hub deaktiviert (`client_disabled`)

Der Bildschirm zeigt **Der Hub hat diesen Client deaktiviert.** Sie haben dieses Gerät im Panel deaktiviert. Klicken Sie im Panel auf der Seite **Clients** auf **Aktivieren**.

### `channel_full`

Der Hub hat die Höchstzahl an Verbindungen erreicht. Das ist kein Fehler. Das Programm behandelt das als Verzögerung und versucht es automatisch erneut.

## Client: das Beitrittsfeld

### `link_not_for_client`

Sie haben einen Link für einen Agenten eingefügt. Erzeugen Sie im Panel auf der Seite **Clients** einen Client-Link.

### `link_unreadable`, `link_incomplete`

Der Link wurde nicht vollständig eingefügt. Kopieren Sie den vollständigen Link aus dem Panel.

## Client: die Zeile des virtuellen Netzwerks

Nach einem Fehler versucht der Client es nicht automatisch erneut. Beheben Sie die Ursache und klicken Sie dann auf **Verwenden**.

### `overlay_join_failed`

Der Beitritt ist fehlgeschlagen. Häufigster Grund: Der Setup-Key lässt sich nur einmal verwenden. Legen Sie einen wiederverwendbaren Setup-Key an und klicken Sie auf der Karte **NetBird** auf **Ersetzen**.

### `overlay_other_network`

Dieses Gerät ist bereits in einem anderen virtuellen Netzwerk. Trennen Sie zuerst die Verbindung zu diesem Netzwerk.

### `overlay_no_address`

Innerhalb von 90 Sekunden kam keine Adresse an. Prüfen Sie, ob dieses Gerät das Internet erreicht, und klicken Sie dann auf **Verwenden**.

### `overlay_daemon_down`, `bundle_missing`

Die Installation ist unvollständig. Installieren Sie den Client neu.

### `overlay_console_invalid`

Die Adresse der EasyTier-Konsole, die der Hub liefert, ist unbrauchbar. Prüfen Sie sie auf der Karte **EasyTier**.

### `overlay_withdrawn`

Der Hub stellt dieses Netzwerk nicht mehr bereit. Schalten Sie es auf der Seite **Externer Zugriff** wieder ein.

### `overlay_not_authorized`

Sie haben auf dem Smartphone nicht auf Zulassen getippt, oder die Berechtigung wurde in den Systemeinstellungen widerrufen. Erteilen Sie die Berechtigung in den Systemeinstellungen und tippen Sie dann auf **Verwenden**.

### Zeigt dauerhaft Verbindung wird hergestellt… mit dem Hinweis, das Gerät sei bei der Konsole registriert

Die EasyTier-Konsole hat das Gerät noch keinem Netzwerk zugeordnet. Ordnen Sie es in der Konsole dem Netzwerk des Hubs zu.

### `overlay_key_failed`

Für den Beitritt zu Tailscale braucht der Client einen Schlüssel vom Hub, ist aber gerade nicht mit ihm verbunden. Verbinden Sie sich über das LAN oder einen anderen externen Zugriff mit dem Hub und klicken Sie dann auf **Verwenden**.

### `overlay_key_refused`

Tailscale nimmt den Schlüssel des Hubs nicht an. Klicken Sie erneut auf **Verwenden**, dann erzeugt der Hub einen neuen Schlüssel.

### `overlay_unknown`

Auf dem Hub läuft kein Tailscale. Schalten Sie Tailscale auf der Seite **Externer Zugriff** des Hubs ein und klicken Sie dann auf **Verwenden**.

### Codes, die mit `tailscale_` beginnen

Mit dem OAuth-Client des Hubs stimmt etwas nicht, deshalb erhält der Client keinen Schlüssel. Der Client zeigt einen der folgenden Codes. Beheben Sie das Problem auf dem Hub, wie [Seite Externer Zugriff: virtuelle Netzwerke](#seite-externer-zugriff-virtuelle-netzwerke) beschreibt.

- `tailscale_not_configured`
- `tailscale_oauth_refused`
- `tailscale_tag_refused`
- `tailscale_unreachable`

## Client: Konfiguration und Details eines Hubs

### `overlay_auto_connect_other`

Bei einem anderen Hub ist **Beim Start verwenden** bereits eingeschaltet, und das darf nur bei einem Hub eingeschaltet sein. Schalten Sie es zuerst unter **Konfigurieren** des anderen Hubs aus und dann hier ein.

### `path_last`

Unter **Pfade** sind alle Schalter aus. Lassen Sie mindestens einen Pfad eingeschaltet und klicken Sie dann auf **Speichern**.

### `config_unwritable`

Der Client konnte seine Einstellungsdatei nicht schreiben. Die Ursache steht dahinter. Beheben Sie sie, zum Beispiel eine volle Festplatte. Klicken Sie dann erneut auf **Speichern**.

### `bench_busy`

Der Hub führt gerade für einen anderen Client einen Leistungstest aus und führt immer nur einen Test aus. Klicken Sie etwas später erneut auf **Test starten**.

### `test_missing`

Dieser Hub hat noch keinen Leistungstest abgeschlossen, deshalb gibt es keinen Bericht zum Exportieren. Klicken Sie zuerst auf **Test starten** und warten Sie, bis er fertig ist.

### `export_failed`

Der Bericht ließ sich nicht am gewählten Ort speichern. Der Grund steht dahinter. Wählen Sie einen beschreibbaren Ordner und exportieren Sie erneut.

## Client: das Programm selbst

### `client_not_running`

Der Client läuft nicht. Führen Sie `nclient gui` aus.

### `client_held`

Auf diesem Computer läuft der Client eines anderen Kontos. Bitten Sie den Benutzer dieses Kontos, den Client über das Symbol im Infobereich zu beenden.

### `root_refused`

Sie haben den Client mit `sudo` gestartet. Starten Sie ihn stattdessen unter Ihrem eigenen Konto.

### `gui_webkitgtk_missing`, `gui_webview2_missing`

Eine Komponente fehlt, die das Fenster braucht. Installieren Sie die Pakete, die die Meldung nennt.

### `transport_unavailable`

Das Transportprogramm läuft nicht. Beenden Sie den Client und öffnen Sie ihn erneut. Schlägt es weiter fehl, installieren Sie den Client neu.

## Client: Seite Apps

### Derzeit nicht erreichbar

Der Rechner oder Dienst, der die App bereitstellt, ist gerade nicht erreichbar. Bringen Sie ihn wieder online.

### `connect_failed`

Dieser Dienst antwortet nicht. Prüfen Sie, ob der Dienst läuft. Prüfen Sie bei einer deklarierten App außerdem die Adresse.

### `port_not_published`

Dieser Rechner veröffentlicht diesen Port nicht mehr. Starten Sie die App auf seiner Seite neu.

### `service_unknown`

Der Hub veröffentlicht diesen Eintrag nicht mehr. Klicken Sie im Client auf **Aktualisieren**.

### `connect_limit`

Dieser Client hat zu viele Verbindungen offen. Beenden Sie nicht benötigte Weiterleitungen oder Programme.

### `port_taken`

Die Seite zeigt, der lokale Port **ist belegt**: Ein anderes Programm verwendet ihn. Wählen Sie über **Konfigurieren** einen anderen Port.

### `app_in_use`

Solange die App verwendet wird, lässt sich ihr lokaler Port nicht ändern. Klicken Sie zuerst auf **Beenden**.

### `app_not_in_use`

Sie haben noch nicht auf **Verwenden** geklickt. Klicken Sie zuerst auf **Verwenden**.

### `web_token_missing`

Der Hub hat kein Token für diese Webseite geliefert. Klicken Sie erneut auf **Öffnen**.

## Client: Seite Dateien

### `mountpoint_invalid`

Der Pfad liegt nicht in Ihrem Benutzerordner. Geben Sie einen Ordner in Ihrem Benutzerordner ein.

### `mountpoint_not_drive_letter`

Unter Windows haben Sie keinen freien Laufwerksbuchstaben gewählt. Wählen Sie einen freien Laufwerksbuchstaben.

### `mountpoint_not_empty`

Dieser Ordner enthält Dateien. Wählen Sie einen leeren Ordner.

### `mountpoint_in_use`

Eine andere Freigabe ist bereits auf diesen Ort eingestellt. Wählen Sie einen anderen Ort.

### `mount_not_authorized`

Das Anmeldefenster wurde geschlossen, oder der Client wurde aus einer Sitzung ohne Desktop gestartet, etwa über ssh. Klicken Sie erneut auf **Einbinden**. Starten Sie den Client unter Linux vom Desktop aus.

### `mount_timed_out`

Das System hat das Einbinden nicht innerhalb von zehn Minuten abgeschlossen. Klicken Sie erneut auf **Einbinden**.

### `mount_tooling_missing`

Die Werkzeuge zum Einbinden fehlen. Installieren Sie das Paket des Clients neu.

### `share_not_mounted`

Diese Freigabe ist noch nicht eingebunden und lässt sich deshalb nicht öffnen. Das Fenster zeigt **Die Freigabe zuerst einbinden.** Klicken Sie zuerst auf **Einbinden** oder führen Sie `nclient file mount` aus.

### `folder_open_failed`

Der Dateimanager des Systems kann den eingebundenen Ordner nicht öffnen. Das Fenster zeigt **Der Dateimanager konnte … nicht öffnen** mit dem Pfad des Ordners an Stelle von „…“. Prüfen Sie, ob auf diesem Computer ein Dateimanager installiert ist, und klicken Sie erneut auf **Öffnen**.

### `pkexec_missing`

Unter Linux fehlt `pkexec`. Installieren Sie es mit dem Paketmanager.

### `credentials_missing`

Die gespeicherten Anmeldedaten sind verloren gegangen. Geben Sie sie über **Konfigurieren** erneut ein.

### `share_login_rejected`

Benutzername oder Passwort ist falsch. Geben Sie sie unter **Konfigurieren** erneut ein.

### `share_hub_login_rejected`

Der Bildschirm zeigt **Die vom Hub übergebene Anmeldung wurde abgelehnt. Die Dateifreigabe dieses Rechners im Panel prüfen.** Klicken Sie im Panel bei diesem Rechner auf den Tab **Dateifreigabe**, dann auf **Konfigurieren** und danach auf **Dateifreigabe anwenden**.

### `share_access_denied`

Der Bildschirm zeigt **Die Anmeldung wurde abgelehnt: Das Passwort ist falsch, oder dieses Konto darf die Freigabe nicht verwenden.** Prüfen Sie dann das Passwort und die bei dieser Freigabe angehakten Konten.

### `share_not_found`

Auf dem Host gibt es diese Freigabe nicht. Prüfen Sie im Panel, ob die Freigabe existiert.

### `share_unreachable`

Der Host ist nicht erreichbar. Das kann auf dem Computer und auf dem Smartphone vorkommen. Sehen Sie sich zuerst die Zeile des Hubs an und bringen Sie dann diesen Rechner online.

### `share_session_conflict`

Windows ist bereits mit einem anderen Konto mit diesem Server verbunden. Trennen Sie zuerst diese Verbindung.

### `files_adapter_unavailable`

Der Client-Daemon-Dienst unter Windows fehlt oder ist gestoppt. Er betreibt den Dateiadapter. Führen Sie `sc query NeutrinoClientDaemon` aus. Fehlt der Dienst, installieren Sie den Client neu.

### `client_not_holder`

Die Zeile der Einbindung zeigt **Der Systemdienst des Clients hat diesen Client nicht angenommen; Client beenden und erneut öffnen**. Der Systemdienst des Clients bindet Freigaben nur für den Client ein, der diesen Computer belegt. Beenden Sie den Client und öffnen Sie ihn erneut.

## Client: Seite Terminal

### Für das Terminal dieses Rechners ist kein Konto aktiviert

Dieser Rechner hat noch kein Konto. Fügen Sie auf seiner Seite das erste Konto hinzu, siehe [Das erste Konto hinzufügen](/de/deploy/on_a_machine#das-erste-konto-hinzufugen).

### `account_not_enabled`

Dieses Konto ist nicht aktiviert. Haken Sie es auf dem Tab **Terminal** an.

### `session_not_owned`

Diese Sitzung wurde an einem anderen Ort geöffnet. Bitten Sie die andere Person, **Freigegeben** einzuschalten, oder öffnen Sie ein neues Terminal.

### `session_unknown`

Die Sitzung ist beendet, zum Beispiel weil der Agent neu gestartet ist. Öffnen Sie ein neues Terminal.

### `unknown_terminal`

Der Hub stellt für diesen Rechner kein Terminal bereit. Wählen Sie einen Rechner aus der Liste.

### Der Hub hat diesen Client deaktiviert, und dieses Terminal wurde beendet

Sie haben dieses Gerät im Panel deaktiviert, und gewöhnliche Terminals enden damit. Klicken Sie im Panel auf der Seite **Clients** auf **Aktivieren** und öffnen Sie ein neues Terminal. Ein Terminal mit eingeschaltetem **Dauerhaft** oder **Freigegeben** zeigt **Getrennt; wartet auf den Hub**. Nach dem Aktivieren verbindet es sich automatisch wieder.

### Der Hub kennt diesen Client nicht mehr, und dieses Terminal wurde beendet

Der Hub hat keinen Eintrag mehr für dieses Gerät, zum Beispiel weil es gelöscht wurde. Treten Sie mit einem neuen Link erneut bei, siehe [Dem Hub beitreten](/de/access/join). Zeigt der Bildschirm **dieses Terminal läuft auf seinem Rechner weiter**, ist es ein dauerhaftes oder freigegebenes Terminal. Nach dem erneuten Beitritt können Sie sich wieder mit dieser Sitzung verbinden.

### Getrennt, und dieses Terminal wurde beendet

Die Netzwerkverbindung ist abgerissen, und gewöhnliche Terminals enden damit. Öffnen Sie nach der Wiederverbindung ein neues Terminal. Soll eine Sitzung einen Netzwerkausfall überstehen, schalten Sie unter dem Terminal **Dauerhaft** ein.

### Getrennt; wartet auf den Hub

Ein dauerhaftes oder freigegebenes Terminal ist bis zur Wiederverbindung getrennt, und sein Befehl läuft auf dem Rechner weiter. Steht die Verbindung wieder, verbindet sich der Client automatisch mit der bisherigen Shell. Sie müssen nichts tun.

### `shell_program_unusable`

Dieses Programm existiert nicht oder lässt sich nicht ausführen. Wählen Sie ein anderes Programm oder lassen Sie **Shell** leer.

## Client: Seite Remotedesktop

### `rdp_viewer_open`

Für diesen Desktop ist bereits ein Viewer offen. Schließen Sie dieses Fenster und klicken Sie dann auf **Verbinden**.

### `rdp_not_shared`

Dieser Rechner hat die Freigabe beendet. Schalten Sie die Freigabe auf seinem Tab **Remotedesktop** ein.

### `rdp_nobody_seated`

Vor dem Bildschirm ist niemand angemeldet. Melden Sie sich an diesem Computer am Desktop an. Ein Linux-Rechner gibt den Anmeldebildschirm frei, wenn vor dem Bildschirm niemand angemeldet ist. Melden Sie sich nach dem Verbinden dort an.

### `rdp_screen_not_allowed`

Der Wayland-Desktop dieses Linux-Rechners hat die Bildschirmfreigabe noch nicht erlaubt. Erlauben Sie sie einmal direkt am Bildschirm.

### RustDesk zeigt `Login screen using Wayland is not supported`

Der Anmeldebildschirm dieses Linux-Rechners verwendet Wayland, und es ist kein eingeschalteter Monitor angeschlossen. RustDesk erhält deshalb kein Bild. Schließen Sie einen Monitor oder einen HDMI-Dummy-Stecker an und klicken Sie dann erneut auf **Verbinden**. Sie können sich auch zuerst an diesem Computer am Desktop anmelden.

### `rdp_permissions_needed`

RustDesk hat auf dem Mac noch keine Berechtigungen. Schalten Sie für RustDesk **Bildschirmaufnahme** und **Bedienungshilfen** ein.

### `rdp_no_desktop`

Diese Sitzung hat keinen Bildschirm. Öffnen Sie den Client in einer Sitzung mit Desktop.

### `rdp_launch_failed`

Der Viewer ließ sich nicht starten. Beheben Sie die Ursache hinter dem Code. Schlägt es weiter fehl, installieren Sie den Client neu.

### `rdp_no_address`

Dieser Rechner hat keine erreichbare Adresse veröffentlicht. Klicken Sie auf seinem Tab **Remotedesktop** erneut auf **Remotedesktop anwenden**.

## Client: Seite SSH

### `ssh_jump_invalid`

Ein Feld des Jump-Hosts ist falsch ausgefüllt, und die Meldung nennt es. Der Name darf nur Buchstaben, Ziffern, Punkte, Bindestriche und Unterstriche enthalten und nicht auf `.nt` enden. Host und Konto dürfen keine Leerzeichen, Anführungszeichen oder @ enthalten. Der Port liegt zwischen 1 und 65535.

Korrigieren Sie das Feld und klicken Sie erneut auf **Speichern**.

### `ssh_jump_name_taken`

Ein anderer Jump-Host trägt bereits diesen Namen. Wählen Sie einen anderen Namen.

### `ssh_jump_unknown`

Der Jump-Host, den Sie bearbeiten, wurde bereits gelöscht, zum Beispiel in einem anderen Fenster oder mit `nclient`. Fügen Sie ihn über **Hinzufügen** erneut hinzu.

### `ssh_jump_via_unknown`

Der unter **Über** gewählte Rechner gehört zu keinem verbundenen Hub. Warten Sie, bis dieser Hub verbunden ist, oder wählen Sie unter **Über** einen anderen Rechner mit offenem SSH.

## Client: Seite Einstellungen

### `update_not_packaged`

Dieser Client wurde nicht aus einem veröffentlichten Installationspaket installiert, er läuft zum Beispiel aus dem Quellcode. Deshalb sucht er nicht nach Updates. Installieren Sie den veröffentlichten Client, siehe [Client installieren](/de/access/install_client).

### `download_failed`

Keine Release-Seite hat die dahinter genannte Datei geliefert, zum Beispiel `latest.json` oder das Installationspaket. Prüfen Sie das Netzwerk dieses Computers und klicken Sie etwas später erneut auf **Nach Updates suchen**.

### `update_no_package`

Das neueste Release enthält kein Client-Paket für dieses System und diese Architektur. Verwenden Sie die aktuelle Version weiter.

### `update_declined`

Sie haben der Anfrage des Systems nach Administratorrechten nicht zugestimmt, deshalb wurde nichts installiert. Klicken Sie erneut auf **Auf … aktualisieren** und stimmen Sie im Berechtigungsfenster des Systems zu.

### `update_install_failed`

Das Installationsprogramm des Systems wurde mit einem Fehler beendet. Dahinter steht sein Exit-Code. Klicken Sie erneut auf **Auf … aktualisieren**. Schlägt es weiter fehl, installieren Sie die neue Client-Version von Hand.

### `update_pkexec_missing`

Auf diesem Linux-Computer fehlt pkexec, über das die Client-Updates laufen. Installieren Sie pkexec mit dem Paketmanager des Systems, oder installieren Sie die neue Client-Version von Hand.

## Auf dem Rechner des Agenten

Was `nagent status` anzeigt, steht unter [nagent-Befehle](/de/reference/nagent).

### `hub_key_missing`

Diese Bindung stammt aus 0.5. Führen Sie `sudo nagent join` mit einem neuen Link aus, siehe [Upgrade von 0.5](/de/hub/upgrade).

### `binding_unknown`, `hub_untrusted`

Der Hub hat keinen Eintrag für diesen Rechner, oder der Schlüssel des Hubs hat sich geändert. So treten Sie erneut bei:

1. Klicken Sie im Panel auf der Seite **Agents** auf **Per Link hinzufügen** und erzeugen Sie einen neuen Link.
1. Führen Sie auf diesem Rechner `sudo nagent join '<link>'` aus.

### `replaced`

Eine andere Sitzung belegt diese Bindung. Starten Sie den Dienst neu oder treten Sie mit einem neuen Link bei.

## Speicherorte der Protokolle

Für Probleme, die die vorigen Einträge nicht abdecken, sehen Sie in den Protokollen nach.

| Protokoll       | Linux                                                              | macOS                                       | Windows                                       |
| --------------- | ------------------------------------------------------------------ | ------------------------------------------- | --------------------------------------------- |
| Hub             | `journalctl -u neutrino_hub_web -n 200`, für andere Dienste ebenso | `/Library/Logs/Neutrino/hub/`               | `C:\ProgramData\Neutrino\hub\log\`            |
| Agent           | `journalctl -u neutrino_agent -n 200`                              | `/Library/Logs/Neutrino/agent/agent.log`    | `C:\ProgramData\Neutrino\agent\log\agent.log` |
| Client          | `~/.config/neutrino/client/client.log`                             | `~/Library/Logs/Neutrino/client/client.log` | `%LOCALAPPDATA%\Neutrino\client\client.log`   |
| Ersteinrichtung | `/var/log/neutrino/hub/setup.log`                                  |                                             |                                               |

Das Protokoll des AI-Gateways steht auch im Panel auf der Seite **AI**.
