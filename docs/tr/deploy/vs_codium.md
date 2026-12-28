---
title: "Tek tıkla VSCodium dağıtımı"
description: "Neutrino Hub, açık kaynaklı VSCodium'u Windows, macOS veya Linux'a tek tıkla kurar. VSCodium tarayıcıda ve masaüstünde çalışır ve bir bağlantıyla paylaşılır."
---

# VSCodium

VSCodium, VSCodium projesinin MIT lisansıyla yayımladığı açık kaynaklı VS Code derlemesidir. Microsoft markası ve telemetri içermez. Neutrino Hub iki bileşenini kurar: **Web hizmeti** bilgisayarın, telefonun veya tabletin tarayıcısında kullanılır. **Masaüstü uygulaması** bu makineye kurulan programdır ve makinenin uygulama menüsünden açılır.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

Web hizmeti her hesap için bir örnek çalıştırır. Masaüstü uygulamasını tüm hesaplar ortak kullanır. Uzantıları Open VSX'ten gelir. Microsoft'un koşullarını kabul etmeniz gerekmez. VSCodium, 0.7.8 sürümünden itibaren code-server yerine geçer. Microsoft'un kendi derlemesini tercih ediyorsanız bunun yerine [VS Code](/tr/deploy/vscode) kurun.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64, arm64      | 0.7.8                   |
| Windows | amd64             | 0.7.8                   |
| macOS   | Apple çipi, Intel | 0.7.8                   |

Masaüstü uygulaması yalnızca masaüstü olan bir makineye kurulur. Masaüstü olmayan bir Linux sunucusuna yalnızca web hizmeti kurulur.

## Birden çok hesap

VSCodium'un web hizmeti bu makinenin varsayılan hesabıyla çalışır, bu yüzden kurulumda hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve **Etkin hesaplar** listesinde hesabı işaretleyin. Ardından **VSCodium'u uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

Masaüstü uygulamasının hesap ayarı yoktur. Bu makinede oturum açan her hesap onu açabilir.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Kenar çubuğunun alt yarısında, kurulumu yapacağınız makineye tıklayın.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **VSCodium** kartını seçin. Kart vurgulandıktan sonra **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_vs_codium_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekleme iletişim kutusu, VSCodium kartı kırmızıyla işaretli](/guide/en/deploy_vs_codium_02_catalog.webp "VSCodium'u seçin")
   ![VSCodium kartı vurgulanmış, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_vs_codium_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **VSCodium** satırını seçin; sağda modülün sekmesi açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, VSCodium satırı kırmızıyla işaretli](/guide/en/deploy_vs_codium_04_tab.webp "VSCodium satırını seçin")
   ![VSCodium sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_vs_codium_05_install.webp "Yükle düğmesine tıklayın")

1. Sekme her adımı listeler. Ajan iki arşiv indirir: biri web hizmeti, biri masaüstü uygulaması için. Windows'ta masaüstü uygulaması bir yükleme paketidir ve sistemin yükleyicisi onu pencere açmadan kurar. Bu genellikle birkaç dakika sürer. Sekme **kurulu** durumunu gösterdiğinde **Başlat** düğmesine tıklayın.

   ![Sekme kuruluyor durumunda, altında her adım listeli](/guide/en/deploy_vs_codium_06_installing.webp "Yükleniyor")
   ![Sekme kurulu durumunda, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_vs_codium_07_installed.webp "Başlat düğmesine tıklayın")

1. Sekme **çalışıyor** durumunu gösterir ve kurulum tamamlanır. **Otomatik güncelleme** satırından sonra **Web hizmeti** ve **Masaüstü uygulaması** onay kutuları bulunur. Makinenin kurabildiği her bileşen işaretlidir. Masaüstü olmayan bir makinede **Masaüstü uygulaması** gri görünür.

   ![Sekme çalışıyor durumunda](/guide/en/deploy_vs_codium_17_running.webp)
   ![Otomatik güncelleme satırından sonraki iki bileşen onay kutusu, ikisi de işaretli](/guide/en/deploy_vs_codium_18_components.webp "İki bileşen")

Yalnızca birini istiyorsanız diğerinin işaretini kaldırın. Ajan o bileşeni kaldırır ve kalan bileşen çalışmaya devam eder. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds#bilesenler) sayfasına bakın.

Windows'ta VSCodium'u daha önce tüm bilgisayar için kurduysanız modül masaüstü uygulamasını yeniden kurmaz ve sizin kurduğunuz kopyayı kullanır. Bu durumda sürüm, sizin kurduğunuz sürümde sabit kalır. Modülü kaldırdığınızda da bu kopya yerinde kalır.

## Kullanım

### Web hizmeti

Başlamadan önce telefonunuzu veya bilgisayarınızı hub'a ekleyin. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

İstemcide **Uygulamalar** sayfasını açın ve **VSCodium (lab)** satırını bulun; parantez içindeki ad hesabın adıdır. **Kullan** düğmesine tıklayın. Düğmeler **Yapılandır**, **Aç** ve **Durdur** olarak değişir. **Aç** düğmesine tıklayın.

![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_vs_codium_40_client_use.webp "Kullan düğmesine tıklayın")
![Satırda yerel adres görünüyor, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_vs_codium_41_client_open.webp "Aç düğmesine tıklayın")

Tarayıcı düzenleyiciyi açar. Parola girmeniz gerekmez. İlk açılışta karşılama sayfası görünür. Sol üstteki menüden **File** ve ardından **Open Folder…** seçeneğini seçin. Proje klasörünüzü seçin ve kod yazmaya başlayın. Sol üstteki menüde **Terminal** de bulunur ve bu hesabın terminalini açar.

