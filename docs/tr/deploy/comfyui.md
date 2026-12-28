---
title: "Tek tıkla ComfyUI dağıtımı"
description: "Neutrino Hub, ComfyUI'ı Linux, Windows ya da Apple çipli Mac'e tek tıkla dağıtır. ComfyUI görsel ve video üretir, Claude Code da onu kullanabilir."
---

# ComfyUI

ComfyUI, düğüm iş akışlarıyla görsel ve video üreten bir programdır. Model, istem ve örnekleyici gibi düğümleri birbirine bağlayıp bir grafik kurarsınız. ComfyUI sonucu bu grafiğe göre adım adım hesaplar. Neutrino Hub, ComfyUI'ı bir makineye kurar. Siz onu istemci üzerinden tarayıcıda kullanırsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.3" />

Her makinede tek bir ComfyUI, kendi hizmet hesabıyla çalışır. Modellerini ve çıktılarını yalnızca bu makinenin varsayılan hesabı okuyup yazabilir. Onu yalnızca varsayılan hesabın AI araçları kullanabilir. Hesap seçmezsiniz ve başka bir hesabı etkinleştiremezsiniz. Intel işlemcili Mac'lere kurulamaz. Modül ekle iletişim kutusunda bu kart gri görünür. Kaynağı **Dış kaynak**, türü **Sistem hizmeti** olarak görünür. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. ComfyUI, GPL-3.0 lisansıyla yayımlanır.

## Desteklenen sistemler

| Sistem             | Mimari       | İlk Neutrino Hub sürümü |
| ------------------ | ------------ | ----------------------- |
| Linux              | amd64, arm64 | 0.6.3                   |
| Windows            | amd64        | 0.6.3                   |
| macOS 14 veya üstü | Apple çipi   | 0.6.3                   |

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt kısmında, ComfyUI'ı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **ComfyUI** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_comfyui_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, ComfyUI kartı kırmızıyla işaretli](/guide/en/deploy_comfyui_02_catalog.webp "ComfyUI kartını seçin")
   ![ComfyUI kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_comfyui_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **ComfyUI** satırını seçin. Sağda ComfyUI sekmesi açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, ComfyUI satırı kırmızıyla işaretli](/guide/en/deploy_comfyui_04_tab.webp "ComfyUI satırına tıklayın")
   ![ComfyUI sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_comfyui_05_install.webp "Yükle düğmesine tıklayın")

1. Sekme her adımı listeler: Python, uv, ComfyUI ve comfy-mcp, kurulum denetimi, neutrino_comfyui hesabı ve son olarak ComfyUI'ın Python paketleri. Son adım PyTorch'u indirir. Boyutu, ComfyUI'ın çalıştığı donanıma göre yaklaşık 1 GB ile 7,5 GB arasındadır. Ayrıntılar için [Ayarlar](#ayarlar) bölümüne bakın. Linux'ta CPU seçiliyken kurulumun tamamı bir iki dakika sürer. Sekme **kurulu** durumuna geçince **Başlat** düğmesine tıklayın.

   ![Sekme yükleniyor durumunda, altında her adım listeli](/guide/en/deploy_comfyui_06_installing.webp "Yükleniyor")
   ![Sekme kurulu durumunda, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_comfyui_07_installed.webp "Başlat düğmesine tıklayın")

1. Sekme önce **başlatılıyor** durumunu gösterir. İlk başlatma sonrakilerden yavaştır: Linux'ta bir dakikadan az, Windows'ta yaklaşık iki dakika sürer. Sekme **çalışıyor** durumuna geçince kurulum tamamlanmıştır.

   ![Sekme çalışıyor durumunda](/guide/en/deploy_comfyui_17_running.webp)

Kurulum sırasında hub, **Çalıştığı donanım** ayarını bu makinenin ekran kartına göre seçer. Hub, NVIDIA kartında NVIDIA'yı, Linux'taki AMD kartında AMD'yi, Intel Arc kartında Intel Arc'ı seçer. Diğer makinelerde CPU'yu seçer. Mac'te bu seçenek yoktur. ComfyUI orada Apple çipi için yayımlanan PyTorch'u kullanır. Kurulum başarısız olursa [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

## Kullanım

### İstemciden açma

Başlamadan önce telefonunuzu ya da bilgisayarınızı hub'a katın. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

İstemcide **Uygulamalar** sayfasını açın ve **ComfyUI** satırını bulun. **Kullan** düğmesine tıklayın. Düğmenin yerine **Yapılandır**, **Aç** ve **Durdur** düğmeleri gelir. **Aç** düğmesine tıklayın.

![İstemcinin Uygulamalar sayfası, ComfyUI satırındaki Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_comfyui_40_client_use.webp "Kullan düğmesine tıklayın")
![Satırda yerel adres görünüyor, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_comfyui_41_client_open.webp "Aç düğmesine tıklayın")

Tarayıcıda ComfyUI sayfası açılır. Parola girmeniz gerekmez.

