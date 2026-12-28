---
description: "Neutrino Hub, Windows, macOS ve Linux için masaüstü istemcisiyle evdeki bilgisayarınızın uygulamalarını, dosyalarını, terminalini ve masaüstünü dizüstü bilgisayarınıza getirir."
---

# Masaüstü istemcisi

Masaüstü istemcisi, bilgisayarda çalışan pencereli bir programdır. Bu pencerede her makinedeki uygulamaları, dosyaları, terminalleri ve masaüstlerini kullanırsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

Başlamadan önce bu bilgisayara istemciyi kurun ve onu bir hub'a katın ([İstemci kurulumu](/tr/access/install_client) ve [Hub'a katılma](/tr/access/join) sayfalarına bakın). Sayfalar pencerenin solunda bulunur: **Hub'lar**, **Uygulamalar**, **AI**, **Dosyalar**, **Terminaller**, **Uzak masaüstleri**, **SSH** ve **Ayarlar**.

## Açma ve kapatma

İstemci yalnızca siz açtığınızda başlar, oturum açılışında başlamaz. Uygulama menüsünden veya Başlat menüsünden **Neutrino Client** öğesini açın ya da `nclient gui` komutunu çalıştırın.

Pencereyi kapatmak yalnızca pencereyi gizler. Bağlantılar ve girişler açık kalır. Pencereyi yeniden göstermek için tepsi menüsünde **Aç** öğesini seçin. İstemciden çıkmak için tepsi menüsünde **Çık** öğesini seçin.

Bir bilgisayar istemciyi aynı anda tek bir hesap için çalıştırır. Başka bir hesap, istemciyi bu istemci kapandıktan sonra çalıştırabilir.

## Hub'lar

**Hub'lar** sayfasında her hub için bir satır bulunur. Satır bağlantı durumunu ve bağlantı yolunu gösterir. Bağlantı durumu yalnızca **Hub'lar** sayfasında ve hub'ın **Ayrıntılar** sayfasında görünür. Diğer sayfalar yalnızca bağlı hub'ların içeriğini listeler.

