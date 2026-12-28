---
title: "Tek tıkla Ollama dağıtımı"
description: "Neutrino Hub, Ollama'yı tek tıkla Windows, macOS ya da Linux'a dağıtır. Her bilgisayardaki OpenCode, Claude Code ve diğer araçlar onun yerel modellerini kullanır."
---

# Ollama

Ollama, büyük dil modellerini kendi bilgisayarınızda çalıştıran bir sunucudur. Paneli kullanarak bir makineye kurarsınız ve modelleri orada çekersiniz. Bu modelleri bir istemciden ya da AI ağ geçidinden kullanırsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.1" />

Her makinede tek bir Ollama çalışır. Tüm hesaplar onu ve modellerini ortak kullanır, bu yüzden hesap seçmeniz gerekmez. Kaynağı **Dış kaynak** olarak görünür, yani hub onu yayıncıdan indirir. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. Ollama, MIT lisansıyla yayımlanır.

## Desteklenen sistemler

| Sistem                     | Mimari            | İlk Neutrino Hub sürümü |
| -------------------------- | ----------------- | ----------------------- |
| Linux                      | amd64, arm64      | 0.6.1                   |
| Windows 10 1809 veya üzeri | amd64             | 0.6.1                   |
| macOS 14 veya üzeri        | Apple çipi, Intel | 0.6.1                   |

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde Ollama'yı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. İletişim kutusunda **Ollama** kartını seçin. Kart vurgulandığında **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Ollama kartı kırmızıyla işaretli](/guide/en/deploy_ollama_02_catalog.webp "Ollama kartını seçin")
   ![Ollama kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Ollama** satırını seçin. Modülün sekmesi sağda açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, Ollama satırı kırmızıyla işaretli](/guide/en/deploy_ollama_04_tab.webp "Ollama satırını seçin")
   ![Ollama sekmesi kurulu değil, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_05_install.webp "Yükle düğmesine tıklayın")

1. Hub arşivi indirir ve ajana gönderir. Bu sırada sekme her adımı listeler. Sekmede **kurulu** görününce **Başlat** düğmesine tıklayın. Sekmede **başlatılıyor** görünür. Sekmede **çalışıyor** görününce kurulum tamamlanır.

   ![Sekme kurulumda, altında her adım listeli](/guide/en/deploy_ollama_06_installing.webp "Yükleniyor")
   ![Sekme kurulu, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_07_installed.webp "Başlat düğmesine tıklayın")

Bu makineye Ollama'yı daha önce kendiniz kurduysanız panel bunu işletim sistemine göre ele alır:

| Sistem         | Kendi Ollama'nız                                                               | Panelin yaptığı                                                                                                                                                                                                                                                                                                                                                           |
| -------------- | ------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Linux          | Ollama'nın kurulum betiğinden ya da bir paketten gelen `ollama.service` birimi | Sekmede **kurulu** görünür. **Başlat** düğmesine ilk tıklamanız birimi ajanın denetimine verir. **Kaldır** birimi, ilk **Başlat** öncesindeki durumuna döndürür ve dosyalarınızı korur                                                                                                                                                                                    |
| Windows, macOS | Oturum açtığınızda başlayan resmi Ollama uygulaması                            | Bu modülü kurduktan sonra Neutrino Hub uygulamayı durdurur ve oturum açılışında başlamasını kapatır. macOS'ta uygulama oturum açtığınızda kapalı kalır. Modül kuruluyken elle açtığınız uygulama birkaç saniye içinde yeniden kapatılır. Modülü kaldırdığınızda uygulama yeniden oturum açılışında başlar. Kurulum sırasında uygulama çalışıyorduysa hub onu yeniden açar |

