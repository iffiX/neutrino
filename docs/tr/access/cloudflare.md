---
description: "Neutrino Hub, Cloudflare üzerinden ve kendi alan adınızla sizi eve bağlar. Genel IP adresiniz olmasa da telefonunuz ve dizüstü bilgisayarınız dışarıdayken bilgisayarınıza ulaşır."
---

# Cloudflare Tunnel

Cloudflare Tunnel, Cloudflare'in tünel hizmetidir. Hub, Cloudflare'in ağıyla bağlantıları açık tutan cloudflared'i çalıştırır. İstemciler, alan adınızın altındaki bir ana makine adı üzerinden hub'a bağlanır.

Tüneli ve bu ana makine adının DNS kaydını hub kendisi oluşturur. Cihazlar ile hub arasındaki içerik şifrelidir ve Cloudflare onu okuyamaz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| Ücretsiz hesabın kotası | Değer                                                |
| ----------------------- | ---------------------------------------------------- |
| Tüneller                | Ücretsiz hesapta kullanılabilir, hub 1 tane kullanır |
| Alan adı                | Cloudflare'e eklenmiş bir alan adı gerekir           |
| Okuma tarihi            | 2026-12-24; esas kaynak Cloudflare web sitesidir     |

Başlamadan önce bir Cloudflare hesabınız olmalı ve bu hesaba bir alan adı eklemiş olmalısınız. Yalnızca Cloudflare Tunnel açıkken hub [uygulama paylaşımı](/tr/share/web_share) bağlantısı oluşturmaz.

## API token'ı oluşturma

Hub, tüneli ve DNS kaydını bir API token'ıyla oluşturur. Bu token'ın üç izni olmalıdır: Account / Cloudflare Tunnel / Edit, Zone / DNS / Edit ve Zone / Zone / Read.

