---
description: "Neutrino Hub ist in wenigen Minuten bereit: Hub und CloudCLI installieren, mit dem Smartphone per Scan beitreten und die AI-Programmiersitzung auf Ihrem Computer öffnen."
---

# Schnellstart

In dieser Anleitung installieren Sie den Hub und CloudCLI und öffnen dann vom Smartphone aus eine AI-Sitzung auf Ihrem Computer.

Die Anleitung nutzt CloudCLI, eine Weboberfläche für Claude Code. Nach der Installation geben Sie Claude Code auf Ihrem Computer vom Smartphone aus Anweisungen, und es bearbeitet Ihren Code. Andere Apps installieren und nutzen Sie auf dieselbe Weise.

## Voraussetzungen

Sie brauchen einen Windows-, macOS- oder Linux-Computer mit Internetzugang, auf dem Sie Administratorrechte haben. Der Computer muss danach eingeschaltet bleiben, sonst kann sich Ihr Smartphone nicht verbinden.

Außerdem brauchen Sie ein Android-Smartphone im selben WLAN oder am selben Router wie dieser Computer. Über Mobilfunk erreicht das Smartphone den Hub noch nicht. Schalten Sie nach dieser Anleitung eine Methode für den externen Zugriff ein, siehe [Externer Zugriff: eine Methode wählen](/de/access/ways_in). Haben Sie ein iPhone, installieren Sie die App zuerst wie unter [iOS-App](/de/access/ios) beschrieben. Überspringen Sie dann die Schritte zum Herunterladen und Installieren der App.

## Schritt 1: Den Hub installieren

Der Hub ist das Programm, das Sie auf dem Computer installieren. Das Panel ist seine Webseite, und jede App installieren Sie im Panel.

### Den Installationsbefehl ausführen

1. Öffnen Sie auf dem Computer ein Terminal. Unter Linux öffnen Sie die App **Terminal**. Unter macOS öffnen Sie **Programme** > **Dienstprogramme** > **Terminal**. Unter Windows suchen Sie im Startmenü nach PowerShell und öffnen sie.

1. Kopieren Sie den Befehl für Ihr System, fügen Sie ihn im Terminal ein und drücken Sie die Eingabetaste. In Festlandchina wählen Sie für schnellere Downloads die China-Ausgabe.

   ::: code-group

   ```bash [Linux, macOS]
   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh
   ```

   ```powershell [Windows]
   irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1 | iex
   ```

   ```bash [China edition Linux, macOS]
   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh
   ```

   ```powershell [China edition Windows]
   irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1 | iex
   ```

   :::

1. Das Skript fordert einmal Administratorrechte an. Unter Linux und macOS geben Sie Ihr Anmeldepasswort für diesen Computer ein und drücken die Eingabetaste. Bei der Eingabe erscheinen keine Zeichen. Unter Windows klicken Sie im Dialog des Systems auf **Ja** und wechseln dann in das neu geöffnete Fenster.

1. Warten Sie, bis das Skript fertig ist. Das Terminal gibt eine Adresse aus, die mit `http://` beginnt und `?token=` enthält. Erscheint nach der Adresse die Zeile `Press Enter to begin:`, drücken Sie nicht die Eingabetaste.

   ```text
   Installed neutrino-hub_0.6.0_amd64.deb
     The hub's service asks the same questions in a browser at:

       http://192.168.1.20:8080/?token=<wizard-token>

   NEUTRINO ─────────────────────────────────────
   ...
     Press Enter to begin:
   ```

### Den Einrichtungsassistenten abschließen

1. Kopieren Sie die ganze Adresszeile, öffnen Sie sie im Browser und klicken Sie auf **Diesen Rechner einrichten**. Auf Ihrem Bildschirm ist der Assistent dunkel, auf diesen Bildern hell, mit denselben Schaltflächen und Texten. Der nächste Bildschirm ist **Sprache**: Wählen Sie **Deutsch** und klicken Sie auf **Weiter**.

   ![Der erste Bildschirm des Assistenten, die Schaltfläche zum Einrichten rot markiert](/guide/en/hub_install_02_wizard_start.webp "Auf Diesen Rechner einrichten klicken")
   ![Der Bildschirm Sprache, Weiter rot markiert](/guide/en/hub_install_04_language_next.webp "Sprache wählen, dann auf Weiter klicken")

