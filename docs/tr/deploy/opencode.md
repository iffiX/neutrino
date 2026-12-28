---
title: "Tek tıkla OpenCode dağıtımı"
description: "Neutrino Hub, OpenCode'u tek tıkla Windows, macOS ya da Linux'a kurar ve tek bir anahtarla AI ağ geçidine bağlar. Telefonunuzdan da kod yazabilirsiniz."
---

# OpenCode

OpenCode, Anomaly'nin yayımladığı açık kaynaklı bir komut satırı AI kodlama aracıdır. Neutrino Hub onu etkin hesaplar için kurar. Kullanmak için bu makinedeki bir terminalde `opencode` komutunu çalıştırırsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.1" />

OpenCode sıradan bir programdır: Yalnızca siz çalıştırdığınızda çalışır ve başlatma ya da durdurma yoktur. Kaynağı **Dış kaynak** olarak görünür, yani hub onu yayıncıdan indirir. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. OpenCode, MIT lisansıyla yayımlanır.

## Desteklenen sistemler

| Sistem                     | Mimari            | İlk Neutrino Hub sürümü |
| -------------------------- | ----------------- | ----------------------- |
| Linux                      | amd64, arm64      | 0.6.1                   |
| Windows 10 1809 veya üzeri | amd64, arm64      | 0.6.1                   |
| macOS 13 veya üzeri        | Apple çipi, Intel | 0.6.1                   |

## Birden çok hesap

