---
description: "Neutrino Hub, evdeki bilgisayarınızın uygulamalarını, dosyalarını, terminalini ve masaüstünü Android telefonunuza getirir. Bir kez QR kodu taratıp katılın, sonra her yerden açın."
---

# Android uygulaması

Android uygulaması, Neutrino Hub'ın telefon istemcisidir. Yanınızda yalnızca telefonunuz olsa da bilgisayarlarınızdaki uygulamaları, dosyaları, terminalleri ve masaüstlerini kullanırsınız.

<Facts editions="国际版,国内版" since="0.5.0" />

Başlamadan önce telefona istemciyi kurun ve telefonu bir hub'a katın ([İstemci kurulumu](/tr/access/install_client) ve [Hub'a katılma](/tr/access/join) sayfalarına bakın). Ekranın altındaki çubukta sayfalar bulunur: **Hub'lar**, **Uygulamalar**, **Dosyalar**, **Terminaller**, **Masaüstleri** ve **Ayarlar**. Bilgisayardaki istemcide bulunan **AI** ve **SSH** sayfaları bu uygulamada yoktur.

Başka bir uygulamaya geçtiğinizde bağlantılar kesilmez. Bildirim alanındaki **N hub'a bağlı** bildirimi, bağlantıları arka planda açık tutar.

## Hub'lar

**Hub'lar** sayfasında her hub için bir satır bulunur. Durum, bilgisayardaki gibi gösterilir, örneğin **Bağlı · SakuraFrp**. Telefon mobil veri ile Wi-Fi arasında geçtiğinde uygulama, sanal ağ açıkken de hemen yeniden bağlanır.

Satırda soldan sağa şu düğmeler bulunur:

