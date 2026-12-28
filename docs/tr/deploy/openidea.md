---
title: "Tek tıkla OpenIDEA dağıtımı"
description: "Neutrino Hub, açık kaynaklı OpenIDEA'yı tek tıkla Windows, macOS ya da Linux'a tarayıcı ve masaüstü için kurar. İçinde Claude Code çalışır."
---

# OpenIDEA

OpenIDEA, IntelliJ IDEA örnek alınarak yapılmış açık kaynaklı bir kod düzenleyicisidir. l0ng-ai onu Apache-2.0 lisansıyla yayımlar. Neutrino Hub onun iki bileşenini kurar. **Web hizmeti** bir bilgisayarın, telefonun ya da tabletin tarayıcısında çalışır. **OpenIDEA masaüstü** ise makinenin kendisindeki programdır ve makinenin uygulama menüsünden açılır.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

Web hizmeti her hesap için bir örnek çalıştırır. Tüm hesaplar tek bir masaüstü programını ortak kullanır. OpenIDEA, kodlama ajanlarını kendi içinde çalıştırır, örneğin bu hesabın Claude Code'unu ve Codex'ini.

Neutrino Hub, OpenIDEA 0.1.54 ve sonraki sürümleri destekler. Bu sürüm, web hizmeti olan ilk sürümdür.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64, arm64      | 0.7.8                   |
| Windows | amd64, arm64      | 0.7.8                   |
| macOS   | Apple çipi, Intel | 0.7.8                   |

Windows'ta **Başka bir sürüm yükle…** listesi 0.1.63'ten başlar. OpenIDEA bundan önce Windows için web sunucusu yayımlamamıştır. Masaüstü programı yalnızca masaüstü olan bir makineye kurulur. Masaüstü olmayan bir Linux sunucusuna yalnızca web hizmeti kurulur.

## Birden çok hesap

OpenIDEA'nın web hizmeti makinenin varsayılan hesabı olarak çalışır, bu yüzden kurarken hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve hesabı **Etkin hesaplar** altında işaretleyin. Ardından **OpenIDEA'yı uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

Masaüstü programı hesaplara ayrılmaz. Makinede oturum açan her hesap onu açabilir.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Kenar çubuğunun alt yarısında OpenIDEA'yı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. İletişim kutusunda **OpenIDEA** kartını seçin. Kart vurgulandığında **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızı çerçeveli](/guide/en/deploy_openidea_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, OpenIDEA kartı kırmızı çerçeveli](/guide/en/deploy_openidea_02_catalog.webp "OpenIDEA kartını seçin")
   ![OpenIDEA kartı vurgulu, Kapat düğmesi kırmızı çerçeveli](/guide/en/deploy_openidea_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **OpenIDEA** satırını seçin. Modülün sekmesi sağda açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, OpenIDEA satırı kırmızı çerçeveli](/guide/en/deploy_openidea_04_tab.webp "OpenIDEA satırını seçin")
   ![OpenIDEA sekmesi kurulu değil, Yükle düğmesi kırmızı çerçeveli](/guide/en/deploy_openidea_05_install.webp "Yükle düğmesine tıklayın")

1. Sekme her adımı listeler. Hub önce web sunucusunu ve web sayfalarını OpenIDEA'nın yayın dosyalarından çıkarır. Bu iş her sürüm için bir kez yapılır ve 10 ile 20 saniye sürer. Ardından ajan bu dosyaları ve masaüstü programını indirir. Bu genellikle birkaç dakika sürer. Sekmede **kurulu** görününce **Başlat** düğmesine tıklayın.

   ![Sekme kurulumda, altında her adım listeli](/guide/en/deploy_openidea_06_installing.webp "Yükleniyor")
   ![Sekme kurulu, Başlat düğmesi kırmızı çerçeveli](/guide/en/deploy_openidea_07_installed.webp "Başlat düğmesine tıklayın")

1. Sekmede **çalışıyor** görünür ve kurulum tamamlanır. **Otomatik güncelleme** düğmesinden sonra **Web hizmeti** ve **OpenIDEA masaüstü** adlı iki onay kutusu gelir. Makinenin kurabildiği her bileşen işaretlidir. Masaüstü olmayan bir makinede **OpenIDEA masaüstü** gridir.

   ![Sekme çalışıyor](/guide/en/deploy_openidea_17_running.webp)
   ![Otomatik güncelleme düğmesinden sonraki iki bileşen onay kutusu, ikisi de işaretli](/guide/en/deploy_openidea_18_components.webp "İki bileşen")

