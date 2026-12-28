---
title: "Tek tıkla Claude Code dağıtımı"
description: "Neutrino Hub, Claude Code'u Windows, macOS ya da Linux'a tek tıkla kurar ve hub'ın AI ağ geçidine bağlar; telefonunuzdan da kod yazmaya devam edersiniz."
---

# Claude Code

Claude Code, Anthropic'in komut satırı AI kodlama aracıdır. Neutrino Hub, Claude Code'u etkin hesaplar için kurar. Kullanmak için o makinedeki bir terminalde `claude` komutunu çalıştırın.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Claude Code sıradan bir programdır: Yalnızca siz çalıştırdığınızda çalışır ve başlatma ya da durdurma yoktur. Kaynağı **Dış kaynak** olarak görünür; hub onu yayıncıdan indirir. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. Claude Code açık kaynaklı değildir. Onu Anthropic'in yasal sözleşmelerine göre kullanırsınız.

## Desteklenen sistemler

| Sistem                    | Mimari            | İlk Neutrino Hub sürümü |
| ------------------------- | ----------------- | ----------------------- |
| Linux                     | amd64, arm64      | 0.6.0                   |
| Windows 10 1809 veya üstü | amd64, arm64      | 0.6.0                   |
| macOS 13 veya üstü        | Apple çipi, Intel | 0.6.0                   |

## Birden çok hesap

Claude Code makinenin varsayılan hesabı için kurulur. Bu yüzden kurulum sırasında hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve **Etkin hesaplar** altında hesabı işaretleyin. Ardından **Claude Code'u uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

