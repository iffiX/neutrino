---
description: "Neutrino Hub verwaltet mehrere Computer in einem Panel: Rechner mit Windows, macOS und Linux treten bei, melden ihren Zustand, erhalten Apps aus der Ferne und lassen sich im Panel aufwecken."
---

# Agents

Ein Agent ist das Programm auf einem Rechner, das Apps installiert und ausführt und dem Hub den Zustand des Rechners meldet. Auf der Seite **Agents** im Panel fügen Sie Rechner hinzu, sehen ihren Zustand und verwalten sie.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.1.0" />

Bei der Installation des Hubs erhält derselbe Computer auch einen Agenten, Sie beginnen also mit einem Rechner. Für einen weiteren Computer installieren Sie dort den Agenten und lassen ihn dem Hub beitreten. Danach erscheint der Computer in der unteren Hälfte der linken Seitenleiste des Panels, und Sie können darauf wie auf diesem Computer [Apps installieren](/de/deploy/on_a_machine).

## Unterstützte Systeme

| System                                                                   | Architektur          | Erste Version von Neutrino Hub |
| ------------------------------------------------------------------------ | -------------------- | ------------------------------ |
| Debian 12, Ubuntu 22.04, Fedora, RHEL 9, AlmaLinux 9, Rocky 9 oder neuer | amd64, arm64         | 0.1.0                          |
| Arch, EndeavourOS, Manjaro                                               | amd64                | 0.1.0                          |
| Windows 10 1809 oder neuer                                               | amd64                | 0.5.0                          |
| macOS 13 oder neuer                                                      | Apple Silicon, Intel | 0.5.0                          |

## Inhalt der Seite

Klicken Sie in der linken Seitenleiste des Panels auf **Agents**. Neben dem Titel stehen die Gesamtzahl der Rechner und die Zahl der Rechner, die online sind. In einem breiten Fenster belegt jeder Rechner eine Zeile der Tabelle. In einem schmalen Fenster ist jeder Rechner eine Karte: oben Symbol, Statuspunkt und Name, darunter die übrigen Angaben und unten rechts die Schaltflächen.

![Die Seite Agents mit zwei Rechnern als Karten](/guide/en/hub_agents_01_page.webp)

| Angabe              | Inhalt                                                                                                                                   |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| **Name**            | Symbol, Statuspunkt und Name des Rechners                                                                                                |
| **Adresse**         | Die Adresse des Rechners                                                                                                                 |
| **MAC**             | Die MAC-Adresse des Rechners, die **Aufwecken** braucht                                                                                  |
| **Status**          | Online: Ringe für CPU, Arbeitsspeicher, Datenträger und Temperatur, mit Grafikkarte auch GPU. Offline: **offline** und die Dauer seitdem |
| **Version**         | Die Version des Agenten                                                                                                                  |
| **Zuletzt gesehen** | Wann sich der Agent zuletzt mit dem Hub verbunden hat; **online**, solange er online ist                                                 |

## Rechner hinzufügen

Prüfen Sie vor dem Hinzufügen, ob der andere Computer den Hub erreicht. Dafür sind entweder beide Computer im selben LAN, oder der Hub hat einen [externen Zugriff](/de/access/ways_in) eingeschaltet.

**Per Link hinzufügen** funktioniert für alle Systeme, und Sie führen auf dem anderen Computer zwei Befehle aus. **Per SSH hinzufügen** funktioniert nur für Linux: Der Hub meldet sich per SSH an, installiert den Agenten und lässt den Computer dem Hub beitreten. Läuft auf dem anderen Computer Linux mit SSH-Anmeldung, braucht der Weg über SSH weniger Schritte. In allen anderen Fällen fügen Sie den Rechner per Link hinzu.

### Per Link hinzufügen

1. Klicken Sie in der linken Seitenleiste des Panels auf **Agents** und dann oben rechts auf **Per Link hinzufügen**.

   ![Die Seite Agents, die Schaltfläche Per Link hinzufügen rot markiert](/guide/en/hub_add_machine_01_agents.webp)

1. Geben Sie unter **Name** einen Namen für den anderen Computer ein, zum Beispiel `lab-gpu`; ohne Namen gilt sein Hostname. Klicken Sie auf **Link erzeugen** und im Dialog mit dem Link auf **Kopieren**. Der Link gilt 30 Minuten, und ein neuer Link macht den vorigen ungültig.

   ![Der Dialog mit eingetragenem Namen, die Schaltfläche Link erzeugen rot markiert](/guide/en/hub_add_machine_02_link_dialog.webp "Namen eingeben, auf Link erzeugen klicken")
   ![Der Link und die Schaltfläche Kopieren im Dialog](/guide/en/hub_add_machine_03_link.webp "Auf Kopieren klicken")

