---
description: "Neutrino Hub nimmt API-Schlüssel und Abonnements einmal auf. Claude Code, Codex und OpenCode auf jedem Computer nutzen sie, und Nutzung und Kosten sehen Sie an einer Stelle."
---

# AI-Gateway

Das AI-Gateway ist ein gemeinsamer Endpunkt für alle AI-Tools. Sie fügen API-Schlüssel und AI-Abonnements einmal im Hub hinzu, und die AI-Tools auf jedem Computer können sie nutzen. Nutzung und Kosten sehen Sie an einer Stelle.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.1.0" />

Das AI-Gateway wird mit dem Hub installiert und läuft bereits. Nachdem Sie einen Schlüssel oder ein Abonnement hinzugefügt und die Tools verbunden haben, speichern diese keine eigenen Schlüssel. Das AI-Gateway ersetzt nur die Quelle der Modelle und installiert keine Tools, daher installieren Sie Tools wie Claude Code selbst. Auch Hermes WebUI, Ayakaleaf, AstrBot und SiYuan haben im Kontoformular je einen Schalter, siehe [Dem Hub beigetretene Rechner](#dem-hub-beigetretene-rechner).

## API-Schlüssel hinzufügen

Speichern Sie den Schlüssel auf der Seite **Zugangsdaten**. Legen Sie dann auf der Seite **AI** einen Anbieter an, der diesen Schlüssel nutzt:

1. Klicken Sie in der linken Seitenleiste des Panels auf **Zugangsdaten** und im Bereich **Token** auf **Token hinzufügen**. Geben Sie unter **Name** einen Namen ein und fügen Sie unter **Wert** den Schlüssel Ihres Anbieters ein. Klicken Sie dann auf **Token speichern**. Nach dem Speichern wird der Schlüssel nicht mehr angezeigt.

   ![Die Seite Zugangsdaten, die Schaltfläche Token hinzufügen rot markiert](/guide/en/hub_ai_gateway_01_credentials.webp "Auf Token hinzufügen klicken")
   ![Das Formular für ein neues Token, die Schaltfläche Token speichern rot markiert](/guide/en/hub_ai_gateway_02_token_form.webp "Ausfüllen, dann auf Token speichern klicken")

1. Klicken Sie in der linken Seitenleiste auf **AI** und im Bereich **Anbieter** auf **Anbieter hinzufügen**.

   ![Die Seite AI, die Schaltfläche Anbieter hinzufügen rot markiert](/guide/en/hub_ai_gateway_03_page.webp)

1. Ganz oben im Formular steht **Dienstanbieter**. Wählen Sie Ihren Dienstanbieter aus der Liste, zum Beispiel **DeepSeek**. Das Formular füllt **Name**, **Basis-URL** und **Modellaliase** automatisch aus.

   ![Die aufgeklappte Liste Dienstanbieter, die Zeile DeepSeek rot markiert](/guide/en/hub_ai_gateway_20_provider_vendor.webp "Dienstanbieter wählen")

1. Wählen Sie unter **API-Token** das eben gespeicherte Token und klicken Sie auf **Anbieter speichern**.

   ![Die aufgeklappte Auswahl API-Token, das gespeicherte Token rot markiert](/guide/en/hub_ai_gateway_04_provider_token.webp "Das gespeicherte Token wählen")
   ![Das ausgefüllte Formular des Anbieters, die Schaltfläche Anbieter speichern rot markiert](/guide/en/hub_ai_gateway_05_provider_form.webp "Auf Anbieter speichern klicken")

1. Die Liste erhält eine neue Zeile. Ein gelber Hinweis darunter nennt die Folge: Das Gateway startet neu, und laufende Anfragen scheitern. Klicken Sie auf **Anbieter anwenden**, erst dann gilt die Änderung.

   Laden Sie die Seite nach einigen Sekunden neu. **Aktivität** oben auf der Seite zeigt **läuft** und **antwortet**. Der Schlüssel ist hinzugefügt, wenn die Zeile darunter, etwa **11 Modelle in Betrieb**, auch **deepseek 2** enthält. Die Gesamtzahl zählt auch Ihre übrigen Modelle mit.

   ![Die Liste der Anbieter und der gelbe Hinweis, die Schaltfläche Anbieter anwenden rot markiert](/guide/en/hub_ai_gateway_06_provider_list.webp "Auf Anbieter anwenden klicken")
   ![Die Zeile In Betrieb im Bereich Aktivität, deepseek 2 rot markiert](/guide/en/hub_ai_gateway_09_page_serving.webp "deepseek 2 nach der Zahl der Modelle")

Die Liste **Dienstanbieter** enthält DeepSeek, Kimi, Zhipu GLM, Qwen, Doubao, MiniMax, OpenRouter, SiliconFlow, Mistral und xAI. Manche Dienstanbieter haben eine Adresse für Festlandchina und eine internationale oder zusätzlich einen Coding Plan. Dann zeigt das Formular zusätzlich **Tarif und Region**. Wählen Sie den Tarif, den Sie bezahlen, und Adresse und Modellnamen ändern sich entsprechend.

![Die aufgeklappte Liste Tarif und Region, die Zeile API (Festlandchina) rot markiert](/guide/en/hub_ai_gateway_21_provider_endpoint.webp)

Die Modellnamen der Dienstanbieter werden mit jeder Version des Hubs aktualisiert. Bringt ein Dienstanbieter ein neues Modell heraus, geben Sie es selbst als Zeile unter **Modellaliase** ein. Für einen Dienstanbieter, der nicht in der Liste steht, wählen Sie **Benutzerdefiniert** und füllen diese Felder selbst aus:

- **Typ**: die Schnittstelle des Anbieters, also **Anthropic**, **OpenAI**, **Gemini** oder **OpenAI-kompatibel**.
- **Basis-URL**: die Adresse des Anbieters. Für die offizielle Adresse bleibt das Feld leer.
- **Modellaliase**: ein Modellname pro Zeile, mindestens einer. Ist das Feld leer, stellt das Gateway kein Modell bereit.

## Abonnement hinzufügen

Haben Sie ein AI-Abonnement, melden Sie sich einmal mit dem Konto an und nutzen es ohne Schlüssel.

1. Klicken Sie auf der Seite **AI** im Bereich **Konten** auf **Anmelden** und wählen Sie im Dialog einen Anbieter.

   ![Die Seite AI, die Schaltfläche Anmelden im Bereich Konten rot markiert](/guide/en/hub_ai_gateway_18_accounts.webp "Auf Anmelden klicken")
   ![Der Dialog zur Anmeldung beim Abonnement mit den wählbaren Anbietern](/guide/en/hub_ai_gateway_08_sign_in.webp "Anbieter wählen")

1. Der Dialog zeigt eine Adresse. Klicken Sie auf **Kopieren**, öffnen Sie die Adresse im Browser, melden Sie sich an und stimmen Sie zu. Zeigt der Dialog einen Code, geben Sie ihn unter dieser Adresse ein.

1. Nach der Anmeldung kann der Browser melden, dass sich die Seite nicht öffnen lässt. Das ist zu erwarten. Kopieren Sie den Inhalt der Adressleiste, fügen Sie ihn unter **Adressleiste oder Code** ein und klicken Sie auf **Anmeldung abschließen**. Erscheint im Bereich **Konten** eine neue Zeile, ist das Abonnement hinzugefügt.

   ![Der Dialog Mit Claude anmelden mit Adresse und Eingabefeld](/guide/en/hub_ai_gateway_17_sign_in_step.webp)

## Kontingent der Konten

Im Bereich **Konten** belegt jedes Konto in einem breiten Fenster eine Zeile, in einem schmalen Fenster eine Karte. Jedes Kontingentfenster ist ein Ring mit dem verbrauchten Prozentsatz in der Mitte, darunter stehen das Fenster und der Zeitpunkt der Zurücksetzung.

Ein Konto zeigt so viele Ringe, wie der Dienstanbieter Fenster dafür nennt. Üblich sind **5 h** und **7 Tage**, Kimi hat zusätzlich **Monat**. Ein Konto von Claude kann außerdem ein wöchentliches Kontingent für ein einzelnes Modell haben, etwa **Fable 7 Tage**. Ein Tarif ohne 5-Stunden-Grenze hat keinen Ring **5 h**.

Gab es im Fenster noch keine Anfrage oder ist die Zeit der Zurücksetzung vorbei, zeigt der Ring 0. Darunter steht **nicht begonnen**. Ab 80 % wird der Ring gelb, bei vollem Verbrauch rot. Ein Konto von ChatGPT zeigt zusätzlich Tarif und Ablaufdatum.

![Drei Konten im Bereich Konten mit ihren Kontingentringen, die Schaltfläche Aktualisieren des ersten Kontos rot markiert](/guide/en/hub_ai_gateway_23_account_quota.webp)

Die Ringe eines Kontos von Claude oder ChatGPT folgen den Anfragen dieses Kontos. **aktualisiert** rechts daneben zeigt, wie alt die Zahlen sind. Mit **Aktualisieren** liest der Hub das Kontingent sofort beim Dienstanbieter. Konten von Kimi und Antigravity zeigen erst nach dem ersten **Aktualisieren** Ringe, Konten von xAI haben weder **Aktualisieren** noch Ringe.

Ist das Kontingent eines Kontos aufgebraucht, zeigt der Status **eingeschränkt bis** und eine Uhrzeit. In dieser Zeit nutzt das Gateway andere Konten und Anbieter, siehe [Reihenfolge der Bedienung](#reihenfolge-der-quellen).

Möchten Sie ein Konto vorübergehend nicht nutzen, klicken Sie auf **Pausieren**. Das Gateway nutzt es sofort nicht mehr, und der Status zeigt **pausiert**. Mit **Fortsetzen** nutzen Sie es weiter, ohne sich neu anzumelden. Nach **Löschen** müssen Sie sich neu anmelden, um das Konto wieder zu nutzen.

![Ein pausiertes Konto, die Schaltfläche Fortsetzen rot markiert](/guide/en/hub_ai_gateway_24_account_paused.webp)

## Reihenfolge der Quellen

Fragt ein Tool ein Modell an, nutzt das Gateway zuerst abwechselnd die Konten und das Ollama der Rechner mit diesem Modell. Sind alle eingeschränkt oder fehlt ihnen das Modell, nutzt es die API-Schlüssel unter **Anbieter** von oben nach unten. Ein Anbieter kann mit zu vielen Anfragen, einer Zeitüberschreitung, einer Ablehnung oder einem Serverfehler antworten. Das Gateway gibt dieselbe Anfrage dann an den nächsten weiter, bis zu dreimal mehr.

![Die Liste der Anbieter mit dem Hinweis, dass Konten zuerst genutzt werden, der Ziehpunkt am Zeilenanfang rot markiert](/guide/en/hub_ai_gateway_22_providers_order.webp)

Ziehen Sie eine Zeile am Anfang, um die Reihenfolge der Anbieter zu ändern. Schalten Sie einen Anbieter mit dem Schalter seiner Zeile vorübergehend aus. Klicken Sie nach jeder Änderung auf **Anbieter anwenden**.

Nach einem Fehler sperrt das Gateway das Konto oder den Anbieter eine Weile:

| Antwort des Dienstanbieters                                  | Dauer der Sperre                                                                                                                                               |
| ------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Zu viele Anfragen (429)                                      | Die in der Antwort genannte Wartezeit, mindestens 10 Sekunden; ohne Angabe 1 Sekunde, bei jedem weiteren Fehler in Folge doppelt so lang, höchstens 30 Minuten |
| Kontingent eines Kontos von Claude oder ChatGPT aufgebraucht | Bis dieses Kontingentfenster zurückgesetzt wird                                                                                                                |
| Serverfehler (5xx), Zeitüberschreitung                       | 1 Minute                                                                                                                                                       |
| Ungültiger Schlüssel, kein Guthaben, Zugriff verweigert      | 30 Minuten                                                                                                                                                     |
| Modell nicht vorhanden (404)                                 | 12 Stunden                                                                                                                                                     |

## Ollama auf den Rechnern

Läuft auf einem Rechner, der online ist, [Ollama](/de/deploy/ollama) mit mindestens einem Modell, fügt der Hub es dem AI-Gateway hinzu. Einen Schlüssel brauchen Sie nicht. Die Liste der Anbieter auf der Seite **AI** erhält dann eine Zeile **aus Ollama auf my-computer**, die Sie nur ansehen können. **Verwalten** in dieser Zeile öffnet die Modellliste von Ollama auf diesem Rechner.

![Die Liste der Anbieter auf der Seite AI, die Zeile aus Ollama auf my-computer rot markiert](/guide/en/hub_ai_gateway_30_ollama_row.webp)

Im Gateway tragen diese Modelle denselben Namen wie in Ollama, ohne vorangestellten Rechnernamen. Haben zwei Rechner ein Modell gleichen Namens, nutzt das Gateway beide abwechselnd. Embedding-Modelle, die nur Vektoren erzeugen und nicht chatten können, kommen nicht ins Gateway. Die Zeile verschwindet, solange der Rechner offline ist, Ollama gestoppt oder deinstalliert ist oder kein Modell hat. Das Gateway stellt diese Modelle dann nicht mehr bereit.

## Tools mit dem AI-Gateway verbinden

Die Einrichtung hängt davon ab, welche Programme auf dem Computer installiert sind.

### Computer nur mit Client

Auf einem Computer, auf dem nur der Client installiert ist, schalten Sie im Fenster des Clients einen Schalter ein:

1. Öffnen Sie den Client, gehen Sie zur Seite **AI** und schalten Sie **Die AI-Tools verwenden dieses Gateway** ein. Der Schalter wird grün, und die Zeile zeigt **Die Tools zeigen auf den Hub**. Ab jetzt laufen die unter **Konfigurieren** eingeschalteten Tools über das Gateway. Anfangs sind das Claude Code, Codex, Gemini CLI und OpenCode.

   Der Client muss weiterlaufen, damit die Tools das Gateway erreichen. Schalten Sie den Schalter aus, kehren die Tools zu ihren eigenen Einstellungen zurück.

   ![Die Seite AI des Clients, Die AI-Tools verwenden dieses Gateway rot markiert](/guide/en/access_desktop_05_ai.webp "Die AI-Tools verwenden dieses Gateway einschalten")
   ![Der Schalter ist eingeschaltet, die Schaltfläche Konfigurieren rot markiert](/guide/en/access_desktop_06_ai_on.webp "Der Schalter wird grün")

1. Optional: Möchten Sie andere Tools nutzen oder Modelle festlegen, klicken Sie auf **Konfigurieren**. Der Dialog hat eine Zeile pro Tool. Schalten Sie die Zeile eines Tools ein, damit es das Gateway nutzt. Wählen Sie sein Modell und klicken Sie auf **Speichern**.

   ![Der Dialog zur Konfiguration der AI-Tools](/guide/en/access_desktop_07_ai_config.webp)

Auf dem Smartphone gibt es keine Seite **AI**.

### Dem Hub beigetretene Rechner

Auf einem Rechner, der dem Hub beigetreten ist, stellen Sie jedes Konto auf der Rechnerseite im Panel ein. Jedes Tool hat dort einen Schalter:

1. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Namen des Rechners. Klicken Sie unter **Verfügbare Konten** in der Zeile des Kontos auf **Bearbeiten**.

   ![Die Rechnerseite, die Schaltfläche Bearbeiten in der Zeile des Kontos rot markiert](/guide/en/hub_ai_gateway_19_account_edit.webp)

1. Schalten Sie im Formular unter **AI-Tools nutzen das Gateway des Hubs** die Zeile jedes Tools ein, das das Gateway nutzen soll. Wählen Sie bei Bedarf im Auswahlfeld der Zeile ein Modell. Bleibt das Auswahlfeld auf **Gateway-Vorgabe**, nutzt das Tool das [Standardmodell](#standardmodell).

   ![Das Kontoformular, der Schalter AI-Tools nutzen das Gateway des Hubs rot markiert](/guide/en/hub_ai_gateway_13_account_switch.webp "Den Schalter einschalten")
   ![Das aufgeklappte Auswahlfeld der Modelle, ein Modell rot markiert](/guide/en/hub_ai_gateway_14_account_model.webp "Modell wählen")

1. Klicken Sie auf **Speichern**. Zeigt die Zeile des Kontos **Nutzt das AI-Gateway des Hubs**, gilt die Einstellung.

**AI-Tools nutzen das Gateway des Hubs** hat zwei Tabs. **Coding-Agent** listet Coding-Tools wie Claude Code, Codex, Gemini CLI und OpenCode. **Andere Apps** listet das SiYuan dieses Kontos, beim Standardkonto außerdem die installierten Apps Hermes WebUI, Ayakaleaf und AstrBot. **Alle ein** und **Alle aus** schalten alle Zeilen des geöffneten Tabs auf einmal.

Claude Code und Codex in CloudCLI und Codeg folgen den Zeilen Claude Code und Codex im Formular. Tools, die in einem Terminal von VS Code, VSCodium oder code-server starten, folgen ebenfalls ihrer eigenen Zeile. Auch Claude Code und Codex in OpenIDEA folgen den Zeilen Claude Code und Codex.

Hermes WebUI, Ayakaleaf und AstrBot gibt es nur einmal pro Rechner, und jede dieser Apps folgt ihrer eigenen Zeile unter **Andere Apps** des Standardkontos. Solange das Gateway kein verfügbares Modell hat, lässt sich ein ausgeschalteter Schalter nicht einschalten. Die Tools kehren zu ihren eigenen Einstellungen zurück, wenn Sie die Zeile ausschalten oder das Konto entfernen. Dasselbe gilt, wenn der Rechner den Hub verlässt.

Ist ein Computer mit Client auch dem Hub beigetreten, erscheint der Schalter im Client grau. Stellen Sie die Tools dann im Kontoformular im Panel ein.

## Standardmodell

Das Standardmodell gilt, wenn kein Modell gewählt ist. AI-Tools, Ayakaleaf, Hermes WebUI, AstrBot und SiYuan nutzen es. Wählen Sie auf der Seite **AI** im Bereich **Zugriff** unter **Standardmodell** ein Modell und klicken Sie auf **Zugriffseinstellungen anwenden**. Ohne Auswahl gilt das Modell, das unter den Modellen des Gateways nach Namen an erster Stelle steht.

## Modelle

Der Bereich **Modelle** der Seite **AI** listet jedes Modell des Gateways, zuerst die Cloud-Modelle, dann die Modelle von Ollama. Jedes Modell zeigt **Quelle**, **Kontext** sowie **Anfragen**, **Tokens**, **Tatsächliche Kosten** und **Gleichwertige Kosten** für den unter **Aktivität** gewählten Zeitraum. Die **Quelle** nennt die Konten und Anbieter, die dieses Modell bereitstellen. Wie die beiden Kosten berechnet werden, steht unter [Nutzung und Kosten ansehen](#nutzung-und-kosten-ansehen).

In einem breiten Fenster belegt jedes Modell eine Zeile, in einem schmalen eine Karte. Jedes Modell hat die Schaltflächen **Konfigurieren** und **Details**, Modelle von Ollama nur **Details**.

![Der Bereich Modelle der Seite AI, die Schaltfläche Konfigurieren des ersten Modells rot markiert](/guide/en/hub_ai_gateway_40_models.webp)

### Kontextlänge

Die Kontextlänge ist die größte Zahl an Tokens, die ein Modell in einer Anfrage verarbeiten kann: Eingabe, Unterhaltung und Antwort zusammen. Der Hub ermittelt für jedes Modell des Gateways eine Länge. Er schreibt sie in OpenCode, Codex, Claude Code, Hermes WebUI, SiYuan und AstrBot. Diese Tools verdichten eine Unterhaltung, bevor sie diese Länge überschreitet. Beginnt der Name des Modells, das Claude Code nutzt, mit `claude-`, schreibt der Hub keine Länge, und Ayakaleaf nutzt keine Länge.

Die Länge eines Cloud-Modells stammt standardmäßig aus der Modelltabelle, die der Hub mitbringt. Fehlt das Modell dort, stammt sie aus dem Modellkatalog des Gateways. Fehlt es auch dort, beträgt sie 200 000. Je nach Tarif kann die Länge verschieden sein. Die Tabelle nennt die Länge des kleinsten Tarifs.

Die Länge eines Modells von Ollama ist der kleinere Wert aus **Einstellung** und **Modellmaximum**. Haben mehrere Rechner dasselbe Modell, gilt der kleinste Wert, auch von Rechnern, die offline sind. Sie ändern sie im Tab Ollama dieses Rechners, siehe [Ollama](/de/deploy/ollama#einstellungen).

Hermes WebUI kann keine Modelle mit einer Kontextlänge unter 64 000 nutzen. Wählen Sie ein solches Modell, meldet Hermes, dass die Nachricht nicht gesendet wurde.

### Preise

Ein Preis gibt an, was eine Million Tokens kostet, getrennt nach Eingabe und Ausgabe. Der Hub bezieht seine Preise von models.dev, liest sie täglich und speichert sie lokal. Auch das Installationspaket enthält eine Kopie, deshalb gibt es Preise auch ohne Netzwerk.

Der Hub ordnet einen Preis über die Basis-URL des Anbieters dem Dienstanbieter zu. Ein Anbieter **Benutzerdefiniert** hat deshalb keinen Preis und zeigt **kein Preis**. Unter **Konfigurieren** können Sie selbst einen eingeben. Modelle von Ollama kosten nichts und haben keinen Preis.

models.dev führt alle Preise in US-Dollar und rechnet die Renminbi-Preise von Dienstanbietern aus Festlandchina zu seinem eigenen Kurs um. Zahlen Sie in Renminbi, wählen Sie unter **Konfigurieren** bei **Währung** den Wert **CNY**. Geben Sie dann den Preis von der Seite des Dienstanbieters ein.

### Ein Modell ändern

1. Klicken Sie in der Zeile des Modells auf **Konfigurieren**.
1. Ändern Sie im Dialog **Kontextlänge (Tokens)** auf einen Wert von 4096 bis 10 000 000. Darunter stehen **Eingabepreis**, **Ausgabepreis** und **Währung**, die Preise jeweils pro Million Tokens. Nach einer Änderung erscheint neben der Länge und unter den Preisen **Auf … zurücksetzen** mit den Standardwerten. Ein Klick darauf trägt die Standardwerte wieder ein.
1. Klicken Sie auf **Speichern**. Der neue Preis gilt ab der nächsten Anfrage, bereits berechnete Kosten bleiben. Die AI-Tools der Rechner nutzen die neue Länge beim nächsten Start, laufende Tools behalten die alte Länge.

   ![Der Dialog Konfigurieren mit Kontextlänge und beiden Preisen, die Schaltfläche Speichern rot markiert](/guide/en/hub_ai_gateway_41_model_configure.webp)

### Details eines Modells

Klicken Sie bei einem Modell auf **Details**. Oben im Dialog stehen groß **Anfragen**, **Tokens**, **Tatsächliche Kosten** und **Gleichwertige Kosten** des Modells für den Zeitraum, der unter **Aktivität** gewählt ist. Darunter hat jede Quelle einen eigenen Rahmen mit ihren vier Werten. Cloud-Quellen zeigen außerdem Eingabe- und Ausgabepreis.

In den Details eines Modells von Ollama hat jeder Rechner einen Rahmen mit **Einstellung** und **Modellmaximum**. Der Wert, der der Länge des Modells entspricht, ist hervorgehoben. Ein Klick auf den Rechnernamen öffnet den Tab Ollama dieses Rechners.

![Der Dialog Details eines Modells, oben die Gesamtnutzung, darunter jede Quelle](/guide/en/hub_ai_gateway_43_model_details.webp)

## Schlüssel für andere Tools erzeugen

Manche Tools verlangen, dass Sie Adresse und Schlüssel von Hand eingeben, und für sie erzeugen Sie einen eigenen Schlüssel. Er ist für Tools auf dem Computer des Hubs gedacht oder für Tools, die diesen Computer über eine SSH-Portweiterleitung erreichen. Das Gateway ist für das LAN nicht geöffnet, daher lautet die Adresse `http://127.0.0.1:<port>`. Setzen Sie für `<port>` die Zahl aus dem Abschnitt **Gateway-Port** ein.

1. Klicken Sie auf der Seite **AI** im Bereich **Zugriff** auf **Schlüssel erzeugen**. **Endpunkt** ist die Adresse, die Sie im Tool eingeben.

   ![Der Bereich Zugriff, die Schaltfläche Schlüssel erzeugen rot markiert](/guide/en/hub_ai_gateway_10_access.webp)

1. Geben Sie einen Namen ein und klicken Sie auf **Erzeugen**. Klicken Sie dann auf **Schlüssel kopieren** und geben Sie den Schlüssel zusammen mit dem **Endpunkt** im Tool ein. Der vollständige Schlüssel ist nur sichtbar, bis sich diese Ansicht schließt.

   ![Der Name ist eingetragen, die Schaltfläche Erzeugen rot markiert](/guide/en/hub_ai_gateway_11_key_name.webp "Namen eingeben, auf Erzeugen klicken")
   ![Der neu erzeugte Schlüssel](/guide/en/hub_ai_gateway_12_key_once.webp "Auf Schlüssel kopieren klicken")

Brauchen Sie den Schlüssel nicht mehr, klicken Sie in seiner Zeile auf das Papierkorbsymbol und im Dialog auf **Widerrufen**. Tools mit diesem Schlüssel erreichen das Gateway sofort nicht mehr.

![Die Zeile des Schlüssels, das Symbol zum Widerrufen rot markiert](/guide/en/hub_ai_gateway_15_key_row.webp "Auf das Papierkorbsymbol klicken")
![Der Bestätigungsdialog zum Widerrufen](/guide/en/hub_ai_gateway_16_revoke.webp "Auf Widerrufen klicken")

Soll ein Client das Gateway nicht nutzen, schalten Sie auf der Seite **Clients** seine Berechtigung **AI-Gateway** aus. Die Schritte stehen unter [Clients](/de/hub/clients).

## Nutzung und Kosten ansehen

Der Bereich **Aktivität** oben auf der Seite **AI** zeigt **Anfragen heute**, **Tokens heute**, **tatsächliche Kosten heute** und **gleichwertige Kosten heute**. Mit **Journal** lesen Sie das Protokoll des Gateways.

![Der Bereich Aktivität mit den beiden Kosten von heute und der Nutzungstabelle darunter](/guide/en/hub_ai_gateway_07_activity.webp)

Die Nutzungstabelle darunter wechselt den Zeitraum mit **Tag**, **Woche**, **Monat** und **Jahr** und die Ansicht mit **Anbieter**, **Schlüssel** und **Modelle**. Die letzten beiden Spalten jeder Ansicht sind **Tatsächliche Kosten** und **Gleichwertige Kosten**.

![Die Nutzungstabelle in der Ansicht Modelle, die Spalten Tatsächliche Kosten und Gleichwertige Kosten rot markiert](/guide/en/hub_ai_gateway_45_usage_models.webp)

Die Kosten jeder Anfrage sind ihre Tokens zum Preis des jeweiligen Zeitpunkts, Lese- und Schreibzugriffe auf den Cache zu ihren eigenen Preisen. **Tatsächliche Kosten** ist das Geld, das Ihre API-Schlüssel ausgegeben haben. **Gleichwertige Kosten** ist der Betrag, den alle Anfragen zu API-Preisen gekostet hätten. Die Kosten erscheinen so:

- Abonnementkonten und Coding Plans sind bereits bezahlt. Ihre Anfragen zählen nur zu den gleichwertigen Kosten, ihre tatsächlichen Kosten sind 0, zum Beispiel **$0**.
- Renminbi und US-Dollar erscheinen getrennt und werden nicht umgerechnet, zum Beispiel **$3.10 + ¥12.40**.
- Anfragen ohne gefundenen Preis zeigen **kein Preis**, nicht 0.
- Ollama auf den Rechnern kostet nichts und hat keine Kosten.

**AI-Nutzung** auf der Seite [Übersicht](/de/hub/dashboard) zeigt ebenfalls Anfragen und Tokens und kann einen einzelnen Schlüssel getrennt zeigen.
