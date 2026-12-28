---
title: "Tek tıkla Gemini CLI dağıtımı"
description: "Neutrino Hub, Gemini CLI'ı Windows, macOS ve Linux'a tek tıkla kurar. Gemini CLI'ı hub'ın AI ağ geçidine bağlar, siz de telefonunuzdan bir terminal açıp kod yazmaya devam edersiniz."
---

# Gemini CLI

Gemini CLI, Google'ın açık kaynak komut satırı AI kodlama aracıdır. Neutrino Hub, Gemini CLI'ı etkin hesaplar için kurar. Bu makinenin terminalinde `gemini` komutunu çalıştırarak kullanırsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Gemini CLI sıradan bir programdır: Yalnızca siz çalıştırdığınızda çalışır ve başlatma ya da durdurma yoktur. Kaynağı **Dış kaynak** olarak görünür; hub onu yayıncıdan indirir. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın. Gemini CLI, Apache-2.0 lisansıyla yayımlanır.

## Desteklenen sistemler

| Sistem                    | Mimari            | İlk Neutrino Hub sürümü |
| ------------------------- | ----------------- | ----------------------- |
| Linux                     | amd64, arm64      | 0.7.0                   |
| Windows 10 1809 veya üstü | amd64, arm64      | 0.7.0                   |
| macOS 13.5 veya üstü      | Apple çipi, Intel | 0.7.0                   |

## Birden çok hesap

