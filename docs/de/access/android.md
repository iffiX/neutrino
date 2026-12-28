---
description: "Mit Neutrino Hub treten Sie per Code-Scan vom Android-Smartphone dem Hub bei und öffnen unterwegs Apps, Dateien, Terminals und Remotedesktops Ihres Rechners zu Hause."
---

# Android-App

Die Android-App ist der Smartphone-Client von Neutrino Hub. Mit dem Smartphone allein nutzen Sie die Apps, Dateien, Terminals und Desktops Ihrer Rechner.

<Facts editions="国际版,国内版" since="0.5.0" />

Installieren Sie vorher den Client auf dem Smartphone und lassen Sie das Smartphone dem Hub beitreten, siehe [Client installieren](/de/access/install_client) und [Dem Hub beitreten](/de/access/join). Die Leiste unten auf dem Bildschirm enthält die Seiten **Hubs**, **Apps**, **Dateien**, **Terminals**, **Desktops** und **Einstellungen**. Gegenüber einem Computer fehlen der App die Seiten **AI** und **SSH**.

Wechseln Sie zu einer anderen App, bleiben die Verbindungen bestehen. Die Benachrichtigung **Mit N Hubs verbunden** hält die Verbindungen im Hintergrund aufrecht.

## Hubs

Die Seite **Hubs** hat eine Zeile pro Hub und zeigt den Status wie auf dem Computer, zum Beispiel **Verbunden · SakuraFrp**. Wechselt das Smartphone zwischen Mobilfunk und WLAN, verbindet die App sofort neu, auch bei eingeschaltetem virtuellem Netzwerk. Die Zeile hat von links nach rechts diese Schaltflächen:

