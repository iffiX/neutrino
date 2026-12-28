---
description: "Neutrino Hub verbindet Sie über Cloudflare mit Ihrem Zuhause, unter Ihrer eigenen Domain. Auch ohne öffentliche IP erreichen Smartphone und Laptop von unterwegs den Rechner zu Hause."
---

# Cloudflare Tunnel

Cloudflare Tunnel ist der Tunneldienst von Cloudflare. Der Hub startet cloudflared, das ständig mit dem Netzwerk von Cloudflare verbunden bleibt; Clients erreichen den Hub über einen Hostnamen unter Ihrer Domain. Den Tunnel und den DNS-Eintrag für diesen Hostnamen legt der Hub selbst an. Der Datenverkehr zwischen einem Gerät und dem Hub ist verschlüsselt, Cloudflare kann ihn nicht lesen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| Kontingent des kostenlosen Kontos | Wert                                                  |
| --------------------------------- | ----------------------------------------------------- |
| Tunnel                            | Mit einem kostenlosen Konto nutzbar; der Hub nutzt 1  |
| Domain                            | Eine Domain, die in Cloudflare hinzugefügt ist        |
| Stand                             | 2026-12-24; maßgeblich ist die Website von Cloudflare |

Sie brauchen vorher ein Cloudflare-Konto, in dem Sie eine Domain hinzugefügt haben. Ist nur Cloudflare Tunnel eingeschaltet, erzeugt der Hub keine Links für die [App-Freigabe](/de/share/web_share).

## API-Token erstellen

Der Hub erstellt den Tunnel und den DNS-Eintrag mit einem API-Token. Das Token braucht drei Berechtigungen: Account / Cloudflare Tunnel / Edit, Zone / DNS / Edit und Zone / Zone / Read.

