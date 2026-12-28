---
description: "Neutrino Hub, evdeki bilgisayarınıza dışarıdan ulaşmak için on bir yol kurar. Genel IP olmasa da istemci bunların en hızlısını kullanır."
---

# Dış erişim yolu seçme

Dış erişim, hub'ın yerel ağından uzaktayken hub'a bağlanma yoludur. Hub on bir yol sunar. Birini açmanız yeterlidir.

Aynı Wi-Fi'ye ya da yönlendiriciye bağlı bir telefon ve bilgisayar, dış erişim olmadan yerel ağ üzerinden bağlanır. Bu ağın dışında kullanmak için elinizdekine göre bir yol seçin:

| Elinizdeki                                                        | Açılacak yol                                                                                           |
| ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| İkisi de yok ve hub'ı yalnızca siz kullanıyorsunuz                | [NetBird](/tr/access/netbird), [EasyTier](/tr/access/easytier) ya da [Tailscale](/tr/access/tailscale) |
| İkisi de yok ve dış ağdaki ziyaretçilere bağlantı göndereceksiniz | [SakuraFrp](/tr/access/sakurafrp), [OpenFrp](/tr/access/openfrp) ya da [ChmlFrp](/tr/access/chmlfrp)   |
| Size ait bir VPS                                                  | [Kendi frp sunucusu](/tr/access/frps) ya da [SSH rölesi](/tr/access/vps)                               |
| Geniş bant bağlantınızda sabit bir genel adres                    | [Doğrudan](/tr/access/direct)                                                                          |
| Değişen bir genel adres                                           | [DDNS](/tr/access/ddns)                                                                                |
| Cloudflare'de bir alan adı                                        | [Cloudflare Tunnel](/tr/access/cloudflare)                                                             |

Birden çok yolu aynı anda açabilirsiniz. Her hizmetin ücretsiz bir kotası vardır. SakuraFrp kimlik doğrulaması için 1 yuan alır. DDNS ve Cloudflare Tunnel için kendi alan adınız gerekir.

Birine paylaşım bağlantısı göndermek için bağlantıyı oluşturmadan önce bir dış erişim yolu açın. Daha önce oluşturulan bir bağlantı sonradan açılan yolu kullanmaz.

## Her yolun gereksinimleri

| Yol                                        | Hazırlamanız gerekenler                                                            | Dış ağdaki ziyaretçiler paylaşım bağlantılarını açabilir mi |
| ------------------------------------------ | ---------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| Yerel ağ                                   | Hiçbir şey                                                                         | Hayır                                                       |
| [NetBird](/tr/access/netbird)              | Bir hesap ve yeniden kullanılabilir bir setup key                                  | Hayır                                                       |
| [EasyTier](/tr/access/easytier)            | Bir konsol hesabı ya da hesap olmadan kendi girdiğiniz önyükleme eşleri            | Hayır                                                       |
| [Tailscale](/tr/access/tailscale)          | Bir hesap ve konsolunda oluşturulmuş, etiketli bir OAuth istemcisi                 | Hayır                                                       |
| [Kendi frp sunucusu](/tr/access/frps)      | frps çalıştıran bir sunucu                                                         | Evet                                                        |
| [SakuraFrp](/tr/access/sakurafrp)          | Bir hesap, 1 yuan tutan kimlik doğrulaması ve web sitesinde oluşturulmuş bir tünel | Evet                                                        |
| [OpenFrp](/tr/access/openfrp)              | Bir hesap, gerçek kişi doğrulaması ve web sitesinde oluşturulmuş bir tünel         | Evet                                                        |
| [ChmlFrp](/tr/access/chmlfrp)              | Bir hesap, gerçek ad doğrulaması ve web sitesinde oluşturulmuş bir tünel           | Evet                                                        |
| [SSH rölesi](/tr/access/vps)               | SSH ayarlarını değiştirebildiğiniz, size ait bir VPS                               | Evet                                                        |
| [Doğrudan](/tr/access/direct)              | Genel bir adres ve yönlendiricide ayarlanmış port yönlendirme                      | Evet, **Dış adres** alanını doldurduktan sonra              |
| [DDNS](/tr/access/ddns)                    | Genel bir adres, port yönlendirme, bir alan adı ve DNS sağlayıcısından bir anahtar | Evet                                                        |
| [Cloudflare Tunnel](/tr/access/cloudflare) | Bir Cloudflare hesabı, orada bir alan adı ve bir API token'ı                       | Hayır                                                       |

iPhone uygulamasında sanal ağ satırı yoktur. iPhone'da NetBird, EasyTier ya da Tailscale kullanmak için telefona o hizmetin kendi uygulamasını kurun.

