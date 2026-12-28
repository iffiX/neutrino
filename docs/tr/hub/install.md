---
description: "Neutrino Hub tek bir komutla Linux, Windows ya da macOS'a kurulur. Web kurulumunu bitirdikten sonra uygulamaları tek tıkla dağıtır ve telefonunuzdan onlara ulaşırsınız."
---

# Hub'ı kurma

Hub, bir bilgisayara kurulan programdır. Panel ise onun web sayfasıdır.

Bir komut çalıştırıp kurulum sihirbazını tamamladığınızda bu bilgisayarda panel çalışır. Bundan sonra uygulamaları panelden kurar, telefonları hub'a panelden eklersiniz.

Sürekli açık kalabilecek bir bilgisayar seçin. Bu bilgisayar kapalıyken telefonlar ve diğer cihazlar üzerindeki uygulamaları kullanamaz. Bilgisayarın internete erişebildiğinden ve sizin bu bilgisayarda yönetici yetkiniz olduğundan emin olun. Kurulum için hesap kaydı gerekmez.

## Desteklenen sistemler

| Sistem                                                     | Mimari            | İlk Neutrino Hub sürümü |
| ---------------------------------------------------------- | ----------------- | ----------------------- |
| Debian 12, Ubuntu 22.04, 64 bit Raspberry Pi OS veya üzeri | amd64, arm64      | 0.1.0                   |
| Fedora, RHEL 9, AlmaLinux 9, Rocky 9 veya üzeri            | amd64, arm64      | 0.1.0                   |
| Arch, EndeavourOS, Manjaro                                 | amd64             | 0.1.0                   |
| Windows 10 1809 veya üzeri                                 | amd64             | 0.5.0                   |
| macOS 13 veya üzeri                                        | Apple çipi, Intel | 0.5.0                   |

## Kurulum komutunu çalıştırma

1. Bu bilgisayarda bir terminal açın. Linux'ta **Terminal** uygulamasını açın. macOS'ta **Uygulamalar** > **İzlenceler** içindeki **Terminal** uygulamasını açın. Windows'ta Başlat menüsünde **PowerShell** uygulamasını arayıp açın. **Yönetici olarak çalıştır** seçeneğini seçmeyin.

1. Şu komutu kopyalayın, terminale yapıştırın ve Enter tuşuna basın. Çin anakarasındaysanız daha hızlı indiren Çin sürümünü seçin. Çin sürümünde proxy ve yan ağ geçidi bulunmaz.

   ::: code-group

   ```bash [Linux, macOS]
   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh
   ```

   ```powershell [Windows]
   irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1 | iex
   ```

   ```bash [Çin sürümü, Linux ve macOS]
   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh
   ```

   ```powershell [Çin sürümü, Windows]
   irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1 | iex
   ```

   :::

1. Betik yönetici yetkisi için bir istem gösterdiğinde bir kez izin verin. Linux ve macOS'ta bu bilgisayarın oturum açma parolasını girin ve Enter tuşuna basın; yazarken ekranda karakter görünmez. Windows'ta izin iletişim kutusunda **Evet** düğmesine tıklayın.

   Betik yeni bir pencerede devam eder ve sonraki tüm adımlar bu pencerede yapılır.

1. Betiğin bitmesini bekleyin. Betik bu bilgisayara uygun kurulum paketini otomatik olarak seçer, indirir, sağlama toplamını doğrular ve kurar.

   Terminal `Waiting up to 300 seconds` gösteriyorsa sistemin paket yöneticisini başka bir program kullanıyordur. Betik o program bittikten sonra devam eder.

1. Terminal `http://` ile başlayan ve `?token=` içeren bir adres yazdırdığında kurulum tamamlanmıştır. Bilgisayarın kaç ağ portu varsa terminal o kadar adres yazdırır.

   ```text
   Installed neutrino-hub_0.6.0_amd64.deb
     The hub's service asks the same questions in a browser at:

       http://192.168.1.20:8080/?token=<wizard-token>

   NEUTRINO ─────────────────────────────────────
   ...
     Press Enter to begin:
   ```

Son satır `Press Enter to begin:` olur. Bu noktada Enter tuşuna basmayın. Enter tuşuna basarsanız sorular terminalde sorulur. Terminali açık bırakın ve tarayıcıda devam edin.

## Kurulum sihirbazını tamamlama

**Bu makineyi yapılandır** düğmesinden sonra sihirbaz toplam 7 ekrandan oluşur. Her ekranda ilerlemek için **İleri**, önceki ekrana dönmek için **Geri** düğmesine tıklayın. Son ekranda onaylayana kadar sihirbaz sisteme hiçbir şey yazmaz.

Sihirbaz ve panel ekranınızda varsayılan olarak koyu temada açılır. Bu sayfadaki resimler kolay okunsun diye açık temadadır. Düğmeler ve yazılar aynıdır.

