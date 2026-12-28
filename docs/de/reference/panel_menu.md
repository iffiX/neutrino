---
description: "Neutrino Hub listet in einer Tabelle jedes Menü seines Panels und die Handbuchseite, die es beschreibt."
---

# Panel-Menüs im Überblick

Die folgende Tabelle nennt jeden Menünamen im Panel und die Handbuchseite, die ihn beschreibt.

Die Seitenleiste links im Panel hat zwei Gruppen. Die Gruppe **Hub** enthält feste Seiten, die Gruppe **Agents** einen Eintrag für jeden Rechner, der dem Hub beigetreten ist.

## Gruppe Hub

Auf jedem Bild markiert ein roter Rahmen die Stelle des Menüs in der Seitenleiste.

| Menü                 | Englische Oberfläche | Inhalt                                                                                                                | Handbuchseite                                                   | Bild                                                                                                                             |
| -------------------- | -------------------- | --------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| **Übersicht**        | Dashboard            | Durchsatz in Echtzeit und Anzahl der Agenten                                                                          | [Übersicht](/de/hub/dashboard)                                  | ![Die Seite Übersicht, Übersicht in der Seitenleiste rot markiert](/guide/en/reference_panel_menu_01_dashboard.webp)             |
| **Netzwerk**         | Network              | Modus, Freigabebereich, Panel-Port und Verbindungsport                                                                | [Netzwerkmodi: Server, Router, Seiten-Gateway](/de/hub/network) | ![Die Seite Netzwerk, Netzwerk in der Seitenleiste rot markiert](/guide/en/reference_panel_menu_02_network.webp)                 |
| **Externer Zugriff** | Access               | Elf Methoden, hinzugefügt über **Externen Zugriff hinzufügen**, je eine Karte                                         | [Externer Zugriff: eine Methode wählen](/de/access/ways_in)     | ![Die Seite Externer Zugriff, Externer Zugriff in der Seitenleiste rot markiert](/guide/en/reference_panel_menu_03_overlay.webp) |
| **Proxy**            | Proxy                | Exit-Knoten, Split-Routing und DNS                                                                                    | [Proxy](/de/hub/proxy)                                          | ![Die Seite Proxy, Proxy in der Seitenleiste rot markiert](/guide/en/reference_panel_menu_04_proxy.webp)                         |
| **AI**               | AI                   | Der Endpunkt, die Anbieter und die Nutzung, die alle AI-Tools gemeinsam nutzen                                        | [AI-Gateway](/de/hub/ai_gateway)                                | ![Die Seite AI, AI in der Seitenleiste rot markiert](/guide/en/reference_panel_menu_05_ai.webp)                                  |
| **Agents**           | Agents               | Eine Zeile pro Rechner, oben rechts **Per Link hinzufügen** und **Per SSH hinzufügen**                                | [Agents](/de/hub/agents)                                        | ![Die Seite Agents, Agents in der Seitenleiste rot markiert](/guide/en/reference_panel_menu_06_agents.webp)                      |
| **Clients**          | Clients              | Oben der Bereich **Clients**, darunter der Bereich **App-Freigaben**                                                  | [Clients](/de/hub/clients), [App-Freigabe](/de/share/web_share) | ![Die Seite Clients, Clients in der Seitenleiste rot markiert](/guide/en/reference_panel_menu_07_clients.webp)                   |
| **Dienste**          | Services             | Fünf Abschnitte, **Apps**, **AI**, **Dateien**, **Terminals** und **Remotedesktops**, oben rechts **App deklarieren** | [Vorhandene Dienste hinzufügen](/de/deploy/services)            | ![Die Seite Dienste, Dienste in der Seitenleiste rot markiert](/guide/en/reference_panel_menu_08_services.webp)                  |
| **Zugangsdaten**     | Credentials          | **SSH-Schlüssel**, **Anmeldedaten**, **Token** und **Vom Hub erzeugt**                                                | [Daten und ausgehende Verbindungen](/de/hub/what_it_holds)      | ![Die Seite Zugangsdaten, Zugangsdaten in der Seitenleiste rot markiert](/guide/en/reference_panel_menu_09_credentials.webp)     |
| **Einstellungen**    | Settings             | Passwort, Sicherung und Versionen                                                                                     | [Einstellungen: Sicherung, Updates, Passwort](/de/hub/settings) | ![Die Seite Einstellungen, Einstellungen in der Seitenleiste rot markiert](/guide/en/reference_panel_menu_10_settings.webp)      |

## Gruppe Agents

Jeder Rechner, der dem Hub beigetreten ist, hat einen Eintrag mit seinem Namen. Klicken Sie darauf, um die Seite dieses Rechners zu öffnen. Dort installieren Sie Apps. Die Schritte stehen unter [Eine App auf einem Rechner installieren](/de/deploy/on_a_machine).

![Die Seite eines Rechners, my-computer in der Seitenleiste rot markiert](/guide/en/reference_panel_menu_11_machine.webp)

Von oben nach unten hat die Seite diese Teile: **Überwachung**, **Module** und **Der Agent selbst**.

| Teil                 | Inhalt                                                                                                |
| -------------------- | ----------------------------------------------------------------------------------------------------- |
| **Überwachung**      | Laufzeit, Last, Datenträger, Temperatur, Diagramme für CPU und Arbeitsspeicher und die Prozesstabelle |
| **Module**           | **Verfügbare Konten** und **Modulkonfiguration**                                                      |
| **Der Agent selbst** | Version, **Agent aktualisieren** und **Neu installieren**                                             |

