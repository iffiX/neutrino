---
title: "Tek tıkla Kimi Code dağıtımı"
description: "Neutrino Hub, Kimi Code'u Windows, macOS ya da Linux'a tek tıkla dağıtır. Her hesap kendi sayfasını alır ve bu sayfayı her telefondan ya da dizüstü bilgisayardan açarsınız. Sayfa hub'ın AI ağ geçidini kullanır."
---

# Kimi Code

Kimi Code, Moonshot AI'ın açık kaynak kodlama ajanıdır. Ona tarayıcıda ya da terminalde görev verirsiniz; o da bu makinede kod okur, kod yazar ve komut çalıştırır.

Neutrino Hub, her etkin hesap için istemciden açtığınız bir Kimi Code web sayfası çalıştırır. Hub ayrıca `kimi` komutunu o hesabın terminaline koyar.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Kaynağı **Dış kaynak**, türü **Hesap hizmeti** olarak görünür. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. Kimi Code, MIT lisansıyla yayımlanır.

Kimi Code'un sürümü yayıncıyı izler. Hub, yayıncının sürüm listesini günde bir kez okur. Sekmedeki **Otomatik güncelleme** varsayılan olarak açıktır ve hub her yeni sürümü otomatik olarak kurar.

Hub'ın test ettiği sürüm 2.9.1'dir ve daha yeni sürümler **test edilmedi** olarak işaretlenir. Otomatik güncellemeyi kapatmak için **Otomatik güncelleme** düğmesine bir kez tıklayın. **Başka bir sürüm yükle…** ile bir sürüm seçtiğinizde de otomatik güncelleme kapanır.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64, arm64      | 0.7.0                   |
| Windows | amd64, arm64      | 0.7.0                   |
| macOS   | Apple çipi, Intel | 0.7.0                   |

## Birden çok hesap

Kimi Code bu makinenin varsayılan hesabıyla çalışır, kurulumda hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve **Etkin hesaplar** listesinde hesabı işaretleyin. Ardından **Kimi Code'u uygula** düğmesine tıklayın.

Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın. Hub'ın AI ağ geçidini kullanması için her hesabın **Kimi Code** satırını ayrı ayrı açmanız gerekir.

## Kurulum

Kimi Code'un çalışması için bir modele bağlanması gerekir. Önce hub'ın AI sayfasında bir API anahtarı ya da abonelik ekleyin. Ayrıntılar [AI ağ geçidi](/tr/hub/ai_gateway) sayfasındadır. Ardından bu hesabın **Kimi Code** satırını açın.

Hub'ın ağ geçidini kullanmayacaksanız ilk adım grubunu atlayın. Daha sonra Kimi Code içinde bir Kimi hesabıyla oturum açar ya da bir anahtar girersiniz.

### AI ağ geçidine bağlama

Ağ geçidinde henüz kullanılabilir model yokken bu satırın anahtarı açılamaz.

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt kısmında, Kimi Code'u kuracağınız makineyi seçin. **Kullanılabilir hesaplar** listesinde, kullanacağınız hesabın satırındaki **Düzenle** düğmesine tıklayın. Görseldeki hesap lab'dır.

   ![Makine sayfasındaki Kullanılabilir hesaplar, lab satırındaki Düzenle düğmesi kırmızıyla işaretli](/guide/en/deploy_kimi_code_01_account_edit.webp)

1. Hesap formunda **AI araçları hub'ın ağ geçidini kullanır** alanı vardır. Alanın üstünde sekmeler görünüyorsa önce **Kodlama ajanı** sekmesini seçin. Liste aynı anda sekiz satır gösterir. **Kimi Code** satırına kadar aşağı kaydırın ve anahtarını açın. Anahtarın sağında bir model seçim kutusu görünür. İlk seçenek olan **Ağ geçidi varsayılanı**, hub'ın varsayılan modelini kullanır. Belirli bir model de seçebilirsiniz.

   ![Kodlama ajanı listesi, Kimi Code satırının anahtarı kırmızıyla işaretli](/guide/en/deploy_kimi_code_02_coding_agent_row.webp "Kimi Code satırını açın")
   ![Kimi Code satırının model listesi açık, bir model kırmızıyla işaretli](/guide/en/deploy_kimi_code_03_model.webp "Bir model seçin")

1. Formun sağ altındaki **Kaydet** düğmesine tıklayın. Bu hesabın satırı **Hub'ın AI ağ geçidini kullanıyor** durumunu gösterdiğinde ayar geçerli olmuştur.

   ![lab satırında Hub'ın AI ağ geçidini kullanıyor yazıyor](/guide/en/deploy_kimi_code_04_saved.webp)

### Modülü dağıtma

1. Aynı makine sayfasının **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **AI ajanları** kategorisindeki **Kimi Code** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_kimi_code_10_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Kimi Code kartı kırmızıyla işaretli](/guide/en/deploy_kimi_code_11_catalog.webp "Kimi Code kartını seçin")
   ![Kimi Code kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_kimi_code_12_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Kimi Code** satırını seçin. Sağda Kimi Code sekmesi açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, Kimi Code satırı kırmızıyla işaretli](/guide/en/deploy_kimi_code_13_tab.webp "Kimi Code satırına tıklayın")
   ![Kimi Code sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_kimi_code_14_install.webp "Yükle düğmesine tıklayın")