Gemini CLI bu makinenin varsayılan hesabına kurulur, kurulumda hesap seçmeniz gerekmez. Başka bir hesap da kullanacaksa **Yapılandır** düğmesine tıklayın, **Etkin hesaplar** listesinde hesabı işaretleyin ve **Gemini CLI'ı uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt kısmında, Gemini CLI'ı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **Gemini CLI** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_gemini_cli_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Gemini CLI kartı kırmızıyla işaretli](/guide/en/deploy_gemini_cli_02_catalog.webp "Gemini CLI kartını seçin")
   ![Gemini CLI kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_gemini_cli_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Gemini CLI** satırını seçin. Sağda Gemini CLI sekmesi açılır. **Yükle** düğmesine tıklayın. Sekme her adımı listeler. Bunların arasında **Node.js'i yükle** ve **Gemini CLI'ı yükle** adımları vardır.

   ![Modül listesi, Gemini CLI satırı kırmızıyla işaretli](/guide/en/deploy_gemini_cli_04_tab.webp "Gemini CLI satırına tıklayın")
   ![Gemini CLI sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_gemini_cli_05_install.webp "Yükle düğmesine tıklayın")
   ![Sekme yükleniyor durumunda, altında her adım listeli](/guide/en/deploy_gemini_cli_06_installing.webp "Yükleniyor")

1. Kurulum bitince sekme **hazır** durumunu gösterir. Kurulum tamamlanmıştır. Ajan, varsayılan hesabın PATH'inde modülün kurduğu kopyayı en öne koymuştur. Gemini CLI sıradan bir program olduğundan sekmede yalnızca **Yükle**, **Kaldır** ve **Yapılandır** düğmeleri vardır. **Başlat** ve **Durdur** düğmeleri yoktur.

   ![Sekme hazır durumunda, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_gemini_cli_07_installed.webp)

## Kullanım

### Hub'ın AI ağ geçidini kullanma

Gemini CLI'ın hub'ın AI ağ geçidini kullanmasını istiyorsanız ilk çalıştırmadan önce bu hesabın **Gemini CLI** anahtarını açın. AI ağ geçidinde henüz model yokken anahtar gri görünür. Önce **AI** sayfasında bir anahtar ya da abonelik ekleyin. Ayrıntılar için [AI ağ geçidi](/tr/hub/ai_gateway) sayfasına bakın.

1. Makinenin sayfasında, **Kullanılabilir hesaplar** alanındaki hesap satırında **Düzenle** düğmesine tıklayın.

   ![Kullanılabilir hesaplar alanı, hesap satırındaki Düzenle düğmesi kırmızıyla işaretli](/guide/en/deploy_gemini_cli_08_account_edit.webp)

1. **AI araçları hub'ın ağ geçidini kullanır** alanının **Kodlama ajanı** sekmesinde **Gemini CLI** satırının anahtarını açın.

   ![Kodlama ajanı sekmesi, Gemini CLI satırının anahtarı kırmızıyla işaretli](/guide/en/deploy_gemini_cli_09_tool_row.webp)

1. İsterseniz aynı satırdaki **Model** listesinden bir model seçin. **Ağ geçidi varsayılanı** seçili kalırsa Gemini CLI, AI ağ geçidinin varsayılan modelini kullanır.

   ![Gemini CLI satırının model listesi açık, bir model kırmızıyla işaretli](/guide/en/deploy_gemini_cli_10_tool_model.webp)

1. **Kaydet** düğmesine tıklayın.

   ![Hesap formunun alt kısmı, Kaydet düğmesi kırmızıyla işaretli](/guide/en/deploy_gemini_cli_11_save.webp)

1. **Gemini CLI** sekmesine dönün. Hesap satırında **Hub'ın AI ağ geçidini kullanıyor** yazıyorsa ayar geçerli olmuştur. Anahtar kapalıyken bu satırda **Kendi ayarlarını kullanıyor** yazar. Bu anahtar Gemini CLI sekmesinde değildir. Değiştirdikten sonra **Gemini CLI'ı uygula** düğmesine yeniden tıklamanız gerekmez.

   ![Gemini CLI sekmesi, hesap satırında Hub'ın AI ağ geçidini kullanıyor yazıyor](/guide/en/deploy_gemini_cli_12_switched.webp)

Anahtar açıldığında ajan, bu hesabın `~/.gemini` klasörünü değiştirir. `.env` ve `settings.json` dosyalarında hub'ı Gemini CLI'ın geçerli sağlayıcısı yapar. Anahtarı kapattığınızda bu iki dosya bayt bayt önceki hâline döner. Ardından ajan, otomatik güncellemeyi kapatan iki ayarı yeniden yazar. Ayrıntılar için [Riskler ve sınırlar](#riskler-ve-sınırlar) bölümüne bakın.

### Terminalde çalıştırma

Başlamadan önce bu makinede bu hesabın terminalini açabilmeniz gerekir. Terminali doğrudan bu makinede ya da istemciden açabilirsiniz. Ayrıntılar için [Terminal](/tr/deploy/terminal) sayfasına bakın.

1. Yeni bir terminal açın. Kurulumdan önce açılmış bir terminal eski PATH'i kullanır ve modülün kurduğu kopyayı bulamaz.
1. `gemini` komutunu çalıştırın. Bu hesabın **Gemini CLI** anahtarı kapalıysa ilk çalıştırmada ekrandaki yönergeleri izleyerek bir oturum açma yolu seçin. Ücreti Google belirler.

   ![Terminalde gemini çalışıyor, ilk çalıştırma ekranı görünüyor](/guide/zh/deploy_gemini_cli_13_terminal.webp)

Neutrino'nun SSH bağlantıları da aynı şekilde çalışır, örneğin `nclient ssh` ve VS Code'un Remote-SSH eklentisi. Yeni açılan bir SSH oturumu, işaretli programları PATH'in en önüne koyar. Bir hesabı işaretlemek ya da işaretini kaldırmak açık SSH oturumlarını kesmez. Bu oturumlar eski PATH'i kullanmaya devam eder.

## Paylaşım

Gemini CLI'ın web sayfası yoktur, bu yüzden [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturulamaz.

## Riskler ve sınırlar

Terminalde çalışan Gemini CLI, bu hesabın yapabildiği her şeyi yapabilir. Bu hesabın bütün dosyalarını okuyup yazabilir.

Sürümü hub yönetir. Hub, yayıncının sürüm listesini günde bir kez okur. Gemini CLI sekmesindeki **Otomatik güncelleme** varsayılan olarak açıktır. Yeni bir sürüm çıktığında hub bu makineyi en son sürüme geçirir. **Güncelle** düğmesine tıklamanız gerekmez.

Ajan, her etkin hesabın kimliğiyle o hesabın `~/.gemini/settings.json` dosyasına şu iki ayarı yazar. Bu ayarlar Gemini CLI'ın kendi otomatik güncellemesini kapatır. Dosyadaki diğer ayarlar değişmez.

```json
{
  "general": {
    "enableAutoUpdate": false,
    "enableAutoUpdateNotification": false
  }
}
```

Dosya bir JSON nesnesi değilse ya da açıklama satırı içeriyorsa ajan dosyayı değiştirmez. Ajan yalnızca günlüğüne bu dosyanın adını yazar. Bu durumda Gemini CLI'ın kendi otomatik güncellemesi açık kalır. Gemini CLI, npm ile genel konuma ikinci bir kopya kurar.

Modül kendi Node.js 24.22.3 sürümünü getirir ve makinedeki Node.js'e dokunmaz. Paketten çıkarılan program 96 MB, Node.js yaklaşık 190 MB yer kaplar. Bu iki bölümden her makinede yalnızca bir kopya bulunur ve bütün etkin hesaplar bunu ortak kullanır.

Windows'ta sistem PATH'inde başka bir Gemini CLI kopyası varsa bu hesap o kopyayı çalıştırır. Windows önce sistem PATH'ine, sonra kullanıcı PATH'ine bakar. Bu hesabın modülün kurduğu kopyayı kullanmasını istiyorsanız önce diğer kopyayı kaldırın ya da onun klasörünü sistem PATH'inden silin.

## Ayarlar

Bu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                              | Yeri                                                                                    | İşlevi                                                                                                                                                  |
| --------------------------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**                | Gemini CLI sekmesindeki **Yapılandır**                                                  | İşaretli hesaplar modülün kurduğu Gemini CLI'ı kullanır                                                                                                 |
| **Gemini CLI** anahtarı ve modeli | Hesap formundaki **AI araçları hub'ın ağ geçidini kullanır**, **Kodlama ajanı** sekmesi | Bu hesabın Gemini CLI'ını AI ağ geçidinin modellerine bağlar. Sonucu Gemini CLI sekmesindeki hesap satırı gösterir                                      |
| **Otomatik güncelleme**           | Gemini CLI sekmesindeki sürüm satırı                                                    | Varsayılan olarak açıktır, hub en son sürümü otomatik olarak kurar. **Başka bir sürüm yükle…** ile başka bir sürüm seçtiğinizde otomatik olarak kapanır |

![Gemini CLI sekmesinin sürüm satırı, Otomatik güncelleme düğmesi kırmızıyla işaretli](/guide/en/deploy_gemini_cli_14_auto_update.webp)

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

Bu hesabın işaretini kaldırdığınızda ajan, Gemini CLI'ın program klasörünü `env.sh` dosyasından, Windows'ta da kullanıcı PATH'inden çıkarır. [Claude Code](/tr/deploy/claude_code), [Codex](/tr/deploy/codex) ve diğer komut satırı programları da aynı `env.sh` dosyasını ve aynı satırı kullanır. Bu modüllerin hiçbirinde bu hesap işaretli kalmadığında ajan bu satırı ve `env.sh` dosyasını siler. Hesabın başlangıç dosyaları eski hâline döner.

## Kaldırma

**Gemini CLI** sekmesinde **Kaldır** düğmesine tıklayın ve açılan iletişim kutusunda onaylayın. İletişim kutusunda şu yazar: Her hesabın `~/.gemini` içindeki ayarları korunur. Bu modülün dışında kurulmuş Gemini CLI da korunur.

![Gemini CLI'ı kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_gemini_cli_15_uninstall_dialog.webp)

Ajan, modülün kurduğu programı ve onunla gelen Node.js'i siler. Ajan yalnızca adı açıkça Neutrino Hub'a ait olan klasörleri siler. `~/.local/share`, `~/.local` ve `~/.config/fish` gibi ortak klasörler korunur.
