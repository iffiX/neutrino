---
title: "Tek tıkla Antigravity CLI dağıtımı"
description: "Neutrino Hub, Antigravity CLI'ı Windows, macOS ya da Linux'a tek tıkla kurar, hub'ın AI ağ geçidine bağlar ve telefonunuzdan açar."
---

# Antigravity CLI

Antigravity CLI, Google'ın komut satırı AI kodlama aracıdır. Neutrino Hub, Antigravity CLI'ı etkin hesaplar için kurar. Kullanmak için o makinedeki bir terminalde `agy` komutunu çalıştırın.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Antigravity CLI sıradan bir programdır: Yalnızca siz çalıştırdığınızda çalışır ve başlatma ya da durdurma yoktur. Kaynağı **Dış kaynak** olarak görünür; hub onu yayıncıdan indirir. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın.

Antigravity CLI açık kaynaklı değildir ve deposunda bir lisans belirtilmemiştir. Onu Google'ın koşullarına göre kullanırsınız.

## Desteklenen sistemler

| Sistem                    | Mimari            | İlk Neutrino Hub sürümü |
| ------------------------- | ----------------- | ----------------------- |
| Linux                     | amd64, arm64      | 0.7.0                   |
| Windows 10 1809 veya üstü | amd64, arm64      | 0.7.0                   |
| macOS 13 veya üstü        | Apple çipi, Intel | 0.7.0                   |

## Birden çok hesap

Antigravity CLI makinenin varsayılan hesabı için kurulur. Bu yüzden kurulum sırasında hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve **Etkin hesaplar** altında hesabı işaretleyin. Ardından **Antigravity CLI'ı uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

