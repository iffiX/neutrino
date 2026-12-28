---
title: "Tek tıkla CodeBuddy Code dağıtımı"
description: "Neutrino Hub, CodeBuddy Code'u Windows, macOS ya da Linux'a tek tıkla dağıtır: Tencent'in kodlama ajanını tarayıcıda kullanırsınız ve CodeBuddy Code hub'ın AI ağ geçidine bağlanır."
---

# CodeBuddy Code

CodeBuddy Code, Tencent'in kodlama ajanıdır. Onunla tarayıcıda ya da terminalde konuşursunuz; o da makinede kod okuyup yazar ve komut çalıştırır. Neutrino Hub her etkin hesap için istemciden açtığınız bir CodeBuddy Code sayfası kurar ve çalıştırır. Hub `codebuddy` komutunu da o hesabın terminaline koyar.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Kaynağı **Dış kaynak**, türü **Hesap hizmeti** olarak görünür. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. CodeBuddy Code, Tencent'in kendi lisansıyla dağıtılır. Lisansın adı README dosyasında geçer.

CodeBuddy Code'un sürümü yayıncıyı izler. Hub npm'deki sürüm listesini her gün okur. Sekmedeki **Otomatik güncelleme** varsayılan olarak açıktır ve hub her yeni sürümü kurar.

Hub'ın test ettiği sürüm 2.190.0'dır ve daha yeni sürümler **test edilmedi** olarak işaretlenir. Otomatik güncellemeyi kapatmak için **Otomatik güncelleme** düğmesine tıklayın. **Başka bir sürüm yükle…** ile bir sürüm seçtiğinizde de otomatik güncelleme kapanır.

## Desteklenen sistemler

| Sistem               | Mimari            | İlk Neutrino Hub sürümü |
| -------------------- | ----------------- | ----------------------- |
| Linux                | amd64, arm64      | 0.7.0                   |
| Windows              | amd64, arm64      | 0.7.0                   |
| macOS 13.5 veya üstü | Apple çipi, Intel | 0.7.0                   |

## Birden çok hesap

