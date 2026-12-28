---
title: "Tek tıkla pi dağıtımı"
description: "Neutrino Hub, pi'yi tek tıkla Windows, macOS ya da Linux'a kurar. Makinedeki her hesap tek bir kopyayı kullanır ve modeller hub'ın AI ağ geçidinden gelir."
---

# pi

pi, Earendil'in yayımladığı sade, açık kaynaklı bir komut satırı AI kodlama aracıdır. Neutrino Hub, etkin hesapların tümü için makineye tek bir pi kopyası kurar. Açmak için bir terminalde `pi` komutunu çalıştırırsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

pi sıradan bir programdır: Yalnızca siz çalıştırdığınızda çalışır ve başlatma ya da durdurma yoktur. Kaynağı **Dış kaynak** olarak görünür. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. Hub arşivi pi'nin GitHub'daki yayın sayfasından indirir. Arşivdeki program kendi çalışma ortamını içerir, bu yüzden Node.js olmadan çalışır. pi, MIT lisansıyla yayımlanır.

## Desteklenen sistemler

| Sistem                     | Mimari            | İlk Neutrino Hub sürümü |
| -------------------------- | ----------------- | ----------------------- |
| Linux                      | amd64, arm64      | 0.7.0                   |
| Windows 10 1809 veya üzeri | amd64, arm64      | 0.7.0                   |
| macOS 13 veya üzeri        | Apple çipi, Intel | 0.7.0                   |

## Birden çok hesap

pi, makinenin varsayılan hesabı için kurulur, bu yüzden kurarken hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve hesabı **Etkin hesaplar** altında işaretleyin. Ardından **pi'yi uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