- **Details** zeigt die Verbindung, die heutige Nutzung, die Pfade und den Leistungstest, wie im [Desktop-Client](/de/access/desktop#details). **JSON exportieren** und **HTML exportieren** öffnen das Teilen-Menü des Systems.
- **Konfigurieren** legt fest, welche Pfade die App nutzt und ob das Smartphone dem virtuellen Netzwerk des Hubs beitritt.
- **Panel** öffnet das Panel im Browser des Smartphones und meldet Sie an. Die Schaltfläche erscheint nur, wenn das Smartphone die Berechtigung **Hub-Panel ohne Passwort** hat.
- **Verlassen** wirkt erst beim zweiten Tippen.

![Untere Leiste und Seite Hubs auf dem Smartphone, verbunden](/guide/en/access_android_07_joined.webp "Die Zeile zeigt den Status")
![Eine Zeile der Seite Hubs auf dem Smartphone, die Schaltfläche Verlassen rot markiert](/guide/en/access_android_08_hub_row.webp "Verlassen wirkt erst beim zweiten Tippen")

Veröffentlicht der Hub NetBird, EasyTier oder Tailscale, kann das Smartphone seinem virtuellen Netzwerk beitreten:

1. Tippen Sie in der Zeile auf **Konfigurieren**, schalten Sie unter **Virtuelles Netzwerk** **Verwenden** ein und tippen Sie auf **Speichern**. Unter **Pfade** oben im Dialog können Sie Pfade ausschalten, die Sie nicht nutzen möchten; mindestens einer bleibt eingeschaltet.

   ![Der Dialog Konfigurieren auf dem Smartphone, der Schalter des virtuellen Netzwerks rot markiert](/guide/en/access_android_09_configure.webp)

1. Bei der ersten Verbindung zeigt das System einen Dialog mit einer Verbindungsanfrage. Tippen Sie auf **OK**. Die Zeile des virtuellen Netzwerks unter dem Hub wechselt von **Nicht in Verwendung** zu **Verbunden**. Danach folgen die Adresse des Smartphones und der Name der Engine.

   ![Die Seite Hubs auf dem Smartphone, das virtuelle Netzwerk zeigt Verbunden](/guide/en/access_android_10_overlay_on.webp)

## Apps

1. Tippen Sie in der unteren Leiste auf **Apps**, suchen Sie die gewünschte Zeile und tippen Sie auf **Verwenden**. Ab Android 13 zeigt das System beim ersten Tippen die Abfrage der Berechtigung für Benachrichtigungen; erlauben Sie sie.

   Die Zeile erhält **Öffnen**. Tippen Sie auf **Öffnen**, öffnet sich die App im Browser des Smartphones. Nur Apps mit einer Webseite haben diese Schaltfläche.

   ![Die Seite Apps auf dem Smartphone mit der Schaltfläche Verwenden](/guide/en/access_android_11_use.webp "Auf Verwenden tippen")
   ![Der Dialog des Systems für die Berechtigung für Benachrichtigungen](/guide/en/access_android_12_notify_prompt.webp "Beim ersten Mal erlauben")
   ![Die Seite Apps auf dem Smartphone mit der Schaltfläche Öffnen](/guide/en/access_android_13_open.webp "Auf Öffnen tippen")
   ![Die App im Browser des Smartphones](/guide/en/access_android_14_browser.webp "Im Browser verwenden")

1. Wenn Sie fertig sind, kehren Sie zur Seite **Apps** zurück und tippen Sie auf **Beenden**.

Mit **Konfigurieren** ändern Sie den lokalen Port auf dem Smartphone. Meist ist das nicht nötig. Solange die App verwendet wird, ist die Schaltfläche grau.

## Dateien

Tippen Sie in der unteren Leiste auf **Dateien** und in der Zeile der gewünschten Freigabe auf **In „Dateien“ öffnen**. Die App „Dateien“ des Systems öffnet sich, und die Freigabe ist dort einer der Speicherorte. Sie können darin Dateien öffnen, schreiben, anlegen und löschen.

![Die Seite Dateien auf dem Smartphone, die Schaltfläche In „Dateien“ öffnen rot markiert](/guide/en/access_android_20_files.webp "Auf In „Dateien“ öffnen tippen")
![Die Freigabe in der App Dateien des Systems](/guide/en/access_android_24_system_files.webp "Die Freigabe ist einer der Speicherorte")

Freigaben auf Ihren Rechnern öffnen sich ohne Passwort. Für eine von Hand deklarierte Freigabe, etwa auf einem NAS, geben Sie beim ersten Mal **Benutzername der Freigabe** und **Passwort der Freigabe** ein. Lassen Sie **Merken** angehakt und tippen Sie auf **Verbinden**. **Passwort entfernen** wirkt erst beim zweiten Tippen.

## Terminals

Tippen Sie in der unteren Leiste auf **Terminals** und wählen Sie einen Rechner. Hat der Rechner zwei oder mehr aktivierte Konten, wählen Sie zusätzlich ein **Konto**. Tippen Sie dann auf **Neues Terminal**.

Ist das Terminal offen, erscheint über der Tastatur eine Tastenreihe: Esc, Tab, Ctrl, Shift, Alt und die Pfeiltasten. Halten Sie den Bildschirm gedrückt, erscheinen **Kopieren** und **Einfügen**.

![Die Seite Terminals auf dem Smartphone, Rechner wählen](/guide/en/access_android_20_terminal.webp "Rechner wählen")
![Die Seite Terminals auf dem Smartphone, die Schaltfläche Neues Terminal rot markiert](/guide/en/access_android_21_terminal_new.webp "Auf Neues Terminal tippen")
![Ein geöffnetes Terminal auf dem Smartphone](/guide/en/access_android_22_terminal_open.webp "Das Terminal ist offen")
![Terminal und Zusatztasten auf dem Smartphone](/guide/en/access_android_23_terminal_keys.webp "Eine Tastenreihe über der Tastatur")

Die Schalter **Dauerhaft** und **Freigegeben** wirken wie im [Desktop-Client](/de/access/desktop).

## Desktops

Schalten Sie zuerst die Freigabe auf diesem Rechner ein, siehe [Remotedesktop](/de/deploy/remote_desktop).

1. Tippen Sie in der unteren Leiste auf **Desktops**. Möchten Sie das Bild anpassen, tippen Sie zuerst in der Zeile auf **Konfigurieren** und wählen **Codec** und **Qualität**. Tippen Sie auf **Verbinden**. Der Desktop füllt den Bildschirm, und Sie zoomen mit zwei Fingern.

1. Die runden Schaltflächen oben rechts sind von links nach rechts **Tastatur**, **Sondertasten** und **Trennen**. **Sondertasten** enthält die Tasten, die der Smartphone-Tastatur fehlen, etwa Esc, Ctrl und die Pfeiltasten. Chinesische Eingabemethoden funktionieren normal.

   ![Die Seite Desktops auf dem Smartphone, die Schaltfläche Verbinden rot markiert](/guide/en/access_android_30_desktop_row.webp "Auf Verbinden tippen")
   ![Der Dialog Konfigurieren mit Codec und Qualität](/guide/en/access_android_31_desktop_config.webp "Konfigurieren: Codec und Qualität")
   ![Der Desktop des Computers im Vollbild auf dem Smartphone](/guide/en/access_android_32_viewer.webp "Der Desktop füllt den Bildschirm")
   ![Die Leiste der Sondertasten ist offen](/guide/en/access_android_33_viewer_keys.webp "Auf Sondertasten tippen")

## Einstellungen

Tippen Sie in der unteren Leiste auf **Einstellungen**. **Info** zeigt den Namen des Smartphones, die Version der App und die mitgelieferten Programme. In der Karte **Netzwerk** ist **Versuchen, die Routen dieses virtuellen Netzwerks anzunehmen** standardmäßig ausgeschaltet. Er wirkt wie im [Desktop-Client](/de/access/desktop#einstellungen): Überschneidet sich keine Route mit einem Netzwerk des Smartphones, werden alle angenommen; überschneidet sich eine, wird keine angenommen.

Ändern Sie in der Karte **Einstellungen** ganz unten **Sprache** und **Design** und tippen Sie auf **Speichern**. Zur Wahl stehen dieselben acht Sprachen wie im Desktop-Client.

![Die Seite Einstellungen auf dem Smartphone](/guide/en/access_android_20_settings.webp)

Die Karte **Update** aktualisiert die App:

1. Tippen Sie auf **Nach Updates suchen**. Gibt es eine neuere Version, wird die Schaltfläche zu **Auf … aktualisieren** mit dieser Version, zum Beispiel **Auf 0.7.6 aktualisieren**. Tippen Sie darauf.

   ![Die Karte Update auf der Seite Einstellungen des Smartphones, die Schaltfläche Auf … aktualisieren rot markiert](/guide/en/access_android_34_update.webp)

1. Die App lädt die neue Version herunter, prüft sie und übergibt sie dem Installationsprogramm des Systems. Beim ersten Update zeigt das System die Abfrage, ob Neutrino Apps installieren darf. Erlauben Sie es, kehren Sie zurück und bestätigen Sie die Installation im Dialog des Systems. Alle Hubs, denen Sie beigetreten sind, bleiben erhalten.

   ![Der Bestätigungsdialog des Systems für die Installation](/guide/en/access_android_35_install_prompt.webp)