1. Paneli bir tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde uygulamayı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **Antigravity CLI** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_agy_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Antigravity CLI kartı kırmızıyla işaretli](/guide/en/deploy_agy_02_catalog.webp "Antigravity CLI kartını seçin")
   ![Antigravity CLI kartı vurgulanmış, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_agy_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Antigravity CLI** satırını seçin; sağda modülün sekmesi açılır. **Yükle** düğmesine tıklayın. Sekme her adımı listeler.

   ![Modül listesi, Antigravity CLI satırı kırmızıyla işaretli](/guide/en/deploy_agy_04_tab.webp "Antigravity CLI satırına tıklayın")
   ![Antigravity CLI sekmesinde kurulu değil durumu görünüyor, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_agy_05_install.webp "Yükle düğmesine tıklayın")
   ![Sekmede yükleniyor durumu görünüyor, altında her adım listeleniyor](/guide/en/deploy_agy_06_installing.webp "Yükleniyor")

1. Kurulum bitince sekme **hazır** durumunu gösterir ve kurulum tamamlanır. Ajan, modülün kurduğu kopyayı varsayılan hesabın PATH'inde en öne koymuştur. Antigravity CLI sıradan bir program olduğu için sekmesinde yalnızca **Yükle**, **Kaldır** ve **Yapılandır** düğmeleri vardır; **Başlat** ve **Durdur** yoktur.

   ![Sekmede hazır durumu görünüyor, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_agy_07_installed.webp)

## Kullanım

### Hub'ın AI ağ geçidini kullanma

Antigravity CLI'ın hub'ın AI ağ geçidini kullanmasını istiyorsanız ilk çalıştırmadan önce bu hesabın **Antigravity CLI** anahtarını açın. AI ağ geçidinde henüz model yoksa anahtar gri görünür. Önce **AI** sayfasında bir API anahtarı ya da abonelik ekleyin. Ayrıntılar için [AI ağ geçidi](/tr/hub/ai_gateway) sayfasına bakın.

1. Makinenin sayfasında, **Kullanılabilir hesaplar** altında hesabın satırındaki **Düzenle** düğmesine tıklayın.

   ![Kullanılabilir hesaplar alanı, hesap satırındaki Düzenle düğmesi kırmızıyla işaretli](/guide/en/deploy_agy_08_account_edit.webp)

1. **AI araçları hub'ın ağ geçidini kullanır** altında, **Kodlama ajanı** sekmesinde **Antigravity CLI** satırının anahtarını açın.

   ![Kodlama ajanı sekmesi, Antigravity CLI satırının anahtarı kırmızıyla işaretli](/guide/en/deploy_agy_09_tool_row.webp)

1. İsterseniz aynı satırdaki **Model** alanından bir model seçin. **Ağ geçidi varsayılanı** seçili kalırsa Antigravity CLI AI ağ geçidinin varsayılan modelini kullanır.

   ![Antigravity CLI satırının model seçicisi açık, bir model kırmızıyla işaretli](/guide/en/deploy_agy_10_tool_model.webp)

1. **Kaydet** düğmesine tıklayın.

   ![Hesap formunun alt kısmı, Kaydet düğmesi kırmızıyla işaretli](/guide/en/deploy_agy_11_save.webp)

1. **Antigravity CLI** sekmesine dönün. Hesap satırında **Hub'ın AI ağ geçidini kullanıyor** yazısı göründüğünde ayar geçerli olmuştur; anahtar kapalıyken satırda **Kendi ayarlarını kullanıyor** yazısı görünür. Bu anahtar Antigravity CLI sekmesinde değildir ve değişikliği **Antigravity CLI'ı uygula** düğmesi olmadan geçerli olur.

   ![Antigravity CLI sekmesi, hesap satırında Hub'ın AI ağ geçidini kullanıyor yazısı görünüyor](/guide/en/deploy_agy_12_switched.webp)

Anahtar açıldığında ajan bu hesabın `~/.gemini/config/config.json` dosyasını düzenler ve hub'ı Antigravity CLI'ın geçerli sağlayıcısı yapar. Anahtarı kapattığınızda dosya, anahtar açılmadan önceki hâline döner.

### Terminalde çalıştırma

Başlamadan önce bu makinede bu hesap için bir terminal açabilmeniz gerekir. Terminali doğrudan makinede ya da istemciden açabilirsiniz. Ayrıntılar için [Terminal](/tr/deploy/terminal) sayfasına bakın.

1. Yeni bir terminal açın. Kurulumdan önce açılmış bir terminal eski PATH'ini korur ve modülün kurduğu kopyayı bulamaz.
1. `agy` komutunu çalıştırın. Bu hesabın **Antigravity CLI** anahtarı kapalıysa ilk çalıştırmada ekrandaki yönergeleri izleyin. Google hesabınızla oturum açın ya da bir Gemini API anahtarı girin. Ücretleri Google belirler.

   ![Terminalde agy çalışıyor, ilk çalıştırma ekranı görünüyor](/guide/zh/deploy_agy_13_terminal.webp)

Neutrino'nun SSH bağlantıları da aynı şekilde çalışır, örneğin `nclient ssh` ve VS Code'un Remote-SSH özelliği. Yeni bir SSH oturumu işaretli programları PATH'in en önüne koyar. Bir hesabı işaretlemek veya işaretini kaldırmak açık SSH oturumlarını kesmez. Bu oturumlar eski PATH'lerini korur.

## Paylaşım

Antigravity CLI'ın web sayfası yoktur. Bu yüzden [Uygulama paylaşımı](/tr/share/web_share) ile onun için bağlantı oluşturamazsınız.

## Riskler ve sınırlar

Terminalde çalışan Antigravity CLI bu hesabın yapabildiği her şeyi yapabilir. Buna bu hesabın tüm dosyalarını okumak ve yazmak da dâhildir.

Modülün kurduğu kopyada Antigravity CLI'ın kendi otomatik güncellemesi kapalıdır ve sürümü hub yönetir. Hub GitHub'daki sürüm listesini her gün okur. Yayıncı yaklaşık her gün yeni bir sürüm yayımlar.

Antigravity CLI sekmesindeki **Otomatik güncelleme** varsayılan olarak açıktır. Bu durumda hub makineyi her yeni sürüme geçirir; **Güncelle** düğmesine tıklamanız gerekmez.

Hub Antigravity CLI'ı yalnızca GitHub'ın sürüm sayfasından indirir. Yansı yoktur. Kurmak ve güncellemek için hub'ın çalıştığı bilgisayarın GitHub'a ulaşması gerekir.

Linux amd64'te arşivden çıkarılan program 323 MB'lık tek bir dosyadır. Her makinede yalnızca bir kopyası bulunur ve tüm etkin hesaplar onu paylaşır.

Windows, sistem PATH'ini kullanıcı PATH'inden önce arar. Bu yüzden Windows'ta başka bir Antigravity CLI kopyası sistem PATH'indeyse bu hesap o kopyayı çalıştırır. Bu hesabın modülün kurduğu kopyayı kullanmasını istiyorsanız önce diğer kopyayı kaldırın ya da klasörünü sistem PATH'inden silin.

## Ayarlar

Şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                   | Yeri                                                                                    | İşlevi                                                                                                                                           |
| -------------------------------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Etkin hesaplar**                     | Antigravity CLI sekmesindeki **Yapılandır**                                             | İşaretli hesaplar modülün kurduğu Antigravity CLI'ı kullanır                                                                                     |
| **Antigravity CLI** anahtarı ve modeli | Hesap formundaki **AI araçları hub'ın ağ geçidini kullanır**, **Kodlama ajanı** sekmesi | Bu hesabın Antigravity CLI'ı AI ağ geçidinin modellerini kullanır; sonucu Antigravity CLI sekmesindeki hesap satırı gösterir                     |
| **Otomatik güncelleme**                | Antigravity CLI sekmesindeki sürüm satırı                                               | Varsayılan olarak açıktır; hub en yeni sürümü kendisi kurar. **Başka bir sürüm yükle…** ile başka bir sürüm seçtiğinizde otomatik olarak kapanır |

![Antigravity CLI sekmesinin sürüm satırı, Otomatik güncelleme düğmesi kırmızıyla işaretli](/guide/en/deploy_agy_14_auto_update.webp)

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

Bu hesabın işaretini kaldırdığınızda ajan Antigravity CLI'ın program klasörünü `env.sh` dosyasından, Windows'ta da kullanıcı PATH'inden çıkarır. [Claude Code](/tr/deploy/claude_code), [Codex](/tr/deploy/codex) ve diğer komut satırı programları da aynı `env.sh` dosyasını ve aynı satırı kullanır. Bu modüllerin hiçbirinde bu hesap işaretli kalmadığında ajan bu satırı ve `env.sh` dosyasını siler; hesabın başlangıç dosyaları ilk hâllerine döner.

## Kaldırma

**Antigravity CLI** sekmesinde **Kaldır** düğmesine tıklayın, ardından açılan iletişim kutusunda onaylayın. İletişim kutusu şunu belirtir: Her hesabın `~/.gemini/antigravity-cli` içindeki ayarları kalır. Bu modülün dışında kurulmuş Antigravity CLI de kalır.

![Antigravity CLI'ı kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_agy_15_uninstall_dialog.webp)

Ajan modülün kurduğu programı siler. Ajan yalnızca adı açıkça Neutrino Hub'a ait olan klasörleri siler. `~/.local/share`, `~/.local` ve `~/.config/fish` gibi ortak klasörler kalır.