1. Sekme her adımı listeler. Ajan, Kimi Code program paketini indirir. linux-x64 paketi yaklaşık 62 MiB'tır ve açıldıktan sonra yaklaşık 196 MB yer kaplar. Her makinede yalnızca bir kopya açılır. Sekme **kurulu** durumuna geçince **Başlat** düğmesine tıklayın.

   ![Sekme yükleniyor durumunda, altında her adım listeli](/guide/en/deploy_kimi_code_15_installing.webp "Yükleniyor")
   ![Sekme kurulu durumunda, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_kimi_code_16_installed.webp "Başlat düğmesine tıklayın")

1. Ajan önce her etkin hesabı ayarlar, sonra o hesabın örneğini başlatır. Bir sürüm ilk kez başlarken Kimi Code yaklaşık 34 MB web sayfası dosyasını hesabın `~/.cache/kimi-code` klasörüne açar. Bu Linux'ta yaklaşık 11 saniye sürer. Sekme **çalışıyor** durumuna geçince kurulum tamamlanmıştır. Sürüm satırı kurulu sürümü gösterir. **Otomatik güncelleme** açıkken bu, yayıncının en yeni sürümüdür.

   ![Sekme çalışıyor durumunda](/guide/en/deploy_kimi_code_17_running.webp)

