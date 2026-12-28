---
title: "Tek tıkla VS Code dağıtımı"
description: "Neutrino Hub, VS Code'u Windows, macOS veya Linux'a tek tıkla kurar. VS Code tarayıcıda ve masaüstünde çalışır; evdeki bilgisayarınızda her yerden kod yazarsınız."
---

# VS Code

VS Code, Microsoft'un kod düzenleyicisidir. Neutrino Hub iki bileşenini kurar: **Web hizmeti** Microsoft'un VS Code Server'ını çalıştırır ve bilgisayarın, telefonun veya tabletin tarayıcısında kullanılır. **Masaüstü uygulaması** bu makineye kurulan VS Code programıdır ve makinenin uygulama menüsünden açılır.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

Web hizmeti her hesap için bir örnek çalıştırır. Masaüstü uygulamasını tüm hesaplar ortak kullanır. Masaüstü uygulaması 0.7.8 sürümünden itibaren desteklenir ve yalnızca masaüstü olan bir makineye kurulur. Microsoft'un koşullarını kabul etmek istemiyorsanız bunun yerine açık kaynaklı [VSCodium](/tr/deploy/vs_codium) modülünü kullanın. İkisinden birini kurmanız yeterlidir.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü                      |
| ------- | ----------------- | -------------------------------------------- |
| Linux   | amd64, arm64      | Web hizmeti 0.5.0, masaüstü uygulaması 0.7.8 |
| Windows | amd64             | Web hizmeti 0.5.0, masaüstü uygulaması 0.7.8 |
| macOS   | Apple çipi, Intel | Web hizmeti 0.5.0, masaüstü uygulaması 0.7.8 |

## Birden çok hesap

