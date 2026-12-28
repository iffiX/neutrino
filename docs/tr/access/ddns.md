---
description: "Neutrino Hub, evinizin değişen adresini Cloudflare, Alibaba Cloud, DNSPod veya Hurricane Electric'teki alan adınıza yazar. Cihazlar eve bir adla ulaşır."
---

# DDNS

DDNS, hub'a bir alan adıyla ulaşılan dış erişim yoludur. Hub, genel adresini bu adın A ve AAAA kayıtlarına yazar. Adres değiştiğinde kayıtları günceller.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

Hub dört DNS sağlayıcısını destekler: Cloudflare, Alibaba Cloud DNS, Tencent Cloud DNSPod ve Hurricane Electric. Cihazlar hub'a doğrudan bağlanır. Dış ağlardaki ziyaretçiler de paylaşım bağlantılarını açabilir.

## Başlamadan önce

- İnternet bağlantınızın sabit ya da değişen bir genel adresi olmalıdır. Nasıl kontrol edeceğiniz [Doğrudan](/tr/access/direct) sayfasında anlatılır.
- Yönlendiriciniz portlarından birini, yani dış portu, hub'ın bağlantı portuna yönlendirmelidir. Bağlantı portu **Ağ** sayfasının **Portlar** bölümündedir ve varsayılan değeri 8443'tür. Dış port da genellikle 8443'tür. Bu ayar Doğrudan sayfasında anlatılır.
- Alan adınızın DNS'i bu dört sağlayıcıdan birinde olmalıdır. Hub tek bir ad yazar, örneğin `home.example.com`. Bu adda CNAME kaydı bulunmamalıdır.

## Panelde DDNS'i açma

1. Panelin sol kenar çubuğunda **Dış erişim** sayfasını açın. **Dış erişim ekle** düğmesine tıklayın ve **DDNS** kutusunu işaretleyin. Ardından pencerenin altındaki **Kapat** düğmesine tıklayın.

   ![Dış erişim ekle listesi, DDNS kırmızıyla işaretli](/guide/en/access_ddns_01_add.webp)

1. **DDNS** kartındaki **Etkinleştir** anahtarını açın, ardından **Dış erişimi uygula** düğmesine tıklayın.

   ![DDNS kartının Etkinleştir anahtarı kırmızıyla işaretli](/guide/en/access_ddns_02_enable.webp)

1. Kartların altında **Durum** ve **Ayarlar** bölümleri belirir. Durum alanında **Yapılandırılmadı** görünür.

   ![Durum bölümünde Yapılandırılmadı görünüyor](/guide/en/access_ddns_03_status.webp)

## Sağlayıcının anahtarını alma

**Ayarlar** bölümünde **Sağlayıcı** listesinden alan adınızın DNS'ini çalıştıran şirketi seçin. Ardından anahtarı almak için o sağlayıcının bölümünü izleyin.

![Sağlayıcı listesi, dört seçenek kırmızıyla işaretli](/guide/en/access_ddns_10_provider.webp)

### Cloudflare

Cloudflare, iki izni olan bir API token'ı kullanır: Zone / DNS / Edit ve Zone / Zone / Read.