## Dış erişimi açma

Her yol aynı şekilde açılır. Sonraki adımlarda örnek olarak OpenFrp kullanılır:

1. Panelin sol kenar çubuğunda **Dış erişim** öğesini seçin. Ardından sağ üst köşedeki **Dış erişim ekle** düğmesine tıklayın.

   ![Dış erişim sayfası, Dış erişim ekle düğmesi kırmızıyla işaretli](/guide/en/access_ways_in_01_page.webp)

1. Listede on bir yolun tümü bulunur. Açık olanlar **açık** gösterir. İstediğiniz yolu işaretleyin, ardından pencerenin altındaki **Kapat** düğmesine tıklayın. Yolun kartı sayfadaki **Yöntemler** başlığının altında, anahtarı kapalı olarak görünür.

   ![Dış erişim ekle listesi, OpenFrp seçili ve kırmızıyla işaretli](/guide/en/access_ways_in_02_add.webp)

1. Kartın **Etkinleştir** anahtarını açın.

   ![OpenFrp kartının Etkinleştir anahtarı kırmızıyla işaretli](/guide/en/access_ways_in_04_switch.webp)

1. **Dış erişimi uygula** düğmesine tıklayın. Değişiklik ancak bu adımdan sonra geçerli olur.

   ![Anahtar açık, Dış erişimi uygula düğmesi kırmızıyla işaretli](/guide/en/access_ways_in_05_apply.webp)

1. Kartta **kullanımda** görünür ve altında ayarları görünür. O yolun kendi sayfasıyla devam edin. İlk tablo her yolun sayfasına bağlantı verir.

Kart **Bu makine için sürüm yok** gösteriyorsa bu kartı açamazsınız.

Açık bir kartın ayarlarını görmek için kartın kendisine tıklayın. Bir yolu kapatmak için **Etkinleştir** anahtarını kapatın ve **Dış erişimi uygula** düğmesine tıklayın. Hub girdiğiniz tüm ayarları korur. Sarı bir uyarı, yolun duracağını ve onu kaç çevrimiçi istemcinin kullandığını gösterir. Yol kapandıktan sonra kartı sayfadan kaldırmak için **Dış erişim ekle** listesinde işaretini kaldırın.

![NetBird kapatıldıktan sonraki sarı uyarı, Dış erişimi uygula düğmesi kırmızıyla işaretli](/guide/en/access_ways_in_03_leave.webp)

## Birden çok yolu açma

Birden çok yolu aynı anda açabilirsiniz. İstemci bağlanırken ve ağ değiştiğinde her yolu paralel olarak dener. İlk bağlanan yollar arasından sırası en önde olanı kullanır. Sıra şöyledir: yerel ağ, Doğrudan ve DDNS, üç sanal ağ, dört frp yolu, Cloudflare Tunnel ve en son SSH rölesi. Bir yol çalışmadığında istemci başka bir yolu kullanabilir.

