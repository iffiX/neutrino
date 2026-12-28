---
title: "SSH mit einem Klick bereitstellen"
description: "Neutrino Hub gibt jedem beigetretenen Rechner unter Windows, macOS und Linux einen SSH-Server. Der Hub verwaltet die Schlüssel, und ssh und VS Code verbinden sich von überall."
---

# SSH

SSH ist der übliche Weg, sich aus der Ferne an einem Computer anzumelden. Jeder Rechner bringt einen SSH-Server mit, und der Hub richtet seine Schlüssel für Sie ein.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Der SSH-Server von Neutrino Hub und das sshd des Systems laufen unabhängig voneinander. Der SSH-Server nimmt nur Schlüssel an, die der Hub erzeugt, und lehnt Passwörter ab.

## Unterstützte Systeme

| System  | Architektur          | Erste Version von Neutrino Hub |
| ------- | -------------------- | ------------------------------ |
| Linux   | amd64, arm64         | 0.6.0                          |
| Windows | amd64                | 0.6.0                          |
| macOS   | Apple Silicon, Intel | 0.6.0                          |

## Mehrere Konten

Der SSH-Server läuft unter dem Standardkonto dieses Rechners. Für ein weiteres Konto haken Sie es auf dem Tab **SSH-Server** unter **Aktivierte Konten** an. Klicken Sie dann auf **SSH-Server anwenden**, wie [Weitere Konten hinzufügen](/de/deploy/on_a_machine#weitere-konten-hinzufugen) beschreibt.

## Installieren

Der SSH-Server ist bereits installiert. Sobald der Rechner ein Standardkonto hat, läuft der SSH-Server für dieses Konto.

1. Öffnen Sie das Panel im Browser und melden Sie sich an. Klicken Sie in der unteren Hälfte der linken Seitenleiste auf den Rechner, mit dem Sie sich verbinden möchten.
1. Klicken Sie in der Liste im Bereich **Modulkonfiguration** auf **SSH-Server**. Dieser Tab ist immer vorhanden und muss nicht hinzugefügt werden.

   ![Die Modulliste, die Zeile SSH-Server rot markiert](/guide/en/deploy_ssh_01_tab.webp)

1. Der Tab zeigt **läuft**. Auch die Zeile des Standardkontos lab zeigt **läuft** und den Fingerabdruck des Hostschlüssels dieses Kontos. Sie können sich jetzt verbinden.

   ![Die Zeile lab zeigt läuft und den Hostschlüssel](/guide/en/deploy_ssh_02_default_row.webp)

## Verwenden

Nur der Client auf einem Computer kann SSH nutzen; auf dem Smartphone nutzen Sie das [Terminal](/de/deploy/terminal). Lassen Sie Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt. Der Client muss laufen.

Führen Sie im Terminal den folgenden Befehl aus und ersetzen Sie `my-computer` durch den Namen Ihres Rechners:

```bash
nclient ssh open my-computer
```

Für einen einzelnen Befehl hängen Sie `--` und diesen Befehl an:

```bash
nclient ssh open my-computer -- uname -sr
```

Sollen ssh, scp, git, VS Code und ähnliche Programme sich direkt unter dem Namen `my-computer.nt` verbinden, führen Sie einmal den folgenden Befehl aus:

```bash
nclient ssh config install
```

```text
added Include ~/.ssh/neutrino_config to ~/.ssh/config
```

Dieselbe Wirkung hat der Schalter **SSH-Programme direkt mit den Rechnern verbinden** auf der Seite **SSH** des Clients. Wie sich diese Programme verbinden und wie Sie über diesen Rechner Hosts außerhalb des Hubs erreichen (Jump-Hosts), steht unter [SSH-Verbindungen](/de/access/ssh).

## Freigeben

Für SSH erzeugt die [App-Freigabe](/de/share/web_share) keinen Link. Die App-Freigabe gibt nur Apps mit Webseite frei.

Soll sich eine andere Person verbinden, lassen Sie sie den Client auf ihrem Computer installieren und dem Hub beitreten. Schalten Sie dann für ihr Gerät die Berechtigung **SSH** ein, siehe [Clients](/de/hub/clients).

## Hinweise

Wer sich verbindet, kann alles, was dieses Konto kann. Geben Sie die Berechtigung **SSH** deshalb nur Geräten, denen Sie vertrauen.

Jedes aktivierte Konto hat einen eigenen Hostschlüssel, den der Client automatisch holt. Entfernen Sie den Haken bei einem Konto, wird sein Hostschlüssel gelöscht. Haken Sie es wieder an, entsteht ein neuer Hostschlüssel.

Ab Agent 0.7.2 kann ssh über diesen Rechner jeden Host und Port erreichen, den der Rechner erreicht. `ssh -J` und `ProxyJump` funktionieren beide.

## Einstellungen

Die folgenden Einstellungen können auf ihren Standardwerten bleiben:

| Einstellung               | Ort                                                          | Wirkung                                                                    |
| ------------------------- | ------------------------------------------------------------ | -------------------------------------------------------------------------- |
| **Aktivierte Konten**     | Tab **SSH-Server**                                           | Eine Instanz pro angehaktem Konto, das erste ist das Standardkonto         |
| **Shell**                 | Das Kontoformular unter **Verfügbare Konten**                | Die Shell nach der Anmeldung, gemeinsam mit dem Terminal                   |
| **SSH-Schlüssel · Konto** | Abschnitt **Vom Hub erzeugt** auf der Seite **Zugangsdaten** | **Erneuern** wechselt den Schlüssel; der Client holt den neuen automatisch |

## Deinstallieren

Der SSH-Server lässt sich nicht deinstallieren und hat keine Daten, die erhalten bleiben müssten. Das Standardkonto bleibt aktiviert. Um SSH für ein anderes Konto abzuschalten, entfernen Sie seinen Haken. Klicken Sie dann auf **SSH-Server anwenden**.

Können Sie sich nicht verbinden, lesen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.
