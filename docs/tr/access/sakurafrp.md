---
description: "Neutrino Hub, SakuraFrp bağlantısını sizin için kurar. Genel IP adresiniz olmasa da telefonunuz ve dizüstü bilgisayarınız dışarıdayken evdeki bilgisayara ulaşır. Erişim anahtarınızı panele girin."
---

# SakuraFrp

SakuraFrp, üçüncü taraf bir tünel hizmetidir. Hub, SakuraFrp düğümüne bağlanan frpc'yi çalıştırır. Düğüm, genel bir portu hub'ın bağlantı portuna yönlendirir. Cihazlar ile hub arasındaki içerik şifrelidir ve düğüm onu okuyamaz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

| Ücretsiz hesabın kotası | Değer                                           |
| ----------------------- | ----------------------------------------------- |
| Tüneller                | 2, hub 1 tanesini kullanır                      |
| Bant genişliği          | 10 Mibps                                        |
| Trafik                  | Ayda 5 GiB                                      |
| Okuma tarihi            | 2026-12-24; esas kaynak SakuraFrp web sitesidir |

## Hesap açma

1. [SakuraFrp](https://www.natfrp.com/) sitesini açın ve bir hesap oluşturun.

1. Web sitesinde gerçek kimlik doğrulamasını tamamlayın. Ücreti 1 yuandır.

1. Web sitesinden **访问密钥** (Erişim anahtarı) değerinizi kopyalayın.

## Erişim anahtarını kaydetme

1. Panelin sol kenar çubuğunda **Dış erişim** sayfasını seçin. Sayfada **SakuraFrp** kartı yoksa **Dış erişim ekle** düğmesine tıklayın, **SakuraFrp** kutusunu işaretleyin ve **Kapat** düğmesine tıklayın ([Dış erişim yolu seçme](/tr/access/ways_in#dıs-erisimi-acma) sayfasına bakın).

1. **SakuraFrp** kartındaki **Etkinleştir** anahtarını açın, ardından **Dış erişimi uygula** düğmesine tıklayın. **Durum** bölümü belirir ve **Oturum açılmadı** gösterir.

   ![Durum bölümünde Oturum açılmadı görünüyor](/guide/en/access_sakurafrp_01_status.webp)

1. **Hesap** bölümünde anahtarı **Erişim anahtarı** alanına yapıştırın, ardından **Erişim anahtarını kaydet** düğmesine tıklayın. Hub anahtarı SakuraFrp ile doğrular. Doğrulama geçince durum **Etkin, bağlı değil** olarak değişir.

   ![Erişim anahtarı kutusu kırmızıyla işaretli](/guide/en/access_sakurafrp_02_key.webp "Anahtarı yapıştırın")
   ![Anahtar girilmiş, Erişim anahtarını kaydet düğmesi kırmızıyla işaretli](/guide/en/access_sakurafrp_03_save.webp "Erişim anahtarını kaydet düğmesine tıklayın")

## Tünel oluşturma

1. Bağlantı portunu not edin. Port, panelin **Ağ** sayfasındaki **Portlar** bölümündedir. Varsayılan değeri 8443'tür.

1. Anahtarı kaydettikten sonra panel **Tüneller** bölümünü gösterir. Liste boşsa **Konsolu aç: SakuraFrp** düğmesine tıklayın.

1. SakuraFrp web sitesindeki tünel listesinde **创建隧道** (Tünel oluştur) düğmesine tıklayın ve önce bir düğüm seçin. Düğümde zorunlu erişim doğrulaması açık olmamalıdır. Resimde 日本 1 (Japonya 1) düğümü seçilidir. Genellikle bulunduğunuz yere yakın bir düğüm seçin.

   ![Düğüm listesi, Japonya 1 kırmızıyla işaretli](/guide/zh/access_sakurafrp_12_node.webp)

1. Tünel türü olarak **TCP 隧道** (TCP tüneli) seçin. **隧道名** (Tünel adı) alanına bir ad girin, örneğin `neutrino`. **本地端口** (Yerel port) alanına bağlantı portunu girin.

   **本地 IP** (Yerel IP) ve **访问密码** (Erişim parolası) alanlarını boş bırakın. Ardından **创建** (Oluştur) düğmesine tıklayın.

   ![Doldurulmuş tünel oluşturma formu, yerel port ve oluştur düğmesi kırmızıyla işaretli](/guide/zh/access_sakurafrp_14_form.webp)

1. Panele dönün ve **Tüneller** bölümünde **Yenile** düğmesine tıklayın. Liste yalnızca kullanılabilir tünelleri gösterir. Her satırda tünel adı, düğüm, **Bölge** ve **Gecikme** bulunur.

   ![Panelin Tüneller bölümü, neutrino satırı kırmızıyla işaretli](/guide/en/access_sakurafrp_20_tunnels.webp)

1. Tüneli seçin, ardından **Tüneli uygula** düğmesine tıklayın.

   ![neutrino seçili, Tüneli uygula düğmesi kırmızıyla işaretli](/guide/en/access_sakurafrp_21_apply.webp)

1. Durumun **Bağlandı** olmasını bekleyin. Sonuç bir dakika içinde gelir.

   ![Durum alanında Bağlandı görünüyor, istemci adresi bir örnektir](/guide/en/access_sakurafrp_22_connected.webp)

Durumların anlamları şunlardır:

| Durum                               | Anlamı                                                                        |
| ----------------------------------- | ----------------------------------------------------------------------------- |
| **Oturum açılmadı**                 | Hub'da kayıtlı erişim anahtarı yok                                            |
| **Kasa kilitli**                    | Hub anahtarı okuyamıyor                                                       |
| **Etkin, bağlı değil**              | Anahtar kaydedildi ama henüz tünel seçilmedi                                  |
| **Bağlanıyor**                      | İlk denetim henüz bitmedi, sonuç bir dakika içinde gelir                      |
| **Bağlandı**                        | Dış ağlardan bu hub'a bağlanılabiliyor                                        |
| **Yerel port kullanımda**           | Hub'ın frpc için ayırdığı yerel portu başka bir program kullanıyor            |
| **Tünel yapılandırması alınamıyor** | Tünel silindi, anahtarın süresi doldu ya da SakuraFrp yapılandırma döndürmedi |
| **Düğüm tüneli reddetti**           | Genel portu başka bir tünel kullanıyor ya da tünel SakuraFrp'de kapatıldı     |
| **Dış port kapalı**                 | Tünel çalışıyor ama dış ağlardan ona bağlanılamıyor                           |
| **Düğümde oturum açılamadı**        | Düğüm bu hesabı kabul etmiyor                                                 |
| **Düğüme ulaşılamıyor**             | Hub düğüme bağlanamıyor ya da bağlantı koptu                                  |

## Bağlantıyı doğrulama

Katılmış cihazlar bu adresi otomatik olarak alır, onları yeniden katmanız gerekmez. Telefonun Wi-Fi bağlantısını kapatın ve mobil veriyle istemciyi açın. Hub satırında **Bağlı · SakuraFrp** yazıyorsa yapılandırma başarılıdır.

![Hub satırında Bağlı ve SakuraFrp yazıyor](/guide/en/access_sakurafrp_09_client_connected.webp)

## Bakım

- **Tüneli değiştirme veya kartı kapatma:** Bu tünel üzerinden bağlı istemcilerin bağlantısı kesilir. Başka bir dış erişim yolu da açıksa istemciler otomatik olarak yeniden bağlanır.
- **Bağlantı portunu değiştirme:** **Ağ** sayfasında bağlantı portunu değiştirdikten sonra SakuraFrp konsolunda yerel portu da değiştirin. Ardından **Yenile** ve **Tüneli uygula** düğmelerine tıklayın.
- **Geçici olarak durdurma:** Karttaki **Etkinleştir** anahtarını kapatın. Hub hesabı ve tüneli korur.
- **Erişim anahtarını değiştirme:** **Erişim anahtarı** satırında **Değiştir** düğmesine tıklayın, yeni anahtarı yapıştırın ve **Erişim anahtarını kaydet** düğmesine tıklayın.
- **Bu hesabı kullanmayı bırakma:** **Erişim anahtarı** satırında **Unut** düğmesine, ardından açılan pencerede yine **Unut** düğmesine tıklayın. Tünel durur ve SakuraFrp üzerinden bağlı istemcilerin bağlantısı kesilir.
