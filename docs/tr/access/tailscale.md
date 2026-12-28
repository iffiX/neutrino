---
description: "Neutrino Hub, Tailscale bağlantısını sizin için kurar. Genel IP adresiniz olmasa da telefonunuz ve dizüstü bilgisayarınız dışarıdayken eve ulaşır. Panelde tek bir OAuth istemcisi yeterlidir."
---

# Tailscale

Tailscale bir sanal ağ hizmetidir. Bu ağın adı tailnet'tir. Hub, Tailscale konsolunda oluşturduğunuz bir OAuth istemcisiyle tailnet'e katılır. İstemciler de hub'ın tailnet'teki adresine bağlanır.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| Ücretsiz hesabın kotası | Değer                                               |
| ----------------------- | --------------------------------------------------- |
| Kullanıcılar            | En fazla 6                                          |
| Etiketli cihazlar       | En fazla 50, hub ve her istemci birer cihaz sayılır |
| Kullanım                | Yalnızca ticari olmayan kullanım                    |
| Okuma tarihi            | 2026-12-24; esas kaynak Tailscale web sitesidir     |

Başlamadan önce cihazı [hub'a katın](/tr/access/join) ve bu cihazın **Sanal ağ** iznini açın ([İstemciler](/tr/hub/clients) sayfasına bakın). İstemciler için Tailscale hesabı gerekmez.

Yalnızca Tailscale açıkken hub [uygulama paylaşımı](/tr/share/web_share) bağlantısı oluşturmaz. Bir cihaz aynı anda [NetBird](/tr/access/netbird), [EasyTier](/tr/access/easytier) ve Tailscale içinden yalnızca birini kullanır. iPhone'da Tailscale'in kendi uygulamasını kurmanız gerekir ([iOS uygulaması](/tr/access/ios) sayfasına bakın).

## İlkeye etiket ekleme

Hub ve her istemci tailnet'e bir etiketle katılır. Bu sayfada `tag:neutrino` kullanılır. Etiketin önce tailnet'in ilke dosyasına yazılması gerekir.

1. [Tailscale](https://login.tailscale.com/) sitesini açın, kaydolun, oturum açın ve konsola girin.

1. Sol kenar çubuğunda **Access controls** öğesine, ardından **JSON editor** öğesine tıklayın. İlk satırdaki `{` karakterinin altına şu satırı ekleyin, ardından **Save** düğmesine tıklayın.

   ```json
   "tagOwners": {"tag:neutrino": ["autogroup:admin"]},
   ```

   ![JSON editor, yeni eklenen tagOwners satırı ve Save düğmesi kırmızıyla işaretli](/guide/en/access_tailscale_10_policy.webp)

   Dosyada zaten `tagOwners` varsa ikincisini eklemeyin. Mevcut `tagOwners` içine şu öğeyi ekleyin.

   ```json
   "tag:neutrino": ["autogroup:admin"]
   ```

## OAuth istemcisi oluşturma

1. Sol kenar çubuğunda **Settings** öğesine, ardından **Trust credentials** öğesine tıklayın. Sonra **+ Credential** düğmesine tıklayın.

   ![Trust credentials sayfası, Credential düğmesi kırmızıyla işaretli](/guide/en/access_tailscale_11_trust.webp)

1. **OAuth** seçeneğini seçin. **Description** alanına bir ad girin, örneğin `neutrino`. Ardından **Continue** düğmesine tıklayın.

   ![New credential sayfası, OAuth ve Continue kırmızıyla işaretli](/guide/en/access_tailscale_12_new.webp)

1. **Keys** altında **Auth Keys** satırını bulun ve **Write** kutusunu işaretleyin. Altındaki **Tags** listesinde `tag:neutrino` etiketini seçin. Başka hiçbir izni işaretlemeyin.

   ![Auth Keys için Write işaretli, Tags listesinde tag:neutrino seçili](/guide/en/access_tailscale_13_scope.webp)

1. Sayfanın altındaki **Generate credential** düğmesine tıklayın.

   ![Generate credential düğmesi kırmızıyla işaretli](/guide/en/access_tailscale_14_generate.webp)

1. İletişim kutusu **Client ID** ve **Client secret** değerlerini gösterir. İkisini de kopyalayın, çünkü gizli anahtar yalnızca bu kez tam olarak gösterilir. Ardından **Done** düğmesine tıklayın.

   ![Credential created iletişim kutusu, istemci kimliği ve gizli anahtar karartılmış](/guide/en/access_tailscale_15_created.webp)

## Hub'ı tailnet'e katma

1. Panelin sol kenar çubuğunda **Dış erişim** sayfasını seçin. **Dış erişim ekle** düğmesine tıklayın, **Tailscale** kutusunu işaretleyin, ardından iletişim kutusunun altındaki **Kapat** düğmesine tıklayın.

   ![Dış erişim ekle listesi, Tailscale kırmızıyla işaretli](/guide/en/access_tailscale_01_add.webp)

1. **Tailscale** kartındaki **Etkinleştir** anahtarını açın, ardından **Dış erişimi uygula** düğmesine tıklayın. **Ayarlar** bölümü belirir.

   ![Tailscale kartının Etkinleştir anahtarı kırmızıyla işaretli](/guide/en/access_tailscale_02_enable.webp)

1. **Ayarlar** bölümünde **İstemci kimliği** alanına Client ID değerini, **Etiket** alanına `tag:neutrino` değerini, **İstemci gizli anahtarı** alanına Client secret değerini girin. Ardından **OAuth istemcisini kaydet** düğmesine tıklayın. Hub istemciyi Tailscale ile doğrular ve kaydeder. Ardından tailnet'e katılır.

   ![Doldurulmuş ayarlar, OAuth istemcisini kaydet düğmesi kırmızıyla işaretli, resimdeki değerler örnektir](/guide/en/access_tailscale_03_oauth.webp)

1. **Tailscale** başlığının yanında **bağlı** görünmesini bekleyin. **Topoloji** bölümü hub'ı, tailnet'teki cihazları ve yerel ağı gösterir.

   ![Tailscale bağlı görünüyor, topolojide iki cihaz bağlı](/guide/en/access_tailscale_04_connected.webp)

Durumların anlamları şunlardır:

| Durum                               | Anlamı                                                                        |
| ----------------------------------- | ----------------------------------------------------------------------------- |
| **bağlı değil**                     | Tailscale kartı kapalı                                                        |
| **katılmadı**                       | Hub henüz tailnet'e katılmadı ve hub'da tam bir OAuth istemcisi kayıtlı değil |
| **Kasa kilitli**                    | Hub istemci gizli anahtarını okuyamıyor                                       |
| **bağlanıyor**                      | Hub katılıyor ve henüz adres almadı                                           |
| **bağlı**                           | Hub tailnet'e katıldı                                                         |
| **OAuth istemcisi reddedildi**      | Tailscale bu istemci kimliğini veya gizli anahtarı kabul etmiyor              |
| **Etikete izin verilmiyor**         | Bu OAuth istemcisi girilen etiketi atayamıyor                                 |
| **Denetim sunucusuna ulaşılamıyor** | Hub Tailscale'e bağlanamıyor                                                  |

**Etikete izin verilmiyor** görünürse etiketin üç yerde aynı olduğunu kontrol edin: ilke dosyası, OAuth istemcisinin **Tags** listesi ve paneldeki **Etiket** alanı.

## İstemciyi bağlama

İstemcide anahtar girmeniz gerekmez. Bir istemci Tailscale'i ilk kez kullandığında hub, OAuth istemcisiyle onun için tek kullanımlık bir anahtar oluşturur.

İstemcinin **Hub'lar** sayfasını açın. Hub satırının altında **Sanal ağ Tailscale · Kullanılmıyor** yazar. Satırdaki **Yapılandır** düğmesine tıklayın.

**Sanal ağ** altında **Kullan** anahtarını açın, ardından **Kaydet** düğmesine tıklayın. Android'de ilk bağlantıda sistem bir bağlantı isteği iletişim kutusu açar. **Tamam** düğmesine dokunun.

![Yapılandır penceresi, Sanal ağ altındaki Kullan anahtarı kırmızıyla işaretli](/guide/en/access_tailscale_08_client_connect.webp "Kullan anahtarını açın")
![Hub satırında Bağlı · Tailscale, altında Tailscale sanal ağı bağlı ve adres görünüyor](/guide/en/access_tailscale_09_client_connected.webp "Bağlı yazar")

Sanal ağ satırında **Bağlı** ve bir adres görünüyorsa bağlantı başarılıdır. Tailscale konsolunun **Machines** sayfasında her istemci hub'ın yanında görünür.

İstemcide NetBird veya EasyTier'a geçmek istiyorsanız önce **Yapılandır** penceresinde **Kullan** anahtarını kapatıp kaydedin. Sanal ağ satırı **Kullanılmıyor** gösterdikten sonra **Kullan** yanındaki listeden diğerini seçin.

## Bakım

**Eşler** bölümü tailnet'teki her cihazı listeler.

**Ağ** sayfasındaki **Erişim kapsamı** bölümünde bu sanal ağın düğmesi varsayılan olarak açıktır. Düğme kapalıyken tailnet'teki cihazlar hub'a bağlanamaz.

**Yerel ağ rotaları** bölümü hub'ın bulunduğu alt ağları listeler. Tailnet'teki cihazların bu alt ağlara ulaşması için her alt ağı konsolda onaylayın. Konsolun **Machines** sayfasında hub'ın menüsünü açın ve **Edit route settings** öğesini seçin ([Ajanı olmayan cihazlara erişim](/tr/deploy/without_agent) sayfasına bakın).

![Yerel ağ rotaları bölümü](/guide/en/access_tailscale_05_routes.webp)

Gizli anahtarı değiştirmek için **İstemci gizli anahtarı** satırında **Değiştir** düğmesine tıklayın, yeni gizli anahtarı yapıştırın ve **OAuth istemcisini kaydet** düğmesine tıklayın. Kayıtlı gizli anahtarı silmek için **Unut** düğmesine, ardından açılan iletişim kutusunda yine **Unut** düğmesine tıklayın. Hub tailnet'te kalır, ancak yeni bir gizli anahtar kaydedilene kadar yeni istemciler katılamaz.

Ayrılmak için **Ayrıl** düğmesine, ardından açılan pencerede yine **Ayrıl** düğmesine tıklayın. Hub tailnet'ten ayrılır ve OAuth istemcisini siler. Bu durumda yalnızca Tailscale üzerinden bağlanan cihazlar hub'a bağlanamaz. Ardından konsolun **Machines** sayfasında hub'ın eski kaydını silin.

## Tailscale'in atadığı adresi değiştirme

Tailscale adresi bu makinenin ağıyla ya da başka bir sanal ağla çakışırsa hub `overlay_subnet_overlap` bildirir. Bu durumda Tailscale konsolunda hub'a başka bir adres verin. Hub, Tailscale tarafındaki ayarları değiştirmez. Tailscale'in adresleri `100.64.0.0/10` içindedir, NetBird'ünkiler de öyledir.

1. Tailscale konsolunda yönetici hesabıyla oturum açın ve **Machines** sayfasını açın.
1. Hub satırının menüsünü açın ve IPv4 adresini değiştiren öğeyi seçin. `100.64.0.0/10` içinde çakışmayan bir adres girin ve kaydedin.
1. Panele dönün ve **Tailscale** başlığının yanında yeniden **bağlı** görünmesini bekleyin.

Daha sonra katılan cihazların adreslerini daha küçük bir adres aralığından almasını isterseniz ilke dosyasındaki `nodeAttrs` içinde `ipPool` alanını ayarlayabilirsiniz. Ayrıntılar [Tailscale belgelerinde](https://tailscale.com/kb/1304/ip-pool) anlatılır.
