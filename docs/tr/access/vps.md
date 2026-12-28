---
description: "Neutrino Hub kendi VPS'inizi SSH rölesine dönüştürür. Hub VPS'e kendisi bağlanır, bu yüzden telefonunuz ve dizüstü bilgisayarınız genel IP olmadan eve ulaşır."
---

# SSH rölesi

SSH rölesi, cihazları kendi VPS'iniz üzerinden hub'a bağlayan bir dış erişim yoludur. Hub VPS'e SSH ile bağlanır. VPS de bir dış portu hub'ın bağlantı portuna yönlendirir.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

Tüm trafik VPS üzerinden gider. İçerik şifrelidir, bu yüzden VPS onu okuyamaz. Dış ağlardaki ziyaretçiler de paylaşım bağlantılarını açabilir.

Genel adresi olan, OpenSSH çalıştıran ve SSH ayarlarını değiştirebildiğiniz bir sunucu gerekir. Bazı sağlayıcılar port yönlendirmeyi kısıtlar. Bu yüzden önce sağlayıcınızın koşullarını okuyun. Hub VPS üzerinde hiçbir komut çalıştırmaz. Sonraki ayarları kendiniz yaparsınız.

## VPS'i ayarlama

Parola yerine anahtarla oturum açın. Parolayla oturum açmanın açık olduğu genel bir sunucuda başkaları parolayı tahmin etmeyi sürekli dener.

Sonraki ayarlarda örnek hesap `relay`, örnek dış port `8443` olarak kullanılır:

- Hesabı oturum açma kabuğu olmadan oluşturun.
- Bir anahtar çifti oluşturun ve genel anahtarı hesabın `authorized_keys` dosyasına ekleyin. Genel anahtarın önüne `restrict,port-forwarding,permitlisten="8443"` yazabilirsiniz. Böylece anahtar yalnızca bu portu yönlendirebilir.
- SSH ayarlarında `GatewayPorts` değerini `clientspecified` yapın. Böylece port genel adreste dinler. Ardından SSH'ı yeniden başlatın.
- Aynı ayarlara `ClientAliveInterval 15` ve `ClientAliveCountMax 3` satırlarını ekleyin, ardından SSH'ı yeniden başlatın. Hub'ın bağlantısı kopabilir, örneğin ağ değiştiğinde. Sunucu bu durumda eski bağlantıyı yaklaşık 45 saniyede temizler ve portu boşaltır. Bu iki ayar olmadan eski bağlantı portu tutar ve hub her yeniden bağlandığında durum **Sunucu dinlemeye izin vermedi** olur.
- Sağlayıcının konsolunda TCP `8443` portunu açın. Sunucuda bir güvenlik duvarı çalışıyorsa portu orada da açın.

## Oturum açma kimlik bilgilerini kaydetme

1. Panelin sol kenar çubuğunda **Kimlik bilgileri** öğesini seçin. Anahtarla oturum açıyorsanız **Anahtar ekle** düğmesine tıklayın. **Ad** alanına bir ad girin ve özel anahtar dosyasının tüm içeriğini **Özel anahtar** alanına yapıştırın. Ardından **Anahtarı kaydet** düğmesine tıklayın.

   ![Kimlik bilgileri sayfası, Anahtar ekle düğmesi kırmızıyla işaretli](/guide/en/hub_add_machine_05_credentials.webp "Anahtar ekle düğmesine tıklayın")
   ![Yeni anahtar formu, Anahtarı kaydet düğmesi kırmızıyla işaretli](/guide/en/hub_add_machine_06_key_form.webp "Formu doldurun ve Anahtarı kaydet düğmesine tıklayın")

1. Parolayla oturum açıyorsanız bunun yerine **Giriş bilgisi ekle** düğmesine tıklayın ve hesabın parolasını kaydedin. Ardından **Giriş bilgisini kaydet** düğmesine tıklayın.

   ![Yeni giriş bilgisi formu, kaydet düğmesi kırmızıyla işaretli](/guide/en/hub_add_machine_07_login_form.webp)

## VPS'e bağlanma

