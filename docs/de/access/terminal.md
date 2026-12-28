---
description: "Mit Neutrino Hub öffnen Sie aus der Befehlszeile und aus Skripten auf dem Laptop Terminals auf jedem Rechner zu Hause. Befehle laufen dort mit demselben Ergebnis wie direkt an diesem Computer."
---

# Terminalbefehle

Aus der Befehlszeile und aus Skripten können Sie Terminals auf Ihren anderen Rechnern öffnen und dort Befehle ausführen. Das Ergebnis ist dasselbe wie direkt auf diesem Rechner.

Diese Befehle gibt es nur im Desktop-Client. Prüfen Sie vorher diese Bedingungen:

- Der Client läuft.
- Dieser Computer hat die Berechtigung **Terminals**.
- Der andere Rechner hat bereits ein Standardkonto, und die linke Seitenleiste zeigt bei ihm nicht **unvollständig**.

Terminalbefehle laufen unter dem Standardkonto dieses Rechners. Für ein anderes Konto öffnen Sie die Rechnerseite, haken das Konto auf dem Tab **Terminal** an und klicken auf **Terminal anwenden**.

## Einen Befehl ausführen

`nclient terminal exec` führt einen Befehl aus und kehrt zurück, sobald er fertig ist. Ersetzen Sie `my-computer` durch den Namen Ihres Rechners im Panel. Setzen Sie den auszuführenden Befehl hinter `--`.

```bash
nclient terminal exec my-computer -- uname -sr
```

`exec` gibt Ausgabe und Exit-Code unverändert zurück. So kann ein Skript prüfen, ob der Befehl erfolgreich war.

```text
Linux 5.15.0-198-generic
```

Exit-Code 125 bedeutet, dass die Ausführung abgelehnt wurde. Ein Grund ist zum Beispiel, dass der Rechner noch kein Konto hat. 126 bedeutet, dass der Rechner nicht gefunden wurde. Der Befehl listet dann die verfügbaren Rechner auf. Alle anderen Exit-Codes stammen vom ausgeführten Befehl.

`exec` läuft außerhalb jeder Sitzung, andere Fenster sehen seine Eingaben deshalb nicht.

## Ein Terminal öffnen

Der folgende Befehl öffnet ein neues Terminal in Ihrem aktuellen Fenster. Das Terminal endet, wenn Sie die Shell beenden.

```bash
nclient terminal open my-computer
```

Um die Sitzungen aufzulisten, führen Sie den folgenden Befehl aus:

```bash
nclient terminal list my-computer
```

```text
SESSION   ACCOUNT  OPEN  PERSISTENT  SHARED  ATTACHED
91c99b07  lab      5s    no          no      1
```

Um sich erneut mit einer laufenden Sitzung zu verbinden, führen Sie den folgenden Befehl aus. Setzen Sie für `<session>` die ersten Zeichen einer Sitzung aus der Liste ein. Passen zwei Sitzungen zu diesen Zeichen, listet der Befehl die Kandidaten auf. Drücken Sie `Ctrl+]`, um die Verbindung zu trennen; die Sitzung läuft weiter.

```bash
nclient terminal attach my-computer <session>
```

Soll eine Sitzung nach dem Schließen des Fensters erhalten bleiben, führen Sie den folgenden Befehl aus:

```bash
nclient terminal set my-computer <session> --persist on
```

## Weitere Optionen

| Option                                       | Wirkung                                                                       |
| -------------------------------------------- | ----------------------------------------------------------------------------- |
| `--account <account>`                        | Wählt das Konto für `open` und `exec`; ohne die Option gilt das Standardkonto |
| `--tty`                                      | Gibt `exec` ein Terminal; Vollbildprogramme wie `top` und `vim` brauchen es   |
| `--hub <hub>`                                | Wählt einen Hub aus, wenn zwei Hubs Rechner mit demselben Namen haben         |
| `terminal set <system> <session> --share on` | Lässt jeden Client mit der Berechtigung diese Sitzung nutzen                  |
| `terminal stop <system> <session>`           | Beendet die Sitzung und die Programme darin                                   |

Jede Befehlsebene zeigt mit `-h` ihre Hilfe. Alle Befehle stehen unter [nclient-Befehle](/de/reference/nclient).
