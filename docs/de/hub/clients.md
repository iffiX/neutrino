---
description: "Neutrino Hub verwaltet die Smartphones und Laptops, die sich mit ihm verbinden: Beitrittslinks, Schalter pro Gerät für Apps, Dateien und das AI-Gateway, und das Entfernen von Geräten."
---

# Clients

Ein Client ist das Programm, mit dem Sie sich mit dem Hub verbinden: der Desktop-Client oder die App auf dem Smartphone. Auf der Seite **Clients** im Panel erzeugen Sie Beitrittslinks und legen die Berechtigungen jedes Geräts fest. Dort benennen Sie Geräte auch um, deaktivieren oder löschen sie.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

Wie Sie den Client auf einem Gerät installieren, steht unter [Client installieren](/de/access/install_client). Wie ein Gerät dem Hub beitritt, steht unter [Dem Hub beitreten](/de/access/join).

## Inhalt der Seite

Klicken Sie in der linken Seitenleiste des Panels auf **Clients**. Die Seite hat diese Bereiche:

- **Clients**: eine Zeile für jedes Gerät, das dem Hub beigetreten ist.
- **App-Freigaben**: eine Zeile für jede Freigabe, siehe [App-Freigabe](/de/share/web_share).

![Die Seite Clients, oben der Bereich Clients, darunter der Bereich App-Freigaben](/guide/en/hub_clients_01_page.webp)

Nach dem Beitritt zeigt die Zeile eines Geräts die folgenden Spalten.

![Eine Zeile im Bereich Clients mit einem Gerät, das online ist](/guide/en/access_join_05_joined.webp)

| Spalte              | Inhalt                                                                                                               |
| ------------------- | -------------------------------------------------------------------------------------------------------------------- |
| **Name**            | Der Name, den Sie dem Gerät gegeben haben                                                                            |
| **Hostname**        | Der Hostname des Geräts                                                                                              |
| **Plattform**       | Das Betriebssystem des Geräts                                                                                        |
| **Version**         | Die Version des Clients                                                                                              |
| **Status**          | Der Verbindungsstatus des Geräts, etwa **online**, **deaktiviert** oder **nie verbunden**                            |
| **Zuletzt gesehen** | Zeitpunkt der letzten Verbindung mit dem Hub; **online** während einer Verbindung, **nie** ohne bisherige Verbindung |

Nachdem Sie einen Link erzeugt haben, zeigt die Zeile bis zum Beitritt **Wartet auf Beitritt (noch N min)**. Diese Zeile hat dann nur **Berechtigungen** und Löschen. Läuft der Link ab, verschwindet die Zeile automatisch.

![Eine wartende Zeile im Bereich Clients](/guide/en/access_join_04_waiting.webp)

## Arten von Berechtigungen

Gehört das Gerät einer anderen Person, ändern Sie die Berechtigungen, bevor Sie den Link verschicken. Schalten Sie nur die Funktionen ein, die diese Person braucht.

Jede Berechtigung ist entweder ein oder aus. Ist eine Berechtigung eingeschaltet, nutzt das Gerät die Funktion direkt, ohne weiteres Passwort. Neue Geräte folgen den **Standardberechtigungen**, in denen nur **Hub-Panel ohne Passwort** ausgeschaltet ist.

| Berechtigung                | Was das Gerät kann, wenn sie eingeschaltet ist                                                                                                                              |
| --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Virtuelles Netzwerk**     | Dem Netzwerk von NetBird oder EasyTier beitreten, das der Hub veröffentlicht                                                                                                |
| **Hub-Panel ohne Passwort** | Die Zeile des Hubs erhält eine Schaltfläche **Panel**, die direkt anmeldet. Das Gerät kann im Panel alles ändern, schalten Sie dies deshalb nur für Ihre eigenen Geräte ein |
| **Webseiten**               | Die Webseiten von Apps öffnen                                                                                                                                               |
| **Ports**                   | Die Ports von Apps an die lokale Adresse des Geräts weiterleiten, damit Programme auf dem Gerät sie erreichen                                                               |
| **AI-Gateway**              | Das AI-Gateway des Hubs nutzen. Auf dem Smartphone gibt es diese Funktion nicht                                                                                             |
| **Dateien**                 | Die Freigaben auf den Rechnern öffnen                                                                                                                                       |
| **Terminals**               | Terminals öffnen und Befehle unter den Konten ausführen, die auf jedem Rechner eingeschaltet sind                                                                           |
| **SSH**                     | ssh, scp und git auf einem Computer mit den Rechnern verbinden und über diese Rechner Jump-Hosts erreichen. Auf dem Smartphone gibt es diese Funktion nicht                 |
| **Remotedesktops**          | Sich mit den Desktops verbinden, die die Rechner freigeben                                                                                                                  |

Eine Änderung der Berechtigungen wirkt sofort. Entziehen Sie eine Berechtigung, schließt der Hub sofort die Verbindungen, die sie abdeckt.

## Berechtigungen eines Geräts ändern

1. Suchen Sie das Gerät im Bereich **Clients** und klicken Sie in seiner Zeile auf **Berechtigungen**. Unter der Zeile klappt eine Tabelle auf. Solange **Dem Standard folgen** eingeschaltet ist, sind alle anderen Schalter grau. Schalten Sie es deshalb zuerst aus.

   ![Die Schaltfläche Berechtigungen der Zeile rot markiert](/guide/en/access_join_06_permission_button.webp "Auf Berechtigungen klicken")
   ![Die Tabelle der Berechtigungen, der Schalter Dem Standard folgen rot markiert](/guide/en/access_join_07_follow.webp "Dem Standard folgen ausschalten")

