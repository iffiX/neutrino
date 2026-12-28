---
description: "Neutrino Hub gibt Apps per Link frei: Die andere Person öffnet VS Code, SiYuan, Ayakaleaf und weitere Apps auf Ihrem Computer im Browser, ohne etwas zu installieren."
---

# App-Freigabe

Die App-Freigabe ist die Funktion, mit der Sie eine Web-App per Link an andere Personen freigeben. Die andere Person öffnet den Link im Browser und nutzt die App auf Ihrem Computer, ohne Software zu installieren.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Die App-Freigabe funktioniert nur für Apps mit Webseite, etwa VSCodium, SiYuan, Gitea oder eine Website, die Sie in einem Container betreiben. Terminals, Dateifreigabe, Remotedesktop, SSH, Port-Einträge, das AI-Gateway und das Panel lassen sich nicht freigeben.

Bevor Sie einen Link erzeugen, machen Sie den Hub von außen erreichbar. Schalten Sie dazu eine dieser Methoden ein: [Eigener frp-Server](/de/access/frps), [SakuraFrp](/de/access/sakurafrp), [OpenFrp](/de/access/openfrp), [ChmlFrp](/de/access/chmlfrp), [SSH-Relay](/de/access/vps), [Direkt](/de/access/direct) oder [DDNS](/de/access/ddns). Ist keine davon eingeschaltet, erzeugt der Hub keinen Link, und das Panel zeigt **Zuerst einen aus dem Internet erreichbaren externen Zugriff einschalten: Direkt, DDNS, frps, SakuraFrp, OpenFrp, ChmlFrp oder SSH-Relay.** NetBird, EasyTier, Tailscale oder Cloudflare Tunnel allein reichen nicht. Welche Methode passt, steht unter [Externer Zugriff: eine Methode wählen](/de/access/ways_in).

## Link erzeugen

Die Schritte nutzen VSCodium, und andere Apps folgen denselben Schritten. Die App muss vorher installiert sein und laufen, wie [Eine App auf einem Rechner installieren](/de/deploy/on_a_machine) beschreibt.

1. Klicken Sie in der linken Seitenleiste des Panels auf **Dienste**. Im Bereich **Apps** steht jede App in einer Zeile, und jede freigebbare App hat rechts **Freigeben**. Klicken Sie in der Zeile der App, die Sie freigeben möchten, auf **Freigeben**.

   ![Die Seite Dienste, Freigeben in der Zeile VSCodium rot markiert](/guide/en/share_web_share_01_services_share.webp)

1. Geben Sie im Dialog unter **Name** einen Namen ein, an dem Sie den Link erkennen; die andere Person sieht diesen Namen nicht. **App** ist bereits ausgewählt. Ein gelber Hinweis nennt, dass die andere Person diese App als Konto lab nutzt.

   Der Hinweis sperrt **Link erzeugen** nicht, und ob Sie den Link senden, entscheiden Sie. Wählen Sie unter **Gültigkeit**, wie lange der Link gilt: **1 Tag**, **7 Tage**, **30 Tage** oder **Bis zum Widerruf**. Standard sind 7 Tage.

   ![Der Freigabedialog, das Feld Name rot markiert, darunter ein gelber Hinweis](/guide/en/share_web_share_02_dialog_name.webp "Namen eingeben")
   ![Das Feld Gültigkeit rot markiert, 7 Tage ist ausgewählt](/guide/en/share_web_share_03_dialog_expires.webp "Gültigkeit wählen")