1. Öffnen Sie auf dem anderen Computer ein Terminal, unter Windows PowerShell. Führen Sie den folgenden Befehl aus, um den Agenten zu installieren. In Festlandchina wählen Sie die China-Ausgabe, sie lädt schneller herunter.

   ::: code-group

   ```bash [Linux, macOS]
   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- agent
   ```

   ```powershell [Windows]
   & ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) agent
   ```

   ```bash [China-Ausgabe, Linux und macOS]
   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh -s -- agent
   ```

   ```powershell [China-Ausgabe, Windows]
   & ([scriptblock]::Create((irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1))) agent
   ```

   :::

1. Das Skript fordert einmal Administratorrechte an. Unter Linux und macOS geben Sie das Anmeldepasswort dieses Computers ein. Unter Windows klicken Sie im Dialog des Systems auf **Ja**, und das Skript läuft in einem neuen Fenster weiter. Die Installation ist fertig, wenn das Terminal am Ende `Installed` und die Aufforderung zum Beitritt zeigt.

   ```text
   neutrino-agent_0.6.0_amd64.deb matches its SHA256SUMS line
   Installing neutrino-agent_0.6.0_amd64.deb
   ...
   Installed neutrino-agent_0.6.0_amd64.deb
   Next, join this machine to a hub: sudo nagent join '<enrollment link from the hub's Agents page>'
   ```

1. Führen Sie den folgenden Befehl aus und setzen Sie für `<link>` den kopierten Link ein. Erscheint die Rückfrage, ob ein anderer Hub ersetzt wird, geben Sie `y` ein. Unter Windows führen Sie ihn ohne `sudo` im Administratorfenster aus, das das Skript geöffnet hat. Zeigt das Terminal `joined`, ist der Computer dem Hub beigetreten.

   Meldet der Befehl einen ungültigen Link, ist der Link meist abgelaufen oder schon benutzt. Erzeugen Sie dann einen neuen.

   ```bash
   sudo nagent join '<link>'
   ```

   ```text
   joined tcp://192.168.1.20:8443 as 7a30fd786d7941d7b29d148ba0b5f034
   ```

1. Auf der Seite **Agents** im Panel erscheint kurz darauf eine Zeile für den anderen Computer. Neben dem Namen steht ein gelber Punkt. **Zuletzt gesehen** zeigt **unvollständig**, weil der Rechner noch kein Konto hat. Auch in der unteren Hälfte der linken Seitenleiste erscheint sein Name.

   ![Die Seite Agents, die neue Zeile rot markiert, Zuletzt gesehen zeigt unvollständig](/guide/en/hub_add_machine_11_incomplete.webp)

