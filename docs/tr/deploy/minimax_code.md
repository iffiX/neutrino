---
title: "Tek tıkla MiniMax Code dağıtımı"
description: "Neutrino Hub, MiniMax Code'u tek tıkla Windows, macOS ya da Linux'a her hesap için ayrı bir kopya olarak kurar. Tek bir anahtarla hub'ın AI ağ geçidine yönlendirir."
---

# MiniMax Code

MiniMax Code, MiniMax'in yayımladığı açık kaynaklı bir komut satırı AI kodlama aracıdır. Programı `mcode` komutu başlatır. Neutrino Hub, etkin her hesap için npm ile ayrı bir kopya kurar. Kullanmak için bu makinedeki bir terminalde `mcode` komutunu çalıştırırsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

MiniMax Code sıradan bir programdır: Yalnızca siz çalıştırdığınızda çalışır ve başlatma ya da durdurma yoktur. Kaynağı **Dış kaynak** olarak görünür. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın.
Ajan önce hub'ın sağladığı Node.js'i kurar. Ardından npm'i her hesabın kimliğiyle çalıştırır ve MiniMax Code'u o hesabın kendi klasörüne kurar. MiniMax Code, MIT lisansıyla yayımlanır.

## Desteklenen sistemler

| Sistem                     | Mimari            | İlk Neutrino Hub sürümü |
| -------------------------- | ----------------- | ----------------------- |
| Linux                      | amd64, arm64      | 0.7.0                   |
| Windows 10 1809 veya üzeri | amd64, arm64      | 0.7.0                   |
| macOS 13.5 veya üzeri      | Apple çipi, Intel | 0.7.0                   |

## Birden çok hesap

MiniMax Code, makinenin varsayılan hesabı için kurulur. Bu yüzden kurarken hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve hesabı **Etkin hesaplar** altında işaretleyin. Ardından **MiniMax Code'u uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

