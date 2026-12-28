---
description: "Neutrino Hub läuft in Ihrem Netzwerk als Server, Seiten-Gateway oder Router. Wählen Sie den Modus passend zum Netzwerk zu Hause; der Modus Server ändert keine Netzwerkeinstellung."
---

# Netzwerkmodi: Server, Router, Seiten-Gateway

Der Netzwerkmodus ist die Rolle, die der Computer des Hubs im Netzwerk hat: Server, Seiten-Gateway oder Router.

Den Modus haben Sie im Assistenten unter **Wofür ist dieser Rechner gedacht?** gewählt. Behalten Sie in den meisten Fällen den Modus Server. Wechseln Sie den Modus nur in den folgenden Fällen:

- Geräte im LAN sollen über den [Proxy](/de/hub/proxy) laufen.
- Dieser Computer dient bereits als Router.

## Die Modi

| Modus              | Geeignet für                                                                                       | Was er ändert                                                | Folge beim Wechsel in einen anderen Modus                           | Systeme               | Ausgaben                              |
| ------------------ | -------------------------------------------------------------------------------------------------- | ------------------------------------------------------------ | ------------------------------------------------------------------- | --------------------- | ------------------------------------- |
| **Server**         | Gewöhnliche Laptops und Desktop-PCs                                                                | Adressen bleiben, nur Firewall-Regeln für die Ports des Hubs | Keine                                                               | Linux, Windows, macOS | Internationale Ausgabe, China-Ausgabe |
| **Seiten-Gateway** | Ein LAN mit eigenem Router, in dem dieser Computer für einige Geräte den Datenverkehr weiterleitet | Adressen bleiben, Weiterleitungsregeln und DNS kommen hinzu  | Geräte, die ihn als Gateway eintragen, verlieren den Internetzugang | Nur Linux             | Nur internationale Ausgabe            |
| **Router**         | Dieser Computer ist der Router                                                                     | Der Hub übernimmt das Netzwerk                               | Die versorgten Geräte verlieren Adresse, DNS und Gateway            | Nur Linux             | Internationale Ausgabe, China-Ausgabe |

Im Modus Server läuft die Netzwerkverwaltung des Systems weiter. Das Seiten-Gateway schaltet zusätzlich die Weiterleitung des Systems ein. Der Modus Router stoppt die Netzwerkverwaltung des Systems, übernimmt die Adressen und vergibt Adressen und DNS an die Geräte.

macOS und Windows kennen nur den Modus Server. Die Seite **Netzwerk** hat dort deshalb nur die Abschnitte **Modus**, **Freigabebereich** und **Ports**.

Der Assistent bietet außerdem **Ein-Arm-Router** an. Diese Wahl speichert den Modus Router mit nur einem Netzwerkkabel. Der Switch an diesem Kabel muss VLAN-Tags durchreichen.

## Eingestellten Modus ansehen

Klicken Sie in der linken Seitenleiste des Panels auf **Netzwerk**. Der Abschnitt **Modus** hat eine Karte pro Modus. Die Karte mit **aktiv** ist der eingestellte Modus.

![Die Seite Netzwerk, Netzwerk in der linken Seitenleiste rot markiert](/guide/en/hub_network_01_page.webp "Auf Netzwerk klicken")
![Der Abschnitt Modus, die Karte Server rot markiert](/guide/en/hub_network_02_modes.webp "Die Karte mit aktiv ist der eingestellte Modus")

## Modus wechseln

Ein Moduswechsel kann die Netzwerkverbindung trennen. Arbeiten Sie deshalb direkt an diesem Computer.

1. Führen Sie auf diesem Computer `nhub open` aus, um das Panel zu öffnen. So geöffnet umgeht das Panel die Ports, und eine Änderung an ihnen trennt es nicht.

1. Klicken Sie im Abschnitt **Modus** auf die gewünschte Karte. Darunter erscheint eine Leiste zum Anwenden, die links nennt, was beim Anwenden geschieht. Beim Router kommt ein gelber Hinweis hinzu: Der Hub übernimmt die Ports, die Adressen werden neu vergeben, und das Netzwerk kann ausfallen. Lesen Sie den Hinweis, bevor Sie fortfahren; noch gilt der Wechsel nicht, und **Zurücksetzen** macht ihn rückgängig.

   ![Die Leiste zum Anwenden nach der Wahl von Seiten-Gateway, die Schaltfläche Modus anwenden rot markiert](/guide/en/hub_network_03_side_gateway.webp "Seiten-Gateway wählen")
   ![Der gelbe Hinweis nach der Wahl von Router, die Schaltfläche Modus anwenden rot markiert](/guide/en/hub_network_04_router.webp "Router wählen; der gelbe Hinweis nennt die Folgen")

1. Klicken Sie auf **Modus anwenden**. Die Schaltfläche hat keinen Bestätigungsdialog und wirkt sofort.

Nach dem Wechsel zum Seiten-Gateway führen Sie noch diese Schritte aus:

