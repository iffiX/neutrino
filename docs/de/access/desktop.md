---
description: "Neutrino Hub hat einen Desktop-Client für Windows, macOS und Linux. Auf dem Laptop öffnen Sie Apps, Dateien, Terminals und den Desktop Ihres Rechners zu Hause."
---

# Desktop-Client

Der Desktop-Client ist ein Fensterprogramm auf Ihrem Computer. In seinem Fenster nutzen Sie die Apps, Dateien, Terminals und Desktops jedes Rechners.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

Installieren Sie vorher den Client auf diesem Computer und lassen Sie ihn dem Hub beitreten, siehe [Client installieren](/de/access/install_client) und [Dem Hub beitreten](/de/access/join). Links im Fenster liegen die Seiten **Hubs**, **Apps**, **AI**, **Dateien**, **Terminals**, **Remotedesktops**, **SSH** und **Einstellungen**.

## Öffnen und Beenden

Der Client startet nur, wenn Sie ihn öffnen, nie bei der Anmeldung. Öffnen Sie **Neutrino Client** im Anwendungsmenü oder Startmenü des Systems, oder führen Sie `nclient gui` aus.

Wenn Sie das Fenster schließen, wird es nur ausgeblendet; Verbindungen und Einträge bleiben offen. Klicken Sie im Menü des Infobereichs auf **Öffnen**, um das Fenster wieder anzuzeigen. Klicken Sie im selben Menü auf **Beenden**, um den Client zu beenden.

Auf einem Computer läuft der Client immer nur für ein Konto. Ein anderes Konto kann ihn erst starten, wenn dieser Client beendet ist.

## Hubs

Die Seite **Hubs** hat eine Zeile pro Hub mit Verbindungsstatus und Verbindungsart. Den Verbindungsstatus zeigen nur die Seite **Hubs** und die **Details** eines Hubs. Alle anderen Seiten listen nur die Inhalte verbundener Hubs.

![Die Seite Hubs, die Schaltfläche Panel rot markiert](/guide/en/access_desktop_01_hubs.webp)

Steht die Verbindung, zeigt die Zeile **Verbunden**, gefolgt von Verbindungsart und Umlaufzeit. Die Verbindungsart ist **LAN**, **NetBird**, **EasyTier**, **Tailscale**, **Eigener frp-Server**, **SakuraFrp**, **OpenFrp**, **ChmlFrp**, **SSH-Relay**, **Direkt** oder **Cloudflare**; eine Verbindung über eine DDNS-Adresse erscheint als **Direkt**. Ohne Verbindung nennt die Zeile den Grund, etwa **Der Hub hat nicht geantwortet**, **Hub-Schlüssel stimmt nicht überein** oder **Version zu alt**. Die Lösungen stehen unter [Fehlerbehebung](/de/reference/troubleshooting).

Ändert sich das Netzwerk, etwa durch ein anderes WLAN, versucht der Client sofort jeden Pfad erneut. Antwortet ein besserer Pfad, wechselt er dorthin. Fällt das Netzwerk aus und ist danach wieder da, wechselt der Client innerhalb weniger Sekunden auf die neue Verbindung.

Rechts in der Zeile liegen von links nach rechts diese Schaltflächen:

- **Details** öffnet Verbindung, Nutzung und Leistungstest dieses Hubs.
- **Konfigurieren** legt fest, welche Pfade der Client nutzt und ob dieser Computer dem virtuellen Netzwerk des Hubs beitritt.
- **Panel** öffnet das Panel des Hubs ohne Passwort. Die Schaltfläche erscheint nur, wenn dieser Computer die Berechtigung **Hub-Panel ohne Passwort** hat.
- **Erneut verbinden** erscheint nur, wenn die Zeile **Durch einen anderen Client ersetzt** zeigt. Dann hat sich ein anderer Client mit derselben Bindung mit dem Hub verbunden.
- **Verlassen** verlässt diesen Hub. Beim ersten Klick wird daraus **Zum Verlassen erneut drücken**, erst der zweite Klick wirkt.

### Konfigurieren

Ein Pfad ist ein Weg, auf dem der Client den Hub erreicht, etwa LAN, SakuraFrp oder Direkt. Bei jeder Verbindung versucht der Client alle eingeschalteten Pfade gleichzeitig.

