---
description: "Neutrino Hub, ChmlFrp bağlantısını sizin için kurar. Genel IP adresiniz olmasa da telefonunuz ve dizüstü bilgisayarınız dışarıdayken evdeki bilgisayara ulaşır. QZhua hesabıyla oturum açın."
---

# ChmlFrp

ChmlFrp, frp düğümleri çalıştıran üçüncü taraf bir hizmettir. frp, açık kaynaklı bir port yönlendirme programıdır. ChmlFrp'nin hesap hizmetinin adı QZhua hesabıdır.

Hub, frpc'yi bir ChmlFrp düğümüne bağlanacak şekilde çalıştırır. Düğüm, genel bir portu hub'ın bağlantı portuna yönlendirir. Cihazlar ile hub arasındaki içerik şifrelidir ve düğüm onu okuyamaz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| Ücretsiz hesabın kotası | Değer                                                  |
| ----------------------- | ------------------------------------------------------ |
| Tüneller                | 4, hub 1 tanesini kullanır                             |
| Bant genişliği          | Çin içindeki düğümlerde 8 Mbps, dışındakilerde 32 Mbps |
| Okuma tarihi            | 2026-12-24; esas kaynak ChmlFrp web sitesidir          |

## Hesap açma

1. [ChmlFrp](https://www.chmlfrp.net/) sitesini açın ve bir hesap oluşturun.

1. ChmlFrp konsolunda oturum açın. **个人资料** (Profil) sayfasında gerçek kimlik doğrulamasını tamamlayın.

## Panelde oturum açma

1. Panelin sol kenar çubuğunda **Dış erişim** sayfasını açın. **Dış erişim ekle** düğmesine tıklayın ve **ChmlFrp** kutusunu işaretleyin. Ardından pencerenin altındaki **Kapat** düğmesine tıklayın.

   ![Dış erişim ekle listesi, ChmlFrp kırmızıyla işaretli](/guide/en/access_chmlfrp_01_add.webp)

1. **ChmlFrp** kartındaki **Etkinleştir** anahtarını açın, ardından **Dış erişimi uygula** düğmesine tıklayın.

   ![ChmlFrp kartının Etkinleştir anahtarı kırmızıyla işaretli](/guide/en/access_chmlfrp_02_enable.webp)

1. Kartların altında **Durum** bölümü belirir ve **Oturum açılmadı** gösterir.

   ![Durum bölümünde Oturum açılmadı görünüyor](/guide/en/access_chmlfrp_03_status.webp)

1. **Hesap** bölümünde **Oturum aç** düğmesine tıklayın. Tarayıcı, QZhua hesabını yeni bir sekmede açar. **Hesap** altında **ChmlFrp API kullanılır, QZhua hesabıyla oturum açılır** satırı her zaman görünür.

   ![Hesap bölümü, Oturum aç düğmesi kırmızıyla işaretli](/guide/en/access_chmlfrp_04_login.webp)

1. Yeni sekmede ChmlFrp hesabınızla QZhua hesabına oturum açın. Sayfada **ChmlFrpLauncher 请求访问你的账号** (ChmlFrpLauncher hesabınıza erişim istiyor) yazar. 5 dakika içinde **确认授权** (Yetkilendirmeyi onayla) düğmesine tıklayın. Bu sırada panel **Oturum açmayı ChmlFrp sayfasında onaylayın.** iletisini gösterir.

   Sekme kapandıysa **Oturum açma sayfasını yeniden aç** düğmesine tıklayın. 5 dakika geçerse panel **Oturum açma 5 dakika içinde onaylanmadı.** iletisini gösterir. Bu durumda **Oturum aç** düğmesine yeniden tıklayın.

   ![QZhua hesabının cihaz onay sayfası, onay düğmesi kırmızıyla işaretli](/guide/zh/access_chmlfrp_05_confirm.webp)

1. Oturum açılınca **Oturum aç** düğmesi **Oturumu kapat** olur. Durum **Etkin, bağlı değil** olarak değişir.

   ![Hesap bölümü, Oturumu kapat düğmesi kırmızıyla işaretli](/guide/en/access_chmlfrp_06_signed_in.webp)

Oturum geçersiz olursa panel **Oturumun süresi doldu. Tünel çalışmaya devam eder; başka bir tünel seçmek için yeniden oturum açın.** iletisini gösterir. Yeniden oturum açmak için **Oturum aç** düğmesine tıklayın.

## ChmlFrp'de tünel oluşturma

1. Bağlantı portunu not edin. Port, panelin **Ağ** sayfasındaki **Portlar** bölümündedir. Varsayılan değeri 8443'tür.

1. Oturum açtıktan sonra panel **Tüneller** bölümünü gösterir. Liste boşsa **Konsolu aç: ChmlFrp** düğmesine tıklayın.

1. ChmlFrp konsolunda solda **隧道管理** (Tünel yönetimi) ve **隧道列表** (Tünel listesi) öğelerini sırayla seçin. Ardından **添加隧道** (Tünel ekle) düğmesine tıklayın.

   ![ChmlFrp'nin tünel listesi, Tünel ekle düğmesi kırmızıyla işaretli](/guide/zh/access_chmlfrp_10_list.webp)

1. **选择节点** (Düğüm seçin) bölümünde **非会员节点** (Üye olmayanlar için düğümler) grubunu açın. Genellikle bulunduğunuz yere yakın bir düğüm seçin. Resimde 中国上海 (Şanghay) seçilidir.

   ![Düğüm listesi, Şanghay kırmızıyla işaretli](/guide/zh/access_chmlfrp_11_node.webp)

1. Sayfa düğümün ayrıntılarını gösterir. **继续** (Devam) düğmesine tıklayın.

1. **隧道名称** (Tünel adı) alanına bir ad girin, örneğin `neutrino`. **本地IP** (Yerel IP) alanını `127.0.0.1`, **端口类型** (Port türü) alanını **TCP** olarak bırakın. **内网端口** (Yerel port) alanına bağlantı portunu girin.

   **外网端口** (Uzak port) alanındaki rastgele sayıyı bırakın. Ardından **确定** (Tamam) düğmesine tıklayın.

   ![Doldurulmuş tünel formu, yerel port ve Tamam düğmesi kırmızıyla işaretli](/guide/zh/access_chmlfrp_12_form.webp)

1. Tünel listede **离线** (Çevrimdışı) olarak görünür, çünkü hub henüz ona bağlanmadı.

   ![Tünel listesindeki yeni neutrino tüneli kırmızıyla işaretli](/guide/zh/access_chmlfrp_13_created.webp)

## Panelde tüneli seçme

1. Panele dönün ve **Tüneller** bölümünde **Yenile** düğmesine tıklayın. Liste yalnızca **内网端口** (Yerel port) değeri bağlantı portu olan TCP tünellerini gösterir. Her satırda tünel adı, düğüm, **Bölge** ve **Gecikme** bulunur.

   ![Panelin Tüneller bölümü, yeni tünelinizin satırı kırmızıyla işaretli](/guide/en/access_chmlfrp_20_tunnels.webp)

1. Tüneli seçin, ardından **Tüneli uygula** düğmesine tıklayın.

   ![Yeni tüneliniz seçili, Tüneli uygula düğmesi kırmızıyla işaretli](/guide/en/access_chmlfrp_21_apply.webp)

1. Durumun **Bağlandı** olmasını bekleyin. Sonuç bir dakika içinde görünür.

   ![Durum alanında Bağlandı görünüyor, istemci adresi bir örnektir](/guide/en/access_chmlfrp_22_connected.webp)

Durumların anlamları şunlardır:

| Durum                               | Anlamı                                                                            |
| ----------------------------------- | --------------------------------------------------------------------------------- |
| **Oturum açılmadı**                 | ChmlFrp'de henüz oturum açmadınız                                                 |
| **Kasa kilitli**                    | Hub oturum bilgilerini okuyamıyor                                                 |
| **Etkin, bağlı değil**              | Oturum açtınız, henüz tünel seçilmedi                                             |
| **Bağlanıyor**                      | İlk denetim henüz bitmedi, sonuç bir dakika içinde görünür                        |
| **Bağlandı**                        | Dış ağlar bu hub'a bağlanabiliyor                                                 |
| **Yerel port kullanımda**           | Hub'ın frpc için ayırdığı yerel portu başka bir program kullanıyor                |
| **Tünel yapılandırması alınamıyor** | Tünel silindi, oturumun süresi doldu ya da ChmlFrp yapılandırma döndürmedi        |
| **Düğüm tüneli reddetti**           | Genel portu başka bir tünel kullanıyor ya da tünel ChmlFrp'de kapatıldı           |
| **Dış port kapalı**                 | Tünel çalışıyor ama dış ağlar ona bağlanamıyor. Başka bir düğümde tünel oluşturun |
| **Düğümde oturum açılamadı**        | Düğüm bu hesabı reddediyor                                                        |
| **Düğüme ulaşılamıyor**             | Hub düğüme bağlanamıyor ya da bağlantı koptu                                      |

## Bağlantıyı doğrulama

Katılmış cihazlar bu adresi otomatik olarak alır. Onları yeniden katmanız gerekmez. İstemcide hub satırındaki **Ayrıntılar** düğmesine tıklayın. **Yollar** altındaki ChmlFrp satırında **El sıkışma tamamlandı** görünüyorsa ChmlFrp çalışıyordur.

![İstemci ayrıntılarındaki Yollar bölümü, ChmlFrp satırı kırmızıyla işaretli](/guide/en/access_chmlfrp_30_client_paths.webp)

## Bakım

- **Tüneli değiştirme veya kartı kapatma:** Bu tünel üzerinden bağlı istemcilerin bağlantısı kesilir. Başka bir dış erişim yolu açıksa istemciler otomatik olarak yeniden bağlanır.
- **Bağlantı portunu değiştirme:** Portu **Ağ** sayfasında değiştirdikten sonra ChmlFrp konsolunda tünelin yerel portunu da değiştirin. Ardından **Yenile** ve **Tüneli uygula** düğmelerine tıklayın.
- **Geçici olarak durdurma:** Karttaki **Etkinleştir** anahtarını kapatın. Hub hesabı ve tüneli saklar.
- **Bu hesabı kullanmayı bırakma:** **Oturumu kapat** düğmesine tıklayın. Hub oturum bilgilerini ve seçili tüneli siler. Yetki QZhua hesabınızda kalır.

  [QZhua hesabı](https://account.qzhua.net/) konsolunu açın ve yetkili uygulamalar altında ChmlFrpLauncher yetkisini kaldırın. Tünelin kendisini ChmlFrp konsolunda silin.