1. Legen Sie das **Passwort für das Panel** und die **Tresor-Passphrase** fest und geben Sie jedes zweimal ein. Klicken Sie dann auf **Weiter**.

   - Das **Passwort für das Panel** hat mindestens 8 Zeichen. Damit melden Sie sich am Panel an.
   - Die **Tresor-Passphrase** hat mindestens 16 Zeichen und muss Kleinbuchstaben, Großbuchstaben, Ziffern und Sonderzeichen enthalten. Sie brauchen sie, um eine Sicherung wiederherzustellen. Schreiben Sie sie deshalb auf.

   ![Beide Passwörter ausgefüllt, Weiter rot markiert](/guide/en/hub_install_05_passwords.webp "Beide Passwörter festlegen, dann auf Weiter klicken")

1. Wählen Sie auf dem Bildschirm **Wofür ist dieser Rechner gedacht?** die Option **Server** und klicken Sie auf **Weiter**. Wählen Sie sie auch für Laptops und Desktop-PCs. Ihr Netzwerk bleibt dann, wie es ist.

   ![Der Bildschirm zum Zweck, Server rot markiert](/guide/en/hub_install_06_mode_server.webp "Server wählen, dann auf Weiter klicken")

1. Lassen Sie den Bildschirm **Welche Ports?** unverändert und klicken Sie auf **Weiter**. Lassen Sie auch den nächsten Bildschirm unverändert, mit ausgeschaltetem **Hier einrichten**, und klicken Sie auf **Weiter**.

   ![Der Bildschirm Welche Ports?, Weiter rot markiert](/guide/en/hub_install_07_network.webp "Unverändert lassen, auf Weiter klicken")
   ![Der Schalter bleibt aus, Weiter rot markiert](/guide/en/hub_install_08_exit.webp "Ausgeschaltet lassen, auf Weiter klicken")

1. Prüfen Sie auf dem Bildschirm **Ihr Konto auf diesem Rechner**, ob unter **Konto** Ihr übliches Anmeldekonto für diesen Computer steht. Klicken Sie dann auf **Weiter**. Es ist das Standardkonto dieses Rechners und lässt sich später nicht ändern. Unter Windows geben Sie außerdem unter **Passwort** das Anmeldepasswort dieses Kontos ein. Melden Sie sich mit einer PIN an, geben Sie hier das Passwort des Kontos ein. Die PIN funktioniert hier nicht.

   ![Der Bildschirm zum Konto, Weiter rot markiert](/guide/en/hub_install_12_account.webp "Konto prüfen, auf Weiter klicken")

1. Klicken Sie auf dem Bildschirm **Bereit** auf **Diesen Rechner einrichten**. Wechselt die Seite zu **Wird eingerichtet**, warten Sie, bis die Einrichtung fertig ist. Erscheint **Dieser Hub ist eingerichtet**, klicken Sie auf **Panel öffnen**.

   ![Der Bildschirm Bereit, die Schaltfläche zum Einrichten rot markiert](/guide/en/hub_install_13_ready.webp "Auf Diesen Rechner einrichten klicken")
   ![Dieser Hub ist eingerichtet, Panel öffnen rot markiert](/guide/en/hub_install_11_done.webp "Nach der Einrichtung auf Panel öffnen klicken")

1. Melden Sie sich mit dem Panel-Passwort an, das Sie vorhin festgelegt haben. Die Seite **Übersicht** öffnet sich, und dieser Abschnitt ist abgeschlossen.

   ![Das Passwort ausgefüllt, Anmelden rot markiert](/guide/en/hub_install_13_login_press.webp "Passwort eingeben, auf Anmelden klicken")
   ![Die Übersicht nach der Anmeldung](/guide/en/hub_install_14_dashboard.webp "Die Seite Übersicht öffnet sich")

Zeigt der Assistent einen Fehler oder öffnet er sich nicht, lesen Sie [Hub installieren](/de/hub/install) und [Fehlerbehebung](/de/reference/troubleshooting).

## Schritt 2: Ein Abonnement oder einen API-Schlüssel im AI-Gateway hinzufügen

