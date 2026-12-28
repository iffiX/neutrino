---
title: "Tek tıkla Grok Build Masaüstü dağıtımı"
description: "Neutrino Hub, xAI'ın eski adı Cursor olan Grok Build masaüstü düzenleyicisini Windows, macOS ve Linux'a tek tıkla, makinedeki her hesap için kurar."
---

# Grok Build Masaüstü

Eski adı Cursor olan Grok Build Masaüstü, xAI'ın masaüstü kod düzenleyicisidir. Neutrino Hub onu bütün makine için tek kopya olarak kurar. Bu makinedeki her hesap onu uygulama menüsünden açabilir.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

Grok Build Masaüstü sıradan bir programdır: Yalnızca siz açtığınızda çalışır ve başlatma ya da durdurma yoktur. Kaynağı **Dış kaynak** olarak görünür. xAI kurulum dosyalarının sağlama toplamını yayımlamadığı için sekmede **Sağlama toplamı yok** etiketi görünür. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds#saglama-toplamı-yok) bölümüne bakın. Grok Build Masaüstü, xAI'ın tescilli yazılımıdır ve xAI'ın koşullarına göre kullanılır. Komut satırındaki Grok Build ayrı bir modüldür. Ayrıntılar için [Grok Build](/tr/deploy/grok_build) sayfasına bakın.

## Desteklenen sistemler

| Sistem             | Mimari            | İlk Neutrino Hub sürümü |
| ------------------ | ----------------- | ----------------------- |
| Linux              | amd64, arm64      | 0.7.8                   |
| Windows            | amd64, arm64      | 0.7.8                   |
| macOS 12 veya üstü | Apple çipi, Intel | 0.7.8                   |

Grok Build Masaüstü yalnızca masaüstü olan makinelere kurulabilir. Masaüstü olmayan Linux sunucularında kartı gri görünür.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt kısmında, Grok Build Masaüstü'nü kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **Grok Build Masaüstü** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_grok_build_desktop_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Grok Build Masaüstü kartı kırmızıyla işaretli](/guide/en/deploy_grok_build_desktop_02_catalog.webp "Grok Build Masaüstü kartını seçin")
   ![Grok Build Masaüstü kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_grok_build_desktop_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Grok Build Masaüstü** satırını seçin. Sağda Grok Build Masaüstü sekmesi açılır. **Yükle** düğmesine tıklayın. Sekme her adımı listeler.

   ![Modül listesi, Grok Build Masaüstü satırı kırmızıyla işaretli](/guide/en/deploy_grok_build_desktop_04_tab.webp "Grok Build Masaüstü satırına tıklayın")
   ![Grok Build Masaüstü sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_grok_build_desktop_05_install.webp "Yükle düğmesine tıklayın")
   ![Sekme yükleniyor durumunda, altında her adım listeli](/guide/en/deploy_grok_build_desktop_06_installing.webp "Yükleniyor")

1. Ajan kurulum dosyasını xAI'dan indirir: Linux'ta bir AppImage, macOS'ta bir disk görüntüsü, Windows'ta bir kurulum programı. Windows'ta sistem kurulum programını pencere açmadan çalıştırır ve program `C:\Program Files\cursor\` klasörüne kurulur. Kurulum dosyası birkaç yüz MB'tır ve kurulum genellikle birkaç dakikada biter. Sekme **hazır** durumunu gösterince kurulum tamamlanmıştır. Grok Build Masaüstü sıradan bir program olduğundan sekmede **Başlat** ve **Durdur** düğmeleri yoktur.

   ![Sekme hazır durumunda](/guide/en/deploy_grok_build_desktop_07_installed.webp)

Windows'ta Grok Build'i daha önce bütün bilgisayar için kurduysanız modül kendi kopyasını kurmaz, sizin kurduğunuzu kullanır. Bu durumda sürüm sizin kurduğunuz sürüme kilitlenir, otomatik güncelleme de onu atlar. Modülü kaldırdığınızda sizin kurduğunuz kopya korunur. Yalnızca tek bir hesap için kurulmuş Grok Build bundan etkilenmez. Modül kendi kopyasını onun yanına kurar.

## Kullanım

Grok Build Masaüstü, ajanın bulunduğu bu makineye kurulur. Onu bu bilgisayarın başında açarsınız. Bilgisayarın başında değilken [Uzak masaüstü](/tr/deploy/remote_desktop) ile açabilirsiniz. Linux'ta sistemin uygulama menüsünü açın ve **Grok Build** öğesini bulun. Windows'ta Başlat menüsünü açın ve **Grok Build** öğesini bulun. macOS'ta Uygulamalar klasörünü açın ve **Grok Build** uygulamasını açın.

![Linux uygulama menüsü, Grok Build kırmızıyla işaretli](/guide/en/deploy_grok_build_desktop_45_desktop_menu.webp "Uygulama menüsünde Grok Build'i bulun")
![Grok Build Masaüstü penceresi](/guide/en/deploy_grok_build_desktop_46_desktop_window.webp "Grok Build Masaüstü")

İlk açılışta penceredeki yönergeleri izleyerek xAI hesabınızla oturum açın. Grok Build Masaüstü, Neutrino Hub'ın AI ağ geçidini kullanmaz. İçinde oturum açtığınız hesabı kullanır. Her hesabın ayarları ve uzantıları kendi `~/.cursor` klasöründe durur.

## Paylaşım

Grok Build Masaüstü'nün web sayfası yoktur, bu yüzden [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturulamaz. Tarayıcıda kod yazıp paylaşmak istiyorsanız [VSCodium](/tr/deploy/vs_codium) ya da [OpenIDEA](/tr/deploy/openidea) kurabilirsiniz.

## Riskler ve sınırlar

Grok Build Masaüstü'nün kendi güncelleme programı vardır ve Neutrino Hub onu kapatmaz. Panelde listelenen bir sürüme geçmek için **Başka bir sürüm yükle…** seçeneğini kullanın.

## Ayarlar

Grok Build Masaüstü'nde yapılandırılacak hesap ya da seçenek yoktur.

| Ayar                                     | Yeri                      | İşlevi                                                                                                      |
| ---------------------------------------- | ------------------------- | ----------------------------------------------------------------------------------------------------------- |
| **Güncelle**, **Başka bir sürüm yükle…** | Sekmedeki durumun altında | Sürümü değiştirir. Adımlar için [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) bölümüne bakın |

## Kaldırma

**Grok Build Masaüstü** sekmesinde **Kaldır** düğmesine tıklayın ve açılan iletişim kutusunda onaylayın. İletişim kutusu, her hesabın `~/.cursor` içindeki ayarlarının ve uzantılarının korunacağını belirtir. Projeler de korunur.

![Grok Build Masaüstü'nü kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_grok_build_desktop_14_uninstall_dialog.webp)

Kaldırma işlemi kısayolu ve modülün program klasörünü siler. Windows'ta ajan ayrıca Grok Build'in kendi kaldırma programını çalıştırır.

Bir hata görürseniz [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