İkisinden yalnızca birini tutmak için diğerinin işaretini kaldırın. Ajan onu kaldırır, tuttuğunuz bileşen çalışmaya devam eder. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds#bilesenler) bölümüne bakın.

OpenIDEA'yı tüm bilgisayar için daha önce kurduğunuz bir Windows bilgisayarında modül kendi masaüstü programını kurmaz ve sizinkini kullanır. Bu durumda sürüm, kurduğunuz sürüme kilitlenir. Modülü kaldırmak sizin kopyanızı kaldırmaz.

## Kullanım

### Web hizmeti

Başlamadan önce telefonunuzu ya da bilgisayarınızı hub'a ekleyin. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

İstemcide **Uygulamalar** sayfasını açın ve **OpenIDEA (lab)** satırını bulun; parantez içindeki ad hesabın adıdır. **Kullan** düğmesine tıklayın; düğmeler **Yapılandır**, **Aç** ve **Durdur** olarak değişir. **Aç** düğmesine tıklayın.

![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızı çerçeveli](/guide/en/deploy_openidea_40_client_use.webp "Kullan düğmesine tıklayın")
![Yerel adresiyle satır, Aç düğmesi kırmızı çerçeveli](/guide/en/deploy_openidea_41_client_open.webp "Aç düğmesine tıklayın")

Tarayıcı OpenIDEA'yı parola ekranı göstermeden açar. İlk açılışta karşılama sayfası görünür. **Open** düğmesine tıklayın ve bu hesabın proje klasörlerinden birini seçin.

Ardından **Trust Project** düğmesine tıklayın, proje açılır. Alttaki **Terminal**, bu hesabın terminalidir.

![Tarayıcıda OpenIDEA, karşılama sayfası görünüyor](/guide/en/deploy_openidea_16_visitor.webp "Karşılama sayfası")
![OpenIDEA'da açık bir proje](/guide/en/deploy_openidea_19_project.webp "Açık bir proje")

İşiniz bitince istemciye dönün ve **Durdur** düğmesine tıklayın. Bu, yerel adresi kapatır. Web hizmeti yeniden başlarsa tarayıcıdaki oturum sona erer. Bu durumda istemcide **Aç** düğmesine yeniden tıklayın.

Telefonda adımlar aynıdır: **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine dokunun.

### Kodlama ajanları

OpenIDEA, bu hesabın çalıştırabildiği kodlama ajanlarını komut adlarından bulur, örneğin Claude Code için `claude` ve Codex için `codex`. Aynı makineye [Claude Code](/tr/deploy/claude_code) ya da [Codex](/tr/deploy/codex) modülünü kurun ve bu hesap için etkinleştirin. OpenIDEA bir görev oluşturduğunuzda onu listeler.

Bu ajanlar, bu hesabın Claude Code ve Codex ayarlarını okur. **Kullanılabilir hesaplar** altındaki hesap formunda, **AI araçları hub'ın ağ geçidini kullanır** alanında bu iki aracın satırlarını açın. OpenIDEA'daki görevler de [AI ağ geçidini](/tr/hub/ai_gateway) kullanır. OpenIDEA kendi sağlayıcısını da **Settings** > **Agents** > **Providers** altında ayarlayabilir; bu durumda yeni görevler o sağlayıcıyı kullanır.

### Masaüstü programı

Masaüstü programı, ajanın çalıştığı makinenin kendisine kurulur. Onu o bilgisayarın başında açın. Bilgisayardan uzaktaysanız [Uzak masaüstü](/tr/deploy/remote_desktop) üzerinden açın.

Linux'ta makinenin uygulama menüsünü açın ve **OpenIDEA** öğesini bulun. Windows'ta Başlat menüsünü açın ya da masaüstündeki **OpenIDEA** kısayolunu kullanın. macOS'ta Uygulamalar klasörünü açın ve **OpenIDEA** uygulamasını açın.

![Linux uygulama menüsü, OpenIDEA kırmızı çerçeveli](/guide/en/deploy_openidea_45_desktop_menu.webp "Uygulama menüsünde OpenIDEA'yı bulun")
![OpenIDEA masaüstü programının penceresi](/guide/en/deploy_openidea_46_desktop_window.webp "OpenIDEA masaüstü")

Masaüstü programını açan her hesap kendi ayarlarını kendi `~/.openidea` klasöründe tutar. Masaüstü programı istemcinin **Uygulamalar** sayfasında görünmez.

## Paylaşım

OpenIDEA'nın web hizmeti için [Uygulama paylaşımı](/tr/share/web_share) ile bir bağlantı oluşturabilirsiniz. Ziyaretçi bağlantıyı tarayıcıda açar ve hiçbir şey kurmaz.

1. Panelin kenar çubuğunda **Hizmetler** öğesini seçin. **OpenIDEA (lab)** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, OpenIDEA (lab) satırının Paylaş düğmesi kırmızı çerçeveli](/guide/en/deploy_openidea_12_services_share.webp)

