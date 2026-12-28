---
title: "Tek tıkla CloudCLI dağıtımı"
description: "Neutrino Hub, CloudCLI'ı tek tıkla dağıtır ve Claude Code'a bir web arayüzü verir. Windows, macOS ve Linux desteklenir; AI ile kod yazmaya telefonunuzdan da devam edersiniz."
---

# CloudCLI

CloudCLI, Claude Code gibi AI kodlama araçları için bir web arayüzüdür. Telefonunuzda CloudCLI ile bir AI aracına bilgisayarınızdaki kodu değiştirtebilirsiniz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

CloudCLI her hesap için bir örnek çalıştırır. Bu yüzden onu kullandığınız her hesap için etkinleştirin. Birden çok AI aracını tek bir web sayfasında kullanmak için bunun yerine [Codeg](/tr/deploy/codeg) kullanabilirsiniz.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64, arm64      | 0.5.0                   |
| Windows | amd64             | 0.5.0                   |
| macOS   | Apple çipi, Intel | 0.5.0                   |

## Birden çok hesap

CloudCLI makinenin varsayılan hesabıyla çalışır, bu yüzden kurulum sırasında hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın, **Etkin hesaplar** altında hesabı işaretleyin. Ardından **CloudCLI'ı uygula** düğmesine tıklayın. Ayrıntılar [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümündedir.

## Kurulum

CloudCLI kendi Claude Code kopyasıyla gelir. Kurmadan önce CloudCLI'ın bir modele erişmesi gerekir. Önerilen kurulum için hub'ın **AI** sayfasında bir abonelik ya da API anahtarı ekleyin. Ardından bu hesabı düzenleyin. **AI araçları hub'ın ağ geçidini kullanır** altında, **Kodlama ajanı** sekmesindeki **Claude Code** satırını açın. Ayrıntılar [AI ağ geçidi](/tr/hub/ai_gateway) sayfasındadır. CloudCLI içindeki Codex, **Codex** satırını izler.

AI ağ geçidini kullanmıyorsanız önce Claude hesabınızla Claude Code'da oturum açın. Örneğin [Claude Code](/tr/deploy/claude_code) modülünü kurun ve bir terminalde `claude` komutunu çalıştırın. Oturum bu hesabın `~/.claude` klasörüne kaydedilir ve CloudCLI onu paylaşır.

CloudCLI `claude` programını yalnızca şu klasörlerde arar. Resmî kurulum komutunun kullandığı klasör de bunların arasındadır:

| Sistem  | Klasörler                                                         |
| ------- | ----------------------------------------------------------------- |
| Linux   | `~/.local/bin`, `~/bin`, `/usr/local/bin`, `/usr/bin`             |
| macOS   | `~/.local/bin`, `~/bin`, `/opt/homebrew/bin`, `/usr/local/bin`    |
| Windows | `%APPDATA%\npm` ya da bu hesabın `PATH` değişkenindeki bir klasör |

CloudCLI'ı panelde kurun:

1. Paneli bir tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde uygulamayı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **CloudCLI** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, CloudCLI kartı kırmızıyla işaretli](/guide/en/deploy_cloudcli_02_catalog.webp "CloudCLI kartını seçin")
   ![CloudCLI kartı vurgulanmış, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **CloudCLI** satırını seçin. Sağda modülün sekmesi açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, CloudCLI satırı kırmızıyla işaretli](/guide/en/deploy_cloudcli_04_tab.webp "CloudCLI satırını seçin")
   ![CloudCLI sekmesinde kurulu değil durumu görünüyor, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_05_install.webp "Yükle düğmesine tıklayın")

1. Sekme her adımı listeler. İlk adım birlikte gelen Node.js'i kurar ve hızlı biter. Sekmede **kurulu** görününce **Başlat** düğmesine tıklayın.

   ![Sekmede yükleniyor durumu görünüyor, ilk adım Node.js](/guide/en/deploy_cloudcli_06_installing.webp "Yükleniyor")
   ![Sekmede kurulu durumu görünüyor, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_07_installed.webp "Başlat düğmesine tıklayın")

1. Sekme **npm çalıştır, hesap: lab** adımını listeler. Bu adım CloudCLI'ı varsayılan hesap lab için npm ile kurar. İlk seferde ağa ve makinenin hızına göre birkaç dakikadan on dakikadan fazlasına kadar sürer. Sayfayı açık tutabilir ya da kapatabilirsiniz; adım makinede çalışmaya devam eder.
1. Tüm adımlar yeşile döndükten yaklaşık yarım dakika sonra sekmede **çalışıyor** görünür. Kurulum tamamlanmıştır.

   ![Sekmede çalışıyor durumu görünüyor, listelenen her adımda yeşil nokta var](/guide/en/deploy_cloudcli_17_running.webp)

