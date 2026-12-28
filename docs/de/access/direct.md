---
description: "Neutrino Hub unterstützt Direkt: Hat Ihr Anschluss eine öffentliche Adresse, verbinden sich Smartphone und Laptop direkt mit dem Hub zu Hause, ohne Server eines Drittanbieters und ohne Kontoregistrierung."
---

# Direkt

Bei Direkt verbinden sich Geräte über eine öffentliche Adresse mit dem Hub. Dabei ist kein Server eines Drittanbieters beteiligt, und Sie brauchen kein Konto. Hat Ihr Internetanschluss eine öffentliche Adresse, können Sie Direkt nutzen.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.2" />

## Öffentliche Adresse prüfen

Öffnen Sie die Verwaltungsseite Ihres Routers und lesen Sie die angezeigte WAN-Adresse ab. Rufen Sie dann eine Website auf, die Ihre öffentliche Adresse anzeigt. Stimmen beide überein, haben Sie eine öffentliche Adresse. Unterscheiden sie sich oder beginnt die WAN-Adresse mit `100.64` bis `100.127`, haben Sie keine öffentliche Adresse; wählen Sie dann eine andere Methode, siehe [Externer Zugriff: eine Methode wählen](/de/access/ways_in).

Direkt funktioniert auch in diesen Fällen:

- Dieser Computer hat eine öffentliche IPv6-Adresse. Überspringen Sie die Portweiterleitung. Nach dem Einschalten von Direkt nimmt der Hub diese Adresse in die Adressliste der Clients auf.
- Geräte erreichen diesen Computer direkt, zum Beispiel aus einem anderen Adressbereich desselben Campusnetzes.

## Direkt einschalten

1. Richten Sie auf der Verwaltungsseite des Routers eine Portweiterleitung ein: von einem externen Port auf den Verbindungsport dieses Computers. Den Verbindungsport finden Sie auf der Seite **Netzwerk** des Panels im Abschnitt **Ports**, standardmäßig 8443. Die Menüs der Router unterscheiden sich; meist heißt die Funktion Portweiterleitung oder virtueller Server. Hat der Computer selbst eine öffentliche Adresse, entfällt dieser Schritt.

   ![Clients und Besucher aus anderen Netzen erreichen die öffentliche Adresse des Routers auf Port 8443, der Router leitet an den Verbindungsport 8443 des Computers mit dem Hub weiter](/guide/zh/access_direct_port_forward.svg)

1. Klicken Sie in der linken Seitenleiste des Panels auf **Externer Zugriff**. Fehlt die Karte **Direkt**, klicken Sie auf **Externen Zugriff hinzufügen**. Haken Sie **Direkt** an und klicken Sie auf **Schließen**, siehe [Externer Zugriff: eine Methode wählen](/de/access/ways_in#externen-zugriff-einschalten).

1. Schalten Sie den Schalter der Karte **Direkt** ein und klicken Sie auf **Externen Zugriff anwenden**. Die Karte zeigt **aktiv**, und darunter erscheinen die Einstellungen.

   ![Der Schalter der Karte Direkt rot markiert](/guide/en/access_direct_01_switch.webp "Schalter einschalten")
   ![Der Schalter ist eingeschaltet, die Schaltfläche Externen Zugriff anwenden rot markiert](/guide/en/access_direct_02_apply.webp "Auf Externen Zugriff anwenden klicken")

1. Geben Sie unter **Externe Adresse** die Adresse ein, mit der Clients diesen Hub von außen erreichen. Das ist etwa die öffentliche IP des Routers oder ein Name von [DDNS](/de/access/ddns). Um Freigabelinks an Besucher in anderen Netzen zu senden, müssen Sie das Feld ausfüllen. Bleibt es leer, nutzen Clients nur die Adressen auf den Schnittstellen des Hubs.

   Geben Sie unter **Externer Port** den Port ein, den der Router an diesen Hub weiterleitet, standardmäßig 8443. Klicken Sie dann auf **Direkt anwenden**.

   ![Die Einstellungen von Direkt, das Eingabefeld Externe Adresse rot markiert](/guide/en/access_direct_03_settings.webp "Externe Adresse eingeben")
   ![Externe Adresse ist eingetragen, die Schaltfläche Direkt anwenden rot markiert](/guide/en/access_direct_04_filled.webp "Auf Direkt anwenden klicken")

Lassen Sie **Adressen für Clients** unverändert; dort stehen nur die Adressen, die Geräte verwenden. Zeigt das Feld **Keine aktivierte Schnittstelle hat eine Adresse.**, hat keine Schnittstelle dieses Computers eine Adresse. Steht dort, dass jede Schnittstelle bereits freigegeben ist, nehmen diese Adressen bereits Verbindungen an, und Sie können **Externe Adresse** trotzdem ausfüllen.

## Verbindung prüfen

Beigetretene Geräte erhalten die neue Adresse automatisch, Sie lassen sie also nicht erneut beitreten. Schalten Sie am Smartphone das WLAN aus und öffnen Sie den Client über das Mobilfunknetz. Zeigt die Zeile des Hubs **Verbunden · Direkt**, funktioniert die Einrichtung.

![Die Zeile des Hubs zeigt Verbunden und Direkt](/guide/en/access_direct_09_client_connected.webp)

## Hinweise

Direkt öffnet nur den Verbindungsport, und das Panel bleibt für andere Netze geschlossen. Eine Verbindung ohne Ihren Link oder QR-Code erhält keine Daten. Möchten Sie das Panel von außen öffnen, nutzen Sie im Client in der Zeile des Hubs **Panel**.

Ein Freigabelink legt beim Erzeugen eine Adresse fest. Ändert sich die Adresse, öffnen sich alte Links nicht mehr, und Sie geben die App erneut frei.

Wenn Sie den Verbindungsport auf der Seite **Netzwerk** ändern, passen Sie auch die Weiterleitung im Router und **Externer Port** an.

Brauchen Sie Direkt nicht mehr, schalten Sie **Aktivieren** auf der Karte aus und klicken Sie auf **Externen Zugriff anwenden**.
