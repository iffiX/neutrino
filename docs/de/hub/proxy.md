---
description: "Neutrino Hub leitet ausgewählte Geräte und Websites nach Regeln über Ihren Exit-Knoten, der übrige Datenverkehr nutzt die Leitung zu Hause. Sie stellen das im Panel pro Gerät und Ziel ein."
---

# Proxy

Der Proxy leitet den Datenverkehr ausgewählter Geräte und Ziele nach Regeln an einen Exit-Knoten weiter. Der übrige Datenverkehr läuft über die eigene Leitung dieses Computers.

<Facts systems="Linux,Windows,macOS" editions="国际版" since="0.1.0" />

Die China-Ausgabe hat diese Funktion nicht. Für den externen Zugriff brauchen Sie keinen Proxy, siehe [Externer Zugriff: eine Methode wählen](/de/access/ways_in). Den Exit-Knoten stellen Sie selbst bereit, denn der Hub enthält keinen.

## Exit-Knoten hinzufügen

1. Klicken Sie in der linken Seitenleiste des Panels auf **Proxy** und dann auf **Knoten hinzufügen**.

   ![Die Seite Proxy, Proxy in der linken Seitenleiste rot markiert](/guide/en/hub_proxy_01_page.webp "Auf Proxy klicken")
   ![Die Schaltfläche zum Hinzufügen eines Exit-Knotens rot markiert](/guide/en/hub_proxy_02_add_button.webp "Auf die Schaltfläche zum Hinzufügen klicken")

1. Fügen Sie unter **Freigabelink** den Link Ihres Dienstanbieters unverändert ein. Der Link beginnt mit `ss://` oder `vless://`. Klicken Sie dann auf **Hinzufügen**.

   ![Der Freigabelink ist eingefügt, die Schaltfläche Hinzufügen rot markiert](/guide/en/hub_proxy_03_add_form.webp)

1. Darunter erscheint eine neue Karte. Sie gilt erst, wenn Sie auf **Knoten anwenden** klicken. Der gelbe Hinweis nennt die Folge: Dieser Schritt startet den Proxy neu und trennt alle Verbindungen über den Proxy.

   Danach misst der Hub jeden Exit-Knoten automatisch. Die Karte zeigt zwei Zeiten, **Verbindung** und **Anfrage**, dazu eine Bewertung und die Antwortrate. Der Exit-Knoten mit der höchsten Bewertung ist mit **aktueller Exit-Knoten** markiert, und der Datenverkehr läuft über ihn. Für einen sofortigen Test klicken Sie auf der Karte auf **Testen** oder oben auf **Alle testen**.

   ![Die neue Karte und der gelbe Hinweis, die Schaltfläche zum Anwenden rot markiert](/guide/en/hub_proxy_04_card.webp "Diese Karte laden")
   ![Eine Karte mit der Markierung aktueller Exit-Knoten](/guide/en/hub_proxy_09_card_selected.webp "Der Exit-Knoten mit der höchsten Bewertung ist mit aktueller Exit-Knoten markiert")

**Prüf-URL (probe URL)**, **Referenz-URL (reference URL)** und **Prüfintervall (s)** müssen Sie meist nicht ändern.

## Datenverkehr für den Proxy wählen

Die Schalter im Abschnitt **Route** legen fest, welcher Datenverkehr über einen Exit-Knoten läuft. Der Hub öffnet keinen Proxy-Port. Geräte und Programme tragen deshalb keine Proxy-Adresse ein, und ein einzelnes Programm lässt sich nicht allein über einen Exit-Knoten leiten.

![Der Abschnitt Route der Seite Proxy mit mehreren Schaltern oben](/guide/en/hub_proxy_05_route_switches.webp)

| Schalter                                                        | Bereich                                                                                                                                |
| --------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| **LAN-Datenverkehr über den Proxy leiten**                      | Geräte in den Netzwerken, die der Hub versorgt. Im Modus Server gibt es diesen Schalter nicht                                          |
| **Eigenen Datenverkehr von Neutrino Hub über den Proxy leiten** | Der Computer des Hubs. Auch seine Updates und Softwareinstallationen laufen dann über den Exit-Knoten und brechen ab, wenn er ausfällt |

Datenverkehr im virtuellen Netzwerk läuft nicht über einen Exit-Knoten. Die Clients erreichen den Hub und die Subnetzrouten über das virtuelle Netzwerk. Klicken Sie nach einer Änderung ganz unten im Abschnitt auf **Route anwenden**.

## Direkte Ziele festlegen

Ist **GeoIP-Aufteilung** eingeschaltet, verbinden sich Ziele aus den direkten Listen direkt, alle anderen laufen über den Exit-Knoten. **Geodaten aktualisieren** aktualisiert die beiden Datendateien, die der Abgleich nutzt.

![Der Bereich GeoIP-Aufteilung der Seite Proxy, die Schaltfläche Geodaten aktualisieren rot markiert](/guide/en/hub_proxy_06_geoip.webp)

Die folgenden Listen können Sie bearbeiten, eine Regel pro Zeile. Geben Sie die Regel in das Eingabefeld ein und klicken Sie daneben auf **Hinzufügen**.

- **Direkte Domains** nimmt Regeln wie `geosite:cn`, `domain:example.com` und `keyword:baidu` auf.
- **Direkte IPs** nimmt Regeln wie `geoip:cn`, `geoip:private` und `10.0.0.0/8` auf.
- **Entfernte Resolver (Namen über Proxy)** braucht mindestens eine Zeile.
- **Direkte Resolver (umgangene Namen)** nutzt im leeren Zustand die Resolver der Seite **Netzwerk**.

Klicken Sie auf **Route anwenden**, um die Listen zu speichern.

![Eine Regel ist eingetragen, die Schaltfläche Hinzufügen rot markiert](/guide/en/hub_proxy_10_lists.webp "Nach dem Eintragen auf Hinzufügen klicken")
![Das Ende des Abschnitts Route, die Schaltfläche Route anwenden rot markiert](/guide/en/hub_proxy_07_route_apply.webp "Nach der Änderung auf Route anwenden klicken")

## Ausfall aller Exit-Knoten

Standardmäßig scheitert der gesamte Datenverkehr über den Proxy, wenn kein Exit-Knoten erreichbar ist. Auch die Namensauflösung im LAN scheitert dann. Die Statusleiste des Panels wird gelb und zeigt **Exit-Knoten nicht erreichbar, getrennt**.

Soll dieser Datenverkehr stattdessen über die eigene Leitung dieses Computers laufen, schalten Sie unter **Route** den Schalter **Datenverkehr direkt hinauslassen, wenn kein Exit-Knoten antwortet** ein. Klicken Sie dann auf **Route anwenden**. Der Datenverkehr erreicht seine Ziele dann mit der eigenen Adresse dieses Computers, und die Statusleiste zeigt **Exit-Knoten nicht erreichbar, direkt**.

Fließt Datenverkehr, bemerkt der Hub den Ausfall unter Linux und macOS nach etwa 5 Sekunden. Unter Windows dauert es etwa 30 Sekunden. Ohne Datenverkehr dauert es höchstens eine reguläre Prüfrunde, also 60 Sekunden.

![Der Abschnitt Route der Seite Proxy, der Schalter für den direkten Ausweg rot markiert](/guide/en/hub_proxy_11_fallback.webp)

## Proxy prüfen

Führen Sie den folgenden Befehl auf einem Gerät aus, dessen Datenverkehr über den Proxy läuft. Erscheint die Adresse des Exit-Knotens, funktioniert der Proxy.

```bash
curl ifconfig.me
```
