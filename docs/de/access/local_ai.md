---
description: "Mit Neutrino Hub führen Claude Code, Codex und andere AI-Tools auf Ihrem Computer Befehle auf jedem Ihrer Rechner aus, ohne zusätzliche Einrichtung."
---

# Lokale AI-Tools auf Ihren Rechnern arbeiten lassen

AI-Tools wie Claude Code auf Ihrem Computer können jeden Ihrer Rechner über Befehle steuern, ohne zusätzliche Einrichtung.

AI-Tools führen Befehle in einem Terminal aus und können deshalb [Terminalbefehle](/de/access/terminal) und [SSH-Verbindungen](/de/access/ssh) direkt nutzen. Exit-Codes kommen unverändert zurück. Daran erkennt ein AI-Tool, ob ein Befehl erfolgreich war.

## Voraussetzungen

Diese Befehle laufen über den Desktop-Client, der deshalb weiterlaufen muss:

- `nclient terminal exec` braucht die Berechtigung **Terminals**, und auf dem Tab **Terminal** des Zielrechners muss ein Konto aktiviert sein.
- `ssh` und `rsync` brauchen die Berechtigung **SSH** und den Schalter, den [SSH-Verbindungen](/de/access/ssh) beschreibt. `rsync` muss auf beiden Seiten installiert sein.

## Dem AI-Tool Ihre Rechner nennen

Schreiben Sie in `CLAUDE.md` oder `AGENTS.md` den Namen und Zweck jedes Rechners, zum Beispiel:

```markdown
- my-computer: desktop for writing code
- lab-gpu: GPU computer for running experiments; connect with `ssh lab-gpu.nt`
```

## Befehle für das AI-Tool

```bash
# Run a command on another system; the exit code returns unchanged
nclient terminal exec lab-gpu -- nvidia-smi
ssh lab-gpu.nt nvidia-smi
# Transfer files, list systems, use an app by its name
rsync -a data/ lab-gpu.nt:data/
nclient ssh list
nclient app use <app>
```

`nclient app use` gibt die lokale Adresse der App aus. Über diese Adresse verbindet sich das AI-Tool mit der App.

Exit-Codes kommen unverändert zurück. Der folgende Befehl endet auf dem entfernten Rechner mit 7, und der lokale Exit-Code ist ebenfalls 7.

```bash
nclient terminal exec my-computer -- sh -c "exit 7"
echo $?
```

```text
7
```

## Rechte des AI-Tools begrenzen

Ein AI-Tool kann alles, was das Konto kann. Begrenzen Sie es deshalb mit Berechtigungen.

Geben Sie diesem Computer auf der Seite **Clients** im Panel eigene Berechtigungen. Haken Sie nur die Rechner an, die er erreichen muss. Sie können auch Terminals freigeben und Dateien gesperrt lassen, oder umgekehrt, siehe [Clients](/de/hub/clients).

Für AI-Sitzungen auf anderen Rechnern nutzen Sie [CloudCLI](/de/deploy/cloudcli).
