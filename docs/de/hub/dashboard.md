---
description: "Neutrino Hub zeigt auf der Seite Übersicht den Datenverkehr, den Zustand jedes Rechners und die AI-Nutzung auf einer Seite."
---

# Übersicht

Die **Übersicht** ist die erste Seite nach der Anmeldung im Panel. Sie zeigt Datenverkehr, Rechner und AI-Nutzung.

Über **Übersicht** in der linken Seitenleiste kehren Sie jederzeit hierher zurück. Die Seite zeigt nur Daten und hat keine Einstellungen. Die Zahlen aktualisieren sich automatisch: Zeigt der Punkt oben rechts **empfängt**, laufen die Aktualisierungen. Zeigt er **wird verbunden** oder **Live-Statistik getrennt**, bleiben die Zahlen vorerst stehen.

![Die Seite Übersicht, Übersicht in der linken Seitenleiste rot markiert](/guide/en/hub_dashboard_01_page.webp)

## Statistikkacheln

Ganz oben auf der Seite steht eine Reihe von Statistikkacheln, jede mit einem Messwert. Kann eine Kachel ihre Daten nicht lesen, zeigt nur diese Kachel einen Fehler. Die anderen Kacheln erscheinen normal.

![Die Seite Übersicht mit einer Reihe von Statistikkacheln oben](/guide/en/hub_dashboard_02_tiles.webp)

| Kachel                       | Inhalt                                                                                                        |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------- |
| **Download**, **Upload**     | Die Live-Geschwindigkeit dieses Computers, darunter die Gesamtmenge von heute                                 |
| **Exit-Knoten des Proxys**   | Die Zahl der Exit-Knoten mit Datenverkehr in letzter Zeit, darunter die Zahl der geprüften                    |
| **AI-Tokens**                | Die Zahl der Tokens, die das AI-Gateway heute verarbeitet hat                                                 |
| **Agents**                   | Die Zahl der Rechner, die sich melden. Ein Klick auf die Kachel öffnet die Seite **Agents** mit jedem Rechner |
| **CPU**, **Arbeitsspeicher** | Die Auslastung. Ab 70 % wird die Kachel gelb, ab 90 % rot                                                     |
| **Laufzeit**                 | Darunter die Adresse des Uplink-Ports, ohne Adresse **keine WAN-Adresse**                                     |
| **DNS-Abfragen**             | Erscheint nur unter Linux im Modus Router oder Seiten-Gateway                                                 |

Der Uplink-Port ist der Port, über den dieser Computer ins Internet geht. Im Modus Router ist es der erste WAN-Port, in den anderen Modi der Port der Standardroute.

## Live-Datenverkehr

Das Diagramm **Live-Datenverkehr** zeigt **Download** und **Upload** des Uplink-Ports für die **letzte 2 min**. Oben rechts wechseln Sie zwischen **Alle**, **Über Proxy** und **Direkt**, um nur einen Teil des Datenverkehrs zu sehen.

![Das Diagramm Live-Datenverkehr auf der Seite Übersicht, die Schaltfläche Alle rot markiert](/guide/en/hub_dashboard_03_live.webp)

Daneben listet **Aktive Exit-Knoten** die Exit-Knoten der letzten zwei Minuten mit ihrem Datenverkehr. Ohne Exit-Knoten steht dort **Noch keine aktiven Exit-Knoten**.

## Datenverkehrsverlauf

Das Diagramm **Datenverkehrsverlauf** zeigt **empfangen** und **gesendet** für den Uplink-Port. Oben rechts wechseln Sie zwischen **Tag**, **Woche**, **Monat** und **Jahr**. Direkt nach der Installation steht dort **Noch kein Verlauf**.

![Das Diagramm Datenverkehrsverlauf mit den Umschaltflächen oben rechts](/guide/en/hub_dashboard_04_history.webp)

In den Modi Router und Seiten-Gateway gibt es zusätzlich eine Karte **DNS-Abfragen**. Die Karte listet die Domainnamen, die Geräte in den Netzwerken dieses Computers abgefragt haben, **neueste zuerst**.

## AI-Nutzung

**AI-Nutzung** zeigt die Anfragen, die Tokens und die letzte Geschwindigkeit des AI-Gateways. Oben links wechseln Sie zwischen **Tag**, **Woche**, **Monat** und **Jahr**. Daneben wählen Sie **Alle Schlüssel** oder einen einzelnen Schlüssel.

![Der Bereich AI-Nutzung auf der Seite Übersicht mit 1 Anfrage](/guide/en/hub_dashboard_05_ai.webp)

Darunter stehen die beiden Rasterdiagramme **Token-Aktivität** und **Anfragestatus**. Solange das AI-Gateway noch keine Anfrage bearbeitet hat, zeigen beide **Noch keine Anfragen**. Wie Sie das Gateway einrichten, steht unter [AI-Gateway](/de/hub/ai_gateway).

## Hinweis oben auf der Seite

Muss der Datenverkehr über einen Exit-Knoten gehen und ist keiner erreichbar, erscheint unter dem Titel ein Hinweis. Rot bedeutet, dass sowohl der Datenverkehr als auch die Namensauflösung im LAN scheitern. Gelb bedeutet, dass der Datenverkehr stattdessen über die eigene Leitung dieses Computers läuft. Die Einstellung dazu steht unter [Proxy](/de/hub/proxy).
