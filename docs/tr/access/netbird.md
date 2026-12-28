---
description: "Neutrino Hub, NetBird bağlantısını sizin için kurar. Telefonunuzu, dizüstü bilgisayarınızı ve evdeki bilgisayarı birbirine bağlar. Genel IP adresi olmadan dışarıdan ulaşırsınız."
---

# NetBird

NetBird bir sanal ağ hizmetidir. Hub ve cihazlarınız aynı NetBird ağına katılır, cihazlar da hub'ın bu ağdaki adresine bağlanır.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.1.0" />

| Ücretsiz hesabın kotası | Değer                                         |
| ----------------------- | --------------------------------------------- |
| Kullanıcılar            | En fazla 5                                    |
| Cihazlar                | En fazla 100                                  |
| Okuma tarihi            | 2026-12-24; esas kaynak NetBird web sitesidir |

Başlamadan önce cihazı [hub'a katın](/tr/access/join) ve bu cihazın **Sanal ağ** iznini açın ([İstemciler](/tr/hub/clients) sayfasına bakın). Sonraki adımlarda bir netbird.io hesabı ve bir setup key de kullanılır.

Yalnızca NetBird açıkken hub [uygulama paylaşımı](/tr/share/web_share) bağlantısı oluşturmaz. Bir uygulamayı paylaşmak istiyorsanız [SakuraFrp](/tr/access/sakurafrp) yolunu da açın. Bir cihaz aynı anda NetBird, EasyTier ve [Tailscale](/tr/access/tailscale) içinden yalnızca birini kullanır. iPhone'da NetBird'ün kendi uygulamasını kurmanız gerekir ([iOS uygulaması](/tr/access/ios) sayfasına bakın).

## Setup key oluşturma

Hub ve her istemci aynı setup key'i kullanır. Bu yüzden anahtar yeniden kullanılabilir olmalı ve kullanım sınırı olmamalıdır. Konsolun **Install NetBird** sayfasının verdiği anahtarı kullanmayın, çünkü o yalnızca bir kez kullanılabilir.

1. netbird.io adresini açın, kaydolun, oturum açın ve konsola girin.

   ![NetBird konsolunun Peers sayfası, iki cihaz listeleniyor](/guide/zh/access_netbird_19_console_home.webp)

1. Sol kenar çubuğunda **Settings** öğesini seçin, **Setup Keys** sayfasını açın, ardından **Create Key** düğmesine tıklayın.

   ![NetBird konsolunun Setup Keys sayfası, Setup Keys ve Create Key kırmızıyla işaretli](/guide/zh/access_netbird_20_console_keys.webp)

1. **Name** alanına bir ad girin ve **Make this key reusable** anahtarını açın. **Usage limit** alanını boş bırakın. **Expires in** alanındaki varsayılan 7 değerini silin. Ardından **Create Setup Key** düğmesine tıklayın.

   ![Yeni setup key formu, Expires in alanında varsayılan olarak 7 yazıyor](/guide/zh/access_netbird_21_console_key_form.webp)

1. Anahtarı kopyalayın, çünkü konsol onu yalnızca bu kez gösterir.

   ![Setup key oluşturuldu ve yalnızca bu kez gösteriliyor, resimdeki anahtar bir örnektir](/guide/zh/access_netbird_22_console_key_once.webp)

## Hub'ı sanal ağa katma

1. Panelin sol kenar çubuğunda **Dış erişim** sayfasını seçin. Sayfada **NetBird** kartı yoksa **Dış erişim ekle** düğmesine tıklayın, **NetBird** kutusunu işaretleyin ve **Kapat** düğmesine tıklayın ([Dış erişim yolu seçme](/tr/access/ways_in#dıs-erisimi-acma) sayfasına bakın).

1. **NetBird** kartındaki **Etkinleştir** anahtarını açın, ardından **Dış erişimi uygula** düğmesine tıklayın. **Ayarlar** bölümü belirir. **NetBird** başlığının yanındaki **Konsolu aç** düğmesi de NetBird'ün web sitesini açar.

   ![NetBird anahtarı açık, Dış erişimi uygula düğmesi kırmızıyla işaretli](/guide/en/access_netbird_01_switch.webp "Dış erişimi uygula düğmesine tıklayın")
   ![NetBird ayarları, Konsolu aç kırmızıyla işaretli](/guide/en/access_netbird_02_console.webp "NetBird'ün web sitesini buradan da açabilirsiniz")

1. Anahtarı setup key giriş kutusuna yapıştırın. netbird.io kullanıyorsanız yanındaki yönetim URL'si kutusunu (NetBird yönetim sunucusunun adresi) boş bırakın. Bu kutu yalnızca kendi barındırdığınız NetBird için doldurulur. Ardından **Katıl** düğmesine tıklayın.

   ![Setup key giriş kutusu kırmızıyla işaretli](/guide/en/access_netbird_03_steps.webp "Anahtarı yapıştırın")
   ![Anahtar girilmiş, Katıl düğmesi kırmızıyla işaretli](/guide/en/access_netbird_04_join.webp "Katıl düğmesine tıklayın")

1. Panelin **bağlı** göstermesini bekleyin.

   ![NetBird bağlı görünüyor, topolojide bir cihaz bağlı](/guide/en/access_netbird_06_connected.webp)

Durumların anlamları şunlardır:

| Durum                              | Anlamı                                                                                  |
| ---------------------------------- | --------------------------------------------------------------------------------------- |
| **katılıyor**                      | Hub anahtarla katılıyor                                                                 |
| **bağlı**                          | Hub sanal ağa katıldı                                                                   |
| **bağlanıyor**                     | NetBird yeniden başladı ve yeniden bağlanıyor                                           |
| **katılmadı**                      | Hub henüz katılmadı ya da son oturumu geçersiz oldu. Yeni bir anahtarla yeniden katılın |
| **yönetim düzlemine ulaşılamıyor** | Hub NetBird yönetim sunucusuna bağlanamıyor                                             |
| **çalışmıyor**                     | NetBird çalışmıyor                                                                      |

## İstemciyi bağlama

İstemci setup key'i hub'dan alır. İstemcide anahtar girmeniz gerekmez.

İstemcinin **Hub'lar** sayfasını açın. Hub satırının altında **Sanal ağ NetBird · Kullanılmıyor** yazar. Satırdaki **Yapılandır** düğmesine tıklayın.

**Sanal ağ** altında **Kullan** anahtarını açın, ardından **Kaydet** düğmesine tıklayın. Android'de ilk bağlantıda sistem bir bağlantı isteği iletişim kutusu açar. **Tamam** düğmesine dokunun.

Sanal ağ satırında **Bağlı** ve bir adres görünüyorsa bağlantı başarılıdır. Ardından Wi-Fi bağlantısını kapatıp mobil veriyle yeniden deneyin. Hub satırında **Bağlı · NetBird** yazar.

![Yapılandır penceresi, Sanal ağ altındaki Kullan anahtarı kırmızıyla işaretli](/guide/en/access_netbird_08_client_connect.webp "Kullan anahtarını açın")
![Hub satırında Bağlı · NetBird, altında NetBird sanal ağı bağlı ve adres görünüyor](/guide/en/access_netbird_09_client_connected.webp "Bağlı yazar")

İstemcide EasyTier veya Tailscale'e geçmek istiyorsanız önce **Yapılandır** penceresinde **Kullan** anahtarını kapatıp kaydedin. Sanal ağ satırı **Kullanılmıyor** gösterdikten sonra **Kullan** yanındaki listeden diğerini seçin.

## Bakım

**Eşler** bölümü sanal ağdaki her cihazı listeler.

**Ağ** sayfasındaki **Erişim kapsamı** bölümünde bu sanal ağın düğmesi varsayılan olarak açıktır. Düğme kapalıyken sanal ağdaki cihazlar hub'a bağlanamaz.

**Yerel ağ rotaları** bölümü, ajanı kurulu olmayan cihazlara ulaşmak için kullanılır. Bu alt ağları NetBird konsolunda eklemeniz gerekir. Adımlar [Ajanı olmayan cihazlara erişim](/tr/deploy/without_agent) sayfasındadır.

![Yerel ağ rotaları bölümü](/guide/en/access_netbird_05_routes.webp)

Anahtarı değiştirmek için **Setup key** satırında **Değiştir** düğmesine tıklayın, yeni anahtarı yapıştırın ve **Kaydet** düğmesine tıklayın. Kayıtlı anahtarı silmek için **Unut** düğmesine, ardından açılan pencerede yine **Unut** düğmesine tıklayın. Anahtar silindikten sonra, yeni bir anahtar kaydedilene kadar istemciler sanal ağa katılamaz.

Ayrılmak için **Ayrıl** düğmesine, ardından açılan pencerede yine **Ayrıl** düğmesine tıklayın. Bu durumda yalnızca NetBird üzerinden bağlanan cihazlar hub'a bağlanamaz. Ardından konsolun **Peers** sayfasında hub'ın eski kaydını silin.

## NetBird'ün atadığı adres aralığını değiştirme

NetBird'ün adres aralığı bu makinenin ağıyla ya da başka bir sanal ağla çakışırsa hub `overlay_subnet_overlap` bildirir. Bu durumda NetBird konsolunda başka bir adres aralığı seçin. Hub, NetBird tarafındaki ayarları değiştirmez. Yeni bir hesabın adres aralığı varsayılan olarak `100.64.0.0/10` içinden rastgele atanan bir `/16` aralığıdır.

1. NetBird konsolunda owner veya admin rolündeki bir hesapla oturum açın. Adres aralığını yalnızca bu iki rol değiştirebilir.
1. **Settings** > **Networks** sayfasını açın, **Network Range** alanına bir IPv4 adres aralığı girin ve kaydedin. En küçük aralık `/28` olabilir. Aralık mevcut cihaz sayısının bir buçuk katını alabilmelidir. `100.64.0.0/10` içinde olması gerekmez.
1. Kaydettikten sonra sanal ağdaki tüm cihazlar hemen yeni aralıktan adres alır. Başka yerlerde eski adresleri sabit olarak kullanan kuralları (örneğin güvenlik duvarı kurallarını) kendiniz değiştirmeniz gerekir.

Kendi barındırdığınız NetBird'de de ayar aynı yerdedir. Ayrıntılar [NetBird belgelerinde](https://docs.netbird.io/manage/settings/networks) anlatılır.