- **Ayrıntılar** düğmesi bağlantıyı, bugünkü kullanımı, yolları ve performans testini gösterir. İçerik [masaüstü istemcisindeki](/tr/access/desktop#ayrıntılar) ile aynıdır. **JSON olarak dışa aktar** veya **HTML olarak dışa aktar** düğmesine dokunduğunuzda sistemin paylaşım menüsü açılır.
- **Yapılandır** düğmesi hangi yolların kullanılacağını ve telefonun hub'ın yayımladığı sanal ağa katılıp katılmayacağını seçer.
- **Panel** düğmesi paneli telefonun tarayıcısında açar ve oturumunuzu otomatik olarak başlatır. Bu düğme yalnızca telefonun **Parolasız hub paneli** izni varsa görünür.
- **Ayrıl** düğmesi ikinci dokunuşta etkili olur.

![Telefonun alt çubuğu ve Hub'lar sayfası, bağlı](/guide/en/access_android_07_joined.webp "Satır durumu gösterir")
![Telefonun Hub'lar sayfasında bir satır, Ayrıl düğmesi kırmızıyla işaretli](/guide/en/access_android_08_hub_row.webp "Ayrıl düğmesine iki kez dokunun")

Hub NetBird, EasyTier veya Tailscale yayımlıyorsa telefon onun sanal ağına şöyle katılır:

1. Satırdaki **Yapılandır** düğmesine dokunun. **Sanal ağ** altında **Kullan** anahtarını açın, ardından **Kaydet** düğmesine dokunun. İletişim kutusunun üstündeki **Yollar** bölümünde kullanmak istemediğiniz yolları kapatabilirsiniz. En az bir yol açık kalır.

   ![Telefonda Yapılandır iletişim kutusu, sanal ağ anahtarı kırmızıyla işaretli](/guide/en/access_android_09_configure.webp)

1. İlk bağlantıda sistem bir bağlantı isteği penceresi açar. **Tamam** düğmesine dokunun. Hub satırının altındaki sanal ağ satırı **Kullanılmıyor** durumundan **Bağlı** durumuna geçer. Ardından telefonun adresi ve sanal ağ programının adı gelir.

   ![Telefonun Hub'lar sayfası, sanal ağ durumunda Bağlı görünüyor](/guide/en/access_android_10_overlay_on.webp)

## Uygulamalar

1. Alt çubukta **Uygulamalar** düğmesine dokunun. Kullanmak istediğiniz satırı bulun ve **Kullan** düğmesine dokunun. Android 13 ve sonrasında ilk dokunuşta sistem bir bildirim izni penceresi açar. Bu izni verin.

   Satıra **Aç** düğmesi eklenir. **Aç** düğmesine dokunduğunuzda uygulama telefonun tarayıcısında açılır. Bu düğme yalnızca web sayfası olan uygulamalarda bulunur.

   ![Telefonun Uygulamalar sayfası, Kullan düğmesi](/guide/en/access_android_11_use.webp "Kullan düğmesine dokunun")
   ![Sistemin bildirim izni penceresi](/guide/en/access_android_12_notify_prompt.webp "İlk seferde izin verin")
   ![Telefonun Uygulamalar sayfası, Aç düğmesi](/guide/en/access_android_13_open.webp "Aç düğmesine dokunun")
   ![Telefonun tarayıcısında açılan uygulama](/guide/en/access_android_14_browser.webp "Tarayıcıda kullanın")

1. İşiniz bitince **Uygulamalar** sayfasına dönün ve **Durdur** düğmesine dokunun.

**Yapılandır** düğmesiyle telefonun kendi kullandığı portu değiştirebilirsiniz. Genellikle değiştirmeniz gerekmez. Uygulama kullanımdayken bu düğme gridir.

## Dosyalar

Alt çubukta **Dosyalar** düğmesine dokunun. Ardından kullanmak istediğiniz paylaşımın satırında **Dosyalar'da aç** düğmesine dokunun. Telefonun Dosyalar uygulaması açılır ve paylaşım orada bir konum olarak görünür. Burada dosyaları açabilir, yazabilir, oluşturabilir ve silebilirsiniz.

![Telefonun Dosyalar sayfası, Dosyalar'da aç düğmesi kırmızıyla işaretli](/guide/en/access_android_20_files.webp "Dosyalar'da aç düğmesine dokunun")
![Sistemin Dosyalar uygulamasındaki paylaşım](/guide/en/access_android_24_system_files.webp "Paylaşım orada bir konumdur")

Makinelerinizdeki paylaşımlar parolasız açılır. Elle tanımlanan bir paylaşım için (örneğin bir NAS) ilk seferde **Paylaşım kullanıcı adı** ve **Paylaşım parolası** alanlarını doldurun. **Hatırla** kutusunu işaretli bırakın ve **Bağlan** düğmesine dokunun. **Parolayı unut** düğmesi ikinci dokunuşta etkili olur.

## Terminaller

Alt çubukta **Terminaller** düğmesine dokunun ve makineyi seçin. Bu makinede iki veya daha fazla hesap etkinse **Hesap** alanından bir hesap da seçin. Ardından **Yeni terminal** düğmesine dokunun.

Terminal açılınca klavyenin üstünde bir tuş sırası belirir: Esc, Tab, Ctrl, Shift, Alt ve ok tuşları. Ekrana uzun bastığınızda **Kopyala** ve **Yapıştır** seçenekleri çıkar.

![Telefonun Terminaller sayfası, makine seçimi](/guide/en/access_android_20_terminal.webp "Makineyi seçin")
![Telefonun Terminaller sayfası, Yeni terminal düğmesi kırmızıyla işaretli](/guide/en/access_android_21_terminal_new.webp "Yeni terminal düğmesine dokunun")
![Telefonda açılan terminal](/guide/en/access_android_22_terminal_open.webp "Terminal açıldı")
![Telefonda terminal ve tuşlar](/guide/en/access_android_23_terminal_keys.webp "Klavyenin üstünde bir tuş sırası belirir")

**Kalıcı** ve **Paylaşılan** anahtarları [masaüstü istemcisindeki](/tr/access/desktop) gibi çalışır.

## Masaüstleri

Önce o makinede paylaşımı açmanız gerekir ([Uzak masaüstü](/tr/deploy/remote_desktop) sayfasına bakın).

1. Alt çubukta **Masaüstleri** düğmesine dokunun. Görüntüyü ayarlamak isterseniz önce satırdaki **Yapılandır** düğmesine dokunun ve **Codec** ile **Kalite** değerlerini seçin. **Bağlan** düğmesine dokunun. Masaüstü tüm ekranı kaplar, iki parmakla yakınlaştırıp uzaklaştırabilirsiniz.

1. Sağ üst köşedeki yuvarlak düğmeler soldan sağa **Klavye**, **Özel tuşlar** ve **Bağlantıyı kes** düğmeleridir. Esc, Ctrl ve ok tuşları gibi telefon klavyesinde olmayan tuşlar **Özel tuşlar** içindedir. Çince giriş yöntemleri normal çalışır.

   ![Telefonun Masaüstleri sayfası, Bağlan düğmesi kırmızıyla işaretli](/guide/en/access_android_30_desktop_row.webp "Bağlan düğmesine dokunun")
   ![Yapılandır penceresi, Codec ve Kalite](/guide/en/access_android_31_desktop_config.webp "Yapılandır: Codec ve Kalite")
   ![Telefonda tam ekran bilgisayar masaüstü](/guide/en/access_android_32_viewer.webp "Masaüstü ekranı kaplar")
   ![Özel tuşlar çubuğu açık](/guide/en/access_android_33_viewer_keys.webp "Özel tuşlar düğmesine dokunun")

## Ayarlar

Alt çubukta **Ayarlar** düğmesine dokunun. **Hakkında** bölümü telefonun adını, uygulama sürümünü ve uygulamayla gelen programları gösterir. **Ağ** kartındaki **Bu sanal ağın rotalarını kabul etmeyi dene** seçeneği varsayılan olarak kapalıdır ve [masaüstü istemcisindeki](/tr/access/desktop#ayarlar) gibi çalışır: Hiçbir rota telefonun bulunduğu ağla çakışmıyorsa tüm rotalar kabul edilir. Bir rota bile çakışıyorsa hiçbiri kabul edilmez.

En alttaki **Ayarlar** kartında **Dil** ve **Tema** değerlerini değiştirin, ardından **Kaydet** düğmesine dokunun. Masaüstü istemcisinde olduğu gibi sekiz dil vardır.

![Telefonun Ayarlar sayfası](/guide/en/access_android_20_settings.webp)

**Güncelleme** kartı uygulamayı şöyle günceller:

1. **Güncellemeleri denetle** düğmesine dokunun. Yeni bir sürüm varsa düğme, sürüm numarasıyla birlikte **... sürümüne güncelle** olur, örneğin **0.7.6 sürümüne güncelle**. Bu düğmeye dokunun.

   ![Telefonun Ayarlar sayfasındaki Güncelleme kartı, güncelle düğmesi kırmızıyla işaretli](/guide/en/access_android_34_update.webp)

1. Uygulama yeni sürümü indirir, doğrular ve sistemin yükleyicisine verir. İlk güncellemede sistem, Neutrino'nun uygulama kurmasına izin vermeniz için bir ekran açar. İzni açın ve geri dönün.

   Ardından sistemin onay penceresinde kurulumu onaylayın. Katıldığınız tüm hub'lar korunur.

   ![Sistemin yükleme onay penceresi](/guide/en/access_android_35_install_prompt.webp)
