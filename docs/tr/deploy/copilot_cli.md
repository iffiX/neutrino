---
title: "Tek tıkla Copilot CLI dağıtımı"
description: "Neutrino Hub, Copilot CLI'ı Windows, macOS ya da Linux'a tek tıkla kurar. Tek bir anahtar onu hub'ın AI ağ geçidine bağlar, siz de onu telefonunuzdan açarsınız."
---

# Copilot CLI

Copilot CLI, GitHub'ın komut satırı AI kodlama aracıdır. Neutrino Hub, Copilot CLI'ı etkin hesaplar için kurar. Bu makinenin terminalinde `copilot` komutunu çalıştırarak kullanırsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Copilot CLI sıradan bir programdır: Yalnızca siz çalıştırdığınızda çalışır ve başlatma ya da durdurma yoktur. Kaynağı **Dış kaynak** olarak görünür; hub onu yayıncıdan indirir. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. Copilot CLI açık kaynak değildir. Onu GitHub'ın koşullarıyla kullanırsınız. Koşullar, paketindeki `LICENSE.md` dosyasındadır.

## Desteklenen sistemler

| Sistem                    | Mimari            | İlk Neutrino Hub sürümü |
| ------------------------- | ----------------- | ----------------------- |
| Linux                     | amd64, arm64      | 0.7.0                   |
| Windows 10 1809 veya üstü | amd64, arm64      | 0.7.0                   |
| macOS 13 veya üstü        | Apple çipi, Intel | 0.7.0                   |

## Birden çok hesap

