---
description: "Neutrino Hub schreibt die wechselnde Adresse Ihres Anschlusses in Ihre Domain bei Cloudflare, Alibaba Cloud, DNSPod oder Hurricane Electric, und Ihre Geräte erreichen den Rechner zu Hause über den Namen."
---

# DDNS

DDNS ist die Methode des externen Zugriffs, die den Hub über einen Domainnamen erreicht. Der Hub schreibt seine öffentliche Adresse in den A-Eintrag und den AAAA-Eintrag des Namens und aktualisiert sie, wenn sich die Adresse ändert.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

Der Hub unterstützt vier DNS-Dienstanbieter: Cloudflare, Alibaba Cloud DNS, Tencent Cloud DNSPod und Hurricane Electric. Die Geräte verbinden sich direkt mit dem Hub, und Besucher von außen können Freigabelinks öffnen.

## Voraussetzungen

- Ihr Breitbandanschluss hat eine öffentliche Adresse, fest oder wechselnd. Wie Sie das prüfen, zeigt [Direkt](/de/access/direct).
- Ihr Router leitet einen seiner Ports, den öffentlichen Port, an den Verbindungsport des Hubs weiter. Der Verbindungsport steht auf der Seite **Netzwerk** im Abschnitt **Ports**, standardmäßig 8443, und auch der öffentliche Port ist meist 8443. Die Seite Direkt beschreibt die Einrichtung.
- Einer der vier Dienstanbieter verwaltet das DNS Ihrer Domain. Der Hub schreibt einen Namen, etwa `home.example.com`, und unter diesem Namen steht kein CNAME-Eintrag.

## DDNS im Panel einschalten

1. Klicken Sie in der linken Seitenleiste des Panels auf **Externer Zugriff** und auf **Externen Zugriff hinzufügen**. Haken Sie **DDNS** an und klicken Sie unten im Fenster auf **Schließen**.

   ![Die Liste Externen Zugriff hinzufügen, DDNS rot markiert](/guide/en/access_ddns_01_add.webp)

1. Schalten Sie auf der Karte **DDNS** den Schalter **Aktivieren** ein und klicken Sie auf **Externen Zugriff anwenden**.

   ![Der Schalter Aktivieren der Karte DDNS rot markiert](/guide/en/access_ddns_02_enable.webp)

1. Unter den Karten erscheinen die Abschnitte **Status** und **Einstellungen**, und der Status lautet **Nicht konfiguriert**.

   ![Der Abschnitt Status zeigt Nicht konfiguriert](/guide/en/access_ddns_03_status.webp)

## Schlüssel des Dienstanbieters holen

Wählen Sie unter **Einstellungen** bei **Dienstanbieter** das Unternehmen, das das DNS Ihrer Domain betreibt. Folgen Sie dann seinem Unterabschnitt, um einen Schlüssel zu erhalten.

![Die Liste Dienstanbieter, ihre vier Einträge rot markiert](/guide/en/access_ddns_10_provider.webp)

### Cloudflare

Cloudflare verwendet ein API-Token mit zwei Berechtigungen: Zone / DNS / Edit und Zone / Zone / Read.

