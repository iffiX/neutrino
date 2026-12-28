---
description: "Neutrino Hub, EasyTier bağlantısını sizin için kurar. Genel IP adresiniz olmasa da telefonunuz ve dizüstü bilgisayarınız dışarıdayken evdeki bilgisayara ulaşır."
---

# EasyTier

EasyTier, cihazlarınızı bir sanal ağda birleştiren bir yazılımdır. Hub ve cihazlar aynı sanal ağa katılır, cihazlar da hub'ın sanal ağdaki adresine bağlanır. Genel bir adresiniz olmasa da çalışır.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

| Ücretsiz hesabın kotası | Değer                                          |
| ----------------------- | ---------------------------------------------- |
| Özellikler              | Tüm özellikler                                 |
| Resmi konsol            | Sınırsız P2P, ayda 1 GB aktarma trafiği        |
| Cihazlar                | En fazla 20                                    |
| Okuma tarihi            | 2026-12-24; esas kaynak EasyTier web sitesidir |

EasyTier şu modlardan birinde çalışır:

- **EasyTier konsolu:** Resmi konsolu kullanır. Bir hesap açmanız gerekir.
- **Elle önyükleme eşleri:** Hesap gerektirmez. Bir önyükleme eşinin adresini, yani sanal ağda zaten bulunan bir bilgisayarın adresini girersiniz.