## Tabs in der Modulkonfiguration

Jede Zeile links in der **Modulkonfiguration** ist eine App. Ein Klick darauf öffnet ihren Tab. Die zwei kleinen Markierungen hinter dem Titel eines Tabs zeigen Quelle und Art der App. [Arten von Apps](/de/deploy/app_kinds) erklärt beide. Die Tabs erscheinen in der Reihenfolge der folgenden Tabelle.

| Tab                    | Handbuchseite                                       |
| ---------------------- | --------------------------------------------------- |
| **Terminal**           | [Terminal](/de/deploy/terminal)                     |
| **SSH-Server**         | [SSH](/de/deploy/ssh)                               |
| **Remotedesktop**      | [Remotedesktop](/de/deploy/remote_desktop)          |
| **Dateifreigabe**      | [Dateifreigabe](/de/deploy/file_share)              |
| **Gitea**              | [Gitea](/de/deploy/gitea)                           |
| **Ollama**             | [Ollama](/de/deploy/ollama)                         |
| **ComfyUI**            | [ComfyUI](/de/deploy/comfyui)                       |
| **VS Code**            | [VS Code](/de/deploy/vscode)                        |
| **VSCodium**           | [VSCodium](/de/deploy/vs_codium)                    |
| **Grok Build Desktop** | [Grok Build Desktop](/de/deploy/grok_build_desktop) |
| **ZCode**              | [ZCode](/de/deploy/zcode)                           |
| **OpenIDEA**           | [OpenIDEA](/de/deploy/openidea)                     |
| **CloudCLI**           | [CloudCLI](/de/deploy/cloudcli)                     |
| **Codeg**              | [Codeg](/de/deploy/codeg)                           |
| **DeepSeek Harness**   | [DeepSeek Harness](/de/deploy/dsh)                  |
| **CodeBuddy Code**     | [CodeBuddy Code](/de/deploy/codebuddy_code)         |
| **Kimi Code**          | [Kimi Code](/de/deploy/kimi_code)                   |
| **Claude Code**        | [Claude Code](/de/deploy/claude_code)               |
| **Codex**              | [Codex](/de/deploy/codex)                           |
| **OpenCode**           | [OpenCode](/de/deploy/opencode)                     |
| **Grok Build**         | [Grok Build](/de/deploy/grok_build)                 |
| **MiniMax Code**       | [MiniMax Code](/de/deploy/minimax_code)             |
| **Qoder CLI**          | [Qoder CLI](/de/deploy/qoder_cli)                   |
| **Copilot CLI**        | [Copilot CLI](/de/deploy/copilot_cli)               |
| **Gemini CLI**         | [Gemini CLI](/de/deploy/gemini_cli)                 |
| **pi**                 | [pi](/de/deploy/pi)                                 |
| **Antigravity CLI**    | [Antigravity CLI](/de/deploy/agy)                   |
| **SiYuan**             | [SiYuan](/de/deploy/siyuan)                         |
| **Container**          | [Container](/de/deploy/containers)                  |
| **Hermes WebUI**       | [Hermes WebUI](/de/deploy/hermes_webui)             |
| **Ayakaleaf**          | [Ayakaleaf](/de/deploy/ayakaleaf)                   |
| **AstrBot**            | [AstrBot](/de/deploy/astrbot)                       |

## Karten auf der Seite Externer Zugriff

Jede Karte auf der Seite **Externer Zugriff** hat ihre eigene Handbuchseite.

| Karte                  | Handbuchseite                              |
| ---------------------- | ------------------------------------------ |
| **NetBird**            | [NetBird](/de/access/netbird)              |
| **EasyTier**           | [EasyTier](/de/access/easytier)            |
| **Tailscale**          | [Tailscale](/de/access/tailscale)          |
| **Eigener frp-Server** | [Eigener frp-Server](/de/access/frps)      |
| **SakuraFrp**          | [SakuraFrp](/de/access/sakurafrp)          |
| **OpenFrp**            | [OpenFrp](/de/access/openfrp)              |
| **ChmlFrp**            | [ChmlFrp](/de/access/chmlfrp)              |
| **SSH-Relay**          | [SSH-Relay](/de/access/vps)                |
| **Direkt**             | [Direkt](/de/access/direct)                |
| **DDNS**               | [DDNS](/de/access/ddns)                    |
| **Cloudflare Tunnel**  | [Cloudflare Tunnel](/de/access/cloudflare) |

## Schmale Bildschirme und alte Namen

Auf schmalen Bildschirmen und im Hochformat, etwa im Browser eines Smartphones, wird die Seitenleiste zu einer Symbolleiste am unteren Rand. Sie enthält nur die Seiten der Gruppe **Hub**. Um die Seite eines Rechners zu öffnen, tippen Sie zuerst auf das Symbol **Agents**.

![Das Panel in Smartphone-Breite, die untere Symbolleiste rot markiert](/guide/en/reference_panel_menu_12_phone.webp)

Für alle, die 0.5 genutzt haben: Die Seite **Geräte** heißt jetzt **Agents**. Die Seiten **Terminals**, **Dateien** und **Module** gibt es nicht mehr. Ihr Inhalt steht auf der Seite jedes Rechners.

**Abmelden** unten in der Seitenleiste ist eine Schaltfläche, die Sie abmeldet. Sie öffnet keine Seite.
