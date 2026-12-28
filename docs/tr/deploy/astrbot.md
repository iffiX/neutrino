---
title: "Tek tıkla AstrBot dağıtımı"
description: "Neutrino Hub, AstrBot'u Windows, macOS ya da Linux'a tek tıkla dağıtır: QQ, WeChat, Telegram ve Slack için hub'ın AI modelleriyle yanıt veren sohbet botları."
---

# AstrBot

AstrBot, büyük dil modellerini QQ, WeChat, Telegram ve Slack gibi sohbet uygulamalarına bağlayan bir sohbet botu platformudur. Kendi web yönetim konsolu vardır. Botları hub'ın AI ağ geçidindeki modellerle yanıt verir.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.2" />

AstrBot [Konteynerler](/tr/deploy/containers) içinde çalışır. Her makinede yalnızca bir örneği çalışır. Onu açan herkes aynı botları, konuşmaları ve eklentileri görür.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64, arm64      | 0.6.2                   |
| Windows | amd64             | 0.6.2                   |
| macOS   | Apple çipi, Intel | 0.6.2                   |

## Kurulum

AstrBot, varsayılan hesabın **AI araçları hub'ın ağ geçidini kullanır** alanında, **Diğer uygulamalar** sekmesindeki **AstrBot** satırını izler. Satır açıkken botların modelleri AI ağ geçidinden gelir. Başlamadan önce [AI ağ geçidi](/tr/hub/ai_gateway) sayfasında bir API anahtarı ya da abonelik hesabı ekleyin.

