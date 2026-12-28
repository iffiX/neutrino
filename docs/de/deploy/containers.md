---
title: "Container mit einem Klick bereitstellen"
description: "Neutrino Hub richtet Podman-Container mit einem Klick unter Windows, macOS und Linux ein: Ein Image-Name genügt, um jede App auszuführen und auf dem Smartphone zu öffnen."
---

# Container

Ein Container ist fertig verpackte Software, die mit Podman läuft. Auch eine App, die nicht in der Modulliste steht, können Sie über den Namen ihres Images ausführen und öffnen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

Ein Image ist ein fertiges Softwarepaket, zum Beispiel `docker.io/library/redis:7`. Geben Sie im Panel Image-Namen und Ports ein, läuft der Container und erscheint automatisch im Client auf der Seite **Apps**.

## Unterstützte Systeme

| System                           | Architektur          | Erste Version von Neutrino Hub | Ausführung                                                                                                                |
| -------------------------------- | -------------------- | ------------------------------ | ------------------------------------------------------------------------------------------------------------------------- |
| Linux (Debian- und RHEL-Familie) | amd64, arm64         | 0.2.0                          | Podman 3.4 oder neuer aus dem System, direkt auf dem System                                                               |
| Linux (Arch-Familie)             | amd64                | 0.2.0                          | Podman 3.4 oder neuer aus dem System, direkt auf dem System                                                               |
| Windows (Build 19041 oder neuer) | amd64                | 0.6.0                          | Virtuelle Maschine von Podman in WSL 2, wird bei der Installation mitinstalliert; Virtualisierung muss eingeschaltet sein |
| macOS 13 oder neuer              | Apple Silicon, Intel | 0.6.0                          | Virtuelle Maschine von Podman, wird bei der Installation mitinstalliert                                                   |

## Installieren

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Scrollen Sie im Dialog nach unten und klicken Sie auf die Karte **Container**. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_containers_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte Container rot markiert](/guide/en/deploy_containers_02_catalog.webp "Auf Container klicken")
   ![Die Karte Container ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_containers_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **Container**. Rechts erscheint ihr Tab. Klicken Sie auf **Installieren**.

   ![Die Modulliste, die Zeile Container rot markiert](/guide/en/deploy_containers_04_tab.webp "Auf Container klicken")
   ![Der Tab Container zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_containers_05_install.webp "Auf Installieren klicken")

1. Unter Linux listet der Tab sofort die Schritte auf. Unter Windows und macOS öffnet sich zuerst der Dialog **Ausführungseinstellungen**. Prüfen Sie **CPUs**, **Arbeitsspeicher (GiB)** und **Datenträgerlimit (GiB)** und klicken Sie auf **Installieren**, siehe [Apps, die Container brauchen](/de/deploy/on_a_machine#apps-die-container-brauchen).

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_containers_06_installing.webp "Linux: Schritte werden aufgelistet")
   ![Der Dialog Ausführungseinstellungen, die Schaltfläche Installieren rot markiert](/guide/en/containers_run_settings.webp "Windows und macOS: zuerst die Ausführungseinstellungen prüfen")

1. Meldet der Tab unter Windows, dass ein Neustart nötig ist, klicken Sie auf **Jetzt neu starten**. Alle auf diesem Rechner geöffneten Programme werden geschlossen. Nach dem Neustart geht die Installation weiter.

   ![Der Tab Container meldet, dass Windows neu starten muss, die Schaltfläche Jetzt neu starten rot markiert](/guide/en/deploy_containers_18_reboot.webp)

1. Zeigt der Tab **installiert**, klicken Sie auf **Starten**. Zeigt der Tab **läuft**, klicken Sie auf **Konfigurieren**.

   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_containers_07_installed.webp "Auf Starten klicken")
   ![Der Tab zeigt läuft, die Schaltfläche Konfigurieren rot markiert](/guide/en/deploy_containers_17_started.webp "Auf Konfigurieren klicken")

Unter dem Tab öffnen sich die Bereiche **Laufen gerade**, **Container des Hubs**, **Registry-Mirrors** und **Deklarierte Container**. Die Installation ist damit abgeschlossen.

![Der Tab Container mit den geöffneten Einstellungen darunter](/guide/en/deploy_containers_08_config.webp)

## Verwenden

Am Beispiel des kleinen Webprogramms whoami führen Sie einen Container so aus:

1. Klicken Sie im Bereich **Deklarierte Container** auf **Container hinzufügen**.

   ![Der Bereich Deklarierte Container, die Schaltfläche Container hinzufügen rot markiert](/guide/en/deploy_containers_09_add_container.webp)

