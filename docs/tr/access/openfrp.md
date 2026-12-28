---
description: "Neutrino Hub, OpenFrp bağlantısını sizin için kurar. Genel IP adresiniz olmasa da telefonunuz ve dizüstü bilgisayarınız dışarıdayken evdeki bilgisayara ulaşır. OpenFrp'de panelden oturum açın."
---

# OpenFrp

OpenFrp, üçüncü taraf bir tünel hizmetidir. Hub, OpenFrp düğümüne bağlanan frpc'yi çalıştırır. Düğüm, genel bir portu hub'ın bağlantı portuna yönlendirir. Cihazlar ile hub arasındaki içerik şifrelidir ve düğüm onu okuyamaz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

| Ücretsiz hesabın kotası | Değer                                         |
| ----------------------- | --------------------------------------------- |
| Bant genişliği          | 12 Mbps                                       |
| Ücretsiz sunucular      | Yoğun saatlerde sık sık aşırı yüklenir        |
| Okuma tarihi            | 2026-12-24; esas kaynak OpenFrp web sitesidir |

## Hesap açma

1. [OpenFrp](https://www.openfrp.net/) sitesini açın ve bir hesap oluşturun.

1. Web sitesinde gerçek kişi doğrulamasını tamamlayın.

## Panelde oturum açma

1. Panelin sol kenar çubuğunda **Dış erişim** sayfasını seçin. Sayfada **OpenFrp** kartı yoksa **Dış erişim ekle** düğmesine tıklayın, **OpenFrp** kutusunu işaretleyin ve **Kapat** düğmesine tıklayın ([Dış erişim yolu seçme](/tr/access/ways_in#dıs-erisimi-acma) sayfasına bakın).

1. **OpenFrp** kartındaki **Etkinleştir** anahtarını açın, ardından **Dış erişimi uygula** düğmesine tıklayın. **Durum** bölümü belirir ve **Oturum açılmadı** gösterir.

   ![Durum bölümünde Oturum açılmadı görünüyor](/guide/en/access_openfrp_01_status.webp)

1. **Hesap** bölümünde **Oturum aç** düğmesine tıklayın. Tarayıcı yeni bir sekme açar. **Hesap** altında her zaman iki satır görünür: **OpenFrp OPENAPI kullanılır** ve **Bu proje topluluğu tarafından geliştirilmektedir. OpenFrp yalnızca düğüm sorunları için teknik destek sunar.** Bu satırlar OpenFrp'nin koşullarının gereğidir.

   ![Hesap bölümü, Oturum aç düğmesi kırmızıyla işaretli](/guide/en/access_openfrp_02_login.webp)

1. Yeni sekmede OpenFrp'de oturum açın ve 5 dakika içinde onaylayın. Bu sırada panel **Oturum açmayı OpenFrp sayfasında onaylayın.** iletisini gösterir. Sekme kapandıysa **Oturum açma sayfasını yeniden aç** düğmesine tıklayın.

1. Oturum açılınca **Oturum aç** düğmesi **Oturumu kapat** olur ve durum **Etkin, bağlı değil** olarak değişir.

   ![Hesap bölümü, Oturumu kapat düğmesi kırmızıyla işaretli](/guide/en/access_openfrp_04_signed_in.webp)

Oturum en fazla 30 gün açık kalır. Süresi dolunca panel **Oturumun süresi doldu. Tünel çalışmaya devam eder; başka bir tünel seçmek için yeniden oturum açın.** iletisini gösterir.

## Tünel oluşturma

1. Bağlantı portunu not edin. Port, panelin **Ağ** sayfasındaki **Portlar** bölümündedir. Varsayılan değeri 8443'tür.

1. Oturum açtıktan sonra panel **Tüneller** bölümünü gösterir. Liste boşsa **Konsolu aç: OpenFrp** düğmesine tıklayın.

1. OpenFrp konsolunda solda **创建隧道** (Tünel oluştur) öğesine tıklayın ve bir düğüm seçin. **满载** (Dolu) ve **无权限** (Yetki yok) kutularının işaretini kaldırın. Listede yalnızca kullanabileceğiniz düğümler kalır.

   Resimde yurt dışı grubundaki 韩国-春川 (Kore-Chuncheon) düğümü seçilidir. Genellikle bulunduğunuz yere yakın bir düğüm seçin.

   ![Tünel oluşturmanın düğüm listesi, Kore-Chuncheon kırmızıyla işaretli](/guide/zh/access_openfrp_12_node.webp)

   Bazı düğümler şifreli trafiği düşürür ve hub bağlanamaz. Bu durumda hub **Dış port kapalı** gösterir. Başka bir düğüm seçip tüneli yeniden oluşturun.

1. **隧道名称** (Tünel adı) alanına bir ad girin, örneğin `neutrino`. **隧道类型** (Tünel türü) alanını **TCP** olarak bırakın. **本地地址** (Yerel adres) alanını `127.0.0.1` olarak bırakın.

   **本地端口** (Yerel port) alanına bağlantı portunu girin. **远程端口** (Uzak port) değerini sağdaki düğmeyle rastgele oluşturun.

   **高级配置** (Gelişmiş ayarlar) bölümünü açın ve **自动 TLS** (Otomatik TLS) seçeneğinin **关闭** (Kapalı) olduğunu kontrol edin. Ardından **创建** (Oluştur) düğmesine tıklayın.

   ![Doldurulmuş tünel oluşturma formu, yerel port, otomatik TLS ve oluştur düğmesi kırmızıyla işaretli](/guide/zh/access_openfrp_14_form.webp)

1. Panele dönün ve **Tüneller** bölümünde **Yenile** düğmesine tıklayın. Liste yalnızca kullanılabilir tünelleri gösterir. Her satırda tünel adı, düğüm, **Bölge** ve **Gecikme** bulunur.

   ![Panelin Tüneller bölümü, neutrino satırı kırmızıyla işaretli](/guide/en/access_openfrp_20_tunnels.webp)

1. Tüneli seçin, ardından **Tüneli uygula** düğmesine tıklayın.

   ![neutrino seçili, Tüneli uygula düğmesi kırmızıyla işaretli](/guide/en/access_openfrp_21_apply.webp)

1. Durumun **Bağlandı** olmasını bekleyin. Sonuç bir dakika içinde gelir.

   ![Durum alanında Bağlandı görünüyor, istemci adresi bir örnektir](/guide/en/access_openfrp_22_connected.webp)

Durumların anlamları şunlardır:

| Durum                               | Anlamı                                                                                                                                        |
| ----------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| **Oturum açılmadı**                 | OpenFrp'de henüz oturum açmadınız                                                                                                             |
| **Kasa kilitli**                    | Hub oturum bilgilerini okuyamıyor                                                                                                             |
| **Etkin, bağlı değil**              | Oturum açtınız ama henüz tünel seçmediniz                                                                                                     |
| **Bağlanıyor**                      | İlk denetim henüz bitmedi, sonuç bir dakika içinde gelir                                                                                      |
| **Bağlandı**                        | Dış ağlardan bu hub'a bağlanılabiliyor                                                                                                        |
| **Yerel port kullanımda**           | Hub'ın frpc için ayırdığı yerel portu başka bir program kullanıyor                                                                            |
| **Tünel yapılandırması alınamıyor** | Tünel silindi, oturumun süresi doldu ya da OpenFrp yapılandırma döndürmedi                                                                    |
| **Düğüm tüneli reddetti**           | Genel portu başka bir tünel kullanıyor ya da tünel OpenFrp'de kapatıldı                                                                       |
| **Dış port kapalı**                 | Tünel çalışıyor ama dış ağlardan ona bağlanılamıyor. Bazı düğümler şifreli trafiği düşürür, bu durumda başka bir düğümde yeni tünel oluşturun |
| **Düğümde oturum açılamadı**        | Düğüm bu hesabı kabul etmiyor                                                                                                                 |
| **Düğüme ulaşılamıyor**             | Hub düğüme bağlanamıyor ya da bağlantı koptu                                                                                                  |

## Bağlantıyı doğrulama

Katılmış cihazlar bu adresi otomatik olarak alır, onları yeniden katmanız gerekmez. Telefonun Wi-Fi bağlantısını kapatın ve mobil veriyle istemciyi açın. Hub satırında **Bağlı · OpenFrp** yazıyorsa yapılandırma başarılıdır.

![Hub satırında Bağlı ve OpenFrp yazıyor](/guide/en/access_openfrp_09_client_connected.webp)

## Bakım

- **Tüneli değiştirme veya kartı kapatma:** Bu tünel üzerinden bağlı istemcilerin bağlantısı kesilir. Başka bir dış erişim yolu da açıksa istemciler otomatik olarak yeniden bağlanır.
- **Bağlantı portunu değiştirme:** **Ağ** sayfasında bağlantı portunu değiştirdikten sonra OpenFrp konsolunda yerel portu da değiştirin. Ardından **Yenile** ve **Tüneli uygula** düğmelerine tıklayın.
- **Geçici olarak durdurma:** Karttaki **Etkinleştir** anahtarını kapatın. Hub hesabı ve tüneli korur.
- **Bu hesabı kullanmayı bırakma:** **Oturumu kapat** düğmesine, ardından açılan pencerede yine **Oturumu kapat** düğmesine tıklayın.
