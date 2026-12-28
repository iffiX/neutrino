---
title: "Tek tıkla ZCode dağıtımı"
description: "Neutrino Hub, Z.ai'nin masaüstü kodlama ajanı ZCode'u Windows, macOS ya da Linux'a tek tıkla kurar. Modelleri hub'ın AI ağ geçidinden gelir."
---

# ZCode

ZCode, Z.ai'nin masaüstü kodlama ajanıdır. Penceresinde AI ile konuşursunuz, o da kod okur, kod yazar ve komut çalıştırır. Neutrino Hub tüm makine için tek bir kopya kurar. Bu makinedeki her hesap onu uygulama menüsünden açabilir.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

ZCode sıradan bir programdır: Yalnızca siz açtığınızda çalışır ve başlatma ya da durdurma yoktur. Kaynağı **Dış kaynak** olarak görünür. Kurulum dosyaları Z.ai'nin indirme sunucularından gelir. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. ZCode, Z.ai'nin tescilli yazılımıdır ve kullanımı Z.ai'nin koşullarına tabidir.

## Desteklenen sistemler

| Sistem              | Mimari            | İlk Neutrino Hub sürümü |
| ------------------- | ----------------- | ----------------------- |
| Linux               | amd64, arm64      | 0.7.8                   |
| Windows             | amd64, arm64      | 0.7.8                   |
| macOS 13 veya üzeri | Apple çipi, Intel | 0.7.8                   |

ZCode yalnızca masaüstü olan bir makineye kurulur. Masaüstü olmayan bir Linux sunucusunda kartı gri görünür.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Kenar çubuğunun alt yarısında, kurulumu yapacağınız makineye tıklayın.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **ZCode** kartını seçin. Kart vurgulandıktan sonra **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_zcode_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekleme iletişim kutusu, ZCode kartı kırmızıyla işaretli](/guide/en/deploy_zcode_02_catalog.webp "ZCode'u seçin")
   ![ZCode kartı vurgulanmış, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_zcode_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **ZCode** satırını seçin; sağda modülün sekmesi açılır. **Yükle** düğmesine tıklayın. Sekme her adımı listeler.

   ![Modül listesi, ZCode satırı kırmızıyla işaretli](/guide/en/deploy_zcode_04_tab.webp "ZCode satırını seçin")
   ![ZCode sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_zcode_05_install.webp "Yükle düğmesine tıklayın")
   ![Sekme kuruluyor durumunda, altında her adım listeli](/guide/en/deploy_zcode_06_installing.webp "Yükleniyor")

1. Ajan kurulum dosyasını Z.ai'den indirir: Linux'ta bir AppImage, macOS'ta bir disk görüntüsü, Windows'ta bir yükleyici. Ajan içinden yalnızca programı çıkarır ve modülün program klasörüne kopyalar. Yükleyicinin kendisi çalıştırılmaz. Sekme **hazır** durumunu gösterdiğinde kurulum tamamlanır. ZCode sıradan bir program olduğu için sekmede **Başlat** ve **Durdur** düğmeleri yoktur.

   ![Sekme hazır durumunda](/guide/en/deploy_zcode_07_installed.webp)

## Kullanım

ZCode ajanın çalıştığı bu makineye kuruludur. Bilgisayarın başındayken doğrudan açın. Bilgisayarın başında değilken [Uzak masaüstü](/tr/deploy/remote_desktop) ile açabilirsiniz. Linux'ta sistemin uygulama menüsünü açın ve **ZCode** öğesini bulun. Windows'ta Başlat menüsünü açın ve **ZCode** öğesini bulun. macOS'ta "Uygulamalar" klasörünü açın ve **ZCode** uygulamasını açın.

![Linux uygulama menüsü, ZCode kırmızıyla işaretli](/guide/en/deploy_zcode_45_desktop_menu.webp "Uygulama menüsünde ZCode'u bulun")
![ZCode penceresi](/guide/en/deploy_zcode_46_desktop_window.webp "ZCode")

ZCode'un hub'ın modellerini kullanması için paneldeki **Kullanılabilir hesaplar** listesinde bu hesabın formunu açın. **AI araçları hub'ın ağ geçidini kullanır** altında **ZCode** satırını açın ve **Kaydet** düğmesine tıklayın. Bu hesabın açtığı ZCode bundan sonra [AI ağ geçidi](/tr/hub/ai_gateway) içindeki modelleri kullanır ve ZCode'a ayrıca anahtar girmeniz gerekmez.

![Hesap formu, AI araçları hub'ın ağ geçidini kullanır altındaki ZCode satırı kırmızıyla işaretli](/guide/en/deploy_zcode_47_gateway.webp "ZCode satırını açın")

Her hesabın ayarları ve oturumları kendi `~/.zcode` klasöründe saklanır.

## Paylaşım

ZCode'un web sayfası yoktur, bu yüzden [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturulamaz. Bir kodlama ajanını tarayıcıda kullanıp paylaşmak istiyorsanız [OpenIDEA](/tr/deploy/openidea), [CloudCLI](/tr/deploy/cloudcli) veya [Codeg](/tr/deploy/codeg) kurabilirsiniz.

## Riskler ve sınırlar

ZCode bu hesapla komut çalıştırır, dosya okur ve yazar. Bu, terminalde kendiniz çalışmanızla aynıdır.

ZCode'un kendi güncelleyicisi vardır ve Neutrino Hub onu kapatmaz. Panelde listelenen bir sürüme geçmek için **Başka bir sürüm yükle…** seçeneğini kullanın.

## Ayarlar

ZCode sekmesinde yapılandırılacak hesap veya seçenek yoktur. Şu iki ayar başka yerlerde bulunur:

| Ayar                                        | Yeri                                             | İşlevi                                                                                                      |
| ------------------------------------------- | ------------------------------------------------ | ----------------------------------------------------------------------------------------------------------- |
| **Güncelle**, **Başka bir sürüm yükle…**    | Sekmedeki durumun altında                        | Sürümü değiştirir. Adımlar için [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) bölümüne bakın |
| **AI araçları hub'ın ağ geçidini kullanır** | **Kullanılabilir hesaplar** içindeki hesap formu | **ZCode** satırı açıldığında bu hesabın ZCode'u [AI ağ geçidi](/tr/hub/ai_gateway) üzerinden çalışır        |

## Kaldırma

**ZCode** sekmesinde **Kaldır** düğmesine tıklayın ve açılan iletişim kutusunda onaylayın. İletişim kutusu, her hesabın `~/.zcode` içindeki ayarlarının ve oturumlarının yerinde kaldığını belirtir.

![ZCode kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_zcode_14_uninstall_dialog.webp)

Kaldırma işlemi kısayolu ve modülün program klasörünü siler.

Bir hata görürseniz [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