1. Geben Sie unter **Name** einen Namen ein. Erlaubt sind Kleinbuchstaben, Ziffern, Bindestriche und Unterstriche. Geben Sie unter **Image-Tag** Image-Namen und Tag ein, hier `docker.io/traefik/whoami:latest`. Bei einem Image von Docker Hub können Sie über **Tag wählen** einen Tag aussuchen. Geben Sie im Eingabefeld unter **Ports** `8088:80` ein: vorn der Port auf dem Rechner, hinten der Port im Container. Klicken Sie daneben auf **Hinzufügen**. Was im Eingabefeld steht, aber nicht mit **Hinzufügen** übernommen wurde, kommt beim Klick auf **Container anwenden** automatisch dazu.

   ![Name und Image-Tag sind ausgefüllt, das Feld Image-Tag rot markiert](/guide/en/deploy_containers_10_editor_name.webp "Name und Image eingeben")
   ![Das Feld Ports zeigt 8088:80, rot markiert](/guide/en/deploy_containers_11_editor_port.webp "Port eingeben")

1. Die Liste **Dienste** darunter zeigt diesen Port. Lassen Sie **Automatisch** stehen. Läuft der Container, erkennt der Agent automatisch, ob dieser Eintrag eine Webseite oder ein Port ist. Sie können auch direkt **Web** oder **Port** wählen. Klicken Sie dann auf **Container anwenden**. Beim ersten Mal wird das Image heruntergeladen, das dauert eine Weile. Der gelbe Hinweis daneben sagt, dass bearbeitete Container neu erstellt werden und Dateien außerhalb von Volumes verloren gehen.

   ![Das Feld Dienste, für 8088 ist Automatisch gewählt, rot markiert](/guide/en/deploy_containers_12_editor_services.webp "Automatisch stehen lassen")
   ![Die Schaltfläche Container anwenden rot markiert, daneben der gelbe Hinweis](/guide/en/deploy_containers_13_apply.webp "Auf Container anwenden klicken")

1. Steht darunter **Angewendet.**, läuft der Container. Im Bereich **Laufen gerade** erscheint eine neue Zeile mit Name, Image und Laufzeit des Containers. Über die Schaltflächen daneben zeigen Sie das **Journal** an, öffnen eine **Shell** oder klicken auf **Neu starten** oder **Stoppen**.

   Startet ein Container nicht, zeigt nur dieser Container den Fehler und seinen Grund. Die anderen Container laufen weiter.

   ![Darunter steht Angewendet](/guide/en/deploy_containers_14_applying.webp "Angewendet")
   ![Der Bereich Laufen gerade, die Zeile whoami rot markiert](/guide/en/deploy_containers_15_live_row.webp "Eine neue Zeile")

Jeder Port, den ein Container veröffentlicht, wird automatisch zu einem Eintrag auf der Seite **Apps** des Clients. Diese Einträge stehen in einer Zeile, deren Titel der Name des Containers ist.

Öffnen Sie den Client, wechseln Sie auf die Seite **Apps**, suchen Sie die Zeile und klicken Sie auf **Verwenden**. Die Zeile erhält eine lokale Adresse. Klicken Sie bei einem Webeintrag auf **Öffnen**; der Browser öffnet die Seite. Ein Porteintrag hat kein **Öffnen**; geben Sie die lokale Adresse in Ihr Programm ein.

![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_containers_40_client_use.webp "Auf Verwenden klicken")
![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_containers_41_client_open.webp "Auf Öffnen klicken")

Über **Konfigurieren** in dieser Zeile ändern Sie den lokalen Port. Der Client sieht die Zeile nur mit der Berechtigung **Webseiten** oder **Ports**, siehe [Clients](/de/hub/clients). Auch Container, die Sie selbst per Befehl gestartet haben, erscheinen hier, mit der Quelle **manuell**.

## Freigeben

Der Tab **Container** selbst hat keine Webseite und lässt sich nicht freigeben. Für den Webeintrag eines laufenden Containers erzeugt die [App-Freigabe](/de/share/web_share) einen Link.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**, suchen Sie die Zeile **whoami** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben der Zeile whoami rot markiert](/guide/en/deploy_containers_20_services_share.webp)

1. Geben Sie im Dialog unter **Name** einen Namen ein, an dem Sie die Freigabe selbst erkennen. Die andere Person sieht diesen Namen nicht. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt; Sie können eine andere Option wählen. Klicken Sie dann auf **Link erzeugen**. Klicken Sie sofort auf **Kopieren**, senden Sie den Link an die andere Person und klicken Sie dann auf **Fertig**. Nach dem Schließen zeigt das Panel diesen Link nicht mehr an.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_containers_21_share_dialog.webp "Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_containers_22_share_generate.webp "Auf Link erzeugen klicken")
   ![Der Freigabedialog zeigt Link und QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_containers_23_share_link.webp "Auf Kopieren klicken")

Die andere Person sieht die Webseite im Container. Hat die Webseite eine Anmeldeseite, meldet sich die Person selbst an. Porteinträge lassen sich nicht freigeben.

![Die Webseite von whoami im Browser eines Besuchers](/guide/en/deploy_containers_24_visitor.webp)

## Hinweise

Beim Klick auf **Container anwenden** zeigt das Panel **Bearbeitete Container werden neu erstellt, und Dateien außerhalb von Volumes gehen verloren.** Legen Sie Dateien, die erhalten bleiben sollen, in **Volumes** ab.

Jedes Programm im Container kann die per Volume eingebundenen Ordner lesen und schreiben, und Container laufen als root.