VS Code bu makinenin varsayılan hesabıyla çalışır, bu yüzden kurulumda hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve **Etkin hesaplar** listesinde hesabı işaretleyin. Ardından **VS Code'u uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Kenar çubuğunun alt yarısında, kurulumu yapacağınız makineye tıklayın.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **VS Code** kartını seçin. Kart vurgulandıktan sonra **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_vscode_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekleme iletişim kutusu, VS Code kartı kırmızıyla işaretli](/guide/en/deploy_vscode_02_catalog.webp "VS Code'u seçin")
   ![VS Code kartı vurgulanmış, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_vscode_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **VS Code** satırını seçin. Sekmenin üstünde Microsoft'un lisans koşulları görünür. **Koşulları aç ve kabul et** düğmesine tıklayın. Tarayıcı koşullar sayfasını açar. Bu düğmeye tıklamak koşulları kabul etmek anlamına gelir. Her makinede bir kez tıklamanız yeterlidir.

   ![Modül listesi, VS Code satırı kırmızıyla işaretli](/guide/en/deploy_vscode_04_tab.webp "VS Code satırını seçin")
   ![VS Code sekmesi, Koşulları aç ve kabul et düğmesi kırmızıyla işaretli](/guide/en/deploy_vscode_21_terms.webp "Koşulları aç ve kabul et düğmesine tıklayın")

1. Yükleme düğmesi ancak düğme **Koşullar kabul edildi** olarak değiştikten sonra görünür. **Yükle** düğmesine tıklayın.

   ![VS Code sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_vscode_05_install.webp)

1. Sekme her adımı listeler. Bu sırada Microsoft'un komut satırı programı indirilir. Bu genellikle bir dakikadan kısa sürer. Sekme **kurulu** durumunu gösterdiğinde **Başlat** düğmesine tıklayın.

   ![Sekme kuruluyor durumunda, altında her adım listeli](/guide/en/deploy_vscode_06_installing.webp "Yükleniyor")
   ![Sekme kurulu durumunda, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_vscode_07_installed.webp "Başlat düğmesine tıklayın")

1. Sekme **çalışıyor** durumunu gösterir ve kurulum tamamlanır. **Otomatik güncelleme** satırından sonra **Web hizmeti** ve **Masaüstü uygulaması** onay kutuları bulunur. Makinenin kurabildiği her bileşen işaretlidir. Masaüstü olmayan bir makinede **Masaüstü uygulaması** gri görünür ve yalnızca web hizmeti kurulur.

   ![Sekme çalışıyor durumunda](/guide/en/deploy_vscode_17_running.webp)
   ![Otomatik güncelleme satırından sonraki iki bileşen onay kutusu, ikisi de işaretli](/guide/en/deploy_vscode_18_components.webp "İki bileşen")

Yalnızca birini istiyorsanız diğerinin işaretini kaldırın. Ajan o bileşeni kaldırır ve kalan bileşen çalışmaya devam eder. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds#bilesenler) sayfasına bakın.

## Kullanım

### Web hizmeti

Başlamadan önce telefonunuzu veya bilgisayarınızı hub'a ekleyin. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

İstemcide **Uygulamalar** sayfasını açın ve **VS Code (lab)** satırını bulun; parantez içindeki ad hesabın adıdır. **Kullan** düğmesine tıklayın. Satırda yerel bir adres görünür ve düğmeler **Yapılandır**, **Aç** ve **Durdur** olarak değişir. **Aç** düğmesine tıklayın.

![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_vscode_40_client_use.webp "Kullan düğmesine tıklayın")
![Satırda yerel adres görünüyor, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_vscode_41_client_open.webp "Aç düğmesine tıklayın")

Tarayıcı düzenleyiciyi açar. Parola girmeniz gerekmez. İlk açılışta bu makine VS Code'un sunucu tarafını indirir. Bu sırada sayfada yalnızca İngilizce bir satır görünür. İndirme bitince düzenleyici otomatik olarak açılır.

![Tarayıcıda VS Code](/guide/en/deploy_vscode_16_visitor.webp)

Düzenleyicide proje klasörünüzü açın ve kod yazmaya başlayın. Sol üstteki menüden bu hesabın terminalini de açabilirsiniz. İşiniz bitince istemciye dönün ve **Durdur** düğmesine tıklayın.

Telefonda adımlar aynıdır: **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine dokunun.

### Masaüstü uygulaması

Masaüstü uygulaması ajanın çalıştığı bu makineye kuruludur. Bilgisayarın başındayken doğrudan açın. Bilgisayarın başında değilken [Uzak masaüstü](/tr/deploy/remote_desktop) ile açabilirsiniz. Linux'ta sistemin uygulama menüsünü açın ve **VS Code** öğesini bulun. Windows'ta Başlat menüsünü açın ve **VS Code** öğesini bulun. macOS'ta "Uygulamalar" klasörünü açın ve **VS Code** uygulamasına çift tıklayın.

![Linux uygulama menüsü, VS Code kırmızıyla işaretli](/guide/en/deploy_vscode_45_desktop_menu.webp "Uygulama menüsünde VS Code'u bulun")
![VS Code masaüstü uygulamasının penceresi](/guide/en/deploy_vscode_46_desktop_window.webp "VS Code masaüstü uygulaması")

Masaüstü uygulamasını açan her hesap kendi ayarlarını ve uzantılarını kullanır. Masaüstü uygulaması istemcinin **Uygulamalar** sayfasında görünmez.

## Paylaşım

VS Code için [Uygulama paylaşımı](/tr/share/web_share) ile bir bağlantı oluşturabilirsiniz. Ziyaretçi bağlantıyı tarayıcıda açar.

İlk açılışta bu makine sunucu tarafını indirir. Ziyaretçi bağlantıyı bu sırada açarsa sayfa bir yükleme ekranı gösterir. İndirme bitince düzenleyici görünür. Ziyaretçiyi bekletmemek için bağlantıyı göndermeden önce VS Code'u istemciden bir kez açın. Düzenleyici yüklendikten sonra bağlantıyı gönderin.

1. Panelin kenar çubuğunda **Hizmetler** sayfasını açın. **VS Code (lab)** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, VS Code (lab) satırının Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_vscode_12_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına paylaşımı tanımanıza yardım eden bir ad girin; bu adı yalnızca siz görürsünüz. Alttaki sarı uyarı, ziyaretçinin bu uygulamayı bu hesapla kullandığını belirtir. **Geçerlilik** varsayılan olarak 7 gündür, başka bir seçenek de seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın. Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı gönderin. Ardından **Bitti** düğmesine tıklayın. İletişim kutusu kapandıktan sonra panel bu bağlantıyı bir daha göstermez.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_vscode_13_share_dialog.webp "Ad girin")
   ![Doldurulmuş paylaşım iletişim kutusu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_vscode_14_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")
   ![Paylaşım iletişim kutusunda bağlantı ve QR kodu, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_vscode_15_share_link.webp "Kopyala düğmesine tıklayın")

Ziyaretçi bağlantıyı oturum açmadan açar ve sizinle aynı hesabı kullanır.

## Riskler ve sınırlar

VS Code'daki terminal bu hesabın kabuğudur. Hesabın dosyalarını okuyup yazabilir ve komut çalıştırabilir. Ziyaretçi de aynısını yapabilir. Bağlantıyı yalnızca güvendiğiniz kişilere gönderin.

VS Code'da başlattığınız bir geliştirme sunucusu istemcide görünmez. Onu kullanmak için [Mevcut hizmetleri ekleme](/tr/deploy/services) sayfasındaki gibi tanımlayın.

## Ayarlar

Hesapları etkinleştirmek dışında şu ayarları varsayılan değerlerinde bırakabilirsiniz:

| Ayar                                        | Yeri                                             | İşlevi                                                                                                                                  |
| ------------------------------------------- | ------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**                          | Sekmedeki **Yapılandır**                         | İşaretlenen her hesap bir örnek çalıştırır                                                                                              |
| Bileşen onay kutuları                       | **Otomatik güncelleme** satırından sonra         | **Web hizmeti** veya **Masaüstü uygulaması** işaretlenir ya da işareti kaldırılır, ajan o bileşeni kurar veya kaldırır                  |
| **Güncelle**, **Başka bir sürüm yükle…**    | Sekmedeki durumun altında                        | Sürümü değiştirir. Adımlar için [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) bölümüne bakın                             |
| **AI araçları hub'ın ağ geçidini kullanır** | **Kullanılabilir hesaplar** içindeki hesap formu | Bir aracın satırı açıldığında bu hesaptaki o araç [AI ağ geçidi](/tr/hub/ai_gateway) üzerinden çalışır, terminalde çalıştırıldığında da |

## Kaldırma

**VS Code** sekmesinde **Kaldır** düğmesine tıklayın. İletişim kutusu, her hesabın ayarlarının ve uzantılarının kendi ana klasöründe kaldığını belirtir. Onaylamak için **Kaldır** düğmesine tıklayın.

![VS Code sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_vscode_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_vscode_51_uninstall_dialog.webp "Onaylayın")

Bir hata görürseniz [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
