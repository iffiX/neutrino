---
description: "Neutrino Hub installiert Apps im Panel auf jedem beigetretenen Rechner: Rechner wählen, Modul hinzufügen, auf Installieren klicken. Auf jedem Rechner sind die Schritte gleich."
---

# Eine App auf einem Rechner installieren

Im Panel installieren Sie Apps auf jedem Rechner, der dem Hub beigetreten ist. Ein Rechner ist ein Computer, der dem Hub beigetreten ist. Der Computer, auf dem der Hub läuft, ist bereits beigetreten, Sie haben also von Anfang an einen Rechner.

Als Beispiel dient VSCodium: Modul hinzufügen, installieren, starten, weitere Konten hinzufügen, stoppen, Version wechseln und deinstallieren. Andere Apps folgen denselben Schritten, und die Seite jeder App nennt ihre Abweichungen. Im Panel heißt eine App **Modul**.

## Die Rechnerseite öffnen

1. Öffnen Sie das Panel im Browser und melden Sie sich an.
1. Die untere Hälfte der linken Seitenleiste listet jeden Rechner, der dem Hub beigetreten ist. Klicken Sie auf den Rechner, auf dem Sie die App installieren möchten.

   ![Die untere Hälfte der linken Seitenleiste, der Name des Rechners rot markiert](/guide/en/deploy_on_a_machine_01_sidebar.webp)

Rechts öffnet sich die Rechnerseite. Oben steht die Überwachung, weiter unten liegen die Bereiche **Verfügbare Konten** und **Modulkonfiguration**. Alle folgenden Schritte finden in diesen beiden Bereichen statt.

## Konten

Eine App läuft unter einem Systemkonto, und die Dateien, die sie anlegt, gehören diesem Konto. **Verfügbare Konten** listet die Konten, die der Hub verwenden kann.

Jeder Rechner hat ein Standardkonto, dessen Zeile die Markierung **Standard** trägt; es lässt sich später nicht ändern. Terminal, SSH-Server, Dateifreigabe und jede App, die unter einem Konto läuft, aktivieren das Standardkonto automatisch. Deshalb wählen Sie bei der Installation einer App kein Konto. Der Rechner des Hubs hat sein Standardkonto im [Einrichtungsassistenten](/de/hub/install) erhalten.

