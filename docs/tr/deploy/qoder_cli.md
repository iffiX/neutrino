---
title: "Tek tıkla Qoder CLI dağıtımı"
description: "Neutrino Hub, Qoder CLI'ın uluslararası sürümünü tek tıkla Windows, macOS ya da Linux'a kurar ve hub'ın AI ağ geçidine bağlar."
---

# Qoder CLI

Qoder CLI, Qoder'ın komut satırı kodlama ajanıdır. Bu modül onun uluslararası sürümünü kurar. Neutrino Hub, etkin her hesap için npm ile ayrı bir Qoder CLI kopyası kurar. Kullanmak için bu makinedeki bir terminalde `qodercli` komutunu çalıştırırsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Qoder CLI sıradan bir programdır: Yalnızca siz çalıştırdığınızda çalışır ve başlatma ya da durdurma yoktur. Kaynağı **Dış kaynak** olarak görünür. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasına bakın.

Sürüm yayıncıyı izler. Hub, npm'deki sürüm listesini her gün okur ve beta sürümleri listeye almaz. Sekmedeki **Otomatik güncelleme** varsayılan olarak açıktır, bu yüzden hub her yeni sürümü kurar.

Hub 1.1.108 sürümünü test etmiştir. Daha yeni her sürümde **test edilmedi** görünür. Otomatik güncellemeyi kapatmak için **Otomatik güncelleme** düğmesine tıklayın. **Başka bir sürüm yükle…** ile bir sürüm seçmek de onu kapatır.

## Desteklenen sistemler

| Sistem                | Mimari            | İlk Neutrino Hub sürümü |
| --------------------- | ----------------- | ----------------------- |
| Linux                 | amd64, arm64      | 0.7.0                   |
| Windows               | amd64, arm64      | 0.7.0                   |
| macOS 13.5 veya üzeri | Apple çipi, Intel | 0.7.0                   |

## Birden çok hesap

Qoder CLI, makinenin varsayılan hesabı için kurulur, bu yüzden kurarken hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve hesabı **Etkin hesaplar** altında işaretleyin. Ardından **Qoder CLI'ı uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

Her hesap kendi Qoder CLI kopyasını ve kendi **Qoder CLI** satırını alır. Satırlar ayrı ayrı açılır.

## Kurulum

Qoder CLI'ın hub'ın modellerini kullanması için önce hub'ın AI sayfasında bir API anahtarı ya da abonelik ekleyin. Ayrıntılar için [AI ağ geçidi](/tr/hub/ai_gateway) sayfasına bakın. Ardından bu hesabın **Qoder CLI** satırını açın. Hub'ın ağ geçidini kullanmayacaksanız ilk adım dizisini atlayın.

### AI ağ geçidine bağlama

Qoder CLI, hub'ın modellerini yalnızca Qoder CLI'da bir Qoder hesabıyla oturum açtığınızda kullanır. Bu hesabın planı da özel modellere (BYOK) izin vermelidir. Bu koşulu Qoder koyar ve Neutrino Hub onu değiştiremez. Ağ geçidi hiç model sunmuyorsa satırın anahtarı açılamaz.

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde Qoder CLI'ı kuracağınız makineyi seçin. **Kullanılabilir hesaplar** altında, kullanılacak hesabın satırındaki **Düzenle** düğmesine tıklayın. Resimlerde lab hesabı görünür.

   ![Makine sayfasındaki Kullanılabilir hesaplar, lab satırının Düzenle düğmesi kırmızıyla işaretli](/guide/en/deploy_qoder_cli_01_account_edit.webp)

1. Hesap formunda **AI araçları hub'ın ağ geçidini kullanır** bölümü bulunur. Bölümde sekmeler görünüyorsa **Kodlama ajanı** sekmesini açın. **Qoder CLI** listenin son satırıdır. Bu satıra kadar aşağı kaydırın ve anahtarını açın. Anahtarın yanında bir model seçici görünür. İlk seçeneği **Ağ geçidi varsayılanı** hub'ın varsayılan modelini kullanır. Bunun yerine belirli bir model de seçebilirsiniz.

   ![Kodlama ajanı listesi, Qoder CLI satırının anahtarı kırmızıyla işaretli](/guide/en/deploy_qoder_cli_02_coding_agent_row.webp "Qoder CLI satırını açın")
   ![Qoder CLI satırının model seçicisi açık, bir model kırmızıyla işaretli](/guide/en/deploy_qoder_cli_03_model.webp "Bir model seçin")