Copilot CLI bu makinenin varsayılan hesabına kurulur, kurulumda hesap seçmeniz gerekmez. Başka bir hesap da kullanacaksa **Yapılandır** düğmesine tıklayın, **Etkin hesaplar** listesinde hesabı işaretleyin ve **Copilot CLI'ı uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt kısmında, Copilot CLI'ı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **Copilot CLI** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_copilot_cli_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Copilot CLI kartı kırmızıyla işaretli](/guide/en/deploy_copilot_cli_02_catalog.webp "Copilot CLI kartını seçin")
   ![Copilot CLI kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_copilot_cli_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Copilot CLI** satırını seçin. Sağda Copilot CLI sekmesi açılır. **Yükle** düğmesine tıklayın. Sekme her adımı listeler.

   ![Modül listesi, Copilot CLI satırı kırmızıyla işaretli](/guide/en/deploy_copilot_cli_04_tab.webp "Copilot CLI satırına tıklayın")
   ![Copilot CLI sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_copilot_cli_05_install.webp "Yükle düğmesine tıklayın")
   ![Sekme yükleniyor durumunda, altında her adım listeli](/guide/en/deploy_copilot_cli_06_installing.webp "Yükleniyor")

1. Kurulum bitince sekme **hazır** durumunu gösterir. Kurulum tamamlanmıştır. Ajan, varsayılan hesabın PATH'inde modülün kurduğu kopyayı en öne koymuştur. Copilot CLI sıradan bir program olduğundan sekmede yalnızca **Yükle**, **Kaldır** ve **Yapılandır** düğmeleri vardır. **Başlat** ve **Durdur** düğmeleri yoktur.

   ![Sekme hazır durumunda, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_copilot_cli_07_installed.webp)

## Kullanım

### Hub'ın AI ağ geçidini kullanma

Copilot CLI'ın hub'ın AI ağ geçidini kullanmasını istiyorsanız ilk çalıştırmadan önce bu hesabın **Copilot CLI** anahtarını açın. AI ağ geçidinde henüz model yokken anahtar gri görünür. Önce **AI** sayfasında bir anahtar ya da abonelik ekleyin. Ayrıntılar için [AI ağ geçidi](/tr/hub/ai_gateway) sayfasına bakın.

1. Makinenin sayfasında, **Kullanılabilir hesaplar** alanındaki hesap satırında **Düzenle** düğmesine tıklayın.

   ![Kullanılabilir hesaplar alanı, hesap satırındaki Düzenle düğmesi kırmızıyla işaretli](/guide/en/deploy_copilot_cli_08_account_edit.webp)

1. **AI araçları hub'ın ağ geçidini kullanır** alanının **Kodlama ajanı** sekmesinde **Copilot CLI** satırının anahtarını açın.

   ![Kodlama ajanı sekmesi, Copilot CLI satırının anahtarı kırmızıyla işaretli](/guide/en/deploy_copilot_cli_09_tool_row.webp)

1. İsterseniz aynı satırdaki **Model** listesinden bir model seçin. **Ağ geçidi varsayılanı** seçili kalırsa Copilot CLI, AI ağ geçidinin varsayılan modelini kullanır.

   ![Copilot CLI satırının model listesi açık, bir model kırmızıyla işaretli](/guide/en/deploy_copilot_cli_10_tool_model.webp)

1. **Kaydet** düğmesine tıklayın.

   ![Hesap formunun alt kısmı, Kaydet düğmesi kırmızıyla işaretli](/guide/en/deploy_copilot_cli_11_save.webp)

1. **Copilot CLI** sekmesine dönün. Hesap satırında **Hub'ın AI ağ geçidini kullanıyor** yazıyorsa ayar geçerli olmuştur. Anahtar kapalıyken bu satırda **Kendi ayarlarını kullanıyor** yazar. Bu anahtar Copilot CLI sekmesinde değildir. Değiştirdikten sonra **Copilot CLI'ı uygula** düğmesine yeniden tıklamanız gerekmez.

   ![Copilot CLI sekmesi, hesap satırında Hub'ın AI ağ geçidini kullanıyor yazıyor](/guide/en/deploy_copilot_cli_12_switched.webp)

Anahtar açıldığında ajan, bu hesabın `~/.copilot` klasörünü değiştirir. `providers.json` dosyasına hub'ı `neutrino` adlı sağlayıcı olarak ekler. Dosyada önceden bulunan sağlayıcılar korunur. `settings.json` dosyası `model` ile bir model belirtmiyorsa ajan `neutrino/<model>` yazar. Buradaki `<model>`, bu satırda seçilen modeldir. Dosya zaten bir model belirtiyorsa ajan onu değiştirmez ve Copilot CLI o modelle başlar. Anahtarı kapattığınızda bu iki dosya, anahtar açılmadan önceki hâline döner.

### Terminalde çalıştırma

Başlamadan önce bu makinede bu hesabın terminalini açabilmeniz gerekir. Terminali doğrudan bu makinede ya da istemciden açabilirsiniz. Ayrıntılar için [Terminal](/tr/deploy/terminal) sayfasına bakın.

1. Yeni bir terminal açın. Kurulumdan önce açılmış bir terminal eski PATH'i kullanır ve modülün kurduğu kopyayı bulamaz.
1. `copilot` komutunu çalıştırın. Bu hesabın **Copilot CLI** anahtarı kapalıysa ilk çalıştırmada ekrandaki yönergeleri izleyerek kendi GitHub hesabınızla oturum açın. Ücreti GitHub belirler.

   ![Terminalde copilot çalışıyor, ilk çalıştırma ekranı görünüyor](/guide/zh/deploy_copilot_cli_13_terminal.webp)

Neutrino'nun SSH bağlantıları da aynı şekilde çalışır, örneğin `nclient ssh` ve VS Code'un Remote-SSH eklentisi. Yeni açılan bir SSH oturumu, işaretli programları PATH'in en önüne koyar. Bir hesabı işaretlemek ya da işaretini kaldırmak açık SSH oturumlarını kesmez. Bu oturumlar eski PATH'i kullanmaya devam eder.

## Paylaşım

Copilot CLI'ın web sayfası yoktur, bu yüzden [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturulamaz.

## Riskler ve sınırlar

Terminalde çalışan Copilot CLI, bu hesabın yapabildiği her şeyi yapabilir. Bu hesabın bütün dosyalarını okuyup yazabilir.

Modülün kurduğu kopyada Copilot CLI'ın kendi otomatik güncellemesi kapalıdır ve sürümü hub yönetir. Hub, yayıncının sürüm listesini günde bir kez okur. Copilot CLI sekmesindeki **Otomatik güncelleme** varsayılan olarak açıktır. Yeni bir sürüm çıktığında hub bu makineyi en son sürüme geçirir. **Güncelle** düğmesine tıklamanız gerekmez.

Linux amd64'te paketten çıkarılan program 247 MB yer kaplar. Kurulum sırasında ajan programı bir kez çalıştırır ve program 357 MB daha çalışma dosyası çıkarır. Bu iki bölümden her makinede yalnızca bir kopya bulunur ve bütün etkin hesaplar bunu ortak kullanır.

Windows'ta sistem PATH'inde başka bir Copilot CLI kopyası varsa bu hesap o kopyayı çalıştırır. Windows önce sistem PATH'ine, sonra kullanıcı PATH'ine bakar. Bu hesabın modülün kurduğu kopyayı kullanmasını istiyorsanız önce diğer kopyayı kaldırın ya da onun klasörünü sistem PATH'inden silin.

## Ayarlar

Bu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                               | Yeri                                                                                    | İşlevi                                                                                                                                                  |
| ---------------------------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**                 | Copilot CLI sekmesindeki **Yapılandır**                                                 | İşaretli hesaplar modülün kurduğu Copilot CLI'ı kullanır                                                                                                |
| **Copilot CLI** anahtarı ve modeli | Hesap formundaki **AI araçları hub'ın ağ geçidini kullanır**, **Kodlama ajanı** sekmesi | Bu hesabın Copilot CLI'ını AI ağ geçidinin modellerine bağlar. Sonucu Copilot CLI sekmesindeki hesap satırı gösterir                                    |
| **Otomatik güncelleme**            | Copilot CLI sekmesindeki sürüm satırı                                                   | Varsayılan olarak açıktır, hub en son sürümü otomatik olarak kurar. **Başka bir sürüm yükle…** ile başka bir sürüm seçtiğinizde otomatik olarak kapanır |

![Copilot CLI sekmesinin sürüm satırı, Otomatik güncelleme düğmesi kırmızıyla işaretli](/guide/en/deploy_copilot_cli_14_auto_update.webp)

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

Bu hesabın işaretini kaldırdığınızda ajan, Copilot CLI'ın program klasörünü `env.sh` dosyasından, Windows'ta da kullanıcı PATH'inden çıkarır. [Claude Code](/tr/deploy/claude_code), [Codex](/tr/deploy/codex) ve diğer komut satırı programları da aynı `env.sh` dosyasını ve aynı satırı kullanır. Bu modüllerin hiçbirinde bu hesap işaretli kalmadığında ajan bu satırı ve `env.sh` dosyasını siler. Hesabın başlangıç dosyaları eski hâline döner.

## Kaldırma

**Copilot CLI** sekmesinde **Kaldır** düğmesine tıklayın ve açılan iletişim kutusunda onaylayın. İletişim kutusunda şu yazar: Her hesabın `~/.copilot` içindeki ayarları korunur. Bu modülün dışında kurulmuş Copilot CLI da korunur.

![Copilot CLI'ı kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_copilot_cli_15_uninstall_dialog.webp)

Ajan, modülün kurduğu programı ve kurulum sırasında açılan çalışma dosyalarını siler. Ajan yalnızca adı açıkça Neutrino Hub'a ait olan klasörleri siler. `~/.local/share`, `~/.local` ve `~/.config/fish` gibi ortak klasörler korunur.
