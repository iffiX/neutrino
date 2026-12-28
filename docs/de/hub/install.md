---
description: "Neutrino Hub installiert sich mit einem Befehl unter Linux, Windows oder macOS. Nach der Einrichtung im Browser stellen Sie Apps mit einem Klick bereit und erreichen sie vom Smartphone."
---

# Hub installieren

Der Hub ist ein Programm, das Sie auf einem Computer installieren. Das Panel ist seine Webseite.

Sie führen einen Befehl aus und schließen den Einrichtungsassistenten ab. Danach läuft das Panel auf diesem Computer. Apps installieren und Smartphones zum Hub hinzufügen erledigen Sie ab dann im Panel.

Wählen Sie einen Computer, der dauerhaft eingeschaltet bleibt. Ist er aus, können Smartphones und andere Geräte seine Apps nicht nutzen. Der Computer braucht Internetzugang, und Sie brauchen Administratorrechte darauf. Für die Installation registrieren Sie kein Konto.

## Unterstützte Systeme

| System                                                       | Architektur          | Erste Version von Neutrino Hub |
| ------------------------------------------------------------ | -------------------- | ------------------------------ |
| Debian 12, Ubuntu 22.04, Raspberry Pi OS (64 Bit) oder neuer | amd64, arm64         | 0.1.0                          |
| Fedora, RHEL 9, AlmaLinux 9, Rocky 9 oder neuer              | amd64, arm64         | 0.1.0                          |
| Arch, EndeavourOS, Manjaro                                   | amd64                | 0.1.0                          |
| Windows 10 1809 oder neuer                                   | amd64                | 0.5.0                          |
| macOS 13 oder neuer                                          | Apple Silicon, Intel | 0.5.0                          |

## Installationsbefehl ausführen

1. Öffnen Sie auf diesem Computer ein Terminal. Unter Linux öffnen Sie die App **Terminal**, unter macOS **Terminal** unter **Programme** > **Dienstprogramme**. Unter Windows suchen Sie im Startmenü nach **PowerShell** und öffnen sie, ohne **Als Administrator ausführen** zu wählen.

1. Kopieren Sie den folgenden Befehl, fügen Sie ihn in das Terminal ein und drücken Sie die Eingabetaste. In Festlandchina wählen Sie die China-Ausgabe, sie lädt schneller herunter. Die China-Ausgabe enthält weder Proxy noch Seiten-Gateway.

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

1. Fordert das Skript Administratorrechte an, erteilen Sie sie einmal. Unter Linux und macOS geben Sie das Passwort ein, mit dem Sie sich an diesem Computer anmelden, und drücken die Eingabetaste. Bei der Eingabe erscheinen keine Zeichen. Unter Windows klicken Sie im Dialog des Systems auf **Ja**. Das Skript läuft dann in einem neuen Fenster weiter, und alle weiteren Schritte finden in diesem Fenster statt.

1. Warten Sie, ohne etwas zu tun, bis das Skript fertig ist. Es wählt automatisch das Paket für diesen Computer, lädt es herunter, prüft die Prüfsumme und installiert es. Sie müssen dabei nichts tun. Zeigt das Terminal `Waiting up to 300 seconds`, nutzt ein anderes Programm die Paketverwaltung des Systems. Das Skript läuft weiter, sobald dieses Programm fertig ist.

1. Die Installation ist abgeschlossen, wenn das Terminal eine Adresse ausgibt, die mit `http://` beginnt und `?token=` enthält. Für jeden Port des Computers gibt das Terminal eine Adresse aus.

   ```text
   Installed neutrino-hub_0.6.0_amd64.deb
     The hub's service asks the same questions in a browser at:

       http://192.168.1.20:8080/?token=<wizard-token>

   NEUTRINO ─────────────────────────────────────
   ...
     Press Enter to begin:
   ```

Die letzte Zeile lautet `Press Enter to begin:`. Drücken Sie jetzt nicht die Eingabetaste, sonst beantworten Sie die Fragen im Terminal. Lassen Sie das Terminal offen und machen Sie im Browser weiter.

## Einrichtungsassistenten abschließen

Nach **Diesen Rechner einrichten** hat der Assistent sieben Bildschirme. Mit **Weiter** gelangen Sie zum nächsten Bildschirm, mit **Zurück** zum vorigen. Bis Sie auf dem letzten Bildschirm bestätigen, schreibt der Assistent nichts ins System.

Assistent und Panel erscheinen auf Ihrem Bildschirm standardmäßig dunkel. Die folgenden Bilder zeigen zur besseren Lesbarkeit die helle Darstellung mit denselben Schaltflächen und Texten.

