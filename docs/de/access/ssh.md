---
description: "Neutrino Hub kümmert sich für Sie um die Schlüssel. Mit ssh, sftp und VS Code Remote-SSH verbinden Sie sich direkt mit jedem Rechner zu Hause, auch von unterwegs."
---

# SSH-Verbindungen

Mit ssh, sftp und der Remote-Entwicklung von VS Code verbinden Sie sich direkt mit jedem Rechner, ohne selbst Schlüssel einzurichten.

Diese Funktion gibt es nur im Desktop-Client. Auf dem Smartphone nutzen Sie die Seite **Terminals**. Dieser Computer braucht die Berechtigung **SSH**. Nach dem Verbinden können Sie alles, was das Konto kann.

## SSH-Verbindungen einschalten

Schalten Sie den SSH-Server auf dem Zielrechner ein und danach den Schalter im Client auf Ihrem Computer.

1. Klicken Sie in der unteren Hälfte der linken Seitenleiste des Panels auf den Zielrechner und klicken Sie auf den Tab **SSH-Server**. Das Standardkonto ist bereits aktiviert und zeigt **läuft**. Für ein anderes Konto haken Sie es unter **Aktivierte Konten** an und klicken Sie auf **SSH-Server anwenden**. Warten Sie, bis auch dieses Konto **läuft** zeigt.

   ![Die Modulliste, der Tab SSH-Server rot markiert](/guide/en/access_ssh_05_tab.webp "Auf SSH-Server klicken")
   ![Die Zeile lab zeigt läuft und den Hostschlüssel](/guide/en/deploy_ssh_02_default_row.webp "Das Standardkonto zeigt läuft")

1. Öffnen Sie den Client auf Ihrem Computer und klicken Sie in der linken Seitenleiste auf **SSH** über **Einstellungen**. Schalten Sie auf der Karte **Rechner** den Schalter **SSH-Programme direkt mit den Rechnern verbinden** ein. Der Schalter wirkt sofort, Sie müssen nichts speichern. Unter der Karte steht für jeden Rechner mit SSH eine Zeile, mit einer Adresse pro Konto, zum Beispiel `lab@my-computer.nt · 127.0.0.1:31407`.

   ![Die Seite SSH, der Schalter SSH-Programme direkt mit den Rechnern verbinden auf der Karte Rechner rot markiert](/guide/en/access_ssh_08_machines.webp)

Statt des Schalters können Sie den folgenden Befehl ausführen, der dasselbe bewirkt. Zum späteren Entfernen führen Sie `nclient ssh config uninstall` aus.

```bash
nclient ssh config install
```

```text
added Include ~/.ssh/neutrino_config to ~/.ssh/config
```

Schalter und Befehl fügen jeweils am Anfang von `~/.ssh/config` eine Zeile `Include` ein und ändern sonst nichts.

## Mit einem Rechner verbinden

Der Hostname ist der Name des Rechners im Panel mit angehängtem `.nt`. Für ein bestimmtes Konto setzen Sie Kontoname und Rechnername in `ssh <account>@<system>.nt` ein. Ohne Kontoangabe gilt das Standardkonto dieses Rechners.

```bash
ssh my-computer.nt
```

Folgt dem Hostnamen ein Befehl, kehrt ssh nach dessen Ende zurück. Schon die erste Verbindung funktioniert ohne Passwort und ohne Schlüssel.

```bash
ssh my-computer.nt uname -sr
```

```text
Linux 5.15.0-198-generic
```

`scp`, `sftp`, `rsync` und `git` funktionieren genauso. `rsync` muss auf beiden Seiten installiert sein.

Für die Remote-Entwicklung in VS Code und JetBrains geben Sie als Hostnamen `<system>.nt` ein.

Programme wie FileZilla lesen die SSH-Konfiguration nicht. Geben Sie dort die lokale Adresse und den Port ein, die auf der Seite **SSH** stehen. `nclient ssh list` gibt sie ebenfalls aus.

```text
my-computer  lab 127.0.0.1:31407
```

## Jump-Hosts

Ein Jump-Host ist ein SSH-Host außerhalb des Hubs, zum Beispiel ein Server Ihrer Hochschule. Ihr Computer erreicht ihn über einen Ihrer Rechner mit SSH. Nach dem Hinzufügen verbinden sich ssh, scp und VS Code mit ihm unter dem Namen, den Sie vergeben.

Prüfen Sie vorher die folgenden Punkte.