npm, işaretlenen her hesap için ayrı bir kopya kurar. Linux'ta her kopya yaklaşık 430 MB disk kullanır.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde MiniMax Code'u kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. İletişim kutusunda **AI ajanları** altındaki **MiniMax Code** kartını seçin. Kart vurgulandığında **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_minimax_code_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, MiniMax Code kartı kırmızıyla işaretli](/guide/en/deploy_minimax_code_02_catalog.webp "MiniMax Code kartını seçin")
   ![MiniMax Code kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_minimax_code_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **MiniMax Code** satırını seçin. Modülün sekmesi sağda açılır. **Yükle** düğmesine tıklayın. Sekme her adımı listeler. **npm çalıştır, hesap: lab** adımı, MiniMax Code'u varsayılan hesap lab için kurar.

   ![Modül listesi, MiniMax Code satırı kırmızıyla işaretli](/guide/en/deploy_minimax_code_04_tab.webp "MiniMax Code satırını seçin")
   ![MiniMax Code sekmesi kurulu değil, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_minimax_code_05_install.webp "Yükle düğmesine tıklayın")
   ![Sekme kurulumda, altında her adım listeli](/guide/en/deploy_minimax_code_06_installing.webp "Yükleniyor")

1. Kurulum bitince sekmede **hazır** görünür. Kurulumun tamamı Linux amd64'te yaklaşık 40 saniye sürer. Microsoft Defender açık ve aynı anda iki modül daha kurulurken Windows 11'de yaklaşık 5 dakika sürer. Ajan, `mcode` komutunu varsayılan hesabın PATH'inde en öne koymuştur. Sekmede yalnızca **Yükle**, **Kaldır** ve **Yapılandır** düğmeleri bulunur, **Başlat** ve **Durdur** düğmeleri yoktur.

   ![Sekme hazır, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_minimax_code_07_installed.webp)

npm adımı, MiniMax Code'un yanı sıra onun kullandığı better-sqlite3'ün önceden derlenmiş dosyasını da indirir. Bu dosyayı önce GitHub'dan, GitHub başarısız olursa npmmirror'dan indirir.
Adım başarısız olursa sekme nedeni gösterir. Örneğin bir adrese ulaşılamaz ya da makinenin belleği yetmez. Nedeni giderdikten sonra yeniden denemek için **Yükle** düğmesine yeniden tıklayın. Diğer durumlar için [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

## Kullanım

Başlamadan önce bu makinede bu hesap için bir terminal gerekir. Terminali makinenin kendisinde ya da istemciden açabilirsiniz. Ayrıntılar için [Terminal](/tr/deploy/terminal) sayfasına bakın.

1. Yeni bir terminal açın. Kurulumdan önce açılan bir terminal eski PATH'i korur ve `mcode` komutunu bulamaz.
1. `mcode` komutunu çalıştırın. MiniMax Code arayüzünü terminalde açar. **MiniMax Code** satırı açıkken **Ready** ekranıyla açılır ve hub'ın modelini kullanır. Modelin adı en alt satırda görünür. Satır kapalıyken ilk çalıştırmada ekrandaki adımları izleyerek kurulumu tamamlayın. Ücretleri seçtiğiniz sağlayıcı belirler.

   ![Terminalde çalışan mcode, Ready ve hub'ın modeli görünüyor](/guide/zh/deploy_minimax_code_12_terminal.webp)

Neutrino üzerinden açılan SSH bağlantıları da aynı şekilde çalışır, örneğin `nclient ssh` ve VS Code'daki Remote-SSH. Yeni bir SSH oturumu seçilen programları PATH'in en önüne koyar. Önceden açık olan bir SSH oturumu eski PATH'i korur.

MiniMax Code'un hub'ın AI ağ geçidini kullanması için bu hesabın MiniMax Code satırını açın:

1. Makine sayfasında, **Kullanılabilir hesaplar** altında bu hesabın satırındaki **Düzenle** düğmesine tıklayın.

   ![Makine sayfası, hesap satırındaki Düzenle düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_19_account_edit.webp)

1. **AI araçları hub'ın ağ geçidini kullanır** altında, **Kodlama ajanı** sekmesinde **MiniMax Code** satırının anahtarını açın. Anahtar açıkken satırda bir **Model** kutusu görünür. Bu kutuda ağ geçidinin sunduğu başka bir modeli seçebilirsiniz.

   ![Hesap formunun Coding agent sekmesi, MiniMax Code satırının anahtarı kırmızıyla işaretli](/guide/en/deploy_minimax_code_13_gateway_row.webp)

1. **Kaydet** düğmesine tıklayın. MiniMax Code sekmesinde bu hesabın satırında **Hub'ın AI ağ geçidini kullanıyor** görününce ayar geçerli olur.

   ![MiniMax Code sekmesi, hesap satırında Hub'ın AI ağ geçidini kullanıyor görünüyor](/guide/en/deploy_minimax_code_14_gateway_on.webp)

Anahtar açıkken ajan cc-switch'i çalıştırır ve hub'ın sağlayıcısı `neutrino` öğesini `~/.minimax/config.yaml` dosyasına ekler. Dosyadaki mevcut sağlayıcılar ve ayarlar korunur. Anahtarı kapattığınızda dosya önceki hâline döner ve sekmede **Kendi ayarlarını kullanıyor** görünür.

Anahtardaki değişiklik **MiniMax Code'u uygula** düğmesi olmadan geçerli olur. Ağ geçidi hiç model sunmuyorsa anahtar kapalı kalır.

## Paylaşım

Bu modül yalnızca komut satırı programını kurar. Panelde MiniMax Code için bir web sayfası yoktur. Bu yüzden [Uygulama paylaşımı](/tr/share/web_share) onun için bağlantı oluşturamaz.

## Riskler ve sınırlar

Terminalde çalışan MiniMax Code, bu hesabın yapabildiği her şeyi yapabilir. Bu hesabın her dosyasını okumak ve yazmak da buna dâhildir.

Sürümü hub yönetir. Ayrıntılar için [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) bölümüne bakın. Sekmedeki **Otomatik güncelleme** varsayılan olarak açıktır.

Hub, npm'deki sürümleri her gün okur ve modülü en yeni sürüme geçirir. **Başka bir sürüm yükle…** içinde bir sürüm seçmek **Otomatik güncelleme** ayarını kapatır.

MiniMax Code'un kendine ait otomatik güncellemesi yoktur. Yalnızca `mcode update` komutunu çalıştırdığınızda güncellenir. Bu komut bu hesabın kopyasını değiştirir. Modül bir sonraki uygulandığında ajan, hub'ın sürümünü yeniden kurar.

MiniMax Code, ayarlarını ve oturumlarını bu hesabın `~/.minimax` klasöründe tutar.

MiniMax Code, hub'ın AI ağ geçidine bu makinedeki ajan üzerinden bağlanır. Ajan durmuşsa ya da hub ile bağlantısı kesikse MiniMax Code ağ geçidinin modellerine ulaşamaz.

Windows, sistem PATH'ine kullanıcı PATH'inden önce bakar. Bu yüzden MiniMax Code'un başka bir kopyası sistem PATH'indeyse bu hesap o kopyayı çalıştırır. Bu hesabın modülün kopyasını kullanması için diğer kopyayı kaldırın ya da klasörünü sistem PATH'inden silin.

## Ayarlar

Şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                         | Yeri                                                         | İşlevi                                                                                                                                 |
| -------------------------------------------- | ------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**                           | MiniMax Code sekmesindeki **Yapılandır**                     | Seçilen her hesap kendi MiniMax Code kopyasını alır                                                                                    |
| **Otomatik güncelleme**                      | MiniMax Code sekmesindeki sürüm satırı                       | Açıkken hub, MiniMax Code'u en yeni sürüme geçirir                                                                                     |
| **Kodlama ajanı** altındaki **MiniMax Code** | Hesap formundaki **AI araçları hub'ın ağ geçidini kullanır** | Bu hesabın MiniMax Code'unu [AI ağ geçidine](/tr/hub/ai_gateway) yönlendirir. Sonuç, MiniMax Code sekmesindeki hesap satırında görünür |

Bir hesap etkinleştirildikten sonra ajan, kabuğun `mcode` komutunu önce bulması için her sistemde şu değişiklikleri yapar:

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

Bu hesabın işaretini kaldırdığınızda ajan, MiniMax Code'un program klasörünü `env.sh` dosyasından, Windows'ta da kullanıcı PATH'inden çıkarır. [Claude Code](/tr/deploy/claude_code) ve diğer komut satırı programı modülleri de aynı `env.sh` dosyasını ve aynı satırı kullanır. Bu modüllerin hiçbirinde bu hesap seçili kalmayınca ajan satırı ve `env.sh` dosyasını siler; hesabın başlangıç dosyaları ilk hâllerine döner.

## Kaldırma

**MiniMax Code** sekmesinde **Kaldır** düğmesine tıklayın ve iletişim kutusunda onaylayın. İletişim kutusu, her hesabın `~/.minimax` içindeki ayarlarının ve oturumlarının korunduğunu belirtir. Hesabın `~/.local/share/neutrino/agent/minimax_code/` içindeki MiniMax Code kopyası da korunur. Bu yol Linux'taki yoldur. Her sistemdeki yol sonraki tablodadır.

![MiniMax Code'u kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_minimax_code_15_uninstall_dialog.webp)

Her hesabın MiniMax Code klasörü şu yoldadır ve Linux'ta yaklaşık 430 MB tutar. Artık gerekmiyorsa klasörü kendiniz silin.

| Sistem  | Klasör                                                      |
| ------- | ----------------------------------------------------------- |
| Linux   | `~/.local/share/neutrino/agent/minimax_code`                |
| macOS   | `~/Library/Application Support/Neutrino/agent/minimax_code` |
| Windows | `%LOCALAPPDATA%\Neutrino\agent\minimax_code`                |

Ajan yalnızca adından Neutrino Hub'a ait olduğu açıkça anlaşılan klasörleri siler. `~/.local/share`, `~/.local` ve `~/.config/fish` gibi ortak klasörler korunur.