1. Melden Sie sich bei [Cloudflare](https://dash.cloudflare.com/) an und öffnen Sie die Benutzereinstellungen. Klicken Sie unter **API credentials** auf **API tokens** und dann auf **Create token**.

   ![Die Seite API tokens, die Schaltfläche Create token rot markiert](/guide/en/access_cloudflare_10_tokens.webp)

1. Geben Sie unter **Token name** `neutrino` ein. Lassen Sie in der Zonenrichtlinie unter **Policies** **Include** und **All zones** stehen, oder wählen Sie nur Ihre Domain. Geben Sie im Suchfeld `DNS` ein und haken Sie in der Zeile **DNS** **Edit** und in der Zeile **Zone** **Read** an.

   ![Die Zonenrichtlinie, Edit bei DNS und Read bei Zone angehakt und rot markiert](/guide/en/access_cloudflare_11_zone_policy.webp)

1. Klicken Sie auf **Add new policy** und fügen Sie eine Kontorichtlinie hinzu. Lassen Sie **Include** und **All accounts** stehen und geben Sie im Suchfeld `Cloudflare Tunnel` ein. Haken Sie in der Zeile **Cloudflare Tunnel** **Edit** an. Lassen Sie unter **Token expiration** **No expiration** stehen.

   ![Die Kontorichtlinie, Edit bei Cloudflare Tunnel angehakt und rot markiert](/guide/en/access_cloudflare_12_account_policy.webp)

1. Prüfen Sie auf der Seite **Token Summary** die beiden Richtlinien und klicken Sie auf **Create Token**.

   ![Die Seite Token Summary listet die beiden Richtlinien, die Schaltfläche Create Token rot markiert](/guide/en/access_cloudflare_13_summary.webp)

1. Kopieren Sie das angezeigte Token. Die Seite zeigt es nur dieses eine Mal.

## Im Panel einschalten

1. Klicken Sie in der linken Seitenleiste des Panels auf **Externer Zugriff** und dann auf **Externen Zugriff hinzufügen**. Haken Sie **Cloudflare Tunnel** an und klicken Sie unten im Dialog auf **Schließen**.

   ![Die Liste Externen Zugriff hinzufügen, Cloudflare Tunnel rot markiert](/guide/en/access_cloudflare_01_add.webp)

1. Schalten Sie auf der Karte **Cloudflare Tunnel** den Schalter **Aktivieren** ein und klicken Sie auf **Externen Zugriff anwenden**. Unter den Karten erscheinen **Status** und **Einstellungen**. Der Status zeigt **Nicht konfiguriert**.

   ![Der Schalter Aktivieren auf der Karte Cloudflare Tunnel rot markiert](/guide/en/access_cloudflare_02_enable.webp)

1. Fügen Sie das Token unter **API-Token** ein und klicken Sie auf **Cloudflare Tunnel anwenden**. Der Hub prüft das Token bei Cloudflare, speichert es und listet unter **Domain** die Domains, die das Token lesen kann.

   ![Die Zeile API-Token rot markiert, das Token im Bild ist ein Beispiel](/guide/en/access_cloudflare_03_token.webp)

1. Wählen Sie unter **Domain** Ihre Domain und geben Sie unter **Subdomain** einen Namen ein, zum Beispiel `hub`. Darunter erscheint der vollständige Hostname, etwa `hub.example.com`. Klicken Sie erneut auf **Cloudflare Tunnel anwenden**. Der Hub erstellt den Tunnel und den DNS-Eintrag für diesen Hostnamen und verbindet sich dann.

   ![example.com ist gewählt, die Subdomain ist hub, die Schaltfläche Cloudflare Tunnel anwenden rot markiert](/guide/en/access_cloudflare_04_domain.webp)

1. Warten Sie, bis der Status **Verbunden** zeigt. **Adresse für Clients** zeigt `cf://` mit dem Hostnamen, **Verbindungen** zeigt die Rechenzentren von Cloudflare, mit denen cloudflared verbunden ist.

   ![Der Status zeigt Verbunden, die Adresse für Clients ist ein Beispiel](/guide/en/access_cloudflare_05_connected.webp)

Die Status bedeuten Folgendes.

| Status                          | Bedeutung                                                                                                              |
| ------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| **Aus**                         | Die Karte Cloudflare Tunnel ist ausgeschaltet                                                                          |
| **Nicht konfiguriert**          | Es ist noch kein Token gespeichert, oder Domain und Subdomain sind noch nicht gewählt                                  |
| **Tresor gesperrt**             | Der Hub kann das Token nicht lesen                                                                                     |
| **Verbindung wird hergestellt** | cloudflared läuft, hat Cloudflare aber noch nicht erreicht                                                             |
| **Verbunden**                   | cloudflared ist mit mindestens einem Rechenzentrum von Cloudflare verbunden                                            |
| **Token abgelehnt**             | Cloudflare nimmt dieses Token nicht an. Prüfen Sie die drei Berechtigungen des Tokens                                  |
| **Hostname belegt**             | Für diesen Hostnamen gibt es schon einen DNS-Eintrag, den nicht der Hub angelegt hat. Wählen Sie eine andere Subdomain |
| **Fehler**                      | cloudflared läuft nicht mehr                                                                                           |

Der Hub ersetzt keinen DNS-Eintrag, den er nicht selbst angelegt hat. Ein solcher Eintrag kann zu Ihrer Website oder einem anderen Dienst gehören.

## Verbindung prüfen

Beigetretene Geräte erhalten diese Adresse automatisch, sie müssen also nicht erneut beitreten. Klicken Sie im Client in der Zeile des Hubs auf **Details**. Zeigt unter **Pfade** die Zeile Cloudflare den Wert **Handshake abgeschlossen**, funktioniert die Einrichtung.

![Die Pfade in den Details des Clients, die Zeile Cloudflare rot markiert](/guide/en/access_cloudflare_30_client_paths.webp)

## Wartung

- **Hostnamen wechseln:** Wählen Sie eine neue Domain oder Subdomain und klicken Sie auf **Cloudflare Tunnel anwenden**. Der Hub legt den neuen DNS-Eintrag an und löscht danach den alten.
- **Pausieren:** Schalten Sie **Aktivieren** auf der Karte aus. cloudflared stoppt, Tunnel und DNS-Eintrag bleiben erhalten.
- **Nicht mehr nutzen:** Klicken Sie in der Zeile **API-Token** auf **Vergessen** und im Dialog erneut auf **Vergessen**. Der Hub löscht den Tunnel und seinen DNS-Eintrag bei Cloudflare, und Clients, die über Cloudflare verbunden sind, werden getrennt. Das Token selbst löschen Sie auf der Seite **API tokens** bei Cloudflare.
- **Token wechseln:** Klicken Sie in der Zeile **API-Token** auf **Ersetzen**, fügen Sie das neue Token ein und klicken Sie auf **Cloudflare Tunnel anwenden**.

Ein Client, der den Hub nur über Cloudflare Tunnel erreicht, kann sich nach dem Abschalten nicht mehr mit dem Hub verbinden. Er erhält die Adresse erst wieder, nachdem er sich einmal auf einem anderen Weg mit dem Hub verbunden hat.