Ein Rechner, der per Link oder SSH beigetreten ist, braucht zuerst sein erstes Konto, wie [Das erste Konto hinzufügen](#das-erste-konto-hinzufugen) beschreibt. Beim Upgrade von 0.6.1 wird auf jedem Rechner das zuerst hinzugefügte Konto automatisch zum Standardkonto. Ein Rechner ohne Konto zeigt **unvollständig**.

### Ein weiteres Konto hinzufügen

Nutzt ein weiteres Konto dieses Rechners Apps, fügen Sie es unter **Verfügbare Konten** hinzu. Jedes Konto fügen Sie nur einmal hinzu.

1. Klicken Sie im Bereich **Verfügbare Konten** oben rechts auf **Hinzufügen**.

   ![Der Bereich Verfügbare Konten, die Zeile lab mit der Markierung Standard, die Schaltfläche Hinzufügen rot markiert](/guide/en/deploy_on_a_machine_02_accounts.webp)

1. Klicken Sie im geöffneten Formular auf das Feld **Systemkonto**. Die Liste zeigt die Konten dieses Rechners, die sich anmelden können und noch nicht hinzugefügt sind, rechts daneben ihren Benutzerordner. Klicken Sie auf das Konto, hier dev.

   ![Das Kontoformular, das Feld Systemkonto rot markiert](/guide/en/deploy_on_a_machine_03_account_form2.webp "Auf Systemkonto klicken")
   ![Die Liste der Systemkonten, die Zeile dev rot markiert](/guide/en/deploy_on_a_machine_04_account_pick_dev.webp "Auf dev klicken")

1. Lassen Sie die übrigen Felder leer und klicken Sie auf **Speichern**.

   ![Das ausgefüllte Formular, die Schaltfläche Speichern rot markiert](/guide/en/deploy_on_a_machine_05_account_save_dev.webp)

1. Der Hub prüft zuerst, ob sich das Konto anmelden kann, und speichert es dann. Ist das Konto hinzugefügt, erscheint es in der Liste.

   ![In der Liste steht unter lab die neue Zeile dev, rot markiert](/guide/en/deploy_on_a_machine_06_account_saved_dev.webp)

Schlägt die Prüfung fehl, steht der Grund unter dem Formular, und der Hub speichert nichts. Unter Linux und macOS prüft er, ob das Konto eine Login-Shell hat und ob sein Benutzerordner existiert. Unter Windows meldet er sich einmal mit dem Passwort aus dem Formular an.

Die Liste enthält nur Konten, die sich anmelden können. Unter Linux und macOS sind das die Konten mit Login-Shell und vorhandenem Benutzerordner. Unter Windows sind es die Konten, die sich auf diesem Computer mindestens einmal angemeldet haben. Fehlt das gewünschte Konto, melden Sie sich zuerst einmal mit diesem Konto am Computer an.

Die anderen Felder des Formulars bleiben meist leer, und mit den Standardwerten funktionieren alle folgenden Schritte. Die Felder:

| Einstellung                              | Zweck                                                                                                                                                                                                                                                |
| ---------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Freigabepfad**                         | Der Ordner, den die Dateifreigabe für dieses Konto freigibt; leer heißt der Benutzerordner des Kontos                                                                                                                                                |
| **Shell**                                | Das Programm, das beim Öffnen eines Terminals läuft; leer heißt die eigene Shell des Kontos                                                                                                                                                          |
| **AI-Tools nutzen das Gateway des Hubs** | Ein Schalter pro AI-Tool und App, auf den Tabs **Coding-Agent** und **Andere Apps**; jedes eingeschaltete nutzt das [AI-Gateway](/de/hub/ai_gateway). Solange das Gateway kein Modell hat, lässt sich ein ausgeschalteter Schalter nicht einschalten |

Unter Windows hat das Formular zusätzlich das Feld **Passwort**. Geben Sie dort das Passwort ein, mit dem sich dieses Konto bei Windows anmeldet. Neutrino Hub meldet sich damit als dieses Konto an, um Apps auf diesem Rechner auszuführen. Auch wenn Sie sich sonst mit einer PIN anmelden, geben Sie das Passwort ein.

Bei einem falschen Passwort zeigt das Formular **Ungültige Zugangsdaten: Windows akzeptiert dieses Passwort für dev nicht. Das richtige eingeben und erneut versuchen.** Eine spätere Änderung des Passworts prüft der Hub genauso.

![Das Kontoformular eines Windows-Rechners, das Feld Passwort rot markiert](/guide/en/deploy_on_a_machine_44_windows_account.webp)

Um später die Einstellungen eines Kontos zu ändern, klicken Sie in seiner Zeile auf **Bearbeiten**. Um es zu löschen, klicken Sie auf **Entfernen**; der Dialog nennt die Apps, die danach nicht mehr unter diesem Konto laufen. Das Standardkonto hat kein **Entfernen**.

![Der Dialog zum Entfernen von dev, die Schaltfläche Entfernen rot markiert](/guide/en/deploy_on_a_machine_91_remove_dev.webp)

### Das erste Konto hinzufügen

Ein Rechner, der per Link oder SSH beigetreten ist, hat anfangs kein Konto. In der linken Seitenleiste stehen dann hinter seinem Namen ein gelber Punkt und **unvollständig**, und auch oben auf seiner Seite steht **unvollständig**. Alle Module und **+ Modul hinzufügen** sind grau, und unter den Modulen steht **Zuerst das Standardkonto dieses Rechners unter Verfügbare Konten hinzufügen.**

![Die Seite eines unvollständigen Rechners, Verfügbare Konten ist leer, die Schaltfläche Hinzufügen rot markiert](/guide/en/deploy_on_a_machine_46_incomplete.webp)

1. Klicken Sie oben rechts unter **Verfügbare Konten** auf **Hinzufügen**. Wählen Sie wie im vorigen Abschnitt das Konto, das Sie sonst benutzen, und klicken Sie auf **Speichern**.
1. Ein Dialog zeigt **lab zum Standardkonto machen** und nennt, dass sich das später nicht ändern lässt. Ist es das richtige Konto, klicken Sie auf **Als Standard festlegen**.

   ![Der Dialog lab zum Standardkonto machen, die Schaltfläche Als Standard festlegen rot markiert](/guide/en/deploy_on_a_machine_47_first_confirm.webp)

Trägt das Konto die Markierung **Standard**, verschwindet **unvollständig**, und die Module sind nutzbar. Terminal und SSH-Server haben dieses Konto bereits aktiviert.

### Falsches Standardkonto

Das Standardkonto lässt sich nicht ändern. Haben Sie das falsche Konto gewählt oder hat das System es gelöscht, lassen Sie den Rechner erneut beitreten:

- Ein Rechner, der per Link oder SSH beigetreten ist: Klicken Sie auf der Seite **Agents** in seiner Zeile auf [Entfernen](/de/hub/agents#entfernen). [Deinstallieren Sie dann den Agenten](/de/hub/uninstall) auf diesem Computer, installieren Sie ihn neu, treten Sie dem Hub bei und fügen Sie das erste Konto hinzu.
- Der Rechner des Hubs: [Deinstallieren Sie den Hub](/de/hub/uninstall) samt Konfiguration und installieren Sie ihn neu. Der Einrichtungsassistent fragt das Konto erneut ab.

## Modul hinzufügen

Links im Bereich **Modulkonfiguration** steht die Modulliste. Anfangs enthält sie nur **Terminal**, **SSH-Server** und **Remotedesktop**, und diese drei sind bereits installiert. Jede andere App fügen Sie zuerst dieser Liste hinzu. Sie erscheint dann unter diesen drei in einer festen Reihenfolge, die [Arten von Apps](/de/deploy/app_kinds) nennt.

1. Klicken Sie unter der Liste auf **+ Modul hinzufügen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_on_a_machine_07_add_module.webp)

1. Jede Karte im Dialog ist eine App. Die Schaltflächen oben filtern nach Zweck: zuerst **Alle**, dann dieselben Kategorien wie das Menü **Bereitstellen** dieser Website. Mit dem Feld oben rechts suchen Sie. Haken Sie das Kästchen oben rechts auf der Karte der App an, hier VSCodium.

   Steht die App in der Liste, ist die Karte hervorgehoben. Sie können weitere Apps anhaken. Klicken Sie danach auf **Schließen**.

   ![Der Dialog Modul hinzufügen, die Karte VSCodium rot markiert](/guide/en/deploy_on_a_machine_08_catalog.webp "Auf VSCodium klicken")
   ![Die Karte VSCodium ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_on_a_machine_09_catalog_ticked.webp "Auf Schließen klicken")

Dieser Schritt fügt nur einen Tab hinzu; die Software installiert erst der nächste Abschnitt. Brauchen Sie einen Tab nicht mehr, öffnen Sie den Dialog und entfernen Sie den Haken bei der App. Bei einer installierten App lässt sich der Haken nicht entfernen; deinstallieren Sie sie zuerst. Eine graue Karte ohne Kästchen lässt sich nicht hinzufügen, weil dieser Rechner die App nicht ausführen kann.

## Installieren

1. Klicken Sie in der Liste links auf die Zeile VSCodium, und rechts erscheint ihr Tab. Die Markierungen **Externe Quelle** und **Kontodienst** hinter dem Titel zeigen Quelle und Art, wie [Arten von Apps](/de/deploy/app_kinds) erklärt. Klicken Sie dann auf **Installieren**.

   ![Die Modulliste, die Zeile VSCodium rot markiert](/guide/en/deploy_on_a_machine_10_tab.webp "Auf VSCodium klicken")
   ![Der Tab VSCodium zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_on_a_machine_11_install.webp "Auf Installieren klicken")

1. Der Tab listet jeden Schritt auf. Ein grüner Punkt markiert einen fertigen Schritt, ein gelber einen laufenden und ein grauer einen, der noch nicht begonnen hat. Die Zeile links zeigt außerdem **1/4**, also Schritt 1 von 4.

   ![Der Tab zeigt wird installiert und vier Schritte, die Schaltfläche Abbrechen rot markiert](/guide/en/deploy_on_a_machine_12_installing.webp)

1. Zeigt der Tab **installiert**, ist die Installation abgeschlossen. Die App läuft noch nicht.

   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_on_a_machine_14_installed.webp)

