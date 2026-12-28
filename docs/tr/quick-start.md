---
description: "Neutrino Hub birkaç dakikada kurulur. Hub'ı ve CloudCLI'ı kurun, telefonla kodu tarayıp katılın ve bilgisayarınızdaki AI kodlama oturumunu telefonda açın."
---

# Hızlı başlangıç

Bu sayfada hub'ı ve CloudCLI'ı kurarsınız. Ardından bilgisayarınızdaki bir AI oturumunu telefonunuzdan açarsınız.

Örnek olarak CloudCLI kullanılır. CloudCLI, Claude Code'un web arayüzüdür. Kurduktan sonra bilgisayarınızdaki Claude Code'a telefonunuzdan talimat verirsiniz ve Claude Code kodunuzu düzenler. Diğer uygulamalar da aynı şekilde kurulur ve çalışır.

## Başlamadan önce

İnternete erişebilen bir Windows, macOS veya Linux bilgisayar ve bu bilgisayarda yönetici hakları gerekir. Bilgisayar bundan sonra açık kalmalıdır. Kapalıysa telefonunuz bağlanamaz.

Bu bilgisayarla aynı Wi-Fi ağına ya da yönlendiriciye bağlı bir Android telefon da gerekir; telefon mobil veride hub'a henüz bağlanamaz. Bu sayfayı bitirdikten sonra [Dış erişim yolu seçme](/tr/access/ways_in) sayfasındaki adımlarla bir dış erişim yolu açın. Telefonunuz iPhone ise önce [iOS uygulaması](/tr/access/ios) sayfasındaki adımlarla uygulamayı kurun, ardından uygulamayı indirme ve kurma adımlarını atlayın.

## Birinci adım: hub'ı kurma

Hub, bilgisayara kurduğunuz programdır. Panel onun web sayfasıdır. Her uygulamayı panelden kurarsınız.

### Kurulum komutunu çalıştırma

1. Bilgisayarda bir terminal açın. Linux'ta **Terminal** uygulamasını açın. macOS'ta **Uygulamalar** > **İzlenceler** > **Terminal** yolunu açın. Windows'ta Başlat menüsünde PowerShell'i arayın ve açın.

1. İşletim sisteminizin komutunu kopyalayın, terminale yapıştırın ve Enter tuşuna basın. Çin anakarasındaysanız daha hızlı indirme için Çin sürümünü seçin.

   ::: code-group

   ```bash [Linux, macOS]
   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh
   ```

   ```powershell [Windows]
   irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1 | iex
   ```

   ```bash [Çin sürümü Linux, macOS]
   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh
   ```

   ```powershell [Çin sürümü Windows]
   irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1 | iex
   ```

   :::

1. Betik bir kez yönetici izni penceresini ya da parola istemini açar. Linux ve macOS'ta bu bilgisayarda oturum açtığınız parolayı yazın ve Enter tuşuna basın. Siz yazarken ekranda karakter görünmez. Windows'ta sistemin açtığı pencerede **Evet** düğmesine tıklayın. Ardından yeni açılan pencereye geçin.

1. Betiğin bitmesini bekleyin. Terminal, `http://` ile başlayan ve `?token=` içeren bir adres yazar. Adresten sonra `Press Enter to begin:` satırı görünürse Enter tuşuna basmayın.

   ```text
   Installed neutrino-hub_0.6.0_amd64.deb
     The hub's service asks the same questions in a browser at:

       http://192.168.1.20:8080/?token=<wizard-token>

   NEUTRINO ─────────────────────────────────────
   ...
     Press Enter to begin:
   ```

### Kurulum sihirbazını tamamlama

1. Adres satırının tamamını kopyalayın, tarayıcıda açın ve **Bu makineyi yapılandır** düğmesine tıklayın. Sihirbaz sizin ekranınızda koyu, bu resimlerde açık renktedir; düğmeler ve yazılar aynıdır. Sonraki ekran **Dil** ekranıdır. **Türkçe** seçeneğini seçin ve **İleri** düğmesine tıklayın.

   ![Sihirbazın ilk ekranı, yapılandırma düğmesi kırmızıyla işaretli](/guide/en/hub_install_02_wizard_start.webp "Bu makineyi yapılandır düğmesine tıklayın")
   ![Dil ekranı, İleri düğmesi kırmızıyla işaretli](/guide/en/hub_install_04_language_next.webp "Türkçe seçeneğini seçin, İleri düğmesine tıklayın")