npm adımı başarısız olursa sekme nedenini gösterir, örneğin ulaşılamayan bir adresi. Ağ düzelince yeniden denemek için **Başlat** düğmesine yeniden tıklayın. Diğer hatalar için [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

## Kullanım

Başlamadan önce telefonunuzu ya da bilgisayarınızı hub'a katın. Ayrıntılar [Hub'a katılma](/tr/access/join) sayfasındadır.

İstemcide **Uygulamalar** sayfasını açın ve **CloudCLI (lab)** satırını bulun; parantez içindeki ad hesabın adıdır. **Kullan** düğmesine tıklayın; satırda **Yapılandır**, **Aç** ve **Durdur** düğmeleri görünür. **Aç** düğmesine tıklayın.

![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_40_client_use.webp "Kullan düğmesine tıklayın")
![Satırda yerel bir adres var, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_41_client_open.webp "Aç düğmesine tıklayın")

CloudCLI tarayıcıda parola sormadan açılır. İlk açılış İngilizce iki kurulum ekranı gösterir. Başlamak için ikisini de tamamlayın:

1. İlk ekran **Git Configuration** ekranıdır. **Git Name** ve **Git Email** alanlarına adınızı ve e-posta adresinizi girin. CloudCLI bunları bu hesabın git ayarlarına yazar. **Next** düğmesine tıklayın.

   ![Git Configuration ekranı, Git Name alanı kırmızıyla işaretli](/guide/en/deploy_cloudcli_20_git_config.webp "Adınızı ve e-posta adresinizi girin")
   ![İki alan da dolu, Next düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_21_git_next.webp "Next düğmesine tıklayın")

1. İkinci ekran **Connect Your AI Agents** ekranıdır. Her aracın oturumunun açık olup olmadığını gösterir. Bu oturumların her biri sonraya kalabilir. **Complete Setup** düğmesine tıklayın.

   ![Connect Your AI Agents ekranı, Complete Setup düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_22_connect_agents.webp)

Ana sayfada arayüz dilini değiştirebilirsiniz, örneğin Çinceye:

1. **Quick Settings** panelini açmak için pencerenin sağ kenarındaki küçük oka tıklayın. **Language** alanında dili seçin, örneğin **简体中文**.

   ![Ana sayfa, sağdaki küçük ok kırmızıyla işaretli](/guide/en/deploy_cloudcli_23_home.webp "Küçük oka tıklayın")
   ![Quick Settings açık, Language alanı kırmızıyla işaretli](/guide/en/deploy_cloudcli_24_language.webp "Bir dil seçin")

1. Arayüz o dile geçer ve sonraki açılışlarda da o dilde kalır.

   ![Ana sayfa Çince gösteriliyor](/guide/en/deploy_cloudcli_25_home_zh.webp)

CloudCLI'daki bir proje, makinedeki bir klasördür. İlk kullanımdan önce bir proje oluşturun:

1. Sol üst köşedeki **+** düğmesine tıklayın. **Workspace Path** alanına klasörün tam yolunu girin, bu örnekte `/home/lab/demo`. **Next** düğmesine tıklayın.

   ![Sol üst köşedeki artı düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_26_new_project.webp "+ düğmesine tıklayın")
   ![Yeni proje iletişim kutusu, Workspace Path alanı kırmızıyla işaretli](/guide/en/deploy_cloudcli_27_new_project_path.webp "Yolu girin")

1. Yolun doğru olduğunu denetleyin, ardından **Create Project** düğmesine tıklayın. Proje soldaki listede görünür. Projeyi seçin.

   ![Onay ekranı, Create Project düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_28_new_project_confirm.webp "Create Project düğmesine tıklayın")
   ![Soldaki listeye demo eklendi, kırmızıyla işaretli](/guide/en/deploy_cloudcli_29_project_listed.webp "demo projesini seçin")

1. Sağda yeni bir oturum açılır. Alttaki giriş kutusuna Claude Code'un yapmasını istediğiniz işi yazın. Göndermek için Enter tuşuna basın. Sağ üst köşedeki sekmelerle **Shell**, **Files** ve **Source Control** görünümlerine geçersiniz.

   ![Proje açık, altta giriş kutusu](/guide/en/deploy_cloudcli_30_project_open.webp)

