---
title: "Tek tıkla Ayakaleaf dağıtımı"
description: "Neutrino Hub, Ayakaleaf'i Windows, macOS ya da Linux'a tek tıkla dağıtır. LaTeX düzenleyicinizi her telefonda ve dizüstü bilgisayarda açar, ortak yazarlarla bir bağlantıyla paylaşırsınız."
---

# Ayakaleaf

Ayakaleaf, LaTeX makaleleri yazmak için bir web düzenleyicisidir. Başkalarıyla birlikte yazabilirsiniz. Makaleler kendi bilgisayarınızda saklanır.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Ayakaleaf [Konteynerler](/tr/deploy/containers) içinde çalışır. Her makinede yalnızca bir örneği çalışır. Arayüzü İngilizcedir ve Overleaf'e benzer.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64, arm64      | 0.6.0                   |
| Windows | amd64             | 0.6.0                   |
| macOS   | Apple çipi, Intel | 0.6.0                   |

## Kurulum

1. Paneli bir tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde uygulamayı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **Ayakaleaf** kartını seçin. Kartta **Gerekenler: Konteynerler** yazar. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Ayakaleaf kartı kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_02_catalog.webp "Ayakaleaf kartını seçin")
   ![Ayakaleaf kartı vurgulanmış, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Ayakaleaf** satırını seçin; sağda modülün sekmesi açılır. **Yükle** düğmesine tıklayın. Konteynerler henüz kurulu değilse önce bir onay iletişim kutusu açılır ve **Evet** iki modülü birlikte kurar. Resimlerde Konteynerler zaten kurulu olduğu için onay iletişim kutusu açılmaz.

   ![Modül listesi, Ayakaleaf satırı kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_04_tab.webp "Ayakaleaf satırına tıklayın")
   ![Ayakaleaf sekmesinde kurulu değil durumu görünüyor, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_05_install.webp "Yükle düğmesine tıklayın")

1. Windows ve macOS'ta ilk kurulumda bunun ardından **Çalıştırma ayarları** iletişim kutusu açılır. **CPU sayısı**, **Bellek (GiB)** ve **Disk sınırı (GiB)** değerlerini denetleyin, ardından **Yükle** düğmesine tıklayın. Ayrıntılı adımlar için [Konteyner gerektiren uygulamalar](/tr/deploy/on_a_machine#konteyner-gerektiren-uygulamalar) bölümüne bakın. Linux'ta bu iletişim kutusu yoktur.

   ![Çalıştırma ayarları iletişim kutusu, Yükle düğmesi kırmızıyla işaretli](/guide/en/containers_run_settings.webp)

1. Windows'ta yeniden başlatma gerekirse sekme bir uyarı ve yanında **Şimdi yeniden başlat** düğmesini gösterir. **Şimdi yeniden başlat** düğmesine tıklayın. Bilgisayar yeniden başladıktan sonra kurulum otomatik olarak devam eder.

   ![Ayakaleaf sekmesi Windows'un yeniden başlatılması gerektiğini gösteriyor, Şimdi yeniden başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_10_reboot.webp)

1. Sekme her adımı listeler. Podman üç imaj çeker; bu birkaç dakika sürer. Vazgeçmek için **İptal** düğmesine tıklayabilirsiniz. Sekmede **kurulu** görününce **Başlat** düğmesine tıklayın.

   ![Sekmede yükleniyor durumu görünüyor, altında her adım listeleniyor](/guide/en/deploy_ayakaleaf_06_installing.webp "Yükleniyor")
   ![Sekmede kurulu durumu görünüyor, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_07_installed.webp "Başlat düğmesine tıklayın")

1. İlk başlatmada Ayakaleaf veritabanını hazırlar, bir yönetici oluşturur ve Çince TeX paketlerini kurar. Bu, birkaç dakikadan on dakikadan fazlasına kadar sürer ve sayfayı kapatsanız da başlatma devam eder. Vazgeçmek için **İptal** düğmesine tıklayabilirsiniz. Sekmede **çalışıyor** göründüğünde kurulum tamamlanmıştır.

   ![Sekme uygulamanın başlamasını bekleme adımını çalıştırıyor, İptal düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_08_first_start.webp "İlk başlatma")
   ![Sekmede çalışıyor durumu görünüyor](/guide/en/deploy_ayakaleaf_09_running.webp "Çalışıyor")

## Kullanım

Başlamadan önce telefonunuzu veya bilgisayarınızı hub'a katın. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

1. İstemcide **Uygulamalar** sayfasını açın ve **Ayakaleaf** satırını bulun. **Kullan** düğmesine tıklayın; satırda **Yapılandır**, **Aç** ve **Durdur** düğmeleri görünür. **Aç** düğmesine tıklayın.

   ![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_40_client_use.webp "Kullan düğmesine tıklayın")
   ![Satırda yerel bir adres var, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_41_client_open.webp "Aç düğmesine tıklayın")

1. Tarayıcı proje listesini açar ve parola girmeden yönetici olarak oturum açmış olursunuz. Boş bir proje oluşturmak için **Create a new project** düğmesine tıklayın, ardından **Blank project** seçeneğini seçin.

   ![Proje listesi, Create a new project kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_30_projects.webp "Create a new project düğmesine tıklayın")
   ![Menü açık, Blank project kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_31_new_menu.webp "Blank project seçeneğini seçin")

1. Proje adını girin ve **Create** düğmesine tıklayın; düzenleyici solda kaynak kodu, sağda PDF'i gösterir. Çince yazacaksanız sol alttaki dişli simgesine tıklayın. **Compiler** alanında **pdfLaTeX** yerine **XeLaTeX** seçeneğini seçin ve Esc tuşuyla iletişim kutusunu kapatın. Çince paketler ilk başlatmada kurulduğu için belgeye `\documentclass{ctexart}` ile başlayın.

   ![Yeni proje iletişim kutusu, Create düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_32_new_name.webp "Create düğmesine tıklayın")
   ![Ayarlar iletişim kutusu, Compiler alanı kırmızıyla işaretli, XeLaTeX seçili](/guide/en/deploy_ayakaleaf_33_compiler.webp "XeLaTeX seçeneğini seçin")

1. Yazmayı bitirince sağ tarafın üstündeki **Recompile** düğmesine tıklayın. Derlenen PDF sağda görünür.

   ![Düzenleyici, Recompile düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_34_editor.webp "Recompile düğmesine tıklayın")
   ![Solda kaynak kod, sağda derlenmiş Çince PDF](/guide/en/deploy_ayakaleaf_35_pdf.webp "Derlenmiş PDF")

İşiniz bitince istemciye dönün ve **Durdur** düğmesine tıklayın. Telefonda adımlar aynıdır: **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine dokunun.

## Paylaşım

Ayakaleaf için [Uygulama paylaşımı](/tr/share/web_share) ile bir bağlantı oluşturabilirsiniz. Her bağlantının kendine ait bir konuk hesabı vardır. Bu yüzden ziyaretçi kaydolmadan ve parola girmeden oturum açar.

1. Panelin sol kenar çubuğunda **Hizmetler** öğesine tıklayın. **Ayakaleaf** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, Ayakaleaf satırının Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_20_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına bağlantıyı tanımanıza yardımcı olacak bir ad girin; bu adı yalnızca siz görürsünüz. **Geçerlilik** varsayılan olarak 7 gündür ve başka bir seçenek seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_21_share_dialog.webp "Ad girin")
   ![Doldurulmuş paylaşım iletişim kutusu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_22_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")

1. Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı ziyaretçiye gönderin. İletişim kutusunu açık tutun. İletişim kutusu kapandıktan sonra panel bu bağlantıyı artık göstermez.

   ![Paylaşım iletişim kutusu bağlantıyı ve QR kodunu gösteriyor, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_23_share_link.webp "Kopyala düğmesine tıklayın")

İletişim kutusu bağlantının altında `guest-a1b2@share.neutrino` biçiminde bir konuk adresi de gösterir; resimdeki adres bir örnektir. Sonraki davet için bu adresi kopyalayın, ardından iletişim kutusunu kapatmak için **Bitti** düğmesine tıklayın. Paylaşımın **Durum** alanında **hazırlanıyor** yazıyorsa devam etmeden önce biraz bekleyin.

Ziyaretçi yalnızca bu konuk adresini davet ettiğiniz projeleri görür. Bu yüzden bir de davet göndermeniz gerekir.

Projeyi açın ve sağ üstteki **Share** düğmesine tıklayın. **Add email address** alanına konuk adresini yapıştırın ve **Invite** düğmesine tıklayın. Altta bu adresi ve **Editor** yetkisini gösteren yeni bir satır görünür. Yanındaki **Invite not yet accepted.** yazısı için bir şey yapmanız gerekmez; ziyaretçi bağlantıyı açınca davet otomatik olarak kabul edilir.

![Share Project iletişim kutusu, Invite düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_36_share_project.webp "Invite düğmesine tıklayın")
![İletişim kutusuna konuk adresinin bulunduğu bir satır eklendi](/guide/en/deploy_ayakaleaf_37_invited.webp "Yeni satır")

Böylece ziyaretçi bağlantıyı açınca doğrudan proje listesine girer.

![Ziyaretçinin tarayıcısında proje listesi açık](/guide/en/deploy_ayakaleaf_24_visitor.webp)

Paylaşım iptal edildiğinde ya da süresi dolduğunda bu konuk hesabı da silinir. Hesabın yaptığı değişiklikler projede kalır.

## Riskler ve sınırlar

Tüm derlemeler aynı konteynerde çalışır ve birbirinden yalıtılmamıştır. Bu yüzden bağlantıyı yalnızca güvendiğiniz kişilere gönderin.

Ayakaleaf boştayken yaklaşık 1,6 GB bellek ve yaklaşık 5,5 GB disk alanı kullanır. Windows ve macOS'ta sanal makinenin 3 GiB bellek ayırması gerekir. Bellek yetmezse sekme önerilen değeri gösterir. Bellek az olduğunda Ayakaleaf yine çalışır, yalnızca daha yavaştır.

Sürümü değiştirdiğinizde TeX paketleri yeniden kurulur. Bu birkaç dakika daha sürer.

Ayakaleaf dakikada en fazla 10 zip indirmesine izin verir. Bu sınır aşılınca sayfa bir hata gösterir. Sayfayı yenileyince düzelir.

Ayakaleaf'in Git eşitleme özelliği kullanılamaz.

## Ayarlar

Ayakaleaf sekmesinde **Yapılandır** düğmesi yoktur. Sürüm dışında şu ayarlar varsayılan değerlerinde kalabilir.

![Hesap formunda Diğer uygulamalar altındaki Ayakaleaf satırı](/guide/en/deploy_ayakaleaf_47_config.webp)

| Ayar                                            | Yeri                                                                                                     | İşlevi                                                                                                                                                                                                        |
| ----------------------------------------------- | -------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Ayakaleaf** satırı ve satırın **Model** alanı | Varsayılan hesabın formunda, **AI araçları hub'ın ağ geçidini kullanır** altındaki **Diğer uygulamalar** | Düzenleyicideki AI asistanının [AI ağ geçidini](/tr/hub/ai_gateway) kullanıp kullanmayacağı ve hangi modeli kullanacağı. Değişiklikten sonra Ayakaleaf yeniden başlar ve açık düzenleyiciler yeniden bağlanır |
| **Güncelle**, **Başka bir sürüm yükle…**        | Sekmedeki durumun altında                                                                                | Sürümü değiştirir; adımlar için [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) bölümüne bakın                                                                                                   |

**Ayakaleaf** satırı, **Yükle** düğmesine tıkladıktan sonra **Diğer uygulamalar** altında görünür. Satırı kapattığınızda Ayakaleaf AI ağ geçidini kullanmayı bırakır ve yeniden başlar. Satırda seçilen **Model** korunur ve satır yeniden açılınca kullanılır.

Ayakaleaf yalnızca yükseltilebilir. Eski bir sürüm, yeni bir sürümün taşıdığı verileri okuyamayabilir. **Başka bir sürüm yükle…** listesinde geçerli sürümden eski sürümler gridir ve seçilemez.

![Sürüm listesi, geçerli sürümden eski sürümler gri](/guide/en/deploy_ayakaleaf_44_version_dialog.webp)

## Kaldırma

**Ayakaleaf** sekmesinde **Kaldır** düğmesine tıklayın. İletişim kutusundaki kırmızı yazı, makalelerin ve projelerin silineceğini ve geri getirilemeyeceğini belirtir. Önce saklamak istediğiniz projeleri Ayakaleaf'ten indirin. Ardından kırmızı **Kaldır** düğmesine tıklayın.

![Ayakaleaf sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_ayakaleaf_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, kırmızı yazı verilerin silineceğini belirtiyor](/guide/en/deploy_ayakaleaf_51_uninstall_dialog.webp "Onaylayın")

Ayakaleaf kaldırılırken Konteynerler modülü kaldırılmaz.

Kurulum veya başlatma bir adımda takılırsa [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