1. İletişim kutusunda paylaşımı tanımanıza yardım eden bir **Ad** girin; bu adı yalnızca siz görürsünüz. Altındaki sarı uyarı, ziyaretçinin bu uygulamayı bu hesapla kullandığını belirtir. **Geçerlilik** varsayılan olarak 7 gündür ve **Bağlantı oluştur** düğmesine tıklamadan önce başka bir seçenek seçebilirsiniz.

   Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı gönderin. Ardından **Bitti** düğmesine tıklayın; iletişim kutusu kapandıktan sonra panel bağlantıyı bir daha göstermez.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızı çerçeveli](/guide/en/deploy_openidea_13_share_dialog.webp "Bir ad girin")
   ![Doldurulmuş paylaşım iletişim kutusu, Bağlantı oluştur düğmesi kırmızı çerçeveli](/guide/en/deploy_openidea_14_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")
   ![Paylaşım iletişim kutusu bağlantıyı ve bir QR kodunu gösteriyor, bağlantı satırı kırmızı çerçeveli](/guide/en/deploy_openidea_15_share_link.webp "Kopyala düğmesine tıklayın")

Ziyaretçi bağlantıyı oturum açmadan açar, OpenIDEA'ya girer ve sizinle aynı hesabı kullanır.

## Riskler ve sınırlar

Ziyaretçi terminali açabilir ve kodlama ajanlarına komut çalıştırtabilir. Bu komutlar bu hesabın dosyalarını okur ve yazar. Bağlantıyı yalnızca güvendiğiniz kişilere gönderin.

OpenIDEA'da başlattığınız bir geliştirme sunucusu istemcide görünmez. Birini kullanmak için onu bildirin. Ayrıntılar için [Mevcut hizmetleri ekleme](/tr/deploy/services) sayfasına bakın.

## Ayarlar

Hesapları etkinleştirmek dışında şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                        | Yeri                                              | Amacı                                                                                                               |
| ------------------------------------------- | ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**                          | Sekmedeki **Yapılandır**                          | Seçilen her hesap web hizmetinin bir örneğini çalıştırır                                                            |
| Bileşen onay kutuları                       | **Otomatik güncelleme** düğmesinden sonra         | **Web hizmeti** ve **OpenIDEA masaüstü** işaretlenir ya da işareti kaldırılır, ajan o bileşeni kurar ya da kaldırır |
| **Güncelle**, **Başka bir sürüm yükle…**    | Sekmedeki durumun altı                            | Sürümü değiştirir. Adımlar için [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) bölümüne bakın         |
| **AI araçları hub'ın ağ geçidini kullanır** | **Kullanılabilir hesaplar** altındaki hesap formu | Claude Code ya da Codex satırı açıkken o ajan OpenIDEA içinde [AI ağ geçidini](/tr/hub/ai_gateway) kullanır         |
| Sağlayıcılar                                | OpenIDEA'daki **Settings**                        | **Agents** > **Providers** altında ayarlanan sağlayıcı, sonra oluşturduğunuz görevlerde kullanılır                  |

## Kaldırma

**OpenIDEA** sekmesinde **Kaldır** düğmesine tıklayın. İletişim kutusu, her hesabın `~/.openidea` içindeki ayarlarının ve proje verilerinin korunduğunu belirtir. Projelerin kendisi de korunur. Onaylamak için **Kaldır** düğmesine tıklayın.

![OpenIDEA sekmesi, Kaldır düğmesi kırmızı çerçeveli](/guide/en/deploy_openidea_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızı çerçeveli](/guide/en/deploy_openidea_51_uninstall_dialog.webp "Onaylayın")

Bir hata görünürse [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