1. Lassen Sie **Site** auf dem Standardwert `https://share.neutrinohub.net`. Um eine selbst bereitgestellte Freigabeseite zu nutzen, wählen Sie **Andere Site**, wie [Aufgabe von share.neutrinohub.net](#aufgabe-von-share-neutrinohub-net) beschreibt. Klicken Sie dann auf **Link erzeugen**.

   Klicken Sie auf **Kopieren** und senden Sie den Link an die andere Person. Nutzt sie ein Smartphone, kann sie auch den QR-Code unter dem Link scannen.

   ![Der ausgefüllte Dialog, Link erzeugen rot markiert](/guide/en/share_web_share_06_dialog_generate.webp "Auf Link erzeugen klicken")
   ![Der Dialog mit Link und QR-Code, Kopieren rot markiert](/guide/en/share_web_share_07_dialog_link.webp "Auf Kopieren klicken")

1. Klicken Sie nach dem Senden auf **Fertig**, um den Dialog zu schließen.

Der Dialog zeigt den Link nur dieses eine Mal, und der Hub kann ihn danach nicht mehr lesen. Um ihn nach dem Schließen des Dialogs noch jemandem zu senden, widerrufen Sie diesen Link und erzeugen einen neuen. Ein Link funktioniert für beliebig viele Personen und beliebig viele Aufrufe.

**Neuer Link für eine App-Freigabe** oben rechts auf der Seite **Clients** öffnet denselben Dialog. Öffnen Sie ihn dort, wählen Sie die App unter **App**. Die Liste zeigt jede freigebbare App und den Rechner, auf dem sie läuft.

![Die Seite Clients, Neuer Link für eine App-Freigabe rot markiert](/guide/en/share_web_share_08_clients_new.webp "Auf Neuer Link für eine App-Freigabe klicken")
![Die Liste App ist geöffnet, die Zeile VSCodium rot markiert](/guide/en/share_web_share_09_clients_pick_app.webp "App wählen")

## Identität der Besucher

Jede App gibt Besuchern eine andere Identität. Prüfen Sie sie, bevor Sie einen Link erzeugen.

| App                                                                                     | Identität der Besucher             | Einzelheiten                                                                                                         |
| --------------------------------------------------------------------------------------- | ---------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| VS Code, VSCodium, SiYuan, Codeg, CloudCLI, DeepSeek Harness, Kimi Code, CodeBuddy Code | Das Konto, unter dem die App läuft | Es erscheint keine Anmeldeseite, und der Besucher kann in der App alles, was dieses Konto kann                       |
| Hermes WebUI                                                                            | Das Konto hermeswebui              | Es erscheint keine Anmeldeseite, und der Besucher teilt Ihre Unterhaltungen, Ihr Gedächtnis und Ihren Arbeitsbereich |
| AstrBot                                                                                 | Das Verwaltungskonto astrbot       | Es erscheint keine Anmeldeseite, und der Besucher kann Ihre Bots, Plugins und Unterhaltungen ändern                  |
| Ayakaleaf                                                                               | Ein Gastkonto nur für diesen Link  | Der Besucher sieht nur die Projekte, zu denen Sie dieses Konto einladen, siehe [Ayakaleaf](/de/deploy/ayakaleaf)     |
| ComfyUI                                                                                 | Das Konto neutrino_comfyui         | Keine Anmeldeseite; der Besucher teilt Ihren Arbeitsbereich und kann Custom Nodes installieren                       |
| Gitea                                                                                   | Nicht angemeldet                   | Der Besucher sieht die Anmeldeseite von Gitea, und Konten entstehen in Gitea                                         |
| Container, deklarierte Apps                                                             | Nicht angemeldet                   | Die App öffnet sich, wie sie ist; hat sie eine Anmeldeseite, sieht der Besucher diese Seite                          |

VSCodium enthält ein Terminal dieses Kontos, deshalb erreicht ein Besucher jede Datei, die dieses Konto erreicht. Senden Sie solche Links nur an Personen, denen Sie vertrauen.

## Was Besucher sehen

Nach dem Öffnen des Links füllt die App das ganze Fenster, und der Besucher sieht weder den Namen des Hubs noch den des Rechners. Chrome, Firefox und Safari öffnen den Link, auch auf dem Smartphone.

![VSCodium im Browser eines Besuchers](/guide/en/share_web_share_12_visitor_app.webp)

In einem Browser kann immer nur ein Tab eine Freigabe nutzen. Öffnen Sie einen Freigabelink in einem zweiten Tab, zeigt die Seite **In einem anderen Tab ist bereits eine App geöffnet. Es kann nur eine gleichzeitig geöffnet sein.** und die Schaltfläche **Hier verwenden**. Nach einem Klick auf **Hier verwenden** wechselt die App in diesen Tab, und der erste Tab zeigt **Diese App ist jetzt in einem anderen Tab geöffnet.** Wird der genutzte Tab geschlossen oder verlässt er die Seite, öffnet der wartende Tab die App automatisch.

Bevor sich die App öffnet, zeigt die Seite eine einzeilige Meldung. Nur die letzten beiden Bildschirme der Tabelle haben eine Schaltfläche.

| Bildschirm                                                                                                        | Meldung                                                                                              | Ursache                                                                                                                                 | Abhilfe                                                                                      |
| ----------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| ![Ladebildschirm mit VSCodium (lab) wird geöffnet](/guide/en/share_web_share_state_loading.webp)                  | **App-Name wird geöffnet…**                                                                          | Die Seite verbindet sich                                                                                                                | Warten                                                                                       |
| ![Bildschirm bei langsamer Verbindung](/guide/en/share_web_share_state_slow.webp)                                 | **Die Leitung ist langsam, Verbindung läuft noch…**                                                  | Der Weg ist langsam, und nach 10 Sekunden besteht noch keine Verbindung                                                                 | Warten; die Seite verbindet sich weiter                                                      |
| ![Bildschirm Der Hub ist offline](/guide/en/share_web_share_state_offline.webp)                                   | **Der Hub ist offline.**                                                                             | Nach 30 Sekunden besteht noch keine Verbindung. Der Computer mit dem Hub ist aus oder nicht erreichbar, oder diese Freigabe ist beendet | Die Seite versucht es alle 10 Sekunden erneut und zeigt die App, sobald die Verbindung steht |
| ![Bildschirm Die App lässt sich gerade nicht öffnen](/guide/en/share_web_share_state_unavailable.webp)            | **Die App lässt sich gerade nicht öffnen.**                                                          | Der Hub läuft, aber der Rechner der App ist offline, oder die App ist gestoppt                                                          | Sind Rechner und App wieder da, öffnet die Seite die App automatisch                         |
| ![Bildschirm Dieser Link ist nicht mehr gültig](/guide/en/share_web_share_state_ended.webp)                       | **Dieser Link ist nicht mehr gültig.**                                                               | Die Freigabe wurde beendet, während die Seite offen war                                                                                 | Die andere Person bittet Sie um einen neuen Link                                             |
| ![Bildschirm Dieser Link ist unvollständig](/guide/en/share_web_share_state_incomplete.webp)                      | **Dieser Link ist unvollständig.**                                                                   | Beim Kopieren ging ein Teil des Links verloren                                                                                          | Die andere Person kopiert den ganzen Link erneut                                             |
| ![Einführungsbildschirm der Neutrino App-Freigabe](/guide/en/share_web_share_state_intro.webp)                    | **Neutrino App-Freigabe**                                                                            | Die andere Person hat die Adresse der Site ohne den Rest des Links geöffnet                                                             | Die andere Person nutzt den vollständigen Link                                               |
| ![Bildschirm im zweiten Tab mit der Schaltfläche Hier verwenden](/guide/en/share_web_share_state_second_tab.webp) | **In einem anderen Tab ist bereits eine App geöffnet. Es kann nur eine gleichzeitig geöffnet sein.** | Ein anderer Tab im selben Browser nutzt eine Freigabe                                                                                   | Die andere Person klickt auf **Hier verwenden** oder schließt diesen Tab                     |
| ![Der erste Tab, nachdem die App in einen anderen Tab gewechselt ist](/guide/en/share_web_share_state_moved.webp) | **Diese App ist jetzt in einem anderen Tab geöffnet.**                                               | Die andere Person hat in einem anderen Tab auf **Hier verwenden** geklickt                                                              | Um zu diesem Tab zurückzukehren, klickt die andere Person auf **Hier verwenden**             |

## Aufgabe von share.neutrinohub.net

Diese Website sieht die Inhalte zwischen Ihnen und dem Besucher nicht. Sie liefert nur einen statischen Client unter 40 KB aus, die Freigabeseite, die der Browser des Besuchers lädt. Auf der Website läuft kein Programm, und sie speichert keine Daten.

Nach dem Laden verbindet sich der Browser des Besuchers direkt mit Ihrem Hub und mit keinem anderen Server von Neutrino Hub. Jede Verbindung ist verschlüsselt, mit dem Browser des Besuchers und Ihrem Hub an den beiden Enden. Das gilt auch über frp-Knoten oder das SSH-Relay: Weder diese Wege noch diese Website sehen die Inhalte.

Die Adresse des Hubs und die Angaben zur Freigabe stehen im Teil des Links hinter `#`. Browser senden diesen Teil nicht an die Website, deshalb erfährt die Website nicht, wessen App ein Besucher öffnet.

Möchten Sie nicht von dieser Website abhängen, stellen Sie die Freigabeseite selbst bereit:

1. Führen Sie im Code-Repository von Neutrino Hub das Paketskript aus. Das Skript legt die Seite in einem Ordner ab und läuft ohne Internetverbindung.

   ```bash
   python3 packaging/build/build_share_page.py --output-dir dist/share_page/
   ```

1. Stellen Sie diesen Ordner auf einer beliebigen statischen HTTPS-Website bereit. Das Stammverzeichnis der Website ist die Freigabeseite, und Links haben die Form `https://<your-site>/#…`. Cloudflare Pages und EdgeOne Pages funktionieren ohne Änderung, denn der Ordner enthält bereits ihre Einstellungsdateien. Auf jeder anderen Website richten Sie die folgenden Regeln selbst ein:

   - Die Datei `/__neutrino/sw.js` muss den Antwort-Header `Service-Worker-Allowed: /` haben.
   - Jede Adresse ohne passende Datei liefert `index.html`.

1. Wählen Sie beim späteren Erzeugen eines Links unter **Site** den Eintrag **Andere Site** und geben Sie im Feld darunter die Adresse Ihrer Website ein. Die Adresse muss mit `https://` beginnen.

   ![Die Liste Site, die Zeile Andere Site rot markiert](/guide/en/share_web_share_04_dialog_site.webp "Andere Site wählen")
   ![Unter Site ist Andere Site gewählt, das Adressfeld rot markiert](/guide/en/share_web_share_05_dialog_other_site.webp "Adresse der Website eingeben")

## Adresse im Link

Jeder Link enthält eine Adresse, die beim Erzeugen des Links festgelegt wird. Der Hub nimmt die erste eingeschaltete Methode in dieser Reihenfolge: öffentliche Adresse von Direkt, DDNS, Eigener frp-Server, SakuraFrp, OpenFrp, ChmlFrp, SSH-Relay. Ist keine davon eingeschaltet oder nur NetBird, EasyTier, Tailscale oder Cloudflare Tunnel, erzeugt der Hub keinen Link.

Ein älterer Link enthält nur die Adresse vom Zeitpunkt seiner Erzeugung. Er kann keine später eingeschaltete Methode nutzen und funktioniert nicht mehr, wenn sich die öffentliche Adresse ändert. Erzeugen Sie in beiden Fällen einen neuen Link.

## Anzeigen und widerrufen

Der Bereich **App-Freigaben** unten auf der Seite **Clients** listet jede Freigabe. Jede Freigabe hat eine Zeile mit Name, App und Rechner, Ablaufzeit, Status, Anzahl online und **Widerrufen**. **1 online** heißt, dass gerade eine Seite die Freigabe geöffnet hat. Das Panel zeigt nur die Anzahl online und führt keine Liste der Besucher.

![Der Bereich App-Freigaben mit einer Freigabe, die aktiv und 1 online zeigt](/guide/en/share_web_share_13_list_online.webp)

Die Status bedeuten:

| Status               | Bedeutung                                                                                                   |
| -------------------- | ----------------------------------------------------------------------------------------------------------- |
| **aktiv**            | Besucher können den Link öffnen                                                                             |
| **wird vorbereitet** | Der Rechner legt das Gastkonto an; das gibt es nur bei Ayakaleaf                                            |
| **nicht verfügbar**  | Der Rechner ist offline oder die App gestoppt; sind Rechner und App wieder da, funktioniert der Link wieder |
| **fehlgeschlagen**   | Das Gastkonto ließ sich nicht anlegen, und der Grund steht unter der Zeile                                  |

![Nach dem Stoppen der App zeigt diese Zeile nicht verfügbar](/guide/en/share_web_share_15_list_unavailable.webp)

So beenden Sie eine Freigabe vorzeitig:

1. Klicken Sie in ihrer Zeile auf **Widerrufen**.

   ![Eine Zeile unter App-Freigaben, Widerrufen rot markiert](/guide/en/share_web_share_16_revoke.webp)

1. Der Dialog nennt, dass jede geöffnete Seite geschlossen wird. Klicken Sie zum Bestätigen auf **Widerrufen**.

   ![Der Dialog zum Widerrufen, Widerrufen rot markiert](/guide/en/share_web_share_17_revoke_dialog.webp)

Die Seite des Besuchers zeigt sofort **Dieser Link ist nicht mehr gültig.**, und die Zeile verschwindet aus dem Panel. Läuft eine Freigabe ab, trennt der Hub ihren Link innerhalb einer Minute, und auch ihre Zeile verschwindet.

Auch diese Aktionen beenden eine Freigabe: die App deinstallieren, den Rechner entfernen und eine deklarierte App löschen. Das Wiederherstellen einer Sicherung beendet jede Freigabe, und sein Dialog nennt das. Das Stoppen der App allein beendet keine Freigabe.

Öffnet sich ein Link nicht, lesen Sie [Fehlerbehebung](/de/reference/troubleshooting).