CloudCLI nutzt Modelle über das AI-Gateway des Hubs. Claude Code installieren Sie deshalb nicht auf dem Computer. Sie können sich mit einem Claude-Abonnement anmelden oder einen API-Schlüssel eines Anbieters hinzufügen. Eines von beiden genügt. Die Kosten legt der Anbieter fest.

### Mit einem Claude-Abonnement anmelden

1. Klicken Sie in der linken Seitenleiste des Panels auf **AI**. Klicken Sie im Abschnitt **Konten** auf **Anmelden** und wählen Sie im Dialog Claude.

   ![Die Seite AI, Anmelden im Abschnitt Konten rot markiert](/guide/en/hub_ai_gateway_18_accounts.webp "Auf Anmelden klicken")
   ![Der Dialog zur Anmeldung mit einem Abonnement, mit der Liste der Anbieter](/guide/en/hub_ai_gateway_08_sign_in.webp "Claude wählen")

1. Der Dialog zeigt eine Adresse. Klicken Sie auf **Kopieren** und öffnen Sie die Adresse im Browser. Melden Sie sich mit Ihrem Claude-Konto an und stimmen Sie zu.

1. Meldet der Browser danach, dass sich die Seite nicht öffnen lässt, ist das zu erwarten. Kopieren Sie den Inhalt der Adressleiste und fügen Sie ihn im Dialog unter **Adressleiste oder Code** ein. Klicken Sie dann auf **Anmeldung abschließen**. Erscheint unter **Konten** eine neue Zeile, ist dieser Abschnitt abgeschlossen.

   ![Der Dialog zur Anmeldung bei Claude, mit einer Adresse und einem Eingabefeld](/guide/en/hub_ai_gateway_17_sign_in_step.webp "Einfügen, dann auf Anmeldung abschließen klicken")

### Einen API-Schlüssel verwenden