İşaretlenen tüm hesaplar tek pi kopyasını ortak kullanır, bu yüzden yeni bir hesap ek disk kullanmaz.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde pi'yi kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. İletişim kutusunda **AI ajanları** altındaki **pi** kartını seçin. Kart vurgulandığında **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_pi_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, pi kartı kırmızıyla işaretli](/guide/en/deploy_pi_02_catalog.webp "pi kartını seçin")
   ![pi kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_pi_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **pi** satırını seçin. Modülün sekmesi sağda açılır. **Yükle** düğmesine tıklayın. Sekme her adımı listeler.

   ![Modül listesi, pi satırı kırmızıyla işaretli](/guide/en/deploy_pi_04_tab.webp "pi satırını seçin")
   ![pi sekmesi kurulu değil, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_pi_05_install.webp "Yükle düğmesine tıklayın")
   ![Sekme kurulumda, altında her adım listeli](/guide/en/deploy_pi_06_installing.webp "Yükleniyor")

1. Kurulum bitince sekmede **hazır** görünür ve kurulum tamamlanır. Linux amd64'te arşiv yaklaşık 56 MiB'tır ve açıldıktan sonra yaklaşık 126 MB disk kullanır. Ajan, `pi` komutunu varsayılan hesabın PATH'inde en öne koymuştur. Sekmede yalnızca **Yükle**, **Kaldır** ve **Yapılandır** bulunur, **Başlat** ve **Durdur** yoktur.

   ![Sekme hazır, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_pi_07_installed.webp)

İndirme başarısız olursa sekme nedeni gösterir. pi arşivinin tek kaynağı GitHub'dır ve yansısı yoktur. Bu yüzden hub'ın GitHub'a ulaşması gerekir. Nedeni giderdikten sonra yeniden denemek için **Yükle** düğmesine yeniden tıklayın. Diğer durumlar için [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

## Kullanım

Başlamadan önce bu makinede bu hesap için bir terminal gerekir. Terminali makinenin kendisinde ya da istemciden açabilirsiniz. Ayrıntılar için [Terminal](/tr/deploy/terminal) sayfasına bakın.

1. Yeni bir terminal açın. Kurulumdan önce açılan bir terminal eski PATH'i korur ve `pi` komutunu bulamaz.
1. `pi` komutunu çalıştırın. pi arayüzünü terminalde açar ve geçerli modeli sağ altta gösterir. Bu hesabın **pi** satırı açıksa pi, hub'ın ağ geçidindeki bir modelle başlar, örneğin `deepseek-flash`. Satırın nasıl açıldığını sonraki adımlar anlatır. Satır kapalıyken pi'nin kendisinde bir sağlayıcı ve onun API anahtarını ekleyin. Ücretleri seçtiğiniz sağlayıcı belirler.

   ![Terminalde çalışan pi, ilk çalıştırma ekranı görünüyor](/guide/zh/deploy_pi_12_terminal.webp)

Neutrino üzerinden açılan SSH bağlantıları da aynı şekilde çalışır, örneğin `nclient ssh` ve VS Code'daki Remote-SSH. Yeni bir SSH oturumu seçilen programları PATH'in en önüne koyar. Önceden açık olan bir SSH oturumu eski PATH'i korur.

pi'nin hub'ın AI ağ geçidini kullanması için bu hesabın pi satırını açın:

1. Makine sayfasında, **Kullanılabilir hesaplar** altında bu hesabın satırındaki **Düzenle** düğmesine tıklayın.

   ![Makine sayfası, hesap satırındaki Düzenle düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_19_account_edit.webp)

1. **AI araçları hub'ın ağ geçidini kullanır** altında, **Kodlama ajanı** sekmesinde **pi** satırının anahtarını açın. Anahtar açıkken satırda bir **Model** kutusu görünür. Bu kutuda ağ geçidinin sunduğu başka bir modeli seçebilirsiniz.

   ![Hesap formunun Coding agent sekmesi, pi satırının anahtarı kırmızıyla işaretli](/guide/en/deploy_pi_13_gateway_row.webp)

1. **Kaydet** düğmesine tıklayın. pi sekmesinde bu hesabın satırında **Hub'ın AI ağ geçidini kullanıyor** görününce ayar geçerli olur.

   ![pi sekmesi, hesap satırında Hub'ın AI ağ geçidini kullanıyor görünüyor](/guide/en/deploy_pi_14_gateway_on.webp)

Anahtar açıkken ajan cc-switch'i çalıştırır ve hub'ın sağlayıcısı `neutrino` öğesini pi'nin model dosyası `~/.pi/agent/models.json` içine ekler. Dosyadaki mevcut sağlayıcılar korunur ve pi hub'ın modeliyle başlar. Anahtarı kapattığınızda dosya önceki hâline döner ve sekmede **Kendi ayarlarını kullanıyor** görünür.

Anahtardaki değişiklik **pi'yi uygula** düğmesi olmadan geçerli olur. Ağ geçidi hiç model sunmuyorsa anahtar kapalı kalır.

## Paylaşım

Bu modül yalnızca komut satırı programını kurar. Panelde pi için bir web sayfası yoktur. Bu yüzden [Uygulama paylaşımı](/tr/share/web_share) onun için bağlantı oluşturamaz.

## Riskler ve sınırlar

Terminalde çalışan pi, bu hesabın yapabildiği her şeyi yapabilir. Bu hesabın her dosyasını okumak ve yazmak da buna dâhildir.

Sürümü hub yönetir. Ayrıntılar için [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) bölümüne bakın. Modülün pi kopyası başlarken yeni sürüm aramaz. pi yalnızca kendi kurduğu kopyaları değiştirir.

Sekmedeki **Otomatik güncelleme** varsayılan olarak açıktır. Hub, pi'nin GitHub'daki sürümlerini her gün okur ve modülü en yeni sürüme geçirir. **Başka bir sürüm yükle…** içinde bir sürüm seçmek **Otomatik güncelleme** ayarını kapatır.

Etkin bir hesap `pi` komutunu çalıştırdığında kabuğu önce modülün kopyasını bulur. Kendi kurduğunuz bir pi makinede kalır ve PATH'te daha geride yer alır. İki kopya da bu hesabın `~/.pi/agent` içindeki ayarlarını okur.

pi, hub'ın AI ağ geçidine bu makinedeki ajan üzerinden bağlanır. Ajan durmuşsa ya da hub ile bağlantısı kesikse pi ağ geçidinin modellerine ulaşamaz.

Windows, sistem PATH'ine kullanıcı PATH'inden önce bakar. Bu yüzden pi'nin başka bir kopyası sistem PATH'indeyse bu hesap o kopyayı çalıştırır. Bu hesabın modülün kopyasını kullanması için diğer kopyayı kaldırın ya da klasörünü sistem PATH'inden silin.

## Ayarlar

Şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                               | Yeri                                                         | İşlevi                                                                                                              |
| ---------------------------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**                 | pi sekmesindeki **Yapılandır**                               | Seçilen hesaplar modülün kurduğu pi'yi kullanır                                                                     |
| **Otomatik güncelleme**            | pi sekmesindeki sürüm satırı                                 | Açıkken hub, pi'yi en yeni sürüme geçirir                                                                           |
| **Kodlama ajanı** altındaki **pi** | Hesap formundaki **AI araçları hub'ın ağ geçidini kullanır** | Bu hesabın pi'sini [AI ağ geçidine](/tr/hub/ai_gateway) yönlendirir. Sonuç, pi sekmesindeki hesap satırında görünür |

Bir hesap etkinleştirildikten sonra ajan, kabuğun `pi` komutunu önce bulması için her sistemde şu değişiklikleri yapar:

| Sistem  | Ajanın yaptığı ayar                                                                                                                                                                           |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Linux   | `~/.local/share/neutrino/agent/env.sh` dosyasını yazar ve bu hesabın başlangıç dosyasının sonuna bu dosyayı yükleyen bir satır ekler. Dosya, modülün program klasörünü PATH'in en önüne koyar |
| macOS   | Linux ile aynıdır, dosya `~/Library/Application Support/Neutrino/agent/env.sh` konumundadır                                                                                                   |
| Windows | Modülün program klasörünü bu hesabın kullanıcı PATH'inin en önüne koyar                                                                                                                       |

Satırı alan başlangıç dosyası, bu hesabın oturum açma kabuğuna bağlıdır:

| Oturum açma kabuğu | Başlangıç dosyası                                                                                           |
| ------------------ | ----------------------------------------------------------------------------------------------------------- |
| bash               | `~/.bashrc` ve bir oturum açma dosyası: `~/.bash_profile`; o yoksa `~/.bash_login`; o da yoksa `~/.profile` |
| zsh                | `~/.zshrc`                                                                                                  |
| fish               | `~/.config/fish/config.fish`, satır `env.sh` dosyasının yanındaki `env.fish` dosyasını yükler               |
| Diğer kabuklar     | `~/.profile`                                                                                                |

Bu hesabın işaretini kaldırdığınızda ajan, pi'nin program klasörünü `env.sh` dosyasından, Windows'ta da kullanıcı PATH'inden çıkarır. [Claude Code](/tr/deploy/claude_code) ve diğer komut satırı programı modülleri de aynı `env.sh` dosyasını ve aynı satırı kullanır. Bu modüllerin hiçbirinde bu hesap seçili kalmayınca ajan satırı ve `env.sh` dosyasını siler; hesabın başlangıç dosyaları ilk hâllerine döner.

## Kaldırma

**pi** sekmesinde **Kaldır** düğmesine tıklayın ve iletişim kutusunda onaylayın. İletişim kutusu, her hesabın `~/.pi` içindeki ayarlarının korunduğunu belirtir. Bu modülün dışında kurulan pi kopyaları da korunur.

![pi'yi kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_pi_15_uninstall_dialog.webp)

Kaldırma işlemi modülün pi kopyasını siler. Ajan yalnızca adından Neutrino Hub'a ait olduğu açıkça anlaşılan klasörleri siler. `~/.local/share`, `~/.local` ve `~/.config/fish` gibi ortak klasörler korunur.