1. Geben Sie unter **Upstream-Gateway** die Adresse des bisherigen Routers im LAN ein und klicken Sie auf **Upstream-Gateway anwenden**.

   ![Der Abschnitt Upstream-Gateway mit eingetragener Adresse, die Schaltfläche Upstream-Gateway anwenden rot markiert](/guide/en/hub_network_10_upstream.webp)

1. Stellen Sie auf jedem Gerät, das über den Hub laufen soll, Gateway und DNS auf die Adresse des Hubs um. Geräte ohne diese Änderung bleiben unberührt.

Nach dem Wechsel zum Router wählen Sie für jeden Port eine Rolle:

1. Kommen Sie aus dem Modus Server, sind alle Ports **Deaktiviert**. Schalten Sie zuerst unter **Freigabebereich** die genutzten Netzwerke ein und klicken Sie auf **Freigabebereich anwenden**.

1. Wählen Sie für jeden Port eine **Rolle** aus **WAN**, **LAN**, **Aufteilen** und **Deaktiviert**.

   - **WAN**: die Leitung ins Internet.
   - **LAN**: das Netzwerk, das dieser Port versorgt.
   - **Aufteilen**: ein Trunk, der in mehrere VLANs aufgeteilt ist.
   - **Deaktiviert**: Das System verwaltet den Port.

   ![Das Feld Rolle einer Port-Karte, jede Rolle rot markiert](/guide/en/hub_network_11_roles.webp)

1. Klicken Sie danach auf die Schaltfläche **Auf … anwenden** mit dem Namen des Ports.

Der Modus Router bringt außerdem **Adressen in diesem Netzwerk vergeben**, **Feste Adressen**, **Bekannte Netzwerke**, **Access Point** und **Routing-Verhalten** mit. Im Modus Router kann sich die Adresse dieses Computers ändern. Führen Sie dann auf diesem Computer `sudo nhub open --print` aus, um die neue Adresse zu sehen.

## Freigabebereich

Der Freigabebereich legt fest, aus welchen Netzwerken Verbindungen zu den eigenen Ports des Hubs möglich sind. Das sind der HTTP- und HTTPS-Port des Panels, der Verbindungsport und DNS. Dienste wie SSH und die Dateifreigabe regelt die Firewall des Systems, auch im Modus Router, und hier gibt es dafür keine Einstellung. Sie werden hier nicht eingestellt, auch nicht im Modus Router.

Jeder Port hat je eine Schaltfläche für IPv4 und IPv6, jedes virtuelle Netzwerk eine eigene. Jeder Klick schaltet zwischen offen und geschlossen um, eine leuchtende Schaltfläche bedeutet offen. Nach einer Änderung nennt ein gelber Hinweis die Geräte, die keine Verbindung mehr bekommen. Er nennt auch, wie viele Geräte gerade über dieses Netzwerk verbunden sind. Lesen Sie den Hinweis und klicken Sie dann auf **Freigabebereich anwenden**.

![Der Hinweis nach dem Schließen eines Netzwerks, die Schaltfläche Freigabebereich anwenden rot markiert](/guide/en/hub_network_05_exposure.webp)

Unter Linux ist eine später eingebaute Netzwerkkarte standardmäßig geschlossen und zeigt **Neu, erst nach Einschalten und Anwenden in Gebrauch**. Unter macOS und Windows ist eine neue Netzwerkkarte standardmäßig offen.

[Direkt](/de/access/direct) nutzt diese Schaltflächen nicht. Es öffnet nur den Verbindungsport, und zwar für alle.

## Ports

Der Abschnitt enthält **HTTP-Port**, **HTTPS-Port** und **Verbindungsport**. Über den Verbindungsport verbinden sich die Geräte mit dem Hub, standardmäßig 8443. Lesen Sie nach einer Änderung zuerst den gelben Hinweis und klicken Sie dann auf **Ports anwenden**.

![Der Hinweis nach der Änderung des Verbindungsports, die Schaltfläche Ports anwenden rot markiert](/guide/en/hub_network_06_ports.webp)

Nach einer Änderung der Ports des Panels melden Sie sich unter der neuen Adresse erneut an. Ändern Sie den Verbindungsport, können sich Geräte, die gerade offline sind, nicht mehr verbinden. Lassen Sie sie mit einem neuen Link erneut beitreten. Wenn Sie Direkt oder einen Tunnel eines Drittanbieters nutzen, ändern Sie auch die Portweiterleitung des Routers oder die Einstellung beim Dienstanbieter.

## Netzwerk zurückgeben

Hat der Hub das Netzwerk übernommen und möchten Sie es dem System zurückgeben, führen Sie den folgenden Befehl aus.

```bash
sudo nhub reset network
```

Der Befehl stoppt die Programme, die der Hub gestartet hat. Er behält jede Adresse und ändert die Konfiguration nicht. Er zeigt zuerst die Abfrage `[y/N]`, und `--yes` überspringt sie.