Linux'ta kendi Ollama'nızı kendiniz güncellersiniz, panel yalnızca modellerini yönetir. Kurulum başarısız olursa [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

## Kullanım

### Model çekme

Ollama, kendi kitaplığındaki modelleri (örneğin `qwen2.5:7b`) ve Hugging Face ile ModelScope'taki GGUF depolarını çeker. Çin anakarasında ModelScope adıyla çekin. Modeli bu makinedeki Ollama indirir, bu yüzden makinenin modelin kaynağına erişmesi gerekir.

1. **Ollama** sekmesinde **Yapılandır** düğmesine tıklayın. Altında **Ayarlar** ve **Modeller** alanları açılır. **Modeller** alanının üstü **Sistem belleği** kullanımını gösterir. GPU'su olan bir makinede her GPU için ayrıca bir satır görünür. Henüz model yoksa listede **Henüz model yok.** görünür.

   ![Sekme çalışıyor, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_17_started.webp "Yapılandır düğmesine tıklayın")
   ![Modeller alanı, ad alanı kırmızıyla işaretli](/guide/en/deploy_ollama_08_models_empty.webp "Modeller alanı")

1. Alana bir model adı girin ve **Çek** düğmesine tıklayın. Sonraki ad, ModelScope'taki küçük bir modeldir. Hugging Face adları `hf.co/` ile başlar:

   ```text
   modelscope.cn/unsloth/SmolLM2-135M-Instruct-GGUF:Q4_K_M
   ```

   ![Alanda bir ModelScope model adı, Çek düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_09_pull.webp)

1. Model listede bir ilerleme çubuğu, indirilen boyut, toplam boyut ve hızla görünür. Çekme işini hub yürütür, bu yüzden sayfayı kapatsanız da çekme sürer. Sonraki çekmeler **sırada** durumunu gösterir ve sırayla çalışır.

   ![Çekilen bir model, ilerleme çubuğu ve hızıyla](/guide/en/deploy_ollama_10_pulling.webp)

1. Çekme bitince satırda **Parametreler**, **Nicemleme**, **Boyut** ve **Değiştirilme** görünür. Önünde kaynak olan bir ad iki satır kaplar: üstte kaynak, altta modelin kendi adı. Sağ üst köşe, model sayısını ve toplam boyutlarını gösterir.

   ![Çekilmiş iki model, bir Belleğe yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_11_pulled.webp)

**İptal** düğmesi çekmeyi durdurur ve indirilen parçaları korur. Aynı adı sonra yeniden çektiğinizde indirme bu parçalardan devam eder. Başarısız bir çekme, siz **İptal** düğmesine tıklayana kadar nedeniyle birlikte listede kalır.

Bir modeli belleğe yüklemek için **Belleğe yükle** düğmesine tıklayın. Model, siz **Bellekten çıkar** düğmesine tıklayana kadar bellekte kalır. Ollama yeniden başladığında hub bu modeli yeniden yükler.

Bellekteki modeller listenin başında yer alır. Her biri kullandığı belleği ve bunun CPU ile GPU'daki payını gösterir, örneğin **%100 CPU**. Sonraki satır, modelin gerçekte tuttuğu bağlam uzunluğunu gösterir, örneğin **Bağlam 8192**. Ayardan daha kısa bir uzunlukla eğitilmiş bir model orada kendi uzunluğunu gösterir.

Bir program bellekte olmayan bir modeli API ya da AI ağ geçidi üzerinden kullandığında Ollama onu da yükler. Model **Boşta bellekten çıkarma süresi** kadar boşta kalınca Ollama onu bellekten çıkarır. Bir modeli bu makineden silmek için **Sil** düğmesine tıklayın ve iletişim kutusunda onaylayın.

![Bellekteki bir model, Bellek hücresinin altında bağlam uzunluğu, Bellekten çıkar düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_12_loaded.webp "Bellekten çıkar düğmesine tıklayın")
![Model silme iletişim kutusu, Sil düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_13_remove_dialog.webp "Sil düğmesine tıklayın")

### İstemciden bağlanma

Başlamadan önce bilgisayarınızı hub'a ekleyin. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın. Bilgisayarın ayrıca **Portlar** iznine ihtiyacı vardır. Bu izni panelin **İstemciler** sayfasında ayarlarsınız. Ayrıntılar için [İstemciler](/tr/hub/clients) sayfasına bakın.

1. İstemcide **Uygulamalar** sayfasını açın ve **Ollama** satırını bulun. Satırın altında bir yerel adres görünür: `127.0.0.1` ve bir port. **Kullan** düğmesine tıklayın.

   ![İstemcinin Uygulamalar sayfası, Ollama satırının Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_40_client_use.webp)

1. **Kullan** düğmesi **Durdur** olur. Bu bilgisayardaki programlar Ollama'nın API'sine ulaşabilir. Ollama'nın web sayfası olmadığı için satırda **Aç** düğmesi yoktur.

   ![Ollama satırında Durdur düğmesi görünüyor](/guide/en/deploy_ollama_41_client_in_use.webp)

Modelleri listelemek için sonraki komutu çalıştırın. `<local-port>` yerine **Ollama** satırının gösterdiği portu yazın:

```bash
curl http://127.0.0.1:<local-port>/api/tags
```

Ollama'nın API'sini kullanan diğer araçlar da adres olarak `http://127.0.0.1:<local-port>` kullanır. İstemcide bu satırın **Yapılandır** düğmesi yerel portu değiştirir. Uygulama kullanımdayken bu düğme, siz **Durdur** düğmesine tıklayana kadar gri kalır.

### Modelleri AI ağ geçidi üzerinden kullanma

Bu makine çevrimiçiyken ve Ollama'sı en az bir modelle çalışırken hub, modelleri [AI ağ geçidine](/tr/hub/ai_gateway) ekler. Modeller Ollama'daki adlarını korur ve ağ geçidini kullanan her araç onları seçebilir. Hub ayrıca her modelin [bağlam uzunluğunu](/tr/hub/ai_gateway#baglam-uzunlugu) bu araçlara yazar.

Panelin **AI** sayfasında **Sağlayıcılar** altındaki **Ollama, makine: my-computer** satırı bu modelleri listeler. Burada my-computer bu makinenin adıdır. Satırın **Yönet** düğmesi, bu makinenin Ollama sekmesini **Modeller** alanıyla açar. Hub, vektör üreten ve sohbet edemeyen gömme modellerini ağ geçidine eklemez.

![AI sayfasındaki sağlayıcı listesi, Ollama, makine: my-computer satırı kırmızıyla işaretli](/guide/en/hub_ai_gateway_30_ollama_row.webp)

## Paylaşım

Ollama'nın web sayfası yoktur. Bu yüzden [Uygulama paylaşımı](/tr/share/web_share) onun için bağlantı oluşturamaz. Başka birinin modelleri kullanması için o kişinin bilgisayarını hub'a ekleyin ve **İstemciler** sayfasında bilgisayarın **Portlar** iznini açın.

## Riskler ve sınırlar

Ollama'nın API'sinde oturum açma yoktur. Ona ulaşan her program modelleri kullanabilir, çekebilir ve silebilir. Bunlar arasında şu programlar vardır:

- Bu makinedeki her hesabın programları, `127.0.0.1:11434` üzerinden.
- **Kullan** açık olan bir bilgisayardaki her program, o bilgisayarın yerel portu üzerinden.

Ollama yalnızca `127.0.0.1` adresini dinler. Yerel ağdaki diğer bilgisayarlar bir istemci üzerinden bağlanır.

Ollama'nın bulut modelleri kapalıdır, bu yüzden bu makine yalnızca ona çekilen modelleri çalıştırır. Bir model çoğu zaman birkaç gigabayttır. Çekmeden önce boş disk alanını denetleyin.

## Ayarlar

Model çekmek dışında şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                     | Yeri                                                  | İşlevi                                                                                                                                                                                                                                                                                  |
| ---------------------------------------- | ----------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Boşta bellekten çıkarma süresi**       | **Yapılandır** altındaki **Ayarlar**                  | Bir programın yüklediği modelin istek gelmeden bellekte kalma süresi: **5 dakika**, **30 dakika** (varsayılan), **1 saat**, **4 saat** ya da **Hiçbir zaman**. **Belleğe yükle** ile yüklenen bir model bellekte kalır                                                                  |
| **Bağlam uzunluğu (token)**              | **Yapılandır** altındaki **Ayarlar**                  | Bir modelin tek istekte tuttuğu en fazla token sayısı: istem, sohbet ve yanıt. Varsayılan değer 65536'dır. 4096 ile 262144 arasında bir değer girebilirsiniz. AI araçları her istekle uzun bir istem gönderir. Uzunluk çok küçükse istek başarısız olur ya da istemin bir kısmı kesilir |
| **GPU'lar**                              | **Yapılandır** altındaki **Ayarlar**                  | Ollama'nın kullandığı GPU'lar, varsayılan olarak tümü. Satır yalnızca GPU'su olan bir makinede görünür, macOS'ta hiç görünmez                                                                                                                                                           |
| **Modeller**                             | **Yapılandır** altındaki **Modeller**                 | Modelleri çeker, belleğe yükler, bellekten çıkarır ve siler                                                                                                                                                                                                                             |
| **Güncelle**, **Başka bir sürüm yükle…** | Sekmedeki durumun altı                                | Ollama'nın sürümünü değiştirir                                                                                                                                                                                                                                                          |
| **Yapılandır**                           | İstemcinin **Uygulamalar** sayfasındaki Ollama satırı | Bu bilgisayardaki yerel portu değiştirir                                                                                                                                                                                                                                                |

**Ayarlar** alanını değiştirdikten sonra **Ayarları uygula** düğmesine tıklayın. Ollama yeniden başlar ve tüm modeller bellekten çıkar. **Belleğe yükle** ile yüklenen modeller geri gelir.

Daha uzun bir bağlam uzunluğu daha fazla bellek kullanır. GPU'ya sığmayan kısım sistem belleğine gider. **Modeller** altındaki **Bellek** hücresi bu dağılımı gösterir. Sistem belleği de yetmezse model yüklenmez ve ona giden istekler başarısız olur. Bu durumda bağlam uzunluğunu düşürün.

![Ayarlar alanı, Bağlam uzunluğu (token) alanı kırmızıyla işaretli](/guide/en/deploy_ollama_14_settings.webp "Ayarlar alanı")
![Ayarlar alanı, yeniden başlatma uyarısı ve Ayarları uygula düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_15_settings_apply.webp "Ayarları uygula düğmesine tıklayın")

Ajan, Ollama'yı `127.0.0.1:11434` üzerinde başlatır ve modelleri şu klasörlerde tutar:

| Sistem  | Model klasörü                                                           | Ollama'yı çalıştıran hesap |
| ------- | ----------------------------------------------------------------------- | -------------------------- |
| Linux   | `/var/lib/neutrino/agent/ollama_data/models/`                           | `neutrino_ollama`          |
| macOS   | `/Library/Application Support/Neutrino/agent/state/ollama_data/models/` | `neutrino_ollama`          |
| Windows | `%ProgramData%\Neutrino\agent\state\ollama_data\models\`                | SYSTEM                     |

## Kaldırma

**Ollama** sekmesinde **Kaldır** düğmesine tıklayın. İletişim kutusu, çekilen modellerin veri klasöründe kaldığını belirtir. Onaylamak için **Kaldır** düğmesine tıklayın.

![Ollama sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_ollama_51_uninstall_dialog.webp "Onaylayın")

Ollama'yı yeniden kurduğunuzda aynı modeller kullanıma hazırdır. Linux ve macOS'ta `neutrino_ollama` hesabı da korunur.