1. Sol kenar çubuğunda **Dış erişim** öğesini seçin. Sayfada **SSH rölesi** kartı yoksa **Dış erişim ekle** düğmesine tıklayın, **SSH rölesi** seçeneğini işaretleyin ve **Kapat** düğmesine tıklayın. Ayrıntılar [Dış erişim yolu seçme](/tr/access/ways_in#dıs-erisimi-acma) sayfasındadır.

1. **SSH rölesi** kartının **Etkinleştir** anahtarını açın, ardından **Dış erişimi uygula** düğmesine tıklayın. **Durum** ve **Ayarlar** bölümleri görünür. Durum alanında **Yapılandırılmadı** görünür.

   ![Durum bölümünde Yapılandırılmadı görünüyor](/guide/en/access_vps_05_status.webp)

1. **Ayarlar** bölümünde **Sunucu** (VPS'in adresi), **SSH portu**, **Hesap** (`relay`) ve **Dış port** (`8443`) alanlarını doldurun. **Kimlik bilgisi** alanında **SSH anahtarı** ya da **Parola** seçeneğini seçin ve kaydettiğiniz kimlik bilgisini seçin. Ardından **SSH rölesini uygula** düğmesine tıklayın.

   ![SSH rölesi ayarlar formu](/guide/en/access_vps_06_settings.webp "Bu formu doldurun")
   ![Doldurulmuş ayarlar, SSH rölesini uygula düğmesi kırmızıyla işaretli](/guide/en/access_vps_07_filled.webp "SSH rölesini uygula düğmesine tıklayın")

1. Durumun **Bağlandı** olmasını bekleyin. Sonuç bir dakika içinde görünür.

   ![SSH rölesinin durumunda Bağlandı görünüyor](/guide/en/access_vps_08_connected.webp)

Durumların anlamları şunlardır:

| Durum                             | Anlamı                                                                                                                        |
| --------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| **Bağlanıyor**                    | İlk denetim henüz bitmedi; sonuç bir dakika içinde görünür                                                                    |
| **Bağlandı**                      | Dış ağlar bu hub'a bağlanabiliyor                                                                                             |
| **Yapılandırılmadı**              | Sunucu, hesap ya da kimlik bilgisi boş veya kimlik bilgisi silindi                                                            |
| **Kasa kilitli**                  | Hub anahtarı ya da parolayı okuyamıyor                                                                                        |
| **Kimlik doğrulama başarısız**    | Sunucu anahtarı ya da parolayı reddediyor                                                                                     |
| **Sunucu dinlemeye izin vermedi** | Sunucu portta dinlemeye izin vermiyor, portu başka bir program kullanıyor ya da hub'ın eski bir bağlantısı portu hâlâ tutuyor |
| **Dış port kapalı**               | Genellikle `GatewayPorts` kapalıdır ya da güvenlik duvarı portu engelliyordur                                                 |
| **Ana makine anahtarı değişti**   | Sunucunun anahtarı hub'ın kaydettiği anahtardan farklı                                                                        |
| **Sunucuya ulaşılamıyor**         | SSH sunucuya bağlanamıyor ya da bağlantı koptu                                                                                |

## Bağlantıyı doğrulama

Katılmış cihazlar bu adresi otomatik olarak alır. Onları yeniden katmanız gerekmez. Telefonda sanal ağın bağlantısını kesin ve Wi-Fi'yi kapatın. Hub satırında **Bağlı · SSH rölesi** görünüyorsa röle çalışıyordur.

![Hub satırı Bağlı ve SSH rölesi gösteriyor](/guide/en/access_vps_09_client_connected.webp)

## Bakım

- **Ayarları uygulama:** **SSH rölesini uygula** düğmesine her tıkladığınızda röle üzerinden bağlı istemcilerin bağlantısı kesilir ve yeniden kurulur.
- **Sunucuyu değiştirme:** Yeni **Sunucu** adresini girin ve uygulayın.
- **Aynı adreste sistem yeniden kuruldu:** VPS'i önceki adımlarla yeniden ayarlayın. Ardından **Ana makine anahtarını unut** düğmesine tıklayın ve açılan iletişim kutusunda **Unut** düğmesine tıklayın.
- **Artık gerekmiyor:** Kartın **Etkinleştir** anahtarını kapatın ve **Dış erişimi uygula** düğmesine tıklayın. Ardından VPS'teki `relay` hesabını silin ve röle için değiştirdiğiniz SSH ayarlarını geri alın.