OpenCode, makinenin varsayılan hesabı için kurulur. Bu yüzden kurarken hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve hesabı **Etkin hesaplar** altında işaretleyin. Ardından **OpenCode'u uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde OpenCode'u kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. İletişim kutusunda **OpenCode** kartını seçin. Kart vurgulandığında **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_opencode_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, OpenCode kartı kırmızıyla işaretli](/guide/en/deploy_opencode_02_catalog.webp "OpenCode kartını seçin")
   ![OpenCode kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_opencode_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **OpenCode** satırını seçin. Modülün sekmesi sağda açılır. **Yükle** düğmesine tıklayın. Sekme her adımı listeler.

   ![Modül listesi, OpenCode satırı kırmızıyla işaretli](/guide/en/deploy_opencode_04_tab.webp "OpenCode satırını seçin")
   ![OpenCode sekmesi kurulu değil, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_opencode_05_install.webp "Yükle düğmesine tıklayın")
   ![Sekme kurulumda, altında her adım listeli](/guide/en/deploy_opencode_06_installing.webp "Yükleniyor")

1. Kurulum bitince sekmede **hazır** görünür ve kurulum tamamlanır. Ajan, modülün kopyasını varsayılan hesabın PATH'inde en öne koymuştur. OpenCode sıradan bir program olduğu için sekmesinde yalnızca **Yükle**, **Kaldır** ve **Yapılandır** bulunur, **Başlat** ve **Durdur** yoktur.

   ![Sekme hazır, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_opencode_07_installed.webp)

## Kullanım

Başlamadan önce bu makinede bu hesap için bir terminal gerekir. Terminali makinenin kendisinde ya da istemciden açabilirsiniz. Ayrıntılar için [Terminal](/tr/deploy/terminal) sayfasına bakın.

1. Yeni bir terminal açın. Kurulumdan önce açılan bir terminal eski PATH'i korur ve modülün kopyasını bulamaz.
1. `opencode` komutunu çalıştırın. OpenCode arayüzünü terminalde açar. Ortada bir giriş kutusu, altında geçerli model görünür. İlk çalıştırmada model, OpenCode ile gelen ücretsiz bir modeldir ve adı değişir, örneğin Seaglass Alpha Free. Kendi sağlayıcınızı kullanmak için giriş kutusuna `/connect` yazın ve ekrandaki adımları izleyin. Ücretleri seçtiğiniz sağlayıcı belirler.

   ![Terminalde çalışan opencode, ilk çalıştırma ekranı görünüyor](/guide/en/deploy_opencode_12_terminal.webp)

Neutrino üzerinden açılan SSH bağlantıları da aynı şekilde çalışır, örneğin `nclient ssh` ve VS Code'daki Remote-SSH. Yeni bir SSH oturumu seçilen programları PATH'in en önüne koyar. Bir hesabı seçmek ya da seçimini kaldırmak açık SSH oturumlarını kesmez. Bu oturumlar eski PATH'i korur.

OpenCode'un hub'ın AI ağ geçidini kullanması için makine sayfasındaki **Kullanılabilir hesaplar** altında bu hesabı düzenleyin. **AI araçları hub'ın ağ geçidini kullanır** altında, **Kodlama ajanı** sekmesinde **OpenCode** satırını açın. İsterseniz **Model** kutusunda başka bir model seçin. Ardından **Kaydet** düğmesine tıklayın. Ayrıntılar için [AI ağ geçidi](/tr/hub/ai_gateway#hub-a-katılmıs-makineler) bölümüne bakın.

OpenCode sekmesindeki hesap satırında **Hub'ın AI ağ geçidini kullanıyor** görünür. Satır kapalıyken **Kendi ayarlarını kullanıyor** görünür. Anahtar OpenCode sekmesinin dışındadır ve değişikliği **OpenCode'u uygula** düğmesi olmadan geçerli olur.

Satır açıkken hesabın `~/.config/opencode/opencode.json` dosyasına `neutrino` sağlayıcısı eklenir. OpenCode bu sağlayıcıyı **Neutrino Hub** olarak listeler. Dosyadaki mevcut sağlayıcılar ve ayarlar korunur. Dosyada `model` yoksa ajan onu `neutrino/<model>` olarak ayarlar, böylece OpenCode hub'ın modeliyle başlar. Burada `<model>`, satırda seçilen modeldir. **Ağ geçidi varsayılanı** seçiliyse ağ geçidinin varsayılan modelidir.

Dosyada zaten bir `model` varsa olduğu gibi kalır ve OpenCode o modelle başlar. Bu durumda giriş kutusuna `/models` yazın ve **Neutrino Hub** altında bir model seçin. Satırı kapattığınızda dosya, satırı açmadan önceki hâline döner.

## Paylaşım

Bu modül yalnızca komut satırı programını kurar. Panelde OpenCode için bir web sayfası yoktur. Bu yüzden [Uygulama paylaşımı](/tr/share/web_share) onun için bağlantı oluşturamaz.

## Riskler ve sınırlar

Terminalde çalışan OpenCode, bu hesabın yapabildiği her şeyi yapabilir. Bu hesabın her dosyasını okumak ve yazmak da buna dâhildir.

Sürümü hub yönetir. Ayrıntılar için [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) bölümüne bakın. Sekmedeki **Otomatik güncelleme** varsayılan olarak açıktır. Bu yüzden hub, modülü yayıncının en yeni sürümüne geçirir. Ayrıntılar için [Otomatik güncelleme](/tr/deploy/on_a_machine#otomatik-guncelleme) bölümüne bakın.

Modülün OpenCode kopyası yeni sürüm aramaz ve yükseltme bildirimi göstermez. `opencode upgrade` ve `/update` modülün kopyasını değiştirmez, çünkü bu kopya root'a aittir.

OpenCode sekmesinde **Yalnızca yükseltme** bulunur ve sürüm listesinde yalnızca 2.x sürümleri yer alır. 1.x'ten 2'ye yükseltmeden sonra eski oturumların hepsi yerinde durur. Hesabın oturum verileri 1.x ile çalışmaz. Bu yüzden daha eski bir sürüm yeniden kurulamaz.

Windows, sistem PATH'ine kullanıcı PATH'inden önce bakar. Bu yüzden OpenCode'un başka bir kopyası sistem PATH'indeyse bu hesap o kopyayı çalıştırır. Bu hesabın modülün kopyasını kullanması için diğer kopyayı kaldırın ya da klasörünü sistem PATH'inden silin.

OpenCode, `opencode.json` dosyasında yorumları kabul eder. Ajan bu dosyayı cc-switch ile düzenler ve cc-switch yorum içeren bir dosyayı okuyamaz. Dosyada yorum varsa **OpenCode** satırını açma işlemi başarısız olur ve hesap satırı nedeni gösterir. Yorumları silin, ardından satırı kapatıp yeniden açın.

## Ayarlar

Şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                                               | Yeri                                              | İşlevi                                                                                                                         |
| ------------------------------------------------------------------ | ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| **Etkin hesaplar**                                                 | OpenCode sekmesindeki **Yapılandır**              | Seçilen hesaplar modülün kurduğu OpenCode'u kullanır                                                                           |
| **AI araçları hub'ın ağ geçidini kullanır** altındaki **OpenCode** | **Kullanılabilir hesaplar** altındaki hesap formu | Bu hesabın OpenCode'unu [AI ağ geçidine](/tr/hub/ai_gateway) yönlendirir. Sonuç, OpenCode sekmesindeki hesap satırında görünür |

Bir hesap etkinleştirildikten sonra ajan, kabuğun modülün kopyasını önce bulması için her sistemde şu değişiklikleri yapar:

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

Bu hesabın işaretini kaldırdığınızda ajan, OpenCode'un program klasörünü `env.sh` dosyasından, Windows'ta da kullanıcı PATH'inden çıkarır. Codex ve Claude Code modülleri ile diğer komut satırı programları da aynı `env.sh` dosyasını ve aynı satırı kullanır. Bu modüllerin hiçbirinde bu hesap seçili kalmayınca ajan satırı ve `env.sh` dosyasını siler; hesabın başlangıç dosyaları ilk hâllerine döner.

## Kaldırma

**OpenCode** sekmesinde **Kaldır** düğmesine tıklayın ve iletişim kutusunda onaylayın. İletişim kutusu, her hesabın `~/.config/opencode` içindeki ayarlarının korunduğunu belirtir. Bu modülün dışında kurulan OpenCode kopyaları da korunur.

![OpenCode'u kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_opencode_14_uninstall_dialog.webp)

OpenCode çalışırken hesabın ana klasörüne `~/.local/share/opencode`, `~/.local/state/opencode` ve `~/.cache/opencode` klasörlerini de yazar. İlki oturumlarını ve günlüklerini tutar. Üçü de kaldırmadan sonra korunur. Ajan yalnızca adından Neutrino Hub'a ait olduğu açıkça anlaşılan klasörleri siler. `~/.local/share`, `~/.local` ve `~/.config/fish` gibi ortak klasörler korunur.
