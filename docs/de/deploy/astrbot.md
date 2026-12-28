---
title: "AstrBot mit einem Klick bereitstellen"
description: "Neutrino Hub stellt AstrBot mit einem Klick unter Windows, macOS und Linux bereit: Chatbots für QQ, WeChat, Telegram und Slack, die mit den AI-Modellen des Hubs antworten."
---

# AstrBot

AstrBot ist eine Chatbot-Plattform mit eigener Verwaltungsoberfläche im Web. Sie bringt große Sprachmodelle in Chat-Apps wie QQ, WeChat, Telegram und Slack. Seine Bots antworten mit den Modellen des AI-Gateways im Hub.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.2" />

AstrBot läuft im Modul [Container](/de/deploy/containers), mit einer Instanz pro Rechner. Alle, die es öffnen, sehen dieselben Bots, Unterhaltungen und Plugins.

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub |
| ------- | -------------------- | ------------------------------ |
| Linux   | amd64, arm64         | 0.6.2                          |
| Windows | amd64                | 0.6.2                          |
| macOS   | Apple Silicon, Intel | 0.6.2                          |

## Installieren

AstrBot folgt der Zeile **AstrBot** im Tab **Andere Apps** unter **AI-Tools nutzen das Gateway des Hubs** des Standardkontos. Ist die Zeile eingeschaltet, kommen die Modelle der Bots aus dem AI-Gateway. Fügen Sie vorher im [AI-Gateway](/de/hub/ai_gateway) einen API-Schlüssel oder ein Abonnementkonto hinzu.