1. [Cloudflare](https://dash.cloudflare.com/) sitesinde oturum açın ve kullanıcı ayarlarını açın. **API credentials** altında **API tokens** öğesine, ardından **Create token** düğmesine tıklayın.

   ![API tokens sayfası, Create token düğmesi kırmızıyla işaretli](/guide/en/access_cloudflare_10_tokens.webp)

1. **Token name** alanına `neutrino` girin. **Policies** altındaki bölge ilkesinde **Include** ve **All zones** değerlerini bırakın. İsterseniz yalnızca kendi alan adınızı da seçebilirsiniz.

   Arama kutusuna `DNS` yazın. **DNS** satırında **Edit** ve **Zone** satırında **Read** kutusunu işaretleyin.

   ![Bölge ilkesi, DNS için Edit ve Zone için Read seçili, kırmızıyla işaretli](/guide/en/access_cloudflare_11_zone_policy.webp)

1. **Add new policy** düğmesine tıklayın ve bir hesap ilkesi ekleyin. **Include** ve **All accounts** değerlerini bırakın. Arama kutusuna `Cloudflare Tunnel` yazın ve **Cloudflare Tunnel** satırında **Edit** kutusunu işaretleyin. **Token expiration** alanında **No expiration** değerini bırakın.

   ![Hesap ilkesi, Cloudflare Tunnel için Edit seçili, kırmızıyla işaretli](/guide/en/access_cloudflare_12_account_policy.webp)

1. **Token Summary** sayfasında iki ilkeyi kontrol edin, ardından **Create Token** düğmesine tıklayın.

   ![Token Summary sayfası iki ilkeyi listeliyor, Create Token düğmesi kırmızıyla işaretli](/guide/en/access_cloudflare_13_summary.webp)

1. Sayfanın gösterdiği token'ı kopyalayın. Token yalnızca bu kez gösterilir.

## Panelde açma

1. Panelin sol kenar çubuğunda **Dış erişim** sayfasını açın. **Dış erişim ekle** düğmesine tıklayın, **Cloudflare Tunnel** kutusunu işaretleyin, ardından pencerenin altındaki **Kapat** düğmesine tıklayın.

   ![Dış erişim ekle listesi, Cloudflare Tunnel kırmızıyla işaretli](/guide/en/access_cloudflare_01_add.webp)

1. **Cloudflare Tunnel** kartındaki **Etkinleştir** anahtarını açın, ardından **Dış erişimi uygula** düğmesine tıklayın. Kartların altında **Durum** ve **Ayarlar** bölümleri belirir. Durum alanında **Yapılandırılmadı** görünür.

   ![Cloudflare Tunnel kartının Etkinleştir anahtarı kırmızıyla işaretli](/guide/en/access_cloudflare_02_enable.webp)

1. Token'ı **API token'ı** alanına yapıştırın, ardından **Cloudflare Tunnel'ı uygula** düğmesine tıklayın. Hub token'ı Cloudflare ile doğrular ve kaydeder. Ardından token'ın okuyabildiği alan adlarını **Alan adı** listesinde gösterir.

   ![API token'ı satırı kırmızıyla işaretli, resimdeki token bir örnektir](/guide/en/access_cloudflare_03_token.webp)

1. **Alan adı** listesinden alan adınızı seçin. **Alt alan adı** alanına bir ad girin, örneğin `hub`. Altında tam ana makine adı görünür, örneğin `hub.example.com`.

   Ardından yeniden **Cloudflare Tunnel'ı uygula** düğmesine tıklayın. Hub tüneli ve bu ana makine adının DNS kaydını oluşturur, sonra bağlanır.

   ![example.com seçili, alt alan adı hub, Cloudflare Tunnel'ı uygula düğmesi kırmızıyla işaretli](/guide/en/access_cloudflare_04_domain.webp)

1. Durumun **Bağlandı** olmasını bekleyin. **İstemciler için adres** satırı `cf://` ile başlayan ana makine adını gösterir. **Bağlantılar** satırı cloudflared'in bağlı olduğu Cloudflare veri merkezlerini gösterir.

   ![Durum alanında Bağlandı görünüyor, istemci adresi bir örnektir](/guide/en/access_cloudflare_05_connected.webp)

Durumların anlamları şunlardır:

| Durum                         | Anlamı                                                                                          |
| ----------------------------- | ----------------------------------------------------------------------------------------------- |
| **Kapalı**                    | Cloudflare Tunnel kartı kapalı                                                                  |
| **Yapılandırılmadı**          | Token henüz kaydedilmedi ya da alan adı ve alt alan adı henüz seçilmedi                         |
| **Kasa kilitli**              | Hub token'ı okuyamıyor                                                                          |
| **Bağlanıyor**                | cloudflared çalışıyor ama henüz Cloudflare'e bağlanmadı                                         |
| **Bağlandı**                  | cloudflared en az bir Cloudflare veri merkezine bağlı                                           |
| **Token reddedildi**          | Cloudflare bu token'ı kabul etmiyor. Token'ın üç iznini kontrol edin                            |
| **Ana makine adı kullanımda** | Bu ana makine adının hub'ın oluşturmadığı bir DNS kaydı zaten var. Başka bir alt alan adı seçin |
| **Hata**                      | cloudflared çalışmayı durdurdu                                                                  |

Bu kayıt web sitenize ya da başka bir hizmete ait olabileceği için hub, kendi oluşturmadığı bir DNS kaydını değiştirmez.

## Bağlantıyı doğrulama

Katılmış cihazlar bu adresi otomatik olarak alır, onları yeniden katmanız gerekmez. İstemcide hub satırındaki **Ayrıntılar** düğmesine tıklayın. **Yollar** altındaki Cloudflare satırında **El sıkışma tamamlandı** görünüyorsa yapılandırma başarılıdır.

![İstemci ayrıntılarındaki Yollar, Cloudflare satırı kırmızıyla işaretli](/guide/en/access_cloudflare_30_client_paths.webp)

## Bakım

- **Ana makine adını değiştirme:** Yeni bir alan adı veya alt alan adı seçin, ardından **Cloudflare Tunnel'ı uygula** düğmesine tıklayın. Hub yeni DNS kaydını oluşturduktan sonra eskisini siler.
- **Geçici olarak durdurma:** Karttaki **Etkinleştir** anahtarını kapatın. cloudflared durur. Tünel ve DNS kaydı korunur.
- **Kullanmayı bırakma:** **API token'ı** satırında **Unut** düğmesine, ardından açılan pencerede yine **Unut** düğmesine tıklayın. Hub, Cloudflare'deki tüneli ve onun DNS kaydını siler. Cloudflare üzerinden bağlı istemcilerin bağlantısı kesilir. Token'ın kendisini Cloudflare'in **API tokens** sayfasından silin.
- **Token'ı değiştirme:** **API token'ı** satırında **Değiştir** düğmesine tıklayın, yeni token'ı yapıştırın ve **Cloudflare Tunnel'ı uygula** düğmesine tıklayın.

Yalnızca Cloudflare Tunnel üzerinden bağlanan bir istemci, siz bu yolu kapattıktan sonra hub'a bağlanamaz. Bu adresi yeniden alabilmesi için önce başka bir yoldan hub'a bir kez bağlanması gerekir.
