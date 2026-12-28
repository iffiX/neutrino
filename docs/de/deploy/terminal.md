---
title: "Terminal mit einem Klick bereitstellen"
description: "Mit Neutrino Hub öffnen Sie auf Smartphone und Laptop das Terminal Ihres Rechners zu Hause, unter Windows, macOS und Linux. Ist Dauerhaft eingeschaltet, laufen Befehle weiter."
---

# Terminal

Ein Terminal ist ein Fenster, in dem Sie den Computer über Befehle bedienen. Sie öffnen es auch auf dem Smartphone. Ist **Dauerhaft** eingeschaltet, laufen Befehle weiter, wenn Sie das Fenster schließen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

Das Terminal wird mit Neutrino Hub auf jedem Rechner installiert, der dem Hub beigetreten ist. Sie laden deshalb nichts herunter.

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub | Standard-Shell             |
| ------- | -------------------- | ------------------------------ | -------------------------- |
| Linux   | amd64, arm64         | 0.5.0                          | Die Login-Shell des Kontos |
| Windows | amd64                | 0.5.0                          | PowerShell                 |
| macOS   | Apple Silicon, Intel | 0.5.0                          | Die Login-Shell des Kontos |

## Mehrere Konten

Das Terminal läuft unter dem Standardkonto dieses Rechners. Für ein weiteres Konto haken Sie es auf dem Tab **Terminal** unter **Aktivierte Konten** an. Klicken Sie dann auf **Terminal anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt.

## Installieren

Das Terminal ist bereits installiert. Hat der Rechner sein Standardkonto, läuft das Terminal unter diesem Konto.

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, dessen Terminal Sie nutzen möchten.
1. Klicken Sie in der Liste im Bereich **Modulkonfiguration** auf **Terminal**. Dieser Tab ist immer vorhanden, Sie fügen ihn nicht hinzu.

   ![Die Modulliste, die Zeile Terminal rot markiert](/guide/en/deploy_terminal_01_tab.webp)

1. Der Tab zeigt **läuft**, und unter **Aktivierte Konten** zeigt das Standardkonto lab **bereit**. Sie können das Terminal jetzt nutzen.

   ![Das Feld Aktivierte Konten, lab angehakt und bereit](/guide/en/deploy_terminal_02_default_row.webp)

## Verwenden

Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt. Das Terminal finden Sie im Client auf der Seite **Terminals**, nicht auf der Seite **Apps**.

1. Öffnen Sie den Client und gehen Sie zur Seite **Terminals**. Wählen Sie in der Liste oben Ihren Rechner. Sind auf ihm mehrere Konten aktiviert, wählen Sie zusätzlich das **Konto**. Klicken Sie dann auf **Neues Terminal**, ein Passwort geben Sie nicht ein.

   ![Die Seite Terminals, die Schaltfläche my-computer rot markiert](/guide/en/deploy_terminal_10_client_pick.webp "Auf my-computer klicken")
   ![Ein Rechner ist gewählt, die Schaltfläche Neues Terminal rot markiert](/guide/en/deploy_terminal_11_client_new.webp "Auf Neues Terminal klicken")

1. Darunter öffnet sich ein Terminal, bereits mit diesem Konto angemeldet, und Sie können sofort Befehle eingeben; darunter stehen die Schalter **Dauerhaft** und **Freigegeben**. Ist **Dauerhaft** eingeschaltet, laufen die Sitzung und ihre Befehle weiter, wenn Sie das Fenster schließen oder die Netzwerkverbindung abbricht. Sie können dann auf dem Smartphone weiterarbeiten. Ist **Freigegeben** eingeschaltet, kann sich jeder Client mit der Berechtigung **Terminals** für diesen Rechner mit der Sitzung verbinden.

   ![Ein geöffnetes Terminal, der Schalter Dauerhaft rot markiert](/guide/en/deploy_terminal_12_client_shell.webp "Dauerhaft einschalten")
   ![Dauerhaft ist eingeschaltet, die Schaltfläche zum Schließen rot markiert](/guide/en/deploy_terminal_13_client_persistent.webp "Mit × beenden")

1. Wenn Sie fertig sind, beenden Sie die Sitzung mit **×** auf ihrem Tab. Eine dauerhafte oder freigegebene Sitzung endet erst, wenn Sie zweimal auf **×** klicken.

Auf dem Smartphone hat das Terminal darunter eine zusätzliche Tastenzeile, etwa mit Esc, Tab, Ctrl und den Pfeiltasten. Diese Zeile enthält jede Taste, die der Smartphone-Tastatur fehlt.