- Auf dem Rechner dazwischen läuft ein Agent ab Version 0.7.2, unter Linux, Windows oder macOS.
- Der Rechner dazwischen erreicht den Host, und Sie haben auf dem Host ein eigenes Konto. Am Host melden Sie sich mit Ihrem Passwort oder Schlüssel für diesen Host an. Die vom Hub erzeugten Schlüssel gelten nur für den Rechner dazwischen.
- **SSH-Programme direkt mit den Rechnern verbinden** ist eingeschaltet, oder Sie haben `nclient ssh config install` ausgeführt, siehe [SSH-Verbindungen einschalten](#ssh-verbindungen-einschalten). Sonst findet ssh den Namen des Jump-Hosts nicht.

Der Dialog **Jump-Host hinzufügen** hat die folgenden Felder.

| Feld                          | Eingabe                                                                                                                 |
| ----------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| **Name**                      | Der Name für die ssh-Verbindung, zum Beispiel `server1`; nur Buchstaben, Ziffern, Punkte, Bindestriche und Unterstriche |
| **Host**                      | Domainname oder IP-Adresse des Hosts, zum Beispiel `server1.example.org`                                                |
| **Port**                      | Der SSH-Port des Hosts, standardmäßig 22                                                                                |
| **Über**                      | Der Rechner dazwischen, aus einer Liste gewählt; der Client meldet sich mit dessen Standardkonto an                     |
| **Konto (optional)**          | Ihr Konto auf dem Host. Bleibt das Feld leer, nutzt ssh das Konto aus dem Befehl oder Ihren lokalen Benutzernamen       |
| **Schlüsseldatei (optional)** | Der Pfad eines privaten Schlüssels auf diesem Computer. Bleibt das Feld leer, nutzt ssh Ihre üblichen Schlüssel         |

1. Klicken Sie auf der Seite **SSH** oben rechts auf der Karte **Jump-Hosts** auf **Hinzufügen**. Solange kein Rechner SSH anbietet, ist die Schaltfläche grau.

   ![Die Seite SSH, die Schaltfläche Hinzufügen auf der Karte Jump-Hosts rot markiert](/guide/en/access_ssh_09_jump_add.webp)

1. Füllen Sie im Dialog **Jump-Host hinzufügen** die Felder nach der Tabelle aus und klicken Sie auf **Speichern**. Die Zeile über den Schaltflächen nennt ein Feld mit einem ungültigen Wert.

   ![Der Dialog Jump-Host hinzufügen, die Schaltfläche Speichern rot markiert](/guide/en/access_ssh_10_jump_dialog.webp)

1. Die Karte **Jump-Hosts** erhält eine neue Zeile mit Name, Host und Port. Darunter stehen **über my-computer.nt** und der Name des Hubs. Verbinden Sie sich jetzt im Terminal über den Namen.

   ![Die neue Zeile auf der Karte Jump-Hosts](/guide/en/access_ssh_11_jump_row.webp)

   ```bash
   ssh server1
   ```

Jeder Jump-Host ist ein Abschnitt der Datei `~/.ssh/neutrino_config`, die der Client schreibt. Führen Sie `nclient ssh config show` aus, um sie anzuzeigen.

```text
Host server1
    HostName server1.example.org
    Port 22
    User alice
    ProxyJump my-computer.nt
```

Mit **Bearbeiten** in der Zeile ändern Sie einen Jump-Host. Klicken Sie zweimal auf **Löschen**, um ihn zu entfernen. Sie ihn. Führt kein verbundener Hub mehr den Rechner dazwischen, zeigt die Zeile **Der Rechner, über den er lief, ist nicht mehr vorhanden**. Der Client schreibt dann keinen Abschnitt dafür, und `ssh server1` scheitert. Die Schreibweise in der Befehlszeile steht unter [nclient-Befehle](/de/reference/nclient).

## Hinweise

Verbindungen funktionieren nur, solange der Client läuft. Bei geschlossenem Client meldet ssh, dass der Client nicht läuft. Haben zwei Hubs Rechner mit demselben Namen, lautet der Hostname `<system>.<hub>.nt`. Über einen Rechner mit einem Agenten ab Version 0.7.2 erreichen `ssh -L` und `ProxyJump` jeden Host und Port, den dieser Rechner erreicht.

## Schlüssel

Die Schlüssel liegen in `~/.ssh/neutrino/`, einer für jedes Konto auf jedem Rechner. Der Hub erzeugt sie, und der Client holt sie automatisch. Wenn Sie den letzten Hub verlassen, löscht der Client diese Schlüssel.

Zum Wechseln der Schlüssel klicken Sie im Panel auf der Seite **Zugangsdaten** unter **SSH-Schlüssel** auf **Erneuern**. Alte Schlüssel, die an anderer Stelle gespeichert sind, verlieren sofort ihre Gültigkeit.
