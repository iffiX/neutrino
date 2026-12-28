---
title: "Tek tıkla Grok Build dağıtımı"
description: "Neutrino Hub, xAI'ın Grok Build aracını Windows, macOS ya da Linux'a tek tıkla, her hesaba ayrı bir kopya olarak kurar. Grok Build, hub'ın AI ağ geçidindeki modelleri kullanır."
---

# Grok Build

Grok Build, xAI'ın yayımladığı komut satırı AI kodlama aracıdır. Neutrino Hub, her etkin hesap için npm ile ayrı bir Grok Build kopyası kurar. Bu makinenin terminalinde `grok` komutunu çalıştırarak kullanırsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Grok Build sıradan bir programdır: Yalnızca siz çalıştırdığınızda çalışır ve başlatma ya da durdurma yoktur. Kaynağı **Dış kaynak** olarak görünür. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. Ajan önce hub'ın sağladığı Node.js'i kurar. Ardından npm'i her hesabın kimliğiyle çalıştırır ve Grok Build'i o hesabın kendi klasörüne kurar. Grok Build, Apache-2.0 lisansıyla yayımlanır. xAI'ın masaüstü düzenleyicisi ayrı bir modüldür. Ayrıntılar için [Grok Build Masaüstü](/tr/deploy/grok_build_desktop) sayfasına bakın.

## Desteklenen sistemler

| Sistem                    | Mimari            | İlk Neutrino Hub sürümü |
| ------------------------- | ----------------- | ----------------------- |
| Linux                     | amd64, arm64      | 0.7.0                   |
| Windows 10 1809 veya üstü | amd64, arm64      | 0.7.0                   |
| macOS 13.5 veya üstü      | Apple çipi, Intel | 0.7.0                   |

## Birden çok hesap