1. Formun sağ altındaki **Kaydet** düğmesine tıklayın. Hesabın satırında **Hub'ın AI ağ geçidini kullanıyor** görününce ayar geçerli olur.

   ![lab satırında Hub'ın AI ağ geçidini kullanıyor görünüyor](/guide/en/deploy_qoder_cli_04_saved.webp)

### Modülü dağıtma

1. Aynı makine sayfasında, **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. İletişim kutusunda **AI ajanları** kategorisindeki **Qoder CLI** kartını seçin. Kart vurgulandığında **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_qoder_cli_10_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Qoder CLI kartı kırmızıyla işaretli](/guide/en/deploy_qoder_cli_11_catalog.webp "Qoder CLI kartını seçin")
   ![Qoder CLI kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_qoder_cli_12_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Qoder CLI** satırını seçin. Modülün sekmesi sağda açılır. **Yükle** düğmesine tıklayın. Sekme her adımı listeler: kendi Node.js'i, etkin her hesap için npm ile Qoder CLI kurulumu ve ardından hesap ayarı.

   ![Modül listesi, Qoder CLI satırı kırmızıyla işaretli](/guide/en/deploy_qoder_cli_13_tab.webp "Qoder CLI satırını seçin")
   ![Qoder CLI sekmesi kurulu değil, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_qoder_cli_14_install.webp "Yükle düğmesine tıklayın")
   ![Sekme kurulumda, altında her adım listeli](/guide/en/deploy_qoder_cli_15_installing.webp "Yükleniyor")

1. Sekmede **hazır** görününce kurulum tamamlanır. Kurulum Linux'ta yaklaşık 28 saniye sürer. Microsoft Defender açık olan Windows'ta en fazla yaklaşık 5 dakika sürer. Ajan, modülün `qodercli` komutunu varsayılan hesabın PATH'inde en öne koymuştur. Qoder CLI sıradan bir program olduğu için sekmesinde **Başlat** ve **Durdur** yoktur.

   ![Sekme hazır, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_qoder_cli_16_ready.webp)

npm adımı başarısız olursa sekme nedeni gösterir, örneğin ulaşılamayan bir adres. Ağ geri gelince yeniden denemek için **Yükle** düğmesine yeniden tıklayın. Diğer durumlar için [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

## Kullanım

Başlamadan önce bu makinede bu hesap için bir terminal gerekir. Terminali makinenin kendisinde ya da istemciden açabilirsiniz. Ayrıntılar için [Terminal](/tr/deploy/terminal) sayfasına bakın.

1. Yeni bir terminal açın. Kurulumdan önce açılan bir terminal eski PATH'i korur ve modülün kopyasını bulamaz.
1. `qodercli` komutunu çalıştırın. İlk çalıştırmada Qoder CLI **Not Login Please Auth** gösterir ve bir Qoder hesabıyla oturum açma ekranını açar. **Sign in to continue** seçeneğini seçin ve ekrandaki adımları izleyin. Oturum açtıktan sonra Qoder CLI, hesabın **Qoder CLI** satırında seçilen modelle başlar. Bunun için satırın açık olması ve planın özel modellere izin vermesi gerekir.

   ![Terminalde çalışan qodercli, Not Login Please Auth ve Sign in to continue görünüyor](/guide/zh/deploy_qoder_cli_20_terminal.webp)

Yapılmasını istediğiniz işi yazın ve Enter tuşuna basın. Qoder CLI bu hesapla çalışır ve bu hesabın dosyalarını okuyup yazar.

Neutrino üzerinden açılan SSH bağlantıları da aynı şekilde çalışır, örneğin `nclient ssh` ve VS Code'daki Remote-SSH. Yeni bir SSH oturumu seçilen programları PATH'in en önüne koyar. Bir hesabı seçmek ya da seçimini kaldırmak açık SSH oturumlarını kesmez. Bu oturumlar eski PATH'i korur.

## Paylaşım

Qoder CLI'ın web sayfası yoktur. Bu yüzden [Uygulama paylaşımı](/tr/share/web_share) onun için bağlantı oluşturamaz. Bir ziyaretçinin onu tarayıcıda kullanması için [VSCodium](/tr/deploy/vs_codium) paylaşın. VSCodium bu hesabın bir terminalini içerir.

## Riskler ve sınırlar

Terminalde çalışan Qoder CLI, bu hesabın yapabildiği her şeyi yapabilir. Bu hesabın her dosyasını okumak ve yazmak da buna dâhildir.

Qoder CLI yalnızca bir Qoder hesabıyla oturum açtıktan sonra çalışır. Hub'ın modelleri ayrıca özel modellere (BYOK) izin veren bir plan gerektirir. Başka bir planda **Qoder CLI** satırını açmak hub'ın modellerine erişim vermez.

Modül, Qoder CLI'ın uluslararası sürümünü yönetir. Bu sürümün ayarları ve oturumları hesabın `~/.qoder` klasöründedir. Qoder'ın Çin sürümü başka bir hizmette oturum açar ve bu modülün kapsamı dışındadır.

Modül, Qoder CLI'ın otomatik güncellemesini kapatır ve sürümü hub yönetir. Ajan, hesabın kimliğiyle `~/.qoder/settings.json` içindeki `general.enableAutoUpdate` değerini `false` yapar. Dosyanın geri kalanına dokunmaz. Değeri `true` yaparsanız modülün sonraki görevi onu yeniden `false` yapar.

Windows, sistem PATH'ine kullanıcı PATH'inden önce bakar. Bu yüzden Qoder CLI'ın başka bir kopyası sistem PATH'indeyse bu hesap o kopyayı çalıştırır. Bu hesabın modülün kopyasını kullanması için diğer kopyayı kaldırın ya da klasörünü sistem PATH'inden silin.

Her hesabın kurulumu yaklaşık 171 MB disk kullanır.

## Ayarlar

Hesap etkinleştirme ve **Qoder CLI** satırı dışında şu ayarlar varsayılan değerlerinde kalabilir.

| Ayar                    | Yeri                                                                  | İşlevi                                                                                                                                                                                                   |
| ----------------------- | --------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**      | Qoder CLI sekmesindeki **Yapılandır**                                 | İşaretlenen her hesap npm'den kendi kopyasını alır ve `qodercli` hesabın PATH'inde en öne gelir                                                                                                          |
| **Qoder CLI** satırı    | Hesap formundaki **AI araçları hub'ın ağ geçidini kullanır**          | Açıkken hub, hesabın `~/.qoder/settings.json` dosyasına kendi sağlayıcısını ekler. Kapatılınca dosya, satır açılmadan önceki içeriğine döner ve ajan `general.enableAutoUpdate` değerini yeniden ayarlar |
| **Otomatik güncelleme** | Sekmenin sürüm satırında **Başka bir sürüm yükle…** düğmesinden sonra | Varsayılan olarak açıktır. Hub, yayıncının listelediği her yeni sürümü kurar                                                                                                                             |

Ajanın `qodercli` komutunu PATH'in en önüne nasıl koyduğu [Claude Code](/tr/deploy/claude_code#ayarlar) sayfasının Ayarlar bölümündedir.

## Kaldırma

**Qoder CLI** sekmesinde **Kaldır** düğmesine tıklayın ve iletişim kutusunda onaylayın. İletişim kutusu, her hesabın `~/.qoder` içindeki ayarlarının ve oturumlarının korunduğunu belirtir. Hesabın `~/.local/share/neutrino/agent/qoder_cli/` içindeki Qoder CLI kopyası da korunur.

![Qoder CLI sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_qoder_cli_30_uninstall.webp "Kaldır düğmesine tıklayın")
![Qoder CLI'ı kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_qoder_cli_31_uninstall_dialog.webp "Onaylayın")

Kaldırma işlemi `qodercli` komutunu etkin her hesabın PATH'inden çıkarır. `~/.qoder/settings.json` dosyasını olduğu gibi bırakır ve `general.enableAutoUpdate: false` değeri dosyada kalır. Hesap formundaki **Qoder CLI** satırı da olduğu gibi kalır. Hub'ın ağ geçidine artık ihtiyacınız yoksa satırı kapatın.