1. **Panel parolası** ve **Kasa parola ifadesi** alanlarını doldurun. Her birini iki kez girin ve **İleri** düğmesine tıklayın.

   - **Panel parolası** en az 8 karakterdir. Panelde bununla oturum açarsınız.
   - **Kasa parola ifadesi** en az 16 karakterdir ve küçük harf, büyük harf, rakam ve simge içermelidir. Yedeği geri yüklemek için gerekir. Bu yüzden bir yere yazın.

   ![İki parola da girilmiş, İleri düğmesi kırmızıyla işaretli](/guide/en/hub_install_05_passwords.webp "İki parolayı belirleyin, İleri düğmesine tıklayın")

1. **Bu makine ne için kullanılacak?** ekranında **Sunucu** seçeneğini seçin ve **İleri** düğmesine tıklayın. Dizüstü ve masaüstü bilgisayarlar için de bunu seçin. Ağınız olduğu gibi kalır.

   ![Kullanım amacı ekranı, Sunucu kırmızıyla işaretli](/guide/en/hub_install_06_mode_server.webp "Sunucu seçeneğini seçin, İleri düğmesine tıklayın")

1. **Hangi portlar?** ekranını olduğu gibi bırakın ve **İleri** düğmesine tıklayın. Sonraki ekranda **Burada ayarla** düğmesini kapalı bırakın ve **İleri** düğmesine tıklayın.

   ![Hangi portlar? ekranı, İleri düğmesi kırmızıyla işaretli](/guide/en/hub_install_07_network.webp "Olduğu gibi bırakın, İleri düğmesine tıklayın")
   ![Anahtar kapalı, İleri düğmesi kırmızıyla işaretli](/guide/en/hub_install_08_exit.webp "Kapalı bırakın, İleri düğmesine tıklayın")

1. **Bu makinedeki hesabınız** ekranında **Hesap** alanının bu bilgisayarda her zaman oturum açtığınız hesap olduğunu doğrulayın. Ardından **İleri** düğmesine tıklayın. Bu hesap, bu makinenin varsayılan hesabıdır ve sonradan değiştirilemez. Windows'ta bu hesabın oturum açma parolasını **Parola** alanına da girin. Bilgisayarı PIN ile açıyorsanız burada hesap parolasını girin, çünkü PIN burada çalışmaz.

   ![Hesap ekranı, İleri düğmesi kırmızıyla işaretli](/guide/en/hub_install_12_account.webp "Hesabı doğrulayın, İleri düğmesine tıklayın")

1. **Hazır** ekranında **Bu makineyi yapılandır** düğmesine tıklayın. Sayfa **Yapılandırılıyor** olarak değişince yapılandırmanın bitmesini bekleyin. **Bu hub yapılandırıldı** göründüğünde **Paneli aç** düğmesine tıklayın.

   ![Hazır ekranı, yapılandırma düğmesi kırmızıyla işaretli](/guide/en/hub_install_13_ready.webp "Bu makineyi yapılandır düğmesine tıklayın")
   ![Bu hub yapılandırıldı, Paneli aç düğmesi kırmızıyla işaretli](/guide/en/hub_install_11_done.webp "Yapılandırma bitince Paneli aç düğmesine tıklayın")

1. Az önce belirlediğiniz panel parolasıyla oturum açın. **Pano** sayfası açılır ve bu adım tamamlanır.

   ![Parola girilmiş, Oturum aç düğmesi kırmızıyla işaretli](/guide/en/hub_install_13_login_press.webp "Parolayı girin, Oturum aç düğmesine tıklayın")
   ![Oturum açtıktan sonraki Pano sayfası](/guide/en/hub_install_14_dashboard.webp "Pano sayfası açılır")