1. Klicken Sie in der Zeile auf **Konfigurieren**. Unter **Pfade** hat der Dialog einen Schalter pro Pfad, daneben seine Adresse. Schalten Sie Pfade aus, die Sie nicht nutzen möchten, etwa einen nach Datenvolumen abgerechneten. Mindestens ein Pfad bleibt eingeschaltet.

   ![Der Dialog Konfigurieren, ein Schalter unter Pfade rot markiert](/guide/en/access_desktop_16_configure.webp)

1. Veröffentlicht der Hub NetBird, EasyTier oder Tailscale, hat der Dialog darunter zusätzlich **Virtuelles Netzwerk**. Um beizutreten, schalten Sie **Verwenden** ein. Veröffentlicht der Hub zwei oder mehr, wählen Sie daneben eines. Soll der Client beim Start automatisch beitreten, schalten Sie auch **Beim Start verwenden** ein.

1. Klicken Sie auf **Speichern**. Änderungen an den Pfaden wirken sofort. Haben Sie **Verwenden** eingeschaltet, zeigt die Zeile des virtuellen Netzwerks unter dem Hub zuerst **Verbindung wird hergestellt** und **Anmeldung bei NetBird**. Danach zeigt sie **Verbunden** und die Adresse dieses Computers im virtuellen Netzwerk; ist das virtuelle Netzwerk ausgeschaltet, steht dort **Nicht in Verwendung**.

   ![Die Zeile des virtuellen Netzwerks unter dem Hub zeigt Verbunden](/guide/en/access_desktop_17_overlay_on.webp)

Wenn Sie den gerade genutzten Pfad ausschalten, verlegt der Client die Verbindung auf die noch eingeschalteten Pfade. Wenn Sie einen anderen Pfad ausschalten, bleibt die Verbindung unverändert. Ein Computer tritt immer nur dem virtuellen Netzwerk eines Hubs bei, und **Beim Start verwenden** lässt sich nur für einen Hub einschalten.

Ein anderes Programm auf diesem Computer kann bereits in einem der virtuellen Netzwerke des Hubs sein, etwa ein selbst installiertes Tailscale. Der Client zeigt dann für dieses Netzwerk keine Zeile. Im Dialog ist dieses Netzwerk grau und nicht wählbar. Der Client erreicht den Hub trotzdem darüber, und das Ergebnis steht unter **Pfade** in den **Details**.

### Details

Klicken Sie in der Zeile auf **Details**, um die Detailseite des Hubs zu öffnen. Mit dem Zurück-Pfeil vor dem Titel kehren Sie zur Seite **Hubs** zurück.

![Die Detailseite eines Hubs mit vier Karten](/guide/en/access_desktop_18_details.webp)

Die Seite hat die Karten **Aktuelle Verbindung**, **Nutzung heute**, **Pfade** und **Leistungstest**:

- **Aktuelle Verbindung** zeigt Pfad, Umlaufzeit, Verbindungsdauer sowie Upload und Download in dieser Sitzung. Ein Diagramm darunter zeigt die Umlaufzeiten der letzten 10 Minuten. Ist der Hub nicht verbunden, steht hier, wann und über welchen Pfad er zuletzt verbunden war.
- **Nutzung heute** zeigt den heutigen Datenverkehr über den Hub, umschaltbar zwischen **Nach Funktion**, **Nach App** und **Nach Pfad**.
- **Pfade** zeigt für die letzte Verbindung das Ergebnis und die Handshake-Zeit jedes Pfads. Der vom Client gewählte Pfad zeigt **Handshake abgeschlossen · gewonnen**. Ein Pfad mit abgeschlossenem Handshake, den der Client nicht gewählt hat, zeigt **Handshake abgeschlossen**. Weitere Ergebnisse sind **Keine Antwort in 10 s**, **Abgelehnt** und **Unter „Konfigurieren“ ausgeschaltet**.
- **Leistungstest** misst Geschwindigkeit und Umlaufzeit jedes Pfads nacheinander.

### Leistungstest

Der Leistungstest misst die Pfade nacheinander. Er nutzt eine eigene Verbindung und ersetzt die laufende Verbindung nicht. Ist der Hub nicht verbunden, prüft der Test nur, ob jeder Pfad eine Verbindung herstellt.

1. Wählen Sie in der Karte **Leistungstest** das Datenvolumen pro Pfad, standardmäßig **Etwa 10 MB pro Pfad**, und klicken Sie auf **Test starten**. Die Schaltfläche zeigt **Wird getestet…**, und jeder Pfad erhält einen Fortschrittsbalken.

   ![Die Karte Leistungstest, die Schaltfläche Test starten rot markiert](/guide/en/access_desktop_19_test_start.webp)