CodeBuddy Code makinenin varsayılan hesabıyla çalışır, bu yüzden kurulum sırasında hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve **Etkin hesaplar** altında hesabı işaretleyin. Ardından [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümündeki gibi **CodeBuddy Code'u uygula** düğmesine tıklayın. Her hesabın kendi CodeBuddy Code kopyası ve ayrı ayrı açılan kendi **CodeBuddy Code** satırı vardır.

## Kurulum

CodeBuddy Code'un çalışması için bir model gerekir. Önce hub'ın AI sayfasında bir API anahtarı ya da abonelik ekleyin. Ayrıntılar [AI ağ geçidi](/tr/hub/ai_gateway) sayfasındadır. Ardından bu hesabın **CodeBuddy Code** satırını açın. Hub'ın ağ geçidini kullanmıyorsanız ilk adım grubunu atlayın ve daha sonra CodeBuddy Code'un sayfasında CodeBuddy hesabınızla oturum açın.

### AI ağ geçidine bağlama

Ağ geçidinde henüz kullanılabilir bir model yoksa bu satırın anahtarı açılamaz. Bu satırı açtığınızda veya kapattığınızda hub bu hesabın CodeBuddy Code hizmetini yeniden başlatır. Web sayfasında süren konuşma kesilir.

1. Paneli bir tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde uygulamayı kuracağınız makineyi seçin. **Kullanılabilir hesaplar** alanında kullanmak istediğiniz hesabın satırındaki **Düzenle** düğmesine tıklayın. Resimdeki hesap lab'dır.

   ![Makine sayfasının Kullanılabilir hesaplar alanı, lab satırının Düzenle düğmesi kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_01_account_edit.webp)

1. Hesap formundaki **AI araçları hub'ın ağ geçidini kullanır** alanında sekmeler görünüyorsa **Kodlama ajanı** sekmesini açın. Liste bir seferde sekiz satır gösterir; **CodeBuddy Code** satırına kaydırın ve anahtarını açın. Anahtarın yanında bir model seçici görünür. İlk seçeneği olan **Ağ geçidi varsayılanı** hub'ın varsayılan modelini kullanır; bunun yerine belirli bir model de seçebilirsiniz.

   ![Kodlama ajanı listesi, CodeBuddy Code satırının anahtarı kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_02_coding_agent_row.webp "CodeBuddy Code satırını açın")
   ![CodeBuddy Code satırının model seçicisi açık, bir model kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_03_model.webp "Bir model seçin")

1. Formun sağ alt köşesindeki **Kaydet** düğmesine tıklayın. Bu hesabın satırında **Hub'ın AI ağ geçidini kullanıyor** yazısı göründüğünde ayar geçerli olmuştur.

   ![lab satırında Hub'ın AI ağ geçidini kullanıyor yazısı görünüyor](/guide/en/deploy_codebuddy_code_04_saved.webp)

### Modülü dağıtma

1. Aynı makine sayfasının **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **CodeBuddy Code** kartını seçin. Kart **AI ajanları** kategorisindedir. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_10_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, CodeBuddy Code kartı kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_11_catalog.webp "CodeBuddy Code kartını seçin")
   ![CodeBuddy Code kartı vurgulanmış, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_12_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **CodeBuddy Code** satırını seçin; sağda modülün sekmesi açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, CodeBuddy Code satırı kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_13_tab.webp "CodeBuddy Code satırına tıklayın")
   ![CodeBuddy Code sekmesinde kurulu değil durumu görünüyor, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_14_install.webp "Yükle düğmesine tıklayın")

1. Sekme her adımı listeler: Önce birlikte gelen Node.js kurulur, ardından kurulum denetlenir. Sekmede **kurulu** görününce **Başlat** düğmesine tıklayın.

   ![Sekmede yükleniyor durumu görünüyor, altında her adım listeleniyor](/guide/en/deploy_codebuddy_code_15_installing.webp "Yükleniyor")
   ![Sekmede kurulu durumu görünüyor, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_16_installed.webp "Başlat düğmesine tıklayın")

1. İlk başlatmada ajan önce her etkin hesap için CodeBuddy Code'u npm ile kurar, ardından hesabı ayarlar ve başlatır. Sekme sırayla **başlatılıyor** ve **yükleniyor** gösterir, sonunda **çalışıyor** gösterir. Bu noktada kurulum tamamlanmıştır. npm adımı Linux'ta yaklaşık 43 saniye, Microsoft Defender açık bir Windows'ta yaklaşık 7 dakika sürer.

   ![Sekmede çalışıyor durumu görünüyor](/guide/en/deploy_codebuddy_code_17_running.webp)

npm adımı başarısız olursa sekme nedenini gösterir, örneğin bir adrese bağlanılamadığını. Ağ düzeldikten sonra **Başlat** düğmesine yeniden tıklayınca adım yeniden denenir. Diğer durumlar için [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

## Kullanım

Başlamadan önce telefonunuzu veya bilgisayarınızı hub'a katın. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

İstemcide **Uygulamalar** sayfasını açın ve **CodeBuddy Code (lab)** satırını bulun; parantez içindeki ad hesabın adıdır. **Kullan** düğmesine tıklayın; satırda **Yapılandır**, **Aç** ve **Durdur** düğmeleri görünür. **Aç** düğmesine tıklayın.

![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_20_client_use.webp "Kullan düğmesine tıklayın")
![Satırda yerel bir adres var, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_21_client_open.webp "Aç düğmesine tıklayın")

Tarayıcı CodeBuddy Code sayfasını açar; sayfa parolası girmeniz gerekmez. Hesabın **CodeBuddy Code** satırı açıkken sayfa doğrudan hub'ın modelleriyle sohbeti açar ve CodeBuddy oturumu açmanız gerekmez. Varsayılan model, bu satırda seçilen modeldir.

Satır kapalıyken sayfa önce CodeBuddy Code oturum açma ekranını gösterir. `~/.codebuddy/settings.json` dosyasında kendiniz bir model ayarladıysanız CodeBuddy Code sizin modelinizi kullanır.

![CodeBuddy Code konuşma sayfası, giriş kutusu kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_22_page.webp "Yapılacak işi giriş kutusuna yazın")

Yapmasını istediğiniz işi giriş kutusuna yazın ve gönderin. CodeBuddy Code bu hesabın kimliğiyle çalışır ve bu hesabın dosyalarını okuyup yazar.

![CodeBuddy Code ilk soruyu yanıtladı](/guide/en/deploy_codebuddy_code_23_answer.webp "Konuşmayı başlatın")

CodeBuddy Code'u terminalde de kullanabilirsiniz. Bu hesap için yeni bir terminal açın ve `codebuddy` komutunu çalıştırın. Kurulumdan önce açılmış bir terminal eski PATH'ini korur ve modülün kurduğu `codebuddy` programını bulamaz. Terminali doğrudan makinede ya da istemciden açabilirsiniz; ayrıntılar [Terminal](/tr/deploy/terminal) sayfasındadır.

Bir klasörde ilk kez çalıştırdığınızda CodeBuddy Code **Do you trust the files in this folder?** sorusunu gösterir. **Trust folder only** seçeneğini seçin ve Enter tuşuna basın. Esc tuşuna basarsanız program kapanır.

![Terminalde codebuddy çalışıyor, Do you trust the files in this folder sorusu görünüyor](/guide/zh/deploy_codebuddy_code_25_terminal.webp)

Web sayfası ve `codebuddy` komutu `~/.codebuddy` klasörünü paylaşır. Ayarlar ve oturumlar ortaktır.

İşiniz bitince istemciye dönün ve **Durdur** düğmesine tıklayın. Telefonda adımlar aynıdır: **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine dokunun.

## Paylaşım

CodeBuddy Code için [Uygulama paylaşımı](/tr/share/web_share) ile bir bağlantı oluşturabilirsiniz. Ziyaretçi bağlantıyı bir tarayıcıda açar.

1. Panelin sol kenar çubuğunda **Hizmetler** öğesine tıklayın. **CodeBuddy Code (lab)** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, CodeBuddy Code (lab) satırının Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_30_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına bağlantıyı tanımanıza yardımcı olacak bir ad girin; bu adı yalnızca siz görürsünüz. Alttaki sarı uyarı, ziyaretçinin bu uygulamayı bu hesabın kimliğiyle kullanacağını belirtir. **Geçerlilik** varsayılan olarak 7 gündür ve başka bir seçenek seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_31_share_dialog.webp "Ad girin")
   ![Doldurulmuş paylaşım iletişim kutusu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_32_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")

1. Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı ziyaretçiye gönderin. Ardından iletişim kutusunu kapatmak için **Bitti** düğmesine tıklayın. İletişim kutusu kapandıktan sonra panel bu bağlantıyı artık göstermez.

   ![Paylaşım iletişim kutusu bağlantıyı ve QR kodunu gösteriyor, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_33_share_link.webp "Kopyala düğmesine tıklayın")

Ziyaretçi bağlantıyı açınca oturum açmaz. Sizinle aynı hesabı, aynı oturumları ve aynı model kotasını kullanır.

## Riskler ve sınırlar

Oturumdaki CodeBuddy Code bu hesabın kimliğiyle çalışır. Hesabın dosyalarını okuyup yazabilir ve komut çalıştırabilir. Ziyaretçi de aynı şeyleri yapabilir. Bu yüzden bağlantıyı yalnızca güvendiğiniz kişilere gönderin.

Hesap formundaki **CodeBuddy Code** satırını açmak veya kapatmak bu hesabın CodeBuddy Code hizmetini yeniden başlatır. Web sayfasında süren konuşma kesilir. Bu satırı değiştirmeden önce konuşmanın bitmesini bekleyin.

Modülün kurduğu CodeBuddy Code'da kendi otomatik güncellemesi kapalıdır ve sürümü hub yönetir.

Her hesabın kurulumu yaklaşık 542 MB disk alanı kaplar.

Windows, sistem PATH'ini kullanıcı PATH'inden önce arar. Bu yüzden Windows'ta başka bir CodeBuddy Code kopyası sistem PATH'indeyse bu hesabın terminali o kopyayı çalıştırır. Modülün kurduğu `codebuddy` programını kullanmak istiyorsanız önce diğer kopyayı kaldırın ya da klasörünü sistem PATH'inden silin.

## Ayarlar

Hesap etkinleştirme ve **CodeBuddy Code** satırı dışında şu ayarlar varsayılan değerlerinde kalabilir.

| Ayar                      | Yeri                                                                  | İşlevi                                                                                                                                                                                        |
| ------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**        | Sekmedeki **Yapılandır**                                              | İşaretli her hesaba bir CodeBuddy Code kopyası kurulur ve bir örnek çalışır; `codebuddy` de bu hesabın PATH'inin en önüne konur                                                               |
| **CodeBuddy Code** satırı | Hesap formundaki **AI araçları hub'ın ağ geçidini kullanır**          | Açıkken hub, hesabın `~/.codebuddy/models.json` dosyasına kendi modelini ekler; sizin modelleriniz kalır. Kapatıldığında `models.json` ve `settings.json` açılmadan önceki içeriklerine döner |
| **Otomatik güncelleme**   | Sekmedeki sürüm satırında, **Başka bir sürüm yükle…** öğesinden sonra | Varsayılan olarak açıktır; yayıncı yeni bir sürüm çıkardığında hub onu otomatik olarak kurar                                                                                                  |

Ajanın `codebuddy` programını PATH'in en önüne nasıl koyduğu için [Claude Code](/tr/deploy/claude_code#ayarlar) sayfasının "Ayarlar" bölümüne bakın.

## Kaldırma

**CodeBuddy Code** sekmesinde **Kaldır** düğmesine tıklayın. İletişim kutusu, her hesabın `~/.codebuddy` içindeki ayarlarının ve oturumlarının kaldığını belirtir. Hesabın `~/.local/share/neutrino/agent/codebuddy_code/` içindeki CodeBuddy Code kopyası da kalır. Onaylamak için **Kaldır** düğmesine tıklayın.

![CodeBuddy Code sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_40_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_codebuddy_code_41_uninstall_dialog.webp "Onaylayın")

Kaldırma her örneği ve modülün Node.js'ini siler, `codebuddy` programını da her etkin hesabın PATH'inden çıkarır. Hesap formundaki **CodeBuddy Code** satırını değiştirmez. Hub'ın ağ geçidine artık ihtiyacınız yoksa bu satırı kapatın; `~/.codebuddy` içindeki iki dosya önceki hâline döner.