1. Paneli bir tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde uygulamayı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **Claude Code** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_claude_code_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Claude Code kartı kırmızıyla işaretli](/guide/en/deploy_claude_code_02_catalog.webp "Claude Code kartını seçin")
   ![Claude Code kartı vurgulanmış, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_claude_code_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Claude Code** satırını seçin; sağda modülün sekmesi açılır. **Yükle** düğmesine tıklayın. Sekme her adımı listeler.

   ![Modül listesi, Claude Code satırı kırmızıyla işaretli](/guide/en/deploy_claude_code_04_tab.webp "Claude Code satırına tıklayın")
   ![Claude Code sekmesinde kurulu değil durumu görünüyor, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_claude_code_05_install.webp "Yükle düğmesine tıklayın")
   ![Sekmede yükleniyor durumu görünüyor, altında her adım listeleniyor](/guide/en/deploy_claude_code_06_installing.webp "Yükleniyor")

1. Kurulum bitince sekme **hazır** durumunu gösterir ve kurulum tamamlanır. Ajan, modülün kurduğu kopyayı varsayılan hesabın PATH'inde en öne koymuştur. Claude Code sıradan bir program olduğu için sekmesinde yalnızca **Yükle**, **Kaldır** ve **Yapılandır** düğmeleri vardır; **Başlat** ve **Durdur** yoktur.

   ![Sekmede hazır durumu görünüyor, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_claude_code_07_installed.webp)

## Kullanım

Başlamadan önce bu makinede bu hesap için bir terminal açabilmeniz gerekir. Terminali doğrudan makinede ya da istemciden açabilirsiniz. Ayrıntılar için [Terminal](/tr/deploy/terminal) sayfasına bakın.

1. Yeni bir terminal açın. Kurulumdan önce açılmış bir terminal eski PATH'ini korur ve modülün kurduğu kopyayı bulamaz.
1. `claude` komutunu çalıştırın. İlk çalıştırmada ekrandaki yönergeleri izleyerek kendi Claude hesabınızla oturum açın. Ücretleri Anthropic belirler.

   ![Terminalde claude çalışıyor, ilk çalıştırma ekranı görünüyor](/guide/zh/deploy_claude_code_12_terminal.webp)

Neutrino'nun SSH bağlantıları da aynı şekilde çalışır, örneğin `nclient ssh` ve VS Code'un Remote-SSH özelliği. Yeni bir SSH oturumu işaretli programları PATH'in en önüne koyar. Bir hesabı işaretlemek veya işaretini kaldırmak açık SSH oturumlarını kesmez. Bu oturumlar eski PATH'lerini korur.

Claude Code'un hub'ın AI ağ geçidini kullanmasını istiyorsanız makine sayfasında, **Kullanılabilir hesaplar** altında bu hesabı düzenleyin. **AI araçları hub'ın ağ geçidini kullanır** altında, **Kodlama ajanı** sekmesinde **Claude Code** satırını açın. İsterseniz **Varsayılan model**, **Opus yuvası**, **Sonnet yuvası** ve **Haiku yuvası** için başka modeller seçin. Ardından [AI ağ geçidi](/tr/hub/ai_gateway#hub-a-katılmıs-makineler) sayfasındaki gibi **Kaydet** düğmesine tıklayın.

Claude Code sekmesindeki hesap satırında **Hub'ın AI ağ geçidini kullanıyor** yazısı görünür; satır kapalıyken **Kendi ayarlarını kullanıyor** yazısı görünür. Bu anahtar Claude Code sekmesinde değildir ve değişikliği **Claude Code'u uygula** düğmesi olmadan geçerli olur.

## Paylaşım

Claude Code'un web sayfası yoktur. Bu yüzden [Uygulama paylaşımı](/tr/share/web_share) ile onun için bağlantı oluşturamazsınız. Claude Code'u tarayıcıda kullanmak için [CloudCLI](/tr/deploy/cloudcli) ya da [Codeg](/tr/deploy/codeg) kurun ve o uygulamayı paylaşın.

## Riskler ve sınırlar

Terminalde çalışan Claude Code bu hesabın yapabildiği her şeyi yapabilir. Buna bu hesabın tüm dosyalarını okumak ve yazmak da dâhildir.

Modülün kurduğu kopyada Claude Code'un kendi otomatik güncellemesi kapalıdır ve sürümü hub yönetir. Sekmedeki **Otomatik güncelleme** varsayılan olarak açıktır. Bu durumda hub modülü yayıncının en yeni sürümüne geçirir; ayrıntılar [Otomatik güncelleme](/tr/deploy/on_a_machine#otomatik-guncelleme) bölümündedir.

Windows, sistem PATH'ini kullanıcı PATH'inden önce arar. Bu yüzden Windows'ta başka bir Claude Code kopyası sistem PATH'indeyse bu hesap o kopyayı çalıştırır. Bu hesabın modülün kurduğu kopyayı kullanmasını istiyorsanız önce diğer kopyayı kaldırın ya da klasörünü sistem PATH'inden silin.

## Ayarlar

Şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                                                  | Yeri                                              | İşlevi                                                                                                                        |
| --------------------------------------------------------------------- | ------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**                                                    | Claude Code sekmesindeki **Yapılandır**           | İşaretli hesaplar modülün kurduğu Claude Code'u kullanır                                                                      |
| **AI araçları hub'ın ağ geçidini kullanır** altındaki **Claude Code** | **Kullanılabilir hesaplar** altındaki hesap formu | Bu hesabın Claude Code'u [AI ağ geçidini](/tr/hub/ai_gateway) kullanır; sonucu Claude Code sekmesindeki hesap satırı gösterir |

Bir hesap etkinleştirildikten sonra ajan, bu hesabın kabuğunun modülün kurduğu kopyayı önce bulması için her sistemde şu ayarları yapar:

| Sistem  | Ajanın yaptığı ayar                                                                                                                                                                      |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Linux   | `~/.local/share/neutrino/agent/env.sh` dosyasını yazar ve bu hesabın başlangıç dosyasının sonuna onu yükleyen bir satır ekler. Bu dosya modülün program klasörünü PATH'in en önüne koyar |
| macOS   | Linux ile aynıdır; dosya `~/Library/Application Support/Neutrino/agent/env.sh` konumundadır                                                                                              |
| Windows | Modülün program klasörünü bu hesabın kullanıcı PATH'inin en önüne koyar                                                                                                                  |

Satırın ekleneceği başlangıç dosyasını bu hesabın oturum açma kabuğu belirler:

| Oturum açma kabuğu | Başlangıç dosyası                                                                                           |
| ------------------ | ----------------------------------------------------------------------------------------------------------- |
| bash               | `~/.bashrc` ve bir oturum açma dosyası: `~/.bash_profile`; o yoksa `~/.bash_login`; o da yoksa `~/.profile` |
| zsh                | `~/.zshrc`                                                                                                  |
| fish               | `~/.config/fish/config.fish`; bu satır `env.sh` dosyasının yanındaki `env.fish` dosyasını yükler            |
| Diğer kabuklar     | `~/.profile`                                                                                                |

Bu hesabın işaretini kaldırdığınızda ajan Claude Code'un program klasörünü `env.sh` dosyasından, Windows'ta da kullanıcı PATH'inden çıkarır. [Codex](/tr/deploy/codex), [OpenCode](/tr/deploy/opencode) ve diğer komut satırı programları da aynı `env.sh` dosyasını ve aynı satırı kullanır. Bu modüllerin hiçbirinde bu hesap işaretli kalmadığında ajan bu satırı ve `env.sh` dosyasını siler; hesabın başlangıç dosyaları ilk hâllerine döner.

## Kaldırma

**Claude Code** sekmesinde **Kaldır** düğmesine tıklayın, ardından açılan iletişim kutusunda onaylayın. İletişim kutusu şunu belirtir: Her hesabın `~/.claude` içindeki ayarları kalır. Bu modülün dışında kurulmuş Claude Code da kalır.

![Claude Code'u kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_claude_code_14_uninstall_dialog.webp)

Ajan yalnızca adı açıkça Neutrino Hub'a ait olan klasörleri siler. `~/.local/share`, `~/.local` ve `~/.config/fish` gibi ortak klasörler kalır.