Unter Linux binden veröffentlichte Ports an jede Adresse des Rechners. Die Firewall des Systems legt fest, ob andere Computer sich direkt verbinden können. Unter Windows und macOS verbinden sich andere Computer über den Client. Unter Windows lassen sich keine UDP-Ports veröffentlichen.

Ändern Sie unter Windows CPUs, Arbeitsspeicher oder Datenträger, starten alle WSL-Systeme des Standardkontos neu.

**Stoppen** stoppt auch die virtuelle Maschine, und nach einem Neustart des Computers startet sie nicht von selbst. Einstellungen, die Sie im gestoppten Zustand ändern, wirken erst beim nächsten Klick auf **Starten**.

Haben Sie Podman vor der Installation von Container selbst installiert, nutzt Container diese Installation und installiert kein eigenes Podman. Die Version auf dem Tab ist die Ihres Podman und lässt sich nicht wählen. Bei der Deinstallation von Container bleibt Ihr Podman erhalten.

Tritt ein solcher Rechner unter Windows oder macOS dem Hub bei, zeigt **Container** den Zustand **gestoppt**. Erst beim ersten Klick auf **Starten** lädt der Agent das VM-Image herunter und erstellt die virtuelle Maschine. Das dauert eine Weile.

## Einstellungen

Die Einstellungen jedes Containers stehen unter **Deklarierte Container**. Klicken Sie nach einer Änderung auf **Container anwenden**.

| Einstellung                | Wirkung                                                                                                                                              |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Name**                   | Nur Kleinbuchstaben, Ziffern, Bindestriche und Unterstriche                                                                                          |
| **Image-Tag**              | In der Form `<image>:<tag>`. Bei einem Image von Docker Hub können Sie über **Tag wählen** einen Tag aussuchen                                       |
| **Ports**                  | Eine Zeile pro `<host-port>:<container-port>`; bei UDP hängen Sie `/udp` an                                                                          |
| **Dienste**                | Für jeden Port **Automatisch**, **Web** oder **Port**. Bei Automatisch erkennt der Agent die Art nach dem Start                                      |
| **Volumes**                | Eine Zeile pro `<source>:<container-path>`. Unter Windows nur lokale feste Laufwerke, unter macOS nur Ordner unter /Users, /private und /var/folders |
| **Umgebungsvariablen**     | Eine Zeile pro `<name>=<value>`                                                                                                                      |
| **Befehl (optional)**      | Ist das Feld leer, läuft der Befehl des Images. Basis-Images brauchen einen dauerhaft laufenden Befehl                                               |
| **Mit dem System starten** | Legt fest, ob dieser Container mit dem Rechner startet                                                                                               |

**Ausführungseinstellungen** gibt es nur unter Windows und macOS. Die Container laufen in der Podman-VM des Standardkontos. Diese VM startet beim Hochfahren, ohne dass sich das Konto anmeldet.

| Einstellung                | Wirkung                                                                                                                                |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| **CPUs**                   | Standard ist die Hälfte der CPUs. 0 bedeutet den Standardwert                                                                          |
| **Arbeitsspeicher (GiB)**  | Standard ist die Hälfte des Arbeitsspeichers, höchstens 4 GiB. Fehlt einer Container-App Speicher, steht darunter ein empfohlener Wert |
| **Datenträgerlimit (GiB)** | Standard ist 100, nur vergrößerbar                                                                                                     |

Der Tab enthält außerdem diese zwei Bereiche:

| Einstellung          | Wirkung                                                                                                                                                                                                                      |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Laufen gerade**    | Listet jeden Container mit seiner Quelle: **Hub**, **deklariert**, **manuell**. Container mit **Hub** ändern Sie auf dem Tab der zugehörigen App                                                                             |
| **Registry-Mirrors** | Einen Mirror fügen Sie mit **Mirror hinzufügen** hinzu. Beim Download werden sie der Reihe nach versucht; docker.io kommt erst zum Zug, wenn keiner erreichbar ist. Klicken Sie nach einer Änderung auf **Mirrors anwenden** |

![Der Bereich Registry-Mirrors, die Schaltfläche Mirror hinzufügen rot markiert](/guide/en/deploy_containers_16_mirrors.webp)

## Deinstallieren

Klicken Sie auf dem Tab **Container** auf **Deinstallieren**. Der Dialog nennt, was bleibt: die Volumes der deklarierten Container und unter Windows und macOS die virtuelle Maschine von Podman. Klicken Sie zum Bestätigen auf **Deinstallieren**.

![Der Tab Container, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_containers_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_containers_51_uninstall_dialog.webp "Bestätigen")

Nach einer Neuinstallation sind Container und Volumes wieder da.

Sind noch Ayakaleaf, Hermes WebUI oder AstrBot installiert, deinstallieren Sie zuerst diese Apps und danach Container. Klicken Sie in diesem Fall auf **Deinstallieren**, nennt der Tab die Apps, die zuerst deinstalliert werden müssen.

![Der Tab Container nennt Hermes WebUI, Ayakaleaf und AstrBot, die zuerst deinstalliert werden müssen](/guide/en/deploy_containers_47_uninstall_refused.webp)

Läuft ein Container nicht, lesen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