1. [Cloudflare](https://dash.cloudflare.com/) sitesinde oturum açın ve kullanıcı ayarlarınızı açın. **API credentials** altında **API tokens** öğesini seçin, ardından **Create token** düğmesine tıklayın.

   ![API tokens sayfası, Create token kırmızıyla işaretli](/guide/en/access_ddns_30_cloudflare_tokens.webp)

1. **Token name** alanına `neutrino` girin. **Policies** altında **Include** ve **All zones** değerlerini bırakın ya da alan adınızı seçin. Arama kutusunda `DNS` arayın. **DNS** satırında **Edit**, **Zone** satırında **Read** kutusunu işaretleyin.

   ![İzin listesi, DNS Edit ve Zone Read seçili, kırmızıyla işaretli](/guide/en/access_ddns_31_cloudflare_permissions.webp)

1. Sayfanın altındaki düğmeyle token'ı oluşturun ve gösterilen token'ı kopyalayın. Cloudflare token'ı yalnızca bu sayfada gösterir.

1. Panelde **Sağlayıcı** olarak **Cloudflare** seçin. Token'ı **API token'ı** alanına yapıştırın.

   ![Sağlayıcı Cloudflare, API token'ı satırı kırmızıyla işaretli](/guide/en/access_ddns_19_cloudflare.webp)

### Alibaba Cloud DNS

Alibaba Cloud, AliyunDNSFullAccess ilkesine sahip bir RAM kullanıcısının AccessKey anahtarını kullanır.

1. Alibaba Cloud konsolunda **云解析 DNS** (Cloud DNS) içindeki **公网权威解析** (Genel yetkili DNS) sayfasını açın. Alan adınız listede yoksa **添加域名** (Alan adı ekle) düğmesine tıklayın.

   ![Cloud DNS listesi, Alan adı ekle düğmesi kırmızıyla işaretli](/guide/zh/access_ddns_20_add_domain.webp)

1. Alan adını girin. **绑定实例** (Örnek) alanında **免费版** (Ücretsiz) seçin, ardından **确定** (Tamam) düğmesine tıklayın. Başka bir yerde kayıtlı bir alan adının ad sunucularını, Alibaba Cloud'un listelediği sunucularla değiştirmeniz gerekir.

   ![Ücretsiz örnek kırmızıyla işaretli](/guide/zh/access_ddns_21_free_plan.webp "Ücretsiz seçin")
   ![Tamam düğmesi kırmızıyla işaretli](/guide/zh/access_ddns_22_domain_confirm.webp "Tamam düğmesine tıklayın")

1. **RAM 访问控制** (RAM) içinde **用户** (Kullanıcılar) sayfasını açın, ardından **创建用户** (Kullanıcı oluştur) düğmesine tıklayın.

   ![RAM kullanıcılar sayfası, Kullanıcı oluştur düğmesi kırmızıyla işaretli](/guide/zh/access_ddns_23_ram_users.webp)

1. Oturum açma adı olarak `neutrino-ddns` girin. **使用永久 AccessKey 访问** (Kalıcı AccessKey erişimi) ve **我确认必须创建 AccessKey** (AccessKey gerektiğini onaylıyorum) kutularını işaretleyin. **确定** (Tamam) düğmesine tıklayın ve telefonunuza gelen kodu girin.

   ![Kullanıcı oluşturma formu, Tamam düğmesi kırmızıyla işaretli](/guide/zh/access_ddns_24_create_user.webp)

1. Sonuç sayfasının gösterdiği **AccessKey ID** ve **AccessKey Secret** değerlerini kopyalayın. Sayfadan ayrıldıktan sonra Secret bir daha görüntülenemez.

   ![Sonuç sayfası, iki anahtar da gizlenmiş](/guide/zh/access_ddns_25_accesskey.webp)

1. **用户** (Kullanıcılar) sayfasına dönün. `neutrino-ddns` satırında **新增授权** (Yetki ekle) düğmesine tıklayın.

   ![Kullanıcı listesi, Yetki ekle kırmızıyla işaretli](/guide/zh/access_ddns_26_grant.webp)

1. **权限策略** (İlkeler) altında `AliyunDNSFullAccess` ilkesini arayın ve işaretleyin. Ardından **确认新增授权** (Onayla) düğmesine tıklayın.

   ![AliyunDNSFullAccess işaretli](/guide/zh/access_ddns_27_policy.webp "İlkeyi işaretleyin")
   ![Onayla düğmesi kırmızıyla işaretli](/guide/zh/access_ddns_28_confirm_grant.webp "Onayla düğmesine tıklayın")

1. Panelde **Sağlayıcı** olarak **Alibaba Cloud DNS** seçin. **AccessKey ID** ve **AccessKey Secret** alanlarını doldurun.

   ![Sağlayıcı Alibaba Cloud DNS, AccessKey ID satırı kırmızıyla işaretli](/guide/en/access_ddns_29_aliyun.webp)

### Tencent Cloud DNSPod

DNSPod, QcloudDNSPodFullAccess ilkesine sahip bir CAM alt kullanıcısının SecretId ve SecretKey değerlerini kullanır. Alan adınız önceden DNSPod'a eklenmiş olmalıdır.

1. Tencent Cloud konsolunda **访问管理** (CAM) içindeki kullanıcı listesini açın. **新建用户** (Kullanıcı oluştur) düğmesine, ardından **快速创建** (Hızlı oluştur) düğmesine tıklayın.

   ![Kullanıcı oluşturma sayfası, Hızlı oluştur kırmızıyla işaretli](/guide/zh/access_ddns_30_quick_create.webp)

1. Kullanıcı adı olarak `neutrino-ddns` girin ve programlı erişimi seçin. Tek ilke olarak QcloudDNSPodFullAccess ilkesini bırakın. Ardından **创建用户** (Kullanıcı oluştur) düğmesine tıklayın.

1. **成功新建用户** (Kullanıcı oluşturuldu) sayfasında **SecretId** değerini kopyalayın. **显示** (Göster) düğmesine tıklayın ve SecretKey değerini kopyalayın. SecretKey yalnızca oluşturma sırasında görünür.

   ![Oluşturulan kullanıcı, SecretId ve SecretKey gizlenmiş](/guide/zh/access_ddns_31_created.webp)

1. Panelde **Sağlayıcı** olarak **Tencent Cloud DNSPod** seçin. **SecretId** ve **SecretKey** alanlarını doldurun.

   ![Sağlayıcı Tencent Cloud DNSPod, SecretId satırı kırmızıyla işaretli](/guide/en/access_ddns_39_dnspod.webp)

### Hurricane Electric

Hurricane Electric, ücretsiz DNS hizmetini dns.he.net adresinde çalıştırır. Alan adlarını listeleyen bir API'si yoktur. Kaydı orada oluşturursunuz, ardından kaydın tam adını ve DDNS anahtarını panele girersiniz.

1. [dns.he.net](https://dns.he.net/) sitesinde oturum açın ve **Add a new domain** öğesini seçin. Kayıt kuruluşunuzda alan adının ad sunucularını ns1.he.net ile ns5.he.net arasındaki sunucularla değiştirin.

   ![Hurricane Electric ana sayfası, Add a new domain kırmızıyla işaretli](/guide/zh/access_ddns_40_add_domain.webp)

1. **Domain Name** alanına alan adını ya da Hurricane Electric'e devredilmiş bir alt alan adını girin. Ardından **Add Domain!** düğmesine tıklayın.

   ![Alan adı girilmiş, Add Domain! kırmızıyla işaretli](/guide/zh/access_ddns_41_domain_name.webp)

1. Alan adının satırındaki düzenleme simgesine, ardından **New A** öğesine tıklayın.

   ![Düzenleme simgesi kırmızıyla işaretli](/guide/zh/access_ddns_42_edit_zone.webp "Düzenleme simgesine tıklayın")
   ![New A kırmızıyla işaretli](/guide/zh/access_ddns_43_new_a.webp "New A öğesine tıklayın")

1. **Name** alanına tam adı girin, örneğin `home.hetest.neutrinohub.net`. **IPv4 Address** alanına `192.0.2.1` girin. Hub bu adresi gerçek adresle değiştirir.

   **Enable entry for dynamic dns** kutusunu işaretleyin ve **Submit** düğmesine tıklayın. AAAA kaydı için aynı adda **New AAAA** ile aynı adımları yineleyin.

   ![A kaydı formu, dinamik DNS kutusu kırmızıyla işaretli](/guide/zh/access_ddns_44_a_record.webp)

1. Kaydın **DDNS** sütunundaki yenileme simgesine tıklayın. **Generate a key** düğmesine tıklayın, anahtarı kopyalayın ve **Submit** düğmesine tıklayın.

   ![DDNS simgesi kırmızıyla işaretli](/guide/zh/access_ddns_45_ddns_key.webp "DDNS simgesine tıklayın")
   ![Generate a key kırmızıyla işaretli](/guide/zh/access_ddns_46_generate_key.webp "Generate a key düğmesine tıklayın")
   ![Anahtar gizlenmiş, Submit kırmızıyla işaretli](/guide/zh/access_ddns_47_key_submit.webp "Anahtarı kopyalayın, ardından Submit düğmesine tıklayın")

1. Panelde **Sağlayıcı** olarak **Hurricane Electric** seçin. Anahtarı **DDNS anahtarı** alanına yapıştırın. Kaydın tam adını **Ana makine adı** alanına girin.

   ![Sağlayıcı Hurricane Electric, Ana makine adı satırı kırmızıyla işaretli](/guide/en/access_ddns_49_he.webp)

## Adı seçip uygulama

1. Cloudflare, Alibaba Cloud DNS ve Tencent Cloud DNSPod için anahtarı kaydetmek üzere **DDNS'i uygula** düğmesine tıklayın. **Alan adı** listesi anahtarın yönettiği alan adlarını gösterir. Kendi alan adınızı seçin ve **Alt alan adı** alanına bir ad girin, örneğin `home`.

   Altında **Tam ana makine adı** görünür. **Alt alan adı** alanındaki `@`, alan adının kendisi anlamına gelir.

   ![Alan adı listesi, example.com kırmızıyla işaretli](/guide/en/access_ddns_50_zone.webp)

1. **Dış port** alanına yönlendiricinin yönlendirdiği portu girin. Varsayılan değer 8443'tür. Hub'ın bilgisayarının genel IPv6 adresi yoksa **IPv6'yı güncelle (AAAA kaydı)** anahtarını kapatın. **DDNS'i uygula** düğmesine tıklayın.

   ![Doldurulmuş ayarlar, DDNS'i uygula kırmızıyla işaretli](/guide/en/access_ddns_52_apply.webp)

1. Durum önce **Güncelleniyor**, ardından **Güncellendi** gösterir. **Geçerli IPv4** ve **Geçerli IPv6**, kayıtlardaki adreslerdir.

   ![Durum Güncellendi gösteriyor, iki adres ve istemciler için adres görünüyor](/guide/en/access_ddns_53_updated.webp)

**Alan adı** bir liste yerine bir izin cümlesi gösteriyorsa anahtar alan adı listesini okuyamıyordur. Bu izni anahtara ekleyin ve **DDNS'i uygula** düğmesine yeniden tıklayın.

| Durum                    | Anlamı                                                                                                               |
| ------------------------ | -------------------------------------------------------------------------------------------------------------------- |
| **Yapılandırılmadı**     | Anahtar, alan adı, alt alan adı veya ana makine adı eksik ya da IPv4 ve IPv6 güncelleme düğmelerinin ikisi de kapalı |
| **Kasa kilitli**         | Hub kayıtlı anahtarı okuyamıyor                                                                                      |
| **Güncelleniyor**        | Bir değişiklikten sonraki ilk güncelleme bitmedi                                                                     |
| **Güncellendi**          | Kayıtlar hub'ın geçerli adresini içeriyor                                                                            |
| **Güncelleme başarısız** | Sağlayıcı kayıtları yazmadı. Nedeni durumun altında görünür                                                          |

Başarısız bir güncellemenin nedenini [Sorun giderme](/tr/reference/troubleshooting) sayfasında arayın.

## Bağlantıyı doğrulama

Katılmış cihazlar bu adı otomatik olarak alır. Wi-Fi bağlantısı kapalı bir telefonda istemciyi açın ve hub satırındaki **Ayrıntılar** düğmesine dokunun. **Yollar** altındaki DDNS satırında **El sıkışma tamamlandı** görünüyorsa DDNS çalışıyordur.

![İstemci ayrıntılarındaki Yollar bölümü, DDNS satırı kırmızıyla işaretli](/guide/en/access_ddns_60_client_paths.webp)

## Bakım

- **Adres değişimi:** Hub yeni adresi 5 dakika içinde kayıtlara yazar.
- **Bağlantı portunu değiştirme:** Portu **Ağ** sayfasında değiştirdikten sonra yönlendiricideki yönlendirmeyi de aynı porta göre değiştirin.
- **Geçici olarak durdurma:** Karttaki **Etkinleştir** anahtarını kapatın ve **Dış erişimi uygula** düğmesine tıklayın. Ayarlar korunur.
- **Anahtarı değiştirme:** Anahtarın satırında **Değiştir** düğmesine tıklayın. Anahtarı silmek için **Unut** düğmesine tıklayın. Anahtar olmadan hub kayıtları güncellemez.
- **Adı kullanmayı bırakma:** DDNS'i kapatmak ya da anahtarı unutmak sağlayıcıdaki kayıtları silmez. Kayıtları sağlayıcının konsolunda silin.