1. Nach dem Test zeigt die Karte eine Übersichtstabelle und Diagramme für jeden Pfad. **Wofür geeignet** bewertet jeden Pfad für **Terminal**, **Web-Apps**, **Remotedesktop** und **Dateien** mit **Gut**, **Brauchbar** oder **Schlecht**.

   ![Das Testergebnis mit dem Teil Wofür geeignet](/guide/en/access_desktop_20_test_result.webp)

1. Optional: Möchten Sie das Ergebnis behalten, klicken Sie auf **JSON exportieren** oder **HTML exportieren** und wählen im Speichern-Dialog einen Ort. Der Dialog öffnet standardmäßig den Download-Ordner. Die HTML-Datei öffnet sich in jedem Browser und enthält alle Diagramme und Tabellen der Seite. Keiner der beiden Berichte enthält Adressen, Ports, den Namen des Hubs, Rechnernamen oder Kontonamen.

   ![Die Schaltflächen JSON exportieren und HTML exportieren, HTML exportieren rot markiert](/guide/en/access_desktop_21_test_export.webp)

## Apps

Die Seite **Apps** hat eine Zeile pro App, darunter ihre Adresse auf diesem Computer. Die Adresse bleibt gleich, Sie können sie als Lesezeichen speichern.

1. Klicken Sie in der Zeile auf **Verwenden**, um den lokalen Eintrag zu öffnen. Dabei öffnet sich noch kein Browser. Aus **Verwenden** wird **Beenden**, und links erscheint **Öffnen**.

   Klicken Sie auf **Öffnen**, öffnet der Browser des Systems die App. Apps wie VSCodium und CloudCLI öffnen sich bereits angemeldet, ohne Passwortabfrage.

   ![Die Seite Apps, die Schaltfläche Verwenden rot markiert](/guide/en/access_desktop_02_apps.webp "Auf Verwenden klicken")
   ![Die Zeile CloudCLI, die Schaltfläche Öffnen rot markiert](/guide/en/access_desktop_03_apps_open.webp "Auf Öffnen klicken")

1. Wenn Sie fertig sind, klicken Sie auf **Beenden**, um den Eintrag zu schließen.

Mit **Konfigurieren** ändern Sie den lokalen Port der App. Meist ist das nicht nötig. Solange die App verwendet wird, ist die Schaltfläche grau, und Sie klicken zuerst auf **Beenden**.

![Der Dialog für den lokalen Port](/guide/en/access_desktop_04_app_port.webp)

## AI

Auf der Seite **AI** lassen Sie die AI-Tools zum Programmieren auf diesem Computer das Gateway des Hubs nutzen:

1. Klicken Sie auf **Die AI-Tools verwenden dieses Gateway**. Der Schalter wird grün, und die Zeile zeigt **Die Tools zeigen auf den Hub**. Alle unter **Konfigurieren** eingeschalteten Tools nutzen jetzt das Gateway; anfangs sind das Claude Code, Codex, Gemini CLI und OpenCode.

   Die Tools erreichen das Gateway nur, solange der Client läuft. Es lässt sich immer nur das Gateway eines Hubs einschalten.

   ![Die Seite AI, Die AI-Tools verwenden dieses Gateway rot markiert](/guide/en/access_desktop_05_ai.webp)

1. Optional: Möchten Sie andere Tools nutzen oder Modelle festlegen, klicken Sie auf **Konfigurieren**. Der Dialog hat eine Zeile pro Tool: Schalten Sie ein Tool ein und wählen Sie sein Modell. **Alle an** und **Alle aus** schalten alle Tools auf einmal ein oder aus. Klicken Sie danach auf **Speichern**.

   ![Der Schalter ist eingeschaltet, die Schaltfläche Konfigurieren rot markiert](/guide/en/access_desktop_06_ai_on.webp "Auf Konfigurieren klicken")
   ![Der Dialog AI-Tool-Konfiguration](/guide/en/access_desktop_07_ai_config.webp "Auswählen, dann auf Speichern klicken")

Ist auf diesem Computer auch ein Agent installiert, ist der Schalter grau. Nutzen Sie dann im Panel **AI-Tools nutzen das Gateway des Hubs**, siehe [AI-Gateway](/de/hub/ai_gateway).

