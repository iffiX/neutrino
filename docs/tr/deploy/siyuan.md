---
title: "Tek tıkla SiYuan dağıtımı"
description: "Neutrino Hub, SiYuan'ı tek tıkla Windows, macOS ya da Linux'a dağıtır. Notlarınız kendi bilgisayarınızda kalır, telefonda ve dizüstü bilgisayarda aynı açılır ve bağlantıyla paylaşılır."
---

# SiYuan

SiYuan, bir not alma ve bilgi tabanı yazılımıdır. Telefonunuzda ve dizüstü bilgisayarınızda aynı notları açarsınız. Notlar kendi bilgisayarınızda saklanır.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

SiYuan her hesap için bir örnek çalıştırır. Her hesabın notları diğerlerinden ayrı tutulur.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64, arm64      | 0.6.0                   |
| Windows | amd64             | 0.6.0                   |
| macOS   | Apple çipi, Intel | 0.6.0                   |

## Birden çok hesap

SiYuan, makinenin varsayılan hesabı olarak çalışır. Bu yüzden kurarken hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın, hesabı **Etkin hesaplar** altında işaretleyin ve **SiYuan'ı uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde uygulamayı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. İletişim kutusunda **SiYuan** kartını seçin. Kart vurgulandığında **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_siyuan_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, SiYuan kartı kırmızıyla işaretli](/guide/en/deploy_siyuan_02_catalog.webp "SiYuan kartını seçin")
   ![SiYuan kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_siyuan_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **SiYuan** satırını seçin. Modülün sekmesi sağda açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, SiYuan satırı kırmızıyla işaretli](/guide/en/deploy_siyuan_04_tab.webp "SiYuan satırını seçin")
   ![SiYuan sekmesi kurulu değil, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_siyuan_05_install.webp "Yükle düğmesine tıklayın")

1. Sekme her adımı listeler. Masaüstü sürümünün tamamı indirilir. Arşivden çıkarılmış hâli 700 ile 800 MB tutar, bu yüzden bu adım biraz sürer. Sekmede **kurulu** görününce **Başlat** düğmesine tıklayın.

   ![Sekme kurulumda, altında her adım listeli](/guide/en/deploy_siyuan_06_installing.webp "Yükleniyor")
   ![Sekme kurulu, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_siyuan_07_installed.webp "Başlat düğmesine tıklayın")

1. Sekmedeki adım listesine **Hesabı ayarla: lab** eklenir. Her adım yeşile döndükten birkaç saniye sonra sekmede **çalışıyor** görünür ve kurulum tamamlanır.

   ![Sekme çalışıyor, her adımda yeşil nokta](/guide/en/deploy_siyuan_17_running.webp)

## Kullanım

Başlamadan önce telefonunuzu ya da bilgisayarınızı hub'a ekleyin. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

İstemcide **Uygulamalar** sayfasını açın ve **SiYuan (lab)** satırını bulun; parantez içindeki ad hesabın adıdır. **Kullan** düğmesine tıklayın; satırda **Yapılandır**, **Aç** ve **Durdur** düğmeleri görünür. **Aç** düğmesine tıklayın.

![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_siyuan_40_client_use.webp "Kullan düğmesine tıklayın")
![Yerel adresiyle satır, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_siyuan_41_client_open.webp "Aç düğmesine tıklayın")

SiYuan tarayıcıda erişim parolası olmadan açılır. İlk açılışta içinde bir not defteri ve **A Fresh Start** adlı bir belge bulunur. Belgenin gövdesine hemen yazabilirsiniz.

![Tarayıcıda SiYuan](/guide/en/deploy_siyuan_16_visitor.webp)

Arayüz dilini değiştirmek için SiYuan'ın kendi ayarlarını kullanın. İşiniz bitince istemciye dönün ve **Durdur** düğmesine tıklayın. Telefonda adımlar aynıdır: **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine dokunun.

## Paylaşım

SiYuan için [Uygulama paylaşımı](/tr/share/web_share) ile bir bağlantı oluşturabilirsiniz. Ziyaretçi bağlantıyı tarayıcıda açar.

1. Panelin sol kenar çubuğunda **Hizmetler** öğesini seçin. **SiYuan (lab)** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, SiYuan (lab) satırının Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_siyuan_12_services_share.webp)

1. İletişim kutusunda bağlantıyı tanımanıza yardım eden bir **Ad** girin. Bu adı yalnızca siz görürsünüz. Altındaki sarı uyarı, ziyaretçinin bu uygulamayı bu hesapla kullandığını belirtir. **Geçerlilik** varsayılan olarak 7 gündür, başka bir seçenek de seçebilirsiniz. **Bağlantı oluştur** düğmesine tıklayın.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_siyuan_13_share_dialog.webp "Bir ad girin")
   ![Doldurulmuş paylaşım iletişim kutusu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_siyuan_14_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")

1. Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı ziyaretçiye gönderin. Ardından iletişim kutusunu kapatmak için **Bitti** düğmesine tıklayın. İletişim kutusu kapandıktan sonra panel bağlantıyı bir daha göstermez.

   ![Paylaşım iletişim kutusu bağlantıyı ve bir QR kodunu gösteriyor, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_siyuan_15_share_link.webp "Kopyala düğmesine tıklayın")

Ziyaretçi bağlantıyı oturum açmadan açar ve sizinle aynı hesabı kullanır. Ziyaretçi bu hesabın her notunu görüntüleyebilir, düzenleyebilir ve silebilir.

Notların yalnızca bir kısmını paylaşmak için bu makineye başka bir hesap ekleyin. Bu hesapta yalnızca paylaşılacak notları tutun. Ardından o hesabın satırını paylaşın.

## Riskler ve sınırlar

Buradaki SiYuan ile bilgisayarınızdaki masaüstü sürümü ayrı notlar tutar. Mevcut notlarınızı elle içe aktarın.

Bu hesabı düzenleyin ve **AI araçları hub'ın ağ geçidini kullanır** altındaki **Diğer uygulamalar** sekmesinde **SiYuan** satırını açın. SiYuan'ın AI ayarlarına bir sağlayıcı eklenir. Bu sağlayıcı [AI ağ geçidinin](/tr/hub/ai_gateway) modellerini kullanır ve ziyaretçi de onu kullanabilir. Satırı kapatmak bu sağlayıcıyı kaldırır, sizin eklediğiniz sağlayıcılar kalır. Ağ geçidinin hesapları ya da sağlayıcıları değiştiğinde SiYuan her hesap için bir kez yeniden başlar.

## Ayarlar

Etkin hesaplar dışında şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                     | Yeri                     | İşlevi                                                                                                                                                |
| ---------------------------------------- | ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**                       | Sekmedeki **Yapılandır** | Seçilen her hesabın kendi notları olur                                                                                                                |
| **Güncelle**, **Başka bir sürüm yükle…** | Sekmedeki durumun altı   | Sürümü değiştirir. Adımlar [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) sayfasındadır. SiYuan yeni paketleri otomatik olarak indirmez |

## Kaldırma

**SiYuan** sekmesinde **Kaldır** düğmesine tıklayın. İletişim kutusu, her hesabın notlarının kaldığı klasörü gösterir. Onaylamak için **Kaldır** düğmesine tıklayın.

![SiYuan sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_siyuan_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_siyuan_51_uninstall_dialog.webp "Onaylayın")

Yalnızca bir hesabın işaretini kaldırdığınızda o hesabın notları da korunur.

SiYuan başlamıyorsa [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