Die Zeile erscheint, nachdem Sie auf **Installieren** geklickt haben. Bearbeiten Sie dann das Standardkonto auf der Rechnerseite und schalten Sie die Zeile ein, wie [Dem Hub beigetretene Rechner](/de/hub/ai_gateway#dem-hub-beigetretene-rechner) beschreibt.

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, auf dem Sie installieren möchten.
1. Klicken Sie im Bereich **Modulkonfiguration** auf **+ Modul hinzufügen**. Klicken Sie im Dialog auf die Karte **AstrBot**, die **Benötigt: Container** zeigt. Wenn die Karte hervorgehoben ist, klicken Sie auf **Schließen**.

   ![Die Modulliste, die Schaltfläche Modul hinzufügen rot markiert](/guide/en/deploy_astrbot_01_add_module.webp "Auf + Modul hinzufügen klicken")
   ![Der Dialog Modul hinzufügen, die Karte AstrBot rot markiert](/guide/en/deploy_astrbot_02_catalog.webp "Auf AstrBot klicken")
   ![Die Karte AstrBot ist hervorgehoben, die Schaltfläche Schließen rot markiert](/guide/en/deploy_astrbot_03_catalog_ticked.webp "Auf Schließen klicken")

1. Klicken Sie nach dem Schließen des Dialogs in der Liste links auf die Zeile **AstrBot**, und rechts erscheint ihr Tab. Klicken Sie auf **Installieren**. Ist das Modul Container noch nicht installiert, erscheint zuerst eine Rückfrage, und **Ja** installiert beide Module. Auf den Bildern ist das Modul Container schon installiert, deshalb erscheint keine Rückfrage.

   ![Die Modulliste, die Zeile AstrBot rot markiert](/guide/en/deploy_astrbot_04_tab.webp "Auf AstrBot klicken")
   ![Der Tab AstrBot zeigt nicht installiert, die Schaltfläche Installieren rot markiert](/guide/en/deploy_astrbot_05_install.webp "Auf Installieren klicken")

1. Unter Windows und macOS öffnet die erste Installation danach **Ausführungseinstellungen**. Prüfen Sie **CPUs**, **Arbeitsspeicher (GiB)** und **Datenträgerlimit (GiB)** und klicken Sie auf **Installieren**. Ist unter Windows ein Neustart nötig, zeigt der Tab **Jetzt neu starten**, und die Installation läuft nach dem Neustart weiter. Die Einzelheiten stehen unter [Apps, die Container brauchen](/de/deploy/on_a_machine#apps-die-container-brauchen); unter Linux gibt es diesen Dialog nicht.

   ![Der Dialog Ausführungseinstellungen, die Schaltfläche Installieren rot markiert](/guide/en/containers_run_settings.webp)

1. Der Tab listet jeden Schritt auf. Er lädt ein Image von etwa 723 MB herunter, was einige Minuten dauert. Zeigt der Tab **installiert**, klicken Sie auf **Starten**.

   ![Der Tab zeigt wird installiert und darunter jeden Schritt](/guide/en/deploy_astrbot_06_installing.webp "Wird installiert")
   ![Der Tab zeigt installiert, die Schaltfläche Starten rot markiert](/guide/en/deploy_astrbot_07_installed.webp "Auf Starten klicken")

1. Dieser Schritt führt **Erster Start** aus, meist in etwa einer Minute. Zeigt der Tab **läuft**, ist die Installation abgeschlossen.

   ![Der Tab führt gerade den Schritt Erster Start aus](/guide/en/deploy_astrbot_08_first_start.webp "Erster Start")
   ![Der Tab zeigt läuft](/guide/en/deploy_astrbot_09_running.webp "Läuft")

## Verwenden

### AstrBot öffnen

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt.

1. Öffnen Sie im Client die Seite **Apps** und suchen Sie die Zeile **AstrBot**. Klicken Sie auf **Verwenden**. Die Zeile zeigt dann die Schaltflächen **Konfigurieren**, **Öffnen** und **Beenden**. Klicken Sie auf **Öffnen**.

   ![Die Seite Apps im Client, die Schaltfläche Verwenden rot markiert](/guide/en/deploy_astrbot_40_client_use.webp "Auf Verwenden klicken")
   ![Die Zeile hat eine lokale Adresse, die Schaltfläche Öffnen rot markiert](/guide/en/deploy_astrbot_41_client_open.webp "Auf Öffnen klicken")

1. Der Browser öffnet die Verwaltungsoberfläche von AstrBot bereits angemeldet, ohne Passwort. Beim ersten Öffnen erscheint zuerst ein Willkommensdialog; klicken Sie unten auf **关闭** (Schließen).

   Bots, Plugins und Personas fügen Sie in der Verwaltungsoberfläche hinzu. Ist die Zeile **AstrBot** des Standardkontos eingeschaltet, ist AstrBot mit dem AI-Gateway verbunden und nutzt das [Standardmodell](/de/hub/ai_gateway#standardmodell) des Gateways. Die Verwaltungsoberfläche startet unabhängig von der Sprache des Browsers auf Chinesisch. Um auf Englisch umzustellen, klicken Sie oben rechts auf **选项** (Optionen) und wählen Sie unter **语言** (Sprache) den Eintrag **English**.

   ![Die Verwaltungsoberfläche von AstrBot im Browser](/guide/en/deploy_astrbot_24_main.webp)

Wenn Sie fertig sind, kehren Sie zum Client zurück und klicken Sie auf **Beenden**. Auf dem Smartphone ist der Ablauf gleich: Tippen Sie auf der Seite **Apps** auf **Verwenden** und dann auf **Öffnen**. Die Bots laufen auf dem Rechner weiter, unabhängig davon, was der Client tut.

### Unterstützte Chat-Plattformen

Bei diesen Plattformen baut AstrBot die Verbindung zu den Servern der Plattform auf. Über diese Verbindung sendet und empfängt es Nachrichten, deshalb funktionieren sie:

| Plattform              | Verbindung                                              |
| ---------------------- | ------------------------------------------------------- |
| Offizieller Bot von QQ | WebSocket                                               |
| Persönliches WeChat    | Offizielles iLink von Tencent, per QR-Code              |
| AI-Bot von WeCom       | Dauerverbindung                                         |
| Feishu, Lark           | Dauerverbindung                                         |
| DingTalk               | Stream                                                  |
| Telegram               | Long Polling                                            |
| Discord                | Gateway                                                 |
| Slack                  | Socket Mode                                             |
| Misskey, KOOK, Satori  | WebSocket                                               |
| Mattermost             | WebSocket; Nachrichtenschaltflächen funktionieren nicht |

Die folgenden Plattformen arbeiten mit Webhooks: Die Server der Plattform senden jede Nachricht an eine öffentliche HTTPS-Adresse, die Sie angeben. Der Hub gibt AstrBot keine öffentliche Adresse, deshalb funktionieren diese Plattformen nicht. Persönliches WeChat funktioniert, WeChat Official Accounts funktionieren nicht:

| Plattform                                           | Grund                                     |
| --------------------------------------------------- | ----------------------------------------- |
| WeChat Official Accounts                            | Nur über Webhook                          |
| App von WeCom, Kundendienst von WeChat              | Nur über Webhook                          |
| Offizieller Bot von QQ im Webhook-Modus             | Braucht eine öffentliche Callback-Adresse |
| LINE                                                | Nur über Webhook                          |
| Feishu, AI-Bot von WeCom und Slack im Webhook-Modus | Braucht eine öffentliche Callback-Adresse |

### NapCat anbinden

AstrBot enthält kein NapCat. Haben Sie NapCat selbst auf demselben Rechner installiert, geben Sie in NapCat unter OneBot v11 `127.0.0.1:6199` ein. Das ist der Standardport von AstrBot. Sobald Sie in AstrBot einen Bot vom Typ OneBot v11 hinzugefügt haben, nimmt AstrBot die Verbindung von NapCat sofort an, ohne Neustart.

Dieser Port ist nur auf dem Rechner selbst offen. Andere Computer und die Clients erreichen ihn nicht.

## Freigeben

Für AstrBot erzeugt die [App-Freigabe](/de/share/web_share) einen Link, den der Besucher im Browser öffnet.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**. Suchen Sie die Zeile **AstrBot** und klicken Sie auf **Freigeben**.

   ![Die Seite Dienste, die Schaltfläche Freigeben in der Zeile AstrBot rot markiert](/guide/en/deploy_astrbot_20_services_share.webp)

1. Geben Sie im Dialog unter **Name** einen Namen ein, an dem Sie den Link wiedererkennen. Nur Sie sehen diesen Namen. **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt, und Sie können eine andere Option wählen. Klicken Sie auf **Link erzeugen**.

   ![Der Freigabedialog, das Feld Name rot markiert](/guide/en/deploy_astrbot_21_share_dialog.webp "Einen Namen eingeben")
   ![Der ausgefüllte Freigabedialog, die Schaltfläche Link erzeugen rot markiert](/guide/en/deploy_astrbot_22_share_generate.webp "Auf Link erzeugen klicken")

1. Klicken Sie sofort auf **Kopieren** und senden Sie den Link an den Besucher. Klicken Sie dann auf **Fertig**, um den Dialog zu schließen. Nach dem Schließen zeigt das Panel den Link nicht mehr an.

   ![Der Freigabedialog zeigt den Link und einen QR-Code, die Zeile mit dem Link rot markiert](/guide/en/deploy_astrbot_23_share_link.webp "Auf Kopieren klicken")

Laut dem gelben Hinweis im Dialog nutzen Besucher die App als astrbot, das einzige Konto der Verwaltungsoberfläche von AstrBot. Der Besucher öffnet den Link ohne Anmeldung und landet in der Verwaltungsoberfläche. Bis die Freigabe widerrufen wird oder abläuft, kann der Besucher Ihre Bots, Plugins und Unterhaltungen ändern.

## Hinweise

Alle, die AstrBot öffnen, teilen sich dieselben Bots, Unterhaltungen und Plugins und verbrauchen Ihr AI-Kontingent.

Einige Einstellungen der Verwaltungsoberfläche von AstrBot verwaltet der Hub, und eine Änderung auf der Seite schlägt fehl: Passwort und Benutzername, Zwei-Faktor-Anmeldung, SSL, Port und Lauschadresse. Auch die eigene Update-Schaltfläche von AstrBot funktioniert nicht. Die Version wechseln Sie auf dem Tab, wie der Abschnitt Einstellungen beschreibt.

Nach einer Abmeldung in AstrBot oder 7 Tage nach der Anmeldung zeigt die Seite das Anmeldeformular von AstrBot. Über dieses Formular können Sie sich nicht anmelden. Klicken Sie im Client erneut auf **Öffnen**.

Belegt auf diesem Rechner schon ein anderes Programm `127.0.0.1:6199`, startet AstrBot nicht.

Im Leerlauf belegt AstrBot etwa 300 bis 400 MB Arbeitsspeicher. Sein Image belegt etwa 2,0 GB Speicherplatz, und seine Daten wachsen mit den Plugins. Unter Windows und macOS teilen sich alle Container-Apps den Arbeitsspeicher einer virtuellen Maschine, und diese App braucht davon 1 GiB.

Stoppt das Modul Container, zeigt auch AstrBot **gestoppt**. Startet es wieder, läuft auch AstrBot wieder.

## Einstellungen

AstrBot hat keine Schaltfläche **Konfigurieren**. Sein Tab enthält nur den Status, das Protokoll und die Aktionsschaltflächen. Bots, Plugins und Modelle stellen Sie in der Verwaltungsoberfläche von AstrBot ein.

Das Standardmodell von AstrBot folgt dem Standardmodell des AI-Gateways. Der Hub schreibt außerdem die [Kontextlänge](/de/hub/ai_gateway#kontextlange) dieses Modells in AstrBot, das eine Unterhaltung komprimiert, sobald es diese Länge überschreitet. Die Namen der Modelle, die der Hub hinzufügt, beginnen mit `neutrino_gateway/`.

Stellen Sie das Standardmodell in AstrBot auf ein anderes Modell um, ändert der Hub das Standardmodell nicht mehr. Soll es wieder dem AI-Gateway folgen, wählen Sie als Standardmodell wieder das Modell, das der Hub hinzugefügt hat.

Schalten Sie die Zeile **AstrBot** des Standardkontos aus, löscht der Hub den Anbieter, den er in AstrBot hinzugefügt hat. Ist das Standardmodell eines, das der Hub hinzugefügt hat, leert der Hub auch das Standardmodell. Anbieter, die Sie selbst hinzugefügt haben, und ein Standardmodell, das Sie gewählt haben, bleiben erhalten. Schalten Sie die Zeile wieder ein, fügt der Hub seinen Anbieter erneut hinzu.

Fügen Sie in AstrBot ein Modell für die Quelle AI-Gateway hinzu, meldet die Schaltfläche zum Abrufen der Modellliste einen Fehler. Geben Sie stattdessen den Namen des Modells ein, genau so, wie das AI-Gateway ihn zeigt.

| Einstellung                                  | Ort                          | Wirkung                                                                                           |
| -------------------------------------------- | ---------------------------- | ------------------------------------------------------------------------------------------------- |
| **Update**, **Andere Version installieren…** | Unter dem Status auf dem Tab | Wechselt die Version, wie [Version wechseln](/de/deploy/on_a_machine#version-wechseln) beschreibt |

AstrBot lässt sich nur aktualisieren, nicht zurückstufen. Beim ersten Start einer neuen Version migriert es seine Daten, und eine ältere Version kann migrierte Daten nicht lesen. In der Liste von **Andere Version installieren…** sind Versionen, die älter als die aktuelle sind, ausgegraut und nicht wählbar. Beim Versionswechsel bleiben Bots, Plugins und Einstellungen erhalten.

## Deinstallieren

Klicken Sie auf dem Tab **AstrBot** auf **Deinstallieren**. Der rote Text im Dialog warnt, dass Bots, Unterhaltungen, Plugins und Einstellungen endgültig gelöscht werden. Sichern Sie vorher in der Verwaltungsoberfläche von AstrBot alles, was Sie behalten möchten, und klicken Sie dann auf das rote **Deinstallieren**.

![Der Tab AstrBot, die Schaltfläche Deinstallieren rot markiert](/guide/en/deploy_astrbot_50_uninstall.webp "Auf Deinstallieren klicken")
![Der Dialog zum Deinstallieren, roter Text sagt, dass die Daten gelöscht werden](/guide/en/deploy_astrbot_51_uninstall_dialog.webp "Bestätigen")

Das Deinstallieren entfernt auch das Image von AstrBot, wenn kein anderer Container es nutzt. Das Modul Container bleibt installiert.

Startet AstrBot nicht, lesen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
