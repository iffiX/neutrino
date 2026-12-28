---
description: "Neutrino Hub behält beim Upgrade von 0.5 auf 0.6 Konfiguration und Tresor. Diese Anleitung bringt Hub, Agenten und Clients Schritt für Schritt auf den neuen Stand."
---

# Upgrade von 0.5

Beim Upgrade von 0.5 auf 0.6 bleiben Konfiguration und Tresor erhalten.

Geräte mit 0.5 können sich nicht mit einem Hub der Version 0.6 verbinden, und der Hub aktualisiert sie nicht. Sie aktualisieren deshalb jeden Rechner und jeden Client einzeln. Legen Sie vorher eine Sicherung an. Gehen Sie in dieser Reihenfolge vor:

1. Klicken Sie auf der Seite **Einstellungen** auf **Sicherung herunterladen** und notieren Sie die Tresor-Passphrase.
1. Führen Sie den Installationsbefehl erneut aus, um den Hub zu aktualisieren.
1. Installieren Sie auf den anderen Rechnern den neuen Agent und treten Sie mit einem neuen Link bei.
1. Installieren Sie auf den Clients die neue Version, klicken Sie auf **Verlassen** und treten Sie mit einem neuen Link bei.

## Änderungen je Teil

| Teil                                    | Automatische Änderung                                                                    | Ihre Aufgabe                                                                |
| --------------------------------------- | ---------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| Hub                                     | Liest Konfiguration und Tresor wie bisher                                                | Den Hub 0.6 installieren                                                    |
| Agent auf dem Rechner des Hubs          | Aktualisiert sich beim Start des Panels auf 0.6 und tritt dem Hub automatisch wieder bei | Nichts                                                                      |
| Andere Rechner                          | Keine Änderung, sie bleiben offline                                                      | Den Agent 0.6 installieren und mit einem neuen Link beitreten               |
| Clients auf Computern und unter Android | Keine Änderung, sie verbinden sich nicht                                                 | 0.6 installieren, auf **Verlassen** klicken, mit einem neuen Link beitreten |
| Panel im Browser                        | Die bisherige Anmeldung gilt nicht mehr                                                  | Das Panel-Passwort erneut eingeben                                          |

## Schritt 1: Sicherung

Öffnen Sie das Panel 0.5. Klicken Sie auf der Seite **Einstellungen** im Abschnitt **Konfigurationsarchiv** auf **Sicherung herunterladen**. Notieren Sie die Tresor-Passphrase, denn eine Wiederherstellung braucht sie.

![Der Abschnitt Konfigurationsarchiv im Panel 0.5, die Schaltfläche Sicherung herunterladen rot markiert](/guide/en/hub_upgrade_01_backup_05.webp)

## Schritt 2: Hub aktualisieren

Führen Sie auf dem Computer des Hubs den Installationsbefehl aus. Nehmen Sie den Befehl Ihrer bisherigen Ausgabe: GitHub für die internationale Ausgabe, CNB für die China-Ausgabe.

::: code-group

```bash [Linux, macOS]
curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh
```

```powershell [Windows]
irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1 | iex
```

```bash [China-Ausgabe, Linux und macOS]
curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh
```

```powershell [China-Ausgabe, Windows]
irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1 | iex
```

:::

Am Ende zeigt das Terminal `The hub was upgraded` und danach die Adresse des Panels. Öffnen Sie diese Adresse und geben Sie das Panel-Passwort erneut ein.

Version 0.6 setzt macOS 13 voraus. Ein älteres macOS aktualisieren Sie vorher. Hat ein Hub 0.5.2 unter Ubuntu 22.04 bereits keinen Internetzugang mehr, starten Sie den Computer nach dem Upgrade einmal neu.

Der Agent auf dem Rechner des Hubs aktualisiert sich nach dem Start des Panels. Danach tritt er dem Hub automatisch wieder bei. Seine Zeile auf der Seite **Agents** behält Namen und Module, ein Link ist nicht nötig.

## Schritt 3: Andere Rechner

Führen Sie die folgenden Schritte auf jedem Rechner einmal aus. Jeder Rechner braucht einen eigenen Link, und ein Link gilt 30 Minuten.

