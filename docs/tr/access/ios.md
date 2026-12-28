---
description: "Neutrino Hub, evdeki bilgisayarınızın uygulamalarını, dosyalarını ve terminalini iPhone'unuza getirir. Uygulamayı kendi Apple Kimliğinizle bir kez imzalayın ve her yerden açın."
---

# iOS uygulaması

iOS uygulaması, Neutrino Hub'ın iPhone istemcisidir. Uygulamayı kendi Apple Kimliğinizle imzalayıp bir kez kurduktan sonra bilgisayarlarınızdaki uygulamaları ve dosyaları iPhone'dan kullanırsınız.

<Facts editions="国际版,国内版" since="0.6.0" />

Uygulama, App Store ve TestFlight dışından gelen bir `.ipa` dosyasıdır. Dosyayı indirir, kendi Apple Kimliğinizle imzalar ve kurarsınız. Uygulama iOS 16 veya daha yeni bir sürüm gerektirir.

## Kurulum

1. Sürümler sayfasını açın. [GitHub](https://github.com/iffiX/neutrino/releases/latest) veya [CNB](https://cnb.cool/iffi-X/neutrino/-/releases) sayfasını seçebilirsiniz, iki sayfadaki dosyalar aynıdır. `neutrino-client-<version>-ios.ipa` dosyasını indirin. `<version>` yerinde sürüm numarası bulunur.

1. iPhone'u bir USB kablosuyla bir Windows bilgisayara veya bir Mac'e bağlayın. Uygulamayı Sideloadly ile imzalayıp kurun. Sideloadly'nin yalnızca Windows ve macOS sürümleri vardır, Linux bilgisayarda çalışmaz.

   Windows'ta önce Apple'ın web sitesinden iTunes'u kurun. Microsoft Store'daki sürümü kullanmayın.

   Sideloadly'yi açın. **iDevice** alanında bağlı iPhone görünür. İndirdiğiniz dosyayı soldaki **IPA** simgesinin üzerine sürükleyin. **Apple ID** alanına Apple Kimliğinizi girin ve **Start** düğmesine tıklayın.

   İstendiğinde Apple Kimliğinizin parolasını girin. Telefona bir doğrulama kodu gelirse onu da girin. iPhone'da bu bilgisayara güvenme sorusu çıktığında **Güven** düğmesine dokunun. İlerleme %100 gösterdiğinde uygulama kurulmuştur.

   ![Sideloadly penceresi, Start düğmesi kırmızıyla işaretli, cihaz numarası ve Apple Kimliği gizlenmiş](/guide/en/access_ios_02_sideloadly.webp "Start düğmesine tıklayın")

1. iPhone'da **Ayarlar** > **Gizlilik ve Güvenlik** > **Geliştirici Modu** yolunu açın ve anahtarı açın. iPhone yeniden başlatma istemi gösterir. Yeniden başladıktan sonra bir kez daha onaylayın.

   ![Geliştirici Modu anahtarı açık ve kırmızıyla işaretli](/guide/en/access_ios_03_developer_mode.webp)

1. Uygulamayı ilk kez açtığınızda ekranda **Güvenilmeyen Geliştirici** iletisi görünür. Bunun nedeni, imzanın sizin kendi Apple Kimliğinizle atılmış olmasıdır. **Vazgeç** düğmesine dokunun.

   ![Güvenilmeyen Geliştirici iletisi, geliştirici adı gizlenmiş](/guide/en/access_ios_05_untrusted_phone.webp)

1. **Ayarlar** > **Genel** > **VPN ve Aygıt Yönetimi** yolunu açın. **Geliştirici Uygulaması** altında Apple Kimliğinize dokunun. **Güven** düğmesine, ardından açılan pencerede yine **Güven** düğmesine dokunun. Altta **Neutrino** ve **Doğrulandı** göründüğünde bu adım tamamlanmıştır.

   ![Ayarlar'daki aygıt yönetimi, Geliştirici Uygulaması altındaki satır kırmızıyla işaretli](/guide/en/access_ios_06_device_management.webp "Apple Kimliğinize dokunun")
   ![Güven penceresi, Güven düğmesi kırmızıyla işaretli](/guide/en/access_ios_07_trust_dialog.webp "Güven düğmesine dokunun")
   ![Neutrino satırında Doğrulandı yazıyor](/guide/en/access_ios_08_trusted.webp "Doğrulandı")

1. Uygulamayı yeniden açın. Ekranda **"Neutrino" kablosuz veriyi kullanabilsin mi?** sorusu görünürse **Wi-Fi ve Hücresel** seçeneğine dokunun. Yalnızca Wi-Fi seçiliyken telefon kablosuz ağdan ayrıldığında hub'a ulaşamaz.

   ![Neutrino'nun kablosuz veri kullanma iznini soran ileti, Wi-Fi ve Hücresel kırmızıyla işaretli](/guide/en/access_ios_09_wireless_data_phone.webp)

1. **Hub'a katıl** düğmesine dokunun. Ardından paneldeki QR kodunu tarayın ya da bağlantıyı alttaki giriş kutusuna yapıştırıp **Katıl** düğmesine dokunun. Paneldeki adımlar [Hub'a katılma](/tr/access/join) sayfasında anlatılır.

   ![Hub'a katıl sayfası, bağlantı giriş kutusu kırmızıyla işaretli](/guide/en/access_ios_10_join.webp)

Ücretsiz bir Apple Kimliğiyle atılan imzanın süresi 7 gün sonra dolar. Bir telefonda aynı anda bu türden en fazla 3 uygulama bulunabilir. Süre dolmadan uygulamayı yeniden imzalamanız gerekir.

Ücretli bir Apple Kimliğinin imzası bir yıl geçerlidir. Yükseltmek için yeni `.ipa` dosyasını imzalayıp eski sürümün üzerine kurun.

## Hub'a bağlanma

Uygulama hub'ın tüm adreslerini aynı anda dener. İlk bağlananlar arasından sırada en önde olanı kullanır. Sıra [Dış erişim yolu seçme](/tr/access/ways_in#birden-cok-yolu-acma) sayfasında verilir. NetBird, EasyTier ve Tailscale dışındaki her yol başka bir uygulama gerektirmeden çalışır.

**Hub'lar** sayfasında her hub için bir satır bulunur. Satırda soldan sağa şu düğmeler bulunur:

- **Ayrıntılar** düğmesi bağlantıyı, bugünkü kullanımı, yolları ve performans testini gösterir. İçerik [masaüstü istemcisindeki](/tr/access/desktop#ayrıntılar) ile aynıdır. **JSON olarak dışa aktar** veya **HTML olarak dışa aktar** düğmesine dokunduğunuzda sistem bir kayıt konumu seçme penceresi açar.
- **Yapılandır** penceresinde yalnızca **Yollar** bulunur. Kullanmak istemediğiniz yolları kapatabilirsiniz. En az bir yol açık kalır.
- **Panel** düğmesi paneli uygulamanın kendi tarayıcısında açar ve oturumunuzu otomatik olarak başlatır. Bu düğme yalnızca telefonun **Parolasız hub paneli** izni varsa görünür.
- **Ayrıl** düğmesi ikinci dokunuşta etkili olur.

![iPhone'un Hub'lar sayfası, bir hub satırı ve düğmeleri](/guide/en/access_ios_11_hub_row.webp)

Sanal ağ kullanırken adımlar farklıdır, çünkü uygulamada sanal ağ satırı yoktur. Telefona NetBird, EasyTier veya Tailscale'in kendi uygulamasını kurun ve aynı sanal ağa katılın. Bu uygulamalar Çin bölgesi App Store'unda yoksa ABD bölgesindeki bir hesabı kullanabilirsiniz. NetBird, EasyTier veya Tailscale bağlandığında ya da bağlantısı kesildiğinde uygulama yeniden bağlanmayı dener.

## Uygulamalar

Düğmeler [Android uygulamasındaki](/tr/access/android) ile aynıdır: Önce **Kullan**, sonra **Aç** düğmesine dokunun.

![iPhone'un Uygulamalar sayfası, Gitea satırının Aç düğmesi kırmızıyla işaretli](/guide/en/access_ios_20_apps.webp)

**Aç** düğmesi web sayfasını uygulamanın kendi tarayıcısında açar. Sayfayı kapatmak için sol üst köşedeki geri okuna dokunun. Giriş, siz **Durdur** düğmesine dokunana kadar açık kalır.

Uygulamanın kendi tarayıcısındaki sayfalar tek bir oturum kaydını paylaşır. Bu yüzden iki uygulama birbirinin oturumunu kapatabilir. Bu durumda **Aç** düğmesine yeniden dokunun. Port girişleri yalnızca uygulama ekrandayken kullanılabilir.

## Dosyalar

Paylaşımlar sistemin Dosyalar uygulamasında görünmez. Onları uygulamanın içinde görüntülersiniz.

1. Satırdaki **Aç** düğmesine dokunarak uygulamadaki paylaşım sayfasını açın. Bu sayfa her ekranda bir klasör gösterir.

1. Bir dosyaya dokunarak önizleyin. Ardından önizlemedeki paylaş düğmesiyle dosyayı başka bir yere kaydedin.

1. Sağ alt köşedeki **+** düğmesinde **Dosyalar'dan yükle**, **Fotoğraflar'dan yükle** ve **Yeni klasör** seçenekleri bulunur.

   ![Paylaşım sayfasının sağ alt menüsü açık, Yeni klasör ve iki yükleme seçeneği](/guide/en/access_ios_21_share_menu.webp)

Her satırın menüsünde **Yeniden adlandır**, **Dosyalar'a kaydet** ve **Sil** seçenekleri bulunur. Dosyalar teker teker aktarılır. Diğer dosyalarda **Bekliyor** yazar ve her birini **İptal** ile durdurabilirsiniz. Elle tanımlanan bir paylaşım için ilk seferde kullanıcı adını ve parolayı girin, ardından **Bağlan** düğmesine dokunun.

## Terminaller ve masaüstleri

**Terminaller** ve **Masaüstleri** sayfaları [Android uygulamasındaki](/tr/access/android) gibi kullanılır.

![iPhone'da açılan terminal, lab makinesinin komut istemi görünüyor](/guide/en/access_ios_22_terminal.webp)

## Başka bir uygulamaya geçtikten sonra

iPhone'da başka bir uygulamaya geçtiğinizde bağlantılar yaklaşık 30 saniye açık kalır, sonra hepsi kapanır. Uygulamaya döndüğünüzde uygulama otomatik olarak yeniden bağlanır ve girişler önceki portlarına geri döner.

Normal terminaller sona erer. **Kalıcı** veya **Paylaşılan** anahtarı açık olan terminallere uygulamaya döndükten sonra yeniden bağlanabilirsiniz. Aktarılmakta olan dosyalar kesilmiş olarak görünür. Bu durumda **Yeniden dene** düğmesine dokunun.

Bu süre içinde uygulamaya dönerseniz masaüstü bağlı kalır. Süre geçtiyse **Bağlan** düğmesine yeniden dokunmanız gerekir.

## Ayarlar

**Dil** ve **Tema** değerlerini değiştirip **Kaydet** düğmesine dokunun. Masaüstü istemcisinde olduğu gibi sekiz dil vardır. **Hakkında** bölümünde bu cihaz, telefona verdiğiniz ad yerine iPhone gibi model adıyla görünür. Yükseltmek için yeni `.ipa` dosyasını imzalayıp kurun ([Kurulum](#kurulum) bölümüne bakın).
