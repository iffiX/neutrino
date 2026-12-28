---
title: "Tek tıkla Hermes WebUI dağıtımı"
description: "Neutrino Hub, Hermes WebUI'ı Windows, macOS ve Linux'a tek tıkla dağıtır. Belleği ve becerileri olan bir AI asistanını telefonunuzdan açar, bir bağlantıyla paylaşırsınız."
---

# Hermes WebUI

Hermes WebUI, AI asistanı Hermes Agent'ın web arayüzüdür. Hermes Agent bellek ve becerileri destekler. Onu telefonunuzda istediğiniz an açabilirsiniz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Hermes WebUI, [Konteynerler](/tr/deploy/containers) içinde çalışır. Her makinede tek bir örnek çalışır ve onu kullanan herkes aynı konuşmaları paylaşır.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64, arm64      | 0.6.0                   |
| Windows | amd64             | 0.6.0                   |
| macOS   | Apple çipi, Intel | 0.6.0                   |

## Kurulum

Hermes WebUI, varsayılan hesabın formundaki bir anahtara bağlıdır. Bu anahtar, **AI araçları hub'ın ağ geçidini kullanır** bölümünün **Diğer uygulamalar** sekmesindeki **Hermes WebUI** satırıdır. Anahtar açıkken bütün modeller AI ağ geçidinden gelir.

