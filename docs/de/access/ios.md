---
description: "Neutrino Hub bietet einen Client für das iPhone: einmal mit Ihrer eigenen Apple-ID signieren und installieren, dann unterwegs Apps, Dateien und Terminals Ihres Rechners zu Hause öffnen."
---

# iOS-App

Die iOS-App ist der iPhone-Client von Neutrino Hub. Sie signieren und installieren sie einmal mit Ihrer eigenen Apple-ID und nutzen danach die Apps und Dateien Ihrer Rechner auf dem iPhone.

<Facts editions="国际版,国内版" since="0.6.0" />

Die App gibt es als `.ipa`-Datei außerhalb von App Store und TestFlight. Sie laden die Datei herunter, signieren sie mit Ihrer eigenen Apple-ID und installieren sie. Voraussetzung ist iOS 16 oder neuer.

## Installieren

1. Öffnen Sie die Release-Seite auf [GitHub](https://github.com/iffiX/neutrino/releases/latest) oder [CNB](https://cnb.cool/iffi-X/neutrino/-/releases). Beide enthalten dieselben Dateien. Laden Sie `neutrino-client-<version>-ios.ipa` herunter; `<version>` steht für die Versionsnummer.

1. Verbinden Sie das iPhone per USB-Kabel mit einem Windows-Computer oder einem Mac und signieren und installieren Sie die App mit Sideloadly. Sideloadly gibt es nur für Windows und macOS, nicht für Linux. Installieren Sie unter Windows zuerst iTunes von der Website von Apple, nicht die Version aus dem Microsoft Store.

   Öffnen Sie Sideloadly. Unter **iDevice** erscheint das verbundene iPhone. Ziehen Sie die heruntergeladene Datei auf das Symbol **IPA** links. Geben Sie unter **Apple ID** Ihre Apple-ID ein und klicken Sie auf **Start**.

   Geben Sie auf Nachfrage das Passwort der Apple-ID ein und, falls das Smartphone einen Bestätigungscode erhält, auch diesen. Zeigt das iPhone die Frage **Diesem Computer vertrauen?**, tippen Sie auf **Vertrauen**. Zeigt der Fortschritt 100 %, ist die App installiert.

   ![Das Fenster von Sideloadly, die Schaltfläche Start rot markiert, Gerätenummer und Apple-ID abgedeckt](/guide/en/access_ios_02_sideloadly.webp "Auf Start klicken")

1. Öffnen Sie auf dem iPhone **Einstellungen** > **Datenschutz & Sicherheit** > **Entwicklermodus** und schalten Sie den Schalter ein. Das iPhone bietet einen Neustart an. Bestätigen Sie nach dem Neustart noch einmal.

   ![Der Schalter Entwicklermodus ist eingeschaltet und rot markiert](/guide/en/access_ios_03_developer_mode.webp)

1. Beim ersten Öffnen der App zeigt der Bildschirm **Nicht vertrauenswürdiger Entwickler**, weil die Signatur Ihre eigene Apple-ID verwendet. Tippen Sie auf **Abbrechen**.

   ![Die Meldung Nicht vertrauenswürdiger Entwickler, der Name des Entwicklers unkenntlich gemacht](/guide/en/access_ios_05_untrusted_phone.webp)

1. Öffnen Sie **Einstellungen** > **Allgemein** > **VPN und Geräteverwaltung** und tippen Sie unter **Entwickler-App** auf Ihre Apple-ID. Tippen Sie auf **Vertrauen** und im Dialog noch einmal auf **Vertrauen**. Erscheint darunter **Neutrino** mit **Überprüft**, ist dieser Schritt abgeschlossen.

   ![Die Geräteverwaltung in den Einstellungen, die Zeile unter Entwickler-App rot markiert](/guide/en/access_ios_06_device_management.webp "Auf Ihre Apple-ID tippen")
   ![Der Dialog Vertrauen, die Schaltfläche Vertrauen rot markiert](/guide/en/access_ios_07_trust_dialog.webp "Auf Vertrauen tippen")
   ![Die Zeile Neutrino zeigt Überprüft](/guide/en/access_ios_08_trusted.webp "Überprüft")

1. Öffnen Sie die App erneut. Zeigt der Bildschirm die Abfrage zu drahtlosen Daten für „Neutrino“, wählen Sie **WLAN & Mobilfunk**. Mit WLAN allein verliert das Smartphone den Hub, sobald es das WLAN verlässt.

   ![Die Frage nach drahtlosen Daten für Neutrino, WLAN & Mobilfunk rot markiert](/guide/en/access_ios_09_wireless_data_phone.webp)

1. Tippen Sie auf **Einem Hub beitreten** und scannen Sie den QR-Code im Panel. Sie können auch den Link in das Eingabefeld einfügen und auf **Beitreten** tippen. Die Schritte im Panel stehen unter [Dem Hub beitreten](/de/access/join).

   ![Die Seite Einem Hub beitreten, das Eingabefeld für den Link rot markiert](/guide/en/access_ios_10_join.webp)

Die Signatur einer kostenlosen Apple-ID läuft nach 7 Tagen ab, und auf einem Smartphone sind höchstens 3 solcher Apps gleichzeitig installiert. Signieren Sie die App vor dem Ablauf erneut. Die Signatur einer kostenpflichtigen Apple-ID gilt ein Jahr. Für ein Upgrade signieren Sie die neue `.ipa` und installieren sie über die alte Version.

## Mit dem Hub verbinden

Die App versucht alle Adressen des Hubs gleichzeitig. Von den ersten Adressen, die sich verbinden, nutzt sie die mit dem höchsten Rang. Die Rangfolge steht unter [Externer Zugriff: eine Methode wählen](/de/access/ways_in#mehrere-methoden-gleichzeitig). Jede Methode außer NetBird, EasyTier und Tailscale funktioniert mit der App allein.

Auf der Seite **Hubs** hat jeder Hub eine Zeile mit diesen Schaltflächen, von links nach rechts:

- **Details** zeigt die Verbindung, die heutige Nutzung, die Pfade und den Leistungstest, wie im [Desktop-Client](/de/access/desktop#details). **JSON exportieren** und **HTML exportieren** öffnen die Auswahl des Systems für den Speicherort.
- **Konfigurieren** enthält nur **Pfade**. Schalten Sie Pfade aus, die Sie nicht nutzen möchten. Mindestens einer bleibt eingeschaltet.
- **Panel** öffnet das Panel im eingebauten Browser der App und meldet Sie an. Die Schaltfläche erscheint nur, wenn das Smartphone die Berechtigung **Hub-Panel ohne Passwort** hat.
- **Verlassen** wirkt erst beim zweiten Tippen.

![Die Seite Hubs auf dem iPhone, eine Zeile eines Hubs mit ihren Schaltflächen](/guide/en/access_ios_11_hub_row.webp)

Ein virtuelles Netzwerk braucht andere Schritte, denn die App hat keine Zeile für virtuelle Netzwerke. Installieren Sie die eigene App von NetBird, EasyTier oder Tailscale auf dem Smartphone und treten Sie demselben virtuellen Netzwerk bei. Fehlen diese Apps im App Store von Festlandchina, können Sie eine Apple-ID des US-Stores nutzen. Verbindet oder trennt sich NetBird, EasyTier oder Tailscale, versucht die App erneut, sich zu verbinden.

## Apps

Die Schaltflächen sind dieselben wie in der [Android-App](/de/access/android): zuerst **Verwenden**, dann **Öffnen**.

![Die Seite Apps auf dem iPhone, die Schaltfläche Öffnen in der Zeile Gitea rot markiert](/guide/en/access_ios_20_apps.webp)

**Öffnen** zeigt die Webseite im eingebauten Browser der App. Der Zurück-Pfeil oben links schließt die Seite. Der Eintrag bleibt offen, bis Sie auf **Beenden** tippen.

Die Seiten im eingebauten Browser teilen sich eine Anmeldung. Zwei Apps können sich deshalb gegenseitig abmelden; tippen Sie dann erneut auf **Öffnen**. Ein Port-Eintrag funktioniert nur, solange die App auf dem Bildschirm ist.

## Dateien

Freigaben sehen Sie in der App; die App „Dateien“ des Systems listet sie nicht.

1. Tippen Sie in der Zeile auf **Öffnen**. Die Freigabeseite der App öffnet sich und zeigt einen Ordner pro Bildschirm.

1. Tippen Sie auf eine Datei, um sie in der Vorschau zu sehen. Mit der Teilen-Schaltfläche der Vorschau sichern Sie sie an einem anderen Ort.

1. Die Schaltfläche **+** unten rechts enthält **Aus „Dateien“ hochladen**, **Aus „Fotos“ hochladen** und **Neuer Ordner**.

   ![Die Freigabeseite mit geöffnetem Menü unten rechts: Neuer Ordner und die beiden Arten des Hochladens](/guide/en/access_ios_21_share_menu.webp)

Das Menü jeder Zeile enthält **Umbenennen**, **In „Dateien“ sichern** und **Löschen**. Dateien werden nacheinander übertragen. Die übrigen zeigen **Wartet**, und jede lässt sich mit **Abbrechen** stoppen. Für eine von Hand deklarierte Freigabe geben Sie beim ersten Mal Benutzername und Passwort ein und tippen auf **Verbinden**.

## Terminals und Desktops

**Terminals** und **Desktops** funktionieren wie in der [Android-App](/de/access/android).

![Ein geöffnetes Terminal auf dem iPhone mit der Eingabeaufforderung von lab](/guide/en/access_ios_22_terminal.webp)

## Nach dem Wechsel zu einer anderen App

Wechseln Sie auf dem iPhone zu einer anderen App, bleiben die Verbindungen etwa 30 Sekunden offen und werden dann alle geschlossen. Kehren Sie zur App zurück, verbindet sie sich automatisch neu, und jeder Eintrag erhält wieder seinen bisherigen Port.

Gewöhnliche Terminals enden. Terminals mit **Dauerhaft** oder **Freigegeben** können Sie nach der Rückkehr wieder verbinden. Laufende Übertragungen zeigen eine Unterbrechung; tippen Sie dann auf **Erneut versuchen**.

Kehren Sie innerhalb dieser Zeit zurück, bleibt der Desktop verbunden. Danach tippen Sie erneut auf **Verbinden**.

## Einstellungen

Ändern Sie **Sprache** und **Design** und tippen Sie auf **Speichern**. Zur Wahl stehen dieselben acht Sprachen wie im Desktop-Client. Unter **Info** erscheint dieses Gerät mit seinem Modell, etwa iPhone, und nicht mit dem Namen, den Sie dem Smartphone gegeben haben. Für ein Upgrade signieren und installieren Sie die neue `.ipa`, siehe [Installieren](#installieren).