İstemcide hub satırının **Yapılandır** iletişim kutusunda kullanılmasını istemediğiniz bir yolu kapatabilirsiniz. **Ayrıntılar** her yolun son sonucunu gösterir ve her yolun hızını ölçebilir. [Masaüstü istemcisi](/tr/access/desktop#ayrıntılar) sayfası bunu anlatır.

Hub NetBird, EasyTier ve Tailscale'i aynı anda çalıştırabilir. Hangisinin kullanılacağını istemcide hub satırının **Yapılandır** iletişim kutusunda seçersiniz.

Akıllı yönlendirme yalnızca istemcilerde geçerlidir. Bir paylaşım bağlantısı tek bir adres taşır ve bu adres bağlantı oluşturulurken belirlenir. Paylaşımın sonradan açılan bir yolu kullanması için yeniden paylaşın. Ayrıntılar [Uygulama paylaşımı](/tr/share/web_share) sayfasındadır.

## Sanal ağ adres aralıkları ve rotalar

Bir sanal ağ açıkken **Dış erişim** sayfası, **Yöntemler** kartının altında **Sanal ağ adres aralıkları** tablosunu gösterir. Her satırda bir sanal ağ, adres aralığı ve ardından **Çakışma** ya da **Çakışma yok** yazar. Bir adres aralığı başka bir sanal ağla ya da bu makinenin bir ağıyla çakışabilir. Bu durumda satır, çakıştığı ağı ve aralığın nerede değiştirileceğini gösterir:

- **NetBird:** NetBird konsolunda **Settings** > **Networks** > **Network Range** altında. Ayrıntılar [NetBird'ün atadığı adres aralığını değiştirme](/tr/access/netbird#netbird-un-atadıgı-adres-aralıgını-degistirme) bölümündedir.
- **Elle modda EasyTier:** EasyTier ayarlarında **Başka bir aralık seç** düğmesine tıklayın. Ayrıntılar [EasyTier](/tr/access/easytier#bakım) sayfasındadır.
- **Konsol modunda EasyTier:** EasyTier konsolunda bu ağın ayarlarında.
- **Tailscale:** Tailscale konsolunun ayarlarında. Ayrıntılar [Tailscale'in atadığı adresi değiştirme](/tr/access/tailscale#tailscale-in-atadıgı-adresi-degistirme) bölümündedir.

![Sanal ağ adres aralıkları tablosu, her sanal ağın aralığını ve çakışıp çakışmadığını listeliyor](/guide/en/access_ways_in_10_ranges.webp "Sanal ağ adres aralıkları")

Adres aralığı bu makinenin kendi ağıyla çakışan bir sanal ağ başlamaz. Aralığı değiştirin, ardından **Dış erişimi uygula** düğmesine yeniden tıklayın.

Her sanal ağın ayarlarındaki **Yerel ağ rotaları** bölümünde **Bu sanal ağın rotalarını kabul etmeyi dene** düğmesi de bulunur ve varsayılan olarak kapalıdır. Düğmeyi açın ve **Yerel ağ rotalarını uygula** düğmesine tıklayın. Düğme açıkken hub, ağın diğer üyelerinin sunduğu alt ağ rotalarını almayı dener. Hub böylece bu üyelerin bulunduğu ağlara ulaşır.

Hub rotaların ya hepsini ya hiçbirini alır. Hiçbiri hub'ın bir ağıyla çakışmıyorsa hepsini alır ve bölüm **Kabul edilen rotalar** listesini gösterir. Biri çakışıyorsa hiçbirini almaz ve bölüm çakışan rotaları listeler.

İstemcinin Ayarlar sayfasındaki aynı adlı düğme, istemcinin kendisinin rota alıp almayacağını belirler. Ayrıntılar [Masaüstü istemcisi](/tr/access/desktop#ayarlar) sayfasındadır.

![Yerel ağ rotaları bölümündeki Bu sanal ağın rotalarını kabul etmeyi dene anahtarı kırmızıyla çerçeveli](/guide/en/access_ways_in_11_routes_switch.webp "Bu sanal ağın rotalarını kabul etmeyi dene")

## Ücretsiz kotalar

Ücretsiz hesapların sınırları şunlardır:

| Hizmet                                     | Bant genişliği ve trafik                                      | Sayı                                      | Diğer sınırlar                                                                     |
| ------------------------------------------ | ------------------------------------------------------------- | ----------------------------------------- | ---------------------------------------------------------------------------------- |
| NetBird bulutu                             | Resmî web sitesine bakın                                      | En fazla 5 kullanıcı ve 100 cihaz         | Resmî web sitesine bakın                                                           |
| EasyTier                                   | Resmî konsol: sınırsız P2P, ayda 1 GB röle trafiği            | En fazla 20 cihaz                         | Tüm özellikler dâhil                                                               |
| [Tailscale](/tr/access/tailscale)          | Resmî web sitesine bakın                                      | En fazla 6 kullanıcı ve 50 etiketli cihaz | Yalnızca ticari olmayan kullanım                                                   |
| SakuraFrp                                  | 10 Mibps, ayda 5 GiB                                          | 2 tünel                                   | Kimlik doğrulaması 1 yuan tutar                                                    |
| OpenFrp                                    | 12 Mbps                                                       | Resmî web sitesine bakın                  | Gerçek kişi doğrulaması; ücretsiz sunucular yoğun saatlerde sık sık aşırı yüklenir |
| ChmlFrp                                    | Çin'deki düğümlerde 8 Mbps, yurt dışındaki düğümlerde 32 Mbps | 4 tünel                                   | Gerçek ad doğrulaması                                                              |
| [Cloudflare Tunnel](/tr/access/cloudflare) | Resmî web sitesine bakın                                      | Resmî web sitesine bakın                  | Cloudflare'de bir alan adı gerekir                                                 |
| Okuma tarihi                               | 2026-12-24                                                    | Her hizmetin web sitesi esastır           |                                                                                    |

Hub tek bir tünel kullanır. Kotanızı kullandığınız hizmet belirler. Tailscale'de hub ve her istemci birer etiketli cihaz sayılır. Genel adres ya da VPS olmadan dış ağdaki ziyaretçilere bağlantı göndermek için SakuraFrp, OpenFrp ve ChmlFrp'den en az birini açın.