![Tarayıcıda VSCodium, karşılama sayfası görünüyor](/guide/en/deploy_vs_codium_16_visitor.webp)

İşiniz bitince istemciye dönün ve **Durdur** düğmesine tıklayın. Yerel adres hemen kapanır. Oturumun süresi dolduğunda istemcide yeniden **Aç** düğmesine tıklayın.

Telefonda adımlar aynıdır: **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine dokunun.

### Masaüstü uygulaması

Masaüstü uygulaması ajanın çalıştığı bu makineye kuruludur. Bilgisayarın başındayken doğrudan açın. Bilgisayarın başında değilken [Uzak masaüstü](/tr/deploy/remote_desktop) ile açabilirsiniz. Linux'ta sistemin uygulama menüsünü açın ve **VSCodium** öğesini bulun. Windows'ta Başlat menüsünü açın ve **VSCodium** öğesini bulun. macOS'ta "Uygulamalar" klasörünü açın ve **VSCodium** uygulamasını açın.

![Linux uygulama menüsü, VSCodium kırmızıyla işaretli](/guide/en/deploy_vs_codium_45_desktop_menu.webp "Uygulama menüsünde VSCodium'u bulun")
![VSCodium masaüstü uygulamasının penceresi](/guide/en/deploy_vs_codium_46_desktop_window.webp "VSCodium masaüstü uygulaması")

Masaüstü uygulamasını açan her hesap kendi ayarlarını ve uzantılarını kullanır. Masaüstü uygulaması istemcinin **Uygulamalar** sayfasında görünmez.

## Paylaşım

VSCodium'un web hizmeti için [Uygulama paylaşımı](/tr/share/web_share) ile bir bağlantı oluşturabilirsiniz. Ziyaretçi bağlantıyı tarayıcıda açar ve hiçbir yazılım kurmaz.

1. Panelin kenar çubuğunda **Hizmetler** sayfasını açın. **VSCodium (lab)** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, VSCodium (lab) satırının Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_vs_codium_12_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına paylaşımı tanımanıza yardım eden bir ad girin; bu adı yalnızca siz görürsünüz. Alttaki sarı uyarı, ziyaretçinin bu uygulamayı bu hesapla kullandığını belirtir. **Geçerlilik** varsayılan olarak 7 gündür, başka bir seçenek de seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın. Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı gönderin. Ardından **Bitti** düğmesine tıklayın. İletişim kutusu kapandıktan sonra panel bu bağlantıyı bir daha göstermez.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_vs_codium_13_share_dialog.webp "Ad girin")
   ![Doldurulmuş paylaşım iletişim kutusu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_vs_codium_14_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")
   ![Paylaşım iletişim kutusunda bağlantı ve QR kodu, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_vs_codium_15_share_link.webp "Kopyala düğmesine tıklayın")

Ziyaretçi bağlantıyı açtığında oturum açmadan aynı düzenleyiciye girer ve sizinle aynı hesabı kullanır.

## Riskler ve sınırlar

Ziyaretçi düzenleyicinin terminalinden bu hesabın dosyalarını okuyup yazabilir ve komut çalıştırabilir. Bağlantıyı yalnızca güvendiğiniz kişilere gönderin.

VSCodium'da başlattığınız bir geliştirme sunucusu istemcide görünmez. Onu kullanmak için [Mevcut hizmetleri ekleme](/tr/deploy/services) sayfasındaki gibi tanımlayın.

Open VSX'te GitHub Copilot yoktur. Claude Code, Codex, Cline, Gemini Code Assist ve Tongyi Lingma gibi AI uzantılarının tümü Open VSX'te bulunur.

## Ayarlar

Hesapları etkinleştirmek dışında şu ayarları varsayılan değerlerinde bırakabilirsiniz:

| Ayar                                        | Yeri                                             | İşlevi                                                                                                                                  |
| ------------------------------------------- | ------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**                          | Sekmedeki **Yapılandır**                         | İşaretlenen her hesap, web hizmetinin bir örneğini çalıştırır                                                                           |
| Bileşen onay kutuları                       | **Otomatik güncelleme** satırından sonra         | **Web hizmeti** veya **Masaüstü uygulaması** işaretlenir ya da işareti kaldırılır, ajan o bileşeni kurar veya kaldırır                  |
| **Güncelle**, **Başka bir sürüm yükle…**    | Sekmedeki durumun altında                        | Sürümü değiştirir. Adımlar için [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) bölümüne bakın                             |
| **AI araçları hub'ın ağ geçidini kullanır** | **Kullanılabilir hesaplar** içindeki hesap formu | Bir aracın satırı açıldığında bu hesaptaki o araç [AI ağ geçidi](/tr/hub/ai_gateway) üzerinden çalışır, terminalde çalıştırıldığında da |
| Uzantılar                                   | Düzenleyicinin solundaki **Extensions**          | Arayın, ardından **Install** düğmesine tıklayın                                                                                         |

## Kaldırma

**VSCodium** sekmesinde **Kaldır** düğmesine tıklayın. İletişim kutusu, her hesabın VSCodium ayarlarının ve uzantılarının kendi ana klasöründe kaldığını belirtir. Onaylamak için **Kaldır** düğmesine tıklayın.

![VSCodium sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_vs_codium_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_vs_codium_51_uninstall_dialog.webp "Onaylayın")

Bir hata görürseniz [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