1. Melden Sie sich bei [Cloudflare](https://dash.cloudflare.com/) an und öffnen Sie Ihre Benutzereinstellungen. Klicken Sie unter **API credentials** auf **API tokens** und dann auf **Create token**.

   ![Die Seite API tokens, Create token rot markiert](/guide/en/access_ddns_30_cloudflare_tokens.webp)

1. Geben Sie unter **Token name** `neutrino` ein. Lassen Sie unter **Policies** **Include** und **All zones** stehen oder wählen Sie Ihre Domain. Suchen Sie nach `DNS` und haken Sie in der Zeile **DNS** **Edit** und in der Zeile **Zone** **Read** an.

   ![Die Berechtigungsliste, Edit bei DNS und Read bei Zone angehakt und rot markiert](/guide/en/access_ddns_31_cloudflare_permissions.webp)

1. Erstellen Sie das Token mit der Schaltfläche unten auf der Seite und kopieren Sie das angezeigte Token. Cloudflare zeigt es nur auf dieser Seite.

1. Wählen Sie im Panel unter **Dienstanbieter** **Cloudflare** und fügen Sie das Token unter **API-Token** ein.

   ![Dienstanbieter ist Cloudflare, die Zeile API-Token rot markiert](/guide/en/access_ddns_19_cloudflare.webp)

### Alibaba Cloud DNS

Alibaba Cloud verwendet den AccessKey eines RAM-Benutzers mit der Richtlinie AliyunDNSFullAccess.

1. Öffnen Sie in der Konsole von Alibaba Cloud unter **云解析 DNS** (Cloud DNS) den Bereich **公网权威解析** (öffentliches autoritatives DNS). Fehlt Ihre Domain in der Liste, klicken Sie auf **添加域名** (Domain hinzufügen).

   ![Die Liste von Cloud DNS, die Schaltfläche Domain hinzufügen rot markiert](/guide/zh/access_ddns_20_add_domain.webp)

1. Geben Sie die Domain ein, stellen Sie **绑定实例** (Instanz) auf **免费版** (kostenlos) und klicken Sie auf **确定** (OK). Bei einer anderswo registrierten Domain stellen Sie die Nameserver auf die Server um, die Alibaba Cloud nennt.

   ![Die kostenlose Instanz rot markiert](/guide/zh/access_ddns_21_free_plan.webp "Kostenlos wählen")
   ![Die Schaltfläche OK rot markiert](/guide/zh/access_ddns_22_domain_confirm.webp "Auf OK klicken")

1. Öffnen Sie unter **RAM 访问控制** (RAM) die Seite **用户** (Benutzer) und klicken Sie auf **创建用户** (Benutzer erstellen).

   ![Die Benutzerseite von RAM, die Schaltfläche Benutzer erstellen rot markiert](/guide/zh/access_ddns_23_ram_users.webp)

1. Geben Sie als Anmeldenamen `neutrino-ddns` ein und haken Sie **使用永久 AccessKey 访问** (Zugriff mit dauerhaftem AccessKey) und **我确认必须创建 AccessKey** (Bestätigen, dass ein AccessKey nötig ist) an. Klicken Sie auf **确定** (OK) und geben Sie den Code ein, den Ihr Smartphone erhält.

   ![Das Formular zum Erstellen eines Benutzers, die Schaltfläche OK rot markiert](/guide/zh/access_ddns_24_create_user.webp)

1. Kopieren Sie **AccessKey ID** und **AccessKey Secret** von der Ergebnisseite. Nach dem Verlassen der Seite lässt sich das Secret nicht mehr anzeigen.

   ![Die Ergebnisseite, beide Schlüssel abgedeckt](/guide/zh/access_ddns_25_accesskey.webp)

1. Klicken Sie auf der Seite **用户** (Benutzer) in der Zeile `neutrino-ddns` auf **新增授权** (Berechtigung erteilen).

   ![Die Benutzerliste, Berechtigung erteilen rot markiert](/guide/zh/access_ddns_26_grant.webp)

1. Suchen Sie unter **权限策略** (Richtlinien) nach `AliyunDNSFullAccess`, haken Sie die Richtlinie an und klicken Sie auf **确认新增授权** (Bestätigen).

   ![AliyunDNSFullAccess angehakt](/guide/zh/access_ddns_27_policy.webp "Die Richtlinie anhaken")
   ![Die Schaltfläche Bestätigen rot markiert](/guide/zh/access_ddns_28_confirm_grant.webp "Auf Bestätigen klicken")

1. Wählen Sie im Panel unter **Dienstanbieter** **Alibaba Cloud DNS** und geben Sie **AccessKey ID** und **AccessKey Secret** ein.

   ![Dienstanbieter ist Alibaba Cloud DNS, die Zeile AccessKey ID rot markiert](/guide/en/access_ddns_29_aliyun.webp)

### Tencent Cloud DNSPod

DNSPod verwendet SecretId und SecretKey eines CAM-Unterbenutzers mit QcloudDNSPodFullAccess. Ihre Domain muss bereits in DNSPod stehen.

1. Öffnen Sie in der Konsole von Tencent Cloud unter **访问管理** (CAM) die Benutzerliste, klicken Sie auf **新建用户** (Benutzer erstellen) und dann auf **快速创建** (Schnell erstellen).

   ![Die Seite Benutzer erstellen, Schnell erstellen rot markiert](/guide/zh/access_ddns_30_quick_create.webp)

1. Geben Sie als Benutzernamen `neutrino-ddns` ein und wählen Sie den programmatischen Zugriff. Behalten Sie QcloudDNSPodFullAccess als einzige Richtlinie und klicken Sie auf **创建用户** (Benutzer erstellen).

1. Kopieren Sie auf der Seite **成功新建用户** (Benutzer erstellt) die **SecretId**, klicken Sie auf **显示** (Anzeigen) und kopieren Sie den SecretKey. Der SecretKey erscheint nur beim Erstellen.

   ![Der erstellte Benutzer, SecretId und SecretKey abgedeckt](/guide/zh/access_ddns_31_created.webp)

1. Wählen Sie im Panel unter **Dienstanbieter** **Tencent Cloud DNSPod** und geben Sie **SecretId** und **SecretKey** ein.

   ![Dienstanbieter ist Tencent Cloud DNSPod, die Zeile SecretId rot markiert](/guide/en/access_ddns_39_dnspod.webp)

### Hurricane Electric

Hurricane Electric betreibt unter dns.he.net ein kostenloses DNS ohne Schnittstelle zum Auflisten von Domains. Sie legen den Eintrag dort an und geben dem Panel dann seinen vollständigen Namen und seinen DDNS-Schlüssel.

1. Melden Sie sich bei [dns.he.net](https://dns.he.net/) an und klicken Sie auf **Add a new domain**. Stellen Sie bei Ihrem Registrar die Nameserver der Domain auf ns1.he.net bis ns5.he.net um.

   ![Die Startseite von Hurricane Electric, Add a new domain rot markiert](/guide/zh/access_ddns_40_add_domain.webp)

1. Geben Sie unter **Domain Name** die Domain oder eine an Hurricane Electric delegierte Subdomain ein und klicken Sie auf **Add Domain!**.

   ![Die Domain ist eingetragen, Add Domain! rot markiert](/guide/zh/access_ddns_41_domain_name.webp)

1. Klicken Sie in der Zeile der Domain auf das Bearbeiten-Symbol und dann auf **New A**.

   ![Das Bearbeiten-Symbol rot markiert](/guide/zh/access_ddns_42_edit_zone.webp "Auf das Bearbeiten-Symbol klicken")
   ![New A rot markiert](/guide/zh/access_ddns_43_new_a.webp "Auf New A klicken")

1. Geben Sie unter **Name** den vollständigen Namen ein, etwa `home.hetest.neutrinohub.net`, und unter **IPv4 Address** `192.0.2.1`; der Hub ersetzt diese Adresse. Haken Sie **Enable entry for dynamic dns** an und klicken Sie auf **Submit**. Für einen AAAA-Eintrag wiederholen Sie das mit **New AAAA** unter demselben Namen.

   ![Das Formular des A-Eintrags, das Kästchen für dynamisches DNS rot markiert](/guide/zh/access_ddns_44_a_record.webp)

1. Klicken Sie in der Spalte **DDNS** des Eintrags auf das Aktualisieren-Symbol, dann auf **Generate a key**. Kopieren Sie den Schlüssel und klicken Sie auf **Submit**.

   ![Das DDNS-Symbol rot markiert](/guide/zh/access_ddns_45_ddns_key.webp "Auf das DDNS-Symbol klicken")
   ![Generate a key rot markiert](/guide/zh/access_ddns_46_generate_key.webp "Auf Generate a key klicken")
   ![Der Schlüssel abgedeckt, Submit rot markiert](/guide/zh/access_ddns_47_key_submit.webp "Schlüssel kopieren, dann auf Submit klicken")

1. Wählen Sie im Panel unter **Dienstanbieter** **Hurricane Electric** und fügen Sie den Schlüssel unter **DDNS-Schlüssel** ein. Geben Sie unter **Hostname** den vollständigen Namen des Eintrags ein.

   ![Dienstanbieter ist Hurricane Electric, die Zeile Hostname rot markiert](/guide/en/access_ddns_49_he.webp)

## Namen wählen und anwenden

1. Bei Cloudflare, Alibaba Cloud DNS und Tencent Cloud DNSPod klicken Sie auf **DDNS anwenden**, um den Schlüssel zu speichern. **Domain** listet dann die Domains, die der Schlüssel verwaltet. Wählen Sie Ihre Domain und geben Sie unter **Subdomain** einen Namen ein, etwa `home`; darunter erscheint **Vollständiger Hostname**. Ein `@` unter **Subdomain** steht für die Domain selbst.

   ![Die Liste Domain, example.com rot markiert](/guide/en/access_ddns_50_zone.webp)

1. Geben Sie unter **Öffentlicher Port** den Port ein, den der Router weiterleitet, standardmäßig 8443. Hat der Computer mit dem Hub keine öffentliche IPv6-Adresse, schalten Sie **IPv6 aktualisieren (AAAA-Eintrag)** aus. Klicken Sie auf **DDNS anwenden**.

   ![Die ausgefüllten Einstellungen, DDNS anwenden rot markiert](/guide/en/access_ddns_52_apply.webp)

1. Der Status lautet **Wird aktualisiert** und dann **Aktualisiert**. **Aktuelle IPv4** und **Aktuelle IPv6** sind die Adressen in den Einträgen.

   ![Der Status zeigt Aktualisiert, mit beiden Adressen und der Adresse für Clients](/guide/en/access_ddns_53_updated.webp)

Zeigt **Domain** statt einer Liste einen Satz zu einer Berechtigung, kann der Schlüssel die Domainliste nicht lesen. Geben Sie dem Schlüssel diese Berechtigung und klicken Sie erneut auf **DDNS anwenden**.

| Status                            | Bedeutung                                                                                |
| --------------------------------- | ---------------------------------------------------------------------------------------- |
| **Nicht konfiguriert**            | Schlüssel, Domain, Subdomain oder Hostname fehlen, oder beide Schalter sind aus          |
| **Tresor gesperrt**               | Der Hub kann den gespeicherten Schlüssel nicht lesen                                     |
| **Wird aktualisiert**             | Die erste Aktualisierung nach einer Änderung ist noch nicht abgeschlossen                |
| **Aktualisiert**                  | Die Einträge enthalten die aktuelle Adresse des Hubs                                     |
| **Aktualisierung fehlgeschlagen** | Der Dienstanbieter hat die Einträge nicht geschrieben; sein Grund steht unter dem Status |

Den Grund einer fehlgeschlagenen Aktualisierung schlagen Sie unter [Fehlerbehebung](/de/reference/troubleshooting) nach.

## Verbindung prüfen

Beigetretene Geräte übernehmen den Namen automatisch. Schalten Sie auf einem Smartphone das WLAN aus und öffnen Sie den Client. Tippen Sie in der Zeile des Hubs auf **Details**. DDNS funktioniert, wenn seine Zeile unter **Pfade** **Handshake abgeschlossen** zeigt.

![Pfade in den Details des Clients, die Zeile DDNS rot markiert](/guide/en/access_ddns_60_client_paths.webp)

## Wartung

- **Adressänderungen:** Der Hub schreibt eine neue Adresse innerhalb von 5 Minuten in die Einträge.
- **Verbindungsport ändern:** Ändern Sie ihn auf der Seite **Netzwerk** und passen Sie danach die Weiterleitung am Router an.
- **Pausieren:** Schalten Sie **Aktivieren** auf der Karte aus und klicken Sie auf **Externen Zugriff anwenden**. Die Einstellungen bleiben erhalten.
- **Schlüssel ersetzen:** Klicken Sie in der Zeile des Schlüssels auf **Ersetzen**, oder löschen Sie ihn mit **Vergessen**. Ohne Schlüssel aktualisiert der Hub die Einträge nicht mehr.
- **Den Namen nicht mehr nutzen:** Wenn Sie DDNS ausschalten oder den Schlüssel vergessen, bleiben die Einträge beim Dienstanbieter stehen. Löschen Sie sie in dessen Konsole.