1. Öffnen Sie im Browser die Adresse, die das Terminal ausgegeben hat. Kopieren Sie die ganze Zeile, auch den Teil nach `?token=`. Sie können die Adresse auf diesem Computer oder auf einem anderen Computer im selben Netzwerk öffnen. Klicken Sie auf dem ersten Bildschirm auf **Diesen Rechner einrichten**.

   Ist die Sprache des Browsers nicht Deutsch, zeigt die Schaltfläche ihren Text in dieser Sprache, zum Beispiel **Set this box up**. Die Sprache wechseln Sie auf dem nächsten Bildschirm. Zeigt die Seite **Dieser Rechner wartet auf die Einrichtung**, fehlt der Adresse das Token. Kopieren Sie die ganze Zeile aus dem Terminal noch einmal und öffnen Sie sie.

   Der nächste Bildschirm heißt **Sprache**. Klicken Sie auf das Auswahlfeld, wählen Sie **Deutsch** und klicken Sie auf **Weiter**.

   ![Der erste Bildschirm des Assistenten, die Schaltfläche zum Einrichten rot markiert](/guide/en/hub_install_02_wizard_start.webp "Auf Diesen Rechner einrichten klicken")
   ![Das aufgeklappte Auswahlfeld der Sprache, die gewählte Sprache rot markiert](/guide/en/hub_install_03_language.webp "Deutsch wählen, dann auf Weiter klicken")

1. Legen Sie auf dem Bildschirm **Ein Passwort für das Panel, eine Passphrase für den Tresor** das Passwort für das Panel und die Tresor-Passphrase fest und klicken Sie auf **Weiter**.

   - Mit dem **Passwort für das Panel** melden Sie sich am Panel an. Es hat mindestens 8 Zeichen. Geben Sie es darunter bei **Wiederholen** noch einmal ein.
   - Die **Tresor-Passphrase** hat mindestens 16 Zeichen und mischt Kleinbuchstaben, Großbuchstaben, Ziffern und Sonderzeichen. Geben Sie auch sie zweimal ein. Notieren Sie sie, denn eine Wiederherstellung aus einer Sicherung verlangt sie. Ohne die Passphrase lassen sich die Schlüssel in einer Sicherung nicht wiederherstellen.
   - Lassen Sie **HTTPS für das Panel** ausgeschaltet. Sie können es später auf der Seite [Einstellungen: Sicherung, Updates, Passwort](/de/hub/settings) einschalten.

   Wählen Sie auf dem nächsten Bildschirm **Wofür ist dieser Rechner gedacht?** die Option **Server** und klicken Sie auf **Weiter**. Der Modus Server ändert das Netzwerk dieses Computers nicht und passt für Laptops wie für Desktop-PCs. Die übrigen Optionen gibt es nur unter Linux, und sie gelten hier nicht. [Netzwerkmodi: Server, Router, Seiten-Gateway](/de/hub/network) beschreibt sie.

   ![Beide Passwörter sind eingetragen, die Schaltfläche Weiter rot markiert](/guide/en/hub_install_05_passwords.webp "Beide Passwörter festlegen, auf Weiter klicken")
   ![Der Bildschirm zur Wahl des Zwecks, Server rot markiert](/guide/en/hub_install_06_mode_server.webp "Server wählen, auf Weiter klicken")

1. Auf dem Bildschirm **Welche Ports?** ändern Sie nichts und klicken auf **Weiter**. Der Bildschirm listet die Ports dieses Computers, und **erreicht das Internet** markiert den Port, über den dieser Computer ins Internet geht. Ändern Sie **Panel-Port** (8080) oder **HTTPS-Port** (443) nur, wenn ein anderes Programm diesen Port schon belegt. Die beiden Ports müssen verschieden sein.

   Der nächste Bildschirm heißt **Über einen Proxy ins Internet**. Lassen Sie **Hier einrichten** ausgeschaltet und klicken Sie auf **Weiter**. Bei Bedarf richten Sie den Proxy später auf der Seite [Proxy](/de/hub/proxy) ein.

   ![Der Bildschirm Welche Ports?, die Schaltfläche Weiter rot markiert](/guide/en/hub_install_07_network.webp "Nichts ändern, auf Weiter klicken")
   ![Der Bildschirm Über einen Proxy ins Internet, die Schaltfläche Weiter rot markiert](/guide/en/hub_install_08_exit.webp "Ausgeschaltet lassen, auf Weiter klicken")

1. Auf dem Bildschirm **Ihr Konto auf diesem Rechner** ist unter **Konto** bereits ein Konto gewählt, meist Ihr Konto auf diesem Computer. Das gewählte Konto wird das Standardkonto dieses Rechners und lässt sich später nicht ändern. Terminal und Apps laufen unter diesem Konto. Prüfen Sie es und klicken Sie auf **Weiter**.

   Unter Windows geben Sie zusätzlich unter **Passwort** das Passwort dieses Kontos für Windows ein. Auch wenn Sie sich sonst mit einer PIN anmelden, geben Sie das Passwort ein.

   ![Der Bildschirm mit dem Konto, die Schaltfläche Weiter rot markiert](/guide/en/hub_install_12_account.webp "Konto prüfen, auf Weiter klicken")

   Wenn Sie auf **Weiter** klicken, prüft der Hub zuerst, ob sich das Konto anmelden kann. Scheitert die Prüfung, bleibt der Assistent auf diesem Bildschirm und zeigt den Grund. Ein Beispiel: Windows nimmt das Passwort nicht an.