1. Führen Sie den Installationsbefehl des Agenten aus. Die neue Version wird direkt über die alte installiert. Die Befehle stehen unter [Agents](/de/hub/agents).
1. Klicken Sie im Panel auf **Per Link hinzufügen**, lassen Sie **Name** leer und klicken Sie auf **Link erzeugen**.
1. Führen Sie auf dem anderen Computer `sudo nagent join '<link>'` aus und setzen Sie für `<link>` den erzeugten Link ein. Zeigt der Befehl die Abfrage, ob der Hub ersetzt werden soll, geben Sie `y` ein.

Der Rechner kehrt in seine alte Zeile zurück und behält Namen, Symbol, Zugangsdaten und App-Einstellungen. Ein Computer mit neu installiertem Betriebssystem gilt als neuer Rechner und bekommt eine neue Zeile. Klicken Sie bei der alten Zeile auf **Entfernen**, um sie zu löschen.

Unter Linux können Sie stattdessen auf der Rechnerseite im Abschnitt **Der Agent selbst** auf **Neu installieren** klicken. Der Hub installiert den Agenten dann über SSH und lässt ihn beitreten.

## Schritt 4: Clients

1. Installieren Sie 0.6 direkt über die alte Version, siehe [Client installieren](/de/access/install_client).
1. Die Zeile des Hubs zeigt nun, dass sie von 0.5 stammt, und nur **Verlassen** ist anklickbar. Klicken Sie auf **Verlassen** und zur Bestätigung noch einmal.

   ![Die Seite Hubs des Clients, die Zeile stammt von 0.5, die Schaltfläche Verlassen rot markiert](/guide/en/hub_upgrade_03_client_05_row.webp)

1. Klicken Sie im Panel auf der Seite **Clients** auf **Neuer Client-Link**, füllen Sie **Name** aus und klicken Sie auf **Link erzeugen**.
1. Fügen Sie den Link auf einem Computer ein oder scannen Sie den Code mit dem Smartphone. Jeder Link nimmt nur ein Gerät auf. Die Schritte stehen unter [Dem Hub beitreten](/de/access/join).

Bleibt auf der Seite **Clients** eine alte Zeile übrig, löschen Sie sie mit **Löschen**. Für 0.5 gab es keine App für iOS, deshalb richten Sie ein iPhone mit den Schritten einer Neuinstallation ein.

## Änderungen nach dem Upgrade

Panel und Befehle ändern sich so:

- Die Seite **Geräte** heißt jetzt **Agents**.
- Das Panel hat die Seiten **Terminals**, **Dateien** und **Module** nicht mehr. Terminals und Dateien sind jetzt im Client, die Module auf jeder Rechnerseite.
- **Dienst deklarieren** heißt jetzt **App deklarieren**.
- Jede Berechtigung ist nur noch ein oder aus. Bisherige Berechtigungen mit Terminal erhalten automatisch **SSH** dazu.
- Konten wandern automatisch nach **Verfügbare Konten** auf jeder Rechnerseite, und der Schalter für AI-Tools gilt jetzt pro Konto.
- Das ZFS-Modul ist entfernt.
- Der SOCKS-Port ist entfernt. War ein Programm auf diesen Port eingestellt, ändern Sie seine Netzwerkeinstellungen. Ob Datenverkehr über einen Exit-Knoten läuft, legt jetzt nur noch **Route** fest, siehe [Proxy](/de/hub/proxy).
- `nclient join` heißt jetzt `nclient hub join`.

Bei Apps und Freigaben ändert sich Folgendes:

- Die Adressen, die der Client nutzt, sind neu. Öffnen Sie VS Code, code-server und CloudCLI erneut über die Seite **Apps**.
- Beim ersten Anwenden nach dem Upgrade löscht der Agent die Freigaben und die Anmeldungen für Samba, die 0.5 angelegt hat. Die freigegebenen Ordner und ihre Dateien bleiben unberührt. Um weiter freizugeben, schalten Sie die Dateifreigabe für das Konto im Hub wieder ein oder fügen die Ordnerfreigaben erneut hinzu.
- Neutrino Hub löscht die SMB-Benutzer, die die Dateifreigabe früher angelegt hat: `neutrino-<account>`, mit dem Kontonamen als `<account>`. Danach legt es sie nach der neuen Konfiguration als `neutrino_<account>` an. Sie müssen dafür nichts tun.
