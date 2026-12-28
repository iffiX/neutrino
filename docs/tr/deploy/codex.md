---
title: "Tek tıkla Codex dağıtımı"
description: "Neutrino Hub, Codex'i Windows, macOS ya da Linux'a tek tıkla kurar ve hub'ın AI ağ geçidine bağlar; telefonunuzdan da kod yazmaya devam edersiniz."
---

# Codex

Codex, OpenAI'ın komut satırı AI kodlama aracıdır. Neutrino Hub, Codex'i etkin hesaplar için kurar. Bu makinenin terminalinde `codex` komutunu çalıştırarak kullanırsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Codex sıradan bir programdır: Yalnızca siz çalıştırdığınızda çalışır ve başlatma ya da durdurma yoktur. Kaynağı **Dış kaynak** olarak görünür; hub onu yayıncıdan indirir. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. Codex, Apache-2.0 lisansıyla yayımlanır.

## Desteklenen sistemler

| Sistem                    | Mimari            | İlk Neutrino Hub sürümü |
| ------------------------- | ----------------- | ----------------------- |
| Linux                     | amd64, arm64      | 0.6.0                   |
| Windows 10 1809 veya üstü | amd64, arm64      | 0.6.0                   |
| macOS 13 veya üstü        | Apple çipi, Intel | 0.6.0                   |

## Birden çok hesap