Diese Schritte nutzen DeepSeek. Andere Anbieter beschreibt [AI-Gateway](/de/hub/ai_gateway#api-schlussel-hinzufugen).

1. Klicken Sie in der linken Seitenleiste des Panels auf **Zugangsdaten** und im Abschnitt **Token** auf **Token hinzufügen**. Geben Sie unter **Name** `deepseek` ein, fügen Sie Ihren DeepSeek-API-Schlüssel unter **Wert** ein und klicken Sie auf **Token speichern**. Nach dem Speichern wird der Schlüssel nicht mehr angezeigt.

   ![Die Seite Zugangsdaten, Token hinzufügen rot markiert](/guide/en/hub_ai_gateway_01_credentials.webp "Auf Token hinzufügen klicken")
   ![Das Formular für ein neues Token, Token speichern rot markiert](/guide/en/hub_ai_gateway_02_token_form.webp "Ausfüllen, dann auf Token speichern klicken")

1. Klicken Sie in der linken Seitenleiste auf **AI** und im Abschnitt **Anbieter** auf **Anbieter hinzufügen**.

   ![Die Seite AI, Anbieter hinzufügen rot markiert](/guide/en/hub_ai_gateway_03_page.webp)

1. Wählen Sie unter **Dienstanbieter** den Eintrag **DeepSeek**. Das Formular füllt **Name**, **Basis-URL** und die beiden Modellnamen aus.

   ![Die geöffnete Liste Dienstanbieter, die Zeile DeepSeek rot markiert](/guide/en/hub_ai_gateway_20_provider_vendor.webp)

1. Wählen Sie unter **API-Token** den Eintrag `deepseek`, das Token, das Sie vorhin gespeichert haben, und klicken Sie auf **Anbieter speichern**.

   ![Die geöffnete Liste API-Token, das gespeicherte Token rot markiert](/guide/en/hub_ai_gateway_04_provider_token.webp "Das gespeicherte Token wählen")
   ![Das ausgefüllte Anbieterformular, Anbieter speichern rot markiert](/guide/en/hub_ai_gateway_05_provider_form.webp "Auf Anbieter speichern klicken")

1. In der Liste erscheint eine neue Zeile. Klicken Sie auf **Anbieter anwenden**. Erst dann wird die Änderung wirksam. Laden Sie die Seite nach einigen Sekunden neu. Unter **Aktivität** oben auf der Seite beginnt eine Zeile mit der Zahl der Modelle, zum Beispiel **11 Modelle in Betrieb**. Zeigt diese Zeile **deepseek 2**, ist dieser Abschnitt abgeschlossen.

   ![Die Anbieterliste und ein gelber Hinweis, Anbieter anwenden rot markiert](/guide/en/hub_ai_gateway_06_provider_list.webp "Auf Anbieter anwenden klicken")
   ![Aktivität zeigt die bereitgestellten Modelle, 2 davon von deepseek](/guide/en/hub_ai_gateway_09_page_serving.webp "deepseek 2 nach der Zahl der Modelle")

## Schritt 3: CloudCLI im Panel installieren

1. Der untere Teil der linken Seitenleiste listet jeden Rechner, der dem Hub beigetreten ist. Klicken Sie auf den Namen dieses Computers, um seine Seite zu öffnen. **Verfügbare Konten** enthält bereits das Konto, das Sie im Assistenten gewählt haben, mit der Markierung **Standard**. Klicken Sie in seiner Zeile auf **Bearbeiten**.

   ![Der untere Teil der Seitenleiste, der Name dieses Computers rot markiert](/guide/en/deploy_on_a_machine_01_sidebar.webp "Auf den Namen dieses Computers klicken")
   ![Die Rechnerseite, Bearbeiten in einer Kontozeile markiert](/guide/en/hub_ai_gateway_19_account_edit.webp "Auf Bearbeiten klicken")

1. Schalten Sie unter **AI-Tools nutzen das Gateway des Hubs** im Tab **Coding-Agent** die Zeile **Claude Code** ein. Klicken Sie dann auf **Speichern**. Das Claude Code in CloudCLI folgt dieser Zeile.

   ![Das Kontoformular, der Schalter für AI-Tools rot markiert](/guide/en/hub_ai_gateway_13_account_switch.webp "Schalter einschalten, dann auf Speichern klicken")

1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **CloudCLI**, die dann hervorgehoben ist. Klicken Sie danach unten rechts auf **Schließen**.

   ![Die Modulliste, + Modul hinzufügen rot markiert](/guide/en/deploy_cloudcli_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Die Karte CloudCLI ist hervorgehoben, Schließen rot markiert](/guide/en/deploy_cloudcli_03_catalog_ticked.webp "CloudCLI wählen, dann auf Schließen klicken")

1. **CloudCLI** steht jetzt in der Liste. Klicken Sie darauf und dann auf **Installieren**. Dieser Schritt lädt Dateien herunter, und die Seite zeigt eine Liste seiner Schritte. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab CloudCLI zeigt nicht installiert, Installieren rot markiert](/guide/en/deploy_cloudcli_05_install.webp "Auf Installieren klicken")
   ![Der Tab zeigt installiert, Starten rot markiert](/guide/en/deploy_cloudcli_07_installed.webp "Auf Starten klicken")

1. Der Tab listet den Schritt, der npm für Ihr Konto ausführt. Beim ersten Mal dauert er einige Minuten bis über zehn Minuten. Etwa eine halbe Minute, nachdem jeder Schritt grün geworden ist, zeigt der Tab **läuft**. Damit ist dieser Abschnitt abgeschlossen. CloudCLI läuft als das Standardkonto, das Sie im Assistenten gewählt haben. Sie wählen deshalb kein Konto.

   ![Der Tab zeigt läuft, mit einem grünen Punkt bei jedem aufgelisteten Schritt](/guide/en/deploy_cloudcli_17_running.webp)

## Schritt 4: Das Smartphone zum Hub hinzufügen

1. Scannen Sie den QR-Code mit der Kamera des Smartphones oder mit WeChat. Laden Sie die App herunter und installieren Sie sie.

   ![QR-Code der Downloadseite des Android-Clients](/home/qr_app.svg)

1. Klicken Sie im Panel auf dem Computer in der linken Seitenleiste auf **Clients** und dann auf **Neuer Client-Link**. Geben Sie unter **Name** `My phone` ein und klicken Sie auf **Link erzeugen**.

   ![Die Seite Clients, Neuer Client-Link rot markiert](/guide/en/access_join_01_clients.webp "Auf Neuer Client-Link klicken")
   ![Der Dialog mit ausgefülltem Namen, Link erzeugen rot markiert](/guide/en/access_join_02_name.webp "Namen eingeben, dann auf Link erzeugen klicken")