![Tarayıcıda ComfyUI](/guide/en/deploy_comfyui_16_visitor.webp)

Yeni kurulan ComfyUI'da model yoktur. İş akışındaki model düğümleri modelleri **Modeller klasörü** içinden okur. Bu klasörün yolu panelin **Ayarlar** bölümünde görünür. İndirdiğiniz model dosyalarını bu klasörün alt klasörlerine koyabilirsiniz. Örneğin tam bir modeli `checkpoints` klasörüne koyun.

Dosyaları taşımayın, kopyalayın. Ana klasörünüzden taşınan bir dosya eski izinlerini korur ve ComfyUI onu okuyamaz. Dosyaları taşıdıysanız paneldeki **ComfyUI** sekmesinde önce **Durdur**, sonra **Başlat** düğmesine tıklayın. Ajan bu dosyaların izinlerini yeniden ayarlar.

Varsayılan hesap **Modeller klasörü** ile aynı veri klasöründeki `input` ve `output` klasörlerini okuyup yazabilir. ComfyUI ürettiği görselleri ve videoları `output` klasörüne kaydeder.

### Özel düğüm kurma

Özel düğümler başkalarının yazdığı düğümlerdir ve ComfyUI onların kodunu çalıştırır. Bunları ComfyUI sayfasında ComfyUI-Manager ile kurun. Varsayılan hesap `custom_nodes` klasörüne doğrudan dosya koyamaz.

ComfyUI her başladığında ComfyUI-Manager bütün düğümlerin listesini internetten okur. Bu birkaç dakika sürer. Okuma bitmeden bir düğüm kurmaya çalışırsanız is not a CNR node uyarısı çıkar. Bu durumda birkaç dakika bekleyip yeniden kurun.

### AI araçlarına ComfyUI'ı kullandırma

Varsayılan hesapta [Claude Code](/tr/deploy/claude_code), [Codex](/tr/deploy/codex) ya da [OpenCode](/tr/deploy/opencode) da kurulu olabilir. Neutrino Hub bu araçların her birine `comfyui` adlı bir MCP sunucusu (comfy-mcp) ekler. Aracı bu hesabın terminalinde açın ve ComfyUI ile yapacağı işi doğrudan isteyin. Örneğin ondan donanımı okumasını, model arayıp indirmesini, bir iş akışı çalıştırmasını ve ürettiği görselleri getirmesini isteyin.

![Claude Code, comfyui üzerinden sistem bilgisini okuyor](/guide/en/deploy_comfyui_60_claude_mcp.webp)

Aracın indirdiği modeller doğrudan **Modeller klasörü** içine gider. ComfyUI bunları yeniden başlatılmadan kullanır. Her AI aracının hangi modeli kullandığını, varsayılan hesabın **AI araçları hub'ın ağ geçidini kullanır** bölümündeki o aracın satırı belirler. Ayrıntılar için [AI ağ geçidi](/tr/hub/ai_gateway#hub-a-katılmıs-makineler) bölümüne bakın. comfy-mcp özel düğüm kuramaz, ComfyUI'ı başlatıp durduramaz. Özel düğümleri ComfyUI sayfasında kurun, ComfyUI'ı panelde başlatıp durdurun. Diğer hesapların araçlarında bu MCP sunucusu yoktur.

## Paylaşım

