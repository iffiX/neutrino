---
description: "Neutrino Hub, hub'a katılmış her makineye panelden uygulama kurar: makineyi seçin, modülü ekleyin, Yükle düğmesine tıklayın. Adımlar her makinede aynıdır."
---

# Bir makineye uygulama kurma

Hub'a katılmış her makineye panelden uygulama kurabilirsiniz. Makine, hub'a katılmış bir bilgisayardır. Hub'ı çalıştıran bilgisayar hub'a zaten katılmıştır, bu yüzden bir makineyle başlarsınız.

Adımlarda örnek olarak VSCodium kullanılır: modülü ekleme, kurma, başlatma, hesap ekleme, durdurma, sürüm değiştirme ve kaldırma. Diğer uygulamalar da aynı adımları izler; farkları her uygulamanın kendi sayfasında yazar. Panel bir uygulamaya **modül** der.

## Makinenin sayfasını açma

1. Paneli tarayıcıda açın ve oturum açın.
1. Kenar çubuğunun alt yarısı hub'a katılmış her makineyi listeler. Bu listede uygulamayı kuracağınız makineyi seçin.

   ![Kenar çubuğunun alt yarısı, makinenin adı kırmızıyla işaretli](/guide/en/deploy_on_a_machine_01_sidebar.webp)

Makinenin sayfası sağda açılır. En üstte izleme bilgileri, daha aşağıda **Kullanılabilir hesaplar** ve **Modül yapılandırması** alanları bulunur. Sonraki adımların hepsi bu iki alanda geçer.

## Hesaplar

Bir uygulama bir sistem hesabı olarak çalışır ve oluşturduğu dosyalar o hesaba ait olur. **Kullanılabilir hesaplar** alanı, hub'ın kullanabileceği hesapları listeler.

Her makinenin bir varsayılan hesabı vardır; bu hesabın satırında **Varsayılan** etiketi bulunur ve hesap sonradan değiştirilemez. Terminal, SSH sunucusu, Dosya paylaşımı ve hesap olarak çalışan her uygulama varsayılan hesabı otomatik olarak etkinleştirir. Bu yüzden bir uygulamayı kurarken hesap seçmezsiniz. Hub'ı çalıştıran makine varsayılan hesabını [kurulum sihirbazında](/tr/hub/install) aldı.