1. Der Dialog zeigt einen QR-Code. Lassen Sie den Dialog offen. Die installierte App heißt **Neutrino**. Öffnen Sie sie auf dem Smartphone und tippen Sie auf der Seite **Hubs** auf **Einem Hub beitreten**. Tippen Sie auf **Kamera erlauben** und richten Sie die Kamera auf den QR-Code im Panel.

   ![Link und QR-Code im Dialog](/guide/en/access_join_03_link.webp "Das Panel zeigt einen QR-Code")
   ![Die Beitrittsseite auf dem Smartphone, die Kamera auf den QR-Code gerichtet](/guide/en/access_android_05_camera_on.webp "Die Kamera des Smartphones auf den QR-Code richten")

1. Erscheint Ihr Hub auf der Seite **Hubs** des Smartphones mit **Verbunden · LAN**, ist dieser Abschnitt abgeschlossen. Klicken Sie im Panel auf **Fertig**, um den Dialog zu schließen.

   ![Die Seite Hubs auf dem Smartphone, verbunden](/guide/en/access_android_07_joined.webp)

## Schritt 5: CloudCLI auf dem Smartphone öffnen

1. Tippen Sie in der unteren Leiste des Smartphones auf **Apps**. Suchen Sie die Zeile mit **CloudCLI** und Ihrem Kontonamen und tippen Sie auf **Verwenden**. Fragt Android nach der Berechtigung für Benachrichtigungen, tippen Sie auf Zulassen. Die Benachrichtigung hält die Verbindung im Hintergrund aufrecht.

   Die Zeile zeigt dann die Schaltfläche **Öffnen**. Tippen Sie darauf, und der Browser des Smartphones öffnet CloudCLI. Sie sind bereits angemeldet und geben kein Passwort ein.

   ![Die Seite Apps auf dem Smartphone mit der Schaltfläche Verwenden](/guide/en/access_android_11_use.webp "Auf Verwenden tippen")
   ![Der Dialog des Systems für die Berechtigung für Benachrichtigungen](/guide/en/access_android_12_notify_prompt.webp "Auf Zulassen tippen")
   ![Die Seite Apps auf dem Smartphone mit der Schaltfläche Öffnen](/guide/en/access_android_13_open.webp "Auf Öffnen tippen")

1. Beim ersten Mal zeigt CloudCLI seine Einrichtungsseite auf Englisch. Füllen Sie **Git Name** und **Git Email** aus und tippen Sie auf **Next**. Tippen Sie auf dem Bildschirm **Connect Your AI Agents** auf **Complete Setup**. Diese Bilder stammen aus einem Browser auf dem Computer. Das Smartphone zeigt denselben Inhalt in einem schmaleren Layout.

   ![Der Bildschirm Git Configuration, das Feld Git Name rot markiert](/guide/en/deploy_cloudcli_20_git_config.webp "Ausfüllen, dann auf Next tippen")
   ![Der Bildschirm Connect Your AI Agents, Complete Setup rot markiert](/guide/en/deploy_cloudcli_22_connect_agents.webp "Auf Complete Setup tippen")

1. Die Hauptseite von CloudCLI öffnet sich. Können Sie dort die Projekte auf Ihrem Computer öffnen und mit Claude Code chatten, sind Sie fertig. Die Sprache von CloudCLI ändern Sie rechts unter **Quick Settings** im Feld **Language**.

   ![Die Hauptseite von CloudCLI, der kleine Pfeil rechts rot markiert](/guide/en/deploy_cloudcli_23_home.webp "Die Hauptseite in einem Browser auf dem Computer")
   ![CloudCLI auf dem Smartphone](/guide/en/access_android_14_browser.webp "Dieselbe Seite auf dem Smartphone")

Wie Sie den Hub von außerhalb Ihres Netzwerks nutzen, steht unter [Externer Zugriff: eine Methode wählen](/de/access/ways_in). Wie Sie eine App mit anderen Personen teilen, steht unter [App-Freigabe](/de/share/web_share).