Satır, **Yükle** düğmesine tıkladıktan sonra görünür. Ardından makine sayfasında varsayılan hesabı düzenleyin ve satırı açın; adımlar [Hub'a katılmış makineler](/tr/hub/ai_gateway#hub-a-katılmıs-makineler) bölümündedir.

1. Paneli bir tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde uygulamayı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **AstrBot** kartını seçin. Kartta **Gerekenler: Konteynerler** yazar. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_astrbot_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, AstrBot kartı kırmızıyla işaretli](/guide/en/deploy_astrbot_02_catalog.webp "AstrBot kartını seçin")
   ![AstrBot kartı vurgulanmış, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_astrbot_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **AstrBot** satırını seçin; sağda modülün sekmesi açılır. **Yükle** düğmesine tıklayın. Konteynerler henüz kurulu değilse önce bir onay iletişim kutusu açılır ve **Evet** iki modülü birlikte kurar. Resimlerde Konteynerler zaten kurulu olduğu için onay iletişim kutusu açılmaz.

   ![Modül listesi, AstrBot satırı kırmızıyla işaretli](/guide/en/deploy_astrbot_04_tab.webp "AstrBot satırına tıklayın")
   ![AstrBot sekmesinde kurulu değil durumu görünüyor, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_astrbot_05_install.webp "Yükle düğmesine tıklayın")

1. Windows ve macOS'ta ilk kurulum bunun ardından **Çalıştırma ayarları** iletişim kutusunu açar; Linux'ta bu iletişim kutusu yoktur. **CPU sayısı**, **Bellek (GiB)** ve **Disk sınırı (GiB)** değerlerini denetleyin, ardından **Yükle** düğmesine tıklayın. Windows'ta yeniden başlatma gerekirse sekmede **Şimdi yeniden başlat** düğmesi görünür ve kurulum yeniden başlatmadan sonra devam eder. Ayrıntılar için [Konteyner gerektiren uygulamalar](/tr/deploy/on_a_machine#konteyner-gerektiren-uygulamalar) bölümüne bakın.

   ![Çalıştırma ayarları iletişim kutusu, Yükle düğmesi kırmızıyla işaretli](/guide/en/containers_run_settings.webp)

1. Sekme her adımı listeler. Podman yaklaşık 723 MB'lık bir imaj çeker; bu birkaç dakika sürer. Sekmede **kurulu** görününce **Başlat** düğmesine tıklayın.

   ![Sekmede yükleniyor durumu görünüyor, altında her adım listeleniyor](/guide/en/deploy_astrbot_06_installing.webp "Yükleniyor")
   ![Sekmede kurulu durumu görünüyor, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_astrbot_07_installed.webp "Başlat düğmesine tıklayın")

1. Bu adım **İlk başlatma** işlemini çalıştırır. Bu genellikle bir dakika kadar sürer. Sekmede **çalışıyor** göründüğünde kurulum tamamlanmıştır.

   ![Sekme İlk başlatma adımını çalıştırıyor](/guide/en/deploy_astrbot_08_first_start.webp "İlk başlatma")
   ![Sekmede çalışıyor durumu görünüyor](/guide/en/deploy_astrbot_09_running.webp "Çalışıyor")

## Kullanım

### AstrBot'u açma

Başlamadan önce telefonunuzu veya bilgisayarınızı hub'a katın. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

1. İstemcide **Uygulamalar** sayfasını açın ve **AstrBot** satırını bulun. **Kullan** düğmesine tıklayın; satırda **Yapılandır**, **Aç** ve **Durdur** düğmeleri görünür. **Aç** düğmesine tıklayın.

   ![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_astrbot_40_client_use.webp "Kullan düğmesine tıklayın")
   ![Satırda yerel bir adres var, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_astrbot_41_client_open.webp "Aç düğmesine tıklayın")

1. Tarayıcı, oturumu açılmış AstrBot yönetim konsolunu açar; parola girmeniz gerekmez. İlk açılışta bir karşılama iletişim kutusu açılır; altındaki **关闭** (Kapat) düğmesine tıklayın. Botları, eklentileri ve kişilikleri konsolda eklersiniz.

   Varsayılan hesabın **AstrBot** satırı açıkken AstrBot AI ağ geçidine bağlıdır ve ağ geçidinin [varsayılan modelini](/tr/hub/ai_gateway#varsayılan-model) kullanır. Konsol, tarayıcının dili ne olursa olsun Çince açılır. İngilizceye geçmek için sağ üstteki **选项** (Seçenekler) düğmesine tıklayın, ardından **语言** (Dil) altında **English** seçeneğini seçin.

   ![Tarayıcıda AstrBot yönetim konsolu](/guide/en/deploy_astrbot_24_main.webp)

İşiniz bitince istemciye dönün ve **Durdur** düğmesine tıklayın. Telefonda adımlar aynıdır: **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine dokunun. İstemci ne yaparsa yapsın botlar makinede çalışmaya devam eder.

### Sohbet platformları

Şu platformlarda AstrBot platformun sunucularına kendisi bağlanır ve mesajları bu bağlantı üzerinden alıp gönderir. Bu yüzden bu platformlar çalışır:

| Platform              | Bağlantı yolu                              |
| --------------------- | ------------------------------------------ |
| QQ resmî botu         | WebSocket                                  |
| Kişisel WeChat        | Tencent'in resmî iLink'i, QR kod taratarak |
| WeCom AI botu         | Uzun bağlantı                              |
| Feishu, Lark          | Uzun bağlantı                              |
| DingTalk              | Stream                                     |
| Telegram              | Uzun yoklama                               |
| Discord               | Gateway                                    |
| Slack                 | Socket Mode                                |
| Misskey, KOOK, Satori | WebSocket                                  |
| Mattermost            | WebSocket; mesaj düğmeleri çalışmaz        |

Şu platformlar webhook kullanır: Platformun sunucuları her mesajı sizin verdiğiniz genel bir HTTPS adresine gönderir. Hub AstrBot'a genel bir adres vermez. Bu yüzden bu platformlar çalışmaz. Kişisel WeChat çalışır, WeChat resmî hesapları çalışmaz:

| Platform                                         | Nedeni                                |
| ------------------------------------------------ | ------------------------------------- |
| WeChat resmî hesapları                           | Yalnızca webhook yolu var             |
| WeCom uygulaması, WeChat müşteri hizmetleri      | Yalnızca webhook yolu var             |
| webhook yolundaki QQ resmî botu                  | Genel bir geri çağırma adresi gerekir |
| LINE                                             | Yalnızca webhook yolu var             |
| webhook yolundaki Feishu, WeCom AI botu ve Slack | Genel bir geri çağırma adresi gerekir |

### NapCat'e bağlanma

AstrBot NapCat ile gelmez. NapCat'i aynı makineye kendiniz kurduysanız NapCat'in OneBot v11 ayarlarında AstrBot'un varsayılan portu olan `127.0.0.1:6199` adresini girin. AstrBot'ta bir OneBot v11 botu ekledikten sonra AstrBot NapCat'in bağlantısını hemen kabul eder. Yeniden başlatma gerekmez.

Bu port yalnızca makinenin kendisinde açılır. Diğer bilgisayarlar ve istemciler ona ulaşamaz.

## Paylaşım

AstrBot için [Uygulama paylaşımı](/tr/share/web_share) ile bir bağlantı oluşturabilirsiniz. Ziyaretçi bağlantıyı bir tarayıcıda açar.

1. Panelin sol kenar çubuğunda **Hizmetler** öğesine tıklayın. **AstrBot** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, AstrBot satırının Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_astrbot_20_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına bağlantıyı tanımanıza yardımcı olacak bir ad girin; bu adı yalnızca siz görürsünüz. **Geçerlilik** varsayılan olarak 7 gündür ve başka bir seçenek seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_astrbot_21_share_dialog.webp "Ad girin")
   ![Doldurulmuş paylaşım iletişim kutusu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_astrbot_22_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")

1. Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı ziyaretçiye gönderin. Ardından iletişim kutusunu kapatmak için **Bitti** düğmesine tıklayın. İletişim kutusu kapandıktan sonra panel bu bağlantıyı artık göstermez.

   ![Paylaşım iletişim kutusu bağlantıyı ve QR kodunu gösteriyor, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_astrbot_23_share_link.webp "Kopyala düğmesine tıklayın")

İletişim kutusundaki sarı uyarı, ziyaretçilerin uygulamayı astrbot kimliğiyle kullanacağını belirtir. astrbot, AstrBot yönetim konsolunun tek hesabıdır. Ziyaretçi bağlantıyı açınca oturum açmadan doğrudan yönetim konsoluna girer. Paylaşım iptal edilene ya da süresi dolana kadar botlarınızı, eklentilerinizi ve konuşmalarınızı değiştirebilir.

## Riskler ve sınırlar

AstrBot'u açan herkes aynı botları, konuşmaları ve eklentileri paylaşır ve sizin AI kotanızı kullanır.

AstrBot yönetim konsolundaki bazı ayarları hub yönetir. Bunları sayfada değiştirmek başarısız olur: parola ve kullanıcı adı, iki adımlı doğrulama, SSL, port ve dinleme adresi. AstrBot'un kendi güncelleme düğmesi de çalışmaz. Sürümü "Ayarlar" bölümündeki gibi sekmeden değiştirin.

AstrBot'ta oturumu kapatırsanız ya da oturum açmanın üzerinden 7 gün geçerse sayfa AstrBot'un oturum açma kutusunu gösterir. Bu kutuyla oturum açılamaz. İstemciye dönüp **Aç** düğmesine yeniden tıklayın.

Bu makinede `127.0.0.1:6199` adresini başka bir program kullanıyorsa AstrBot başlayamaz.

AstrBot boştayken yaklaşık 300 ile 400 MB bellek kullanır. İmajı yaklaşık 2,0 GB disk alanı kaplar ve veriler eklentilerle büyür. Windows ve macOS'ta tüm konteyner uygulamaları tek bir sanal makinenin belleğini paylaşır. Bu uygulama bu belleğin 1 GiB'ını gerektirir.

Konteynerler durduğunda AstrBot da **durduruldu** durumunu gösterir. Konteynerler yeniden başladığında AstrBot da yeniden çalışır.

## Ayarlar

AstrBot'un **Yapılandır** düğmesi yoktur. Sekmesinde yalnızca durum, günlük ve işlem düğmeleri bulunur. Botları, eklentileri ve modelleri AstrBot yönetim konsolunda ayarlarsınız.

AstrBot'un varsayılan modeli AI ağ geçidinin varsayılan modelini izler. Hub ayrıca bu modelin [bağlam uzunluğunu](/tr/hub/ai_gateway#baglam-uzunlugu) AstrBot'a yazar. Bir konuşma bu uzunluğu aşınca AstrBot konuşmayı sıkıştırır.

Hub'ın eklediği modellerin adları `neutrino_gateway/` ile başlar. AstrBot'ta varsayılan modeli başka bir modelle değiştirirseniz hub varsayılan modeli artık değiştirmez. AI ağ geçidini yeniden izlemek için hub'ın eklediği modeli varsayılan model olarak seçin.

Varsayılan hesabın **AstrBot** satırını kapattığınızda hub, eklediği sağlayıcıyı AstrBot'tan siler. Varsayılan model hub'ın eklediği bir modelse varsayılan model de temizlenir. Sizin eklediğiniz sağlayıcılar ve sizin seçtiğiniz varsayılan model kalır. Satırı yeniden açtığınızda hub sağlayıcısını yeniden ekler.

AstrBot'ta AI ağ geçidi kaynağına model eklerken model listesini getiren düğme hata verir. Bunun yerine model adını tam olarak AI ağ geçidinin gösterdiği gibi yazın.

| Ayar                                     | Yeri                      | İşlevi                                                                                                      |
| ---------------------------------------- | ------------------------- | ----------------------------------------------------------------------------------------------------------- |
| **Güncelle**, **Başka bir sürüm yükle…** | Sekmedeki durumun altında | Sürümü değiştirir; adımlar için [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) bölümüne bakın |

AstrBot yalnızca yükseltilebilir. Yeni bir sürümle ilk başlatmada verileri taşır ve eski bir sürüm taşınmış verileri okuyamaz. **Başka bir sürüm yükle…** listesinde geçerli sürümden eski sürümler gridir ve seçilemez. Sürüm değiştirirken botlar, eklentiler ve ayarlar korunur.

## Kaldırma

**AstrBot** sekmesinde **Kaldır** düğmesine tıklayın. İletişim kutusundaki kırmızı yazı, botların, konuşmaların, eklentilerin ve ayarların silineceğini ve geri getirilemeyeceğini belirtir. Önce saklamak istediğiniz her şeyi AstrBot yönetim konsolunda yedekleyin. Ardından kırmızı **Kaldır** düğmesine tıklayın.

![AstrBot sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_astrbot_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, kırmızı yazı verilerin silineceğini belirtiyor](/guide/en/deploy_astrbot_51_uninstall_dialog.webp "Onaylayın")

Kaldırma, başka bir konteyner kullanmıyorsa AstrBot'un imajını da siler. AstrBot kaldırılırken Konteynerler modülü kaldırılmaz.

AstrBot başlamazsa [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