ComfyUI için [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturabilirsiniz. Ziyaretçi bağlantıyı tarayıcıda açar.

1. Panelin sol kenar çubuğunda **Hizmetler** sayfasını açın. **ComfyUI** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, ComfyUI satırındaki Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_comfyui_12_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına bağlantıyı tanımanızı kolaylaştıracak bir ad girin; bu adı yalnızca siz görürsünüz. Alttaki sarı uyarı, ziyaretçinin bu uygulamayı neutrino_comfyui olarak, yani ComfyUI'ı çalıştıran hesapla kullanacağını belirtir. **Geçerlilik** alanı varsayılan olarak 7 gündür, başka bir seçenek seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_comfyui_13_share_dialog.webp "Bir ad girin")
   ![Paylaşım iletişim kutusu dolduruldu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_comfyui_14_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")

1. Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı ziyaretçiye gönderin. Ardından iletişim kutusunu kapatmak için **Bitti** düğmesine tıklayın. İletişim kutusu kapandıktan sonra panel bu bağlantıyı bir daha göstermez.

   ![Paylaşım iletişim kutusu bağlantıyı ve QR kodunu gösteriyor, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_comfyui_15_share_link.webp "Kopyala düğmesine tıklayın")

Ziyaretçi bağlantıyı açtığında oturum açmaz ve sizinle aynı çalışma alanını kullanır. Girdilerinizi, çıktılarınızı, kuyruğunuzu ve geçmişinizi görür. İş akışı çalıştırabilir ve ComfyUI-Manager ile özel düğüm kurabilir.

## Riskler ve sınırlar

ComfyUI'da oturum açma yoktur. Bu makinedeki bütün hesapların programları ona bağlanabilir, iş akışı çalıştırabilir, dosya yükleyebilir ve ComfyUI-Manager üzerinden özel düğüm kurabilir.

Özel düğümlerin kodu, ComfyUI'ı çalıştıran hesapla çalışır. Kurdukları Python paketlerinin sürümü sabit değildir ve PyTorch dâhil ComfyUI'ın kendi paketlerinin yerini alabilir. Yalnızca güvendiğiniz düğümleri kurun.

Modeller ve üretilen dosyalar veri klasöründe durur. Bir model çoğunlukla birkaç GB'tır. Model eklemeden önce boş disk alanını denetleyin.

## Ayarlar

Bu ayarlar varsayılan değerlerinde kalabilir. **ComfyUI** sekmesinde **Yapılandır** düğmesine tıklayın. Altta **Ayarlar** bölümü görünür.

| Ayar                               | İşlevi                                                                                                                                                                    |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Çalıştığı donanım**              | ComfyUI'ın kullandığı donanım: **NVIDIA GPU (CUDA)**, **AMD GPU (ROCm)**, **Intel Arc GPU (XPU)** ya da **CPU**. Mac'te görünmez                                          |
| **Boşta bellekten çıkarma süresi** | Son iş bittikten ne kadar sonra modelin bellekten çıkarılacağı: **5 dakika**, **30 dakika**, **1 saat**, **4 saat** ya da **Hiçbir zaman**. Varsayılan değer 30 dakikadır |
| **Modeller klasörü**               | Modellerin bulunduğu klasör. Yalnızca görüntülenir                                                                                                                        |

Değişiklikten sonra **Ayarları uygula** düğmesine tıklayın. Yeni boşta bellekten çıkarma süresi hemen geçerli olur, ComfyUI çalışmaya devam eder. **Çalıştığı donanım** değiştiğinde hub uygun PyTorch'u indirir. İndirme sırasında ComfyUI durur, indirme bitince yeniden başlar.

![Ayarlar bölümü, Çalıştığı donanım alanı kırmızıyla işaretli](/guide/en/deploy_comfyui_30_settings.webp "Ayarlar bölümü")
![Çalıştığı donanım değiştirildi, Ayarları uygula düğmesi kırmızıyla işaretli, üstte indirme uyarısı görünüyor](/guide/en/deploy_comfyui_31_settings_apply.webp "Ayarları uygula düğmesine tıklayın")

Her donanım için ayrı bir PyTorch vardır. Hangilerini seçebileceğiniz sisteme bağlıdır:

| **Çalıştığı donanım**   | Desteklenen sistemler | İndirme boyutu                          |
| ----------------------- | --------------------- | --------------------------------------- |
| **NVIDIA GPU (CUDA)**   | Linux, Windows        | Linux'ta yaklaşık 4 GB, Windows'ta 3 GB |
| **AMD GPU (ROCm)**      | Linux amd64           | 7,5 GB                                  |
| **Intel Arc GPU (XPU)** | Linux amd64, Windows  | Linux'ta 3,4 GB, Windows'ta 2,3 GB      |
| **CPU**                 | Linux, Windows        | Yaklaşık 1 GB                           |
| Görünmez                | Apple çipli macOS     | 0,9 GB                                  |

**Modeller klasörü**, ComfyUI'ın veri klasörünün içindeki `data/models` klasörüdür. Her sistemde veri klasörü ve ComfyUI'ı çalıştıran hesap şunlardır:

| Sistem  | Veri klasörü                                                      | ComfyUI'ı çalıştıran hesap |
| ------- | ----------------------------------------------------------------- | -------------------------- |
| Linux   | `/var/lib/neutrino/agent/comfyui_data/`                           | `neutrino_comfyui`         |
| macOS   | `/Library/Application Support/Neutrino/agent/state/comfyui_data/` | `neutrino_comfyui`         |
| Windows | `%ProgramData%\Neutrino\agent\state\comfyui_data\`                | LOCAL SERVICE              |

## Kaldırma

**ComfyUI** sekmesinde **Kaldır** düğmesine tıklayın. Açılan iletişim kutusu modellerin, girdilerin, çıktıların ve özel düğümlerin veri klasöründe kalacağını belirtir. Onaylamak için **Kaldır** düğmesine tıklayın.

![ComfyUI sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_comfyui_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_comfyui_51_uninstall_dialog.webp "Onaylayın")

Kaldırma işlemi ComfyUI'ın Python ortamını ve önbelleklerini siler. AI araçlarındaki `comfyui` sunucusu da silinir. Yeniden kurduğunuzda hub ComfyUI'ı ve Python ortamını yeniden kurar, PyTorch da yeniden indirilir. Eski modelleriniz ve özel düğümleriniz kullanılmaya devam eder. Linux ve macOS'ta `neutrino_comfyui` hesabı da korunur.