1. Klicken Sie in der Zeile auf **Verwalten**, um die Rechnerseite zu öffnen, und fügen Sie das erste Konto hinzu. Es wird das Standardkonto dieses Rechners. Die Schritte stehen unter [Das erste Konto hinzufügen](/de/deploy/on_a_machine#das-erste-konto-hinzufugen). Danach verschwindet **unvollständig**, und **Zuletzt gesehen** zeigt **online**.

Den Verbindungsstatus prüfen Sie auf dem anderen Computer mit `sudo nagent status`. Zeigt `service` den Wert `running` und `heartbeat` den Wert `ok`, ist die Verbindung in Ordnung.

```text
neutrino-agent 0.6.0
hub        tcp://192.168.1.20:8443
binding    7a30fd786d7941d7b29d148ba0b5f034
service    running
heartbeat  ok. The service holds its session to the hub
```

### Per SSH hinzufügen

Dieser Weg funktioniert nur für Linux. Läuft auf dem anderen Computer kein Linux, bricht die Installation ab und verweist auf den Beitrittslink. Sie brauchen die Adresse des anderen Computers und eine SSH-Anmeldung mit Schlüssel oder Passwort.

1. Für die Anmeldung mit Schlüssel speichern Sie den Schlüssel im Hub: Klicken Sie in der linken Seitenleiste auf **Zugangsdaten** und dann auf **Schlüssel hinzufügen**. Geben Sie unter **Name** einen Namen ein und fügen Sie den ganzen privaten Schlüssel unter **Privater Schlüssel** ein; das ist meist die Datei in `~/.ssh/` ohne die Endung `.pub`. Hat der Schlüssel eine Passphrase, geben Sie sie unter **Schlüssel-Passphrase** ein. Klicken Sie dann auf **Schlüssel speichern**.

   ![Die Seite Zugangsdaten, die Schaltfläche Schlüssel hinzufügen rot markiert](/guide/en/hub_add_machine_05_credentials.webp "Auf Schlüssel hinzufügen klicken")
   ![Das Formular für einen neuen Schlüssel, die Schaltfläche Schlüssel speichern rot markiert](/guide/en/hub_add_machine_06_key_form.webp "Ausfüllen, dann auf Schlüssel speichern klicken")

1. Für die Anmeldung mit Passwort klicken Sie stattdessen auf **Anmeldedaten hinzufügen** und geben **Name**, **Benutzername** und **Passwort** ein. Klicken Sie dann auf **Anmeldedaten speichern**. Verlangt das Konto für sudo ein Passwort, speichern Sie mit demselben Formular auch das sudo-Passwort.

   ![Das Formular für neue Anmeldedaten, die Schaltfläche zum Speichern rot markiert](/guide/en/hub_add_machine_07_login_form.webp)

1. Klicken Sie in der linken Seitenleiste auf **Agents** und dann auf **Per SSH hinzufügen**. Geben Sie **Host**, **Port** (standardmäßig 22) und **Benutzername** ein. Wählen Sie unter **Zugangsdaten** **SSH-Schlüssel** oder **Passwort** und darunter den eben gespeicherten Eintrag. Darf das Konto sudo ohne Passwort nutzen, lassen Sie **Passwort für sudo** leer.

   ![Die Seite Agents, die Schaltfläche Per SSH hinzufügen rot markiert](/guide/en/hub_add_machine_16_ssh_button.webp "Auf Per SSH hinzufügen klicken")
   ![Der ausgefüllte Dialog Per SSH hinzufügen, die Schaltfläche Agent installieren rot markiert](/guide/en/hub_add_machine_12_ssh_filled.webp "Ausfüllen, dann auf Agent installieren klicken")

1. Klicken Sie auf **Agent installieren**. **Installationsausgabe** zeigt den Ablauf, Sie müssen nichts tun. Ein grüner **Exitcode 0** oben rechts bedeutet, dass die Installation fertig ist. Scheitert die Installation, zeigt oben rechts ein roter Exitcode den Grund:

   | Exitcode | Ursache                                                                                                                                       |
   | -------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
   | 1        | Der andere Computer hat das Hochladen der Installationsdatei abgelehnt                                                                        |
   | 255      | Der andere Computer ist nicht erreichbar, hat die Anmeldung abgelehnt, oder sein Hostschlüssel weicht von dem ab, den der Hub gespeichert hat |
   | 95       | Auf dem anderen Computer läuft kein Linux, oder der Hub hat kein passendes Installationspaket                                                 |
   | Andere   | Der eigene Exitcode des gescheiterten Schritts                                                                                                |

   Ein grauer Hinweis **Die Aufgabe endete ohne Ergebnis** oben rechts bedeutet, dass die Installation mittendrin abgebrochen ist. Lesen Sie nach einem Fehler die Meldung unter **Installationsausgabe** und sehen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach. Eine gescheiterte Installation hinterlässt keine Zeile auf der Seite **Agents**. Beheben Sie die Ursache und klicken Sie im selben Dialog erneut auf **Agent installieren**.

   ![Die Installationsausgabe während der Installation](/guide/en/hub_add_machine_13_ssh_output.webp "Installation läuft")
   ![Am Ende der Installationsausgabe steht der Beitritt, oben rechts Exitcode 0](/guide/en/hub_add_machine_14_ssh_done.webp "Zeigt Exitcode 0")

1. Der andere Computer ist dem Hub automatisch beigetreten. Nach einem Klick auf **Schließen** erscheint auf der Seite **Agents** eine neue Zeile, und **Zuletzt gesehen** zeigt **unvollständig**.

   ![Die Seite Agents, die neue Zeile rot markiert, Zuletzt gesehen zeigt unvollständig](/guide/en/hub_add_machine_15_incomplete_ssh.webp)

1. Klicken Sie in der Zeile auf **Verwalten**, um die Rechnerseite zu öffnen, und fügen Sie das erste Konto hinzu. Die Schritte stehen unter [Das erste Konto hinzufügen](/de/deploy/on_a_machine#das-erste-konto-hinzufugen).

## Schaltflächen jeder Zeile

Jeder Rechner hat eine Symbolschaltfläche und sechs Schaltflächen: **Verwalten**, **Umbenennen**, **Aufwecken**, **Neu starten**, **Herunterfahren** und **Entfernen**. In der Tabelle stehen sie rechts in der Zeile, auf einer Karte unten.

![Zwei Karten auf der Seite Agents, jede unten mit sechs Schaltflächen](/guide/en/hub_add_machine_08_row.webp)

### Symbol ändern

Klicken Sie auf das Symbol am Zeilenanfang und wählen Sie in der aufklappenden Liste ein Symbol. Das Panel speichert Ihre Wahl sofort.

![Die aufgeklappte Symbolliste unter der Symbolschaltfläche](/guide/en/hub_agents_02_icon.webp)

### Verwalten

Klicken Sie auf **Verwalten**, um die Rechnerseite zu öffnen. Dort [installieren Sie Apps](/de/deploy/on_a_machine), fügen Konten hinzu und sehen die Überwachung.

### Umbenennen

Klicken Sie auf **Umbenennen**. Der Name wird zu einem Eingabefeld, und rechts bleiben nur **Speichern** und **Abbrechen**. Ändern Sie den Namen und klicken Sie auf **Speichern**.

![Die Schaltfläche Umbenennen der Zeile rot markiert](/guide/en/hub_agents_03_rename_button.webp "Auf Umbenennen klicken")
![Der Name als Eingabefeld, rechts Speichern und Abbrechen](/guide/en/hub_agents_04_renaming.webp "Namen ändern, dann auf Speichern klicken")

Das Umbenennen ändert nur den Namen, den Panel und Clients anzeigen. Der Hostname des Rechners selbst bleibt gleich. Der lokale Name, mit dem ein Client die Apps dieses Rechners öffnet, ändert sich mit. Ebenso ändert sich der SSH-Hostname `<name>.nt`, wobei `<name>` der Name des Rechners ist. Die lokalen Ports bleiben gleich.

### Aufwecken

Klicken Sie auf **Aufwecken**, damit der Hub ein Wake-on-LAN-Signal an den Computer sendet. Die Schaltfläche wirkt nur, wenn der Computer im selben LAN wie der Hub ist. Wake-on-LAN muss außerdem in den Einstellungen der Hauptplatine und im Betriebssystem eingeschaltet sein. Der Hub muss auch die MAC-Adresse gespeichert haben, die Spalte **MAC** ist also nicht leer.

![Die Schaltfläche Aufwecken der Zeile rot markiert](/guide/en/hub_add_machine_09_wake.webp)

### Neu starten und herunterfahren

Klicken Sie auf **Neu starten** oder **Herunterfahren** und bestätigen Sie im Dialog. Der Computer führt den Befehl sofort aus, und alle darauf geöffneten Programme werden geschlossen. Nach dem Herunterfahren kann der Hub den Computer nicht mehr neu starten. Um ihn wieder zu starten, klicken Sie auf **Aufwecken** oder schalten ihn vor Ort ein.

![Der Bestätigungsdialog für Neu starten](/guide/en/hub_agents_05_reboot.webp "Neu starten")
![Der Bestätigungsdialog für Herunterfahren](/guide/en/hub_agents_06_shutdown.webp "Herunterfahren")

### Entfernen

Klicken Sie auf **Entfernen** und bestätigen Sie im Dialog. Der Rechner verlässt den Hub, und seine Module stoppen. Seine Freigaben enden, seine AI-Tools kehren zu ihren eigenen Einstellungen zurück, und seine Desktopfreigabe wird ausgeschaltet.

Agent und installierte Apps bleiben auf dem Computer. Der Rechner braucht einen neuen Link, um erneut beizutreten. Nach dem erneuten Beitritt fügen Sie wieder das erste Konto hinzu, und es wird das neue Standardkonto des Rechners. Die Module kehren mit **gestoppt** in die Liste zurück, und **Starten** nimmt jedes wieder in Betrieb.

Wie Sie sie vollständig entfernen, steht unter [Deinstallation](/de/hub/uninstall).

![Der Bestätigungsdialog für Entfernen](/guide/en/hub_add_machine_10_forget.webp)

## Versionen der Agenten

Nach einem Upgrade des Hubs aktualisiert sich jeder Agent automatisch, sobald er sich mit dem Hub verbindet. Wurde ein Rechner nicht aktualisiert, zeigt seine Zeile **Nicht die Version des Hubs; auf seiner Rechnerseite aktualisieren.** Klicken Sie dann auf **Verwalten** und scrollen Sie ganz nach unten zu **Der Agent selbst**. Klicken Sie dort auf **Agent aktualisieren**. **Neu installieren** in diesem Abschnitt arbeitet über SSH und funktioniert nur unter Linux.

Zeigt der Statuspunkt nach **Agent aktualisieren** einen grünen **Exitcode 0**, ist das Update fertig. Meldet sich der aktualisierte Agent danach nie beim Hub, zeigt der Statuspunkt einen roten **Exitcode 124**. Der Hostschlüssel kann von dem abweichen, den der Hub gespeichert hat, etwa nach einer Neuinstallation des Systems auf diesem Computer. Die Installationsausgabe fordert Sie dann auf, den Rechner zu löschen und neu hinzuzufügen, und endet mit Exitcode 255.

![Der Abschnitt Der Agent selbst, die Schaltfläche Agent aktualisieren rot markiert](/guide/en/hub_add_machine_11_agent_itself.webp)
