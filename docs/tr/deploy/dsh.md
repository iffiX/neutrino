---
title: "Tek tıkla DeepSeek Harness dağıtımı"
description: "Neutrino Hub, DeepSeek Harness'ı Windows, macOS ve Linux'a tek tıkla dağıtır. DeepSeek'in kodlama ajanını tarayıcıda, hub'ın AI ağ geçidine bağlı olarak kullanırsınız."
---

# DeepSeek Harness

DeepSeek Harness, DeepSeek'in kodlama ajanıdır. Onunla tarayıcıda konuşursunuz. O da bu makinede kod okur, kod yazar ve komut çalıştırır. Neutrino Hub onu bir hesap için kurar. Siz web sayfasını istemciden açarsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.4" />

Her etkin hesap bir örnek çalıştırır. Kaynağı **Dış kaynak**, türü **Hesap hizmeti** olarak görünür. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. **Başka bir sürüm yükle…** listesinde önizleme sürümleri dâhil 0.3.0 ve üstü sürümler bulunur. Hub'ın test ettiği sürüm 0.3.0-rc.4'tür. [Otomatik güncelleme](/tr/deploy/on_a_machine#otomatik-guncelleme) varsayılan olarak açıktır. 0.3.0'a yükselttikten sonra 0.2.x sürümüne dönülemez. DeepSeek Harness, MIT lisansıyla yayımlanır.

## Desteklenen sistemler

| Sistem               | Mimari            | İlk Neutrino Hub sürümü |
| -------------------- | ----------------- | ----------------------- |
| Linux                | amd64, arm64      | 0.6.4                   |
| Windows              | amd64, arm64      | 0.6.4                   |
| macOS 13.5 veya üstü | Apple çipi, Intel | 0.6.4                   |

## Birden çok hesap

DeepSeek Harness bu makinenin varsayılan hesabıyla çalışır, kurulumda hesap seçmeniz gerekmez. Başka bir hesap da kullanacaksa **Yapılandır** düğmesine tıklayın, **Etkin hesaplar** listesinde hesabı işaretleyin ve **DeepSeek Harness'ı uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

DeepSeek Harness'ın çalışması için bir modele bağlanması gerekir. Hub'ın AI sayfasında bir API anahtarı ya da abonelik ekleyin. Ardından bu hesabı düzenleyin ve **AI araçları hub'ın ağ geçidini kullanır** bölümünün **Kodlama ajanı** sekmesinde **DeepSeek Harness** satırını açın. Ayrıntılar için [AI ağ geçidi](/tr/hub/ai_gateway) sayfasına bakın. Daha sonra programın kendi model sayfasında bir sağlayıcı da ekleyebilirsiniz.

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt kısmında, DeepSeek Harness'ı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **DeepSeek Harness** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_dsh_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, DeepSeek Harness kartı kırmızıyla işaretli](/guide/en/deploy_dsh_02_catalog.webp "DeepSeek Harness kartını seçin")
   ![DeepSeek Harness kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_dsh_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **DeepSeek Harness** satırını seçin. Sağda DeepSeek Harness sekmesi açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, DeepSeek Harness satırı kırmızıyla işaretli](/guide/en/deploy_dsh_04_tab.webp "DeepSeek Harness satırına tıklayın")
   ![DeepSeek Harness sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_dsh_05_install.webp "Yükle düğmesine tıklayın")

1. Sekme her adımı listeler: modülün kendi Node.js'i ve kurulumun denetimi. Bu birkaç saniye sürer. Sekme **kurulu** durumuna geçince **Başlat** düğmesine tıklayın.

   ![Sekme yükleniyor durumunda, altında her adım listeli](/guide/en/deploy_dsh_06_installing.webp "Yükleniyor")
   ![Sekme kurulu durumunda, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_dsh_07_installed.webp "Başlat düğmesine tıklayın")

1. İlk başlatmada ajan önce her etkin hesap için DeepSeek Harness'ı npm ile kurar, sonra hesabı ayarlar ve programı başlatır. Sekme sırayla **başlatılıyor** ve **yükleniyor** durumlarını gösterir. Arada kısa bir süre **durduruldu** görünebilir. Sonunda **çalışıyor** durumuna geçer ve kurulum tamamlanır. npm adımı genellikle bir dakika kadar sürer. Windows'ta Microsoft Defender açıkken yedi sekiz dakika sürer.

   ![Sekme çalışıyor durumunda](/guide/en/deploy_dsh_17_running.webp)

npm adımı başarısız olursa sekme nedenini gösterir, örneğin bir adrese bağlanılamadığını. Ağ düzelince **Başlat** düğmesine yeniden tıklayın, adım yeniden denenir. Diğer durumlar için [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

## Kullanım

Başlamadan önce telefonunuzu ya da bilgisayarınızı hub'a katın. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

İstemcide **Uygulamalar** sayfasını açın ve **DeepSeek Harness (lab)** satırını bulun. Parantez içindeki ad hesabın adıdır. **Kullan** düğmesine tıklayın. Düğmenin yerine **Yapılandır**, **Aç** ve **Durdur** düğmeleri gelir. **Aç** düğmesine tıklayın.

![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_dsh_40_client_use.webp "Kullan düğmesine tıklayın")
![Satırda yerel adres görünüyor, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_dsh_41_client_open.webp "Aç düğmesine tıklayın")

Tarayıcıda DeepSeek Harness açılır. Parola girmeniz gerekmez. İlk açılışta önizleme sürümüyle ilgili bir uyarı görünür. Devam etmek için uyarıyı kapatın. İlk kullanımda, giriş kutusunun yanındaki model listesinden hub'ın modellerinden birini seçin. Bu modeller **Neutrino** altında bulunur. Seçtiğiniz model bundan sonra yeni oturumların varsayılan modeli olur.

![Model listesi açık, Neutrino altındaki bir model kırmızıyla işaretli](/guide/en/deploy_dsh_20_model.webp "Hub'ın bir modelini seçin")
![DeepSeek Harness ilk soruyu yanıtladı](/guide/en/deploy_dsh_21_answer.webp "Bir oturum başlatın")

Giriş kutusuna yapmasını istediğiniz işi yazın ve gönderin. Ajan bu hesapla çalışır ve bu hesabın dosyalarını okuyup yazar.

Bu hesapta `dsh` programını kendiniz de kurduysanız ikisi aynı `~/.dsh` klasörünü kullanır. Ayarlar ve oturumlar ortaktır.

İşiniz bitince istemciye dönüp **Durdur** düğmesine tıklayın. Telefonda da adımlar aynıdır: **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine dokunun.

## Paylaşım

DeepSeek Harness için [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturabilirsiniz. Ziyaretçi bağlantıyı tarayıcıda açar.

1. Panelin sol kenar çubuğunda **Hizmetler** sayfasını açın. **DeepSeek Harness (lab)** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, DeepSeek Harness (lab) satırındaki Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_dsh_12_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına bağlantıyı tanımanızı kolaylaştıracak bir ad girin; bu adı yalnızca siz görürsünüz. Alttaki sarı uyarı, ziyaretçinin bu uygulamayı bu hesapla kullanacağını belirtir. **Geçerlilik** alanı varsayılan olarak 7 gündür, başka bir seçenek seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_dsh_13_share_dialog.webp "Bir ad girin")
   ![Paylaşım iletişim kutusu dolduruldu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_dsh_14_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")

1. Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı ziyaretçiye gönderin. Ardından iletişim kutusunu kapatmak için **Bitti** düğmesine tıklayın. İletişim kutusu kapandıktan sonra panel bu bağlantıyı bir daha göstermez.

   ![Paylaşım iletişim kutusu bağlantıyı ve QR kodunu gösteriyor, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_dsh_15_share_link.webp "Kopyala düğmesine tıklayın")

Ziyaretçi bağlantıyı açtığında oturum açmaz. Sizinle aynı hesabı, aynı oturumları ve aynı model kotasını kullanır.

## Riskler ve sınırlar

Oturumdaki DeepSeek Harness bu hesapla çalışır. Hesabın dosyalarını okuyup yazabilir ve komut çalıştırabilir. Ziyaretçi de aynısını yapabilir. Bu yüzden bağlantıyı yalnızca güvendiğiniz kişilere gönderin.

Linux'ta DeepSeek Harness her başladığında oturum açma token'ını sistem günlüğüne yazar. `adm`, `systemd-journal` ya da `wheel` grubundaki hesaplar sistem günlüğünü okuyabilir. Bu yüzden başka bir hesabın çalışan örneğinde oturum açabilirler. macOS ve Windows'ta günlüğü yalnızca bu hesabın kendisi okuyabilir.

Bu hesabın ana klasöründe bir `.env` dosyası olabilir. Bu dosya, programların başlamasını ya da ağa bağlanmasını etkileyen değişkenler tanımlıyorsa DeepSeek Harness başlamaz. Bu değişkenleri kaldırın ve **Başlat** düğmesine tıklayın.

Windows'ta her örnek bu hesabın kendi masaüstü oturumunda çalışır. Bu yüzden bilgisayarı otomatik kullanma özelliği çalışır. Örnek yalnızca bu hesap bu makinenin masaüstünde oturum açmışken çalışır. Hesap masaüstünde oturum açmamışsa panel **lab hesabı bu makinenin masaüstünde oturum açmış değil.** uyarısını gösterir ve bu satır istemcide kullanılamaz. Hesap masaüstünde bir sonraki oturum açışında örnek otomatik olarak başlar.

macOS'ta bilgisayarı otomatik kullanma özelliği için Sistem Ayarları'nda **Erişilebilirlik** ve **Ekran Kaydı** izinlerinin verilmesi gerekir. Bu izinleri bilgisayarın başındaki kişi vermelidir. DeepSeek Harness'ın kendi yönergelerini izleyin. Ekran kaydına izin verdikten sonra macOS, DeepSeek Harness'ın yardımcı programını kapatıp yeniden açmanız için bir uyarı gösterir.

Linux'ta DeepSeek Harness'ın bilgisayarı otomatik kullanma özelliği yoktur. Office belgelerini önizlerken sistemin yazı tiplerini kullanır. Sistemde Çince yazı tipi yoksa Çince metin boş görünür. Ubuntu ve Debian'da Çince yazı tipi kurmak için şu komutu çalıştırın:

```bash
sudo apt install fonts-noto-cjk
```

Her hesabın kurulumu diskte yaklaşık 850 MB yer kaplar. Çalışan her örnek boştayken yaklaşık 460 MB bellek kullanır.

## Ayarlar

Hesapları etkinleştirmek dışında bu ayarlar varsayılan değerlerinde kalabilir.

| Ayar                                                                      | Yeri                                             | İşlevi                                                                                                                                                                                                                                          |
| ------------------------------------------------------------------------- | ------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**                                                        | Sekmedeki **Yapılandır**                         | İşaretli her hesap bir örnek çalıştırır                                                                                                                                                                                                         |
| **AI araçları hub'ın ağ geçidini kullanır** içindeki **DeepSeek Harness** | **Kullanılabilir hesaplar** içindeki hesap formu | Açıkken hub, bu hesabın DeepSeek Harness'ına **Neutrino** adlı bir sağlayıcı ekler. Bu sağlayıcı [AI ağ geçidinin](/tr/hub/ai_gateway) modellerini içerir. Kapatıldığında yalnızca bu sağlayıcı silinir, sizin eklediğiniz sağlayıcılar korunur |

## Kaldırma

**DeepSeek Harness** sekmesinde **Kaldır** düğmesine tıklayın. Açılan iletişim kutusu her hesabın `~/.dsh` klasörünün ve kurulum klasörünün korunacağını belirtir. Oturumlar ve ayarlar `~/.dsh` içindedir. Onaylamak için **Kaldır** düğmesine tıklayın.

![DeepSeek Harness sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_dsh_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_dsh_51_uninstall_dialog.webp "Onaylayın")

Kaldırma işlemi önce, hub'ın her hesabın `~/.dsh` klasörüne eklediği sağlayıcıyı ve anahtarı siler. Diğer içerik değişmez.