Başlamadan önce cihazı [hub'a katın](/tr/access/join) ve bu cihazın **Sanal ağ** iznini açın ([İstemciler](/tr/hub/clients) sayfasına bakın).

Yalnızca EasyTier açıkken hub [uygulama paylaşımı](/tr/share/web_share) bağlantısı oluşturmaz. Bir uygulamayı paylaşmak istiyorsanız [SakuraFrp](/tr/access/sakurafrp) yolunu da açın. Bir cihaz aynı anda [NetBird](/tr/access/netbird), EasyTier ve [Tailscale](/tr/access/tailscale) içinden yalnızca birini kullanır. iPhone'da EasyTier'ın kendi uygulamasını kurmanız gerekir.

## EasyTier'ı açma

Panelin sol kenar çubuğunda **Dış erişim** sayfasını açın. Sayfada **EasyTier** kartı yoksa **Dış erişim ekle** düğmesine tıklayın, **EasyTier** kutusunu işaretleyin ve **Kapat** düğmesine tıklayın ([Dış erişim yolu seçme](/tr/access/ways_in#dıs-erisimi-acma) sayfasına bakın). Ardından **EasyTier** kartındaki **Etkinleştir** anahtarını açın ve **Dış erişimi uygula** düğmesine tıklayın.

**Ayarlar** bölümü belirir. Bu bölümde **EasyTier konsolu** ve **Elle önyükleme eşleri** adlı iki kart bulunur. Bir kart seçin ve o kartın bölümünü izleyin.

![EasyTier anahtarı açık, Dış erişimi uygula düğmesi kırmızıyla işaretli](/guide/en/access_easytier_01_switch.webp "Dış erişimi uygula düğmesine tıklayın")
![EasyTier ayarları, EasyTier konsolu kartı kırmızıyla işaretli](/guide/en/access_easytier_02_settings.webp "Bir kart seçin")

## Konsolu kullanma

1. Tarayıcıda console.easytier.net adresini açın, kaydolun ve oturum açın.

1. Sağ üst köşede **设备接入方法** (Cihaz ekleme yöntemi) öğesini seçin. Ardından **接入密钥** (Ekleme anahtarı) listesinden bir anahtar seçin.

   ![EasyTier konsolunun cihaz listesi, sağ üst köşede cihaz ekleme yöntemi](/guide/zh/access_easytier_30_console_devices.webp)

1. Komutta `--config-server` ifadesinden sonraki adresin tamamını kopyalayın.

1. Panele dönün ve **EasyTier konsolu** kartına tıklayın. Adresi **Konsol adresi** alanına yapıştırın. EasyTier konsolu varsayılan olarak güvenli modu kullandığı için **Güvenli mod** anahtarını açın.

   Ardından **EasyTier ayarlarını uygula** düğmesine tıklayın. Panel **Konsol bekleniyor** gösterir.

   ![Konsol adresi kutusu kırmızıyla işaretli](/guide/en/access_easytier_03_console.webp "Adresi yapıştırın")
   ![Adres girilmiş, Güvenli mod açık ve kırmızıyla işaretli](/guide/en/access_easytier_04_console_filled.webp "Güvenli mod anahtarını açın, ardından EasyTier ayarlarını uygula düğmesine tıklayın")

1. Konsola dönün. **网络** (Ağlar) altında bir ağ oluşturun ve hub'ı bu ağa ekleyin.

   ![Konsolda ağ oluşturma penceresi](/guide/zh/access_easytier_31_console_network.webp "Bir ağ oluşturun")
   ![Konsolda cihaz ekleme penceresi, eklenebilecek cihazlar listeleniyor](/guide/zh/access_easytier_32_console_attach.webp "Hub'ı bu ağa ekleyin")

1. Panel önce **henüz eş yok** gösterir. Başka bir cihaz bağlanınca **bağlı** gösterir. **Konsoldan gelen ağlar** her ağı listeler.

   ![EasyTier bağlı gösteriyor, topolojide bir cihaz bağlı](/guide/en/access_easytier_08_connected.webp)

Her istemcide **Kullan** anahtarını ilk kez açıp kaydettiğinizde hub satırının altındaki sanal ağ durumu **Bağlanıyor** gösterir. Altında **Bu makine konsola kaydedildi. Konsolda onu bir ağa ekleyin.** yazar. Konsolda bu istemciyi de aynı ağa ekleyin. Satır **Bağlı** ve bir adres gösterir.

## Elle önyükleme eşlerini kullanma

1. **Elle önyükleme eşleri** kartına tıklayın, ardından **Ayarlar** yanındaki **Oluştur** düğmesine tıklayın. Hub, **Ağ adı**, **Ağ parolası** ve **Bu makinenin adresi** alanlarını otomatik olarak doldurur. **Önyükleme eşleri** alanına sanal ağda zaten bulunan bir bilgisayarın adresini girin.

   Adres `tcp://`, `udp://`, `ws://`, `wss://` veya `quic://` ile başlamalıdır. Ardından **Ekle** düğmesine tıklayın. Hiç önyükleme eşi eklenmediyse **EasyTier ayarlarını uygula** düğmesi gri kalır.

   ![Elle önyükleme eşleri ayarları, Oluştur düğmesi kırmızıyla işaretli](/guide/en/access_easytier_05_generate.webp "Oluştur düğmesine tıklayın")
   ![Önyükleme eşi girilmiş, Ekle düğmesi kırmızıyla işaretli](/guide/en/access_easytier_06_manual.webp "Önyükleme eşini girin ve Ekle düğmesine tıklayın")

1. **EasyTier ayarlarını uygula** düğmesine tıklayın.

Sanal ağda henüz başka bilgisayar yoksa genel adresi olan bir bilgisayarda **Başka bir makine için komutlar** altındaki ikinci komutu çalıştırın. Bu bilgisayar önyükleme eşi olur. Diğer bilgisayarlar birinci komutla katılır. **Parolayla birlikte kopyala** düğmesi komutu gerçek parolayla birlikte kopyalar.

Parolayı değiştirmek yeni bir sanal ağ kurmak anlamına gelir. Diğer bilgisayarlar parolalarını değiştirene kadar eski sanal ağda kalır.

## İstemciyi bağlama

İstemci EasyTier ayarlarını hub'dan alır. İstemcide hiçbir şey girmeniz gerekmez.

İstemcinin **Hub'lar** sayfasını açın. Hub satırının altında **Sanal ağ EasyTier · Kullanılmıyor** yazar.

1. Satırdaki **Yapılandır** düğmesine tıklayın. **Sanal ağ** altında **Kullan** anahtarını açın, ardından **Kaydet** düğmesine tıklayın.

   ![Yapılandır penceresi, Sanal ağ altındaki Kullan anahtarı kırmızıyla işaretli](/guide/en/access_easytier_08_client_connect.webp)

1. Android'de ilk bağlantıda sistem bir bağlantı isteği penceresi açar. **Tamam** düğmesine dokunun.

1. Hub satırının altında **Sanal ağ EasyTier · Bağlı** ve bir adres görünüyorsa bağlantı başarılıdır. Android'de bu satır önce **Sanal ağ · Kullanılmıyor · EasyTier** gösterir. Bağlantı kurulunca **Sanal ağ · Bağlı**, adres ve EasyTier gösterir.

   ![Hub satırının altında EasyTier sanal ağı bağlı ve adres görünüyor](/guide/en/access_easytier_09_client_connected.webp)

İstemcide NetBird veya Tailscale'e geçmek istiyorsanız önce **Yapılandır** penceresinde **Kullan** anahtarını kapatıp kaydedin. Sanal ağ satırı **Kullanılmıyor** gösterdikten sonra **Kullan** yanındaki listeden diğerini seçin. Bir cihaz aynı anda yalnızca bir hub'ın sanal ağına katılır.

## Bakım

**Eşler** bölümü sanal ağdaki her cihazı listeler. **Topoloji** cihazların birbirine nasıl bağlandığını gösterir.

![Eşler bölümü, katılmış dizüstü bilgisayar listeleniyor](/guide/en/access_easytier_07_nodes.webp)

**Ağ parolası** veya **Konsol adresi** değerini değiştirmek için satırındaki **Değiştir** düğmesine tıklayın, yeni değeri girin ve **EasyTier ayarlarını uygula** düğmesine tıklayın. Değeri silmek için **Unut** düğmesine, ardından açılan pencerede yine **Unut** düğmesine tıklayın. Silindikten sonra, yeniden kaydedilene kadar EasyTier çalışmaz.

Elle modda yeni oluşturulan bir EasyTier ağının adres aralığı, `10.0.0.0/8` içinden rastgele seçilen bir `/24` aralığıdır. Bu aralık ev yönlendiricilerinin sık kullandığı aralıklardan uzak tutulur. **Sanal ağ adres aralıkları** tablosu bu aralığın başka bir ağla çakıştığını gösterirse EasyTier ayarlarında **Başka bir aralık seç** düğmesine tıklayın. Açılan iletişim kutusunda onaylayın.

Her makine yeni bir adres alır ve bağlı makinelerin bağlantısı kısa bir süre kesilir. Konsol modunda adres aralığı EasyTier konsolundan değiştirilir.

![EasyTier ayarlarındaki Başka bir aralık seç düğmesi kırmızıyla işaretli](/guide/en/access_easytier_12_rotate.webp "Başka bir aralık seç düğmesine tıklayın")

Modu değiştirdiğinizde EasyTier yeniden başlar ve onun üzerindeki bağlantılar kısa süreliğine kesilir. EasyTier'ın sunucuları üzerinden aktarılan trafik konsolun kotasından düşülür.

**Ağ** sayfasındaki **Erişim kapsamı** bölümünde bu sanal ağın anahtarı varsayılan olarak açıktır. Anahtar kapatılırsa sanal ağdaki cihazlar hub'a bağlanamaz.

Yerel ağda ajanı kurulu olmayan cihazlara ulaşmak için [Ajanı olmayan cihazlara erişim](/tr/deploy/without_agent) sayfasına bakın.