Codex bu makinenin varsayılan hesabına kurulur, kurulumda hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve **Etkin hesaplar** listesinde hesabı işaretleyin. Ardından **Codex'i uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt kısmında, uygulamayı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **Codex** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_codex_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Codex kartı kırmızıyla işaretli](/guide/en/deploy_codex_02_catalog.webp "Codex kartını seçin")
   ![Codex kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_codex_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Codex** satırını seçin. Sağda Codex sekmesi açılır. **Yükle** düğmesine tıklayın. Sekme her adımı listeler.

   ![Modül listesi, Codex satırı kırmızıyla işaretli](/guide/en/deploy_codex_04_tab.webp "Codex satırına tıklayın")
   ![Codex sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_codex_05_install.webp "Yükle düğmesine tıklayın")
   ![Sekme yükleniyor durumunda, altında her adım listeli](/guide/en/deploy_codex_06_installing.webp "Yükleniyor")

1. Kurulum bitince sekme **hazır** durumunu gösterir ve kurulum tamamlanır. Ajan, modülün kurduğu kopyayı varsayılan hesabın PATH'inde en öne koymuştur. Codex sıradan bir program olduğundan sekmede yalnızca **Yükle**, **Kaldır** ve **Yapılandır** düğmeleri vardır; **Başlat** ve **Durdur** yoktur.

   ![Sekme hazır durumunda, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_codex_07_installed.webp)

## Kullanım

Başlamadan önce bu makinede bu hesabın terminalini açabilmeniz gerekir. Terminali doğrudan bu makinede ya da istemciden açabilirsiniz. Ayrıntılar için [Terminal](/tr/deploy/terminal) sayfasına bakın.

1. Yeni bir terminal açın. Kurulumdan önce açılmış bir terminal eski PATH'i kullanır ve modülün kurduğu kopyayı bulamaz.
1. `codex` komutunu çalıştırın. İlk çalıştırmada ekrandaki yönergeleri izleyerek oturum açın. Kendi ChatGPT hesabınızı ya da bir OpenAI API anahtarını kullanabilirsiniz. Ücreti OpenAI belirler.

   ![Terminalde codex çalışıyor, ilk çalıştırma ekranı görünüyor](/guide/zh/deploy_codex_12_terminal.webp)

Neutrino'nun SSH bağlantıları da aynı şekilde çalışır, örneğin `nclient ssh` ve VS Code'un Remote-SSH eklentisi. Yeni açılan bir SSH oturumu, işaretli programları PATH'in en önüne koyar. Bir hesabı işaretlemek ya da işaretini kaldırmak açık SSH oturumlarını kesmez. Bu oturumlar eski PATH'i kullanmaya devam eder.

Codex'in hub'ın AI ağ geçidini kullanmasını istiyorsanız makine sayfasında, **Kullanılabilir hesaplar** altında bu hesabı düzenleyin. **AI araçları hub'ın ağ geçidini kullanır** altında, **Kodlama ajanı** sekmesinde **Codex** satırını açın. İsterseniz başka bir **Model** ve **Akıl yürütme düzeyi** seçin. Ardından [AI ağ geçidi](/tr/hub/ai_gateway#hub-a-katılmıs-makineler) sayfasındaki gibi **Kaydet** düğmesine tıklayın.

Codex sekmesindeki hesap satırı **Hub'ın AI ağ geçidini kullanıyor** durumunu gösterir; satır kapalıyken **Kendi ayarlarını kullanıyor** görünür. Bu anahtar Codex sekmesinde değildir ve değişikliği **Codex'i uygula** düğmesi olmadan geçerli olur.

## Paylaşım

Codex'in web sayfası yoktur, bu yüzden [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturulamaz. Codex'i tarayıcıda kullanmak istiyorsanız [Codeg](/tr/deploy/codeg) kurun ve onu paylaşın.

## Riskler ve sınırlar

Terminalde çalışan Codex, bu hesabın yapabildiği her şeyi yapabilir. Bu hesabın bütün dosyalarını okuyup yazabilir.

Sürümü hub yönetir. Sekmedeki **Otomatik güncelleme** varsayılan olarak açıktır. Bu durumda hub modülü yayıncının en yeni sürümüne geçirir; ayrıntılar [Otomatik güncelleme](/tr/deploy/on_a_machine#otomatik-guncelleme) bölümündedir.

Windows'ta sistem PATH'inde başka bir Codex kopyası varsa bu hesap o kopyayı çalıştırır. Windows önce sistem PATH'ine, sonra kullanıcı PATH'ine bakar. Bu hesabın modülün kurduğu kopyayı kullanmasını istiyorsanız önce diğer kopyayı kaldırın ya da onun klasörünü sistem PATH'inden silin.

## Ayarlar

Bu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                                           | Yeri                                             | İşlevi                                                                                                              |
| -------------------------------------------------------------- | ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**                                             | Codex sekmesindeki **Yapılandır**                | İşaretli hesaplar modülün kurduğu Codex'i kullanır                                                                  |
| **AI araçları hub'ın ağ geçidini kullanır** içindeki **Codex** | **Kullanılabilir hesaplar** içindeki hesap formu | Bu hesabın Codex'ini [AI ağ geçidini](/tr/hub/ai_gateway) kullanır; sonucu Codex sekmesindeki hesap satırı gösterir |

Bir hesap etkinleştirildiğinde ajan, bu hesabın kabuğunun modülün kurduğu kopyayı önce bulması için her sistemde şu ayarları yapar:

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

Bu hesabın işaretini kaldırdığınızda ajan, Codex'in program klasörünü `env.sh` dosyasından, Windows'ta da kullanıcı PATH'inden çıkarır. [Claude Code](/tr/deploy/claude_code), [OpenCode](/tr/deploy/opencode) ve diğer komut satırı programları da aynı `env.sh` dosyasını ve aynı satırı kullanır. Bu modüllerin hiçbirinde bu hesap işaretli kalmadığında ajan bu satırı ve `env.sh` dosyasını siler. Hesabın başlangıç dosyaları eski hâline döner.

## Kaldırma

**Codex** sekmesinde **Kaldır** düğmesine tıklayın ve açılan iletişim kutusunda onaylayın. İletişim kutusunda şu yazar: Her hesabın `~/.codex` içindeki ayarları korunur. Bu modülün dışında kurulmuş Codex de korunur.

![Codex'i kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_codex_14_uninstall_dialog.webp)

Ajan yalnızca adı açıkça Neutrino Hub'a ait olan klasörleri siler. `~/.local/share`, `~/.local` ve `~/.config/fish` gibi ortak klasörler korunur.