![Das Terminal auf dem Smartphone mit der Tastenzeile darunter](/guide/en/access_android_23_terminal_keys.webp)

Sie können das Terminal auch über die Befehlszeile nutzen, zum Beispiel um einen einzelnen Befehl auszuführen und sofort zurückzukehren, siehe [nclient-Befehle](/de/reference/nclient).

### Offene Terminals im Panel ansehen

Der Abschnitt **Terminals** auf der Seite **Dienste** im Panel listet die laufenden Terminalsitzungen jedes Rechners, der online ist. Jede Zeile zeigt den Titel der Sitzung, ihr Konto und ihren Rechner sowie, wer sie wann geöffnet hat. Sie zeigt auch, wie viele Fenster verbunden sind, und die Markierungen **dauerhaft** und **freigegeben**; ist ein Fenster verbunden, ist der Punkt am Zeilenanfang grün. Der Abschnitt dient nur zur Ansicht; eine Sitzung beenden Sie im Client.

![Der Abschnitt Terminals auf der Seite Dienste, die Zeile einer dauerhaften Sitzung rot markiert](/guide/en/deploy_terminal_30_services_panel.webp)

### Meldungen bei einer Unterbrechung

Bricht die Verbindung des Terminals ab, zeigt das Terminal eine Zeile mit einer Meldung. Desktop-Client, Android und iOS zeigen dieselben Meldungen.

| Situation                                                                | Gewöhnliches Terminal                                                          | Terminal mit **Dauerhaft** oder **Freigegeben**                                                      |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------- |
| Die Netzwerkverbindung bricht ab                                         | **Getrennt, und dieses Terminal wurde beendet.**                               | **Getrennt; wartet auf den Hub**. Nach dem erneuten Verbinden holt der Client die alte Shell zurück  |
| Sie haben dieses Gerät im Panel deaktiviert                              | **Der Hub hat diesen Client deaktiviert, und dieses Terminal wurde beendet.**  | **Getrennt; wartet auf den Hub**. Nach dem erneuten Aktivieren holt der Client die alte Shell zurück |
| Der Hub hat keinen Eintrag für dieses Gerät, etwa weil es gelöscht wurde | **Der Hub kennt diesen Client nicht mehr, und dieses Terminal wurde beendet.** | **Der Hub kennt diesen Client nicht mehr; dieses Terminal läuft auf seinem Rechner weiter.**         |

## Freigeben

Für das Terminal erzeugt die [App-Freigabe](/de/share/web_share) keinen Link, und die Seite **Dienste** listet es nicht.

Sollen andere Clients diese Sitzung sehen, schalten Sie **Freigegeben** ein. Soll jemand das Terminal im Browser nutzen, geben Sie [VSCodium](/de/deploy/vs_codium) oder [VS Code](/de/deploy/vscode) frei. Beide enthalten ebenfalls ein Terminal dieses Kontos.

## Hinweise

Im Terminal können Sie alles, was dieses Konto kann. Geben Sie die Berechtigung **Terminals** deshalb nur Geräten, denen Sie vertrauen, siehe [Clients](/de/hub/clients).

Das Terminal läuft als das aktivierte Konto, nicht als root und unter Windows nicht als SYSTEM.

Startet der Agent neu oder wird er aktualisiert, enden alle Sitzungen, auch die dauerhaften.

## Einstellungen

Die folgenden Einstellungen können auf ihren Standardwerten bleiben.

| Einstellung           | Ort                                           | Wirkung                                                                     |
| --------------------- | --------------------------------------------- | --------------------------------------------------------------------------- |
| **Aktivierte Konten** | Tab **Terminal**                              | Die Konten, die ein Terminal öffnen können; das erste ist das Standardkonto |
| **Shell**             | Das Kontoformular unter **Verfügbare Konten** | Leer bedeutet die Login-Shell des Kontos, unter Windows PowerShell          |

Eine geänderte Einstellung gilt nur für danach geöffnete Terminals; bereits geöffnete behalten ihre Einstellungen.

## Deinstallieren

Das Terminal lässt sich nicht deinstallieren und hat keine Daten, die erhalten bleiben müssten. Das Standardkonto bleibt aktiviert. Soll niemand das Terminal eines anderen Kontos nutzen, entfernen Sie den Haken bei diesem Konto. Klicken Sie dann auf **Terminal anwenden**.

Lässt sich das Terminal nicht öffnen, sehen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