İndirme başarısız olursa sekme nedenini gösterir, örneğin bir adrese bağlanılamadığını. Ağ düzelince **Yükle** düğmesine yeniden tıklayın, kurulum yeniden denenir. Diğer durumlar için [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

## Kullanım

Başlamadan önce telefonunuzu ya da bilgisayarınızı hub'a katın. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

İstemcide **Uygulamalar** sayfasını açın ve **Kimi Code (lab)** satırını bulun; parantez içindeki ad hesabın adıdır. **Kullan** düğmesine tıklayın; düğmenin yerine **Yapılandır**, **Aç** ve **Durdur** düğmeleri gelir. **Aç** düğmesine tıklayın.

![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_kimi_code_20_client_use.webp "Kullan düğmesine tıklayın")
![Satırda yerel adres görünüyor, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_kimi_code_21_client_open.webp "Aç düğmesine tıklayın")

Tarayıcıda Kimi Code web sayfası açılır. Parola girmeniz gerekmez. İlk açılışta ayarları şu sırayla tamamlayın:

1. Karşılama adımında dili ve görünümü seçin, sonra devam edin. Bu adımı atlayabilirsiniz de.
1. Model yapılandırma adımında, bu hesabın **Kimi Code** satırı açıksa hub'ın modelleri Kimi Code'da zaten vardır. Adımı atlayıp sonraya bırakın. Satır kapalıysa kimi.com ya da kimi.ai hesabıyla oturum açın veya özel bir satıcı ekleyin.
1. İlk mesajı göndermeden önce çalışma alanı olarak bir klasör seçin. Bu makinede yeni bir proje oluşturun ve projenin adını ve klasörünü girin.
1. Kimi Code bu projeye güvenip güvenmediğinizi sorar. Projeye güvenme seçeneğini seçin.

Ayarlar tamamlanınca sayfada proje ve giriş kutusu görünür. Giriş kutusunun altında o an kullanılan model yazar. Giriş kutusuna yapmasını istediğiniz işi yazın ve gönderin.

Kimi Code bu hesapla çalışır ve bu hesabın dosyalarını okuyup yazar. Tarayıcı oturumu 7 gün saklar. Süre dolunca istemcide **Aç** düğmesine yeniden tıklayın.

![Kimi Code web sayfası, giriş kutusu kırmızıyla işaretli](/guide/en/deploy_kimi_code_22_page.webp "Kimi Code web sayfası")
![Kimi Code ilk soruyu yanıtladı](/guide/en/deploy_kimi_code_23_answer.webp "Bir oturum başlatın")

Kimi Code'u terminalde de kullanabilirsiniz. Bu hesap için yeni bir terminal açın ve `kimi` komutunu çalıştırın. Kurulumdan önce açılmış bir terminal eski PATH'i kullanır ve modülün kurduğu `kimi` komutunu bulamaz.

Terminali doğrudan bu makinede ya da istemciden açabilirsiniz. Ayrıntılar için [Terminal](/tr/deploy/terminal) sayfasına bakın.

Bir klasörde ilk kez çalıştırdığınızda Kimi Code **Trust this project?** diye sorar. **Trust and continue** seçeneğini seçip Enter tuşuna basın. **Exit** seçeneği programdan çıkar.

![Terminalde kimi çalışıyor, Trust this project sorusu görünüyor](/guide/zh/deploy_kimi_code_25_terminal.webp)

Web sayfası ve `kimi` komutu bu hesabın `~/.kimi-code` klasörünü ortak kullanır. Ayarlar ve oturumlar ortaktır.

İşiniz bitince istemciye dönüp **Durdur** düğmesine tıklayın. Telefonda da adımlar aynıdır: **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine dokunun.

## Paylaşım

Kimi Code için [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturabilirsiniz. Ziyaretçi bağlantıyı tarayıcıda açar.

1. Panelin sol kenar çubuğunda **Hizmetler** sayfasını açın. **Kimi Code (lab)** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, Kimi Code (lab) satırındaki Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_kimi_code_30_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına bağlantıyı tanımanızı kolaylaştıracak bir ad girin; bu adı yalnızca siz görürsünüz. Alttaki sarı uyarı, ziyaretçinin bu uygulamayı bu hesapla kullanacağını belirtir. **Geçerlilik** alanı varsayılan olarak 7 gündür, başka bir seçenek seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_kimi_code_31_share_dialog.webp "Bir ad girin")
   ![Paylaşım iletişim kutusu dolduruldu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_kimi_code_32_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")

1. Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı ziyaretçiye gönderin. Ardından iletişim kutusunu kapatmak için **Bitti** düğmesine tıklayın. İletişim kutusu kapandıktan sonra panel bu bağlantıyı bir daha göstermez.

   ![Paylaşım iletişim kutusu bağlantıyı ve QR kodunu gösteriyor, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_kimi_code_33_share_link.webp "Kopyala düğmesine tıklayın")

Ziyaretçi bağlantıyı açtığında oturum açmaz. Sizinle aynı hesabı, aynı oturumları ve aynı model kotasını kullanır.

## Riskler ve sınırlar

Oturumdaki Kimi Code bu hesapla çalışır. Hesabın dosyalarını okuyup yazabilir ve komut çalıştırabilir. Ziyaretçi de aynısını yapabilir. Bu yüzden bağlantıyı yalnızca güvendiğiniz kişilere gönderin.

Ajan, her örneği başlatmadan önce web sayfasının token'ını bu hesabın `~/.kimi-code/server.token` dosyasına yazar. Bu hesapta `kimi web` komutunu kendiniz çalıştırdığınızda aynı token kullanılır.

Modülün kurduğu Kimi Code'da programın kendi otomatik güncellemesi kapalıdır ve sürümü hub yönetir.

Windows'ta sistem PATH'inde başka bir Kimi Code kopyası varsa bu hesabın terminali o kopyayı çalıştırır. Windows önce sistem PATH'ine, sonra kullanıcı PATH'ine bakar. Modülün kurduğu `kimi` komutunu kullanmak istiyorsanız önce diğer kopyayı kaldırın ya da onun klasörünü sistem PATH'inden silin.

## Ayarlar

Hesap etkinleştirme ve **Kimi Code** satırı dışında bu ayarlar varsayılan değerlerinde kalabilir.

| Ayar                    | Yeri                                                                 | İşlevi                                                                                                                                                                                 |
| ----------------------- | -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**      | Sekmedeki **Yapılandır**                                             | İşaretli her hesap bir örnek çalıştırır ve `kimi` bu hesabın PATH'inin en önüne konur                                                                                                  |
| **Kimi Code** satırı    | Hesap formundaki **AI araçları hub'ın ağ geçidini kullanır**         | Açıkken hub, bu hesabın `~/.kimi-code/config.toml` dosyasına kendi sağlayıcısını ekler. Sizin eklediğiniz sağlayıcılar korunur. Kapatıldığında dosya, açılmadan önceki içeriğine döner |
| **Otomatik güncelleme** | Sekmedeki sürüm satırında **Başka bir sürüm yükle…** düğmesinin yanı | Varsayılan olarak açıktır. Yayıncı yeni bir sürüm çıkardığında hub onu otomatik olarak kurar                                                                                           |

Ajanın `kimi` komutunu PATH'in en önüne nasıl koyduğu, [Claude Code](/tr/deploy/claude_code#ayarlar) sayfasının Ayarlar bölümünde anlatılır.

## Kaldırma

**Kimi Code** sekmesinde **Kaldır** düğmesine tıklayın. İletişim kutusunda şu yazar: Her hesabın `~/.kimi-code` içindeki ayarları ve oturumları korunur. Bu modülün dışında kurulmuş Kimi Code da korunur.

Onaylamak için **Kaldır** düğmesine tıklayın.

![Kimi Code sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_kimi_code_40_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_kimi_code_41_uninstall_dialog.webp "Onaylayın")

Kaldırma sırasında ajan her örneği ve modülün kurduğu programı siler, `kimi` komutunu da her etkin hesabın PATH'inden çıkarır. Kaldırma işlemi hesap formundaki **Kimi Code** satırını değiştirmez.

Hub'ın ağ geçidine artık ihtiyacınız yoksa bu satırı kapatın. `~/.kimi-code/config.toml` dosyası eski hâline döner.