Bağlantıyla ya da SSH ile katılan bir makineye önce ilk hesabını eklemeniz gerekir; adımlar [İlk hesabı ekleme](#ilk-hesabı-ekleme) bölümündedir. 0.6.1 sürümünden yükseltmede her makinede en önce eklenen hesap otomatik olarak varsayılan hesap olur. Henüz hesabı olmayan bir makinede **tamamlanmadı** görünür.

### Bir hesap daha ekleme

Bu makinedeki başka bir hesap da uygulama kullanacaksa onu **Kullanılabilir hesaplar** alanına ekleyin. Her hesabı yalnızca bir kez eklersiniz.

1. **Kullanılabilir hesaplar** alanında sağ üst köşedeki **Ekle** düğmesine tıklayın.

   ![Kullanılabilir hesaplar alanı, lab satırında Varsayılan etiketi, Ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_02_accounts.webp)

1. Açılan formda **Sistem hesabı** alanına tıklayın. Liste, bu makinede oturum açabilen ve henüz eklenmemiş hesapları sağda ana klasörleriyle gösterir. Eklenecek hesabı seçin, burada dev.

   ![Hesap formu, Sistem hesabı alanı kırmızıyla işaretli](/guide/en/deploy_on_a_machine_03_account_form2.webp "Sistem hesabı alanına tıklayın")
   ![Sistem hesabı listesi, dev satırı kırmızıyla işaretli](/guide/en/deploy_on_a_machine_04_account_pick_dev.webp "dev hesabını seçin")

1. Diğer alanları boş bırakın ve **Kaydet** düğmesine tıklayın.

   ![Doldurulmuş form, Kaydet düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_05_account_save_dev.webp)

1. Hub önce hesabın oturum açabildiğini sınar, sonra hesabı kaydeder. Eklenen hesap listede görünür.

   ![Listede lab satırının altında yeni dev satırı, kırmızıyla işaretli](/guide/en/deploy_on_a_machine_06_account_saved_dev.webp)

Sınama başarısız olursa neden formun altında görünür ve hiçbir şey kaydedilmez. Linux ve macOS'ta sınama, hesabın bir oturum açma kabuğu ve var olan bir ana klasörü olduğunu denetler. Windows'ta sınama, formdaki parolayla bir kez oturum açar.

Listede yalnızca oturum açabilen hesaplar bulunur. Linux ve macOS'ta bunlar oturum açma kabuğu ve var olan bir ana klasörü olan hesaplardır. Windows'ta bunlar bu bilgisayarda en az bir kez oturum açmış hesaplardır. İstediğiniz hesap listede yoksa önce bilgisayarda bu hesapla bir kez oturum açın.

Formun diğer alanları genellikle boş kalır ve sonraki adımların hepsi varsayılan değerlerle çalışır. Alanlar şunlardır:

| Ayar                                        | İşlevi                                                                                                                                                                                                                     |
| ------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Dosya paylaşımı yolu**                    | Dosya paylaşımının bu hesap için paylaştığı klasör; boşsa hesabın ana klasörü                                                                                                                                              |
| **Kabuk**                                   | Terminal açtığınızda çalışan program; boşsa hesabın kendi kabuğu                                                                                                                                                           |
| **AI araçları hub'ın ağ geçidini kullanır** | **Kodlama ajanı** ve **Diğer uygulamalar** sekmelerinde her AI aracı ve uygulama için bir düğme; açık olan her biri [AI ağ geçidini](/tr/hub/ai_gateway) kullanır. Ağ geçidinde hiç model yokken kapalı bir düğme açılamaz |

Windows'ta formda ek bir **Parola** alanı bulunur. Bu alana hesabın Windows'ta oturum açarken kullandığı parolayı girin. Neutrino Hub bu makinede uygulama çalıştırmak için bu parolayla o hesapta oturum açar. Normalde PIN ile oturum açıyorsanız da parolayı girin.

Parola yanlışsa formda **Geçersiz kimlik bilgisi: Windows, dev hesabı için bu parolayı kabul etmiyor. Doğru parolayı yazıp yeniden deneyin.** görünür. Hub, parolayı sonradan değiştirdiğinizde de aynı sınamayı yapar.

![Windows makinesinin hesap formu, Parola alanı kırmızıyla işaretli](/guide/en/deploy_on_a_machine_44_windows_account.webp)

Hesabın ayarlarını sonradan değiştirmek için satırındaki **Düzenle** düğmesine, hesabı silmek için **Kaldır** düğmesine tıklayın. Kaldırma iletişim kutusu, bu hesapla çalışmayı bırakacak uygulamaları listeler. Varsayılan hesapta **Kaldır** düğmesi yoktur.

![dev hesabını kaldıran iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_91_remove_dev.webp)

### İlk hesabı ekleme

Bağlantıyla ya da SSH ile katılan bir makinede başlangıçta hiç hesap yoktur. Kenar çubuğunda makinenin adının yanında sarı bir nokta ve **tamamlanmadı** görünür; sayfanın üstünde de **tamamlanmadı** görünür. Her modül ve **+ Modül ekle** gridir ve modüllerde **Önce Kullanılabilir hesaplar altında bu makinenin varsayılan hesabını ekleyin.** görünür.

![Tamamlanmamış bir makinenin sayfası, Kullanılabilir hesaplar boş, Ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_46_incomplete.webp)

1. **Kullanılabilir hesaplar** alanının sağ üst köşesindeki **Ekle** düğmesine tıklayın. Önceki bölümdeki gibi normalde kullandığınız hesabı seçin ve **Kaydet** düğmesine tıklayın.
1. Bir iletişim kutusunda **Varsayılan hesap yap: lab** görünür ve bu seçimin sonradan değiştirilemeyeceği yazar. Hesap doğruysa **Varsayılan yap** düğmesine tıklayın.

   ![Varsayılan hesap yap: lab iletişim kutusu, Varsayılan yap düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_47_first_confirm.webp)

Hesapta **Varsayılan** etiketi görününce **tamamlanmadı** kaybolur ve modüller kullanılabilir olur. Terminal ve SSH sunucusunda bu hesap zaten etkindir.

### Yanlış varsayılan hesap

Varsayılan hesap değiştirilemez. Yanlış hesabı seçtiyseniz ya da sistem bu hesabı sildiyse makineyi hub'a yeniden katın:

- Bağlantıyla ya da SSH ile katılan bir makine: **Ajanlar** sayfasında makinenin satırındaki [Unut](/tr/hub/agents#makinenin-hub-dan-cıkarılması) düğmesine tıklayın. Ardından o bilgisayarda [ajanı kaldırın](/tr/hub/uninstall), ajanı yeniden kurun, hub'a katılın ve ilk hesabı ekleyin.
- Hub'ı çalıştıran makine: [hub'ı yapılandırmasıyla birlikte kaldırın](/tr/hub/uninstall) ve yeniden kurun. Kurulum sihirbazı hesabı yeniden sorar.

## Modülü ekleme

**Modül yapılandırması** alanının sol tarafı modül listesidir. Liste başlangıçta yalnızca **Terminal**, **SSH sunucusu** ve **Uzak masaüstü** modüllerini içerir ve bu üçü zaten kuruludur. Başka bir uygulamayı önce bu listeye ekleyin. Uygulama bu üçünün altında sabit bir sırayla görünür; sıra [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasındadır.

1. Listenin altındaki **+ Modül ekle** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_07_add_module.webp)

1. İletişim kutusundaki her kart bir uygulamadır. Üstteki düğmeler uygulamaları amaca göre süzer: önce **Tümü**, ardından bu sitenin **Tek tıkla dağıtım** menüsündeki kategoriler gelir. Sağ üst köşedeki kutu arama yapar.

   Uygulamanın kartında sağ üst köşedeki kutuyu işaretleyin, burada VSCodium. Uygulama listeye eklenince kart vurgulanır. Başka uygulamaları da işaretleyebilirsiniz; ardından **Kapat** düğmesine tıklayın.

   ![Modül ekle iletişim kutusu, VSCodium kartı kırmızıyla işaretli](/guide/en/deploy_on_a_machine_08_catalog.webp "VSCodium'u işaretleyin")
   ![VSCodium kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_09_catalog_ticked.webp "Kapat düğmesine tıklayın")

Bu adım yalnızca bir sekme ekler; yazılım sonraki bölüme kadar kurulmaz. Artık gerekmeyen bir sekmeyi kaldırmak için iletişim kutusunu açın ve uygulamanın işaretini kaldırın. Kurulu bir uygulamanın işareti kaldırılamaz; önce uygulamayı kaldırın. Kutusu olmayan gri bir kart eklenemez, çünkü bu makine o uygulamayı çalıştıramaz.

## Kurma

1. Soldaki listede VSCodium satırını seçin; sekmesi sağda açılır. Başlıktan sonraki **Dış kaynak** ve **Hesap hizmeti** etiketleri kaynağı ve türü gösterir; anlamları [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasındadır. Ardından **Yükle** düğmesine tıklayın.

   ![Modül listesi, VSCodium satırı kırmızıyla işaretli](/guide/en/deploy_on_a_machine_10_tab.webp "VSCodium'u seçin")
   ![VSCodium sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_11_install.webp "Yükle düğmesine tıklayın")

1. Sekme her adımı listeler. Yeşil nokta biten, sarı nokta çalışan, gri nokta henüz başlamamış bir adımı gösterir. Soldaki satırda da **1/4** görünür, yani 4 adımın 1. adımı.

   ![Sekme yükleniyor durumunda, dört adım listeli, İptal düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_12_installing.webp)

1. Sekmede **kurulu** görününce kurulum biter. Uygulama henüz çalışmaz.

   ![Sekme kurulu durumunda, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_14_installed.webp)

Her indirme, otomatik olarak seçilen hızlı ve kararlı bir kaynağı kullanır. npm ya da pip gibi bir programın kendisinin yürüttüğü kurulum baştan sona tek bir kaynak kullanır. Bir adım henüz başlayamıyorsa neden o adımın altında görünür. Birden çok uygulama aynı anda kurulabilir ve yalnızca aynı kaynağa ihtiyaç duyduklarında sıraya girer; sekmede o zaman **sırada** görünür.

Daha aşağıdaki **Günlük · son 200 satır** kutusu yalnızca uygulamanın kendi günlüğünü gösterir, bu yüzden kurulum sırasında genellikle boştur. Kurulumun ilerleyişini adım listesi gösterir.

İlk kurulum sırasında **Yükle** düğmesi **İptal** olur. Kurulumdan vazgeçmek için **İptal** düğmesine, ardından iletişim kutusunda **Yüklemeyi iptal et** düğmesine tıklayın. Çalışan adım biter, sonraki adımlar atlanır ve o ana kadar kurulan her şey kaldırılır. Kuruluma devam etmek için **Yüklemeye devam et** düğmesine tıklayın.

![Kurulumu iptal etme iletişim kutusu, Yüklemeyi iptal et düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_13_cancel_dialog.webp)

Ayakaleaf'in ilk başlatılması daha uzun sürer ve **İptal** düğmesi bu süre boyunca da görünür. Sürüm değiştirirken ve zaten kurulu bir uygulamada bu düğme yoktur.

## Başlatma

Kurulu bir uygulama bu makinede bir hizmettir. **Başlat** düğmesi onu çalıştırır, **Durdur** düğmesi durdurur. Terminal, SSH sunucusu ve Uzak masaüstü bunun dışındadır; onlarda **Başlat** ve **Durdur** yoktur.

1. Önceki resimde kırmızıyla işaretli **Başlat** düğmesine tıklayın.
1. Sekmede **çalışıyor** görünür. VSCodium varsayılan hesap lab olarak zaten çalışır ve başka bir ayar gerekmez.

   ![Sekme çalışıyor durumunda, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_19_running.webp)

Uygulama artık istemcinin **Uygulamalar** sayfasında, adından sonra hesap adıyla görünür, örneğin **VSCodium (lab)**. Kullanımı her uygulamanın kendi sayfası anlatır.

## Daha fazla hesap ekleme

Terminal, SSH sunucusu, Dosya paylaşımı, VS Code, VSCodium, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code ve SiYuan'a hesap eklenebilir. Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi ve Antigravity CLI komut satırı programları da hesap alır. Uygulama, etkinleştirdiğiniz her hesap için bir örnek çalıştırır. Varsayılan hesap etkin kalır ve işareti kaldırılamaz.

Bir hesabı etkinleştirmeden önce hesap **Kullanılabilir hesaplar** alanında bulunmalıdır; adımlar [Bir hesap daha ekleme](#bir-hesap-daha-ekleme) bölümündedir.

1. **Yapılandır** düğmesine tıklayın; ayarlar sekmenin altında açılır. **Etkin hesaplar** altında varsayılan hesap lab zaten işaretli ve gridir. Eklenecek hesabı işaretleyin, burada dev.

   ![Etkin hesaplar alanı, lab işaretli, dev satırı kırmızıyla işaretli](/guide/en/deploy_on_a_machine_15_tick_dev.webp)

1. Daha aşağıdaki düğme etkin olur; **VSCodium'u uygula** düğmesine tıklayın.

   ![dev işaretli, VSCodium'u uygula düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_16_apply_dev.webp)

1. Birkaç saniye sonra dev satırında **çalışıyor** görünür ve listenin altındaki çubuk yeniden **Burada değişiklik yok.** gösterir. İstemci artık **VSCodium (dev)** satırını da listeler.

   ![lab ve dev satırlarında çalışıyor görünüyor](/guide/en/deploy_on_a_machine_17_applied_dev.webp)

Ayarları kapatmak için **Yapılandırmayı gizle** düğmesine tıklayın; günlük kutusu o zaman uygulamanın kendi günlüğünü gösterir.

![Sekme çalışıyor durumunda, günlük kutusunda çıktı var](/guide/en/deploy_on_a_machine_18_running.webp)

Hesap eklemek ya da bir ayarı değiştirmek uygulamayı başlatmaz. Uygulama dururken önce yapılandırıp **Başlat** düğmesine sonra da tıklayabilirsiniz. Yapılandırmada o zaman **Modül durduruldu; bu ayarlar sonraki başlatmada geçerli olur.** görünür.

Diğer uygulamalar her makinede tek bir örnek çalıştırır ve onlarda **Etkin hesaplar** alanı yoktur. Windows ve macOS'ta Konteynerler varsayılan hesap olarak çalışır. Hermes WebUI, Ayakaleaf ve AstrBot, kendi satırları açıkken AI ağ geçidini kullanır. Bu satırlar, varsayılan hesabın **AI araçları hub'ın ağ geçidini kullanır** ayarında **Diğer uygulamalar** altındadır.

Gitea ve Konteynerlerde **Yapılandır** kendi ayarlarını açar; bu ayarları kendi sayfaları anlatır. Hermes WebUI, Ayakaleaf ve AstrBot'ta **Yapılandır** düğmesi yoktur.

## Durdurma

Bir süre gerekmeyen bir uygulamayı durdurabilirsiniz; uygulama kullandığı belleği ve portları bırakır.

1. **Durdur** düğmesine tıklayın.

   ![Sekme çalışıyor durumunda, Durdur düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_30_stop.webp)

1. Sekmede önce **durduruluyor**, sonra **durduruldu** görünür. Uygulama gerektiğinde **Başlat** düğmesine tıklayın; sekmede **başlatılıyor**, ardından yeniden **çalışıyor** görünür.

   ![Sekme durduruldu durumunda, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_31_stopped.webp "Başlat düğmesine tıklayın")
   ![Sekmede yeniden çalışıyor görünüyor](/guide/en/deploy_on_a_machine_32_started.webp "Yeniden çalışıyor")

Durdurulan bir uygulama, bilgisayar yeniden başlasa da siz **Başlat** düğmesine tıklayana kadar durur. Bu sürede istemcideki satırı kaybolur ve paylaşım bağlantıları açılmaz; bağlantılar aynı kalır ve başlatmadan sonra yeniden çalışır. Uygulama dururken hesapları değiştirebilir, paylaşılan klasör ekleyebilir ve **Yapılandır** düğmesine tıklayabilirsiniz; bunların hiçbiri uygulamayı başlatmaz. Bir değişiklikten sonra ayarlarda **Modül durduruldu; bu ayarlar sonraki başlatmada geçerli olur.** görünür.

![Uygulama ayarlarında Modül durduruldu; bu ayarlar sonraki başlatmada geçerli olur görünüyor](/guide/en/deploy_on_a_machine_43_stopped_hint.webp)

## Sürüm değiştirme

**Yükle** düğmesi Neutrino Hub'ın test ettiği sürümü kurar; [otomatik güncellemesi](#otomatik-guncelleme) açık bir uygulamada ise en yeni sürümü kurar. Sürüm satırında **Yüklü: 1.143.17183** ve **· en yeni: 1.143.17232** görünüyorsa ilk sayı kurulu sürüm, ikincisi yayıncının en yeni sürümüdür. Kurulu sürüm en yeni sürümse satırda yalnızca **Yüklü:** bölümü görünür.

1. **Başka bir sürüm yükle…** düğmesine tıklayın.

   ![Sürüm satırı, Başka bir sürüm yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_33_version_button.webp)

1. İletişim kutusu yeni sürümleri önce listeler. **test edildi** test edilen sürümü, **test edilmedi** ondan yeni sürümleri işaretler; onay işareti kurulu sürümü gösterir. İstediğiniz sürümü seçin, burada 1.143.17183. İletişim kutusu kapanır, sekme **Sürüme geç: 1.143.17183** adımını başlatır ve uygulama ardından yapılandırılıp başlatılır.

   ![Sürüm listesi, 1.143.17183 satırı kırmızıyla işaretli](/guide/en/deploy_on_a_machine_34_version_dialog.webp "1.143.17183 sürümünü seçin")
   ![Sekme yükleniyor durumunda, ilk adım Sürüme geç: 1.143.17183](/guide/en/deploy_on_a_machine_35_version_switching.webp "Bu sürüme geçiş")

1. Sekmede yeniden **çalışıyor** görünür ve sürüm satırı yeni sürümü gösterir.

   ![Sürüm satırında Yüklü: 1.143.17183 görünüyor, Güncelle düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_36_version_older.webp)

Yanındaki **Güncelle** düğmesi doğrudan yayıncının en yeni sürümüne geçer. En yeni sürüm **test edilmedi** olabilir; sorun çıkarırsa önceki sürüme geri dönebilirsiniz. En yeni sürüm zaten kuruluysa düğme gridir.

![En yeni sürüm 1.143.17232 zaten kurulu, Güncelle düğmesi gri](/guide/en/deploy_on_a_machine_38_updated.webp)

Test edilen sürüme dönmek için iletişim kutusunun üstündeki **Test edilen sürümü izle** seçeneğini seçin.

Hermes WebUI, ComfyUI, DeepSeek Harness, Dosya paylaşımı, Linux'taki Konteynerler ve kendi Podman'ınızla çalışan Konteynerlerde sürüm seçimi yoktur. Bunların iletişim kutusu seçilemeyen tek bir sürüm gösterir. Gitea, Ayakaleaf, AstrBot, Codeg, CloudCLI, OpenCode ve DeepSeek Harness sekmelerinde **Yalnızca yükseltme** etiketi bulunur. Bunların iletişim kutusunda kurulu sürümden eski sürümler gridir ve seçilemez; ayrıntılar [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds#yalnızca-yukseltme) sayfasındadır.

## Otomatik güncelleme

Sürüm satırı **Otomatik güncelleme** düğmesiyle biter. Küçük kutusundaki onay işareti otomatik güncellemenin açık olduğunu gösterir ve her tıklama onu açar ya da kapatır.

Hub, yayıncıların sürüm listelerini her gün okur. Otomatik güncelleme açıkken listedeki en yeni sürüm kurulu sürümden yeniyse hub makineyi o sürüme geçirir. Bu, **Güncelle** düğmesi gibi çalışır ve sekmede sürümle birlikte **Güncelleniyor:** görünür. Çevrimdışı bir makine, hub'a bir sonraki bağlanışında güncellenir; ilk **Yükle** ise en yeni sürümü hemen kurar.

Her makinedeki her uygulamanın kendi ayarı vardır. Ayar, **Modül ekle** iletişim kutusunun **AI ajanları** kategorisindeki uygulamalarda (Claude Code, Codex ve OpenCode gibi) açık, diğer her uygulamada kapalı başlar. **Başka bir sürüm yükle…** ile en yeni olmayan bir sürüm seçmek ya da **Test edilen sürümü izle** seçeneğini seçmek ayarı aynı anda kapatır. Otomatik güncelleme yalnızca daha yeni sürümlere geçer, hiçbir zaman geri dönmez; sürüm seçimi olmayan bir uygulamada **Otomatik güncelleme** düğmesi yoktur.

## Kaldırma

1. **Kaldır** düğmesine tıklayın.

   ![Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_39_uninstall.webp)

1. İletişim kutusunun ikinci cümlesi, uygulamanın verilerinin korunup korunmadığını ya da silinip silinmediğini söyler; VSCodium'un ayarları ve uzantıları her hesabın ana klasöründe kalır. Uygulama verileri siliyorsa bu cümle ve onay düğmesi kırmızıdır. Onaylamak için **Kaldır** düğmesine tıklayın. Uygulamayı korumak için **İptal** düğmesine ya da iletişim kutusunun dışına tıklayın.

   ![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_40_uninstall_dialog.webp)

1. Sekmede yeniden **kurulu değil** görünür.

   ![Sekme kurulu değil durumunda, Yükle düğmesi yeniden kullanılabilir](/guide/en/deploy_on_a_machine_42_uninstalled.webp)

Kaldırma, uygulamanın her paylaşımını sona erdirir; uygulamayı yeniden paylaşmak için yeni bağlantılar oluşturmanız gerekir. Sekme listede kalır; gizlemek için **+ Modül ekle** içinde uygulamanın işaretini kaldırın. Aynı uygulamayı yeniden kurduğunuzda geçen sefer etkin olan hesaplar etkin kalır ve uygulama **Başlat** düğmesine tıkladıktan sonra çalışır. Başka bir uygulama Konteynerlere ihtiyaç duyarken önce o uygulamayı, sonra Konteynerleri kaldırın.

## Konteyner gerektiren uygulamalar

Hermes WebUI, Ayakaleaf ve AstrBot konteynerlerde çalışır ve kartlarında **Gerekenler: Konteynerler** görünür.

![Hermes WebUI kartında Konteynerler gerektiği görünüyor, kırmızıyla işaretli](/guide/en/deploy_on_a_machine_20_requires_card.webp)

Konteynerler henüz kurulu değilse **Yükle** önce bir onay kutusu açar ve kutuda **Bunu yüklemek şunları da yükler:** ile **Konteynerler** görünür. **Evet** iki modülü de kurar, **Hayır** hiçbirini kurmaz.

![Konteynerleri listeleyen onay kutusu, Hayır ve Evet düğmeleri](/guide/en/deploy_on_a_machine_21_requires_dialog.webp)

Linux'ta bu son adımdır. Windows ve macOS'ta konteynerler varsayılan hesabın bir sanal makinesinde çalışır ve ilk kurulum ardından **Çalıştırma ayarları** iletişim kutusunu açar.

1. **CPU sayısı**, **Bellek (GiB)** ve **Disk sınırı (GiB)** alanlarının varsayılan değerlerini denetleyin. Sanal makine ilk kez başladıktan sonra CPU ya da bellek değişikliği sanal makinenin yeniden başlatılmasını gerektirir ve disk yalnızca büyüyebilir.
1. **Yükle** düğmesine tıklayın.

![Çalıştırma ayarları iletişim kutusu, Yükle düğmesi kırmızıyla işaretli](/guide/en/containers_run_settings.webp)

Windows'ta Konteynerlerin kurulumu bilgisayarın yeniden başlatılmasını gerektirebilir. Konteynerler sekmesinde o zaman **Windows'un WSL'yi açmayı bitirmesi için yeniden başlatılması gerekiyor; kurulum yeniden başlatmadan sonra devam eder.** ve yanında **Şimdi yeniden başlat** görünür. Bu makinede açık her program kapanır, bu yüzden önce çalışmanızı kaydedin. Ardından **Şimdi yeniden başlat** düğmesine, iletişim kutusunda da **Yeniden başlat** düğmesine tıklayın.

Kurulum yeniden başlatmadan sonra otomatik olarak devam eder. Konteynerleri bekleyen uygulamaların sekmelerinde de aynı düğme görünür.

![Konteynerler sekmesinde Windows'un yeniden başlatılması gerektiği görünüyor, Şimdi yeniden başlat kırmızıyla işaretli](/guide/en/deploy_containers_18_reboot.webp)

## Hatalar ve çevrimdışı makineler

Sekmede **yükleme başarısız** ya da **başarısız** göründüğünde neden, başarısız adımın altında görünür. Sorunu giderin ve yeniden denemek için aynı düğmeye yeniden tıklayın. Sekmede **yükleme başarısız** göründüğünde yarım kalmış bir kurulumu temizlemek için **Kaldır** düğmesine de tıklayabilirsiniz.

![Dosya paylaşımı sekmesi yükleme başarısız durumunda, neden başarısız adımın altında](/guide/en/deploy_on_a_machine_23_failed.webp)

Bu makine çevrimdışıyken her düğme gridir ve sekmede **Ajan çevrimdışı** görünür. Makine hub'a yeniden bağlanınca düğmeler yeniden kullanılabilir olur. Her hata iletisinin anlamı ve çözümü [Sorun giderme](/tr/reference/troubleshooting) sayfasındadır.