![Hub'lar sayfası, Panel düğmesi kırmızıyla işaretli](/guide/en/access_desktop_01_hubs.webp)

Bağlantı kurulunca satırda **Bağlı** yazar, ardından bağlantı yolu ve gidiş-dönüş süresi gelir. Bağlantı yolu şunlardan biridir: **Yerel ağ**, **NetBird**, **EasyTier**, **Tailscale**, **Kendi frp sunucusu**, **SakuraFrp**, **OpenFrp**, **ChmlFrp**, **SSH rölesi**, **Doğrudan** veya **Cloudflare**. DDNS adresi üzerinden kurulan bir bağlantı **Doğrudan** gösterir.

Bağlı değilken satır nedeni gösterir, örneğin **Hub yanıt vermedi**, **Hub anahtarı uyuşmuyor** veya **Sürüm çok eski**. Çözümler [Sorun giderme](/tr/reference/troubleshooting) sayfasındadır.

Ağ değiştiğinde (örneğin yeni bir Wi-Fi ağında) istemci her yolu hemen yeniden dener. Daha iyi bir yol el sıkışmayı tamamlarsa istemci bağlantıyı o yola taşır. Ağ kesilip geri geldiğinde istemci birkaç saniye içinde yeni bir bağlantıya geçer.

Satırın sağında soldan sağa şu düğmeler bulunur:

- **Ayrıntılar** düğmesi hub'ın bağlantısını, kullanımını ve performans testini açar.
- **Yapılandır** düğmesi istemcinin kullandığı yolları ve bu bilgisayarın hub'ın sanal ağına katılıp katılmayacağını seçer.
- **Panel** düğmesi hub'ın panelini parolasız açar. Bu düğme yalnızca bu bilgisayarın **Parolasız hub paneli** izni varsa görünür.
- **Yeniden bağlan** düğmesi yalnızca satırda **Yerini başka bir istemci aldı** yazdığında görünür. Bu durum, başka bir istemcinin aynı eşleştirmeyle hub'a bağlandığını gösterir.
- **Ayrıl** düğmesi bu hub'dan ayrılır. İlk tıklamada düğme **Ayrılmak için yeniden basın** olur. İkinci tıklamada etkili olur.

### Yapılandırma

Yol, istemcinin hub'a ulaştığı bir yöntemdir, örneğin Yerel ağ, SakuraFrp veya Doğrudan. İstemci her bağlantıda açık olan tüm yolları aynı anda dener.

1. Satırdaki **Yapılandır** düğmesine tıklayın. İletişim kutusundaki **Yollar** altında her yol için bir anahtar ve yanında yolun adresi bulunur. Kullanılmasını istemediğiniz yolu kapatın, örneğin trafiğe göre ücretlendirilen bir yolu. En az bir yol açık kalır.

   ![Yapılandır iletişim kutusu, Yollar altındaki bir anahtar kırmızıyla işaretli](/guide/en/access_desktop_16_configure.webp)

1. Hub NetBird, EasyTier veya Tailscale yayımlıyorsa pencerede **Sanal ağ** bölümü de bulunur. Sanal ağa katılmak için **Kullan** anahtarını açın. Hub iki veya daha fazla sanal ağ yayımlıyorsa yanındaki listeden birini seçin. İstemci her başladığında katılmak için **Başlangıçta kullan** anahtarını da açın.

1. **Kaydet** düğmesine tıklayın. Yollardaki değişiklikler hemen etkili olur. **Kullan** anahtarını açtıysanız hub satırının altındaki sanal ağ satırı **Bağlanıyor** ve **NetBird için oturum açılıyor** gösterir.

   Ardından **Bağlı** ve bu bilgisayarın sanal ağdaki adresini gösterir. Sanal ağ kapalıyken satırda **Kullanılmıyor** görünür.

   ![Hub satırının altındaki sanal ağ satırı Bağlı gösteriyor](/guide/en/access_desktop_17_overlay_on.webp)

Kullanılan yolu kapatırsanız istemci bağlantıyı açık kalan yollara taşır. Başka bir yolu kapatmak bağlantıyı değiştirmez. Bir bilgisayar aynı anda tek bir hub'ın sanal ağına katılır. **Başlangıçta kullan** da aynı anda tek bir hub için açıktır.

Bu bilgisayardaki başka bir program hub'ın sanal ağlarından birinde zaten bulunabilir, örneğin kendi kurduğunuz Tailscale. Bu durumda istemci o ağ için satır göstermez. Pencerede o ağ gridir ve seçilemez.

İstemci hub'a yine bu ağ üzerinden bağlanır. Sonucu **Ayrıntılar** sayfasındaki **Yollar** kartı gösterir.

### Ayrıntılar

Hub'ın sayfasını açmak için satırdaki **Ayrıntılar** düğmesine tıklayın. **Hub'lar** sayfasına dönmek için başlığın önündeki geri okuna tıklayın.

![Hub'ın ayrıntılar sayfası ve dört kartı](/guide/en/access_desktop_18_details.webp)

Sayfada dört kart bulunur:

- **Bağlantı** kartı yolu, gidiş-dönüş süresini, oturumun süresini ve oturumda gönderilen ve alınan trafiği gösterir. Altındaki grafik son 10 dakikanın gidiş-dönüş sürelerini gösterir. Bağlı olmayan bir hub için hub'ın en son ne zaman ve hangi yoldan bağlandığını gösterir.
- **Bugünkü kullanım** kartı bugün hub üzerinden giden trafiği **Özelliğe göre**, **Uygulamaya göre** ve **Yola göre** sekmelerinde gösterir.
- **Yollar** kartı son bağlantı denemesinde her yolun sonucunu ve el sıkışma süresini gösterir. İstemcinin seçtiği yol **El sıkışma tamamlandı · kazandı** gösterir. El sıkışmayı tamamlayan ama seçilmeyen yol **El sıkışma tamamlandı** gösterir. Diğer sonuçlar **10 sn içinde yanıt yok**, **Reddedildi** ve **Yapılandır'da kapatıldı** olur.
- **Performans testi** kartı her yolun hızını ve gidiş-dönüş sürelerini sırayla ölçer.

### Performans testi

Performans testi her yolu sırayla, ayrı bir test bağlantısı üzerinde ölçer. Kullanılan bağlantı yerinde kalır. Bağlı olmayan bir hub için test yalnızca her yolun bağlanıp bağlanmadığını denetler.

1. **Performans testi** kartında yol başına trafik miktarını seçin. Varsayılan seçenek **Yol başına yaklaşık 10 MB** seçeneğidir. Ardından **Testi başlat** düğmesine tıklayın. Düğme **Test ediliyor…** gösterir ve her yol için bir ilerleme çubuğu belirir.

   ![Performans testi kartı, Testi başlat düğmesi kırmızıyla işaretli](/guide/en/access_desktop_19_test_start.webp)

1. Test bitince kart her yol için bir özet tablo ve grafikler gösterir. **Neye uygun** bölümü her yolu **Terminal**, **Web uygulamaları**, **Uzak masaüstü** ve **Dosya aktarımı** için **İyi**, **Kullanılabilir** veya **Zayıf** olarak değerlendirir.

   ![Test sonuçları, Neye uygun bölümü](/guide/en/access_desktop_20_test_result.webp)

1. İsterseniz sonuçları saklamak için **JSON olarak dışa aktar** veya **HTML olarak dışa aktar** düğmesine tıklayın ve kaydetme penceresinde bir konum seçin. Pencere İndirilenler klasörünüzde açılır. HTML dosyası her tarayıcıda açılır ve sayfadaki tüm grafikleri ve tabloları içerir. İki rapor da adres, port, hub adı, makine adı veya hesap adı içermez.

   ![JSON olarak dışa aktar ve HTML olarak dışa aktar düğmeleri, HTML olarak dışa aktar kırmızıyla işaretli](/guide/en/access_desktop_21_test_export.webp)

## Uygulamalar

**Uygulamalar** sayfasında her uygulama için bir satır bulunur. Altında uygulamanın bu bilgisayardaki adresi yazar. Adres değişmez, onu yer imi olarak kaydedebilirsiniz.

1. Yerel girişi açmak için satırdaki **Kullan** düğmesine tıklayın. Bu sırada tarayıcı açılmaz. **Kullan** düğmesi **Durdur** olur ve soluna **Aç** düğmesi eklenir.

   **Aç** düğmesine tıklayın. Sistemin tarayıcısı uygulamayı açar. VSCodium ve CloudCLI gibi uygulamalar oturum açılmış olarak ve parola ekranı göstermeden açılır.

   ![Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/access_desktop_02_apps.webp "Kullan düğmesine tıklayın")
   ![CloudCLI satırı, Aç düğmesi kırmızıyla işaretli](/guide/en/access_desktop_03_apps_open.webp "Aç düğmesine tıklayın")

1. İşiniz bitince girişi kapatmak için **Durdur** düğmesine tıklayın.

Uygulamanın kullandığı yerel portu değiştirmek için **Yapılandır** düğmesine tıklayın. Genellikle değiştirmeniz gerekmez. Uygulama kullanımdayken bu düğme gridir, önce **Durdur** düğmesine tıklamanız gerekir.

![Yerel portu ayarlama penceresi](/guide/en/access_desktop_04_app_port.webp)

## AI

**AI** sayfasında bu bilgisayardaki AI kodlama araçlarını hub'ın ağ geçidini kullanacak şekilde ayarlarsınız:

1. **AI araçları bu ağ geçidini kullanır** anahtarına tıklayın. Anahtar yeşile döner ve satırda **Araçlar hub'ı gösteriyor** yazar. **Yapılandır** penceresinde açık olan her araç ağ geçidini kullanır.

   Başlangıçta açık olanlar Claude Code, Codex, Gemini CLI ve OpenCode'dur. Araçlar ağ geçidine yalnızca istemci çalışırken ulaşır. Aynı anda tek bir hub'ın ağ geçidi açık olabilir.

   ![AI sayfası, AI araçları bu ağ geçidini kullanır kırmızıyla işaretli](/guide/en/access_desktop_05_ai.webp)

1. İsterseniz başka araçlar kullanmak veya model seçmek için **Yapılandır** düğmesine tıklayın. Pencerede her araç için bir satır bulunur. Aracın anahtarını açın, ardından modelini seçin.

   **Tümü açık** ve **Tümü kapalı** düğmeleri tüm araçları birlikte açar ya da kapatır. Bitirince **Kaydet** düğmesine tıklayın.

   ![Anahtar açık, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/access_desktop_06_ai_on.webp "Yapılandır düğmesine tıklayın")
   ![AI aracı yapılandırma penceresi](/guide/en/access_desktop_07_ai_config.webp "Seçin, ardından Kaydet düğmesine tıklayın")

Bu bilgisayarda ajan da kuruluysa anahtar gridir. Bu durumda paneldeki **AI araçları hub'ın ağ geçidini kullanır** seçeneğini kullanın ([AI ağ geçidi](/tr/hub/ai_gateway) sayfasına bakın).

## Dosyalar

**Dosyalar** sayfasında makinelerinizin paylaşımlarını bu bilgisayara bağlarsınız.

Bağlı olmayan bir paylaşımın satırında **Yapılandır** ve **Bağla** düğmeleri bulunur. **Bağla** düğmesine tıklayın. Paylaşım parolasız bağlanır.

Bağlandıktan sonra satır paylaşımın konumunu gösterir ve düğmeler **Yapılandır**, **Aç** ve **Ayır** olur. Linux ve macOS'ta paylaşımlar varsayılan olarak `~/remote/` altına bağlanır. Windows'ta bir paylaşım sürücü harfi olarak bağlanır.

![Dosyalar sayfası, Bağla düğmesi kırmızıyla işaretli](/guide/en/access_desktop_08_files.webp "Bağla düğmesine tıklayın")
![Bağlama konumu görünüyor, Aç düğmesi kırmızıyla işaretli](/guide/en/access_desktop_09_files_mounted.webp "Aç düğmesine tıklayın")

Bağlı klasörü sistemin dosya yöneticisinde açmak için **Aç** düğmesine tıklayın. Bu düğme yalnızca masaüstü istemcisinde bulunur. Paylaşımı ayırmak için **Ayır** düğmesine tıklayın.

Bağlama konumunu değiştirmek için **Yapılandır** düğmesine tıklayın. Bağlı bir paylaşım için kaydedilen konum bir sonraki bağlamada geçerli olur. Düğmeler ve mevcut bağlama olduğu gibi kalır.

Elle tanımlanan bir paylaşım için (örneğin bir NAS) önce **Yapılandır** penceresinde **Paylaşım kullanıcı adı** ve **Paylaşım parolası** alanlarını doldurun. macOS'ta ilk bağlantıda sistem bir onay penceresi gösterir.

## Terminaller

**Terminaller** sayfasında bir makinede parolasız terminal açarsınız:

1. Üstteki makine adına tıklayın. Makinede iki veya daha fazla hesap etkinse yanındaki **Hesap** alanından birini seçin. Ardından **Yeni terminal** düğmesine tıklayın.

   ![Terminaller sayfası, makine adı kırmızıyla işaretli](/guide/en/access_desktop_10_terminal_pick.webp "Makine adına tıklayın")
   ![Yeni terminal düğmesi](/guide/en/access_desktop_11_terminal_new.webp "Yeni terminal düğmesine tıklayın")

1. Terminal makine adlarının altında açılır ve komut almaya hazırdır.

   ![Açılan terminal, altında Kalıcı ve Paylaşılan anahtarları](/guide/en/access_desktop_12_terminal_open.webp)

Birden fazla sekme açabilirsiniz. Sekmeler arasında geçtiğinizde her sekme çıktısını korur. Sağ tık menüsünde **Kopyala**, **Yapıştır**, **Tümünü seç** ve **Temizle** bulunur. Terminalin sağ alt köşesinde **Kalıcı** ve **Paylaşılan** anahtarları bulunur:

- **Kalıcı** açıkken pencereyi kapattıktan sonra oturum o makinede kalır.
- **Paylaşılan** açıkken o makine için **Terminaller** izni olan her istemci aynı oturuma bağlanabilir.

Terminali komut satırından da açabilirsiniz ([Terminal komutları](/tr/access/terminal) sayfasına bakın).

## Uzak masaüstleri

**Uzak masaüstleri** sayfasında bir makinenin paylaştığı masaüstüne bağlanırsınız. Önce o makinede paylaşımı açın ([Uzak masaüstü](/tr/deploy/remote_desktop) sayfasına bakın).

Satırdaki **Bağlan** düğmesine tıklayın. Bağlantı parolasız kurulur. Masaüstü ayrı bir görüntüleyici penceresinde açılır ve satırda **Görüntüleyici açık** görünür.

![Uzak masaüstleri sayfası, Bağlan düğmesi kırmızıyla işaretli](/guide/en/access_desktop_13_desktops.webp "Bağlan düğmesine tıklayın")
![Satırda Görüntüleyici açık yazısı görünüyor](/guide/en/access_desktop_14_viewer_open.webp "Görüntüleyici açık yazar")

Bilgisayar ile makine tek bir panoyu paylaşır. Görüntüleyicinin dosya aktarma penceresi dosyaları iki yönde kopyalar. Görüntüleyiciyi kapatmak bağlantıyı sonlandırır.

Bir Mac siyah ekran gösteriyorsa veya fare çalışmıyorsa o Mac'te izinler eksiktir. O Mac'te RustDesk için Ekran Kaydı ve Erişilebilirlik izinlerini açın.

## SSH

Kenar çubuğunda **SSH** sayfası **Ayarlar** öğesinden önceki öğedir. Sayfada **Atlama sunucuları** kartı, ardından SSH'ı açık olan makineler ve **SSH programları makinelere ulaşsın** anahtarı bulunur. İkisi de [SSH bağlantıları](/tr/access/ssh) sayfasında anlatılır.

## Ayarlar

**Ayarlar** sayfasında yukarıdan aşağıya dört kart bulunur: **Hakkında**, **Güncelleme**, **Ağ** ve **Ayarlar**. **Hakkında** kartında **Bu makine** satırı bu bilgisayarın adını ve platformunu gösterir. **İçerilenler** satırı istemci sürümünü ve istemciyle gelen programları listeler, örneğin NetBird, EasyTier, Tailscale ve RustDesk. Her satır lisansı ve bir **Kaynak** bağlantısıyla biter.

1. **Güncelleme** kartında **Güncellemeleri denetle** düğmesine tıklayın. Daha yeni bir istemci varsa kart onun sürümünü gösterir. Düğme sürümle birlikte güncelle düğmesine dönüşür, örneğin **0.7.6 sürümüne güncelle**. Yeni sürüm yoksa kart **Bu istemci en yeni sürüm.** iletisini gösterir.

   ![Ayarlar sayfasındaki Güncelleme kartı, Güncellemeleri denetle kırmızıyla işaretli](/guide/en/access_desktop_22_update.webp)

1. **0.7.6 sürümüne güncelle** düğmesine tıklayın. İstemci yeni sürümü indirir, doğrular ve sistemin yükleyicisine verir. Yükleyici yönetici onayı için bir pencere açar: Linux'ta polkit parola penceresi, Windows'ta Kullanıcı Hesabı Denetimi, macOS'ta Yükleyici'nin parola penceresi. Kurulumdan sonra istemci katıldığınız tüm hub'larla yeniden açılır.

**Ağ** kartında tek bir anahtar bulunur: **Bu sanal ağın rotalarını kabul etmeyi dene**. Bu anahtar NetBird, EasyTier ve Tailscale için aynı şekilde çalışır. Varsayılan olarak kapalıdır ve tıkladığınız anda etkili olur, kaydetmeniz gerekmez.

Açıkken istemci, hub'ın ve sanal ağın diğer üyelerinin sunduğu alt ağ rotalarını almaya çalışır. Böylece hub'ın yerel ağındaki diğer cihazlara ulaşırsınız.

İstemci rotaların hepsini alır ya da hiçbirini almaz. Hiçbir rota bu bilgisayarın bulunduğu bir ağla çakışmıyorsa hepsini alır. Anahtarın altında **Kabul edilen rotalar:** ve rotalar görünür.

Bir rota çakışıyorsa hiçbirini almaz. Anahtar kırmızı renkte **Hiçbir rota kabul edilmedi:** gösterir, ardından çakışan her rotayı ve çakıştığı ağı listeler. Çakışma bitince istemci hepsini yeniden alır.

İstemci varsayılan rotayı hiçbir zaman almaz. Bu yüzden bu bilgisayarın diğer trafiği kendi ağını kullanır. NetBird ve EasyTier, /8'den geniş rotaları almaz. Konsol modundaki bir EasyTier ağı, anahtarın durumuna bakmadan konsolunun belirlediği rotaları alır.

![Ayarlar sayfasındaki Ağ kartı, sanal ağların alt ağ rotalarını kabul etme anahtarı kırmızıyla işaretli](/guide/en/access_desktop_23_routes.webp)

**Ayarlar** kartında **Dil** ve **Tema** (**Sistem**, **Koyu** veya **Açık**) değerlerini değiştirin, ardından **Kaydet** düğmesine tıklayın. **Dil** listesinde sekiz dil bulunur: English, 简体中文, 繁體中文, 日本語, 한국어, Türkçe, Русский ve Deutsch. Bir dilde eksik olan metin İngilizce görünür.

![Ayarlar sayfası, Kaydet düğmesi kırmızıyla işaretli](/guide/en/access_desktop_15_settings.webp)