Jeder Download nutzt eine schnelle und stabile Quelle, die der Hub automatisch wählt. Eine Installation, die ein Programm selbst ausführt, etwa npm oder pip, nutzt von Anfang bis Ende eine Quelle. Kann ein Schritt noch nicht beginnen, steht der Grund unter diesem Schritt. Mehrere Apps lassen sich gleichzeitig installieren und warten nur, wenn sie dieselbe Ressource brauchen; der Tab zeigt dann **in Warteschlange**.

Das Feld **Protokoll · letzte 200 Zeilen** weiter unten zeigt nur das eigene Protokoll der App und ist deshalb während einer Installation meist leer. Den Fortschritt der Installation zeigt die Schrittliste.

Während einer ersten Installation wird aus **Installieren** die Schaltfläche **Abbrechen**. Um die Installation zu verwerfen, klicken Sie auf **Abbrechen** und im Dialog auf **Installation abbrechen**. Der laufende Schritt läuft zu Ende, die folgenden Schritte entfallen, und alles bisher Installierte wird entfernt. Um stattdessen weiterzumachen, klicken Sie auf **Weiter installieren**.

![Der Dialog zum Abbrechen der Installation, die Schaltfläche Installation abbrechen rot markiert](/guide/en/deploy_on_a_machine_13_cancel_dialog.webp)