Sihirbaz hata gösterirse ya da açılmazsa [Hub'ı kurma](/tr/hub/install) ve [Sorun giderme](/tr/reference/troubleshooting) sayfalarına bakın.

## İkinci adım: AI ağ geçidine bir abonelik ya da API anahtarı ekleme

CloudCLI, modelleri hub'ın AI ağ geçidi üzerinden kullanır. Bu yüzden bilgisayara Claude Code kurmanız gerekmez. Claude aboneliğinizle oturum açabilir ya da bir sağlayıcının API anahtarını ekleyebilirsiniz; ikisinden biri yeterlidir. Ücreti sağlayıcı belirler.

### Claude aboneliğiyle oturum açma

1. Panelin sol kenar çubuğunda **AI** öğesine tıklayın. **Hesaplar** bölümünde **Oturum aç** düğmesine tıklayın. Açılan iletişim kutusunda Claude'u seçin.

   ![AI sayfası, Hesaplar bölümündeki Oturum aç düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_18_accounts.webp "Oturum aç düğmesine tıklayın")
   ![Abonelik oturum açma iletişim kutusu, sağlayıcıları listeliyor](/guide/en/hub_ai_gateway_08_sign_in.webp "Claude'u seçin")

1. İletişim kutusu bir adres gösterir. **Kopyala** düğmesine tıklayın ve adresi tarayıcıda açın. Claude hesabınızla oturum açın ve izin verin.

1. Tarayıcı ardından sayfanın açılamadığını gösterebilir; bu beklenen bir durumdur. Adres çubuğundaki metni kopyalayın ve iletişim kutusundaki **Adres çubuğu veya kod** alanına yapıştırın. **Oturum açmayı tamamla** düğmesine tıklayın. **Hesaplar** bölümünde yeni bir satır görününce bu adım tamamlanır.

   ![Claude ile oturum açma iletişim kutusu, bir adres ve bir giriş alanı var](/guide/en/hub_ai_gateway_17_sign_in_step.webp "Yapıştırın, Oturum açmayı tamamla düğmesine tıklayın")

### API anahtarı kullanma

Bu adımlarda örnek olarak DeepSeek kullanılır. Diğer sağlayıcılar için [AI ağ geçidi](/tr/hub/ai_gateway#api-anahtarı-ekleme) sayfasına bakın.

1. Panelin sol kenar çubuğunda **Kimlik bilgileri** öğesine tıklayın. **Token'lar** bölümünde **Token ekle** düğmesine tıklayın. **Ad** alanına `deepseek` girin, **Değer** alanına DeepSeek API anahtarınızı yapıştırın ve **Token'ı kaydet** düğmesine tıklayın; kaydettikten sonra anahtar bir daha gösterilmez.

   ![Kimlik bilgileri sayfası, Token ekle düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_01_credentials.webp "Token ekle düğmesine tıklayın")
   ![Yeni token formu, Token'ı kaydet düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_02_token_form.webp "Doldurun, Token'ı kaydet düğmesine tıklayın")

1. Sol kenar çubuğunda **AI** öğesine tıklayın. **Sağlayıcılar** bölümünde **Sağlayıcı ekle** düğmesine tıklayın.

   ![AI sayfası, Sağlayıcı ekle düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_03_page.webp)

1. **Satıcı** alanında **DeepSeek** seçeneğini seçin. Form **Ad**, **Base URL** ve iki model adını otomatik olarak doldurur.

   ![Satıcı listesi açık, DeepSeek satırı kırmızıyla işaretli](/guide/en/hub_ai_gateway_20_provider_vendor.webp)

1. **API token'ı** alanında az önce kaydettiğiniz `deepseek` token'ını seçin. Ardından **Sağlayıcıyı kaydet** düğmesine tıklayın.

   ![API token'ı listesi açık, kaydedilen token kırmızıyla işaretli](/guide/en/hub_ai_gateway_04_provider_token.webp "Kaydettiğiniz token'ı seçin")
   ![Doldurulmuş sağlayıcı formu, Sağlayıcıyı kaydet düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_05_provider_form.webp "Sağlayıcıyı kaydet düğmesine tıklayın")

1. Listede yeni bir satır görünür. **Sağlayıcıları uygula** düğmesine tıklayın. Değişiklik ancak bundan sonra geçerli olur. Birkaç saniye sonra sayfayı yenileyin. Sayfanın üstündeki **Etkinlik** bölümünde bir satır model sayısıyla başlar, örneğin **11 model sunuluyor**. Bu satır **deepseek 2** gösterdiğinde bu adım tamamlanır.

   ![Sağlayıcı listesi ve sarı bir uyarı, Sağlayıcıları uygula düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_06_provider_list.webp "Sağlayıcıları uygula düğmesine tıklayın")
   ![Etkinlik bölümü sunulan modelleri gösteriyor, ikisi deepseek'ten](/guide/en/hub_ai_gateway_09_page_serving.webp "Model sayısından sonra deepseek 2")

## Üçüncü adım: CloudCLI'ı panelden kurma

1. Sol kenar çubuğunun alt kısmı hub'a katılmış her makineyi listeler. Sayfasını açmak için bu bilgisayarın adına tıklayın. **Kullanılabilir hesaplar** bölümünde sihirbazda seçtiğiniz hesap **Varsayılan** etiketiyle zaten bulunur. Bu hesabın satırında **Düzenle** düğmesine tıklayın.

   ![Kenar çubuğunun alt kısmı, bu bilgisayarın adı kırmızıyla işaretli](/guide/en/deploy_on_a_machine_01_sidebar.webp "Bu bilgisayarın adına tıklayın")
   ![Makine sayfası, bir hesap satırında Düzenle işaretli](/guide/en/hub_ai_gateway_19_account_edit.webp "Düzenle düğmesine tıklayın")

1. **AI araçları hub'ın ağ geçidini kullanır** bölümünün **Kodlama ajanı** sekmesinde **Claude Code** satırını açın. Ardından **Kaydet** düğmesine tıklayın. CloudCLI içindeki Claude Code bu satırı izler.

   ![Hesap formu, AI araçları anahtarı kırmızıyla işaretli](/guide/en/hub_ai_gateway_13_account_switch.webp "Anahtarı açın, Kaydet düğmesine tıklayın")

1. **Modül yapılandırması** bölümünde **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **CloudCLI** kartına tıklayın, kart vurgulanır. Ardından sağ alttaki **Kapat** düğmesine tıklayın.

   ![Modül listesi, + Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![CloudCLI kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_03_catalog_ticked.webp "CloudCLI kartına tıklayın, ardından Kapat düğmesine")

1. Listede **CloudCLI** görünür. Onu seçin ve **Yükle** düğmesine tıklayın. Bu adım dosya indirir ve sayfa adımların listesini gösterir. Sekmede **kurulu** göründüğünde **Başlat** düğmesine tıklayın.

   ![CloudCLI sekmesinde kurulu değil durumu görünüyor, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_05_install.webp "Yükle düğmesine tıklayın")
   ![Sekmede kurulu durumu görünüyor, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_07_installed.webp "Başlat düğmesine tıklayın")

1. Sekme, hesabınız için npm'i çalıştıran adımı listeler. Bu adım ilk seferde birkaç dakika, bazen on dakikadan fazla sürer. Her adım yeşile döndükten yaklaşık yarım dakika sonra sekmede **çalışıyor** görünür ve bu aşama tamamlanır. CloudCLI, sihirbazda seçtiğiniz varsayılan hesapla çalıştığı için hesap seçmeniz gerekmez.

   ![Sekmede çalışıyor durumu görünüyor, listelenen her adımda yeşil nokta var](/guide/en/deploy_cloudcli_17_running.webp)

## Dördüncü adım: telefonu hub'a ekleme

1. QR kodunu telefonun kamerasıyla ya da WeChat ile tarayın. Ardından uygulamayı indirin ve kurun.

   ![Android istemcisinin indirme sayfasının QR kodu](/home/qr_app.svg)

1. Bilgisayardaki panele dönün. Sol kenar çubuğunda **İstemciler** öğesine tıklayın, ardından **Yeni istemci bağlantısı** düğmesine tıklayın. **Ad** alanına `My phone` girin ve **Bağlantı oluştur** düğmesine tıklayın.

   ![İstemciler sayfası, Yeni istemci bağlantısı düğmesi kırmızıyla işaretli](/guide/en/access_join_01_clients.webp "Yeni istemci bağlantısı düğmesine tıklayın")
   ![Adı girilmiş iletişim kutusu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/access_join_02_name.webp "Bir ad girin, Bağlantı oluştur düğmesine tıklayın")

1. İletişim kutusu bir QR kodu gösterir; iletişim kutusunu açık bırakın. Kurduğunuz uygulama telefonda **Neutrino** adıyla görünür. Uygulamayı açın ve **Hub'lar** sayfasında **Hub'a katıl** düğmesine dokunun. **Kameraya izin ver** düğmesine dokunun, ardından kamerayı paneldeki QR koduna tutun.

   ![İletişim kutusundaki bağlantı ve QR kodu](/guide/en/access_join_03_link.webp "Panel bir QR kodu gösterir")
   ![Telefonun katılma sayfası, kamera QR koduna tutulmuş](/guide/en/access_android_05_camera_on.webp "Telefonun kamerasını QR koduna tutun")

1. Hub'ınız telefonun **Hub'lar** sayfasında görünüp **Bağlı · Yerel ağ** gösterdiğinde bu adım tamamlanır. Panele dönün ve iletişim kutusunu kapatmak için **Bitti** düğmesine tıklayın.

   ![Telefonun Hub'lar sayfası, bağlı](/guide/en/access_android_07_joined.webp)

## Beşinci adım: CloudCLI'ı telefonda açma

1. Telefonun alt çubuğunda **Uygulamalar** öğesine dokunun. **CloudCLI** ve hesap adınızın bulunduğu satırı bulun ve **Kullan** düğmesine dokunun. Android bildirim izni penceresini açtığında **İzin ver** seçeneğine dokunun; bildirim, bağlantıyı arka planda açık tutar.

   Satırda bir **Aç** düğmesi görünür; bu düğmeye dokunun. Telefonun tarayıcısı CloudCLI'ı açar. Oturumunuz zaten açık olduğu için parola girmeniz gerekmez.

   ![Telefonun Uygulamalar sayfası, Kullan düğmesi](/guide/en/access_android_11_use.webp "Kullan düğmesine dokunun")
   ![Bildirim izni için sistem penceresi](/guide/en/access_android_12_notify_prompt.webp "İzin ver seçeneğine dokunun")
   ![Telefonun Uygulamalar sayfası, Aç düğmesi](/guide/en/access_android_13_open.webp "Aç düğmesine dokunun")

1. CloudCLI ilk açılışta İngilizce kurulum sayfasını gösterir. **Git Name** ve **Git Email** alanlarını doldurun ve **Next** düğmesine dokunun. **Connect Your AI Agents** ekranında **Complete Setup** düğmesine dokunun. Bu resimler bir bilgisayar tarayıcısında çekilmiştir. Telefon aynı içeriği daha dar bir düzende gösterir.

   ![Git Configuration ekranı, Git Name alanı kırmızıyla işaretli](/guide/en/deploy_cloudcli_20_git_config.webp "Doldurun, Next düğmesine dokunun")
   ![Connect Your AI Agents ekranı, Complete Setup düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_22_connect_agents.webp "Complete Setup düğmesine dokunun")

1. CloudCLI ana sayfası açıldığında bilgisayarınızdaki projeleri açabiliyor ve Claude Code ile sohbet edebiliyorsanız kurulum tamamdır. CloudCLI'ın dilini değiştirmek için sağdaki **Quick Settings** panelini açın ve **Language** alanında bir dil seçin.

   ![CloudCLI ana sayfası, sağdaki küçük ok kırmızıyla işaretli](/guide/en/deploy_cloudcli_23_home.webp "Bilgisayar tarayıcısındaki ana sayfa")
   ![Telefondaki CloudCLI](/guide/en/access_android_14_browser.webp "Telefondaki aynı sayfa")

Hub'ı ağınızın dışından kullanmak için [Dış erişim yolu seçme](/tr/access/ways_in) sayfasına bakın. Bir uygulamayı başkalarıyla paylaşmak için [Uygulama paylaşımı](/tr/share/web_share) sayfasına bakın.