## Dateien

Auf der Seite **Dateien** binden Sie die Freigaben Ihrer Rechner auf diesem Computer ein.

Ist eine Freigabe nicht eingebunden, hat ihre Zeile die Schaltflächen **Konfigurieren** und **Einbinden**. Klicken Sie auf **Einbinden**; ein Passwort ist nicht nötig. Danach zeigt die Zeile den Ort der Freigabe, und die Schaltflächen sind **Konfigurieren**, **Öffnen** und **Aushängen**. Unter Linux und macOS bindet der Client Freigaben standardmäßig unter `~/remote/` ein, unter Windows als Laufwerk mit eigenem Buchstaben.

![Die Seite Dateien, die Schaltfläche Einbinden rot markiert](/guide/en/access_desktop_08_files.webp "Auf Einbinden klicken")
![Nach dem Einbinden zeigt die Zeile den Ort, die Schaltfläche Öffnen rot markiert](/guide/en/access_desktop_09_files_mounted.webp "Auf Öffnen klicken")

**Öffnen** öffnet den eingebundenen Ordner im Dateimanager des Systems. Nur der Desktop-Client hat diese Schaltfläche. Mit **Aushängen** hängen Sie die Freigabe aus.

Mit **Konfigurieren** ändern Sie den Einbindungsort. Ein für eine eingebundene Freigabe gespeicherter Ort gilt beim nächsten Einbinden; Schaltflächen und aktuelle Einbindung bleiben unverändert. Für eine von Hand deklarierte Freigabe, etwa auf einem NAS, geben Sie zuerst unter **Konfigurieren** **Benutzername der Freigabe** und **Passwort der Freigabe** ein. Unter macOS zeigt das System bei der ersten Verbindung einen Bestätigungsdialog.

## Terminals

Auf der Seite **Terminals** öffnen Sie ein Terminal auf einem Rechner, ohne ein Passwort einzugeben:

1. Klicken Sie oben auf den Namen des Rechners. Hat der Rechner zwei oder mehr aktivierte Konten, wählen Sie daneben ein **Konto**. Klicken Sie dann auf **Neues Terminal**.

   ![Die Seite Terminals, der Name des Rechners rot markiert](/guide/en/access_desktop_10_terminal_pick.webp "Auf den Namen des Rechners klicken")
   ![Die Schaltfläche Neues Terminal](/guide/en/access_desktop_11_terminal_new.webp "Auf Neues Terminal klicken")

1. Das Terminal erscheint unter den Rechnernamen und nimmt Befehle an.

   ![Ein geöffnetes Terminal mit den Schaltern Dauerhaft und Freigegeben darunter](/guide/en/access_desktop_12_terminal_open.webp)

Sie können mehrere Tabs öffnen. Beim Wechseln geht keine Ausgabe verloren. Das Kontextmenü enthält **Kopieren**, **Einfügen**, **Alles auswählen** und **Leeren**. Unten rechts im Terminal liegen die Schalter **Dauerhaft** und **Freigegeben**:

- Mit **Dauerhaft** bleibt die Sitzung auf diesem Rechner bestehen, wenn Sie das Fenster schließen.
- Mit **Freigegeben** kann sich jeder Client mit der Berechtigung **Terminals** für diesen Rechner mit derselben Sitzung verbinden.

Sie können ein Terminal auch in der Befehlszeile öffnen, siehe [Terminalbefehle](/de/access/terminal).

## Remotedesktops

Auf der Seite **Remotedesktops** verbinden Sie sich mit dem freigegebenen Desktop eines Rechners. Schalten Sie zuerst die Freigabe auf diesem Rechner ein, siehe [Remotedesktop](/de/deploy/remote_desktop).

Klicken Sie in der Zeile auf **Verbinden**; ein Passwort ist nicht nötig. Der Desktop erscheint in einem eigenen Viewer-Fenster, und die Zeile zeigt **Viewer geöffnet**.

![Die Seite Remotedesktops, die Schaltfläche Verbinden rot markiert](/guide/en/access_desktop_13_desktops.webp "Auf Verbinden klicken")
![Die Zeile zeigt Viewer geöffnet](/guide/en/access_desktop_14_viewer_open.webp "Viewer geöffnet erscheint")

Computer und Rechner teilen sich eine Zwischenablage, und das Dateiübertragungsfenster des Viewers kopiert Dateien in beide Richtungen. Wenn Sie den Viewer schließen, endet die Verbindung.