Der erste Start von Ayakaleaf dauert länger, und auch in dieser Zeit erscheint **Abbrechen**. Beim Versionswechsel und bei einer bereits installierten App fehlt die Schaltfläche.

## Starten

Eine installierte App ist ein Dienst auf diesem Rechner. **Starten** führt sie aus, **Stoppen** hält sie an. Terminal, SSH-Server und Remotedesktop sind Ausnahmen ohne **Starten** und **Stoppen**.

1. Klicken Sie auf **Starten**, die im vorigen Bild rot markierte Schaltfläche.
1. Der Tab zeigt **läuft**. VSCodium läuft bereits unter dem Standardkonto lab, und Sie stellen nichts weiter ein.

   ![Der Tab zeigt läuft, die Schaltfläche Konfigurieren rot markiert](/guide/en/deploy_on_a_machine_19_running.webp)

Die App erscheint jetzt im Client auf der Seite **Apps**, mit dem Kontonamen hinter ihrem Namen, zum Beispiel **VSCodium (lab)**. Wie Sie sie nutzen, erklärt die Seite der jeweiligen App.

## Weitere Konten hinzufügen

Terminal, SSH-Server, Dateifreigabe, VS Code, VSCodium, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code und SiYuan können weitere Konten aufnehmen. Dasselbe gilt für die Befehlszeilenprogramme Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi und Antigravity CLI. Für jedes aktivierte Konto läuft eine eigene Instanz der App. Das Standardkonto bleibt aktiviert und lässt sich nicht abwählen.