Başlamadan önce [AI ağ geçidi](/tr/hub/ai_gateway) sayfasında bir API anahtarı ya da abonelik hesabı ekleyin. **Hermes WebUI** satırı, **Yükle** düğmesine tıkladıktan sonra görünür. Kurulumdan sonra makine sayfasında varsayılan hesabı düzenleyin ve anahtarı açın. Adımlar için [Hub'a katılmış makineler](/tr/hub/ai_gateway#hub-a-katılmıs-makineler) bölümüne bakın.

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt kısmında, Hermes WebUI'ı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **Hermes WebUI** kartını seçin. Kartta **Gerekenler: Konteynerler** yazar. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_hermes_webui_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Hermes WebUI kartı kırmızıyla işaretli](/guide/en/deploy_hermes_webui_02_catalog.webp "Hermes WebUI kartını seçin")
   ![Hermes WebUI kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_hermes_webui_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Hermes WebUI** satırını seçin. Sağda Hermes WebUI sekmesi açılır. **Yükle** düğmesine tıklayın. Konteynerler modülü henüz kurulu değilse önce bir onay iletişim kutusu açılır ve **Evet** iki modülü birlikte kurar. Görseldeki makinede Konteynerler zaten kurulu olduğu için onay iletişim kutusu açılmamıştır.

   ![Modül listesi, Hermes WebUI satırı kırmızıyla işaretli](/guide/en/deploy_hermes_webui_04_tab.webp "Hermes WebUI satırına tıklayın")
   ![Hermes WebUI sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_hermes_webui_05_install.webp "Yükle düğmesine tıklayın")

1. Windows ve macOS'ta ilk kurulumda bunun ardından **Çalıştırma ayarları** iletişim kutusu açılır. **CPU sayısı**, **Bellek (GiB)** ve **Disk sınırı (GiB)** değerlerini kontrol edin, ardından **Yükle** düğmesine tıklayın. Ayrıntılı adımlar için [Konteyner gerektiren uygulamalar](/tr/deploy/on_a_machine#konteyner-gerektiren-uygulamalar) bölümüne bakın. Linux'ta bu iletişim kutusu açılmaz.

   ![Çalıştırma ayarları iletişim kutusu, Yükle düğmesi kırmızıyla işaretli](/guide/en/containers_run_settings.webp)

1. Windows'ta yeniden başlatma gerekirse sekme bir uyarı gösterir. Yanında **Şimdi yeniden başlat** düğmesi vardır. **Şimdi yeniden başlat** düğmesine tıklayın. Bilgisayar yeniden başladıktan sonra kurulum otomatik olarak devam eder.

   ![Hermes WebUI sekmesi Windows'un yeniden başlatılması gerektiğini gösteriyor, Şimdi yeniden başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_hermes_webui_10_reboot.webp)

1. Sekme her adımı listeler. İki imaj çekilir, bu birkaç dakika sürer. Sekme **kurulu** durumuna geçince **Başlat** düğmesine tıklayın.

   ![Sekme yükleniyor durumunda, altında her adım listeli](/guide/en/deploy_hermes_webui_06_installing.webp "Yükleniyor")
   ![Sekme kurulu durumunda, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_hermes_webui_07_installed.webp "Başlat düğmesine tıklayın")

1. Bu adım **İlk başlatma** işlemini çalıştırır. İlk seferde birkaç dakika sürer. Sekme **çalışıyor** durumuna geçince kurulum tamamlanmıştır.

   ![Sekme İlk başlatma adımını çalıştırıyor](/guide/en/deploy_hermes_webui_08_first_start.webp "İlk başlatma")
   ![Sekme çalışıyor durumunda](/guide/en/deploy_hermes_webui_09_running.webp "Çalışıyor")

## Kullanım

Başlamadan önce telefonunuzu ya da bilgisayarınızı hub'a katın. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

1. İstemcide **Uygulamalar** sayfasını açın ve **Hermes WebUI** satırını bulun. **Kullan** düğmesine tıklayın. Düğmenin yerine **Yapılandır**, **Aç** ve **Durdur** düğmeleri gelir. **Aç** düğmesine tıklayın.

   ![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_hermes_webui_40_client_use.webp "Kullan düğmesine tıklayın")
   ![Satırda yerel adres görünüyor, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_hermes_webui_41_client_open.webp "Aç düğmesine tıklayın")

1. Tarayıcı, oturumu açılmış sayfayı doğrudan açar. Alttaki giriş kutusuna sorunuzu yazın ve gönderin. Yeni konuşmalar AI ağ geçidinin [varsayılan modelini](/tr/hub/ai_gateway#varsayılan-model) kullanır. Modeli giriş kutusunun yanındaki listeden değiştirebilirsiniz. Listede AI ağ geçidinin o an sunduğu modeller bulunur.

   ![Tarayıcıda Hermes WebUI](/guide/en/deploy_hermes_webui_24_visitor.webp)

İşiniz bitince istemciye dönüp **Durdur** düğmesine tıklayın. Telefonda da adımlar aynıdır: **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine dokunun.

## Paylaşım

Hermes WebUI için [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturabilirsiniz. Ziyaretçi bağlantıyı tarayıcıda açar.

1. Panelin sol kenar çubuğunda **Hizmetler** sayfasını açın. **Hermes WebUI** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, Hermes WebUI satırındaki Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_hermes_webui_20_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına bağlantıyı tanımanızı kolaylaştıracak bir ad girin; bu adı yalnızca siz görürsünüz. **Geçerlilik** alanı varsayılan olarak 7 gündür, başka bir seçenek seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_hermes_webui_21_share_dialog.webp "Bir ad girin")
   ![Paylaşım iletişim kutusu dolduruldu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_hermes_webui_22_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")

1. Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı ziyaretçiye gönderin. Ardından iletişim kutusunu kapatmak için **Bitti** düğmesine tıklayın. İletişim kutusu kapandıktan sonra panel bu bağlantıyı bir daha göstermez.

   ![Paylaşım iletişim kutusu bağlantıyı ve QR kodunu gösteriyor, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_hermes_webui_23_share_link.webp "Kopyala düğmesine tıklayın")

İletişim kutusundaki sarı uyarıda görünen hesap hermeswebui'dir. Bu, Hermes WebUI'ın konteynerin içinde kullandığı hesaptır. Ziyaretçi bağlantıyı oturum açmadan açar ve Kullanım bölümündeki sayfayı görür.

## Riskler ve sınırlar

Hermes WebUI'ı kullanan herkes aynı konuşmaları, belleği ve çalışma alanını paylaşır. Ziyaretçi konuşmalarınızı görür ve sizin AI kotanızı kullanır.

Hermes sayfasının kendi oluşturduğu paylaşım bağlantıları yalnızca daha önce oturum açmış bir tarayıcıda açılır.

Hermes WebUI, imajları için yaklaşık 3,2 GB, önbelleği için yaklaşık 2,4 GB disk alanı kullanır. Windows ve macOS'ta bütün konteyner uygulamaları tek bir sanal makinenin belleğini ortak kullanır. Bu uygulamanın 1 GiB belleğe ihtiyacı vardır.

Konteynerler durduğunda Hermes WebUI da **durduruldu** durumunu gösterir. Konteynerler yeniden başladığında Hermes WebUI da yeniden çalışır.

## Ayarlar

Hermes WebUI'ın **Yapılandır** düğmesi yoktur. Sekmede yalnızca durum, günlük ve işlem düğmeleri bulunur. Modeli değiştirmek için Hermes sayfasında seçin.

Varsayılan hesabın **Hermes WebUI** satırını kapattığınızda Hermes WebUI artık AI ağ geçidini kullanmaz. Sayfada kaydettiğiniz varsayılan model ve diğer ayarlar korunur. Satırı yeniden açtığınızda AI ağ geçidini yeniden kullanır.

Hermes sayfası varsayılan olarak koyu temalıdır. Açık temaya geçmek için sayfanın sol alt köşesindeki dişli simgesine tıklayın ve **Appearance** altındaki **Theme** listesinden **Light** seçeneğini seçin.

![Appearance sayfası, Theme altındaki Light kırmızıyla işaretli](/guide/en/deploy_hermes_webui_25_theme.webp)

Sürümü kilitlidir. **Başka bir sürüm yükle…** iletişim kutusunda seçilemeyen tek bir sürüm vardır. İki imaj birlikte test edilmiş bir çifttir ve Neutrino Hub'ın yeni sürümleriyle güncellenir.

## Kaldırma

**Hermes WebUI** sekmesinde **Kaldır** düğmesine tıklayın. İletişim kutusundaki kırmızı yazı, konuşmaların, ayarların ve çalışma alanındaki dosyaların silineceğini ve geri getirilemeyeceğini belirtir. Saklamak istediğiniz içeriği önce dışarı kopyalayın. Ardından onaylamak için kırmızı **Kaldır** düğmesine tıklayın.

![Hermes WebUI sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_hermes_webui_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, kırmızı yazı verilerin silineceğini belirtiyor](/guide/en/deploy_hermes_webui_51_uninstall_dialog.webp "Onaylayın")

Hermes WebUI'ı kaldırdığınızda Konteynerler modülü kaldırılmaz.

Hermes WebUI başlamıyorsa [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