Zeigt ein Mac ein schwarzes Bild oder reagiert die Maus nicht, fehlen diesem Mac Berechtigungen. Schalten Sie auf diesem Mac für RustDesk „Bildschirmaufnahme“ und „Bedienungshilfen“ ein.

## SSH

Die Seite **SSH** ist in der linken Seitenleiste der Eintrag vor **Einstellungen**. Oben steht die Karte **Jump-Hosts**, darunter die Rechner mit SSH und der Schalter **SSH-Programme direkt mit den Rechnern verbinden**. Beides beschreibt [SSH-Verbindungen](/de/access/ssh).

## Einstellungen

Die Seite **Einstellungen** hat von oben nach unten vier Karten: **Info**, **Update**, **Netzwerk** und **Einstellungen**. Unter **Info** zeigt **Dieser Computer** Namen und Plattform dieses Computers. **Enthalten** listet die Version des Clients und die mitgelieferten Programme, etwa NetBird, EasyTier, Tailscale und RustDesk. Jede Zeile endet mit der Lizenz und einem Link **Quellcode**.

1. Klicken Sie in der Karte **Update** auf **Nach Updates suchen**. Gibt es eine neuere Version, zeigt die Karte ihre Version. Die Schaltfläche wird dann zu **Auf … aktualisieren** mit dieser Version, etwa **Auf 0.7.6 aktualisieren**. Gibt es keine, zeigt die Karte **Dieser Client ist auf dem neuesten Stand.**

   ![Die Karte Update auf der Seite Einstellungen, die Schaltfläche Nach Updates suchen rot markiert](/guide/en/access_desktop_22_update.webp)

1. Klicken Sie auf **Auf 0.7.6 aktualisieren**. Der Client lädt die neue Version herunter, prüft sie und übergibt sie dem Installationsprogramm des Systems. Das Installationsprogramm zeigt eine Abfrage für Administratorrechte: unter Linux die Passwortabfrage von polkit, unter Windows die Benutzerkontensteuerung, unter macOS die Passwortabfrage des Installationsprogramms. Nach der Installation öffnet sich der Client wieder, und alle Hubs, denen Sie beigetreten sind, bleiben erhalten.

Die Karte **Netzwerk** hat nur einen Schalter, **Versuchen, die Routen dieses virtuellen Netzwerks anzunehmen**, der für NetBird, EasyTier und Tailscale gleichermaßen gilt. Er ist standardmäßig ausgeschaltet und wirkt sofort beim Umschalten, ohne **Speichern**. Ist er eingeschaltet, versucht der Client, die Subnetzrouten anzunehmen, die der Hub und andere Geräte im virtuellen Netzwerk anbieten. Dann erreichen Sie weitere Geräte im LAN des Hubs.

Der Client nimmt entweder alle Routen an oder keine. Überschneidet sich keine Route mit einem Netzwerk dieses Computers, nimmt er alle an, und unter dem Schalter stehen **Angenommene Routen:** und die Routen.

Überschneidet sich eine, nimmt er keine an. Unter dem Schalter steht dann in Rot **Keine Route angenommen:**, gefolgt von jeder überschneidenden Route und dem Netzwerk, mit dem sie sich überschneidet. Endet die Überschneidung, nimmt er automatisch wieder alle an.

Eine Standardroute nimmt der Client nie an; der übrige Datenverkehr dieses Computers läuft über sein eigenes Netzwerk. NetBird und EasyTier nehmen keine Route an, die größer als /8 ist. Ein EasyTier-Netzwerk im Konsolenmodus nimmt Routen nach den Einstellungen der Konsole an, unabhängig von diesem Schalter.

![Die Karte Netzwerk auf der Seite Einstellungen, der Schalter für die Routen des virtuellen Netzwerks rot markiert](/guide/en/access_desktop_23_routes.webp)

In der Karte **Einstellungen** ändern Sie **Sprache** und **Design** (**System**, **Dunkel** oder **Hell**) und klicken danach auf **Speichern**. **Sprache** bietet acht Sprachen: English, 简体中文, 繁體中文, 日本語, 한국어, Türkçe, Русский und Deutsch. Fehlt einer Sprache ein Text, erscheint er auf Englisch.

![Die Seite Einstellungen, die Schaltfläche Speichern rot markiert](/guide/en/access_desktop_15_settings.webp)