1. Terminalin yazdırdığı adresi tarayıcıda açın. Satırın tamamını, `?token=` sonrasındaki kısımla birlikte kopyalayın. Adresi bu bilgisayarda veya aynı ağdaki başka bir bilgisayarda açabilirsiniz. Açıldıktan sonra ilk ekranda **Bu makineyi yapılandır** düğmesine tıklayın.

   Tarayıcınızın dili Türkçe değilse bu düğme başka bir dilde görünür, örneğin **Set this box up**. Dili bir sonraki ekranda değiştirebilirsiniz. Sayfa **Bu makine yapılandırılmayı bekliyor** gösteriyorsa adreste token eksiktir. Terminale dönün, satırın tamamını kopyalayıp yeniden açın.

   Sonraki ekran **Dil** ekranıdır. Seçim kutusuna tıklayın, **Türkçe** seçeneğini seçin ve **İleri** düğmesine tıklayın.

   ![Sihirbazın ilk ekranı, yapılandırmayı başlatma düğmesi kırmızıyla işaretli](/guide/en/hub_install_02_wizard_start.webp "Bu makineyi yapılandır düğmesine tıklayın")
   ![Dil seçim kutusu açık, bir dil kırmızıyla işaretli](/guide/en/hub_install_03_language.webp "Türkçe seçeneğini seçin ve İleri düğmesine tıklayın")

1. **Panel için bir parola, kasa için bir parola ifadesi** ekranında panel parolasını ve kasa parola ifadesini belirleyin, ardından **İleri** düğmesine tıklayın.

   - **Panel parolası** panelde oturum açmak için kullanılır ve en az 8 karakter olmalıdır. Altındaki **Yeniden girin** alanına aynı parolayı yazın.
   - **Kasa parola ifadesi** en az 16 karakter olmalı ve küçük harf, büyük harf, rakam ve sembol içermelidir. Bunu da iki kez girin. Bir yere not edin, çünkü yedeği geri yüklerken gerekir. Parola ifadesini unutursanız yedekteki anahtarları geri getiremezsiniz.
   - **Panel için HTTPS** seçeneğini kapalı bırakın. Daha sonra [Ayarlar: yedek, güncelleme, parola](/tr/hub/settings) sayfasında açabilirsiniz.

   Sonraki ekran **Bu makine ne için kullanılacak?** ekranıdır. **Sunucu** seçeneğini seçin ve **İleri** düğmesine tıklayın.

   Sunucu modu bu bilgisayarın ağını değiştirmez ve dizüstü ile masaüstü bilgisayarlar için uygundur. Listedeki diğer seçenekler yalnızca Linux'ta bulunur ve burada gerekmez. Açıklamaları için [Ağ modları: sunucu, yönlendirici, yan ağ geçidi](/tr/hub/network) sayfasına bakın.

   ![İki parola da girilmiş, İleri düğmesi kırmızıyla işaretli](/guide/en/hub_install_05_passwords.webp "İki parolayı belirleyin ve İleri düğmesine tıklayın")
   ![Kullanım amacı ekranı, Sunucu kırmızıyla işaretli](/guide/en/hub_install_06_mode_server.webp "Sunucu seçeneğini seçin ve İleri düğmesine tıklayın")

1. **Hangi portlar?** ekranında hiçbir şeyi değiştirmeden **İleri** düğmesine tıklayın. Burada bu bilgisayarın ağ portları listelenir; **internete çıkar** etiketi, bilgisayarın internete erişmek için kullandığı portu gösterir.

   **Panel portu** (8080) veya **HTTPS portu** (443) başka bir program tarafından kullanılıyorsa yalnızca o zaman numarayı değiştirin. İki port aynı olamaz.

   Sonraki ekran **Proxy üzerinden dışarı çıkış** ekranıdır. **Burada ayarla** seçeneğini kapalı bırakın ve **İleri** düğmesine tıklayın. Gerektiğinde daha sonra [Proxy](/tr/hub/proxy) sayfasında ayarlayabilirsiniz.

   ![Hangi portlar ekranı, İleri düğmesi kırmızıyla işaretli](/guide/en/hub_install_07_network.webp "Değiştirmeden İleri düğmesine tıklayın")
   ![Proxy üzerinden dışarı çıkış ekranı, İleri düğmesi kırmızıyla işaretli](/guide/en/hub_install_08_exit.webp "Kapalı bırakın ve İleri düğmesine tıklayın")

1. **Bu makinedeki hesabınız** ekranında **Hesap** alanında bir hesap zaten seçilidir. Bu genellikle bu bilgisayarda her zaman oturum açtığınız hesaptır. Seçtiğiniz hesap bu makinenin varsayılan hesabı olur ve daha sonra değiştirilemez; terminal ve uygulamalar bu hesapla çalışır.

   Hesabı denetleyin ve **İleri** düğmesine tıklayın. Windows'ta ayrıca **Parola** alanına bu hesabın Windows oturum açma parolasını girin. Normalde PIN ile oturum açıyorsanız da burada parolayı girin.

   ![Hesap ekranı, İleri düğmesi kırmızıyla işaretli](/guide/en/hub_install_12_account.webp "Hesabı kontrol edin ve İleri düğmesine tıklayın")

   **İleri** düğmesine tıkladığınızda hub önce bu hesabın oturum açıp açamadığını test eder. Test başarısız olursa sihirbaz bu ekranda kalır ve altında nedenini gösterir, örneğin Windows'un bu parolayı kabul etmemesi.