Ein Konto muss unter **Verfügbare Konten** stehen, bevor Sie es aktivieren, wie [Ein weiteres Konto hinzufügen](#ein-weiteres-konto-hinzufugen) beschreibt.

1. Klicken Sie auf **Konfigurieren**, und unter dem Tab öffnen sich die Einstellungen. Unter **Aktivierte Konten** ist das Standardkonto lab bereits angehakt und grau. Haken Sie das gewünschte Konto an, hier dev.

   ![Das Feld Aktivierte Konten, lab angehakt, die Zeile dev rot markiert](/guide/en/deploy_on_a_machine_15_tick_dev.webp)

1. Die Schaltfläche weiter unten wird aktiv; klicken Sie auf **VSCodium anwenden**.

   ![dev ist angehakt, die Schaltfläche VSCodium anwenden rot markiert](/guide/en/deploy_on_a_machine_16_apply_dev.webp)

1. Nach einigen Sekunden zeigt dev **läuft**, und die Leiste unter der Liste zeigt wieder **Hier wurde nichts geändert.** Im Client erscheint jetzt auch **VSCodium (dev)**.

   ![Hinter lab und dev steht jeweils läuft](/guide/en/deploy_on_a_machine_17_applied_dev.webp)

Klicken Sie auf **Konfiguration ausblenden**, um die Einstellungen zu schließen. Das Protokollfeld zeigt dann das eigene Protokoll der App.

![Der Tab zeigt läuft, im Protokollfeld steht Ausgabe](/guide/en/deploy_on_a_machine_18_running.webp)

Weder das Hinzufügen eines Kontos noch eine geänderte Einstellung startet die App. Ist die App gestoppt, können Sie auch zuerst konfigurieren und später auf **Starten** klicken. Unter der Konfiguration steht dann **Das Modul ist gestoppt; diese Einstellungen wirken beim nächsten Start.**

Die anderen Apps laufen einmal pro Rechner und haben kein Feld **Aktivierte Konten**. Unter Windows und macOS läuft Container unter dem Standardkonto. Hermes WebUI, Ayakaleaf und AstrBot nutzen das AI-Gateway, solange ihre eigene Zeile eingeschaltet ist. Die Zeilen stehen unter **Andere Apps** in **AI-Tools nutzen das Gateway des Hubs** des Standardkontos.

Bei Gitea und Container öffnet **Konfigurieren** ihre eigenen Einstellungen, die ihre Seiten beschreiben. Hermes WebUI, Ayakaleaf und AstrBot haben keine Schaltfläche **Konfigurieren**.

## Stoppen

Eine App, die Sie eine Weile nicht brauchen, können Sie stoppen. Das gibt ihren Arbeitsspeicher und ihre Ports frei.

1. Klicken Sie auf **Stoppen**.

   ![Der Tab zeigt läuft, die Schaltfläche Stoppen rot markiert](/guide/en/deploy_on_a_machine_30_stop.webp)

1. Der Tab zeigt **wird gestoppt** und dann **gestoppt**. Brauchen Sie die App, klicken Sie auf **Starten**; der Tab zeigt **wird gestartet** und dann wieder **läuft**.

   ![Der Tab zeigt gestoppt, die Schaltfläche Starten rot markiert](/guide/en/deploy_on_a_machine_31_stopped.webp "Auf Starten klicken")
   ![Der Tab zeigt wieder läuft](/guide/en/deploy_on_a_machine_32_started.webp "Läuft wieder")

Eine gestoppte App bleibt auch nach einem Neustart des Computers gestoppt, bis Sie auf **Starten** klicken. In dieser Zeit fehlt ihre Zeile im Client, und ihre Freigabelinks öffnen sich nicht. Die Links bleiben gleich und funktionieren nach dem Start wieder.

Während die App gestoppt ist, können Sie Konten ändern, freigegebene Ordner hinzufügen und auf **Konfigurieren** klicken, und nichts davon startet sie. Nach einer Änderung zeigen die Einstellungen **Das Modul ist gestoppt; diese Einstellungen wirken beim nächsten Start.**

![Die Einstellungen einer App zeigen Das Modul ist gestoppt; diese Einstellungen wirken beim nächsten Start](/guide/en/deploy_on_a_machine_43_stopped_hint.webp)

## Version wechseln

**Installieren** installiert die Version, die Neutrino Hub getestet hat, oder bei eingeschaltetem [automatischem Update](#automatisches-update) die neueste Version. Zeigt die Versionszeile **Installiert: 1.143.17183** und **· neueste: 1.143.17232**, ist die erste Zahl die installierte Version und die zweite die neueste Version des Herausgebers. Ist die installierte Version die neueste, zeigt die Zeile nur **Installiert**.

1. Klicken Sie auf **Andere Version installieren…**.

   ![Die Versionszeile, die Schaltfläche Andere Version installieren rot markiert](/guide/en/deploy_on_a_machine_33_version_button.webp)

1. Der Dialog listet neuere Versionen zuerst. **getestet** markiert die getestete Version, **ungetestet** die neueren Versionen, und ein Haken zeigt die installierte. Klicken Sie auf die gewünschte Version, hier 1.143.17183.

   Der Dialog schließt sich, der Tab beginnt mit **Zu Version 1.143.17183 wechseln**, und danach wird die App konfiguriert und gestartet.

   ![Die Versionsliste, die Zeile 1.143.17183 rot markiert](/guide/en/deploy_on_a_machine_34_version_dialog.webp "Auf 1.143.17183 klicken")
   ![Der Tab zeigt wird installiert, der erste Schritt ist Zu Version 1.143.17183 wechseln](/guide/en/deploy_on_a_machine_35_version_switching.webp "Zu dieser Version wechseln")

1. Der Tab zeigt wieder **läuft**, und die Versionszeile nennt die neue Version.

   ![Die Versionszeile zeigt Installiert: 1.143.17183, die Schaltfläche Update rot markiert](/guide/en/deploy_on_a_machine_36_version_older.webp)

**Update** daneben wechselt direkt zur neuesten Version des Herausgebers, nicht zur getesteten. Die neueste Version kann **ungetestet** sein; macht sie Probleme, wechseln Sie zurück zur vorigen Version. Ist die neueste Version bereits installiert, ist die Schaltfläche grau.

![Die neueste Version 1.143.17232 ist installiert, die Schaltfläche Update ist grau](/guide/en/deploy_on_a_machine_38_updated.webp)

Um zur getesteten Version zurückzukehren, klicken Sie oben im Dialog auf **Der getesteten Version folgen**.

Hermes WebUI, ComfyUI, DeepSeek Harness, Dateifreigabe, Container unter Linux und Container mit Ihrem eigenen Podman haben keine Versionswahl. Ihr Dialog zeigt eine Version, die sich nicht wählen lässt. Gitea, Ayakaleaf, AstrBot, Codeg, CloudCLI, OpenCode und DeepSeek Harness tragen auf ihrem Tab **Nur Upgrade**. In ihrem Dialog sind Versionen, die älter als die installierte sind, grau und nicht wählbar, wie [Arten von Apps](/de/deploy/app_kinds#nur-upgrade) beschreibt.

## Automatisches Update

Die Versionszeile endet mit der Schaltfläche **Automatisches Update**. Ein Haken in ihrem kleinen Kästchen heißt, das automatische Update ist eingeschaltet, und jeder Klick schaltet es ein oder aus.

Der Hub liest jeden Tag die Versionslisten der Herausgeber. Ist das automatische Update eingeschaltet und die neueste Version der Liste neuer als die installierte, stellt der Hub den Rechner auf diese Version um. Das funktioniert wie **Update**, und der Tab zeigt **Update auf** mit der Version. Ein Rechner, der offline ist, wird bei der nächsten Verbindung mit dem Hub aktualisiert. Das erste **Installieren** installiert sofort die neueste Version.

Jede App auf jedem Rechner hat ihre eigene Einstellung. Bei den Apps der Kategorie **AI-Agenten** im Dialog **Modul hinzufügen**, etwa Claude Code, Codex und OpenCode, ist sie anfangs eingeschaltet, bei allen anderen Apps ausgeschaltet. Wählen Sie mit **Andere Version installieren…** eine andere als die neueste Version oder klicken Sie auf **Der getesteten Version folgen**, schaltet sich das automatische Update zugleich aus. Das automatische Update wechselt nur zu neueren Versionen, nie zurück, und eine App ohne Versionswahl hat keine Schaltfläche **Automatisches Update**.

## Deinstallieren

1. Klicken Sie auf **Deinstallieren**.

   ![Die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_on_a_machine_39_uninstall.webp)

1. Der zweite Satz im Dialog sagt, ob die Daten der App erhalten bleiben oder gelöscht werden; die Einstellungen und Erweiterungen von VSCodium bleiben im Benutzerordner jedes Kontos. Löscht die App Daten, sind dieser Satz und die Bestätigungsschaltfläche rot. Klicken Sie zum Bestätigen auf **Deinstallieren**. Um die App zu behalten, klicken Sie auf **Abbrechen** oder außerhalb des Dialogs.

   ![Der Dialog zum Deinstallieren, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_on_a_machine_40_uninstall_dialog.webp)

1. Der Tab zeigt wieder **nicht installiert**.

   ![Der Tab zeigt nicht installiert, die Schaltfläche Installieren ist wieder aktiv](/guide/en/deploy_on_a_machine_42_uninstalled.webp)

Die Deinstallation beendet jede Freigabe der App, und um sie wieder zu nutzen, erzeugen Sie neue Links. Der Tab bleibt in der Liste; um ihn auszublenden, entfernen Sie unter **+ Modul hinzufügen** den Haken bei der App. Installieren Sie dieselbe App erneut, bleiben die zuletzt aktivierten Konten aktiviert, und die App läuft, nachdem Sie auf **Starten** geklickt haben. Braucht noch eine andere App Container, deinstallieren Sie zuerst diese App und danach Container.

## Apps, die Container brauchen

Hermes WebUI, Ayakaleaf und AstrBot laufen in Containern, und ihre Karten zeigen **Benötigt: Container**.

![Die Karte Hermes WebUI zeigt, dass sie Container braucht, rot markiert](/guide/en/deploy_on_a_machine_20_requires_card.webp)

Ist Container noch nicht installiert, öffnet **Installieren** zuerst eine Rückfrage mit **Damit werden außerdem installiert:** und **Container**. **Ja** installiert beide Module, **Nein** keines.

![Die Rückfrage nennt Container, darunter die Schaltflächen Nein und Ja](/guide/en/deploy_on_a_machine_21_requires_dialog.webp)

Unter Linux ist das der letzte Schritt. Unter Windows und macOS laufen die Container in einer virtuellen Maschine des Standardkontos, und die erste Installation öffnet danach **Ausführungseinstellungen**.

1. Prüfen Sie die Standardwerte von **CPUs**, **Arbeitsspeicher (GiB)** und **Datenträgerlimit (GiB)**. Nach dem ersten Start der virtuellen Maschine braucht eine Änderung von CPUs oder Arbeitsspeicher einen Neustart der virtuellen Maschine, und der Datenträger lässt sich nur vergrößern.
1. Klicken Sie auf **Installieren**.

![Der Dialog Ausführungseinstellungen, die Schaltfläche Installieren rot markiert](/guide/en/containers_run_settings.webp)

Unter Windows kann die Installation von Container einen Neustart des Computers brauchen. Der Tab Container zeigt dann **Windows muss neu starten, um WSL fertig einzuschalten; die Installation geht danach weiter.** und daneben **Jetzt neu starten**. Speichern Sie zuerst Ihre Arbeit, denn alle auf diesem Rechner geöffneten Programme werden geschlossen. Klicken Sie dann auf **Jetzt neu starten** und im Dialog auf **Neu starten**.

Nach dem Neustart geht die Installation automatisch weiter. Apps, die auf Container warten, zeigen auf ihren Tabs dieselbe Schaltfläche.

![Der Tab Container meldet, dass Windows neu starten muss, die Schaltfläche Jetzt neu starten rot markiert](/guide/en/deploy_containers_18_reboot.webp)

## Fehler und Rechner offline

Zeigt der Tab **Installation fehlgeschlagen** oder **fehlgeschlagen**, steht der Grund unter dem fehlgeschlagenen Schritt. Beheben Sie das Problem und klicken Sie erneut auf dieselbe Schaltfläche, um es noch einmal zu versuchen. Zeigt der Tab **Installation fehlgeschlagen**, können Sie auch auf **Deinstallieren** klicken, um eine halb fertige Installation zu entfernen.

![Der Tab Dateifreigabe zeigt Installation fehlgeschlagen, unter dem fehlgeschlagenen Schritt steht der Grund](/guide/en/deploy_on_a_machine_23_failed.webp)

Ist dieser Rechner offline, sind alle Schaltflächen grau, und der Tab zeigt **Der Agent ist offline.** Sobald der Rechner wieder mit dem Hub verbunden ist, sind die Schaltflächen wieder aktiv. Was jede Fehlermeldung bedeutet und wie Sie sie beheben, steht unter [Fehlerbehebung](/de/reference/troubleshooting).