Grok Build bu makinenin varsayılan hesabına kurulur, kurulumda hesap seçmeniz gerekmez. Başka bir hesap da kullanacaksa **Yapılandır** düğmesine tıklayın, **Etkin hesaplar** listesinde hesabı işaretleyin ve **Grok Build'i uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın. İşaretlenen her hesaba npm ile ayrı bir kopya kurulur. Linux'ta her kopya diskte yaklaşık 511 MB yer kaplar.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt kısmında, Grok Build'i kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **AI ajanları** kategorisindeki **Grok Build** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_grok_build_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Grok Build kartı kırmızıyla işaretli](/guide/en/deploy_grok_build_02_catalog.webp "Grok Build kartını seçin")
   ![Grok Build kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_grok_build_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Grok Build** satırını seçin. Sağda Grok Build sekmesi açılır. **Yükle** düğmesine tıklayın. Sekme her adımı listeler. **npm çalıştır, hesap: lab** adımı Grok Build'i varsayılan hesap lab için kurar.

   ![Modül listesi, Grok Build satırı kırmızıyla işaretli](/guide/en/deploy_grok_build_04_tab.webp "Grok Build satırına tıklayın")
   ![Grok Build sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_grok_build_05_install.webp "Yükle düğmesine tıklayın")
   ![Sekme yükleniyor durumunda, altında her adım listeli](/guide/en/deploy_grok_build_06_installing.webp "Yükleniyor")

1. Kurulum bitince sekme **hazır** durumunu gösterir. Linux amd64'te kurulumun tamamı yaklaşık 46 saniye sürer. Windows 11'de, Microsoft Defender açıkken ve aynı anda iki modül daha kurulurken yaklaşık 3 dakika sürer. Ajan, varsayılan hesabın PATH'inde `grok` komutunu en öne koymuştur. Sekmede yalnızca **Yükle**, **Kaldır** ve **Yapılandır** düğmeleri vardır. **Başlat** ve **Durdur** düğmeleri yoktur.

   ![Sekme hazır durumunda, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_grok_build_07_installed.webp)

npm adımı başarısız olursa sekme nedenini gösterir, örneğin bir adrese bağlanılamadığını ya da makinenin belleğinin yetmediğini. Sorun giderildikten sonra **Yükle** düğmesine yeniden tıklayın, kurulum yeniden denenir. Diğer durumlar için [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

## Kullanım

Başlamadan önce bu makinede bu hesabın terminalini açabilmeniz gerekir. Terminali doğrudan bu makinede ya da istemciden açabilirsiniz. Ayrıntılar için [Terminal](/tr/deploy/terminal) sayfasına bakın.

1. Yeni bir terminal açın. Kurulumdan önce açılmış bir terminal eski PATH'i kullanır ve `grok` komutunu bulamaz.
1. `grok` komutunu çalıştırın. Grok Build arayüzünü terminalde açar. Bu hesabın Grok Build anahtarını sonraki adımlarla açtıysanız giriş kutusunun altında **Neutrino Hub** görünür. Sağ alt köşede **Signed in with API key** yazar. Ardından isteğinizi yazabilirsiniz. Anahtar kapalıysa ekrandaki yönergeleri izleyerek ayarları tamamlayın. Ücreti seçtiğiniz sağlayıcı belirler.

   ![Terminalde grok çalışıyor, ilk çalıştırma ekranı görünüyor](/guide/zh/deploy_grok_build_12_terminal.webp)

Neutrino'nun SSH bağlantıları da aynı şekilde çalışır, örneğin `nclient ssh` ve VS Code'un Remote-SSH eklentisi. Yeni açılan bir SSH oturumu, işaretli programları PATH'in en önüne koyar. Önceden açılmış SSH oturumları eski PATH'i kullanmaya devam eder.

Grok Build'in hub'ın AI ağ geçidini kullanmasını istiyorsanız şu adımlarla bu hesabın Grok Build anahtarını açın:

1. Makine sayfasındaki **Kullanılabilir hesaplar** listesinde, bu hesabın satırındaki **Düzenle** düğmesine tıklayın.

   ![Makine sayfası, hesap satırındaki Düzenle düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_19_account_edit.webp)

1. **AI araçları hub'ın ağ geçidini kullanır** bölümünün **Kodlama ajanı** sekmesinde **Grok Build** satırının anahtarını açın. Anahtar açılınca satırda bir **Model** seçim kutusu görünür. Burada ağ geçidindeki başka bir modeli seçebilirsiniz.

   ![Hesap formunun Kodlama ajanı sekmesi, Grok Build satırının anahtarı kırmızıyla işaretli](/guide/en/deploy_grok_build_13_gateway_row.webp)

1. **Kaydet** düğmesine tıklayın. Grok Build sekmesinde bu hesabın satırı **Hub'ın AI ağ geçidini kullanıyor** durumunu gösterdiğinde ayar geçerli olmuştur.

   ![Grok Build sekmesi, hesap satırında Hub'ın AI ağ geçidini kullanıyor yazıyor](/guide/en/deploy_grok_build_14_gateway_on.webp)

Anahtar açıldığında ajan, cc-switch ile `~/.grok/config.toml` dosyasını değiştirir ve hub'ı bu hesabın Grok Build'inin geçerli sağlayıcısı yapar. Anahtarı kapattığınızda Grok Build önceki sağlayıcısına, dosya da önceki hâline döner. Sekmede **Kendi ayarlarını kullanıyor** yazar. Bu anahtarı değiştirdikten sonra **Grok Build'i uygula** düğmesine tıklamanız gerekmez. Ağ geçidinde henüz kullanılabilir model yokken bu anahtar açılamaz.

## Paylaşım

Bu modül yalnızca komut satırı programını kurar. Panelde Grok Build'in web sayfası yoktur, bu yüzden [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturulamaz.

## Riskler ve sınırlar

Terminalde çalışan Grok Build, bu hesabın yapabildiği her şeyi yapabilir. Bu hesabın bütün dosyalarını okuyup yazabilir.

Sürümü hub yönetir. Sürüm değiştirme adımları için [Sürüm değiştirme](/tr/deploy/on_a_machine#surum-degistirme) bölümüne bakın. Modülün kurduğu Grok Build'de programın kendi otomatik güncellemesi kapalıdır. Sekmedeki **Otomatik güncelleme** varsayılan olarak açıktır. Hub, npm'deki sürümleri günde bir kez okur ve yeni bir sürüm çıktığında en son sürüme otomatik olarak geçer. Sürüm listesinde yalnızca xAI'ın resmî olarak yayımladığı sürümler bulunur, alpha sürümleri listelenmez. **Başka bir sürüm yükle…** ile bir sürüm seçerseniz **Otomatik güncelleme** kapanır.

Grok Build'in ayarları ve oturumları bu hesabın `~/.grok` klasöründedir. Kendiniz ayrıca kurduğunuz `grok` da bu klasörü okur. İki program aynı ayarları ve oturumları kullanır.

Grok Build, hub'ın AI ağ geçidine bu makinedeki ajan üzerinden bağlanır. Ajan durduğunda ya da hub ile bağlantısı kesildiğinde Grok Build ağ geçidinin modellerini kullanamaz.

Windows'ta sistem PATH'inde başka bir Grok Build kopyası varsa bu hesap o kopyayı çalıştırır. Windows önce sistem PATH'ine, sonra kullanıcı PATH'ine bakar. Bu hesabın modülün kurduğu kopyayı kullanmasını istiyorsanız önce diğer kopyayı kaldırın ya da onun klasörünü sistem PATH'inden silin.

## Ayarlar

Bu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                      | Yeri                                                         | İşlevi                                                                                                                                     |
| ----------------------------------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------ |
| **Etkin hesaplar**                        | Grok Build sekmesindeki **Yapılandır**                       | İşaretli her hesaba ayrı bir Grok Build kopyası kurulur                                                                                    |
| **Otomatik güncelleme**                   | Grok Build sekmesindeki sürüm satırı                         | Açıkken hub en son sürüme otomatik olarak geçer                                                                                            |
| **Kodlama ajanı** içindeki **Grok Build** | Hesap formundaki **AI araçları hub'ın ağ geçidini kullanır** | Bu hesabın Grok Build'ini [AI ağ geçidini](/tr/hub/ai_gateway) kullanır hale getirir. Sonucu Grok Build sekmesindeki hesap satırı gösterir |

Bir hesap etkinleştirildiğinde ajan, bu hesabın kabuğunun `grok` komutunu önce bulması için her sistemde şu ayarları yapar:

| Sistem  | Ajanın yaptığı ayar                                                                                                                                                                      |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Linux   | `~/.local/share/neutrino/agent/env.sh` dosyasını yazar ve bu hesabın başlangıç dosyasının sonuna onu yükleyen bir satır ekler. Bu dosya modülün program klasörünü PATH'in en önüne koyar |
| macOS   | Linux ile aynıdır, dosya `~/Library/Application Support/Neutrino/agent/env.sh` konumundadır                                                                                              |
| Windows | Modülün program klasörünü bu hesabın kullanıcı PATH'inin en önüne koyar                                                                                                                  |

Satırın ekleneceği başlangıç dosyasını bu hesabın oturum açma kabuğu belirler:

| Oturum açma kabuğu | Başlangıç dosyası                                                                                           |
| ------------------ | ----------------------------------------------------------------------------------------------------------- |
| bash               | `~/.bashrc` ve bir oturum açma dosyası: `~/.bash_profile`; o yoksa `~/.bash_login`; o da yoksa `~/.profile` |
| zsh                | `~/.zshrc`                                                                                                  |
| fish               | `~/.config/fish/config.fish`; bu satır `env.sh` dosyasının yanındaki `env.fish` dosyasını yükler            |
| Diğer kabuklar     | `~/.profile`                                                                                                |

Bu hesabın işaretini kaldırdığınızda ajan, Grok Build'in program klasörünü `env.sh` dosyasından, Windows'ta da kullanıcı PATH'inden çıkarır. [Claude Code](/tr/deploy/claude_code) gibi diğer komut satırı programı modülleri de aynı `env.sh` dosyasını ve aynı satırı kullanır. Bu modüllerin hiçbirinde bu hesap işaretli kalmadığında ajan bu satırı ve `env.sh` dosyasını siler. Hesabın başlangıç dosyaları eski hâline döner.

## Kaldırma

**Grok Build** sekmesinde **Kaldır** düğmesine tıklayın ve açılan iletişim kutusunda onaylayın. İletişim kutusunda şu yazar: Her hesabın `~/.grok` içindeki ayarları ve oturumları korunur. Hesabın `~/.local/share/neutrino/agent/grok_build/` içindeki Grok Build kopyası da korunur. Bu, Linux'taki yoldur. Her sistemdeki yol sonraki tablodadır.

![Grok Build'i kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_grok_build_15_uninstall_dialog.webp)

Her hesabın Grok Build klasörü şu yoldadır. Linux'ta her biri diskte yaklaşık 511 MB yer kaplar. Bu klasöre ihtiyacınız kalmadıysa onu kendiniz silin.

| Sistem  | Klasör                                                    |
| ------- | --------------------------------------------------------- |
| Linux   | `~/.local/share/neutrino/agent/grok_build`                |
| macOS   | `~/Library/Application Support/Neutrino/agent/grok_build` |
| Windows | `%LOCALAPPDATA%\Neutrino\agent\grok_build`                |

Ajan yalnızca adı açıkça Neutrino Hub'a ait olan klasörleri siler. `~/.local/share`, `~/.local` ve `~/.config/fish` gibi ortak klasörler korunur.