1. **Hazır** ekranında seçimlerinizi denetleyin; **Varsayılan hesap** satırı önceki ekranda seçtiğiniz hesaptır. Ardından yeniden **Bu makineyi yapılandır** düğmesine tıklayın. Hub sisteme ancak bu noktada yazmaya başlar.

   Sayfa **Yapılandırılıyor** olarak değişir ve yürütülen işlemleri adım adım listeler. Yeşil nokta o adımın tamamlandığını gösterir. Yapılandırmanın bitmesini bekleyin.

   ![Hazır ekranı tüm seçimleri listeliyor, yapılandırma düğmesi kırmızıyla işaretli](/guide/en/hub_install_13_ready.webp "Kontrol edin ve Bu makineyi yapılandır düğmesine tıklayın")
   ![Yapılandırılıyor ekranı, ilerleme adım adım görünüyor](/guide/en/hub_install_10_configuring.webp "Yapılandırmanın bitmesini bekleyin")

   Sayfa **bir adım başarısız oldu; çıktı terminalde** gösterirse az önceki terminale dönüp çıktıya bakın. Ardından [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

1. **Bu hub yapılandırıldı** göründüğünde hub kurulmuştur. Sayfa birkaç saniye sonra otomatik olarak panele geçer. Doğrudan **Paneli aç** düğmesine de tıklayabilirsiniz.

   ![Bu hub yapılandırıldı, Paneli aç düğmesi kırmızıyla işaretli](/guide/en/hub_install_11_done.webp)

## Panelde oturum açma

1. **Panel parolası** alanına az önce belirlediğiniz parolayı girin ve **Oturum aç** düğmesine tıklayın.

   ![Oturum açma sayfası, Panel parolası alanı kırmızıyla işaretli](/guide/en/hub_install_12_login.webp "Panel parolasını girin")
   ![Parola girilmiş, Oturum aç düğmesi kırmızıyla işaretli](/guide/en/hub_install_13_login_press.webp "Oturum aç düğmesine tıklayın")

1. **Pano** sayfası açıldığında oturum açmışsınızdır. Kenar çubuğunun alt kısmındaki **Ajanlar** bölümünde bu bilgisayarın adı görünür ve önündeki yeşil nokta çevrimiçi olduğunu gösterir. Sihirbaz bu bilgisayara ajanı zaten kurmuş ve bilgisayarı hub'a eklemiştir.

   ![Oturum açtıktan sonra Pano sayfası](/guide/en/hub_install_14_dashboard.webp)

Paneli daha sonra açmak için terminalin yazdırdığı adresi `?token=` ve sonrasındaki kısım olmadan tarayıcıya girin, örneğin `http://192.168.1.20:8080`.

Adresi unutursanız bu bilgisayarda `sudo nhub open --print` komutunu çalıştırın. Oturum açma sayfası **Tekrarlanan hatalardan sonra kilitlendi.** gösterirse `sudo nhub unlock` komutunu çalıştırın. Windows'ta bu iki komutu yönetici PowerShell penceresinde ve `sudo` olmadan çalıştırın.

## Elle kurma

Betiği çalıştırmak istemiyorsanız kurulum paketini kendiniz indirebilirsiniz.

1. Yayın sayfasını açın: [uluslararası sürüm](https://github.com/iffiX/neutrino/releases/latest) veya [Çin sürümü](https://cnb.cool/iffi-X/neutrino/-/releases). Bu bilgisayara uygun `.deb`, `.rpm`, `.pkg.tar.zst`, `.pkg` veya `.msi` dosyasını indirin. Dosya adı `neutrino-hub` ile başlar.
1. Dosyayı kurun. Komutlarda `<file>` yerine dosyanın adını yazın. Debian tabanlı sistemlerde `sudo apt install ./<file>`, RHEL tabanlı sistemlerde `sudo dnf install ./<file>`, Arch tabanlı sistemlerde `sudo pacman -U <file>` komutunu çalıştırın. macOS ve Windows'ta dosyayı açın.
1. Linux'ta `sudo nhub setup` komutunu çalıştırın. macOS ve Windows'ta **Neutrino Hub** uygulamasını açın. Ardından kurulum sihirbazını önceki bölümdeki adımlarla tamamlayın.

`dpkg -i` ve `rpm -i` kullanmayın, çünkü bağımlılıkları kurmazlar. RHEL tabanlı sistemlerde önce EPEL yazılım deposunu etkinleştirin. Kurulum betiği bunu otomatik olarak yapar. Elle kuruyorsanız kendiniz etkinleştirmeniz gerekir.