CloudCLI 1.37.3 gönderdiğiniz her mesajı iki kez gösterir ve bir kez gönderir.

İşiniz bitince istemciye dönün ve **Durdur** düğmesine tıklayın. Yerel adres de kapanır. Tarayıcı oturum açma ekranı gösterirse istemciye dönün ve **Aç** düğmesine yeniden tıklayın.

Telefonda adımlar aynıdır: **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine dokunun. Uygulama telefonun tarayıcısında açılır.

![Telefonda CloudCLI](/guide/en/access_android_14_browser.webp)

## Paylaşım

CloudCLI [Uygulama paylaşımı](/tr/share/web_share) ile bir bağlantı oluşturabilir. Ziyaretçinin bağlantıyı açmak için yalnızca bir tarayıcıya ihtiyacı vardır.

1. Panelin sol kenar çubuğunda **Hizmetler** öğesini seçin. **CloudCLI (lab)** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, CloudCLI satırının Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_12_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına bağlantıyı tanımanıza yardımcı olacak bir ad girin; bu adı yalnızca siz görürsünüz. Alttaki sarı uyarı, ziyaretçinin bu uygulamayı lab hesabıyla kullandığını belirtir. **Geçerlilik** varsayılan olarak 7 gündür ve başka bir seçenek seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli, altında sarı uyarı](/guide/en/deploy_cloudcli_13_share_dialog.webp "Ad girin")
   ![Doldurulmuş paylaşım iletişim kutusu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_14_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")

1. Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı ziyaretçiye gönderin. Ardından iletişim kutusunu kapatmak için **Bitti** düğmesine tıklayın. İletişim kutusu kapandıktan sonra panel bağlantıyı artık göstermez.

   ![Paylaşım iletişim kutusu bağlantıyı ve QR kodunu gösteriyor, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_cloudcli_15_share_link.webp "Kopyala düğmesine tıklayın")

Ziyaretçi bağlantıyı açar ve oturum açmadan CloudCLI'a girer. Sizinle aynı hesabı kullanır.

![Ziyaretçinin tarayıcısında CloudCLI açık](/guide/en/deploy_cloudcli_16_visitor.webp)

## Riskler ve sınırlar

Ziyaretçi projelerinizi ve oturumlarınızı görür ve sizin AI kotanızı kullanır. AI araçları bu hesabın dosyalarını okuyup yazabilir ve komut çalıştırabilir. Ziyaretçi de aynısını yapabilir. Bağlantıyı yalnızca güvendiğiniz kişilere gönderin.

CloudCLI sol alt köşesinde bir güncelleme bildirimi gösterebilir. Sürümü panel yönetir. Güncellemek için paneldeki **Güncelle** düğmesine tıklayın.

Neutrino Hub'ı sıfırladıktan ya da yeniden kurduktan sonra CloudCLI yeni bir hesap veritabanı kullanır. Dosyalarınız bilgisayarda kalır, yeni veritabanında önceki kayıtların hiçbiri yoktur.

## Ayarlar

Etkin hesaplar dışında şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                        | Yeri                                              | İşlevi                                                                                               |
| ------------------------------------------- | ------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**                          | Sekmedeki **Yapılandır**                          | İşaretli her hesap, diğerlerinden ayrı bir örnek çalıştırır                                          |
| **Güncelle**, **Başka bir sürüm yükle…**    | Sekmedeki durumun altında                         | Sürümü değiştirir; adımlar [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) bölümündedir |
| **AI araçları hub'ın ağ geçidini kullanır** | **Kullanılabilir hesaplar** altındaki hesap formu | Açık olan her satırda, bu hesabın o aracı [AI ağ geçidini](/tr/hub/ai_gateway) kullanır              |

## Kaldırma

1. **CloudCLI** sekmesinde **Kaldır** düğmesine tıklayın.

   ![CloudCLI sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_50_uninstall.webp)

1. İletişim kutusu her hesabın verilerinin kaldığı klasörü gösterir. Kaldırma bu verileri korur. Onaylamak için **Kaldır** düğmesine tıklayın.

   ![Kaldırma iletişim kutusu verilerin kaldığı yeri gösteriyor, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_cloudcli_51_uninstall_dialog.webp)

Kaldırma bu uygulamanın tüm paylaşımlarını sonlandırır. Uygulamayı yeniden kurduğunuzda geçen sefer seçtiğiniz hesaplar seçili kalır. **Başlat** düğmesine tıklayınca bu hesaplar çalışır.