1. Prüfen Sie auf dem Bildschirm **Bereit** Ihre Auswahl; die Zeile **Standardkonto** zeigt das Konto vom vorigen Bildschirm. Klicken Sie noch einmal auf **Diesen Rechner einrichten**. Erst jetzt schreibt der Hub ins System. Die Seite wechselt zu **Wird eingerichtet** und listet jeden laufenden Vorgang, ein grüner Punkt markiert jeden fertigen Schritt. Warten Sie, bis die Einrichtung abgeschlossen ist.

   ![Der Bildschirm Bereit listet die ganze Auswahl, die Schaltfläche zum Einrichten rot markiert](/guide/en/hub_install_13_ready.webp "Prüfen, dann auf Diesen Rechner einrichten klicken")
   ![Wird eingerichtet, der Fortschritt Schritt für Schritt](/guide/en/hub_install_10_configuring.webp "Warten, bis die Einrichtung abgeschlossen ist")

   Zeigt die Seite **ein Schritt ist fehlgeschlagen; die Ausgabe steht im Terminal**, lesen Sie die Ausgabe in Ihrem Terminal und sehen Sie dann unter [Fehlerbehebung](/de/reference/troubleshooting) nach.

1. Erscheint **Dieser Hub ist eingerichtet**, ist der Hub installiert. Nach einigen Sekunden öffnet die Seite automatisch das Panel. Sie können auch direkt auf **Panel öffnen** klicken.

   ![Dieser Hub ist eingerichtet, die Schaltfläche Panel öffnen rot markiert](/guide/en/hub_install_11_done.webp)

## Am Panel anmelden

1. Geben Sie unter **Passwort für das Panel** das eben festgelegte Passwort ein und klicken Sie auf **Anmelden**.

   ![Die Anmeldeseite, das Feld Passwort für das Panel rot markiert](/guide/en/hub_install_12_login.webp "Passwort für das Panel eingeben")
   ![Das Passwort ist eingetragen, die Schaltfläche Anmelden rot markiert](/guide/en/hub_install_13_login_press.webp "Auf Anmelden klicken")

1. Öffnet sich die Seite **Übersicht**, sind Sie angemeldet. In der unteren Hälfte der linken Seitenleiste steht unter **Agents** der Name dieses Computers. Ein grüner Punkt davor zeigt, dass er online ist. Der Assistent hat den Agenten auf diesem Computer bereits installiert und den Computer zum Hub hinzugefügt.

   ![Die Seite Übersicht nach der Anmeldung](/guide/en/hub_install_14_dashboard.webp)

Um das Panel später zu öffnen, geben Sie im Browser die Adresse aus dem Terminal ein. Lassen Sie dabei `?token=` und den Teil danach weg, zum Beispiel `http://192.168.1.20:8080`.

Haben Sie die Adresse vergessen, führen Sie auf diesem Computer `sudo nhub open --print` aus. Zeigt die Anmeldeseite **Nach wiederholten Fehlversuchen gesperrt.**, führen Sie `sudo nhub unlock` aus. Unter Windows führen Sie beide Befehle in einer PowerShell als Administrator aus, ohne `sudo`.

## Manuell installieren

Möchten Sie das Skript nicht ausführen, laden Sie das Installationspaket selbst herunter und installieren Sie es:

1. Öffnen Sie die Release-Seite der [internationalen Ausgabe](https://github.com/iffiX/neutrino/releases/latest) oder der [China-Ausgabe](https://cnb.cool/iffi-X/neutrino/-/releases). Laden Sie die `.deb`-, `.rpm`-, `.pkg.tar.zst`-, `.pkg`- oder `.msi`-Datei für diesen Computer herunter, deren Name mit `neutrino-hub` beginnt.
1. Installieren Sie die Datei und setzen Sie für `<file>` ihren Namen ein. Auf Debian-basierten Systemen führen Sie `sudo apt install ./<file>` aus, auf RHEL-basierten `sudo dnf install ./<file>`, auf Arch-basierten `sudo pacman -U <file>`. Unter macOS und Windows öffnen Sie die Datei.
1. Unter Linux führen Sie `sudo nhub setup` aus, unter macOS und Windows öffnen Sie **Neutrino Hub**. Schließen Sie dann den Einrichtungsassistenten mit den Schritten des vorigen Abschnitts ab.

Verwenden Sie nicht `dpkg -i` oder `rpm -i`, denn diese installieren keine Abhängigkeiten. Auf RHEL-basierten Systemen aktivieren Sie zuerst die Paketquelle EPEL. Das Installationsskript aktiviert sie automatisch, bei einer manuellen Installation aktivieren Sie sie selbst.
