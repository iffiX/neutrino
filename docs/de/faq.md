---
description: "Neutrino Hub beantwortet häufige Fragen zu Installation, externem Zugriff, Apps, AI-Gateway und Freigaben, nach Themen geordnet."
---

# Häufige Fragen

Die Fragen sind nach Themen geordnet, und jede Antwort verlinkt eine Seite mit den Details. Brauchen Sie Details, öffnen Sie den Link in der Antwort.

## Unterschiede zu anderen Tools

### Was unterscheidet Neutrino Hub vom eingebauten Fernzugriff von Claude und von Tools, die mehrere AI-Agenten bündeln

Der eingebaute Fernzugriff von Claude ist nur für Claude da. Neutrino Hub installiert Claude Code, Codex und OpenCode sowie Harnesses wie CloudCLI und Codeg auf Ihrem eigenen Computer. Ein AI-Gateway verwaltet die Schlüssel, und alles lässt sich auf dem Smartphone öffnen. Der eingebaute Fernzugriff ist eine Funktion von Anthropic, die Neutrino Hub weder installiert noch verwaltet.

### Was unterscheidet Neutrino Hub von 1Panel und BT Panel

1Panel und BT Panel verwalten Websites und Datenbanken auf Linux-Servern. Neutrino Hub verwaltet die Arbeitssoftware auf Ihrem Windows-, macOS- oder Linux-Computer. Dazu bietet es 11 Arten des externen Zugriffs: NetBird, EasyTier, Tailscale, Eigener frp-Server, SakuraFrp, OpenFrp, ChmlFrp, SSH-Relay, Direkt, DDNS und Cloudflare Tunnel. Den vollständigen Vergleich finden Sie unter [Vergleich mit anderen Tools](/de/compare).

## AI-Tools

### Wie nutze ich das AI-Gateway, und was brauche ich dafür

Sie fügen einen API-Schlüssel oder ein Abonnementkonto einmal im Hub hinzu. Danach können es die AI-Tools auf jedem Computer nutzen, ebenso die lokalen Modelle von Ollama auf Ihrem Computer. Die Schritte stehen unter [AI-Gateway](/de/hub/ai_gateway).

### Wie schnell lassen sich neue AI-Tools nutzen

Schreiben Sie einen Wunsch in die [GitHub Issues](https://github.com/iffiX/neutrino/issues). Meist ist das Tool nach 3 bis 5 Tagen dabei.

## Vorbereitung

### Was tun, wenn der Download in Festlandchina langsam ist

Installieren Sie die China-Ausgabe. Den Befehl finden Sie unter [Hub installieren](/de/hub/install). Jede App hat mehrere Downloadquellen, und der Hub wählt automatisch die schnellste.

### Brauche ich einen Server oder eine Domain

Sie müssen weder einen Server noch eine Domain kaufen: Der Hub läuft auf einem Computer, den Sie schon haben. Im selben LAN brauchen Sie nichts weiter. Sind Sie nicht im selben LAN, schalten Sie eine Art des externen Zugriffs ein. Einige davon sind kostenlos, siehe [Externer Zugriff: eine Methode wählen](/de/access/ways_in).

### Muss der Computer dauerhaft eingeschaltet sein

Der Computer mit dem Hub muss eingeschaltet bleiben. Ist er aus, verbinden sich weder Smartphones noch Freigabelinks. Andere Rechner im selben LAN können Sie im Panel aufwecken, siehe [Agents](/de/hub/agents).

### Welche Smartphone-Systeme werden unterstützt

Unterstützt werden Android 8.0 oder neuer und iOS 16 oder neuer. Auf dem iPhone signieren und installieren Sie die App selbst. Die Schritte stehen unter [iOS-App](/de/access/ios).

### Was muss ein Besucher installieren

Ein Besucher installiert keine Software. Er öffnet den Freigabelink im Browser und nutzt die App, siehe [App-Freigabe](/de/share/web_share).

## Sicherheit und Open Source

### Ist es sicher, und muss ich mich registrieren

Neutrino Hub verlangt keine Registrierung. Beitrittslinks und Freigabelinks erzeugen Sie im Panel. Zugriff erhält nur, wer einen Link hat. Alle Verbindungen laufen über einen einzigen Port des Hubs, und die Inhalte zwischen Gerät und Hub sind verschlüsselt. Details stehen im [Sicherheitsmodell](/de/share/security).

### Sieht Neutrino Hub meine Daten

Neutrino Hub betreibt keine öffentlichen Server. Geräte und Besucher verbinden sich nur mit Ihrem eigenen Hub. Die Freigabeseite share.neutrinohub.net liefert nur statische Seiten aus. Welche externen Adressen der Hub kontaktiert, steht unter [Daten und ausgehende Verbindungen](/de/hub/what_it_holds).

### Kostet es etwas, und unter welcher Lizenz steht es

Neutrino Hub ist quelloffen und kostenlos. Hub, Agent und Desktop-Client stehen unter der MIT-Lizenz, die Android- und die iOS-App unter AGPL-3.0. Die Kosten für Verbindungswege von Drittanbietern legt der jeweilige Dienstanbieter fest.