1. Schalten Sie die gewünschten Berechtigungen ein oder aus, zum Beispiel **Hub-Panel ohne Passwort**, und klicken Sie auf **Berechtigungen anwenden**. Das Gerät zeigt sofort die neuen Berechtigungen, und die Zeile zeigt **eigene Berechtigungen**.

   ![Die Tabelle mit ausgeschaltetem Dem Standard folgen, der Schalter Hub-Panel ohne Passwort rot markiert](/guide/en/access_join_08_custom.webp "Berechtigungen ändern")
   ![Die Schaltfläche Berechtigungen anwenden rot markiert](/guide/en/access_join_11_apply.webp "Auf Berechtigungen anwenden klicken")

Um zum Standard zurückzukehren, öffnen Sie die Tabelle, schalten **Dem Standard folgen** wieder ein und klicken auf **Berechtigungen anwenden**.

## Auf einzelne Rechner oder Apps beschränken

Eine Berechtigung gilt standardmäßig für alle Rechner. Sie können sie nach Rechner oder nach App eingrenzen.

### Nach Rechner beschränken

Klicken Sie rechts neben der Berechtigung auf **Alle Agents** und haken Sie die erlaubten Rechner an. Ist kein Rechner angehakt, sind alle Rechner erlaubt.

![Die Tabelle der Berechtigungen, die Auswahl neben Webseiten rot markiert](/guide/en/access_join_16_filter_button.webp "Auf Alle Agents klicken")
![Die aufgeklappte Liste der Rechner für Webseiten](/guide/en/access_join_09_filter.webp "Rechner anhaken")

### Nach App beschränken

Schalten Sie ganz unten **Pro App wählen** ein. Unter jeder Berechtigung erscheinen dann alle Apps, Freigaben, Desktops und Rechner, jeweils mit eigenem Schalter. Diese Schalter haben Vorrang vor dem Schalter der Berechtigung, zu der sie gehören. Gehört eine App zu zwei Berechtigungen, erscheint sie unter beiden, und beide Schalter sind ein und derselbe.

![Nach dem Einschalten von Pro App wählen hat jede App einen eigenen Schalter](/guide/en/access_join_10_fine.webp)

Soll nur eine einzige App erlaubt sein, schalten Sie **Dem Standard folgen** und alle Berechtigungen aus. Schalten Sie dann **Pro App wählen** ein und nur den Schalter dieser App. Um die eigene Einstellung einer App aufzuheben, klicken Sie daneben auf **Der Berechtigung folgen**. Klicken Sie nach jeder Änderung auf **Berechtigungen anwenden**.

## Standardberechtigungen ändern

Klicken Sie oben rechts im Bereich **Clients** auf **Standardberechtigungen**. Der Dialog hat dieselben Schalter wie die Tabelle der Berechtigungen eines Geräts. Nach einem Klick auf **Berechtigungen anwenden** nutzt jedes Gerät, das dem Standard folgt, die neuen Berechtigungen.

![Der Bereich Clients, die Schaltfläche Standardberechtigungen rot markiert](/guide/en/access_join_17_default_button.webp "Auf Standardberechtigungen klicken")
![Der Dialog Standardberechtigungen](/guide/en/access_join_12_default.webp "Nach der Änderung auf Berechtigungen anwenden klicken")

## Schaltflächen jeder Zeile

Rechts in jeder Zeile stehen **Umbenennen**, **Berechtigungen**, **Deaktivieren** und **Löschen**. Zu **Berechtigungen** siehe [Berechtigungen eines Geräts ändern](#berechtigungen-eines-gerats-andern).

### Umbenennen

Klicken Sie auf **Umbenennen**, ändern Sie den Namen im Eingabefeld und klicken Sie auf **Speichern**. Das ändert nur den Namen, den das Panel anzeigt.

![Der Name als Eingabefeld](/guide/en/access_join_15_rename.webp)

### Deaktivieren

Klicken Sie auf **Deaktivieren**. Im Client dieses Geräts zeigt die Zeile des Hubs dann **Vom Hub deaktiviert** und die Meldung **Der Hub hat diesen Client deaktiviert.** Bis Sie das Gerät wieder aktivieren, kann es keine Funktion nutzen, und der Hub schließt seine offenen Verbindungen sofort. Mit **Aktivieren** stellen Sie es wieder her. Geht ein Gerät verloren, deaktivieren Sie es zuerst und löschen es erst, wenn Sie sicher sind, dass Sie es nicht zurückbekommen.

![Die Schaltfläche Deaktivieren der Zeile rot markiert](/guide/en/access_join_13_disable.webp)

### Löschen

Klicken Sie in der Zeile auf **Löschen** und im Dialog noch einmal auf **Löschen**. Das Gerät verlässt den Hub, und der Hub widerruft seinen Gateway-Schlüssel. Das Gerät braucht einen neuen Link, um erneut beizutreten. Löschen Sie ein Gerät, dessen Beitritt noch aussteht, wird sein Link sofort ungültig.

![Der Bestätigungsdialog zum Löschen](/guide/en/access_join_14_delete.webp)
